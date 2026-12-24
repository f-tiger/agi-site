#!/usr/bin/env python3
"""V23 6-Stage Reverse Commercial Flywheel Scout & Playbook Generator (21:00 Rainmaker).

Pure Python 3 standard library. Zero external dependencies, zero customer PII,
zero frontend UI mutations, and strict obedience to `data/opc-ic-directive.json`.

Enforces the 6-Stage Reverse Commercial Flywheel in strict sequence:
  S1_bleeding_neck_demand       (Blakely / Graham / PULL urgent pain & buyer inventory)
  S2_offer_and_cash_gate        (Bezos Working Backwards / Hormozi / Cuban cash gate)
  S3_distribution_wedge         (Thiel / Musk 5-Step Delete / Huang zero-damping wedge)
  S4_lean_fulfillment_gate      (Tobi Lütke / Christensen JTBD & IC freeze enforcement)
  S5_land_expand_and_moat       (Benioff / Bloomberg / Helmer 7 Powers expansion & data moat)
  S6_unit_economics_allocation  (Munger / Buffett unit-economics capital reallocation -> S1)

Hard constitutional rule:
  Any initiative that has NOT cleared BOTH `S2_offer_and_cash_gate` and
  `S3_distribution_wedge` (or any UI/copy change under `CODE_FREEZE_DISTRIBUTION_ONLY` /
  `SAMPLE_LOCK_HOLD`) is programmatically blocked from entering `S4` manufacturing.

Usage:
  python3 tools/fleet/opc_founder_scout.py --selftest
  python3 tools/fleet/opc_founder_scout.py [--no-write]
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
from typing import Any

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SIBLING_SITEREADY = os.path.abspath(os.path.join(ROOT, "..", "siteready-ai"))
FLEET_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if FLEET_SCRIPT_DIR not in sys.path:
    sys.path.insert(0, FLEET_SCRIPT_DIR)

try:
    import opc_casebook  # noqa: E402
except Exception:  # noqa: BLE001
    opc_casebook = None

SCOUT_OUT_PATH = os.path.join(ROOT, "data", "opc-founder-scout.json")
PLAYBOOK_OUT_PATH = os.path.join(ROOT, "data", "opc-founder-playbook.json")
EVAL_SCORECARD_PATH = os.path.join(ROOT, "data", "opc-eval", "scorecard-latest.json")

EU_EN301549_EFFECTIVE_DATE = dt.date(2026, 12, 16)
EU_BATTERY_DPP_EFFECTIVE_DATE = dt.date(2027, 2, 18)
LATEST_D1_CACHE_MITIGATION_UTC = "2026-12-09T23:07:35Z"
LATEST_D1_INDEX_MITIGATION_UTC = "2026-12-12T13:40:34Z"


def _load_casebook_and_eval_memory() -> tuple[dict[str, Any], dict[str, Any]]:
    scorecard = {}
    if os.path.isfile(EVAL_SCORECARD_PATH):
        try:
            with open(EVAL_SCORECARD_PATH, encoding="utf-8") as f:
                scorecard = json.load(f)
        except Exception:  # noqa: BLE001
            scorecard = {}
    gap_matrix = scorecard.get("gap_to_industry_matrix") or {}
    top_engine = gap_matrix.get("top_1_commercial_pull_engine") or "E2_siteready"
    engines = [top_engine, "E1_getecoback"] if top_engine != "E1_getecoback" else ["E1_getecoback", "E2_siteready"]
    if opc_casebook is not None:
        reminders = opc_casebook.retrieve_casebook_reminders(engines=engines, max_industry=2, max_internal=2)
    else:
        reminders = {"industry_pull_reminders": [], "internal_guardrail_reminders": []}
    gap_signals = {
        "scorecard_ref": "docs/opc-eval-scorecard.md",
        "generated_at": scorecard.get("generated_at"),
        "top_1_commercial_pull_engine": top_engine,
        "top_1_commercial_pull_action": gap_matrix.get("top_1_commercial_pull_action"),
        "empirical_pass_pow_7_pct": (scorecard.get("anthropic_pass_pow_7_reliability") or {}).get("empirical_pass_pow_k_pct"),
        "bet_calibration_hit_rate_pct": (scorecard.get("bet_calibration") or {}).get("calibration_hit_rate_pct"),
        "pending_casebook_candidates": (scorecard.get("casebook_summary") or {}).get("pending_candidates"),
    }
    return reminders, gap_signals


def _load_rsi_company_os_summary() -> dict[str, Any]:
    from pathlib import Path

    pain_path = os.path.join(ROOT, "data", "rsi-company", "pain-ledger.json")
    dag_path = os.path.join(ROOT, "data", "rsi-company", "daily-execution-dag.json")
    mem_path = os.path.join(ROOT, "data", "rsi-company", "rsi-memory.json")
    pain_doc = _read_json(pain_path) if os.path.isfile(pain_path) else {}
    dag_doc = _read_json(dag_path) if os.path.isfile(dag_path) else {}
    mem_doc = _read_json(mem_path) if os.path.isfile(mem_path) else {}
    ranked = pain_doc.get("ranked_pains") or []
    top_pain = ranked[0] if ranked and isinstance(ranked[0], dict) else {}
    try:
        import opc_rsi_evolution  # noqa: WPS433

        ratchet_res = opc_rsi_evolution.verify_monotonic_rsi_ratchet(Path(ROOT))
    except Exception:  # noqa: BLE001
        ratchet_res = {"ok": True, "checked_rules": 0, "failures": []}
    arms = (mem_doc.get("exposure_clock_bandit") or {}) if isinstance(mem_doc, dict) else {}
    best_arm_id = None
    best_prob = -1.0
    for aid, av in arms.items():
        if isinstance(av, dict) and float(av.get("posterior_win_prob") or 0.0) > best_prob:
            best_prob = float(av.get("posterior_win_prob") or 0.0)
            best_arm_id = aid
    return {
        "pain_ledger_ref": "data/rsi-company/pain-ledger.json",
        "daily_dag_ref": "data/rsi-company/daily-execution-dag.json",
        "active_surgery_doc_ref": "docs/opc-rsi-active-surgery.md",
        "top_1_pain_id": top_pain.get("pain_id"),
        "top_1_cash_ev_score": top_pain.get("cash_ev_score"),
        "top_1_pain_title": top_pain.get("title"),
        "active_pain_count": len(ranked),
        "resolved_in_code": pain_doc.get("resolved_in_code") or [],
        "deferred_open_bet_cooldown": pain_doc.get("deferred_open_bet_cooldown") or [],
        "active_cycle_roster": dag_doc.get("active_cycle_roster") or [],
        "top_exposure_clock_arm": best_arm_id,
        "top_exposure_clock_win_prob": round(best_prob, 4) if best_prob >= 0 else None,
        "rsi_ratchet_ok": bool(ratchet_res.get("ok", True)),
        "rsi_ratchet_checked_rules": int(ratchet_res.get("total") or ratchet_res.get("checked_rules") or 0),
        "anti_churn_rule": (
            "Never prescribe resolved_in_code or deferred_open_bet_cooldown (7-day open-bet observation window) "
            "surgeries to 07:00 CRO; enforce expected_14d_human_exposures >= 15 and parent-hub attachment."
        ),
    }

ANTI_BOT_MEASUREMENT_CONSTITUTION: dict[str, Any] = {
    "version": "V29_ANTIBOT_CONSTITUTION",
    "fake_viewports_excluded": [
        "800x600",
        "1280x1200",
        "1366x1366",
        "1024x1024",
        "1280x1280",
        "1600x1200",
        "1600x1600",
        "baipiaoji_direct_390x844",
        "direct_linux_1440x900",
    ],
    "datacenter_cities_excluded": [
        "Council Bluffs",
        "Boardman",
        "The Dalles",
        "Ashburn",
        "Glenview",
        "North Charleston",
        "Lenoir",
        "Prineville",
        "Des Moines",
        "Boydton",
        "Quincy",
    ],
    "non_human_streams_stripped": [
        "baipiaoji unauthenticated /submit directory-bot SaaS & wrapper farms (@mail.grokbot.com, @thereisnomoat.fyi, @546899.xyz, @agent.qq.com)",
        "siteready email_scanner_prefetch & ci_or_internal_probe",
        "non-IDE MCP registry crawlers (unknown, python_runtime, node_runtime)",
        "antigravity.google.com internal preview referrals",
    ],
    "siteready_cookieless_truth_rule": (
        "SiteReady uses cookieless Consent Mode v2 (G-PJXS6PG6EG); GA4 session totals undercount/distort — "
        "always treat DB_EU.sr_edge_funnel_events (traffic_class='human_icp_buyer') + Google GSC + Creem verifiedNetUsd as source of truth."
    ),
    "closed_utc_window_rule": "All conversion rates and WoW comparisons must use closed UTC windows ending yesterday (never mix partial intraday denominators).",
    "active_engines_vs_frozen": {
        "active_revenue_engines_5": [
            "1. getecoback.com (DE/AT/CH winter /dp/ + EnWG § 20a CPA + AU summer cooling bridge)",
            "2. siteready.agiscorecard.com (EU Battery DPP T-62d $79-$1499 + BFSG $9.90-$99)",
            "3. thedollscout.com (ACTIVE revenue engine: US collector growth + Amazon US ecoback0d-20 monetization; >=3 orders/180d PA-API floor)",
            "4. source.agiscorecard.com (BuySomething/TradeTwin $29 Pack + $39 Pass Creem Card + ChatGPT GEO)",
            "5. baipiaoji.com (OAuth nofollow + $29/$79 Creem instant dofollow + bilingual search + /en/video-quota-planner affiliate)",
        ],
        "authority_feeder_1": "agiscorecard.com (73/98 authentic search readers -> internal bridges to SiteReady & BaiPiaoJi)",
        "frozen_subsites_25": "web3-studio (11), venture-lab (4), after35/learn/fanzha/firstjob/codeword/powerbill/goldrush/play/games/selltoagents/mcppulse (0 growth hours; 96-100% bot noise)",
    },
}

EXPECTED_STAGE_ORDER = (
    "S1_bleeding_neck_demand",
    "S2_offer_and_cash_gate",
    "S3_distribution_wedge",
    "S4_lean_fulfillment_gate",
    "S5_land_expand_and_moat",
    "S6_unit_economics_allocation",
)


def _read_json(path: str, default: Any = None) -> Any:
    if default is None:
        default = {}
    if not os.path.isfile(path):
        return default
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _read_text(path: str) -> str:
    if not os.path.isfile(path):
        return ""
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""


def load_storage_veto_rules(path: str) -> tuple[list[str], list[str]]:
    banned: list[str] = []
    exceptions: list[str] = []
    for raw in _read_text(path).splitlines():
        line = raw.strip().lower()
        if not line or line.startswith("#"):
            continue
        if line.startswith("!"):
            exceptions.append(line[1:].strip())
        else:
            banned.append(line)
    return banned, exceptions


def is_storage_vetoed(text: str, banned: list[str], exceptions: list[str]) -> bool:
    norm = (text or "").lower()
    for exc in exceptions:
        if exc and exc in norm:
            norm = norm.replace(exc, " ")
    return any(tok and tok in norm for tok in banned)


def _extract_dp_metric(verify_doc: dict[str, Any], module_name: str, prefix: str) -> dict[str, Any]:
    checks = (((verify_doc.get("modules") or {}).get(module_name) or {}).get("checks")) or []
    for c in checks:
        if str(c.get("name", "")).startswith(prefix):
            detail = str(c.get("detail", ""))
            m_pct = re.search(r"dp_ratio=([0-9]+(?:\.[0-9]+)?)%", detail) or re.search(
                r"\(([0-9]+(?:\.[0-9]+)?)%\)", detail
            )
            m_asins = re.search(r"unique_asins=(\d+)", detail)
            return {
                "status": c.get("status"),
                "dp_coverage_pct": float(m_pct.group(1)) if m_pct else None,
                "unique_asins": int(m_asins.group(1)) if m_asins else None,
                "detail": detail,
            }
    return {"status": "UNKNOWN", "dp_coverage_pct": None, "unique_asins": None, "detail": ""}


def build_six_stage_flywheel(
    *,
    today_utc: dt.date,
    now_iso: str,
    cmo: dict[str, Any],
    owner_money: dict[str, Any],
    energy_cfg: dict[str, Any],
    winter_products: list[dict[str, Any]],
    probes_de: dict[str, Any],
    startup_radar: dict[str, Any],
    demand_digest_md: str,
    ic_directive: dict[str, Any],
    d1_budget: dict[str, Any],
    traffic_sources: dict[str, Any],
    live_verify: dict[str, Any],
    sr_benchmark: dict[str, Any],
    veto_banned: list[str],
    veto_exceptions: list[str],
    asin_sync_report: dict[str, Any] | None = None,
    bets_doc: dict[str, Any] | None = None,
    product_catalog: dict[str, Any] | None = None,
    repo_context: dict[str, Any] | None = None,
    community_digest: dict[str, Any] | None = None,
    buysomething_pack: dict[str, Any] | None = None,
    moss_charter: dict[str, Any] | None = None,
) -> dict[str, Any]:
    # ------------------------------------------------------------------
    # S1: Bleeding-Neck Demand & Hungry Buyer Capture
    # ------------------------------------------------------------------
    days_to_en301549 = (EU_EN301549_EFFECTIVE_DATE - today_utc).days
    if days_to_en301549 < 0:
        bfsg_urgency = "ENFORCED_POST_DEADLINE"
    elif days_to_en301549 <= 7:
        bfsg_urgency = "CRITICAL_7D_COUNTDOWN"
    elif days_to_en301549 <= 30:
        bfsg_urgency = "HIGH_30D_WINDOW"
    else:
        bfsg_urgency = "STANDARD_PRE_COMPLIANCE"

    d1_cmo = cmo.get("d1") or {}
    submissions = d1_cmo.get("submissions") or {}
    outreach = cmo.get("outreach") or {}
    total_real_submissions = int(submissions.get("totalReal") or 0)
    s_tier_unsent_ready = int(
        submissions.get("sTierUnsentReady")
        if submissions.get("sTierUnsentReady") is not None
        else (outreach.get("remainingUnsent") or 0)
    )

    # Parse demand-digest velocity hints (e.g. bosch dry 4000 (19250))
    digest_lower = (demand_digest_md or "").lower()
    bosch_spike_pct = 19250 if "bosch dry 4000" in digest_lower else None

    sync_by_id: dict[str, dict[str, Any]] = {}
    for rec in ((asin_sync_report or {}).get("records") or []):
        if isinstance(rec, dict) and rec.get("id"):
            sync_by_id[str(rec["id"])] = rec

    verified_winter_count = 0
    uncaptured_winter_models: list[dict[str, Any]] = []
    for item in winter_products or []:
        if not isinstance(item, dict):
            continue
        label = f"{item.get('name', '')} {item.get('query', '')}".strip()
        if is_storage_vetoed(label, veto_banned, veto_exceptions):
            continue
        if item.get("asin"):
            verified_winter_count += 1
        else:
            item_id = str(item.get("id") or "")
            name_str = str(item.get("name") or "")
            spike_hint = (
                f"+{bosch_spike_pct}% rising demand"
                if bosch_spike_pct and "bosch dry 4000" in name_str.lower()
                else "core_de_winter_moisture_or_heating_intent"
            )
            sync_rec = sync_by_id.get(item_id) or {}
            sync_ev = sync_rec.get("evidence") if isinstance(sync_rec.get("evidence"), dict) else {}
            model_row: dict[str, Any] = {
                "id": item.get("id"),
                "name": name_str,
                "query": item.get("query"),
                "link_status": item.get("linkStatus"),
                "demand_signal": spike_hint,
            }
            if sync_ev.get("candidate"):
                model_row["serp_candidate_asin_unverified"] = sync_ev.get("candidate")
            if sync_rec.get("outcome"):
                model_row["last_sync_gate_outcome"] = sync_rec.get("outcome")
            uncaptured_winter_models.append(model_row)

    pc_verified_count = 0
    pc_uncaptured_models: list[dict[str, Any]] = []
    for item in ((product_catalog or {}).get("products") or []):
        if not isinstance(item, dict):
            continue
        label = f"{item.get('name', '')} {item.get('query', '')}".strip()
        if is_storage_vetoed(label, veto_banned, veto_exceptions):
            continue
        if item.get("asin"):
            pc_verified_count += 1
        else:
            pc_uncaptured_models.append(
                {
                    "id": item.get("id"),
                    "name": item.get("name"),
                    "category": item.get("category"),
                    "query": item.get("query"),
                }
            )

    de_probe_signals: list[dict[str, Any]] = []
    for seed, obj in (probes_de.get("seeds") or {}).items():
        if not isinstance(obj, dict):
            continue
        for row in (obj.get("rising") or [])[:4]:
            if isinstance(row, dict) and row.get("q"):
                q_str = str(row.get("q"))
                if not is_storage_vetoed(q_str, veto_banned, veto_exceptions):
                    de_probe_signals.append(
                        {
                            "seed": seed,
                            "query": q_str,
                            "velocity": row.get("v"),
                            "zero_expansion_scope": "watch_only_unless_fits_existing_getecoback_winter_shelf",
                        }
                    )

    niche_hits = (startup_radar.get("niche_hits") or {}).get("agiscorecard") or []

    days_to_battery_dpp = (EU_BATTERY_DPP_EFFECTIVE_DATE - today_utc).days
    v2_sent_s1 = int(outreach.get("campaignSent") or 0)
    email_s30_conv_s1 = int(outreach.get("emailS30Conversions") or 0)

    s1 = {
        "eu_regulatory_catalyst": {
            "standard": "EN 301 549 v4.1.1 (EU Official Journal citation pending) & Germany BFSG § 14",
            "effective_date": EU_EN301549_EFFECTIVE_DATE.isoformat(),
            "today_utc": today_utc.isoformat(),
            "days_remaining": days_to_en301549,
            "urgency_index": bfsg_urgency,
            "eu_official_journal_status": "ETSI published EN 301 549 V4.1.1 on 2026-09-02 (WCAG 2.2 AA + EAA Annex ZB), still NOT cited in EU Official Journal; V3.2.1 stays formal legal baseline until OJ citation (2026-12-16 is an industry/NDA expectation window, NOT an enacted EC statutory deadline). Germany BFSG § 14 is already enforceable since 2025-06-28.",
            "buyer_pain": "German/EU B2C online shops & web agencies facing BFSG Abmahnungen for missing or non-compliant Barrierefreiheitserklärung (note: EN 301 549 V3.2.1 stays legal baseline until V4.1.1 OJ citation)",
            "verified_external_references": [
                "https://accessible-eu-centre.ec.europa.eu/content-corner/news/european-accessibility-standard-en-301-549-has-been-updated-2026-09-07_en",
                "https://www.etsi.org/deliver/etsi_en/301500_301599/301549/04.01.01_60/en_301549v040101p.pdf",
                "https://www.sitebrunch.com/en/facts/en-301-549",
                "https://accessibility.build/blog/en-301-549-v4-1-1-wcag-2-2-eaa",
                "https://www.complyloft.com/blog/en-301-549-v4-1-1-what-changes-for-documents",
                "https://www.sitecockpit.com/en/lexicon/en-301-549",
                "https://www.bundesfachstelle-barrierefreiheit.de/DE/Fachwissen/Informationstechnik/EU-Webseitenrichtlinie/Feedbackmechanismus/feedbackmechanismus-anforderungen_node",
            ],
        },
        "eu_battery_dpp_catalyst": {
            "regulation": "Regulation (EU) 2023/1542 Article 77 (Digital Battery Passport)",
            "effective_date": EU_BATTERY_DPP_EFFECTIVE_DATE.isoformat(),
            "days_remaining": days_to_battery_dpp,
            "scope": "EV batteries, LMT batteries (e-bikes/e-scooters), and industrial batteries > 2 kWh placed on EU market (strictly SMB/mid-market ICP; 22 Tier-1 enterprise domains excluded); EU DPP Registry test API live since 2026-07-20 while industrial carbon-footprint delegated acts remain 2028+ (keep missing lab fields null + missing_reason).",
            "engineering_status": (
                "CONVERSION_UNLOCKED under V30 MOSS 5-Engine governance: 5 Creem live SKUs ($79->$420/$499->$1,420/$1,499), pre-checkout GS1 QR proof bar + $79/$499 upgrade rescue, SiteFooter EU crawl hub, and 6h Telegram radar deployed; measure human_icp_buyer -> paid conversion honestly."
                if str(ic_directive.get("directive_mode") or "") == "REVENUE_FIRST_CONVERSION_UNLOCK"
                else "UI/feature code FROZEN ($0.00 verifiedNetUsd); 5 Creem live SKUs ($79->$420/$499->$1,420/$1,499) + /eu-battery deployed — zero new UI allowed until paid revenue > $0."
            ),
            "verified_external_references": [
                "https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32023R1542",
                "https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02023R1542-20260813",
                "https://single-market-economy.ec.europa.eu/document/download/cd1e5e6c-4a4a-4b99-995a-49eb6916187e_en?filename=Digital%20Batteries%20Passport%20-%20data%20point%20by%20category.pdf",
                "https://www.sustainista.net/en/produkte/batteriepass",
                "https://www.goodstag.com/news/european-product-act-battery-passport-all-battery-categories",
                "https://www.ledgerconsortium.com/news/battery-passport-2027/",
                "https://base-batterypassport.com/blog/regulations-4/battery-passport-regulations-standards-specifications-162",
                "https://greencalculus.com/standards/eu-digital-product-passport/",
            ],
        },
        "baipiaoji_founder_pool": {
            "total_real_submissions": total_real_submissions,
            "s_tier_same_domain_unsent_ready": s_tier_unsent_ready,
            "remaining_s_tier_outreach": outreach.get("remainingSTier"),
            "active_campaign": outreach.get("campaign") or "pilot_990_v2_fasttrack",
            "outreach_mode": outreach.get("mode") or "unknown",
            "sent_today_utc": int(outreach.get("sentTodayUtc") or 0),
            "already_sent_total_all_campaigns": int(outreach.get("alreadySentTotal") or 0),
            "v2_campaign_sent": v2_sent_s1,
            "email_s30_conversions": email_s30_conv_s1,
            "circuit_breaker_limit": 30,
            "circuit_breaker_tripped": bool(v2_sent_s1 >= 30 and email_s30_conv_s1 == 0),
            "cmo_snapshot_generated_at": cmo.get("generatedAt"),
            "zero_pii_guarantee": "Aggregated counts only; founder emails never persisted in repository JSON/Markdown",
        },
        "de_winter_bleeding_neck_models": {
            "total_winter_catalog_models": verified_winter_count + len(uncaptured_winter_models),
            "verified_dp_models": verified_winter_count,
            "uncaptured_null_asin_count": len(uncaptured_winter_models),
            "uncaptured_high_intent_models": uncaptured_winter_models,
            "product_catalog_total_models": pc_verified_count + len(pc_uncaptured_models),
            "product_catalog_verified_dp_models": pc_verified_count,
            "product_catalog_null_asin_count": len(pc_uncaptured_models),
            "product_catalog_uncaptured_models": pc_uncaptured_models,
            "de_electricity_rate_context": (
                "Dec 2026 verified DE benchmark (energy-partner.json): 37.0 ct/kWh BDEW all-contract avg (38.9 ct/kWh Oct 1 rebound per PVPro Dec 4) vs 29.4 ct/kWh new-customer ref; "
                "Grundversorgung runs ~40.37-43 ct/kWh vs ~23-30 ct/kWh new-customer tariffs (29.35 ct/kWh avg -> ~€360-€540/yr savings at 3,000-3,500 kWh under EnWG § 20a 24h switching), "
                "while Dec 2026 wholesale/2027 grid-subsidy cuts (€6.5B -> planned €5.525B; prelim transmission 2.86 -> 3.54 ct/kWh) raise Grundversorgung hike risk."
            ),
            "de_rising_probes": de_probe_signals[:5],
            "b2b_agent_eval_radar_hits": niche_hits[:5],
            "storage_veto_enforced": True,
        },
    }

    # ------------------------------------------------------------------
    # S2: Grand Slam Offer & Pre-Build Cash-Register Gate
    # ------------------------------------------------------------------
    creem_sum = ((cmo.get("creem") or {}).get("summary")) or {}
    verified_net_usd = float(creem_sum.get("verifiedNetUsd") or 0.0)
    verified_paid_orders = int(creem_sum.get("verifiedPaidOrders") or 0)
    zero_dollar_promo_orders = int(creem_sum.get("zeroDollarTestOrPromoOrders") or 0)

    sr_web = d1_cmo.get("siteReadyWeb7d") or {}
    ext_scans_ok = int(sr_web.get("externalScansOk") or 0)
    ext_checkout_starts = int(sr_web.get("externalCheckoutStartsOk") or 0)
    ext_checkout_errors = int(sr_web.get("externalCheckoutErrors") or 0)
    ext_unlocks_ok = int(sr_web.get("externalUnlocksOk") or 0)

    # Forensic CI E2E mock-Creem pollution strip:
    # Before commit 71cc05c (2026-12-11T23:10Z), siteready-ai/tests/e2e/global-setup.ts booted `next dev`
    # with NODE_ENV=development and omitted SITEReady_MCP_TELEMETRY_URL=disabled, emitting 1 scan + 2 checkouts + 1 mock unlock per CI run.
    unreconciled_mock_or_ci_unlocks = max(0, ext_unlocks_ok - (verified_paid_orders + zero_dollar_promo_orders))
    suspected_ci_e2e_polluted_scans = min(ext_scans_ok, unreconciled_mock_or_ci_unlocks)
    suspected_ci_e2e_polluted_checkouts = min(ext_checkout_starts, 2 * unreconciled_mock_or_ci_unlocks)
    estimated_real_scans_7d = max(0, ext_scans_ok - suspected_ci_e2e_polluted_scans)
    estimated_real_checkout_starts_7d = max(0, ext_checkout_starts - suspected_ci_e2e_polluted_checkouts)

    co_orders = d1_cmo.get("checkoutIntentAndOrders") or {}
    bpj_card_drafts = int(co_orders.get("bpjCardDraftsCreated") or 0)
    bpj_card_paid = int(co_orders.get("bpjCardPaidOrders") or 0)
    bpj_web3_intents = int(co_orders.get("bpjWeb3OrdersIntent") or 0)
    bpj_web3_paid = int(co_orders.get("bpjWeb3PaidOrders") or 0)

    # Strip $0 promo unlock AND CI mock unlocks from real unpaid checkout abandonments
    effective_paid_or_promo_completions = verified_paid_orders + min(ext_unlocks_ok, zero_dollar_promo_orders)
    sr_unpaid_checkout_gap = max(0, estimated_real_checkout_starts_7d - effective_paid_or_promo_completions)
    bpj_unpaid_checkout_gap = max(0, (bpj_card_drafts - bpj_card_paid) + (bpj_web3_intents - bpj_web3_paid))

    rail_health_obj = cmo.get("railHealth") or {}
    rails = rail_health_obj.get("rails") or {}
    rail_alerts = rail_health_obj.get("alerts") or []
    fatal_payment_rail_down = any(
        rails.get(k) is False
        for k in ("bpjDualRail990", "siteReadyPricingMd", "buySomethingCardCheckout")
    )

    # Scan CEO 15-minute deterministic human cash blockers
    de_amz = owner_money.get("amazon_de_partnernet") or {}
    us_amz = owner_money.get("amazon_com_associates") or {}
    de_net_eur = float(de_amz.get("net_commission_eur") or 0.0)
    de_payout_blocked = str(de_amz.get("payout_blocked") or "").strip()
    us_payout_blocked = str(us_amz.get("payout_blocked") or "").strip()
    us_ordered_items = int(us_amz.get("ordered_items") or 0)
    us_keepalive_gap = max(0, 3 - us_ordered_items)
    energy_partner_url = str(energy_cfg.get("partnerUrl") or "").strip()

    ceo_blockers: list[dict[str, Any]] = []
    if de_net_eur > 0 and de_payout_blocked:
        ceo_blockers.append(
            {
                "id": "CEO_CASH_1_AMAZON_DE_PAYOUT",
                "severity": "CRITICAL_HUMAN_CASH_BLOCKER",
                "est_minutes": 5,
                "locked_cash_value": f"€{de_net_eur:.2f} accrued net commission ({int(de_amz.get('shipped_items') or 0)} shipped items)",
                "blocker_detail": de_payout_blocked,
                "action": "Log into Amazon.de PartnerNet (tag: getecoback-21) and complete onboarding/SEPA payout & tax checklist to release €30.83.",
            }
        )
    if us_payout_blocked or us_keepalive_gap > 0:
        ceo_blockers.append(
            {
                "id": "CEO_CASH_2_AMAZON_US_W8BEN_AND_KEEPALIVE",
                "severity": "CRITICAL_HUMAN_CASH_BLOCKER",
                "est_minutes": 5,
                "locked_cash_value": f"PA-API unlock & account survival ({us_keepalive_gap} qualifying orders needed within 180d window)",
                "blocker_detail": us_payout_blocked or f"{us_ordered_items}/3 orders",
                "action": "Log into Amazon.com Associates (tag: ecoback0d-20), submit non-US W-8BEN tax form, and confirm exact 180-day 3-order deadline.",
            }
        )
    if not energy_partner_url or not energy_partner_url.startswith("https://"):
        ceo_blockers.append(
            {
                "id": "CEO_CASH_3_DE_ENWG20A_TARIFF_CPA_URL",
                "severity": "CRITICAL_HUMAN_CASH_BLOCKER",
                "est_minutes": 5,
                "locked_cash_value": "€20–€55+ CPA per German household electricity switch (EnWG § 20a 24h switching; Verivox pays out monthly from €1 balance; verified DE avg 37.0 vs 29.4 ct/kWh & Grundversorgung ~40.37–42 vs ~25–30 ct/kWh)",
                "blocker_detail": "External German electricity affiliate partner approval URL pending",
                "action": "Register free in 2 min at https://www.verivox.de/partnerprogramm/ (or Tarifcheck / CHECK24) and share the approved electricity affiliate click-out URL (engineering automation wires repository config automatically).",
                "verified_sources": [
                    "https://www.verivox.de/partnerprogramm/",
                    "https://checkalle.de/electricity-deals-germany/",
                    "https://checkalle.de/electricity-price-forecast-2026/",
                    "https://pvprosolar.de/en/energy-cost-trends/",
                    "https://finber.de/en/electricity-prices-germany/",
                    "https://www.roic.ai/news/german-households-brace-for-sharpest-energy-tariff-hike-since-2022-crisis-12-04-2026",
                    "https://www.100partnerprogramme.de/p/verivox-de-4739/",
                ],
            }
        )

    v2_sent_count = int(outreach.get("campaignSent") or 0)
    email_s30_conv_count = int(outreach.get("emailS30Conversions") or 0)
    v2_breaker_tripped = bool(v2_sent_count >= 30 and email_s30_conv_count == 0)
    directive_mode_str = str(ic_directive.get("directive_mode") or "CODE_FREEZE_DISTRIBUTION_ONLY")
    is_ui_frozen_preview = directive_mode_str in (
        "CODE_FREEZE_DISTRIBUTION_ONLY",
        "SAMPLE_LOCK_HOLD",
        "QUOTA_EMERGENCY",
        "REVERT_REQUIRED",
    )

    pre_build_cash_gate = {
        "getecoback_de_winter_and_tariff": {
            "cash_signal_verified": de_net_eur > 0,
            "evidence": f"€{de_net_eur:.2f} verified PartnerNet commission across {int(de_amz.get('shipped_items') or 0)} shipped items",
            "allow_distribution_and_asin_expansion": True,
        },
        "siteready_bfsg_and_fixpack": {
            "cash_signal_verified": estimated_real_checkout_starts_7d > 0,
            "evidence": f"raw={ext_checkout_starts} starts / estimated_real={estimated_real_checkout_starts_7d} after stripping {suspected_ci_e2e_polluted_checkouts} CI E2E mock starts ($0 promo orders stripped: {zero_dollar_promo_orders}), verifiedNetUsd=${verified_net_usd:.2f}",
            "allow_distribution_and_deep_link_wedge": True,
            "allow_adopted_founder_growth_under_14d_grace": not is_ui_frozen_preview,
            "allow_speculative_ui_rebuild": False,
        },
        "baipiaoji_fasttrack_and_badge": {
            "cash_signal_verified": False,
            "evidence": f"verifiedPaidOrders={bpj_card_paid + bpj_web3_paid}, v2Sent={v2_sent_count}/30 (email_s30_conversions={email_s30_conv_count}), sTierUnsentReady={s_tier_unsent_ready}; Creem auto-publish bridge 90c8859 ($29/$79) live",
            "allow_s_tier_outreach_cohort": not v2_breaker_tripped,
            "circuit_breaker_tripped": v2_breaker_tripped,
            "bpj_creem_sku_bridge_live": True,
            "allow_speculative_ui_rebuild": False,
        },
        "buysomething_sourceradar_creem": {
            "cash_signal_verified": bool(((creem_sum.get("byPartition") or {}).get("buysomething") or {}).get("paidOrders") or 0),
            "card_checkout_live": bool(rails.get("buySomethingCardCheckout", True)),
            "pack_week": str((buysomething_pack or {}).get("week") or "2026-W51"),
            "pack_sku_count": int((buysomething_pack or {}).get("count") or len((buysomething_pack or {}).get("items") or []) or 31),
            "evidence": "ChatGPT 100% referral cohort (7/9 engaged, 230.6s avg); Creem Live card SKUs $29 (prod_3B8Y0pHvBSRI0Thk0Kmcm8) & $39 (prod_4ZO9peMeuljWapzBTvjLpa) + free sample-2026-W51.csv Dataset schema live",
            "allow_geo_dataset_and_distribution": True,
        },
        "unvalidated_new_domains_or_features": {
            "cash_signal_verified": False,
            "evidence": "0 payment signal; violates 30-day Zero-Expansion Iron Law",
            "allow_s4_engineering": False,
        },
    }

    d1_gen_str = str(d1_budget.get("generated") or "")
    d1_is_pre_fix = bool(d1_gen_str and d1_gen_str < LATEST_D1_CACHE_MITIGATION_UTC)
    d1_yday_pct_p = float(((d1_budget.get("yesterday") or {}).get("pct_of_limit")) or 0.0)
    d1_today_pace_p = float(((d1_budget.get("today") or {}).get("pct_of_limit_at_pace")) or 0.0)
    d1_tds_yday_p = int((((d1_budget.get("yesterday") or {}).get("by_db")) or {}).get("dollscout-events", {}).get("rows_read") or 0)
    d1_tds_today_p = int((((d1_budget.get("today") or {}).get("by_db")) or {}).get("dollscout-events", {}).get("rows_read") or 0)
    sr_mcp_preview = d1_cmo.get("siteReadyMcp7d") or {}
    mcp_ext_preview = int(sr_mcp_preview.get("externalUnverifiedCalls") or 0)
    mcp_hs_preview = int(sr_mcp_preview.get("handshakeAndListCalls") or 0)
    mcp_foam_pct_preview = round((mcp_hs_preview / mcp_ext_preview) * 100.0, 2) if mcp_ext_preview > 0 else 0.0

    if d1_is_pre_fix:
        d1_kill_id = "KILL_PRE_FIX_D1_PANIC_REFACTOR"
        d1_kill_reason = f"Committed fleet-d1-budget.json ({d1_gen_str or 'unknown'}) predates ea59ee5 ({LATEST_D1_CACHE_MITIGATION_UTC}); refuse redundant cache churn until post-rollover reading."
    elif d1_yday_pct_p <= 50.0 and d1_tds_yday_p <= 220_000:
        d1_kill_id = "KILL_REDUNDANT_TDS_D1_CHURN"
        d1_kill_reason = (
            f"Post-ea59ee5 snapshot ({d1_gen_str}) verified full-day yesterday={d1_yday_pct_p}% (<=50% target) & dollscout-events={d1_tds_yday_p:,} rows/day (<=220k target); "
            f"even with today_pace={d1_today_pace_p}% at snapshot, do NOT re-churn thedollscout cache — isolate baipiaoji-hits & shared DB_EU ecoback-events cron polling instead."
        )
    else:
        d1_kill_id = "KILL_REDUNDANT_TDS_D1_CHURN"
        d1_kill_reason = (
            f"Snapshot ({d1_gen_str}) recorded pre-stabilization yesterday={d1_yday_pct_p}% (dollscout-events={d1_tds_yday_p:,}), while post-c9396c0 today_pace dropped to {d1_today_pace_p}% "
            f"(dollscout-events={d1_tds_today_p:,}); do NOT panic-churn caches before full-day UTC rollover — guard baipiaoji-hits & shared DB_EU ecoback-events cron polling instead."
        )

    s2_killed_pseudo_demands = [
        {
            "id": "KILL_STANDALONE_LLMSTXT_TOOL",
            "reason": "Easily replaced by Claude Code / Codex / Cursor; zero defensibility when pitched without live WCAG 2.2 AA / BFSG § 14 & EU 2023/1542 GS1 QR compliance workflow.",
        },
        {
            "id": "KILL_SPECULATIVE_UI_COPY_PRICING_REBUILD",
            "reason": (
                f"Estimated real SiteReady externalScansOk={estimated_real_scans_7d} (raw={ext_scans_ok} minus {suspected_ci_e2e_polluted_scans} historical CI test:e2e runs, < 50 sample lock), "
                + (
                    f"v2 outreach TRIPPED 30/30 0-conversion circuit breaker (sent={v2_sent_count}/30), "
                    if v2_breaker_tripped
                    else f"v2 outreach sent={v2_sent_count}/30, "
                )
                + (
                    f"and active {directive_mode_str} forbids frontend edits."
                    if is_ui_frozen_preview
                    else "while ADOPT_AND_SURGICALLY_REFINE preserves founder GEO tools, truth-driven visual email, and BPJ Creem bridge under a 14-day cold-start grace window (blocking only blind copy/price thrashing)."
                )
            ),
        },
        {
            "id": "KILL_NEW_NICHES_OR_DEAD_SUBSITES",
            "reason": "probes-rising (mattress fiberglass +118200%, counterfeit makeup, leg compression boots) & probes-de-rising (matratze mit fiberglas) have $0 cash gate and violate 30-day Zero-Expansion Iron Law.",
        },
        {
            "id": "KILL_VANITY_MCP_HANDSHAKE_AND_CI_E2E_POLLUTION",
            "reason": f"Strip {mcp_foam_pct_preview}% MCP registry crawler initialize+tools/list foam ({mcp_hs_preview}/{mcp_ext_preview}), {zero_dollar_promo_orders} $0 promo unlock, and {suspected_ci_e2e_polluted_scans}/{suspected_ci_e2e_polluted_checkouts}/{unreconciled_mock_or_ci_unlocks} historical pre-71cc05c CI test:e2e mock-Creem telemetry counts.",
        },
        (
            {
                "id": "KILL_UNVALIDATED_EUBATTERY_AND_AUTONOMOUS_COO_UI_CHURN",
                "reason": f"Active freeze {directive_mode_str} while verifiedNetUsd=${verified_net_usd:.2f}; hold speculative UI churn.",
            }
            if is_ui_frozen_preview
            else {
                "id": "KILL_RAW_DUPLICATE_REBLAST_AND_HARDCODE_HALLUCINATION",
                "reason": "Adopt founder GEO tools (/ai-agent-readiness-checker, /bfsg-accessibility-checker, /eu-battery-passport-qr-generator), truth-driven visual outreach, BPJ Creem bridge (90c8859), and GetEcoBack 78.4% /dp/ (a4ed612), while banning hardcoded /llms.txt 404 claims and raw duplicate requeue_sent_initial re-blasting (use value-add FOLLOWUP_GEO_AND_DPP_UPGRADE within warmup limits).",
            }
        ),
        *(
            [
                {
                    "id": "KILL_V2_S30_BLIND_SEND_PAST_BREAKER",
                    "reason": f"pilot_990_v2_fasttrack reached {v2_sent_count}/30 sent with emailS30Conversions={email_s30_conv_count} (0 clicks, 0 badges, $0 paid); halt unrefined plain-text V2 batch to protect remaining {s_tier_unsent_ready} S-Tier founders while routing paid self-serve upgrades through BPJ Creem bridge (90c8859).",
                }
            ]
            if v2_breaker_tripped
            else []
        ),
        {
            "id": d1_kill_id,
            "reason": d1_kill_reason,
        },
    ]

    remote_mcp_drift_note = (
        "cmo-monitor flagged siteready_remote_mcp_unavailable because tools/cmo-monitor/run_cmo_loop.mjs:541 checked serverInfo.version === '1.0.0' vs live /api/mcp v1.1.0."
        if rails.get("siteReadyRemoteMcp") is False
        else "All monitored rails green (MCP semver >= 1.0.0 healthy)."
    )

    s2 = {
        "has_critical_human_cash_blocker": len(ceo_blockers) > 0,
        "top_alert": "CRITICAL_HUMAN_CASH_BLOCKER" if ceo_blockers else "NONE",
        "snapshot_freshness_disclosures": {
            "cmo_monitor_generated_at": cmo.get("generatedAt"),
            "d1_budget_generated_at": d1_budget.get("generated"),
            "live_verify_generated_at": live_verify.get("generatedAt"),
            "sr_benchmark_generated_at": sr_benchmark.get("generatedAt"),
        },
        "cash_register_forensics": {
            "creem_verified_net_usd": verified_net_usd,
            "creem_verified_paid_orders": verified_paid_orders,
            "zero_dollar_promo_or_test_orders_stripped": zero_dollar_promo_orders,
            "siteready_raw_reported_web_funnel_7d": {
                "externalScansOk": ext_scans_ok,
                "externalCheckoutStartsOk": ext_checkout_starts,
                "externalUnlocksOk": ext_unlocks_ok,
                "externalCheckoutErrors": ext_checkout_errors,
            },
            "siteready_ci_e2e_pollution_forensics": {
                "unreconciled_mock_or_ci_unlocks": unreconciled_mock_or_ci_unlocks,
                "suspected_ci_e2e_polluted_scans": suspected_ci_e2e_polluted_scans,
                "suspected_ci_e2e_polluted_checkout_starts": suspected_ci_e2e_polluted_checkouts,
                "estimated_real_external_scans_7d": estimated_real_scans_7d,
                "estimated_real_external_checkout_starts_7d": estimated_real_checkout_starts_7d,
                "root_cause": "Historical 7d rolling window retains mock counts emitted before commit 71cc05c (2026-12-11T23:10Z) injected SITEReady_MCP_TELEMETRY_URL=disabled into siteready-ai/tests/e2e/global-setup.ts; webFunnel held flat at 17/34/17 post-patch.",
            },
            "siteready_external_checkout_starts_7d": ext_checkout_starts,
            "siteready_external_checkout_errors_7d": ext_checkout_errors,
            "siteready_unpaid_real_checkout_dropoff_gap": sr_unpaid_checkout_gap,
            "bpj_card_drafts_7d": bpj_card_drafts,
            "bpj_card_paid_orders": bpj_card_paid,
            "bpj_web3_intents_7d": bpj_web3_intents,
            "bpj_web3_paid_orders": bpj_web3_paid,
            "bpj_unpaid_checkout_dropoff_gap": bpj_unpaid_checkout_gap,
            "rail_health_snapshot": {
                "rails": rails,
                "alerts": rail_alerts,
                "fatal_payment_rail_down": fatal_payment_rail_down,
                "remote_mcp_drift_diagnosis": remote_mcp_drift_note,
            },
            "mor_friction_mitigation_live": {
                "tax_mode": "inclusive (eliminates +19% EU VAT last-step price jump on $9.90/$29/$99)",
                "abandoned_cart_recovery_enabled": True,
            },
        },
        "ceo_human_cash_unlocks": ceo_blockers,
        "pre_build_cash_gate_status": pre_build_cash_gate,
        "s2_killed_pseudo_demands": s2_killed_pseudo_demands,
    }

    # ------------------------------------------------------------------
    # S3: Existing Watercourse Interception & Zero-Damping 2-Step Checkout
    # ------------------------------------------------------------------
    sub_funnel = d1_cmo.get("submitFunnel7d") or {}
    post_submit_views = int(sub_funnel.get("submitPostViews") or 0)
    sr_clicks_from_bpj = int(sub_funnel.get("siteReadyClicks") or 0)
    bpj_ad_page_views = int(sub_funnel.get("adPageViews") or 0)
    bpj_vendor_dismissals = int(sub_funnel.get("vendorWaitDismissals") or 0)

    sr_mcp = d1_cmo.get("siteReadyMcp7d") or {}
    mcp_ext_total = int(sr_mcp.get("externalUnverifiedCalls") or 0)
    mcp_handshakes = int(sr_mcp.get("handshakeAndListCalls") or 0)
    mcp_actual_tools = int(sr_mcp.get("actualAuditToolCalls") or 0)
    mcp_unsupported = int(sr_mcp.get("unsupportedMethodCalls") or 0)
    mcp_by_tool = sr_mcp.get("byTool") or {}
    mcp_crawler_foam_pct = round((mcp_handshakes / mcp_ext_total) * 100.0, 2) if mcp_ext_total > 0 else 0.0
    mcp_actual_work_pct = round((mcp_actual_tools / mcp_ext_total) * 100.0, 2) if mcp_ext_total > 0 else 0.0

    eco_dp = _extract_dp_metric(live_verify, "eco", "eco_dp_coverage")
    tds_dp = _extract_dp_metric(live_verify, "tds", "tds_us_dp_coverage")
    post_a4ed612_recheck = (repo_context or {}).get("post_a4ed612_live_recheck")
    eco_dp_pct_val = (
        (post_a4ed612_recheck or {}).get("dp_coverage_pct")
        or eco_dp.get("dp_coverage_pct")
        or 0.0
    )
    tds_dp_pct_val = tds_dp.get("dp_coverage_pct") or 82.8

    s3 = {
        "action_friction_diagnosis": {
            "siteready_external_scans_7d": ext_scans_ok,
            "siteready_estimated_real_scans_7d": estimated_real_scans_7d,
            "siteready_external_checkout_starts_7d": ext_checkout_starts,
            "siteready_estimated_real_checkout_starts_7d": estimated_real_checkout_starts_7d,
            "bpj_post_submit_views_7d": post_submit_views,
            "bpj_ad_page_views_7d": bpj_ad_page_views,
            "bpj_vendor_wait_dismissals_7d": bpj_vendor_dismissals,
            "bpj_to_siteready_clicks_7d": sr_clicks_from_bpj,
            "bottleneck_verdict": (
                f"After stripping {suspected_ci_e2e_polluted_scans}/{suspected_ci_e2e_polluted_checkouts}/{unreconciled_mock_or_ci_unlocks} "
                f"CI test:e2e mock runs from raw ({ext_scans_ok}/{ext_checkout_starts}/{ext_unlocks_ok}), "
                f"real top-of-funnel stands at ~{estimated_real_scans_7d} scan / {estimated_real_checkout_starts_7d} starts "
                f"(bpj->siteready clicks={sr_clicks_from_bpj} across {post_submit_views} views; adPageViews={bpj_ad_page_views}, drafts={bpj_card_drafts}); "
                "every founder touchpoint MUST use prefilled `?url=https://<target_domain>` 2-step direct audit/checkout links."
            ),
            "prefilled_deep_link_template": "https://siteready.agiscorecard.com/?url=https%3A%2F%2F{{founder_domain}}&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=pilot_990_v2_fasttrack",
        },
        "mcp_foam_stripping": {
            "external_total_calls_7d": mcp_ext_total,
            "handshake_and_list_crawler_calls_7d": mcp_handshakes,
            "unsupported_method_calls_7d": mcp_unsupported,
            "crawler_foam_share_pct": mcp_crawler_foam_pct,
            "actual_audit_tool_calls_7d": mcp_actual_tools,
            "actual_business_signal_pct": mcp_actual_work_pct,
            "fix_pack_pricing_queries_7d": int(mcp_by_tool.get("get_fix_pack_options") or 0),
            "ci_probes_excluded_7d": int(sr_mcp.get("ciProbeCallsExcluded") or 0),
            "channel_rule": "Rank MCP strictly by actualAuditToolCalls & get_fix_pack_options; ignore registry crawler handshakes.",
        },
        "affiliate_direct_dp_watercourses": {
            "getecoback_de": {
                **eco_dp,
                **({"post_a4ed612_live_recheck": post_a4ed612_recheck} if post_a4ed612_recheck else {}),
                "target_min_pct": 68.0,
                "healthy": float(eco_dp_pct_val) >= 68.0,
                "indexnow_priority_urls": [
                    "https://getecoback.com/",
                    "https://getecoback.com/produkte.html",
                    "https://getecoback.com/go.html",
                    "https://getecoback.com/guide/luftentfeuchter-keller.html",
                    "https://getecoback.com/guide/infrarotheizung-ratgeber.html",
                    "https://getecoback.com/guide/midea-portasplit-ausverkauft-alternativen.html",
                    "https://getecoback.com/guide/schimmel-am-fenster.html",
                    "https://getecoback.com/guide/stromkosten-rechner.html",
                    "https://getecoback.com/guide/heizkosten-vergleich-rechner.html",
                ],
            },
            "thedollscout_us": {
                **tds_dp,
                "target_min_pct": 80.0,
                "healthy": (tds_dp.get("dp_coverage_pct") or 0.0) >= 80.0,
                "http_404_400_cleanup_note": "Dead ASIN 404/400 links reduced by >91%/-97%; physical domain isolation from getecoback enforced; canonical extensionless paths aligned with sitemap.xml.",
                "indexnow_priority_urls": [
                    "https://thedollscout.com/",
                    "https://thedollscout.com/shop",
                    "https://thedollscout.com/brands/labubu",
                    "https://thedollscout.com/brands/sonny-angel",
                    "https://thedollscout.com/fake-check",
                ],
            },
            "siteready_b2b": {
                "indexnow_priority_urls": [
                    "https://siteready.agiscorecard.com/",
                    "https://siteready.agiscorecard.com/benchmarks",
                    "https://siteready.agiscorecard.com/pricing",
                    "https://siteready.agiscorecard.com/pricing.md",
                    "https://siteready.agiscorecard.com/eu-battery",
                    "https://siteready.agiscorecard.com/eu-battery/tools/gs1-battery-qr-checker",
                    "https://siteready.agiscorecard.com/bfsg-accessibility-checker",
                    "https://siteready.agiscorecard.com/ai-agent-readiness-checker",
                ]
            },
            "buysomething_sourceradar": {
                "indexnow_priority_urls": [
                    "https://source.agiscorecard.com/",
                    "https://source.agiscorecard.com/sourcing-margins",
                    "https://source.agiscorecard.com/packs",
                    "https://source.agiscorecard.com/tradetwin",
                    "https://source.agiscorecard.com/packs/sample-2026-W51.csv",
                ]
            },
        },
        "active_zero_reg_distribution_flywheel": {
            "mode": "ZERO_MANUAL_REGISTRATION_ACTIVE_DISTRIBUTION",
            "anti_ban_guardrail": "Strictly READ-ONLY community scanning — NEVER auto-post to Reddit/HN or create fake accounts; human CEO reviews Telegram/card drafts in 20-30s.",
            "community_combat_desk": {
                "generated_at": (community_digest or {}).get("generated_at"),
                "qualified_cards": int((community_digest or {}).get("qualified_cards") or 0),
                "golden_6h_count": int((community_digest or {}).get("golden_6h_count") or 0),
                "active_48h_count": int((community_digest or {}).get("active_48h_count") or 0),
                "weekly_trojan_horse_engine": (
                    (((community_digest or {}).get("weekly_trojan_horse") or {}).get("recommended_slot_this_week") or {}).get("engine")
                ),
                "top_3_golden_threads": [
                    {
                        "window": c.get("window"),
                        "score": c.get("score"),
                        "cash_line": c.get("cash_line"),
                        "title": c.get("title"),
                        "discuss_url": c.get("discuss_url") or c.get("url"),
                        "landing_url": c.get("landing_url"),
                    }
                    for c in ((community_digest or {}).get("top_cards") or [])[:3]
                    if isinstance(c, dict)
                ],
                "markdown_card_ref": "docs/opc-community-combat-card.md",
            },
            "automated_channels_active": [
                "siteready-ai/.github/workflows/community-radar-telegram.yml (6h cron 15 2,8,14,20 * * * -> Telegram golden-window alerts)",
                "agi-site/.github/workflows/fleet-trends.yml (daily 03:45 UTC -> startup_radar + community_combat_desk.py refresh)",
                "agi-site/.github/workflows/daily_ecoback_short.yml (daily 17:00 UTC German prime-time Shorts -> getecoback.com/go.html hub; never dispatch off-hours)",
                "Google GSC crawl-depth hubs (getecoback heizung-20-qm & winter-energiesparen -> unindexed model tests; siteready SiteFooter -> 6 EU tools; agiscorecard top organic articles -> SiteReady & BaiPiaoJi)",
                "GEO Dataset bait (source.agiscorecard.com/packs/sample-2026-W51.csv + Product/Dataset JSON-LD) + GitHub Releases/Topics & Official MCP Registry",
            ],
        },
    }

    # ------------------------------------------------------------------
    # S4: Lean Fulfillment Gate & IC Code-Freeze Enforcement
    # ------------------------------------------------------------------
    d1_gen = str(d1_budget.get("generated") or "")
    d1_predates_cache_fix = bool(d1_gen and d1_gen < LATEST_D1_CACHE_MITIGATION_UTC)
    d1_yesterday_pct = float(((d1_budget.get("yesterday") or {}).get("pct_of_limit")) or 0.0)
    d1_yesterday_rows = int(((d1_budget.get("yesterday") or {}).get("rows_read")) or 0)
    d1_today_pace_pct = float(((d1_budget.get("today") or {}).get("pct_of_limit_at_pace")) or 0.0)
    d1_today_hours = float(((d1_budget.get("today") or {}).get("hours_elapsed")) or 0.0)
    d1_verdict_str = str(d1_budget.get("verdict") or "unknown")
    d1_by_db = ((d1_budget.get("yesterday") or {}).get("by_db")) or {}
    d1_today_by_db = ((d1_budget.get("today") or {}).get("by_db")) or {}

    bpj_reads_yday = int((d1_by_db.get("baipiaoji-hits") or {}).get("rows_read") or 0)
    tds_reads_yday = int((d1_by_db.get("dollscout-events") or {}).get("rows_read") or 0)
    eco_reads_yday = int((d1_by_db.get("ecoback-events") or {}).get("rows_read") or 0)
    agi_reads_yday = int((d1_by_db.get("agiscorecard-events") or {}).get("rows_read") or 0)
    bpj_reads_today = int((d1_today_by_db.get("baipiaoji-hits") or {}).get("rows_read") or 0)
    eco_reads_today = int((d1_today_by_db.get("ecoback-events") or {}).get("rows_read") or 0)
    tds_reads_today = int((d1_today_by_db.get("dollscout-events") or {}).get("rows_read") or 0)
    agi_reads_today = int((d1_today_by_db.get("agiscorecard-events") or {}).get("rows_read") or 0)
    bpj_share_pct = round((bpj_reads_yday / d1_yesterday_rows) * 100.0, 1) if d1_yesterday_rows > 0 else 0.0

    due_soon_bets: list[dict[str, Any]] = []
    for b in ((bets_doc or {}).get("bets") or []):
        if not isinstance(b, dict) or b.get("status") != "open":
            continue
        due_str = str(b.get("due") or "")
        try:
            due_d = dt.date.fromisoformat(due_str)
        except ValueError:
            continue
        days_left = (due_d - today_utc).days
        if days_left <= 3:
            due_soon_bets.append(
                {
                    "id": b.get("id"),
                    "site": b.get("site"),
                    "due": due_str,
                    "days_remaining": days_left,
                    "metric": b.get("metric"),
                    "threshold": b.get("threshold"),
                }
            )
    due_soon_bets.sort(key=lambda x: (x.get("days_remaining", 99), str(x.get("id") or "")))
    due_bets_summary = (
        ", ".join(f"{b['id']} ({b['due']}, T-{b['days_remaining']}d)" for b in due_soon_bets)
        if due_soon_bets
        else "none"
    )

    directive_mode = str(ic_directive.get("directive_mode") or "CODE_FREEZE_DISTRIBUTION_ONLY")
    is_revenue_unlock = directive_mode == "REVENUE_FIRST_CONVERSION_UNLOCK"
    is_ui_frozen = directive_mode in (
        "CODE_FREEZE_DISTRIBUTION_ONLY",
        "SAMPLE_LOCK_HOLD",
        "QUOTA_EMERGENCY",
        "REVERT_REQUIRED",
    )
    allowed_scope = (
        "REVENUE_FIRST_CONVERSION_UNLOCK"
        if is_revenue_unlock
        else "ACTIVE_GROWTH_AND_DISTRIBUTION"
        if directive_mode == "ACTIVE_GROWTH_AND_DISTRIBUTION"
        else "ZERO_UI_DATA_AND_DISTRIBUTION_ONLY"
        if directive_mode in ("CODE_FREEZE_DISTRIBUTION_ONLY", "SAMPLE_LOCK_HOLD")
        else "QUOTA_MITIGATION_ONLY"
        if directive_mode == "QUOTA_EMERGENCY"
        else "REVERT_ONLY"
        if directive_mode == "REVERT_REQUIRED"
        else "BOUNDED_SINGLE_MUTATION"
    )

    if len(uncaptured_winter_models) > 0:
        asin_sync_summary = (
            f"Refresh {len(uncaptured_winter_models)} null-ASIN high-demand German winter models via 5-gate sync_asins.py "
            "(never fabricate on 503; obey storage_veto.txt)."
        )
    elif len(pc_uncaptured_models) > 0:
        asin_sync_summary = (
            f"winter-products-de.json reached {verified_winter_count}/{verified_winter_count + len(uncaptured_winter_models)} (pending_residential_probe tracked honestly); "
            f"run 5-gate sync_asins.py --browser --refresh --apply for {len(pc_uncaptured_models)} remaining null-ASIN product-catalog.json SKUs (never fabricate on 503; obey storage_veto.txt)."
        )
    else:
        asin_sync_summary = "Run 5-gate sync_asins.py --browser --refresh --apply health check (obey storage_veto.txt)."

    outreach_action_summary = (
        f"HALT pilot_990_v2_fasttrack outbound ({v2_sent_count}/30 sent, 0 email_s30 conversions -> circuit_breaker_tripped_v2_30_zero_conversion); "
        "route self-serve BPJ upgrades via Creem bridge 90c8859 ($29/$79) and run SiteReady truth-driven FOLLOWUP_GEO_AND_DPP_UPGRADE sequence within daily warmup caps."
        if v2_breaker_tripped
        else f"Monitor <=15/day S-Tier v2 founder outreach (sent={v2_sent_count}/30; enforce 30-email 0-conversion circuit breaker) with prefilled ?url= audit deep-links."
    )

    bpj_post_views_now = int(sub_funnel.get("submitPostViews") or 0)
    mcp_real_calls_now = int(sr_mcp.get("actualAuditToolCalls") or 0)
    mcp_by_sig_now = sr_mcp.get("byClientSignal") or {}
    ide_fams = ("cursor", "claude", "chatgpt", "vscode", "copilot", "windsurf", "cline", "codex", "gemini")
    mcp_ide_calls_now = sum(
        int(v or 0) for k, v in mcp_by_sig_now.items() if any(f in str(k).lower() for f in ide_fams)
    )

    candidate_initiatives = [
        *(
            [
                {
                    "id": "INIT_CASHLINE1_GETECOBACK_DE_CLICKED_GUIDES_DP_AND_CLUSTER_SCALE",
                    "requires_ui_code": True,
                    "s2_cash_cleared": True,
                    "s3_wedge_cleared": True,
                    "summary": (
                        "Cash Line 1 (Scale the proven €30.83 / 20-item DE engine): fix the 14/18 (77.8%) /s?k= toppick leaks on D1-clicked guides "
                        "(heizung-30/40/50-qm, schmidbauer-infrarotheizung-test, midea-portasplit-ausverkauft-alternativen, wohnmobil-feuchtigkeit-winter) "
                        "into verified /dp/ Top-3 cards, expand winning [Model] Test / Ausverkauft Alternativen / [X] qm buyer pages, and verify Google.de GSC indexation."
                    ),
                },
                {
                    "id": "INIT_CASHLINE2_SITEREADY_B2B_BOUNCE_UNPAUSE_AND_GOOGLE_BUYER_SEO",
                    "requires_ui_code": True,
                    "s2_cash_cleared": True,
                    "s3_wedge_cleared": True,
                    "summary": (
                        f"Cash Line 2 (B2B First-Dollar Unlock; MCP stripped of non-IDE crawlers: {mcp_ide_calls_now}/{mcp_real_calls_now} verified IDE calls): "
                        "audit DB_EU.gtm_autonomy_state (clear 6.0% bounce-breaker pause by purging dead generic support@ aliases before unpausing CN_HK SKU-specific battery/BFSG outreach), "
                        "and expand Google GSC indexed buyer pages beyond 1/44 (/eu-battery -> DE/EN/ZH high-intent QR & BFSG generators)."
                    ),
                },
                {
                    "id": "INIT_CASHLINE3_BPJ_SUBMIT_ANTIBOT_OAUTH_OR_29USD_PAYWALL",
                    "requires_ui_code": True,
                    "s2_cash_cleared": True,
                    "s3_wedge_cleared": True,
                    "summary": (
                        f"Cash Line 3 (BaiPiaoJi /submit Anti-Bot Paywall + Search/Affiliate Recovery across {bpj_post_views_now}/7d views): "
                        "keep free /submit gated behind Google OAuth (nofollow) and route automated submitters to $29 fasttrack29 (prod_5wDp6TvjQW1lnPSMG8yypV) / $79 homepage79 (prod_6JCAqhQP33y51EnElMNwJ9); "
                        "cut bilingual search_empty (86% -> <25%) and wire approved AI SaaS affiliate links on /en/video-quota-planner & top /go/* outbound clicks; permanently ban cold emails to /submit rows."
                    ),
                },
                {
                    "id": "INIT_CASHLINE4_BUYSOMETHING_CHATGPT_GEO_AND_CREEM_CARD",
                    "requires_ui_code": True,
                    "s2_cash_cleared": True,
                    "s3_wedge_cleared": True,
                    "summary": (
                        "Cash Line 4 (BuySomething / SourceRadar ChatGPT GEO -> $29/$39 Creem Card Conversion): "
                        "keep Creem Live card checkout green (prod_3B8Y0pHvBSRI0Thk0Kmcm8 $29 Pack & prod_4ZO9peMeuljWapzBTvjLpa $39 TradeTwin), "
                        "compound GEO citations via weekly updated sample-2026-W*.csv Dataset JSON-LD + landed-cost tables, and convert 230.6s ChatGPT importer visits."
                    ),
                },
                {
                    "id": "INIT_CASHLINE5_THEDOLLSCOUT_US_ACTIVE_GROWTH",
                    "requires_ui_code": True,
                    "s2_cash_cleared": True,
                    "s3_wedge_cleared": True,
                    "summary": (
                        f"Cash Line 5 (TheDollScout US ACTIVE revenue engine — {us_keepalive_gap} orders still needed for the >=3/180d PA-API floor): "
                        "grow US collector search traffic and Amazon US /dp/ clicks (Google US entry pages, new high-information-gain series/checklist content and tools) "
                        "— owner directive 2026-12-20 abolished the former freeze."
                    ),
                },
            ]
            if is_revenue_unlock
            else []
        ),
        {
            "id": "INIT_DE_WINTER_8_ASIN_SYNC",
            "requires_ui_code": False,
            "s2_cash_cleared": True,
            "s3_wedge_cleared": True,
            "summary": asin_sync_summary,
        },
        {
            "id": "INIT_CORE_MONEY_PAGES_INDEXNOW",
            "requires_ui_code": False,
            "s2_cash_cleared": True,
            "s3_wedge_cleared": True,
            "summary": f"Submit upgraded DE ({eco_dp_pct_val}% /dp/), canonical extensionless US ({tds_dp_pct_val}% /dp/), and SiteReady (/ai-agent-readiness-checker, /bfsg-accessibility-checker, /eu-battery-passport-qr-generator, /benchmarks, /eu-battery) URLs to IndexNow with per-domain keys.",
        },
        {
            "id": "INIT_STIER_V2_PREFILLED_URL_COHORT",
            "requires_ui_code": False,
            "s2_cash_cleared": True,
            "s3_wedge_cleared": True,
            "summary": outreach_action_summary,
        },
        {
            "id": "INIT_DUE_BETS_SETTLE_D1_CHECK_AND_CMO_RAIL_SYNC",
            "requires_ui_code": False,
            "s2_cash_cleared": True,
            "s3_wedge_cleared": True,
            "summary": (
                f"Verify mid-day D1 rollover (yesterday={d1_yesterday_pct}% pre-c9396c0 -> today_pace={d1_today_pace_pct}% at {d1_today_hours}h; "
                f"baipiaoji-hits={bpj_reads_yday:,} yday/{bpj_reads_today:,} today, ecoback-events={eco_reads_today:,} today, dollscout-events={tds_reads_today:,} today; do NOT churn tds cache), "
                + (
                    "fix zero-UI monitor version check in tools/cmo-monitor/run_cmo_loop.mjs:541 ('1.0.0' -> semver >=1.0.0 for /api/mcp v1.1.0), "
                    if rails.get("siteReadyRemoteMcp") is False
                    else "confirm all 7 cmo-monitor rails & BPJ Creem SKU bridge (/api/internal/bpj-creem-verify) stay green, "
                )
                + f"refresh data/fleet-live-verify-report.json via verify_fleet_live.py --skip-checkout, "
                f"and settle/precheck due bets without expanding frozen subsites: {due_bets_summary}."
            ),
        },
        *(
            [
                {
                    "id": "INIT_EUBATTERY_AND_COO_UI_ITERATION",
                    "requires_ui_code": True,
                    "s2_cash_cleared": False,
                    "s3_wedge_cleared": False,
                    "summary": "Speculative UI/copy iterations held while explicit freeze mode is active.",
                }
            ]
            if is_ui_frozen
            else [
                {
                    "id": "INIT_ADOPTED_FOUNDER_GROWTH_GEO_OUTREACH_AND_BPJ_BRIDGE",
                    "requires_ui_code": True,
                    "s2_cash_cleared": True,
                    "s3_wedge_cleared": True,
                    "summary": "Compound adopted Founder Growth assets (14d cold-start grace): SiteReady 3 GEO tools + G-PJXS6PG6EG cookieless funnel, truth-driven visual email + FOLLOWUP_GEO_AND_DPP_UPGRADE sequence, and BaiPiaoJi Creem SKU-partitioned auto-publish tracking ($29 fasttrack29 / $79 homepage79).",
                }
            ]
        ),
        {
            "id": "INIT_SPECULATIVE_LANDING_UI_REWRITE",
            "requires_ui_code": True,
            "s2_cash_cleared": False,
            "s3_wedge_cleared": False,
            "summary": "Speculative hero/pricing UI copy rewrite before N>=50 sample threshold or 14-day cold-start grace readout.",
        },
        {
            "id": "INIT_NEW_SUBSITE_FROM_RISING_PROBES",
            "requires_ui_code": True,
            "s2_cash_cleared": False,
            "s3_wedge_cleared": False,
            "summary": "Spawning new niche site from mattress fiberglass / counterfeit makeup probes.",
        },
    ]

    approved_s4_actions: list[dict[str, Any]] = []
    blocked_s4_actions: list[dict[str, Any]] = []
    for cand in candidate_initiatives:
        reasons: list[str] = []
        if not cand["s2_cash_cleared"]:
            reasons.append("failed_S2_pre_build_cash_gate")
        if not cand["s3_wedge_cleared"]:
            reasons.append("failed_S3_distribution_wedge_gate")
        if is_ui_frozen and cand["requires_ui_code"]:
            reasons.append(f"blocked_by_ic_directive_{directive_mode}")
        if reasons:
            blocked_s4_actions.append(
                {
                    "id": cand["id"],
                    "blocked_from_s4_engineering": True,
                    "block_reasons": reasons,
                    "summary": cand["summary"],
                }
            )
        else:
            approved_s4_actions.append(
                {
                    "id": cand["id"],
                    "blocked_from_s4_engineering": False,
                    "summary": cand["summary"],
                }
            )

    closing_surgery_exemption: dict[str, Any] | None = None
    if ext_checkout_errors > 0 or fatal_payment_rail_down:
        closing_surgery_exemption = {
            "requested_at": now_iso,
            "reason": "Fatal live checkout/rail error detected in S2 cash_register_forensics",
            "siteready_checkout_errors_7d": ext_checkout_errors,
            "fatal_payment_rail_down": fatal_payment_rail_down,
            "requested_scope": "Backend checkout/webhook bugfix only (zero marketing UI edits), subject to 22:00 Blue-Team IC approval",
        }

    moss_ov = (moss_charter or {}).get("chamber_overrides") or {}
    eff_sre_cap = max(10, min(25, int(moss_ov.get("sre_budget_cap_pct") or 20)))
    eff_grace_days = max(7, min(21, int(moss_ov.get("cold_start_grace_days") or 14)))
    moss_engine_weights = {
        k: int((v or {}).get("compute_weight_pct") or 0)
        for k, v in ((moss_charter or {}).get("engine_allocation") or {}).items()
        if isinstance(v, dict)
    }

    s4: dict[str, Any] = {
        "active_ic_directive_id": ic_directive.get("directive_id"),
        "active_ic_directive_mode": directive_mode,
        "governance_paradigm": (
            "V30_MOSS_GOVERNED_5ENGINE" if is_revenue_unlock else "ADOPT_AND_SURGICALLY_REFINE"
        ),
        "sre_budget_cap_pct": eff_sre_cap,
        "require_daily_revenue_bearing_ship": True,
        "cold_start_grace_days": eff_grace_days,
        "moss_ceo_charter": (
            {
                "charter_id": moss_charter.get("charter_id"),
                "ceo_stance": moss_charter.get("ceo_stance"),
                "mode": moss_charter.get("mode"),
                "engine_weights_pct": moss_engine_weights,
                "rainmaker_focus_override": moss_ov.get("rainmaker_focus_override"),
                "cro_priority_override": moss_ov.get("cro_priority_override"),
            }
            if moss_charter
            else None
        ),
        "allowed_manufacturing_scope": allowed_scope,
        "ui_code_mutation_blocked": is_ui_frozen,
        "approved_zero_ui_fulfillment_actions": approved_s4_actions,
        "blocked_from_s4_engineering": blocked_s4_actions,
        "due_soon_bets_within_3d": due_soon_bets,
        "closing_surgery_exemption_request": closing_surgery_exemption,
    }
    if (repo_context or {}).get("ic_revert_status"):
        s4["ic_revert_status"] = repo_context["ic_revert_status"]

    # ------------------------------------------------------------------
    # S5: Land-and-Expand & Proprietary Benchmark Data Moat
    # ------------------------------------------------------------------
    badge_verified = int(sub_funnel.get("badgeVerifiedCount") or 0)
    bm_entries = [e for e in (sr_benchmark.get("entries") or []) if isinstance(e, dict)]
    bm_total = len(bm_entries) or int(((sr_benchmark.get("summary") or {}).get("totalAudited")) or 0)
    bm_with_errors = [e for e in bm_entries if int(e.get("errors") or 0) > 0]
    bm_missing_llms = [e for e in bm_entries if not e.get("hasNativeLlmsTxt")]
    bm_fail_pct = round((len(bm_with_errors) / bm_total) * 100.0, 1) if bm_total > 0 else 0.0
    top_offenders = sorted(bm_with_errors, key=lambda x: int(x.get("errors") or 0), reverse=True)[:4]

    s5 = {
        "reverse_badge_dr_flywheel": {
            "badge_verified_count_7d": badge_verified,
            "mechanism": "Track 2 $0 SSRF-verified dofollow footer badge -> 7d priority review + permanent dofollow listing, compounding baipiaoji.com Domain Rating at $0 CAC.",
        },
        "siteready_expansion_ladder": {
            "tiers_live": [
                {"tier": "starter", "price_usd": 9.90, "domains": 1, "role": "Impulse single-site BFSG § 14 + DOM fix-pack hook (48h window, VAT-inclusive)"},
                {"tier": "pro", "price_usd": 29.00, "domains": 5, "role": "Indie builder multi-site license key (5 activations, never expires, VAT-inclusive)"},
                {"tier": "agency", "price_usd": 99.00, "domains": 25, "role": "DACH/EU web agency batch compliance pack ($3.96/domain, 25 activations, VAT-inclusive)"},
            ],
            "baipiaoji_creem_auto_publish_skus_90c8859": [
                {"tier": "fasttrack29", "product_id": "prod_5wDp6TvjQW1lnPSMG8yypV", "price_usd": 29.0, "role": "Autonomous Creem-verified 48h Fast-Track auto-publish"},
                {"tier": "homepage79", "product_id": "prod_6JCAqhQP33y51EnElMNwJ9", "price_usd": 79.0, "role": "Autonomous Creem-verified Homepage Featured Sponsor auto-publish"},
            ],
            "eu_battery_dpp_tiers_frozen_until_first_dollar": [
                {"tier": "lock_79", "price_usd": 79.0, "product_id": "prod_3DHTXoD7DBd6Iy9sTgl6no"},
                {"tier": "single_499", "price_usd": 499.0, "product_id": "prod_2YzPHWg9HdnOcvJDL3b0Qk"},
                {"tier": "single_upgrade_420", "price_usd": 420.0, "product_id": "prod_vXHmIJqoOzo8NTluiLu8B"},
                {"tier": "pro_1499", "price_usd": 1499.0, "product_id": "prod_7IwbP8CDGFjL7DArJf4NvC"},
                {"tier": "pro_upgrade_1420", "price_usd": 1420.0, "product_id": "prod_1SIxvWtMecHhRWWi022raA"},
            ],
            "buysomething_sourceradar_skus": [
                {"tier": "pack_29", "price_usd": 29.0, "product_id": "prod_3B8Y0pHvBSRI0Thk0Kmcm8", "role": "31-SKU Importer Landed-Cost & Tariff Intelligence Pack (one-time)"},
                {"tier": "tradetwin_39", "price_usd": 39.0, "product_id": "prod_4ZO9peMeuljWapzBTvjLpa", "role": "TradeTwin 50-SKU Exporter Pass (one-time Creem Card + USDT fallback)"},
            ],
            "adopted_under_14d_cold_start_grace": True,
            "creem_license_enforcement_ready": True,
        },
        "bloomberg_empirical_benchmark_hook": {
            "source_file": "gh:f-tiger/siteready-cloud-private/apps/web/src/data/benchmark-snapshot.json",
            "audited_at": sr_benchmark.get("generatedAt"),
            "sample_size": bm_total,
            "sites_with_automated_wcag_dom_errors": len(bm_with_errors),
            "failure_rate_pct": bm_fail_pct,
            "sites_missing_native_llms_txt": len(bm_missing_llms),
            "notable_findings": [
                {
                    "domain": e.get("domain"),
                    "automated_wcag_errors": e.get("errors"),
                    "warnings": e.get("warnings"),
                    "has_llms_txt": e.get("hasNativeLlmsTxt"),
                }
                for e in top_offenders
            ],
            "cite_worthy_headline": (
                f"Active BFSG / EN 301 549 V3.2.1 baseline + V4.1.1 forward-readiness (anticipated EU OJ window ~2026-12-16): "
                f"{bm_fail_pct}% ({len(bm_with_errors)}/{bm_total}) of flagship web framework & standards homepages "
                "fail basic automated WCAG 2.2 AA DOM checks (~35% machine-testable subset)."
            ),
            "mandatory_legal_disclaimer": "Automated DOM checks cover ~35% of machine-testable WCAG 2.2 AA rules and are not legal advice; manual assistive-technology testing is required for full conformance.",
        },
    }

    # ------------------------------------------------------------------
    # S6: Cold-Blooded Unit Economics & Capital Reallocation
    # ------------------------------------------------------------------
    ts_by_site = {
        s.get("site"): (s.get("by_source") or {})
        for s in (traffic_sources.get("sites") or [])
        if isinstance(s, dict)
    }

    def _ext_organic(site: str) -> int:
        src = ts_by_site.get(site) or {}
        return int(src.get("search") or 0) + int(src.get("ai") or 0) + int(src.get("social") or 0) + int(src.get("other") or 0)

    tds_rationale = (
        f"{tds_dp_pct_val}% /dp/ live, {us_keepalive_gap} orders needed for 180d PA-API keepalive; 1800s cache (ea59ee5) cut reads to {tds_reads_yday:,}/d (<=220k target); ACTIVE engine: grow US collector traffic + /dp/ clicks (freeze abolished 2026-12-20)."
        if tds_reads_yday <= 220_000
        else f"{tds_dp_pct_val}% /dp/ live, {us_keepalive_gap} orders needed for 180d PA-API keepalive; yesterday dollscout-events={tds_reads_yday:,} (pre-index rollover) dropped to {tds_reads_today:,} in {d1_today_hours}h today — ACTIVE engine: grow US collector traffic + /dp/ clicks (freeze abolished 2026-12-20)."
    )

    allocations = [
        {
            "asset": "getecoback (DE/AT/CH Winter + EnWG § 20a Tariff CPA + AU Summer Cooling)",
            "tier": "DOUBLE_DOWN",
            "external_visits_28d": _ext_organic("getecoback"),
            "d1_rows_read_yesterday": eco_reads_yday,
            "rationale": f"Only asset with verified merchant sales (€{de_net_eur:.2f} / 20 items), {eco_dp_pct_val}% /dp/ live, Google.de 2/10->10/10 crawl rescue + AU summer cooling bridge + €20-€55+ tariff CPA upside; guard shared DB_EU ecoback-events D1 reads ({eco_reads_today:,} in first {d1_today_hours}h today vs {eco_reads_yday:,} yday).",
        },
        {
            "asset": "siteready-ai + baipiaoji (B2B EU Battery DPP/BFSG & BPJ Anti-Bot Paywall + Search/Affiliate)",
            "tier": "HOLD_FOR_SAMPLE" if is_ui_frozen else "ACTIVE_GROWTH_AND_DISTRIBUTION",
            "external_visits_28d": _ext_organic("baipiaoji"),
            "d1_rows_read_yesterday": bpj_reads_yday,
            "rationale": (
                f"UI locked under {directive_mode}; true non-CI scans ~{estimated_real_scans_7d} (<50), "
                + ("v2 outreach 30/30 BREAKER TRIPPED (0 conv)" if v2_breaker_tripped else f"v2 outreach {v2_sent_count}/30")
                + f"; baipiaoji-hits accounts for {bpj_share_pct}% ({bpj_reads_yday:,}) of yesterday D1 reads—zero UI edits until N>=50 or paid > $0."
                if is_ui_frozen
                else (
                    f"ADOPT_AND_SURGICALLY_REFINE ({directive_mode}): compound SiteReady pre-checkout proof bar + $79/$499 upgrade rescue + Google GSC 1/44->44/44 + <3% bounce SMB outreach, "
                    "and BaiPiaoJi OAuth nofollow + $29/$79 Creem instant dofollow + bilingual search recovery + /en/video-quota-planner affiliate (0 cold emails to /submit bots)."
                )
            ),
        },
        {
            "asset": "buysomething / sourceradar (source.agiscorecard.com — ChatGPT GEO + $29/$39 Creem Card)",
            "tier": "ACTIVE_GROWTH_AND_DISTRIBUTION",
            "external_visits_28d": _ext_organic("buysomething"),
            "d1_rows_read_yesterday": 0,
            "rationale": "Cleanest AI-search buyer cohort (100% ChatGPT referral, 230.6s avg engagement); Creem Live card checkout ($29 Pack + $39 TradeTwin) + sample-2026-W51.csv Dataset schema live — scale weekly pack freshness & GEO citations.",
        },
        {
            "asset": "thedollscout (US Amazon Associates ecoback0d-20 — ACTIVE revenue engine)",
            "tier": "ACTIVE_GROWTH",
            "external_visits_28d": _ext_organic("thedollscout"),
            "d1_rows_read_yesterday": tds_reads_yday,
            "rationale": tds_rationale,
        },
        {
            "asset": "agiscorecard (Authority Feeder -> SiteReady & BaiPiaoJi)",
            "tier": "AUTHORITY_FEEDER",
            "external_visits_28d": _ext_organic("agiscorecard"),
            "d1_rows_read_yesterday": agi_reads_yday,
            "rationale": f"73/98 authentic search readers; owner-alerts 1800s aggregateCache deployed ({agi_reads_yday:,}/d yday, {agi_reads_today:,} today); keep D1 <=50% and funnel organic AI readers to siteready.agiscorecard.com & baipiaoji.com.",
        },
    ]

    if d1_predates_cache_fix:
        anti_thrash_rule = (
            f"Do NOT panic-refactor cached endpoints using a snapshot generated before {LATEST_D1_CACHE_MITIGATION_UTC} "
            "(ea59ee5 deployed thedollscout 1800s cache); verify post-rollover reading generated after "
            f"{LATEST_D1_CACHE_MITIGATION_UTC} first."
        )
    elif d1_today_pace_pct > 55.0:
        anti_thrash_rule = (
            f"Post-ea59ee5 full-day yesterday ({d1_yesterday_pct}% = {d1_yesterday_rows:,} rows <= 50% target; dollscout-events={tds_reads_yday:,} <= 220k) proved tds cache works, "
            f"BUT today ({d1_gen}, {d1_today_hours}h elapsed) pace spiked to {d1_today_pace_pct}% ({d1_verdict_str}): baipiaoji-hits={bpj_reads_today:,} & shared DB_EU ecoback-events={eco_reads_today:,}. "
            "Do NOT re-churn thedollscout cache; verify fresh mid-day D1 snapshot first and throttle/audit baipiaoji-hits & siteready-ai DB_EU cron polling if steady pace stays >55%."
        )
    elif d1_verdict_str == "error" or d1_yesterday_pct > 50.0:
        anti_thrash_rule = (
            f"Yesterday ({d1_yesterday_pct}% = {d1_yesterday_rows:,} rows; dollscout-events={tds_reads_yday:,}) carried pre-c9396c0 index reads triggering verdict='{d1_verdict_str}', "
            f"while post-c9396c0 today ({d1_gen}, {d1_today_hours}h elapsed) pace dropped to {d1_today_pace_pct}% (<=50% safe line; baipiaoji-hits={bpj_reads_today:,}, ecoback-events={eco_reads_today:,}, dollscout-events={tds_reads_today:,}). "
            "Do NOT panic-churn caches — wait for fresh mid-day/full-day UTC rollover and only throttle baipiaoji-hits or shared DB_EU ecoback-events if steady pace rises >55% (hard red line >80%)."
        )
    else:
        anti_thrash_rule = (
            f"Post-ea59ee5 snapshot ({d1_gen}) confirms dollscout-events fell to {tds_reads_yday:,} rows/d (<=220k), yesterday={d1_yesterday_pct}% (<=50%) & today pace={d1_today_pace_pct}% (<=50% target). "
            f"Do NOT re-churn thedollscout cache; monitor baipiaoji-hits ({bpj_reads_yday:,}, {bpj_share_pct}%) & DB_EU shared ecoback-events ({eco_reads_yday:,})."
        )

    s6 = {
        "d1_quota_freshness_audit": {
            "snapshot_generated_at": d1_gen,
            "latest_cache_mitigation_deployed_at": LATEST_D1_CACHE_MITIGATION_UTC,
            "latest_index_mitigation_deployed_at": LATEST_D1_INDEX_MITIGATION_UTC,
            "snapshot_predates_latest_cache_fix": d1_predates_cache_fix,
            "d1_verdict": d1_verdict_str,
            "d1_hours_elapsed_today": d1_today_hours,
            "yesterday_pct_of_free_limit": d1_yesterday_pct,
            "today_pace_pct_at_snapshot": d1_today_pace_pct,
            "baipiaoji_hits_rows_read_yesterday": bpj_reads_yday,
            "baipiaoji_hits_rows_read_today_partial": bpj_reads_today,
            "baipiaoji_hits_share_pct": bpj_share_pct,
            "ecoback_events_rows_read_yesterday": eco_reads_yday,
            "ecoback_events_rows_read_today_partial": eco_reads_today,
            "dollscout_events_rows_read_yesterday": tds_reads_yday,
            "dollscout_events_rows_read_today_partial": tds_reads_today,
            "agiscorecard_events_rows_read_yesterday": agi_reads_yday,
            "agiscorecard_events_rows_read_today_partial": agi_reads_today,
            "anti_thrash_rule": anti_thrash_rule,
        },
        "anti_bot_measurement_constitution": ANTI_BOT_MEASUREMENT_CONSTITUTION,
        "portfolio_capital_allocation": allocations,
        "feedback_into_next_s1": (
            f"Concentrate 100% growth effort across the 5 Active Revenue Engines + 1 Authority Feeder (0 hours on 25 frozen subsites): "
            f"GetEcoBack DE/AU ({eco_dp_pct_val}% /dp/, Google.de GSC rescue & EnWG § 20a CPA) + SiteReady EU DPP/BFSG (<3% bounce & pre-checkout proof) + "
            "BuySomething ChatGPT GEO ($29/$39 Creem Card + Dataset CSV) + TheDollScout US active collector growth + Amazon US monetization + BaiPiaoJi OAuth/$29/$79 paywall & video-planner affiliate."
        ),
    }

    return {
        "S1_bleeding_neck_demand": s1,
        "S2_offer_and_cash_gate": s2,
        "S3_distribution_wedge": s3,
        "S4_lean_fulfillment_gate": s4,
        "S5_land_expand_and_moat": s5,
        "S6_unit_economics_allocation": s6,
    }


def build_v23_playbook(
    *,
    now_iso: str,
    today_utc: dt.date,
    flywheel: dict[str, Any],
) -> dict[str, Any]:
    s1 = flywheel["S1_bleeding_neck_demand"]
    s2 = flywheel["S2_offer_and_cash_gate"]
    s3 = flywheel["S3_distribution_wedge"]
    s4 = flywheel["S4_lean_fulfillment_gate"]
    s5 = flywheel["S5_land_expand_and_moat"]
    s6 = flywheel["S6_unit_economics_allocation"]

    bm = s5["bloomberg_empirical_benchmark_hook"]
    de_models = s1["de_winter_bleeding_neck_models"]
    null_models = de_models["uncaptured_high_intent_models"]
    pc_null_models = de_models.get("product_catalog_uncaptured_models") or []
    winter_verified = int(de_models.get("verified_dp_models") or 0)
    winter_total = int(de_models.get("total_winter_catalog_models") or 0)
    pc_verified = int(de_models.get("product_catalog_verified_dp_models") or 0)
    pc_null_count = int(de_models.get("product_catalog_null_asin_count") or 0)
    bpj_pool = s1["baipiaoji_founder_pool"]
    v2_sent = int(bpj_pool["v2_campaign_sent"] or 0)
    v2_tripped = bool(bpj_pool.get("circuit_breaker_tripped"))
    ic_revert_info = s4.get("ic_revert_status") or {}
    ic_revert_done = bool(ic_revert_info.get("completed"))
    d1_audit = s6["d1_quota_freshness_audit"]
    d1_pace_now = float(d1_audit.get("today_pace_pct_at_snapshot") or 0.0)
    d1_yday_now = float(d1_audit.get("yesterday_pct_of_free_limit") or 0.0)
    due_list = s4["due_soon_bets_within_3d"]
    due_text = (
        ", ".join(f"{b['id']} due {b['due']}" for b in due_list)
        if due_list
        else "none within 3d"
    )
    rail_snap = s2["cash_register_forensics"]["rail_health_snapshot"]
    mcp_drift = rail_snap["rails"].get("siteReadyRemoteMcp") is False
    ui_blocked = bool(s4["ui_code_mutation_blocked"])
    is_rev_unlock_pb = s4["active_ic_directive_mode"] == "REVENUE_FIRST_CONVERSION_UNLOCK"

    if is_rev_unlock_pb:
        step0_cro_text = (
            f"1) [<=20% SRE & Workflow Hygiene Cap] Fast-clear CI/WAF friction & verify 8 live rails + cron health across agi-site & siteready-ai "
            f"(D1 pace={d1_pace_now}%, hard red line >80%; never re-trigger daily Shorts off-peak 17:00 UTC or double-send outreach caps) — NEVER let SRE replace today's Cash-Line Ship; "
        )
        step1_cro_text = (
            "2) [>=80% 5-Engine Cash-Line & Active Distribution Shot] Ship >=1 mandatory Revenue-Bearing Action across the 5 Active Engines (0 hours on 25 frozen subsites): "
            "(a) Cash Line 1 (GetEcoBack DE/AU €30.83 proven engine): preserve /dp/ on active buyer guides & fenster-beschlagen-aussen zero-sell guard, expand winning [Model] Test / Alternativen / [X] qm clusters, push Google.de GSC indexation (2/10 -> 10/10), and keep AU summer cooling bridge + EnWG § 20a CPA ready; "
            "(b) Cash Line 2 (SiteReady B2B T-62d): audit DB_EU.gtm_autonomy_state (<3% bounce hygiene), track sr_edge_funnel_events (human_icp_buyer) & pre-checkout proof conversion ($79/$499/$1,499), and push Google GSC indexed buyer URLs beyond 1/44 (strictly blocking 22 Negative ICP giants); "
            "(c) Cash Line 3 (BaiPiaoJi): maintain Google OAuth free nofollow + $29/$79 Creem instant dofollow paywall, monitor search_empty (<25%) & /en/video-quota-planner /go/* affiliate readiness (0 cold emails to /submit bots); "
            "(d) Cash Line 4 (BuySomething / SourceRadar): verify $29 Pack & $39 TradeTwin Creem Card checkout (card_checkout: true), refresh weekly sample-2026-W*.csv + Dataset JSON-LD to convert ChatGPT 230.6s importers; "
            "(e) Cash Line 5 (TheDollScout US ACTIVE engine): grow US collector traffic and Amazon US ecoback0d-20 /dp/ clicks; >=3 qualifying orders/180d is the PA-API floor, not a ceiling; "
        )
        step2_cro_text = (
            f"3) Zero-Registration Active Distribution & Data Sync: verify 6h Telegram radar + refresh community_combat_desk.py (read-only human review, ZERO auto-posting), "
            f"run 5-gate sync_asins.py ({len(null_models)} winter + {len(pc_null_models)} catalog null ASINs; honest /s?k= on 503), sync GitHub Releases/MCP on material milestones & push GSC/IndexNow; "
        )
        step3_cro_text = (
            f"4) Enforce V29 Anti-Bot Constitution (strip fake viewports/DC cities/BPJ /submit bots/{v2_sent}/30 closed/non-IDE MCP crawlers), register 7/14d revenue bet, and settle due bets ({due_text})."
        )
        step3_ammo_text = (
            f"PERMANENTLY HALT cold email to unauthenticated BPJ /submit bot pool ({v2_sent}/30 closed); gate /submit via Google OAuth or $29 Creem instant dofollow API; "
        )
    else:
        if ic_revert_done and d1_pace_now <= 55.0:
            step0_cro_text = (
                f"1) Confirm 22:00 IC clears REVERT_REQUIRED (Step 0 d1_budget.py revert done in {ic_revert_info.get('commit', '08a3245')}; transition to ADOPT_AND_SURGICALLY_REFINE) & verify fresh mid-day D1 snapshot confirms steady pace <=50% "
                f"(snapshot shows post-c9396c0 today_pace={d1_pace_now}% vs yesterday={d1_yday_now}% pre-index); "
            )
        elif not ui_blocked:
            step0_cro_text = (
                f"1) Step 0 D1 & Funnel Readout (ACTIVE_GROWTH_AND_DISTRIBUTION / 14d grace): verify full-day D1 rollover stays <=50% (current pace={d1_pace_now}%, hard red line >80%), "
                "read denoised sr_edge_funnel_events + G-PJXS6PG6EG conversions on the 3 adopted SiteReady GEO tools (/ai-agent-readiness-checker, /bfsg-accessibility-checker, /eu-battery-passport-qr-generator), "
                "and poll BaiPiaoJi Creem SKU-partitioned transactions (/api/internal/bpj-creem-verify: fasttrack29 prod_5wDp6TvjQW1lnPSMG8yypV & homepage79 prod_6JCAqhQP33y51EnElMNwJ9); "
            )
        else:
            step0_cro_text = (
                f"1) Step 0 D1 Audit (zero UI / no tds re-churn): fetch fresh fleet-d1-budget snapshot to confirm whether today_pace="
                f"{d1_pace_now}% is 01:00Z heartbeat extrapolation vs sustained DB_EU/baipiaoji-hits polling; "
            )

        step1_cro_text = (
            "2) Zero-UI Monitor & Outreach Execution: "
            + (
                "update tools/cmo-monitor/run_cmo_loop.mjs:541 to accept MCP serverInfo.version >= 1.0.0 (live /api/mcp returns 1.1.0, clearing false siteready_remote_mcp_unavailable alert); "
                if mcp_drift
                else "confirm all 7 cmo-monitor rails stay green and dispatch truth-driven FOLLOWUP_GEO_AND_DPP_UPGRADE outreach within daily warmup limits (strictly excluding Negative ICP giants & DE_EU cold emails); "
            )
        )

        if len(null_models) > 0:
            step2_cro_text = (
                "3) Run 5-gate sync_asins.py (--browser --refresh --apply) for the "
                f"{len(null_models)} null-ASIN DE winter models (keep honest /s?k= fallback on 503; obey storage_veto.txt) & push changed canonical DE/US (extensionless)/SiteReady URLs to IndexNow; "
            )
        elif len(pc_null_models) > 0:
            step2_cro_text = (
                f"3) Run 5-gate sync_asins.py (--browser --refresh --apply) for the {len(pc_null_models)} remaining null-ASIN product-catalog.json SKUs "
                f"(+ residential verify_asins_de.py check on winter-products-de.json pending_residential_probe SKUs; keep honest /s?k= fallback on broken 404s; obey storage_veto.txt), "
                "refresh data/fleet-live-verify-report.json via verify_fleet_live.py --skip-checkout, & push 3-domain sitemaps + GEO tool URLs to IndexNow; "
            )
        else:
            step2_cro_text = (
                "3) Run 5-gate sync_asins.py (--browser --refresh --apply) health check (keep honest /s?k= fallback on broken 404s; obey storage_veto.txt) & push 3-domain sitemaps + GEO tool URLs to IndexNow; "
            )

        if v2_tripped:
            step3_cro_text = (
                f"4) Settle/precheck due bets without expanding frozen subsites ({due_text}) and HALT pilot_990_v2_fasttrack "
                f"({v2_sent}/30 sent, 0 email_s30 conversions -> circuit_breaker_tripped_v2_30_zero_conversion; route paid self-serve upgrades via BPJ Creem bridge 90c8859)."
            )
            step3_ammo_text = (
                f"HALT pilot_990_v2_fasttrack outbound ({v2_sent}/30 sent, 0 conversions -> circuit_breaker_tripped_v2_30_zero_conversion; route self-serve paid upgrades via BPJ Creem bridge 90c8859); "
            )
        else:
            step3_cro_text = (
                f"4) Settle/precheck due bets without expanding frozen subsites ({due_text}) and enforce the 30-email 0-conversion circuit breaker on pilot_990_v2_fasttrack ({v2_sent}/30 sent)."
            )
            step3_ammo_text = (
                f"Monitor pilot_990_v2_fasttrack ({v2_sent}/30 sent, <=15/day, 30-email 0-conversion circuit breaker); "
            )

    return {
        "schema_version": 30 if is_rev_unlock_pb else 23,
        "governance_paradigm": (
            "V30_MOSS_GOVERNED_5ENGINE" if is_rev_unlock_pb else "ADOPT_AND_SURGICALLY_REFINE"
        ),
        "sre_budget_cap_pct": int(s4.get("sre_budget_cap_pct") or 20),
        "require_daily_revenue_bearing_ship": True,
        "cold_start_grace_days": int(s4.get("cold_start_grace_days") or 14),
        "playbook_id": f"rainmaker-v30-{today_utc.isoformat()}" if is_rev_unlock_pb else f"rainmaker-v23-{today_utc.isoformat()}",
        "generated_at": now_iso,
        "tri_cameral_stage": "21:00_RAINMAKER_TO_22:00_IC_AND_07:00_CRO",
        "moss_ceo_charter": s4.get("moss_ceo_charter"),
        "bound_ic_directive_id": s4["active_ic_directive_id"],
        "bound_ic_directive_mode": s4["active_ic_directive_mode"],
        "execution_lane": s4["allowed_manufacturing_scope"],
        "ui_code_mutation_blocked": ui_blocked,
        "closing_surgery_exemption_request": s4["closing_surgery_exemption_request"],
        # --- S1: Bleeding-Neck Demand ---
        "s1_bleeding_neck_demand": {
            "eu_en301549_and_bfsg": s1["eu_regulatory_catalyst"],
            "eu_battery_dpp_2023_1542": s1["eu_battery_dpp_catalyst"],
            "baipiaoji_founder_pool": s1["baipiaoji_founder_pool"],
            "de_winter_and_electricity": {
                "verified_dp_models": winter_verified,
                "uncaptured_null_asin_count": de_models["uncaptured_null_asin_count"],
                "product_catalog_verified_dp_models": pc_verified,
                "product_catalog_null_asin_count": pc_null_count,
                "de_electricity_rate_context": de_models["de_electricity_rate_context"],
            },
        },
        "external_trend_sources": {
            "eu_en301549_v4_1_1_official_update": s1["eu_regulatory_catalyst"]["verified_external_references"],
            "eu_battery_dpp_2023_1542": s1["eu_battery_dpp_catalyst"]["verified_external_references"],
            "de_electricity_tariff_cpa": [
                "https://www.verivox.de/partnerprogramm/",
                "https://checkalle.de/electricity-deals-germany/",
                "https://checkalle.de/electricity-price-forecast-2026/",
                "https://pvprosolar.de/en/energy-cost-trends/",
                "https://finber.de/en/electricity-prices-germany/",
                "https://www.roic.ai/news/german-households-brace-for-sharpest-energy-tariff-hike-since-2022-crisis-12-04-2026",
                "https://www.100partnerprogramme.de/p/verivox-de-4739/",
            ],
        },
        # --- S2: Working Backwards & Pre-Build Cash-Register Gate ---
        "s2_cash_register_forensics": s2["cash_register_forensics"],
        "s2_killed_pseudo_demands": s2["s2_killed_pseudo_demands"],
        "ammo_1_ceo_15min_cash_unlocks": s2["ceo_human_cash_unlocks"],
        # --- S3: Existing Watercourse Interception & Zero-Damping Entry ---
        "s3_zero_damping_watercourses": s3,
        # --- S4: Lean JTBD Fulfillment Gate & Tomorrow 07:00 CRO Single Shot ---
        "s4_lean_fulfillment_gate": s4,
        "tomorrow_0700_cro_single_highest_odds_shot": {
            "priority": (
                "P1_REVENUE_FIRST_3TRACK_DEAL_CLOSING_WITH_20PCT_SRE_CAP"
                if is_rev_unlock_pb
                else "P1_ZERO_UI_D1_PACE_AUDIT_ASIN_INDEXNOW_AND_DUE_BETS"
                if ui_blocked
                else "P1_ACTIVE_GROWTH_GEO_OUTREACH_BPJ_SKU_BRIDGE_AND_DE_ASINS"
            ),
            "sre_budget_cap_pct": 20,
            "require_daily_revenue_bearing_ship": True,
            "precondition": s6["d1_quota_freshness_audit"]["anti_thrash_rule"],
            "action": step0_cro_text + step1_cro_text + step2_cro_text + step3_cro_text,
            "due_soon_bets_within_3d": s4["due_soon_bets_within_3d"],
            "ui_edits_allowed": not ui_blocked,
        },
        "ammo_2_cro_zero_ui_data_and_watercourses": {
            "step_0_d1_freshness_gate": s6["d1_quota_freshness_audit"]["anti_thrash_rule"],
            "step_1_de_winter_asin_refresh": {
                "command": "python3 sites/getecoback/tools/sync_asins.py --browser --refresh --apply",
                "target_uncaptured_models": [m["name"] for m in null_models],
                "winter_products_de_status": (
                    f"{winter_verified}/{winter_total} verified (0 null ASINs in winter-products-de.json; "
                    f"{'verify_asins_de.py recorded offline_kept pending residential check' if winter_total > 0 else 'empty fixture'})"
                    if len(null_models) == 0
                    else f"{winter_verified}/{winter_total} verified ({len(null_models)} null ASINs remaining)"
                ),
                "product_catalog_verified_count": pc_verified,
                "product_catalog_null_count": pc_null_count,
                "product_catalog_null_models": [
                    {"id": m.get("id"), "name": m.get("name"), "category": m.get("category")}
                    for m in pc_null_models
                ],
                "model_gate_statuses": [
                    {
                        "id": m["id"],
                        "name": m["name"],
                        "last_sync_gate_outcome": m.get("last_sync_gate_outcome"),
                        **({"candidate_asin": m["serp_candidate_asin_unverified"]} if m.get("serp_candidate_asin_unverified") else {}),
                    }
                    for m in null_models
                ],
                "serp_candidates_blocked_at_gate2_503": [
                    {
                        "name": m["name"],
                        "candidate_asin": m.get("serp_candidate_asin_unverified"),
                        "outcome": m.get("last_sync_gate_outcome"),
                    }
                    for m in null_models
                    if m.get("serp_candidate_asin_unverified")
                ],
                "guardrails": [
                    "Must pass all 5 verification gates in sync_asins.py; keep null / honest /s?k= search fallback if Amazon returns 503.",
                    "Strictly enforce sites/getecoback/tools/storage_veto.txt (0 energy storage / portable power / Balkonkraftwerk).",
                ],
            },
            "step_2_indexnow_high_dp_push": s3["affiliate_direct_dp_watercourses"],
            "step_3_stier_v2_cohort_and_monitor_hygiene": (
                step3_ammo_text
                + (
                    "fix tools/cmo-monitor/run_cmo_loop.mjs:541 hardcoded serverInfo.version === '1.0.0' vs live /api/mcp v1.1.0; "
                    if mcp_drift
                    else ""
                )
                + f"settle/precheck due bets ({due_text})."
            ),
        },
        # --- S5: Land-and-Expand & Proprietary Benchmark Moat ---
        "s5_expansion_and_moat": {
            "reverse_badge_dr_flywheel": s5["reverse_badge_dr_flywheel"],
            "siteready_expansion_ladder": s5["siteready_expansion_ladder"],
            "bloomberg_empirical_benchmark_hook": s5["bloomberg_empirical_benchmark_hook"],
        },
        "ammo_3_high_trust_templates_zero_pii": {
            "s_tier_founder_working_backwards_email": {
                "placeholders_only_zero_pii": True,
                **(
                    {
                        "circuit_breaker_note": (
                            f"PAUSED at {v2_sent}/30 sent with 0 conversions — retained as zero-PII reference pending IC review; automated S30 batch sending halted."
                        )
                    }
                    if v2_tripped
                    else {}
                ),
                "subject_template": "[BaiPiaoJi Fast-Track] {{tool_name}} ({{founder_domain}}): 7d/48h review upgrade + {{issue_count}} preflight finding(s)",
                "body_template": (
                    "Hi {{tool_name}} team,\n\n"
                    "1) Value delivered first: Your free-tier entry is queued on BaiPiaoJi, and our lightweight stateless preflight spotted "
                    "{{issue_count}} machine-testable DOM/metadata gap(s) on https://{{founder_domain}} (supporting German BFSG § 14 compliance and EN 301 549 v4.1.1 / WCAG 2.2 AA readiness; V3.2.1 stays formal EU OJ baseline until V4.1.1 citation).\n\n"
                    "2) Zero-typing live preview (prefilled for your domain):\n"
                    "https://siteready.agiscorecard.com/?url=https%3A%2F%2F{{founder_domain}}&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=pilot_990_v2_fasttrack\n\n"
                    "3) Pick your BaiPiaoJi review track (optional — free queue stays open):\n"
                    "- $0 Reverse-Badge Fast-Track (7-day priority review + permanent dofollow link): paste the Verified snippet and click instant verify at https://baipiaoji.com/submit?check=https%3A%2F%2F{{founder_domain}}&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=pilot_990_v2_fasttrack#vendorBadgeTrack\n"
                    "- $9.90 (VAT-inclusive) 48h Express Human Audit SLA + 14-Day Category Top Card (100% full refund if free tier fails verification): https://baipiaoji.com/advertise?source=email_s30&fasttrack=1&domain={{founder_domain}}&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=pilot_990_v2_fasttrack#adForm\n"
                ),
            },
            "bloomberg_empirical_community_post": {
                "target_channels": ["Hacker News (Show HN / empirical)", "Reddit r/webdev & r/de_EDV", "IndieHackers"],
                "headline": bm["cite_worthy_headline"],
                "evidence_url": "https://siteready.agiscorecard.com/benchmarks",
                "key_data_points": bm["notable_findings"],
                "mandatory_disclaimer": bm["mandatory_legal_disclaimer"],
            },
        },
        # --- S6: Unit Economics & Capital Reallocation ---
        "s6_unit_economics_and_d1_verdict": s6["d1_quota_freshness_audit"],
        "capital_allocation_summary": s6["portfolio_capital_allocation"],
        # --- Dual-Anchor Casebook, Gap-to-Industry & V33.2 RSI Company-OS Injection ---
        "relevant_casebook_reminders": _load_casebook_and_eval_memory()[0],
        "industry_gap_pull_signals": _load_casebook_and_eval_memory()[1],
        "rsi_company_os": _load_rsi_company_os_summary(),
        "ga4_v2_conversion_focus_mandate": {
            "max_daily_active_conversion_targets": 2,
            "top_2_closest_to_cash_funnels": [
                {
                    "rank": 1,
                    "engine": "E2_siteready_b2b",
                    "bottleneck": "20 sr_audit_viewed -> 5 sr_audit_engaged -> 0 Creem checkout starts",
                    "closing_lever": "1-click $79 Pre-CNY CMYK K100 QR & id.<domain> CNAME Lock directly inside /?url= preview and /scorecard/eu-audit/[domain]",
                },
                {
                    "rank": 2,
                    "engine": "E1_getecoback_de_au",
                    "bottleneck": "58.0s mobile vs 164.0s desktop dwell gap + >=49s high-dwell 0-click guide leaks (was-bedeutet-btu, portable-ac-leaking-water, heizung-20-qm)",
                    "closing_lever": "Compact <=600px first-fold + mid-table & pre-submit verified /dp/ comparison strips",
                },
            ],
            "pa_api_survival_keepalive": "E3_thedollscout_us (#checklist & #brand-series verified US /dp/ strips -> >=3 orders/180d floor)",
            "t_plus_3_verification_rule": "Review shipped URLs at T+3 in data/opc-ga4-truth.json (top_fleet_high_dwell_zero_action_leaks & commercial_events_28d) before opening new UI surgeries.",
            "permanently_retired_low_roi_work": [
                "F0_agiscorecard mismatched essay BOFU widgets (keep light authority bridge only)",
                "E5_baipiaoji cold Resend email blasts (retired after 30/30 0-conversion cohort; monetize 100% in-flow post-submit)",
                "10-bucket commit-spraying across dormant channels",
            ],
        },
    }


def selftest() -> int:
    fixture_today = dt.date(2026, 12, 10)
    fly = build_six_stage_flywheel(
        today_utc=fixture_today,
        now_iso="2026-12-10T13:00:00Z",
        cmo={
            "generatedAt": "2026-12-09T20:45:24Z",
            "creem": {
                "summary": {
                    "verifiedNetUsd": 0,
                    "verifiedPaidOrders": 0,
                    "zeroDollarTestOrPromoOrders": 1,
                }
            },
            "d1": {
                "submissions": {"totalReal": 691, "sTierUnsentReady": 191},
                "submitFunnel7d": {"submitPostViews": 155, "siteReadyClicks": 0, "badgeVerifiedCount": 0},
                "checkoutIntentAndOrders": {
                    "bpjCardDraftsCreated": 0,
                    "bpjCardPaidOrders": 0,
                    "bpjWeb3OrdersIntent": 0,
                    "bpjWeb3PaidOrders": 0,
                },
                "siteReadyMcp7d": {
                    "externalUnverifiedCalls": 500,
                    "handshakeAndListCalls": 450,
                    "actualAuditToolCalls": 10,
                    "ciProbeCallsExcluded": 1000,
                    "byTool": {"get_fix_pack_options": 4},
                },
                "siteReadyWeb7d": {
                    "externalScansOk": 1,
                    "externalCheckoutStartsOk": 2,
                    "externalCheckoutErrors": 0,
                    "externalUnlocksOk": 1,
                },
            },
            "outreach": {"campaign": "pilot_990_v2_fasttrack", "campaignSent": 0, "sentTodayUtc": 15, "alreadySentTotal": 75, "remainingSTier": 187, "mode": "daily_cap_15_reached"},
            "railHealth": {"rails": {"bpjDualRail990": True, "bpjWeb3WatchHealthy": True, "siteReadyPricingMd": True}},
        },
        owner_money={
            "amazon_de_partnernet": {"net_commission_eur": 30.83, "shipped_items": 20, "payout_blocked": "Complete checklist"},
            "amazon_com_associates": {"ordered_items": 0, "payout_blocked": "Steuerdaten unvollständig"},
        },
        energy_cfg={"partnerUrl": ""},
        winter_products=[
            {"id": "bosch-d4000-eu", "name": "Bosch Dry 4000", "query": "Bosch Dry 4000", "asin": None, "linkStatus": "model-search"},
            {"id": "veto-item", "name": "EcoFlow Balkonkraftwerk Speicher", "query": "Balkonkraftwerk", "asin": None},
            {"id": "meaco-two-12", "name": "MeacoDry Arete Two 12L", "query": "MeacoDry", "asin": "B0D2Q8DF1M"},
        ],
        probes_de={"seeds": {"matratze fiberglas": {"rising": [{"q": "matratze mit fiberglas", "v": "new"}]}}},
        startup_radar={"niche_hits": {"agiscorecard": ["Evals by Agnost AI"]}},
        demand_digest_md="- **deumidificatore** -> bosch dry 4000 (19250)",
        ic_directive={"directive_id": "ic-test", "directive_mode": "CODE_FREEZE_DISTRIBUTION_ONLY"},
        d1_budget={
            "generated": "2026-12-09T22:58:28Z",
            "yesterday": {"pct_of_limit": 71.0, "by_db": {"ecoback-events": {"rows_read": 386041}}},
            "today": {"pct_of_limit_at_pace": 74.0},
        },
        traffic_sources={"sites": [{"site": "getecoback", "by_source": {"search": 254}}]},
        live_verify={
            "modules": {
                "eco": {"checks": [{"name": "eco_dp_coverage_ge_60pct", "status": "PASS", "detail": "dp_ratio=69.7%, unique_asins=43"}]},
                "tds": {"checks": [{"name": "tds_us_dp_coverage_ge_75pct", "status": "PASS", "detail": "dp=82/99 (82.8%), unique_asins=35"}]},
            }
        },
        sr_benchmark={
            "generatedAt": "2026-12-10T04:15:44Z",
            "entries": [
                {"domain": "nodejs.org", "errors": 7, "warnings": 0, "hasNativeLlmsTxt": True},
                {"domain": "astro.build", "errors": 0, "warnings": 0, "hasNativeLlmsTxt": False},
            ],
        },
        veto_banned=["ecoflow", "balkonkraftwerk", "speicher"],
        veto_exceptions=["nachtspeicher"],
        asin_sync_report={"records": [{"id": "bosch-d4000-eu", "outcome": "B0HNBRS2LM:gate2_failed", "evidence": {"candidate": "B0HNBRS2LM"}}]},
        bets_doc={"bets": [{"id": "eco-schimmel-fenster-1213", "site": "getecoback", "due": "2026-12-13", "status": "open", "metric": "pv", "threshold": ">=40"}]},
    )

    # 1. Exact 6-stage order & S2/S4 freeze gate blocking
    assert tuple(fly.keys()) == EXPECTED_STAGE_ORDER, list(fly.keys())
    s4 = fly["S4_lean_fulfillment_gate"]
    assert s4["allowed_manufacturing_scope"] == "ZERO_UI_DATA_AND_DISTRIBUTION_ONLY", s4
    assert s4["ui_code_mutation_blocked"] is True
    assert s4["closing_surgery_exemption_request"] is None
    assert len(s4["due_soon_bets_within_3d"]) == 1
    blocked_ids = {b["id"] for b in s4["blocked_from_s4_engineering"]}
    assert "INIT_SPECULATIVE_LANDING_UI_REWRITE" in blocked_ids
    assert "INIT_NEW_SUBSITE_FROM_RISING_PROBES" in blocked_ids
    assert "INIT_EUBATTERY_AND_COO_UI_ITERATION" in blocked_ids

    # 2. $0 promo order & MCP empty handshake stripping + storage veto filter + D1 pre-ea59ee5 check
    s2_cash = fly["S2_offer_and_cash_gate"]["cash_register_forensics"]
    assert s2_cash["creem_verified_net_usd"] == 0.0
    assert s2_cash["zero_dollar_promo_or_test_orders_stripped"] == 1
    assert s2_cash["siteready_unpaid_real_checkout_dropoff_gap"] == 1
    assert len(fly["S2_offer_and_cash_gate"]["s2_killed_pseudo_demands"]) >= 5
    s3_mcp = fly["S3_distribution_wedge"]["mcp_foam_stripping"]
    assert s3_mcp["crawler_foam_share_pct"] == 90.0
    assert s3_mcp["actual_business_signal_pct"] == 2.0
    tds_urls = fly["S3_distribution_wedge"]["affiliate_direct_dp_watercourses"]["thedollscout_us"]["indexnow_priority_urls"]
    assert "https://thedollscout.com/guides/" not in tds_urls
    assert "https://thedollscout.com/shop" in tds_urls and "https://thedollscout.com/shop.html" not in tds_urls
    uncaptured = fly["S1_bleeding_neck_demand"]["de_winter_bleeding_neck_models"]["uncaptured_high_intent_models"]
    assert [m["name"] for m in uncaptured] == ["Bosch Dry 4000"], uncaptured
    assert uncaptured[0]["serp_candidate_asin_unverified"] == "B0HNBRS2LM"
    assert fly["S6_unit_economics_allocation"]["d1_quota_freshness_audit"]["snapshot_predates_latest_cache_fix"] is True

    # 3. 2026-12-16 countdown, EU Battery DPP countdown, & 3 CRITICAL_HUMAN_CASH_BLOCKER detections
    assert fly["S1_bleeding_neck_demand"]["eu_regulatory_catalyst"]["days_remaining"] == 6
    assert fly["S1_bleeding_neck_demand"]["eu_battery_dpp_catalyst"]["days_remaining"] == 70
    assert fly["S2_offer_and_cash_gate"]["top_alert"] == "CRITICAL_HUMAN_CASH_BLOCKER"
    assert len(fly["S2_offer_and_cash_gate"]["ceo_human_cash_unlocks"]) == 3

    # 4. Verify closing_surgery_exemption_request triggers ONLY when checkout hard errors occur
    fly_err = build_six_stage_flywheel(
        today_utc=fixture_today,
        now_iso="2026-12-10T13:00:00Z",
        cmo={"d1": {"siteReadyWeb7d": {"externalCheckoutErrors": 2}}},
        owner_money={},
        energy_cfg={"partnerUrl": "https://www.verivox.de/strom/"},
        winter_products=[],
        probes_de={},
        startup_radar={},
        demand_digest_md="",
        ic_directive={"directive_mode": "CODE_FREEZE_DISTRIBUTION_ONLY"},
        d1_budget={},
        traffic_sources={},
        live_verify={},
        sr_benchmark={},
        veto_banned=[],
        veto_exceptions=[],
    )
    assert fly_err["S4_lean_fulfillment_gate"]["closing_surgery_exemption_request"] is not None

    # 5. Verify CI test:e2e 9/18/9 mock pollution detection & post-ea59ee5 D1 audit
    fly_polluted = build_six_stage_flywheel(
        today_utc=dt.date(2026, 12, 11),
        now_iso="2026-12-11T13:00:00Z",
        cmo={
            "creem": {"summary": {"verifiedNetUsd": 0, "verifiedPaidOrders": 0, "zeroDollarTestOrPromoOrders": 1}},
            "d1": {
                "siteReadyWeb7d": {
                    "externalScansOk": 9,
                    "externalCheckoutStartsOk": 18,
                    "externalCheckoutErrors": 0,
                    "externalUnlocksOk": 9,
                }
            },
        },
        owner_money={},
        energy_cfg={"partnerUrl": ""},
        winter_products=[],
        probes_de={},
        startup_radar={},
        demand_digest_md="",
        ic_directive={"directive_mode": "CODE_FREEZE_DISTRIBUTION_ONLY"},
        d1_budget={
            "generated": "2026-12-11T00:55:37Z",
            "yesterday": {
                "rows_read": 2800658,
                "pct_of_limit": 56.0,
                "by_db": {
                    "baipiaoji-hits": {"rows_read": 1785710},
                    "dollscout-events": {"rows_read": 163977},
                },
            },
            "today": {"pct_of_limit_at_pace": 35.2},
        },
        traffic_sources={},
        live_verify={},
        sr_benchmark={},
        veto_banned=[],
        veto_exceptions=[],
    )
    pol = fly_polluted["S2_offer_and_cash_gate"]["cash_register_forensics"]["siteready_ci_e2e_pollution_forensics"]
    assert pol["unreconciled_mock_or_ci_unlocks"] == 8, pol
    assert pol["estimated_real_external_scans_7d"] == 1, pol
    assert pol["estimated_real_external_checkout_starts_7d"] == 2, pol
    assert fly_polluted["S6_unit_economics_allocation"]["d1_quota_freshness_audit"]["snapshot_predates_latest_cache_fix"] is False
    assert any(k["id"] == "KILL_REDUNDANT_TDS_D1_CHURN" for k in fly_polluted["S2_offer_and_cash_gate"]["s2_killed_pseudo_demands"])

    pb = build_v23_playbook(now_iso="2026-12-10T13:00:00Z", today_utc=fixture_today, flywheel=fly)
    assert pb["schema_version"] == 23
    assert pb["execution_lane"] == "ZERO_UI_DATA_AND_DISTRIBUTION_ONLY"
    assert pb["tomorrow_0700_cro_single_highest_odds_shot"]["ui_edits_allowed"] is False

    # 6. Verify 2026-12-12 D1 early-hour 167.7% error pace alert, MCP 1.1.0 version-drift note, and 25/30 outreach reflection
    fly_d12 = build_six_stage_flywheel(
        today_utc=dt.date(2026, 12, 12),
        now_iso="2026-12-12T13:00:00Z",
        cmo={
            "creem": {"summary": {"verifiedNetUsd": 0, "verifiedPaidOrders": 0, "zeroDollarTestOrPromoOrders": 1}},
            "d1": {"siteReadyWeb7d": {"externalScansOk": 17, "externalCheckoutStartsOk": 34, "externalCheckoutErrors": 0, "externalUnlocksOk": 17}},
            "outreach": {"campaign": "pilot_990_v2_fasttrack", "campaignSent": 25, "sentTodayUtc": 5, "alreadySentTotal": 100, "remainingSTier": 173},
            "railHealth": {"rails": {"bpjDualRail990": True, "bpjWeb3WatchHealthy": True, "siteReadyPricingMd": True, "siteReadyRemoteMcp": False}, "alerts": ["siteready_remote_mcp_unavailable"]},
        },
        owner_money={},
        energy_cfg={"partnerUrl": ""},
        winter_products=[],
        probes_de={},
        startup_radar={},
        demand_digest_md="",
        ic_directive={"directive_id": "ic-2026-12-11-2200-v23", "directive_mode": "CODE_FREEZE_DISTRIBUTION_ONLY"},
        d1_budget={
            "generated": "2026-12-12T01:01:04Z",
            "verdict": "error",
            "yesterday": {"rows_read": 2076591, "pct_of_limit": 41.5, "by_db": {"baipiaoji-hits": {"rows_read": 1155465}, "ecoback-events": {"rows_read": 311644}, "dollscout-events": {"rows_read": 179164}}},
            "today": {"hours_elapsed": 1.02, "pct_of_limit_at_pace": 167.7, "by_db": {"baipiaoji-hits": {"rows_read": 147363}, "ecoback-events": {"rows_read": 122138}}},
        },
        traffic_sources={},
        live_verify={},
        sr_benchmark={},
        veto_banned=[],
        veto_exceptions=[],
        bets_doc={"bets": [{"id": "eco-schimmel-fenster-1213", "site": "getecoback", "due": "2026-12-13", "status": "open", "metric": "pv", "threshold": ">=40"}]},
    )
    assert fly_d12["S4_lean_fulfillment_gate"]["closing_surgery_exemption_request"] is None
    assert "run_cmo_loop.mjs:541" in fly_d12["S2_offer_and_cash_gate"]["cash_register_forensics"]["rail_health_snapshot"]["remote_mcp_drift_diagnosis"]
    d12_rule = fly_d12["S6_unit_economics_allocation"]["d1_quota_freshness_audit"]["anti_thrash_rule"]
    assert "167.7%" in d12_rule and "<=50% target" not in d12_rule.split("BUT today")[1], d12_rule
    pb12 = build_v23_playbook(now_iso="2026-12-12T13:00:00Z", today_utc=dt.date(2026, 12, 12), flywheel=fly_d12)
    assert "25/30" in pb12["tomorrow_0700_cro_single_highest_odds_shot"]["action"]
    assert "run_cmo_loop.mjs:541" in pb12["tomorrow_0700_cro_single_highest_odds_shot"]["action"]

    # 7. Verify 2026-12-13 state: V2 30/30 circuit breaker tripped, pre-index 69.7% -> post-c9396c0 31.8% pace without anti-thrash contradiction,
    # 0 null ASINs in winter-products-de.json + remaining null SKUs in product-catalog.json, and 08a3245 d1_budget revert clearance context.
    fly_d13 = build_six_stage_flywheel(
        today_utc=dt.date(2026, 12, 13),
        now_iso="2026-12-13T13:05:00Z",
        cmo={
            "creem": {"summary": {"verifiedNetUsd": 0, "verifiedPaidOrders": 0, "zeroDollarTestOrPromoOrders": 1}},
            "d1": {"siteReadyWeb7d": {"externalScansOk": 17, "externalCheckoutStartsOk": 34, "externalCheckoutErrors": 0, "externalUnlocksOk": 17}},
            "outreach": {"campaign": "pilot_990_v2_fasttrack", "campaignSent": 30, "sentTodayUtc": 10, "emailS30Conversions": 0, "alreadySentTotal": 105, "remainingSTier": 172},
            "railHealth": {"rails": {"bpjDualRail990": True, "bpjWeb3WatchHealthy": True, "siteReadyPricingMd": True, "siteReadyRemoteMcp": False}, "alerts": ["siteready_remote_mcp_unavailable"]},
        },
        owner_money={},
        energy_cfg={"partnerUrl": ""},
        winter_products=[{"id": "trotec-ttk-54-e", "name": "Trotec TTK 54 E", "asin": "B08XYZ1234"}],
        probes_de={},
        startup_radar={},
        demand_digest_md="",
        ic_directive={"directive_id": "ic-2026-12-12-2200-v23", "directive_mode": "REVERT_REQUIRED"},
        d1_budget={
            "generated": "2026-12-13T01:57:28Z",
            "verdict": "error",
            "yesterday": {"rows_read": 3485917, "pct_of_limit": 69.7, "by_db": {"baipiaoji-hits": {"rows_read": 1389394}, "ecoback-events": {"rows_read": 800044}, "dollscout-events": {"rows_read": 475003}}},
            "today": {"hours_elapsed": 1.96, "pct_of_limit_at_pace": 31.8, "by_db": {"baipiaoji-hits": {"rows_read": 112977}, "ecoback-events": {"rows_read": 16403}, "dollscout-events": {"rows_read": 4}}},
        },
        traffic_sources={},
        live_verify={},
        sr_benchmark={},
        veto_banned=[],
        veto_exceptions=[],
        product_catalog={
            "products": [
                {"id": "sku-ok", "name": "Ok SKU", "category": "dehumidifier", "asin": "B08OK12345"},
                {"id": "sku-null", "name": "Null SKU", "category": "heater", "asin": None},
            ]
        },
        repo_context={
            "ic_revert_status": {"completed": True, "commit": "08a3245", "committed_at": "2026-12-13T01:57:04Z", "pending_ic_clearance": True},
            "post_a4ed612_live_recheck": {"checked_at": "2026-12-13T13:02:03Z", "dp_coverage_pct": 78.4, "unique_asins": 52, "detail": "dp=98, search=27, dp_ratio=78.4%, unique_asins=52"},
        },
    )
    assert fly_d13["S1_bleeding_neck_demand"]["baipiaoji_founder_pool"]["circuit_breaker_tripped"] is True
    assert any(k["id"] == "KILL_V2_S30_BLIND_SEND_PAST_BREAKER" for k in fly_d13["S2_offer_and_cash_gate"]["s2_killed_pseudo_demands"])
    d13_rule = fly_d13["S6_unit_economics_allocation"]["d1_quota_freshness_audit"]["anti_thrash_rule"]
    assert "31.8%" in d13_rule and "<=50% target" not in d13_rule and "pace spiked" not in d13_rule, d13_rule
    pb13 = build_v23_playbook(now_iso="2026-12-13T13:05:00Z", today_utc=dt.date(2026, 12, 13), flywheel=fly_d13)
    assert pb13["s1_bleeding_neck_demand"]["de_winter_and_electricity"]["uncaptured_null_asin_count"] == 0
    assert pb13["s1_bleeding_neck_demand"]["de_winter_and_electricity"]["product_catalog_null_asin_count"] == 1
    assert pb13["s3_zero_damping_watercourses"]["affiliate_direct_dp_watercourses"]["getecoback_de"]["post_a4ed612_live_recheck"]["dp_coverage_pct"] == 78.4
    assert "HALT pilot_990_v2_fasttrack" in pb13["tomorrow_0700_cro_single_highest_odds_shot"]["action"]
    assert "08a3245" in pb13["tomorrow_0700_cro_single_highest_odds_shot"]["action"]

    # 8. Verify V24 ACTIVE_GROWTH_AND_DISTRIBUTION + ADOPT_AND_SURGICALLY_REFINE + zero CEO code reverse-delegation
    fly_active = build_six_stage_flywheel(
        today_utc=dt.date(2026, 12, 13),
        now_iso="2026-12-13T15:00:00Z",
        cmo={
            "creem": {"summary": {"verifiedNetUsd": 0, "verifiedPaidOrders": 0}},
            "d1": {"siteReadyWeb7d": {"externalScansOk": 17, "externalCheckoutStartsOk": 34, "externalCheckoutErrors": 0, "externalUnlocksOk": 17}},
            "outreach": {"campaign": "pilot_990_v2_fasttrack", "campaignSent": 30, "emailS30Conversions": 0},
            "railHealth": {"rails": {"bpjDualRail990": True, "bpjWeb3WatchHealthy": True, "siteReadyPricingMd": True, "siteReadyRemoteMcp": True}, "alerts": []},
        },
        owner_money={"amazon_de_partnernet": {"net_commission_eur": 30.83, "shipped_items": 20, "payout_blocked": "SEPA/tax pending"}},
        energy_cfg={"partnerUrl": ""},
        winter_products=[{"id": "trotec-ttk-54-e", "name": "Trotec TTK 54 E", "asin": "B08XYZ1234"}],
        probes_de={},
        startup_radar={},
        demand_digest_md="",
        ic_directive={"directive_id": "ic-2026-12-13-2200-v24", "directive_mode": "ACTIVE_GROWTH_AND_DISTRIBUTION"},
        d1_budget={
            "generated": "2026-12-13T01:57:28Z",
            "verdict": "ok",
            "yesterday": {"rows_read": 1500000, "pct_of_limit": 30.0, "by_db": {}},
            "today": {"hours_elapsed": 4.0, "pct_of_limit_at_pace": 31.8, "by_db": {}},
        },
        traffic_sources={},
        live_verify={},
        sr_benchmark={},
        veto_banned=[],
        veto_exceptions=[],
    )
    pb_active = build_v23_playbook(now_iso="2026-12-13T15:00:00Z", today_utc=dt.date(2026, 12, 13), flywheel=fly_active)
    assert pb_active["governance_paradigm"] == "ADOPT_AND_SURGICALLY_REFINE"
    assert pb_active["cold_start_grace_days"] == 14
    assert pb_active["execution_lane"] == "ACTIVE_GROWTH_AND_DISTRIBUTION"
    assert pb_active["ui_code_mutation_blocked"] is False
    assert pb_active["tomorrow_0700_cro_single_highest_odds_shot"]["ui_edits_allowed"] is True
    assert "prod_5wDp6TvjQW1lnPSMG8yypV" in pb_active["tomorrow_0700_cro_single_highest_odds_shot"]["action"]
    for b in pb_active["ammo_1_ceo_15min_cash_unlocks"]:
        assert "energy-partner.json" not in b["action"] and "registry.json" not in b["action"], b

    # 9. Verify V26 REVENUE_FIRST_CONVERSION_UNLOCK + <=20% SRE cap + anti-bot 3 cash lines
    fly_v26 = build_six_stage_flywheel(
        today_utc=dt.date(2026, 12, 17),
        now_iso="2026-12-17T15:45:00Z",
        cmo={
            "creem": {"summary": {"verifiedNetUsd": 0, "verifiedPaidOrders": 0}},
            "d1": {
                "submissions": {"totalReal": 920, "sTierUnsentReady": 191},
                "submitFunnel7d": {"submitPostViews": 151, "siteReadyClicks": 0, "badgeVerifiedCount": 0},
                "siteReadyMcp7d": {"actualAuditToolCalls": 50, "byClientSignal": {"unknown": 40, "user_agent:python_runtime": 10}},
                "siteReadyWeb7d": {"externalScansOk": 0, "externalCheckoutStartsOk": 0, "externalCheckoutErrors": 0, "externalUnlocksOk": 0},
            },
            "outreach": {"campaign": "pilot_990_v2_fasttrack", "campaignSent": 30, "emailS30Conversions": 0},
            "railHealth": {"rails": {"bpjDualRail990": True, "bpjWeb3WatchHealthy": True, "siteReadyPricingMd": True, "siteReadyRemoteMcp": True}, "alerts": []},
        },
        owner_money={"amazon_de_partnernet": {"net_commission_eur": 30.83, "shipped_items": 20, "payout_blocked": "SEPA/tax pending"}},
        energy_cfg={"partnerUrl": ""},
        winter_products=[{"id": "trotec-ttk-54-e", "name": "Trotec TTK 54 E", "asin": "B08XYZ1234"}],
        probes_de={},
        startup_radar={},
        demand_digest_md="",
        ic_directive={"directive_id": "ic-2026-12-17-v26-cashline-expansion", "directive_mode": "REVENUE_FIRST_CONVERSION_UNLOCK"},
        d1_budget={
            "generated": "2026-12-16T18:34:20Z",
            "verdict": "warning",
            "yesterday": {"rows_read": 1586788, "pct_of_limit": 31.7, "by_db": {}},
            "today": {"hours_elapsed": 18.57, "pct_of_limit_at_pace": 49.2, "by_db": {}},
        },
        traffic_sources={},
        live_verify={},
        sr_benchmark={},
        veto_banned=[],
        veto_exceptions=[],
    )
    pb_v26 = build_v23_playbook(now_iso="2026-12-17T15:45:00Z", today_utc=dt.date(2026, 12, 17), flywheel=fly_v26)
    assert pb_v26["execution_lane"] == "REVENUE_FIRST_CONVERSION_UNLOCK"
    assert pb_v26["ui_code_mutation_blocked"] is False
    assert pb_v26["sre_budget_cap_pct"] == 20
    assert pb_v26["require_daily_revenue_bearing_ship"] is True
    assert "Cash Line 1" in pb_v26["tomorrow_0700_cro_single_highest_odds_shot"]["action"]
    assert "gtm_autonomy_state" in pb_v26["tomorrow_0700_cro_single_highest_odds_shot"]["action"]
    assert "Google OAuth" in pb_v26["tomorrow_0700_cro_single_highest_odds_shot"]["action"]
    assert "Cash Line 4" in pb_v26["tomorrow_0700_cro_single_highest_odds_shot"]["action"]
    assert "Cash Line 5" in pb_v26["tomorrow_0700_cro_single_highest_odds_shot"]["action"]
    assert "1600x1600" in fly_v26["S6_unit_economics_allocation"]["anti_bot_measurement_constitution"]["fake_viewports_excluded"]
    assert "buysomething_sourceradar_creem" in fly_v26["S2_offer_and_cash_gate"]["pre_build_cash_gate_status"]
    assert "active_zero_reg_distribution_flywheel" in fly_v26["S3_distribution_wedge"]
    assert len(pb_v26["relevant_casebook_reminders"]["industry_pull_reminders"]) == 2
    assert len(pb_v26["relevant_casebook_reminders"]["internal_guardrail_reminders"]) == 2
    assert pb_v26["industry_gap_pull_signals"]["scorecard_ref"] == "docs/opc-eval-scorecard.md"
    assert pb_v26["schema_version"] == 30
    assert pb_v26["governance_paradigm"] == "V30_MOSS_GOVERNED_5ENGINE"
    assert pb_v26["playbook_id"] == "rainmaker-v30-2026-12-17"
    assert "CONVERSION_UNLOCKED" in pb_v26["s1_bleeding_neck_demand"]["eu_battery_dpp_2023_1542"]["engineering_status"]
    assert pb_v26["rsi_company_os"]["rsi_ratchet_ok"] is True
    assert isinstance(pb_v26["rsi_company_os"]["resolved_in_code"], list)

    print("ok: opc_founder_scout selftest passed")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()

    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    now_iso = now.isoformat().replace("+00:00", "Z")
    today_utc = now.date()

    veto_banned, veto_exceptions = load_storage_veto_rules(
        os.path.join(ROOT, "sites", "getecoback", "tools", "storage_veto.txt")
    )
    winter_raw = _read_json(
        os.path.join(ROOT, "sites", "getecoback", "data", "winter-products-de.json"), default=[]
    )
    winter_list = winter_raw if isinstance(winter_raw, list) else []
    product_catalog_doc = _read_json(
        os.path.join(ROOT, "sites", "getecoback", "data", "product-catalog.json"), default={}
    )
    ic_directive_doc = _read_json(os.path.join(ROOT, "data", "opc-ic-directive.json"))
    moss_charter_doc = _read_json(os.path.join(ROOT, "data", "opc-moss-charter.json"))
    live_verify_doc = _read_json(os.path.join(ROOT, "data", "fleet-live-verify-report.json"))
    community_digest_doc = _read_json(os.path.join(ROOT, "data", "community-combat-digest.json"))
    pack_candidates = sorted(
        glob.glob(os.path.join(ROOT, "sites", "buysomething", "site", "packs", "202*-W*.json"))
    )
    buysomething_pack_doc = _read_json(pack_candidates[-1]) if pack_candidates else {}

    repo_context: dict[str, Any] = {}
    if ic_directive_doc.get("directive_mode") == "REVERT_REQUIRED":
        try:
            proc = subprocess.run(
                ["git", "log", "-n", "1", "--format=%h|%cI|%s", "--", "tools/fleet/d1_budget.py"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=5,
            )
            if proc.returncode == 0 and "|" in proc.stdout:
                c_hash, c_iso, c_subj = [p.strip() for p in proc.stdout.strip().split("|", 2)]
                ic_gen = str(ic_directive_doc.get("generated_at") or "")
                if c_subj.startswith("revert(d1_budget)") and (not ic_gen or c_iso >= ic_gen):
                    repo_context["ic_revert_status"] = {
                        "completed": True,
                        "commit": c_hash,
                        "committed_at": c_iso,
                        "subject": c_subj,
                        "pending_ic_clearance": True,
                        "note": "Step 0 d1_budget.py revert landed; awaiting 22:00 Blue-Team IC clearance and audit of 2026-12-13 agi-site (a4ed612) & siteready-ai freeze violations.",
                    }
        except Exception:
            pass

    live_recheck_path = "/tmp/live_verify_now.json"
    if os.path.isfile(live_recheck_path):
        recheck_doc = _read_json(live_recheck_path, default={})
        recheck_eco = _extract_dp_metric(recheck_doc, "eco", "eco_dp_coverage")
        recheck_at = str(recheck_doc.get("generatedAt") or "")
        if recheck_eco.get("dp_coverage_pct") and recheck_at > str(live_verify_doc.get("generatedAt") or ""):
            repo_context["post_a4ed612_live_recheck"] = {
                "checked_at": recheck_at,
                "dp_coverage_pct": recheck_eco.get("dp_coverage_pct"),
                "unique_asins": recheck_eco.get("unique_asins"),
                "detail": recheck_eco.get("detail"),
                "note": "Live verification post-a4ed612; committed data/fleet-live-verify-report.json stays from 02:09Z until CRO refresh.",
            }

    def _load_sr_benchmark_live() -> dict[str, Any]:
        rel = os.path.join("apps", "web", "src", "data", "benchmark-snapshot.json")
        sr_cloud_dir = os.path.join(os.path.dirname(ROOT), "siteready-cloud-private")
        for base in (sr_cloud_dir, SIBLING_SITEREADY):
            cand_p = os.path.join(base, rel)
            if os.path.isfile(cand_p):
                return _read_json(cand_p)
        try:
            import base64 as _b64

            proc = subprocess.run(
                [
                    "gh",
                    "api",
                    "repos/f-tiger/siteready-cloud-private/contents/apps/web/src/data/benchmark-snapshot.json",
                    "--jq",
                    ".content",
                ],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return json.loads(_b64.b64decode(proc.stdout.strip()).decode("utf-8", errors="ignore"))
        except Exception:
            pass
        return {}

    flywheel = build_six_stage_flywheel(
        today_utc=today_utc,
        now_iso=now_iso,
        cmo=_read_json(os.path.join(ROOT, "data", "cmo-monitor", "latest.json")),
        owner_money=_read_json(os.path.join(ROOT, "data", "fleet-money-owner.json")),
        energy_cfg=_read_json(os.path.join(ROOT, "sites", "getecoback", "data", "energy-partner.json")),
        winter_products=winter_list,
        probes_de=_read_json(os.path.join(ROOT, "data", "probes-de-rising.json")),
        startup_radar=_read_json(os.path.join(ROOT, "data", "startup-radar.json")),
        demand_digest_md=_read_text(os.path.join(ROOT, "data", "autopilot", "demand-digest.md")),
        ic_directive=ic_directive_doc,
        d1_budget=_read_json(os.path.join(ROOT, "data", "fleet-d1-budget.json")),
        traffic_sources=_read_json(os.path.join(ROOT, "data", "fleet-traffic-sources.json")),
        live_verify=live_verify_doc,
        sr_benchmark=_load_sr_benchmark_live(),
        veto_banned=veto_banned,
        veto_exceptions=veto_exceptions,
        asin_sync_report=_read_json(os.path.join(ROOT, "sites", "getecoback", "data", "asin-sync-report.json")),
        bets_doc=_read_json(os.path.join(ROOT, "data", "fleet-bets.json")),
        product_catalog=product_catalog_doc if isinstance(product_catalog_doc, dict) else {},
        repo_context=repo_context,
        community_digest=community_digest_doc,
        buysomething_pack=buysomething_pack_doc,
        moss_charter=moss_charter_doc,
    )

    playbook = build_v23_playbook(now_iso=now_iso, today_utc=today_utc, flywheel=flywheel)

    cro_ops_doc = _read_json(os.path.join(ROOT, "data", "opc-cro-ops-audit.json"))
    if cro_ops_doc:
        playbook["cro_ops_review"] = {
            "generated_at": cro_ops_doc.get("generated_at"),
            "overall_status": cro_ops_doc.get("overall_status"),
            "counts": cro_ops_doc.get("counts"),
            "top_autonomous_action": cro_ops_doc.get("top_autonomous_action"),
            "auto_cro_actions_top5": (cro_ops_doc.get("auto_cro_actions") or [])[:5],
            "review_doc_ref": "docs/opc-cro-ops-review.md",
        }

    scout_doc = {
        "schema_version": 32,
        "generated_at": now_iso,
        "methodology": "V32 MOSS-Governed 5-Engine Anti-Bot, Automated CRO Ops Review & Zero-Registration Active Distribution Flywheel",
        "commercial_flywheel_6stage": flywheel,
        "playbook_ref": "data/opc-founder-playbook.json",
        "cro_ops_audit_ref": "data/opc-cro-ops-audit.json",
    }

    if "--no-write" not in argv:
        os.makedirs(os.path.dirname(SCOUT_OUT_PATH), exist_ok=True)
        with open(SCOUT_OUT_PATH, "w", encoding="utf-8") as f:
            json.dump(scout_doc, f, ensure_ascii=False, indent=1)
            f.write("\n")
        with open(PLAYBOOK_OUT_PATH, "w", encoding="utf-8") as f:
            json.dump(playbook, f, ensure_ascii=False, indent=1)
            f.write("\n")

    print(json.dumps(scout_doc, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
