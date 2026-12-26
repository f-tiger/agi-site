#!/usr/bin/env python3
"""Deterministic generator for agiscorecard.com Verified AI Agent Use-Case Directory.

Replaces the cluttered 110 KB root homepage with a clean, single-focus trilingual
(EN / ZH / JA) Verified AI Agent Use-Case & Failure-Mode Scorecard while keeping the
full AGI-2027 Scorecard archived intact at /scorecard and /zh/scorecard.

Outputs:
  - /index.html, /cn.html, /ja/index.html (root homepages)
  - /index.md, /cn.md, /use-cases.md (agent Markdown mirrors)
  - /use-cases/index.html, /zh/use-cases/index.html, /ja/use-cases/index.html (topic & agent hubs)
  - /use-cases/<cat>.html, /zh/use-cases/<cat>.html, /ja/use-cases/<cat>.html (24 category pages)
  - /use-cases.json (public machine-readable ledger + MCP backend)
  - /use-cases-feed.xml (RSS 2.0)
  - Syncs sitemap.xml & llms.txt idempotently.

Usage:
  python3 sites/agiscorecard/tools/gen_use_cases.py --selftest
  python3 sites/agiscorecard/tools/gen_use_cases.py
  python3 sites/agiscorecard/tools/gen_use_cases.py --check
"""
from __future__ import annotations

import json
import re
import sys
from html import escape
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "use-cases.json"
SPONSORS_PATH = ROOT / "data" / "sponsors.json"
SITEMAP_PATH = ROOT / "sitemap.xml"
LLMS_PATH = ROOT / "llms.txt"

HOST = "https://agiscorecard.com"
ASSET_VER = "20261225-v2"

GRADE_LABELS = {
    "reproducible_repo": {
        "en": "Reproducible Repo",
        "zh": "可复现开源仓",
        "ja": "再現可能リポジトリ",
    },
    "official_workflow": {
        "en": "Official Workflow",
        "zh": "官方工作流",
        "ja": "公式ワークフロー",
    },
    "verified_field_pattern": {
        "en": "Verified Field Pattern",
        "zh": "实证实操模式",
        "ja": "検証済パターン",
    },
}

UI = {
    "en": {
        "html_lang": "en",
        "brand": "AGI Scorecard",
        "skip": "Skip to content",
        "home_url": "/",
        "hub_url": "/use-cases/",
        "scorecard_url": "/scorecard",
        "agents_url": "/agents/",
        "nav_cases": "Use Cases",
        "nav_topics": "Topics",
        "nav_scorecard": "AGI 2027 Scorecard",
        "nav_mcp": "MCP Directory",
        "nav_sponsor": "Sponsor",
        "kicker": "Verified AI Agent Use Cases · Source-Backed Prompts & Failure Modes",
        "h1": "Real things people actually ship with AI agents — and where they break.",
        "lead": "Source-verified workflows for <strong>Claude Code, Codex CLI, Gemini CLI, MCP &amp; n8n</strong>. Every entry includes a 1-click copyable prompt, a real primary source, and the exact <strong>failure mode &amp; human review gate</strong> before production.",
        "sub_title": "Get the Weekly 5 Verified AI Agent Use Cases (Every Monday)",
        "sub_copy": "5 source-backed workflows + copyable prompts + failure modes. Email only — double opt-in, 1-click unsubscribe.",
        "sub_placeholder": "you@company.com",
        "sub_btn": "Send me the 5",
        "submit_btn": "+ Submit a use case",
        "mcp_btn": "Connect MCP",
        "scorecard_btn": "AGI-2027 Scorecard →",
        "stat_cases": "verified cases",
        "stat_cats": "job categories",
        "stat_langs": "languages (EN/ZH/JA)",
        "search_ph": "Search use cases, prompts, failure modes, agents… (⌘K)",
        "all_cats": "All topics",
        "all_agents": "All agents",
        "saved_btn": "★ Saved only",
        "empty": "No matching use cases — try clearing filters or search.",
        "failure_lbl": "Where it breaks:",
        "prompt_summary": "View stealable prompt / workflow blueprint",
        "copy_btn": "Copy prompt",
        "copy_md_btn": "Copy Reddit MD",
        "save_btn": "☆ Save",
        "source_lbl": "Primary source ↗",
        "topics_h2": "Browse by job category",
        "faq_h2": "Methodology & FAQ",
        "sponsor_cta": "Sponsor this slot ($49/wk) →",
        "modal_title": "Submit a verified AI agent use case",
        "modal_sub": "Every submission requires a real public source URL and an honest failure mode. Entries go to our review queue (never auto-published).",
        "f_title": "Workflow title",
        "f_agent": "Primary agent / stack",
        "f_cat": "Category",
        "f_source": "Primary source URL (https:// GitHub, HN, blog, or docs)",
        "f_prompt": "Stealable starter prompt or exact command",
        "f_failure": "Where does it break / what needs human review?",
        "f_submit": "Submit for verification",
        "hub_h1": "AI Agent Use Cases by Topic & Stack",
        "hub_lead": "Explore all 8 job categories and 12 agent stacks backed by real repositories, copyable prompts, and documented failure modes.",
        "back_all": "← All 40 verified use cases",
        "footer_note": "Independent, source-verified AI agent directory & AGI-2027 Scorecard. Zero fabricated benchmarks.",
    },
    "zh": {
        "html_lang": "zh-Hans",
        "brand": "AGI 记分牌",
        "skip": "跳到正文",
        "home_url": "/cn",
        "hub_url": "/zh/use-cases/",
        "scorecard_url": "/zh/scorecard",
        "agents_url": "/zh/agents/",
        "nav_cases": "Agent 用例库",
        "nav_topics": "场景分类",
        "nav_scorecard": "AGI 2027 记分卡",
        "nav_mcp": "MCP 目录",
        "nav_sponsor": "赞助合作",
        "kicker": "实证级 AI Agent 用例库 · 一手出处 · 可复制 Prompt 与翻车避坑",
        "h1": "真实世界用 AI Agent 跑通的 40 个工作流 — 以及它们在哪翻车。",
        "lead": "覆盖 <strong>Claude Code、Codex CLI、Gemini CLI、MCP 与 n8n</strong>。每条用例均附 <strong>1 键可复制 Prompt、真实一手出处</strong>，以及上线前必须人工兜底的 <strong>翻车边界（Failure Mode）</strong>。",
        "sub_title": "每周一收到 5 条「实证级 AI Agent 用例」（免费周刊）",
        "sub_copy": "只发能抄作业的 Prompt + 真实避坑复盘。双确认订阅，随时 1 键退订，绝无冷邮件。",
        "sub_placeholder": "输入你的常用邮箱",
        "sub_btn": "每周发我 5 条",
        "submit_btn": "+ 投稿真实用例",
        "mcp_btn": "接入 MCP",
        "scorecard_btn": "查看 AGI-2027 记分卡 →",
        "stat_cases": "条实证用例",
        "stat_cats": "大高频场景",
        "stat_langs": "三语同步",
        "search_ph": "搜场景、Agent、Prompt 或避坑关键词… (⌘K)",
        "all_cats": "全部场景",
        "all_agents": "全部 Agent",
        "saved_btn": "★ 只看收藏",
        "empty": "没有匹配的用例，请清空筛选或更换关键词。",
        "failure_lbl": "翻车边界与人工复核点：",
        "prompt_summary": "展开可复制 Prompt / 执行模板",
        "copy_btn": "复制 Prompt",
        "copy_md_btn": "复制 Markdown 卡",
        "save_btn": "☆ 收藏",
        "source_lbl": "一手出处 ↗",
        "topics_h2": "按工作场景浏览专题页",
        "faq_h2": "收录方法与常见问题",
        "sponsor_cta": "自助赞助此位置（$49/周）→",
        "modal_title": "投稿一条真实 AI Agent 用例",
        "modal_sub": "必须附带真实可访问的公开来源链接与诚实的翻车避坑点；投稿统一进审核队列，绝不自动放行垃圾内容。",
        "f_title": "用例标题",
        "f_agent": "主要 Agent / 工具栈",
        "f_cat": "所属场景",
        "f_source": "一手公开链接（https:// GitHub / 工程博客 / 官方文档）",
        "f_prompt": "可直接复用的 Prompt 或命令行模板",
        "f_failure": "哪里容易翻车？需要人工核对什么？",
        "f_submit": "提交进入核验队列",
        "hub_h1": "AI Agent 实证用例：全部分类与工具栈索引",
        "hub_lead": "按 8 大真实业务场景与 12 类主流 Agent 浏览可复现工作流、Prompt 与避坑边界。",
        "back_all": "← 返回全部 40 条实证用例",
        "footer_note": "独立、可核查的 AI Agent 实证用例库与 AGI-2027 记分牌。零编造数据。",
    },
    "ja": {
        "html_lang": "ja",
        "brand": "AGI Scorecard",
        "skip": "本文へスキップ",
        "home_url": "/ja/",
        "hub_url": "/ja/use-cases/",
        "scorecard_url": "/scorecard",
        "agents_url": "/agents/",
        "nav_cases": "ユースケース",
        "nav_topics": "カテゴリ",
        "nav_scorecard": "AGI 2027 スコアカード",
        "nav_mcp": "MCP ディレクトリ",
        "nav_sponsor": "スポンサー",
        "kicker": "検証済 AI エージェント事例集 · コピペ用プロンプト＆失敗境界つき",
        "h1": "AIエージェントで実際に動く40の業務ワークフロー — と失敗する境界線。",
        "lead": "<strong>Claude Code・Codex CLI・Gemini CLI・MCP・n8n</strong> の実戦パターンを一次出典つきで厳選。全件に <strong>1クリック複製プロンプト</strong> と本番導入前の <strong>失敗モード＆人間確認ポイント</strong> を明記しています。",
        "sub_title": "毎週月曜に「検証済 AI エージェント事例5選」をお届け（無料）",
        "sub_copy": "使えるプロンプト＋落とし穴だけを厳選。ダブルオプトイン＆1クリック配信停止。",
        "sub_placeholder": "you@company.com",
        "sub_btn": "毎週5件を受け取る",
        "submit_btn": "+ 事例を投稿",
        "mcp_btn": "MCP 接続",
        "scorecard_btn": "AGI-2027 スコアカード →",
        "stat_cases": "件の検証済事例",
        "stat_cats": "業務カテゴリ",
        "stat_langs": "3言語対応",
        "search_ph": "事例・エージェント・プロンプト・失敗例を検索… (⌘K)",
        "all_cats": "すべて",
        "all_agents": "全エージェント",
        "saved_btn": "★ 保存済のみ",
        "empty": "一致する事例が見つかりません。フィルタを解除してください。",
        "failure_lbl": "失敗しやすい箇所・人間確認点：",
        "prompt_summary": "そのまま使えるプロンプト / 手順を表示",
        "copy_btn": "プロンプトをコピー",
        "copy_md_btn": "Reddit MD コピー",
        "save_btn": "☆ 保存",
        "source_lbl": "一次出典 ↗",
        "topics_h2": "業務カテゴリ別ハブ",
        "faq_h2": "選定基準・よくある質問",
        "sponsor_cta": "スポンサー掲載（$49/週）→",
        "modal_title": "検証済 AI エージェント事例を投稿",
        "modal_sub": "公開一次URLと実際の失敗境界の記載が必須です。スパム防止のためレビューキュー経由で掲載します。",
        "f_title": "ワークフロータイトル",
        "f_agent": "使用エージェント",
        "f_cat": "カテゴリ",
        "f_source": "一次出典URL（https:// GitHub・公式ドキュメント等）",
        "f_prompt": "再現用プロンプトまたはコマンド",
        "f_failure": "どこで失敗しやすいか・人間が確認すべき点",
        "f_submit": "検証キューへ送信",
        "hub_h1": "AIエージェント事例集：カテゴリ＆スタック一覧",
        "hub_lead": "8つの実務カテゴリと12の主要エージェント別に、一次出典・プロンプト・失敗境界を整理。",
        "back_all": "← 全40件の検証済事例へ戻る",
        "footer_note": "一次出典に基づくAIエージェント実戦事例集＆AGI-2027スコアカード。",
    },
}

