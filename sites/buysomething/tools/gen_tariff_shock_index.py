#!/usr/bin/env python3
"""Generate SourceRadar's public 2026 US-China Tariff Shock & Recall Index leaderboard.

Derived 100% deterministically from real on-disk datasets under sites/buysomething/site/:
- s301-ladder.json (77 Chapter 99 Section 301 headings)
- recalls.json (365-day CPSC keyword-matched category recall counts)
- import-rule-changes.json (120-day Federal Register general US import rules)
- duty-stack.json (active post-IEEPA duty stack + fees)
- packs/index.json (latest weekly sample CSV pointer)

CLI:
  python3 tools/gen_tariff_shock_index.py             # render site/tariff-shock-index.html
  python3 tools/gen_tariff_shock_index.py --check     # fail if committed HTML drifted
  python3 tools/gen_tariff_shock_index.py --selftest  # validate rendered structure & invariants
"""
from __future__ import annotations

import html
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
OUT_HTML = SITE / "tariff-shock-index.html"
ORIGIN = "https://source.agiscorecard.com"


def _load_json(name: str) -> dict:
    return json.loads((SITE / name).read_text(encoding="utf-8"))


def _esc(val: object) -> str:
    return html.escape(str(val if val is not None else ""), quote=True)


def render_html() -> str:
    ladder = _load_json("s301-ladder.json")
    recalls = _load_json("recalls.json")
    changes = _load_json("import-rule-changes.json")
    duty = _load_json("duty-stack.json")
    packs_idx = _load_json("packs/index.json")

    latest_week = str(packs_idx.get("latest") or "2026-W52")
    dates = [
        str(ladder.get("generated") or ""),
        str(recalls.get("generated") or ""),
        str(changes.get("generated") or ""),
        str(duty.get("updated") or ""),
    ]
    date_modified = max(d for d in dates if len(d) == 10) if any(len(d) == 10 for d in dates) else "2026-12-22"

    entries = ladder.get("ladder") or []
    tier_counts: Counter[str] = Counter()
    for row in entries:
        pct = row.get("additional_rate_pct")
        if pct is None or pct == 0:
            tier_counts["0% (Exclusion / Note)"] += 1
        else:
            label = f"{pct:g}%"
            tier_counts[label] += 1

    ordered_tiers = sorted(
        tier_counts.items(),
        key=lambda kv: (-float(kv[0].split("%")[0]) if kv[0][0].isdigit() else 999.0, kv[0]),
    )
    high_rate_headings = sorted(
        [r for r in entries if (r.get("additional_rate_pct") or 0) > 0],
        key=lambda r: (-(r.get("additional_rate_pct") or 0), str(r.get("heading") or "")),
    )[:20]

    picks_map = recalls.get("picks") or {}
    ranked_recalls = sorted(
        [
            {
                "slug": slug,
                "count": int(info.get("n") or 0),
                "latest": str(info.get("latest") or "—"),
                "keywords": ", ".join(info.get("keywords") or []),
            }
            for slug, info in picks_map.items()
        ],
        key=lambda x: (-x["count"], x["slug"]),
    )
    recalls_nonzero = sum(1 for r in ranked_recalls if r["count"] > 0)
    total_recall_hits = sum(r["count"] for r in ranked_recalls)

    fr_changes = (changes.get("changes") or [])[:12]
    mpf = duty.get("fees", {}).get("mpf", {})
    mpf_rate = mpf.get("rate_pct", 0.3464)

    faq_items = [
        (
            "How is the 2026 US-China Tariff Shock & Recall Index calculated?",
            f"Every figure on this page is compiled directly from official public datasets: {len(entries)} Chapter 99 Section 301 headings from USITC HTS ({ladder.get('hts_release') or '2026'}), {changes.get('count', len(fr_changes))} Federal Register general import-rule filings over the past {changes.get('window_days', 120)} days, and {recalls.get('window_days', 365)}-day CPSC recall keyword counts across {len(ranked_recalls)} curated consumer-goods categories.",
        ),
        (
            "Does the $800 de minimis exemption apply to China-origin parcels in 2026?",
            "No. CBP suspended the Section 321 de minimis exemption indefinitely across modes on 2026-06-24, and the U.S. Supreme Court struck down the 2025 IEEPA tariff orders on 2026-02-20. Active US import entries stack HTS Column 1 base rates, applicable Section 301 Chapter 99 additions, Section 232 where applicable, and Merchandise Processing Fee (MPF) / Harbor Maintenance Fee (HMF).",
        ),
        (
            "Can AI agents or n8n workflows monitor this dataset automatically?",
            "Yes. Every underlying dataset is served keyless as static JSON (/s301-ladder.json, /recalls.json, /import-rule-changes.json, /duty-stack.json), over our 12-tool Streamable HTTP MCP server (/api/mcp), in our CC-BY-4.0 GitHub Frictionless Data Package, and via a ready-to-import n8n Slack/webhook alert template.",
        ),
    ]

    dataset_ld = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "2026 US-China Tariff Shock & CPSC Recall Index",
        "description": (
            f"Live public leaderboard ranking {len(entries)} USITC Chapter 99 Section 301 tariff headings, "
            f"{changes.get('count', len(fr_changes))} Federal Register general US import-rule filings, and "
            f"{recalls.get('window_days', 365)}-day CPSC product-category recall signals."
        ),
        "url": f"{ORIGIN}/tariff-shock-index",
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "datePublished": "2026-12-22",
        "dateModified": date_modified,
        "creator": {"@type": "Organization", "name": "SourceRadar (AGI Scorecard)", "url": f"{ORIGIN}/"},
        "distribution": [
            {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{ORIGIN}/s301-ladder.json"},
            {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{ORIGIN}/recalls.json"},
            {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{ORIGIN}/import-rule-changes.json"},
            {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": f"{ORIGIN}/packs/sample-{latest_week}.csv"},
        ],
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in faq_items
        ],
    }

    tier_rows = "\n".join(
        f"<tr><td><strong>{_esc(tier)}</strong></td><td>{cnt}</td></tr>"
        for tier, cnt in ordered_tiers
    )
    heading_rows = "\n".join(
        f"<tr><td><code>{_esc(r.get('heading'))}</code></td>"
        f"<td><strong>{_esc(format(r.get('additional_rate_pct'), 'g') + '%')}</strong></td>"
        f"<td>{_esc(', '.join(r.get('us_notes') or []))}</td>"
        f"<td>{_esc(str(r.get('description') or '')[:160])}</td></tr>"
        for r in high_rate_headings
    )
    recall_rows = "\n".join(
        f"<tr><td>{idx}</td><td><code>{_esc(r['slug'])}</code></td>"
        f"<td><strong>{r['count']}</strong></td>"
        f"<td>{_esc(r['latest'])}</td>"
        f"<td><small>{_esc(r['keywords'])}</small></td></tr>"
        for idx, r in enumerate(ranked_recalls[:20], 1)
    )
    change_rows = "\n".join(
        f"<tr><td>{_esc(c.get('date'))}</td>"
        f"<td>{_esc(c.get('type'))}</td>"
        f"<td><a href=\"{_esc(c.get('url'))}\" rel=\"noopener\">{_esc(c.get('title'))}</a>"
        f"<br><small>FR Doc. {_esc(c.get('document_number'))} &middot; {_esc(', '.join(c.get('agencies') or []))}</small></td>"
        f"<td><small>{_esc(', '.join(c.get('matched') or []))}</small></td></tr>"
        for c in fr_changes
    )
    faq_html = "\n".join(
        f"      <h3>{_esc(q)}</h3>\n      <p>{_esc(a)}</p>"
        for q, a in faq_items
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>&#128225;</text></svg>">
  <link rel="stylesheet" href="styles.css">
  <title>2026 US-China Tariff Shock &amp; Recall Index ({date_modified}) — SourceRadar</title>
  <meta name="description" content="Live ranked leaderboard of {len(entries)} USITC Chapter 99 Section 301 tariff headings (7.5%-100%), {changes.get('count', len(fr_changes))} Federal Register import rule actions, and 365-day CPSC product recall counts with CC-BY-4.0 CSV &amp; n8n template.">
  <link rel="canonical" href="{ORIGIN}/tariff-shock-index">
  <link rel="alternate" type="application/rss+xml" title="SourceRadar — 2026 US Tariff &amp; Sourcing Feed" href="/feed.xml">
  <meta property="og:title" content="2026 US-China Tariff Shock &amp; Recall Index — SourceRadar">
  <meta property="og:description" content="Ranked Chapter 99 Section 301 tariff ladder, Federal Register import rule changes, and 365-day CPSC recall risk across {len(ranked_recalls)} sourcing categories.">
  <meta property="og:url" content="{ORIGIN}/tariff-shock-index">
  <meta property="og:type" content="website">
  <script type="application/ld+json">{json.dumps(dataset_ld, ensure_ascii=False)}</script>
  <script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>
  <style>
    main a, section a, footer a {{ color: #7cc0ff; }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 0.85rem; margin: 1.25rem 0; }}
    .kpi-card {{ border: 1px solid var(--line); background: var(--card); border-radius: 12px; padding: 0.9rem 1rem; }}
    .kpi-num {{ font-size: 1.5rem; font-weight: 700; color: #f5b942; display: block; }}
    .cta-row {{ display: flex; flex-wrap: wrap; gap: 0.75rem; margin: 1.1rem 0 0; }}
    .cta-primary {{ display: inline-flex; align-items: center; min-height: 44px; background: #f5b942; color: #0b0f17 !important; padding: 0.65rem 1.15rem; border-radius: 10px; font-weight: 700; text-decoration: none; }}
    .cta-secondary {{ display: inline-flex; align-items: center; min-height: 44px; border: 1px solid rgba(255,255,255,.26); background: var(--card); color: #f3f4f6 !important; padding: 0.65rem 1.15rem; border-radius: 10px; font-weight: 600; text-decoration: none; cursor: pointer; font-family: inherit; font-size: inherit; }}
    .tbl-wrap {{ overflow-x: auto; }}
  </style>
</head>
<body>
  <header class="site-header">
    <div class="container header-inner">
      <a class="brand" href="/">
        <span class="brand-mark">&#128225;</span>
        <span class="brand-text">Source<em>Radar</em></span>
      </a>
      <nav class="main-nav">
        <a href="/#picks">Radar Picks</a>
        <a href="/hts">HTS &amp; &sect;301</a>
        <a href="/tariff-shock-index">Tariff Index</a>
        <a href="/landed-cost">Landed Cost</a>
        <a href="/packs">$29 Packs</a>
        <a href="/tradetwin">$39 TradeTwin</a>
        <a href="/mcp">For Agents</a>
      </nav>
    </div>
  </header>

  <main>
    <section class="hero container">
      <p class="hero-kicker">Updated {_esc(date_modified)} &middot; USITC HTS ({_esc(ladder.get('hts_release') or '2026')}) &middot; Federal Register &middot; CPSC API &middot; CC BY 4.0</p>
      <h1>2026 US-China <span class="accent">Tariff Shock &amp; Recall Index</span></h1>
      <p class="hero-sub">
        Public ranked benchmark built strictly from official U.S. trade records: {len(entries)} Chapter 99 Section 301
        tariff headings (post-IEEPA stack with MPF {_esc(mpf_rate)}% and $800 de minimis suspended since 2026-06-24),
        {changes.get('count', len(fr_changes))} Federal Register rule filings, and {recalls.get('window_days', 365)}-day CPSC recall
        counts across {len(ranked_recalls)} sourcing categories.
      </p>
      <div class="kpi-grid">
        <div class="kpi-card"><span class="kpi-num">{len(entries)}</span><span>Chapter 99 &sect;301 Headings</span></div>
        <div class="kpi-card"><span class="kpi-num">{changes.get('count', len(fr_changes))}</span><span>Federal Register Filings (120d)</span></div>
        <div class="kpi-card"><span class="kpi-num">{recalls_nonzero}/{len(ranked_recalls)}</span><span>Categories w/ CPSC Recalls (365d)</span></div>
        <div class="kpi-card"><span class="kpi-num">{total_recall_hits}</span><span>Total Matched Recall Hits</span></div>
      </div>
      <div class="cta-row">
        <a class="cta-primary" href="/packs">Get Full 31-SKU Dossier Pack ($29 Card / Apple Pay)</a>
        <a class="cta-secondary" href="/tradetwin">TradeTwin 50-SKU Exporter Pass ($39 Creem / 39 USDT)</a>
        <button type="button" id="copy-reddit-tariff-md" class="cta-secondary">Copy Reddit [OC] Tariff Table (Markdown)</button>
        <a class="cta-secondary" href="/packs/sample-{_esc(latest_week)}.csv">Download Free 10-SKU CSV ({_esc(latest_week)})</a>
        <a class="cta-secondary" href="https://github.com/f-tiger/agi-site/tree/main/datasets/us-china-hts-section-301" rel="noopener">Open CC-BY-4.0 GitHub Dataset + n8n Template</a>
      </div>
      <p id="copy-reddit-tariff-status" role="status" aria-live="polite" style="margin-top:0.55rem;font-size:0.9rem;color:#f5b942;min-height:1.2em;"></p>
    </section>

    <section class="container" style="padding:0 0 1.5rem">
      <h2>1. Section 301 Chapter 99 Rate Tier Distribution ({len(entries)} Headings)</h2>
      <p class="calc-note">Source: <code>/s301-ladder.json</code> (generated {_esc(ladder.get('generated'))}). Every Chapter 99 heading stacks on top of the product's Column 1 General MFN HTS base rate; confirm exact classification with a licensed customs broker or CBP CROSS.</p>
      <div class="tbl-wrap"><table class="s301" id="s301-tier-table">
        <thead><tr><th>Additional Section 301 Rate Tier</th><th>Chapter 99 Heading Count</th></tr></thead>
        <tbody>
{tier_rows}
        </tbody>
      </table></div>

      <h3 style="margin-top:1.5rem">Highest-Impact Section 301 Chapter 99 Headings (Top 20 Ranked by Additional Rate)</h3>
      <div class="tbl-wrap"><table class="s301">
        <thead><tr><th>Chapter 99 Heading</th><th>Additional Rate</th><th>U.S. Notes</th><th>Official HTS Description</th></tr></thead>
        <tbody>
{heading_rows}
        </tbody>
      </table></div>
    </section>

    <section class="container" style="padding:0 0 1.5rem">
      <h2>2. 365-Day CPSC Category Recall Risk Ranking ({len(ranked_recalls)} Categories)</h2>
      <p class="calc-note">Source: <code>/recalls.json</code> (window since {_esc(recalls.get('since'))}, generated {_esc(recalls.get('generated'))}). Honesty note: counts reflect CPSC keyword-matched recalls in each product category — a risk screening signal, not a product-specific defect audit.</p>
      <div class="tbl-wrap"><table class="s301" id="cpsc-recall-table">
        <thead><tr><th>Rank</th><th>Category Slug</th><th>365d Recall Matches</th><th>Latest Recall</th><th>Query Keywords</th></tr></thead>
        <tbody>
{recall_rows}
        </tbody>
      </table></div>
    </section>

    <section class="container" style="padding:0 0 1.5rem">
      <h2>3. Newest Federal Register Import-Rule Filings (120-Day Radar)</h2>
      <p class="calc-note">Source: <code>/import-rule-changes.json</code> (generated {_esc(changes.get('generated'))}). General U.S. tariff, CBP, and USTR actions only; case-specific antidumping and FTZ paperwork excluded by design. <a href="/import-rule-changes">View all {changes.get('count', len(fr_changes))} filings &rarr;</a></p>
      <div class="tbl-wrap"><table class="s301">
        <thead><tr><th>Date</th><th>Type</th><th>Official Document</th><th>Matched Terms</th></tr></thead>
        <tbody>
{change_rows}
        </tbody>
      </table></div>
    </section>

    <section class="container" style="padding:0 0 1.5rem">
      <h2>4. Automate Alerts &amp; Agent Access (Zero Auth)</h2>
      <ul>
        <li><strong>n8n Automated Alert Template</strong>: <a href="https://github.com/f-tiger/agi-site/blob/main/datasets/us-china-hts-section-301/n8n-tariff-recall-alert.json" rel="noopener">n8n-tariff-recall-alert.json</a> — polls <code>/import-rule-changes.json</code> and <code>/recalls.json</code> and posts Slack/webhook alerts when new filings or recall spikes appear.</li>
        <li><strong>Keyless 12-Tool MCP Server</strong>: <code>POST /api/mcp</code> (<a href="/mcp">MCP docs</a> &middot; <a href="/for-agents.md">for-agents.md</a> &middot; <a href="/SKILL.md">SKILL.md</a> &middot; <a href="/.well-known/agent-card.json">A2A Agent Card</a>).</li>
        <li><strong>Syndication</strong>: <a href="/feed.xml">RSS 2.0 Feed (/feed.xml)</a> &middot; <a href="/llms-full.txt">llms-full.txt</a> &middot; <a href="/landed-cost">Interactive Landed-Cost Calculator</a>.</li>
      </ul>
    </section>

    <section class="container" style="padding:0 0 2rem">
      <h2>FAQ</h2>
{faq_html}
    </section>
  </main>

  <footer class="site-footer">
    <div class="container">
      <p>SourceRadar &middot; part of the <a href="https://agiscorecard.com/">AGI Scorecard</a> network &middot; regenerated from official records on {_esc(date_modified)}.</p>
      <p class="muted">Informational sourcing and tariff dataset only; not legal, financial, or customs-brokerage advice.</p>
    </div>
  </footer>
  <script>
  (function () {{
    var btn = document.getElementById('copy-reddit-tariff-md');
    var st = document.getElementById('copy-reddit-tariff-status');
    if (!btn) return;
    btn.addEventListener('click', function () {{
      var tierRows = Array.prototype.slice.call(document.querySelectorAll('#s301-tier-table tbody tr'));
      var lines = [
        '**2026 US-China Section 301 Chapter 99 Tariff Stack (USITC HTS · MPF {_esc(mpf_rate)}% · $800 De Minimis Suspended 2026-06-24)**',
        '',
        '| Additional Section 301 Tier | Chapter 99 Heading Count |',
        '| :--- | ---: |'
      ];
      tierRows.forEach(function (tr) {{
        var tds = tr.querySelectorAll('td');
        if (tds.length >= 2) {{
          lines.push('| **' + tds[0].textContent.trim() + '** | ' + tds[1].textContent.trim() + ' |');
        }}
      }});
      lines.push('');
      lines.push('_Formula: Worst Landed = high_FOB × (1 + MFN + Section 301 + Section 232) + MPF/HMF + unit freight (SourceRadar CC BY 4.0 Public Dataset, {_esc(date_modified)})_');
      var md = lines.join('\\n');
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(md).then(function () {{
          if (st) st.textContent = 'Copied Reddit [OC] Section 301 Markdown table to clipboard!';
        }}).catch(function () {{
          if (st) st.textContent = 'Clipboard permission blocked — copy from /s301-ladder.json.';
        }});
      }}
    }});
  }})();
  </script>
</body>
</html>
"""


def selftest() -> None:
    rendered = render_html()
    assert f'<link rel="canonical" href="{ORIGIN}/tariff-shock-index">' in rendered
    assert '<link rel="alternate" type="application/rss+xml"' in rendered
    assert '"@type": "Dataset"' in rendered and '"@type": "FAQPage"' in rendered
    for bad in ("54%", "$100 flat", "$80–$200", "$80-200"):
        assert bad not in rendered, f"superseded figure leaked: {bad}"
    assert "n8n-tariff-recall-alert.json" in rendered
    assert "$29" in rendered and "$39" in rendered
    assert 'id="copy-reddit-tariff-md"' in rendered
    print("gen_tariff_shock_index selftest: OK")


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        selftest()
        if "--check" not in argv:
            return 0
    rendered = render_html()
    if "--check" in argv:
        if not OUT_HTML.exists():
            print(f"::error::missing {OUT_HTML}")
            return 1
        cur = OUT_HTML.read_text(encoding="utf-8")
        if cur != rendered:
            print(f"::error::{OUT_HTML} drifted; re-run python3 tools/gen_tariff_shock_index.py")
            return 1
        print("gen_tariff_shock_index --check: OK")
        return 0
    OUT_HTML.write_text(rendered, encoding="utf-8")
    print(f"wrote {OUT_HTML} ({len(rendered)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
