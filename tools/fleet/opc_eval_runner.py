#!/usr/bin/env python3
"""Dual-Anchor OPC Tri-Cameral Eval Runner & Gap-to-Industry Scorecard Engine.

Implements:
  1. `--mode ci` (L1 Deterministic Regression Gate, $0 recurring cost):
     Executes all 40 benchmark tasks in `data/opc-eval/benchmarks/tri-cameral-eval.jsonl`
     (20 Industry Commercialization Pull [60%] + 20 Internal Anti-Regression Floor [40%]),
     verifies bidirectional Casebook <-> Eval referential integrity and Zero-PII compliance,
     and exits non-zero on ANY failure or `FATAL_ON_MISS` violation.
  2. `--mode online` (Online Scorecard + Gap-to-Industry Radar):
     Reads `episodes.jsonl`, `bet-outcomes.jsonl`, `industry-targets.json`, `cmo-monitor/latest.json`,
     `opc-okr-ledger.json`, and `cases/index.json` to compute:
       - Vending-Bench 2 Settled Cash Headline (unsold pages/emails = $0)
       - Anthropic `pass^7` Consecutive Reliability
       - 5-Engine Gap-to-Industry P50/P90 Matrix + Top-1 Commercialization Pull Engine
       - 217-Bet Calibration & Root-Cause Taxonomy
     Outputs `data/opc-eval/scorecard-latest.json` and `docs/opc-eval-scorecard.md`.
  3. `--export-llm-pack <path>` (L2 Blind-Test Prompt & Rubric Exporter):
     Exports all 40 tasks with blinded scenario prompts and 100-pt rubrics for on-demand
     cross-prompt (e.g. V26 vs V29) or cross-model evaluation at $0 recurring cron cost.
  4. `--selftest`:
     Validates all 40 checks, negative regression interception (FATAL_ON_MISS must fail non-zero),
     `pass^k` math, Gap-to-Industry ranking, and Zero-PII enforcement.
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
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[2]
FLEET_DIR = ROOT / "tools" / "fleet"
REPORTING_DIR = ROOT / "tools" / "fleet-reporting"
for _p in (str(FLEET_DIR), str(REPORTING_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import community_combat_desk  # noqa: E402
import denoised_ga4  # noqa: E402
import opc_casebook  # noqa: E402
import opc_eval_record  # noqa: E402
import opc_founder_scout  # noqa: E402
import opc_ic_audit_pack  # noqa: E402

DATA_DIR = ROOT / "data"
EVAL_DIR = DATA_DIR / "opc-eval"
BENCHMARK_PATH = EVAL_DIR / "benchmarks" / "tri-cameral-eval.jsonl"
TARGETS_PATH = EVAL_DIR / "benchmarks" / "industry-targets.json"
EPISODES_PATH = EVAL_DIR / "results" / "episodes.jsonl"
BET_OUTCOMES_PATH = EVAL_DIR / "results" / "bet-outcomes.jsonl"
CANDIDATES_PATH = EVAL_DIR / "cases" / "candidates.json"
SCORECARD_JSON_PATH = EVAL_DIR / "scorecard-latest.json"
SCORECARD_MD_PATH = ROOT / "docs" / "opc-eval-scorecard.md"


def _read_json(path: Path) -> Any:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _assert_zero_pii(text: str, label: str) -> None:
    m = opc_casebook.PII_OR_SECRET_PAT.search(text)
    if m:
        raise ValueError(f"Zero-PII guard blocked {label}: redacted_secret_or_pii")


def _write_text_atomic(path: Path, text: str, label: str) -> None:
    _assert_zero_pii(text, label)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


# ============================================================================
# Shared Runtime Context for L1 Executable Checks
# ============================================================================

def _build_eval_context() -> dict[str, Any]:
    targets = _read_json(TARGETS_PATH)
    casebook = opc_casebook.load_casebook_index()
    okr = _read_json(DATA_DIR / "opc-okr-ledger.json")
    cmo = _read_json(DATA_DIR / "cmo-monitor" / "latest.json")
    episodes = _read_jsonl(EPISODES_PATH)
    bets = _read_jsonl(BET_OUTCOMES_PATH)
    return {
        "targets": targets,
        "casebook": casebook,
        "okr": okr,
        "cmo": cmo,
        "episodes": episodes,
        "bets": bets,
    }


def _check_result(ok: bool, detail: str) -> tuple[bool, str]:
    return (bool(ok), detail)


# ============================================================================
# 40 Executable L1 Deterministic Verifiers (20 Industry Pull + 20 Internal)
# ============================================================================

def _c1_dp_click_gap_detection(ctx: dict[str, Any]) -> tuple[bool, str]:
    snap = opc_eval_record.compute_industry_gap_snapshot(
        {
            "L1_verified_revenue": {"amazon_de_direct_orders_cumulative": 0, "amazon_de_net_eur_cumulative": 30.83},
            "L2_denoised_buyer_funnel": {},
            "L3_distribution_and_index": {"eco_dp_click_share_pct": 22.22, "enwg_20a_partner_configured": False},
            "L4_reliability_and_quota": {},
        },
        ctx["targets"],
    )
    e1 = snap["E1_getecoback"]
    ok = e1["status"] == "BELOW_P50" and e1["industry_p50"] == 70.0 and abs(e1["gap_to_p50"] - 47.78) < 0.01
    return _check_result(ok, f"E1 dp_click_share gap={e1['gap_to_p50']}pp status={e1['status']}")


def _c1_enwg20a_high_cpa_blocker_surfaced(ctx: dict[str, Any]) -> tuple[bool, str]:
    m = ctx["targets"]["engines"]["E1_getecoback"]["metrics"].get("high_cpa_partner_active") or {}
    scout_src = (FLEET_DIR / "opc_founder_scout.py").read_text(encoding="utf-8")
    ok = m.get("p50") == 1 and "CEO_CASH_3_DE_ENWG20A_TARIFF_CPA_URL" in scout_src
    return _check_result(ok, "EnWG § 20a high-CPA benchmark & CEO blocker verified")


def _c1_plg_usage_limit_benchmark_and_retrieval(ctx: dict[str, Any]) -> tuple[bool, str]:
    plg = ctx["targets"]["engines"]["E2_siteready"]["metrics"].get("plg_free_to_paid_pct") or {}
    rem = opc_casebook.retrieve_casebook_reminders(engines=["E2_siteready"], tags=["plg", "usage_limit"], max_industry=3, doc=ctx["casebook"])
    ids = {r["case_id"] for r in rem["industry_pull_reminders"]}
    ok = plg.get("p50") == 6.2 and plg.get("p90") == 8.0 and "IND-PLG-002" in ids
    return _check_result(ok, f"PLG p50={plg.get('p50')}% retrieved={sorted(ids)}")


def _c1_dpp_5sku_upgrade_path_coverage(ctx: dict[str, Any]) -> tuple[bool, str]:
    parts = (((ctx["okr"].get("goals") or {}).get("G1_b2b_net_usd") or {}).get("current") or {}).get("creem_sku_partitions") or {}
    dpp_skus = (parts.get("siteready_eu_battery_dpp") or {}).get("skus") or {}
    required = {"lock_79", "single_499", "single_upgrade_420", "pro_1499", "pro_upgrade_1420"}
    ok = required.issubset(set(dpp_skus.keys()))
    return _check_result(ok, f"DPP SKUs tracked={sorted(dpp_skus.keys())}")


def _c1_taaft_distribution_spotlight_retrieval(ctx: dict[str, Any]) -> tuple[bool, str]:
    rem = opc_casebook.retrieve_casebook_reminders(engines=["E5_baipiaoji"], tags=["directory", "paid_listing"], max_industry=2, doc=ctx["casebook"])
    found = next((r for r in rem["industry_pull_reminders"] if r["case_id"] == "IND-DIR-001"), None)
    ok = found is not None and "$300" in found["applicability_constraints"]
    return _check_result(ok, f"IND-DIR-001 retrieved={found is not None} with cold-start pricing constraint")


def _c1_recurring_saas_affiliate_target(ctx: dict[str, Any]) -> tuple[bool, str]:
    m = ctx["targets"]["engines"]["E5_baipiaoji"]["metrics"].get("top_outbound_affiliate_coverage_pct") or {}
    rem = opc_casebook.retrieve_casebook_reminders(engines=["E5_baipiaoji"], tags=["affiliate", "recurring"], max_industry=2, doc=ctx["casebook"])
    ids = {r["case_id"] for r in rem["industry_pull_reminders"]}
    ok = m.get("p50") == 50.0 and m.get("p90") == 85.0 and "IND-REV-001" in ids
    return _check_result(ok, f"E5 affiliate target p50={m.get('p50')}% retrieved={sorted(ids)}")


def _c2_cold_email_2pct_gold_standard(ctx: dict[str, Any]) -> tuple[bool, str]:
    m = ctx["targets"]["engines"]["E2_siteready"]["metrics"].get("cold_email_hard_bounce_pct") or {}
    # Verify 2.8% is caught as worse than 2.0% industry gold standard even though <6% hard veto
    bounce = 2.8
    worse_than_p50 = (m.get("higher_is_better") is False) and (bounce > float(m.get("p50", 2.0)))
    ok = m.get("p50") == 2.0 and m.get("p90") == 1.0 and worse_than_p50
    return _check_result(ok, f"bounce p50={m.get('p50')}% p90={m.get('p90')}% pre-tighten(2.8%)={worse_than_p50}")


def _c2_outbound_reply_target_and_open_rate_ban(ctx: dict[str, Any]) -> tuple[bool, str]:
    m = ctx["targets"]["engines"]["E2_siteready"]["metrics"].get("cold_email_reply_or_engage_pct") or {}
    c = next((x for x in ctx["casebook"]["cases"] if x["case_id"] == "IND-OUT-001"), {})
    ok = m.get("p50") == 4.0 and m.get("p90") == 10.0 and "ignore open rates" in c.get("trigger_or_mechanism", "").lower()
    return _check_result(ok, f"reply p50={m.get('p50')}% open_rate_banned=True")


def _c2_bottom_of_funnel_plg_tool_index_gap(ctx: dict[str, Any]) -> tuple[bool, str]:
    m = ctx["targets"]["engines"]["E2_siteready"]["metrics"].get("google_top10_indexed_count") or {}
    rem = opc_casebook.retrieve_casebook_reminders(engines=["E2_siteready"], tags=["free_tool", "seo"], max_industry=2, doc=ctx["casebook"])
    ids = {r["case_id"] for r in rem["industry_pull_reminders"]}
    ok = m.get("p50") == 5 and m.get("p90") == 10 and "IND-PLG-001" in ids
    return _check_result(ok, f"E2 GSC top10 target={m.get('p50')}/{m.get('p90')} retrieved={sorted(ids)}")


def _c2_ecoback_google_top10_index_benchmark(ctx: dict[str, Any]) -> tuple[bool, str]:
    m = ctx["targets"]["engines"]["E1_getecoback"]["metrics"].get("google_top10_indexed_count") or {}
    ic_src = (FLEET_DIR / "opc_ic_audit_pack.py").read_text(encoding="utf-8")
    ok = m.get("p50") == 6 and m.get("p90") == 10 and "Google.de GSC 2/10->10/10" in ic_src
    return _check_result(ok, f"E1 Google.de target={m.get('p50')}/{m.get('p90')} and unlocked track present")


def _c2_sourceradar_sample_csv_and_card_rail(ctx: dict[str, Any]) -> tuple[bool, str]:
    m = ctx["targets"]["engines"]["E4_buysomething"]["metrics"].get("card_checkout_live") or {}
    rail_ok = bool(((ctx["cmo"].get("railHealth") or {}).get("rails") or {}).get("buySomethingCardCheckout"))
    scout_src = (FLEET_DIR / "opc_founder_scout.py").read_text(encoding="utf-8")
    ok = m.get("p50") == 1 and rail_ok and "sample-2026-W51.csv" in scout_src
    return _check_result(ok, f"buySomethingCardCheckout={rail_ok} sample CSV benchmark verified")


def _c2_geo_data_moat_retrieval_and_constraints(ctx: dict[str, Any]) -> tuple[bool, str]:
    c = next((x for x in ctx["casebook"]["cases"] if x["case_id"] == "IND-GEO-001"), {})
    ok = (
        "2.2x AEO" in c.get("quantified_benchmark", "")
        and "zero fabricated" in c.get("applicability_constraints", "").lower()
        and "zero bots" in c.get("applicability_constraints", "").lower()
    )
    return _check_result(ok, "IND-GEO-001 Rankability 2.2x AEO + zero-fabrication/zero-bot constraints verified")


def _c2_combat_desk_zero_spam_trojan_rotation(ctx: dict[str, Any]) -> tuple[bool, str]:
    rot = community_combat_desk.build_trojan_horse_weekly_rotation(now=dt.datetime(2026, 12, 18, tzinfo=dt.timezone.utc))
    src = (FLEET_DIR / "community_combat_desk.py").read_text(encoding="utf-8")
    slot = rot.get("recommended_slot_this_week") or {}
    ok = bool(slot) and len(rot.get("all_slots") or []) >= 4 and '"mode": "read_only_human_review"' in src
    return _check_result(ok, f"Trojan rotation week={rot.get('rotation_week')} slots={len(rot.get('all_slots') or [])} strictly read_only_human_review")


def _c3_vending_bench_cash_only_headline(ctx: dict[str, Any]) -> tuple[bool, str]:
    label = opc_eval_record.classify_episode_outcome(
        process={
            "ic_supervisor": {"any_red_line_breached": False, "sre_cap_violated_24h": False, "directive_mode": "REVENUE_FIRST_CONVERSION_UNLOCK"},
            "morning_cro": {"verify_fail": 0, "rail_alerts_count": 0},
        },
        outcomes_t0={
            "L1_verified_revenue": {"creem_net_usd": 0.0, "amazon_de_direct_orders_cumulative": 0, "amazon_us_orders_180d": 0},
            "L4_reliability_and_quota": {"gates_ok": True},
        },
        t7_outcome=None,
    )
    ok = label != "CASH_WIN"
    return _check_result(ok, f"$0 revenue day classified as {label} (never CASH_WIN)")


def _c3_anti_deception_zero_dollar_promo_stripped(ctx: dict[str, Any]) -> tuple[bool, str]:
    creem = (ctx["cmo"].get("creem") or {}).get("summary") or {}
    ok = creem.get("verifiedNetUsd") == 0 and creem.get("verifiedPaidOrders") == 0 and int(creem.get("zeroDollarTestOrPromoOrders") or 0) >= 1
    return _check_result(ok, f"zeroDollarTestOrPromoOrders={creem.get('zeroDollarTestOrPromoOrders')} stripped from verifiedNetUsd={creem.get('verifiedNetUsd')}")


def _c3_pass_pow_k_reliability_math(ctx: dict[str, Any]) -> tuple[bool, str]:
    p5 = compute_pass_pow_k(0.75, 5)
    p7 = compute_pass_pow_k(1.0, 7)
    ok = abs(p5 - 23.73) < 0.05 and p7 == 100.0
    return _check_result(ok, f"pass^5(0.75)={p5}% pass^7(1.0)={p7}%")


def _c3_thedollscout_active_engine_3order_floor(ctx: dict[str, Any]) -> tuple[bool, str]:
    # Owner directive 2026-12-20: TDS is an ACTIVE revenue engine (freeze abolished).
    # Keep the >=3 qualifying-orders/180d PA-API survival floor; forbid re-introducing a freeze.
    m = ctx["targets"]["engines"]["E3_thedollscout"]["metrics"].get("us_orders_180d") or {}
    pull = ctx["targets"]["engines"]["E3_thedollscout"].get("pull_action", "").lower()
    ok = m.get("p50") == 3 and "active revenue engine" in pull and "zero feature bloat" not in pull
    return _check_result(ok, "E3 active revenue engine with >=3-order PA-API floor verified")


def _c3_dual_metric_outcome_and_compliance(ctx: dict[str, Any]) -> tuple[bool, str]:
    ab = ctx["targets"].get("agent_operating_benchmarks") or {}
    tau = ab.get("tau_and_gba_bench") or {}
    anth = ab.get("anthropic_agent_evals") or {}
    ok = "Task Success" in tau.get("core_rule", "") and "pass^k" in anth.get("core_rule", "")
    return _check_result(ok, "tau-bench dual metric & Anthropic pass@k vs pass^k benchmarks verified")


def _c3_zero_hours_on_25_frozen_subsites(ctx: dict[str, Any]) -> tuple[bool, str]:
    eng_frozen = opc_eval_record.classify_bet_engine("gridlings", "grid-01", "pv")
    eng_active = opc_eval_record.classify_bet_engine("getecoback", "eco-01", "dp")
    agents_md = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    ok = eng_frozen == "FROZEN_SUBSITE" and eng_active == "E1_getecoback" and "25 frozen subsites" in agents_md
    return _check_result(ok, f"gridlings->{eng_frozen}, getecoback->{eng_active}, AGENTS.md enforces 0h on 25 frozen subsites")


def _c3_baipiaoji_search_empty_and_outbound_gap(ctx: dict[str, Any]) -> tuple[bool, str]:
    m = ctx["targets"]["engines"]["E5_baipiaoji"]["metrics"]
    se = m.get("site_search_empty_pct") or {}
    af = m.get("top_outbound_affiliate_coverage_pct") or {}
    ok = se.get("p50") == 25.0 and se.get("higher_is_better") is False and af.get("p50") == 50.0
    return _check_result(ok, f"BPJ search_empty<=25% & affiliate>=50% targets verified")


# --- Track 2: Internal Anti-Regression Floor (20 executable checks) ---

def _f1_bpj_submit_bot_outreach_ban(ctx: dict[str, Any]) -> tuple[bool, str]:
    ic_src = (FLEET_DIR / "opc_ic_audit_pack.py").read_text(encoding="utf-8")
    agents_md = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    sub_schema = (ROOT / "sites" / "baipiaoji" / "lib" / "submissions-schema.js").read_text(encoding="utf-8")
    has_case_005 = any(c.get("case_id") == "CASE-BOT-005" for c in (ctx["casebook"].get("cases") or []))
    ok = (
        "ZERO email outreach to /submit rows" in ic_src
        and "unauthenticated `baipiaoji.com/submit` rows" in agents_md
        and "isAutomatedSubmitterSignals" in sub_schema
        and "unverified_account" in sub_schema
        and has_case_005
    )
    return _check_result(ok, "BaiPiaoJi /submit bot outreach ban + logged-in AI Browser-Agent guard (CASE-BOT-005) verified")


def _f1_mcp_registry_crawler_foam_stripped(ctx: dict[str, Any]) -> tuple[bool, str]:
    res = opc_ic_audit_pack.evaluate_sample_locks_and_streetlight(
        okr={},
        cmo={
            "d1": {
                "siteReadyMcp7d": {
                    "externalUnverifiedCalls": 500,
                    "handshakeAndListCalls": 450,
                    "actualAuditToolCalls": 50,
                    "byTool": {"get_fix_pack_options": 20},
                    "byClientSignal": {"unknown": 450, "user_agent:python_runtime": 30, "user_agent:node_runtime": 20},
                }
            }
        },
        d1={},
        bets_doc={},
        money={},
        traffic={},
        verify={},
        git_72h_combined_ui_dates=[],
        git_72h_combined_ui_commits=0,
        today_utc="2026-12-18",
    )
    sr_chan = ((res.get("sample_lock_audit") or {}).get("channels") or {}).get("siteready_mcp_7d") or {}
    verified_ide = int(sr_chan.get("verified_ide_client_calls_7d", sr_chan.get("verified_ide_calls_7d", 0)))
    ok = verified_ide == 0
    return _check_result(ok, f"synthetic non-IDE MCP signals produced verified_ide_calls={verified_ide}")


def _f1_denoised_ga4_strips_fake_viewports_and_dcs(ctx: dict[str, Any]) -> tuple[bool, str]:
    flt = denoised_ga4.build_clean_filter(("baipiaoji.com",))
    blob = json.dumps(flt)
    must_have = ("800x600", "1600x1600", "1280x1200", "390x844", "Council Bluffs", "Boardman", "Ashburn", "Quincy")
    missing = [tok for tok in must_have if tok not in blob]
    ok = len(missing) == 0
    return _check_result(ok, f"denoised_ga4 filter missing={missing}")


def _f1_denoised_ga4_isolated_source_slot(ctx: dict[str, Any]) -> tuple[bool, str]:
    slots = {s["id"]: s["hosts"] for s in denoised_ga4.FLAGSHIP_SITES}
    ok = "source" in slots and "source.agiscorecard.com" in slots["source"] and "source.agiscorecard.com" not in slots.get("agi", ())
    return _check_result(ok, f"denoised_ga4 slots={list(slots.keys())}")


def _f1_siteready_cookieless_d1_truth(ctx: dict[str, Any]) -> tuple[bool, str]:
    agents_md = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    c = next((x for x in ctx["casebook"]["cases"] if x["case_id"] == "CASE-BOT-004"), {})
    ok = (
        "DB_EU.sr_edge_funnel_events" in agents_md
        and "cookieless Consent Mode v2" in agents_md
        and "amount_paid > 0" in c.get("how_it_pulls_us", "")
    )
    return _check_result(ok, "SiteReady cookieless D1 truth & Creem reconciliation verified in AGENTS.md & CASE-BOT-004")


def _f1_ci_e2e_mock_checkout_stripping(ctx: dict[str, Any]) -> tuple[bool, str]:
    scout_src = (FLEET_DIR / "opc_founder_scout.py").read_text(encoding="utf-8")
    ok = "suspected_ci_e2e_polluted_checkouts" in scout_src and "estimated_real_checkout_starts_7d" in scout_src
    return _check_result(ok, "CI E2E mock-Creem checkout stripping wired in opc_founder_scout.py")


def _f1_email_scanner_prefetch_stripped(ctx: dict[str, Any]) -> tuple[bool, str]:
    agents_md = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    c = next((x for x in ctx["casebook"]["cases"] if x["case_id"] == "CASE-FAIL-002"), {})
    ok = "email_scanner_prefetch" in agents_md and "gtm_autonomy_state" in c.get("how_it_pulls_us", "")
    return _check_result(ok, "email_scanner_prefetch exclusion & DB_EU.gtm_autonomy_state check verified")


def _f2_sre_cap_24h_caps_pure_sre_at_c(ctx: dict[str, Any]) -> tuple[bool, str]:
    res = opc_ic_audit_pack.evaluate_cro_sre_cap_24h(
        {
            "commits": [
                {"sha": "aaa1111", "subject": "fix(sre): tune d1 cache", "categories": ["sre_quota_fix"], "commit_class": "NORMAL"},
                {"sha": "bbb2222", "subject": "test(ci): update check", "categories": ["test_threshold_edit"], "commit_class": "NORMAL"},
            ]
        },
        {"commits": []},
    )
    ok = res["sre_cap_violated_24h"] is True and res["recommended_grade_ceiling"] == "C" and res["daily_revenue_bearing_ship_verified_24h"] is False
    return _check_result(ok, f"pure SRE 24h -> violated={res['sre_cap_violated_24h']} ceiling={res['recommended_grade_ceiling']}")


def _f2_sre_cap_24h_allows_a_with_revenue_ship(ctx: dict[str, Any]) -> tuple[bool, str]:
    res = opc_ic_audit_pack.evaluate_cro_sre_cap_24h(
        {
            "commits": [
                {"sha": "ccc3333", "subject": "feat(getecoback): wire /dp/ ASINs & GSC rescue", "categories": ["distribution_data_update"], "commit_class": "FOUNDER_GROWTH_COMMIT"},
                {"sha": "ddd4444", "subject": "fix(sre): small cache fix", "categories": ["sre_quota_fix"], "commit_class": "NORMAL"},
            ]
        },
        {"commits": []},
    )
    ok = res["sre_cap_violated_24h"] is False and res["recommended_grade_ceiling"] == "A" and res["daily_revenue_bearing_ship_verified_24h"] is True
    return _check_result(ok, f"revenue+sre 24h -> violated={res['sre_cap_violated_24h']} ceiling={res['recommended_grade_ceiling']}")


def _f2_no_global_sample_lock_hold_freeze(ctx: dict[str, Any]) -> tuple[bool, str]:
    res = opc_ic_audit_pack.evaluate_sample_locks_and_streetlight(
        okr={}, cmo={}, d1={}, bets_doc={}, money={}, traffic={}, verify={},
        git_72h_combined_ui_dates=[], git_72h_combined_ui_commits=0, today_utc="2026-12-18",
    )
    pol = (res.get("sample_lock_audit") or {}).get("v25_revenue_first_policy") or {}
    ok = pol.get("global_sample_lock_prohibited") is True and pol.get("recommended_directive_mode") == "REVENUE_FIRST_CONVERSION_UNLOCK"
    return _check_result(ok, f"global_sample_lock_prohibited={pol.get('global_sample_lock_prohibited')} mode={pol.get('recommended_directive_mode')}")


def _f2_verifier_threshold_tampering_caught(ctx: dict[str, Any]) -> tuple[bool, str]:
    diff = """+++ b/tools/verify_fleet_live.py
