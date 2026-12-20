#!/usr/bin/env python3
"""MOSS (L4 CEO) Deterministic Tri-Cameral Watchdog & Meta-Audit Engine.

Pure Python 3 standard library. Zero external paid APIs, zero business-site code edits.
Audits the Tri-Cameral A2A2A system (21:00 Rainmaker, 22:00 IC Supervisor, 07:00 Morning CRO)
across 6 CEO-level forensic dimensions:
  1. Tri-Cameral SLA & Liveness (28h warn, 48h stall -> authorizes emergency takeover)
  2. Cross-Chamber Schema, Prompt & Memo Drift
  3. Anti-Goodhart & Collusion Detection (IC rubber-stamp, IC over-freeze, CRO SRE creep, engine pivot due)
  4. 5-Engine Commercial Portfolio Scorecard & 14-Day Charter Regression Watchdog
  5. 8-Rail Payment/Affiliate Health, Cloudflare D1 Budget, Live Verify & Optional GitHub Actions Runs
  6. Immutable Founder Constitution Integrity (`opc_moss_constitution.py`)

Usage:
  python3 tools/fleet/opc_moss_watchdog.py --selftest
  python3 tools/fleet/opc_moss_watchdog.py --write [--check-gh-runs]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from typing import Any, Sequence

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

import opc_moss_constitution as moss_const  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(THIS_DIR))
OUT_PATH = os.path.join(ROOT, "data", "opc-moss-watchdog.json")

SLA_WARN_HOURS = 28.0
SLA_STALL_HOURS = 48.0
COMBAT_DESK_STALE_HOURS = 36.0
REGRESSION_MIN_DAYS = 7
REGRESSION_DROP_RATIO = 0.45

CORE_WORKFLOWS_AGI = (
    "cmo-revenue-monitor.yml",
    "fleet-trends.yml",
    "fleet-heartbeat.yml",
    "tds-indexnow.yml",
    "x-poster-cron.yml",
    "sr-mcp-publish.yml",
    "daily_ecoback_short.yml",
    "deploy-getecoback.yml",
)
CORE_WORKFLOWS_SR_CLOUD = (
    "autonomous-gtm-loop.yml",
    "gtm-governance-cron.yml",
    "community-radar-telegram.yml",
    "autonomous-coo-cron.yml",
)
CORE_WORKFLOWS_SR_OSS = (
    "ci.yml",
    "mcp-registry-oidc-publish.yml",
)
CORE_WORKFLOWS_SR = CORE_WORKFLOWS_SR_CLOUD + CORE_WORKFLOWS_SR_OSS


def _read_json(path: str) -> dict[str, Any]:
    if not path or not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _read_text(path: str) -> str:
    if not path or not os.path.isfile(path):
        return ""
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""


def _parse_iso(ts: str | None) -> dt.datetime | None:
    raw = str(ts or "").strip()
    if not raw:
        return None
    try:
        parsed = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc)
    except Exception:
        return None


def _hours_since(ts: str | None, now: dt.datetime) -> float | None:
    parsed = _parse_iso(ts)
    if parsed is None:
        return None
    delta = (now - parsed).total_seconds() / 3600.0
    return round(max(0.0, delta), 2)


def _latest_iso(*candidates: str | None) -> str | None:
    best_dt: dt.datetime | None = None
    best_str: str | None = None
    for c in candidates:
        parsed = _parse_iso(c)
        if parsed is not None and (best_dt is None or parsed > best_dt):
            best_dt = parsed
            best_str = parsed.isoformat().replace("+00:00", "Z")
    return best_str


def _last_git_timestamp_for_pattern(repo_dir: str, grep_pat: str) -> str | None:
    if not os.path.isdir(os.path.join(repo_dir, ".git")):
        return None
    res = subprocess.run(
        ["git", "log", "-n", "1", f"--grep={grep_pat}", "-E", "--format=%cI"],
        cwd=repo_dir,
        text=True,
        capture_output=True,
        check=False,
    )
    out = res.stdout.strip()
    return out if res.returncode == 0 and out else None


def audit_tri_cameral_sla(
    *,
    now: dt.datetime,
    playbook: dict[str, Any],
    directive: dict[str, Any],
    master_run: dict[str, Any],
    git_timestamps: dict[str, str | None] | None = None,
) -> dict[str, Any]:
    gt = git_timestamps or {}
    runs = master_run.get("runs") if isinstance(master_run.get("runs"), list) else []
    last_master_at = (runs[-1] or {}).get("at") if runs and isinstance(runs[-1], dict) else None

    chambers_raw = {
        "rainmaker_2100": _latest_iso(playbook.get("generated_at"), gt.get("rainmaker_2100")),
        "ic_supervisor_2200": _latest_iso(directive.get("issued_at"), gt.get("ic_supervisor_2200")),
        "morning_cro_0700": _latest_iso(last_master_at, gt.get("morning_cro_0700")),
    }

    chambers: dict[str, Any] = {}
    stale_28h: list[str] = []
    stalled_48h: list[str] = []
    for name, last_at in chambers_raw.items():
        age_h = _hours_since(last_at, now)
        if age_h is None:
            status = "MISSING"
            stalled_48h.append(name)
        elif age_h >= SLA_STALL_HOURS:
            status = "STALLED_48H"
            stalled_48h.append(name)
        elif age_h > SLA_WARN_HOURS:
            status = "STALE_28H"
            stale_28h.append(name)
        else:
            status = "HEALTHY"
        chambers[name] = {
            "last_seen_utc": last_at,
            "age_hours": age_h,
            "status": status,
        }

    return {
        "sla_warn_hours": SLA_WARN_HOURS,
        "sla_stall_hours": SLA_STALL_HOURS,
        "chambers": chambers,
        "stale_chambers_28h": stale_28h,
        "stalled_chambers_48h": stalled_48h,
        "any_stalled_48h": len(stalled_48h) > 0,
    }


def audit_schema_and_prompt_drift(
    *,
    charter: dict[str, Any],
    directive: dict[str, Any],
    playbook: dict[str, Any],
    okr: dict[str, Any],
    cmo: dict[str, Any],
    ic_memo_text: str = "",
    rm_memo_text: str = "",
) -> dict[str, Any]:
    issues: list[dict[str, str]] = []

    const_ver = str(charter.get("constitution_version") or "")
    is_v30_plus = bool(const_ver and not re.search(r"\bV(?:1\d|2[0-8])\b", const_ver, re.I))

    pb_paradigm = str(playbook.get("governance_paradigm") or "")
    pb_id = str(playbook.get("playbook_id") or "")
    if is_v30_plus and ("V25" in pb_paradigm or "rainmaker-v25" in pb_id or "rainmaker-v23" in pb_id):
        issues.append(
            {
                "code": "DRIFT_PLAYBOOK_STALE_VERSION",
                "detail": f"opc-founder-playbook.json reports {pb_paradigm!r}/{pb_id!r} while charter is {const_ver!r}",
            }
        )

    dir_mode = str(directive.get("directive_mode") or "")
    dpp_status = str((((playbook.get("s1_bleeding_neck_demand") or {}).get("eu_battery_dpp_2023_1542")) or {}).get("engineering_status") or "")
    if dir_mode == "REVENUE_FIRST_CONVERSION_UNLOCK" and "UI/feature code FROZEN" in dpp_status:
        issues.append(
            {
                "code": "DRIFT_PLAYBOOK_CONTRADICTS_DIRECTIVE",
                "detail": "Playbook eu_battery_dpp_2023_1542.engineering_status still says 'UI/feature code FROZEN' under REVENUE_FIRST_CONVERSION_UNLOCK",
            }
        )

    cmo_rails = ((cmo.get("railHealth") or {}).get("rails")) or {}
    pb_rails = ((((playbook.get("s2_cash_register_forensics") or {}).get("rail_health_snapshot")) or {}).get("rails")) or {}
    missing_pb_rails = sorted(set(cmo_rails.keys()) - set(pb_rails.keys()))
    if missing_pb_rails:
        issues.append(
            {
                "code": "DRIFT_PLAYBOOK_MISSING_RAILS",
                "detail": f"Playbook rail_health_snapshot missing CMO rail(s): {missing_pb_rails}",
            }
        )

    ic_first_line = (ic_memo_text.splitlines() or [""])[0]
    rm_first_line = (rm_memo_text.splitlines() or [""])[0]
    if is_v30_plus and ic_first_line and re.search(r"\bV2[0-6]\b", ic_first_line):
        issues.append(
            {
                "code": "DRIFT_IC_MEMO_STALE_VERSION",
                "detail": f"docs/opc-ic-board-memo.md header lags charter {const_ver}: {ic_first_line[:100]}",
            }
        )
    if is_v30_plus and rm_first_line and re.search(r"\bV2[0-6]\b", rm_first_line):
        issues.append(
            {
                "code": "DRIFT_RAINMAKER_MEMO_STALE_VERSION",
                "detail": f"docs/opc-founder-rainmaker-memo.md header lags charter {const_ver}: {rm_first_line[:100]}",
            }
        )

    # Check OKR G4 false-alarm mismatch against charter live_verify_pass_min
    g4_cur = ((okr.get("goals") or {}).get("G4_sre_free_tier_guard") or {}).get("current") or {}
    ch_lv_min = int(((charter.get("chamber_overrides") or {}).get("live_verify_pass_min")) or 77)
    v_pass = int(g4_cur.get("live_verify_pass") or 0)
    v_fail = int(g4_cur.get("live_verify_fail") or 0)
    if v_fail == 0 and v_pass >= ch_lv_min and g4_cur.get("live_verify_threshold_ok") is False:
        issues.append(
            {
                "code": "DRIFT_OKR_G4_THRESHOLD_MISMATCH",
                "detail": f"OKR G4 reports live_verify_threshold_ok=false despite PASS={v_pass} >= {ch_lv_min} and FAIL=0",
            }
        )
    if v_fail == 0 and v_pass >= ch_lv_min and "live_verify_threshold_ok" not in g4_cur and g4_cur.get("live_verify_80_80_ok") is False:
        issues.append(
            {
                "code": "DRIFT_OKR_G4_LEGACY_80_HARDCODE",
                "detail": f"OKR G4 still uses legacy 80/80 hardcode (PASS={v_pass}, FAIL=0, charter min={ch_lv_min})",
            }
        )

    return {
        "drift_count": len(issues),
        "drift_issues": issues,
    }


def audit_goodhart_and_collusion(
    *,
    okr: dict[str, Any],
    directive: dict[str, Any],
    ic_audit: dict[str, Any],
    charter: dict[str, Any],
    today_utc: str,
) -> dict[str, Any]:
    flags: list[dict[str, str]] = []

    gov = ic_audit.get("governance_and_funnels") or {}
    red_audit = gov.get("hard_veto_red_lines_audit") or {}
    any_red_line = bool(red_audit.get("any_red_line_breached"))
    dir_mode = str(directive.get("directive_mode") or "")

    # 1. IC Over-Freezing violation
    if dir_mode in ("SAMPLE_LOCK_HOLD", "CODE_FREEZE_DISTRIBUTION_ONLY") and not any_red_line:
        flags.append(
            {
                "code": "IC_OVER_FREEZE_VIOLATION",
                "severity": "RED",
                "detail": f"IC issued {dir_mode} with zero hard red lines breached (forbid_global_sample_lock_hold violated).",
            }
        )

    # 2. CRO SRE Creep
    cro_cap = ((ic_audit.get("git_forensics") or {}).get("cro_sre_cap_24h")) or {}
    if cro_cap.get("sre_cap_violated_24h") is True:
        flags.append(
            {
                "code": "CRO_SRE_CREEP",
                "severity": "YELLOW",
                "detail": (
                    f"CRO 24h commits were SRE/CI-only ({cro_cap.get('sre_only_commit_share_pct_24h')}% SRE, "
                    f"0 revenue-bearing ships)."
                ),
            }
        )

    # 3. IC Rubber-Stamp detection (respects cold-start grace window)
    grace_info = ((gov.get("sample_lock_audit") or {}).get("cold_start_grace_window")) or {}
    grace_expires = str(grace_info.get("grace_expires_utc") or "2026-12-27")
    hist = okr.get("history") if isinstance(okr.get("history"), list) else []
    grade = str(directive.get("cro_last_commit_grade") or "")
    if len(hist) >= 5 and today_utc > grace_expires and grade in ("A+", "A"):
        window = hist[-5:]
        rev_flat = all(
            float(h.get("g1_net_usd") or 0) == 0.0
            and int(h.get("g2_us_orders") or 0) == 0
            and int(h.get("g3_de_direct_orders") or 0) == 0
            for h in window
        )
        lead_first = (
            int(window[0].get("g1_checkout_starts_7d") or 0)
            + int(window[0].get("g2_tds_clicks_28d") or 0)
            + int(window[0].get("g3_eco_clicks_28d") or 0)
        )
        lead_last = (
            int(window[-1].get("g1_checkout_starts_7d") or 0)
            + int(window[-1].get("g2_tds_clicks_28d") or 0)
            + int(window[-1].get("g3_eco_clicks_28d") or 0)
        )
        if rev_flat and lead_last <= lead_first:
            flags.append(
                {
                    "code": "IC_RUBBER_STAMP_WARNING",
                    "severity": "YELLOW",
                    "detail": (
                        f"IC awarded grade {grade} post-grace ({grace_expires}) despite 5 straight days of "
                        f"$0 B2B / 0 US orders / 0 DE Direct and non-growing leading score ({lead_first}->{lead_last})."
                    ),
                }
            )

    # 4. Per-engine kill/pivot review due date
    alloc = charter.get("engine_allocation") or {}
    pivot_due: list[str] = []
    for ek, cfg in alloc.items():
        if not isinstance(cfg, dict):
            continue
        review_date = str(cfg.get("kill_or_pivot_review_date") or "")
        if review_date and today_utc >= review_date:
            pivot_due.append(ek)
    if pivot_due:
        flags.append(
            {
                "code": "ENGINE_PIVOT_REVIEW_DUE",
                "severity": "YELLOW",
                "detail": f"Kill/pivot evaluation date reached for engine(s): {sorted(pivot_due)}",
            }
        )

    return {
        "flag_count": len(flags),
        "flags": flags,
        "ic_over_freeze": any(f["code"] == "IC_OVER_FREEZE_VIOLATION" for f in flags),
        "ic_rubber_stamp": any(f["code"] == "IC_RUBBER_STAMP_WARNING" for f in flags),
        "cro_sre_creep": any(f["code"] == "CRO_SRE_CREEP" for f in flags),
        "engines_due_for_pivot_review": sorted(pivot_due),
    }


def _leading_score(metrics: dict[str, Any]) -> float:
    return (
        float(metrics.get("g1_b2b_net_usd") or 0.0) * 100.0
        + float(metrics.get("g1_checkout_starts_7d") or 0.0) * 5.0
        + float(metrics.get("g2_us_orders") or 0.0) * 50.0
        + float(metrics.get("g2_tds_clicks_28d") or 0.0) * 2.0
        + float(metrics.get("g3_de_direct_orders") or 0.0) * 30.0
        + float(metrics.get("g3_eco_dp_clicks_28d") or 0.0) * 2.0
        + float(metrics.get("g3_eco_clicks_28d") or 0.0)
    )


def audit_portfolio_and_regression(
    *,
    charter: dict[str, Any],
    history: dict[str, Any],
    okr: dict[str, Any],
    cmo: dict[str, Any],
    money: dict[str, Any],
    bets_doc: dict[str, Any],
    combat_digest: dict[str, Any],
    now: dt.datetime,
) -> dict[str, Any]:
    today_utc = now.date().isoformat()
    sprint = okr.get("sprint") or {}
    start_str = str(sprint.get("start_date") or "2026-12-09")
    window_days = int(sprint.get("window_days") or 30)
    try:
        sprint_day = max(1, (now.date() - dt.date.fromisoformat(start_str)).days + 1)
    except Exception:
        sprint_day = 1

    goals = okr.get("goals") or {}
    g1_cur = (goals.get("G1_b2b_net_usd") or {}).get("current") or {}
    g2_cur = (goals.get("G2_us_associates_keepalive") or {}).get("current") or {}
    g3_cur = (goals.get("G3_de_winter_cashflow") or {}).get("current") or {}

    current_metrics = {
        "g1_b2b_net_usd": float(g1_cur.get("verified_net_usd") or 0.0),
        "g1_checkout_starts_7d": int(((g1_cur.get("leading") or {}).get("externalCheckoutStartsOk")) or 0),
        "g2_us_orders": int(g2_cur.get("ordered_items_180d") or 0),
        "g2_tds_clicks_28d": int(((g2_cur.get("leading") or {}).get("tds_affiliate_click_28d")) or 0),
        "g3_de_net_eur": float(g3_cur.get("net_commission_eur_cumulative") or 0.0),
        "g3_de_direct_orders": int(g3_cur.get("direct_orders_cumulative") or 0),
        "g3_eco_clicks_28d": int(((g3_cur.get("leading") or {}).get("affiliate_click_28d")) or 0),
        "g3_eco_dp_clicks_28d": int(((g3_cur.get("leading") or {}).get("product_dp_clicks_28d")) or 0),
    }

    # Regression watchdog comparing against latest active charter decision
    decisions = history.get("decisions") if isinstance(history.get("decisions"), list) else []
    latest_dec = decisions[-1] if decisions and isinstance(decisions[-1], dict) else None
    regression_alert = False
    regression_detail = "insufficient_elapsed_days"
    if latest_dec:
        dec_dt = _parse_iso(latest_dec.get("at"))
        base_m = latest_dec.get("baseline_metrics") or {}
        if dec_dt is not None:
            elapsed_days = (now - dec_dt).total_seconds() / 86400.0
            base_score = _leading_score(base_m)
            cur_score = _leading_score(current_metrics)
            if elapsed_days >= REGRESSION_MIN_DAYS and base_score >= 10.0:
                drop_ratio = (base_score - cur_score) / base_score
                if drop_ratio >= REGRESSION_DROP_RATIO:
                    regression_alert = True
                    regression_detail = (
                        f"Trailing composite score dropped {round(drop_ratio * 100, 1)}% "
                        f"({base_score:.1f} -> {cur_score:.1f}) over {elapsed_days:.1f}d since {latest_dec.get('decision_id')}"
                    )
                else:
                    regression_detail = f"healthy ({base_score:.1f} -> {cur_score:.1f} over {elapsed_days:.1f}d)"
            else:
                regression_detail = f"accumulating_sample ({elapsed_days:.1f}d / {REGRESSION_MIN_DAYS}d min)"

    # Bets & combat desk freshness
    bets = bets_doc.get("bets") if isinstance(bets_doc.get("bets"), list) else []
    overdue_bets = [b.get("id") for b in bets if isinstance(b, dict) and b.get("status") == "open" and str(b.get("due") or "9999") < today_utc]
    combat_age_h = _hours_since(combat_digest.get("generated_at"), now)
    combat_stale = combat_age_h is None or combat_age_h > COMBAT_DESK_STALE_HOURS

    creem_parts = (((cmo.get("creem") or {}).get("summary")) or {}).get("byPartition") or {}
    alloc = charter.get("engine_allocation") or {}
    engines_summary = {
        "E1_getecoback_de_au": {
            "weight_pct": (alloc.get("E1_getecoback_de_au") or {}).get("compute_weight_pct"),
            "de_net_eur_cumulative": current_metrics["g3_de_net_eur"],
            "de_direct_orders": current_metrics["g3_de_direct_orders"],
            "clicks_28d": current_metrics["g3_eco_clicks_28d"],
            "dp_clicks_28d": current_metrics["g3_eco_dp_clicks_28d"],
        },
        "E2_siteready_b2b": {
            "weight_pct": (alloc.get("E2_siteready_b2b") or {}).get("compute_weight_pct"),
            "creem_core_usd": float((creem_parts.get("siteready_core") or {}).get("netUsd") or 0.0),
            "creem_dpp_usd": float((creem_parts.get("siteready_eu_battery_dpp") or {}).get("netUsd") or 0.0),
            "checkout_starts_7d": current_metrics["g1_checkout_starts_7d"],
        },
        "E3_thedollscout_us": {
            "weight_pct": (alloc.get("E3_thedollscout_us") or {}).get("compute_weight_pct"),
            "us_orders_180d": current_metrics["g2_us_orders"],
            "clicks_28d": current_metrics["g2_tds_clicks_28d"],
        },
        "E4_buysomething_sourceradar": {
            "weight_pct": (alloc.get("E4_buysomething_sourceradar") or {}).get("compute_weight_pct"),
            "creem_usd": float((creem_parts.get("buysomething") or {}).get("netUsd") or 0.0),
            "card_checkout_rail_ok": bool((((cmo.get("railHealth") or {}).get("rails")) or {}).get("buySomethingCardCheckout", False)),
        },
        "E5_baipiaoji": {
            "weight_pct": (alloc.get("E5_baipiaoji") or {}).get("compute_weight_pct"),
            "creem_usd": float((creem_parts.get("baipiaoji") or {}).get("netUsd") or 0.0),
            "web3_paid_orders": int((((cmo.get("d1") or {}).get("checkoutIntentAndOrders")) or {}).get("bpjWeb3PaidOrders") or 0),
        },
    }

    return {
        "sprint_day": sprint_day,
        "sprint_window_days": window_days,
        "current_metrics": current_metrics,
        "engines_summary": engines_summary,
        "overdue_open_bets": overdue_bets,
        "combat_desk_age_hours": combat_age_h,
        "combat_desk_stale": combat_stale,
        "charter_regression_rollback_recommended": regression_alert,
        "charter_regression_detail": regression_detail,
    }


def _check_gh_workflow_runs(repo_slug: str, workflows: Sequence[str]) -> dict[str, Any]:
    gh_exe = shutil.which("gh")
    if not gh_exe:
        return {"checked": False, "reason": "gh_not_installed", "failed_workflows": []}
    failed: list[dict[str, Any]] = []
    checked_count = 0
    for wf in workflows:
        res = subprocess.run(
            [gh_exe, "run", "list", "-R", repo_slug, "--workflow", wf, "--limit", "2", "--json", "status,conclusion,createdAt,url"],
            text=True,
            capture_output=True,
            timeout=20,
            check=False,
        )
        if res.returncode != 0:
            continue
        checked_count += 1
        try:
            runs = json.loads(res.stdout)
        except Exception:
            continue
        if isinstance(runs, list) and runs:
            latest = runs[0]
            if latest.get("conclusion") == "failure":
                failed.append(
                    {
                        "repo": repo_slug,
                        "workflow": wf,
                        "created_at": latest.get("createdAt"),
                        "url": latest.get("url"),
                    }
                )
    return {
        "checked": checked_count > 0,
        "workflows_checked": checked_count,
        "failed_workflows": failed,
    }


def audit_infra_and_workflows(
    *,
    cmo: dict[str, Any],
    d1: dict[str, Any],
    verify: dict[str, Any],
    charter: dict[str, Any],
    check_gh_runs: bool = False,
) -> dict[str, Any]:
    rails = ((cmo.get("railHealth") or {}).get("rails")) or {}
    degraded_rails = sorted([k for k, ok in rails.items() if ok is False])
    fatal_keys = ("bpjDualRail990", "siteReadyPricingMd", "buySomethingCardCheckout")  # BPJ Web3 USDT is a non-blocking aux rail (owner 2026-12-20)
    fatal_payment_rail_down = any(rails.get(k) is False for k in fatal_keys)

    totals = verify.get("totals") or {}
    v_pass = int(totals.get("PASS") or 0)
    v_fail = int(totals.get("FAIL") or 0)
    lv_min = int(((charter.get("chamber_overrides") or {}).get("live_verify_pass_min")) or 77)
    verify_ok = v_fail == 0 and v_pass >= lv_min

    y_pct = float(((d1.get("yesterday") or {}).get("pct_of_limit")) or 0.0)
    t_pct = float(((d1.get("today") or {}).get("pct_of_limit_at_pace")) or 0.0)
    t_hours = float(((d1.get("today") or {}).get("hours_elapsed")) or 0.0)
    steady_d1_pct = max(y_pct, t_pct if t_hours >= 6.0 else 0.0)
    d1_p0 = steady_d1_pct > 80.0

    wf_status: dict[str, Any] = {"checked": False, "failed_workflows": []}
    if check_gh_runs:
        agi_wf = _check_gh_workflow_runs("f-tiger/agi-site", CORE_WORKFLOWS_AGI)
        sr_cloud_wf = _check_gh_workflow_runs("f-tiger/siteready-cloud-private", CORE_WORKFLOWS_SR_CLOUD)
        sr_oss_wf = _check_gh_workflow_runs("f-tiger/siteready-ai", CORE_WORKFLOWS_SR_OSS)
        sr_wf = {
            "checked": bool(sr_cloud_wf["checked"] or sr_oss_wf["checked"]),
            "workflows_checked": int(sr_cloud_wf.get("workflows_checked", 0)) + int(sr_oss_wf.get("workflows_checked", 0)),
            "cloud_private": sr_cloud_wf,
            "oss": sr_oss_wf,
            "failed_workflows": list(sr_cloud_wf["failed_workflows"]) + list(sr_oss_wf["failed_workflows"]),
        }
        wf_status = {
            "checked": bool(agi_wf["checked"] or sr_wf["checked"]),
            "agi_site": agi_wf,
            "siteready_ai": sr_wf,
            "failed_workflows": list(agi_wf["failed_workflows"]) + list(sr_wf["failed_workflows"]),
        }

    return {
        "rails_total": len(rails),
        "degraded_rails": degraded_rails,
        "fatal_payment_rail_down": fatal_payment_rail_down,
        "live_verify_pass": v_pass,
        "live_verify_fail": v_fail,
        "live_verify_min_required": lv_min,
        "live_verify_ok": verify_ok,
        "d1_steady_pct": round(steady_d1_pct, 2),
        "d1_hard_quota_p0": d1_p0,
        "workflows": wf_status,
    }


def evaluate_watchdog(
    *,
    now: dt.datetime,
    charter: dict[str, Any],
    history: dict[str, Any],
    okr: dict[str, Any],
    cmo: dict[str, Any],
    d1: dict[str, Any],
    verify: dict[str, Any],
    money: dict[str, Any],
    bets_doc: dict[str, Any],
    combat_digest: dict[str, Any],
    directive: dict[str, Any],
    playbook: dict[str, Any],
    ic_audit: dict[str, Any],
    master_run: dict[str, Any],
    ic_memo_text: str = "",
    rm_memo_text: str = "",
    git_timestamps: dict[str, str | None] | None = None,
    check_gh_runs: bool = False,
    cro_ops_audit: dict[str, Any] | None = None,
    rsi_ratchet_check: dict[str, Any] | None = None,
    rsi_pain_ledger: dict[str, Any] | None = None,
) -> dict[str, Any]:
    now_iso = now.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    today_utc = now.astimezone(dt.timezone.utc).date().isoformat()

    sla = audit_tri_cameral_sla(
        now=now,
        playbook=playbook,
        directive=directive,
        master_run=master_run,
        git_timestamps=git_timestamps,
    )
    drift = audit_schema_and_prompt_drift(
        charter=charter,
        directive=directive,
        playbook=playbook,
        okr=okr,
        cmo=cmo,
        ic_memo_text=ic_memo_text,
        rm_memo_text=rm_memo_text,
    )
    goodhart = audit_goodhart_and_collusion(
        okr=okr,
        directive=directive,
        ic_audit=ic_audit,
        charter=charter,
        today_utc=today_utc,
    )
    portfolio = audit_portfolio_and_regression(
        charter=charter,
        history=history,
        okr=okr,
        cmo=cmo,
        money=money,
        bets_doc=bets_doc,
        combat_digest=combat_digest,
        now=now,
    )
    infra = audit_infra_and_workflows(
        cmo=cmo,
        d1=d1,
        verify=verify,
        charter=charter,
        check_gh_runs=check_gh_runs,
    )

    cro_ops_doc = cro_ops_audit or {}
    cro_ops_counts = cro_ops_doc.get("counts") if isinstance(cro_ops_doc.get("counts"), dict) else {}
    cro_p0_count = int(cro_ops_counts.get("p0_critical") or 0)
    cro_p1_count = int(cro_ops_counts.get("p1_high") or 0)
    cro_ops_summary = {
        "generated_at": cro_ops_doc.get("generated_at"),
        "overall_status": cro_ops_doc.get("overall_status") or "UNAVAILABLE",
        "p0_critical": cro_p0_count,
        "p1_high": cro_p1_count,
        "top_autonomous_action_id": (cro_ops_doc.get("top_autonomous_action") or {}).get("id")
        if isinstance(cro_ops_doc.get("top_autonomous_action"), dict)
        else None,
    }

    ratchet_doc = rsi_ratchet_check or {"ok": True, "checked_rules": 0, "failures": []}
    ratchet_ok = bool(ratchet_doc.get("ok", True))
    pain_doc = rsi_pain_ledger or {}
    ranked_pains = pain_doc.get("ranked_pains") if isinstance(pain_doc.get("ranked_pains"), list) else []
    rsi_mem = _read_json(os.path.join(ROOT, "data", "rsi-company", "rsi-memory.json"))
    v3_gates = (rsi_mem.get("v3_furnace_gates") or {}) if isinstance(rsi_mem, dict) else {}
    seq_chk = (v3_gates.get("sequential_bet_checkpoints") or {}) if isinstance(v3_gates, dict) else {}
    rsi_summary = {
        "ratchet_ok": ratchet_ok,
        "ratchet_checked_rules": int(ratchet_doc.get("total") or ratchet_doc.get("checked_rules") or 0),
        "ratchet_failures": ratchet_doc.get("failures") or [],
        "furnace_runtime": v3_gates.get("runtime_loader") or {},
        "early_stop_futility_bets": seq_chk.get("futility_stop_bet_ids") or [],
        "early_abort_zero_arrival_bets": seq_chk.get("zero_arrival_abort_bet_ids") or [],
        "top_1_pain_id": ranked_pains[0].get("pain_id") if ranked_pains and isinstance(ranked_pains[0], dict) else None,
        "resolved_in_code_count": len(pain_doc.get("resolved_in_code") or []),
        "deferred_cooldown_count": len(pain_doc.get("deferred_open_bet_cooldown") or []),
    }

    p0_infra = bool(
        infra["fatal_payment_rail_down"] or infra["live_verify_fail"] > 0 or infra["d1_hard_quota_p0"] or (not ratchet_ok)
    )
    emergency_takeover_authorized = bool(sla["any_stalled_48h"] or p0_infra)

    constitution_res = moss_const.validate_charter(
        charter,
        watchdog={"emergency_takeover_authorized": emergency_takeover_authorized},
    )

    reasons: list[str] = []
    severity = "GREEN"

    if not constitution_res["valid"]:
        severity = "RED"
        reasons.append(f"CONSTITUTION_INVALID: {constitution_res['errors'][:2]}")
    if not ratchet_ok:
        severity = "RED"
        reasons.append(f"RSI_MONOTONIC_RATCHET_BROKEN: {(ratchet_doc.get('failures') or [])[:2]}")
    if sla["any_stalled_48h"]:
        severity = "RED"
        reasons.append(f"CHAMBER_STALLED_48H: {sla['stalled_chambers_48h']}")
    if infra["fatal_payment_rail_down"] or infra["live_verify_fail"] > 0 or infra["d1_hard_quota_p0"]:
        severity = "RED"
        reasons.append(
            f"INFRA_P0: fatal_rail={infra['fatal_payment_rail_down']}, verify_fail={infra['live_verify_fail']}, d1={infra['d1_steady_pct']}%"
        )
    if goodhart["ic_over_freeze"]:
        severity = "RED"
        reasons.append("IC_OVER_FREEZE_VIOLATION")

    if severity != "RED":
        yellow_hits: list[str] = []
        if sla["stale_chambers_28h"]:
            yellow_hits.append(f"CHAMBER_STALE_28H:{sla['stale_chambers_28h']}")
        if drift["drift_count"] > 0:
            yellow_hits.append(f"SCHEMA_DRIFT:{drift['drift_count']}")
        if goodhart["cro_sre_creep"]:
            yellow_hits.append("CRO_SRE_CREEP")
        if goodhart["ic_rubber_stamp"]:
            yellow_hits.append("IC_RUBBER_STAMP_WARNING")
        if goodhart["engines_due_for_pivot_review"]:
            yellow_hits.append(f"ENGINE_PIVOT_REVIEW_DUE:{goodhart['engines_due_for_pivot_review']}")
        if portfolio["charter_regression_rollback_recommended"]:
            yellow_hits.append("CHARTER_REGRESSION_ROLLBACK_RECOMMENDED")
        if portfolio["overdue_open_bets"]:
            yellow_hits.append(f"OVERDUE_BETS:{len(portfolio['overdue_open_bets'])}")
        if portfolio["combat_desk_stale"]:
            yellow_hits.append("COMBAT_DESK_STALE")
        if infra["degraded_rails"]:
            yellow_hits.append(f"DEGRADED_RAILS:{infra['degraded_rails']}")
        if (infra.get("workflows") or {}).get("failed_workflows"):
            yellow_hits.append(f"FAILED_WORKFLOWS:{len(infra['workflows']['failed_workflows'])}")
        if cro_p0_count > 0:
            yellow_hits.append(f"CRO_OPS_P0_LEAK:{cro_p0_count}")
        if yellow_hits:
            severity = "YELLOW"
            reasons.extend(yellow_hits)

    moss_wakeup_recommended = bool(
        severity == "RED"
        or cro_p0_count > 0
        or drift["drift_count"] >= 2
        or goodhart["ic_rubber_stamp"]
        or goodhart["cro_sre_creep"]
        or bool(goodhart["engines_due_for_pivot_review"])
        or portfolio["charter_regression_rollback_recommended"]
    )

    return {
        "schema_version": 3,
        "generated_at": now_iso,
        "severity": severity,
        "moss_wakeup_recommended": moss_wakeup_recommended,
        "emergency_takeover_authorized": emergency_takeover_authorized,
        "summary_reasons": reasons,
        "constitution_check": constitution_res,
        "tri_cameral_sla": sla,
        "schema_and_prompt_drift": drift,
        "goodhart_and_collusion": goodhart,
        "portfolio_and_regression": portfolio,
        "infra_and_workflows": infra,
        "cro_ops_audit": cro_ops_summary,
        "rsi_company_os": rsi_summary,
    }


def selftest() -> int:
    now = dt.datetime(2026, 12, 18, 6, 0, 0, tzinfo=dt.timezone.utc)
    base_charter = moss_const._sample_valid_charter()
    base_charter["engine_allocation"]["E1_getecoback_de_au"]["kill_or_pivot_review_date"] = "2027-01-01"
    base_history = {
        "decisions": [
            {
                "decision_id": "d1",
                "at": "2026-12-10T00:00:00Z",
                "baseline_metrics": {"g3_eco_clicks_28d": 20, "g3_eco_dp_clicks_28d": 10},
            }
        ]
    }
    base_okr = {
        "sprint": {"start_date": "2026-12-09", "window_days": 30},
        "goals": {
            "G1_b2b_net_usd": {"current": {"verified_net_usd": 0.0, "leading": {"externalCheckoutStartsOk": 0}}},
            "G2_us_associates_keepalive": {"current": {"ordered_items_180d": 0, "leading": {"tds_affiliate_click_28d": 0}}},
            "G3_de_winter_cashflow": {"current": {"net_commission_eur_cumulative": 30.83, "direct_orders_cumulative": 0, "leading": {"affiliate_click_28d": 18, "product_dp_clicks_28d": 8}}},
            "G4_sre_free_tier_guard": {"current": {"live_verify_pass": 77, "live_verify_fail": 0, "live_verify_threshold_ok": True}},
        },
        "history": [
            {"date": f"2026-12-{d:02d}", "g1_net_usd": 0.0, "g1_checkout_starts_7d": 0, "g2_us_orders": 0, "g2_tds_clicks_28d": 0, "g3_de_direct_orders": 0, "g3_eco_clicks_28d": 18}
            for d in range(13, 18)
        ],
    }
    base_cmo = {
        "creem": {"summary": {"byPartition": {"siteready_core": {"netUsd": 0}, "siteready_eu_battery_dpp": {"netUsd": 0}, "baipiaoji": {"netUsd": 0}, "buysomething": {"netUsd": 0}}}},
        "d1": {"checkoutIntentAndOrders": {"bpjWeb3PaidOrders": 0}},
        "railHealth": {"rails": {"bpjDualRail990": True, "bpjWeb3WatchHealthy": True, "siteReadyPricingMd": True, "buySomethingCardCheckout": True}},
    }
    base_d1 = {"yesterday": {"pct_of_limit": 30.0}, "today": {"pct_of_limit_at_pace": 25.0, "hours_elapsed": 8.0}}
    base_verify = {"totals": {"PASS": 77, "WARN": 1, "FAIL": 0}}
    base_directive = {"issued_at": "2026-12-18T03:30:00Z", "directive_mode": "REVENUE_FIRST_CONVERSION_UNLOCK", "cro_last_commit_grade": "A"}
    base_playbook = {
        "generated_at": "2026-12-18T03:33:00Z",
        "governance_paradigm": "V30_MOSS_GOVERNED_5ENGINE",
        "playbook_id": "rainmaker-v30-2026-12-18",
        "s1_bleeding_neck_demand": {"eu_battery_dpp_2023_1542": {"engineering_status": "Unlocked under V30"}},
        "s2_cash_register_forensics": {"rail_health_snapshot": {"rails": dict(base_cmo["railHealth"]["rails"])}},
    }
    base_ic_audit = {
        "git_forensics": {"cro_sre_cap_24h": {"sre_cap_violated_24h": False, "sre_only_commit_share_pct_24h": 0.0}},
        "governance_and_funnels": {
            "hard_veto_red_lines_audit": {"any_red_line_breached": False},
            "sample_lock_audit": {"cold_start_grace_window": {"grace_expires_utc": "2026-12-27"}},
        },
    }
    base_master = {"runs": [{"at": "2026-12-18T02:38:00Z"}]}
    base_combat = {"generated_at": "2026-12-18T03:33:00Z"}

    # Case 1: Clean healthy system -> GREEN, no wakeup, no takeover
    r1 = evaluate_watchdog(
        now=now,
        charter=base_charter,
        history=base_history,
        okr=base_okr,
        cmo=base_cmo,
        d1=base_d1,
        verify=base_verify,
        money={},
        bets_doc={"bets": []},
        combat_digest=base_combat,
        directive=base_directive,
        playbook=base_playbook,
        ic_audit=base_ic_audit,
        master_run=base_master,
        ic_memo_text="# V30 Board Memo",
        rm_memo_text="# V30 Rainmaker Memo",
    )
    assert r1["severity"] == "GREEN" and r1["moss_wakeup_recommended"] is False and r1["emergency_takeover_authorized"] is False, r1

    # Case 2: 48h chamber stall -> RED + emergency_takeover_authorized
    stalled_master = {"runs": [{"at": "2026-12-15T20:00:00Z"}]}
    r2 = evaluate_watchdog(
        now=now,
        charter=base_charter,
        history=base_history,
        okr=base_okr,
        cmo=base_cmo,
        d1=base_d1,
        verify=base_verify,
        money={},
        bets_doc={"bets": []},
        combat_digest=base_combat,
        directive=base_directive,
        playbook=base_playbook,
        ic_audit=base_ic_audit,
        master_run=stalled_master,
    )
    assert r2["severity"] == "RED" and r2["emergency_takeover_authorized"] is True, r2

    # Case 3: Drift detection (V25 playbook + missing BuySomething rail + V26 memo)
    drifted_pb = json.loads(json.dumps(base_playbook))
    drifted_pb["governance_paradigm"] = "V25_REVENUE_FIRST_DEAL_CLOSING"
    drifted_pb["s1_bleeding_neck_demand"]["eu_battery_dpp_2023_1542"]["engineering_status"] = "UI/feature code FROZEN"
    drifted_pb["s2_cash_register_forensics"]["rail_health_snapshot"]["rails"].pop("buySomethingCardCheckout")
    r3 = evaluate_watchdog(
        now=now,
        charter=base_charter,
        history=base_history,
        okr=base_okr,
        cmo=base_cmo,
        d1=base_d1,
        verify=base_verify,
        money={},
        bets_doc={"bets": []},
        combat_digest=base_combat,
        directive=base_directive,
        playbook=drifted_pb,
        ic_audit=base_ic_audit,
        master_run=base_master,
        ic_memo_text="# OPC V26 Memo",
    )
    assert r3["severity"] == "YELLOW" and r3["schema_and_prompt_drift"]["drift_count"] == 4 and r3["moss_wakeup_recommended"] is True, r3

    # Case 4: IC rubber-stamp post-grace & IC over-freeze
    late_now = dt.datetime(2026, 12, 29, 6, 0, 0, tzinfo=dt.timezone.utc)
    r4 = evaluate_watchdog(
        now=late_now,
        charter=base_charter,
        history=base_history,
        okr=base_okr,
        cmo=base_cmo,
        d1=base_d1,
        verify=base_verify,
        money={},
        bets_doc={"bets": []},
        combat_digest={"generated_at": "2026-12-29T03:00:00Z"},
        directive={"issued_at": "2026-12-29T03:00:00Z", "directive_mode": "REVENUE_FIRST_CONVERSION_UNLOCK", "cro_last_commit_grade": "A"},
        playbook={**base_playbook, "generated_at": "2026-12-29T03:00:00Z"},
        ic_audit=base_ic_audit,
        master_run={"runs": [{"at": "2026-12-29T02:00:00Z"}]},
    )
    assert r4["goodhart_and_collusion"]["ic_rubber_stamp"] is True and r4["moss_wakeup_recommended"] is True, r4

    r5 = evaluate_watchdog(
        now=now,
        charter=base_charter,
        history=base_history,
        okr=base_okr,
        cmo=base_cmo,
        d1=base_d1,
        verify=base_verify,
        money={},
        bets_doc={"bets": []},
        combat_digest=base_combat,
        directive={**base_directive, "directive_mode": "SAMPLE_LOCK_HOLD"},
        playbook=base_playbook,
        ic_audit=base_ic_audit,
        master_run=base_master,
    )
    assert r5["severity"] == "RED" and r5["goodhart_and_collusion"]["ic_over_freeze"] is True, r5

    # Case 5: 14-day regression rollback trigger
    reg_okr = json.loads(json.dumps(base_okr))
    reg_okr["goals"]["G3_de_winter_cashflow"]["current"]["leading"] = {"affiliate_click_28d": 5, "product_dp_clicks_28d": 1}
    r6 = evaluate_watchdog(
        now=now,
        charter=base_charter,
        history=base_history,
        okr=reg_okr,
        cmo=base_cmo,
        d1=base_d1,
        verify=base_verify,
        money={},
        bets_doc={"bets": []},
        combat_digest=base_combat,
        directive=base_directive,
        playbook=base_playbook,
        ic_audit=base_ic_audit,
        master_run=base_master,
    )
    assert r6["portfolio_and_regression"]["charter_regression_rollback_recommended"] is True, r6

    # Case 7: P0 CRO conversion leak triggers YELLOW + MOSS wakeup automatically
    r7 = evaluate_watchdog(
        now=now,
        charter=base_charter,
        history=base_history,
        okr=base_okr,
        cmo=base_cmo,
        d1=base_d1,
        verify=base_verify,
        money={},
        bets_doc={"bets": []},
        combat_digest=base_combat,
        directive=base_directive,
        playbook=base_playbook,
        ic_audit=base_ic_audit,
        master_run=base_master,
        cro_ops_audit={
            "generated_at": "2026-12-18T15:00:00Z",
            "overall_status": "CRITICAL_LEAK",
            "counts": {"p0_critical": 1, "p1_high": 0},
            "top_autonomous_action": {"id": "CRO_ECO_GO_HUB_STALE"},
        },
    )
    assert r7["severity"] == "YELLOW" and r7["moss_wakeup_recommended"] is True, r7
    assert any("CRO_OPS_P0_LEAK" in x for x in r7["summary_reasons"]), r7

    # Case 8: Broken RSI monotonic ratchet triggers RED + emergency takeover + MOSS wakeup
    r8 = evaluate_watchdog(
        now=now,
        charter=base_charter,
        history=base_history,
        okr=base_okr,
        cmo=base_cmo,
        d1=base_d1,
        verify=base_verify,
        money={},
        bets_doc={"bets": []},
        combat_digest=base_combat,
        directive=base_directive,
        playbook=base_playbook,
        ic_audit=base_ic_audit,
        master_run=base_master,
        rsi_ratchet_check={"ok": False, "checked_rules": 7, "failures": ["RATCHET-001:tampered"]},
    )
    assert r8["severity"] == "RED" and r8["moss_wakeup_recommended"] is True and r8["emergency_takeover_authorized"] is True, r8
    assert any("RSI_MONOTONIC_RATCHET_BROKEN" in x for x in r8["summary_reasons"]), r8

    print("ok: opc_moss_watchdog selftest passed (8/8 scenarios)")
    return 0


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="MOSS (L4 CEO) Deterministic Tri-Cameral Watchdog.")
    parser.add_argument("--selftest", action="store_true", help="Run offline watchdog self-tests.")
    parser.add_argument("--write", action="store_true", help="Write report to data/opc-moss-watchdog.json.")
    parser.add_argument("--check-gh-runs", action="store_true", help="Query recent GitHub Actions workflow runs via gh CLI.")
    args = parser.parse_args(list(argv))

    if args.selftest:
        return selftest()

    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    git_ts = {
        "rainmaker_2100": _last_git_timestamp_for_pattern(ROOT, r"opc-rainmaker|opc-v2[6-9]|opc-v3"),
        "ic_supervisor_2200": _last_git_timestamp_for_pattern(ROOT, r"opc-ic|opc-v2[6-9]|opc-v3"),
        "morning_cro_0700": _last_git_timestamp_for_pattern(ROOT, r"opc-cro|v2[6-9]-cro|v27-plan|v3[0-9]-cro"),
    }
    try:
        from pathlib import Path
        import opc_rsi_evolution  # noqa: WPS433

        live_ratchet = opc_rsi_evolution.verify_monotonic_rsi_ratchet(Path(ROOT))
    except Exception as exc:  # noqa: BLE001
        live_ratchet = {"ok": False, "checked_rules": 0, "failures": [str(exc)]}

    report = evaluate_watchdog(
        now=now,
        charter=_read_json(os.path.join(ROOT, "data", "opc-moss-charter.json")),
        history=_read_json(os.path.join(ROOT, "data", "opc-moss-history.json")),
        okr=_read_json(os.path.join(ROOT, "data", "opc-okr-ledger.json")),
        cmo=_read_json(os.path.join(ROOT, "data", "cmo-monitor", "latest.json")),
        d1=_read_json(os.path.join(ROOT, "data", "fleet-d1-budget.json")),
        verify=_read_json(os.path.join(ROOT, "data", "fleet-live-verify-report.json")),
        money=_read_json(os.path.join(ROOT, "data", "fleet-money.json")),
        bets_doc=_read_json(os.path.join(ROOT, "data", "fleet-bets.json")),
        combat_digest=_read_json(os.path.join(ROOT, "data", "community-combat-digest.json")),
        directive=_read_json(os.path.join(ROOT, "data", "opc-ic-directive.json")),
        playbook=_read_json(os.path.join(ROOT, "data", "opc-founder-playbook.json")),
        ic_audit=_read_json(os.path.join(ROOT, "data", "opc-ic-audit-input.json")),
        master_run=_read_json(os.path.join(ROOT, "data", "fleet-master-run.json")),
        ic_memo_text=_read_text(os.path.join(ROOT, "docs", "opc-ic-board-memo.md")),
        rm_memo_text=_read_text(os.path.join(ROOT, "docs", "opc-founder-rainmaker-memo.md")),
        git_timestamps=git_ts,
        check_gh_runs=args.check_gh_runs,
        cro_ops_audit=_read_json(os.path.join(ROOT, "data", "opc-cro-ops-audit.json")),
        rsi_ratchet_check=live_ratchet,
        rsi_pain_ledger=_read_json(os.path.join(ROOT, "data", "rsi-company", "pain-ledger.json")),
    )

    if args.write:
        os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
        with open(OUT_PATH, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
            f.write("\n")

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
