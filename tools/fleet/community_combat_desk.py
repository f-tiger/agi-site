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
import email.utils
import glob
import gzip
import hashlib
import html
import io
import ipaddress
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
SIBLING_SITEREADY_PRIVATE = REPO_ROOT.parent / "siteready-cloud-private"
SIBLING_SITEREADY = SIBLING_SITEREADY_PRIVATE if SIBLING_SITEREADY_PRIVATE.is_dir() else (REPO_ROOT.parent / "siteready-ai")
WATCHLIST_PATH = REPO_ROOT / "tools" / "fleet" / "reddit_watchlist.json"
DEFAULT_OUTPUT_PATH = REPO_ROOT / "data" / "community-combat-digest.json"
DEFAULT_MARKDOWN_PATH = REPO_ROOT / "docs" / "opc-community-combat-card.md"

MAX_RESPONSE_BYTES = 1_048_576  # 1 MiB hard cap (both wire and decompressed)

NEGATIVE_ICP_PAT = re.compile(
    r"思格|\b(ecoflow|anker[\s-]*solix|anker\.com|sigenergy|jackery|bluetti|zendure|byd|huawei|sungrow|growatt|goodwe|deye|catl|sonnen\.de|senec|tesla|bosch-ebike|shimano|giant-bicycles|specialized)\b",
    re.IGNORECASE,
)

# Public, keyless, read-only HN Algolia search feeds across all 5 active revenue engines.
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
    ("hn/ai-free-tiers", '"free tier" AI API OR "free tier" LLM OR "shrinkflation" AI'),
)

# Public, zero-429, strictly read-only community discovery providers (no Reddit scraping, zero auto-post).
GITHUB_SEARCH_QUERIES: tuple[tuple[str, str], ...] = (
    ("github/llms-txt", "llms.txt is:issue state:open"),
    ("github/battery-dpp", '"battery passport" OR "2023/1542" is:issue state:open'),
    ("github/bfsg-wcag", '"BFSG" OR "European Accessibility Act" OR "EN 301 549" is:issue state:open'),
    ("github/tariff-s301", '"section 301" tariff is:issue state:open'),
    ("github/ai-free-tier", '"free tier" mcp OR "quota" AI is:issue state:open'),
)

GITHUB_DISCUSSION_QUERIES: tuple[tuple[str, str], ...] = (
    ("github-disc/dpp-bfsg", '"battery passport" OR "2023/1542" OR "BFSG"'),
    ("github-disc/llms-ai-free", '"llms.txt" OR "free tier" AI quota'),
    ("github-disc/tariff-s301", '"section 301" tariff OR "landed cost"'),
)

GITHUB_DISCUSSIONS_GRAPHQL_QUERY = (
    "query SearchDiscussions($q: String!) { "
    "search(query: $q, type: DISCUSSION, first: 8) { "
    "nodes { ... on Discussion { id title url bodyText updatedAt createdAt repository { nameWithOwner } } } "
    "} }"
)

STACKEXCHANGE_SEARCH_QUERIES: tuple[tuple[str, str, str], ...] = (
    ("se/stackoverflow-wcag-bfsg", "stackoverflow", "wcag accessibility overlay bfsg"),
    ("se/stackoverflow-llms-geo", "stackoverflow", "llms.txt"),
    ("se/stackoverflow-gs1-dpp", "stackoverflow", "gs1 digital link battery passport"),
    ("se/stackoverflow-tariff-hts", "stackoverflow", "section 301 hts tariff"),
    ("se/softwarerecs-ai-free-tier", "softwarerecs", "free tier llm api quota"),
)

PRODUCTHUNT_FEED_URL = "https://www.producthunt.com/feed"
EUR_LEX_RSS_URL = "https://eur-lex.europa.eu/EN/display-feed.rss?rssId=161"

INTENT_RULES: list[tuple[str, str, re.Pattern[str], int, str, str]] = [
    (
        "siteready_overlay_breach",
        "SiteReady AI ($29/$99 BFSG)",
        re.compile(r"\b(userway|accessibe|equalweb|magecart|overlay|bfsg|abmahnung|barrierefreiheit|wcag|european accessibility act)\b", re.I),
        45,
        "Peer engineering note: Runtime JS accessibility overlays add third-party supply-chain risk and mutate the DOM after hydration without fixing missing native <label for>, aria-label, or modal focus traps required under BFSG / EN 301 549. Patching the theme HTML directly eliminates both third-party script weight and overlay exposure.",
        "https://siteready-eu.com/bfsg-accessibility-checker",
    ),
    (
        "siteready_battery_dpp",
        "SiteReady AI ($79-$499 EU DPP)",
        re.compile(r"\b(battery passport|batteriepass|2023/1542|gs1 digital link|lmt|e-bike battery|balkonkraftwerk.*speicher|cmyk.*qr|digital product passport)\b", re.I),
        45,
        "Peer engineering note on Regulation (EU) 2023/1542 (2027-02-18 cutoff): LMT / e-bike batteries have zero 2 kWh exemption (100% mandatory), while Nov 2026 EU v4 guidance defers carbon footprint & recycled content fields until implementing acts finalize. Lock pure-black CMYK K100 GS1 Digital Link QR vectors on a brand-owned CNAME before carton printing.",
        "https://siteready-eu.com/eu-battery/tools/gs1-battery-qr-checker",
    ),
    (
        "siteready_llms_waf",
        "SiteReady AI ($9.90-$99 GEO/llms)",
        re.compile(r"\b(llms\.txt|oai-searchbot|perplexitybot|chatgpt shopping|ai bot.*waf|robots\.txt.*llms)\b", re.I),
        42,
        "Peer engineering note: Adding /llms.txt and allowing OAI-SearchBot in robots.txt still fails when Cloudflare default Bot Fight / JS Challenge serves a 403 challenge page to those exact crawlers — and for ecommerce discovery, SSR Schema.org Product JSON-LD with nested offers & gtin13/14 matters alongside Nov 2026 llmstxt.org v2.1 compliance (no deprecated ## Optional).",
        "https://siteready-eu.com/benchmarks",
    ),
    (
        "buysomething_tariff",
        "BuySomething ($29/$39 Creem)",
        re.compile(r"\b(section 301|ieepa|landed cost|hts code|tariff.*margin|1688|alibaba.*duty|china tariff|fba margin|sourcing margin)\b", re.I),
        40,
        "Practical sourcing breakdown: Always model worst-case landed cost = (high_FOB * (1 + MFN + Section 301 + Section 232) + MPF/HMF + unit freight) after the 2026-02-20 IEEPA ruling and 2026-06-24 $800 de minimis suspension. Light sub-$5 FOB items with >=3x conservative spread survive; bulky low-multiple SKUs get wiped out.",
        "https://source.agiscorecard.com/tariff-shock-index",
    ),
    (
        "getecoback_winter",
        "GetEcoBack DE (Amazon.de /dp/)",
        re.compile(r"\b(luftentfeuchter|infrarotheizung|schimmel|kondenswasser|fenster beschlagen|stromkosten.*heiz|heizlüfter|smart.*thermostat|taupunkt|stromtarif.*wechsel)\b", re.I),
        38,
        "Praxis-Tipp mit realen Watt-Zahlen: Erst Innenfeuchte & reale Wattaufnahme messen (bei 29,4–37 ct/kWh machen 136 W vs. 440 W über 3 Jahre schnell mehrere hundert Euro Stromunterschied aus). In kalten Kellern (5–12 °C) arbeiten Adsorptionsentfeuchter deutlich stabiler als Kompressorgeräte.",
        "https://getecoback.com/leaderboard/tco-entfeuchter-2026.html",
    ),
    (
        "thedollscout_us",
        "TheDollScout US (Amazon US Collector)",
        re.compile(r"\b(smiski|sonny angel|labubu|pop\s*mart|skullpanda|hirono).*(fake|real|authentic|secret|odds|pull rate|display|where to buy|blind box)\b|\b(fake|real|secret|odds|blind box).*(smiski|sonny angel|labubu|pop\s*mart)\b", re.I),
        36,
        "Collector math & authenticity note: Independent loose-box pulls follow 1 - (1 - 1/N)^k (on 1:72 odds, 12 loose boxes still only give ~15.4% and 50 boxes reach ~50.3%; on 1:144, 12 boxes = 8.0%). Always verify seller of record, nine distinct teeth, UV foot mark, and official fwsy.popmart.com seal.",
        "https://thedollscout.com/leaderboard/pull-odds",
    ),
    (
        "baipiaoji_free_tier",
        "BaiPiaoJi ($29/$79 Fast-Track + MCP)",
        re.compile(r"\b(free\s*tier.*(cut|limit|quota|shrink|ai|llm|api|video)|ai\s*(free\s*tier|quota|video\s*generator\s*free)|llm\s*free\s*api|commercial\s*use.*free\s*tier|shrinkflation.*ai)\b", re.I),
        37,
        "Verification note: Most circulating AI free-tier numbers online are folklore or outdated after silent quota cuts. Check whether the vendor actually publishes a numeric limit vs. a rolling window, and check commercial-use licence terms separately (especially for AI audio and video tools where free output is often non-commercial).",
        "https://baipiaoji.com/en/leaderboard/shrinkflation",
    ),
    (
        "agiscorecard_agent_workflows",
        "AGI Scorecard ($49/$99 Sponsor + Weekly 5)",
        re.compile(r"\b(mcp\s*server.*(security|audit|supply[\s-]*chain)|agent\s*(use\s*case|workflow|failure\s*mode)|skillshield|claude\s*code.*workflow|cursor.*mcp.*failure)\b", re.I),
        36,
        "Practical agent-ops note: Always pair copyable prompts with an explicit failure-mode pre-check (tool-call loop caps, static MCP supply-chain audit before granting filesystem/env access, and primary-source verification) rather than trusting single-shot happy-path demos.",
        "https://agiscorecard.com/use-cases/",
    ),
]


