"""Official TikTok Content Posting API v2 Publisher for EcoBack Germany (@ecobackde).

Implements:
  1. Hard pure-German `getecoback.com` isolation guard (`assert_pure_german_ecoback_source`) before any upload.
  2. Automatic OAuth v2 access-token refresh (`POST /v2/oauth/token/`, `grant_type=refresh_token`) with
     rotated `refresh_token` persistence to local gitignored `.env.tiktok.local` when present.
  3. Creator preflight (`POST /v2/post/publish/creator_info/query/`).
  4. Mode A — Direct Post (`POST /v2/post/publish/video/init/`) for public German posts (`PUBLIC_TO_EVERYONE`,
     `video_cover_timestamp_ms=150`, `brand_organic_toggle=True`, `is_aigc=True`).
  5. Mode B — Automatic Unaudited-App Fallback to Inbox Draft Push (`POST /v2/post/publish/inbox/video/init/`)
     whenever the TikTok app is still awaiting Direct Post audit (`unaudited_client_can_only_post_to_private_accounts`,
     `privacy_level_option_mismatch`, or missing `video.publish` scope), delivering `tiktok_final.mp4` directly
     into `@ecobackde`'s mobile TikTok App Inbox notification for 1-tap residential-IP publish.
  6. Compliant `FILE_UPLOAD` chunking (`<=64 MiB` single PUT; `>64 MiB` 10 MiB chunks with merged trailing chunk)
     and publish-status polling (`POST /v2/post/publish/status/fetch/`).

Security rule: NEVER hardcode `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, or tokens in source code.
"""
from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
import json
import os
from pathlib import Path
import re
import subprocess
import time
from typing import Any
import urllib.error
from urllib.parse import quote, urljoin, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

try:
    import requests
except ImportError:  # pragma: no cover - injected session used in offline tests
    requests = None

from ecoback_shorts.tiktok_exporter import (
    assert_pure_german_ecoback_source,
    build_tiktok_caption,
)

TIKTOK_API_BASE = "https://open.tiktokapis.com"
OAUTH_TOKEN_URL = f"{TIKTOK_API_BASE}/v2/oauth/token/"
CREATOR_INFO_URL = f"{TIKTOK_API_BASE}/v2/post/publish/creator_info/query/"
DIRECT_POST_INIT_URL = f"{TIKTOK_API_BASE}/v2/post/publish/video/init/"
INBOX_UPLOAD_INIT_URL = f"{TIKTOK_API_BASE}/v2/post/publish/inbox/video/init/"
PUBLISH_STATUS_URL = f"{TIKTOK_API_BASE}/v2/post/publish/status/fetch/"

SINGLE_CHUNK_MAX_BYTES = 64 * 1024 * 1024   # 64 MiB: TikTok requires single whole-file upload <= 64 MiB
MULTI_CHUNK_SIZE_BYTES = 10 * 1024 * 1024   # 10 MiB (>= 5 MiB min, <= 64 MiB max; final chunk merges remainder)
TIKTOK_MAX_CAPTION_LEN = 2200               # Official TikTok Content Posting API v2 post_info.title limit

CLOUDFLARE_API_BASE = "https://api.cloudflare.com/client/v4"
CLOUDFLARE_API_HOST = "api.cloudflare.com"
DEFAULT_CLOUDFLARE_KV_KEY = "tiktok_refresh_token"
CLOUDFLARE_KV_MAX_RESPONSE_BYTES = 64 * 1024
_CF_ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
_CF_KEY_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")

ECOBACK_SHORTCODE_DOMAIN = "getecoback.com"
ECOBACK_GO_FALLBACK_URL = "https://getecoback.com/go"
ECOBACK_SHORTCODE_BRIDGE_EXAMPLE = "getecoback.com/19"

DEFAULT_LOCAL_ENV_PATH = Path(__file__).resolve().parent / ".env.tiktok.local"

# Error codes from /v2/post/publish/video/init/ that should gracefully fall back to Inbox Draft Push
INBOX_FALLBACK_ERROR_CODES = {
    "unaudited_client_can_only_post_to_private_accounts",
    "privacy_level_option_mismatch",
    "scope_not_authorized",
    "scope_permission_missed",
}


class TikTokApiError(RuntimeError):
    """Structured error raised by TikTok OAuth v2 or Content Posting API v2."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str = "unknown_error",
        http_status: int = 0,
        log_id: str = "",
    ) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.http_status = http_status
        self.log_id = log_id


_FORBIDDEN_ENV_VALUE_RE = re.compile(r"[\x00-\x1f\x7f\u0085\u2028\u2029]")


def load_local_tiktok_env(env_path: Path = DEFAULT_LOCAL_ENV_PATH) -> dict[str, str]:
    """Load key=value pairs from gitignored `.env.tiktok.local` if it exists."""
    values: dict[str, str] = {}
    if not env_path.exists():
        return values
    for raw_line in env_path.read_text(encoding="utf-8").split("\n"):
        line = raw_line.rstrip("\r").strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        values[k.strip()] = v.strip().strip('"').strip("'")
    return values


def save_local_tiktok_env(updates: dict[str, str], env_path: Path = DEFAULT_LOCAL_ENV_PATH) -> None:
    """Persist updated OAuth tokens into gitignored `.env.tiktok.local` atomically with 0600 permissions."""
    merged = load_local_tiktok_env(env_path)
    for k, v in updates.items():
        if v:
            ks = str(k)
            vs = str(v)
            if not ks or any(ch in ks for ch in ("\r", "\n", "\x00", "=")) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", ks):
                raise ValueError(f"Invalid env key for TikTok local env: {ks!r}")
            if _FORBIDDEN_ENV_VALUE_RE.search(vs):
                raise ValueError(f"Forbidden newline/control character in TikTok env value for key {ks!r}")
            merged[ks] = vs
    lines = ["# Gitignored local TikTok OAuth v2 credentials — DO NOT COMMIT"]
    for k in sorted(merged):
        val = str(merged[k])
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k) or _FORBIDDEN_ENV_VALUE_RE.search(val):
            raise ValueError(f"Forbidden newline/control character in TikTok env entry {k!r}")
        lines.append(f"{k}={val}")
    content = ("\n".join(lines) + "\n").encode("utf-8")
    env_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = env_path.with_name(f".{env_path.name}.tmp.{os.getpid()}")
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(str(tmp_path), flags, 0o600)
    try:
        try:
            os.fchmod(fd, 0o600)
        except OSError:
            pass
        with os.fdopen(fd, "wb") as fh:
            fh.write(content)
        os.replace(tmp_path, env_path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _redact_secrets(text: str, values: Sequence[str] = ()) -> str:
    """Scrub secret tokens from error messages so credentials never reach logs or exceptions."""
    out = str(text or "")
    for val in values:
        clean = str(val or "").strip()
        if len(clean) >= 4 and clean in out:
            out = out.replace(clean, "[REDACTED]")
    return out


class _CloudflareSameHostRedirectHandler(HTTPRedirectHandler):
    """Reject any redirect leaving https://api.cloudflare.com (port 443) to prevent Bearer token leakage."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raw_new = str(newurl or "")
        if not raw_new or _FORBIDDEN_ENV_VALUE_RE.search(raw_new):
            raise urllib.error.HTTPError(req.full_url, 403, "Blocked cross-host redirect", headers, fp)
        resolved = urljoin(req.full_url, raw_new)
        try:
            parsed = urlparse(resolved)
            port = parsed.port
        except ValueError:
            raise urllib.error.HTTPError(req.full_url, 403, "Blocked cross-host redirect", headers, fp)
        if (
            parsed.scheme.lower() != "https"
            or (parsed.hostname or "").lower() != CLOUDFLARE_API_HOST
            or port not in (None, 443)
            or parsed.username
            or parsed.password
            or "@" in parsed.netloc
        ):
            raise urllib.error.HTTPError(req.full_url, 403, "Blocked cross-host redirect", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, resolved)


