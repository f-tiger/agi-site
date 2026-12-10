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
import json
import os
from pathlib import Path
import time
from typing import Any

import requests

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


def load_local_tiktok_env(env_path: Path = DEFAULT_LOCAL_ENV_PATH) -> dict[str, str]:
    """Load key=value pairs from gitignored `.env.tiktok.local` if it exists."""
    values: dict[str, str] = {}
    if not env_path.exists():
        return values
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        values[k.strip()] = v.strip().strip('"').strip("'")
    return values


def save_local_tiktok_env(updates: dict[str, str], env_path: Path = DEFAULT_LOCAL_ENV_PATH) -> None:
    """Persist updated OAuth tokens into gitignored `.env.tiktok.local` with 0600 permissions."""
    merged = load_local_tiktok_env(env_path)
    for k, v in updates.items():
        if v:
            merged[k] = str(v)
    lines = ["# Gitignored local TikTok OAuth v2 credentials — DO NOT COMMIT"]
    for k in sorted(merged):
        lines.append(f"{k}={merged[k]}")
    env_path.parent.mkdir(parents=True, exist_ok=True)
    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        os.chmod(env_path, 0o600)
    except OSError:
        pass


def resolve_tiktok_credentials(env_path: Path = DEFAULT_LOCAL_ENV_PATH) -> dict[str, str]:
    """Read `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, and `TIKTOK_REFRESH_TOKEN` from env or local file."""
    local_vals = load_local_tiktok_env(env_path)
    return {
        "client_key": (os.environ.get("TIKTOK_CLIENT_KEY") or local_vals.get("TIKTOK_CLIENT_KEY") or "").strip(),
        "client_secret": (os.environ.get("TIKTOK_CLIENT_SECRET") or local_vals.get("TIKTOK_CLIENT_SECRET") or "").strip(),
        "refresh_token": (os.environ.get("TIKTOK_REFRESH_TOKEN") or local_vals.get("TIKTOK_REFRESH_TOKEN") or "").strip(),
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


def refresh_tiktok_access_token(
    client_key: str,
    client_secret: str,
    refresh_token: str,
    *,
    session: requests.Session | Any = requests,
    local_env_path: Path | None = DEFAULT_LOCAL_ENV_PATH,
) -> dict[str, Any]:
    """Refresh 24h TikTok `access_token` using 365d `refresh_token` (`POST /v2/oauth/token/`)."""
    if not (client_key and client_secret and refresh_token):
        raise ValueError("Missing TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, or TIKTOK_REFRESH_TOKEN")

    resp = session.post(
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
        err_desc = str(payload.get("error_description") or payload.get("message") or resp.text[:240])
        raise TikTokApiError(
            f"TikTok token refresh failed ({err_code}): {err_desc}",
            error_code=err_code,
            http_status=resp.status_code,
            log_id=str(payload.get("log_id") or ""),
        )

    new_refresh = str(payload.get("refresh_token") or refresh_token).strip()
    rotated = bool(new_refresh and new_refresh != refresh_token)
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

    return {
        "access_token": str(payload["access_token"]),
        "refresh_token": new_refresh,
        "refresh_token_rotated": rotated,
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


def _extract_v2_data(resp: Any, action_label: str) -> dict[str, Any]:
    payload = _safe_json(resp)
    err = payload.get("error") or {}
    err_code = str(err.get("code") or ("ok" if resp.status_code < 400 else f"http_{resp.status_code}"))
    if resp.status_code >= 400 or (err_code and err_code != "ok"):
        err_msg = str(err.get("message") or payload.get("message") or resp.text[:240])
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
    return _extract_v2_data(resp, "creator_info/query")


def init_direct_post(
    access_token: str,
    *,
    caption: str,
    source_info: dict[str, Any],
    privacy_level: str = "PUBLIC_TO_EVERYONE",
    cover_timestamp_ms: int = 150,
    is_aigc: bool = True,
    session: requests.Session | Any = requests,
) -> dict[str, Any]:
    """Initialize Mode A Direct Post (`POST /v2/post/publish/video/init/`)."""
    clean_title = str(caption or "").strip()
    if len(clean_title) > 150:
        clean_title = clean_title[:150].rstrip()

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
    return _extract_v2_data(resp, "post/publish/video/init")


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
    return _extract_v2_data(resp, "post/publish/inbox/video/init")


def upload_video_chunks(
    upload_url: str,
    video_path: Path,
    chunks: list[tuple[int, int]],
    video_size: int,
    *,
    session: requests.Session | Any = requests,
) -> None:
    """Upload MP4 binary chunks via `PUT {upload_url}` with exact `Content-Range` headers."""
    if not upload_url:
        raise TikTokApiError("TikTok init response returned empty upload_url", error_code="empty_upload_url")

    with video_path.open("rb") as fh:
        for idx, (start, end) in enumerate(chunks):
            expected_len = end - start + 1
            fh.seek(start)
            chunk_bytes = fh.read(expected_len)
            if len(chunk_bytes) != expected_len:
                raise IOError(f"Short read on chunk {idx}: got {len(chunk_bytes)} bytes, expected {expected_len}")

            resp = session.put(
                upload_url,
                headers={
                    "Content-Type": "video/mp4",
                    "Content-Length": str(expected_len),
                    "Content-Range": f"bytes {start}-{end}/{video_size}",
                },
                data=chunk_bytes,
                timeout=180,
            )
            if resp.status_code not in {200, 201, 206}:
                raise TikTokApiError(
                    f"TikTok binary PUT chunk {idx + 1}/{len(chunks)} failed (HTTP {resp.status_code}): {resp.text[:200]}",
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
        last_data = _extract_v2_data(resp, "post/publish/status/fetch")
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

    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"TikTok video file not found: {video_path}")
    video_size = video_path.stat().st_size
    source_info, chunks = build_source_info(video_size)

    # 2. Refresh OAuth v2 access_token automatically (or use explicit token if no refresh_token)
    creds = resolve_tiktok_credentials(local_env_path)
    granted_scopes: set[str] = set()
    token_rotated = False
    if creds["refresh_token"] and creds["client_key"] and creds["client_secret"]:
        refreshed = refresh_tiktok_access_token(
            creds["client_key"],
            creds["client_secret"],
            creds["refresh_token"],
            session=session,
            local_env_path=local_env_path,
        )
        access_token = refreshed["access_token"]
        token_rotated = bool(refreshed.get("refresh_token_rotated"))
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

    return publish_tiktok_video(
        video_path=mp4_path,
        caption=caption,
        target_url=target_url,
        meta={"title": caption},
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