HOME_FAQS = {
    "en": [
        (
            "How are use cases verified on AGI Scorecard?",
            "Every entry must link to a real public repository, official engineering guide, or reproducible workflow and disclose an explicit failure mode plus the human verification step needed before production. We never invent user revenue or fabricated benchmarks.",
        ),
        (
            "What happens to the AGI-2027 Scorecard and countdown?",
            "Nothing was deleted. The complete AGI-2027 Thesis Tracker (62.5/100), live countdown, 5-window poll, 8 graded predictions, and self-assessment live permanently at /scorecard (/zh/scorecard), and all machine-readable files (/data.json, /mcp, /progress-index) remain unchanged.",
        ),
        (
            "How does the Weekly 5 Verified AI Agent Use Cases digest work?",
            "Subscribing sends an immediate welcome email with 5 starter prompts and a double-opt-in confirmation link via mail.agiscorecard.com. Confirmed readers receive 5 curated workflows every Monday with 1-click unsubscribe and automatic bounce suppression.",
        ),
        (
            "Can AI coding agents query these use cases over MCP?",
            "Yes. Connect any MCP client to https://agiscorecard.com/mcp and call search_agent_use_cases (or fetch https://agiscorecard.com/use-cases.json and /use-cases.md directly with zero authentication).",
        ),
    ],
    "zh": [
        (
            "AGI 记分牌上的 AI Agent 用例如何核实？",
            "每条用例必须绑定真实公开的 GitHub 仓库、官方文档或可复现工程指南，并强制写出「翻车边界与人工复核点」。我们严禁编造虚构收益或匿名爽文案例。",
        ),
        (
            "原来的 AGI-2027 记分卡与倒计时去哪了？",
            "全部内容 100% 无损保留在专属页 /zh/scorecard（英文 /scorecard），包括 62.5/100 命题指数、2027 倒计时、5 选投票与 8 项预测打分；原有 /data.json、/progress-index、/mcp 等接口与深度文章路径完全不变。",
        ),
        (
            "「每周 5 条实证用例」周刊怎么发？",
            "填写邮箱后会立刻通过 mail.agiscorecard.com 收到一封含 5 条入门 Prompt 与确认链接的欢迎信；确认后每周一收到精选 5 条用例，支持邮件客户端 1 键退订与硬退信自动清理。",
        ),
        (
            "AI 编程助手能通过 MCP 直接检索这个用例库吗？",
            "可以。直接连接 https://agiscorecard.com/mcp 调用只读工具 search_agent_use_cases，或免鉴权拉取 https://agiscorecard.com/use-cases.json 与 /use-cases.md。",
        ),
    ],
    "ja": [
        (
            "掲載されているAIエージェント事例はどのように検証されていますか？",
            "すべての事例は公開GitHubリポジトリ・公式ドキュメント等の一次出典URLを必須とし、本番導入前に人間が確認すべき失敗境界を明記しています。架空の収益や未確認の体験談は掲載しません。",
        ),
        (
            "従来のAGI-2027スコアカードとカウントダウンはどこにありますか？",
            "すべてのデータと機能は /scorecard（中国語 /zh/scorecard）へ無損失で移行されており、/data.json や /mcp、既存の個別記事URLは一切変更されていません。",
        ),
        (
            "週刊「Weekly 5」メールはどのように配信されますか？",
            "登録直後に5つのスタータープロンプトと確認リンク付きメールを mail.agiscorecard.com から送信します。確認済み購読者のみへ毎週月曜に配信し、1クリック停止と自動バウンス除外に対応しています。",
        ),
        (
            "MCPクライアントから直接ユースケースを検索できますか？",
            "はい。https://agiscorecard.com/mcp の search_agent_use_cases ツール、または認証不要の /use-cases.json・/use-cases.md から直接取得できます。",
        ),
    ],
}