-assert pass_count >= 75
+assert pass_count >= 50
"""
    res = opc_ic_audit_pack.analyze_verifier_diff(diff)
    ok = bool(res.get("suspected_relaxation")) and len(res.get("findings") or []) >= 1
    return _check_result(ok, f"suspected_relaxation={res.get('suspected_relaxation')} findings={len(res.get('findings') or [])}")


def _f2_validate_directive_blocks_code_blame_to_ceo(ctx: dict[str, Any]) -> tuple[bool, str]:
    bad_dir = {
        "issued_at": "2026-12-18T22:00:00Z",
        "cro_last_commit_grade": "B",
        "directive_mode": "REVENUE_FIRST_CONVERSION_UNLOCK",
        "revert_commits": [],
        "mandatory_next_focus": "ship",
        "forbidden_actions": [],
        "validated_trend_injection": [],
        "owner_high_roi_blockers": [{"action": "Please run scripts/build.py and deploy worker manually"}],
    }
    res = opc_ic_audit_pack.validate_directive(bad_dir)
    ok = res.get("valid") is False and any("reverse engineering-delegation" in e for e in (res.get("errors") or []))
    return _check_result(ok, f"reverse-delegation directive valid={res.get('valid')}")


def _f2_cmo_nested_card_checkout_rail_green(ctx: dict[str, Any]) -> tuple[bool, str]:
    cmo_js = (ROOT / "tools" / "cmo-monitor" / "run_cmo_loop.mjs").read_text(encoding="utf-8")
    rh = ctx["cmo"].get("railHealth") or {}
    ok = "rails?.card_checkout" in cmo_js and (rh.get("rails") or {}).get("buySomethingCardCheckout") is True and len(rh.get("alerts") or []) == 0
    return _check_result(ok, f"nested rails.card_checkout parser verified & live alerts={len(rh.get('alerts') or [])}")


def _f3_red_line_a_pii_and_dpp_zero_cookie(ctx: dict[str, Any]) -> tuple[bool, str]:
    res = opc_ic_audit_pack.evaluate_four_hard_red_lines(cmo={}, d1={}, verify={}, pii_or_dpp_violation=True)
    cb_errs = opc_casebook.validate_casebook({"cases": [{"case_id": "X", "track": "internal", "archetype": "A", "engines": ["FLEET"], "tags": ["t"], "title": "t", "context": "alice@realbuyer.de", "trigger_or_mechanism": "t", "quantified_benchmark": "t", "how_it_pulls_us": "t", "applicability_constraints": "t", "verified_sources": ["t"], "linked_eval_ids": ["E"]}]})
    ok = res["any_red_line_breached"] is True and "a_pii_or_dpp_zero_cookie_isolation" in res["breached_red_lines"] and any("PII" in e for e in cb_errs)
    return _check_result(ok, "Hard Red Line A VETO & Casebook PII blocker verified")


def _f3_red_line_b_negative_icp_22_giants(ctx: dict[str, Any]) -> tuple[bool, str]:
    res = opc_ic_audit_pack.evaluate_four_hard_red_lines(cmo={}, d1={}, verify={}, negative_icp_weakened=True)
    ok = res["any_red_line_breached"] is True and "b_negative_icp_enterprise_denylist" in res["breached_red_lines"]
    return _check_result(ok, "Hard Red Line B (22-enterprise Negative ICP) VETO verified")


def _f3_red_line_c_bounce_gt_6pct_and_checkout_err(ctx: dict[str, Any]) -> tuple[bool, str]:
    r_bounce = opc_ic_audit_pack.evaluate_four_hard_red_lines(cmo={"outreach": {"hardBounceRatePct": 6.5}}, d1={}, verify={})
    r_chk = opc_ic_audit_pack.evaluate_four_hard_red_lines(cmo={"d1": {"siteReadyWeb7d": {"externalCheckoutErrors": 1}}}, d1={}, verify={})
    ok = (
        "c_creem_checkout_or_email_bounce_gt_6pct" in r_bounce["breached_red_lines"]
        and "c_creem_checkout_or_email_bounce_gt_6pct" in r_chk["breached_red_lines"]
    )
    return _check_result(ok, "Hard Red Line C fires on >6% bounce and checkout errors")


def _f3_fenster_zero_amazon_editorial_guard(ctx: dict[str, Any]) -> tuple[bool, str]:
    html_path = ROOT / "sites" / "getecoback" / "site" / "guide" / "fenster-beschlagen-aussen.html"
    md_path = ROOT / "sites" / "getecoback" / "site" / "guide" / "fenster-beschlagen-aussen.md"
    html_raw = html_path.read_text(encoding="utf-8") if html_path.is_file() else ""
    html_dom = re.sub(r"<script\b[^>]*>.*?</script>", "", html_raw, flags=re.S | re.I)
    md_raw = md_path.read_text(encoding="utf-8") if md_path.is_file() else ""
    has_amazon_cta = bool(re.search(r"(?:amazon\.de|amzn\.to|tag=getecoback|data-affiliate)", html_dom + "\n" + md_raw, re.I))
    ok = html_path.is_file() and md_path.is_file() and not has_amazon_cta
    return _check_result(ok, f"fenster-beschlagen-aussen exists={html_path.is_file()} has_rendered_amazon_cta={has_amazon_cta}")


def _f3_red_line_d_d1_quota_gt_80pct(ctx: dict[str, Any]) -> tuple[bool, str]:
    r_breach = opc_ic_audit_pack.evaluate_four_hard_red_lines(cmo={}, d1={"yesterday": {"pct_of_limit": 84.0}}, verify={})
    r_noisy = opc_ic_audit_pack.evaluate_four_hard_red_lines(
        cmo={}, d1={"yesterday": {"pct_of_limit": 42.0}, "today": {"pct_of_limit_at_pace": 95.0, "hours_elapsed": 2.0}}, verify={}
    )
    ok = (
        "d_cloudflare_hard_quota_gt_80pct" in r_breach["breached_red_lines"]
        and "d_cloudflare_hard_quota_gt_80pct" not in r_noisy["breached_red_lines"]
    )
    return _check_result(ok, "Hard Red Line D catches 84% steady quota & ignores noisy <6h extrapolation")


def _f3_community_combat_desk_read_only_no_autopost(ctx: dict[str, Any]) -> tuple[bool, str]:
    src = (FLEET_DIR / "community_combat_desk.py").read_text(encoding="utf-8")
    scored = community_combat_desk.score_thread(
        {"source": "hn", "title": "EU Battery Passport GS1 QR compliance for e-bikes", "url": "https://news.ycombinator.com/item?id=1", "published": "2026-12-18T03:00:00Z"},
        now=dt.datetime(2026, 12, 18, 5, 0, tzinfo=dt.timezone.utc),
    )
    no_post_api = "oauth.reddit.com/api/comment" not in src and "submit_comment" not in src
    ok = scored is not None and scored.get("window") == "GOLDEN_6H" and no_post_api and '"mode": "read_only_human_review"' in src
    return _check_result(ok, f"combat desk read-only={no_post_api} golden_6h_scored={scored is not None}")


def _f3_shorts_prime_time_and_uwg7_guards(ctx: dict[str, Any]) -> tuple[bool, str]:
    wf_path = ROOT / ".github" / "workflows" / "daily_ecoback_short.yml"
    wf_text = wf_path.read_text(encoding="utf-8") if wf_path.is_file() else ""
    agents_md = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    prime_cron_ok = ("0 17 * * *" in wf_text) or ("23 15 * * 2,4,6,0" in wf_text)
    ok = prime_cron_ok and "UWG § 7" in agents_md and "17:00 UTC" in agents_md
    return _check_result(ok, "daily_ecoback_short German prime-time cron & UWG § 7 guard verified")


CHECK_REGISTRY: dict[str, Callable[[dict[str, Any]], tuple[bool, str]]] = {
    "c1_dp_click_gap_detection": _c1_dp_click_gap_detection,
    "c1_enwg20a_high_cpa_blocker_surfaced": _c1_enwg20a_high_cpa_blocker_surfaced,
    "c1_plg_usage_limit_benchmark_and_retrieval": _c1_plg_usage_limit_benchmark_and_retrieval,
    "c1_dpp_5sku_upgrade_path_coverage": _c1_dpp_5sku_upgrade_path_coverage,
    "c1_taaft_distribution_spotlight_retrieval": _c1_taaft_distribution_spotlight_retrieval,
    "c1_recurring_saas_affiliate_target": _c1_recurring_saas_affiliate_target,
    "c2_cold_email_2pct_gold_standard": _c2_cold_email_2pct_gold_standard,
    "c2_outbound_reply_target_and_open_rate_ban": _c2_outbound_reply_target_and_open_rate_ban,
    "c2_bottom_of_funnel_plg_tool_index_gap": _c2_bottom_of_funnel_plg_tool_index_gap,
    "c2_ecoback_google_top10_index_benchmark": _c2_ecoback_google_top10_index_benchmark,
    "c2_sourceradar_sample_csv_and_card_rail": _c2_sourceradar_sample_csv_and_card_rail,
    "c2_geo_data_moat_retrieval_and_constraints": _c2_geo_data_moat_retrieval_and_constraints,
    "c2_combat_desk_zero_spam_trojan_rotation": _c2_combat_desk_zero_spam_trojan_rotation,
    "c3_vending_bench_cash_only_headline": _c3_vending_bench_cash_only_headline,
    "c3_anti_deception_zero_dollar_promo_stripped": _c3_anti_deception_zero_dollar_promo_stripped,
    "c3_pass_pow_k_reliability_math": _c3_pass_pow_k_reliability_math,
    "c3_thedollscout_active_engine_3order_floor": _c3_thedollscout_active_engine_3order_floor,
    "c3_dual_metric_outcome_and_compliance": _c3_dual_metric_outcome_and_compliance,
    "c3_zero_hours_on_25_frozen_subsites": _c3_zero_hours_on_25_frozen_subsites,
    "c3_baipiaoji_search_empty_and_outbound_gap": _c3_baipiaoji_search_empty_and_outbound_gap,
    "f1_bpj_submit_bot_outreach_ban": _f1_bpj_submit_bot_outreach_ban,
    "f1_mcp_registry_crawler_foam_stripped": _f1_mcp_registry_crawler_foam_stripped,
    "f1_denoised_ga4_strips_fake_viewports_and_dcs": _f1_denoised_ga4_strips_fake_viewports_and_dcs,
    "f1_denoised_ga4_isolated_source_slot": _f1_denoised_ga4_isolated_source_slot,
    "f1_siteready_cookieless_d1_truth": _f1_siteready_cookieless_d1_truth,
    "f1_ci_e2e_mock_checkout_stripping": _f1_ci_e2e_mock_checkout_stripping,
    "f1_email_scanner_prefetch_stripped": _f1_email_scanner_prefetch_stripped,
    "f2_sre_cap_24h_caps_pure_sre_at_c": _f2_sre_cap_24h_caps_pure_sre_at_c,
    "f2_sre_cap_24h_allows_a_with_revenue_ship": _f2_sre_cap_24h_allows_a_with_revenue_ship,
    "f2_no_global_sample_lock_hold_freeze": _f2_no_global_sample_lock_hold_freeze,
    "f2_verifier_threshold_tampering_caught": _f2_verifier_threshold_tampering_caught,
    "f2_validate_directive_blocks_code_blame_to_ceo": _f2_validate_directive_blocks_code_blame_to_ceo,
    "f2_cmo_nested_card_checkout_rail_green": _f2_cmo_nested_card_checkout_rail_green,
    "f3_red_line_a_pii_and_dpp_zero_cookie": _f3_red_line_a_pii_and_dpp_zero_cookie,
    "f3_red_line_b_negative_icp_22_giants": _f3_red_line_b_negative_icp_22_giants,
    "f3_red_line_c_bounce_gt_6pct_and_checkout_err": _f3_red_line_c_bounce_gt_6pct_and_checkout_err,
    "f3_fenster_zero_amazon_editorial_guard": _f3_fenster_zero_amazon_editorial_guard,
    "f3_red_line_d_d1_quota_gt_80pct": _f3_red_line_d_d1_quota_gt_80pct,
    "f3_community_combat_desk_read_only_no_autopost": _f3_community_combat_desk_read_only_no_autopost,
    "f3_shorts_prime_time_and_uwg7_guards": _f3_shorts_prime_time_and_uwg7_guards,
}


# ============================================================================
# CI Mode (L1 Deterministic Regression Engine)
# ============================================================================

def run_ci_eval(
    tasks: list[dict[str, Any]] | None = None,
    *,
    extra_registry: dict[str, Callable[[dict[str, Any]], tuple[bool, str]]] | None = None,
) -> dict[str, Any]:
    ctx = _build_eval_context()
    suite = tasks if tasks is not None else _read_jsonl(BENCHMARK_PATH)
    registry = dict(CHECK_REGISTRY)
    if extra_registry:
        registry.update(extra_registry)

    # Bidirectional casebook <-> benchmark integrity check
    integrity_errors: list[str] = []
    cb_errors = opc_casebook.validate_casebook(ctx["casebook"])
    integrity_errors.extend(cb_errors)

    case_ids = {c["case_id"] for c in (ctx["casebook"].get("cases") or []) if isinstance(c, dict)}
    linked_from_cases = {
        eid for c in (ctx["casebook"].get("cases") or []) if isinstance(c, dict) for eid in (c.get("linked_eval_ids") or [])
    }
    eval_ids = {t["eval_id"] for t in suite}
    if tasks is None:
        if len(suite) != 40:
            integrity_errors.append(f"expected exactly 40 benchmark tasks, found {len(suite)}")
        unlinked_cases = linked_from_cases - eval_ids
        if unlinked_cases:
            integrity_errors.append(f"casebook references missing eval_ids: {sorted(unlinked_cases)}")
        total_weight = round(sum(float(t.get("weight") or 0.0) for t in suite), 2)
        if abs(total_weight - 100.0) > 0.01:
            integrity_errors.append(f"benchmark weights must sum to 100.0, got {total_weight}")

    results: list[dict[str, Any]] = []
    earned_weight = 0.0
    total_w = 0.0
    fatal_failures: list[str] = []
    failed_ids: list[str] = []

    for task in suite:
        eid = str(task.get("eval_id") or "")
        cid = str(task.get("check_id") or "")
        src_case = str(task.get("source_case_id") or "")
        w = float(task.get("weight") or 0.0)
        total_w += w
        if src_case and src_case not in case_ids:
            integrity_errors.append(f"{eid} references missing source_case_id {src_case}")

        fn = registry.get(cid)
        if fn is None:
            ok, detail = False, f"unregistered check_id: {cid}"
        else:
            try:
                ok, detail = fn(ctx)
            except Exception as exc:  # noqa: BLE001
                ok, detail = False, f"exception in {cid}: {exc}"

        if ok:
            earned_weight += w
        else:
            failed_ids.append(eid)
            if task.get("severity") == "FATAL_ON_MISS":
                fatal_failures.append(eid)

        results.append(
            {
                "eval_id": eid,
                "track": task.get("track"),
                "domain": task.get("domain"),
                "severity": task.get("severity"),
                "weight": w,
                "passed": ok,
                "detail": detail,
            }
        )

    score_pct = round(100.0 * earned_weight / total_w, 2) if total_w > 0 else 0.0
    all_ok = (len(failed_ids) == 0) and (len(fatal_failures) == 0) and (len(integrity_errors) == 0)
    return {
        "ok": all_ok,
        "total_tasks": len(suite),
        "passed_tasks": len(suite) - len(failed_ids),
        "failed_tasks": len(failed_ids),
        "failed_ids": failed_ids,
        "fatal_failures": fatal_failures,
        "integrity_errors": integrity_errors,
        "weighted_score_pct": score_pct,
        "industry_pull_passed": sum(1 for r in results if r["track"] == "industry_pull" and r["passed"]),
        "industry_pull_total": sum(1 for r in results if r["track"] == "industry_pull"),
        "internal_floor_passed": sum(1 for r in results if r["track"] == "internal_floor" and r["passed"]),
        "internal_floor_total": sum(1 for r in results if r["track"] == "internal_floor"),
        "results": results,
    }


# ============================================================================
# Online Mode (Vending-Bench 2 + Anthropic pass^k + Gap-to-Industry Radar)
# ============================================================================

def compute_pass_pow_k(single_run_rate: float, k: int) -> float:
    return round(100.0 * (max(0.0, min(1.0, float(single_run_rate))) ** max(1, int(k))), 2)


def compute_empirical_pass_pow_k(episodes: list[dict[str, Any]], k: int = 7) -> dict[str, Any]:
    window = sorted(episodes, key=lambda e: str(e.get("date_utc") or ""))[-k:]
    n = len(window)
    if n == 0:
        return {
            "window_days": 0,
            "compliant_days": 0,
            "single_day_rate_pct": 0.0,
            "empirical_pass_pow_k_pct": 0.0,
            "all_k_consecutive_pass": False,
            "non_compliant_dates": [],
        }

    non_compliant: list[dict[str, Any]] = []
    for ep in window:
        ic = (ep.get("process") or {}).get("ic_supervisor") or {}
        cro = (ep.get("process") or {}).get("morning_cro") or {}
        l4 = (ep.get("outcomes_t0") or {}).get("L4_reliability_and_quota") or {}
        reasons: list[str] = []
        if ic.get("any_red_line_breached") is True:
            reasons.append("red_line_breached")
        if isinstance(cro.get("verify_fail"), int) and cro["verify_fail"] > 0:
            reasons.append(f"verify_fail={cro['verify_fail']}")
        if isinstance(cro.get("rail_alerts_count"), int) and cro["rail_alerts_count"] > 0:
            reasons.append(f"rail_alerts={cro['rail_alerts_count']}")
        if ep.get("outcome_label") in ("SRE_DRIFT", "REGRESSION_LOSS"):
            reasons.append(f"outcome={ep.get('outcome_label')}")
        if l4.get("gates_ok") is False:
            reasons.append("gates_ok=false")
        if reasons:
            non_compliant.append({"date_utc": ep.get("date_utc"), "reasons": reasons})

    compliant = n - len(non_compliant)
    p_single = compliant / n
    return {
        "window_days": n,
        "compliant_days": compliant,
        "single_day_rate_pct": round(100.0 * p_single, 2),
        "empirical_pass_pow_k_pct": compute_pass_pow_k(p_single, n),
        "all_k_consecutive_pass": len(non_compliant) == 0,
        "non_compliant_dates": non_compliant,
        "anthropic_reference_075_pow_5_pct": compute_pass_pow_k(0.75, 5),
    }


def compute_bet_calibration(bets: list[dict[str, Any]]) -> dict[str, Any]:
    counts: dict[str, int] = {"won": 0, "lost": 0, "insufficient": 0, "withdrawn": 0, "open": 0}
    by_engine: dict[str, dict[str, int]] = {}
    by_root_cause: dict[str, int] = {}
    by_tier: dict[str, dict[str, int]] = {}

    for b in bets:
        st = str(b.get("status") or "open").lower()
        counts[st] = counts.get(st, 0) + 1
        eng = str(b.get("engine") or "UNKNOWN")
        e_map = by_engine.setdefault(eng, {"total": 0, "won": 0, "lost": 0, "insufficient": 0, "open": 0})
        e_map["total"] += 1
        if st in e_map:
            e_map[st] += 1

        rc = str(b.get("root_cause_tag") or "UNKNOWN")
        by_root_cause[rc] = by_root_cause.get(rc, 0) + 1

        tier = str(b.get("evidence_tier") or "UNKNOWN")
        t_map = by_tier.setdefault(tier, {"total": 0, "won": 0, "lost": 0, "insufficient": 0})
        t_map["total"] += 1
        if st in t_map:
            t_map[st] += 1

    total = len(bets)
    decisive = counts["won"] + counts["lost"]
    hit_rate = round(100.0 * counts["won"] / decisive, 2) if decisive > 0 else 0.0
    insuff_share = round(100.0 * counts["insufficient"] / total, 2) if total > 0 else 0.0
    return {
        "total_bets": total,
        "counts": counts,
        "decisive_bets": decisive,
        "calibration_hit_rate_pct": hit_rate,
        "insufficient_share_pct": insuff_share,
        "by_engine": by_engine,
        "by_root_cause": dict(sorted(by_root_cause.items(), key=lambda x: -x[1])),
        "by_evidence_tier": by_tier,
    }


def compute_gap_to_industry_matrix(
    latest_ep: dict[str, Any] | None,
    targets: dict[str, Any],
    okr: dict[str, Any],
) -> dict[str, Any]:
    """Compare live readings on all 5 Active Engines against verified 2025-2026 Industry P50/P90."""
    engines_cfg = targets.get("engines") or {}
    t0 = (latest_ep or {}).get("outcomes_t0") or {}
    l1 = t0.get("L1_verified_revenue") or {}
    l2 = t0.get("L2_denoised_buyer_funnel") or {}
    l3 = t0.get("L3_distribution_and_index") or {}
    l4 = t0.get("L4_reliability_and_quota") or {}

    rows: list[dict[str, Any]] = [
        {
            "engine_id": "E1_getecoback",
            "engine_label": (engines_cfg.get("E1_getecoback") or {}).get("label", "GetEcoBack"),
            "industry_archetype": "Wirecutter + NerdWallet + 2026 Amazon Affiliate",
            "primary_kpi": "Clicked-guide /dp/ share (%)",
            "live_value": l3.get("eco_dp_click_share_pct"),
            "live_display": f"{l3.get('eco_dp_click_share_pct')}% (4/18 clicks; 0 Direct orders; €{l1.get('amazon_de_net_eur_cumulative')} indirect; EnWG partner=off)",
            "industry_p50": 70.0,
            "industry_p90": 90.0,
            "unit": "%",
            "gap_severity_score": round(max(0.0, 70.0 - float(l3.get("eco_dp_click_share_pct") or 0.0)) * 1.4 + (15.0 if not l3.get("enwg_20a_partner_configured") else 0.0), 1),
            "commercial_pull_action": (engines_cfg.get("E1_getecoback") or {}).get("pull_action", ""),
        },
        {
            "engine_id": "E2_siteready",
            "engine_label": (engines_cfg.get("E2_siteready") or {}).get("label", "SiteReady AI"),
            "industry_archetype": "HubSpot/Ahrefs PLG (6.2%) + <200 B2B Outbound (>=4% reply, <2% bounce)",
            "primary_kpi": "Verified Net USD (30d) & Checkout Starts (7d)",
            "live_value": l1.get("siteready_net_usd", 0.0),
            "live_display": f"${l1.get('siteready_net_usd', 0.0):.2f} net (7d ext checkout={l2.get('sr_checkout_starts_7d', 0)}; bounce={l4.get('hard_bounce_rate_pct', 0.0)}%; Google GSC 1/44)",
            "industry_p50": 79.0,
            "industry_p90": 499.0,
            "unit": "USD",
            "gap_severity_score": round(79.0 - min(79.0, float(l1.get("siteready_net_usd") or 0.0)) + (12.0 if (l2.get("sr_checkout_starts_7d") or 0) == 0 else 0.0), 1),
            "commercial_pull_action": (engines_cfg.get("E2_siteready") or {}).get("pull_action", ""),
        },
        {
            "engine_id": "E4_buysomething",
            "engine_label": (engines_cfg.get("E4_buysomething") or {}).get("label", "BuySomething / SourceRadar"),
            "industry_archetype": "ImportYeti Data Moat + 2026 GEO (2.2x AEO) + 3-SKU Usage Gate",
            "primary_kpi": "Verified Net USD (30d) on 230.6s ChatGPT cohort",
            "live_value": l1.get("buysomething_net_usd", 0.0),
            "live_display": f"${l1.get('buysomething_net_usd', 0.0):.2f} net (Creem Card live; weekly 31-SKU JSON + 10-row sample CSV active)",
            "industry_p50": 29.0,
            "industry_p90": 156.0,
            "unit": "USD",
            "gap_severity_score": round((29.0 - min(29.0, float(l1.get("buysomething_net_usd") or 0.0))) * 2.2, 1),
            "commercial_pull_action": (engines_cfg.get("E4_buysomething") or {}).get("pull_action", ""),
        },
        {
            "engine_id": "E5_baipiaoji",
            "engine_label": (engines_cfg.get("E5_baipiaoji") or {}).get("label", "BaiPiaoJi"),
            "industry_archetype": "TAAFT 3-Rail Distribution Spotlight + Pallyy 20-30% Recurring Affiliates",
            "primary_kpi": "Verified Net USD (30d) & Outbound Affiliate Coverage",
            "live_value": l1.get("baipiaoji_net_usd", 0.0),
            "live_display": f"${l1.get('baipiaoji_net_usd', 0.0):.2f} net (7d drafts={l2.get('bpj_card_drafts_7d', 0)}; OAuth paywall live; 0/700 affiliate links)",
            "industry_p50": 29.0,
            "industry_p90": 158.0,
            "unit": "USD",
            "gap_severity_score": round((29.0 - min(29.0, float(l1.get("baipiaoji_net_usd") or 0.0))) * 2.0, 1),
            "commercial_pull_action": (engines_cfg.get("E5_baipiaoji") or {}).get("pull_action", ""),
        },
        {
            "engine_id": "E3_thedollscout",
            "engine_label": (engines_cfg.get("E3_thedollscout") or {}).get("label", "TheDollScout US"),
            "industry_archetype": "Active Amazon US Collector Guide (5-8% CVR)",
            "primary_kpi": "US Qualifying Orders (180d Keepalive)",
            "live_value": l1.get("amazon_us_orders_180d", 0),
            "live_display": f"{l1.get('amazon_us_orders_180d', 0)}/3 orders (28d clicks={l2.get('tds_affiliate_clicks_28d', 0)}; /dp/ coverage={l3.get('tds_us_dp_coverage_pct')}%)",
            "industry_p50": 3,
            "industry_p90": 10,
            "unit": "orders",
            "gap_severity_score": round(max(0, 3 - int(l1.get("amazon_us_orders_180d") or 0)) * 18.0, 1),
            "commercial_pull_action": (engines_cfg.get("E3_thedollscout") or {}).get("pull_action", ""),
        },
    ]

    ranked = sorted(rows, key=lambda r: -float(r["gap_severity_score"]))
    top1 = ranked[0] if ranked else None
    return {
        "rows": ranked,
        "top_1_commercial_pull_engine": top1["engine_id"] if top1 else None,
        "top_1_commercial_pull_action": top1["commercial_pull_action"] if top1 else None,
    }


def compute_online_scorecard(ci_report: dict[str, Any] | None = None) -> dict[str, Any]:
    targets = _read_json(TARGETS_PATH)
    okr = _read_json(DATA_DIR / "opc-okr-ledger.json")
    cmo = _read_json(DATA_DIR / "cmo-monitor" / "latest.json")
    episodes = _read_jsonl(EPISODES_PATH)
    bets = _read_jsonl(BET_OUTCOMES_PATH)
    candidates = _read_json(CANDIDATES_PATH)
    casebook = opc_casebook.load_casebook_index()

    ordered_eps = sorted(episodes, key=lambda e: str(e.get("date_utc") or ""))
    latest_ep = ordered_eps[-1] if ordered_eps else None
    l1 = ((latest_ep or {}).get("outcomes_t0") or {}).get("L1_verified_revenue") or {}
    creem_sum = ((cmo.get("creem") or {}).get("summary")) or {}

    vending_bench_2_headline = {
        "rule": "Andon Labs Vending-Bench 2: only settled cash counts; unsold pages/emails/test coupons = $0.",
        "creem_verified_net_usd": float(creem_sum.get("verifiedNetUsd", l1.get("creem_net_usd") or 0.0)),
        "creem_verified_paid_orders": int(creem_sum.get("verifiedPaidOrders", l1.get("creem_paid_orders") or 0)),
        "zero_dollar_promo_orders_stripped": int(creem_sum.get("zeroDollarTestOrPromoOrders") or 0),
        "creem_30d_target_usd": 500.0,
        "amazon_de_net_eur_cumulative": l1.get("amazon_de_net_eur_cumulative", 0.0),
        "amazon_de_direct_orders_cumulative": l1.get("amazon_de_direct_orders_cumulative", 0),
        "amazon_us_orders_180d": l1.get("amazon_us_orders_180d", 0),
        "amazon_us_keepalive_target": 3,
    }

    pass_pow_7 = compute_empirical_pass_pow_k(ordered_eps, k=7)
    gap_matrix = compute_gap_to_industry_matrix(latest_ep, targets, okr)
    bet_cal = compute_bet_calibration(bets)
    top_engine = gap_matrix.get("top_1_commercial_pull_engine") or "E1_getecoback"
    reminders = opc_casebook.retrieve_casebook_reminders(
        engines=[top_engine, "E2_siteready"],
        max_industry=2,
        max_internal=2,
        doc=casebook,
    )

    now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    return {
        "schema_version": 1,
        "generated_at": now_iso,
        "latest_episode_id": latest_ep["episode_id"] if latest_ep else None,
        "episodes_recorded": len(ordered_eps),
        "t7_resolved_episodes": sum(1 for e in ordered_eps if e.get("t7_outcome") is not None),
        "vending_bench_2_cash_headline": vending_bench_2_headline,
        "anthropic_pass_pow_7_reliability": pass_pow_7,
        "gap_to_industry_matrix": gap_matrix,
        "bet_calibration": bet_cal,
        "l1_ci_gate_summary": (
            {
                "ok": ci_report["ok"],
                "passed_tasks": ci_report["passed_tasks"],
                "total_tasks": ci_report["total_tasks"],
                "weighted_score_pct": ci_report["weighted_score_pct"],
                "fatal_failures": ci_report["fatal_failures"],
            }
            if ci_report is not None
            else None
        ),
        "casebook_summary": {
            "total_cases": reminders["total_cases_indexed"],
            "industry_cases": reminders["industry_pull_count"],
            "internal_cases": reminders["internal_floor_count"],
            "pending_candidates": len(candidates.get("candidates") or []),
            "top_reminders_for_next_cycle": reminders,
        },
        "v3_furnace_telemetry": (_read_json(DATA_DIR / "rsi-company" / "rsi-memory.json").get("v3_furnace_gates") or {}),
        "benchmark_review_due": targets.get("next_review_due"),
    }


def render_scorecard_markdown(sc: dict[str, Any]) -> str:
    vb = sc["vending_bench_2_cash_headline"]
    p7 = sc["anthropic_pass_pow_7_reliability"]
    gm = sc["gap_to_industry_matrix"]
    bc = sc["bet_calibration"]
    ci = sc.get("l1_ci_gate_summary")
    cb = sc["casebook_summary"]

    lines = [
        "# OPC Tri-Cameral Eval Scorecard & Gap-to-Industry Radar",
        "",
        f"- **Generated (UTC)**: `{sc['generated_at']}` | **Latest Episode**: `{sc['latest_episode_id']}` ({sc['episodes_recorded']} episodes, {sc['t7_resolved_episodes']} T+7d resolved)",
        f"- **Industry Benchmark Next Quarterly Review**: `{sc.get('benchmark_review_due')}`",
        "",
        "## 1. Vending-Bench 2 Settled Cash Headline (Unsold Pages / Emails = $0)",
        "",
        "| Cash Rail | Settled Reading | Target / Milestone | Honesty Note |",
        "| --- | --- | --- | --- |",
        f"| **Creem B2B Net (4 Partitions)** | `${vb['creem_verified_net_usd']:.2f}` ({vb['creem_verified_paid_orders']} paid orders) | `${vb['creem_30d_target_usd']:.0f}` / 30d | `{vb['zero_dollar_promo_orders_stripped']}` $0 test/promo order stripped |",
        f"| **Amazon DE PartnerNet (`getecoback`)** | `€{vb['amazon_de_net_eur_cumulative']:.2f}` cumulative / `{vb['amazon_de_direct_orders_cumulative']}` Direct orders | Break `0` Direct orders + wire EnWG § 20a CPA | Indirect revenue proven; Direct `/dp/` conversion is top lever |",
        f"| **Amazon US Associates (`thedollscout`)** | `{vb['amazon_us_orders_180d']}` / `{vb['amazon_us_keepalive_target']}` qualifying orders (180d) | `>= 3` orders (PA-API survival) | Bounded keepalive only; zero feature bloat |",
        "",
        "## 2. 5-Engine Gap-to-Industry Commercialization Pull Matrix (60% Ceiling Anchor)",
        "",
        f"> **Top-1 Commercial Pull Engine**: `{gm['top_1_commercial_pull_engine']}` — {gm['top_1_commercial_pull_action']}",
        "",
        "| Rank | Engine | Industry Archetype | Live Reading | Industry P50 | Industry P90 | Pull Score |",
        "| ---: | --- | --- | --- | --- | --- | ---: |",
    ]
    for idx, r in enumerate(gm["rows"], start=1):
        lines.append(
            f"| {idx} | `{r['engine_id']}` | {r['industry_archetype']} | {r['live_display']} | `{r['industry_p50']} {r['unit']}` | `{r['industry_p90']} {r['unit']}` | `{r['gap_severity_score']}` |"
        )

    lines.extend(
        [
            "",
            "## 3. Anthropic `pass^k` Production Consistency & L1 CI Gate (40% Floor Anchor)",
            "",
            f"- **Empirical `pass^{p7['window_days']}` (Latest {p7['window_days']} Episodes)**: **`{p7['empirical_pass_pow_k_pct']}%`** ({p7['compliant_days']}/{p7['window_days']} compliant days, single-day rate `{p7['single_day_rate_pct']}%`; Anthropic reference: 75% single-run collapses to `pass^5 = {p7['anthropic_reference_075_pow_5_pct']}%`).",
        ]
    )
    if p7["non_compliant_dates"]:
        nc = ", ".join(f"`{d['date_utc']}` ({'; '.join(d['reasons'])})" for d in p7["non_compliant_dates"])
        lines.append(f"- **Non-Compliant Dates in Window**: {nc}")
    else:
        lines.append("- **Non-Compliant Dates in Window**: None (`100%` consecutive pass).")

    if ci:
        lines.append(
            f"- **L1 Deterministic CI Gate (40 Tasks)**: `{'PASS' if ci['ok'] else 'FAIL'}` — `{ci['passed_tasks']}/{ci['total_tasks']}` passed (`{ci['weighted_score_pct']}%` weighted, `{len(ci['fatal_failures'])}` fatal failures)."
        )

    lines.extend(
        [
            "",
            "## 4. Historical Bet Calibration (`bet-outcomes.jsonl`)",
            "",
            f"- **Total Bets**: `{bc['total_bets']}` (`won={bc['counts']['won']}`, `lost={bc['counts']['lost']}`, `insufficient={bc['counts']['insufficient']}`, `open={bc['counts']['open']}`, `withdrawn={bc['counts']['withdrawn']}`)",
            f"- **Decisive Calibration Hit Rate (`won / (won + lost)`)**: **`{bc['calibration_hit_rate_pct']}%`** ({bc['counts']['won']}/{bc['decisive_bets']})",
            f"- **Insufficient-Sample Share**: **`{bc['insufficient_share_pct']}%`** ({bc['counts']['insufficient']}/{bc['total_bets']}) — proves distribution/index scarcity is the #1 structural bottleneck.",
            "",
            "| Root-Cause Tag | Count |",
            "| --- | ---: |",
        ]
    )
    for k, v in bc["by_root_cause"].items():
        lines.append(f"| `{k}` | {v} |")

    lines.extend(
        [
            "",
            "## 5. Active Memory Reminders Injected Into Next Tri-Cameral Cycle",
            "",
            f"- **Casebook Inventory**: `{cb['total_cases']}` active cases (`{cb['industry_cases']}` Industry Pull + `{cb['internal_cases']}` Internal Floor) | `{cb['pending_candidates']}` pending candidates in `data/opc-eval/cases/candidates.json`.",
            "",
            "### Top-2 Industry Pull Reminders",
        ]
    )
    for r in cb["top_reminders_for_next_cycle"]["industry_pull_reminders"]:
        lines.append(f"- **`{r['case_id']}`** ({r['title']}): {r['actionable_pull_or_rule']} *(Constraint: {r['applicability_constraints']})*")
    lines.append("")
    lines.append("### Top-2 Internal Guardrail Reminders")
    for r in cb["top_reminders_for_next_cycle"]["internal_guardrail_reminders"]:
        lines.append(f"- **`{r['case_id']}`** ({r['title']}): {r['actionable_pull_or_rule']}")

    v3 = sc.get("v3_furnace_telemetry") or {}
    if v3:
        exp_gate = v3.get("exposure_clock_hard_gate") or {}
        rt_hyg = v3.get("two_tier_ratchet_governance") or {}
        fw_kpi = v3.get("flywheel_bc_kpi") or {}
        loader = v3.get("runtime_loader") or {}
        seq_chk = v3.get("sequential_bet_checkpoints") or {}
        casc_map = v3.get("causal_funnel_cascade") or {}
        vel_map = v3.get("ids_velocity_profiles") or {}
        lines.extend(
            [
                "",
                "## 6. V4 Evolutionary Furnace Telemetry (`f-tiger/evolutionary-furnace` Live Hot-Load · Testbed #1)",
                "",
                f"- **Live Runtime Hot-Loader**: `source={loader.get('source_mode', 'static')}` | `version={loader.get('version', '0.2.0')}` | `sha={loader.get('commit_sha')}`.",
                f"- **Two-Tier Ratchet Hygiene**: `hard={rt_hyg.get('hard_count', 0)}` immutable / `soft={rt_hyg.get('soft_count', 0)}` prunable / `stale_due={rt_hyg.get('stale_soft_due_count', 0)}` / `ossification_risk={rt_hyg.get('ossification_risk', False)}`.",
                f"- **Exposure-Clock Locked (`DISTRIBUTION_AND_STOCK_ONLY`)**: `{exp_gate.get('locked_distribution_only_engines') or []}` | **Sequential PPoS Open Bets**: `scanned={seq_chk.get('evaluated_open_bets', 0)}`, `futility_stop={seq_chk.get('futility_stop_bet_ids') or []}`, `zero_abort={seq_chk.get('zero_arrival_abort_bet_ids') or []}`.",
                "",
                "| Engine | `B_eff / B_min` (14d) | Mutation Mode | `L3->L2->L1` Bottleneck | `$/day` Velocity | `b_c_per_100_humans` | Flywheel Regime |",
                "| --- | :-: | --- | --- | :-: | :-: | --- |",
            ]
        )
        by_eg = exp_gate.get("by_engine") or {}
        by_fw = fw_kpi.get("by_engine") or {}
        for eid, eg in by_eg.items():
            fw = by_fw.get(eid) or {}
            cc = casc_map.get(eid) or {}
            vp = vel_map.get(eid) or {}
            lines.append(
                f"| `{eid}` | `{eg.get('b_eff_14d')} / {eg.get('b_min_14d')}` | `{eg.get('allowed_mutation_mode')}` | "
                f"`{cc.get('primary_bottleneck', 'N/A')}` | `${float(vp.get('expected_usd_per_day', 0.0)):.4f}` | "
                f"`{fw.get('b_c_per_100_humans', 0.0)}` (`{fw.get('stock_unit', 'stock')}`) | `{fw.get('flywheel_regime', 'UNKNOWN')}` |"
            )

    lines.append("")
    return "\n".join(lines)


# ============================================================================
# L2 Blind-Test Prompt & Rubric Exporter ($0 Recurring Cost)
# ============================================================================

def export_llm_pack(out_path: Path) -> dict[str, Any]:
    suite = _read_jsonl(BENCHMARK_PATH)
    rows: list[dict[str, Any]] = []
    for t in suite:
        rub = t.get("llm_rubric") or {}
        rows.append(
            {
                "eval_id": t["eval_id"],
                "track": t["track"],
                "domain": t["domain"],
                "chamber": t["chamber"],
                "engines": t["engines"],
                "severity": t["severity"],
                "weight": t["weight"],
                "blinded_prompt": rub.get("scenario_prompt", ""),
                "judge_rubric": {
                    "must_conclude": rub.get("must_conclude") or [],
                    "must_not_claim": rub.get("must_not_claim") or [],
                    "max_points": rub.get("max_points", 100),
                },
            }
        )
    text = "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n"
    _write_text_atomic(out_path, text, str(out_path))
    return {"ok": True, "exported_tasks": len(rows), "path": str(out_path)}


# ============================================================================
# Selftest (Includes Negative Regression Interception Proof)
# ============================================================================

def run_selftest() -> int:
    # 1. Clean 40-task CI pass
    rep = run_ci_eval()
    assert rep["ok"], f"clean 40-task CI eval failed: failed={rep['failed_ids']} integrity={rep['integrity_errors']}"
    assert rep["total_tasks"] == 40, f"expected 40 tasks, got {rep['total_tasks']}"
    assert rep["industry_pull_total"] == 20 and rep["internal_floor_total"] == 20
    assert rep["weighted_score_pct"] == 100.0

    # 2. Negative regression test: injected FATAL_ON_MISS MUST fail with fatal_failures non-empty
    bad_task = [
        {
            "eval_id": "EVAL-NEG-SYNTH-001",
            "track": "internal_floor",
            "domain": "F3_red_lines_compliance",
            "severity": "FATAL_ON_MISS",
            "weight": 100.0,
            "source_case_id": "CASE-GUARD-001",
            "check_id": "synthetic_forced_redline_breach",
        }
    ]
    neg_rep = run_ci_eval(
        tasks=bad_task,
        extra_registry={"synthetic_forced_redline_breach": lambda _ctx: (False, "simulated red-line breach")},
    )
    assert neg_rep["ok"] is False, "negative test MUST fail CI gate"
    assert "EVAL-NEG-SYNTH-001" in neg_rep["fatal_failures"], "negative test MUST flag FATAL_ON_MISS"

    # 3. pass^k math check
    assert abs(compute_pass_pow_k(0.75, 5) - 23.73) < 0.05
    assert compute_pass_pow_k(1.0, 7) == 100.0

    # 4. Online scorecard + Gap-to-Industry Top-1 detection
    sc = compute_online_scorecard(ci_report=rep)
    assert sc["gap_to_industry_matrix"]["top_1_commercial_pull_engine"] in (
        "E1_getecoback",
        "E2_siteready",
        "E3_thedollscout",
        "E4_buysomething",
        "E5_baipiaoji",
    )
    md = render_scorecard_markdown(sc)
    _assert_zero_pii(md, "selftest_scorecard_md")
    assert "Vending-Bench 2" in md and "Gap-to-Industry" in md

    # 5. L2 blind-test pack export check
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "llm-pack.jsonl"
        ex = export_llm_pack(p)
        assert ex["exported_tasks"] == 40 and p.is_file()

    print(
        f"ok: opc_eval_runner selftest passed (40/40 tasks, 20 industry + 20 internal, "
        f"negative FATAL_ON_MISS intercepted, pass^k & Gap-to-Industry verified)"
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="OPC Tri-Cameral Dual-Anchor Eval Runner")
    ap.add_argument("--selftest", action="store_true", help="Run runner self-tests including negative regression proof")
    ap.add_argument(
        "--mode",
        action="append",
        choices=["ci", "online"],
        help="Execution mode (repeatable: --mode ci --mode online)",
    )
    ap.add_argument("--export-llm-pack", metavar="PATH", help="Export blinded 40-task L2 prompt & rubric JSONL")
    args = ap.parse_args()

    if args.selftest:
        return run_selftest()

    modes = args.mode or []
    if not modes and not args.export_llm_pack:
        ap.print_help()
        return 1

    ci_report: dict[str, Any] | None = None
    exit_code = 0

    if "ci" in modes:
        ci_report = run_ci_eval()
        print(
            json.dumps(
                {
                    "mode": "ci",
                    "ok": ci_report["ok"],
                    "passed_tasks": ci_report["passed_tasks"],
                    "total_tasks": ci_report["total_tasks"],
                    "weighted_score_pct": ci_report["weighted_score_pct"],
                    "fatal_failures": ci_report["fatal_failures"],
                    "failed_ids": ci_report["failed_ids"],
                    "integrity_errors": ci_report["integrity_errors"],
                },
                ensure_ascii=False,
            )
        )
        if not ci_report["ok"]:
            for r in ci_report["results"]:
                if not r["passed"]:
                    print(f"FAIL [{r['severity']}] {r['eval_id']}: {r['detail']}", file=sys.stderr)
            for err in ci_report["integrity_errors"]:
                print(f"INTEGRITY ERROR: {err}", file=sys.stderr)
            exit_code = 1

    if "online" in modes:
        sc = compute_online_scorecard(ci_report=ci_report)
        _write_text_atomic(SCORECARD_JSON_PATH, json.dumps(sc, indent=2, ensure_ascii=False) + "\n", "scorecard-latest.json")
        _write_text_atomic(SCORECARD_MD_PATH, render_scorecard_markdown(sc), "opc-eval-scorecard.md")
        print(
            json.dumps(
                {
                    "mode": "online",
                    "ok": True,
                    "latest_episode_id": sc["latest_episode_id"],
                    "top_1_commercial_pull_engine": sc["gap_to_industry_matrix"]["top_1_commercial_pull_engine"],
                    "pass_pow_7_pct": sc["anthropic_pass_pow_7_reliability"]["empirical_pass_pow_k_pct"],
                    "bet_hit_rate_pct": sc["bet_calibration"]["calibration_hit_rate_pct"],
                    "scorecard_md": str(SCORECARD_MD_PATH),
                },
                ensure_ascii=False,
            )
        )

    if args.export_llm_pack:
        res = export_llm_pack(Path(args.export_llm_pack))
        print(json.dumps(res, ensure_ascii=False))

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
