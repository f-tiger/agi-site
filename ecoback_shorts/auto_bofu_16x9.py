#!/usr/bin/env python3
"""Autonomous 16:9 YouTube BOFU Search Video Rotator & Publisher for @ecobackde.

Eliminates manual YouTube Studio / human video packaging dependency:
  1. Deterministically rotates across 6 German BOFU search presets (`TOPIC_PRESETS`),
     prioritizing unpublished high-intent calculators first (`tco_keller_10c`,
     `heizkosten_444_vs_148`, `thermostat_ventil_2027`, `waesche_trockner_entfeuchter_2027`,
     `oekostrom_mieter_2027`, `hub`), then refreshing topics older than 28 days.
  2. Renders real 16:9 Vertex AI Veo 3.1 cinema + 3-scene Playwright live-browser
     calculator walkthroughs with <70-char 10.12x BOFU title, 00:00 Key-Moments chapters,
     0.55s baked Creator-Style cover, and clickable line-1 attribution URL.
  3. Uploads directly via YouTube Data API v3 (`videos.insert`, `youtube.upload` scope),
     persists the live receipt to `data/youtube-bofu-published.json` (which
     `run_daily_short.py` reads automatically to cross-link topic-matched Shorts),
     and pings IndexNow for the target EcoBack calculator URL.

Usage:
  PYTHONPATH=. python3 ecoback_shorts/auto_bofu_16x9.py --selftest
  PYTHONPATH=. python3 ecoback_shorts/auto_bofu_16x9.py --dry-run --offline
  PYTHONPATH=. python3 ecoback_shorts/auto_bofu_16x9.py --out-dir /tmp/ecoback-bofu-16x9
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from ecoback_shorts.build_hub_video import (
    TOPIC_PRESETS,
    build_hub_description,
    build_hub_video,
    upload_hub_video,
)
from ecoback_shorts.run_daily_short import (
    BOFU_PUBLISHED_PATH,
    resolve_topic_matched_bofu_video_id,
)
from tools.fleet.youtube_bofu_packager import audit_youtube_title

REPO_ROOT = Path(__file__).resolve().parent.parent
ECOBACK_INDEXNOW_KEY = "dc2860e32f47689a11c7bc07a21f6ffb"

TOPIC_ROTATION_PRIORITY: tuple[str, ...] = (
    "tco_keller_10c",
    "heizkosten_444_vs_148",
    "thermostat_ventil_2027",
    "waesche_trockner_entfeuchter_2027",
    "oekostrom_mieter_2027",
    "hub",
)


def _parse_iso_utc(raw: str) -> dt.datetime | None:
    s = str(raw or "").strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc)


def load_bofu_ledger(path: Path | None = None) -> dict[str, Any]:
    target = path or BOFU_PUBLISHED_PATH
    if not target.is_file():
        return {"schema_version": 1, "channel": "@ecobackde", "records": []}
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            recs = [r for r in (data.get("records") or []) if isinstance(r, dict)]
            return {
                "schema_version": int(data.get("schema_version") or 1),
                "channel": str(data.get("channel") or "@ecobackde"),
                "records": recs,
            }
    except Exception:
        pass
    return {"schema_version": 1, "channel": "@ecobackde", "records": []}


def save_bofu_ledger(ledger: dict[str, Any], path: Path | None = None) -> None:
    target = path or BOFU_PUBLISHED_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": int(ledger.get("schema_version") or 1),
        "channel": str(ledger.get("channel") or "@ecobackde"),
        "records": [r for r in (ledger.get("records") or []) if isinstance(r, dict)],
    }
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def pick_next_bofu_topic(
    ledger: dict[str, Any],
    *,
    now: dt.datetime | None = None,
    min_refresh_days: int = 28,
) -> str | None:
    """Pick the highest-priority unpublished BOFU preset, or oldest preset >= min_refresh_days."""
    ref_now = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    latest_by_topic: dict[str, dt.datetime] = {}

    for rec in ledger.get("records") or []:
        if not isinstance(rec, dict):
            continue
        t_key = str(rec.get("topic") or "").strip()
        if t_key not in TOPIC_PRESETS:
            continue
        ts = _parse_iso_utc(str(rec.get("published_at") or "")) or dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
        prev = latest_by_topic.get(t_key)
        if prev is None or ts > prev:
            latest_by_topic[t_key] = ts

    for topic in TOPIC_ROTATION_PRIORITY:
        if topic in TOPIC_PRESETS and topic not in latest_by_topic:
            return topic

    if not latest_by_topic:
        return TOPIC_ROTATION_PRIORITY[0]

    oldest_topic, oldest_ts = min(latest_by_topic.items(), key=lambda kv: kv[1])
    age_days = (ref_now - oldest_ts).total_seconds() / 86400.0
    if age_days >= float(min_refresh_days):
        return oldest_topic
    return None


def ping_indexnow_getecoback(urls: list[str], *, timeout: float = 10.0) -> dict[str, Any]:
    clean_urls = sorted({str(u).strip() for u in urls if str(u).strip().startswith("https://getecoback.com/")})
    if not clean_urls:
        return {"pushed": 0, "status": "no_urls"}
    payload = {
        "host": "getecoback.com",
        "key": ECOBACK_INDEXNOW_KEY,
        "keyLocation": f"https://getecoback.com/{ECOBACK_INDEXNOW_KEY}.txt",
        "urlList": clean_urls,
    }
    req = urllib.request.Request(
        "https://api.indexnow.org/indexnow",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": "EcoBack-BOFU-Autopilot/1.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {"pushed": len(clean_urls), "http_status": int(resp.status), "urls": clean_urls}
    except urllib.error.HTTPError as exc:
        return {"pushed": 0, "http_status": int(exc.code), "error": str(exc), "urls": clean_urls}
    except Exception as exc:
        return {"pushed": 0, "http_status": 0, "error": str(exc), "urls": clean_urls}


def run_selftest() -> dict[str, Any]:
    assert set(TOPIC_ROTATION_PRIORITY) == set(TOPIC_PRESETS.keys()), "Rotation priority must cover all TOPIC_PRESETS"
    for topic_key in TOPIC_ROTATION_PRIORITY:
        preset = TOPIC_PRESETS[topic_key]
        audit = audit_youtube_title(str(preset["title"]), fmt="long_form_bofu")
        assert audit["passed"], f"{topic_key} failed BOFU title audit: {audit}"
        assert audit["char_length"] < 70, f"{topic_key} >= 70 chars: {audit}"
        assert audit["estimated_peak_multiplier"] >= 10.0, f"{topic_key} < 10.0x: {audit}"
        desc = build_hub_description([0.0, 13.0, 28.0, 44.0], topic=topic_key)
        assert "\n00:00 " in desc, f"{topic_key} missing 00:00 chapter"
        assert str(preset["primary_url"]) in desc.splitlines()[1], f"{topic_key} missing primary URL on line 2"

    seed_only_hub = {
        "schema_version": 1,
        "channel": "@ecobackde",
        "records": [
            {
                "video_id": "0aa3Vm9vPZg",
                "topic": "hub",
                "target_guide_url": "https://getecoback.com/go.html",
                "published_at": "2026-12-25T15:03:34Z",
            }
        ],
    }
    first_pick = pick_next_bofu_topic(seed_only_hub, now=dt.datetime(2026, 12, 26, tzinfo=dt.timezone.utc))
    assert first_pick == "tco_keller_10c", f"Expected tco_keller_10c first, got {first_pick}"

    # Verify automatic Short -> topic-matched 16:9 BOFU cross-link resolution
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        lp = Path(td) / "bofu.json"
        save_bofu_ledger(
            {
                "schema_version": 1,
                "channel": "@ecobackde",
                "records": [
                    {
                        "video_id": "0aa3Vm9vPZg",
                        "topic": "hub",
                        "target_guide_url": "https://getecoback.com/go.html",
                        "published_at": "2026-12-25T15:03:34Z",
                    },
                    {
                        "video_id": "KellerTco99",
                        "topic": "tco_keller_10c",
                        "target_guide_url": "https://getecoback.com/leaderboard/tco-entfeuchter-2026.html",
                        "published_at": "2026-12-26T07:30:00Z",
                    },
                ],
            },
            lp,
        )
        matched = resolve_topic_matched_bofu_video_id(
            "https://getecoback.com/guide/luftentfeuchter-keller-test.html",
            ledger_path=lp,
        )
        assert matched == "KellerTco99", f"Expected KellerTco99 for Keller guide, got {matched}"
        fallback = resolve_topic_matched_bofu_video_id(
            "https://getecoback.com/guide/kuehlschrank-temperatur-einstellen.html",
            ledger_path=lp,
        )
        assert fallback == "0aa3Vm9vPZg", f"Expected hub 0aa3Vm9vPZg fallback, got {fallback}"

    return {"ok": True, "presets_verified": len(TOPIC_ROTATION_PRIORITY), "next_after_hub": first_pick}


def main() -> None:
    parser = argparse.ArgumentParser(description="Autonomous 16:9 YouTube BOFU Search Video Rotator & Publisher")
    parser.add_argument("--selftest", action="store_true", help="Run deterministic unit/contract assertions and exit")
    parser.add_argument("--ledger", type=Path, default=BOFU_PUBLISHED_PATH)
    parser.add_argument("--out-dir", type=Path, default=Path("/tmp/ecoback-bofu-16x9"))
    parser.add_argument("--topic", choices=["", *sorted(TOPIC_PRESETS)], default="", help="Optional topic override")
    parser.add_argument("--min-refresh-days", type=int, default=28)
    parser.add_argument("--dry-run", action="store_true", help="Render 16:9 BOFU video without uploading to YouTube")
    parser.add_argument("--allow-fallback", action="store_true", help="Allow fallback visuals (dry-run only)")
    parser.add_argument("--offline", action="store_true", help="Offline dry-run without Vertex AI Veo / Playwright")
    args = parser.parse_args()

    if args.selftest:
        res = run_selftest()
        print(json.dumps(res, ensure_ascii=False))
        return

    if args.offline and not args.dry_run:
        raise SystemExit("ERROR: --offline is only permitted with --dry-run")

    ledger = load_bofu_ledger(args.ledger)
    topic = args.topic.strip() if args.topic else pick_next_bofu_topic(ledger, min_refresh_days=args.min_refresh_days)
    if not topic:
        print(
            json.dumps(
                {
                    "status": "SKIP_RECENTLY_PUBLISHED",
                    "reason": f"All {len(TOPIC_ROTATION_PRIORITY)} BOFU presets published within {args.min_refresh_days}d window.",
                    "published_count": len(ledger.get("records") or []),
                },
                ensure_ascii=False,
            )
        )
        return

    allow_fb = bool((args.allow_fallback or args.offline) and args.dry_run)
    meta = build_hub_video(args.out_dir, allow_fallback=allow_fb, offline=bool(args.offline), topic=topic)
    preset = TOPIC_PRESETS[topic]

    if args.dry_run:
        print(
            json.dumps(
                {
                    "status": "DRY_RUN_OK",
                    "topic": topic,
                    "title": meta["title"],
                    "video_path": meta["video_path"],
                    "duration_sec": meta["duration_sec"],
                    "veo_clip_count": meta["veo_clip_count"],
                    "live_browser_scenes": meta["live_browser_scenes"],
                },
                ensure_ascii=False,
            )
        )
        return

    video_id, youtube_url = upload_hub_video(meta)
    published_at = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    record = {
        "video_id": video_id,
        "youtube_url": youtube_url,
        "topic": topic,
        "title": meta["title"],
        "primary_url": str(preset["primary_url"]),
        "target_guide_url": str(preset.get("target_guide_url") or preset["primary_url"]),
        "duration_sec": meta["duration_sec"],
        "veo_clip_count": meta["veo_clip_count"],
        "live_browser_scenes": meta["live_browser_scenes"],
        "published_at": published_at,
    }
    ledger.setdefault("records", []).append(record)
    save_bofu_ledger(ledger, args.ledger)

    indexnow_receipt = ping_indexnow_getecoback(
        [
            str(preset.get("target_guide_url") or ""),
            "https://getecoback.com/go.html",
        ]
    )
    print(
        json.dumps(
            {
                "status": "PUBLISHED_16X9_BOFU",
                "record": record,
                "indexnow": indexnow_receipt,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