def cat_url(cat_id: str, lang: str) -> str:
    if lang == "zh":
        return f"/zh/use-cases/{cat_id}"
    if lang == "ja":
        return f"/ja/use-cases/{cat_id}"
    return f"/use-cases/{cat_id}"


def hreflang_block(en_path: str, zh_path: str, ja_path: str) -> str:
    return "\n".join(
        [
            f'<link rel="alternate" hreflang="en" href="{HOST}{en_path}">',
            f'<link rel="alternate" hreflang="zh-Hans" href="{HOST}{zh_path}">',
            f'<link rel="alternate" hreflang="ja" href="{HOST}{ja_path}">',
            f'<link rel="alternate" hreflang="x-default" href="{HOST}{en_path}">',
        ]
    )


def render_header(lang: str, active: str, lang_urls: dict[str, str]) -> str:
    u = UI[lang]
    def cur(key: str) -> str:
        return ' aria-current="page"' if active == key else ""

    return f"""<header class="uc-header">
  <div class="wrap uc-header-inner">
    <a class="uc-brand" href="{u['home_url']}"><span class="uc-dot" aria-hidden="true"></span>{escape(u['brand'])}</a>
    <nav class="uc-nav" aria-label="Primary navigation">
      <a href="{u['home_url']}"{cur('home')}>{escape(u['nav_cases'])}</a>
      <a href="{u['hub_url']}"{cur('hub')}>{escape(u['nav_topics'])}</a>
      <a href="{u['scorecard_url']}">{escape(u['nav_scorecard'])}</a>
      <a href="{u['agents_url']}">{escape(u['nav_mcp'])}</a>
      <a href="/advertise">{escape(u['nav_sponsor'])}</a>
      <span class="uc-lang-switch" aria-label="Language">
        <a href="{lang_urls['en']}" class="{'is-active' if lang == 'en' else ''}" hreflang="en">EN</a>
        <a href="{lang_urls['zh']}" class="{'is-active' if lang == 'zh' else ''}" hreflang="zh-Hans">中文</a>
        <a href="{lang_urls['ja']}" class="{'is-active' if lang == 'ja' else ''}" hreflang="ja">日本語</a>
      </span>
    </nav>
  </div>
</header>"""


def render_sponsor_bar(sponsors_cfg: dict[str, Any], lang: str, category_id: str | None = None) -> str:
    u = UI[lang]
    active = sponsors_cfg.get("active_sponsors") or []
    if active:
        sp = active[0]
        href = sp.get("href", "/advertise")
        badge = "Sponsor" if lang == "en" else ("赞助" if lang == "zh" else "スポンサー")
        title = sp.get(f"title_{lang}") or sp.get("title_en") or ""
        cta = sp.get(f"cta_{lang}") or sp.get("cta_en") or "Learn more ↗"
        rel = 'rel="sponsored noopener"'
    else:
        promos = sponsors_cfg.get("house_promos") or []
        chosen = promos[0]
        if category_id:
            for p in promos:
                if category_id in (p.get("categories") or []):
                    chosen = p
                    break
        href = chosen.get("href_zh") if (lang == "zh" and chosen.get("href_zh")) else chosen.get("href", "/")
        badge = chosen.get(f"badge_{lang}") or chosen.get("badge_en") or "Sister Tool"
        title = chosen.get(f"title_{lang}") or chosen.get("title_en") or ""
        cta = chosen.get(f"cta_{lang}") or chosen.get("cta_en") or "Open ↗"
        rel = 'rel="noopener"'
    return f"""<aside class="uc-sponsor-bar" aria-label="Sponsor and companion tool">
  <div class="uc-sponsor-copy">
    <span class="uc-sponsor-badge">{escape(badge)}</span>
    <span class="uc-sponsor-text">{escape(title)}</span>
  </div>
  <div class="uc-sponsor-actions">
    <a class="uc-btn uc-btn-primary" href="{escape(href)}" target="_blank" {rel}>{escape(cta)}</a>
    <a class="uc-btn" href="/advertise">{escape(u['sponsor_cta'])}</a>
  </div>
</aside>"""


def render_card(
    case: dict[str, Any],
    lang: str,
    cats_by_id: dict[str, dict[str, Any]],
    agents_by_id: dict[str, dict[str, Any]],
    heading_tag: str = "h2",
) -> str:
    u = UI[lang]
    loc = case[lang]
    cat_obj = cats_by_id[case["category"]]
    cat_lbl = cat_obj[lang]
    grade_lbl = GRADE_LABELS[case["evidence_grade"]][lang]
    agent_tags = "".join(
        f'<span class="uc-tag uc-tag-agent">{escape(agents_by_id[a]["label"])}</span>'
        for a in case["agents"]
        if a in agents_by_id
    )
    return (
        f'<article class="uc-card" id="{escape(case["id"])}" data-uc-card="1" data-uc-id="{escape(case["id"])}" data-uc-cat="{escape(case["category"])}" data-uc-agents="{escape(",".join(case["agents"]))}">\n'
        f'<div class="uc-card-meta"><div class="uc-badges">{agent_tags}<a class="uc-tag" href="{cat_url(case["category"], lang)}">{escape(cat_lbl)}</a></div><span class="uc-grade">{escape(grade_lbl)}</span></div>\n'
        f'<{heading_tag}>{escape(loc["title"])}</{heading_tag}>\n'
        f'<p class="uc-summary">{escape(loc["summary"])}</p>\n'
        f'<div class="uc-failure"><strong>{escape(u["failure_lbl"])}</strong> {escape(loc["failure_mode"])}</div>\n'
        f'<details class="uc-prompt-details"><summary>{escape(u["prompt_summary"])}</summary><pre class="uc-prompt-pre">{escape(loc["prompt"])}</pre></details>\n'
        f'<div class="uc-card-foot"><div class="uc-card-actions">'
        f'<button type="button" class="uc-mini-btn" data-uc-copy="{escape(case["id"])}">{escape(u["copy_btn"])}</button>'
        f'<button type="button" class="uc-mini-btn" data-uc-copy-md="{escape(case["id"])}">{escape(u["copy_md_btn"])}</button>'
        f'<button type="button" class="uc-mini-btn" data-uc-save="{escape(case["id"])}" aria-pressed="false">{escape(u["save_btn"])}</button>'
        f'</div><a class="uc-source-link" href="{escape(case["source_url"])}" target="_blank" rel="noopener noreferrer">{escape(case["source_name"])} · {escape(u["source_lbl"])}</a></div>\n'
        f'</article>'
    )