def resolve_cloudflare_kv_config(env: Mapping[str, str] | None = None) -> dict[str, str] | None:
    """Resolve Cloudflare Workers KV credentials from environment (returns None for graceful no-op)."""
    src = env if env is not None else os.environ
    account_id = str(src.get("CLOUDFLARE_ACCOUNT_ID") or "").strip()
    api_token = str(src.get("CLOUDFLARE_API_TOKEN") or "").strip()
    namespace_id = str(
        src.get("CLOUDFLARE_TIKTOK_KV_NAMESPACE_ID") or src.get("TIKTOK_KV_NAMESPACE_ID") or ""
    ).strip()
    kv_key = str(
        src.get("CLOUDFLARE_TIKTOK_KV_KEY") or src.get("TIKTOK_KV_KEY") or DEFAULT_CLOUDFLARE_KV_KEY
    ).strip()
    if not (account_id and api_token and namespace_id):
        return None
    return {
        "account_id": account_id,
        "api_token": api_token,
        "namespace_id": namespace_id,
        "key": kv_key or DEFAULT_CLOUDFLARE_KV_KEY,
    }


def build_cloudflare_kv_value_url(
    account_id: str,
    namespace_id: str,
    key: str = DEFAULT_CLOUDFLARE_KV_KEY,
) -> str:
    """Build and strictly validate the Cloudflare KV REST v4 value URL on https://api.cloudflare.com."""
    acc = str(account_id or "").strip()
    ns = str(namespace_id or "").strip()
    k = str(key or "").strip()
    if not _CF_ID_RE.fullmatch(acc):
        raise ValueError("Invalid Cloudflare account_id format")
    if not _CF_ID_RE.fullmatch(ns):
        raise ValueError("Invalid Cloudflare KV namespace_id format")
    if not _CF_KEY_RE.fullmatch(k) or ".." in k:
        raise ValueError("Invalid Cloudflare KV key format")
    url = f"{CLOUDFLARE_API_BASE}/accounts/{acc}/storage/kv/namespaces/{ns}/values/{quote(k, safe='')}"
    parsed = urlparse(url)
    if parsed.scheme != "https" or (parsed.hostname or "").lower() != CLOUDFLARE_API_HOST:
        raise ValueError("Refused non-Cloudflare KV endpoint")
    return url


def _cf_kv_http_request(
    method: str,
    url: str,
    *,
    api_token: str,
    body: bytes | None = None,
    content_type: str | None = None,
    session: Any = None,
    opener: Any = None,
    timeout_sec: int = 15,
) -> tuple[int, bytes]:
    parsed = urlparse(url)
    if parsed.scheme != "https" or (parsed.hostname or "").lower() != CLOUDFLARE_API_HOST:
        raise ValueError("Refused non-Cloudflare KV host")
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Accept": "text/plain, application/json",
    }
    if content_type:
        headers["Content-Type"] = content_type

    if session is not None:
        if method == "GET":
            resp = session.get(url, headers=headers, timeout=timeout_sec)
        elif method == "PUT":
            resp = session.put(url, headers=headers, data=body, timeout=timeout_sec)
        else:
            raise ValueError(f"Unsupported KV HTTP method: {method}")
        status = int(getattr(resp, "status_code", 0))
        raw_content = getattr(resp, "content", None)
        if raw_content is None:
            raw_content = str(getattr(resp, "text", "") or "").encode("utf-8")
        if len(raw_content) > CLOUDFLARE_KV_MAX_RESPONSE_BYTES:
            raise ValueError("kv_response_too_large")
        return status, bytes(raw_content)

    req = Request(url, data=body, headers=headers, method=method)
    active_opener = opener if opener is not None else build_opener(_CloudflareSameHostRedirectHandler())
    try:
        with active_opener.open(req, timeout=timeout_sec) as resp:
            status = int(getattr(resp, "status", 200))
            raw = resp.read(CLOUDFLARE_KV_MAX_RESPONSE_BYTES + 1)
            if len(raw) > CLOUDFLARE_KV_MAX_RESPONSE_BYTES:
                raise ValueError("kv_response_too_large")
            return status, raw
    except urllib.error.HTTPError as exc:
        err_raw = b""
        try:
            err_raw = exc.read(CLOUDFLARE_KV_MAX_RESPONSE_BYTES)
        except Exception:
            pass
        return int(exc.code), err_raw