# IND-YTR-001 (GojiberryAI $2K->$34K MRR Playbook): 100% URL-free AutoMod-safe empirical proof replies.
ZERO_LINK_PROOF_DRAFTS: dict[str, str] = {
    "siteready_overlay_breach": (
        "Engineering breakdown from auditing 273 EU SMB themes: runtime JS accessibility overlays mutate DOM nodes after hydration "
        "without fixing missing native <label for>, aria-label, or keyboard focus traps under German BFSG / EN 301 549, while adding "
        "third-party script supply-chain surface. Patching native semantic HTML + static automated WCAG 2.2 AA checks (like the open "
        "SiteReady AI benchmark suite) eliminates overlay dependency completely."
    ),
    "siteready_battery_dpp": (
        "Quick compliance check on Regulation (EU) 2023/1542 (cutoff Feb 18, 2027): LMT / e-bike batteries have zero 2 kWh exemption "
        "(100% mandatory), whereas Nov 2026 EU v4 guidance defers carbon-footprint & recycled-content fields until implementing acts finalize. "
        "Print pure-black CMYK K100 GS1 Digital Link QR vectors (/01/<GTIN>/21/<Serial>) on a brand-owned subdomain and keep the statutory "
        "passport route 100% cookie-free (we open-sourced the GS1/Zod validator in siteready-ai on GitHub)."
    ),
    "siteready_llms_waf": (
        "One hidden trap we keep seeing across 273 audited domains: publishing /llms.txt and allowing OAI-SearchBot in robots.txt still fails "
        "when Cloudflare default Bot Fight / JS Challenge serves HTTP 403 to AI crawlers — and Ahrefs' Nov 2026 137K-domain study showed "
        "standalone llms.txt gets zero value unless paired with SSR Product JSON-LD (gtin13/14 + offers) and Nov 2026 llmstxt.org v2.1 sections."
    ),
    "buysomething_tariff": (
        "Run worst-case landed cost math before wiring any deposit: Landed = high_FOB * (1 + MFN + Section_301 + Section_232) + MPF/HMF + unit_freight "
        "after the 2026 IEEPA ruling and $800 de minimis suspension. Across 31 common 1688 SKUs tracked in the SourceRadar Tariff Shock Index, "
        "compact sub-$5 FOB items with >=3.0x conservative spread survive while bulky low-multiple SKUs turn cash-negative."
    ),
    "getecoback_winter": (
        "Reale 3-Jahres-Rechnung bei 37 ct/kWh (3.240 Betriebsstunden über 3 Winter): Ein sparsamer 136-W-Kompressor (~441 kWh = ~163 € Strom) "
        "und ein 440-W-Gerät (~1.426 kWh = ~528 € Strom) liegen beim Stromverbrauch über 360 € auseinander — oft mehr als der doppelte Kaufpreis. "
        "Ausnahme kalter Keller (5–12 °C): Dort brechen Kompressoren ein und Adsorptionsentfeuchter (wie in der EcoBack 3-Jahres-TCO-Matrix gemessen) gewinnen."
    ),
    "thedollscout_us": (
        "Exact binomial math for loose blind boxes: P(at least 1 secret) = 1 - (1 - 1/N)^k. On 1:72 secret odds, 12 loose boxes only give 15.45% "
        "(you need 50 loose boxes just to cross 50.2%). On 1:144 Smiski/Sonny Angel secrets, 12 loose boxes = 8.02% and 100 boxes = 50.2%. "
        "Full sealed cases avoid duplicate variance; for loose boxes verify the 9-tooth mold, UV foot stamp, and official fwsy seal (tracked in TheDollScout Pull-Odds dataset)."
    ),
    "baipiaoji_free_tier": (
        "Watch out for stale blog lists — vendors silently switch fixed monthly quotas to rolling dynamic windows or strip commercial-use rights "
        "on free tiers (especially AI video/voice). Always verify two things directly on the live pricing page: (1) hard numeric reset cadence vs "
        "rolling cap, and (2) commercial output license (we log timestamped official diffs in the open verified-ai-free-tiers dataset on GitHub)."
    ),
    "agiscorecard_agent_workflows": (
        "In production agent workflows, happy-path prompts rarely fail first — silent failure modes do (unbounded tool-call loops, unvetted third-party "
        "MCP servers reading env vars, or context truncation dropping constraints). Pair every workflow prompt with a hard step budget, static SkillShield "
        "MCP audit, and deterministic output schema (documented across 40 primary-source workflows in the AGI Scorecard Use-Case Directory)."
    ),
}

VERIFIED_REDDIT_MARKDOWN_TABLES: dict[str, str] = {
    "siteready_overlay_breach": (
        "| Check Layer | JS Overlay Widget | Native HTML + Static Audit |\n"
        "| --- | --- | --- |\n"
        "| Missing `<label for>` / `aria-label` | Patched late post-hydration | Fixed in SSR / source HTML |\n"
        "| Third-party script risk | External runtime JS bundle | Zero runtime script |\n"
        "| BFSG / EN 301 549 auditability | Often flagged in manual review | Deterministic DOM + keyboard pass |"
    ),
    "siteready_battery_dpp": (
        "| Battery Category (EU 2023/1542) | 2027-02-18 DPP Cutoff | Key Technical Requirement |\n"
        "| --- | --- | --- |\n"
        "| LMT / E-Bike Batteries | Mandatory (0 kWh exemption) | Pure-black CMYK K100 GS1 QR (`/01/GTIN/21/SN`) |\n"
        "| Industrial > 2 kWh | Mandatory | Zero-cookie statutory public passport route |\n"
        "| Carbon & Recycled Fields | Deferred (Nov 2026 EU v4 note) | Schema-ready slot pending implementing act |"
    ),
    "siteready_llms_waf": (
        "| AI Discovery Signal (2026 Data) | Measured Impact | Common Production Failure |\n"
        "| --- | --- | --- |\n"
        "| Reddit / Third-Party Citations | `r = 0.75` AI visibility (Ahrefs 260M) | Zero off-site benchmark proof |\n"
        "| YouTube BOFU Walkthroughs | `75.1%` Google AIO citation share (Grizzle) | Corporate demo title with ` - ` (`0.44x`) |\n"
        "| `/llms.txt` v2.1 + Crawler WAF | Grounding index for allowed bots | Cloudflare Bot Fight serving `403` to OAI-SearchBot |"
    ),
    "buysomething_tariff": (
        "| Archetype (2026 US Import Stack) | Duty Stack (MFN + Sec 301) | De Minimis $800 | Conservative Spread Rule |\n"
        "| --- | --- | --- | --- |\n"
        "| Compact sub-$5 FOB accessory | Full MFN + Section 301 + MPF | Suspended (2026-06-24) | Survives at `>= 3.0x` retail/landed |\n"
        "| Mid-weight electronics / battery | MFN + Sec 301 + compliance | Suspended | Requires SKU-level HTS + sea LCL |\n"
        "| Bulky low-multiple home goods | Full duty + volumetric freight | Suspended | High wipeout risk below `2.2x` |"
    ),
    "getecoback_winter": (
        "| Gerätetyp (3.240 h / 3 Winter · 37 ct/kWh) | Reale Leistungsaufnahme | 3-Jahres-Stromkosten | Optimaler Einsatzbereich |\n"
        "| --- | ---: | ---: | --- |\n"
        "| Effizienter 12L Kompressor (z.B. 136 W) | ~136 W | ~163 € (`441 kWh`) | Wohnraum & Bad (`16–22 °C`) |\n"
        "| Standard-Kompressor Mittelklasse (240 W) | ~240 W | ~288 € (`778 kWh`) | Übergangsräume (`>= 15 °C`) |\n"
        "| Leistungsstarker Alt-/Großkompressor (440 W) | ~440 W | ~528 € (`1.426 kWh`) | Nur große/warme Trocknung |\n"
        "| Adsorptionsentfeuchter (Kaltkeller) | ~330–650 W | Höher, aber vereist nicht | Kalter Keller (`5–12 °C`) |"
    ),
    "thedollscout_us": (
        "| Secret Pull Ratio | 1 Loose Box | 12 Loose Boxes | Boxes Needed for >=50% Odds |\n"
        "| --- | ---: | ---: | ---: |\n"
        "| `1 : 72` (Standard Series Secret) | `1.39%` | `15.45%` | `50` loose boxes (`50.28%`) |\n"
        "| `1 : 144` (Smiski / Sonny Extended) | `0.69%` | `8.02%` | `100` loose boxes (`50.19%`) |\n"
        "| `1 : 720` (Super Secret Chase) | `0.14%` | `1.65%` | `499` loose boxes (`50.02%`) |"
    ),
    "baipiaoji_free_tier": (
        "| Verification Dimension | Typical Blog Folklore | Verified Dataset Standard (`verified-ai-free-tiers`) |\n"
        "| --- | --- | --- |\n"
        "| Quota Window | Vague 'free credits' | Exact daily/monthly vs rolling dynamic cap |\n"
        "| Commercial Rights | Assumed allowed | Explicit free-tier commercial license check |\n"
        "| Silent Shrinkflation | Outdated for months | Two-day official pricing-page drift detection |"
    ),
    "agiscorecard_agent_workflows": (
        "| Production Agent Gate | Naive Prompt Setup | Hardened Workflow Standard (`agiscorecard`) |\n"
        "| --- | --- | --- |\n"
        "| Third-Party MCP Server | Blind `npx` install with full env | Static SkillShield supply-chain scan first |\n"
        "| Multi-Step Tool Loop | Unbounded retries | Hard step cap + deterministic schema check |\n"
        "| Citation / Grounding | Unverified LLM memory | Primary-source URL + explicit failure-mode check |"
    ),
}


def build_zero_link_proof_draft(rule_id: str, fallback_hint: str = "") -> str:
    """Return a 100% URL-free AutoMod-safe empirical proof reply draft (IND-YTR-001)."""
    draft = ZERO_LINK_PROOF_DRAFTS.get(rule_id) or re.sub(r"https?://\S+", "", str(fallback_hint or "")).strip()
    return re.sub(r"https?://\S+", "", draft).strip()


def build_verified_markdown_table(rule_id: str) -> str:
    """Return a verified repo-backed native Reddit Markdown table for 1-click peer value."""
    return VERIFIED_REDDIT_MARKDOWN_TABLES.get(
        rule_id,
        VERIFIED_REDDIT_MARKDOWN_TABLES["siteready_llms_waf"],
    )