def render_home_bofu_bridge(lang: str) -> str:
    if lang == "zh":
        hd = "10 秒自检：ChatGPT / Claude / Perplexity 能否准确抓取你的网站？（llms.txt v2.1 + WCAG 2.2）"
        lbl = "输入要检测的公开网址"
        ph = "https://your-site.example"
        btn = "免费检测 AI 就绪度 ↗"
        note = "注：自动化 DOM 预检覆盖约 35% 机器可测 WCAG 2.2 AA 规则（非法律意见），免注册零 Cookie。"
    elif lang == "ja":
        hd = "10秒無料診断：ChatGPT・Claude・Perplexityが自社サイトを正確に取得できるかチェック（llms.txt v2.1 + WCAG 2.2）"
        lbl = "診断する公開サイトURL"
        ph = "https://your-company.jp"
        btn = "SiteReady無料診断 ↗"
        note = "注：機械検出可能なWCAG 2.2 AA DOM項目（約35%）の技術プリチェックです（法的助言ではありません）。"
    else:
        hd = "10-Second Audit: Can ChatGPT, Claude & Perplexity Parse Your Website? (llms.txt v2.1 + WCAG 2.2)"
        lbl = "Public website URL to audit"
        ph = "https://your-company.com"
        btn = "Run Free SiteReady Scan ↗"
        note = "Note: pre-checks ~35% automated WCAG 2.2 AA DOM rules (technical diagnostic, not legal advice); zero login."
    return (
        f'<aside class="uc-bofu-strip" data-agi-bofu-bridge="1" aria-label="SiteReady AI Readiness Scanner">'
        f'<div class="uc-bofu-head">{escape(hd)}</div>'
        f'<form class="uc-bofu-form" action="https://siteready-eu.com/" method="get" target="_blank" rel="noopener" data-siteready-cta="agi_hero" data-slot-position="agi_hero">'
        f'<input type="text" inputmode="url" name="url" required placeholder="{ph}" aria-label="{escape(lbl)}">'
        f'<button type="submit" class="uc-btn">{escape(btn)}</button>'
        f'<a class="uc-btn" href="https://siteready-eu.com/vs/profound" target="_blank" rel="noopener" data-siteready-cta="inline">vs. Profound ($9.90+) ↗</a>'
        f'</form>'
        f'<p class="uc-bofu-note">{escape(note)}</p>'
        f'</aside>'
    )


def render_submit_modal(data: dict[str, Any], lang: str) -> str:
    u = UI[lang]
    cat_opts = "".join(
        f'<option value="{escape(c["id"])}">{escape(c[lang])}</option>'
        for c in data["categories"]
    )
    agent_opts = "".join(
        f'<option value="{escape(a["id"])}">{escape(a["label"])}</option>'
        for a in data["agents"]
    )
    return f"""<div class="uc-modal-bg" id="ucSubmitModal" hidden>
  <div class="uc-modal" role="dialog" aria-modal="true" aria-labelledby="ucModalTitle">
    <button type="button" class="uc-modal-close" id="ucModalClose" aria-label="Close">×</button>
    <h2 id="ucModalTitle">{escape(u['modal_title'])}</h2>
    <p class="uc-sub-copy" style="margin-top:6px">{escape(u['modal_sub'])}</p>
    <form id="ucSubmitForm">
      <div class="uc-hp" aria-hidden="true"><label>Website<input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>
      <div class="uc-field"><label for="ucInTitle">{escape(u['f_title'])}</label><input id="ucInTitle" name="title" required maxlength="140"></div>
      <div class="uc-field"><label for="ucInAgent">{escape(u['f_agent'])}</label><select id="ucInAgent" name="agent">{agent_opts}<option value="other">Other</option></select></div>
      <div class="uc-field"><label for="ucInCat">{escape(u['f_cat'])}</label><select id="ucInCat" name="category">{cat_opts}</select></div>
      <div class="uc-field"><label for="ucInSrc">{escape(u['f_source'])}</label><input id="ucInSrc" name="source_url" type="url" required placeholder="https://github.com/..."></div>
      <div class="uc-field"><label for="ucInPrompt">{escape(u['f_prompt'])}</label><textarea id="ucInPrompt" name="prompt" required maxlength="900"></textarea></div>
      <div class="uc-field"><label for="ucInFail">{escape(u['f_failure'])}</label><textarea id="ucInFail" name="failure_mode" required maxlength="500"></textarea></div>
      <div style="margin-top:14px"><button type="submit" class="uc-btn uc-btn-primary" style="width:100%">{escape(u['f_submit'])}</button></div>
      <p class="uc-sub-status" id="ucSubmitStatus" role="status" aria-live="polite"></p>
    </form>
  </div>
</div>"""


def render_lang_pills(lang: str, lang_urls: dict[str, str]) -> str:
    return (
        f'<span class="uc-lang-switch" aria-label="Language">'
        f'<a href="{lang_urls["en"]}" class="{"is-active" if lang == "en" else ""}" hreflang="en">EN</a>'
        f'<a href="{lang_urls["zh"]}" class="{"is-active" if lang == "zh" else ""}" hreflang="zh-Hans">中文</a>'
        f'<a href="{lang_urls["ja"]}" class="{"is-active" if lang == "ja" else ""}" hreflang="ja">日本語</a>'
        f'</span>'
    )


def render_footer(lang: str) -> str:
    u = UI[lang]
    return f"""<footer class="uc-footer">
  <div class="wrap uc-footer-inner">
    <span>{escape(u['footer_note'])}</span>
    <nav class="uc-footer-links" aria-label="Footer links">
      <a href="{u['scorecard_url']}">{escape(u['nav_scorecard'])}</a>
      <a href="/progress-index">Thesis Tracker</a>
      <a href="/capital-radar-about">Capital Radar</a>
      <a href="/agents/">MCP</a>
      <a href="/use-cases.json">JSON</a>
      <a href="/use-cases.md">Markdown</a>
      <a href="/use-cases-feed.xml">RSS</a>
      <a href="/pricing.md">Pricing (.md)</a>
      <a href="/advertise">{escape(u['nav_sponsor'])}</a>
      <a href="https://siteready-eu.com/" target="_blank" rel="noopener" data-rsi-sr-bofu-bridge="1" data-siteready-cta="agi_footer">SiteReady AI</a>
      <a href="/about">About</a>
      <a href="/privacy">Privacy</a>
    </nav>
  </div>
</footer>"""