def read_refresh_token_from_cloudflare_kv(
    *,
    kv_config: Mapping[str, str] | None = None,
    session: Any = None,
    opener: Any = None,
    timeout_sec: int = 15,
) -> dict[str, Any]:
    """Read the latest rotated TikTok refresh_token from Cloudflare Workers KV (fail-soft when unset)."""
    cfg = dict(kv_config) if kv_config is not None else resolve_cloudflare_kv_config()
    if not cfg:
        return {"ok": False, "configured": False, "token": "", "reason": "kv_not_configured"}
    try:
        url = build_cloudflare_kv_value_url(
            cfg.get("account_id", ""),
            cfg.get("namespace_id", ""),
            cfg.get("key", DEFAULT_CLOUDFLARE_KV_KEY),
        )
        status, raw = _cf_kv_http_request(
            "GET",
            url,
            api_token=str(cfg.get("api_token") or ""),
            session=session,
            opener=opener,
            timeout_sec=timeout_sec,
        )
        if status == 404:
            return {"ok": False, "configured": True, "token": "", "reason": "kv_key_not_found"}
        if status != 200:
            return {"ok": False, "configured": True, "token": "", "reason": f"kv_http_{status}"}
        text = raw.decode("utf-8", errors="replace").strip()
        if not text or text.startswith("<"):
            return {"ok": False, "configured": True, "token": "", "reason": "kv_invalid_value"}
        tok = text
        if text.startswith("{"):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    tok = str(parsed.get("refresh_token") or parsed.get("value") or "").strip()
            except Exception:
                return {"ok": False, "configured": True, "token": "", "reason": "kv_invalid_json"}
        if not tok or tok.startswith("<"):
            return {"ok": False, "configured": True, "token": "", "reason": "kv_empty_token"}
        return {"ok": True, "configured": True, "token": tok, "reason": "ok"}
    except Exception as exc:
        return {"ok": False, "configured": True, "token": "", "reason": type(exc).__name__}


def write_refresh_token_to_cloudflare_kv(
    new_refresh_token: str,
    *,
    kv_config: Mapping[str, str] | None = None,
    session: Any = None,
    opener: Any = None,
    timeout_sec: int = 15,
) -> dict[str, Any]:
    """Persist rotated TikTok refresh_token into Cloudflare Workers KV via stdlib HTTPS PUT (never logs secrets)."""
    token_val = str(new_refresh_token or "").strip()
    if not token_val:
        return {"synced": False, "configured": False, "reason": "empty_refresh_token"}
    cfg = dict(kv_config) if kv_config is not None else resolve_cloudflare_kv_config()
    if not cfg:
        return {"synced": False, "configured": False, "reason": "kv_not_configured"}
    try:
        url = build_cloudflare_kv_value_url(
            cfg.get("account_id", ""),
            cfg.get("namespace_id", ""),
            cfg.get("key", DEFAULT_CLOUDFLARE_KV_KEY),
        )
        status, raw = _cf_kv_http_request(
            "PUT",
            url,
            api_token=str(cfg.get("api_token") or ""),
            body=token_val.encode("utf-8"),
            content_type="text/plain; charset=utf-8",
            session=session,
            opener=opener,
            timeout_sec=timeout_sec,
        )
        if status not in (200, 201, 204):
            return {"synced": False, "configured": True, "reason": f"kv_http_{status}"}
        if raw:
            try:
                parsed = json.loads(raw.decode("utf-8", errors="replace"))
                if isinstance(parsed, dict) and parsed.get("success") is False:
                    return {"synced": False, "configured": True, "reason": "kv_api_success_false"}
            except Exception:
                pass
        return {"synced": True, "configured": True, "reason": "ok"}
    except Exception as exc:
        return {"synced": False, "configured": True, "reason": type(exc).__name__}


def format_tiktok_shortcode_cta_bridge(
    short_code: str | int | None = None,
    *,
    meta: Mapping[str, Any] | None = None,
) -> dict[str, str]:
    """Build canonical German EcoBack `/19` (or `/go` fallback) first-3s CTA bridge strings for TikTok & Shorts."""
    m = meta if isinstance(meta, Mapping) else {}
    raw_in = short_code if short_code is not None else (m.get("short_code") or m.get("go_code") or m.get("video_code") or "")
    raw = str(raw_in).strip().lstrip("#/")
    if raw.isascii() and raw.isdigit():
        num = int(raw)
        if 1 <= num <= 9999:
            padded = f"{num:02d}"
            return {
                "short_code": padded,
                "path": f"/{num}",
                "short_url": f"{ECOBACK_SHORTCODE_DOMAIN}/{num}",
                "full_url": f"https://{ECOBACK_SHORTCODE_DOMAIN}/{num}",
                "first3s_badge": f"RECHNER: {ECOBACK_SHORTCODE_DOMAIN}/{num} · #{padded}",
                "bridge_label": f"{ECOBACK_SHORTCODE_DOMAIN}/go · Rechner #{padded}",
            }
        raw = ""
    if raw and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,11}", raw):
        clean_code = raw[:12]
        return {
            "short_code": clean_code,
            "path": "/go",
            "short_url": f"{ECOBACK_SHORTCODE_DOMAIN}/go",
            "full_url": ECOBACK_GO_FALLBACK_URL,
            "first3s_badge": f"RECHNER: {ECOBACK_SHORTCODE_DOMAIN}/go · #{clean_code}",
            "bridge_label": f"{ECOBACK_SHORTCODE_DOMAIN}/go · Rechner #{clean_code}",
        }
    return {
        "short_code": "",
        "path": "/go",
        "short_url": f"{ECOBACK_SHORTCODE_DOMAIN}/go",
        "full_url": ECOBACK_GO_FALLBACK_URL,
        "first3s_badge": f"RECHNER: {ECOBACK_SHORTCODE_DOMAIN}/go",
        "bridge_label": f"{ECOBACK_SHORTCODE_DOMAIN}/go · Kostenloser Rechner",
    }


def validate_tiktok_shortcode_cta_bridge(url_or_path: str) -> str:
    """Validate a German EcoBack short-code CTA bridge (`/19` or `/go`) and return its canonical HTTPS URL."""
    raw = str(url_or_path or "").strip()
    if not raw or ".." in raw or "\\" in raw:
        raise ValueError(f"Invalid EcoBack short-code CTA bridge: {url_or_path!r}")
    if raw.startswith("/"):
        candidate = f"https://{ECOBACK_SHORTCODE_DOMAIN}{raw}"
    elif raw.lower().startswith(f"{ECOBACK_SHORTCODE_DOMAIN}/"):
        candidate = f"https://{raw}"
    elif raw.lower().startswith("https://"):
        candidate = raw
    else:
        raise ValueError(f"EcoBack CTA bridge must use https:// or relative path: {url_or_path!r}")

    parsed = urlparse(candidate)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or host != ECOBACK_SHORTCODE_DOMAIN:
        raise ValueError(f"Cross-host CTA bridge rejected for @ecobackde: {url_or_path!r}")
    path = parsed.path or ""
    if path.startswith("/en/") or path.startswith("/au/") or path in ("/en", "/au"):
        raise ValueError(f"Non-German CTA bridge rejected for @ecobackde: {url_or_path!r}")
    if path == "/go":
        return ECOBACK_GO_FALLBACK_URL
    m = re.fullmatch(r"/([1-9][0-9]{0,3})", path)
    if not m:
        raise ValueError(f"Unsupported EcoBack short-code CTA path (expected /<positive-int> or /go): {url_or_path!r}")
    return f"https://{ECOBACK_SHORTCODE_DOMAIN}/{int(m.group(1))}"