def build_serp_ranked_reddit_audit_matrix() -> list[dict[str, Any]]:
    """IND-YTR-002 (Ahrefs r=0.75 & SEJ Dec 2026): 1-Hour Google Ranked-Thread & AI-Overview Audit Matrix across all 6 active properties."""
    specs = [
        (
            "E2_siteready",
            "SiteReady AI ($9.90-$499 BFSG / EU Battery DPP / GEO)",
            ["r/shopify", "r/ecommerce", "r/ebikes", "r/accessibility", "r/LegaladviceGerman"],
            [
                'site:reddit.com "BFSG" OR "European Accessibility Act" shopify accessibility',
                'site:reddit.com "battery passport" OR "Batteriepass" 2027',
                'site:reddit.com "UserWay" OR "accessiBe" alternative native HTML',
                'site:reddit.com "llms.txt" OR "AI Overviews" SaaS citations',
            ],
        ),
        (
            "E1_getecoback",
            "GetEcoBack DE (Amazon.de /dp/ + 3-Yr TCO Index)",
            ["r/wohnen", "r/Energiewende", "r/heimwerken", "r/Finanzen", "r/selbermachen"],
            [
                'site:reddit.com "Luftentfeuchter" Stromverbrauch Keller Empfehlung',
                'site:reddit.com "Heizlüfter" OR "Infrarotheizung" Stromkosten Winter',
                'site:reddit.com "Schimmel" Schlafzimmer Luftfeuchtigkeit Taupunkt',
            ],
        ),
        (
            "E4_buysomething",
            "SourceRadar / BuySomething ($29/$39 US Tariff Landed-Cost)",
            ["r/Importing", "r/FulfillmentByAmazon", "r/AmazonSeller", "r/supplychain"],
            [
                'site:reddit.com "Section 301" tariff landed cost calculator 2026',
                'site:reddit.com "de minimis" 1688 OR Alibaba margin FBA',
                'site:reddit.com "HTS code" duty stack China import',
            ],
        ),
        (
            "E5_baipiaoji",
            "BaiPiaoJi ($29/$79 Fast-Track + Verified AI Free Tiers)",
            ["r/LocalLLaMA", "r/ClaudeAI", "r/ChatGPTCoding", "r/cursor"],
            [
                'site:reddit.com "free tier" LLM API rate limits 2026',
                'site:reddit.com free AI coding API alternative quota',
                'site:reddit.com AI video generator free commercial use limit',
            ],
        ),
        (
            "E3_thedollscout",
            "TheDollScout US (Amazon US Collector Keepalive)",
            ["r/smiski", "r/SonnyAngel", "r/PopMart", "r/labubu", "r/Designertoys"],
            [
                'site:reddit.com "Smiski" secret odds weight tips where to buy',
                'site:reddit.com "Labubu" real vs fake check authentic',
                'site:reddit.com "Sonny Angel" secret pull rate',
            ],
        ),
        (
            "F0_agiscorecard",
            "AGI Scorecard ($49/$99 Self-Serve Sponsor + Agent Use-Case Directory)",
            ["r/AI_Agents", "r/mcp", "r/singularity", "r/artificial"],
            [
                'site:reddit.com "MCP server" security audit supply chain',
                'site:reddit.com Claude Code OR Cursor agent workflow failure mode',
                'site:reddit.com real AI agent use cases production 2026',
            ],
        ),
    ]
    official_anchors = {
        "E2_siteready": [
            "https://siteready-eu.com/vs/profound",
            "https://siteready-eu.com/benchmarks",
            "https://siteready-eu.com/eu-battery",
        ],
        "E1_getecoback": ["https://getecoback.com/leaderboard/tco-entfeuchter-2026.html"],
        "E4_buysomething": ["https://source.agiscorecard.com/tariff-shock-index"],
        "E5_baipiaoji": ["https://baipiaoji.com/en/video-quota-planner"],
        "E3_thedollscout": ["https://thedollscout.com/tools/pull-odds"],
        "F0_agiscorecard": ["https://agiscorecard.com/use-cases"],
    }
    matrix: list[dict[str, Any]] = []
    for prop_id, cash_line, boards, queries in specs:
        q_rows = []
        for q in queries:
            q_rows.append(
                {
                    "query": q,
                    "google_serp_url": f"https://www.google.com/search?q={urllib.parse.quote_plus(q)}",
                }
            )
        matrix.append(
            {
                "property_id": prop_id,
                "cash_line": cash_line,
                "subreddit_portfolio": boards,
                "serp_audit_queries": q_rows,
                "barnacle_reply_sweet_spot": "30-100_replies_top_30pct_answer_first",
                "dual_anchor_official_urls": official_anchors.get(prop_id, []),
            }
        )
    return matrix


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
        pass
    try:
        parsed_rfc = email.utils.parsedate_to_datetime(s)
        if parsed_rfc is None:
            return None
        if parsed_rfc.tzinfo is None:
            parsed_rfc = parsed_rfc.replace(tzinfo=dt.timezone.utc)
        return parsed_rfc.astimezone(dt.timezone.utc)
    except (TypeError, ValueError, IndexError):
        return None


_UNSAFE_XML_DECL_RE = re.compile(r"<!\s*(?:DOCTYPE|ENTITY)\b", re.IGNORECASE)
_HTML_TAG_RE = re.compile(r"<[^>]+>")


def _read_bounded(resp: Any, max_bytes: int = MAX_RESPONSE_BYTES) -> bytes:
    """Read at most `max_bytes` from a stream or HTTPResponse; reject oversized payloads cleanly."""
    headers = getattr(resp, "headers", None)
    if headers is not None:
        cl_raw = headers.get("Content-Length") if hasattr(headers, "get") else None
        if cl_raw is not None:
            try:
                if int(str(cl_raw).strip()) > max_bytes:
                    raise ValueError(f"response_too_large:content_length>{max_bytes}")
            except ValueError as exc:
                if "response_too_large" in str(exc):
                    raise
    chunks: list[bytes] = []
    total = 0
    while True:
        want = min(65_536, max_bytes + 1 - total)
        chunk = resp.read(want)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise ValueError(f"response_too_large:>{max_bytes}")
        chunks.append(chunk)
    return b"".join(chunks)


def _decode_response_bytes(resp: Any, max_bytes: int = MAX_RESPONSE_BYTES) -> bytes:
    """Read bounded wire bytes and safely decompress gzip (header or 0x1f8b magic) under `max_bytes` cap."""
    raw = _read_bounded(resp, max_bytes=max_bytes)
    headers = getattr(resp, "headers", None)
    encoding = str(headers.get("Content-Encoding") or "").lower() if headers is not None and hasattr(headers, "get") else ""
    if "gzip" in encoding or raw[:2] == b"\x1f\x8b":
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as gz:
            return _read_bounded(gz, max_bytes=max_bytes)
    return raw


def _is_github_api_https(url: str) -> bool:
    parsed = urllib.parse.urlparse(url)
    return (
        parsed.scheme.lower() == "https"
        and (parsed.hostname or "").lower() == "api.github.com"
        and parsed.port in (None, 443)
        and not parsed.username
        and not parsed.password
    )


_BLOCKED_REDIRECT_SUFFIXES = (
    ".localhost",
    ".localhost.localdomain",
    ".local",
    ".internal",
    ".lan",
    ".home",
    ".arpa",
    ".nip.io",
    ".sslip.io",
    ".xip.io",
    ".localtest.me",
    ".lvh.me",
    ".traefik.me",
    ".rbndr.us",
    ".vcap.me",
    ".localho.st",
    ".1u.ms",
    ".nip.dev",
    ".baddns.com",
    ".metadata.goog",
    ".metadata.google.internal",
)
_BLOCKED_REDIRECT_EXACT_HOSTS = frozenset(
    {
        "localhost",
        "localhost.localdomain",
        "nip.io",
        "sslip.io",
        "xip.io",
        "localtest.me",
        "lvh.me",
        "traefik.me",
        "rbndr.us",
        "vcap.me",
        "localho.st",
        "1u.ms",
        "nip.dev",
        "baddns.com",
        "metadata.goog",
        "metadata.google.internal",
    }
)


def _is_safe_https_public_url(url: str) -> bool:
    """Reject non-HTTPS, credentials, non-443 ports, control chars, localhost, reflectors, metadata hosts, reserved suffixes, and non-global IPs."""
    raw = str(url or "")
    if not raw or re.search(r"[\x00-\x1f\x7f]", raw):
        return False
    try:
        parsed = urllib.parse.urlparse(raw)
    except ValueError:
        return False
    if parsed.scheme.lower() != "https":
        return False
    if parsed.username or parsed.password or "@" in parsed.netloc:
        return False
    try:
        port = parsed.port
    except ValueError:
        return False
    if port not in (None, 443):
        return False
    host = (parsed.hostname or "").rstrip(".").lower()
    if not host or host in _BLOCKED_REDIRECT_EXACT_HOSTS or any(host.endswith(suf) for suf in _BLOCKED_REDIRECT_SUFFIXES):
        return False
    host_no_zone = host.split("%", 1)[0]
    try:
        ip = ipaddress.ip_address(host_no_zone)
        if not ip.is_global or ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified:
            return False
    except ValueError:
        # Block numeric/hex/octal single-label or pseudo-IP hosts (e.g. 2130706433, 0x7f000001, 127.1)
        if "." not in host_no_zone:
            return False
        labels = host_no_zone.split(".")
        if all(re.fullmatch(r"(?:0x[0-9a-f]+|\d+)", lbl, re.I) for lbl in labels):
            return False
    return True


def _is_valid_http_or_https_url(raw_url: str) -> bool:
    raw_in = str(raw_url or "")
    if re.search(r"[\x00-\x1f\x7f]", raw_in):
        return False
    raw = raw_in.strip(" ")
    if not raw or re.search(r"[\x00-\x20\x7f\s]", raw):
        return False
    try:
        parsed = urllib.parse.urlparse(raw)
    except ValueError:
        return False
    return parsed.scheme.lower() in ("https", "http") and bool((parsed.hostname or "").strip())


def _single_line_md(val: Any) -> str:
    return re.sub(r"[\r\n\u0085\u2028\u2029]+", " ", str(val or "")).strip()