def render_home(data: dict[str, Any], sponsors_cfg: dict[str, Any], lang: str) -> str:
    u = UI[lang]
    updated = data["updated"]
    cats_by_id = {c["id"]: c for c in data["categories"]}
    agents_by_id = {a["id"]: a for a in data["agents"]}
    cases = data["cases"]

    canon_path = "/" if lang == "en" else ("/cn" if lang == "zh" else "/ja/")
    canon_url = f"{HOST}{canon_path}"
    lang_urls = {"en": "/", "zh": "/cn", "ja": "/ja/"}

    if lang == "en":
        title = "Verified AI Agent Use Cases, Prompts & Failure Modes | AGI Scorecard"
        desc = f"{len(cases)} source-verified AI agent workflows for Claude Code, Codex, Gemini CLI, MCP & n8n — with copyable prompts, failure modes, and the AGI-2027 Scorecard."
    elif lang == "zh":
        title = "实证级 AI Agent 用例库、可复制 Prompt 与避坑指南 | AGI 记分牌"
        desc = f"{len(cases)} 条带一手出处与翻车边界的 Claude Code / Codex / Gemini CLI / MCP / n8n 真实工作流，附免费每周 5 条周刊与 AGI-2027 记分卡。"
    else:
        title = "検証済 AI エージェント事例集・プロンプト＆失敗境界 | AGI Scorecard"
        desc = f"Claude Code・Codex・Gemini CLI・MCP・n8n の一次出典つき実戦ワークフロー{len(cases)}件。コピペ用プロンプトと本番前の失敗境界を網羅。"

    cat_pills = f'<button type="button" class="uc-pill is-active" data-filter-cat="all">{escape(u["all_cats"])} ({len(cases)})</button>' + "".join(
        f'<button type="button" class="uc-pill" data-filter-cat="{escape(c["id"])}">{escape(c[lang])} ({sum(1 for x in cases if x["category"] == c["id"])})</button>'
        for c in data["categories"]
    )
    agent_pills = f'<button type="button" class="uc-pill uc-pill-agent is-active" data-filter-agent="all">{escape(u["all_agents"])}</button>' + "".join(
        f'<button type="button" class="uc-pill uc-pill-agent" data-filter-agent="{escape(a["id"])}">{escape(a["label"])} ({sum(1 for x in cases if a["id"] in x["agents"])})</button>'
        for a in data["agents"]
        if any(a["id"] in x["agents"] for x in cases)
    )
    cards_html = "\n".join(render_card(c, lang, cats_by_id, agents_by_id, "h2") for c in cases)
    topic_cards = "\n".join(
        f'<a class="uc-topic-card" href="{cat_url(c["id"], lang)}"><strong>{escape(c[lang])} ({sum(1 for x in cases if x["category"] == c["id"])})</strong><span>{escape(c["desc_" + lang])}</span></a>'
        for c in data["categories"]
    )
    faqs = HOME_FAQS[lang]
    faq_html = "\n".join(
        f'<div class="uc-faq-item"><h3 class="faq-q">{escape(q)}</h3><p>{escape(a)}</p></div>'
        for q, a in faqs
    )

    graph = [
        {
            "@type": "WebSite",
            "@id": f"{HOST}/#website",
            "name": "AGI Scorecard",
            "url": f"{HOST}/",
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "AGI Scorecard", "item": f"{HOST}/"},
                {"@type": "ListItem", "position": 2, "name": u["h1"], "item": canon_url},
            ],
        },
        {
            "@type": "ItemList",
            "name": title,
            "numberOfItems": len(cases),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx + 1,
                    "name": c[lang]["title"],
                    "url": f"{HOST}{cat_url(c['category'], lang)}#{c['id']}",
                }
                for idx, c in enumerate(cases[:20])
            ],
        },
        {
            "@type": "Dataset",
            "name": "Verified AI Agent Use Cases & Failure Modes Ledger",
            "description": data["methodology"],
            "url": f"{HOST}/use-cases.json",
            "dateModified": updated,
            "license": "https://creativecommons.org/licenses/by/4.0/",
            "isAccessibleForFree": True,
            "distribution": [
                {
                    "@type": "DataDownload",
                    "encodingFormat": "application/json",
                    "contentUrl": f"{HOST}/use-cases.json",
                }
            ],
        },
        {
            "@type": "SoftwareApplication",
            "name": "AGI Scorecard Verified AI Agent Use-Case Directory & MCP Server",
            "applicationCategory": "DeveloperApplication",
            "operatingSystem": "Web, MCP",
            "sku": "AGI-USECASES-MCP-FREE",
            "url": f"{HOST}/",
            "offers": {
                "@type": "Offer",
                "price": "0.00",
                "priceCurrency": "USD",
                "availability": "https://schema.org/InStock",
                "url": f"{HOST}/pricing.md",
            },
        },
        {
            "@type": "FAQPage",
            "inLanguage": u["html_lang"],
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in faqs
            ],
        },
    ]
    ld_json = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("<", "\\u003c")
    bofu_bridge_html = render_home_bofu_bridge(lang)

    return f"""<!DOCTYPE html>
<html lang="{u['html_lang']}" data-uc-lang="{lang}" data-release="agi-usecases-{ASSET_VER}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230a0a0b'/%3E%3Ccircle cx='16' cy='16' r='6' fill='%234fc3a1'/%3E%3C/svg%3E">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc)}">
<link rel="canonical" href="{canon_url}">
{hreflang_block("/", "/cn", "/ja/")}
<meta property="og:site_name" content="AGI Scorecard">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{canon_url}">
<meta property="og:image" content="{HOST}/og-image.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{escape(title)}">
<meta name="twitter:description" content="{escape(desc)}">
<link rel="alternate" type="application/rss+xml" title="AGI Scorecard Verified AI Agent Use Cases" href="{HOST}/use-cases-feed.xml">
<link rel="ai-catalog" type="application/json" href="/.well-known/ucp">
<link rel="stylesheet" href="/use-cases-assets/app.css?v={ASSET_VER}">
<script type="application/ld+json">{ld_json}</script>
</head>
<body>
<a class="skip-link" href="#main">{escape(u['skip'])}</a>
{render_header(lang, 'home', lang_urls)}
<main id="main">
  <section class="uc-hero">
    <div class="wrap">
      <div class="uc-kicker-row">
        <p class="uc-kicker">{escape(u['kicker'])} · <time datetime="{updated}">{updated}</time></p>
        {render_lang_pills(lang, lang_urls)}
      </div>
      <h1>{escape(u['h1'])}</h1>
      <p class="uc-hero-lead capsule">{u['lead']}</p>
      <div class="uc-hero-bar">
        <div class="uc-sub-box" id="weekly-digest">
          <div class="uc-sub-title">{escape(u['sub_title'])}</div>
          <p class="uc-sub-copy">{escape(u['sub_copy'])}</p>
          <form class="uc-sub-form" data-uc-sub-form="1" data-sub-loc="uc_home_{lang}">
            <input type="email" name="email" required autocomplete="email" placeholder="{escape(u['sub_placeholder'])}" aria-label="{escape(u['sub_placeholder'])}">
            <button type="submit" class="uc-btn uc-btn-green">{escape(u['sub_btn'])}</button>
          </form>
          <p class="uc-sub-status" data-uc-sub-status="1" role="status" aria-live="polite"></p>
        </div>
        <div class="uc-action-box">
          <div class="uc-stats-row">
            <span><strong>{len(cases)}</strong> {escape(u['stat_cases'])}</span>
            <span><strong>{len(data['categories'])}</strong> {escape(u['stat_cats'])}</span>
            <span><strong>3</strong> {escape(u['stat_langs'])}</span>
          </div>
          <div class="uc-action-links">
            <button type="button" class="uc-btn uc-btn-primary" data-open-submit="1">{escape(u['submit_btn'])}</button>
            <a class="uc-btn" href="{u['scorecard_url']}">{escape(u['scorecard_btn'])}</a>
            <a class="uc-btn" href="/for-agents">{escape(u['mcp_btn'])}</a>
          </div>
        </div>
      </div>
      {render_sponsor_bar(sponsors_cfg, lang, None)}
    </div>
  </section>

  <div class="wrap">{bofu_bridge_html}</div>

  <section class="wrap uc-controls" aria-label="Filter use cases">
    <div class="uc-search-row">
      <input type="search" id="ucSearch" class="uc-search" placeholder="{escape(u['search_ph'])}" aria-label="{escape(u['search_ph'])}">
      <button type="button" id="ucSavedFilter" class="uc-pill">{escape(u['saved_btn'])}</button>
      <span class="uc-count" id="ucCount">{len(cases)}</span>
    </div>
    <div class="uc-pills" role="group" aria-label="Categories">{cat_pills}</div>
    <div class="uc-pills" role="group" aria-label="Agents">{agent_pills}</div>
  </section>

  <section class="wrap">
    <div class="uc-grid" id="ucGrid">
{cards_html}
    </div>
    <p id="ucEmpty" class="uc-sub-copy" style="padding:24px 0;text-align:center" hidden>{escape(u['empty'])}</p>
  </section>

  <section class="uc-section">
    <div class="wrap">
      <h2>{escape(u['topics_h2'])}</h2>
      <div class="uc-topic-grid">
{topic_cards}
      </div>
    </div>
  </section>

  <section class="uc-section" id="faq">
    <div class="wrap">
      <h2>{escape(u['faq_h2'])}</h2>
      <div class="uc-faq-list">
{faq_html}
      </div>
    </div>
  </section>
</main>
{render_submit_modal(data, lang)}
{render_footer(lang)}
<script src="/use-cases-assets/app.js?v={ASSET_VER}" defer></script>
</body>
</html>
"""


