#!/usr/bin/env python3
"""Scrub leaked or truncated B2B Art. 41 / EU-Batterieverordnung footers from a live YouTube Short description.

Defaults to Dec 12 household heating Short `HSUZAluYFpQ` (`Heizung für 30 m²`).

Behavior:
- When `--selftest` is passed: runs offline unit tests covering truncated `--- Art. 41 EU-Batterieveror`
  removal, snippet field preservation (`title`, `categoryId`, `tags`, `defaultLanguage`,
  `defaultAudioLanguage`), idempotent no-op when already clean, and `403 insufficientPermissions`
  (`youtube.upload`-only OAuth scope) actionable diagnostics.
- When `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, and `YOUTUBE_REFRESH_TOKEN` are present in
  `os.environ`: refreshes OAuth credentials, fetches `youtube.videos().list(part="snippet,status", id=video_id)`,
  strips any `Art. 41 EU-Batterieveror*` / `EU-Batteriepass` tail via `_sanitize_clean_household_description`,
  and calls `youtube.videos().update(part="snippet", body={"id": video_id, "snippet": updated_snippet})`.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ecoback_shorts.geo_citation_footer import _sanitize_clean_household_description  # noqa: E402

DEFAULT_SCRUB_VIDEO_ID = "HSUZAluYFpQ"
HISTORY_PATH = THIS_DIR / "published_history.json"


def _lookup_guide_url_for_video(video_id: str) -> str | None:
    if not HISTORY_PATH.is_file():
        return None
    try:
        data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
        for rec in data.get("records") or []:
            if isinstance(rec, dict) and rec.get("video_id") == video_id:
                url = str(rec.get("guide_url") or "").strip()
                if url:
                    return url
    except Exception:
        return None
    return None


class _StdlibYoutubeVideosResource:
    """Zero-dependency YouTube Data API v3 `videos()` fallback when `googleapiclient` is absent."""

    def __init__(self, access_token: str) -> None:
        self._access_token = access_token

    def list(self, *, part: str, id: str) -> "_StdlibRequest":
        qs = urllib.parse.urlencode({"part": part, "id": id})
        url = f"https://www.googleapis.com/youtube/v3/videos?{qs}"
        return _StdlibRequest("GET", url, self._access_token)

    def update(self, *, part: str, body: dict[str, Any]) -> "_StdlibRequest":
        qs = urllib.parse.urlencode({"part": part})
        url = f"https://www.googleapis.com/youtube/v3/videos?{qs}"
        return _StdlibRequest("PUT", url, self._access_token, body=body)


class _StdlibRequest:
    def __init__(
        self,
        method: str,
        url: str,
        access_token: str,
        body: dict[str, Any] | None = None,
    ) -> None:
        self._method = method
        self._url = url
        self._access_token = access_token
        self._body = body

    def execute(self) -> dict[str, Any]:
        headers = {
            "Authorization": f"Bearer {self._access_token}",
            "Accept": "application/json",
        }
        data_bytes = None
        if self._body is not None:
            data_bytes = json.dumps(self._body).encode("utf-8")
            headers["Content-Type"] = "application/json; charset=utf-8"
        req = urllib.request.Request(self._url, data=data_bytes, headers=headers, method=self._method)
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            raw = err.read().decode("utf-8", errors="replace") if err.fp else ""
            raise RuntimeError(f"HTTP {err.code}: {raw}") from err


class _StdlibYoutubeClient:
    def __init__(self, access_token: str) -> None:
        self._videos = _StdlibYoutubeVideosResource(access_token)

    def videos(self) -> _StdlibYoutubeVideosResource:
        return self._videos


def has_youtube_oauth_env(environ: dict[str, str] | None = None) -> bool:
    env = environ if environ is not None else os.environ
    return all(
        bool((env.get(k) or "").strip())
        for k in ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")
    )


def build_youtube_service_from_env(environ: dict[str, str] | None = None) -> Any:
    env = environ if environ is not None else os.environ
    client_id = env["YOUTUBE_CLIENT_ID"].strip()
    client_secret = env["YOUTUBE_CLIENT_SECRET"].strip()
    refresh_token = env["YOUTUBE_REFRESH_TOKEN"].strip()

    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        creds = Credentials(
            token=None,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=client_id,
            client_secret=client_secret,
            scopes=None,
        )
        creds.refresh(Request())
        return build("youtube", "v3", credentials=creds)
    except ImportError:
        form = urllib.parse.urlencode(
            {
                "client_id": client_id,
                "client_secret": client_secret,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://oauth2.googleapis.com/token",
            data=form,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            tok = json.loads(resp.read().decode("utf-8"))
        return _StdlibYoutubeClient(str(tok["access_token"]))


def build_updated_snippet(snippet: dict[str, Any], clean_description: str) -> dict[str, Any]:
    """Build YouTube `videos.update(part='snippet')` payload preserving required & optional metadata."""
    updated: dict[str, Any] = {
        "title": str(snippet.get("title") or "")[:100],
        "categoryId": str(snippet.get("categoryId") or "26"),
        "description": clean_description[:5000],
    }
    if "tags" in snippet and isinstance(snippet["tags"], list):
        updated["tags"] = [str(t) for t in snippet["tags"]]
    for lang_key in ("defaultLanguage", "defaultAudioLanguage"):
        if snippet.get(lang_key):
            updated[lang_key] = str(snippet[lang_key])
    return updated


def scrub_video_description(
    video_id: str = DEFAULT_SCRUB_VIDEO_ID,
    *,
    youtube: Any | None = None,
    guide_url: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Fetch `video_id`, scrub any leaked/truncated Art. 41 / EU-Batteriepass tail, and update if changed."""
    vid = (video_id or DEFAULT_SCRUB_VIDEO_ID).strip()
    if not vid:
        raise ValueError("video_id must be non-empty.")

    resolved_guide_url = guide_url or _lookup_guide_url_for_video(vid)
    payload: dict[str, Any] = {}
    if resolved_guide_url:
        payload["calculator_url"] = resolved_guide_url

    if youtube is None:
        if not has_youtube_oauth_env():
            msg = (
                f"[scrub_youtube_short_description] Skipped live API call for {vid}: "
                "YOUTUBE_CLIENT_ID / YOUTUBE_CLIENT_SECRET / YOUTUBE_REFRESH_TOKEN not set in environment. "
                "Trigger `.github/workflows/daily_ecoback_short.yml` with `scrub_video_id="
                f"{vid}` & `scrub_only=true` to execute with repository secrets."
            )
            print(msg)
            return {"video_id": vid, "status": "skipped_missing_credentials", "changed": False}
        youtube = build_youtube_service_from_env()

    try:
        list_resp = youtube.videos().list(part="snippet,status", id=vid).execute()
    except Exception as exc:
        err_text = str(exc)
        if "insufficientPermissions" in err_text or "403" in err_text:
            print(
                f"[scrub_youtube_short_description] ACTION REQUIRED for {vid}: OAuth token returned "
                "403 insufficientPermissions (token likely minted with `youtube.upload`-only scope instead "
                "of `https://www.googleapis.com/auth/youtube` or `youtube.force-ssl`). Re-authorize "
                "YOUTUBE_REFRESH_TOKEN with `youtube.force-ssl` scope or remove the trailing `--- Art. 41` "
                f"line once in YouTube Studio for https://studio.youtube.com/video/{vid}/edit."
            )
            return {
                "video_id": vid,
                "status": "insufficient_permissions_upload_only_scope",
                "changed": False,
                "error": err_text[:300],
            }
        raise

    items = list_resp.get("items") or []
    if not items:
        print(f"[scrub_youtube_short_description] Video {vid} not found in channel videos().list response.")
        return {"video_id": vid, "status": "not_found", "changed": False}

    snippet = dict(items[0].get("snippet") or {})
    original_desc = str(snippet.get("description") or "")
    cleaned_desc = _sanitize_clean_household_description(original_desc, payload)

    if cleaned_desc.strip() == original_desc.strip():
        print(f"[scrub_youtube_short_description] No-op: {vid} description is already clean (0 Art. 41 / EU-Batteriepass lines).")
        return {
            "video_id": vid,
            "status": "already_clean_noop",
            "changed": False,
            "description": original_desc,
        }

    updated_snippet = build_updated_snippet(snippet, cleaned_desc)
    if dry_run:
        print(f"[scrub_youtube_short_description] DRY-RUN {vid}: would scrub {len(original_desc)} -> {len(cleaned_desc)} chars.")
        return {
            "video_id": vid,
            "status": "dry_run_would_update",
            "changed": True,
            "updated_snippet": updated_snippet,
        }

    try:
        youtube.videos().update(
            part="snippet",
            body={"id": vid, "snippet": updated_snippet},
        ).execute()
    except Exception as exc:
        err_text = str(exc)
        if "insufficientPermissions" in err_text or "403" in err_text:
            print(
                f"[scrub_youtube_short_description] ACTION REQUIRED on videos.update({vid}): OAuth token returned "
                "403 insufficientPermissions (`youtube.upload`-only scope cannot read/edit existing video metadata). "
                "Mint YOUTUBE_REFRESH_TOKEN with `https://www.googleapis.com/auth/youtube.force-ssl` or edit "
                f"https://studio.youtube.com/video/{vid}/edit once in YouTube Studio."
            )
            return {
                "video_id": vid,
                "status": "insufficient_permissions_upload_only_scope",
                "changed": False,
                "cleaned_description": cleaned_desc,
                "error": err_text[:300],
            }
        raise

    print(
        f"[scrub_youtube_short_description] SUCCESS: scrubbed {vid} description "
        f"({len(original_desc)} -> {len(cleaned_desc)} chars; title/tags/categoryId/lang preserved)."
    )
    return {
        "video_id": vid,
        "status": "updated",
        "changed": True,
        "updated_snippet": updated_snippet,
    }


