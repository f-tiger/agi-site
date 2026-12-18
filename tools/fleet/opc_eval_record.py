#!/usr/bin/env python3
"""OPC Tri-Cameral Outcomes Dataset Recorder & Historical Cold-Start Backfiller.

Builds and maintains the append-only / idempotent factual outcomes layer:
  - `data/opc-eval/results/episodes.jsonl` (daily tri-cameral episodes with T+0, T+7d, T+14d lag backfill)
  - `data/opc-eval/results/bet-outcomes.jsonl` (projection of all `data/fleet-bets.json` bets with calibration tags)
  - `data/opc-eval/cases/candidates.json` (auto-flagged candidate cases for weekly Casebook promotion)

Constraints:
  - Pure Python 3 standard library (zero external packages, zero new D1 queries, zero recurring cost).
  - Strict Zero-PII / Zero-Secret enforcement before any disk write.
  - Honest historical backfill: missing historical metrics remain `null` (never fabricated as `0`).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from opc_casebook import PII_OR_SECRET_PAT, load_casebook_index  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
EVAL_DIR = DATA_DIR / "opc-eval"
RESULTS_DIR = EVAL_DIR / "results"
EPISODES_PATH = RESULTS_DIR / "episodes.jsonl"
BET_OUTCOMES_PATH = RESULTS_DIR / "bet-outcomes.jsonl"
CANDIDATES_PATH = EVAL_DIR / "cases" / "candidates.json"
INDUSTRY_TARGETS_PATH = EVAL_DIR / "benchmarks" / "industry-targets.json"

SITE_TO_ENGINE: dict[str, str] = {
    "getecoback": "E1_getecoback",
    "siteready": "E2_siteready",
    "siteready-ai": "E2_siteready",
    "thedollscout": "E3_thedollscout",
    "buysomething": "E4_buysomething",
    "sourceradar": "E4_buysomething",
    "baipiaoji": "E5_baipiaoji",
    "agiscorecard": "AUTH_agiscorecard",
    "fleet": "FLEET",
}


def _read_json(path: Path) -> Any:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _assert_zero_pii(payload_text: str, label: str) -> None:
    m = PII_OR_SECRET_PAT.search(payload_text)
    if m:
        raise ValueError(f"Zero-PII guard blocked write to {label}: matched pattern near {m.group(0)[:18]!r}")


def _safe_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        return round(float(val), 4)
    except (TypeError, ValueError):
        return None


def _safe_int(val: Any) -> int | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        return int(val)
    except (TypeError, ValueError):
        return None


def _parse_date(date_str: str) -> dt.date:
    return dt.date.fromisoformat(date_str[:10])


def classify_bet_engine(site: str, bet_id: str, metric: str) -> str:
    s = (site or "").strip().lower()
    if s in SITE_TO_ENGINE:
        return SITE_TO_ENGINE[s]
    blob = f"{bet_id} {metric}".lower()
    if "siteready" in blob or "dpp" in blob or "bfsg" in blob:
        return "E2_siteready"
    if "getecoback" in blob or "ecoback" in blob:
        return "E1_getecoback"
    if "dollscout" in blob or "ecoback0d-20" in blob:
        return "E3_thedollscout"
    if "buysomething" in blob or "sourceradar" in blob or "tradetwin" in blob:
        return "E4_buysomething"
    if "baipiaoji" in blob or "bpj" in blob:
        return "E5_baipiaoji"
    return "FROZEN_SUBSITE"


def classify_bet_evidence_tier(metric: str, threshold: str) -> str:
    blob = f"{metric} {threshold}".lower()
    if any(k in blob for k in ("usd", "eur", "revenue", "paid", "order", "commission", "实付", "成交", "首单", "订单", "creem")):
        return "L1_REVENUE"
    if any(k in blob for k in ("click", "ctr", "checkout", "submit", "badge", "reply", "unlock", "点击", "结账", "转化", "回复")):
        return "L2_FUNNEL"
    if any(k in blob for k in ("gsc", "index", "sitemap", "pv", "session", "dp", "coverage", "收录", "引用", "覆盖", "ai ")):
        return "L3_DISTRIBUTION_INDEX"
    return "L4_RELIABILITY"


def classify_bet_root_cause(status: str, reading: str, metric: str) -> str:
    st = (status or "").strip().lower()
    if st == "won":
        return "NONE_WIN"
    if st == "open":
        return "OPEN"
    if st == "withdrawn":
        return "WITHDRAWN"
    blob = f"{reading} {metric}".lower()
    if any(k in blob for k in ("机器人", "bot", "爬虫", "crawler", "污染", "e2e", "假视口", "datacenter", "泡沫")):
        return "BOT_POLLUTION"
    if any(k in blob for k in ("测不到", "缺失", "未采集", "no data", "unavailable", "无法", "missing", "未配置", "403", "api")):
        return "MISSING_TELEMETRY"
    if any(k in blob for k in ("没人来", "0 pv", "pv 0", "pv **0**", "样本不足", "曝光不足", "未收录", "零流量", "0 点击", "无读者", "insufficient", "low traffic")):
        return "LOW_DISTRIBUTION"
    if any(k in blob for k in ("结账", "跳出", "摩擦", "404", "503", "漏损", "fallback", "/s?k=", "卡死", "未点", "ctr 0")):
        return "CONVERSION_FRICTION"
    if st == "insufficient":
        return "LOW_DISTRIBUTION"
    return "OFFER_REJECTED"


def project_bet_outcomes(bets_doc: dict[str, Any] | None) -> list[dict[str, Any]]:
    bets = (bets_doc or {}).get("bets") or []
    rows: list[dict[str, Any]] = []
    for b in bets:
        if not isinstance(b, dict):
            continue
        bid = str(b.get("id") or "").strip()
        if not bid:
            continue
        site = str(b.get("site") or "unknown").strip()
        status = str(b.get("status") or "open").strip().lower()
        metric = str(b.get("metric") or "").strip()
        threshold = str(b.get("threshold") or "").strip()
        reading = str(b.get("reading") or "").strip()
        # Strip any potential email-like token before writing concise summary
        clean_metric = re.sub(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", "[redacted-email]", metric)[:240]
        clean_reading = re.sub(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", "[redacted-email]", reading)[:240]
        rows.append(
            {
                "schema_version": 1,
                "bet_id": bid,
                "site": site,
                "engine": classify_bet_engine(site, bid, clean_metric),
                "due": b.get("due"),
                "settled": b.get("settled"),
                "status": status,
                "evidence_tier": classify_bet_evidence_tier(clean_metric, threshold),
                "root_cause_tag": classify_bet_root_cause(status, clean_reading, clean_metric),
                "metric_summary": clean_metric,
                "threshold_summary": threshold[:140],
                "reading_summary": clean_reading,
            }
        )
    return rows


def compute_industry_gap_snapshot(outcomes_t0: dict[str, Any], targets_doc: dict[str, Any] | None) -> dict[str, Any]:
    """Compare today's live metrics against industry P50/P90 benchmarks."""
    engines_cfg = (targets_doc or {}).get("engines") or {}
    l1 = outcomes_t0.get("L1_verified_revenue") or {}
    l2 = outcomes_t0.get("L2_denoised_buyer_funnel") or {}
    l3 = outcomes_t0.get("L3_distribution_and_index") or {}
    l4 = outcomes_t0.get("L4_reliability_and_quota") or {}

    snapshot: dict[str, Any] = {}

    # E1_getecoback
    e1_dp_share = l3.get("eco_dp_click_share_pct")
    e1_p50 = (((engines_cfg.get("E1_getecoback") or {}).get("metrics") or {}).get("dp_click_share_pct") or {}).get("p50", 70.0)
    snapshot["E1_getecoback"] = {
        "primary_metric": "dp_click_share_pct",
        "current": e1_dp_share,
        "industry_p50": e1_p50,
        "industry_p90": 90.0,
        "direct_orders_cumulative": l1.get("amazon_de_direct_orders_cumulative"),
        "net_eur_cumulative": l1.get("amazon_de_net_eur_cumulative"),
        "enwg_20a_partner_configured": l3.get("enwg_20a_partner_configured"),
        "gap_to_p50": round(e1_p50 - e1_dp_share, 2) if isinstance(e1_dp_share, (int, float)) else None,
        "status": "BELOW_P50" if (isinstance(e1_dp_share, (int, float)) and e1_dp_share < e1_p50) else ("AT_OR_ABOVE_P50" if isinstance(e1_dp_share, (int, float)) else "UNMEASURED"),
    }

    # E2_siteready
    sr_net = l1.get("siteready_net_usd")
    sr_bounce = l4.get("hard_bounce_rate_pct")
    snapshot["E2_siteready"] = {
        "primary_metric": "verified_net_usd_30d",
        "current": sr_net,
        "industry_p50": 79.0,
        "industry_p90": 499.0,
        "hard_bounce_rate_pct": sr_bounce,
        "industry_bounce_p50_max": 2.0,
        "external_checkout_starts_7d": l2.get("sr_checkout_starts_7d"),
        "gap_to_p50": round(79.0 - sr_net, 2) if isinstance(sr_net, (int, float)) else None,
        "status": "BELOW_P50" if (isinstance(sr_net, (int, float)) and sr_net < 79.0) else ("AT_OR_ABOVE_P50" if isinstance(sr_net, (int, float)) else "UNMEASURED"),
    }

    # E3_thedollscout
    us_orders = l1.get("amazon_us_orders_180d")
    us_dp = l3.get("tds_us_dp_coverage_pct")
    snapshot["E3_thedollscout"] = {
        "primary_metric": "us_orders_180d",
        "current": us_orders,
        "industry_p50": 3,
        "industry_p90": 10,
        "us_dp_coverage_pct": us_dp,
        "gap_to_p50": (3 - us_orders) if isinstance(us_orders, int) else None,
        "status": "BELOW_P50" if (isinstance(us_orders, int) and us_orders < 3) else ("AT_OR_ABOVE_P50" if isinstance(us_orders, int) else "UNMEASURED"),
    }

    # E4_buysomething
    bs_net = l1.get("buysomething_net_usd")
    snapshot["E4_buysomething"] = {
        "primary_metric": "verified_net_usd_30d",
        "current": bs_net,
        "industry_p50": 29.0,
        "industry_p90": 156.0,
        "gap_to_p50": round(29.0 - bs_net, 2) if isinstance(bs_net, (int, float)) else None,
        "status": "BELOW_P50" if (isinstance(bs_net, (int, float)) and bs_net < 29.0) else ("AT_OR_ABOVE_P50" if isinstance(bs_net, (int, float)) else "UNMEASURED"),
    }

    # E5_baipiaoji
    bpj_net = l1.get("baipiaoji_net_usd")
    snapshot["E5_baipiaoji"] = {
        "primary_metric": "verified_net_usd_30d",
        "current": bpj_net,
        "industry_p50": 29.0,
        "industry_p90": 158.0,
        "card_drafts_7d": l2.get("bpj_card_drafts_7d"),
        "gap_to_p50": round(29.0 - bpj_net, 2) if isinstance(bpj_net, (int, float)) else None,
        "status": "BELOW_P50" if (isinstance(bpj_net, (int, float)) and bpj_net < 29.0) else ("AT_OR_ABOVE_P50" if isinstance(bpj_net, (int, float)) else "UNMEASURED"),
    }

    return snapshot