def render_hub_index(data: dict[str, Any], sponsors_cfg: dict[str, Any], lang: str) -> str:
    u = UI[lang]
    updated = data["updated"]
    cases = data["cases"]
    en_p, zh_p, ja_p = "/use-cases/", "/zh/use-cases/", "/ja/use-cases/"
    canon_path = {"en": en_p, "zh": zh_p, "ja": ja_p}[lang]
    canon_url = f"{HOST}{canon_path}"
    lang_urls = {"en": en_p, "zh": zh_p, "ja": ja_p}
    title = f"{u['hub_h1']} | {u['brand']}"
    desc = u["hub_lead"]

    topic_cards = "\n".join(
        f'<a class="uc-topic-card" href="{cat_url(c["id"], lang)}"><strong>{escape(c[lang])} ({sum(1 for x in cases if x["category"] == c["id"])})</strong><span>{escape(c["desc_" + lang])}</span></a>'
        for c in data["categories"]
    )
    agent_cards = "\n".join(
        f'<a class="uc-topic-card" href="{u["home_url"]}#ucGrid"><strong>{escape(a["label"])} ({sum(1 for x in cases if a["id"] in x["agents"])})</strong><span>{escape(a["short"])} · {escape(u["nav_cases"])}</span></a>'
        for a in data["agents"]
        if any(a["id"] in x["agents"] for x in cases)
    )
    bc = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": u["brand"], "item": f"{HOST}{u['home_url']}"},
            {"@type": "ListItem", "position": 2, "name": u["nav_topics"], "item": canon_url},
        ],
    }
    ld_json = json.dumps(bc, ensure_ascii=False).replace("<", "\\u003c")

    return f"""<!DOCTYPE html>
<html lang="{u['html_lang']}" data-uc-lang="{lang}" data-release="agi-usecases-{ASSET_VER}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230a0a0b'/%3E%3Ccircle cx='16' cy='16' r='6' fill='%234fc3a1'/%3E%3C/svg%3E">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc)}">
<link rel="canonical" href="{canon_url}">
{hreflang_block(en_p, zh_p, ja_p)}
<link rel="stylesheet" href="/use-cases-assets/app.css?v={ASSET_VER}">
<script type="application/ld+json">{ld_json}</script>
</head>
<body>
<a class="skip-link" href="#main">{escape(u['skip'])}</a>
{render_header(lang, 'hub', lang_urls)}
<main id="main">
  <section class="uc-hero">
    <div class="wrap">
      <div class="uc-kicker-row">
        <p class="uc-kicker">{escape(u['kicker'])} · <time datetime="{updated}">{updated}</time></p>
        {render_lang_pills(lang, lang_urls)}
      </div>
      <h1>{escape(u['hub_h1'])}</h1>
      <p class="uc-hero-lead capsule">{escape(u['hub_lead'])}</p>
      <div style="margin-top:14px"><a class="uc-btn uc-btn-primary" href="{u['home_url']}">{escape(u['back_all'])}</a></div>
      {render_sponsor_bar(sponsors_cfg, lang, None)}
    </div>
  </section>
  <section class="uc-section">
    <div class="wrap">
      <h2>{escape(u['topics_h2'])}</h2>
      <div class="uc-topic-grid">
{topic_cards}
      </div>
    </div>
  </section>
  <section class="uc-section">
    <div class="wrap">
      <h2>{escape(u['all_agents'])}</h2>
      <div class="uc-topic-grid">
{agent_cards}
      </div>
    </div>
  </section>
</main>
{render_footer(lang)}
<script src="/use-cases-assets/app.js?v={ASSET_VER}" defer></script>
</body>
</html>
"""


def render_topic_page(
    data: dict[str, Any],
    sponsors_cfg: dict[str, Any],
    cat: dict[str, Any],
    lang: str,
) -> str:
    u = UI[lang]
    updated = data["updated"]
    cats_by_id = {c["id"]: c for c in data["categories"]}
    agents_by_id = {a["id"]: a for a in data["agents"]}
    cid = cat["id"]
    cat_cases = [c for c in data["cases"] if c["category"] == cid]
    en_p, zh_p, ja_p = cat_url(cid, "en"), cat_url(cid, "zh"), cat_url(cid, "ja")
    canon_path = {"en": en_p, "zh": zh_p, "ja": ja_p}[lang]
    canon_url = f"{HOST}{canon_path}"
    lang_urls = {"en": en_p, "zh": zh_p, "ja": ja_p}

    if lang == "en":
        title = f"{cat['en']} AI Agent Use Cases & Failure Modes ({len(cat_cases)} Verified) | AGI Scorecard"
        desc = f"{cat['desc_en']} {len(cat_cases)} primary-source workflows with copyable prompts and documented failure modes."
        faqs = [
            (
                f"What are the most reliable {cat['en']} AI agent workflows today?",
                f"All {len(cat_cases)} workflows listed here pair a deterministic tool or verification gate with an agent prompt: "
                + "; ".join(c["en"]["title"] for c in cat_cases[:3])
                + ".",
            ),
            (
                f"Where do {cat['en']} AI agents most commonly fail in production?",
                cat_cases[0]["en"]["failure_mode"],
            ),
        ]
    elif lang == "zh":
        title = f"{cat['zh']} AI Agent 实证用例与翻车避坑（{len(cat_cases)} 条）| AGI 记分牌"
        desc = f"{cat['desc_zh']} 精选 {len(cat_cases)} 条一手出处工作流、可复制 Prompt 与人工复核点。"
        faqs = [
            (
                f"{cat['zh']}场景目前哪些 AI Agent 用法最稳？",
                f"本页精选的 {len(cat_cases)} 条实证工作流均采用「确定性工具/校验脚本 + Agent Prompt」组合，代表案例包括："
                + "；".join(c["zh"]["title"] for c in cat_cases[:3])
                + "。",
            ),
            (
                f"{cat['zh']} AI Agent 上线最常见翻车点是什么？",
                cat_cases[0]["zh"]["failure_mode"],
            ),
        ]
    else:
        title = f"{cat['ja']} AIエージェント検証済事例・プロンプト（{len(cat_cases)}件）| AGI Scorecard"
        desc = f"{cat['desc_ja']} 一次出典つきワークフロー{len(cat_cases)}件と失敗境界を掲載。"
        faqs = [
            (
                f"{cat['ja']}分野で再現性の高いAIエージェント事例は？",
                f"本ページの{len(cat_cases)}件はいずれも決定論的チェックとプロンプトを組み合わせています："
                + "／".join(c["ja"]["title"] for c in cat_cases[:3])
                + "。",
            ),
            (
                f"{cat['ja']}向けAIエージェントで最も多い失敗パターンは？",
                cat_cases[0]["ja"]["failure_mode"],
            ),
        ]

    cards_html = "\n".join(render_card(c, lang, cats_by_id, agents_by_id, "h2") for c in cat_cases)
    other_topics = "\n".join(
        f'<a class="uc-topic-card" href="{cat_url(c["id"], lang)}"><strong>{escape(c[lang])}</strong><span>{escape(c["desc_" + lang])}</span></a>'
        for c in data["categories"]
        if c["id"] != cid
    )
    faq_html = "\n".join(
        f'<div class="uc-faq-item"><h3 class="faq-q">{escape(q)}</h3><p>{escape(a)}</p></div>'
        for q, a in faqs
    )
    graph = [
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": u["brand"], "item": f"{HOST}{u['home_url']}"},
                {"@type": "ListItem", "position": 2, "name": u["nav_topics"], "item": f"{HOST}{u['hub_url']}"},
                {"@type": "ListItem", "position": 3, "name": cat[lang], "item": canon_url},
            ],
        },
        {
            "@type": "ItemList",
            "name": title,
            "numberOfItems": len(cat_cases),
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": c[lang]["title"], "url": f"{canon_url}#{c['id']}"}
                for i, c in enumerate(cat_cases)
            ],
        },
        {
            "@type": "FAQPage",
            "inLanguage": u["html_lang"],
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in faqs
            ],
        },
    ]
    ld_json = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("<", "\\u003c")

    return f"""<!DOCTYPE html>
<html lang="{u['html_lang']}" data-uc-lang="{lang}" data-release="agi-usecases-{ASSET_VER}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230a0a0b'/%3E%3Ccircle cx='16' cy='16' r='6' fill='%234fc3a1'/%3E%3C/svg%3E">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc)}">
<link rel="canonical" href="{canon_url}">
{hreflang_block(en_p, zh_p, ja_p)}
<meta property="og:site_name" content="AGI Scorecard">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{canon_url}">
<link rel="stylesheet" href="/use-cases-assets/app.css?v={ASSET_VER}">
<script type="application/ld+json">{ld_json}</script>
</head>
<body>
<a class="skip-link" href="#main">{escape(u['skip'])}</a>
{render_header(lang, 'hub', lang_urls)}
<main id="main">
  <section class="uc-hero">
    <div class="wrap">
      <div class="uc-kicker-row">
        <p class="uc-kicker"><a href="{u['home_url']}" style="color:var(--green)">{escape(u['back_all'])}</a> · <time datetime="{updated}">{updated}</time></p>
        {render_lang_pills(lang, lang_urls)}
      </div>
      <h1>{escape(cat[lang])} — {escape(u['nav_cases'])}</h1>
      <p class="uc-hero-lead capsule">{escape(cat['desc_' + lang])}</p>
      <div class="uc-hero-bar">
        <div class="uc-sub-box">
          <div class="uc-sub-title">{escape(u['sub_title'])}</div>
          <p class="uc-sub-copy">{escape(u['sub_copy'])}</p>
          <form class="uc-sub-form" data-uc-sub-form="1" data-sub-loc="uc_topic_{cid}_{lang}">
            <input type="email" name="email" required autocomplete="email" placeholder="{escape(u['sub_placeholder'])}" aria-label="{escape(u['sub_placeholder'])}">
            <button type="submit" class="uc-btn uc-btn-green">{escape(u['sub_btn'])}</button>
          </form>
          <p class="uc-sub-status" data-uc-sub-status="1" role="status" aria-live="polite"></p>
        </div>
        <div class="uc-action-box">
          <div class="uc-stats-row">
            <span><strong>{len(cat_cases)}</strong> {escape(u['stat_cases'])}</span>
          </div>
          <div class="uc-action-links">
            <button type="button" class="uc-btn uc-btn-primary" data-open-submit="1">{escape(u['submit_btn'])}</button>
            <a class="uc-btn" href="{u['hub_url']}">{escape(u['nav_topics'])}</a>
          </div>
        </div>
      </div>
      {render_sponsor_bar(sponsors_cfg, lang, cid)}
    </div>
  </section>

  <section class="wrap" style="padding-top:18px">
    <div class="uc-grid">
{cards_html}
    </div>
  </section>

  <section class="uc-section" id="faq">
    <div class="wrap">
      <h2>{escape(u['faq_h2'])}</h2>
      <div class="uc-faq-list">
{faq_html}
      </div>
    </div>
  </section>

  <section class="uc-section">
    <div class="wrap">
      <h2>{escape(u['topics_h2'])}</h2>
      <div class="uc-topic-grid">
{other_topics}
      </div>
    </div>
  </section>
</main>
{render_submit_modal(data, lang)}
{render_footer(lang)}
<script src="/use-cases-assets/app.js?v={ASSET_VER}" defer></script>
</body>
</html>
"""


