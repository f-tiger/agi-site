#!/usr/bin/env python3
"""Idempotent topic-matched BOFU tool bridge composer for top external-search AGIScorecard articles.

Fixes two GA4 v2 funnel leaks on deep AI/compute articles (44s-78.9s dwell, 0 clicks):
  1. Injects a topic-matched, zero-cookie GET audit launcher & allowlisted cross-engine
     action strip above the first body <h2> ( strictly AFTER </h1>, never inside <header> ).
  2. Canonicalizes legacy footer links from siteready.agiscorecard.com to siteready-eu.com
     and backfills `data-siteready-cta="agi_footer"` when previously omitted.
"""
from __future__ import annotations

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]

ARTICLE_CLUSTERS: dict[str, str] = {
    "aschenbrenner-q3-2026-letter": "compute_tariff",
    "situational-awareness-predictions": "compute_tariff",
    "situational-awareness-summary": "compute_tariff",
    "who-is-leopold-aschenbrenner": "compute_tariff",
    "ai-infrastructure": "compute_tariff",
    "ai-orders-of-magnitude-explained": "compute_tariff",
    "was-aschenbrenner-right": "compute_tariff",
    "how-fast-is-ai-improving": "ai_readiness",
    "how-close-is-agi": "ai_readiness",
    "dario-amodei-agi-prediction": "ai_readiness",
    "what-is-agi": "ai_readiness",
    "when-will-agi-arrive": "ai_readiness",
    "is-chatgpt-agi": "ai_readiness",
    "narrow-vs-general-ai": "ai_readiness",
    "agi-2027-resolution": "ai_readiness",
    "agi-vs-superintelligence": "ai_readiness",
    "ai-2027-scenario-explained": "ai_readiness",
    "ai-progress-2026-so-far": "ai_readiness",
    "agi-prediction-markets": "ai_readiness",
    "agi-odds-vs-evidence": "ai_readiness",
    "will-agi-arrive-2027": "ai_readiness",
    "ai-vs-human-intelligence": "ai_readiness",
    "deepseek-vs-openai-gap": "ai_readiness",
    "progress-index": "ai_readiness",
    "two-year-scorecard": "compute_tariff",
    "amodei-white-collar-bloodbath-prediction": "ai_readiness",
    "agi-test": "ai_readiness",
}

EXTRA_TARGETS: tuple[tuple[str, str, str], ...] = (
    ("ja/who-is-leopold-aschenbrenner.html", "compute_tariff", "ja"),
    ("zh/scorecard.html", "ai_readiness", "zh"),
)

MARKER_RE = re.compile(
    r"\n<!-- agi-bofu-bridge:start -->.*?<!-- agi-bofu-bridge:end -->\n",
    re.S,
)

DISCOVERY_CITATION_END = "<!-- discovery-citation:end -->"


