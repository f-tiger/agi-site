"""One-Command Switcher from TikTok Sandbox to Audited Production Credentials.

Once TikTok approves your Production App Review:
  1. Generate your Production OAuth 2.0 authorization URL (`https://getecoback.com/`):
       TIKTOK_PROD_CLIENT_KEY=<prod_key> python3 ecoback_shorts/switch_tiktok_to_production.py --auth-url

  2. Authorize `@ecobackde` in your browser, then run one command to exchange the Production token,
     verify `PUBLIC_TO_EVERYONE` Direct Post eligibility via `/v2/post/publish/creator_info/query/`,
     and atomically overwrite `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, and `TIKTOK_REFRESH_TOKEN`
     in GitHub Actions Secrets (`f-tiger/agi-site`):
       TIKTOK_PROD_CLIENT_KEY=<prod_key> TIKTOK_PROD_CLIENT_SECRET=<prod_secret> \
         python3 ecoback_shorts/switch_tiktok_to_production.py \
         --callback "https://getecoback.com/?code=..."

Security rule: NEVER hardcode credentials in source code or print raw tokens to stdout.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ecoback_shorts.tiktok_api_publisher import (
    DEFAULT_LOCAL_ENV_PATH,
    query_creator_info,
    refresh_tiktok_access_token,
    save_local_tiktok_env,
)
from ecoback_shorts.tiktok_oauth_setup import (
    DEFAULT_REDIRECT_URI,
    DEFAULT_SCOPES,
    DEFAULT_STATE_PATH,
    build_authorization_url,
    exchange_code_for_tokens,
    extract_code_from_callback,
)


def _set_gh_secret(name: str, value: str, repo: str) -> None:
    if not value:
        raise ValueError(f"Refusing to set empty GitHub Secret: {name}")
    proc = subprocess.run(
        ["gh", "secret", "set", name, "-R", repo],
        input=value.encode("utf-8"),
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        stderr = proc.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"Failed setting GitHub Secret {name} on {repo}: {stderr}")


def switch_to_production(
    *,
    prod_client_key: str,
    prod_client_secret: str,
    callback_url_or_code: str = "",
    prod_refresh_token: str = "",
    redirect_uri: str = DEFAULT_REDIRECT_URI,
    repo: str = "f-tiger/agi-site",
    sync_github: bool = True,
    local_env_path: Path = DEFAULT_LOCAL_ENV_PATH,
    session=None,
) -> dict[str, object]:
    """Validate Production credentials + token against TikTok API v2 and switch GitHub Actions Secrets."""
    ck = (prod_client_key or "").strip()
    cs = (prod_client_secret or "").strip()
    if not ck or not cs:
        raise ValueError("Both Production Client Key and Production Client Secret are required")
    if ck.startswith("sb"):
        raise ValueError(
            f"Client Key '{ck[:6]}...' looks like a Sandbox key ('sb*' prefix). Provide your Production Client Key."
        )

    kwargs = {"session": session} if session is not None else {}

    if callback_url_or_code:
        code, _ = extract_code_from_callback(callback_url_or_code, expected_state=None)
        tok = exchange_code_for_tokens(
            client_key=ck,
            client_secret=cs,
            code=code,
            redirect_uri=redirect_uri,
            local_env_path=local_env_path,
            **kwargs,
        )
        access_token = str(tok["access_token"])
        refresh_token = str(tok["refresh_token"])
        granted_scopes = str(tok.get("scope") or "")
        open_id = str(tok.get("open_id") or "")
    elif prod_refresh_token:
        ref = refresh_tiktok_access_token(
            ck,
            cs,
            prod_refresh_token.strip(),
            local_env_path=local_env_path,
            **kwargs,
        )
        access_token = str(ref["access_token"])
        refresh_token = str(ref["refresh_token"])
        granted_scopes = str(ref.get("scope") or "")
        open_id = str(ref.get("open_id") or "")
    else:
        raise ValueError("Provide either --callback 'https://getecoback.com/?code=...' or --refresh-token")

    save_local_tiktok_env(
        {
            "TIKTOK_CLIENT_KEY": ck,
            "TIKTOK_CLIENT_SECRET": cs,
            "TIKTOK_ACCESS_TOKEN": access_token,
            "TIKTOK_REFRESH_TOKEN": refresh_token,
            "TIKTOK_OPEN_ID": open_id,
            "TIKTOK_SCOPES": granted_scopes,
        },
        env_path=local_env_path,
    )

    creator = query_creator_info(access_token, **kwargs)
    privacy_opts = [str(x) for x in (creator.get("privacy_level_options") or [])]

    if sync_github:
        _set_gh_secret("TIKTOK_CLIENT_KEY", ck, repo)
        _set_gh_secret("TIKTOK_CLIENT_SECRET", cs, repo)
        _set_gh_secret("TIKTOK_REFRESH_TOKEN", refresh_token, repo)

    return {
        "environment": "production",
        "creator_username": str(creator.get("creator_username") or ""),
        "creator_nickname": str(creator.get("creator_nickname") or ""),
        "open_id": open_id,
        "granted_scopes": granted_scopes,
        "privacy_level_options": privacy_opts,
        "public_direct_post_ready": "PUBLIC_TO_EVERYONE" in privacy_opts and "video.publish" in granted_scopes,
        "github_secrets_updated": bool(sync_github),
        "repo": repo,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Switch EcoBack TikTok integration from Sandbox to Production")
    parser.add_argument("--client-key", default=os.environ.get("TIKTOK_PROD_CLIENT_KEY", ""), help="Production Client Key")
    parser.add_argument("--client-secret", default=os.environ.get("TIKTOK_PROD_CLIENT_SECRET", ""), help="Production Client Secret")
    parser.add_argument("--redirect-uri", default=DEFAULT_REDIRECT_URI, help="Production Login Kit Redirect URI")
    parser.add_argument("--scopes", default=DEFAULT_SCOPES, help="Comma-separated scopes")
    parser.add_argument("--auth-url", action="store_true", help="Print 1-click Production OAuth URL and exit")
    parser.add_argument("--callback", default="", help="Redirected https://getecoback.com/?code=... URL after Production consent")
    parser.add_argument("--refresh-token", default=os.environ.get("TIKTOK_PROD_REFRESH_TOKEN", ""), help="Existing Production refresh_token")
    parser.add_argument("--repo", default="f-tiger/agi-site", help="Target GitHub repository for gh secret set")
    parser.add_argument("--no-github-sync", action="store_true", help="Only update local .env.tiktok.local without gh secret set")
    args = parser.parse_args()

    if args.auth_url or (not args.callback and not args.refresh_token):
        if not args.client_key:
            parser.error("Pass --client-key <PROD_CLIENT_KEY> (or set TIKTOK_PROD_CLIENT_KEY)")
            return
        if args.client_key.strip().startswith("sb"):
            parser.error("Refusing Sandbox key ('sb*'). Pass your Production Client Key.")
            return
        url, state_rec = build_authorization_url(
            args.client_key,
            redirect_uri=args.redirect_uri,
            scopes=args.scopes,
            state_path=DEFAULT_STATE_PATH,
        )
        print("\n=== Production Step 1: Authorize @ecobackde with your Approved Production App ===")
        print(url)
        print(f"\nRedirect URI : {args.redirect_uri}")
        print(f"Scopes       : {args.scopes}")
        print(f"CSRF State   : {state_rec['state']}")
        print("\n=== Production Step 2: Run switch_tiktok_to_production.py with --callback \"<redirected_url>\" ===")
        return

    report = switch_to_production(
        prod_client_key=args.client_key,
        prod_client_secret=args.client_secret,
        callback_url_or_code=args.callback,
        prod_refresh_token=args.refresh_token,
        redirect_uri=args.redirect_uri,
        repo=args.repo,
        sync_github=not args.no_github_sync,
    )
    print("\n=== TikTok Production Switch Complete ===")
    for k, v in report.items():
        print(f"  {k:26s}: {v}")


if __name__ == "__main__":
    main()
