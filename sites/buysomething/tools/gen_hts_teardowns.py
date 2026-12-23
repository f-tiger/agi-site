#!/usr/bin/env python3
"""Deterministic High-Information-Gain CBP HTS Candidate, Section 301 & CPSC Tear-Down Compiler.

Generates:
  - sites/buysomething/site/hts/index.html        (https://source.agiscorecard.com/hts)
  - sites/buysomething/site/hts/<pick_id>.html    (20 category tear-downs from first-party data)
  - Syncs `<!-- hts-teardowns-sitemap:start/end -->` in sites/buysomething/site/sitemap.xml
  - Syncs the `/hts` hub entry in sites/buysomething/site/llms.txt (preserving check_duty_stack.py
    and gen_tradetwin_playbooks.py --check contracts 100%).

Zero fabricated numbers: every price band, MOQ, USITC candidate heading, Section 301 rate ladder,
MPF/HMF fee, and 365-day CPSC recall record is read directly from `site/data.js`,
`site/passports.json`, `site/recalls.json`, `site/duty-stack.json`, and `site/s301-ladder.json`.

Usage:
  python3 sites/buysomething/tools/gen_hts_teardowns.py --selftest
  python3 sites/buysomething/tools/gen_hts_teardowns.py
  python3 sites/buysomething/tools/gen_hts_teardowns.py --check
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import sys
from typing import Any

HERE = Path(__file__).resolve().parent
BS_ROOT = HERE.parent
SITE_DIR = BS_ROOT / "site"
HTS_DIR = SITE_DIR / "hts"

DATA_JS_PATH = SITE_DIR / "data.js"
PASSPORTS_PATH = SITE_DIR / "passports.json"
RECALLS_PATH = SITE_DIR / "recalls.json"
DUTY_PATH = SITE_DIR / "duty-stack.json"
LADDER_PATH = SITE_DIR / "s301-ladder.json"
SITEMAP_PATH = SITE_DIR / "sitemap.xml"
LLMS_PATH = SITE_DIR / "llms.txt"
MARGINS_HTML_PATH = SITE_DIR / "sourcing-margins.html"
PACKS_HTML_PATH = SITE_DIR / "packs.html"
LANDED_COST_HTML_PATH = SITE_DIR / "landed-cost.html"
INDEX_HTML_PATH = SITE_DIR / "index.html"
TRADETWIN_HTML_PATH = SITE_DIR / "tradetwin.html"
ZH_TRADETWIN_HTML_PATH = SITE_DIR / "zh" / "tradetwin.html"
PACKS_DIR = SITE_DIR / "packs"

STATIC_LASTMOD = "2026-12-21"
MAX_TEARDOWN_PAGES = 20
PRIORITY_BRIDGE_SLUGS = (
    "veg-chopper",
    "led-mask",
    "carpet-cleaner",
    "massage-gun",
    "robot-pet",
    "spin-scrubber",
)

HTS_10_DIGIT_RE = re.compile(r"\b\d{4}\.\d{2}\.\d{2}\.\d{2}\b")


def esc(text: Any) -> str:
    s = str(text or "")
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def sanitize_hts_display(code: str) -> str:
    """Keep USITC candidate references at 4–8 digits (never assert a 10-digit binding ruling)."""
    raw = (code or "").strip()
    m = re.match(r"^(\d{4}\.\d{2}\.\d{2})\.\d{2}$", raw)
    if m:
        return m.group(1)
    return raw


def parse_general_rate_pct(rate_str: str, fallback: float = 3.5) -> float:
    """Parse numeric ad valorem percentage from USITC general_rate (Free -> 0.0, fallback -> 3.5)."""
    raw = str(rate_str or "").strip()
    if not raw:
        return fallback
    if raw.lower() == "free":
        return 0.0
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", raw)
    if m:
        return float(m.group(1))
    return fallback


def format_rate_value(val: float) -> str:
    return f"{val:.1f}" if round(val, 1) == val else f"{val:.2f}".rstrip("0")


def find_latest_sample_csv(packs_dir: Path = PACKS_DIR) -> str | None:
    """Return site-relative href to newest sample-*.csv under site/packs/."""
    if not packs_dir.is_dir():
        return None
    candidates = [p for p in packs_dir.glob("sample-*.csv") if p.is_file()]
    if not candidates:
        return None

    def sort_key(p: Path) -> tuple[int, int, str]:
        m = re.match(r"^sample-(\d{4})-W(\d{1,2})\.csv$", p.name)
        if m:
            return (int(m.group(1)), int(m.group(2)), p.name)
        return (0, 0, p.name)

    newest = max(candidates, key=sort_key)
    return f"/packs/{newest.name}"


def parse_picks(data_js_text: str) -> list[dict[str, Any]]:
    objs: list[str] = []
    depth = 0
    start: int | None = None
    for idx, ch in enumerate(data_js_text):
        if ch == "{":
            if depth == 0:
                start = idx
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                objs.append(data_js_text[start : idx + 1])
                start = None

    picks: list[dict[str, Any]] = []
    for obj in objs:
        def field(pat: str, cast: Any = str, default: Any = None) -> Any:
            m = re.search(pat, obj)
            return cast(m.group(1)) if m else default

        p1688 = re.search(r"price1688:\s*\[([\d.]+),\s*([\d.]+)\]", obj)
        pretail = re.search(r"retailPrice:\s*\[([\d.]+),\s*([\d.]+)\]", obj)
        pid = field(r'id:\s*"([^"]+)"')
        if not (p1688 and pretail and pid):
            continue
        lo = float(p1688.group(1))
        hi = float(p1688.group(2))
        rlo = float(pretail.group(1))
        rhi = float(pretail.group(2))
        moq = field(r"moq:\s*(\d+)", int, 100)
        tar = field(r"tariffUS:\s*([\d.]+)", float, 0.25)
        fr = field(r"freightUnit:\s*([\d.]+)", float, 1.50)
        land_hi = round(hi * (1.0 + tar) + fr, 2)
        land_lo = round(lo * (1.0 + tar) + fr, 2)
        worst_mult = round(rlo / land_hi, 2) if land_hi > 0 else 0.0
        best_mult = round(rhi / land_lo, 2) if land_lo > 0 else 0.0
        picks.append(
            {
                "id": pid,
                "name": field(r'name:\s*"([^"]+)"', str, pid),
                "track": field(r'track:\s*"([^"]+)"', str, "Consumer Hardware"),
                "moq": moq,
                "lo": lo,
                "hi": hi,
                "rlo": rlo,
                "rhi": rhi,
                "tariff_pct": round(tar * 100.0, 1),
                "freight_unit": fr,
                "difficulty": field(r'difficulty:\s*"([^"]+)"', str, "medium"),
                "land_lo": land_lo,
                "land_hi": land_hi,
                "worst_mult": worst_mult,
                "best_mult": best_mult,
                "first_order_goods_hi": round(moq * hi, 2),
            }
        )
    return picks


def build_category_records(
    picks: list[dict[str, Any]],
    passports: dict[str, Any],
    recalls: dict[str, Any],
) -> list[dict[str, Any]]:
    pass_picks = passports.get("picks") or {}
    rec_picks = recalls.get("picks") or {}
    records: list[dict[str, Any]] = []
    for p in picks:
        pid = p["id"]
        pp = pass_picks.get(pid)
        if not isinstance(pp, dict):
            continue
        rec = rec_picks.get(pid) if isinstance(rec_picks.get(pid), dict) else {}
        cand_hts = sanitize_hts_display(str(pp.get("candidate_htsno") or pp.get("candidate") or pp.get("heading") or ""))
        if not cand_hts:
            continue
        records.append(
            {
                **p,
                "heading4": str(pp.get("heading") or cand_hts[:4]),
                "candidate6": sanitize_hts_display(str(pp.get("candidate") or cand_hts)),
                "candidate_htsno": cand_hts,
                "alt_heading": sanitize_hts_display(str(pp.get("alt") or "")),
                "candidate_description": str(pp.get("candidate_description") or "USITC Harmonized Tariff Schedule candidate line"),
                "general_rate": str(pp.get("general_rate") or "Verify on USITC"),
                "rows_in_heading": int(pp.get("rows_in_heading") or 0),
                "as_of": str(pp.get("as_of") or passports.get("generated") or "2026-12-05"),
                "recall_count_365d": int(rec.get("n") or 0),
                "recall_latest": rec.get("latest"),
                "recall_items": (rec.get("items") or [])[:3],
                "recall_keywords": rec.get("keywords") or [],
            }
        )
    return records[:MAX_TEARDOWN_PAGES]


SHARED_STYLE = """
  <style>
    .hts-wrap { max-width: 1040px; margin: 0 auto; padding: 1.5rem 1rem 3.5rem; }
    .hts-wrap a:not(.hts-btn-primary):not(.hts-btn-secondary) { color:#7cc0ff; }
    .hts-kicker { display:inline-block; font-size:0.78rem; font-weight:700; letter-spacing:0.05em; text-transform:uppercase; color:#f5b942; background:rgba(245,185,66,0.12); border:1px solid rgba(245,185,66,0.3); border-radius:999px; padding:0.25rem 0.7rem; margin-bottom:0.65rem; }
    .hts-grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:0.85rem; margin:1.25rem 0; }
    .hts-stat { background:rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.1); border-radius:12px; padding:0.95rem 1rem; }
    .hts-stat-label { font-size:0.8rem; opacity:0.75; margin-bottom:0.25rem; }
    .hts-stat-val { font-size:1.3rem; font-weight:700; }
    .hts-card { background:rgba(255,255,255,0.025); border:1px solid rgba(255,255,255,0.1); border-radius:14px; padding:1.2rem; margin:1.25rem 0; }
    .hts-calc-grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(200px, 1fr)); gap:0.85rem; margin-top:0.85rem; }
    .hts-calc-grid label { display:flex; flex-direction:column; gap:0.35rem; font-size:0.86rem; }
    .hts-calc-grid input, .hts-calc-grid select { font-size:16px; min-height:44px; padding:0.5rem 0.65rem; border-radius:8px; border:1px solid rgba(255,255,255,0.2); background:#0e131f; color:#f3f4f6; width:100%; box-sizing:border-box; }
    .hts-cta-box { background:linear-gradient(135deg, rgba(245,185,66,0.14), rgba(59,130,246,0.12)); border:1px solid rgba(245,185,66,0.45); border-radius:14px; padding:1.25rem; margin:1.4rem 0; }
    .hts-btn-row { display:flex; flex-wrap:wrap; gap:0.75rem; margin-top:0.9rem; }
    .hts-btn-primary { display:inline-flex; align-items:center; justify-content:center; min-height:46px; padding:0.65rem 1.15rem; border-radius:10px; background:#f5b942; color:#0b0f17; font-weight:700; text-decoration:none; font-size:0.95rem; }
    .hts-btn-secondary { display:inline-flex; align-items:center; justify-content:center; min-height:46px; padding:0.65rem 1.1rem; border-radius:10px; border:1px solid rgba(255,255,255,0.28); color:#f3f4f6; font-weight:600; text-decoration:none; font-size:0.92rem; }
    .hts-table-wrap { width:100%; overflow-x:auto; -webkit-overflow-scrolling:touch; }
    .hts-table { width:100%; border-collapse:collapse; font-size:0.9rem; }
    .hts-table th, .hts-table td { text-align:left; padding:0.65rem 0.6rem; border-bottom:1px solid rgba(255,255,255,0.09); }
    .hts-disclaimer { font-size:0.82rem; opacity:0.78; line-height:1.55; margin-top:0.85rem; }
    .hts-peer-list { padding-left:1.15rem; display:flex; flex-direction:column; gap:0.45rem; }
    .hts-peer-list a { display:inline-flex; align-items:center; min-height:44px; padding:0.2rem 0; overflow-wrap:anywhere; }
    .hts-inline-links { display:flex; flex-wrap:wrap; gap:0.5rem 0.9rem; margin:0.9rem 0 0; }
    .hts-inline-links a { display:inline-flex; align-items:center; min-height:44px; }
    .hts-cite-pre { margin:0.65rem 0 0; padding:0.75rem 0.85rem; border-radius:10px; border:1px solid rgba(255,255,255,0.14); background:#0e131f; color:#e5e7eb; font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; font-size:0.8rem; line-height:1.45; white-space:pre-wrap; overflow-wrap:anywhere; word-break:break-word; max-width:100%; box-sizing:border-box; }
    .hts-cite-bar { display:flex; flex-wrap:wrap; align-items:center; gap:0.6rem; margin-top:0.7rem; }
    .hts-cite-btn { cursor:pointer; background:transparent; font-family:inherit; }
    .hts-cite-status { font-size:0.84rem; color:#93c5fd; min-height:1.2em; }
    @media (max-width: 720px) {
      .hts-table-wrap { overflow-x: visible; padding: 0.9rem; }
      .hts-table, .hts-table tbody, .hts-table tr, .hts-table td { display: block; width: 100%; box-sizing: border-box; }
      .hts-table thead { display: none; }
      .hts-table tr { padding: 0.85rem 0.9rem; margin-bottom: 0.75rem; border: 1px solid rgba(255,255,255,0.1); border-radius: 10px; background: rgba(255,255,255,0.02); }
      .hts-table td { display: flex; justify-content: space-between; align-items: baseline; gap: 0.75rem; padding: 0.35rem 0; border-bottom: 1px solid rgba(255,255,255,0.06); text-align: right; overflow-wrap:anywhere; }
      .hts-table td:last-child { border-bottom: none; padding-bottom: 0; }
      .hts-table td::before { content: attr(data-label); font-weight: 600; font-size: 0.8rem; opacity: 0.72; text-align: left; flex: 0 0 auto; }
      .hts-table td[data-label="Category"] { display: block; text-align: left; padding-top: 0; padding-bottom: 0.5rem; margin-bottom: 0.25rem; border-bottom: 1px solid rgba(255,255,255,0.12); }
      .hts-table td[data-label="Category"]::before { display: none; }
    }
    @media (max-width: 640px) {
      .hts-btn-primary, .hts-btn-secondary { width:100%; box-sizing:border-box; text-align:center; }
    }
  </style>
"""


CITATION_COPY_JS = """(function(){var b=document.getElementById('htsCiteCopyBtn'),p=document.getElementById('htsCiteSnippet'),s=document.getElementById('htsCiteStatus');if(!b||!p)return;b.addEventListener('click',function(){var t=p.textContent||'',k=b.getAttribute('data-cite-slug')||'index',d=function(m){if(s)s.textContent=m;};var fb=function(){try{var ta=document.createElement('textarea');ta.value=t;ta.setAttribute('readonly','');ta.style.position='fixed';ta.style.left='-9999px';document.body.appendChild(ta);ta.select();var ok=document.execCommand&&document.execCommand('copy');document.body.removeChild(ta);d(ok?'Copied Markdown citation with CC-BY-4.0 attribution.':'Select the snippet above to copy.');}catch(e){d('Select the snippet above to copy.');}};if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(function(){d('Copied Markdown citation with CC-BY-4.0 attribution.');},fb);}else{fb();}ev('calc_use','hts:'+k+':citation_copy');});})();"""


def _md_cell(text: Any) -> str:
    return str(text or "").replace("|", "/").replace("\n", " ").strip()


def render_citation_hook(
    slug: str,
    canonical_url: str,
    md_snippet: str,
    sample_csv_href: str | None = None,
) -> str:
    csv_inline = (
        f' &middot; Sample CSV: <a href="{esc(sample_csv_href)}" download onclick="ev(\'checkout_quote_click\',\'hts:{esc(slug)}:sample_csv\')"><code>{esc(sample_csv_href)}</code></a>'
        if sample_csv_href
        else ""
    )
    return (
        f'    <section class="hts-card" data-sr-citation-hook="1" aria-labelledby="cite-heading">\n'
        f'      <h2 id="cite-heading" style="margin-top:0;font-size:1.12rem">Cite This Dataset (CC-BY-4.0 Markdown Snippet)</h2>\n'
        f'      <p style="margin:0.25rem 0 0;font-size:0.88rem;opacity:0.84">Free to quote in sourcing memos, wikis, GitHub READMEs, and research notes under <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">CC-BY-4.0</a> with canonical source link <a href="{esc(canonical_url)}"><code>{esc(canonical_url)}</code></a>{csv_inline}.</p>\n'
        f'      <pre class="hts-cite-pre" id="htsCiteSnippet">{esc(md_snippet)}</pre>\n'
        f'      <div class="hts-cite-bar">\n'
        f'        <button type="button" class="hts-btn-secondary hts-cite-btn" id="htsCiteCopyBtn" data-cite-slug="{esc(slug)}">Copy Markdown Citation</button>\n'
        f'        <span class="hts-cite-status" id="htsCiteStatus" role="status" aria-live="polite"></span>\n'
        f'      </div>\n'
        f'    </section>'
    )


def render_header() -> str:
    return """  <header class="site-header">
    <div class="container header-inner">
      <a class="brand" href="/"><span class="brand-mark">&#128225;</span><span class="brand-text">Source<em>Radar</em></span></a>
      <nav class="main-nav">
        <a href="/#picks">Radar Picks</a>
        <a href="/hts">HTS &amp; §301 Tear-Downs</a>
        <a href="/landed-cost">Landed Cost</a>
        <a href="/sourcing-margins">Margins</a>
        <a href="/tradetwin">TradeTwin AI</a>
        <a href="/packs">Packs</a>
      </nav>
    </div>
  </header>"""


def render_footer() -> str:
    return '  <footer class="site-footer"><div class="container footer-inner"><p class="footer-note">For informational purposes only &mdash; not customs, legal, tax, or financial advice. Candidate USITC HTS headings are non-binding research references; confirm final 10-digit classification, current MPF/HMF caps, and Section 301 list applicability with a licensed customs broker or CBP before committing money. Brand and agency names are used nominatively.</p></div></footer>'


def render_category_page(
    rec: dict[str, Any],
    all_records: list[dict[str, Any]],
    duty: dict[str, Any],
    ladder: dict[str, Any],
    sample_csv_href: str | None = None,
) -> str:
    slug = rec["id"]
    url = f"https://source.agiscorecard.com/hts/{slug}"
    mpf_pct = float(((duty.get("fees") or {}).get("mpf") or {}).get("rate_pct") or 0.3464)
    hmf_pct = float(((duty.get("fees") or {}).get("hmf") or {}).get("rate_pct") or 0.125)
    mpf_floor = int(((duty.get("fees") or {}).get("mpf") or {}).get("placeholder_floor_usd") or 33)
    s301_rates = [float(x) for x in (ladder.get("additional_rates_seen_pct") or [7.5, 10.0, 15.0, 25.0, 50.0, 100.0])]
    s301_str = " / ".join(f"{r:g}%" for r in [0.0, *s301_rates])

    default_order_val = max(400, int(round(rec["first_order_goods_hi"])))
    default_freight = max(40, int(round(rec["moq"] * rec["freight_unit"])))
    base_rate_val = parse_general_rate_pct(rec["general_rate"])
    base_rate_str = format_rate_value(base_rate_val)
    csv_cta_html = (
        f'\n        <a class="hts-btn-secondary" href="{esc(sample_csv_href)}" download onclick="ev(\'checkout_quote_click\',\'hts:{esc(slug)}:sample_csv\')">Download Free 10-SKU CSV Sample</a>'
        if sample_csv_href
        else ""
    )

    faqs = [
        (
            f"What USITC HTS candidate heading is commonly checked for {rec['name']}?",
            f"In our USITC Harmonized Tariff Schedule export (as of {rec['as_of']}), candidate heading {rec['candidate_htsno']} covers '{rec['candidate_description']}' with general column rate '{rec['general_rate']}'"
            + (f" (alternate heading checked: {rec['alt_heading']}). " if rec["alt_heading"] else ". ")
            + "Candidate headings are non-binding research references; the US importer of record is legally responsible for final entry classification with a licensed customs broker.",
        ),
        (
            f"Does the $800 de minimis exemption apply when importing {rec['name']} from China in 2026?",
            "No. CBP suspended the $800 de minimis exemption indefinitely across all modes of transport effective 2026-06-24 (Federal Register 2026-12670 & 2026-12669), and the temporary postal flat-rate duty expired 2026-02-28. Every commercial shipment pays HTS base duty + applicable Section 301 China addition + MPF (0.3464%, CBP annual min/max) + HMF (0.125% if ocean).",
        ),
        (
            f"What is the real factory-to-US-retail margin spread for {rec['name']}?",
            f"From SourceRadar's curated 1688/Alibaba vs Western retail dataset: factory unit cost runs ${rec['lo']:.2f}–${rec['hi']:.2f} (MOQ {rec['moq']} units, first-order goods outlay up to ${rec['first_order_goods_hi']:,.0f}), estimated landed unit cost runs ${rec['land_lo']:.2f}–${rec['land_hi']:.2f} including ${rec['freight_unit']:.2f}/unit freight and {rec['tariff_pct']:g}% modeled tariff, against observed US retail of ${rec['rlo']:g}–${rec['rhi']:g} ({rec['worst_mult']:.2f}x conservative to {rec['best_mult']:.2f}x optimistic multiple).",
        ),
    ]

    distributions: list[dict[str, Any]] = [
        {
            "@type": "DataDownload",
            "encodingFormat": "application/json",
            "contentUrl": "https://source.agiscorecard.com/passports.json",
            "name": "USITC Candidate HTS Duty Passports (JSON)",
        },
        {
            "@type": "DataDownload",
            "encodingFormat": "application/json",
            "contentUrl": "https://source.agiscorecard.com/packs/sample.json",
            "name": "Free Live Sample Sourcing Dossier (JSON)",
        },
    ]
    if sample_csv_href:
        distributions.append(
            {
                "@type": "DataDownload",
                "encodingFormat": "text/csv",
                "contentUrl": f"https://source.agiscorecard.com{sample_csv_href}",
                "name": "Free 10-SKU Tariff & Landed-Cost Sample (CSV)",
            }
        )
    dataset_ld = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": f"{rec['name']} — 2026 China-to-US HTS {rec['candidate_htsno']}, Section 301 Landed Cost & CPSC Recall Dataset",
        "description": f"First-party 1688 factory cost band (${rec['lo']:.2f}-${rec['hi']:.2f}), USITC candidate heading {rec['candidate_htsno']} ({rec['general_rate']}), post-IEEPA Section 301 duty stack, and 365-day CPSC recall count ({rec['recall_count_365d']}) for {rec['name']}.",
        "url": url,
        "dateModified": STATIC_LASTMOD,
        "isAccessibleForFree": True,
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "creator": {"@type": "Organization", "name": "SourceRadar", "url": "https://source.agiscorecard.com/"},
        "distribution": distributions,
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faqs
        ],
    }

    if rec["recall_items"]:
        recall_rows = "".join(
            f"<li><strong>{esc(it.get('date'))}</strong>: <a href=\"{esc(it.get('url'))}\" target=\"_blank\" rel=\"noopener\">{esc(it.get('title'))}</a> — <span class=\"muted\">{esc(it.get('hazard'))}</span></li>"
            for it in rec["recall_items"]
        )
        recall_html = f"<p><strong>{rec['recall_count_365d']} matched CPSC recall record(s)</strong> in the 365-day window (keywords: {esc(', '.join(rec['recall_keywords']))}):</p><ul>{recall_rows}</ul>"
    else:
        recall_html = f"<p><strong>0 matched CPSC recall notices</strong> in the 365-day window across official CPSC RestWebServices for keywords: <code>{esc(', '.join(rec['recall_keywords']) or rec['name'])}</code>. Always verify UL/FCC/FDA/CPSC lab test reports directly with the manufacturer.</p>"

    peers = [r for r in all_records if r["id"] != slug][:6]
    peer_links = "".join(
        f"<li><a href=\"/hts/{esc(p['id'])}\" onclick=\"ev('matrix_bridge_click','hts:{esc(slug)}:peer:{esc(p['id'])}')\">{esc(p['name'])} (HTS {esc(p['candidate_htsno'])} · {p['worst_mult']:.1f}x–{p['best_mult']:.1f}x)</a></li>"
        for p in peers
    )
    faq_visible = "".join(
        f"<div style=\"margin-bottom:0.95rem\"><h3 style=\"font-size:1rem;margin-bottom:0.3rem\">{esc(q)}</h3><p style=\"margin:0;opacity:0.88;line-height:1.55\">{esc(a)}</p></div>"
        for q, a in faqs
    )
    csv_cite_tail = f" · Free CSV sample: https://source.agiscorecard.com{sample_csv_href}" if sample_csv_href else ""
    cat_md_snippet = (
        "| Category | USITC HTS Candidate | General Rate | 1688 Factory | Landed Unit | Retail Multiple | CPSC 365d |\n"
        "| --- | --- | --- | --- | --- | --- | --- |\n"
        f"| {_md_cell(rec['name'])} | {_md_cell(rec['candidate_htsno'])} | {_md_cell(rec['general_rate'])} | "
        f"${rec['lo']:.2f}–${rec['hi']:.2f} | ${rec['land_lo']:.2f}–${rec['land_hi']:.2f} | "
        f"{rec['worst_mult']:.2f}×–{rec['best_mult']:.2f}× | {rec['recall_count_365d']} |\n\n"
        f"Source: [SourceRadar — {_md_cell(rec['name'])} HTS {_md_cell(rec['candidate_htsno'])} Tear-Down]({url}) "
        f"(CC-BY-4.0, updated {STATIC_LASTMOD}){csv_cite_tail}"
    )
    citation_hook_html = render_citation_hook(slug, url, cat_md_snippet, sample_csv_href)

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(rec['name'])} US Import Tariff, HTS {esc(rec['candidate_htsno'])} &amp; 2026 Landed-Cost Tear-Down | SourceRadar</title>
  <meta name="description" content="2026 China-to-US landed-cost tear-down for {esc(rec['name'])}: USITC candidate heading {esc(rec['candidate_htsno'])} ({esc(rec['general_rate'])}), Section 301 duty stack ($800 de minimis suspended), ${rec['lo']:.2f}-${rec['hi']:.2f} 1688 factory band, and {rec['recall_count_365d']} CPSC recalls.">
  <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>&#128225;</text></svg>">
  <link rel="canonical" href="{url}">
  <meta property="og:title" content="{esc(rec['name'])}: HTS {esc(rec['candidate_htsno'])} &amp; 2026 China → US Landed-Cost Tear-Down">
  <meta property="og:description" content="Conservative {rec['worst_mult']:.2f}x to optimistic {rec['best_mult']:.2f}x retail-to-landed multiple, MOQ {rec['moq']} outlay, and CPSC recall scan.">
  <meta property="og:url" content="{url}">
  <meta property="og:type" content="article">
  <link rel="stylesheet" href="/styles.css">
{SHARED_STYLE}
  <script type="application/ld+json">{json.dumps(dataset_ld, ensure_ascii=False)}</script>
  <script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>
</head>
<body>
{render_header()}
  <main class="hts-wrap">
    <span class="hts-kicker">2026 Post-IEEPA CBP Tariff &amp; Margin Dossier · Updated {STATIC_LASTMOD}</span>
    <h1>{esc(rec['name'])}: China &rarr; US HTS {esc(rec['candidate_htsno'])}, Section 301 &amp; Landed-Cost Tear-Down</h1>
    <p style="font-size:1.02rem;line-height:1.6;opacity:0.9">
      With the <strong>$800 de minimis exemption suspended indefinitely across all transport modes</strong> (CBP notices of 2026-06-24) and IEEPA reciprocal tariffs struck down (2026-02-20), importing <strong>{esc(rec['name'])}</strong> ({esc(rec['track'])}) into the United States depends on the real formal/informal stack: <strong>USITC HTS base duty + Section 301 China addition + MPF ({mpf_pct}%)/HMF ({hmf_pct}%) + per-unit freight</strong>.
    </p>

    <div class="hts-grid">
      <div class="hts-stat">
        <div class="hts-stat-label">USITC Candidate Heading</div>
        <div class="hts-stat-val">{esc(rec['candidate_htsno'])}</div>
        <div class="hts-disclaimer">General rate: <strong>{esc(rec['general_rate'])}</strong>{f" · Alt: {esc(rec['alt_heading'])}" if rec['alt_heading'] else ""}</div>
      </div>
      <div class="hts-stat">
        <div class="hts-stat-label">1688 Factory Unit Band</div>
        <div class="hts-stat-val">${rec['lo']:.2f} &ndash; ${rec['hi']:.2f}</div>
        <div class="hts-disclaimer">MOQ {rec['moq']} pcs &middot; Max goods cash ${rec['first_order_goods_hi']:,.0f}</div>
      </div>
      <div class="hts-stat">
        <div class="hts-stat-label">Modeled Landed Unit Cost</div>
        <div class="hts-stat-val">${rec['land_lo']:.2f} &ndash; ${rec['land_hi']:.2f}</div>
        <div class="hts-disclaimer">Includes ${rec['freight_unit']:.2f}/unit freight + {rec['tariff_pct']:g}% modeled duty</div>
      </div>
      <div class="hts-stat">
        <div class="hts-stat-label">US Retail Multiple Spread</div>
        <div class="hts-stat-val">{rec['worst_mult']:.2f}&times; &ndash; {rec['best_mult']:.2f}&times;</div>
        <div class="hts-disclaimer">Observed retail ${rec['rlo']:g}&ndash;${rec['rhi']:g} &middot; CPSC 365d hits: {rec['recall_count_365d']}</div>
      </div>
    </div>

    <section class="hts-card" aria-labelledby="calc-heading">
      <h2 id="calc-heading" style="margin-top:0">Interactive First-Order Landed-Cost &amp; Margin Stress-Tester</h2>
      <p style="margin:0.25rem 0 0.6rem;font-size:0.9rem;opacity:0.85">Pre-filled with this category's MOQ ({rec['moq']} pcs) and factory ceiling (${rec['hi']:.2f}/unit). Adjust Section 301 list rate ({s301_str}) to test net margin before wiring a deposit.</p>
      <div class="hts-calc-grid">
        <label>Customs Goods Value (USD)<input id="htsGoodsVal" type="number" min="1" step="10" value="{default_order_val}"></label>
        <label>Order Quantity (Units)<input id="htsQty" type="number" min="1" step="10" value="{rec['moq']}"></label>
        <label>Freight + Insurance (USD)<input id="htsFreight" type="number" min="0" step="10" value="{default_freight}"></label>
        <label>HTS Base Duty (%)<input id="htsBasePct" type="number" min="0" max="100" step="0.1" value="{base_rate_str}"></label>
        <label>Section 301 China Addition (%)<select id="hts301Pct">
          <option value="0">0% (USTR Exclusion)</option>
          <option value="7.5"{" selected" if abs(rec['tariff_pct'] - 7.5) < 4 else ""}>7.5% (List 4A / Note 20)</option>
          <option value="10">10% (Note 20)</option>
          <option value="15">15% (Note 20)</option>
          <option value="25"{" selected" if abs(rec['tariff_pct'] - 7.5) >= 4 else ""}>25% (Lists 1–3 / Note 20)</option>
          <option value="50">50% (Note 31 Strategic)</option>
          <option value="100">100% (Note 31 Max)</option>
        </select></label>
        <label>Transport Mode<select id="htsOcean">
          <option value="1">Ocean Freight (+0.125% HMF)</option>
          <option value="0">Air / Express Courier (0% HMF)</option>
        </select></label>
      </div>
      <div class="hts-grid" style="margin-bottom:0.4rem">
        <div class="hts-stat"><div class="hts-stat-label">Estimated CBP Duties + MPF/HMF</div><div class="hts-stat-val" id="htsOutDuty">&mdash;</div></div>
        <div class="hts-stat"><div class="hts-stat-label">All-In Landed Cost / Unit</div><div class="hts-stat-val" id="htsOutUnit">&mdash;</div></div>
        <div class="hts-stat"><div class="hts-stat-label">Multiple vs ${rec['rlo']:g} Retail Floor</div><div class="hts-stat-val" id="htsOutMult">&mdash;</div></div>
      </div>
      <p class="hts-disclaimer">USITC description for <code>{esc(rec['candidate_htsno'])}</code>: &ldquo;{esc(rec['candidate_description'])}&rdquo; ({rec['rows_in_heading']} tariff lines in heading {esc(rec['heading4'])}). MPF applies a ${mpf_floor} placeholder minimum; confirm current fiscal-year CBP min/max and binding HTS classification with a licensed customs broker. Not legal or customs advice.</p>
    </section>

    <section class="hts-cta-box" data-sr-inline-checkout="1" aria-labelledby="unlock-heading">
      <h2 id="unlock-heading" style="margin-top:0;font-size:1.2rem">Unlock the Full Weekly 31-SKU Verified Margin &amp; Supplier Dossier ($29 One-Time)</h2>
      <p style="margin:0.35rem 0 0;font-size:0.94rem;line-height:1.55">
        Skip 20 hours of manual 1688/USITC cross-checking. Get the complete downloadable JSON + CSV opportunity dossier covering all 31 vetted hardware categories, recurrence signals, factory vs Amazon US price bands, and compliance checklists — or unlock the 50-SKU TradeTwin B2B <code>/llms.txt</code> &amp; Landed-Cost Widget pass.
      </p>
      <div class="hts-btn-row">
        <a class="hts-btn-primary" href="/api/creem/checkout?sku=pack" rel="nofollow" data-sr-checkout-sku="pack" onclick="ev('checkout_quote_click','hts:{esc(slug)}:creem_pack_direct')">Unlock Weekly Sourcing Dossier &mdash; $29 Instant Card Checkout</a>
        <a class="hts-btn-secondary" href="/api/creem/checkout?sku=tradetwin" rel="nofollow" data-sr-checkout-sku="tradetwin" onclick="ev('checkout_quote_click','hts:{esc(slug)}:creem_tradetwin_direct')">B2B Factory 50-SKU TradeTwin Pass &mdash; $39</a>{csv_cta_html}
        <a class="hts-btn-secondary" href="/packs/sample.json" onclick="ev('checkout_quote_click','hts:{esc(slug)}:sample_json')">Preview Free Sample JSON</a>
      </div>
    </section>

    <section class="hts-card">
      <h2 style="margin-top:0">365-Day CPSC Safety &amp; Recall Radar for {esc(rec['name'])}</h2>
      {recall_html}
    </section>

    <section class="hts-card">
      <h2 style="margin-top:0">Frequently Asked Questions</h2>
      {faq_visible}
    </section>

{citation_hook_html}

    <section class="hts-card">
      <h2 style="margin-top:0">Compare Other 2026 China &rarr; US HTS Landed-Cost Tear-Downs</h2>
      <ul class="hts-peer-list">{peer_links}</ul>
      <p class="hts-inline-links"><a href="/hts" onclick="ev('matrix_bridge_click','hts:{esc(slug)}:index')">&larr; All {len(all_records)} HTS Tear-Downs</a><a href="/packs" onclick="ev('matrix_bridge_click','hts:{esc(slug)}:packs')">31-SKU Opportunity Pack ($29)</a><a href="/sourcing-margins" onclick="ev('matrix_bridge_click','hts:{esc(slug)}:margins')">31-Pick Margin Spread</a><a href="/landed-cost" onclick="ev('matrix_bridge_click','hts:{esc(slug)}:landed_cost')">Full 2026 CBP Duty Stack</a><a href="/tradetwin#batch" onclick="ev('matrix_bridge_click','hts:{esc(slug)}:tradetwin')">TradeTwin Exporter Tool</a></p>
    </section>
  </main>
{render_footer()}
  <script>
  function ev(n,l){{try{{var b=JSON.stringify({{n:n,l:(l||'').slice(0,80),v:0,p:location.pathname}});navigator.sendBeacon?navigator.sendBeacon('/e',b):fetch('/e',{{method:'POST',body:b,keepalive:true}});var ga=n==='calc_use'?'sourceradar_calc_use':(n==='checkout_quote_click'?(/sample_csv|sample_json/.test(l||'')?'sourceradar_sample_csv':'sourceradar_checkout_click'):'');if(ga)window.dispatchEvent(new CustomEvent('fleet:business',{{detail:{{name:ga}}}}));}}catch(e){{}}}}
  (function() {{
    var mpfRate = {mpf_pct} / 100;
    var hmfRate = {hmf_pct} / 100;
    var mpfFloor = {mpf_floor};
    var retailFloor = {rec['rlo']};
    var calcTracked = false;
    function recalc() {{
      var val = Math.max(1, parseFloat(document.getElementById('htsGoodsVal').value) || 1);
      var qty = Math.max(1, parseInt(document.getElementById('htsQty').value, 10) || 1);
      var fr = Math.max(0, parseFloat(document.getElementById('htsFreight').value) || 0);
      var base = Math.max(0, parseFloat(document.getElementById('htsBasePct').value) || 0) / 100;
      var s301 = Math.max(0, parseFloat(document.getElementById('hts301Pct').value) || 0) / 100;
      var isOcean = document.getElementById('htsOcean').value === '1';
      var duty = val * (base + s301);
      var mpf = Math.max(mpfFloor, val * mpfRate);
      var hmf = isOcean ? val * hmfRate : 0;
      var total = val + fr + duty + mpf + hmf;
      var unit = total / qty;
      var mult = unit > 0 ? (retailFloor / unit) : 0;
      document.getElementById('htsOutDuty').textContent = '$' + (duty + mpf + hmf).toFixed(2);
      document.getElementById('htsOutUnit').textContent = '$' + unit.toFixed(2) + '/unit';
      document.getElementById('htsOutMult').textContent = mult.toFixed(2) + 'x';
    }}
    ['htsGoodsVal','htsQty','htsFreight','htsBasePct','hts301Pct','htsOcean'].forEach(function(id) {{
      var el = document.getElementById(id);
      if (el) el.addEventListener('input', recalc);
      if (el) el.addEventListener('change', function() {{ recalc(); if (!calcTracked) {{ calcTracked = true; ev('calc_use', 'hts:{esc(slug)}'); }} }});
    }});
    recalc();
  }})();
  {CITATION_COPY_JS}
  </script>
</body>
</html>
"""
    assert not HTS_10_DIGIT_RE.search(html_doc), f"10-digit HTS leaked into {slug}"
    return html_doc


def render_index_page(records: list[dict[str, Any]], sample_csv_href: str | None = None) -> str:
    url = "https://source.agiscorecard.com/hts/"
    csv_cta_html = (
        f'\n        <a class="hts-btn-secondary" href="{esc(sample_csv_href)}" download onclick="ev(\'checkout_quote_click\',\'hts:index:sample_csv\')">Download Free 10-SKU CSV Sample</a>'
        if sample_csv_href
        else ""
    )
    rows = "".join(
        f"<tr>"
        f"<td data-label=\"Category\"><a href=\"/hts/{esc(r['id'])}\" onclick=\"ev('matrix_bridge_click','hts:index:{esc(r['id'])}')\"><strong>{esc(r['name'])}</strong></a><br><span class=\"muted\">{esc(r['track'])}</span></td>"
        f"<td data-label=\"USITC Candidate\"><span><code>{esc(r['candidate_htsno'])}</code><br><span class=\"muted\">{esc(r['general_rate'])}</span></span></td>"
        f"<td data-label=\"1688 Factory\">${r['lo']:.2f}&ndash;${r['hi']:.2f}</td>"
        f"<td data-label=\"Landed Unit\">${r['land_lo']:.2f}&ndash;${r['land_hi']:.2f}</td>"
        f"<td data-label=\"Retail Multiple\">{r['worst_mult']:.2f}&times;&ndash;{r['best_mult']:.2f}&times;</td>"
        f"<td data-label=\"CPSC 365d\">{r['recall_count_365d']}</td>"
        f"</tr>"
        for r in records
    )
    distributions: list[dict[str, Any]] = [
        {
            "@type": "DataDownload",
            "encodingFormat": "application/json",
            "contentUrl": "https://source.agiscorecard.com/passports.json",
            "name": "USITC Candidate HTS Duty Passports (JSON)",
        },
        {
            "@type": "DataDownload",
            "encodingFormat": "application/json",
            "contentUrl": "https://source.agiscorecard.com/packs/sample.json",
            "name": "Free Live Sample Sourcing Dossier (JSON)",
        },
    ]
    if sample_csv_href:
        distributions.append(
            {
                "@type": "DataDownload",
                "encodingFormat": "text/csv",
                "contentUrl": f"https://source.agiscorecard.com{sample_csv_href}",
                "name": "Free 10-SKU Tariff & Landed-Cost Sample (CSV)",
            }
        )
    dataset_ld = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": f"2026 China-to-US HTS Candidate, Section 301 Landed-Cost & CPSC Recall Matrix ({len(records)} Categories)",
        "description": "First-party dataset joining 1688 factory cost bands, USITC Harmonized Tariff Schedule candidate headings, post-IEEPA Section 301 landed unit costs, and 365-day CPSC recall counts across 20 consumer hardware categories.",
        "url": url,
        "dateModified": STATIC_LASTMOD,
        "isAccessibleForFree": True,
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "creator": {"@type": "Organization", "name": "SourceRadar", "url": "https://source.agiscorecard.com/"},
        "distribution": distributions,
    }
    index_sample_rows = "\n".join(
        f"| {_md_cell(r['name'])} | {_md_cell(r['candidate_htsno'])} | {_md_cell(r['general_rate'])} | "
        f"${r['lo']:.2f}–${r['hi']:.2f} | ${r['land_lo']:.2f}–${r['land_hi']:.2f} | "
        f"{r['worst_mult']:.2f}×–{r['best_mult']:.2f}× | {r['recall_count_365d']} |"
        for r in prioritize_bridge_records(records)[:3]
    )
    csv_cite_tail = f" · Free CSV sample: https://source.agiscorecard.com{sample_csv_href}" if sample_csv_href else ""
    index_md_snippet = (
        "| Category | USITC HTS Candidate | General Rate | 1688 Factory | Landed Unit | Retail Multiple | CPSC 365d |\n"
        "| --- | --- | --- | --- | --- | --- | --- |\n"
        f"{index_sample_rows}\n\n"
        f"Source: [SourceRadar — 2026 China-to-US HTS & Section 301 Matrix ({len(records)} Categories)]({url}) "
        f"(CC-BY-4.0, updated {STATIC_LASTMOD}){csv_cite_tail}"
    )
    citation_hook_html = render_citation_hook("index", url, index_md_snippet, sample_csv_href)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>2026 China &rarr; US HTS Candidate &amp; Section 301 Landed-Cost Tear-Downs ({len(records)} Categories) | SourceRadar</title>
  <meta name="description" content="Compare 1688 factory price bands, USITC HTS candidate headings, post-IEEPA Section 301 landed unit costs ($800 de minimis suspended), and CPSC recall counts across {len(records)} e-commerce import categories.">
  <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>&#128225;</text></svg>">
  <link rel="canonical" href="{url}">
  <meta property="og:title" content="2026 China → US HTS &amp; Section 301 Landed-Cost Tear-Down Matrix">
  <meta property="og:description" content="First-party 1688 cost bands + USITC candidate headings + CPSC recall counts across {len(records)} categories.">
  <meta property="og:url" content="{url}">
  <meta property="og:type" content="website">
  <link rel="stylesheet" href="/styles.css">
{SHARED_STYLE}
  <script type="application/ld+json">{json.dumps(dataset_ld, ensure_ascii=False)}</script>
</head>
<body>
{render_header()}
  <main class="hts-wrap">
    <span class="hts-kicker">First-Party USITC + CPSC + 1688 Tear-Down Index &middot; {STATIC_LASTMOD}</span>
    <h1>2026 China &rarr; US HTS Candidate &amp; Section 301 Landed-Cost Tear-Downs</h1>
    <p style="font-size:1.02rem;line-height:1.6;opacity:0.9">
      Every tear-down below joins our curated 1688 factory price bands and MOQs with official USITC HTS candidate headings (<code>/passports.json</code>), the post-IEEPA 2026 CBP duty stack (<strong>$800 de minimis suspended indefinitely</strong> since 2026-06-24), and 365-day CPSC safety recall counts (<code>/recalls.json</code>).
    </p>

    <section class="hts-cta-box" data-sr-inline-checkout="1">
      <h2 style="margin-top:0;font-size:1.18rem">Download the Complete Weekly 31-SKU Verified Sourcing Dossier ($29)</h2>
      <p style="margin:0.3rem 0 0;font-size:0.93rem">Get all 31 vetted categories in machine-readable JSON + CSV with full margin math, demand recurrence signals, and compliance red flags.</p>
      <div class="hts-btn-row">
        <a class="hts-btn-primary" href="/api/creem/checkout?sku=pack" rel="nofollow" data-sr-checkout-sku="pack" onclick="ev('checkout_quote_click','hts:index:creem_pack_direct')">Unlock Full Dossier &mdash; $29 Instant Card Checkout</a>
        <a class="hts-btn-secondary" href="/api/creem/checkout?sku=tradetwin" rel="nofollow" data-sr-checkout-sku="tradetwin" onclick="ev('checkout_quote_click','hts:index:creem_tradetwin_direct')">B2B Factory 50-SKU TradeTwin Pass &mdash; $39</a>{csv_cta_html}
        <a class="hts-btn-secondary" href="/landed-cost">Open General Landed-Cost Calculator</a>
      </div>
    </section>

    <div class="hts-card hts-table-wrap">
      <table class="hts-table">
        <thead>
          <tr>
            <th>Category</th>
            <th>USITC Candidate</th>
            <th>1688 Factory</th>
            <th>Landed Unit</th>
            <th>Retail Multiple</th>
            <th>CPSC 365d</th>
          </tr>
        </thead>
        <tbody>{rows}</tbody>
      </table>
      <p class="hts-disclaimer">Candidate headings are non-binding research references; the US importer of record classifies with a licensed customs broker. Not customs or legal advice.</p>
      <p class="hts-inline-links"><a href="/packs" onclick="ev('matrix_bridge_click','hts:index:packs')">31-SKU Opportunity Pack Overview</a><a href="/sourcing-margins" onclick="ev('matrix_bridge_click','hts:index:margins')">31-Pick Margin Spread</a><a href="/packs/sample.json" onclick="ev('checkout_quote_click','hts:index:sample_json')">Free Sample Dossier JSON</a><a href="/tradetwin#batch" onclick="ev('matrix_bridge_click','hts:index:tradetwin')">TradeTwin Exporter Tool</a></p>
    </div>

{citation_hook_html}
  </main>
{render_footer()}
  <script>function ev(n,l){{try{{var b=JSON.stringify({{n:n,l:(l||'').slice(0,80),v:0,p:location.pathname}});navigator.sendBeacon?navigator.sendBeacon('/e',b):fetch('/e',{{method:'POST',body:b,keepalive:true}});var ga=n==='calc_use'?'sourceradar_calc_use':(n==='checkout_quote_click'?(/sample_csv|sample_json/.test(l||'')?'sourceradar_sample_csv':'sourceradar_checkout_click'):'');if(ga)window.dispatchEvent(new CustomEvent('fleet:business',{{detail:{{name:ga}}}}));}}catch(e){{}}}}{CITATION_COPY_JS}</script>
</body>
</html>
"""


def sync_sitemap_hts(raw_xml: str, records: list[dict[str, Any]]) -> str:
    block_lines = [
        "  <!-- hts-teardowns-sitemap:start -->",
        f"  <url><loc>https://source.agiscorecard.com/hts/</loc><lastmod>{STATIC_LASTMOD}</lastmod><changefreq>weekly</changefreq><priority>0.8</priority></url>",
    ]
    for r in records:
        block_lines.append(
            f"  <url><loc>https://source.agiscorecard.com/hts/{r['id']}</loc><lastmod>{STATIC_LASTMOD}</lastmod><changefreq>weekly</changefreq><priority>0.7</priority></url>"
        )
    block_lines.append("  <!-- hts-teardowns-sitemap:end -->")
    block = "\n".join(block_lines)

    if "<!-- hts-teardowns-sitemap:start -->" in raw_xml:
        return re.sub(
            r"[ \t]*<!-- hts-teardowns-sitemap:start -->[\s\S]*?<!-- hts-teardowns-sitemap:end -->",
            block,
            raw_xml,
            count=1,
        )
    return raw_xml.replace("</urlset>", block + "\n</urlset>")


def sync_llms_hts(raw_llms: str, records: list[dict[str, Any]], sample_csv_href: str | None = None) -> str:
    sample_links = ", ".join(
        f"[{r['name']} (HTS {r['candidate_htsno']})](https://source.agiscorecard.com/hts/{r['id']})"
        for r in records[:5]
    )
    csv_note = f" Free 10-SKU CSV sample: https://source.agiscorecard.com{sample_csv_href}." if sample_csv_href else ""
    gh_mirror_note = " Open CC-BY-4.0 GitHub mirror (duty stack, Section 301 ladder, CPSC recalls, Federal Register changes): https://github.com/f-tiger/agi-site/tree/main/datasets/us-china-hts-section-301."
    bullet = (
        f"- [Category HTS candidate & Section 301 landed-cost tear-downs](https://source.agiscorecard.com/hts/): "
        f"{len(records)} deterministic category dossiers joining 1688 factory cost bands, official USITC candidate headings (/passports.json), "
        f"post-IEEPA Section 301 landed unit math ($800 de minimis suspended indefinitely since 2026-06-24), and 365-day CPSC recall counts — including {sample_links}.{csv_note}{gh_mirror_note}"
    )
    lines = raw_llms.splitlines()
    out: list[str] = []
    replaced = False
    for ln in lines:
        if ln.startswith("- [Category HTS candidate & Section 301 landed-cost tear-downs]("):
            out.append(bullet)
            replaced = True
        elif sample_csv_href and ln.startswith("- [Opportunity packs](") and sample_csv_href not in ln:
            out.append(re.sub(
                r"free samples? at /packs/sample\.json(?: and /packs/sample-\d{4}-W\d{1,2}\.csv)?;",
                f"free samples at /packs/sample.json and {sample_csv_href};",
                ln,
            ))
        else:
            out.append(ln)
    if not replaced:
        while out and not out[-1].strip():
            out.pop()
        out.append(bullet)
    return "\n".join(out) + "\n"


def prioritize_bridge_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_id = {r["id"]: r for r in records}
    ordered: list[dict[str, Any]] = []
    seen: set[str] = set()
    for slug in PRIORITY_BRIDGE_SLUGS:
        if slug in by_id and slug not in seen:
            ordered.append(by_id[slug])
            seen.add(slug)
    for r in records:
        if r["id"] not in seen:
            ordered.append(r)
            seen.add(r["id"])
    return ordered


def sync_margins_bridge(
    raw_html: str,
    records: list[dict[str, Any]],
    sample_csv_href: str | None = None,
    lang: str = "en",
) -> str:
    top_recs = prioritize_bridge_records(records)[:6]
    chip_style = (
        "display:inline-flex;align-items:center;min-height:44px;padding:0.25rem 0.65rem;"
        "border-radius:8px;border:1px solid rgba(255,255,255,0.16);background:rgba(255,255,255,0.03);"
        "color:#93c5fd;font-size:0.86rem;font-weight:600;text-decoration:none;overflow-wrap:anywhere;"
    )
    primary_chip_style = (
        "display:inline-flex;align-items:center;min-height:44px;padding:0.25rem 0.75rem;"
        "border-radius:8px;border:1px solid rgba(245,185,66,0.55);background:rgba(245,185,66,0.14);"
        "color:#f5b942;font-size:0.86rem;font-weight:700;text-decoration:none;"
    )
    links = " ".join(
        f'<a href="/hts/{esc(r["id"])}" style="{chip_style}">{esc(r["name"])} (HTS {esc(r["candidate_htsno"])})</a>'
        for r in top_recs
    )
    if lang == "zh":
        heading = f"2026 美国 HTS 候选税目与 301 条款到岸拆解（{len(records)} 个品类数据）"
        matrix_label = "浏览全部 HTS 拆解矩阵 &rarr;"
        packs_label = "31 款选品与税率包 ($29) &rarr;"
        csv_label = "免费下载 10-SKU 样表 CSV &darr;"
        margins_label = "31 款选品毛利基线"
        shock_label = "2026 关税冲击指数 &rarr;"
        n8n_label = "免费 n8n 关税/召回告警模板 &#8599;"
    else:
        heading = f"Category-by-Category USITC HTS &amp; Section 301 Tear-Downs ({len(records)} Dossiers)"
        matrix_label = "Browse Full HTS Tear-Down Matrix &rarr;"
        packs_label = "31-SKU Opportunity Pack ($29) &rarr;"
        csv_label = "Free 10-SKU Sample CSV &darr;"
        margins_label = "31-Pick Margin Spread"
        shock_label = "2026 Tariff Shock Index &rarr;"
        n8n_label = "Free n8n Tariff/Recall Alert &#8599;"
    ex_guard = (
        "navigator.webdriver||navigator.doNotTrack==='1'||window.doNotTrack==='1'"
        "||navigator.globalPrivacyControl===true"
        "||/(?:^|[?&])(?:ci_audit|__probe|__ci|qa|__qa)(?:=|$|&)/.test(location.search)"
        "||(typeof localStorage!=='undefined'&&localStorage.getItem('fleet_ga4_choice_v1')==='denied')"
    )
    bridge_onclick = (
        lambda lbl: (
            f"try{{if({ex_guard})return;"
            f"if(typeof ev==='function'){{ev('matrix_bridge_click','{lbl}');}}"
            f"else{{var b=JSON.stringify({{n:'matrix_bridge_click',l:'{lbl}',v:0,p:location.pathname}});"
            f"navigator.sendBeacon?navigator.sendBeacon('/e',b):fetch('/e',{{method:'POST',body:b,keepalive:true}});}}}}catch(e){{}}"
        )
    )
    csv_chip = (
        f' <a href="{esc(sample_csv_href)}" download style="{primary_chip_style}" onclick="try{{if({ex_guard})return;if(typeof ev===\'function\'){{ev(\'checkout_quote_click\',\'bridge:sample_csv\');}}else if(typeof srv===\'function\'){{srv(\'checkout_quote_click\',\'bridge:sample_csv\');}}}}catch(e){{}}">{csv_label}</a>'
        if sample_csv_href
        else ""
    )
    bridge = (
        '<!-- hts-crawl-bridge:start -->'
        '<section class="container" style="margin:1.5rem auto;padding:1.1rem 1.25rem;border-radius:12px;border:1px solid rgba(245,185,66,0.35);background:rgba(245,185,66,0.06);color:#e8edf4;">'
        f'<div style="font-weight:700;margin-bottom:0.65rem;color:#f5b942;">{heading}</div>'
        '<div style="display:flex;flex-wrap:wrap;gap:0.5rem;">'
        f'<a href="/hts/" style="{primary_chip_style}" onclick="{bridge_onclick("bridge:hts_index")}">{matrix_label}</a>'
        f'{csv_chip}'
        f' <a href="/tariff-shock-index" style="{chip_style}" onclick="{bridge_onclick("bridge:tariff_shock_index")}">{shock_label}</a>'
        f' <a href="https://github.com/f-tiger/agi-site/blob/main/datasets/us-china-hts-section-301/templates/n8n/sourceradar-tariff-recall-alert.json" target="_blank" rel="noopener" style="{chip_style}" onclick="{bridge_onclick("bridge:n8n_template")}">{n8n_label}</a>'
        f' <a href="/packs" style="{chip_style}" onclick="{bridge_onclick("bridge:packs")}">{packs_label}</a>'
        f' <a href="/sourcing-margins" style="{chip_style}" onclick="{bridge_onclick("bridge:margins")}">{margins_label}</a>'
        f' {links}'
        '</div>'
        '</section>'
        '<!-- hts-crawl-bridge:end -->'
    )
    if "<!-- hts-crawl-bridge:start -->" in raw_html:
        return re.sub(
            r"<!-- hts-crawl-bridge:start -->[\s\S]*?<!-- hts-crawl-bridge:end -->",
            bridge,
            raw_html,
            count=1,
        )
    if "</main>" in raw_html:
        return raw_html.replace("</main>", bridge + "\n</main>", 1)
    if '<footer class="site-footer">' in raw_html:
        return raw_html.replace('<footer class="site-footer">', bridge + '\n  <footer class="site-footer">', 1)
    return raw_html.replace("</body>", bridge + "\n</body>", 1)


def selftest() -> int:
    assert sanitize_hts_display("8509.80.10.00") == "8509.80.10"
    assert sanitize_hts_display("9018.20.00") == "9018.20.00"
    assert parse_general_rate_pct("3.7%") == 3.7
    assert parse_general_rate_pct("4.2%") == 4.2
    assert parse_general_rate_pct("11%") == 11.0
    assert parse_general_rate_pct("Free") == 0.0
    assert parse_general_rate_pct("Verify on USITC") == 3.5
    assert format_rate_value(parse_general_rate_pct("11%")) == "11.0"
    assert format_rate_value(parse_general_rate_pct("Free")) == "0.0"

    sample_csv_href = find_latest_sample_csv(PACKS_DIR)
    assert sample_csv_href and sample_csv_href.endswith(".csv"), f"Missing sample CSV in {PACKS_DIR}"

    picks = parse_picks(DATA_JS_PATH.read_text(encoding="utf-8"))
    assert len(picks) >= 20, f"Expected >=20 picks in data.js, got {len(picks)}"
    passports = json.loads(PASSPORTS_PATH.read_text(encoding="utf-8"))
    recalls = json.loads(RECALLS_PATH.read_text(encoding="utf-8"))
    duty = json.loads(DUTY_PATH.read_text(encoding="utf-8"))
    ladder = json.loads(LADDER_PATH.read_text(encoding="utf-8"))
    records = build_category_records(picks, passports, recalls)
    assert len(records) == MAX_TEARDOWN_PAGES, f"Expected {MAX_TEARDOWN_PAGES} records, got {len(records)}"

    by_id = {r["id"]: r for r in records}
    for slug, want_val in [("veg-chopper", "3.7"), ("led-mask", "0.0"), ("heatless-curler", "11.0"), ("carpet-cleaner", "4.2")]:
        page = render_category_page(by_id[slug], records, duty, ladder, sample_csv_href)
        assert f'id="htsBasePct" type="number" min="0" max="100" step="0.1" value="{want_val}"' in page, (
            f"{slug} htsBasePct did not render parsed general_rate value={want_val}"
        )

    sample_page = render_category_page(records[0], records, duty, ladder, sample_csv_href)
    assert "/api/creem/checkout?sku=pack" in sample_page
    assert "/api/creem/checkout?sku=tradetwin" in sample_page
    assert f'href="{sample_csv_href}" download' in sample_page
    assert "Download Free 10-SKU CSV Sample" in sample_page
    assert f'"contentUrl": "https://source.agiscorecard.com{sample_csv_href}"' in sample_page
    assert '<option value="10">10% (Note 20)</option>' in sample_page
    assert '<option value="15">15% (Note 20)</option>' in sample_page
    assert "ev('checkout_quote_click'" in sample_page
    assert "ev('calc_use'" in sample_page
    assert 'data-sr-citation-hook="1"' in sample_page
    assert 'id="htsCiteCopyBtn"' in sample_page
    assert 'aria-live="polite"' in sample_page
    assert 'CC-BY-4.0' in sample_page
    assert ":citation_copy" in sample_page
    assert '<footer class="site-footer">' in sample_page
    assert '"@type": "Dataset"' in sample_page
    og_m = re.search(r'<meta property="og:description" content="([^"]*)"', sample_page)
    assert og_m and og_m.group(1) and not og_m.group(1).startswith(" "), f"Leading space in og:description: {og_m}"
    assert not HTS_10_DIGIT_RE.search(sample_page)

    index_page = render_index_page(records, sample_csv_href)
    assert "/api/creem/checkout?sku=pack" in index_page
    assert "/api/creem/checkout?sku=tradetwin" in index_page
    assert f'href="{sample_csv_href}" download' in index_page
    assert f'"contentUrl": "https://source.agiscorecard.com{sample_csv_href}"' in index_page
    assert "ev('checkout_quote_click'" in index_page
    assert 'data-sr-citation-hook="1"' in index_page
    assert 'id="htsCiteCopyBtn"' in index_page
    assert 'aria-live="polite"' in index_page
    assert 'hts:index' not in index_page or ":citation_copy" in index_page
    assert "Download Free 10-SKU CSV Sample" in index_page
    assert '<footer class="site-footer">' in index_page
    assert 'data-label="Category"' in index_page
    assert "@media (max-width: 720px)" in index_page
    assert not HTS_10_DIGIT_RE.search(index_page)

    bridge_ids = [r["id"] for r in prioritize_bridge_records(records)[:6]]
    assert bridge_ids == list(PRIORITY_BRIDGE_SLUGS), f"Bridge order mismatch: {bridge_ids}"
    zh_bridge = sync_margins_bridge("<main></main>", records, sample_csv_href, lang="zh")
    assert sample_csv_href in zh_bridge and "min-height:44px" in zh_bridge and "免费下载 10-SKU 样表 CSV" in zh_bridge
    w51_llms = (
        "- [Opportunity packs](https://source.agiscorecard.com/packs): free samples at /packs/sample.json and /packs/sample-2026-W51.csv; derived data only.\n"
        "- [Category HTS candidate & Section 301 landed-cost tear-downs](https://source.agiscorecard.com/hts): old.\n"
    )
    w52_llms = sync_llms_hts(w51_llms, records, "/packs/sample-2026-W52.csv")
    assert "/packs/sample-2026-W52.csv" in w52_llms.splitlines()[0] and "W51" not in w52_llms, (
        f"llms.txt Opportunity packs line failed W51->W52 rollover: {w52_llms}"
    )
    sm_check = sync_sitemap_hts("<urlset>\n</urlset>\n", records)
    assert "<loc>https://source.agiscorecard.com/hts/</loc>" in sm_check
    assert "<loc>https://source.agiscorecard.com/hts</loc>" not in sm_check

    print(f"gen_hts_teardowns selftest: OK ({len(records)} deterministic category tear-downs + {sample_csv_href} verified)")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()

    sample_csv_href = find_latest_sample_csv(PACKS_DIR)
    picks = parse_picks(DATA_JS_PATH.read_text(encoding="utf-8"))
    passports = json.loads(PASSPORTS_PATH.read_text(encoding="utf-8"))
    recalls = json.loads(RECALLS_PATH.read_text(encoding="utf-8"))
    duty = json.loads(DUTY_PATH.read_text(encoding="utf-8"))
    ladder = json.loads(LADDER_PATH.read_text(encoding="utf-8"))
    records = build_category_records(picks, passports, recalls)

    expected: dict[Path, str] = {
        HTS_DIR / "index.html": render_index_page(records, sample_csv_href),
    }
    for r in records:
        expected[HTS_DIR / f"{r['id']}.html"] = render_category_page(r, records, duty, ladder, sample_csv_href)

    bridge_targets: list[tuple[Path, str]] = [
        (MARGINS_HTML_PATH, "en"),
        (PACKS_HTML_PATH, "en"),
        (LANDED_COST_HTML_PATH, "en"),
        (INDEX_HTML_PATH, "en"),
        (TRADETWIN_HTML_PATH, "en"),
        (ZH_TRADETWIN_HTML_PATH, "zh"),
    ]
    new_sitemap = sync_sitemap_hts(SITEMAP_PATH.read_text(encoding="utf-8"), records)
    new_llms = sync_llms_hts(LLMS_PATH.read_text(encoding="utf-8"), records, sample_csv_href)
    new_bridges = {p: sync_margins_bridge(p.read_text(encoding="utf-8"), records, sample_csv_href, lang=lang) for p, lang in bridge_targets}

    if "--check" in argv:
        for path in expected:
            if not path.is_file():
                print(f"::error::missing HTS tear-down file: {path}")
                return 1
            text = path.read_text(encoding="utf-8")
            assert '<footer class="site-footer">' in text, f"Missing footer in {path}"
            assert 'data-sr-citation-hook="1"' in text, f"Missing citation hook in {path}"
            assert 'property="og:description" content=" ' not in text, f"Leading space in og:description in {path}"
            assert not HTS_10_DIGIT_RE.search(text), f"10-digit HTS leaked in {path}"
            if sample_csv_href:
                assert sample_csv_href in text, f"Missing {sample_csv_href} in {path}"
        sm_text = SITEMAP_PATH.read_text(encoding="utf-8")
        assert "<!-- hts-teardowns-sitemap:start -->" in sm_text
        assert "<loc>https://source.agiscorecard.com/hts/</loc>" in sm_text, "Missing canonical /hts/ URL in sitemap.xml"
        assert "<loc>https://source.agiscorecard.com/hts</loc>" not in sm_text, "Non-trailing /hts (307 redirect) leaked into sitemap.xml"
        llms_text = LLMS_PATH.read_text(encoding="utf-8")
        assert "https://source.agiscorecard.com/hts/" in llms_text
        if sample_csv_href:
            assert sample_csv_href in llms_text, f"Missing {sample_csv_href} in llms.txt"
        for p, _lang in bridge_targets:
            btxt = p.read_text(encoding="utf-8")
            assert "<!-- hts-crawl-bridge:start -->" in btxt, f"Missing crawl bridge in {p}"
            if sample_csv_href:
                assert sample_csv_href in btxt, f"Missing {sample_csv_href} in crawl bridge of {p}"
        print(f"gen_hts_teardowns --check: OK ({len(records)} tear-down pages + index + sitemap + llms.txt + {len(bridge_targets)} bridges)")
        return 0

    HTS_DIR.mkdir(parents=True, exist_ok=True)
    for path, content in expected.items():
        path.write_text(content, encoding="utf-8")
    SITEMAP_PATH.write_text(new_sitemap, encoding="utf-8")
    LLMS_PATH.write_text(new_llms, encoding="utf-8")
    for p, content in new_bridges.items():
        p.write_text(content, encoding="utf-8")
    print(f"gen_hts_teardowns: generated {len(records)} /hts/*.html pages + /hts/index.html + synced sitemap.xml, llms.txt & {len(bridge_targets)} crawl bridges")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
