#!/usr/bin/env python3
"""Read-only Community Combat Desk (Reddit / HN Golden-Window Digest & Telegram Dispatcher).

Strictly READ-ONLY against public feeds/radar files — NEVER auto-posts to Reddit, Hacker News,
or any third-party forum. Generates ranked, zero-hype peer-engineering reply drafts and
optionally pushes the Top-3 golden-window threads to the owner's Telegram bot for 30-second
human review and manual posting.

Usage:
  python3 tools/fleet/community_combat_desk.py --selftest
  python3 tools/fleet/community_combat_desk.py --write-digest data/community-combat-digest.json
  python3 tools/fleet/community_combat_desk.py --send-telegram
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
WATCHLIST_PATH = REPO_ROOT / "tools" / "fleet" / "reddit_watchlist.json"
DEFAULT_OUTPUT_PATH = REPO_ROOT / "data" / "community-combat-digest.json"

NEGATIVE_ICP_PAT = re.compile(
    r"\b(ecoflow|anker\s*solix|anker\.com|sigenergy|思格|jackery|bluetti|zendure|byd|huawei|sungrow|growatt|goodwe|deye|catl|sonnen\.de|senec|tesla|bosch-ebike|shimano|giant-bicycles|specialized)\b",
    re.IGNORECASE,
)

INTENT_RULES: list[tuple[str, str, re.Pattern[str], int, str, str]] = [
    (
        "siteready_overlay_breach",
        "SiteReady AI ($29/$99 BFSG)",
        re.compile(r"\b(userway|accessibe|equalweb|magecart|overlay|bfsg|abmahnung|barrierefreiheit|wcag|european accessibility act)\b", re.I),
        45,
        "Peer engineering note: Runtime JS accessibility overlays add third-party supply-chain risk and mutate the DOM after hydration without fixing missing native <label for>, aria-label, or modal focus traps required under BFSG / EN 301 549. Patching the theme HTML directly eliminates both third-party script weight and overlay exposure.",
        "https://siteready.agiscorecard.com/bfsg-accessibility-checker",
    ),
    (
        "siteready_battery_dpp",
        "SiteReady AI ($79-$499 EU DPP)",
        re.compile(r"\b(battery passport|batteriepass|2023/1542|gs1 digital link|lmt|e-bike battery|balkonkraftwerk.*speicher|cmyk.*qr)\b", re.I),
        45,
        "Peer engineering note on Regulation (EU) 2023/1542 (2027-02-18 cutoff): LMT / e-bike batteries have zero 2 kWh exemption (100% mandatory), while Nov 2026 EU v4 guidance defers carbon footprint & recycled content fields until implementing acts finalize. Lock pure-black CMYK K100 GS1 Digital Link QR vectors on a brand-owned CNAME before carton printing.",
        "https://siteready.agiscorecard.com/eu-battery/tools/gs1-battery-qr-checker",
    ),
    (
        "buysomething_tariff",
        "BuySomething ($29/$39 Creem)",
        re.compile(r"\b(section 301|ieepa|landed cost|hts code|tariff.*margin|1688|alibaba.*duty|china tariff|fba margin)\b", re.I),
        40,
        "Practical sourcing breakdown: Always model worst-case landed cost = (FOB * (1 + MFN + Section 301 + reciprocal duty) + ocean/air freight + broker/MPF) before trusting Alibaba unit prices. Light, sub-$5 FOB items with >=3x conservative retail spread survive 33-40% tariff stacks; heavy low-multiple SKUs (<1.3x) get wiped out by duties + FBA fees.",
        "https://source.agiscorecard.com/sourcing-margins",
    ),
    (
        "getecoback_winter",
        "GetEcoBack DE (Amazon.de /dp/)",
        re.compile(r"\b(luftentfeuchter|infrarotheizung|schimmel|kondenswasser|fenster beschlagen|stromkosten.*heiz|heizlüfter|smart.*thermostat|taupunkt)\b", re.I),
        38,
        "Praxis-Tipp mit realen Watt-Zahlen: Erst Innenfeuchte & reale Wattaufnahme messen (bei 29,4–37 ct/kWh machen 150 W vs. 440 W über eine Heizsaison schnell über 100 € Stromunterschied aus). In kalten Kellern (5–12 °C) arbeiten Adsorptionsentfeuchter deutlich stabiler als Kompressorgeräte.",
        "https://getecoback.com/guide/luftentfeuchter-ratgeber.html",
    ),
    (
        "thedollscout_us",
        "TheDollScout US (Amazon US keepalive)",
        re.compile(r"\b(smiski|sonny angel|labubu|pop\s*mart|skullpanda|hirono).*(fake|real|authentic|secret|odds|pull rate|display|where to buy)\b|\b(fake|real|secret|odds).*(smiski|sonny angel|labubu|pop\s*mart)\b", re.I),
        36,
        "Collector math & authenticity note: Always verify box-printed odds first (standard 6-figure Pop Mart formats typically report 1:72 secret rates; 12-figure formats 1:144 — meaning 12 loose boxes still only give ~15.4% chance on 1:72). For Smiski/Sonny Angel, check matte finish seam tolerances and authorized storefront listings rather than third-party marketplace resellers.",
        "https://thedollscout.com/rarity",
    ),
]


def parse_iso_timestamp(raw: str | None) -> dt.datetime | None:
    if not raw or not isinstance(raw, str):
        return None
    s = raw.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(s)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc)
    except ValueError:
        return None


def score_thread(
    thread: dict[str, Any],
    *,
    now: dt.datetime | None = None,
) -> dict[str, Any] | None:
    now_utc = now or dt.datetime.now(dt.timezone.utc)
    title = str(thread.get("title") or "").strip()
    body = str(thread.get("body") or thread.get("excerpt") or "").strip()
    url = str(thread.get("url") or "").strip()
    source = str(thread.get("subreddit_or_site") or thread.get("source") or "unknown").strip()
    combined = f"{title}\n{body}"

    if not title or not url:
        return None

    # Enforce SiteReady Negative ICP enterprise exclusion on hardware/battery threads
    if NEGATIVE_ICP_PAT.search(combined):
        return None

    best_match: tuple[str, str, int, str, str] | None = None
    for rule_id, cash_line, pat, base_score, hint, target_url in INTENT_RULES:
        hits = pat.findall(combined)
        if not hits:
            continue
        score = min(80, base_score + min(25, len(hits) * 8))
        if best_match is None or score > best_match[2]:
            best_match = (rule_id, cash_line, score, hint, target_url)

    if best_match is None:
        return None

    rule_id, cash_line, score, hint, target_url = best_match

    # Freshness bonus: threads inside the 2h-48h golden engagement window rank first
    ts = parse_iso_timestamp(thread.get("discovered_at") or thread.get("created_at"))
    age_hours: float | None = None
    window = "ARCHIVE"
    if ts is not None:
        age_hours = max(0.0, (now_utc - ts).total_seconds() / 3600.0)
        if age_hours <= 6.0:
            score = min(100, score + 20)
            window = "GOLDEN_6H"
        elif age_hours <= 48.0:
            score = min(100, score + 12)
            window = "ACTIVE_48H"
        elif age_hours <= 168.0:
            score = min(100, score + 4)
            window = "WEEKLY"

    return {
        "thread_id": str(thread.get("thread_id") or url),
        "source": source,
        "title": title[:180],
        "url": url,
        "rule_id": rule_id,
        "cash_line": cash_line,
        "score": int(score),
        "window": window,
        "age_hours": round(age_hours, 1) if age_hours is not None else None,
        "reply_hint": str(thread.get("draft_reply_hint") or hint),
        "landing_url": target_url,
    }


def format_telegram_digest(cards: list[dict[str, Any]], *, max_cards: int = 3) -> str:
    top = cards[:max_cards]
    if not top:
        return "OPC Community Combat Desk: 0 high-intent threads in current window."
    lines = [
        "OPC Community Combat Desk (Read-Only Human Review — Zero Auto-Post)",
        f"Top {len(top)} golden-window threads ready for 30s manual reply:",
        "",
    ]
    for idx, c in enumerate(top, 1):
        age = f"{c['age_hours']}h ago" if c.get("age_hours") is not None else "age n/a"
        lines.append(f"{idx}. [{c['window']} | {c['score']}pt | {c['cash_line']}] ({c['source']}, {age})")
        lines.append(f"   Title: {c['title']}")
        lines.append(f"   Link: {c['url']}")
        lines.append(f"   Peer Hint: {c['reply_hint'][:260]}")
        lines.append(f"   Reference Tool (optional if asked): {c['landing_url']}")
        lines.append("")
    return "\n".join(lines).strip()


def load_local_candidates() -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    radar_json = REPO_ROOT / "data" / "startup-radar.json"
    if radar_json.is_file():
        try:
            doc = json.loads(radar_json.read_text(encoding="utf-8"))
            for key in ("posts", "threads", "items", "recent"):
                rows = doc.get(key)
                if isinstance(rows, list):
                    for r in rows:
                        if isinstance(r, dict):
                            candidates.append(r)
        except Exception:
            pass
    return candidates


def send_telegram_message(text: str) -> dict[str, Any]:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return {"sent": False, "reason": "telegram_env_missing"}
    payload = json.dumps({"chat_id": chat_id, "text": text, "disable_web_page_preview": True}).encode("utf-8")
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return {"sent": resp.status == 200, "status": resp.status}
    except urllib.error.URLError as exc:
        return {"sent": False, "reason": str(exc)[:120]}


def selftest() -> int:
    now = dt.datetime(2026, 12, 18, 2, 0, tzinfo=dt.timezone.utc)
    fixtures = [
        {
            "thread_id": "hn_userway",
            "subreddit_or_site": "hn/wcag-overlay",
            "title": "Magecart Supply Chain Attack: UserWay Accessibility Widget Compromised",
            "url": "https://blog.report-uri.com/magecart-supply-chain-attack-userway-accessibility-widget-compromised/",
            "discovered_at": "2026-12-17T22:00:00Z",
        },
        {
            "thread_id": "reddit_fba_tariff",
            "subreddit_or_site": "r/FulfillmentByAmazon",
            "title": "How are you calculating 2026 Section 301 landed cost margins on 1688 products?",
            "url": "https://www.reddit.com/r/FulfillmentByAmazon/comments/demo1/",
            "discovered_at": "2026-12-18T01:00:00Z",
        },
        {
            "thread_id": "reddit_trap_giant",
            "subreddit_or_site": "r/Balkonkraftwerk",
            "title": "EcoFlow vs Anker Solix Batteriepass 2027?",
            "url": "https://www.reddit.com/r/Balkonkraftwerk/comments/trap1/",
            "discovered_at": "2026-12-18T01:30:00Z",
        },
        {
            "thread_id": "reddit_smiski",
            "subreddit_or_site": "r/smiski",
            "title": "How to tell if this Smiski blind box is real or fake and what are the secret odds?",
            "url": "https://www.reddit.com/r/smiski/comments/demo2/",
            "discovered_at": "2026-12-17T10:00:00Z",
        },
        {
            "thread_id": "reddit_de_dehum",
            "subreddit_or_site": "r/wohnen",
            "title": "Welcher Luftentfeuchter bei Schimmel und Kondenswasser im Keller?",
            "url": "https://www.reddit.com/r/wohnen/comments/demo3/",
            "discovered_at": "2026-12-18T00:30:00Z",
        },
    ]
    ranked = [c for c in (score_thread(f, now=now) for f in fixtures) if c is not None]
    ranked.sort(key=lambda x: (-x["score"], x["thread_id"]))

    ids = [r["thread_id"] for r in ranked]
    assert "reddit_trap_giant" not in ids, "Negative ICP giant mention must be blocked"
    assert len(ranked) == 4, f"Expected 4 scored threads across 4 cash lines, got {len(ranked)}"
    assert ranked[0]["window"] == "GOLDEN_6H", ranked[0]
    msg = format_telegram_digest(ranked, max_cards=3)
    assert "Zero Auto-Post" in msg and "UserWay" in msg and "Section 301" in msg
    assert WATCHLIST_PATH.is_file(), "reddit_watchlist.json missing"
    wl = json.loads(WATCHLIST_PATH.read_text(encoding="utf-8"))
    assert "siteready" in wl.get("vertical", {}), "siteready vertical missing in reddit_watchlist.json"
    assert "smiski" in wl["vertical"]["thedollscout"]["subs"], "smiski missing in thedollscout subs"
    print("ok: community_combat_desk selftest passed (4/4 cash lines, Negative ICP blocked, watchlist verified)")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--input-json", type=Path, default=None)
    parser.add_argument("--write-digest", type=Path, default=None)
    parser.add_argument("--send-telegram", action="store_true")
    args = parser.parse_args(argv)

    if args.selftest:
        return selftest()

    raw_rows = load_local_candidates()
    if args.input_json and args.input_json.is_file():
        loaded = json.loads(args.input_json.read_text(encoding="utf-8"))
        if isinstance(loaded, list):
            raw_rows.extend(loaded)
        elif isinstance(loaded, dict):
            raw_rows.extend(loaded.get("threads", loaded.get("radarRows", [])))

    now = dt.datetime.now(dt.timezone.utc)
    cards = [c for c in (score_thread(r, now=now) for r in raw_rows) if c is not None]
    cards.sort(key=lambda x: (-x["score"], x["age_hours"] if x["age_hours"] is not None else 99999))

    digest = {
        "generated_at": now.isoformat().replace("+00:00", "Z"),
        "mode": "read_only_human_review",
        "total_scanned": len(raw_rows),
        "qualified_cards": len(cards),
        "top_cards": cards[:15],
        "telegram_preview": format_telegram_digest(cards, max_cards=3),
    }

    if args.write_digest:
        args.write_digest.parent.mkdir(parents=True, exist_ok=True)
        args.write_digest.write_text(json.dumps(digest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.send_telegram:
        tg_res = send_telegram_message(digest["telegram_preview"])
        digest["telegram_dispatch"] = tg_res

    print(json.dumps(digest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
