#!/usr/bin/env python3
"""Idempotent topic-matched BOFU tool bridge composer for top external-search AGIScorecard articles.

Fixes two GA4 v2 funnel leaks on deep AI/compute articles (44s-78.9s dwell, 0 clicks):
  1. Injects a topic-matched, zero-cookie GET audit launcher & allowlisted cross-engine
     action strip above the first body <h2> ( strictly AFTER </h1>, never inside <header> ).
  2. Backfills `data-siteready-cta="agi_footer"` on legacy footer links to siteready.agiscorecard.com
     that previously omitted `data-siteready-cta`.
"""
from __future__ import annotations

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]

ARTICLE_CLUSTERS: dict[str, str] = {
    "aschenbrenner-q3-2026-letter": "compute_tariff",
    "situational-awareness-predictions": "compute_tariff",
    "ai-infrastructure": "compute_tariff",
    "how-fast-is-ai-improving": "ai_readiness",
    "dario-amodei-agi-prediction": "ai_readiness",
    "what-is-agi": "ai_readiness",
    "when-will-agi-arrive": "ai_readiness",
    "is-chatgpt-agi": "ai_readiness",
}

MARKER_RE = re.compile(
    r"\n<!-- agi-bofu-bridge:start -->.*?<!-- agi-bofu-bridge:end -->\n",
    re.S,
)


