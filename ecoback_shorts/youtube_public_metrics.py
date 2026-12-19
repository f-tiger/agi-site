#!/usr/bin/env python3
"""Zero-Token Public YouTube Shorts Metrics Collector & Empirical Weight Engine.

Fetches public view/like telemetry for @ecobackde Shorts without requiring
`youtube.force-ssl` OAuth or YouTube Data API quota:
  1. Primary source: Official public YouTube Atom XML feed
     (`https://www.youtube.com/feeds/videos.xml?channel_id=UC70t_u8LLm_hFxkrjSaS4QQ`),
     returning exact `views` and `likes` (`media:starRating`) for the latest 15 public uploads.
  2. Fallback source: Public watch page (`https://www.youtube.com/watch?v=<id>`) for older
     video IDs recorded in `ecoback_shorts/published_history.json`, distinguishing live
     `viewCount` integers from `Video unavailable` / private entries.

Outputs `data/ecoback-shorts-metrics.json` with:
  - Per-video live metrics joined with `published_history.json` (`guide_url`, `topic_domain`)
  - Channel-wide `top_winners` ranked by real views (consumed by `build_go_hub.py` to auto-pin)
  - Bounded `domain_stats[*].score_delta` in `[-3, +4]` (consumed by `run_daily_short.py`)

Usage:
  python3 ecoback_shorts/youtube_public_metrics.py --selftest
  python3 ecoback_shorts/youtube_public_metrics.py --write
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import statistics
import sys
import time
from typing import Any, Callable
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parent
HISTORY_PATH = THIS_DIR / "published_history.json"
OUT_PATH = REPO_ROOT / "data" / "ecoback-shorts-metrics.json"

DEFAULT_CHANNEL_ID = "UC70t_u8LLm_hFxkrjSaS4QQ"
DEFAULT_CHANNEL_HANDLE = "@ecobackde"
RSS_URL_TEMPLATE = "https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
WATCH_URL_TEMPLATE = "https://www.youtube.com/watch?v={video_id}"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)
ATOM_ACCEPT_HEADER = "application/atom+xml, application/xml, text/xml;q=0.9, */*;q=0.8"

# Bounded empirical topic-domain adjustment range (never overrides diversity cooldowns)
MIN_DOMAIN_DELTA = -3
MAX_DOMAIN_DELTA = 4


def _classify_domain_fallback(guide_url: str, title: str = "") -> str:
    """Lightweight mirror of run_daily_short.classify_topic_domain without heavy imports."""
    blob = f"{guide_url} {title}".lower()
    if any(k in blob for k in ("thermostat", "heizkoerper", "heizkörper", "ventil", "hydraulisch")):
        return "radiator_thermostat"
    if any(k in blob for k in ("klima", "btu", "hitze", "sommer", "portasplit", "pinguino", "chillflex")):
        return "cooling_summer"
    if any(k in blob for k in ("waesche", "wäsche", "trockner", "entfeucht", "keller", "wohnmobil", "camper")):
        return "laundry_dehumidifier"
    if any(k in blob for k in ("lueften", "lüften", "fenster", "schimmel", "feucht", "taupunkt", "hygrometer")):
        return "ventilation_mold"
    if any(k in blob for k in ("heiz", "infrarot", "radiator", "konvektor", "heizdecke", "fusswaermer", "fußwärmer")):
        return "electric_spot_heating"
    return "power_tariff_water"


def _parse_iso(raw: Any) -> dt.datetime | None:
    if not raw or not isinstance(raw, str):
        return None
    try:
        return dt.datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
    except ValueError:
        return None


def parse_channel_rss_xml(xml_text: str) -> dict[str, dict[str, Any]]:
    """Parse official YouTube Atom XML feed into {video_id: metric_dict}."""
    results: dict[str, dict[str, Any]] = {}
    if not xml_text or not xml_text.strip():
        return results
    root = ET.fromstring(xml_text)
    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "yt": "http://www.youtube.com/xml/schemas/2015",
        "media": "http://search.yahoo.com/mrss/",
    }
    for entry in root.findall("atom:entry", ns):
        vid_el = entry.find("yt:videoId", ns)
        if vid_el is None or not (vid_el.text or "").strip():
            continue
        vid = vid_el.text.strip()
        title_el = entry.find("atom:title", ns)
        pub_el = entry.find("atom:published", ns)
        upd_el = entry.find("atom:updated", ns)
        stats_el = entry.find("media:group/media:community/media:statistics", ns)
        rating_el = entry.find("media:group/media:community/media:starRating", ns)

        views: int | None = None
        if stats_el is not None and stats_el.attrib.get("views") is not None:
            try:
                views = int(stats_el.attrib["views"])
            except ValueError:
                views = None

        likes: int | None = None
        if rating_el is not None and rating_el.attrib.get("count") is not None:
            try:
                likes = int(rating_el.attrib["count"])
            except ValueError:
                likes = None

        results[vid] = {
            "video_id": vid,
            "youtube_url": f"https://www.youtube.com/shorts/{vid}",
            "rss_title": (title_el.text or "").strip() if title_el is not None else "",
            "rss_published_at": (pub_el.text or "").strip() if pub_el is not None else "",
            "rss_updated_at": (upd_el.text or "").strip() if upd_el is not None else "",
            "views": views,
            "likes": likes,
            "status": "live",
            "source": "youtube_atom_rss",
        }
    return results


def parse_watch_page_metrics(html_text: str, video_id: str) -> dict[str, Any]:
    """Parse public watch-page HTML for viewCount or unavailable status."""
    if not html_text:
        return {
            "video_id": video_id,
            "youtube_url": f"https://www.youtube.com/shorts/{video_id}",
            "views": None,
            "likes": None,
            "status": "fetch_empty",
            "source": "youtube_watch_html",
        }

    m_vc = re.search(r'"viewCount":"(\d+)"', html_text)
    if not m_vc:
        m_vc = re.search(r'itemprop="interactionCount"\s+content="(\d+)"', html_text)

    if m_vc:
        views = int(m_vc.group(1))
        return {
            "video_id": video_id,
            "youtube_url": f"https://www.youtube.com/shorts/{video_id}",
            "views": views,
            "likes": None,
            "status": "live",
            "source": "youtube_watch_html",
        }

    if re.search(r'"playabilityStatus":\{"status":"ERROR"|"reason":"Video unavailable"', html_text):
        return {
            "video_id": video_id,
            "youtube_url": f"https://www.youtube.com/shorts/{video_id}",
            "views": None,
            "likes": None,
            "status": "unavailable",
            "source": "youtube_watch_html",
        }

    return {
        "video_id": video_id,
        "youtube_url": f"https://www.youtube.com/shorts/{video_id}",
        "views": None,
        "likes": None,
        "status": "unknown",
        "source": "youtube_watch_html",
    }


def _build_request_headers(url: str = "") -> dict[str, str]:
    is_feed = "/feeds/videos.xml" in str(url) or str(url).endswith(".xml")
    return {
        "User-Agent": USER_AGENT,
        "Accept": (
            ATOM_ACCEPT_HEADER
            if is_feed
            else "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
        ),
        "Accept-Language": "de-DE,de;q=0.9,en-US;q=0.8,en;q=0.7",
        "Cache-Control": "no-cache",
    }


def _default_fetch(url: str, timeout: float = 12.0) -> str:
    req = urllib.request.Request(url, headers=_build_request_headers(url))
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def compute_empirical_metrics_doc(
    *,
    now: dt.datetime,
    history_records: list[dict[str, Any]],
    rss_by_id: dict[str, dict[str, Any]],
    watch_by_id: dict[str, dict[str, Any]],
    previous_doc: dict[str, Any] | None = None,
    channel_id: str = DEFAULT_CHANNEL_ID,
) -> dict[str, Any]:
    """Combine live RSS/watch stats with published_history.json into empirical CRO weights."""
    now_iso = now.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    prev_videos = {
        str(v.get("video_id") or ""): v
        for v in ((previous_doc or {}).get("videos") or [])
        if isinstance(v, dict) and v.get("video_id")
    }

    videos: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for rec in history_records:
        if not isinstance(rec, dict):
            continue
        vid = str(rec.get("video_id") or "").strip()
        if not vid or vid in seen_ids:
            continue
        seen_ids.add(vid)

        guide_url = str(rec.get("guide_url") or "").strip()
        guide_path = urllib.parse.urlsplit(guide_url).path if guide_url else ""
        title = str(rec.get("title") or "").strip()
        domain = str(rec.get("topic_domain") or "").strip() or _classify_domain_fallback(guide_url, title)
        pub_at = str(rec.get("published_at") or "").strip()

        live_row = rss_by_id.get(vid) or watch_by_id.get(vid)
        prev_row = prev_videos.get(vid) or {}
        if live_row and live_row.get("status") in ("live", "unavailable"):
            status = str(live_row["status"])
            views = live_row.get("views")
            likes = live_row.get("likes")
            source = str(live_row.get("source") or "youtube_public")
            if likes is None and isinstance(prev_row.get("likes"), int):
                likes = prev_row["likes"]
        elif isinstance(prev_row.get("views"), int):
            # Keep-last-good on transient fetch failure
            status = str(prev_row.get("status") or "live")
            views = prev_row.get("views")
            likes = prev_row.get("likes")
            source = "keep_last_good"
        else:
            status = str((live_row or {}).get("status") or "unknown")
            views = (live_row or {}).get("views")
            likes = (live_row or {}).get("likes")
            source = str((live_row or {}).get("source") or "unmeasured")

        pub_dt = _parse_iso(pub_at)
        age_hours = max(1.0, (now - pub_dt).total_seconds() / 3600.0) if pub_dt else None
        views_per_day = round(views / max(age_hours / 24.0, 0.25), 1) if (isinstance(views, int) and age_hours) else None

        videos.append(
            {
                "video_id": vid,
                "youtube_url": f"https://www.youtube.com/shorts/{vid}",
                "guide_url": guide_url,
                "guide_path": guide_path,
                "title": title or str((live_row or {}).get("rss_title") or ""),
                "topic_domain": domain,
                "title_formula": str(rec.get("title_formula") or ""),
                "format_name": str(rec.get("format_name") or ""),
                "published_at": pub_at,
                "status": status,
                "views": views,
                "likes": likes,
                "views_per_day": views_per_day,
                "source": source,
            }
        )

    # Also capture recent public channel videos present in RSS even if pre-history (read-only visibility)
    extra_rss_videos: list[dict[str, Any]] = []
    for vid, r in rss_by_id.items():
        if vid in seen_ids:
            continue
        extra_rss_videos.append(
            {
                "video_id": vid,
                "youtube_url": r["youtube_url"],
                "title": r.get("rss_title") or "",
                "published_at": r.get("rss_published_at") or "",
                "views": r.get("views"),
                "likes": r.get("likes"),
                "status": "live",
                "source": "youtube_atom_rss_untracked",
            }
        )

    live_videos = [v for v in videos if v.get("status") == "live" and isinstance(v.get("views"), int)]
    unavailable_videos = [v for v in videos if v.get("status") == "unavailable"]
    view_values = [int(v["views"]) for v in live_videos]
    median_views = round(float(statistics.median(view_values)), 1) if view_values else 0.0
    total_views = sum(view_values)

    ranked_winners = sorted(
        live_videos,
        key=lambda v: (-int(v["views"]), -(int(v.get("likes") or 0)), str(v.get("published_at") or "")),
    )
    top_winners = [
        {
            "rank": idx + 1,
            "video_id": v["video_id"],
            "youtube_url": v["youtube_url"],
            "guide_url": v["guide_url"],
            "guide_path": v["guide_path"],
            "title": v["title"],
            "topic_domain": v["topic_domain"],
            "views": v["views"],
            "likes": v["likes"],
            "views_per_day": v["views_per_day"],
            "published_at": v["published_at"],
        }
        for idx, v in enumerate(ranked_winners[:5])
    ]

    # Compute bounded per-domain empirical score delta in [-3, +4]
    by_domain: dict[str, list[dict[str, Any]]] = {}
    for v in live_videos:
        dom = str(v.get("topic_domain") or "")
        if dom:
            by_domain.setdefault(dom, []).append(v)

    domain_stats: dict[str, dict[str, Any]] = {}
    for dom, items in sorted(by_domain.items()):
        dom_views = [int(x["views"]) for x in items]
        avg_v = round(sum(dom_views) / len(dom_views), 1)
        max_v = max(dom_views)
        delta = 0
        if median_views > 0:
            ratio = avg_v / median_views
            if ratio >= 1.75 or max_v >= max(400, int(median_views * 3)):
                delta = 3
            elif ratio >= 1.25:
                delta = 2
            elif ratio >= 1.05:
                delta = 1
            elif ratio <= 0.45:
                delta = -2
            elif ratio <= 0.75:
                delta = -1
            delta = max(MIN_DOMAIN_DELTA, min(MAX_DOMAIN_DELTA, delta))
        domain_stats[dom] = {
            "live_count": len(items),
            "avg_views": avg_v,
            "max_views": max_v,
            "ratio_vs_median": round(avg_v / median_views, 2) if median_views > 0 else 1.0,
            "score_delta": delta,
        }

    guide_stats = {
        v["guide_path"]: {
            "video_id": v["video_id"],
            "views": v["views"],
            "likes": v["likes"],
            "status": v["status"],
            "published_at": v["published_at"],
        }
        for v in videos
        if v.get("guide_path")
    }

    return {
        "schema_version": 1,
        "generated_at": now_iso,
        "collection_mode": "zero_token_public_rss_and_watch",
        "channel_id": channel_id,
        "channel_handle": DEFAULT_CHANNEL_HANDLE,
        "summary": {
            "tracked_history_count": len(videos),
            "live_video_count": len(live_videos),
            "unavailable_video_count": len(unavailable_videos),
            "total_views_tracked": total_views,
            "median_views": median_views,
            "top_winner_video_id": top_winners[0]["video_id"] if top_winners else "",
            "top_winner_views": top_winners[0]["views"] if top_winners else 0,
            "top_winner_guide_path": top_winners[0]["guide_path"] if top_winners else "",
            "rss_entries_fetched": len(rss_by_id),
        },
        "top_winners": top_winners,
        "domain_stats": domain_stats,
        "guide_stats": guide_stats,
        "videos": videos,
        "untracked_rss_videos": extra_rss_videos,
    }


def collect_live_metrics(
    *,
    channel_id: str = DEFAULT_CHANNEL_ID,
    history_path: Path = HISTORY_PATH,
    previous_path: Path = OUT_PATH,
    fetch_fn: Callable[[str], str] = _default_fetch,
    sleep_sec: float = 0.15,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    now_dt = now or dt.datetime.now(dt.timezone.utc)
    history = json.loads(history_path.read_text(encoding="utf-8")) if history_path.is_file() else {}
    records = [r for r in (history.get("records") or []) if isinstance(r, dict)]
    previous_doc = None
    if previous_path.is_file():
        try:
            previous_doc = json.loads(previous_path.read_text(encoding="utf-8"))
        except Exception:
            previous_doc = None

    rss_by_id: dict[str, dict[str, Any]] = {}
    try:
        rss_xml = fetch_fn(RSS_URL_TEMPLATE.format(channel_id=channel_id))
        rss_by_id = parse_channel_rss_xml(rss_xml)
    except Exception as exc:
        print(f"[youtube_public_metrics] RSS fetch non-fatal warning: {exc}", file=sys.stderr)

    # Only probe watch pages for history video IDs not covered by the 15-entry Atom RSS feed
    watch_by_id: dict[str, dict[str, Any]] = {}
    for rec in records:
        vid = str(rec.get("video_id") or "").strip()
        if not vid or vid in rss_by_id or vid in watch_by_id:
            continue
        try:
            html = fetch_fn(WATCH_URL_TEMPLATE.format(video_id=vid))
            watch_by_id[vid] = parse_watch_page_metrics(html, vid)
        except Exception:
            watch_by_id[vid] = {
                "video_id": vid,
                "youtube_url": f"https://www.youtube.com/shorts/{vid}",
                "views": None,
                "likes": None,
                "status": "fetch_error",
                "source": "youtube_watch_html",
            }
        if sleep_sec > 0:
            time.sleep(sleep_sec)

    return compute_empirical_metrics_doc(
        now=now_dt,
        history_records=records,
        rss_by_id=rss_by_id,
        watch_by_id=watch_by_id,
        previous_doc=previous_doc,
        channel_id=channel_id,
    )


def load_domain_score_deltas(metrics_path: Path = OUT_PATH) -> dict[str, int]:
    """Read bounded empirical domain score deltas safely (empty dict if missing/invalid)."""
    if not metrics_path.is_file():
        return {}
    try:
        doc = json.loads(metrics_path.read_text(encoding="utf-8"))
        stats = doc.get("domain_stats") or {}
        out: dict[str, int] = {}
        for dom, row in stats.items():
            if isinstance(row, dict) and isinstance(row.get("score_delta"), int):
                out[str(dom)] = max(MIN_DOMAIN_DELTA, min(MAX_DOMAIN_DELTA, int(row["score_delta"])))
        return out
    except Exception:
        return {}


def selftest() -> int:
    sample_rss = """<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns:yt="http://www.youtube.com/xml/schemas/2015"
          xmlns:media="http://search.yahoo.com/mrss/"
          xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <yt:videoId>vidWinner</yt:videoId>
        <title>Heizlüfter vs Klima: 444 € vs 148 € #Shorts</title>
        <published>2026-12-17T17:00:00+00:00</published>
        <updated>2026-12-18T10:00:00+00:00</updated>
        <media:group>
          <media:community>
            <media:starRating count="4" average="5.00" min="1" max="5"/>
            <media:statistics views="645"/>
          </media:community>
        </media:group>
      </entry>
      <entry>
        <yt:videoId>vidMicro</yt:videoId>
        <title>Lichterkette Stromkosten #Shorts</title>
        <published>2026-12-15T17:00:00+00:00</published>
        <media:group>
          <media:community>
            <media:starRating count="0" average="0.00" min="1" max="5"/>
            <media:statistics views="18"/>
          </media:community>
        </media:group>
      </entry>
      <entry>
        <yt:videoId>vidMid</yt:videoId>
        <title>Luftentfeuchter 10 qm #Shorts</title>
        <published>2026-12-16T17:00:00+00:00</published>
        <media:group>
          <media:community>
            <media:starRating count="1" average="5.00" min="1" max="5"/>
            <media:statistics views="106"/>
          </media:community>
        </media:group>
      </entry>
    </feed>"""

    rss = parse_channel_rss_xml(sample_rss)
    assert len(rss) == 3, rss
    assert rss["vidWinner"]["views"] == 645 and rss["vidWinner"]["likes"] == 4
    assert rss["vidMicro"]["views"] == 18

    live_watch = parse_watch_page_metrics('{"viewCount":"385"}', "vidOlder")
    assert live_watch["status"] == "live" and live_watch["views"] == 385

    dead_watch = parse_watch_page_metrics('{"playabilityStatus":{"status":"ERROR","reason":"Video unavailable"}}', "vidDead")
    assert dead_watch["status"] == "unavailable" and dead_watch["views"] is None

    now = dt.datetime(2026, 12, 18, 16, 0, tzinfo=dt.timezone.utc)
    hist = [
        {
            "video_id": "vidDead",
            "guide_url": "https://getecoback.com/guide/old-deleted.html",
            "title": "Deleted Short",
            "topic_domain": "ventilation_mold",
            "published_at": "2026-12-07T17:00:00+00:00",
        },
        {
            "video_id": "vidMicro",
            "guide_url": "https://getecoback.com/guide/lichterkette-stromkosten.html",
            "title": "Lichterkette",
            "topic_domain": "power_tariff_water",
            "published_at": "2026-12-15T17:00:00+00:00",
        },
        {
            "video_id": "vidMid",
            "guide_url": "https://getecoback.com/guide/luftentfeuchter-10-qm.html",
            "title": "Luftentfeuchter 10 qm",
            "topic_domain": "laundry_dehumidifier",
            "published_at": "2026-12-16T17:00:00+00:00",
        },
        {
            "video_id": "vidWinner",
            "guide_url": "https://getecoback.com/guide/heizkosten-vergleich-rechner.html",
            "title": "Heizlüfter vs Klima",
            "topic_domain": "electric_spot_heating",
            "published_at": "2026-12-17T17:00:00+00:00",
        },
    ]

    doc = compute_empirical_metrics_doc(
        now=now,
        history_records=hist,
        rss_by_id=rss,
        watch_by_id={"vidDead": dead_watch},
    )
    assert doc["summary"]["live_video_count"] == 3
    assert doc["summary"]["unavailable_video_count"] == 1
    assert doc["summary"]["top_winner_video_id"] == "vidWinner"
    assert doc["summary"]["top_winner_views"] == 645
    assert doc["domain_stats"]["electric_spot_heating"]["score_delta"] > 0
    assert doc["domain_stats"]["power_tariff_water"]["score_delta"] < 0
    for d in doc["domain_stats"].values():
        assert MIN_DOMAIN_DELTA <= d["score_delta"] <= MAX_DOMAIN_DELTA

    # Keep-last-good check when live fetch fails
    outage_doc = compute_empirical_metrics_doc(
        now=now,
        history_records=hist,
        rss_by_id={},
        watch_by_id={},
        previous_doc=doc,
    )
    assert outage_doc["summary"]["top_winner_video_id"] == "vidWinner"
    assert outage_doc["summary"]["top_winner_views"] == 645

    feed_hdrs = _build_request_headers(RSS_URL_TEMPLATE.format(channel_id=DEFAULT_CHANNEL_ID))
    assert feed_hdrs["Accept"] == "application/atom+xml, application/xml, text/xml;q=0.9, */*;q=0.8", feed_hdrs
    assert "compatible;" not in feed_hdrs["User-Agent"] and "Mozilla/5.0" in feed_hdrs["User-Agent"], feed_hdrs

    print("ok: youtube_public_metrics selftest passed (Atom headers, RSS XML, watch fallback, unavailable detection, bounded domain deltas, keep-last-good)")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Zero-token public YouTube Shorts metrics collector")
    ap.add_argument("--selftest", action="store_true", help="Run offline unit tests and exit")
    ap.add_argument("--write", action="store_true", help="Write data/ecoback-shorts-metrics.json")
    ap.add_argument("--channel-id", default=DEFAULT_CHANNEL_ID, help="YouTube UC channel ID")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    doc = collect_live_metrics(channel_id=args.channel_id)
    if args.write:
        OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        OUT_PATH.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(doc["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