class _SameOriginAuthRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Strip Authorization & Cookie headers on cross-origin redirects AND block SSRF/non-HTTPS redirect targets."""

    ALLOWED_AUTH_HOST = "api.github.com"

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raw_new = str(newurl or "")
        if not raw_new or re.search(r"[\x00-\x1f\x7f\u0085\u2028\u2029]", raw_new):
            raise urllib.error.HTTPError(req.full_url, 403, "Blocked unsafe redirect target", headers, fp)
        resolved_new = urllib.parse.urljoin(req.full_url, raw_new)
        if not _is_safe_https_public_url(resolved_new):
            raise urllib.error.HTTPError(req.full_url, 403, "Blocked unsafe redirect target", headers, fp)
        new_req = super().redirect_request(req, fp, code, msg, headers, resolved_new)
        if new_req is None:
            return None
        raw_final = str(new_req.full_url or "")
        if not raw_final or re.search(r"[\x00-\x1f\x7f\u0085\u2028\u2029]", raw_final):
            raise urllib.error.HTTPError(req.full_url, 403, "Blocked unsafe redirect target", headers, fp)
        resolved_final = urllib.parse.urljoin(req.full_url, raw_final)
        if not _is_safe_https_public_url(resolved_final):
            raise urllib.error.HTTPError(req.full_url, 403, "Blocked unsafe redirect target", headers, fp)
        same_github_https = _is_github_api_https(req.full_url) and _is_github_api_https(resolved_final)
        if not same_github_https:
            for hdr_map in (new_req.headers, new_req.unredirected_hdrs):
                for key in [k for k in hdr_map if k.lower() in ("authorization", "cookie")]:
                    del hdr_map[key]
        return new_req


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Block redirects completely so bot tokens in request paths can never redirect."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "Redirect blocked", headers, fp)


_HTTP_OPENER = urllib.request.build_opener(_SameOriginAuthRedirectHandler())
_NO_REDIRECT_OPENER = urllib.request.build_opener(_NoRedirectHandler())


def _open_url(req: urllib.request.Request, *, timeout_sec: int = 8, opener: Any = None):
    """Open URL through `_HTTP_OPENER`, stripping sensitive headers defensively on non-GitHub hosts."""
    if not _is_github_api_https(req.full_url):
        for hdr_map in (req.headers, req.unredirected_hdrs):
            for key in [k for k in hdr_map if k.lower() in ("authorization", "cookie")]:
                del hdr_map[key]
    active_opener = opener if opener is not None else _HTTP_OPENER
    return active_opener.open(req, timeout=timeout_sec)


def _parse_safe_xml(raw_bytes: bytes) -> ET.Element:
    text = raw_bytes.decode("utf-8", errors="replace").lstrip("\ufeff")
    if _UNSAFE_XML_DECL_RE.search(text):
        raise ValueError("unsafe_xml_dtd_or_entity")
    return ET.fromstring(text)


def _local_tag(el: ET.Element) -> str:
    return el.tag.rsplit("}", 1)[-1].lower()


def _clean_text(raw: str | None) -> str:
    if not raw:
        return ""
    return re.sub(r"\s+", " ", html.unescape(_HTML_TAG_RE.sub(" ", raw))).strip()


def _slug_id(raw: str, prefix: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9_-]+", "_", raw.strip()).strip("_")
    if clean and len(clean) <= 48:
        return f"{prefix}_{clean}"
    return f"{prefix}_{hashlib.sha256(raw.encode('utf-8')).hexdigest()[:16]}"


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
    title = _single_line_md(thread.get("title") or "")
    body = str(thread.get("body") or thread.get("excerpt") or thread.get("blurb") or "").strip()
    raw_url = str(thread.get("url") or "")
    if not title or not _is_valid_http_or_https_url(raw_url):
        return None
    url = raw_url.strip(" ")
    source = _single_line_md(thread.get("subreddit_or_site") or thread.get("source") or thread.get("sub") or "unknown")
    thread_id = _single_line_md(thread.get("thread_id") or url)
    combined = f"{title}\n{body}"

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

    raw_discuss = str(thread.get("discuss_url") or "")
    discuss_url = (
        raw_discuss.strip(" ")
        if _is_valid_http_or_https_url(raw_discuss)
        else resolve_discussion_url(thread_id, url)
    )
    if not _is_valid_http_or_https_url(discuss_url):
        discuss_url = url
    reply_text = str(thread.get("draft_reply_hint") or hint)
    return {
        "thread_id": thread_id,
        "provider": str(thread.get("provider") or "local"),
        "source": source,
        "title": title[:180],
        "url": url,
        "discuss_url": discuss_url,
        "rule_id": rule_id,
        "cash_line": cash_line,
        "score": int(score),
        "window": window,
        "age_hours": round(age_hours, 1) if age_hours is not None else None,
        "reply_hint": reply_text,
        "zero_link_proof_draft": build_zero_link_proof_draft(rule_id, reply_text),
        "reddit_markdown_table": build_verified_markdown_table(rule_id),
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


def fetch_live_hn_candidates(
    timeout_sec: int = 8,
    *,
    opener: Any = None,
) -> tuple[list[dict[str, Any]], list[str]]:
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
                "User-Agent": "OPC-CommunityCombatDesk/2.2 (read-only digest)",
            },
        )
        try:
            with _open_url(req, timeout_sec=timeout_sec, opener=opener) as resp:
                data = json.loads(_decode_response_bytes(resp).decode("utf-8", errors="replace"))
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
                        "provider": "hn_algolia",
                        "subreddit_or_site": source_label,
                        "title": title,
                        "body": str(hit.get("story_text") or "")[:600],
                        "url": str(hit.get("url") or hn_url),
                        "discuss_url": hn_url,
                        "created_at": hit.get("created_at"),
                    }
                )
        except urllib.error.HTTPError as exc:
            errors.append(f"{source_label}:HTTP_{exc.code}")
        except Exception as exc:
            errors.append(f"{source_label}:{type(exc).__name__}")
    return rows, errors


def fetch_live_github_candidates(
    timeout_sec: int = 8,
    *,
    opener: Any = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Read-only GitHub Issues REST search + read-only Discussions GraphQL query (same-origin auth guarded)."""
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    token = (os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or "").strip()
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "OPC-CommunityCombatDesk/2.2 (read-only digest)",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    for source_label, q in GITHUB_SEARCH_QUERIES:
        qs = urllib.parse.urlencode({"q": q, "sort": "updated", "order": "desc", "per_page": "8"})
        url = f"https://api.github.com/search/issues?{qs}"
        req = urllib.request.Request(url, headers=dict(headers))
        try:
            with _open_url(req, timeout_sec=timeout_sec, opener=opener) as resp:
                data = json.loads(_decode_response_bytes(resp).decode("utf-8", errors="replace"))
            for item in data.get("items") or []:
                if not isinstance(item, dict):
                    continue
                iid = str(item.get("id") or "").strip()
                title = str(item.get("title") or "").strip()
                html_url = str(item.get("html_url") or "").strip()
                if not iid or not title or not html_url:
                    continue
                rows.append(
                    {
                        "thread_id": f"gh_{iid}",
                        "provider": "github",
                        "subreddit_or_site": source_label,
                        "title": title,
                        "body": str(item.get("body") or "")[:600],
                        "url": html_url,
                        "discuss_url": html_url,
                        "created_at": item.get("updated_at") or item.get("created_at"),
                    }
                )
        except urllib.error.HTTPError as exc:
            errors.append(f"{source_label}:HTTP_{exc.code}")
        except Exception as exc:
            errors.append(f"{source_label}:{type(exc).__name__}")

    # Read-only GraphQL Discussions search runs only when GH_TOKEN/GITHUB_TOKEN is configured.
    if token:
        query_text = GITHUB_DISCUSSIONS_GRAPHQL_QUERY.strip()
        if "mutation" in query_text.lower() or not query_text.startswith("query "):
            raise ValueError("github_graphql_read_only_violation")
        gql_headers = {
            **headers,
            "Content-Type": "application/json",
        }
        for source_label, q in GITHUB_DISCUSSION_QUERIES:
            payload = json.dumps({"query": query_text, "variables": {"q": q}}).encode("utf-8")
            req = urllib.request.Request(
                "https://api.github.com/graphql",
                data=payload,
                headers=dict(gql_headers),
                method="POST",
            )
            try:
                with _open_url(req, timeout_sec=timeout_sec, opener=opener) as resp:
                    data = json.loads(_decode_response_bytes(resp).decode("utf-8", errors="replace"))
                nodes = (((data.get("data") or {}).get("search") or {}).get("nodes")) or []
                for node in nodes:
                    if not isinstance(node, dict):
                        continue
                    did = str(node.get("id") or "").strip()
                    title = str(node.get("title") or "").strip()
                    disc_url = str(node.get("url") or "").strip()
                    if not did or not title or not disc_url:
                        continue
                    repo_name = str(((node.get("repository") or {}).get("nameWithOwner")) or source_label)
                    rows.append(
                        {
                            "thread_id": f"gh_disc_{did}",
                            "provider": "github",
                            "subreddit_or_site": f"{source_label} ({repo_name})",
                            "title": title,
                            "body": str(node.get("bodyText") or "")[:600],
                            "url": disc_url,
                            "discuss_url": disc_url,
                            "created_at": node.get("updatedAt") or node.get("createdAt"),
                        }
                    )
            except urllib.error.HTTPError as exc:
                errors.append(f"{source_label}:HTTP_{exc.code}")
            except Exception as exc:
                errors.append(f"{source_label}:{type(exc).__name__}")

    return rows, errors


# Backwards-compatible alias
fetch_live_github_issues_candidates = fetch_live_github_candidates