def render_bridge(cluster: str, zh: bool) -> str:
    if cluster == "compute_tariff":
        if zh:
            kicker = "供应链与 AI 基础设施实战工具 · 零注册免登录"
            headline = "算力硬件关税与独立站 AI 抓取就绪度秒级自检"
            sub = "基于本文算力与硬件供应链推演：一键核算美欧 2026 关税着陆成本（TradeTwin），或检测你的官网能否被 ChatGPT / Perplexity 准确引用。"
            placeholder = "https://your-site.example"
            btn_scan = "免费检测 AI 引用就绪度 ↗"
            tt_href = "https://source.agiscorecard.com/zh/tradetwin"
            tt_label = "TradeTwin 关税与硬件 TCO 审计 ↗"
            sr_dpp_label = "欧盟 2027-02-18 电池法 GS1 DPP 检查器 ↗"
            disc = "注：自动化 DOM 检测覆盖约 35% 机器可测 WCAG 2.2 AA DOM 规则，非法律意见；不记录输入域名隐私。"
        else:
            kicker = "Actionable AI & Hardware Ops Tools · Zero Login"
            headline = "Audit AI-Search Readiness & Hardware Tariff Exposure in 10 Seconds"
            sub = "From macro AI capex to your own stack: test whether ChatGPT, Claude & Perplexity can crawl your site (`llms.txt` v2.1 + WCAG 2.2 DOM), or stress-test 2026 hardware tariff landed cost."
            placeholder = "https://your-company.com"
            btn_scan = "Run Free SiteReady Scan ↗"
            tt_href = "https://source.agiscorecard.com/tradetwin"
            tt_label = "TradeTwin Tariff & Landed-Cost Audit ↗"
            sr_dpp_label = "EU 2027-02-18 Battery DPP GS1 Checker ↗"
            disc = "Note: ~35% automated WCAG 2.2 AA DOM checks; technical pre-check only, not legal advice."

        pills = (
            f'<a href="{tt_href}" target="_blank" rel="noopener" data-matrix-bridge="tradetwin" '
            'style="display:inline-flex;align-items:center;min-height:38px;padding:6px 12px;border-radius:8px;'
            'background:rgba(124,106,245,.16);border:1px solid rgba(124,106,245,.42);color:var(--text,#f8fafc);'
            'font-size:13px;font-weight:600;text-decoration:none;">'
            f"{tt_label}</a>"
            '<a href="https://siteready.agiscorecard.com/eu-battery" target="_blank" rel="noopener" '
            'data-siteready-cta="inline" '
            'style="display:inline-flex;align-items:center;min-height:38px;padding:6px 12px;border-radius:8px;'
            'background:transparent;border:1px solid var(--border,rgba(148,163,184,.3));color:var(--text,#f8fafc);'
            'font-size:13px;font-weight:600;text-decoration:none;">'
            f"{sr_dpp_label}</a>"
        )
    else:
        if zh:
            kicker = "AI 搜索时代生存自检 · 零注册免登录"
            headline = "AI 能力加速迭代：ChatGPT 与 Claude 能抓取并推荐你的网站吗？"
            sub = "实测 273 个站点中 0% 通过最新 Nov 2026 `llms.txt` v2.1 规范。输入网址秒级检测 AI 代理可读性与无障碍 DOM 合规度："
            placeholder = "https://your-site.example"
            btn_scan = "免费运行 SiteReady 体检 ↗"
            sr_woo_label = "独立站 AI 导购（UCP/ACP）体检 ↗"
            bpj_href = "https://baipiaoji.com/"
            bpj_label = "白嫖机：实测免费 AI 视频与 API 额度看板 ↗"
            disc = "注：自动化 DOM 检测覆盖约 35% 机器可测 WCAG 2.2 AA DOM 规则，非法律意见。"
        else:
            kicker = "AI-Era Website Survival Check · Zero Login"
            headline = "As AI Accelerates, Can ChatGPT, Perplexity & Claude Cite Your Site?"
            sub = "0 of 273 benchmarked sites pass strict Nov 2026 `llms.txt` v2.1. Run a free stateless audit on your domain (`llms.txt` v2.1 + 6 deterministic WCAG 2.2 AA DOM rules):"
            placeholder = "https://your-domain.com"
            btn_scan = "Audit My URL Free ↗"
            sr_woo_label = "WooCommerce / Non-Shopify AI Shopping Rescue ↗"
            bpj_href = "https://baipiaoji.com/en/video-quota-planner"
            bpj_label = "Verified Free AI Video & API Quota Planner ↗"
            disc = "Note: ~35% automated WCAG 2.2 AA DOM checks; technical pre-check only, not legal advice."

        pills = (
            '<a href="https://siteready.agiscorecard.com/woocommerce-ai-shopping-rescue" target="_blank" '
            'rel="noopener" data-siteready-cta="inline" '
            'style="display:inline-flex;align-items:center;min-height:38px;padding:6px 12px;border-radius:8px;'
            'background:rgba(124,106,245,.16);border:1px solid rgba(124,106,245,.42);color:var(--text,#f8fafc);'
            'font-size:13px;font-weight:600;text-decoration:none;">'
            f"{sr_woo_label}</a>"
            '<a href="https://siteready.agiscorecard.com/benchmarks" target="_blank" '
            'rel="noopener" data-siteready-cta="inline" '
            'style="display:inline-flex;align-items:center;min-height:38px;padding:6px 12px;border-radius:8px;'
            'background:transparent;border:1px solid var(--border,rgba(148,163,184,.3));color:var(--text,#f8fafc);'
            'font-size:13px;font-weight:600;text-decoration:none;">'
            f"{'273 站 AI 搜索实测基准 ↗' if zh else '273-Site AI-Search Dataset ↗'}</a>"
            f'<a href="{bpj_href}" target="_blank" rel="noopener" '
            'style="display:inline-flex;align-items:center;min-height:38px;padding:6px 12px;border-radius:8px;'
            'background:transparent;border:1px solid var(--border,rgba(148,163,184,.3));color:var(--text,#f8fafc);'
            'font-size:13px;font-weight:600;text-decoration:none;">'
            f"{bpj_label}</a>"
        )

    label_text = "输入要检测的公开网址" if zh else "Public website URL to audit"
    return (
        "\n<!-- agi-bofu-bridge:start -->"
        '<aside class="agi-article-bofu-bridge" data-agi-bofu-bridge="1" data-rsi-sr-bofu-bridge="1" '
        f'aria-label="{kicker}" '
        'style="margin:1.35rem 0 1.75rem;padding:1.1rem 1.25rem;border-radius:12px;'
        'background:var(--bg2,rgba(15,23,42,.65));border:1px solid rgba(124,106,245,.38);'
        'line-height:1.5;">'
        '<div style="font-size:11.5px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;'
        f'color:var(--accent,#8b5cf6);margin-bottom:4px;">{kicker}</div>'
        f'<div style="font-size:16px;font-weight:700;color:var(--text,#f8fafc);margin-bottom:6px;">{headline}</div>'
        f'<p style="margin:0 0 11px;font-size:13.5px;color:var(--muted,#94a3b8);">{sub}</p>'
        '<form action="https://siteready.agiscorecard.com/ai-agent-readiness-checker" method="get" '
        'target="_blank" data-siteready-cta="agi_banner" '
        'style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 10px;">'
        f'<label for="agi-bofu-url" style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0);">{label_text}</label>'
        f'<input id="agi-bofu-url" name="url" type="url" required placeholder="{placeholder}" '
        'style="flex:1 1 210px;min-height:42px;padding:8px 12px;border-radius:8px;'
        'border:1px solid var(--border,rgba(148,163,184,.35));background:var(--bg,#0b0f19);'
        'color:var(--text,#f8fafc);font-size:14px;">'
        '<input type="hidden" name="utm_source" value="agiscorecard">'
        '<input type="hidden" name="utm_medium" value="article_bofu">'
        '<button type="submit" '
        'style="min-height:42px;padding:8px 16px;border-radius:8px;border:none;'
        'background:var(--accent,#7c6af5);color:#ffffff;font-weight:700;font-size:13.5px;cursor:pointer;">'
        f"{btn_scan}</button>"
        "</form>"
        f'<nav aria-label="Related verification tools" style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:8px;">{pills}</nav>'
        f'<p style="margin:0;font-size:11.5px;color:var(--muted,#94a3b8);">{disc}</p>'
        "</aside>"
        "<!-- agi-bofu-bridge:end -->\n"
    )


