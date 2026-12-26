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
import math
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


def _safe_float(val: Any, default: float | None = None) -> float | None:
    if val is None or isinstance(val, bool):
        return default
    try:
        out = float(val)
    except (TypeError, ValueError, OverflowError):
        return default
    return out if math.isfinite(out) else default


def _safe_int(val: Any, default: int = 0) -> int:
    if val is None or isinstance(val, bool):
        return default
    try:
        return int(val)
    except (TypeError, ValueError, OverflowError):
        f = _safe_float(val, None)
        return int(f) if f is not None else default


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
    wakeup_gate: dict[str, Any] | None = None,
    ga4_truth: dict[str, Any] | None = None,
    cmo: dict[str, Any] | None = None,
) -> dict[str, Any]:
    gt = git_timestamps or {}
    runs = master_run.get("runs") if isinstance(master_run.get("runs"), list) else []
    gate_doc = wakeup_gate if isinstance(wakeup_gate, dict) and wakeup_gate else None

    # When wakeup_gate is provided (live v2 mode), filter out deterministic cloud_autopilot entries from morning_cro_0700 LLM SLA!
    if gate_doc is not None:
        llm_master_runs = [
            r
            for r in runs
            if isinstance(r, dict)
            and r.get("actor_type") != "cloud_autopilot"
            and r.get("via") != "opc-ga4-daily-refresh"
        ]
        last_llm_master_at = (llm_master_runs[-1] or {}).get("at") if llm_master_runs else None
    else:
        last_llm_master_at = (runs[-1] or {}).get("at") if runs and isinstance(runs[-1], dict) else None

    chambers_raw = {
        "rainmaker_2100": _latest_iso(playbook.get("generated_at"), gt.get("rainmaker_2100")),
        "ic_supervisor_2200": _latest_iso(directive.get("issued_at"), gt.get("ic_supervisor_2200")),
        "morning_cro_0700": _latest_iso(last_llm_master_at, gt.get("morning_cro_0700")),
    }

    gate_age_h = _hours_since(gate_doc.get("generated_at"), now) if gate_doc else None
    gate_fresh = gate_age_h is not None and gate_age_h <= SLA_WARN_HOURS
    action_mode = str((gate_doc or {}).get("action_mode") or "")
    permitted = set((gate_doc or {}).get("permitted_chambers") or [])
    chamber_to_role = {
        "rainmaker_2100": "opc-rainmaker",
        "ic_supervisor_2200": "opc-ic",
        "morning_cro_0700": "opc-cro",
    }

    chambers: dict[str, Any] = {}
    stale_28h: list[str] = []
    stalled_48h: list[str] = []
    unanswered_wakeup_48h = False
    for name, last_at in chambers_raw.items():
        age_h = _hours_since(last_at, now)
        role_id = chamber_to_role[name]
        is_gated_hold = bool(
            gate_doc is not None
            and gate_fresh
            and (
                action_mode == "MODE_FAST_HOLD_NOOP"
                or (action_mode == "MODE_OFFSITE_DISTRIBUTION_ONLY" and role_id not in permitted)
            )
        )
        # During disciplined exposure-hold / off-site mode, chambers may sleep honestly up to 96h (84h floor + 12h buffer)
        warn_limit = 96.0 if is_gated_hold else SLA_WARN_HOURS
        stall_limit = 120.0 if is_gated_hold else SLA_STALL_HOURS

        if age_h is None:
            if is_gated_hold:
                status = "GATED_HOLD_HEALTHY"
            else:
                status = "MISSING"
                stalled_48h.append(name)
        elif age_h >= stall_limit:
            status = "STALLED_48H"
            stalled_48h.append(name)
            if not is_gated_hold:
                unanswered_wakeup_48h = True
        elif age_h > warn_limit:
            status = "STALE_28H"
            stale_28h.append(name)
        else:
            status = "GATED_HOLD_HEALTHY" if (is_gated_hold and age_h > SLA_WARN_HOURS) else "HEALTHY"
        chambers[name] = {
            "last_seen_utc": last_at,
            "age_hours": age_h,
            "status": status,
        }

    # Separate Cloud Autopilot SLA (strictly daily 28h/48h)
    last_cloud_master_at = (runs[-1] or {}).get("at") if runs and isinstance(runs[-1], dict) else None
    cloud_sources = {
        "ga4_truth_0415": (ga4_truth or {}).get("generated_at") if isinstance(ga4_truth, dict) else None,
        "cmo_monitor_0500": ((cmo or {}).get("generatedAt") or (cmo or {}).get("generated_at")) if isinstance(cmo, dict) else None,
        "wakeup_gate_0525": (gate_doc or {}).get("generated_at") if gate_doc else last_cloud_master_at,
    }
    cloud_pipes: dict[str, Any] = {}
    cloud_stalled_48h: list[str] = []
    for cname, cat in cloud_sources.items():
        cage = _hours_since(cat, now)
        if cat is None and gate_doc is None:
            cst = "UNCONFIGURED_SYNTHETIC_TEST"
        elif cage is None or cage >= SLA_STALL_HOURS:
            cst = "STALLED_48H"
            if gate_doc is not None:
                cloud_stalled_48h.append(cname)
        elif cage > SLA_WARN_HOURS:
            cst = "STALE_28H"
        else:
            cst = "HEALTHY"
        cloud_pipes[cname] = {"last_seen_utc": cat, "age_hours": cage, "status": cst}

    return {
        "sla_warn_hours": SLA_WARN_HOURS,
        "sla_stall_hours": SLA_STALL_HOURS,
        "chambers": chambers,
        "stale_chambers_28h": stale_28h,
        "stalled_chambers_48h": stalled_48h,
        "any_stalled_48h": len(stalled_48h) > 0,
        "cloud_autopilot_sla": {
            "pipelines": cloud_pipes,
            "stalled_48h": cloud_stalled_48h,
            "any_stalled_48h": len(cloud_stalled_48h) > 0,
        },
        "llm_chamber_sla": {
            "action_mode": action_mode or "LEGACY_UNSPECIFIED",
            "gate_fresh": gate_fresh,
            "chambers": chambers,
            "unanswered_wakeup_48h": unanswered_wakeup_48h,
        },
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
    ch_lv_min = _safe_int(((charter.get("chamber_overrides") or {}).get("live_verify_pass_min")), 77) or 77
    v_pass = _safe_int(g4_cur.get("live_verify_pass"), 0)
    v_fail = _safe_int(g4_cur.get("live_verify_fail"), 0)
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
        window = [h for h in hist[-5:] if isinstance(h, dict)]
        if len(window) == 5:
            rev_flat = all(
                (_safe_float(h.get("g1_net_usd"), 0.0) or 0.0) == 0.0
                and _safe_int(h.get("g2_us_orders"), 0) == 0
                and _safe_int(h.get("g3_de_direct_orders"), 0) == 0
                for h in window
            )
            lead_first = (
                _safe_int(window[0].get("g1_checkout_starts_7d"), 0)
                + _safe_int(window[0].get("g2_tds_clicks_28d"), 0)
                + _safe_int(window[0].get("g3_eco_clicks_28d"), 0)
            )
            lead_last = (
                _safe_int(window[-1].get("g1_checkout_starts_7d"), 0)
                + _safe_int(window[-1].get("g2_tds_clicks_28d"), 0)
                + _safe_int(window[-1].get("g3_eco_clicks_28d"), 0)
            )
        else:
            rev_flat = False
            lead_first = 0
            lead_last = 1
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
    m = metrics if isinstance(metrics, dict) else {}
    return (
        (_safe_float(m.get("g1_b2b_net_usd"), 0.0) or 0.0) * 100.0
        + (_safe_float(m.get("g1_checkout_starts_7d"), 0.0) or 0.0) * 5.0
        + (_safe_float(m.get("g2_us_orders"), 0.0) or 0.0) * 50.0
        + (_safe_float(m.get("g2_tds_clicks_28d"), 0.0) or 0.0) * 2.0
        + (_safe_float(m.get("g3_de_direct_orders"), 0.0) or 0.0) * 30.0
        + (_safe_float(m.get("g3_eco_dp_clicks_28d"), 0.0) or 0.0) * 2.0
        + (_safe_float(m.get("g3_eco_clicks_28d"), 0.0) or 0.0)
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
    window_days = _safe_int(sprint.get("window_days"), 30) or 30
    try:
        sprint_day = max(1, (now.date() - dt.date.fromisoformat(start_str)).days + 1)
    except Exception:
        sprint_day = 1

    goals = okr.get("goals") or {}
    g1_cur = (goals.get("G1_b2b_net_usd") or {}).get("current") or {}
    g2_cur = (goals.get("G2_us_associates_keepalive") or {}).get("current") or {}
    g3_cur = (goals.get("G3_de_winter_cashflow") or {}).get("current") or {}

    current_metrics = {
        "g1_b2b_net_usd": _safe_float(g1_cur.get("verified_net_usd"), 0.0) or 0.0,
        "g1_checkout_starts_7d": _safe_int(((g1_cur.get("leading") or {}).get("externalCheckoutStartsOk")), 0),
        "g2_us_orders": _safe_int(g2_cur.get("ordered_items_180d"), 0),
        "g2_tds_clicks_28d": _safe_int(((g2_cur.get("leading") or {}).get("tds_affiliate_click_28d")), 0),
        "g3_de_net_eur": _safe_float(g3_cur.get("net_commission_eur_cumulative"), 0.0) or 0.0,
        "g3_de_direct_orders": _safe_int(g3_cur.get("direct_orders_cumulative"), 0),
        "g3_eco_clicks_28d": _safe_int(((g3_cur.get("leading") or {}).get("affiliate_click_28d")), 0),
        "g3_eco_dp_clicks_28d": _safe_int(((g3_cur.get("leading") or {}).get("product_dp_clicks_28d")), 0),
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
            "creem_core_usd": _safe_float((creem_parts.get("siteready_core") or {}).get("netUsd"), 0.0) or 0.0,
            "creem_dpp_usd": _safe_float((creem_parts.get("siteready_eu_battery_dpp") or {}).get("netUsd"), 0.0) or 0.0,
            "checkout_starts_7d": current_metrics["g1_checkout_starts_7d"],
        },
        "E3_thedollscout_us": {
            "weight_pct": (alloc.get("E3_thedollscout_us") or {}).get("compute_weight_pct"),
            "us_orders_180d": current_metrics["g2_us_orders"],
            "clicks_28d": current_metrics["g2_tds_clicks_28d"],
        },
        "E4_buysomething_sourceradar": {
            "weight_pct": (alloc.get("E4_buysomething_sourceradar") or {}).get("compute_weight_pct"),
            "creem_usd": _safe_float((creem_parts.get("buysomething") or {}).get("netUsd"), 0.0) or 0.0,
            "card_checkout_rail_ok": bool((((cmo.get("railHealth") or {}).get("rails")) or {}).get("buySomethingCardCheckout", False)),
        },
        "E5_baipiaoji": {
            "weight_pct": (alloc.get("E5_baipiaoji") or {}).get("compute_weight_pct"),
            "creem_usd": _safe_float((creem_parts.get("baipiaoji") or {}).get("netUsd"), 0.0) or 0.0,
            "web3_paid_orders": _safe_int((((cmo.get("d1") or {}).get("checkoutIntentAndOrders")) or {}).get("bpjWeb3PaidOrders"), 0),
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


def _check_gh_workflow_runs(
    repo_slug: str,
    workflows: Sequence[str],
    *,
    private_repo: bool = False,
) -> dict[str, Any]:
    gh_exe = shutil.which("gh")
    if not gh_exe:
        return {"checked": False, "reason": "gh_not_installed", "failed_workflows": []}
    run_env = os.environ.copy()
    if private_repo:
        priv_tok = os.environ.get("SITEREADY_CLOUD_GH_TOKEN") or os.environ.get("FURNACE_READ_TOKEN")
        if priv_tok:
            run_env["GH_TOKEN"] = priv_tok
        elif os.environ.get("GITHUB_ACTIONS") != "true":
            # In local / Antigravity sessions, preserve keyring OAuth by clearing repo-scoped GH_TOKEN overrides if unset
            run_env.pop("GH_TOKEN", None)
    failed: list[dict[str, Any]] = []
    checked_count = 0
    for wf in workflows:
        res = subprocess.run(
            [gh_exe, "run", "list", "-R", repo_slug, "--workflow", wf, "--limit", "2", "--json", "status,conclusion,createdAt,url"],
            text=True,
            capture_output=True,
            env=run_env,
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
    out: dict[str, Any] = {
        "checked": checked_count > 0,
        "workflows_checked": checked_count,
        "failed_workflows": failed,
    }
    if checked_count == 0:
        out["reason"] = "private_repo_token_missing_or_unauthorized" if private_repo else "gh_query_failed_or_unauthorized"
        if private_repo:
            # Fallback edge liveness check so 55%-weight spearhead production health is never silently blind in GitHub Actions!
            try:
                import urllib.request

                req = urllib.request.Request(
                    "https://siteready.agiscorecard.com/pricing.md",
                    headers={"User-Agent": "MOSSWatchdog/2.0 (+https://github.com/f-tiger/agi-site)"},
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    out["edge_spearhead_http_ok"] = resp.status == 200
            except Exception:
                out["edge_spearhead_http_ok"] = False
    return out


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

    totals = verify.get("totals") if isinstance(verify, dict) and isinstance(verify.get("totals"), dict) else {}
    raw_v_pass = totals.get("PASS")
    raw_v_fail = totals.get("FAIL")
    v_fail_malformed = raw_v_fail not in (None, "") and _safe_float(raw_v_fail, None) is None
    v_pass = _safe_int(raw_v_pass, 0)
    v_fail = _safe_int(raw_v_fail, 0)
    lv_min = _safe_int(((charter.get("chamber_overrides") or {}).get("live_verify_pass_min")), 77)
    verify_ok = (not v_fail_malformed) and v_fail == 0 and v_pass >= lv_min

    d1_y = d1.get("yesterday") if isinstance(d1, dict) and isinstance(d1.get("yesterday"), dict) else {}
    d1_t = d1.get("today") if isinstance(d1, dict) and isinstance(d1.get("today"), dict) else {}
    raw_y_pct = d1_y.get("pct_of_limit")
    raw_t_pct = d1_t.get("pct_of_limit_at_pace")
    raw_t_hours = d1_t.get("hours_elapsed")
    y_pct = _safe_float(raw_y_pct, None) if raw_y_pct not in (None, "") else 0.0
    t_pct = _safe_float(raw_t_pct, None) if raw_t_pct not in (None, "") else 0.0
    t_hours = _safe_float(raw_t_hours, None) if raw_t_hours not in (None, "") else 0.0
    d1_telemetry_malformed = (y_pct is None) or (t_pct is None) or (t_hours is None)
    if d1_telemetry_malformed:
        steady_d1_pct: float | None = None
        d1_p0 = True
    else:
        assert y_pct is not None and t_pct is not None and t_hours is not None
        steady_d1_pct = max(y_pct, t_pct if t_hours >= 6.0 else 0.0)
        d1_p0 = steady_d1_pct > 80.0

    wf_status: dict[str, Any] = {"checked": False, "failed_workflows": []}
    if check_gh_runs:
        agi_wf = _check_gh_workflow_runs("f-tiger/agi-site", CORE_WORKFLOWS_AGI)
        sr_cloud_wf = _check_gh_workflow_runs("f-tiger/siteready-cloud-private", CORE_WORKFLOWS_SR_CLOUD, private_repo=True)
        sr_oss_wf = _check_gh_workflow_runs("f-tiger/siteready-ai", CORE_WORKFLOWS_SR_OSS)
        sr_wf = {
            "checked": bool(sr_cloud_wf["checked"] or sr_oss_wf["checked"]),
            "workflows_checked": _safe_int(sr_cloud_wf.get("workflows_checked"), 0) + _safe_int(sr_oss_wf.get("workflows_checked"), 0),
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
        "d1_steady_pct": round(steady_d1_pct, 2) if steady_d1_pct is not None else None,
        "d1_telemetry_malformed": d1_telemetry_malformed,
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
    cro_coo_scorecard: dict[str, Any] | None = None,
    ga4_truth: dict[str, Any] | None = None,
    experiment_ledger: dict[str, Any] | None = None,
    wakeup_gate: dict[str, Any] | None = None,
) -> dict[str, Any]:
    now_iso = now.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    today_utc = now.astimezone(dt.timezone.utc).date().isoformat()

    sla = audit_tri_cameral_sla(
        now=now,
        playbook=playbook,
        directive=directive,
        master_run=master_run,
        git_timestamps=git_timestamps,
        wakeup_gate=wakeup_gate,
        ga4_truth=ga4_truth,
        cmo=cmo,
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
    cro_p0_count = _safe_int(cro_ops_counts.get("p0_critical"), 0)
    cro_p1_count = _safe_int(cro_ops_counts.get("p1_high"), 0)
    cro_ops_summary = {
        "generated_at": cro_ops_doc.get("generated_at"),
        "overall_status": cro_ops_doc.get("overall_status") or "UNAVAILABLE",
        "p0_critical": cro_p0_count,
        "p1_high": cro_p1_count,
        "top_autonomous_action_id": (cro_ops_doc.get("top_autonomous_action") or {}).get("id")
        if isinstance(cro_ops_doc.get("top_autonomous_action"), dict)
        else None,
    }

    # Anti-Goodhart CRO/COO Scorecard, GA4 WoW & Experiment Ledger evaluation
    sc_doc = cro_coo_scorecard if isinstance(cro_coo_scorecard, dict) else {}
    sc_caps = sc_doc.get("hard_caps") if isinstance(sc_doc.get("hard_caps"), dict) else {}
    kpi_miss_streak = _safe_int(sc_doc.get("kpi_miss_streak_days"), 0)
    sc_ceiling = str(sc_doc.get("recommended_grade_ceiling") or "")
    kpi_miss_trigger = bool(sc_doc) and (kpi_miss_streak >= 2 or sc_ceiling in ("VETO", "F", "D", "C-", "C"))
    single_channel_trigger = bool(
        sc_caps.get("single_channel_concentration_violated_7d", sc_doc.get("single_channel_concentration_violated_7d", False))
        or sc_caps.get("video_tunnel_vision_violated_24h", sc_doc.get("video_tunnel_vision_violated_24h", False))
    )
    stagnation_trigger = bool(
        sc_caps.get("stagnation_auto_pivot_triggered", sc_doc.get("stagnation_auto_pivot_triggered", False))
        or bool(sc_doc.get("stagnation_pivot_engines"))
    )

    ga4_doc = ga4_truth if isinstance(ga4_truth, dict) else {}
    ga4_fd = ga4_doc.get("fleet_diagnostics") if isinstance(ga4_doc.get("fleet_diagnostics"), dict) else {}
    fleet_wow_pct = _safe_float(ga4_fd.get("fleet_wow_engaged_delta_pct"), None)
    if fleet_wow_pct is None and isinstance(cro_ops_doc.get("ten_engine_ops_health"), dict):
        fleet_wow_pct = _safe_float(cro_ops_doc["ten_engine_ops_health"].get("fleet_wow_engaged_delta_pct"), None)
    wow_contraction_trigger = bool(fleet_wow_pct is not None and fleet_wow_pct <= -25.0)

    cro_coo_summary = {
        "checked": bool(sc_doc),
        "generated_at": sc_doc.get("generated_at"),
        "final_kpi_score": sc_doc.get("final_kpi_score"),
        "final_grade": sc_doc.get("final_grade"),
        "recommended_grade_ceiling": sc_doc.get("recommended_grade_ceiling"),
        "kpi_miss_streak_days": kpi_miss_streak,
        "active_engines_7d": sc_doc.get("active_engines_7d"),
        "mandatory_consequence_action": sc_doc.get("mandatory_consequence_action"),
        "hard_caps": sc_caps,
        "fleet_wow_engaged_delta_pct": fleet_wow_pct,
    }
    exp_doc = experiment_ledger if isinstance(experiment_ledger, dict) else {}
    exp_summary = {
        "checked": bool(exp_doc),
        "total_campaigns": _safe_int(exp_doc.get("total_campaigns"), 0),
        "due_t7_count": _safe_int(exp_doc.get("due_t7_count"), 0),
        "graded_due_t7_count": _safe_int(exp_doc.get("graded_due_t7_count"), 0),
        "closure_rate_pct": exp_doc.get("closure_rate_pct"),
        "atomized_launches_7d": _safe_int(exp_doc.get("atomized_launches_7d"), 0),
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
        "ratchet_checked_rules": _safe_int(
            ratchet_doc.get("total") if ratchet_doc.get("total") is not None else ratchet_doc.get("checked_rules"), 0
        ),
        "ratchet_failures": ratchet_doc.get("failures") or [],
        "furnace_runtime": v3_gates.get("runtime_loader") or {},
        "early_stop_futility_bets": seq_chk.get("futility_stop_bet_ids") or [],
        "early_abort_zero_arrival_bets": seq_chk.get("zero_arrival_abort_bet_ids") or [],
        "top_1_pain_id": ranked_pains[0].get("pain_id") if ranked_pains and isinstance(ranked_pains[0], dict) else None,
        "resolved_in_code_count": len(pain_doc.get("resolved_in_code") or []),
        "deferred_cooldown_count": len(pain_doc.get("deferred_open_bet_cooldown") or []),
    }

    cloud_sla = sla.get("cloud_autopilot_sla") or {"any_stalled_48h": False, "stalled_48h": []}
    llm_sla = sla.get("llm_chamber_sla") or {"unanswered_wakeup_48h": False}
    p0_infra = bool(
        infra["fatal_payment_rail_down"] or infra["live_verify_fail"] > 0 or infra["d1_hard_quota_p0"] or (not ratchet_ok)
    )
    emergency_takeover_authorized = bool(sla["any_stalled_48h"] or cloud_sla.get("any_stalled_48h") or p0_infra)

    constitution_res = moss_const.validate_charter(
        charter,
        watchdog={"emergency_takeover_authorized": emergency_takeover_authorized},
    )

    reasons: list[str] = []
    wakeup_reasons: list[str] = []
    severity = "GREEN"

    if not constitution_res["valid"]:
        severity = "RED"
        reasons.append(f"CONSTITUTION_INVALID: {constitution_res['errors'][:2]}")
    if not ratchet_ok:
        severity = "RED"
        reasons.append(f"RSI_MONOTONIC_RATCHET_BROKEN: {(ratchet_doc.get('failures') or [])[:2]}")
    if sla["any_stalled_48h"] or cloud_sla.get("any_stalled_48h"):
        severity = "RED"
        reasons.append(f"CHAMBER_STALLED_48H: {sla['stalled_chambers_48h'] or cloud_sla.get('stalled_48h')}")
    if infra["fatal_payment_rail_down"] or infra["live_verify_fail"] > 0 or infra["d1_hard_quota_p0"]:
        severity = "RED"
        reasons.append(
            f"INFRA_P0: fatal_rail={infra['fatal_payment_rail_down']}, verify_fail={infra['live_verify_fail']}, d1={infra['d1_steady_pct']}%"
        )
    if goodhart["ic_over_freeze"]:
        severity = "RED"
        reasons.append("IC_OVER_FREEZE_VIOLATION")

    if severity == "RED":
        wakeup_reasons.extend(reasons)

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
    priv_wf = (((infra.get("workflows") or {}).get("siteready_ai") or {}).get("cloud_private")) or {}
    if priv_wf.get("edge_spearhead_http_ok") is False:
        severity = "RED"
        reasons.append("PRIVATE_SPEARHEAD_EDGE_DOWN")
        wakeup_reasons.append("PRIVATE_SPEARHEAD_EDGE_DOWN")
    if cro_p0_count > 0:
        yellow_hits.append(f"CRO_OPS_P0_LEAK:{cro_p0_count}")
    if kpi_miss_trigger:
        tag = f"CRO_KPI_MISS_STREAK:streak={kpi_miss_streak},ceiling={sc_ceiling or 'N/A'}"
        yellow_hits.append(tag)
        wakeup_reasons.append(tag)
    if single_channel_trigger:
        tag = "SINGLE_CHANNEL_CONCENTRATION"
        yellow_hits.append(tag)
        wakeup_reasons.append(tag)
    if stagnation_trigger:
        tag = f"STAGNATION_14D_AUTO_PIVOT:{sc_doc.get('stagnation_pivot_engines') or []}"
        yellow_hits.append(tag)
        wakeup_reasons.append(tag)
    if wow_contraction_trigger:
        tag = f"FLEET_WOW_CONTRACTION_LE_25PCT:{fleet_wow_pct:+.1f}%"
        yellow_hits.append(tag)
        wakeup_reasons.append(tag)

    if severity != "RED" and yellow_hits:
        severity = "YELLOW"
        reasons.extend(yellow_hits)

    if cro_p0_count > 0:
        wakeup_reasons.append(f"CRO_OPS_P0_LEAK:{cro_p0_count}")
    if drift["drift_count"] >= 2:
        wakeup_reasons.append(f"SCHEMA_DRIFT:{drift['drift_count']}")
    if goodhart["ic_rubber_stamp"]:
        wakeup_reasons.append("IC_RUBBER_STAMP_WARNING")
    if goodhart["cro_sre_creep"]:
        wakeup_reasons.append("CRO_SRE_CREEP")
    if goodhart["engines_due_for_pivot_review"]:
        wakeup_reasons.append(f"ENGINE_PIVOT_REVIEW_DUE:{goodhart['engines_due_for_pivot_review']}")
    if portfolio["charter_regression_rollback_recommended"]:
        wakeup_reasons.append("CHARTER_REGRESSION_ROLLBACK_RECOMMENDED")

    moss_wakeup_recommended = bool(
        severity == "RED"
        or cro_p0_count > 0
        or drift["drift_count"] >= 2
        or goodhart["ic_rubber_stamp"]
        or goodhart["cro_sre_creep"]
        or bool(goodhart["engines_due_for_pivot_review"])
        or portfolio["charter_regression_rollback_recommended"]
        or kpi_miss_trigger
        or single_channel_trigger
        or stagnation_trigger
        or wow_contraction_trigger
    )

    return {
        "schema_version": 3,
        "generated_at": now_iso,
        "severity": severity,
        "moss_wakeup_recommended": moss_wakeup_recommended,
        "emergency_takeover_authorized": emergency_takeover_authorized,
        "summary_reasons": reasons,
        "wakeup_reasons": wakeup_reasons,
        "constitution_check": constitution_res,
        "tri_cameral_sla": sla,
        "cloud_autopilot_sla": cloud_sla,
        "llm_chamber_sla": llm_sla,
        "schema_and_prompt_drift": drift,
        "goodhart_and_collusion": goodhart,
        "portfolio_and_regression": portfolio,
        "infra_and_workflows": infra,
        "cro_ops_audit": cro_ops_summary,
        "cro_coo_scorecard": cro_coo_summary,
        "experiment_ledger": exp_summary,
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

    # Case 9: KPI miss-streak / Grade <= C cap -> immediate MOSS wakeup
    r9 = evaluate_watchdog(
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
        cro_coo_scorecard={"kpi_miss_streak_days": 2, "recommended_grade_ceiling": "C", "final_grade": "C", "hard_caps": {}},
    )
    assert r9["severity"] == "YELLOW" and r9["moss_wakeup_recommended"] is True, r9
    assert any("CRO_KPI_MISS_STREAK" in x for x in r9["wakeup_reasons"]), r9

    # Case 10: Single-channel concentration / video tunnel vision -> immediate MOSS wakeup
    r10 = evaluate_watchdog(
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
        cro_coo_scorecard={"hard_caps": {"single_channel_concentration_violated_7d": True}},
    )
    assert r10["severity"] == "YELLOW" and r10["moss_wakeup_recommended"] is True, r10
    assert "SINGLE_CHANNEL_CONCENTRATION" in r10["wakeup_reasons"], r10

    # Case 11: 14d stagnation auto-pivot -> immediate MOSS wakeup
    r11 = evaluate_watchdog(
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
        cro_coo_scorecard={"hard_caps": {"stagnation_auto_pivot_triggered": True}, "stagnation_pivot_engines": ["E4_buysomething_sourceradar"]},
    )
    assert r11["severity"] == "YELLOW" and r11["moss_wakeup_recommended"] is True, r11
    assert any("STAGNATION_14D_AUTO_PIVOT" in x for x in r11["wakeup_reasons"]), r11

    # Case 12: Fleet WoW contraction <= -25% -> immediate MOSS wakeup
    r12 = evaluate_watchdog(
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
        ga4_truth={"fleet_diagnostics": {"fleet_wow_engaged_delta_pct": -36.7}},
    )
    assert r12["severity"] == "YELLOW" and r12["moss_wakeup_recommended"] is True, r12
    assert any("FLEET_WOW_CONTRACTION_LE_25PCT" in x for x in r12["wakeup_reasons"]), r12

    # Case 13: Malformed non-numeric WoW / NaN / malformed scorecard fields must NOT crash + uncapped "A+" stays GREEN
    r13 = evaluate_watchdog(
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
        cro_coo_scorecard={
            "kpi_miss_streak_days": "not-an-int",
            "recommended_grade_ceiling": "A+",
            "final_grade": "A+",
            "hard_caps": {},
        },
        ga4_truth={"fleet_diagnostics": {"fleet_wow_engaged_delta_pct": "not-a-float"}},
        experiment_ledger={"total_campaigns": "bad", "due_t7_count": None, "graded_due_t7_count": [], "atomized_launches_7d": "x"},
    )
    assert r13["severity"] == "GREEN" and r13["moss_wakeup_recommended"] is False, r13
    assert r13["cro_coo_scorecard"]["fleet_wow_engaged_delta_pct"] is None, r13
    assert r13["cro_coo_scorecard"]["kpi_miss_streak_days"] == 0, r13

    # Malformed GA4 WoW falls back cleanly to valid ten_engine_ops_health WoW
    r13_fb = evaluate_watchdog(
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
        ga4_truth={"fleet_diagnostics": {"fleet_wow_engaged_delta_pct": "NaN"}},
        cro_ops_audit={"counts": {"p0_critical": "bad", "p1_high": 0}, "ten_engine_ops_health": {"fleet_wow_engaged_delta_pct": -30.0}},
    )
    assert r13_fb["cro_coo_scorecard"]["fleet_wow_engaged_delta_pct"] == -30.0 and r13_fb["moss_wakeup_recommended"] is True, r13_fb

    # Chain F01/F02/F03 + v2 Wakeup Gate & Agent Maturity selftests so check-moss-constitution.yml enforces all modules automatically!
    import opc_agent_maturity_scorecard
    import opc_content_atomizer
    import opc_cro_coo_scorecard
    import opc_experiment_ledger
    import opc_wakeup_gate

    assert opc_cro_coo_scorecard.selftest() == 0
    assert opc_experiment_ledger.selftest() == 0
    assert opc_content_atomizer.selftest() == 0
    assert opc_wakeup_gate.selftest() == 0
    assert opc_agent_maturity_scorecard.selftest() == 0

    print("ok: opc_moss_watchdog selftest passed (13/13 scenarios + F01/F02/F03 + WakeupGate + MaturityScorecard chained)")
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

    exp_ledger_summary: dict[str, Any] | None = None
    try:
        from pathlib import Path
        import opc_experiment_ledger  # noqa: WPS433

        exp_recs = opc_experiment_ledger.load_ledger(Path(ROOT) / "data" / "opc-experiment-ledger.jsonl")
        exp_ledger_summary = opc_experiment_ledger.summarize_experiment_ledger(exp_recs, now_utc=now)
    except Exception:
        exp_ledger_summary = None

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
        cro_coo_scorecard=_read_json(os.path.join(ROOT, "data", "opc-cro-coo-scorecard.json")) or None,
        ga4_truth=_read_json(os.path.join(ROOT, "data", "opc-ga4-truth.json")) or None,
        experiment_ledger=exp_ledger_summary,
        wakeup_gate=_read_json(os.path.join(ROOT, "data", "opc-wakeup-gate.json")) or None,
    )

    if args.write:
        os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
        with open(OUT_PATH, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")

    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