def resolve_tiktok_credentials(
    env_path: Path = DEFAULT_LOCAL_ENV_PATH,
    *,
    prefer_kv: bool = True,
    kv_config: Mapping[str, str] | None = None,
    kv_session: Any = None,
    kv_opener: Any = None,
) -> dict[str, str]:
    """Read `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, and `TIKTOK_REFRESH_TOKEN` (KV-first when configured)."""
    local_vals = load_local_tiktok_env(env_path)
    refresh_token = ""
    if prefer_kv:
        kv_res = read_refresh_token_from_cloudflare_kv(
            kv_config=kv_config,
            session=kv_session,
            opener=kv_opener,
        )
        if kv_res.get("ok") and kv_res.get("token"):
            refresh_token = str(kv_res["token"]).strip()
    if not refresh_token:
        refresh_token = (os.environ.get("TIKTOK_REFRESH_TOKEN") or local_vals.get("TIKTOK_REFRESH_TOKEN") or "").strip()
    return {
        "client_key": (os.environ.get("TIKTOK_CLIENT_KEY") or local_vals.get("TIKTOK_CLIENT_KEY") or "").strip(),
        "client_secret": (os.environ.get("TIKTOK_CLIENT_SECRET") or local_vals.get("TIKTOK_CLIENT_SECRET") or "").strip(),
        "refresh_token": refresh_token,
        "access_token": (os.environ.get("TIKTOK_ACCESS_TOKEN") or local_vals.get("TIKTOK_ACCESS_TOKEN") or "").strip(),
    }


def has_tiktok_api_credentials(env_path: Path = DEFAULT_LOCAL_ENV_PATH) -> bool:
    creds = resolve_tiktok_credentials(env_path)
    return bool(creds["client_key"] and creds["client_secret"] and (creds["refresh_token"] or creds["access_token"]))


def compute_tiktok_chunks(video_size: int) -> list[tuple[int, int]]:
    """Compute `(start_byte, end_byte_inclusive)` ranges strictly matching TikTok Media Transfer Guide.

    TikTok rules:
      - Videos <= 64 MiB (`67,108,864` bytes) are uploaded in 1 single whole-file chunk (`chunk_size = video_size`).
      - Videos > 64 MiB use 10 MiB chunks (`total_chunk_count = video_size // chunk_size`), where the final
        chunk absorbs trailing bytes (`10 MiB .. <20 MiB`) so no trailing chunk is ever `< 5 MiB`.
    """
    if video_size <= 0:
        raise ValueError(f"Invalid TikTok video_size={video_size}; file must be non-empty")
    if video_size <= SINGLE_CHUNK_MAX_BYTES:
        return [(0, video_size - 1)]

    chunk_size = MULTI_CHUNK_SIZE_BYTES
    total_chunks = video_size // chunk_size
    ranges: list[tuple[int, int]] = []
    for idx in range(total_chunks):
        start = idx * chunk_size
        end = (video_size - 1) if (idx == total_chunks - 1) else ((idx + 1) * chunk_size - 1)
        ranges.append((start, end))
    return ranges


def build_source_info(video_size: int) -> tuple[dict[str, Any], list[tuple[int, int]]]:
    """Build `source_info` payload and byte ranges for `FILE_UPLOAD`."""
    chunks = compute_tiktok_chunks(video_size)
    chunk_size = video_size if len(chunks) == 1 else MULTI_CHUNK_SIZE_BYTES
    return (
        {
            "source": "FILE_UPLOAD",
            "video_size": int(video_size),
            "chunk_size": int(chunk_size),
            "total_chunk_count": len(chunks),
        },
        chunks,
    )


def sync_rotated_refresh_token_to_github_secret(
    new_refresh_token: str,
    *,
    repo: str | None = None,
    pat: str | None = None,
    run_fn=subprocess.run,
) -> dict[str, Any]:
    """Fail-soft sync of a rotated TikTok refresh_token into GitHub Actions secret TIKTOK_REFRESH_TOKEN.

    Passes token strictly via stdin (never argv/stdout/stderr) and requires explicit PAT + repo.
    """
    token_val = str(new_refresh_token or "").strip()
    target_repo = (repo if repo is not None else os.environ.get("GITHUB_REPOSITORY", "")).strip()
    gh_pat = (
        pat
        if pat is not None
        else (os.environ.get("TIKTOK_REFRESH_TOKEN_SYNC_PAT") or os.environ.get("GH_PAT") or "")
    ).strip()
    if not token_val:
        return {"synced": False, "reason": "empty_refresh_token"}
    if not target_repo or not gh_pat:
        return {"synced": False, "reason": "sync_env_not_configured"}
    env = {**os.environ, "GH_TOKEN": gh_pat}
    try:
        proc = run_fn(
            ["gh", "secret", "set", "TIKTOK_REFRESH_TOKEN", "--repo", target_repo],
            input=token_val,
            text=True,
            capture_output=True,
            timeout=20,
            env=env,
            check=False,
        )
        if getattr(proc, "returncode", 1) == 0:
            return {"synced": True, "reason": "ok"}
        return {"synced": False, "reason": f"gh_exit_{getattr(proc, 'returncode', 1)}"}
    except Exception as exc:
        return {"synced": False, "reason": type(exc).__name__}