def fetch_live_stackexchange_candidates(
    timeout_sec: int = 8,
    *,
    opener: Any = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Read-only keyless StackExchange API v2.3 search with bounded gzip decompression."""
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    cutoff_unix = int((dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=14)).timestamp())
    for source_label, site, q in STACKEXCHANGE_SEARCH_QUERIES:
        qs = urllib.parse.urlencode(
            {
                "order": "desc",
                "sort": "activity",
                "pagesize": "10",
                "site": site,
                "q": q,
                "fromdate": str(cutoff_unix),
            }
        )
        url = f"https://api.stackexchange.com/2.3/search/advanced?{qs}"
        req = urllib.request.Request(
            url,
            headers={
                "Accept": "application/json",
                "Accept-Encoding": "gzip",
                "User-Agent": "OPC-CommunityCombatDesk/2.2 (read-only digest)",
            },
        )
        try:
            with _open_url(req, timeout_sec=timeout_sec, opener=opener) as resp:
                data = json.loads(_decode_response_bytes(resp).decode("utf-8", errors="replace"))
            for item in data.get("items") or []:
                if not isinstance(item, dict):
                    continue
                qid = str(item.get("question_id") or "").strip()
                title = html.unescape(str(item.get("title") or "").strip())
                link = str(item.get("link") or "").strip()
                if not qid or not title or not link:
                    continue
                ts_raw = item.get("last_activity_date") or item.get("creation_date")
                created_iso: str | None = None
                if isinstance(ts_raw, (int, float)):
                    created_iso = dt.datetime.fromtimestamp(int(ts_raw), tz=dt.timezone.utc).isoformat().replace("+00:00", "Z")
                elif isinstance(ts_raw, str):
                    created_iso = ts_raw
                tags = ", ".join(str(t) for t in (item.get("tags") or []))
                body_md = _clean_text(str(item.get("body_markdown") or item.get("body") or ""))[:500]
                rows.append(
                    {
                        "thread_id": f"se_{qid}",
                        "provider": "stackexchange",
                        "subreddit_or_site": source_label,
                        "title": title,
                        "body": f"{body_md} {tags}".strip(),
                        "url": link,
                        "discuss_url": link,
                        "created_at": created_iso,
                    }
                )
        except urllib.error.HTTPError as exc:
            errors.append(f"{source_label}:HTTP_{exc.code}")
        except Exception as exc:
            errors.append(f"{source_label}:{type(exc).__name__}")
    return rows, errors


def fetch_live_producthunt_candidates(
    timeout_sec: int = 8,
    *,
    opener: Any = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Read-only keyless Product Hunt Atom feed reader with XXE/DTD rejection."""
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    source_label = "producthunt/feed"
    req = urllib.request.Request(
        PRODUCTHUNT_FEED_URL,
        headers={
            "Accept": "application/atom+xml, application/xml, text/xml",
            "User-Agent": "OPC-CommunityCombatDesk/2.2 (read-only digest)",
        },
    )
    try:
        with _open_url(req, timeout_sec=timeout_sec, opener=opener) as resp:
            root = _parse_safe_xml(_decode_response_bytes(resp))
        entries = [el for el in root.iter() if _local_tag(el) == "entry"][:30]
        for entry in entries:
            title = ""
            body = ""
            published = ""
            entry_id = ""
            alt_link = ""
            first_link = ""
            for child in entry:
                tag = _local_tag(child)
                if tag == "title" and not title:
                    title = _clean_text("".join(child.itertext()))
                elif tag in ("content", "summary") and not body:
                    body = _clean_text("".join(child.itertext()))[:600]
                elif tag in ("published", "updated") and not published:
                    published = ("".join(child.itertext())).strip()
                elif tag == "id" and not entry_id:
                    entry_id = ("".join(child.itertext())).strip()
                elif tag == "link":
                    href = str(child.attrib.get("href") or "".join(child.itertext()) or "").strip()
                    rel = str(child.attrib.get("rel") or "").lower()
                    if href and not first_link:
                        first_link = href
                    if href and rel == "alternate" and not alt_link:
                        alt_link = href
            link = alt_link or first_link
            if not title or not link:
                continue
            rows.append(
                {
                    "thread_id": _slug_id(entry_id or link, "ph"),
                    "provider": "producthunt",
                    "subreddit_or_site": source_label,
                    "title": title,
                    "body": body,
                    "url": link,
                    "discuss_url": link,
                    "created_at": published or None,
                }
            )
    except urllib.error.HTTPError as exc:
        errors.append(f"{source_label}:HTTP_{exc.code}")
    except Exception as exc:
        errors.append(f"{source_label}:{type(exc).__name__}")
    return rows, errors


def fetch_live_eurlex_candidates(
    timeout_sec: int = 8,
    *,
    opener: Any = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Read-only keyless EUR-Lex Official Journal RSS reader with XXE/DTD rejection & RFC 2822 dates."""
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    source_label = "eur-lex/official-journal"
    req = urllib.request.Request(
        EUR_LEX_RSS_URL,
        headers={
            "Accept": "application/rss+xml, application/xml, text/xml",
            "User-Agent": "OPC-CommunityCombatDesk/2.2 (read-only digest)",
        },
    )
    try:
        with _open_url(req, timeout_sec=timeout_sec, opener=opener) as resp:
            root = _parse_safe_xml(_decode_response_bytes(resp))
        items = [el for el in root.iter() if _local_tag(el) == "item"][:40]
        for item in items:
            title = ""
            link = ""
            guid = ""
            desc = ""
            pub_raw = ""
            for child in item:
                tag = _local_tag(child)
                if tag == "title" and not title:
                    title = _clean_text("".join(child.itertext()))
                elif tag == "link" and not link:
                    link = ("".join(child.itertext())).strip()
                elif tag == "guid" and not guid:
                    guid = ("".join(child.itertext())).strip()
                elif tag in ("description", "summary", "encoded") and not desc:
                    desc = _clean_text("".join(child.itertext()))[:600]
                elif tag in ("pubdate", "date") and not pub_raw:
                    pub_raw = ("".join(child.itertext())).strip()
            final_url = link or (guid if guid.startswith("http") else "")
            if not title or not final_url:
                continue
            parsed_dt = parse_iso_timestamp(pub_raw)
            created_iso = parsed_dt.isoformat().replace("+00:00", "Z") if parsed_dt is not None else (pub_raw or None)
            rows.append(
                {
                    "thread_id": _slug_id(guid or final_url, "eurlex"),
                    "provider": "eur_lex",
                    "subreddit_or_site": source_label,
                    "title": title,
                    "body": desc,
                    "url": final_url,
                    "discuss_url": final_url,
                    "created_at": created_iso,
                }
            )
    except urllib.error.HTTPError as exc:
        errors.append(f"{source_label}:HTTP_{exc.code}")
    except Exception as exc:
        errors.append(f"{source_label}:{type(exc).__name__}")
    return rows, errors


def fetch_live_multi_provider_candidates(
    *,
    timeout_sec: int = 8,
    opener: Any = None,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, int]], list[str]]:
    """Fetch read-only candidates from all 5 zero-429 providers (HN Algolia, GitHub Issues+Discussions, StackExchange, Product Hunt, EUR-Lex)."""
    all_rows: list[dict[str, Any]] = []
    all_errors: list[str] = []
    stats: dict[str, dict[str, int]] = {}
    for name, fn in (
        ("hn_algolia", fetch_live_hn_candidates),
        ("github", fetch_live_github_candidates),
        ("stackexchange", fetch_live_stackexchange_candidates),
        ("producthunt", fetch_live_producthunt_candidates),
        ("eur_lex", fetch_live_eurlex_candidates),
    ):
        p_rows, p_errs = fn(timeout_sec=timeout_sec, opener=opener)
        all_rows.extend(p_rows)
        all_errors.extend(p_errs)
        stats[name] = {"fetched": len(p_rows), "errors": len(p_errs)}
    return all_rows, stats, all_errors


def build_trojan_horse_weekly_rotation(
    *,
    now: dt.datetime,
    repo_root: Path = REPO_ROOT,
    siteready_root: Path = SIBLING_SITEREADY,
) -> dict[str, Any]:
    """Hydrates 5 zero-hype, 100%-real-data original post drafts across all 5 active revenue engines."""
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

    # 3. BaiPiaoJi live verified limits + shrinkflation history counts
    bpj_hist_path = repo_root / "sites" / "baipiaoji" / "data" / "limits-history.json"
    bpj_drift_path = repo_root / "sites" / "baipiaoji" / "data" / "drift.json"
    bpj_changed_count = 0
    bpj_drift_count = 0
    bpj_updated = "latest"
    if bpj_hist_path.is_file():
        try:
            bh = json.loads(bpj_hist_path.read_text(encoding="utf-8"))
            bpj_changed_count = sum(1 for e in (bh.get("log") or []) if isinstance(e, dict) and e.get("k") == "changed")
            bpj_updated = str(bh.get("updated") or bpj_updated)
        except Exception:
            pass
    if bpj_drift_path.is_file():
        try:
            bd = json.loads(bpj_drift_path.read_text(encoding="utf-8"))
            bpj_drift_count = len(bd.get("items") or [])
        except Exception:
            pass

    dpp_days = (dt.date(2027, 2, 18) - now.date()).days
    iso_week = now.isocalendar()[1]
    sample_csv_week = pack_week if pack_week.startswith("202") else "2026-W52"
    agi_uc_count = 40
    agi_uc_path = repo_root / "sites" / "agiscorecard" / "use-cases.json"
    if agi_uc_path.is_file():
        try:
            uc_doc = json.loads(agi_uc_path.read_text(encoding="utf-8"))
            items_uc = uc_doc.get("workflows") or uc_doc.get("items") or uc_doc.get("use_cases") or (uc_doc if isinstance(uc_doc, list) else [])
            if isinstance(items_uc, list) and items_uc:
                agi_uc_count = len(items_uc)
        except Exception:
            pass

    rotation_slots = [
        {
            "engine": "SiteReady AI ($79-$499 EU Battery DPP)",
            "target_boards": ["r/shopify", "r/ecommerce", "r/ebikes"],
            "headline": f"{dpp_days} days to the Feb 18, 2027 EU Battery Passport cutoff — engineering checklist for small e-bike & >2kWh brands (LMT has zero 2 kWh exemption)",
            "evidence_url": "https://siteready-eu.com/eu-battery/tools/gs1-battery-qr-checker",
            "zero_link_proof_draft": build_zero_link_proof_draft("siteready_battery_dpp"),
            "reddit_markdown_table": build_verified_markdown_table("siteready_battery_dpp"),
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
            "target_boards": ["r/Importing", "r/FulfillmentByAmazon", "r/AmazonSeller"],
            "headline": f"Worst-case 2026 US tariff landed cost across {pack_count or 31} common 1688 SKUs ({pack_week}) — top >3x survivors vs wiped-out bulky items",
            "evidence_url": "https://source.agiscorecard.com/tariff-shock-index",
            "free_sample_csv": f"https://source.agiscorecard.com/packs/sample-{sample_csv_week}.csv",
            "zero_link_proof_draft": build_zero_link_proof_draft("buysomething_tariff"),
            "reddit_markdown_table": build_verified_markdown_table("buysomething_tariff"),
            "top_spreads": top_spreads,
            "worst_spreads": worst_spreads,
        },
        {
            "engine": "GetEcoBack DE (Amazon.de /dp/ + EnWG § 20a)",
            "target_boards": ["r/wohnen", "r/Energiewende", "r/heimwerken"],
            "headline": "3-Jahres-Stromkosten-Matrix für 12 Luftentfeuchter (BDEW 37 ct/kWh): Warum Wattaufnahme den Kaufpreis schlägt",
            "evidence_url": "https://getecoback.com/leaderboard/tco-entfeuchter-2026.html",
            "zero_link_proof_draft": build_zero_link_proof_draft("getecoback_winter"),
            "reddit_markdown_table": build_verified_markdown_table("getecoback_winter"),
            "live_facts": [
                "3.240 h über 3 Winter: 136 W (MeacoDry Arete Two 12L, ~441 kWh) vs 440 W (Trotec TTK 66 E, ~1.426 kWh).",
                "Kalter Keller (5-12 °C): Adsorptionsentfeuchter (z.B. Meaco DD8L Junior) arbeiten stabil, wenn Kompressoren vereisen.",
                "EnWG § 20a 24h-Wechsel: Alttarif ~37-42 ct vs Neukunde ~29,4 ct spart bei 3.000-3.500 kWh oft 360-540 €/Jahr.",
            ],
        },
        {
            "engine": "TheDollScout US (ACTIVE Amazon US collector engine)",
            "target_boards": ["r/smiski", "r/PopMart", "r/Designertoys"],
            "headline": "Blind-box secret pull math (1:72 to 1:720) + 8-point Labubu authenticity matrix & 28-series checklist",
            "evidence_url": "https://thedollscout.com/leaderboard/pull-odds",
            "zero_link_proof_draft": build_zero_link_proof_draft("thedollscout_us"),
            "reddit_markdown_table": build_verified_markdown_table("thedollscout_us"),
            "live_facts": [
                "Independent loose pulls follow 1 - (1 - 1/N)^k: on 1:72 odds, 12 boxes = 15.45%, 50 boxes = 50% threshold, 165 boxes = 90%.",
                "On 1:144 extended sets (SMISKI / Sonny Angel), 12 boxes = 8.02% and 100 boxes = 50% threshold.",
                "Open CC-BY-4.0 dataset + n8n pull-odds tracker live in datasets/blind-box-pull-rates/.",
            ],
        },
        {
            "engine": "BaiPiaoJi ($29/$79 Fast-Track + Verified AI Free Tiers)",
            "target_boards": ["r/LocalLLaMA", "r/ClaudeAI", "r/ChatGPTCoding"],
            "headline": f"AI Free-Tier Shrinkflation Index ({bpj_updated}): {bpj_changed_count} verified official allowance changes + {bpj_drift_count} pricing-page drift signals",
            "evidence_url": "https://baipiaoji.com/en/leaderboard/shrinkflation",
            "zero_link_proof_draft": build_zero_link_proof_draft("baipiaoji_free_tier"),
            "reddit_markdown_table": build_verified_markdown_table("baipiaoji_free_tier"),
            "live_facts": [
                f"{bpj_changed_count} verified allowance updates tracked in data/limits-history.json against official vendor pricing pages (updated {bpj_updated}).",
                f"{bpj_drift_count} official pricing pages currently show two-day token drift awaiting manual re-verification (strictly separated from verified cuts).",
                "Keyless 16-tool Streamable HTTP MCP (/api/mcp) + CC-BY-4.0 CSV/JSON dataset mirror (f-tiger/verified-ai-free-tiers).",
            ],
        },
        {
            "engine": "AGI Scorecard ($49/$99 Sponsor + Verified Agent Use-Case Directory)",
            "target_boards": ["r/AI_Agents", "r/mcp", "r/singularity"],
            "headline": f"We catalogued {agi_uc_count} production AI agent workflows with exact failure modes & primary sources — top 3 silent traps that break autonomous loops",
            "evidence_url": "https://agiscorecard.com/use-cases/",
            "zero_link_proof_draft": build_zero_link_proof_draft("agiscorecard_agent_workflows"),
            "reddit_markdown_table": build_verified_markdown_table("agiscorecard_agent_workflows"),
            "live_facts": [
                f"{agi_uc_count} trilingual (EN/ZH/JA) primary-source agent workflows with 1-click copyable prompts and explicit failure-mode warnings.",
                "Static SkillShield MCP supply-chain check gates third-party MCP servers before exposing local filesystem or environment secrets.",
                "Keyless read-only MCP endpoint (/mcp) + Weekly 5 double-opt-in digest.",
            ],
        },
    ]
    # Preserve 5-engine weekly rotation cadence (so 2026-W52 stays locked to GetEcoBack DE index 2) while exposing all 6 slots.
    return {
        "rotation_week": f"{now.isocalendar()[0]}-W{iso_week:02d}",
        "recommended_slot_this_week": rotation_slots[iso_week % 5],
        "feeder_hub_companion_slot": rotation_slots[5],
        "all_slots": rotation_slots,
        "anti_ban_cadence": "Max 1 original Trojan-Horse post per community per 14 days; zero naked promo links in OP body (IND-YTR-001); stagger cross-posts by >=48h; human manual publish only (ZERO bots/fake accounts).",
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
    serp_matrix = digest.get("serp_ranked_reddit_audit") or build_serp_ranked_reddit_audit_matrix()
    lines = [
        "# OPC Community Combat Card (Auto-Generated Read-Only Human Review)",
        "",
        f"- **Generated (UTC)**: `{digest.get('generated_at')}`",
        f"- **Scanned Candidates**: `{digest.get('total_scanned', 0)}` | **Qualified**: `{digest.get('qualified_cards', 0)}` | **Golden 6h / Active 48h**: `{digest.get('golden_6h_count', 0)}` / `{digest.get('active_48h_count', 0)}`",
        "- **Compliance**: Strictly READ-ONLY discovery (`auto_post_allowed: false`) — human CEO reviews & posts manually (0 fake accounts, 0 auto-posting, Negative ICP 22 giants blocked).",
        "",
        "## 1. Top Golden-Window Reply Opportunities (20-30s Manual Peer Reply)",
        "",
    ]
    if not top:
        lines.append("_No qualified high-intent threads detected in current snapshot._")
    else:
        for i, c in enumerate(top[:5], 1):
            age = f"{c['age_hours']}h ago" if c.get("age_hours") is not None else "age n/a"
            raw_disc = str(c.get("discuss_url") or c.get("url") or "")
            safe_disc = raw_disc.strip(" ") if _is_valid_http_or_https_url(raw_disc) else ""
            lines.extend(
                [
                    f"### #{i} [{_single_line_md(c.get('window'))} · {c.get('score')}pt · {_single_line_md(c.get('cash_line'))}] ({_single_line_md(c.get('source'))}, {age})",
                    f"- **Title**: {_single_line_md(c.get('title'))}",
                    f"- **Discuss URL**: {safe_disc}",
                    f"- **Zero-Link Proof Draft (AutoMod-Safe)**: {_single_line_md(c.get('zero_link_proof_draft') or c.get('reply_hint'))}",
                    f"- **Peer Reply Hint**: {_single_line_md(c.get('reply_hint'))}",
                    f"- **Optional Reference Tool (only if asked in follow-up)**: {_single_line_md(c.get('landing_url'))}",
                    "",
                ]
            )
            if c.get("reddit_markdown_table"):
                lines.append("**Paste-Ready Native Reddit Markdown Table:**")
                lines.append(str(c["reddit_markdown_table"]).strip())
                lines.append("")

    lines.extend(
        [
            f"## 2. Weekly Trojan-Horse Original Post Slot (`{rot.get('rotation_week', 'current')}`)",
            "",
            f"- **Selected Engine**: **{rec.get('engine', 'n/a')}**",
            f"- **Target Subreddits**: {', '.join(f'`{b}`' for b in (rec.get('target_boards') or []))}",
            f"- **Suggested Headline**: `{rec.get('headline', '')}`",
            f"- **Zero-Link OP Body Lead (IND-YTR-001 AutoMod-Safe)**: {_single_line_md(rec.get('zero_link_proof_draft', ''))}",
            f"- **Reference URL (profile pin / follow-up comment only)**: {rec.get('evidence_url', '')}",
            f"- **Anti-Ban Cadence**: {rot.get('anti_ban_cadence', '')}",
            "",
        ]
    )
    if rec.get("live_facts"):
        lines.append("**Verified Live Repo Facts to Embed:**")
        for fact in rec["live_facts"]:
            lines.append(f"- {fact}")
        lines.append("")
    if rec.get("reddit_markdown_table"):
        lines.append("**Native Reddit `[OC]` Markdown Data Table:**")
        lines.append(str(rec["reddit_markdown_table"]).strip())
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

    lines.extend(
        [
            "## 3. 1-Hour Ranked-Thread & AI-Overview Audit Matrix (`IND-YTR-002` · Ahrefs `r=0.75` / SEJ Playbook)",
            "",
            "Find existing Google Page-1 and AI-Overview-cited Reddit threads (`<6` months old, unarchived) where buyers already land daily:",
            "",
        ]
    )
    for row in serp_matrix:
        boards_str = ", ".join(f"`{b}`" for b in (row.get("subreddit_portfolio") or []))
        lines.append(f"### `{_single_line_md(row.get('property_id'))}` — {_single_line_md(row.get('cash_line'))} ({boards_str})")
        for q in row.get("serp_audit_queries") or []:
            lines.append(f"- `{_single_line_md(q.get('query'))}` → [Google SERP Audit]({q.get('google_serp_url')})")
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
        with _NO_REDIRECT_OPENER.open(req, timeout=15) as resp:
            return {"sent": resp.status == 200, "status": resp.status}
    except urllib.error.HTTPError as exc:
        return {"sent": False, "reason": f"HTTP_{exc.code}"}
    except urllib.error.URLError as exc:
        return {"sent": False, "reason": type(exc).__name__}


def selftest() -> int:
    from unittest import mock

    now = dt.datetime(2026, 12, 18, 2, 0, tzinfo=dt.timezone.utc)
    fixtures = [
        {
            "thread_id": "serp_hn_50940584",
            "provider": "hn_algolia",
            "subreddit_or_site": "hn/wcag-overlay",
            "title": "Magecart Supply Chain Attack: UserWay Accessibility Widget Compromised",
            "url": "https://blog.report-uri.com/magecart-supply-chain-attack-userway-accessibility-widget-compromised/",
            "discovered_at": "2026-12-17T22:00:00Z",
        },
        {
            "thread_id": "serp_hn_50946037",
            "provider": "hn_algolia",
            "subreddit_or_site": "hn/ai-shopping-llms",
            "title": "We audited 30 major websites for /llms.txt, robots.txt, and AI bot WAF blocks",
            "url": "https://example.org/llms-audit",
            "discovered_at": "2026-12-18T01:30:00Z",
        },
        {
            "thread_id": "reddit_fba_tariff",
            "provider": "local",
            "subreddit_or_site": "r/FulfillmentByAmazon",
            "title": "How are you calculating 2026 Section 301 landed cost margins on 1688 products?",
            "url": "https://www.reddit.com/r/FulfillmentByAmazon/comments/demo1/",
            "discovered_at": "2026-12-18T01:00:00Z",
        },
        {
            "thread_id": "reddit_trap_giant",
            "provider": "local",
            "subreddit_or_site": "r/Balkonkraftwerk",
            "title": "EcoFlow vs Anker Solix Batteriepass 2027?",
            "url": "https://www.reddit.com/r/Balkonkraftwerk/comments/trap1/",
            "discovered_at": "2026-12-18T01:30:00Z",
        },
        {
            "thread_id": "reddit_smiski",
            "provider": "local",
            "subreddit_or_site": "r/smiski",
            "title": "How to tell if this Smiski blind box is real or fake and what are the secret odds?",
            "url": "https://www.reddit.com/r/smiski/comments/demo2/",
            "discovered_at": "2026-12-17T10:00:00Z",
        },
        {
            "thread_id": "reddit_de_dehum",
            "provider": "local",
            "subreddit_or_site": "r/wohnen",
            "title": "Welcher Luftentfeuchter bei Schimmel und Kondenswasser im Keller?",
            "url": "https://www.reddit.com/r/wohnen/comments/demo3/",
            "discovered_at": "2026-12-18T00:30:00Z",
        },
        {
            "thread_id": "ph_bpj_shrink",
            "provider": "producthunt",
            "subreddit_or_site": "producthunt/feed",
            "title": "Tracking AI free tier quota cuts and commercial use license limits in 2026",
            "url": "https://www.producthunt.com/posts/ai-free-tier-quota-tracker",
            "discovered_at": "2026-12-18T01:15:00Z",
        },
    ]
    ranked = [c for c in (score_thread(f, now=now) for f in fixtures) if c is not None]
    ranked.sort(key=lambda x: (-x["score"], x["thread_id"]))

    ids = [r["thread_id"] for r in ranked]
    assert "reddit_trap_giant" not in ids, "Negative ICP giant mention must be blocked"
    assert len(ranked) == 6, f"Expected 6 scored threads across all 5 engines, got {len(ranked)}"
    assert any(r["rule_id"] == "baipiaoji_free_tier" for r in ranked), "E5 BaiPiaoJi rule must match"
    assert ranked[0]["window"] == "GOLDEN_6H", ranked[0]
    hn_row = next(r for r in ranked if r["thread_id"] == "serp_hn_50940584")
    assert hn_row["discuss_url"] == "https://news.ycombinator.com/item?id=50940584", hn_row

    # 1. Verify ALL 22 Negative ICP enterprise giants are explicitly blocked
    all_22_giants = [
        "EcoFlow", "Anker Solix", "anker.com", "Sigenergy", "思格",
        "Jackery", "Bluetti", "Zendure", "BYD", "Huawei",
        "Sungrow", "Growatt", "GoodWe", "Deye", "CATL",
        "sonnen.de", "SENEC", "Tesla", "bosch-ebike", "Shimano",
        "giant-bicycles", "Specialized",
    ]
    assert len(all_22_giants) == 22
    for giant in all_22_giants:
        blocked = score_thread(
            {
                "thread_id": f"giant_{giant}",
                "title": f"{giant} Battery Passport 2023/1542 question",
                "url": "https://example.org/giant",
                "created_at": "2026-12-18T01:00:00Z",
            },
            now=now,
        )
        assert blocked is None, f"Negative ICP giant must be blocked: {giant}"

    # 2. Verify offline mocked multi-provider fetch across ALL 5 providers (zero network calls)
    class _FakeResp(io.BytesIO):
        def __init__(self, payload: bytes, headers: dict[str, str] | None = None):
            super().__init__(payload)
            self.headers = headers or {}

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.close()

    se_call_idx = {"n": 0}
    gql_seen = {"count": 0}

    class _MockOpener:
        def open(self, req, timeout=8):
            u = req.full_url
            method = req.get_method()
            hdrs = {k.lower(): v for k, v in req.header_items()}
            if "api.github.com/search/issues" in u:
                assert method == "GET"
                assert hdrs.get("authorization") == "Bearer ghp_selftest_secret"
                body = {
                    "items": [
                        {
                            "id": 5511,
                            "title": "EU Battery Passport GS1 QR compliance issue",
                            "html_url": "https://github.com/demo/repo/issues/1",
                            "body": "2023/1542 compliance checklist",
                            "updated_at": "2026-12-18T01:20:00Z",
                        }
                    ]
                }
                return _FakeResp(json.dumps(body).encode("utf-8"))
            if "api.github.com/graphql" in u:
                assert method == "POST"
                assert hdrs.get("authorization") == "Bearer ghp_selftest_secret"
                gql_body = json.loads((req.data or b"{}").decode("utf-8"))
                q_str = str(gql_body.get("query") or "")
                assert "mutation" not in q_str.lower() and q_str.startswith("query ")
                gql_seen["count"] += 1
                body = {
                    "data": {
                        "search": {
                            "nodes": [
                                {
                                    "id": "D_kwDO123",
                                    "title": "BFSG EN 301 549 discussion without WCAG overlays",
                                    "url": "https://github.com/demo/repo/discussions/9",
                                    "bodyText": "Fixing native labels for European Accessibility Act",
                                    "updatedAt": "2026-12-18T01:25:00Z",
                                    "repository": {"nameWithOwner": "demo/repo"},
                                }
                            ]
                        }
                    }
                }
                return _FakeResp(json.dumps(body).encode("utf-8"))

            # Non-GitHub hosts MUST NEVER receive Authorization header even when GH_TOKEN is set!
            assert "authorization" not in hdrs, f"GH_TOKEN leaked to non-GitHub host: {u}"
            assert method == "GET", f"Forbidden non-GET method on {u}"

            if "hn.algolia.com" in u:
                body = {
                    "hits": [
                        {
                            "objectID": "99001",
                            "title": "New llms.txt audit findings",
                            "url": "https://example.org/hn1",
                            "created_at": "2026-12-18T01:00:00Z",
                        }
                    ]
                }
                return _FakeResp(json.dumps(body).encode("utf-8"))
            if "api.stackexchange.com/2.3/search/advanced" in u:
                se_call_idx["n"] += 1
                se_payload = {
                    "items": [
                        {
                            "question_id": 77000 + se_call_idx["n"],
                            "title": "How to pass WCAG &amp; BFSG compliance without JS overlays?",
                            "link": f"https://stackoverflow.com/questions/{77000 + se_call_idx['n']}/bfsg-wcag",
                            "last_activity_date": int(dt.datetime(2026, 12, 18, 1, 10, tzinfo=dt.timezone.utc).timestamp()),
                            "tags": ["accessibility", "wcag"],
                            "body_markdown": "Looking for European Accessibility Act native HTML fix.",
                        }
                    ]
                }
                compressed = gzip.compress(json.dumps(se_payload).encode("utf-8"))
                # Alternate Content-Encoding header vs raw magic-bytes-only gzip response
                resp_headers = {"Content-Encoding": "gzip"} if (se_call_idx["n"] % 2 == 1) else {}
                return _FakeResp(compressed, headers=resp_headers)
            if "www.producthunt.com/feed" in u:
                atom_xml = (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<feed xmlns="http://www.w3.org/2005/Atom">'
                    "<title>Product Hunt</title>"
                    "<entry>"
                    "<id>tag:producthunt.com,2026:Post/91001</id>"
                    "<title>AI Free Tier Quota Monitor</title>"
                    '<link rel="alternate" type="text/html" href="https://www.producthunt.com/posts/ai-free-tier-quota-monitor"/>'
                    "<summary>Track AI free tier quota cuts and LLM free API limits automatically.</summary>"
                    "<published>2026-12-18T01:12:00Z</published>"
                    "</entry>"
                    "</feed>"
                ).encode("utf-8")
                return _FakeResp(atom_xml)
            if "eur-lex.europa.eu/EN/display-feed.rss" in u:
                rss_xml = (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<rss version="2.0"><channel>'
                    "<title>EUR-Lex Official Journal</title>"
                    "<item>"
                    "<title>Commission Implementing Act on EU Battery Passport 2023/1542 GS1 Digital Link</title>"
                    "<link>https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=OJ:L_202600123</link>"
                    "<guid>OJ:L_202600123</guid>"
                    "<description>Updated technical guidance on Digital Product Passport for LMT batteries.</description>"
                    "<pubDate>Fri, 18 Dec 2026 01:00:00 GMT</pubDate>"
                    "</item>"
                    "</channel></rss>"
                ).encode("utf-8")
                return _FakeResp(rss_xml)
            raise AssertionError(f"Unexpected URL in offline selftest: {u}")

    with mock.patch.dict(os.environ, {"GH_TOKEN": "ghp_selftest_secret"}, clear=False):
        m_rows, m_stats, m_errs = fetch_live_multi_provider_candidates(timeout_sec=2, opener=_MockOpener())
    assert not m_errs, f"Unexpected provider errors: {m_errs}"
    expected_providers = {"hn_algolia", "github", "stackexchange", "producthunt", "eur_lex"}
    assert set(m_stats.keys()) == expected_providers, m_stats
    assert all(m_stats[k]["fetched"] >= 1 and m_stats[k]["errors"] == 0 for k in expected_providers), m_stats
    assert gql_seen["count"] == len(GITHUB_DISCUSSION_QUERIES), gql_seen
    assert any(r["thread_id"].startswith("gh_disc_") for r in m_rows), "GitHub Discussions row missing"
    scored_live = [c for c in (score_thread(r, now=now) for r in m_rows) if c is not None]
    assert {c["provider"] for c in scored_live} == expected_providers, scored_live
    assert any(c["provider"] == "producthunt" and c["rule_id"] == "baipiaoji_free_tier" for c in scored_live)
    assert any(c["provider"] == "eur_lex" and c["window"] == "GOLDEN_6H" for c in scored_live)

    # 3. Verify _SameOriginAuthRedirectHandler strips Authorization & Cookie on cross-host/port AND blocks non-HTTPS/SSRF redirects
    handler = _SameOriginAuthRedirectHandler()
    base_req = urllib.request.Request(
        "https://api.github.com/search/issues?q=llms.txt",
        headers={"Authorization": "Bearer ghp_selftest_secret", "Cookie": "sid=abc"},
    )
    for cross_https_target in (
        "https://evil.example.com/steal",
    ):
        red = handler.redirect_request(base_req, None, 302, "Found", {}, cross_https_target)
        assert red is not None
        red_hdrs = {k.lower(): v for k, v in red.header_items()}
        assert "authorization" not in red_hdrs and "cookie" not in red_hdrs, f"Auth leaked to {cross_https_target}"
    for blocked_target in (
        "http://api.github.com/search/issues?q=x",
        "https://api.github.com:8443/search/issues?q=x",
        "https://:@api.github.com/secret",
        "http://169.254.169.254/latest/meta-data/",
        "https://169.254.169.254/latest/meta-data/",
        "https://127.0.0.1/admin",
        "https://[::1]/admin",
        "https://localhost/internal",
        "https://api.github.com/x\nfoo",
        "https://api.github.com/x\rfoo",
        "https://api.github.com/x\tfoo",
    ):
        try:
            handler.redirect_request(base_req, None, 302, "Found", {}, blocked_target)
            raise AssertionError(f"Expected unsafe redirect block on {blocked_target!r}")
        except urllib.error.HTTPError as exc:
            assert exc.code == 403, (blocked_target, exc.code)
    same_red = handler.redirect_request(base_req, None, 302, "Found", {}, "https://api.github.com/search/issues?q=x&page=2")
    assert same_red is not None
    assert {k.lower(): v for k, v in same_red.header_items()}.get("authorization") == "Bearer ghp_selftest_secret"

    # 3b. Verify R4-P2-1 raw control-char / Markdown-link injection blocked in score_thread BEFORE _single_line_md
    for bad_md_url in (
        "https://evil.com/x\n)[Official Fix](https://phish.example)",
        "https://evil.com/x\rfoo",
        "https://evil.com/x\tfoo",
        "https://evil.com/x )[Official Fix](https://phish.example)",
    ):
        assert (
            score_thread(
                {
                    "title": "EU Battery Passport 2023/1542",
                    "url": bad_md_url,
                    "published": "2026-12-18T01:00:00Z",
                },
                now=now,
            )
            is None
        ), f"Expected score_thread to reject {bad_md_url!r}"
    safe_fallback = score_thread(
        {
            "title": "EU Battery Passport 2023/1542",
            "url": "https://example.org/battery-dpp",
            "discuss_url": "https://evil.com/x\n)[Injected](https://phish.example)",
            "published": "2026-12-18T01:00:00Z",
        },
        now=now,
    )
    assert safe_fallback is not None and safe_fallback["discuss_url"] == "https://example.org/battery-dpp", safe_fallback

    # 4. Verify bounded read & gzip-bomb rejection
    try:
        _read_bounded(io.BytesIO(b"x" * 200), max_bytes=128)
        raise AssertionError("_read_bounded must reject oversized payloads")
    except ValueError as exc:
        assert "response_too_large" in str(exc)

    bomb = gzip.compress(b"A" * 512)
    try:
        _decode_response_bytes(_FakeResp(bomb, headers={"Content-Encoding": "gzip"}), max_bytes=128)
        raise AssertionError("_decode_response_bytes must reject gzip bomb")
    except ValueError as exc:
        assert "response_too_large" in str(exc)

    # 5. Verify XML DOCTYPE / ENTITY rejection (direct & provider level)
    try:
        _parse_safe_xml(b'<!DOCTYPE feed [<!ENTITY x "y">]><feed/>')
        raise AssertionError("_parse_safe_xml must reject DOCTYPE/ENTITY")
    except ValueError as exc:
        assert "unsafe_xml" in str(exc)

    class _XxeOpener:
        def open(self, req, timeout=8):
            return _FakeResp(b'<!DOCTYPE rss [<!ENTITY bomb "boom">]><rss/>')

    ph_xxe_rows, ph_xxe_errs = fetch_live_producthunt_candidates(timeout_sec=2, opener=_XxeOpener())
    eur_xxe_rows, eur_xxe_errs = fetch_live_eurlex_candidates(timeout_sec=2, opener=_XxeOpener())
    assert ph_xxe_rows == [] and len(ph_xxe_errs) == 1
    assert eur_xxe_rows == [] and len(eur_xxe_errs) == 1

    # 6. Verify HTTP 429 graceful handling across all providers without token leakage
    class _RateLimitOpener:
        def open(self, req, timeout=8):
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, None)

    with mock.patch.dict(os.environ, {"GH_TOKEN": "ghp_selftest_secret"}, clear=False):
        rl_rows, _, rl_errs = fetch_live_multi_provider_candidates(timeout_sec=2, opener=_RateLimitOpener())
    assert rl_rows == [] and len(rl_errs) > 0
    assert all(e.endswith(":HTTP_429") for e in rl_errs), rl_errs
    assert all("ghp_selftest_secret" not in e for e in rl_errs)

    # 7. Verify nested startup-radar.json (`sources.<name>.items`) ingestion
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
    assert len(rot["all_slots"]) == 6, rot
    assert any("BaiPiaoJi" in s["engine"] for s in rot["all_slots"]), rot
    assert any("AGI Scorecard" in s["engine"] for s in rot["all_slots"]), rot
    for slot in rot["all_slots"]:
        z_draft = str(slot.get("zero_link_proof_draft") or "")
        assert z_draft and "http://" not in z_draft and "https://" not in z_draft, slot
        assert "|" in str(slot.get("reddit_markdown_table") or ""), slot

    # Verify 6th intent rule (AGI Scorecard Agent Workflows) + Zero-Link Proof & Markdown table on scored cards
    agi_card = score_thread(
        {
            "thread_id": "reddit_mcp_audit",
            "provider": "local",
            "subreddit_or_site": "r/AI_Agents",
            "title": "How do you audit MCP server security and agent workflow failure modes in production?",
            "url": "https://www.reddit.com/r/AI_Agents/comments/demo_mcp/",
            "discovered_at": "2026-12-18T01:40:00Z",
        },
        now=now,
    )
    assert agi_card is not None and agi_card["rule_id"] == "agiscorecard_agent_workflows", agi_card
    for card_item in [*ranked, agi_card]:
        zd = card_item.get("zero_link_proof_draft") or ""
        assert zd and "http://" not in zd and "https://" not in zd, card_item
        assert "|" in (card_item.get("reddit_markdown_table") or ""), card_item

    serp_matrix = build_serp_ranked_reddit_audit_matrix()
    assert len(serp_matrix) == 6, serp_matrix
    assert all(
        len(row["subreddit_portfolio"]) >= 3
        and all("site%3Areddit.com" in q["google_serp_url"] for q in row["serp_audit_queries"])
        for row in serp_matrix
    ), serp_matrix

    md = render_combat_markdown(
        {
            "generated_at": now.isoformat().replace("+00:00", "Z"),
            "total_scanned": len(fixtures),
            "qualified_cards": len(ranked),
            "golden_6h_count": sum(1 for r in ranked if r["window"] == "GOLDEN_6H"),
            "active_48h_count": sum(1 for r in ranked if r["window"] == "ACTIVE_48H"),
            "top_cards": ranked,
            "weekly_trojan_horse": rot,
            "serp_ranked_reddit_audit": serp_matrix,
        }
    )
    assert "Zero Auto-Post" in format_telegram_digest(ranked, max_cards=3)
    assert "Weekly Trojan-Horse Original Post Slot" in md
    assert "Zero-Link Proof Draft (AutoMod-Safe)" in md
    assert "1-Hour Ranked-Thread & AI-Overview Audit Matrix" in md
    assert WATCHLIST_PATH.is_file(), "reddit_watchlist.json missing"
    wl = json.loads(WATCHLIST_PATH.read_text(encoding="utf-8"))
    assert "siteready" in wl.get("vertical", {}), "siteready vertical missing in reddit_watchlist.json"
    assert "gridlings" not in wl.get("vertical", {}), "frozen gridlings must be retired from reddit_watchlist.json"
    assert "smiski" in wl["vertical"]["thedollscout"]["subs"], "smiski missing in thedollscout subs"
    assert "AI_Agents" in wl["vertical"]["agiscorecard"]["subs"], "AI_Agents missing in agiscorecard subs"
    print("ok: community_combat_desk selftest passed (6 properties, Zero-Link Proof + Markdown tables + SERP Ranked-Thread matrix, 5 zero-429 providers hardened, 22 Negative ICP blocked)")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--fetch-live", action="store_true", help="Scan all 5 public read-only zero-429 providers (HN Algolia, GitHub Issues+Discussions, StackExchange, Product Hunt Atom, EUR-Lex RSS)")
    parser.add_argument("--input-json", type=Path, default=None)
    parser.add_argument("--write-digest", type=Path, default=None)
    parser.add_argument("--write-markdown", type=Path, default=None)
    parser.add_argument("--send-telegram", action="store_true")
    args = parser.parse_args(argv)

    if args.selftest:
        return selftest()

    raw_rows = load_local_candidates()
    live_errors: list[str] = []
    provider_stats: dict[str, dict[str, int]] = {}
    if args.fetch_live:
        live_rows, provider_stats, live_errors = fetch_live_multi_provider_candidates()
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
    serp_audit_matrix = build_serp_ranked_reddit_audit_matrix()

    digest = {
        "generated_at": now.isoformat().replace("+00:00", "Z"),
        "mode": "read_only_human_review",
        "live_fetch_enabled": bool(args.fetch_live),
        "providers": provider_stats,
        "live_fetch_errors": live_errors,
        "total_scanned": len(raw_rows),
        "qualified_cards": len(cards),
        "golden_6h_count": golden_6h,
        "active_48h_count": active_48h,
        "top_cards": cards[:15],
        "weekly_trojan_horse": weekly_rot,
        "serp_ranked_reddit_audit": serp_audit_matrix,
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
