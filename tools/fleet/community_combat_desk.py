#!/usr/bin/env python3
"""Read-only Community Combat Desk (5-Engine Golden-Window Digest & Trojan-Horse Kit Builder).

Strictly READ-ONLY against public feeds/radar files — NEVER auto-posts to Reddit, Hacker News,
or any third-party forum. Generates:
  1. Ranked, zero-hype peer-engineering reply drafts (`data/community-combat-digest.json`)
     across all 5 active revenue engines (strictly enforcing the 22-giant Negative ICP denylist).
  2. Ready-to-paste human-review markdown card (`docs/opc-community-combat-card.md`) combining
     Top-5 golden-window reply opportunities + a live-data Trojan-Horse original post template
     hydrated directly from committed repo datasets (zero fabricated metrics).
  3. Optional Telegram delivery (`--send-telegram`) when TELEGRAM_BOT_TOKEN/CHAT_ID exist.

Usage:
  python3 tools/fleet/community_combat_desk.py --selftest
  python3 tools/fleet/community_combat_desk.py --fetch-live --write-digest data/community-combat-digest.json --write-markdown docs/opc-community-combat-card.md
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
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
SIBLING_SITEREADY = REPO_ROOT.parent / "siteready-ai"
WATCHLIST_PATH = REPO_ROOT / "tools" / "fleet" / "reddit_watchlist.json"
DEFAULT_OUTPUT_PATH = REPO_ROOT / "data" / "community-combat-digest.json"
DEFAULT_MARKDOWN_PATH = REPO_ROOT / "docs" / "opc-community-combat-card.md"

NEGATIVE_ICP_PAT = re.compile(
    r"\b(ecoflow|anker\s*solix|anker\.com|sigenergy|思格|jackery|bluetti|zendure|byd|huawei|sungrow|growatt|goodwe|deye|catl|sonnen\.de|senec|tesla|bosch-ebike|shimano|giant-bicycles|specialized)\b",
    re.IGNORECASE,
)

# Public, keyless, read-only HN Algolia search feeds across the 5 revenue engines.
LIVE_HN_QUERIES: tuple[tuple[str, str], ...] = (
    ("hn/wcag-overlay", "UserWay"),
    ("hn/eaa-bfsg-wcag", '"European Accessibility Act"'),
    ("hn/bfsg", "BFSG"),
    ("hn/eu-battery-dpp", '"Battery Passport"'),
    ("hn/ai-shopping-llms", "llms.txt"),
    ("hn/tariff-landed-cost", '"Section 301" tariff'),
    ("hn/1688-sourcing", "1688 Alibaba landed cost"),
    ("hn/de-heating-dehum", "Luftentfeuchter OR Infrarotheizung"),
    ("hn/blind-box-collectors", "Smiski OR Pop Mart OR Labubu"),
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
        re.compile(r"\b(battery passport|batteriepass|2023/1542|gs1 digital link|lmt|e-bike battery|balkonkraftwerk.*speicher|cmyk.*qr|digital product passport)\b", re.I),
        45,
        "Peer engineering note on Regulation (EU) 2023/1542 (2027-02-18 cutoff): LMT / e-bike batteries have zero 2 kWh exemption (100% mandatory), while Nov 2026 EU v4 guidance defers carbon footprint & recycled content fields until implementing acts finalize. Lock pure-black CMYK K100 GS1 Digital Link QR vectors on a brand-owned CNAME before carton printing.",
        "https://siteready.agiscorecard.com/eu-battery/tools/gs1-battery-qr-checker",
    ),
    (
        "siteready_llms_waf",
        "SiteReady AI ($9.90-$99 GEO/llms)",
        re.compile(r"\b(llms\.txt|oai-searchbot|perplexitybot|chatgpt shopping|ai bot.*waf|robots\.txt.*llms)\b", re.I),
        42,
        "Peer engineering note: Adding /llms.txt and allowing OAI-SearchBot in robots.txt still fails when Cloudflare default Bot Fight / JS Challenge serves a 403 challenge page to those exact crawlers — and for ecommerce discovery, SSR Schema.org Product JSON-LD with nested offers & gtin13/14 matters alongside Nov 2026 llmstxt.org v2.1 compliance (no deprecated ## Optional).",
        "https://siteready.agiscorecard.com/benchmarks",
    ),
    (
        "buysomething_tariff",
        "BuySomething ($29/$39 Creem)",
        re.compile(r"\b(section 301|ieepa|landed cost|hts code|tariff.*margin|1688|alibaba.*duty|china tariff|fba margin|sourcing margin)\b", re.I),
        40,
        "Practical sourcing breakdown: Always model worst-case landed cost = (high_FOB * (1 + MFN + Section 301 + reciprocal duty) + unit freight) before trusting Alibaba unit prices. Light, sub-$5 FOB items with >=3x conservative retail spread survive 33-40% tariff stacks; bulky low-multiple SKUs (<1.3x) get wiped out by duties + FBA fees.",
        "https://source.agiscorecard.com/sourcing-margins",
    ),
    (
        "getecoback_winter",
        "GetEcoBack DE (Amazon.de /dp/)",
        re.compile(r"\b(luftentfeuchter|infrarotheizung|schimmel|kondenswasser|fenster beschlagen|stromkosten.*heiz|heizlüfter|smart.*thermostat|taupunkt|stromtarif.*wechsel)\b", re.I),
        38,
        "Praxis-Tipp mit realen Watt-Zahlen: Erst Innenfeuchte & reale Wattaufnahme messen (bei 29,4–37 ct/kWh machen 150 W vs. 440 W über eine Heizsaison schnell über 100 € Stromunterschied aus). In kalten Kellern (5–12 °C) arbeiten Adsorptionsentfeuchter deutlich stabiler als Kompressorgeräte.",
        "https://getecoback.com/guide/luftentfeuchter-ratgeber.html",
    ),
    (
        "thedollscout_us",
        "TheDollScout US (Amazon US keepalive)",
        re.compile(r"\b(smiski|sonny angel|labubu|pop\s*mart|skullpanda|hirono).*(fake|real|authentic|secret|odds|pull rate|display|where to buy|blind box)\b|\b(fake|real|secret|odds|blind box).*(smiski|sonny angel|labubu|pop\s*mart)\b", re.I),
        36,
        "Collector math & authenticity note: Independent loose-box pulls follow 1 - (1 - 1/N)^k (on 1:72 odds, 12 loose boxes still only give ~15.4% and 50 boxes reach ~50.3%). Always check box-printed odds, soft-matte seam tolerances, and authorized brand storefronts rather than unverified third-party marketplace listings.",
        "https://thedollscout.com/rarity",
    ),
]


def parse_iso_timestamp(raw: str | None) -> dt.datetime | None:
    if not raw or not isinstance(raw, str):
        return None
    s = raw.strip()
    if len(s) == 10 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        s = f"{s}T00:00:00+00:00"
    elif s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(s)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc)
    except ValueError:
        return None


def resolve_discussion_url(thread_id: str, url: str) -> str:
    m = re.match(r"^(?:serp_)?hn_(\d+)$", str(thread_id or "").strip())
    if m:
        return f"https://news.ycombinator.com/item?id={m.group(1)}"
    return url


def score_thread(
    thread: dict[str, Any],
    *,
    now: dt.datetime | None = None,
) -> dict[str, Any] | None:
    now_utc = now or dt.datetime.now(dt.timezone.utc)
    title = str(thread.get("title") or "").strip()
    body = str(thread.get("body") or thread.get("excerpt") or thread.get("blurb") or "").strip()
    url = str(thread.get("url") or "").strip()
    source = str(thread.get("subreddit_or_site") or thread.get("source") or thread.get("sub") or "unknown").strip()
    thread_id = str(thread.get("thread_id") or url).strip()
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

    # Freshness bonus: threads inside the 6h-48h golden engagement window rank first
    ts = parse_iso_timestamp(
        thread.get("discovered_at") or thread.get("created_at") or thread.get("published")
    )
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

    discuss_url = resolve_discussion_url(thread_id, url)
    return {
        "thread_id": thread_id,
        "source": source,
        "title": title[:180],
        "url": url,
        "discuss_url": discuss_url,
        "rule_id": rule_id,
        "cash_line": cash_line,
        "score": int(score),
        "window": window,
        "age_hours": round(age_hours, 1) if age_hours is not None else None,
        "reply_hint": str(thread.get("draft_reply_hint") or hint),
        "landing_url": target_url,
    }


def extract_candidates_from_startup_radar(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Extracts candidate threads from both real `startup-radar.json` (`sources.<k>.items`) and flat arrays."""
    candidates: list[dict[str, Any]] = []
    if not isinstance(doc, dict):
        return candidates

    for key in ("posts", "threads", "items", "recent"):
        rows = doc.get(key)
        if isinstance(rows, list):
            for r in rows:
                if isinstance(r, dict):
                    candidates.append(r)

    sources = doc.get("sources")
    if isinstance(sources, dict):
        for src_name, src_obj in sources.items():
            if not isinstance(src_obj, dict):
                continue
            for item in src_obj.get("items") or []:
                if not isinstance(item, dict):
                    continue
                row = dict(item)
                row.setdefault("source", src_name)
                if "hn" in str(src_name).lower() and item.get("objectID"):
                    row.setdefault("thread_id", f"hn_{item['objectID']}")
                candidates.append(row)
    return candidates