def _post_oauth_refresh(
    client_key: str,
    client_secret: str,
    refresh_token: str,
    *,
    session: Any,
    redact_values: Sequence[str] = (),
) -> dict[str, Any]:
    http_session = session if session is not None else requests
    if http_session is None:
        raise RuntimeError("Missing 'requests' dependency; pass an HTTP session or install requests")
    resp = http_session.post(
        OAUTH_TOKEN_URL,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Cache-Control": "no-cache",
        },
        data={
            "client_key": client_key,
            "client_secret": client_secret,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        },
        timeout=30,
    )
    payload = _safe_json(resp)
    if resp.status_code >= 400 or payload.get("error") or not payload.get("access_token"):
        err_code = str(payload.get("error") or f"http_{resp.status_code}")
        raw_desc = str(payload.get("error_description") or payload.get("message") or resp.text[:240])
        safe_desc = _redact_secrets(raw_desc, [client_secret, refresh_token, *redact_values])
        raise TikTokApiError(
            f"TikTok token refresh failed ({err_code}): {safe_desc}",
            error_code=err_code,
            http_status=resp.status_code,
            log_id=str(payload.get("log_id") or ""),
        )
    return payload


def refresh_tiktok_access_token(
    client_key: str,
    client_secret: str,
    refresh_token: str,
    *,
    session: requests.Session | Any = requests,
    local_env_path: Path | None = DEFAULT_LOCAL_ENV_PATH,
    sync_github_secret: bool = True,
    sync_cloudflare_kv: bool = True,
    kv_config: Mapping[str, str] | None = None,
    kv_session: Any = None,
    kv_opener: Any = None,
) -> dict[str, Any]:
    """Refresh 24h TikTok `access_token` using 365d `refresh_token`, with Cloudflare KV retry & rotation persistence."""
    if not (client_key and client_secret and refresh_token):
        raise ValueError("Missing TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, or TIKTOK_REFRESH_TOKEN")

    active_kv_cfg = dict(kv_config) if kv_config is not None else resolve_cloudflare_kv_config()
    redact_pool = [client_secret, refresh_token]
    if active_kv_cfg and active_kv_cfg.get("api_token"):
        redact_pool.append(str(active_kv_cfg["api_token"]))

    active_refresh_token = str(refresh_token).strip()
    retried_from_kv = False
    repaired_stale_kv = False
    try:
        payload = _post_oauth_refresh(
            client_key,
            client_secret,
            active_refresh_token,
            session=session,
            redact_values=redact_pool,
        )
    except TikTokApiError as exc:
        if exc.error_code.lower() == "invalid_grant" and sync_cloudflare_kv and active_kv_cfg:
            kv_read = read_refresh_token_from_cloudflare_kv(
                kv_config=active_kv_cfg,
                session=kv_session,
                opener=kv_opener,
            )
            kv_tok = str(kv_read.get("token") or "").strip()
            env_seed_tok = str(os.environ.get("TIKTOK_REFRESH_TOKEN") or "").strip()
            if kv_read.get("ok") and kv_tok and kv_tok != active_refresh_token:
                redact_pool.append(kv_tok)
                active_refresh_token = kv_tok
                retried_from_kv = True
                payload = _post_oauth_refresh(
                    client_key,
                    client_secret,
                    active_refresh_token,
                    session=session,
                    redact_values=redact_pool,
                )
            elif env_seed_tok and env_seed_tok != active_refresh_token:
                redact_pool.append(env_seed_tok)
                active_refresh_token = env_seed_tok
                repaired_stale_kv = True
                payload = _post_oauth_refresh(
                    client_key,
                    client_secret,
                    active_refresh_token,
                    session=session,
                    redact_values=redact_pool,
                )
            else:
                raise
        else:
            raise

    new_refresh = str(payload.get("refresh_token") or active_refresh_token).strip()
    rotated = bool(new_refresh and new_refresh != active_refresh_token)
    if local_env_path is not None and local_env_path.exists():
        save_local_tiktok_env(
            {
                "TIKTOK_ACCESS_TOKEN": str(payload["access_token"]),
                "TIKTOK_REFRESH_TOKEN": new_refresh,
                "TIKTOK_OPEN_ID": str(payload.get("open_id") or ""),
                "TIKTOK_SCOPES": str(payload.get("scope") or ""),
            },
            env_path=local_env_path,
        )

    kv_sync: dict[str, Any] = {"synced": False, "configured": bool(active_kv_cfg), "reason": "not_rotated"}
    if (rotated or repaired_stale_kv) and sync_cloudflare_kv:
        kv_sync = write_refresh_token_to_cloudflare_kv(
            new_refresh,
            kv_config=active_kv_cfg,
            session=kv_session,
            opener=kv_opener,
        )

    gh_sync = {"synced": False, "reason": "not_rotated"}
    if rotated and sync_github_secret:
        gh_sync = sync_rotated_refresh_token_to_github_secret(new_refresh)

    return {
        "access_token": str(payload["access_token"]),
        "refresh_token": new_refresh,
        "refresh_token_rotated": rotated,
        "cloudflare_kv_synced": bool(kv_sync.get("synced")),
        "cloudflare_kv_sync_reason": str(kv_sync.get("reason") or ""),
        "retried_from_cloudflare_kv": bool(retried_from_kv),
        "repaired_stale_cloudflare_kv": bool(repaired_stale_kv),
        "github_secret_synced": bool(gh_sync.get("synced")),
        "github_secret_sync_reason": str(gh_sync.get("reason") or ""),
        "open_id": str(payload.get("open_id") or ""),
        "scope": str(payload.get("scope") or ""),
        "expires_in": int(payload.get("expires_in") or 86400),
        "refresh_expires_in": int(payload.get("refresh_expires_in") or 0),
    }


def _safe_json(resp: Any) -> dict[str, Any]:
    try:
        data = resp.json()
        return data if isinstance(data, dict) else {"raw": data}
    except Exception:
        return {}


TRUSTED_TIKTOK_UPLOAD_HOST_SUFFIXES: tuple[str, ...] = (
    "tiktokapis.com",
    "tiktokapis.us",
    "tiktokapis.eu",
    "tiktokv.com",
    "tiktokv.us",
    "tiktokv.eu",
    "tiktokv-us.com",
    "tiktokv-eu.com",
    "tiktokcdn.com",
    "tiktokcdn-us.com",
    "tiktokcdn-eu.com",
)