def backfill_footer_cta_attrs(html: str) -> str:
    """Ensure every non-bridge <a href="https://siteready.agiscorecard.com/..."> carries data-siteready-cta."""
    parts = re.split(r"(<!-- agi-bofu-bridge:start -->.*?<!-- agi-bofu-bridge:end -->)", html, flags=re.S)
    out = []
    anchor_re = re.compile(
        r'(<a\b(?![^>]*\bdata-siteready-cta=)[^>]*\bhref="https://siteready\.agiscorecard\.com/[^"]*"[^>]*)(>)',
        re.I,
    )
    for chunk in parts:
        if chunk.startswith("<!-- agi-bofu-bridge:start -->"):
            out.append(chunk)
        else:
            out.append(anchor_re.sub(r'\1 data-siteready-cta="agi_footer"\2', chunk))
    return "".join(out)


LEGACY_COMPANION_RE = re.compile(
    r'[ \t]*<aside class="sr-companion-bridge"[^>]*>.*?</aside>\n?',
    re.S,
)


def transform_page(html: str, cluster: str, zh: bool) -> str:
    cleaned = MARKER_RE.sub("", html)
    cleaned = LEGACY_COMPANION_RE.sub("", cleaned)
    h1_end = cleaned.find("</h1>")
    if h1_end == -1:
        raise ValueError("Missing </h1> anchor")
    m_h2 = re.search(r"<h2\b", cleaned[h1_end:], flags=re.I)
    if not m_h2:
        raise ValueError("Missing body <h2> anchor after </h1>")
    ins_at = h1_end + m_h2.start()
    injected = cleaned[:ins_at] + render_bridge(cluster, zh) + cleaned[ins_at:]
    return backfill_footer_cta_attrs(injected)


def compute_changeset() -> dict[Path, str]:
    updates: dict[Path, str] = {}
    for slug, cluster in ARTICLE_CLUSTERS.items():
        for zh in (False, True):
            rel = f"zh/{slug}.html" if zh else f"{slug}.html"
            path = ROOT / rel
            if not path.is_file():
                continue
            orig = path.read_text(encoding="utf-8")
            updated = transform_page(orig, cluster, zh)
            if updated != orig:
                updates[path] = updated
    return updates


def main() -> int:
    changeset = compute_changeset()
    if "--check" in sys.argv:
        if changeset:
            stale = ", ".join(str(p.relative_to(ROOT)) for p in sorted(changeset))
            sys.exit(f"Article BOFU bridges are stale: {stale}")
        print("AGIScorecard article BOFU bridges: OK")
        return 0

    for path, content in sorted(changeset.items()):
        path.write_text(content, encoding="utf-8")
    print(f"build_article_bofu_bridges: updated {len(changeset)} article pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