def render_markdown(data: dict[str, Any], lang: str) -> str:
    cats_by_id = {c["id"]: c for c in data["categories"]}
    lines = [
        f"# AGI Scorecard — Verified AI Agent Use Cases ({lang.upper()}, updated {data['updated']})",
        "",
        f"> {data['methodology']}",
        "",
        f"- Canonical directory: {HOST}/" if lang == "en" else f"- Canonical directory: {HOST}/cn",
        f"- AGI-2027 Scorecard archive: {HOST}/scorecard" if lang == "en" else f"- AGI-2027 Scorecard archive: {HOST}/zh/scorecard",
        f"- Machine-readable JSON: {HOST}/use-cases.json",
        f"- MCP endpoint: {HOST}/mcp (`search_agent_use_cases`)",
        f"- Self-serve sponsorship pricing: {HOST}/pricing.md",
        "",
    ]
    for cat in data["categories"]:
        lines.append(f"## {cat[lang]} ({HOST}{cat_url(cat['id'], lang)})")
        lines.append("")
        for c in data["cases"]:
            if c["category"] != cat["id"]:
                continue
            loc = c[lang]
            lines.append(f"### {loc['title']}")
            lines.append(f"- Agents: {', '.join(c['agents'])} · Grade: `{c['evidence_grade']}` · Source: {c['source_url']}")
            lines.append(f"- Summary: {loc['summary']}")
            lines.append(f"- Failure mode: {loc['failure_mode']}")
            lines.append(f"- Prompt: `{loc['prompt']}`")
            lines.append("")
    return "\n".join(lines).strip() + "\n"