def _validate_tiktok_upload_url(upload_url: str) -> str:
    raw = str(upload_url or "").strip()
    if not raw:
        raise TikTokApiError("TikTok init response returned empty upload_url", error_code="empty_upload_url")
    parsed = urlparse(raw)
    host = (parsed.hostname or "").rstrip(".").lower()
    trusted = any(host == suf or host.endswith(f".{suf}") for suf in TRUSTED_TIKTOK_UPLOAD_HOST_SUFFIXES)
    if (
        parsed.scheme.lower() != "https"
        or not host
        or not trusted
        or parsed.port not in (None, 443)
        or parsed.username
        or parsed.password
    ):
        raise TikTokApiError(
            "TikTok init response returned untrusted upload_url host or scheme",
            error_code="unsafe_upload_url",
        )
    return raw


def _extract_v2_data(
    resp: Any,
    action_label: str,
    *,
    redact_values: Sequence[str] = (),
) -> dict[str, Any]:
    payload = _safe_json(resp)
    err = payload.get("error") or {}
    err_code = str(err.get("code") or ("ok" if resp.status_code < 400 else f"http_{resp.status_code}"))
    if resp.status_code >= 400 or (err_code and err_code != "ok"):
        raw_msg = str(err.get("message") or payload.get("message") or getattr(resp, "text", "")[:240])
        err_msg = _redact_secrets(raw_msg, redact_values)
        err_msg = re.sub(r"\b(?:act|rft|Bearer)\.[A-Za-z0-9._-]{8,}", "[REDACTED]", err_msg)
        log_id = str(err.get("log_id") or err.get("logid") or "")
        raise TikTokApiError(
            f"TikTok {action_label} failed ({err_code}): {err_msg}",
            error_code=err_code,
            http_status=resp.status_code,
            log_id=log_id,
        )
    data = payload.get("data")
    return data if isinstance(data, dict) else {}


def query_creator_info(
    access_token: str,
    *,
    session: requests.Session | Any = requests,
) -> dict[str, Any]:
    """Query `/v2/post/publish/creator_info/query/` for privacy options & creator posting eligibility."""
    resp = session.post(
        CREATOR_INFO_URL,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8",
        },
        timeout=25,
    )
    return _extract_v2_data(resp, "creator_info/query", redact_values=(access_token,))


def init_direct_post(
    access_token: str,
    *,
    caption: str,
    source_info: dict[str, Any],
    privacy_level: str = "PUBLIC_TO_EVERYONE",
    cover_timestamp_ms: int = 150,
    is_aigc: bool = True,
    max_title_len: int = TIKTOK_MAX_CAPTION_LEN,
    session: requests.Session | Any = requests,
) -> dict[str, Any]:
    """Initialize Mode A Direct Post (`POST /v2/post/publish/video/init/`)."""
    clean_title = str(caption or "").strip()
    cap_limit = max(1, min(TIKTOK_MAX_CAPTION_LEN, int(max_title_len)))
    if len(clean_title) > cap_limit:
        clean_title = clean_title[:cap_limit].rstrip()

    body = {
        "post_info": {
            "title": clean_title,
            "privacy_level": privacy_level,
            "disable_duet": False,
            "disable_comment": False,
            "disable_stitch": False,
            "video_cover_timestamp_ms": int(max(0, cover_timestamp_ms)),
            "brand_content_toggle": False,
            "brand_organic_toggle": True,
            "is_aigc": bool(is_aigc),
        },
        "source_info": source_info,
    }
    resp = session.post(
        DIRECT_POST_INIT_URL,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8",
        },
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        timeout=30,
    )
    return _extract_v2_data(resp, "post/publish/video/init", redact_values=(access_token,))


def init_inbox_draft_upload(
    access_token: str,
    *,
    source_info: dict[str, Any],
    session: requests.Session | Any = requests,
) -> dict[str, Any]:
    """Initialize Mode B Inbox Draft Push (`POST /v2/post/publish/inbox/video/init/`)."""
    body = {"source_info": source_info}
    resp = session.post(
        INBOX_UPLOAD_INIT_URL,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8",
        },
        data=json.dumps(body).encode("utf-8"),
        timeout=30,
    )
    return _extract_v2_data(resp, "post/publish/inbox/video/init", redact_values=(access_token,))


def upload_video_chunks(
    upload_url: str,
    video_path: Path,
    chunks: list[tuple[int, int]],
    video_size: int,
    *,
    session: requests.Session | Any = requests,
) -> None:
    """Upload MP4 binary chunks via `PUT {upload_url}` with exact `Content-Range` headers."""
    validated_url = _validate_tiktok_upload_url(upload_url)

    with video_path.open("rb") as fh:
        for idx, (start, end) in enumerate(chunks):
            expected_len = end - start + 1
            fh.seek(start)
            chunk_bytes = fh.read(expected_len)
            if len(chunk_bytes) != expected_len:
                raise IOError(f"Short read on chunk {idx}: got {len(chunk_bytes)} bytes, expected {expected_len}")

            resp = session.put(
                validated_url,
                headers={
                    "Content-Type": "video/mp4",
                    "Content-Length": str(expected_len),
                    "Content-Range": f"bytes {start}-{end}/{video_size}",
                },
                data=chunk_bytes,
                timeout=180,
                allow_redirects=False,
            )
            if resp.status_code not in {200, 201, 206}:
                raise TikTokApiError(
                    f"TikTok binary PUT chunk {idx + 1}/{len(chunks)} failed (HTTP {resp.status_code}): {_redact_secrets(resp.text[:200])}",
                    error_code=f"upload_http_{resp.status_code}",
                    http_status=resp.status_code,
                )


def poll_publish_status(
    access_token: str,
    publish_id: str,
    *,
    max_polls: int = 12,
    poll_interval_sec: float = 4.0,
    session: requests.Session | Any = requests,
    sleep_fn=time.sleep,
) -> dict[str, Any]:
    """Poll `POST /v2/post/publish/status/fetch/` until terminal status or max_polls."""
    last_data: dict[str, Any] = {"status": "UNKNOWN"}
    for attempt in range(max(1, max_polls)):
        resp = session.post(
            PUBLISH_STATUS_URL,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json; charset=UTF-8",
            },
            data=json.dumps({"publish_id": publish_id}).encode("utf-8"),
            timeout=25,
        )
        last_data = _extract_v2_data(resp, "post/publish/status/fetch", redact_values=(access_token,))
        status = str(last_data.get("status") or "").upper()
        if status in {"PUBLISH_COMPLETE", "SEND_TO_USER_INBOX"}:
            return last_data
        if status == "FAILED":
            fail_reason = str(last_data.get("fail_reason") or "unknown_fail_reason")
            raise TikTokApiError(
                f"TikTok server-side video processing failed: {fail_reason}",
                error_code=fail_reason,
            )
        if attempt + 1 < max_polls and poll_interval_sec > 0:
            sleep_fn(poll_interval_sec)
    return last_data


