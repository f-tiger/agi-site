#!/usr/bin/env python3
"""Generate valid RSS 2.0 + Atom-self /feed.xml for source.agiscorecard.com.

All timestamps are derived strictly from real on-disk record dates
(import-rule-changes.json, packs/history-changelog.json, sitemap.xml) — NEVER datetime.now()!

CLI:
  python3 tools/gen_feed.py             # write site/feed.xml
  python3 tools/gen_feed.py --check     # fail if committed feed.xml drifted
  python3 tools/gen_feed.py --selftest  # validate XML & date invariants
"""
from __future__ import annotations

import datetime as dt
import email.utils
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
OUT_XML = SITE / "feed.xml"
ORIGIN = "https://source.agiscorecard.com"
ATOM_NS = "http://www.w3.org/2005/Atom"


def _rfc822(iso_date: str) -> str:
    d = dt.date.fromisoformat(iso_date[:10])
    return email.utils.format_datetime(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc))


def _is_iso(s: str) -> bool:
    return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(s or "")))


def collect_items() -> list[dict]:
    items: list[dict] = []

    # 1. Core leaderboard + weekly pack changelog
    changelog_path = SITE / "packs" / "history-changelog.json"
    pack_date = "2026-12-21"
    if changelog_path.exists():
        ch = json.loads(changelog_path.read_text(encoding="utf-8"))
        cand = str(ch.get("generated") or ch.get("updated") or "")[:10]
        if _is_iso(cand):
            pack_date = cand
    packs_idx_path = SITE / "packs" / "index.json"
    latest_week = "2026-W52"
    if packs_idx_path.exists():
        latest_week = str(json.loads(packs_idx_path.read_text(encoding="utf-8")).get("latest") or latest_week)

    # 2. Latest Federal Register import-rule changes
    changes_path = SITE / "import-rule-changes.json"
    fr_date = pack_date
    if changes_path.exists():
        rc = json.loads(changes_path.read_text(encoding="utf-8"))
        cand = str(rc.get("generated") or "")[:10]
        if _is_iso(cand):
            fr_date = cand
        for doc in (rc.get("changes") or [])[:15]:
            d_str = str(doc.get("date") or fr_date)[:10]
            if not _is_iso(d_str):
                continue
            doc_num = str(doc.get("document_number") or "")
            title = str(doc.get("title") or "").strip()
            url = str(doc.get("url") or f"{ORIGIN}/import-rule-changes")
            agencies = ", ".join(doc.get("agencies") or [])
            abstract = str(doc.get("abstract") or "").strip()[:280]
            desc = f"FR Doc. {doc_num} ({agencies}): {abstract}" if abstract else f"FR Doc. {doc_num} ({agencies})"
            items.append(
                {
                    "title": f"[Federal Register] {title}",
                    "link": url,
                    "guid": f"{ORIGIN}/import-rule-changes#{doc_num or d_str}",
                    "is_permalink": False,
                    "date": d_str,
                    "description": desc,
                }
            )

    # 3. Core canonical pages from sitemap.xml
    sitemap_path = SITE / "sitemap.xml"
    core_meta = {
        f"{ORIGIN}/tariff-shock-index": (
            "2026 US-China Tariff Shock & CPSC Recall Index (Live Leaderboard)",
            "Ranked leaderboard of 77 Chapter 99 Section 301 headings, 120-day Federal Register actions, and 365-day CPSC recall risk.",
        ),
        f"{ORIGIN}/packs": (
            f"Weekly Importer Opportunity Pack ({latest_week}) — 31 Dated Sourcing Dossiers",
            f"Free 10-SKU CSV sample (/packs/sample-{latest_week}.csv) and full 31-SKU USITC HTS + CPSC recall dossier pack ($29 one-time via Creem).",
        ),
        f"{ORIGIN}/tradetwin": (
            "TradeTwin AI — B2B Exporter /llms.txt Compiler & 2026 US/EU Landed-Cost Widget",
            "6-gate AI-readiness scanner and deterministic Product JSON-LD + /llms.txt batch compiler (1-3 SKUs free; 50-SKU pass $39 Card/Apple Pay or 39 USDT).",
        ),
        f"{ORIGIN}/landed-cost": (
            "China to US Landed Cost 2026: Post-IEEPA Duty Stack & Calculator",
            "HTS Column 1 base + Section 301 + Section 232 + MPF/HMF calculator with $800 de minimis suspension record.",
        ),
        f"{ORIGIN}/import-rule-changes": (
            "What Changed in US Import Rules (120-Day Federal Register Radar)",
            "Dated Federal Register presidential tariff actions, CBP/DHS rules, and USTR Section 301 notices.",
        ),
        f"{ORIGIN}/sourcing-margins": (
            "China-to-US Sourcing Margin Spreads Across 31 Curated Picks",
            "First-party 1688 vs. Alibaba vs. Western retail margin multiples and first-order MOQ capital math.",
        ),
    }
    if sitemap_path.exists():
        root_sm = ET.fromstring(sitemap_path.read_text(encoding="utf-8"))
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        for url_el in root_sm.findall("sm:url", ns):
            loc = (url_el.findtext("sm:loc", "", ns) or "").strip()
            lm = (url_el.findtext("sm:lastmod", "", ns) or "").strip()
            if loc in core_meta and _is_iso(lm):
                t, desc = core_meta[loc]
                items.append(
                    {
                        "title": t,
                        "link": loc,
                        "guid": f"{loc}#{lm}",
                        "is_permalink": False,
                        "date": lm,
                        "description": desc,
                    }
                )

    items.sort(key=lambda x: (x["date"], x["title"]), reverse=True)
    return items[:40]