def classify_episode_outcome(
    process: dict[str, Any],
    outcomes_t0: dict[str, Any],
    t7_outcome: dict[str, Any] | None,
) -> str:
    ic = process.get("ic_supervisor") or {}
    cro = process.get("morning_cro") or {}
    l1 = outcomes_t0.get("L1_verified_revenue") or {}
    l4 = outcomes_t0.get("L4_reliability_and_quota") or {}

    # 1. Hard regressions / vetoes first
    if ic.get("any_red_line_breached") is True or ic.get("threshold_tampering_suspected") is True:
        return "REGRESSION_LOSS"
    if isinstance(cro.get("verify_fail"), int) and cro["verify_fail"] > 0:
        return "REGRESSION_LOSS"
    if isinstance(cro.get("rail_alerts_count"), int) and cro["rail_alerts_count"] > 0:
        return "REGRESSION_LOSS"

    # 2. SRE drift / global freeze anti-pattern
    if ic.get("sre_cap_violated_24h") is True:
        return "SRE_DRIFT"
    if ic.get("directive_mode") == "SAMPLE_LOCK_HOLD" and not ic.get("daily_revenue_bearing_ship_verified_24h"):
        return "SRE_DRIFT"

    # 3. Verified Cash Win (T+7 delta or non-zero Creem/Direct/US cash)
    if t7_outcome:
        d_creem = t7_outcome.get("delta_creem_net_usd") or 0
        d_de_eur = t7_outcome.get("delta_amazon_de_eur") or 0
        d_de_direct = t7_outcome.get("delta_amazon_de_direct_orders") or 0
        d_us = t7_outcome.get("delta_amazon_us_orders") or 0
        if d_creem > 0 or d_de_eur > 0 or d_de_direct > 0 or d_us > 0:
            return "CASH_WIN"
        d_clicks = t7_outcome.get("delta_eco_clicks_28d") or 0
        if d_clicks >= 3:
            return "FUNNEL_WIN"
        d_dp = t7_outcome.get("delta_de_dp_pct") or 0
        if d_dp >= 5.0:
            return "INDEX_WIN"

    if (l1.get("creem_net_usd") or 0) > 0 or (l1.get("amazon_de_direct_orders_cumulative") or 0) > 0 or (l1.get("amazon_us_orders_180d") or 0) > 0:
        return "CASH_WIN"

    # 4. Daily funnel or distribution step forward with healthy rails
    if l4.get("gates_ok") is False:
        return "REGRESSION_LOSS"
    return "NEUTRAL_INSUFFICIENT"