VALID_TIKTOK_PUBLISH_MODES = ("auto", "direct_post", "inbox")


def resolve_tiktok_publish_mode(default: str = "auto", env: Mapping[str, str] | None = None) -> str:
    """Resolve `TIKTOK_PUBLISH_MODE` from environment (`auto`, `direct_post`, or `inbox`)."""
    src = env if env is not None else os.environ
    raw = str(src.get("TIKTOK_PUBLISH_MODE") or "").strip().lower()
    if raw in VALID_TIKTOK_PUBLISH_MODES:
        return raw
    return default if default in VALID_TIKTOK_PUBLISH_MODES else "auto"


def publish_tiktok_video(
    *,
    video_path: Path,
    caption: str,
    target_url: str,
    meta: dict[str, Any] | None = None,
    mode: str = "auto",
    allow_self_only_fallback: bool = False,
    cover_timestamp_ms: int = 150,
    max_status_polls: int = 12,
    poll_interval_sec: float = 4.0,
    local_env_path: Path = DEFAULT_LOCAL_ENV_PATH,
    session: requests.Session | Any = requests,
    sleep_fn=time.sleep,
    kv_config: Mapping[str, str] | None = None,
    kv_session: Any = None,
    kv_opener: Any = None,
) -> dict[str, Any]:
    """End-to-end TikTok Content Posting API v2 publisher with Direct Post -> Inbox Draft fallback.

    Modes:
      - `"auto"` (default): Attempts public Direct Post (`PUBLIC_TO_EVERYONE`) first when `video.publish`
        is authorized; if the app is still unaudited (`unaudited_client_can_only_post_to_private_accounts`
        or `PUBLIC_TO_EVERYONE` unavailable), automatically falls back to Inbox Draft Push (`/inbox/video/init/`).
      - `"direct_post"`: Forces Direct Post (`PUBLIC_TO_EVERYONE`, or `SELF_ONLY` if `allow_self_only_fallback=True`).
      - `"inbox"`: Sends directly to `@ecobackde`'s TikTok App Inbox draft queue (`/inbox/video/init/`).
    """
    # 1. Hard @ecobackde pure-German isolation gate
    assert_pure_german_ecoback_source(target_url, meta or {"title": caption})
    cta_bridge = format_tiktok_shortcode_cta_bridge(meta=meta)

    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"TikTok video file not found: {video_path}")
    video_size = video_path.stat().st_size
    source_info, chunks = build_source_info(video_size)

    # 2. Refresh OAuth v2 access_token automatically (KV-first when configured)
    creds = resolve_tiktok_credentials(
        local_env_path,
        kv_config=kv_config,
        kv_session=kv_session,
        kv_opener=kv_opener,
    )
    granted_scopes: set[str] = set()
    token_rotated = False
    cloudflare_kv_synced = False
    retried_from_kv = False
    if creds["refresh_token"] and creds["client_key"] and creds["client_secret"]:
        refreshed = refresh_tiktok_access_token(
            creds["client_key"],
            creds["client_secret"],
            creds["refresh_token"],
            session=session,
            local_env_path=local_env_path,
            kv_config=kv_config,
            kv_session=kv_session,
            kv_opener=kv_opener,
        )
        access_token = refreshed["access_token"]
        token_rotated = bool(refreshed.get("refresh_token_rotated"))
        cloudflare_kv_synced = bool(refreshed.get("cloudflare_kv_synced"))
        retried_from_kv = bool(refreshed.get("retried_from_cloudflare_kv"))
        granted_scopes = {s.strip() for s in str(refreshed.get("scope") or "").split(",") if s.strip()}
    elif creds["access_token"]:
        access_token = creds["access_token"]
    else:
        raise ValueError(
            "TikTok API credentials missing: set TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, and TIKTOK_REFRESH_TOKEN"
        )

    # 3. Query creator info when Direct Post may be used
    creator_info: dict[str, Any] = {}
    privacy_options: list[str] = []
    if mode in {"auto", "direct_post"} and (not granted_scopes or "video.publish" in granted_scopes):
        try:
            creator_info = query_creator_info(access_token, session=session)
            privacy_options = [str(x) for x in (creator_info.get("privacy_level_options") or [])]
        except TikTokApiError as exc:
            if mode == "direct_post" and exc.error_code not in INBOX_FALLBACK_ERROR_CODES:
                raise
            print(f"TikTok creator_info notice ({exc.error_code}); routing to Inbox Draft fallback.")

    selected_mode = "direct_post"
    privacy_used = "PUBLIC_TO_EVERYONE"
    fallback_reason = ""
    init_data: dict[str, Any] = {}

    if mode == "inbox":
        selected_mode = "inbox_draft"
        privacy_used = "INBOX_DRAFT"
        init_data = init_inbox_draft_upload(access_token, source_info=source_info, session=session)
    else:
        # Decide whether public Direct Post is currently permitted
        can_try_direct = (not granted_scopes) or ("video.publish" in granted_scopes)
        if privacy_options and "PUBLIC_TO_EVERYONE" not in privacy_options:
            if allow_self_only_fallback and "SELF_ONLY" in privacy_options:
                privacy_used = "SELF_ONLY"
            elif mode == "auto":
                can_try_direct = False
                fallback_reason = f"PUBLIC_TO_EVERYONE not in creator privacy_level_options={privacy_options}"

        if can_try_direct:
            try:
                init_data = init_direct_post(
                    access_token,
                    caption=caption,
                    source_info=source_info,
                    privacy_level=privacy_used,
                    cover_timestamp_ms=cover_timestamp_ms,
                    session=session,
                )
                selected_mode = "direct_post" if privacy_used == "PUBLIC_TO_EVERYONE" else "direct_post_self_only"
            except TikTokApiError as exc:
                if mode == "auto" and exc.error_code in INBOX_FALLBACK_ERROR_CODES:
                    fallback_reason = f"{exc.error_code}"
                    print(
                        f"TikTok Direct Post pre-audit restriction ({exc.error_code}); "
                        "falling back to official Inbox Draft Push (/v2/post/publish/inbox/video/init/)."
                    )
                    try:
                        selected_mode = "inbox_draft"
                        privacy_used = "INBOX_DRAFT"
                        init_data = init_inbox_draft_upload(access_token, source_info=source_info, session=session)
                    except TikTokApiError as inbox_exc:
                        if allow_self_only_fallback and exc.error_code == "unaudited_client_can_only_post_to_private_accounts":
                            privacy_used = "SELF_ONLY"
                            selected_mode = "direct_post_self_only"
                            init_data = init_direct_post(
                                access_token,
                                caption=caption,
                                source_info=source_info,
                                privacy_level="SELF_ONLY",
                                cover_timestamp_ms=cover_timestamp_ms,
                                session=session,
                            )
                        else:
                            raise inbox_exc
                elif allow_self_only_fallback and exc.error_code in {
                    "unaudited_client_can_only_post_to_private_accounts",
                    "privacy_level_option_mismatch",
                }:
                    privacy_used = "SELF_ONLY"
                    selected_mode = "direct_post_self_only"
                    init_data = init_direct_post(
                        access_token,
                        caption=caption,
                        source_info=source_info,
                        privacy_level="SELF_ONLY",
                        cover_timestamp_ms=cover_timestamp_ms,
                        session=session,
                    )
                else:
                    raise
        else:
            if not fallback_reason:
                fallback_reason = "video.publish scope not granted"
            selected_mode = "inbox_draft"
            privacy_used = "INBOX_DRAFT"
            init_data = init_inbox_draft_upload(access_token, source_info=source_info, session=session)

    publish_id = str(init_data.get("publish_id") or "")
    upload_url = str(init_data.get("upload_url") or "")
    if not publish_id or not upload_url:
        raise TikTokApiError(
            f"TikTok init missing publish_id or upload_url: keys={list(init_data.keys())}",
            error_code="malformed_init_response",
        )

    # 4. Stream MP4 binary chunks to TikTok upload_url
    upload_video_chunks(upload_url, video_path, chunks, video_size, session=session)

    # 5. Poll processing status
    status_data = poll_publish_status(
        access_token,
        publish_id,
        max_polls=max_status_polls,
        poll_interval_sec=poll_interval_sec,
        session=session,
        sleep_fn=sleep_fn,
    )

    return {
        "publish_id": publish_id,
        "mode": selected_mode,
        "privacy_level": privacy_used,
        "status": str(status_data.get("status") or "PROCESSING_UPLOAD"),
        "publicaly_available_post_id": status_data.get("publicaly_available_post_id") or [],
        "fallback_reason": fallback_reason,
        "creator_username": str(creator_info.get("creator_username") or "ecobackde"),
        "video_size": video_size,
        "chunk_count": len(chunks),
        "refresh_token_rotated": token_rotated,
        "cloudflare_kv_synced": cloudflare_kv_synced,
        "retried_from_cloudflare_kv": retried_from_kv,
        "cta_bridge_url": cta_bridge["short_url"],
        "cta_first3s_badge": cta_bridge["first3s_badge"],
        "caption_used": caption[:150],
    }