def render_rss(data: dict[str, Any]) -> str:
    items = []
    for c in data["cases"][:25]:
        loc = c["en"]
        link = f"{HOST}{cat_url(c['category'], 'en')}#{c['id']}"
        items.append(
            f"""  <item>
    <title>{escape(loc['title'])}</title>
    <link>{escape(link)}</link>
    <guid isPermaLink="true">{escape(link)}</guid>
    <description>{escape(loc['summary'] + ' Failure mode: ' + loc['failure_mode'])}</description>
    <pubDate>Thu, 24 Dec 2026 00:00:00 GMT</pubDate>
  </item>"""
        )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
  <title>AGI Scorecard — Verified AI Agent Use Cases</title>
  <link>{HOST}/</link>
  <description>{escape(data['methodology'])}</description>
  <language>en-us</language>
  <lastBuildDate>Thu, 24 Dec 2026 00:00:00 GMT</lastBuildDate>
{chr(10).join(items)}
</channel>
</rss>
"""


def sync_sitemap(raw_xml: str, data: dict[str, Any]) -> str:
    updated = data["updated"]
    existing_before_block = re.sub(
        r"[ \t]*<!-- use-cases-sitemap:start -->[\s\S]*?<!-- use-cases-sitemap:end -->\n?",
        "",
        raw_xml,
    )
    entries = [
        (f"{HOST}/scorecard", "0.9"),
        (f"{HOST}/zh/scorecard", "0.9"),
        (f"{HOST}/ja/", "0.9"),
        (f"{HOST}/use-cases/", "0.9"),
        (f"{HOST}/zh/use-cases/", "0.9"),
        (f"{HOST}/ja/use-cases/", "0.9"),
    ]
    if f"<loc>{HOST}/cn</loc>" not in existing_before_block:
        entries.insert(0, (f"{HOST}/cn", "1.0"))
    for c in data["categories"]:
        entries.append((f"{HOST}/use-cases/{c['id']}", "0.8"))
        entries.append((f"{HOST}/zh/use-cases/{c['id']}", "0.8"))
        entries.append((f"{HOST}/ja/use-cases/{c['id']}", "0.8"))

    block_lines = ["  <!-- use-cases-sitemap:start -->"]
    for loc, prio in entries:
        block_lines.append(
            f"  <url><loc>{loc}</loc><lastmod>{updated}</lastmod><changefreq>weekly</changefreq><priority>{prio}</priority></url>"
        )
    block_lines.append("  <!-- use-cases-sitemap:end -->")
    block = "\n".join(block_lines)

    if "<!-- use-cases-sitemap:start -->" in raw_xml:
        return re.sub(
            r"[ \t]*<!-- use-cases-sitemap:start -->[\s\S]*?<!-- use-cases-sitemap:end -->",
            block,
            raw_xml,
            count=1,
        )
    return raw_xml.replace("</urlset>", block + "\n</urlset>")


def sync_llms(raw_llms: str, data: dict[str, Any]) -> str:
    bullet = (
        f"- [Verified AI Agent Use Cases & Failure Modes ({len(data['cases'])} workflows, EN/ZH/JA)]({HOST}/): "
        f"source-backed workflows for Claude Code, Codex CLI, Gemini CLI, MCP & n8n with copyable prompts and documented failure modes "
        f"(Chinese: {HOST}/cn, Japanese: {HOST}/ja/, topics: {HOST}/use-cases/, machine-readable JSON: {HOST}/use-cases.json, "
        f"Markdown: {HOST}/use-cases.md, RSS: {HOST}/use-cases-feed.xml, MCP tool: `search_agent_use_cases` at {HOST}/mcp). "
        f"Full AGI-2027 Scorecard archive: {HOST}/scorecard ({HOST}/zh/scorecard). Self-serve sponsorship pricing: {HOST}/pricing.md."
    )
    lines = raw_llms.splitlines()
    out: list[str] = []
    replaced = False
    for ln in lines:
        if ln.startswith("- [Verified AI Agent Use Cases & Failure Modes"):
            out.append(bullet)
            replaced = True
        else:
            out.append(ln)
    if not replaced:
        inserted = False
        new_out: list[str] = []
        for ln in out:
            new_out.append(ln)
            if not inserted and ln.startswith("- [MCP server]"):
                new_out.append(bullet)
                inserted = True
        if not inserted:
            new_out.append(bullet)
        out = new_out
    return "\n".join(out) + "\n"


def validate_data(data: dict[str, Any]) -> None:
    cats = {c["id"] for c in data["categories"]}
    agents = {a["id"] for a in data["agents"]}
    seen_ids: set[str] = set()
    assert len(data["cases"]) >= 40, f"Expected >=40 verified cases, got {len(data['cases'])}"
    for c in data["cases"]:
        cid = c["id"]
        assert cid not in seen_ids, f"Duplicate case id: {cid}"
        seen_ids.add(cid)
        assert c["category"] in cats, f"Unknown category on {cid}: {c['category']}"
        assert c["agents"] and all(a in agents for a in c["agents"]), f"Invalid agents on {cid}"
        assert c["evidence_grade"] in GRADE_LABELS, f"Invalid grade on {cid}"
        assert str(c["source_url"]).startswith("https://"), f"Non-HTTPS source URL on {cid}"
        for lang in ("en", "zh", "ja"):
            loc = c[lang]
            for fld in ("title", "summary", "prompt", "failure_mode"):
                assert isinstance(loc.get(fld), str) and len(loc[fld].strip()) >= 15, f"Missing {lang}.{fld} on {cid}"


def build_all(data: dict[str, Any], sponsors_cfg: dict[str, Any]) -> dict[Path, str]:
    validate_data(data)
    outputs: dict[Path, str] = {
        ROOT / "index.html": render_home(data, sponsors_cfg, "en"),
        ROOT / "cn.html": render_home(data, sponsors_cfg, "zh"),
        ROOT / "ja" / "index.html": render_home(data, sponsors_cfg, "ja"),
        ROOT / "use-cases.md": render_markdown(data, "en"),
        ROOT / "use-cases.json": json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        ROOT / "use-cases-feed.xml": render_rss(data),
        ROOT / "use-cases" / "index.html": render_hub_index(data, sponsors_cfg, "en"),
        ROOT / "zh" / "use-cases" / "index.html": render_hub_index(data, sponsors_cfg, "zh"),
        ROOT / "ja" / "use-cases" / "index.html": render_hub_index(data, sponsors_cfg, "ja"),
    }
    for cat in data["categories"]:
        cid = cat["id"]
        outputs[ROOT / "use-cases" / f"{cid}.html"] = render_topic_page(data, sponsors_cfg, cat, "en")
        outputs[ROOT / "zh" / "use-cases" / f"{cid}.html"] = render_topic_page(data, sponsors_cfg, cat, "zh")
        outputs[ROOT / "ja" / "use-cases" / f"{cid}.html"] = render_topic_page(data, sponsors_cfg, cat, "ja")
    return outputs


def selftest() -> int:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    sponsors_cfg = json.loads(SPONSORS_PATH.read_text(encoding="utf-8"))
    outputs = build_all(data, sponsors_cfg)
    assert len(outputs) == 33, f"Expected 33 generated artifacts, got {len(outputs)}"
    en_home = outputs[ROOT / "index.html"]
    assert len(en_home) < 110000, f"EN home should be lean, got {len(en_home)} bytes"
    assert 'data-uc-sub-form="1"' in en_home
    assert 'data-uc-copy-md="' in en_home, "Missing Copy Reddit MD button on use-case cards"
    assert 'href="/scorecard"' in en_home
    assert 'hreflang="zh-Hans"' in en_home and 'hreflang="ja"' in en_home
    assert en_home.count("<div") == en_home.count("</div>"), "Unbalanced <div> in index.html"
    assert len(re.findall(r'class="faq-q"', en_home)) == len(HOME_FAQS["en"])
    for path, content in outputs.items():
        if path.suffix == ".html":
            assert content.count("<div") == content.count("</div>"), f"Unbalanced <div> in {path}"
    sm = sync_sitemap("<urlset>\n</urlset>\n", data)
    assert f"<loc>{HOST}/scorecard</loc>" in sm
    assert f"<loc>{HOST}/ja/use-cases/software-devops</loc>" in sm
    print(f"gen_use_cases selftest: OK ({len(data['cases'])} verified trilingual cases -> {len(outputs)} outputs)")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    sponsors_cfg = json.loads(SPONSORS_PATH.read_text(encoding="utf-8"))
    outputs = build_all(data, sponsors_cfg)

    if "--check" in argv:
        for path in outputs:
            assert path.is_file(), f"Missing generated file: {path}"
            txt = path.read_text(encoding="utf-8")
            if path.suffix == ".html":
                assert f'data-release="agi-usecases-{ASSET_VER}"' in txt, f"Stale release marker in {path}"
                assert txt.count("<div") == txt.count("</div>"), f"Unbalanced <div> in {path}"
        sm = SITEMAP_PATH.read_text(encoding="utf-8")
        assert "<!-- use-cases-sitemap:start -->" in sm
        assert f"<loc>{HOST}/scorecard</loc>" in sm
        llms = LLMS_PATH.read_text(encoding="utf-8")
        assert "Verified AI Agent Use Cases & Failure Modes" in llms
        print(f"gen_use_cases --check: OK ({len(data['cases'])} cases, {len(outputs)} files, sitemap + llms.txt synced)")
        return 0

    for path, content in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    SITEMAP_PATH.write_text(sync_sitemap(SITEMAP_PATH.read_text(encoding="utf-8"), data), encoding="utf-8")
    LLMS_PATH.write_text(sync_llms(LLMS_PATH.read_text(encoding="utf-8"), data), encoding="utf-8")
    print(f"gen_use_cases: wrote {len(outputs)} files ({len(data['cases'])} verified trilingual cases) + synced sitemap.xml & llms.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
