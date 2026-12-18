#!/usr/bin/env python3
"""Zero-AI reconciler for the 30-day One-Person Company (OPC) North Star OKR ledger.

Reads committed repository telemetry snapshots and reconciles the 4 North Star goals in
`data/opc-okr-ledger.json` (`2026-12-09` .. `2027-01-08`, zero new domains, zero new edge sub-sites):
  - G1_b2b_net_usd: SiteReady AI + BaiPiaoJi verified net USD (Creem + on-chain) & checkout funnel
  - G2_us_associates_keepalive: thedollscout US Amazon Associates (ecoback0d-20) 3-order keepalive & >=80% /dp/
  - G3_de_winter_cashflow: getecoback DE winter affiliate + EnWG § 20a tariff CPA & >=68% /dp/ + Direct > 0
  - G4_sre_free_tier_guard: 80/80 live verify (FAIL=0), D1 steady daily read <=50%, check_bets & check_master_run green

Usage:
  python3 tools/fleet/opc_okr_reconcile.py --selftest
  python3 tools/fleet/opc_okr_reconcile.py [--write]
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
from typing import Any

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIRECTIVE_PATH = os.path.join(ROOT, "data", "opc-ic-directive.json")
PLAYBOOK_PATH = os.path.join(ROOT, "data", "opc-founder-playbook.json")
COMBAT_DIGEST_PATH = os.path.join(ROOT, "data", "community-combat-digest.json")
MOSS_CHARTER_PATH = os.path.join(ROOT, "data", "opc-moss-charter.json")
LEDGER_PATH = os.path.join(ROOT, "data", "opc-okr-ledger.json")
CMO_PATH = os.path.join(ROOT, "data", "cmo-monitor", "latest.json")
MONEY_PATH = os.path.join(ROOT, "data", "fleet-money.json")
VERIFY_PATH = os.path.join(ROOT, "data", "fleet-live-verify-report.json")
D1_PATH = os.path.join(ROOT, "data", "fleet-d1-budget.json")
ENERGY_PARTNER_PATH = os.path.join(ROOT, "sites", "getecoback", "data", "energy-partner.json")

BPJ_WEB3_UNIT_USD = 9.90
VALID_DIRECTIVE_MODES = {
    "REVENUE_FIRST_CONVERSION_UNLOCK",
    "ACTIVE_GROWTH_AND_DISTRIBUTION",
    "NORMAL_EXECUTION",
    "SAMPLE_LOCK_HOLD",
    "CODE_FREEZE_DISTRIBUTION_ONLY",
    "REVERT_REQUIRED",
    "QUOTA_EMERGENCY",
}
FORBIDDEN_CEO_CODE_DELEGATION_PAT = re.compile(
    r"(?:\bpython3?\s+|\bnode\s+|\bpnpm\s+|\bnpm\s+|\bgit\s+(?:revert|commit|push|checkout)\b|"
    r"\bregistry\.json\b|\benergy-partner\.json\b|\b[a-z0-9_-]+\.(?:py|mjs|ts|tsx|yml|yaml)\b|"
    r"--apply\b|--refresh\b|\bgithub\s+actions\b|\bwrangler\s+)",
    re.I,
)


def _read_json(path: str) -> dict[str, Any]:
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def summarize_ic_directive(doc: dict[str, Any]) -> dict[str, Any]:
    """Step 1.0 mandatory gate for Morning 07:00 CRO: parse & enforce Blue-Team IC directive."""
    if not doc:
        return {
            "present": False,
            "valid": False,
            "directive_mode": "MISSING_DIRECTIVE",
            "cro_obedience_rule": "WARNING: data/opc-ic-directive.json missing; default to conservative P0-only guard.",
        }
    mode = str(doc.get("directive_mode") or "")
    reverts = doc.get("revert_commits") if isinstance(doc.get("revert_commits"), list) else []
    blockers = doc.get("owner_high_roi_blockers") if isinstance(doc.get("owner_high_roi_blockers"), list) else []
    has_reverse_delegation = any(
        bool(
            FORBIDDEN_CEO_CODE_DELEGATION_PAT.search(
                " ".join(str(b.get(k) or "") for k in ("action", "blocker", "title", "detail"))
                if isinstance(b, dict)
                else str(b or "")
            )
        )
        for b in blockers
    )
    valid = (
        mode in VALID_DIRECTIVE_MODES
        and (mode != "REVERT_REQUIRED" or len(reverts) > 0)
        and not has_reverse_delegation
    )
    rule_map = {
        "REVERT_REQUIRED": f"MANDATORY IMMEDIATE REVERT: git revert {reverts} and re-verify all gates BEFORE any other work.",
        "QUOTA_EMERGENCY": "MANDATORY QUOTA FREEZE: Today's single mutation MUST strictly reduce D1/Workers quota below 50%; all UI/feature edits forbidden.",
        "SAMPLE_LOCK_HOLD": "MANDATORY SAMPLE LOCK (N < 50): Zero UI/copy changes allowed; restrict actions to P0 SRE fix, due bet settlement, or broken ASIN heal.",
        "CODE_FREEZE_DISTRIBUTION_ONLY": "MANDATORY 72H STREETLIGHT CODE FREEZE: Zero frontend/template code edits allowed; distribution/ASIN data maintenance only.",
        "NORMAL_EXECUTION": "Proceed with Step 2 (P0->P1->P2->P3) aligned with mandatory_next_focus while strictly obeying forbidden_actions.",
        "ACTIVE_GROWTH_AND_DISTRIBUTION": "ADOPT_AND_SURGICALLY_REFINE: Preserve & compound adopted founder growth assets (14d cold-start grace active); execute mandatory_next_focus across distribution, truth-driven outreach, ASIN coverage, and SKU-partitioned revenue tracking while strictly obeying the 4 hard red lines.",
        "REVENUE_FIRST_CONVERSION_UNLOCK": "V29 (superseding V26 TRUTH-FIRST CASH-LINE EXPANSION) 5-ENGINE & ZERO-REGISTRATION ACTIVE DISTRIBUTION (SRE <=20% CAP): Enforce Anti-Bot Constitution (strip fake viewports incl. 1600x1600, DC cities incl. Quincy, BPJ /submit bots & non-IDE MCP crawlers)! Cap CI/WAF/cron hygiene at <=20% effort and ship >=1 mandatory Revenue-Bearing Action across the 5 Active Engines (0h on 25 frozen subsites): (1) GetEcoBack DE/AU (/dp/ protection, winning [Model] Test / Alternativen / [X] qm clusters, Google.de GSC 2/10->10/10, EnWG § 20a CPA, AU cooling), (2) SiteReady B2B (DB_EU <3% bounce hygiene, pre-checkout proof & $79/$499 rescue, GSC 1/44->44/44, 6h Telegram radar), (3) TheDollScout US (bounded ecoback0d-20 3-order keepalive), (4) BuySomething/SourceRadar ($29/$39 Creem card_checkout + weekly sample CSV Dataset GEO), or (5) BaiPiaoJi (OAuth nofollow + $29/$79 Creem paywall, bilingual search <25% empty, /en/video-quota-planner affiliate; ZERO cold emails to /submit rows).",
    }
    return {
        "present": True,
        "valid": valid,
        "directive_id": doc.get("directive_id"),
        "issued_at": doc.get("issued_at"),
        "cro_last_commit_grade": doc.get("cro_last_commit_grade"),
        "directive_mode": mode,
        "governance_paradigm": doc.get("governance_paradigm", "ADOPT_AND_SURGICALLY_REFINE"),
        "revert_commits": reverts,
        "mandatory_next_focus": doc.get("mandatory_next_focus"),
        "forbidden_actions": doc.get("forbidden_actions") or [],
        "owner_high_roi_blockers": blockers,
        "cro_obedience_rule": rule_map.get(mode, f"INVALID DIRECTIVE MODE: {mode!r}"),
    }


def summarize_rainmaker_playbook(doc: dict[str, Any]) -> dict[str, Any] | None:
    """Optional bridge for 21:00 Rainmaker playbook into 07:00 Morning CRO ledger."""
    if not doc or not isinstance(doc, dict):
        return None
    ammo1 = doc.get("ammo_1_ceo_15min_cash_unlocks")
    ammo2 = doc.get("ammo_2_cro_zero_ui_data_and_watercourses") or {}
    step1 = ammo2.get("step_1_de_winter_asin_refresh") or {}
    return {
        "schema_version": doc.get("schema_version"),
        "playbook_id": doc.get("playbook_id"),
        "generated_at": doc.get("generated_at"),
        "execution_lane": doc.get("execution_lane"),
        "ui_code_mutation_blocked": bool(doc.get("ui_code_mutation_blocked", True)),
        "closing_surgery_exemption_request": doc.get("closing_surgery_exemption_request"),
        "ceo_human_cash_blockers_count": len(ammo1) if isinstance(ammo1, list) else 0,
        "de_winter_uncaptured_models_count": len(step1.get("target_uncaptured_models") or []),
    }


def summarize_community_combat_desk(doc: dict[str, Any]) -> dict[str, Any] | None:
    """Summarizes read-only Reddit/HN golden-window desk status for all 3 chambers."""
    if not doc or not isinstance(doc, dict):
        return None
    rot = doc.get("weekly_trojan_horse") or {}
    rec = rot.get("recommended_slot_this_week") or {}
    return {
        "generated_at": doc.get("generated_at"),
        "mode": doc.get("mode", "read_only_human_review"),
        "qualified_cards": int(doc.get("qualified_cards") or 0),
        "golden_6h_count": int(doc.get("golden_6h_count") or 0),
        "active_48h_count": int(doc.get("active_48h_count") or 0),
        "weekly_trojan_horse_engine": rec.get("engine"),
    }


def summarize_moss_charter(doc: dict[str, Any]) -> dict[str, Any] | None:
    """Summarizes active L4 MOSS CEO strategic charter for tri-cameral consumption."""
    if not doc or not isinstance(doc, dict):
        return None
    alloc = doc.get("engine_allocation") or {}
    weights = {
        k: int((v or {}).get("compute_weight_pct") or 0)
        for k, v in alloc.items()
        if isinstance(v, dict)
    }
    ov = doc.get("chamber_overrides") or {}
    return {
        "charter_id": doc.get("charter_id"),
        "constitution_version": doc.get("constitution_version"),
        "updated_at": doc.get("updated_at"),
        "ceo_stance": doc.get("ceo_stance"),
        "mode": doc.get("mode", "NORMAL_CEO_STEERING"),
        "engine_weights_pct": weights,
        "sre_budget_cap_pct": int(ov.get("sre_budget_cap_pct") or 20),
        "live_verify_pass_min": int(ov.get("live_verify_pass_min") or 77),
        "cro_priority_override": ov.get("cro_priority_override"),
        "rainmaker_focus_override": ov.get("rainmaker_focus_override"),
    }


def _extract_dp_pct(report: dict[str, Any], module_name: str, check_prefix: str) -> float | None:
    checks = (((report.get("modules") or {}).get(module_name) or {}).get("checks")) or []
    for c in checks:
        if str(c.get("name", "")).startswith(check_prefix):
            detail = str(c.get("detail", ""))
            m = re.search(r"dp_ratio=([0-9]+(?:\.[0-9]+)?)%", detail)
            if m:
                return float(m.group(1))
            m2 = re.search(r"\(([0-9]+(?:\.[0-9]+)?)%\)", detail)
            if m2:
                return float(m2.group(1))
    return None


def _extract_direct_orders(order_mix: str) -> int:
    m = re.search(r"(\d+)\s*Direct", str(order_mix or ""), re.I)
    return int(m.group(1)) if m else 0


def _find_site_money(money_doc: dict[str, Any], site_name: str) -> dict[str, Any]:
    for row in money_doc.get("sites") or []:
        if row.get("site") == site_name:
            return row.get("money") or {}
    return {}


def _run_checker(rel_script: str) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, os.path.join(ROOT, rel_script)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    out = (proc.stdout + "\n" + proc.stderr).strip()
    return proc.returncode, out.splitlines()[-1] if out else ""


def _extract_creem_partitions(creem_summary: dict[str, Any]) -> dict[str, dict[str, Any]]:
    partitions: dict[str, dict[str, Any]] = {
        "siteready_core": {"verified_paid_orders": 0, "verified_net_usd": 0.0},
        "siteready_eu_battery_dpp": {"verified_paid_orders": 0, "verified_net_usd": 0.0},
        "baipiaoji": {"verified_paid_orders": 0, "verified_net_usd": 0.0},
        "buysomething": {"verified_paid_orders": 0, "verified_net_usd": 0.0},
    }
    raw_part = creem_summary.get("byPartition")
    if isinstance(raw_part, dict):
        for pk in partitions:
            entry = raw_part.get(pk) or {}
            partitions[pk]["verified_paid_orders"] = int(entry.get("paidOrders") or 0)
            partitions[pk]["verified_net_usd"] = round(float(entry.get("netUsd") or 0.0), 2)
        return partitions
    pid_to_part = {
        "prod_59Q9WyDkWlvvUyZstynSOy": "baipiaoji",
        "prod_5wDp6TvjQW1lnPSMG8yypV": "baipiaoji",
        "prod_6JCAqhQP33y51EnElMNwJ9": "baipiaoji",
        "prod_3dXQfjWEMWa7gpydvXAO0y": "siteready_core",
        "prod_4i7fUimuVh5lmovhEzztFy": "siteready_core",
        "prod_2urk07gOoC53JLM10gQ4jL": "siteready_core",
        "prod_4jrI4Tyb0mp9bn5KJDV7ve": "siteready_core",
        "prod_1FtJuHnYj2bvv0hqKiw0Au": "siteready_core",
        "prod_1iWTbTRtzAjGdtehBymJK6": "siteready_core",
        "prod_3DHTXoD7DBd6Iy9sTgl6no": "siteready_eu_battery_dpp",
        "prod_2YzPHWg9HdnOcvJDL3b0Qk": "siteready_eu_battery_dpp",
        "prod_vXHmIJqoOzo8NTluiLu8B": "siteready_eu_battery_dpp",
        "prod_7IwbP8CDGFjL7DArJf4NvC": "siteready_eu_battery_dpp",
        "prod_1SIxvWtMecHhRWWi022raA": "siteready_eu_battery_dpp",
        "prod_4ZO9peMeuljWapzBTvjLpa": "buysomething",
        "prod_3B8Y0pHvBSRI0Thk0Kmcm8": "buysomething",
    }
    for row in creem_summary.get("byProduct") or []:
        if not isinstance(row, dict):
            continue
        pk = pid_to_part.get(str(row.get("productId") or ""))
        if pk:
            partitions[pk]["verified_paid_orders"] += int(row.get("paidOrders") or 0)
            partitions[pk]["verified_net_usd"] = round(
                partitions[pk]["verified_net_usd"] + (float(row.get("netCents") or 0.0) / 100.0),
                2,
            )
    return partitions


def compute_readings(
    cmo: dict[str, Any],
    money: dict[str, Any],
    verify: dict[str, Any],
    d1: dict[str, Any],
    energy_cfg: dict[str, Any],
    bets_rc: int,
    master_rc: int,
    now_iso: str,
    *,
    live_verify_pass_min: int = 77,
) -> dict[str, Any]:
    # G1: B2B net USD (SiteReady AI + BaiPiaoJi + SourceRadar/TradeTwin)
    creem_summary = ((cmo.get("creem") or {}).get("summary")) or {}
    creem_net_usd = float(creem_summary.get("verifiedNetUsd") or 0.0)
    creem_paid_orders = int(creem_summary.get("verifiedPaidOrders") or 0)
    creem_part_totals = _extract_creem_partitions(creem_summary)
    d1_cmo = cmo.get("d1") or {}
    checkout_orders = d1_cmo.get("checkoutIntentAndOrders") or {}
    web3_paid_orders = int(checkout_orders.get("bpjWeb3PaidOrders") or 0)
    bpj_card_drafts = int(checkout_orders.get("bpjCardDraftsCreated") or 0)
    bpj_web3_intents = int(checkout_orders.get("bpjWeb3OrdersIntent") or 0)
    total_b2b_net_usd = round(creem_net_usd + web3_paid_orders * BPJ_WEB3_UNIT_USD, 2)

    sr_web = d1_cmo.get("siteReadyWeb7d") or {}
    sr_mcp = d1_cmo.get("siteReadyMcp7d") or {}
    sub_funnel = d1_cmo.get("submitFunnel7d") or {}
    ext_checkout_starts = int(sr_web.get("externalCheckoutStartsOk") or 0)
    ext_unlocks = int(sr_web.get("externalUnlocksOk") or 0)
    ext_scans = int(sr_web.get("externalScansOk") or 0)
    badge_verified = int(sub_funnel.get("badgeVerifiedCount") or 0)
    post_submit_ctr = float(sub_funnel.get("postSubmitActionCtrPct") or 0.0)
    actual_mcp_calls = int(sr_mcp.get("actualAuditToolCalls") or 0)
    handshake_mcp_calls = int(sr_mcp.get("handshakeAndListCalls") or 0)

    g1 = {
        "verified_net_usd": total_b2b_net_usd,
        "creem_verified_net_usd": creem_net_usd,
        "creem_paid_orders": creem_paid_orders,
        "bpj_web3_paid_orders": web3_paid_orders,
        "milestone_1_first_dollar_met": total_b2b_net_usd > 0.0,
        "gap_to_30d_target_usd": round(max(0.0, 500.0 - total_b2b_net_usd), 2),
        "creem_sku_partitions": {
            "baipiaoji_auto_publish_bridge_90c8859": {
                "verify_endpoint": "POST https://siteready.agiscorecard.com/api/internal/bpj-creem-verify",
                "verified_paid_orders": creem_part_totals["baipiaoji"]["verified_paid_orders"],
                "verified_net_usd": creem_part_totals["baipiaoji"]["verified_net_usd"],
                "skus": {
                    "fasttrack29": {"product_id": "prod_5wDp6TvjQW1lnPSMG8yypV", "price_usd": 29.0},
                    "homepage79": {"product_id": "prod_6JCAqhQP33y51EnElMNwJ9", "price_usd": 79.0},
                },
                "isolated_from_sr_edge_funnel": True,
            },
            "siteready_core_audit": {
                "verified_paid_orders": creem_part_totals["siteready_core"]["verified_paid_orders"],
                "verified_net_usd": creem_part_totals["siteready_core"]["verified_net_usd"],
                "skus": {
                    "starter": {"product_id": "prod_3dXQfjWEMWa7gpydvXAO0y", "price_usd": 9.90},
                    "pro": {"product_id": "prod_4i7fUimuVh5lmovhEzztFy", "price_usd": 29.0},
                    "agency": {"product_id": "prod_2urk07gOoC53JLM10gQ4jL", "price_usd": 99.0},
                }
            },
            "siteready_eu_battery_dpp": {
                "verified_paid_orders": creem_part_totals["siteready_eu_battery_dpp"]["verified_paid_orders"],
                "verified_net_usd": creem_part_totals["siteready_eu_battery_dpp"]["verified_net_usd"],
                "skus": {
                    "lock_79": {"product_id": "prod_3DHTXoD7DBd6Iy9sTgl6no", "price_usd": 79.0},
                    "single_499": {"product_id": "prod_2YzPHWg9HdnOcvJDL3b0Qk", "price_usd": 499.0},
                    "single_upgrade_420": {"product_id": "prod_vXHmIJqoOzo8NTluiLu8B", "price_usd": 420.0},
                    "pro_1499": {"product_id": "prod_7IwbP8CDGFjL7DArJf4NvC", "price_usd": 1499.0},
                    "pro_upgrade_1420": {"product_id": "prod_1SIxvWtMecHhRWWi022raA", "price_usd": 1420.0},
                }
            },
            "buysomething_sourceradar": {
                "verified_paid_orders": creem_part_totals["buysomething"]["verified_paid_orders"],
                "verified_net_usd": creem_part_totals["buysomething"]["verified_net_usd"],
                "skus": {
                    "pack_29": {"product_id": "prod_3B8Y0pHvBSRI0Thk0Kmcm8", "price_usd": 29.0},
                    "tradetwin_39": {"product_id": "prod_4ZO9peMeuljWapzBTvjLpa", "price_usd": 39.0},
                }
            },
        },
        "leading": {
            "externalCheckoutStartsOk": ext_checkout_starts,
            "externalUnlocksOk": ext_unlocks,
            "externalScansOk": ext_scans,
            "bpjCardDraftsCreated": bpj_card_drafts,
            "bpjWeb3OrdersIntent": bpj_web3_intents,
            "badgeVerifiedCount": badge_verified,
            "postSubmitActionCtrPct": post_submit_ctr,
            "actualAuditToolCalls7d": actual_mcp_calls,
            "handshakeAndListCalls7d": handshake_mcp_calls,
        },
        "status": (
            "target_met"
            if total_b2b_net_usd >= 500.0
            else "milestone_1_met_scaling"
            if total_b2b_net_usd > 0.0
            else "checkout_dropoff_alert"
            if (ext_checkout_starts + bpj_card_drafts + bpj_web3_intents) > 0
            else "pre_revenue"
        ),
    }

    # G2: US Amazon Associates keepalive (thedollscout, ecoback0d-20)
    owner_rep = money.get("owner_reported") or {}
    us_assoc = owner_rep.get("amazon_com_associates") or {}
    us_orders = int(us_assoc.get("ordered_items") or 0)
    us_partnernet_clicks = int(us_assoc.get("clicks") or 0)
    tds_money = _find_site_money(money, "thedollscout")
    tds_clicks_28d = int(tds_money.get("affiliate_click_28d") or 0)
    tds_dp_pct = _extract_dp_pct(verify, "tds", "tds_us_dp_coverage")

    g2 = {
        "ordered_items_180d": us_orders,
        "gap_orders_to_keepalive": max(0, 3 - us_orders),
        "keepalive_3_orders_met": us_orders >= 3,
        "leading": {
            "tds_affiliate_click_28d": tds_clicks_28d,
            "partnernet_us_clicks_cumulative": us_partnernet_clicks,
            "us_dp_coverage_pct": tds_dp_pct,
            "us_dp_coverage_ge_80pct": (tds_dp_pct is not None and tds_dp_pct >= 80.0),
        },
        "status": (
            "keepalive_secured"
            if us_orders >= 3
            else "dp_green_needs_us_clicks_and_orders"
            if (tds_dp_pct is not None and tds_dp_pct >= 80.0)
            else "dp_coverage_below_80pct"
        ),
    }

    # G3: DE Winter Cashflow (getecoback Amazon DE + EnWG § 20a tariff CPA)
    de_assoc = owner_rep.get("amazon_de_partnernet") or {}
    de_net_eur = float(de_assoc.get("net_commission_eur") or 0.0)
    de_shipped = int(de_assoc.get("shipped_items") or 0)
    de_order_mix = str(de_assoc.get("order_mix") or "")
    de_direct_orders = _extract_direct_orders(de_order_mix)
    eco_money = _find_site_money(money, "getecoback")
    eco_clicks_28d = int(eco_money.get("affiliate_click_28d") or 0)
    eco_dest = ((eco_money.get("affiliate_diagnostics") or {}).get("destinations_28d")) or {}
    eco_product_clicks_28d = int(eco_dest.get("product") or 0)
    eco_search_clicks_28d = int(eco_dest.get("search") or 0)
    eco_dp_pct = _extract_dp_pct(verify, "eco", "eco_dp_coverage")
    partner_url = str(energy_cfg.get("partnerUrl") or "").strip()

    g3 = {
        "net_commission_eur_cumulative": de_net_eur,
        "shipped_items_cumulative": de_shipped,
        "direct_orders_cumulative": de_direct_orders,
        "direct_orders_broken_zero": de_direct_orders > 0,
        "leading": {
            "affiliate_click_28d": eco_clicks_28d,
            "product_dp_clicks_28d": eco_product_clicks_28d,
            "search_fallback_clicks_28d": eco_search_clicks_28d,
            "core_dp_coverage_pct": eco_dp_pct,
            "core_dp_coverage_ge_68pct": (eco_dp_pct is not None and eco_dp_pct >= 68.0),
            "enwg_20a_module_live": bool(energy_cfg.get("switchLawReference")),
            "tariff_partner_url_configured": bool(partner_url),
        },
        "status": (
            "dual_engine_active"
            if (eco_dp_pct is not None and eco_dp_pct >= 68.0 and de_direct_orders > 0 and bool(partner_url))
            else "dp_green_awaiting_direct_order_and_partner_url"
            if (eco_dp_pct is not None and eco_dp_pct >= 68.0)
            else "dp_coverage_below_68pct"
        ),
    }

    # G4: SRE Free-Tier Guard & Heartbeat Green
    totals = verify.get("totals") or {}
    v_pass = int(totals.get("PASS") or 0)
    v_warn = int(totals.get("WARN") or 0)
    v_fail = int(totals.get("FAIL") or 0)
    y_pct = float(((d1.get("yesterday") or {}).get("pct_of_limit")) or 0.0)
    t_pct = float(((d1.get("today") or {}).get("pct_of_limit_at_pace")) or 0.0)
    d1_verdict = str(d1.get("verdict") or "unknown")

    live_ok_legacy_80 = v_pass >= 80 and v_fail == 0
    live_ok = v_pass >= live_verify_pass_min and v_fail == 0
    d1_steady_ok = y_pct <= 50.0 and t_pct <= 50.0
    gates_ok = bets_rc == 0 and master_rc == 0

    g4 = {
        "live_verify_pass": v_pass,
        "live_verify_warn": v_warn,
        "live_verify_fail": v_fail,
        "live_verify_pass_min": live_verify_pass_min,
        "live_verify_threshold_ok": live_ok,
        "live_verify_80_80_ok": live_ok_legacy_80,
        "d1_yesterday_pct": y_pct,
        "d1_today_pace_pct": t_pct,
        "d1_verdict": d1_verdict,
        "d1_steady_le_50pct_ok": d1_steady_ok,
        "check_bets_exit_code": bets_rc,
        "check_master_run_exit_code": master_rc,
        "heartbeat_code_gates_ok": gates_ok,
        "status": (
            "all_green"
            if (live_ok and d1_steady_ok and gates_ok)
            else "d1_post_cache_decay_watch"
            if (live_ok and gates_ok and not d1_steady_ok)
            else "action_required"
        ),
    }

    return {
        "reconciled_at": now_iso,
        "G1_b2b_net_usd": g1,
        "G2_us_associates_keepalive": g2,
        "G3_de_winter_cashflow": g3,
        "G4_sre_free_tier_guard": g4,
    }


def selftest() -> int:
    sample_cmo = {
        "creem": {
            "summary": {
                "verifiedNetUsd": 117.9,
                "verifiedPaidOrders": 3,
                "byPartition": {
                    "siteready_core": {"paidOrders": 1, "netUsd": 9.9},
                    "siteready_eu_battery_dpp": {"paidOrders": 1, "netUsd": 79.0},
                    "baipiaoji": {"paidOrders": 1, "netUsd": 29.0},
                },
            }
        },
        "d1": {
            "checkoutIntentAndOrders": {"bpjWeb3PaidOrders": 1, "bpjCardDraftsCreated": 0, "bpjWeb3OrdersIntent": 1},
            "siteReadyWeb7d": {"externalCheckoutStartsOk": 3, "externalUnlocksOk": 2, "externalScansOk": 10},
            "submitFunnel7d": {"badgeVerifiedCount": 2, "postSubmitActionCtrPct": 4.5},
            "siteReadyMcp7d": {"actualAuditToolCalls": 8, "handshakeAndListCalls": 300},
        },
    }
    sample_money = {
        "sites": [
            {"site": "thedollscout", "money": {"affiliate_click_28d": 12}},
            {
                "site": "getecoback",
                "money": {
                    "affiliate_click_28d": 35,
                    "affiliate_diagnostics": {"destinations_28d": {"product": 18, "search": 17}},
                },
            },
        ],
        "owner_reported": {
            "amazon_com_associates": {"ordered_items": 1, "clicks": 37},
            "amazon_de_partnernet": {"net_commission_eur": 42.5, "shipped_items": 23, "order_mix": "20 Indirect, 3 Direct"},
        },
    }
    sample_verify = {
        "totals": {"PASS": 80, "WARN": 0, "FAIL": 0},
        "modules": {
            "tds": {"checks": [{"name": "tds_us_dp_coverage_ge_75pct", "detail": "dp=82/99 (82.8%), unique_asins=35"}]},
            "eco": {"checks": [{"name": "eco_dp_coverage_ge_60pct", "detail": "dp=83, search=36, dp_ratio=69.7% (min 60.0%)"}]},
        },
    }
    sample_d1 = {"verdict": "ok", "yesterday": {"pct_of_limit": 32.4}, "today": {"pct_of_limit_at_pace": 28.1}}
    sample_energy = {"switchLawReference": "EnWG § 20a (24h-Lieferantenwechsel)", "partnerUrl": "https://www.tarifcheck.de/strom/"}

    res = compute_readings(
        sample_cmo,
        sample_money,
        sample_verify,
        sample_d1,
        sample_energy,
        bets_rc=0,
        master_rc=0,
        now_iso="2026-12-09T08:00:00Z",
    )
    assert res["G1_b2b_net_usd"]["verified_net_usd"] == 127.8, res["G1_b2b_net_usd"]
    assert res["G1_b2b_net_usd"]["milestone_1_first_dollar_met"] is True
    assert (
        res["G1_b2b_net_usd"]["creem_sku_partitions"]["baipiaoji_auto_publish_bridge_90c8859"]["skus"]["fasttrack29"]["product_id"]
        == "prod_5wDp6TvjQW1lnPSMG8yypV"
    )
    assert res["G1_b2b_net_usd"]["creem_sku_partitions"]["baipiaoji_auto_publish_bridge_90c8859"]["verified_net_usd"] == 29.0
    assert res["G1_b2b_net_usd"]["creem_sku_partitions"]["siteready_core_audit"]["verified_net_usd"] == 9.9
    assert res["G1_b2b_net_usd"]["creem_sku_partitions"]["siteready_eu_battery_dpp"]["verified_net_usd"] == 79.0
    assert res["G2_us_associates_keepalive"]["gap_orders_to_keepalive"] == 2
    assert res["G2_us_associates_keepalive"]["leading"]["us_dp_coverage_pct"] == 82.8
    assert res["G3_de_winter_cashflow"]["direct_orders_cumulative"] == 3
    assert res["G3_de_winter_cashflow"]["status"] == "dual_engine_active"
    assert res["G4_sre_free_tier_guard"]["status"] == "all_green"

    d_norm = summarize_ic_directive(
        {
            "directive_id": "ic-test",
            "issued_at": "2026-12-09T10:00:00Z",
            "cro_last_commit_grade": "A-",
            "directive_mode": "CODE_FREEZE_DISTRIBUTION_ONLY",
            "revert_commits": [],
            "mandatory_next_focus": "ASIN heal only",
        }
    )
    assert d_norm["valid"] is True and "CODE FREEZE" in d_norm["cro_obedience_rule"], d_norm
    d_active = summarize_ic_directive(
        {
            "directive_id": "ic-v24-active",
            "issued_at": "2026-12-13T14:45:00Z",
            "cro_last_commit_grade": "A",
            "directive_mode": "ACTIVE_GROWTH_AND_DISTRIBUTION",
            "revert_commits": [],
            "mandatory_next_focus": "Compound GEO + truth-driven outreach + BPJ Creem SKU bridge",
            "owner_high_roi_blockers": ["Complete Amazon.de PartnerNet €30.83 SEPA payout."],
        }
    )
    assert d_active["valid"] is True and "ADOPT_AND_SURGICALLY_REFINE" in d_active["cro_obedience_rule"], d_active
    d_bad_ceo = summarize_ic_directive(
        {
            "directive_mode": "ACTIVE_GROWTH_AND_DISTRIBUTION",
            "revert_commits": [],
            "owner_high_roi_blockers": ["Update registry.json and run python3 tools/verify_asins_de.py"],
        }
    )
    assert d_bad_ceo["valid"] is False, d_bad_ceo
    d_bad_rev = summarize_ic_directive({"directive_mode": "REVERT_REQUIRED", "revert_commits": []})
    assert d_bad_rev["valid"] is False, d_bad_rev
    d_v26 = summarize_ic_directive(
        {
            "directive_mode": "REVENUE_FIRST_CONVERSION_UNLOCK",
            "revert_commits": [],
            "owner_high_roi_blockers": [],
        }
    )
    assert d_v26["valid"] is True and "V26 TRUTH-FIRST CASH-LINE EXPANSION" in d_v26["cro_obedience_rule"], d_v26
    assert VALID_DIRECTIVE_MODES == {
        "REVENUE_FIRST_CONVERSION_UNLOCK",
        "ACTIVE_GROWTH_AND_DISTRIBUTION",
        "NORMAL_EXECUTION",
        "SAMPLE_LOCK_HOLD",
        "CODE_FREEZE_DISTRIBUTION_ONLY",
        "REVERT_REQUIRED",
        "QUOTA_EMERGENCY",
    }
    rm_sum = summarize_rainmaker_playbook(
        {
            "schema_version": 23,
            "playbook_id": "rainmaker-v23-test",
            "execution_lane": "ZERO_UI_DATA_AND_DISTRIBUTION_ONLY",
            "ammo_1_ceo_15min_cash_unlocks": [{"id": "b1"}],
            "ammo_2_cro_zero_ui_data_and_watercourses": {
                "step_1_de_winter_asin_refresh": {"target_uncaptured_models": ["Bosch Dry 4000"]}
            },
        }
    )
    assert rm_sum is not None and rm_sum["schema_version"] == 23 and rm_sum["ceo_human_cash_blockers_count"] == 1
    cd_sum = summarize_community_combat_desk(
        {
            "generated_at": "2026-12-18T03:30:00Z",
            "qualified_cards": 5,
            "golden_6h_count": 2,
            "active_48h_count": 3,
            "weekly_trojan_horse": {"recommended_slot_this_week": {"engine": "BuySomething / SourceRadar"}},
        }
    )
    assert cd_sum is not None and cd_sum["golden_6h_count"] == 2 and "BuySomething" in str(cd_sum["weekly_trojan_horse_engine"])
    moss_sum = summarize_moss_charter(
        {
            "charter_id": "moss-test-v30",
            "constitution_version": "V30_MOSS_GOVERNED_TRICAMERAL",
            "ceo_stance": "FIRST_DOLLAR_AND_DE_CASH_SCALE",
            "mode": "NORMAL_CEO_STEERING",
            "engine_allocation": {"E1_getecoback_de_au": {"compute_weight_pct": 35}},
            "chamber_overrides": {"sre_budget_cap_pct": 20, "live_verify_pass_min": 77},
        }
    )
    assert moss_sum is not None and moss_sum["live_verify_pass_min"] == 77 and moss_sum["engine_weights_pct"]["E1_getecoback_de_au"] == 35
    res_77 = compute_readings(
        sample_cmo,
        sample_money,
        {"totals": {"PASS": 77, "WARN": 1, "FAIL": 0}, "modules": sample_verify["modules"]},
        sample_d1,
        sample_energy,
        bets_rc=0,
        master_rc=0,
        now_iso="2026-12-18T05:00:00Z",
        live_verify_pass_min=77,
    )
    assert res_77["G4_sre_free_tier_guard"]["live_verify_threshold_ok"] is True
    assert res_77["G4_sre_free_tier_guard"]["status"] == "all_green"
    assert "buysomething_sourceradar" in res["G1_b2b_net_usd"]["creem_sku_partitions"]
    print("ok: opc_okr_reconcile selftest passed")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()

    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    now_iso = now.isoformat().replace("+00:00", "Z")
    day_str = now.date().isoformat()

    # Step 1.0: Read L4 MOSS Charter + Blue-Team IC Supervisor directive + Rainmaker playbook + Combat Desk
    moss_summary = summarize_moss_charter(_read_json(MOSS_CHARTER_PATH))
    ic_summary = summarize_ic_directive(_read_json(DIRECTIVE_PATH))
    rm_summary = summarize_rainmaker_playbook(_read_json(PLAYBOOK_PATH))
    combat_summary = summarize_community_combat_desk(_read_json(COMBAT_DIGEST_PATH))

    bets_rc, _ = _run_checker("tools/fleet/check_bets.py")
    master_rc, _ = _run_checker("tools/fleet/check_master_run.py")

    lv_pass_min = int((moss_summary or {}).get("live_verify_pass_min") or 77)
    readings = compute_readings(
        cmo=_read_json(CMO_PATH),
        money=_read_json(MONEY_PATH),
        verify=_read_json(VERIFY_PATH),
        d1=_read_json(D1_PATH),
        energy_cfg=_read_json(ENERGY_PARTNER_PATH),
        bets_rc=bets_rc,
        master_rc=master_rc,
        now_iso=now_iso,
        live_verify_pass_min=lv_pass_min,
    )
    snap: dict[str, Any] = {
        "active_moss_charter": moss_summary,
        "ic_directive": ic_summary,
        "active_rainmaker_playbook": rm_summary,
        "community_combat_desk": combat_summary,
        **readings,
    }

    if "--write" in argv and os.path.isfile(LEDGER_PATH):
        ledger = _read_json(LEDGER_PATH)
        ledger["last_reconciled_at"] = now_iso
        if moss_summary is not None:
            ledger["active_moss_charter"] = moss_summary
        ledger["active_ic_directive"] = {
            "directive_id": ic_summary.get("directive_id"),
            "issued_at": ic_summary.get("issued_at"),
            "cro_last_commit_grade": ic_summary.get("cro_last_commit_grade"),
            "directive_mode": ic_summary.get("directive_mode"),
            "revert_commits": ic_summary.get("revert_commits"),
            "mandatory_next_focus": ic_summary.get("mandatory_next_focus"),
            "cro_obedience_rule": ic_summary.get("cro_obedience_rule"),
        }
        if rm_summary is not None:
            ledger["active_rainmaker_playbook"] = rm_summary
        if combat_summary is not None:
            ledger["community_combat_desk"] = combat_summary
        goals = ledger.get("goals") or {}
        for gk in ("G1_b2b_net_usd", "G2_us_associates_keepalive", "G3_de_winter_cashflow", "G4_sre_free_tier_guard"):
            if gk in goals:
                goals[gk]["current"] = snap[gk]
        bs_part = ((snap["G1_b2b_net_usd"].get("creem_sku_partitions") or {}).get("buysomething_sourceradar")) or {}
        hist = [h for h in (ledger.get("history") or []) if h.get("date") != day_str]
        hist.append(
            {
                "date": day_str,
                "at": now_iso,
                "ic_directive_mode": ic_summary.get("directive_mode"),
                "g1_net_usd": snap["G1_b2b_net_usd"]["verified_net_usd"],
                "g1_buysomething_usd": bs_part.get("verified_net_usd", 0.0),
                "g1_checkout_starts_7d": snap["G1_b2b_net_usd"]["leading"]["externalCheckoutStartsOk"],
                "g1_badge_verified_7d": snap["G1_b2b_net_usd"]["leading"]["badgeVerifiedCount"],
                "g2_us_orders": snap["G2_us_associates_keepalive"]["ordered_items_180d"],
                "g2_tds_clicks_28d": snap["G2_us_associates_keepalive"]["leading"]["tds_affiliate_click_28d"],
                "g2_us_dp_pct": snap["G2_us_associates_keepalive"]["leading"]["us_dp_coverage_pct"],
                "g3_de_net_eur": snap["G3_de_winter_cashflow"]["net_commission_eur_cumulative"],
                "g3_de_direct_orders": snap["G3_de_winter_cashflow"]["direct_orders_cumulative"],
                "g3_eco_clicks_28d": snap["G3_de_winter_cashflow"]["leading"]["affiliate_click_28d"],
                "g3_de_dp_pct": snap["G3_de_winter_cashflow"]["leading"]["core_dp_coverage_pct"],
                "g4_verify_pass": snap["G4_sre_free_tier_guard"]["live_verify_pass"],
                "g4_verify_fail": snap["G4_sre_free_tier_guard"]["live_verify_fail"],
                "g4_d1_yesterday_pct": snap["G4_sre_free_tier_guard"]["d1_yesterday_pct"],
                "g4_d1_today_pace_pct": snap["G4_sre_free_tier_guard"]["d1_today_pace_pct"],
                "g4_gates_ok": snap["G4_sre_free_tier_guard"]["heartbeat_code_gates_ok"],
            }
        )
        ledger["history"] = hist[-60:]
        with open(LEDGER_PATH, "w", encoding="utf-8") as f:
            json.dump(ledger, f, ensure_ascii=False, indent=1)
            f.write("\n")

    print(json.dumps(snap, ensure_ascii=False, indent=2))
    return 0 if ic_summary.get("valid", False) else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