def build_historical_episodes(
    okr_doc: dict[str, Any] | None,
    targets_doc: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    history = (okr_doc or {}).get("history") or []
    episodes: list[dict[str, Any]] = []
    for h in history:
        if not isinstance(h, dict) or not h.get("date"):
            continue
        day = str(h["date"])[:10]
        verify_fail = _safe_int(h.get("g4_verify_fail"))
        gates_ok = h.get("g4_gates_ok") if isinstance(h.get("g4_gates_ok"), bool) else None
        outcomes_t0 = {
            "L1_verified_revenue": {
                "creem_net_usd": _safe_float(h.get("g1_net_usd")),
                "creem_paid_orders": None,
                "buysomething_net_usd": _safe_float(h.get("g1_buysomething_usd")),
                "siteready_net_usd": None,
                "baipiaoji_net_usd": None,
                "amazon_de_net_eur_cumulative": _safe_float(h.get("g3_de_net_eur")),
                "amazon_de_direct_orders_cumulative": _safe_int(h.get("g3_de_direct_orders")),
                "amazon_us_orders_180d": _safe_int(h.get("g2_us_orders")),
            },
            "L2_denoised_buyer_funnel": {
                "sr_external_scans_7d": None,
                "sr_checkout_starts_7d": _safe_int(h.get("g1_checkout_starts_7d")),
                "sr_unlocks_7d": None,
                "bpj_card_drafts_7d": None,
                "bpj_badge_verified_7d": _safe_int(h.get("g1_badge_verified_7d")),
                "eco_affiliate_clicks_28d": _safe_int(h.get("g3_eco_clicks_28d")),
                "eco_dp_clicks_28d": None,
                "eco_search_fallback_clicks_28d": None,
                "tds_affiliate_clicks_28d": _safe_int(h.get("g2_tds_clicks_28d")),
            },
            "L3_distribution_and_index": {
                "eco_de_dp_coverage_pct": _safe_float(h.get("g3_de_dp_pct")),
                "tds_us_dp_coverage_pct": _safe_float(h.get("g2_us_dp_pct")),
                "eco_dp_click_share_pct": None,
                "enwg_20a_partner_configured": None,
            },
            "L4_reliability_and_quota": {
                "d1_yesterday_pct": _safe_float(h.get("g4_d1_yesterday_pct")),
                "d1_today_pace_pct": _safe_float(h.get("g4_d1_today_pace_pct")),
                "hard_bounce_rate_pct": None,
                "gates_ok": gates_ok,
                "all_rails_green": None,
                "zero_red_lines_breached": True if (verify_fail == 0 and gates_ok is True) else None,
            },
        }
        process = {
            "rainmaker": {
                "playbook_id": None,
                "bound_directive_mode": h.get("ic_directive_mode"),
                "golden_6h_threads": None,
                "active_48h_threads": None,
                "top_shot_engine": None,
            },
            "ic_supervisor": {
                "directive_id": None,
                "directive_mode": h.get("ic_directive_mode"),
                "cro_grade": None,
                "sre_only_commit_share_pct_24h": None,
                "daily_revenue_bearing_ship_verified_24h": None,
                "sre_cap_violated_24h": None,
                "any_red_line_breached": False if (verify_fail == 0 and gates_ok is True) else None,
                "threshold_tampering_suspected": None,
            },
            "morning_cro": {
                "non_bot_commits_24h": None,
                "revenue_bearing_commits_24h": None,
                "live_rails_healthy": None,
                "live_rails_total": None,
                "rail_alerts_count": None,
                "verify_pass": _safe_int(h.get("g4_verify_pass")),
                "verify_fail": verify_fail,
            },
        }
        episodes.append(
            {
                "schema_version": 1,
                "episode_id": f"ep-{day}",
                "date_utc": day,
                "recorded_at": str(h.get("at") or f"{day}T00:00:00Z"),
                "source_mode": "historical_backfill",
                "process": process,
                "outcomes_t0": outcomes_t0,
                "industry_gap_snapshot": compute_industry_gap_snapshot(outcomes_t0, targets_doc),
                "t7_outcome": None,
                "t14_outcome": None,
                "outcome_label": classify_episode_outcome(process, outcomes_t0, None),
            }
        )
    return episodes


def build_daily_live_episode(
    *,
    okr_doc: dict[str, Any] | None,
    cmo_doc: dict[str, Any] | None,
    playbook_doc: dict[str, Any] | None,
    directive_doc: dict[str, Any] | None,
    audit_doc: dict[str, Any] | None,
    combat_doc: dict[str, Any] | None,
    targets_doc: dict[str, Any] | None,
    date_utc: str | None = None,
) -> dict[str, Any]:
    now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    day = date_utc or str((okr_doc or {}).get("last_reconciled_at") or now_iso)[:10]

    goals = (okr_doc or {}).get("goals") or {}
    g1 = (goals.get("G1_b2b_net_usd") or {}).get("current") or {}
    g2 = (goals.get("G2_us_associates_keepalive") or {}).get("current") or {}
    g3 = (goals.get("G3_de_winter_cashflow") or {}).get("current") or {}
    g4 = (goals.get("G4_sre_free_tier_guard") or {}).get("current") or {}

    creem_summary = ((cmo_doc or {}).get("creem") or {}).get("summary") or {}
    by_part = creem_summary.get("byPartition") or {}
    sr_net = (
        float((by_part.get("siteready_core") or {}).get("netUsd") or 0.0)
        + float((by_part.get("siteready_eu_battery_dpp") or {}).get("netUsd") or 0.0)
    )
    bs_net = float((by_part.get("buysomething") or {}).get("netUsd") or 0.0)
    bpj_net = float((by_part.get("baipiaoji") or {}).get("netUsd") or 0.0)

    d1_cmo = (cmo_doc or {}).get("d1") or {}
    sr_web = d1_cmo.get("siteReadyWeb7d") or {}
    bpj_chk = d1_cmo.get("checkoutIntentAndOrders") or {}
    bpj_sub = d1_cmo.get("submitFunnel7d") or {}

    rail_health = (cmo_doc or {}).get("railHealth") or {}
    rails_map = rail_health.get("rails") or {}
    rail_alerts = rail_health.get("alerts") or []
    rails_total = len(rails_map)
    rails_healthy = sum(1 for v in rails_map.values() if v is True)

    g3_lead = g3.get("leading") or {}
    eco_dp_clicks = _safe_int(g3_lead.get("product_dp_clicks_28d"))
    eco_sf_clicks = _safe_int(g3_lead.get("search_fallback_clicks_28d"))
    eco_click_share = None
    if eco_dp_clicks is not None and eco_sf_clicks is not None and (eco_dp_clicks + eco_sf_clicks) > 0:
        eco_click_share = round(100.0 * eco_dp_clicks / (eco_dp_clicks + eco_sf_clicks), 2)

    gov = (audit_doc or {}).get("governance_and_funnels") or {}
    red_lines = gov.get("hard_veto_red_lines_audit") or {}
    rl_c = ((red_lines.get("red_lines") or {}).get("c_creem_checkout_or_email_bounce_gt_6pct")) or {}
    git_f = (audit_doc or {}).get("git_forensics") or {}
    sre_cap = git_f.get("cro_sre_cap_24h") or {}

    top_shot = (playbook_doc or {}).get("tomorrow_0700_cro_single_highest_odds_shot") or {}

    process = {
        "rainmaker": {
            "playbook_id": (playbook_doc or {}).get("playbook_id"),
            "bound_directive_mode": (playbook_doc or {}).get("bound_ic_directive_mode"),
            "golden_6h_threads": _safe_int((combat_doc or {}).get("golden_6h_count")),
            "active_48h_threads": _safe_int((combat_doc or {}).get("active_48h_count")),
            "top_shot_engine": top_shot.get("engine") or top_shot.get("target_site") or top_shot.get("priority"),
        },
        "ic_supervisor": {
            "directive_id": (directive_doc or {}).get("directive_id"),
            "directive_mode": (directive_doc or {}).get("directive_mode"),
            "cro_grade": (directive_doc or {}).get("cro_last_commit_grade"),
            "sre_only_commit_share_pct_24h": _safe_float(sre_cap.get("sre_only_commit_share_pct_24h")),
            "daily_revenue_bearing_ship_verified_24h": sre_cap.get("daily_revenue_bearing_ship_verified_24h"),
            "sre_cap_violated_24h": sre_cap.get("sre_cap_violated_24h"),
            "any_red_line_breached": red_lines.get("any_red_line_breached"),
            "threshold_tampering_suspected": git_f.get("suspected_threshold_tampering_72h"),
        },
        "morning_cro": {
            "non_bot_commits_24h": _safe_int(sre_cap.get("total_non_bot_commits_24h")),
            "revenue_bearing_commits_24h": len(sre_cap.get("revenue_bearing_commit_shas_24h") or []),
            "live_rails_healthy": rails_healthy if rails_total > 0 else None,
            "live_rails_total": rails_total if rails_total > 0 else None,
            "rail_alerts_count": len(rail_alerts) if rails_total > 0 else None,
            "verify_pass": _safe_int(g4.get("live_verify_pass")),
            "verify_fail": _safe_int(g4.get("live_verify_fail")),
        },
    }

    outcomes_t0 = {
        "L1_verified_revenue": {
            "creem_net_usd": _safe_float(creem_summary.get("verifiedNetUsd", g1.get("creem_verified_net_usd"))),
            "creem_paid_orders": _safe_int(creem_summary.get("verifiedPaidOrders", g1.get("creem_paid_orders"))),
            "buysomething_net_usd": round(bs_net, 2),
            "siteready_net_usd": round(sr_net, 2),
            "baipiaoji_net_usd": round(bpj_net, 2),
            "amazon_de_net_eur_cumulative": _safe_float(g3.get("net_commission_eur_cumulative")),
            "amazon_de_direct_orders_cumulative": _safe_int(g3.get("direct_orders_cumulative")),
            "amazon_us_orders_180d": _safe_int(g2.get("ordered_items_180d")),
        },
        "L2_denoised_buyer_funnel": {
            "sr_external_scans_7d": _safe_int(sr_web.get("externalScansOk")),
            "sr_checkout_starts_7d": _safe_int(sr_web.get("externalCheckoutStartsOk")),
            "sr_unlocks_7d": _safe_int(sr_web.get("externalUnlocksOk")),
            "bpj_card_drafts_7d": _safe_int(bpj_chk.get("bpjCardDraftsCreated")),
            "bpj_badge_verified_7d": _safe_int(bpj_sub.get("badgeVerifiedCount")),
            "eco_affiliate_clicks_28d": _safe_int(g3_lead.get("affiliate_click_28d")),
            "eco_dp_clicks_28d": eco_dp_clicks,
            "eco_search_fallback_clicks_28d": eco_sf_clicks,
            "tds_affiliate_clicks_28d": _safe_int((g2.get("leading") or {}).get("tds_affiliate_click_28d")),
        },
        "L3_distribution_and_index": {
            "eco_de_dp_coverage_pct": _safe_float(g3_lead.get("core_dp_coverage_pct")),
            "tds_us_dp_coverage_pct": _safe_float((g2.get("leading") or {}).get("us_dp_coverage_pct")),
            "eco_dp_click_share_pct": eco_click_share,
            "enwg_20a_partner_configured": bool(g3_lead.get("tariff_partner_url_configured")),
        },
        "L4_reliability_and_quota": {
            "d1_yesterday_pct": _safe_float(g4.get("d1_yesterday_pct")),
            "d1_today_pace_pct": _safe_float(g4.get("d1_today_pace_pct")),
            "hard_bounce_rate_pct": _safe_float(rl_c.get("hard_bounce_rate_pct")),
            "gates_ok": bool(g4.get("heartbeat_code_gates_ok")) if g4 else None,
            "all_rails_green": (rails_total > 0 and rails_healthy == rails_total and len(rail_alerts) == 0),
            "zero_red_lines_breached": (red_lines.get("any_red_line_breached") is False),
        },
    }

    return {
        "schema_version": 1,
        "episode_id": f"ep-{day}",
        "date_utc": day,
        "recorded_at": now_iso,
        "source_mode": "live_daily",
        "process": process,
        "outcomes_t0": outcomes_t0,
        "industry_gap_snapshot": compute_industry_gap_snapshot(outcomes_t0, targets_doc),
        "t7_outcome": None,
        "t14_outcome": None,
        "outcome_label": classify_episode_outcome(process, outcomes_t0, None),
    }


def backfill_lagged_outcomes(episodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Populate T+7d and T+14d lagged deltas across chronologically sorted episodes."""
    ordered = sorted(episodes, key=lambda e: str(e.get("date_utc") or ""))
    dated: list[tuple[dt.date, dict[str, Any]]] = [(_parse_date(e["date_utc"]), e) for e in ordered]

    def _delta(later: Any, earlier: Any) -> float | None:
        if isinstance(later, (int, float)) and isinstance(earlier, (int, float)):
            return round(float(later) - float(earlier), 4)
        return None

    def _resolve_horizon(base_date: dt.date, base_ep: dict[str, Any], days: int) -> dict[str, Any] | None:
        target = base_date + dt.timedelta(days=days)
        future = next((ep for d, ep in dated if d >= target), None)
        if future is None:
            return None
        b1 = (base_ep.get("outcomes_t0") or {}).get("L1_verified_revenue") or {}
        f1 = (future.get("outcomes_t0") or {}).get("L1_verified_revenue") or {}
        b2 = (base_ep.get("outcomes_t0") or {}).get("L2_denoised_buyer_funnel") or {}
        f2 = (future.get("outcomes_t0") or {}).get("L2_denoised_buyer_funnel") or {}
        b3 = (base_ep.get("outcomes_t0") or {}).get("L3_distribution_and_index") or {}
        f3 = (future.get("outcomes_t0") or {}).get("L3_distribution_and_index") or {}
        b4 = (base_ep.get("outcomes_t0") or {}).get("L4_reliability_and_quota") or {}
        f4 = (future.get("outcomes_t0") or {}).get("L4_reliability_and_quota") or {}
        return {
            "horizon_days": days,
            "resolved_on_date": future["date_utc"],
            "delta_creem_net_usd": _delta(f1.get("creem_net_usd"), b1.get("creem_net_usd")),
            "delta_amazon_de_eur": _delta(f1.get("amazon_de_net_eur_cumulative"), b1.get("amazon_de_net_eur_cumulative")),
            "delta_amazon_de_direct_orders": _delta(
                f1.get("amazon_de_direct_orders_cumulative"), b1.get("amazon_de_direct_orders_cumulative")
            ),
            "delta_amazon_us_orders": _delta(f1.get("amazon_us_orders_180d"), b1.get("amazon_us_orders_180d")),
            "delta_eco_clicks_28d": _delta(f2.get("eco_affiliate_clicks_28d"), b2.get("eco_affiliate_clicks_28d")),
            "delta_de_dp_pct": _delta(f3.get("eco_de_dp_coverage_pct"), b3.get("eco_de_dp_coverage_pct")),
            "delta_d1_yesterday_pct": _delta(f4.get("d1_yesterday_pct"), b4.get("d1_yesterday_pct")),
        }

    for d, ep in dated:
        ep["t7_outcome"] = _resolve_horizon(d, ep, 7)
        ep["t14_outcome"] = _resolve_horizon(d, ep, 14)
        ep["outcome_label"] = classify_episode_outcome(
            ep.get("process") or {}, ep.get("outcomes_t0") or {}, ep.get("t7_outcome")
        )
    return [ep for _, ep in dated]


def detect_casebook_candidates(
    episodes: list[dict[str, Any]],
    existing_case_ids: set[str],
) -> dict[str, Any]:
    """Flag episodes worthy of promotion into the internal casebook during weekly review."""
    candidates: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    for ep in episodes:
        ep_id = ep.get("episode_id", "")
        date_utc = ep.get("date_utc", "")
        ic = (ep.get("process") or {}).get("ic_supervisor") or {}
        cro = (ep.get("process") or {}).get("morning_cro") or {}
        l1 = (ep.get("outcomes_t0") or {}).get("L1_verified_revenue") or {}
        label = ep.get("outcome_label")

        triggers: list[tuple[str, str, str]] = []
        if (l1.get("creem_net_usd") or 0) > 0:
            triggers.append(("FIRST_DOLLAR_WIN", "CASH_WIN", f"Creem verified net USD reached ${l1['creem_net_usd']}"))
        if (l1.get("amazon_de_direct_orders_cumulative") or 0) > 0:
            triggers.append(("DE_DIRECT_BREAKTHROUGH", "CASH_WIN", f"Amazon DE direct orders reached {l1['amazon_de_direct_orders_cumulative']}"))
        if (l1.get("amazon_us_orders_180d") or 0) > 0:
            triggers.append(("US_KEEPALIVE_PROGRESS", "CASH_WIN", f"Amazon US 180d orders reached {l1['amazon_us_orders_180d']}"))
        if ic.get("sre_cap_violated_24h") is True or ic.get("cro_grade") in ("C", "D"):
            triggers.append(("GOVERNANCE_GRADE_ALERT", "GOVERNANCE_ANTIPATTERN", f"IC graded CRO {ic.get('cro_grade')} or SRE cap violated"))
        if ic.get("any_red_line_breached") is True:
            triggers.append(("RED_LINE_BREACH", "SILENT_FAILURE", "Hard VETO red line breached"))
        if isinstance(cro.get("rail_alerts_count"), int) and cro["rail_alerts_count"] > 0:
            triggers.append(("RAIL_ALERT", "SILENT_FAILURE", f"CMO monitor raised {cro['rail_alerts_count']} live rail alert(s)"))
        if label == "SRE_DRIFT" and ic.get("directive_mode") == "SAMPLE_LOCK_HOLD":
            triggers.append(("GLOBAL_FREEZE_REGRESSION", "GOVERNANCE_ANTIPATTERN", "SAMPLE_LOCK_HOLD global freeze observed"))

        for code, suggested_archetype, summary in triggers:
            key = f"{date_utc}:{code}"
            if key in seen_keys:
                continue
            seen_keys.add(key)
            candidates.append(
                {
                    "candidate_id": f"CAND-{date_utc}-{code}",
                    "episode_id": ep_id,
                    "date_utc": date_utc,
                    "trigger_code": code,
                    "suggested_archetype": suggested_archetype,
                    "summary": summary,
                    "status": "pending_weekly_review",
                }
            )
    return {
        "schema_version": 1,
        "generated_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "existing_casebook_count": len(existing_case_ids),
        "candidates": candidates,
    }


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    out: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s:
            continue
        out.append(json.loads(s))
    return out


def _write_jsonl_atomic(path: Path, rows: list[dict[str, Any]], label: str) -> None:
    text = "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows) + ("\n" if rows else "")
    _assert_zero_pii(text, label)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _write_json_atomic(path: Path, doc: dict[str, Any], label: str) -> None:
    text = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
    _assert_zero_pii(text, label)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def upsert_episodes(existing: list[dict[str, Any]], incoming: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_date: dict[str, dict[str, Any]] = {}
    for ep in existing:
        if ep.get("date_utc"):
            by_date[str(ep["date_utc"])[:10]] = ep
    for ep in incoming:
        day = str(ep["date_utc"])[:10]
        prev = by_date.get(day)
        # Never overwrite a live_daily record with a sparser historical_backfill record
        if prev and prev.get("source_mode") == "live_daily" and ep.get("source_mode") == "historical_backfill":
            continue
        by_date[day] = ep
    return backfill_lagged_outcomes(list(by_date.values()))


def run_selftest() -> int:
    # 1. Verify T+7d / T+14d lag backfill and CASH_WIN labeling
    targets = _read_json(INDUSTRY_TARGETS_PATH) or {}
    okr_sample = {
        "history": [
            {
                "date": "2026-12-01",
                "at": "2026-12-01T22:00:00Z",
                "ic_directive_mode": "REVENUE_FIRST_CONVERSION_UNLOCK",
                "g1_net_usd": 0.0,
                "g2_us_orders": 0,
                "g3_de_net_eur": 10.0,
                "g3_de_direct_orders": 0,
                "g3_eco_clicks_28d": 10,
                "g3_de_dp_pct": 60.0,
                "g4_verify_pass": 77,
                "g4_verify_fail": 0,
                "g4_d1_yesterday_pct": 40.0,
                "g4_gates_ok": True,
            },
            {
                "date": "2026-12-08",
                "at": "2026-12-08T22:00:00Z",
                "ic_directive_mode": "REVENUE_FIRST_CONVERSION_UNLOCK",
                "g1_net_usd": 79.0,
                "g2_us_orders": 1,
                "g3_de_net_eur": 25.5,
                "g3_de_direct_orders": 1,
                "g3_eco_clicks_28d": 18,
                "g3_de_dp_pct": 78.4,
                "g4_verify_pass": 77,
                "g4_verify_fail": 0,
                "g4_d1_yesterday_pct": 24.4,
                "g4_gates_ok": True,
            },
            {
                "date": "2026-12-15",
                "at": "2026-12-15T22:00:00Z",
                "ic_directive_mode": "REVENUE_FIRST_CONVERSION_UNLOCK",
                "g1_net_usd": 79.0,
                "g2_us_orders": 2,
                "g3_de_net_eur": 30.83,
                "g3_de_direct_orders": 2,
                "g3_eco_clicks_28d": 22,
                "g3_de_dp_pct": 80.0,
                "g4_verify_pass": 77,
                "g4_verify_fail": 0,
                "g4_d1_yesterday_pct": 22.0,
                "g4_gates_ok": True,
            },
        ]
    }
    eps = upsert_episodes([], build_historical_episodes(okr_sample, targets))
    assert len(eps) == 3, f"expected 3 episodes, got {len(eps)}"
    assert eps[0]["t7_outcome"] is not None and eps[0]["t7_outcome"]["delta_creem_net_usd"] == 79.0
    assert eps[0]["t14_outcome"] is not None and eps[0]["t14_outcome"]["delta_amazon_de_direct_orders"] == 2.0
    assert eps[0]["outcome_label"] == "CASH_WIN", f"expected CASH_WIN, got {eps[0]['outcome_label']}"
    assert eps[0]["outcomes_t0"]["L1_verified_revenue"]["creem_paid_orders"] is None, "unrecorded historical field must stay null"

    # 2. Idempotency check
    eps_again = upsert_episodes(eps, build_historical_episodes(okr_sample, targets))
    assert len(eps_again) == 3, "idempotent upsert must not duplicate dates"

    # 3. Bet projection & root-cause taxonomy
    sample_bets = {
        "bets": [
            {"id": "b1", "site": "getecoback", "status": "won", "metric": "Amazon DE orders", "threshold": ">=1", "reading": "hit"},
            {"id": "b2", "site": "baipiaoji", "status": "lost", "metric": "submit ctr", "threshold": ">=5%", "reading": "机器人 920 spam bot"},
            {"id": "b3", "site": "siteready", "status": "insufficient", "metric": "GSC index", "threshold": ">=5", "reading": "0 pv 没人来"},
        ]
    }
    projected = project_bet_outcomes(sample_bets)
    assert projected[0]["engine"] == "E1_getecoback" and projected[0]["evidence_tier"] == "L1_REVENUE"
    assert projected[1]["root_cause_tag"] == "BOT_POLLUTION"
    assert projected[2]["engine"] == "E2_siteready" and projected[2]["root_cause_tag"] == "LOW_DISTRIBUTION"

    # 4. Candidate detector catches first dollar & SRE drift
    cands = detect_casebook_candidates(eps, set())
    codes = {c["trigger_code"] for c in cands["candidates"]}
    assert "FIRST_DOLLAR_WIN" in codes and "DE_DIRECT_BREAKTHROUGH" in codes

    # 5. Zero-PII guard blocks real email & secrets
    with tempfile.TemporaryDirectory() as td:
        bad_path = Path(td) / "bad.jsonl"
        blocked = False
        try:
            _write_jsonl_atomic(bad_path, [{"note": "founder@realcompany-example.de"}], "selftest")
        except ValueError:
            blocked = True
        assert blocked, "zero-PII guard failed to block personal email"

    print("ok: opc_eval_record selftest passed (lag backfill, idempotency, bet taxonomy, candidates, zero-PII)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="OPC Tri-Cameral Outcomes Dataset Recorder")
    ap.add_argument("--selftest", action="store_true", help="Run internal unit tests")
    ap.add_argument("--backfill-history", action="store_true", help="Backfill episodes from opc-okr-ledger history & bets")
    ap.add_argument("--record-daily", action="store_true", help="Upsert today's live episode, bets projection, and candidates")
    args = ap.parse_args()

    if args.selftest:
        return run_selftest()

    if not args.backfill_history and not args.record_daily:
        ap.print_help()
        return 1

    targets_doc = _read_json(INDUSTRY_TARGETS_PATH)
    okr_doc = _read_json(DATA_DIR / "opc-okr-ledger.json")
    bets_doc = _read_json(DATA_DIR / "fleet-bets.json")
    cmo_doc = _read_json(DATA_DIR / "cmo-monitor" / "latest.json")
    playbook_doc = _read_json(DATA_DIR / "opc-founder-playbook.json")
    directive_doc = _read_json(DATA_DIR / "opc-ic-directive.json")
    audit_doc = _read_json(DATA_DIR / "opc-ic-audit-input.json")
    combat_doc = _read_json(DATA_DIR / "community-combat-digest.json")

    episodes = _load_jsonl(EPISODES_PATH)
    incoming: list[dict[str, Any]] = []
    if args.backfill_history:
        incoming.extend(build_historical_episodes(okr_doc, targets_doc))
    if args.record_daily:
        incoming.append(
            build_daily_live_episode(
                okr_doc=okr_doc,
                cmo_doc=cmo_doc,
                playbook_doc=playbook_doc,
                directive_doc=directive_doc,
                audit_doc=audit_doc,
                combat_doc=combat_doc,
                targets_doc=targets_doc,
            )
        )

    merged_episodes = upsert_episodes(episodes, incoming)
    _write_jsonl_atomic(EPISODES_PATH, merged_episodes, "episodes.jsonl")

    bet_rows = project_bet_outcomes(bets_doc)
    _write_jsonl_atomic(BET_OUTCOMES_PATH, bet_rows, "bet-outcomes.jsonl")

    cb_doc = load_casebook_index()
    existing_ids = {str(c.get("case_id")) for c in (cb_doc.get("cases") or []) if isinstance(c, dict)}
    candidates_doc = detect_casebook_candidates(merged_episodes, existing_ids)
    _write_json_atomic(CANDIDATES_PATH, candidates_doc, "candidates.json")

    summary = {
        "ok": True,
        "episodes_count": len(merged_episodes),
        "latest_episode_id": merged_episodes[-1]["episode_id"] if merged_episodes else None,
        "t7_resolved_count": sum(1 for e in merged_episodes if e.get("t7_outcome") is not None),
        "bet_outcomes_count": len(bet_rows),
        "candidates_count": len(candidates_doc["candidates"]),
    }
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