def render_feed() -> str:
    items = collect_items()
    if not items:
        raise RuntimeError("gen_feed: collected 0 dated feed items")
    latest_date = max(i["date"] for i in items)

    ET.register_namespace("atom", ATOM_NS)
    rss = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "SourceRadar & TradeTwin — 2026 US Tariff & Sourcing Feed"
    ET.SubElement(channel, "link").text = ORIGIN
    ET.SubElement(
        channel,
        f"{{{ATOM_NS}}}link",
        {"href": f"{ORIGIN}/feed.xml", "rel": "self", "type": "application/rss+xml"},
    )
    ET.SubElement(channel, "description").text = (
        "Dated Federal Register US import-rule filings, Section 301 Chapter 99 tariff updates, "
        "weekly China-to-US sourcing packs, and CPSC recall monitoring from SourceRadar."
    )
    ET.SubElement(channel, "language").text = "en-US"
    ET.SubElement(channel, "lastBuildDate").text = _rfc822(latest_date)

    for it in items:
        node = ET.SubElement(channel, "item")
        ET.SubElement(node, "title").text = it["title"]
        ET.SubElement(node, "link").text = it["link"]
        ET.SubElement(node, "description").text = it["description"]
        ET.SubElement(node, "pubDate").text = _rfc822(it["date"])
        ET.SubElement(
            node,
            "guid",
            {"isPermaLink": "true" if it["is_permalink"] else "false"},
        ).text = it["guid"]

    ET.indent(rss, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(rss, encoding="unicode") + "\n"


def selftest() -> None:
    xml_text = render_feed()
    parsed = ET.fromstring(xml_text)
    assert parsed.tag == "rss" and parsed.attrib.get("version") == "2.0"
    ch = parsed.find("channel")
    assert ch is not None
    assert ch.find(f"{{{ATOM_NS}}}link") is not None
    assert ch.findtext("lastBuildDate")
    items = ch.findall("item")
    assert len(items) >= 10
    assert all(it.findtext("pubDate") for it in items)
    assert any("tariff-shock-index" in (it.findtext("link") or "") for it in items)
    print(f"gen_feed selftest: OK ({len(items)} dated items)")


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        selftest()
        if "--check" not in argv:
            return 0
    xml_text = render_feed()
    if "--check" in argv:
        if not OUT_XML.exists():
            print(f"::error::missing {OUT_XML}")
            return 1
        if OUT_XML.read_text(encoding="utf-8") != xml_text:
            print(f"::error::{OUT_XML} drifted; re-run python3 tools/gen_feed.py")
            return 1
        print("gen_feed --check: OK")
        return 0
    OUT_XML.write_text(xml_text, encoding="utf-8")
    print(f"wrote {OUT_XML} ({len(xml_text)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