def render_bridge(cluster: str, lang: str = "en") -> str:
    if isinstance(lang, bool):
        lang = "zh" if lang else "en"
    lang = lang if lang in ("en", "zh", "ja") else "en"

    pill_primary_style = (
        "display:inline-flex;align-items:center;min-height:44px;padding:8px 13px;border-radius:8px;"
        "background:rgba(124,106,245,.16);border:1px solid rgba(124,106,245,.45);color:var(--text,#f8fafc);"
        "font-size:13px;font-weight:600;text-decoration:none;box-sizing:border-box;"
    )
    pill_secondary_style = (
        "display:inline-flex;align-items:center;min-height:44px;padding:8px 13px;border-radius:8px;"
        "background:transparent;border:1px solid var(--border,rgba(148,163,184,.35));color:var(--text,#f8fafc);"
        "font-size:13px;font-weight:600;text-decoration:none;box-sizing:border-box;"
    )

    if lang == "zh":
        badge_pill_label = "嵌入实时 AGI 徽章与倒计时组件 →"
        nav_aria = "相关自检工具与可嵌入徽章"
        label_text = "输入要检测的公开网址"
        more_tools_label = "更多合规工具、开源数据集与徽章（7）"
    elif lang == "ja":
        badge_pill_label = "ライブAGIバッジ＆カウントダウンを埋め込む →"
        nav_aria = "関連チェックツールと埋め込みバッジ"
        label_text = "診断したい公開サイトのURLを入力"
        more_tools_label = "その他の診断ツール・データセット・バッジ（7）"
    else:
        badge_pill_label = "Embed Live AGI Badges &amp; Widget →"
        nav_aria = "Related verification tools and embeddable badges"
        label_text = "Public website URL to audit"
        more_tools_label = "More tools, EU datasets &amp; embeddable badges (7)"

    badge_pill = (
        f'<a href="/badge" style="{pill_secondary_style}">{badge_pill_label}</a>'
        f'<a href="/widget.html" style="{pill_secondary_style}">'
        f'{"AGI 2027 倒计时 Widget →" if lang == "zh" else ("AGI 2027 カウントダウン Widget →" if lang == "ja" else "AGI 2027 Countdown Widget →")}</a>'
    )

    if lang == "zh":
        sr_demo_label = "1 键免输网址实测样本：tailwindcss.com ↗"
    elif lang == "ja":
        sr_demo_label = "URL入力不要の1クリック実測サンプル: tailwindcss.com ↗"
    else:
        sr_demo_label = "1-Click Live Teardown Demo: tailwindcss.com ↗"

    demo_pill = (
        '<a href="https://siteready-eu.com/check/tailwindcss.com?utm_source=agiscorecard&amp;utm_medium=article_bofu_demo" '
        f'target="_blank" rel="noopener" data-siteready-cta="inline" style="{pill_secondary_style}">{sr_demo_label}</a>'
    )

    if cluster == "compute_tariff":
        if lang == "zh":
            kicker = "供应链与 AI 基础设施实战工具 · 零注册免登录"
            headline = "算力硬件关税与独立站 AI 抓取就绪度秒级自检"
            sub = "基于本文算力与硬件供应链推演：一键核算美欧 2026 关税着陆成本（TradeTwin），或检测你的官网能否被 ChatGPT / Perplexity 准确引用。"
            placeholder = "https://your-site.example"
            btn_scan = "免费检测 AI 引用就绪度 ↗"
            tt_href = "https://source.agiscorecard.com/zh/tradetwin"
            tt_label = "TradeTwin 关税与硬件 TCO 审计 ↗"
            hts_label = "SourceRadar 美欧 HTS 与 301 关税矩阵 ↗"
            tsi_label = "2026 美中关税冲击与召回榜 ↗"
            csv_label = "免费关税样本 CSV (W52) ↗"
            sr_vs_label = "Profound 自助替代方案 ($9.90+) ↗"
            sr_dpp_label = "欧盟 2027-02-18 电池法 GS1 DPP 检查器 ↗"
            disc = "注：自动化 DOM 检测覆盖约 35% 机器可测 WCAG 2.2 AA DOM 规则，非法律意见；不记录输入域名隐私。"
        elif lang == "ja":
            kicker = "AIインフラ・関税＆AI検索対応チェック · 登録不要"
            headline = "2026年ハードウェア関税と自社サイトのAI検索引用 readiness を10秒診断"
            sub = "AI計算資源・サプライチェーンの議論を実務へ：ChatGPT・Claude・Perplexityが自社サイトを正しく取得できるか（<code>llms.txt</code> v2.1 + WCAG 2.2 DOM）または2026年対米関税着地コストを無料チェック。"
            placeholder = "https://your-company.jp"
            btn_scan = "無料でSiteReady診断を実行 ↗"
            tt_href = "https://source.agiscorecard.com/tradetwin"
            tt_label = "TradeTwin 2026年関税・着地コスト試算 ↗"
            hts_label = "SourceRadar HTS・301条関税マトリクス ↗"
            tsi_label = "2026年関税ショック＆リコール指数 ↗"
            csv_label = "無料関税サンプル CSV (W52) ↗"
            sr_vs_label = "Profound セルフサーブ代替 ($9.90+) ↗"
            sr_dpp_label = "EU 2027年バッテリーパスポート GS1 DPP チェッカー ↗"
            disc = "注：機械検出可能なWCAG 2.2 AA DOM項目（約35%）の技術プリチェックであり、法的助言ではありません。"
        else:
            kicker = "Actionable AI & Hardware Ops Tools · Zero Login"
            headline = "Audit AI-Search Readiness & Hardware Tariff Exposure in 10 Seconds"
            sub = "From macro AI capex to your own stack: test whether ChatGPT, Claude &amp; Perplexity can crawl your site (<code>llms.txt</code> v2.1 + WCAG 2.2 DOM), or stress-test 2026 hardware tariff landed cost."
            placeholder = "https://your-company.com"
            btn_scan = "Run Free SiteReady Scan ↗"
            tt_href = "https://source.agiscorecard.com/tradetwin"
            tt_label = "TradeTwin Tariff & Landed-Cost Audit ↗"
            hts_label = "SourceRadar HTS & §301 Tariff Matrix ↗"
            tsi_label = "2026 Tariff Shock & Recall Index ↗"
            csv_label = "Free Sample Tariff CSV (W52) ↗"
            sr_vs_label = "vs. Profound Self-Serve Rescue ($9.90+) ↗"
            sr_dpp_label = "EU 2027-02-18 Battery DPP GS1 Checker ↗"
            disc = "Note: ~35% automated WCAG 2.2 AA DOM checks; technical pre-check only, not legal advice."

        primary_pills = (
            f'<a href="{tt_href}" target="_blank" rel="noopener" data-matrix-bridge="tradetwin" '
            f'style="{pill_primary_style}">{tt_label}</a>'
            + demo_pill
            + '<a href="https://siteready-eu.com/vs/profound" target="_blank" rel="noopener" '
            f'data-siteready-cta="inline" style="{pill_secondary_style}">{sr_vs_label}</a>'
        )
        secondary_pills = (
            '<a href="https://source.agiscorecard.com/tariff-shock-index" target="_blank" rel="noopener" data-matrix-bridge="sourceradar" '
            f'style="{pill_secondary_style}">{tsi_label}</a>'
            '<a href="https://source.agiscorecard.com/hts" target="_blank" rel="noopener" data-matrix-bridge="sourceradar" '
            f'style="{pill_secondary_style}">{hts_label}</a>'
            '<a href="https://source.agiscorecard.com/packs/sample-2026-W52.csv" target="_blank" rel="noopener" data-matrix-bridge="sourceradar" '
            f'style="{pill_secondary_style}">{csv_label}</a>'
            '<a href="https://siteready-eu.com/eu-battery" target="_blank" rel="noopener" '
            f'data-siteready-cta="inline" style="{pill_secondary_style}">{sr_dpp_label}</a>'
            + badge_pill
        )
    else:
        if lang == "zh":
            kicker = "AI 搜索时代生存自检 · 零注册免登录"
            headline = "AI 能力加速迭代：ChatGPT 与 Claude 能抓取并推荐你的网站吗？"
            sub = "实测 273 个站点中 0% 通过最新 Nov 2026 <code>llms.txt</code> v2.1 规范。输入网址秒级检测 AI 代理可读性与无障碍 DOM 合规度："
            placeholder = "https://your-site.example"
            btn_scan = "免费运行 SiteReady 体检 ↗"
            sr_woo_label = "独立站 AI 导购（UCP/ACP）体检 ↗"
            sr_vs_label = "Profound 自助替代方案 ($9.90+) ↗"
            hts_label = "SourceRadar HTS 与关税矩阵 ↗"
            tsi_label = "2026 美中关税冲击与召回榜 ↗"
            bpj_href = "https://baipiaoji.com/"
            bpj_label = "白嫖计：实测免费 AI 视频与 API 额度看板 ↗"
            ds_label = "273 站 AI 搜索实测基准 ↗"
            disc = "注：自动化 DOM 检测覆盖约 35% 机器可测 WCAG 2.2 AA DOM 规则，非法律意见。"
        elif lang == "ja":
            kicker = "AI検索時代のサイト診断 · 登録不要"
            headline = "AIが加速する今、ChatGPTやClaudeはあなたのサイトを引用できますか？"
            sub = "実測273サイト中、Nov 2026 <code>llms.txt</code> v2.1準拠は0%。URLを入力してAIエージェント可読性とWCAG 2.2 AA DOM適合性を無料診断："
            placeholder = "https://your-domain.jp"
            btn_scan = "無料でURLを診断 ↗"
            sr_woo_label = "WooCommerce / 自社EC AIショッピング対策 ↗"
            sr_vs_label = "Profound セルフサーブ代替 ($9.90+) ↗"
            hts_label = "SourceRadar HTS・関税マトリクス ↗"
            tsi_label = "2026年関税ショック＆リコール指数 ↗"
            bpj_href = "https://baipiaoji.com/en/video-quota-planner"
            bpj_label = "検証済み無料AI動画＆APIクォータ比較 ↗"
            ds_label = "273サイトAI検索実測データセット ↗"
            disc = "注：機械検出可能なWCAG 2.2 AA DOM項目（約35%）の技術プリチェックであり、法的助言ではありません。"
        else:
            kicker = "AI-Era Website Survival Check · Zero Login"
            headline = "As AI Accelerates, Can ChatGPT, Perplexity & Claude Cite Your Site?"
            sub = "0 of 273 benchmarked sites pass strict Nov 2026 <code>llms.txt</code> v2.1. Run a free stateless audit on your domain (<code>llms.txt</code> v2.1 + 6 deterministic WCAG 2.2 AA DOM rules):"
            placeholder = "https://your-domain.com"
            btn_scan = "Audit My URL Free ↗"
            sr_woo_label = "WooCommerce / Non-Shopify AI Shopping Rescue ↗"
            sr_vs_label = "vs. Profound Self-Serve Rescue ($9.90+) ↗"
            hts_label = "SourceRadar HTS & Tariff Matrix ↗"
            tsi_label = "2026 Tariff Shock & Recall Index ↗"
            bpj_href = "https://baipiaoji.com/en/video-quota-planner"
            bpj_label = "Verified Free AI Video & API Quota Planner ↗"
            ds_label = "273-Site AI-Search Dataset ↗"
            disc = "Note: ~35% automated WCAG 2.2 AA DOM checks; technical pre-check only, not legal advice."

        primary_pills = (
            '<a href="https://siteready-eu.com/vs/profound" target="_blank" '
            f'rel="noopener" data-siteready-cta="inline" style="{pill_primary_style}">{sr_vs_label}</a>'
            + demo_pill
            + '<a href="https://siteready-eu.com/woocommerce-ai-shopping-rescue" target="_blank" '
            f'rel="noopener" data-siteready-cta="inline" style="{pill_secondary_style}">{sr_woo_label}</a>'
        )
        secondary_pills = (
            '<a href="https://siteready-eu.com/benchmarks" target="_blank" '
            f'rel="noopener" data-siteready-cta="inline" style="{pill_secondary_style}">{ds_label}</a>'
            '<a href="https://source.agiscorecard.com/tariff-shock-index" target="_blank" rel="noopener" data-matrix-bridge="sourceradar" '
            f'style="{pill_secondary_style}">{tsi_label}</a>'
            '<a href="https://source.agiscorecard.com/hts" target="_blank" rel="noopener" data-matrix-bridge="sourceradar" '
            f'style="{pill_secondary_style}">{hts_label}</a>'
            f'<a href="{bpj_href}" target="_blank" rel="noopener" data-matrix-bridge="baipiaoji" '
            f'style="{pill_secondary_style}">{bpj_label}</a>'
            + badge_pill
        )

    return (
        "\n<!-- agi-bofu-bridge:start -->"
        '<aside class="agi-article-bofu-bridge" data-agi-bofu-bridge="1" data-rsi-sr-bofu-bridge="1" '
        f'aria-label="{kicker}" '
        'style="margin:1.35rem auto 1.75rem;max-width:960px;padding:1.1rem 1.25rem;border-radius:12px;'
        'background:var(--bg2,rgba(15,23,42,.65));border:1px solid var(--border,rgba(124,106,245,.38));'
        'color:var(--text,#f8fafc);line-height:1.5;box-sizing:border-box;">'
        '<div style="font-size:11.5px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;'
        f'color:var(--accent,#8b5cf6);margin-bottom:4px;">{kicker}</div>'
        f'<div style="font-size:16px;font-weight:700;color:var(--text,#f8fafc);margin-bottom:6px;">{headline}</div>'
        f'<p style="margin:0 0 11px;font-size:13.5px;color:var(--muted,#94a3b8);">{sub}</p>'
        '<form action="https://siteready-eu.com/ai-agent-readiness-checker" method="get" '
        'target="_blank" rel="noopener" data-siteready-cta="agi_banner" '
        'onsubmit="var i=this.querySelector(\'[name=url]\');if(i&amp;&amp;i.value.trim()&amp;&amp;!/^https?:\\/\\//i.test(i.value.trim()))i.value=\'https://\'+i.value.trim();" '
        'style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 10px;">'
        f'<label for="agi-bofu-url" style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0);">{label_text}</label>'
        f'<input id="agi-bofu-url" name="url" type="text" inputmode="url" autocapitalize="none" autocorrect="off" spellcheck="false" autocomplete="url" required placeholder="{placeholder}" '
        'style="flex:1 1 210px;min-height:44px;padding:8px 12px;border-radius:8px;'
        'border:1px solid var(--border,rgba(148,163,184,.35));background:var(--bg,#0b0f19);'
        'color:var(--text,#f8fafc);font-size:16px;box-sizing:border-box;">'
        '<input type="hidden" name="utm_source" value="agiscorecard">'
        '<input type="hidden" name="utm_medium" value="article_bofu">'
        '<button type="submit" '
        'style="min-height:44px;padding:8px 16px;border-radius:8px;border:none;'
        'background:var(--accent,#7c6af5);color:#ffffff;font-weight:700;font-size:13.5px;cursor:pointer;">'
        f"{btn_scan}</button>"
        "</form>"
        '<div class="agi-bofu-primary-ctas" style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:6px;">'
        f'{primary_pills}</div>'
        '<details style="margin:0 0 10px;">'
        f'<summary style="min-height:44px;line-height:44px;padding:0 4px;font-size:12.5px;font-weight:600;color:var(--muted,#94a3b8);cursor:pointer;">{more_tools_label}</summary>'
        f'<nav aria-label="{nav_aria}" style="display:flex;flex-wrap:wrap;gap:8px;padding-top:6px;">'
        f'<a href="{"/cn" if lang == "zh" else ("/ja/" if lang == "ja" else "/")}" style="{pill_secondary_style}">'
        f'{"实证级 AI Agent 用例库 (40+ 可复制 Prompt) →" if lang == "zh" else ("検証済 AI エージェント事例集 (40件) →" if lang == "ja" else "Verified AI Agent Use Cases (40+ Prompts) →")}</a>'
        f'{secondary_pills}</nav>'
        '</details>'
        '<form data-article-weekly5="1" '
        'onsubmit="event.preventDefault();var f=this,i=f.querySelector(\'input[type=email]\'),s=f.nextElementSibling,em=(i&&i.value||\'\').trim();if(!em)return;fetch(\'/api/sub\',{method:\'POST\',headers:{\'content-type\':\'application/json\'},body:JSON.stringify({e:em,l:\'article_bridge\',t:\'weekly5_usecases\',p:location.pathname,g:document.documentElement.lang||\'en\'})}).then(function(r){return r.json();}).then(function(j){if(s)s.textContent=j&&j.ok?\'Subscribed — check your inbox for 5 starter agent prompts & confirmation link.\':\'Please enter a valid email.\';if(j&&j.ok&&i)i.value=\'\';}).catch(function(){if(s)s.textContent=\'Network error — retry shortly.\';});" '
        'style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 6px;padding-top:10px;border-top:1px dashed var(--border,rgba(148,163,184,.28));">'
        f'<span style="font-size:12.5px;font-weight:700;color:var(--accent2,#4fc3a1);flex:1 1 100%;">'
        f'{"每周一免费获取 5 条「实证级 AI Agent 用例 + 避坑指南」（双确认 · 1 键退订）" if lang == "zh" else ("毎週月曜に検証済AIエージェント事例5選を無料配信（1クリック停止）" if lang == "ja" else "Get the Weekly 5 Verified AI Agent Use Cases &amp; Prompts every Monday (double opt-in, 1-click unsub):")}</span>'
        f'<input type="email" required autocomplete="email" placeholder="{"输入你的邮箱" if lang == "zh" else "you@company.com"}" aria-label="Email for Weekly 5 digest" '
        'style="flex:1 1 200px;min-height:44px;padding:8px 12px;border-radius:8px;border:1px solid var(--border,rgba(148,163,184,.35));background:var(--bg,#0b0f19);color:var(--text,#f8fafc);font-size:16px;box-sizing:border-box;">'
        '<button type="submit" style="min-height:44px;padding:8px 16px;border-radius:8px;border:none;background:var(--accent2,#4fc3a1);color:#091310;font-weight:700;font-size:13.5px;cursor:pointer;">'
        f'{"订阅 Weekly 5 →" if lang == "zh" else ("無料購読 →" if lang == "ja" else "Send me the 5 →")}</button>'
        '</form>'
        '<p role="status" aria-live="polite" style="margin:0 0 8px;font-size:12px;font-weight:600;color:var(--accent2,#4fc3a1);"></p>'
        f'<p style="margin:0;font-size:11.5px;color:var(--muted,#94a3b8);">{disc} · '
        '<a href="https://x.com/Edison4Tp" target="_blank" rel="noopener noreferrer" '
        'data-matrix-bridge="x_edison4tp" style="color:var(--accent,#8b5cf6);text-decoration:underline;font-weight:600;">'
        f'{"关注 @Edison4Tp (X) 追踪每周评测更新 ↗" if lang == "zh" else "Follow @Edison4Tp on X for weekly benchmark drops ↗"}</a></p>'
        "</aside>"
        "<!-- agi-bofu-bridge:end -->\n"
    )