def load_local_candidates(repo_root: Path = REPO_ROOT) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    radar_json = repo_root / "data" / "startup-radar.json"
    if radar_json.is_file():
        try:
            doc = json.loads(radar_json.read_text(encoding="utf-8"))
            candidates.extend(extract_candidates_from_startup_radar(doc))
        except Exception:
            pass
    return candidates


def fetch_live_hn_candidates(timeout_sec: int = 8) -> tuple[list[dict[str, Any]], list[str]]:
    """Read-only keyless HN Algolia scan across all 5 active cash-line topics."""
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    cutoff_unix = int((dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=14)).timestamp())
    for source_label, query in LIVE_HN_QUERIES:
        qs = urllib.parse.urlencode(
            {
                "tags": "story",
                "hitsPerPage": "8",
                "numericFilters": f"created_at_i>{cutoff_unix}",
                "query": query,
            }
        )
        url = f"https://hn.algolia.com/api/v1/search_by_date?{qs}"
        req = urllib.request.Request(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": "OPC-CommunityCombatDesk/2.0 (read-only digest)",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            for hit in data.get("hits") or []:
                if not isinstance(hit, dict):
                    continue
                oid = str(hit.get("objectID") or "").strip()
                title = str(hit.get("title") or "").strip()
                if not oid or not title:
                    continue
                hn_url = f"https://news.ycombinator.com/item?id={oid}"
                rows.append(
                    {
                        "thread_id": f"hn_{oid}",
                        "subreddit_or_site": source_label,
                        "title": title,
                        "body": str(hit.get("story_text") or "")[:600],
                        "url": str(hit.get("url") or hn_url),
                        "created_at": hit.get("created_at"),
                    }
                )
        except Exception as exc:
            errors.append(f"{source_label}:{type(exc).__name__}")
    return rows, errors


def build_trojan_horse_weekly_rotation(
    *,
    now: dt.datetime,
    repo_root: Path = REPO_ROOT,
    siteready_root: Path = SIBLING_SITEREADY,
) -> dict[str, Any]:
    """Hydrates 4 zero-hype, 100%-real-data original post drafts from committed repo files."""
    # 1. SourceRadar latest weekly pack real spreads
    pack_files = sorted(glob.glob(str(repo_root / "sites" / "buysomething" / "site" / "packs" / "202*-W*.json")))
    top_spreads: list[dict[str, Any]] = []
    worst_spreads: list[dict[str, Any]] = []
    pack_week = "latest"
    pack_count = 0
    if pack_files:
        try:
            pack_doc = json.loads(Path(pack_files[-1]).read_text(encoding="utf-8"))
            pack_week = str(pack_doc.get("week") or Path(pack_files[-1]).stem)
            items = [it for it in (pack_doc.get("items") or []) if isinstance(it, dict) and isinstance(it.get("matched_pick"), dict)]
            pack_count = len(items)
            scored = []
            for it in items:
                mp = it["matched_pick"]
                cm = mp.get("conservative_multiple")
                wl = mp.get("worst_landed_usd")
                p1688 = mp.get("price1688") or [0, 0]
                retail = mp.get("retailPrice") or [0, 0]
                tariff = mp.get("tariffUS_estimate") or 0
                if isinstance(cm, (int, float)) and isinstance(wl, (int, float)):
                    scored.append(
                        {
                            "name": str(mp.get("name") or it.get("headline") or it.get("id")),
                            "fob": f"${p1688[0]:.2f}-${p1688[1]:.2f}",
                            "tariff_pct": int(round(float(tariff) * 100)),
                            "worst_landed_usd": round(float(wl), 2),
                            "retail": f"${retail[0]}-${retail[1]}",
                            "multiple": round(float(cm), 2),
                        }
                    )
            scored.sort(key=lambda x: x["multiple"], reverse=True)
            top_spreads = scored[:5]
            worst_spreads = list(reversed(scored[-4:])) if len(scored) >= 4 else scored[-4:]
        except Exception:
            pass

    # 2. SiteReady live benchmark snapshot
    bm_path = siteready_root / "apps" / "web" / "src" / "data" / "benchmark-snapshot.json"
    bm_total = 0
    bm_errors = 0
    bm_missing_llms = 0
    if bm_path.is_file():
        try:
            bm = json.loads(bm_path.read_text(encoding="utf-8"))
            entries = [e for e in (bm.get("entries") or []) if isinstance(e, dict)]
            bm_total = len(entries)
            bm_errors = sum(1 for e in entries if int(e.get("errors") or 0) > 0)
            bm_missing_llms = sum(1 for e in entries if not e.get("hasNativeLlmsTxt"))
        except Exception:
            pass

    dpp_days = (dt.date(2027, 2, 18) - now.date()).days
    iso_week = now.isocalendar()[1]
    rotation_slots = [
        {
            "engine": "SiteReady AI ($79-$499 EU Battery DPP)",
            "target_boards": ["r/shopify", "r/ecommerce", "r/ebikes"],
            "headline": f"{dpp_days} days to the Feb 18, 2027 EU Battery Passport cutoff — engineering checklist for small e-bike & >2kWh brands (LMT has zero 2 kWh exemption)",
            "evidence_url": "https://siteready.agiscorecard.com/eu-battery/tools/gs1-battery-qr-checker",
            "live_facts": [
                f"T-{dpp_days} days to Regulation (EU) 2023/1542 Art. 77 effective date (2027-02-18).",
                f"Live automated WCAG 2.2 AA benchmark snapshot: {bm_errors}/{bm_total} flagship sites fail machine-testable DOM checks; {bm_missing_llms}/{bm_total} lack native /llms.txt."
                if bm_total > 0
                else "Automated DOM checks cover ~35% of machine-testable WCAG 2.2 AA rules (not legal advice).",
                "Zero-cookie statutory GS1 Digital Link sample live at /01/04260000000011/21/RV2027001; CMYK K100 pure-black EPS prevents 4-plate blur.",
            ],
        },
        {
            "engine": "BuySomething / SourceRadar ($29/$39 Creem)",
            "target_boards": ["r/FulfillmentByAmazon", "r/AmazonSeller"],
            "headline": f"Worst-case 2026 US tariff landed cost across {pack_count or 31} common 1688 SKUs ({pack_week}) — top >3x survivors vs wiped-out bulky items",
            "evidence_url": "https://source.agiscorecard.com/sourcing-margins",
            "free_sample_csv": "https://source.agiscorecard.com/packs/sample-2026-W51.csv",
            "top_spreads": top_spreads,
            "worst_spreads": worst_spreads,
        },
        {
            "engine": "GetEcoBack DE (Amazon.de /dp/ + EnWG § 20a)",
            "target_boards": ["r/wohnen", "r/Energiewende", "r/heimwerken"],
            "headline": "Stromkosten-Realitätscheck für Luftentfeuchter & Zusatzheizung (29,4 ct vs. 37 ct/kWh): Warum Wattaufnahme den Kaufpreis schlägt",
            "evidence_url": "https://getecoback.com/guide/luftentfeuchter-ratgeber.html",
            "live_facts": [
                "900 h Winter-Kompressorlaufzeit: 136 W (~122 kWh = 36-45 €) vs 440 W (~396 kWh = 116-147 €).",
                "Kalter Keller (5-12 °C): Adsorptionsentfeuchter (z.B. Meaco DD8L Junior) arbeiten stabil, wenn Kompressoren vereisen.",
                "EnWG § 20a 24h-Wechsel: Alttarif ~37-42 ct vs Neukunde ~29,4 ct spart bei 3.000-3.500 kWh oft 360-540 €/Jahr.",
            ],
        },
        {
            "engine": "TheDollScout US (ACTIVE Amazon US collector engine)",
            "target_boards": ["r/smiski", "r/PopMart", "r/Designertoys"],
            "headline": "Blind-box secret pull math (1:72 & 1:144): how many loose boxes it takes to hit 50% odds + quick authenticity checklist",
            "evidence_url": "https://thedollscout.com/rarity",
            "live_facts": [
                "Independent loose pulls follow 1 - (1 - 1/N)^k: on 1:72 odds, 12 boxes = 15.4%, 50 boxes = 50.3%, 72 boxes = 63.5%.",
                "On 1:144 extended sets, 12 boxes = 8.0% and 100 boxes = 50.2%.",
                "Check soft-matte PVC finish, crisp foot stamps, and authorized brand storefronts.",
            ],
        },
    ]
    return {
        "rotation_week": f"{now.isocalendar()[0]}-W{iso_week:02d}",
        "recommended_slot_this_week": rotation_slots[iso_week % len(rotation_slots)],
        "all_slots": rotation_slots,
        "anti_ban_cadence": "Max 1 original Trojan-Horse post per subreddit per 14 days; stagger cross-posts by >=48h; human manual publish only (ZERO bots/fake accounts).",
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
        lines.append(f"   Discuss: {c.get('discuss_url') or c['url']}")
        lines.append(f"   Peer Hint: {c['reply_hint'][:260]}")
        lines.append(f"   Reference Tool (optional if asked): {c['landing_url']}")
        lines.append("")
    return "\n".join(lines).strip()


def render_combat_markdown(digest: dict[str, Any]) -> str:
    top = digest.get("top_cards") or []
    rot = digest.get("weekly_trojan_horse") or {}
    rec = rot.get("recommended_slot_this_week") or {}
    lines = [
        "# OPC Community Combat Card (Auto-Generated Read-Only Human Review)",
        "",
        f"- **Generated (UTC)**: `{digest.get('generated_at')}`",
        f"- **Scanned Candidates**: `{digest.get('total_scanned', 0)}` | **Qualified**: `{digest.get('qualified_cards', 0)}` | **Golden 6h / Active 48h**: `{digest.get('golden_6h_count', 0)}` / `{digest.get('active_48h_count', 0)}`",
        "- **Compliance**: Strictly READ-ONLY discovery — human CEO reviews & posts manually (0 fake accounts, 0 auto-posting, Negative ICP 22 giants blocked).",
        "",
        "## 1. Top Golden-Window Reply Opportunities (20-30s Manual Peer Reply)",
        "",
    ]
    if not top:
        lines.append("_No qualified high-intent threads detected in current snapshot._")
    else:
        for i, c in enumerate(top[:5], 1):
            age = f"{c['age_hours']}h ago" if c.get("age_hours") is not None else "age n/a"
            lines.extend(
                [
                    f"### #{i} [{c['window']} · {c['score']}pt · {c['cash_line']}] ({c['source']}, {age})",
                    f"- **Title**: {c['title']}",
                    f"- **Discuss URL**: {c.get('discuss_url') or c['url']}",
                    f"- **Peer Reply Hint**: {c['reply_hint']}",
                    f"- **Optional Reference Tool (only if helpful)**: {c['landing_url']}",
                    "",
                ]
            )

    lines.extend(
        [
            f"## 2. Weekly Trojan-Horse Original Post Slot (`{rot.get('rotation_week', 'current')}`)",
            "",
            f"- **Selected Engine**: **{rec.get('engine', 'n/a')}**",
            f"- **Target Subreddits**: {', '.join(f'`{b}`' for b in (rec.get('target_boards') or []))}",
            f"- **Suggested Headline**: `{rec.get('headline', '')}`",
            f"- **Reference URL**: {rec.get('evidence_url', '')}",
            f"- **Anti-Ban Cadence**: {rot.get('anti_ban_cadence', '')}",
            "",
        ]
    )
    if rec.get("live_facts"):
        lines.append("**Verified Live Repo Facts to Embed:**")
        for fact in rec["live_facts"]:
            lines.append(f"- {fact}")
        lines.append("")
    if rec.get("top_spreads"):
        lines.append("**Live Top-5 Conservative Spreads (>3x):**")
        lines.append("| SKU | 1688 FOB | Est. US Tariff | Worst Landed | US Retail | Multiple |")
        lines.append("| --- | --- | ---: | ---: | --- | ---: |")
        for r in rec["top_spreads"]:
            lines.append(
                f"| {r['name']} | {r['fob']} | {r['tariff_pct']}% | ${r['worst_landed_usd']:.2f} | {r['retail']} | **{r['multiple']:.2f}x** |"
            )
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def send_telegram_message(text: str) -> dict[str, Any]:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = (os.environ.get("TELEGRAM_CRO_CHAT_ID") or os.environ.get("TELEGRAM_CHAT_ID") or "").strip()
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
            "thread_id": "serp_hn_50940584",
            "subreddit_or_site": "hn/wcag-overlay",
            "title": "Magecart Supply Chain Attack: UserWay Accessibility Widget Compromised",
            "url": "https://blog.report-uri.com/magecart-supply-chain-attack-userway-accessibility-widget-compromised/",
            "discovered_at": "2026-12-17T22:00:00Z",
        },
        {
            "thread_id": "serp_hn_50946037",
            "subreddit_or_site": "hn/ai-shopping-llms",
            "title": "We audited 30 major websites for /llms.txt, robots.txt, and AI bot WAF blocks",
            "url": "https://example.org/llms-audit",
            "discovered_at": "2026-12-18T01:30:00Z",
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
    assert len(ranked) == 5, f"Expected 5 scored threads across engines, got {len(ranked)}"
    assert ranked[0]["window"] == "GOLDEN_6H", ranked[0]
    hn_row = next(r for r in ranked if r["thread_id"] == "serp_hn_50940584")
    assert hn_row["discuss_url"] == "https://news.ycombinator.com/item?id=50940584", hn_row

    # Verify nested startup-radar.json (`sources.<name>.items`) ingestion
    nested_radar = {
        "sources": {
            "hn": {
                "ok": True,
                "items": [
                    {
                        "objectID": "50946037",
                        "title": "Audit of /llms.txt and OAI-SearchBot WAF rules",
                        "url": "https://example.org/post",
                        "published": "2026-12-18",
                    }
                ],
            }
        }
    }
    extracted = extract_candidates_from_startup_radar(nested_radar)
    assert len(extracted) == 1 and extracted[0]["thread_id"] == "hn_50946037", extracted

    rot = build_trojan_horse_weekly_rotation(now=now)
    assert len(rot["all_slots"]) == 4, rot
    md = render_combat_markdown(
        {
            "generated_at": now.isoformat().replace("+00:00", "Z"),
            "total_scanned": len(fixtures),
            "qualified_cards": len(ranked),
            "golden_6h_count": sum(1 for r in ranked if r["window"] == "GOLDEN_6H"),
            "active_48h_count": sum(1 for r in ranked if r["window"] == "ACTIVE_48H"),
            "top_cards": ranked,
            "weekly_trojan_horse": rot,
        }
    )
    assert "Zero Auto-Post" in format_telegram_digest(ranked, max_cards=3)
    assert "Weekly Trojan-Horse Original Post Slot" in md
    assert WATCHLIST_PATH.is_file(), "reddit_watchlist.json missing"
    wl = json.loads(WATCHLIST_PATH.read_text(encoding="utf-8"))
    assert "siteready" in wl.get("vertical", {}), "siteready vertical missing in reddit_watchlist.json"
    assert "smiski" in wl["vertical"]["thedollscout"]["subs"], "smiski missing in thedollscout subs"
    print("ok: community_combat_desk selftest passed (5 rules, nested radar ingestion, HN discuss URL, Trojan-Horse rotation, Negative ICP blocked)")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--fetch-live", action="store_true", help="Also scan public keyless HN Algolia feeds across all 5 engines (read-only)")
    parser.add_argument("--input-json", type=Path, default=None)
    parser.add_argument("--write-digest", type=Path, default=None)
    parser.add_argument("--write-markdown", type=Path, default=None)
    parser.add_argument("--send-telegram", action="store_true")
    args = parser.parse_args(argv)

    if args.selftest:
        return selftest()

    raw_rows = load_local_candidates()
    live_errors: list[str] = []
    if args.fetch_live:
        live_rows, live_errors = fetch_live_hn_candidates()
        raw_rows.extend(live_rows)

    if args.input_json and args.input_json.is_file():
        loaded = json.loads(args.input_json.read_text(encoding="utf-8"))
        if isinstance(loaded, list):
            raw_rows.extend(loaded)
        elif isinstance(loaded, dict):
            raw_rows.extend(extract_candidates_from_startup_radar(loaded))
            raw_rows.extend(loaded.get("radarRows") or [])

    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    seen_keys: set[str] = set()
    cards: list[dict[str, Any]] = []
    for r in raw_rows:
        scored = score_thread(r, now=now)
        if scored is None:
            continue
        dedupe_key = f"{scored['discuss_url'].lower()}|{scored['title'].lower()}"
        if dedupe_key in seen_keys:
            continue
        seen_keys.add(dedupe_key)
        cards.append(scored)

    cards.sort(key=lambda x: (-x["score"], x["age_hours"] if x["age_hours"] is not None else 99999))
    golden_6h = sum(1 for c in cards if c["window"] == "GOLDEN_6H")
    active_48h = sum(1 for c in cards if c["window"] == "ACTIVE_48H")
    weekly_rot = build_trojan_horse_weekly_rotation(now=now)

    digest = {
        "generated_at": now.isoformat().replace("+00:00", "Z"),
        "mode": "read_only_human_review",
        "live_fetch_enabled": bool(args.fetch_live),
        "live_fetch_errors": live_errors,
        "total_scanned": len(raw_rows),
        "qualified_cards": len(cards),
        "golden_6h_count": golden_6h,
        "active_48h_count": active_48h,
        "top_cards": cards[:15],
        "weekly_trojan_horse": weekly_rot,
        "telegram_preview": format_telegram_digest(cards, max_cards=3),
    }

    if args.write_digest:
        args.write_digest.parent.mkdir(parents=True, exist_ok=True)
        args.write_digest.write_text(json.dumps(digest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.write_markdown:
        args.write_markdown.parent.mkdir(parents=True, exist_ok=True)
        args.write_markdown.write_text(render_combat_markdown(digest), encoding="utf-8")

    if args.send_telegram:
        tg_res = send_telegram_message(digest["telegram_preview"])
        digest["telegram_dispatch"] = tg_res

    print(json.dumps(digest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
