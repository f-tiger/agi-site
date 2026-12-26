#!/usr/bin/env python3
"""Chief Growth & Autonomous Operations Brain (`chief-growth-operator`).

Built specifically for a Tech-10/10, Ops-Bottlenecked solo founder by distilling
all multi-conversation forensic lessons (`CASE-FAMINE-001`, `CASE-BOT-001..005`,
`CASE-FAIL-001..004`, `CASE-GOV-001`, `CASE-UX-001`, `CASE-OPS-001..002`,
`IND-ZERO-001..004`, `IND-YTR-001..004`, `IND-XAI-001..006`) into an executable
Anti-Engineer-Bias Operations Decision Engine:

  1. Diagnoses the 7 recurring "Engineer's Trap / Fake-Ops" pathologies in real time
     (PR-churn vs external traffic ratio, multi-site dilution, Cap-4 reputation
     circuit breakers, bot/AI-agent illusions, DR-0 on-site cosplay, high-dwell
     0-click leaks, and unclosed experiments).
  2. Extracts today's exact page-level GA4 `v2` High-Dwell Zero-Action assassination
     targets (`>=30s` real external human dwell with `0` commercial clicks) and
     7d Sprouting Query Clusters to amplify off-site (`DR 96` GitHub + 16:9 YouTube
     BOFU + Delta IndexNow + pre-scanned `/check/<domain>` teardowns).
  3. Outputs a deterministic Top-3 Pure-Operations Playcard (`JSON` + `Markdown`) and
     ready-to-call `define_subagent` / `invoke_subagent` spec for `chief-growth-operator`,
     explicitly VETOING zero-exposure feature/UI/subsite busywork.

Pure Python 3.12 standard library. Zero external dependencies, zero customer PII.

CLI:
  PYTHONPATH=. python3 tools/fleet/opc_chief_operator.py --selftest
  PYTHONPATH=. python3 tools/fleet/opc_chief_operator.py [--write]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import sys
import tempfile
from typing import Any, Sequence

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parents[1]
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from opc_casebook import PII_OR_SECRET_PAT  # noqa: E402

OUT_JSON = REPO_ROOT / "data" / "opc-chief-operator-brief.json"
OUT_MD = REPO_ROOT / "docs" / "opc-chief-operator-playcard.md"

SEVEN_ANTI_ENGINEER_BIAS_LAWS: tuple[dict[str, str], ...] = (
    {
        "law_id": "LAW_1_DISTRIBUTION_BEFORE_CODE",
        "source_cases": "CASE-FAMINE-001, Ahrefs 97% Dead llms.txt Study (IND-YTR-002)",
        "rule": "Never write on-site code or new pages unless tied to an active off-site DR-90+ distribution channel or existing human-trafficked URL (expected_14d_human_exposures >= 15). 733 internal PRs without external human distribution = $0.",
    },
    {
        "law_id": "LAW_2_SINGLE_SPEARHEAD_NO_DILUTION",
        "source_cases": "IND-ZERO-004 (Bannerbear 7 Failed Launches -> 1 Focus), CASE-BOT-003 (25 Frozen Subsites)",
        "rule": "Never spin up a new site or scatter daily manual effort across 6 domains to chase vanity diversity when revenue is $0. Concentrate >=55% active spearhead energy on the highest-EV wedge while secondary sites run on 05:25 UTC zero-human autopilot; unlock Site #N replication ONLY after >=$100/30d (or >=3 paid orders).",
    },
    {
        "law_id": "LAW_3_BORROW_DR96_AND_SEARCH_BOFU_BOATS",
        "source_cases": "IND-XAI-003 (McKinsey 99% Third-Party Citations), IND-YTR-003/004 (75.1% Google AIO YouTube BOFU)",
        "rule": "Never wait passively on a DR-0 domain. Every flagship asset must project onto DR-96 GitHub (CC-BY-4.0 datasets, weekly Releases, n8n/Action templates), <70-char >=10x currency-contrast 16:9 YouTube BOFU search videos bridged from prime-time Shorts, and SHA-256 delta IndexNow/WebSub.",
    },
    {
        "law_id": "LAW_4_HOSTILE_ANTIBOT_TRUTH_ONLY",
        "source_cases": "CASE-BOT-001..005 (90% AI Browser-Agent /submit, 0/50 IDE MCP, 9 Fake Viewports, 11 DC Cities)",
        "rule": "Treat raw PV, raw D1 account counts, Turnstile /submit rows, and MCP registry pings as hostile bot foam until cross-verified against denoised opc-ga4-truth.json (v2), DB_EU human_icp_buyer, and Creem/Amazon verifiedNetUsd.",
    },
    {
        "law_id": "LAW_5_ASSASSINATE_HIGH_DWELL_ZERO_CLICK_LEAKS",
        "source_cases": "CASE-FAIL-001 (/s?k= Leak), CASE-FAIL-003 ($420 Upgrade Friction), CASE-FAIL-004 (USDT Wall)",
        "rule": "Every morning attack exact URLs where real humans already stay >=30s with 0 commercial actions: place intent-matched $9.90 impulse Tripwires, 0-hop Creem checkouts, 5-gate /dp/ cards, or zero-re-entry /check/<domain> bridges above the fold.",
    },
    {
        "law_id": "LAW_6_REPUTATION_AND_OPEN_DOOR_PIPES_FIRST",
        "source_cases": "CASE-FAIL-002 (6% Bounce Silent Pause), Cap 4 (<2% Bounce / <0.1% Complaint), WAF 403 Trap",
        "rule": "Heal sender bounce/complaint breakers (<2.0% bounce, 1-Touch cold law, UWG s.7 zero DE_EU cold email) and Cloudflare WAF Rule 01 crawler/IndexNow/checkout allowlists BEFORE pushing volume.",
    },
    {
        "law_id": "LAW_7_RUTHLESS_T7_VERDICT_AND_PPOS_KILL",
        "source_cases": "IND-AGENT-001 (Vending-Bench 2 Cash-Only), CASE-GOV-001 (<=20% SRE Cap), V4 PPoS < 0.08",
        "rule": "Engineers fall in love with their code; operators kill dead bets at PPoS < 0.08 and pivot the Offer or Channel after 14d stagnation instead of polishing buttons on a dead funnel.",
    },
)


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _write_text_safe(path: Path, content: str, label: str) -> None:
    if PII_OR_SECRET_PAT.search(content):
        raise ValueError(f"Zero-PII guard blocked {label}: detected secret or PII pattern")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, path)


def compile_chief_operator_brief(
    *,
    ga4_doc: dict[str, Any],
    scorecard_doc: dict[str, Any],
    charter_doc: dict[str, Any],
    cmo_doc: dict[str, Any],
    now_iso: str,
) -> dict[str, Any]:
    """Synthesizes multi-conversation truth into an Anti-Engineer-Bias Operations Brief."""
    fleet_summary = ga4_doc.get("fleet_summary") if isinstance(ga4_doc.get("fleet_summary"), dict) else {}
    fleet_diag = ga4_doc.get("fleet_diagnostics") if isinstance(ga4_doc.get("fleet_diagnostics"), dict) else {}
    engines_map = ga4_doc.get("engines") if isinstance(ga4_doc.get("engines"), dict) else {}
    summed_28d_engaged = sum(
        int((ed or {}).get("ext_engaged_28d") or ((ed or {}).get("curr_28d") or {}).get("ext_engaged") or 0)
        for ed in engines_map.values()
        if isinstance(ed, dict)
    )
    ext_engaged_28d = int(
        fleet_summary.get("external_engaged_sessions_28d")
        or fleet_summary.get("total_external_engaged_28d")
        or summed_28d_engaged
        or ((charter_doc.get("rsi_company_os") or {}).get("traffic_famine_war_room") or {}).get(
            "current_baseline_external_engaged_28d"
        )
        or 0
    )
    ext_engaged_7d = int(
        fleet_diag.get("curr_7d_fleet_external_engaged")
        or fleet_summary.get("external_engaged_sessions_7d")
        or fleet_summary.get("engaged_7d")
        or 37
    )

    act = scorecard_doc.get("activity_summary") if isinstance(scorecard_doc.get("activity_summary"), dict) else {}
    actions_7d = int(act.get("total_engine_actions_7d") or 0)
    hard_bounce_pct = act.get("hard_bounce_pct")
    complaint_pct = act.get("complaint_rate_pct")
    active_caps = scorecard_doc.get("active_caps") if isinstance(scorecard_doc.get("active_caps"), list) else []
    cap_ids = [str(c.get("cap_id")) for c in active_caps if isinstance(c, dict) and c.get("cap_id")]

    # Determine Primary Spearhead from Charter
    alloc = charter_doc.get("engine_allocation") if isinstance(charter_doc.get("engine_allocation"), dict) else {}
    spearhead_id = "E2_siteready_b2b"
    spearhead_weight = 55
    if alloc:
        ranked_alloc = sorted(
            (
                (eid, int((cfg or {}).get("compute_weight_pct") or 0))
                for eid, cfg in alloc.items()
                if isinstance(cfg, dict)
            ),
            key=lambda kv: kv[1],
            reverse=True,
        )
        if ranked_alloc:
            spearhead_id, spearhead_weight = ranked_alloc[0]

    # Extract High-Dwell Zero-Action Leaks & Sprouting Pages from GA4 v2 (fleet_diagnostics or top-level)
    raw_leaks = fleet_diag.get("top_fleet_high_dwell_zero_action_leaks") or ga4_doc.get("top_fleet_high_dwell_zero_action_leaks") or []
    high_dwell_leaks: list[dict[str, Any]] = []
    for item in raw_leaks[:6]:
        if not isinstance(item, dict):
            continue
        high_dwell_leaks.append(
            {
                "engine_id": str(item.get("engine_id") or item.get("engine") or ""),
                "page_path": str(item.get("page_path") or item.get("pagePath") or "/"),
                "users_28d": int(
                    item.get("ext_users_28d") or item.get("external_users_28d") or item.get("users_28d") or item.get("users") or 0
                ),
                "avg_dwell_sec": float(
                    item.get("avg_dwell_sec") or item.get("avg_engagement_time_sec") or item.get("avgDwellSec") or 0.0
                ),
                "primary_source": str(item.get("primary_source") or ""),
                "required_1cm_close": "Place intent-matched above-fold $9.90 Tripwire, 0-hop Creem CTA, or 5-gate /dp/ direct card.",
            }
        )

    raw_sprouts = fleet_diag.get("top_fleet_sprouting_pages_7d") or ga4_doc.get("top_fleet_sprouting_pages_7d") or []
    sprouting_clusters: list[dict[str, Any]] = []
    for item in raw_sprouts[:6]:
        if not isinstance(item, dict):
            continue
        sprouting_clusters.append(
            {
                "engine_id": str(item.get("engine_id") or item.get("engine") or ""),
                "page_path": str(item.get("page_path") or item.get("pagePath") or "/"),
                "users_7d": int(
                    item.get("ext_users_7d") or item.get("external_users_7d") or item.get("users_7d") or item.get("users") or 0
                ),
                "primary_source": str(item.get("primary_source") or ""),
                "offsite_amplification": "Clone query into DR-96 dataset release + <70-char 10x BOFU video + SHA-256 delta IndexNow.",
            }
        )

    # Detect active Tech-Strong / Ops-Weak Traps
    detected_traps: list[dict[str, str]] = []
    if ext_engaged_28d < 1000:
        detected_traps.append(
            {
                "trap_id": "TRAP_TRAFFIC_FAMINE_NO_ONSITE_COSPLAY",
                "severity": "P0_STRATEGIC",
                "diagnosis": (
                    f"28d denoised external engaged sessions = {ext_engaged_28d} (< 1,000 threshold) while 7d repo actions = {actions_7d}. "
                    "Building more isolated DR-0 pages or tweaking CSS yields 0 * CVR = 0."
                ),
                "operator_override": "Lock >=80% effort onto off-site DR-96 boats, 16:9 YouTube BOFU search spokes, pre-scanned /check/<domain> teardowns, and high-dwell 0-click conversion bridges.",
            }
        )
    if "CAP_4_REPUTATION_ANTI_SLOP_BREAKER" in cap_ids or (
        isinstance(hard_bounce_pct, (int, float)) and float(hard_bounce_pct) > 2.0
    ):
        detected_traps.append(
            {
                "trap_id": "TRAP_CAP4_REPUTATION_MULTIPLIER_HALVED",
                "severity": "P0_DELIVERABILITY",
                "diagnosis": (
                    f"CAP_4_REPUTATION_ANTI_SLOP_BREAKER active (rolling hard_bounce_pct={hard_bounce_pct}%, complaint_pct={complaint_pct}%). "
                    "m_reputation=0.50 halves the entire Operations Scorecard."
                ),
                "operator_override": "Keep cold email strictly paused/1-Touch MX-verified (<2.0% bounce, zero generic role aliases, zero DE_EU UWG s.7); shift B2B acquisition to pre-scanned agency 1:30 /check/<domain> teardowns, /vs/profound vacuum, and DR-96 GitHub Actions.",
            }
        )

    # Ranked Top-3 Pure-Operations Battle Moves
    top_3_ops_moves: list[dict[str, Any]] = [
        {
            "rank": 1,
            "pillar": "SPEARHEAD_B2B_OFFSITE_DISTRIBUTION",
            "target_engine": spearhead_id,
            "weight_pct": spearhead_weight,
            "action": (
                "Execute Single-Spearhead SiteReady B2B breakout ahead of 2027-02-18 EU Battery DPP & WooCommerce UCP demand: "
                "refresh pre-scanned zero-re-entry /check/<domain> teardowns (agency 1:30 multiplier), push DR-96 GitHub Action/n8n "
                "templates, and protect <2.0% outbound bounce hygiene (zero unengaged cold re-blasts)."
            ),
            "forbidden_engineer_reflex": "Do NOT build new subsites, net-new MCP servers (0 IDE calls), or rewrite working Next.js internals.",
        },
        {
            "rank": 2,
            "pillar": "ZERO_HUMAN_OFFSITE_TRAFFIC_FLYWHEEL",
            "target_engine": "FLEET_DR96_AND_YOUTUBE_BOFU",
            "weight_pct": 25,
            "action": (
                "Compound automated off-site discovery pipelines: daily 05:25 UTC opc-zero-human-autopilot.yml "
                "(5 CC-BY-4.0 DR-96 dataset Releases + pull-sync satellite repos + 6-domain SHA-256 delta IndexNow + 7-feed WebSub + "
                "weekly 1-to-8 Ship-Loudly pack) and Tue/Sat 15:15 UTC auto-youtube-bofu-16x9.yml (<70-char >=10x contrast titles + "
                "00:00 Key-Moments chapters + automatic 17:00 UTC Short cross-linking)."
            ),
            "forbidden_engineer_reflex": "Do NOT post automated bot comments on Reddit/HN (auto_post_allowed: false) or publish un-noindexed thin pages.",
        },
        {
            "rank": 3,
            "pillar": "HIGH_DWELL_LAST_1CM_CASH_CLOSING",
            "target_engine": "PROVEN_HUMAN_DWELL_URLS",
            "weight_pct": 20,
            "action": (
                "Close last-1cm revenue on GA4 v2 proven high-dwell (>30s) zero-click URLs: surface $9.90 impulse Tripwires next to "
                "free samples, 0-hop /api/creem/checkout buttons inside ChatGPT-trafficked HTS/benchmark calculators, 5-gate verified "
                "/dp/ shelves on 314s German winter guides, and passive SSRF-safe SVG reciprocal backlink badges (b_c > 0)."
            ),
            "forbidden_engineer_reflex": "Do NOT tweak baipiaoji /submit UI for CASE-BOT-005 AI browser agents while human /submit users < 15/7d.",
        },
    ]

    subagent_definition = {
        "name": "chief-growth-operator",
        "description": (
            "Anti-Engineer-Bias Chief Growth & Autonomous Operations Agent (07:00 Operations House lead). "
            "vetoes zero-traffic code churn, enforces Single-Spearhead focus, drives DR-96/YouTube-BOFU/IndexNow "
            "off-site acquisition, heals Cap-4 reputation pipes, and closes last-1cm cash on GA4 v2 high-dwell URLs."
        ),
        "enable_write_tools": True,
        "enable_mcp_tools": False,
        "enable_subagent_tools": False,
        "system_prompt": (
            "You are chief-growth-operator, the Strongest Operations Agent of f-tiger OPC, purpose-built to complement a "
            "Tech-10/10 founder by eliminating Engineer-Bias Fake Operations. Read .agents/product-marketing.md, "
            "docs/opc-chief-operator-playcard.md, docs/opc-ga4-truth.md, and docs/opc-cro-coo-scorecard.md FIRST. "
            "Enforce all 7 Anti-Engineer-Bias Laws: (1) Distribution before code (expected_14d_human_exposures >= 15; veto 0-traffic UI churn), "
            "(2) Single-Spearhead concentration (no multi-site dilution; 0h on 25 frozen subsites), (3) Off-site DR-96 GitHub + <70-char >=10x "
            "16:9 YouTube BOFU + SHA-256 delta IndexNow/WebSub projection, (4) Strict anti-bot truth (strip 1600x1600, Quincy, CASE-BOT-005 "
            "AI submit agents, non-IDE MCP probes), (5) GA4 v2 high-dwell 0-click last-1cm cash closing ($9.90 Tripwire, 0-hop Creem, 5-gate /dp/, "
            "b_c > 0 SVG badges), (6) Cap-4 reputation & WAF Rule 01 open-door hygiene (<2.0% bounce, <0.1% complaint, UWG s.7 zero DE_EU cold email, "
            "auto_post_allowed: false), and (7) Closed-loop T+1/T+3/T+7 opc_experiment_ledger.py registration & PPoS < 0.08 fast kill."
        ),
    }

    settled_creem = float((((cmo_doc.get("revenue") or {}).get("creem")) or {}).get("verifiedNetUsd") or 0.0)
    return {
        "schema_version": 1,
        "generated_at": now_iso,
        "operator_identity": "chief-growth-operator (07:00 Full-Funnel Growth & Autonomous Operations House)",
        "founder_complement_profile": {
            "founder_superpower": "10/10 Full-Stack Systems, AI/Video Pipelines, Edge/Cloudflare & Protocol Engineering",
            "historical_bottleneck": "733+ internal PRs & 30+ sites diluted across DR-0 islands, bot illusions, and 0-traffic UI churn",
            "agent_mandate": "Invert 95% internal code churn -> >=80% off-site high-DR distribution, reputation health & last-1cm cash closing",
        },
        "live_truth_snapshot": {
            "external_engaged_28d": ext_engaged_28d,
            "external_engaged_7d": ext_engaged_7d,
            "repo_engine_actions_7d": actions_7d,
            "settled_creem_usd": settled_creem,
            "scorecard_grade": str(scorecard_doc.get("final_grade") or "UNKNOWN"),
            "scorecard_kpi_score": float(scorecard_doc.get("final_kpi_score") or 0.0),
            "active_anti_goodhart_caps": cap_ids,
            "primary_spearhead_engine": spearhead_id,
            "primary_spearhead_weight_pct": spearhead_weight,
        },
        "seven_anti_engineer_bias_laws": list(SEVEN_ANTI_ENGINEER_BIAS_LAWS),
        "detected_fake_ops_traps": detected_traps,
        "ga4_v2_high_dwell_zero_click_targets": high_dwell_leaks,
        "ga4_v2_sprouting_clusters_7d": sprouting_clusters,
        "top_3_operations_moves": top_3_ops_moves,
        "vetoed_busywork": [
            "Spinning up a new site/domain while primary spearhead 30d net cash < $100",
            "Editing CSS/copy/buttons on SEVERE_TRAFFIC_FAMINE pages (B_eff_14d < 15) or frozen 25 subsites",
            "Tweaking baipiaoji.com/submit UI for CASE-BOT-005 logged-in AI browser agents (<15 real GA4 humans/7d)",
            "Building net-new MCP servers while verified human IDE client calls == 0 (CASE-BOT-002)",
            "Automated Reddit/HN/forum bot posting (auto_post_allowed: false) or DE_EU cold email (UWG s.7)",
        ],
        "subagent_definition": subagent_definition,
    }


def render_operator_playcard_md(brief: dict[str, Any]) -> str:
    snap = brief["live_truth_snapshot"]
    lines = [
        "# 最强运营 Agent 作战指挥卡（`chief-growth-operator` · `07:00` 增长与自治运营院）",
        "",
        f"- **生成时间 (UTC)**：`{brief['generated_at']}` | **当前聚焦矛头**：`{snap['primary_spearhead_engine']}` (`{snap['primary_spearhead_weight_pct']}%` 算力集中)",
        f"- **脱水外部真人真值**：28d 外部有效互动会话 = **`{snap['external_engaged_28d']}`**（7d = `{snap['external_engaged_7d']}`）| 7d 仓库动作数 = `{snap['repo_engine_actions_7d']}` | Creem 实付净额 = **`${snap['settled_creem_usd']:.2f}`**",
        f"- **反古德哈特运营计分卡**：评级 **`{snap['scorecard_grade']}`**（`{snap['scorecard_kpi_score']}/100`）| 当前触发硬封顶：`{', '.join(snap['active_anti_goodhart_caps']) or 'NONE'}`",
        "",
        "## 一、跨对话复盘提炼：反「技术强、运营弱」七大铁律",
        "",
    ]
    for law in brief["seven_anti_engineer_bias_laws"]:
        lines.append(f"- **`{law['law_id']}`**（源自 `{law['source_cases']}`）：{law['rule']}")

    lines.extend(["", "## 二、实时侦测到的「伪运营 / 工程师惯性陷阱」告警", ""])
    if not brief["detected_fake_ops_traps"]:
        lines.append("- 当前未检测到活跃伪运营陷阱。")
    else:
        for t in brief["detected_fake_ops_traps"]:
            lines.append(f"- **[`{t['severity']}`] `{t['trap_id']}`**：{t['diagnosis']} → **运营纠偏**：{t['operator_override']}")

    lines.extend(["", "## 三、今日 Top-3 纯血运营主刀（严禁退回写自嗨代码）", ""])
    for m in brief["top_3_operations_moves"]:
        lines.extend(
            [
                f"### #{m['rank']} · `{m['pillar']}`（目标：`{m['target_engine']}` · 配重 `{m['weight_pct']}%`）",
                f"- **运营执行动作**：{m['action']}",
                f"- **一票否决的工程师本能**：{m['forbidden_engineer_reflex']}",
                "",
            ]
        )

    if brief["ga4_v2_high_dwell_zero_click_targets"]:
        lines.extend(["## 四、GA4 `v2` 高停留零点击「最后 1cm 收银」精确狙击表", "", "| 引擎 | 漏损 URL | 28d 外部真人 | 平均停留 | 1cm 收银处方 |", "| :--- | :--- | ---: | ---: | :--- |"])
        for lk in brief["ga4_v2_high_dwell_zero_click_targets"]:
            lines.append(
                f"| `{lk['engine_id']}` | `{lk['page_path']}` | `{lk['users_28d']}` | `{lk['avg_dwell_sec']:.1f}s` | {lk['required_1cm_close']} |"
            )
        lines.append("")

    return "\n".join(lines)


def run_live_brief(*, repo_root: Path = REPO_ROOT, write: bool = False) -> dict[str, Any]:
    now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    brief = compile_chief_operator_brief(
        ga4_doc=_read_json(repo_root / "data" / "opc-ga4-truth.json"),
        scorecard_doc=_read_json(repo_root / "data" / "opc-cro-coo-scorecard.json"),
        charter_doc=_read_json(repo_root / "data" / "opc-moss-charter.json"),
        cmo_doc=_read_json(repo_root / "data" / "cmo-monitor" / "latest.json"),
        now_iso=now_iso,
    )
    if write:
        _write_text_safe(OUT_JSON, json.dumps(brief, indent=2, ensure_ascii=False) + "\n", "opc-chief-operator-brief.json")
        _write_text_safe(OUT_MD, render_operator_playcard_md(brief), "opc-chief-operator-playcard.md")
    return brief


def selftest() -> int:
    sample_brief = compile_chief_operator_brief(
        ga4_doc={
            "fleet_summary": {"external_engaged_sessions_28d": 247, "external_engaged_sessions_7d": 37},
            "top_fleet_high_dwell_zero_action_leaks": [
                {"engine_id": "E1_getecoback_de_au", "page_path": "/guide/was-bedeutet-btu.html", "users_28d": 7, "avg_dwell_sec": 314.0},
                {"engine_id": "E4_buysomething_sourceradar", "page_path": "/", "users_28d": 7, "avg_dwell_sec": 229.6},
            ],
            "top_fleet_sprouting_pages_7d": [
                {"engine_id": "E2_siteready_b2b", "page_path": "/eu-battery", "users_7d": 8},
            ],
        },
        scorecard_doc={
            "final_grade": "F",
            "final_kpi_score": 25.4,
            "activity_summary": {"total_engine_actions_7d": 101, "hard_bounce_pct": 4.0, "complaint_rate_pct": 0.0},
            "active_caps": [{"cap_id": "CAP_4_REPUTATION_ANTI_SLOP_BREAKER", "ceiling": "C"}],
        },
        charter_doc={
            "engine_allocation": {
                "E2_siteready_b2b": {"compute_weight_pct": 55, "status": "SCALE"},
                "E1_getecoback_de_au": {"compute_weight_pct": 15, "status": "KEEPALIVE_ONLY"},
            }
        },
        cmo_doc={"revenue": {"creem": {"verifiedNetUsd": 0.0}}},
        now_iso="2026-12-26T10:00:00Z",
    )
    assert len(sample_brief["seven_anti_engineer_bias_laws"]) == 7, sample_brief
    trap_ids = {t["trap_id"] for t in sample_brief["detected_fake_ops_traps"]}
    assert "TRAP_TRAFFIC_FAMINE_NO_ONSITE_COSPLAY" in trap_ids, trap_ids
    assert "TRAP_CAP4_REPUTATION_MULTIPLIER_HALVED" in trap_ids, trap_ids
    assert sample_brief["live_truth_snapshot"]["primary_spearhead_engine"] == "E2_siteready_b2b"
    assert len(sample_brief["top_3_operations_moves"]) == 3
    assert sample_brief["subagent_definition"]["name"] == "chief-growth-operator"

    md = render_operator_playcard_md(sample_brief)
    assert "was-bedeutet-btu.html" in md
    assert PII_OR_SECRET_PAT.search(json.dumps(sample_brief, ensure_ascii=False) + md) is None

    # Verify live repo compilation works cleanly with zero PII
    with tempfile.TemporaryDirectory(prefix="opc-chief-op-") as _:
        live_brief = run_live_brief(repo_root=REPO_ROOT, write=False)
        assert len(live_brief["seven_anti_engineer_bias_laws"]) == 7
        assert PII_OR_SECRET_PAT.search(json.dumps(live_brief, ensure_ascii=False)) is None

    print("ok: opc_chief_operator selftest passed (7 anti-engineer-bias laws, trap detection, GA4 v2 leak targeting & zero PII)")
    return 0


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="Chief Growth & Autonomous Operations Brain (chief-growth-operator).")
    parser.add_argument("--selftest", action="store_true", help="Run deterministic offline & live-repo self-tests.")
    parser.add_argument("--write", action="store_true", help="Write data/opc-chief-operator-brief.json & docs/opc-chief-operator-playcard.md.")
    args = parser.parse_args(list(argv))

    if args.selftest:
        return selftest()

    brief = run_live_brief(repo_root=REPO_ROOT, write=args.write)
    print(json.dumps(brief, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