def backfill_footer_cta_attrs(html: str) -> str:
    """Canonicalize legacy SiteReady links to siteready-eu.com and ensure data-siteready-cta."""
    parts = re.split(r"(<!-- agi-bofu-bridge:start -->.*?<!-- agi-bofu-bridge:end -->)", html, flags=re.S)
    out = []
    anchor_re = re.compile(
        r'(<a\b(?![^>]*\bdata-siteready-cta=)[^>]*\bhref="https://siteready(?:-eu\.com|\.agiscorecard\.com)/[^"]*"[^>]*)(>)',
        re.I,
    )
    legacy_url_re = re.compile(r'(href|action)="https://siteready\.agiscorecard\.com/', re.I)
    for chunk in parts:
        if chunk.startswith("<!-- agi-bofu-bridge:start -->"):
            out.append(chunk)
        else:
            canonicalized = legacy_url_re.sub(r'\1="https://siteready-eu.com/', chunk)
            out.append(anchor_re.sub(r'\1 data-siteready-cta="agi_footer"\2', canonicalized))
    return "".join(out)


LEGACY_COMPANION_RE = re.compile(
    r'[ \t]*<aside class="sr-companion-bridge"[^>]*>.*?</aside>\n?',
    re.S,
)


EVIDENCE_ASSET_END = "<!-- evidence-asset:end -->"