def publish_tiktok_pack_dir(
    pack_dir: Path,
    *,
    mode: str = "auto",
    allow_self_only_fallback: bool = False,
    local_env_path: Path = DEFAULT_LOCAL_ENV_PATH,
) -> dict[str, Any]:
    """Publish an exported `tiktok_pack/` folder (`tiktok_final.mp4` + `tiktok_caption.txt` + `tiktok_manifest.json`)."""
    pack_dir = Path(pack_dir)
    manifest_path = pack_dir / "tiktok_manifest.json"
    mp4_path = pack_dir / "tiktok_final.mp4"
    caption_path = pack_dir / "tiktok_caption.txt"

    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    target_url = str(manifest.get("guide_url") or "https://getecoback.com/go")
    if caption_path.exists():
        caption = caption_path.read_text(encoding="utf-8").strip()
    else:
        caption = build_tiktok_caption(manifest, str(manifest.get("topic_domain") or "power_tariff_water"))

    pack_meta: dict[str, Any] = {"title": caption}
    short_code = manifest.get("short_code") or manifest.get("go_code") or manifest.get("video_code")
    if short_code is not None:
        pack_meta["short_code"] = str(short_code)

    return publish_tiktok_video(
        video_path=mp4_path,
        caption=caption,
        target_url=target_url,
        meta=pack_meta,
        mode=mode,
        allow_self_only_fallback=allow_self_only_fallback,
        local_env_path=local_env_path,
    )


def _cli() -> None:
    parser = argparse.ArgumentParser(description="EcoBack Germany (@ecobackde) Official TikTok Content Posting API v2 Publisher")
    parser.add_argument("--pack-dir", type=Path, help="Path to exported tiktok_pack/ directory")
    parser.add_argument("--video", type=Path, help="Path to tiktok_final.mp4 (if --pack-dir is not used)")
    parser.add_argument("--caption", type=str, default="", help="<=150-char German TikTok caption")
    parser.add_argument("--target-url", type=str, default="https://getecoback.com/go", help="Verified getecoback.com guide URL")
    parser.add_argument(
        "--mode",
        choices=("auto", "direct_post", "inbox"),
        default=os.environ.get("TIKTOK_PUBLISH_MODE", "auto"),
        help="auto = Direct Post public -> automatic Inbox Draft fallback if pre-audit",
    )
    parser.add_argument(
        "--allow-self-only",
        action="store_true",
        default=os.environ.get("TIKTOK_ALLOW_SELF_ONLY_FALLBACK", "").strip() in {"1", "true"},
        help="Allow private SELF_ONLY Direct Post fallback for developer sandbox testing",
    )
    args = parser.parse_args()

    if args.pack_dir:
        result = publish_tiktok_pack_dir(
            args.pack_dir,
            mode=args.mode,
            allow_self_only_fallback=args.allow_self_only,
        )
    elif args.video:
        caption = args.caption or build_tiktok_caption({"hook_headline": "Stromkosten in 30 Sekunden prüfen"}, "power_tariff_water")
        result = publish_tiktok_video(
            video_path=args.video,
            caption=caption,
            target_url=args.target_url,
            mode=args.mode,
            allow_self_only_fallback=args.allow_self_only,
        )
    else:
        parser.error("Provide either --pack-dir <tiktok_pack_dir> or --video <mp4_path>")
        return

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    _cli()