def _run_selftest() -> int:
    class _FakeExec:
        def __init__(self, fn):
            self._fn = fn

        def execute(self):
            return self._fn()

    class _FakeVideos:
        def __init__(self, item: dict[str, Any] | None, *, fail_403_on_update: bool = False):
            self.item = item
            self.fail_403_on_update = fail_403_on_update
            self.update_calls: list[dict[str, Any]] = []

        def list(self, *, part: str, id: str):
            assert part == "snippet,status"
            items = [self.item] if self.item and self.item["id"] == id else []
            return _FakeExec(lambda: {"items": items})

        def update(self, *, part: str, body: dict[str, Any]):
            assert part == "snippet"
            if self.fail_403_on_update:
                def _raise():
                    raise RuntimeError("HttpError 403: insufficientPermissions (youtube.upload scope)")
                return _FakeExec(_raise)
            self.update_calls.append(body)
            assert self.item is not None
            self.item["snippet"] = dict(body["snippet"])
            return _FakeExec(lambda: self.item)

    class _FakeYoutube:
        def __init__(self, item: dict[str, Any] | None, *, fail_403_on_update: bool = False):
            self.v = _FakeVideos(item, fail_403_on_update=fail_403_on_update)

        def videos(self):
            return self.v

    clean_body = (
        "📲 Kostenloser Rechner & Check aus diesem Short (ohne Anmeldung): https://getecoback.com/go-youtube\n"
        "📐 Direkter Fachratgeber: https://getecoback.com/guide/heizung-30-qm.html\n\n"
        "Heizung für 30 m² berechnen: Stromkosten & Watt-Richtwert im Altbau."
    )
    polluted_item = {
        "id": "HSUZAluYFpQ",
        "snippet": {
            "title": "Heizung für 30 m² berechnen: Stromkosten & Watt-Falle im Altbau #Shorts",
            "description": f"{clean_body}\n\n--- Art. 41 EU-Batterieveror",
            "categoryId": "26",
            "tags": ["Heizung 30 qm", "Heizkosten sparen", "Shorts"],
            "defaultLanguage": "de",
            "defaultAudioLanguage": "de",
        },
        "status": {"privacyStatus": "public"},
    }

    # 1. Scrubs truncated `--- Art. 41 EU-Batterieveror` tail while preserving all snippet metadata
    yt = _FakeYoutube(polluted_item)
    res1 = scrub_video_description("HSUZAluYFpQ", youtube=yt)
    assert res1["status"] == "updated" and res1["changed"] is True, res1
    assert len(yt.v.update_calls) == 1
    sent_snippet = yt.v.update_calls[0]["snippet"]
    assert sent_snippet["description"] == clean_body, sent_snippet["description"]
    assert "Art. 41" not in sent_snippet["description"]
    assert sent_snippet["title"] == "Heizung für 30 m² berechnen: Stromkosten & Watt-Falle im Altbau #Shorts"
    assert sent_snippet["categoryId"] == "26"
    assert sent_snippet["tags"] == ["Heizung 30 qm", "Heizkosten sparen", "Shorts"]
    assert sent_snippet["defaultLanguage"] == "de"
    assert sent_snippet["defaultAudioLanguage"] == "de"

    # 2. Second call on already-clean video is an idempotent no-op (0 extra videos.update quota calls)
    res2 = scrub_video_description("HSUZAluYFpQ", youtube=yt)
    assert res2["status"] == "already_clean_noop" and res2["changed"] is False, res2
    assert len(yt.v.update_calls) == 1

    # 3. 403 insufficientPermissions (`youtube.upload`-only scope) returns actionable status without crashing
    polluted_403 = {
        "id": "HSUZAluYFpQ",
        "snippet": {
            "title": "Heizung für 30 m² #Shorts",
            "description": f"{clean_body}\n\n--- Art. 41 EU-Batterieverordnung (EU) 2023/1542 ---",
            "categoryId": "26",
        },
    }
    yt_403 = _FakeYoutube(polluted_403, fail_403_on_update=True)
    res3 = scrub_video_description("HSUZAluYFpQ", youtube=yt_403)
    assert res3["status"] == "insufficient_permissions_upload_only_scope" and res3["changed"] is False, res3

    print("PASS scrub_youtube_short_description --selftest (truncated Art. 41 scrub, metadata preservation, idempotency & 403 scope diagnostic)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--video-id",
        default=DEFAULT_SCRUB_VIDEO_ID,
        help=f"YouTube Short video ID to scrub (default: {DEFAULT_SCRUB_VIDEO_ID})",
    )
    parser.add_argument("--dry-run", action="store_true", help="Inspect and compute diff without calling videos.update")
    parser.add_argument("--selftest", action="store_true", help="Run offline unit self-tests and exit 0")
    args = parser.parse_args()

    if args.selftest:
        return _run_selftest()

    result = scrub_video_description(args.video_id, dry_run=args.dry_run)
    print(json.dumps({"video_id": result["video_id"], "status": result["status"], "changed": result["changed"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