def transform_page(html: str, cluster: str, lang: str = "en") -> str:
    if isinstance(lang, bool):
        lang = "zh" if lang else "en"
    cleaned = MARKER_RE.sub("", html)
    cleaned = LEGACY_COMPANION_RE.sub("", cleaned)

    # Critical cn.html / focus-home anchor: inject strictly AFTER <!-- discovery-citation:end -->
    # (outside home-focus, discovery-citation, and home-grade managed regions).
    disc_idx = cleaned.find(DISCOVERY_CITATION_END)
    if disc_idx != -1:
        ins_at = disc_idx + len(DISCOVERY_CITATION_END)
        injected = cleaned[:ins_at] + render_bridge(cluster, lang) + cleaned[ins_at:]
        return backfill_footer_cta_attrs(injected)

    # Never inject inside <!-- evidence-asset:start -->...<!-- evidence-asset:end -->
    # (which contains <h2 id="evidence-heading"> on progress-index & will-agi-arrive-2027).
    ev_idx = cleaned.find(EVIDENCE_ASSET_END)
    if ev_idx != -1:
        ins_at = ev_idx + len(EVIDENCE_ASSET_END)
        injected = cleaned[:ins_at] + render_bridge(cluster, lang) + cleaned[ins_at:]
        return backfill_footer_cta_attrs(injected)

    h1_end = cleaned.find("</h1>")
    if h1_end == -1:
        raise ValueError("Missing </h1> anchor")
    m_h2 = re.search(r"<h2\b", cleaned[h1_end:], flags=re.I)
    if not m_h2:
        raise ValueError("Missing body <h2> anchor after </h1>")
    ins_at = h1_end + m_h2.start()
    injected = cleaned[:ins_at] + render_bridge(cluster, lang) + cleaned[ins_at:]
    return backfill_footer_cta_attrs(injected)


def compute_changeset() -> dict[Path, str]:
    updates: dict[Path, str] = {}
    targets: list[tuple[str, str, str]] = []
    for slug, cluster in ARTICLE_CLUSTERS.items():
        targets.append((f"{slug}.html", cluster, "en"))
        targets.append((f"zh/{slug}.html", cluster, "zh"))
    targets.extend(EXTRA_TARGETS)

    for rel, cluster, lang in targets:
        path = ROOT / rel
        if not path.is_file():
            continue
        orig = path.read_text(encoding="utf-8")
        updated = transform_page(orig, cluster, lang)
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
