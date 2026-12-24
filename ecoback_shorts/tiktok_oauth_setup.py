"""One-Command Local TikTok OAuth v2 Authorization & Token Exchange Setup CLI.

Redirect URI: `https://getecoback.com/` (exact match with TikTok for Developers Login Kit Web configuration).

Usage:
  1. Generate & open the 1-click Authorization URL in your local browser (where @ecobackde is logged in):
       TIKTOK_CLIENT_KEY=... python3 ecoback_shorts/tiktok_oauth_setup.py --auth-url

  2. After clicking "Continue / Authorize" on TikTok, your browser redirects to:
       `https://getecoback.com/?code=...&scopes=...&state=...`
     Copy that full browser address bar URL and run:
       TIKTOK_CLIENT_KEY=... TIKTOK_CLIENT_SECRET=... python3 ecoback_shorts/tiktok_oauth_setup.py \
         --exchange "https://getecoback.com/?code=..." --sync-gh-secret

Security rule: NEVER hardcode `TIKTOK_CLIENT_KEY` or `TIKTOK_CLIENT_SECRET` in source code.
Tokens are written only to gitignored `ecoback_shorts/.env.tiktok.local` (`0600`) and optionally
encrypted directly into GitHub Actions Secrets via `gh secret set TIKTOK_REFRESH_TOKEN`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
from urllib.parse import parse_qs, unquote, urlencode, urlparse

try:
    import requests
except ImportError:  # pragma: no cover - injected session used in offline tests
    requests = None  # type: ignore[assignment]

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ecoback_shorts.tiktok_api_publisher import (
    DEFAULT_LOCAL_ENV_PATH,
    OAUTH_TOKEN_URL,
    TikTokApiError,
    publish_tiktok_pack_dir,
    resolve_cloudflare_kv_config,
    resolve_tiktok_credentials,
    resolve_tiktok_publish_mode,
    save_local_tiktok_env,
    write_refresh_token_to_cloudflare_kv,
)

TIKTOK_AUTHORIZE_URL = "https://www.tiktok.com/v2/auth/authorize/"
DEFAULT_REDIRECT_URI = "https://getecoback.com/"
DEFAULT_SCOPES = "user.info.basic,video.publish,video.upload"
DEFAULT_STATE_PATH = Path(__file__).resolve().parent / ".tiktok_oauth_state.json"


def generate_pkce_pair() -> tuple[str, str]:
    """Generate RFC 7636 verifier and TikTok hex-SHA256 challenge (used only when `--pkce` is requested)."""
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~"
    verifier = "".join(secrets.choice(alphabet) for _ in range(64))
    challenge = hashlib.sha256(verifier.encode("ascii")).hexdigest()
    return verifier, challenge


def build_authorization_url(
    client_key: str,
    *,
    redirect_uri: str = DEFAULT_REDIRECT_URI,
    scopes: str = DEFAULT_SCOPES,
    state: str | None = None,
    use_pkce: bool = False,
    state_path: Path | None = DEFAULT_STATE_PATH,
) -> tuple[str, dict[str, str]]:
    """Build the TikTok Login Kit v2 Web authorization URL for `https://getecoback.com/`."""
    clean_key = (client_key or "").strip()
    if not clean_key:
        raise ValueError("Missing TIKTOK_CLIENT_KEY (set in environment or .env.tiktok.local)")

    csrf_state = state or secrets.token_urlsafe(24)
    params: dict[str, str] = {
        "client_key": clean_key,
        "response_type": "code",
        "scope": scopes,
        "redirect_uri": redirect_uri,
        "state": csrf_state,
    }
    state_record: dict[str, str] = {
        "state": csrf_state,
        "redirect_uri": redirect_uri,
        "scopes": scopes,
    }
    if use_pkce:
        verifier, challenge = generate_pkce_pair()
        params["code_challenge"] = challenge
        params["code_challenge_method"] = "S256"
        state_record["code_verifier"] = verifier

    if state_path is not None:
        state_path.write_text(json.dumps(state_record, indent=2) + "\n", encoding="utf-8")
        try:
            os.chmod(state_path, 0o600)
        except OSError:
            pass

    return f"{TIKTOK_AUTHORIZE_URL}?{urlencode(params)}", state_record


def extract_code_from_callback(
    callback_url_or_code: str,
    *,
    expected_state: str | None = None,
) -> tuple[str, str | None]:
    """Extract and URL-decode `code` from a full `https://getecoback.com/?code=...` callback URL or raw code."""
    raw = (callback_url_or_code or "").strip()
    if not raw:
        raise ValueError("Empty callback URL or authorization code")

    if raw.startswith("http://") or raw.startswith("https://") or ("code=" in raw and "?" in raw):
        parsed = urlparse(raw)
        qs = parse_qs(parsed.query)
        if qs.get("error"):
            err = qs["error"][0]
            desc = (qs.get("error_description") or [""])[0]
            raise ValueError(f"TikTok authorization callback returned error '{err}': {desc}")
        codes = qs.get("code") or []
        if not codes or not codes[0].strip():
            raise ValueError(f"No `code=` parameter found in callback URL: {raw}")
        returned_state = (qs.get("state") or [None])[0]
        if expected_state and returned_state and returned_state != expected_state:
            raise ValueError("CSRF state mismatch between generated auth URL and callback URL")
        # `parse_qs` already URL-decodes once; guard against double-encoded `%2A` if user copied encoded query
        code_val = codes[0].strip()
        if "%" in code_val:
            code_val = unquote(code_val)
        return code_val, returned_state

    # Bare authorization code pasted directly
    return unquote(raw), None


def exchange_code_for_tokens(
    *,
    client_key: str,
    client_secret: str,
    code: str,
    redirect_uri: str = DEFAULT_REDIRECT_URI,
    code_verifier: str | None = None,
    session: requests.Session | object = requests,
    local_env_path: Path | None = DEFAULT_LOCAL_ENV_PATH,
) -> dict[str, object]:
    """Exchange URL-decoded authorization `code` for 24h `access_token` + 365d `refresh_token`."""
    if not (client_key and client_secret and code):
        raise ValueError("client_key, client_secret, and code are all required for token exchange")

    form_data: dict[str, str] = {
        "client_key": client_key.strip(),
        "client_secret": client_secret.strip(),
        "code": code.strip(),
        "grant_type": "authorization_code",
        "redirect_uri": redirect_uri,
    }
    if code_verifier:
        form_data["code_verifier"] = code_verifier

    http_session = session if session is not None else requests
    if http_session is None:
        raise RuntimeError("Missing 'requests' dependency; pass an HTTP session or install requests")
    resp = http_session.post(  # type: ignore[attr-defined]
        OAUTH_TOKEN_URL,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Cache-Control": "no-cache",
        },
        data=form_data,
        timeout=30,
    )
    try:
        payload = resp.json()
    except Exception:
        payload = {}

    if resp.status_code >= 400 or payload.get("error") or not payload.get("access_token"):
        err_code = str(payload.get("error") or f"http_{resp.status_code}")
        err_desc = str(payload.get("error_description") or payload.get("message") or resp.text[:240])
        raise TikTokApiError(
            f"TikTok code->token exchange failed ({err_code}): {err_desc}",
            error_code=err_code,
            http_status=resp.status_code,
            log_id=str(payload.get("log_id") or ""),
        )

    if local_env_path is not None:
        save_local_tiktok_env(
            {
                "TIKTOK_CLIENT_KEY": client_key.strip(),
                "TIKTOK_CLIENT_SECRET": client_secret.strip(),
                "TIKTOK_ACCESS_TOKEN": str(payload["access_token"]),
                "TIKTOK_REFRESH_TOKEN": str(payload.get("refresh_token") or ""),
                "TIKTOK_OPEN_ID": str(payload.get("open_id") or ""),
                "TIKTOK_SCOPES": str(payload.get("scope") or ""),
            },
            env_path=local_env_path,
        )

    return {
        "open_id": str(payload.get("open_id") or ""),
        "scope": str(payload.get("scope") or ""),
        "access_token": str(payload["access_token"]),
        "refresh_token": str(payload.get("refresh_token") or ""),
        "expires_in": int(payload.get("expires_in") or 86400),
        "refresh_expires_in": int(payload.get("refresh_expires_in") or 31536000),
        "token_type": str(payload.get("token_type") or "Bearer"),
    }


def sync_secret_to_github(
    secret_name: str,
    secret_value: str,
    repo: str = "f-tiger/agi-site",
    *,
    run_fn=subprocess.run,
) -> bool:
    """Encrypt a single secret directly into GitHub Actions Secrets via stdin (`gh secret set`)."""
    name = str(secret_name or "").strip()
    val = str(secret_value or "").strip()
    if not name or not val:
        return False
    proc = run_fn(
        ["gh", "secret", "set", name, "-R", repo],
        input=val.encode("utf-8"),
        capture_output=True,
        check=False,
    )
    return getattr(proc, "returncode", 1) == 0


def sync_refresh_token_to_github_secret(refresh_token: str, repo: str = "f-tiger/agi-site") -> bool:
    """Encrypt `TIKTOK_REFRESH_TOKEN` directly into GitHub Actions Secrets via stdin (`gh secret set`)."""
    return sync_secret_to_github("TIKTOK_REFRESH_TOKEN", refresh_token, repo=repo)


def _mask(token: str) -> str:
    if len(token) <= 10:
        return "***"
    return f"{token[:6]}...{token[-4:]}"


def main() -> None:
    parser = argparse.ArgumentParser(description="EcoBack TikTok OAuth v2 One-Click Setup (Redirect URI: https://getecoback.com/)")
    parser.add_argument("--redirect-uri", default=DEFAULT_REDIRECT_URI, help="Registered Login Kit Redirect URI")
    parser.add_argument("--scopes", default=DEFAULT_SCOPES, help="Comma-separated TikTok scopes")
    parser.add_argument("--pkce", action="store_true", help="Include PKCE code_challenge (only for Desktop/Mobile platform)")
    parser.add_argument("--auth-url", action="store_true", help="Print the 1-click authorization URL and exit")
    parser.add_argument("--exchange", type=str, default="", help="Paste redirected https://getecoback.com/?code=... URL or raw code")
    parser.add_argument("--no-state-check", action="store_true", help="Skip local state file match when exchanging code")
    parser.add_argument("--sync-gh-secret", action="store_true", help="Save TIKTOK_REFRESH_TOKEN to GitHub Actions Secrets")
    parser.add_argument(
        "--sync-all-gh-secrets",
        action="store_true",
        help="Save TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, and TIKTOK_REFRESH_TOKEN to GitHub Actions Secrets",
    )
    parser.add_argument(
        "--sync-kv",
        action="store_true",
        help="Seed TIKTOK_REFRESH_TOKEN into Cloudflare Workers KV (requires CLOUDFLARE_* env vars)",
    )
    parser.add_argument("--repo", default="f-tiger/agi-site", help="GitHub owner/repo for --sync-gh-secret")
    parser.add_argument("--test-pack", type=Path, help="Immediately test-upload an exported tiktok_pack/ directory after auth")
    parser.add_argument(
        "--mode",
        choices=("auto", "direct_post", "inbox"),
        default=resolve_tiktok_publish_mode(default="inbox"),
        help="Publish mode for --test-pack (default: TIKTOK_PUBLISH_MODE or inbox)",
    )
    parser.add_argument("--allow-self-only", action="store_true", help="Allow SELF_ONLY Direct Post fallback during test upload")
    args = parser.parse_args()

    creds = resolve_tiktok_credentials(DEFAULT_LOCAL_ENV_PATH, prefer_kv=False)
    client_key = creds["client_key"]
    client_secret = creds["client_secret"]

    if args.auth_url or not args.exchange:
        auth_url, state_rec = build_authorization_url(
            client_key,
            redirect_uri=args.redirect_uri,
            scopes=args.scopes,
            use_pkce=args.pkce,
            state_path=DEFAULT_STATE_PATH,
        )
        print("\n=== Step 1: Open this TikTok OAuth URL in your local browser (@ecobackde) ===")
        print(auth_url)
        print(f"\nRedirect URI : {args.redirect_uri}")
        print(f"Scopes       : {args.scopes}")
        print(f"CSRF State   : {state_rec['state']}")
        if args.auth_url:
            return

        print("\n=== Step 2: Authorize in browser, then paste the redirected https://getecoback.com/?code=... URL below ===")
        pasted = input("Callback URL (or code): ").strip()
        if not pasted:
            print("Aborted (empty input).")
            return
        args.exchange = pasted

    saved_state: dict[str, str] = {}
    if DEFAULT_STATE_PATH.exists():
        try:
            saved_state = json.loads(DEFAULT_STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            saved_state = {}

    expected_state = None if args.no_state_check else saved_state.get("state")
    code, _ = extract_code_from_callback(args.exchange, expected_state=expected_state)
    tokens = exchange_code_for_tokens(
        client_key=client_key,
        client_secret=client_secret,
        code=code,
        redirect_uri=args.redirect_uri,
        code_verifier=saved_state.get("code_verifier"),
        local_env_path=DEFAULT_LOCAL_ENV_PATH,
    )

    print("\n=== TikTok OAuth v2 Token Exchange Succeeded ===")
    print(f"open_id            : {tokens['open_id']}")
    print(f"granted scopes     : {tokens['scope']}")
    print(f"access_token (24h) : {_mask(str(tokens['access_token']))}")
    print(f"refresh_token(365d): {_mask(str(tokens['refresh_token']))}")
    print(f"saved local env    : {DEFAULT_LOCAL_ENV_PATH} (gitignored, chmod 600)")

    if args.sync_all_gh_secrets:
        for sec_name, sec_val in (
            ("TIKTOK_CLIENT_KEY", client_key),
            ("TIKTOK_CLIENT_SECRET", client_secret),
            ("TIKTOK_REFRESH_TOKEN", str(tokens["refresh_token"])),
        ):
            ok = sync_secret_to_github(sec_name, sec_val, repo=args.repo)
            print(f"GitHub Secret sync : {sec_name} {'updated on ' + args.repo if ok else 'FAILED (check gh auth)'}")
    elif args.sync_gh_secret:
        ok = sync_refresh_token_to_github_secret(str(tokens["refresh_token"]), repo=args.repo)
        print(f"GitHub Secret sync : {'TIKTOK_REFRESH_TOKEN updated on ' + args.repo if ok else 'FAILED (check gh auth)'}")

    kv_cfg = resolve_cloudflare_kv_config()
    if args.sync_kv or kv_cfg is not None:
        kv_res = write_refresh_token_to_cloudflare_kv(str(tokens["refresh_token"]), kv_config=kv_cfg)
        print(
            f"Cloudflare KV sync : {'tiktok_refresh_token updated' if kv_res.get('synced') else 'SKIPPED/FAILED (' + str(kv_res.get('reason')) + ')'}"
        )

    if args.test_pack:
        print(f"\n=== Running immediate API test publish (mode={args.mode}) from {args.test_pack} ===")
        pub_res = publish_tiktok_pack_dir(
            args.test_pack,
            mode=args.mode,
            allow_self_only_fallback=args.allow_self_only,
            local_env_path=DEFAULT_LOCAL_ENV_PATH,
        )
        print(json.dumps(pub_res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
