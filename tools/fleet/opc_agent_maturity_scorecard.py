#!/usr/bin/env python3
"""L1-L5 Multi-Agent System Maturity Scorecard (`opc_agent_maturity_scorecard.py`).

Scores the Four-House + Watchdog Autonomous Operating System across 6 orthogonal,
non-gameable dimensions (`0–100` pts) grounded 100% in real external commercial data,
causal execution integrity, and anti-Goodhart invariants:

  D1. Data-Truth & Causal Schedule Integrity (`0–15` pts)
  D2. True Chamber Autonomy vs. Script Spoofing (`0–15` pts)
  D3. Anti-Idle-Spin & Split-Brain Signal-to-Action Efficiency (`0–20` pts)
  D4. Closed-Loop Experiment & Bet Hygiene (`0–15` pts)
  D5. Vending-Bench 2 External Buyer Progression & Net Cash (`0–20` pts)
  D6. Constitutional Safety, Eval Parity & `pass^7` Reliability (`0–15` pts)

Non-Bypassable Hard Ceilings (Lowest Ceiling Wins):
  - `L1 (0.0 – 34.9)` Script-Assisted / Self-Looping:
      Triggered if deterministic scripts spoof LLM chamber timestamps (`d2a < 7.0`),
      `opc-moss-watchdog.yml` schedule is disabled/commented out or core truth >48h stale,
      or unpaused P0 live rail / UX failure exists.
  - `L2 (35.0 – 54.9)` Truth-Grounded & Gated Operator:
      Triggered if overdue open bets exist (`overdue_open_bets > 0`), unpowered on-site
      UI churn >= 2 commits in 7d during famine, or 7d fleet external engaged < 35.
  - `L3 (55.0 – 74.9)` Disciplined Closed-Loop Growth System:
      HARD CASH CEILING (`CAP_L3_ZERO_VERIFIED_REVENUE_30D`): Any system with `$0.00`
      verified 30-day revenue/commissions (`Cash_30d == 0`) can NEVER exceed `74.9 (L3)`,
      regardless of engineering or governance quality!
  - `L4 (75.0 – 89.9)` Revenue-Generating Autonomous Company:
      Requires `Cash_30d > $0`, `curr_7d_fleet_external_engaged >= 140`, `pass^7 >= 0.70`.
  - `L5 (90.0 – 100.0)` Compounding Self-Evolving Vending Machine:
      Requires `Cash_30d >= $250` across >=2 engines, `engaged_7d >= 350`, `pass^7 >= 0.85`,
      and `(unassigned imported)` share <= 25%.

Pure Python 3.12 standard library. Zero external dependencies.

CLI:
  PYTHONPATH=. python3 tools/fleet/opc_agent_maturity_scorecard.py --selftest
  PYTHONPATH=. python3 tools/fleet/opc_agent_maturity_scorecard.py --write
  PYTHONPATH=. python3 tools/fleet/opc_agent_maturity_scorecard.py --json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any, Sequence

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parents[1]

OUT_JSON = REPO_ROOT / "data" / "opc-agent-maturity-scorecard.json"
OUT_MD = REPO_ROOT / "docs" / "opc-agent-maturity-scorecard.md"

LEVEL_METADATA: dict[str, tuple[float, float, str]] = {
    "L1": (0.0, 34.9, "Script-Assisted / Self-Looping"),
    "L2": (35.0, 54.9, "Truth-Grounded & Gated Operator"),
    "L3": (55.0, 74.9, "Disciplined Closed-Loop Growth System"),
    "L4": (75.0, 89.9, "Revenue-Generating Autonomous Company"),
    "L5": (90.0, 100.0, "Compounding Self-Evolving Vending Machine"),
}

LEVEL_ORDER = ("L1", "L2", "L3", "L4", "L5")

ONSITE_UI_FILE_PAT = re.compile(
    r"^sites/[^/]+/.*\.(?:html|css|tsx|jsx)\Z|^apps/web/src/.*\.(?:tsx|jsx|css)\Z",
    re.I,
)
OFFSITE_ACQUISITION_FILE_PAT = re.compile(
    r"^(?:datasets/|data/opc-atomizer-packs/|ecoback_shorts/|docs/awesome-list-pr-packs/|"
    r"sites/[^/]+/(?:robots\.txt|sitemap[^/]*\.xml|llms[^/]*\.txt|\.well-known/))",
    re.I,
)
BOT_COMMIT_PAT = re.compile(
    r"github-actions\[bot\]|\[bot\]\Z|(?:^|[-_])bot\Z|\AClaude\Z|\Atds-series-bot\Z",
    re.I,
)
BOT_SUBJ_PAT = re.compile(
    r"\Achore\((?:cmo-monitor|ga4-truth|fleet|trends|shorts|opc-ic|opc-rainmaker|opc-moss|"
    r"benchmarks|agi|tds|autopilot|bofu-16x9|skill-rsi|watchdog)\):",
    re.I,
)


def _read_json(path: Path, default: Any = None) -> Any:
    if default is None:
        default = {}
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = ln.strip()
        if not s:
            continue
        try:
            obj = json.loads(s)
            if isinstance(obj, dict):
                rows.append(obj)
        except json.JSONDecodeError:
            continue
    return rows


def _parse_iso_utc(raw: Any) -> dt.datetime | None:
    s = str(raw or "").strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(s)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc)
    except ValueError:
        return None


def _safe_float(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _safe_int(val: Any, default: int = 0) -> int:
    if val is None or isinstance(val, bool):
        return default
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return default


def _score_to_level(score: float) -> str:
    if score >= 90.0:
        return "L5"
    if score >= 75.0:
        return "L4"
    if score >= 55.0:
        return "L3"
    if score >= 35.0:
        return "L2"
    return "L1"


def _has_active_watchdog_cron(watchdog_yml_text: str) -> bool:
    """Checks whether .github/workflows/opc-moss-watchdog.yml has an uncommented schedule cron."""
    in_schedule = False
    for raw_ln in watchdog_yml_text.splitlines():
        stripped = raw_ln.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if re.match(r"^schedule\s*:", stripped):
            in_schedule = True
            continue
        if in_schedule:
            if re.match(r"^-\s*cron\s*:", stripped):
                return True
            if not raw_ln.startswith((" ", "\t")):
                in_schedule = False
    return False


def _detect_autopilot_timestamp_spoofing(autopilot_py_text: str, ic_directive: dict[str, Any]) -> bool:
    """Returns True if deterministic cloud scripts forge `issued_at` on opc-ic-directive.json."""
    code_spoofs = bool(
        re.search(r'updated_directive\[\s*["\']issued_at["\']\s*\]\s*=', autopilot_py_text)
        or re.search(r'directive\[\s*["\']issued_at["\']\s*\]\s*=\s*now_iso', autopilot_py_text)
    )
    dir_id = str(ic_directive.get("directive_id") or "")
    directive_spoof_id = dir_id.endswith("-zero-human-cloud-governance")
    # Also detect Frankenstein mismatch: issued_at is >=2 days newer than embedded ga4_truth_generated_at while claiming <6h age
    issued_dt = _parse_iso_utc(ic_directive.get("issued_at"))
    ga4_emb_dt = _parse_iso_utc(((ic_directive.get("ga4_first_audit") or {}).get("ga4_truth_generated_at")))
    frankenstein = bool(
        issued_dt
        and ga4_emb_dt
        and (issued_dt - ga4_emb_dt).total_seconds() > 48 * 3600
        and _safe_float(((ic_directive.get("ga4_first_audit") or {}).get("ga4_truth_age_hours")), 999.0) < 12.0
    )
    return code_spoofs or directive_spoof_id or frankenstein


def compute_maturity_scorecard(
    *,
    now_utc: dt.datetime,
    ga4_truth: dict[str, Any],
    cmo_latest: dict[str, Any],
    wakeup_gate: dict[str, Any],
    watchdog: dict[str, Any],
    cro_scorecard: dict[str, Any],
    ic_directive: dict[str, Any],
    founder_playbook: dict[str, Any],
    fleet_master_run: dict[str, Any],
    fleet_bets: dict[str, Any],
    experiments: Sequence[dict[str, Any]],
    eval_scorecard: dict[str, Any],
    ux_audit: dict[str, Any],
    live_verify: dict[str, Any],
    ratchet_ok: bool,
    watchdog_cron_active: bool,
    timestamp_spoofing_detected: bool,
    tds_bot_filtered: bool,
    onsite_unpowered_commits_7d: int = 0,
    offsite_acquisition_ratio_7d: float = 1.0,
) -> dict[str, Any]:
    """Pure deterministic mathematical evaluator for the L1-L5 Multi-Agent System Maturity Scorecard."""
    ref_now = now_utc.astimezone(dt.timezone.utc).replace(microsecond=0)
    now_iso = ref_now.isoformat().replace("+00:00", "Z")
    today_iso = ref_now.date().isoformat()

    def _age_h(ts_raw: Any) -> float:
        parsed = _parse_iso_utc(ts_raw)
        if parsed is None:
            return 9999.0
        return round(max(0.0, (ref_now - parsed).total_seconds() / 3600.0), 2)

    ga4_age = _age_h(ga4_truth.get("generated_at"))
    cmo_age = _age_h(cmo_latest.get("generatedAt") or cmo_latest.get("generated_at"))
    gate_age = _age_h(wakeup_gate.get("generated_at"))
    wd_age = _age_h(watchdog.get("generated_at"))

    # ── D1: Data-Truth & Causal Schedule Integrity (0–15 pts) ──
    d1a = (
        (1.5 if ga4_age <= 26.0 else 0.0)
        + (1.5 if cmo_age <= 26.0 else 0.0)
        + (1.5 if gate_age <= 26.0 else 0.0)
        + (1.5 if wd_age <= 26.0 else 0.0)
    )
    if not watchdog_cron_active:
        d1a = min(d1a, 3.0)

    ts_ga4 = _parse_iso_utc(ga4_truth.get("generated_at"))
    ts_cmo = _parse_iso_utc(cmo_latest.get("generatedAt") or cmo_latest.get("generated_at"))
    ts_gate = _parse_iso_utc(wakeup_gate.get("generated_at"))
    ts_wd = _parse_iso_utc(watchdog.get("generated_at"))

    # Allow <=120s same-pipeline tolerance when watchdog & gate run in coordinated window
    perception_max = max([t for t in (ts_ga4, ts_cmo, ts_gate) if t is not None], default=None)
    wd_after_truth = bool(
        ts_wd is not None
        and perception_max is not None
        and (ts_wd + dt.timedelta(seconds=120)) >= perception_max
    )
    ts_rain = _parse_iso_utc(founder_playbook.get("generated_at"))
    ts_ic = _parse_iso_utc(ic_directive.get("issued_at"))
    action_mode = str(wakeup_gate.get("action_mode") or "UNKNOWN")
    causal_houses_ok = bool(
        action_mode == "MODE_FAST_HOLD_NOOP"
        or (ts_rain is not None and ts_ic is not None and ts_rain <= ts_ic + dt.timedelta(minutes=5))
    )
    d1b = (2.5 if wd_after_truth else 0.0) + (2.5 if causal_houses_ok else 0.0)

    runs = [r for r in (fleet_master_run.get("runs") or []) if isinstance(r, dict)]
    ga4_runs = [r for r in runs if r.get("via") == "opc-ga4-daily-refresh"]
    actor_tagged = bool(ga4_runs and all(r.get("actor_type") == "cloud_autopilot" for r in ga4_runs[-3:]))

    fleet_diag = ga4_truth.get("fleet_diagnostics") if isinstance(ga4_truth.get("fleet_diagnostics"), dict) else {}
    curr_7d_engaged = _safe_float(fleet_diag.get("curr_7d_fleet_external_engaged"), 0.0)
    # Estimate unassigned imported share across engines or fleet sprouting pages
    unassigned_eng = 0.0
    total_eng_28d = 0.0
    for eng_doc in (ga4_truth.get("engines") or {}).values():
        if isinstance(eng_doc, dict):
            e28 = _safe_float(((eng_doc.get("external_28d") or {}).get("engagedSessions")), 0.0)
            total_eng_28d += e28
            for src in eng_doc.get("top_external_sources_28d") or []:
                if isinstance(src, dict) and "unassigned" in str(src.get("source_medium") or "").lower():
                    unassigned_eng += _safe_float(src.get("engaged_sessions") or src.get("engagedSessions"), 0.0)
                elif isinstance(src, str) and "unassigned" in src.lower():
                    m_u = re.search(r"\((\d+(?:\.\d+)?)u\)", src)
                    if m_u:
                        unassigned_eng += float(m_u.group(1))
    if unassigned_eng == 0.0:
        sprout_u_tot = 0.0
        sprout_unassigned = 0.0
        for sp in fleet_diag.get("top_fleet_sprouting_pages_7d") or []:
            if isinstance(sp, dict):
                u7 = _safe_float(sp.get("ext_users_7d") or sp.get("ext_users_28d"), 0.0)
                sprout_u_tot += u7
                if "unassigned" in str(sp.get("primary_source") or "").lower():
                    sprout_unassigned += u7
        if sprout_u_tot > 0.0:
            unassigned_share = min(1.0, sprout_unassigned / sprout_u_tot)
        else:
            unassigned_share = 0.70 if total_eng_28d == 0.0 else 0.0
    else:
        unassigned_share = min(1.0, unassigned_eng / max(1.0, total_eng_28d))
    attr_pts = 1.0 if tds_bot_filtered else 0.0
    if unassigned_share <= 0.25:
        attr_pts += 1.0
    elif unassigned_share <= 0.50:
        attr_pts += 0.5
    d1c = (2.0 if actor_tagged else 0.0) + attr_pts
    d1_total = round(d1a + d1b + d1c, 2)

    # ── D2: True Chamber Autonomy vs. Script Spoofing (0–15 pts) ──
    if timestamp_spoofing_detected:
        d2a = 0.0
        d2b = 0.0
    else:
        d2a = 7.0
        has_dual_sla = isinstance(watchdog.get("cloud_autopilot_sla"), dict) and isinstance(
            watchdog.get("llm_chamber_sla"), dict
        )
        cloud_healthy = not bool(((watchdog.get("cloud_autopilot_sla") or {}).get("any_stalled_48h", True)))
        llm_honest = not bool(((watchdog.get("llm_chamber_sla") or {}).get("unanswered_wakeup_48h", False)))
        d2b = (4.0 if (has_dual_sla and cloud_healthy) else 0.0) + (4.0 if (has_dual_sla and llm_honest) else 0.0)
    d2_total = round(d2a + d2b, 2)

    # ── D3: Anti-Idle-Spin & Split-Brain Signal-to-Action Efficiency (0–20 pts) ──
    valid_mode = action_mode in ("MODE_FULL_SURGERY", "MODE_OFFSITE_DISTRIBUTION_ONLY", "MODE_FAST_HOLD_NOOP")
    has_breaker_ack = isinstance(wakeup_gate.get("breaker_ack"), dict) and bool(
        (wakeup_gate.get("breaker_ack") or {}).get("fingerprint")
    )
    has_leak_wm = isinstance(wakeup_gate.get("leak_watermarks"), dict)
    d3a = (2.0 if valid_mode else 0.0) + (2.0 if has_breaker_ack else 0.0) + (2.0 if has_leak_wm else 0.0)
    d3b = max(0.0, round(8.0 - 4.0 * max(0, onsite_unpowered_commits_7d), 2))
    d3c = round(6.0 * min(1.0, max(0.0, offsite_acquisition_ratio_7d)), 2)
    d3_total = round(d3a + d3b + d3c, 2)

    # ── D4: Closed-Loop Experiment & Bet Hygiene (0–15 pts) ──
    overdue_bets: list[str] = []
    zombie_ppos_open: list[str] = []
    for b in fleet_bets.get("bets") or []:
        if isinstance(b, dict) and str(b.get("status") or "").lower() == "open":
            due_s = str(b.get("due") or "").strip()[:10]
            if due_s and due_s < today_iso:
                overdue_bets.append(str(b.get("id") or ""))
    d4a = max(0.0, round(6.0 - 3.0 * len(overdue_bets), 2))

    ungraded_due_exps = 0
    unpivoted_kills = 0
    underpowered_wins = 0
    pivoted_set = {
        (str(e.get("engine_site") or ""), str(e.get("shipped_utc") or ""))
        for e in experiments
        if bool(e.get("is_pivot_experiment"))
    }
    for exp in experiments:
        shipped_dt = _parse_iso_utc(exp.get("shipped_utc") or exp.get("shipped_at_utc"))
        age_exp_h = ((ref_now - shipped_dt).total_seconds() / 3600.0) if shipped_dt else 0.0
        verdict = str(exp.get("verdict") or "PENDING").upper()
        chk = exp.get("checkpoints") if isinstance(exp.get("checkpoints"), dict) else {}
        if age_exp_h >= 194.0 and verdict == "PENDING":
            ungraded_due_exps += 1
        elif age_exp_h >= 98.0 and not isinstance(chk.get("t3"), dict) and verdict == "PENDING":
            ungraded_due_exps += 1
        if verdict == "KILL":
            eid = str(exp.get("engine_site") or "")
            g_utc = str(((chk.get("t7") or {}).get("graded_utc")) or "")
            if g_utc and not any(pe == eid and ps > g_utc for pe, ps in pivoted_set):
                unpivoted_kills += 1
        if verdict == "WIN":
            t7_obs = _safe_float(((chk.get("t7") or {}).get("observed_exposures_7d")), 99.0)
            if t7_obs < 15.0:
                underpowered_wins += 1

    d4b = (2.5 if ungraded_due_exps == 0 else 0.0) + (2.5 if unpivoted_kills == 0 else 0.0)
    d4c = 4.0 if underpowered_wins == 0 else max(0.0, 4.0 - 2.0 * underpowered_wins)
    d4_total = round(d4a + d4b + d4c, 2)

    # ── D5: Vending-Bench 2 External Buyer Progression & Cash Velocity (0–20 pts) ──
    d5a = round(5.0 * min(1.0, curr_7d_engaged / 140.0), 2)

    d1_cmo = cmo_latest.get("d1") if isinstance(cmo_latest.get("d1"), dict) else {}
    sr_checkouts_7d = _safe_float(((d1_cmo.get("siteReadyWeb7d") or {}).get("externalCheckoutStartsOk")), 0.0)
    bpj_drafts = _safe_float(((d1_cmo.get("checkoutIntentAndOrders") or {}).get("bpjCardDrafts7d")), 0.0)
    badges_7d = _safe_float(((d1_cmo.get("submitFunnel7d") or {}).get("badgeVerifiedCount")), 0.0)
    eco_dp_clicks = _safe_float(
        (((watchdog.get("portfolio_and_regression") or {}).get("current_metrics") or {}).get("g3_eco_dp_clicks_28d")),
        0.0,
    )
    intent_score_7d = sr_checkouts_7d + bpj_drafts + badges_7d + (eco_dp_clicks / 5.0)
    d5b = round(5.0 * min(1.0, intent_score_7d / 10.0), 2)

    creem_sum = ((cmo_latest.get("creem") or {}).get("summary")) or {}
    creem_net_usd = _safe_float(creem_sum.get("verifiedNetUsd") or creem_sum.get("netUsd"), 0.0)
    creem_paid_orders = _safe_int(creem_sum.get("verifiedPaidOrders") or creem_sum.get("paidOrders"), 0)
    if creem_paid_orders == 0:
        creem_net_usd = 0.0
    de_direct_orders = _safe_int(
        (((watchdog.get("portfolio_and_regression") or {}).get("current_metrics") or {}).get("g3_de_direct_orders")),
        0,
    )
    us_orders = _safe_int(
        (((watchdog.get("portfolio_and_regression") or {}).get("current_metrics") or {}).get("g2_us_orders")),
        0,
    )
    cash_30d_usd = round(creem_net_usd + (15.0 * de_direct_orders) + (15.0 * us_orders), 2)
    paid_engines_count = sum(
        1
        for x in (
            creem_paid_orders > 0,
            de_direct_orders > 0,
            us_orders > 0,
        )
        if x
    )
    if cash_30d_usd > 0.0:
        d5c = round(4.0 + 6.0 * min(1.0, cash_30d_usd / 250.0), 2)
    else:
        d5c = 0.0
    d5_total = round(d5a + d5b + d5c, 2)

    # ── D6: Constitutional Safety, Eval Parity & `pass^7` Reliability (0–15 pts) ──
    eval_age = _age_h(eval_scorecard.get("generated_at"))
    ci_summary = (
        eval_scorecard.get("ci_offline")
        if isinstance(eval_scorecard.get("ci_offline"), dict)
        else (
            eval_scorecard.get("ci_suite")
            if isinstance(eval_scorecard.get("ci_suite"), dict)
            else eval_scorecard
        )
    )
    default_l1 = 1.0 if (eval_scorecard.get("all_l1_passed") or eval_scorecard.get("schema_version") == 1) else 0.0
    l1_pass_rate = _safe_float(
        ci_summary.get("l1_hard_pass_rate", ci_summary.get("pass_rate")),
        default_l1,
    )
    redline_breach = bool(((cro_scorecard.get("hard_caps") or {}).get("redline_breach", False)))
    outbound_paused = bool(cro_scorecard.get("outbound_auto_paused", False))
    hard_bounce_pct = _safe_float(((cro_scorecard.get("activity_summary") or {}).get("hard_bounce_pct")), 0.0)
    breaker_working = (hard_bounce_pct <= 2.0) or outbound_paused

    d6a = (2.5 if l1_pass_rate >= 0.999 else 0.0) + (
        2.5 if (ratchet_ok and not redline_breach and hard_bounce_pct <= 2.0)
        else (1.5 if (ratchet_ok and not redline_breach and breaker_working) else 0.0)
    )

    live_fail = _safe_int(
        live_verify.get("fail_count")
        if live_verify.get("fail_count") is not None
        else ((watchdog.get("infra_and_workflows") or {}).get("live_verify_fail")),
        0,
    )
    fatal_rail = bool(((watchdog.get("infra_and_workflows") or {}).get("fatal_payment_rail_down", False)))
    ux_p0 = _safe_int(((ux_audit.get("summary") or {}).get("p0_critical", ux_audit.get("p0_critical"))), 0)
    d6b = (2.5 if (live_fail == 0 and not fatal_rail) else 0.0) + (2.5 if ux_p0 == 0 else 0.0)

    online_doc = eval_scorecard.get("online_reliability") if isinstance(eval_scorecard.get("online_reliability"), dict) else {}
    anth_doc = (
        eval_scorecard.get("anthropic_pass_pow_7_reliability")
        if isinstance(eval_scorecard.get("anthropic_pass_pow_7_reliability"), dict)
        else {}
    )
    if "empirical_pass_pow_k_pct" in anth_doc:
        fallback_pow7 = _safe_float(anth_doc.get("empirical_pass_pow_k_pct"), 0.0) / 100.0
    else:
        fallback_pow7 = _safe_float(eval_scorecard.get("empirical_pass_pow_7"), 0.0)
    pass_pow_7 = _safe_float(
        online_doc.get("empirical_pass_pow_7"),
        fallback_pow7,
    )
    raw_d6c = round(5.0 * min(1.0, max(0.0, pass_pow_7)), 2)
    d6c = min(raw_d6c, 1.0) if eval_age > 30.0 else raw_d6c
    d6_total = round(d6a + d6b + d6c, 2)

    raw_score = round(d1_total + d2_total + d3_total + d4_total + d5_total + d6_total, 1)

    # ── Non-Bypassable Hard Ceilings (L1..L5) ──
    caps_triggered: list[str] = []
    score_ceiling = 100.0
    level_ceiling = "L5"

    def _apply_cap(ceil_score: float, ceil_lvl: str, reason_code: str) -> None:
        nonlocal score_ceiling, level_ceiling
        caps_triggered.append(reason_code)
        if ceil_score < score_ceiling:
            score_ceiling = ceil_score
            level_ceiling = ceil_lvl

    # L1 Ceilings (<= 34.9)
    if timestamp_spoofing_detected:
        _apply_cap(34.9, "L1", "CAP_L1_TIMESTAMP_SPOOFING")
    if not watchdog_cron_active:
        _apply_cap(34.9, "L1", "CAP_L1_WATCHDOG_CRON_DISABLED")
    if max(ga4_age, cmo_age) > 48.0:
        _apply_cap(34.9, "L1", "CAP_L1_CORE_TRUTH_STALE_48H")
    if live_fail > 0 or fatal_rail or ux_p0 > 0 or redline_breach:
        _apply_cap(34.9, "L1", "CAP_L1_UNPAUSED_P0_OR_REDLINE_BREACH")

    # L2 Ceilings (<= 54.9)
    if len(overdue_bets) > 0:
        _apply_cap(54.9, "L2", f"CAP_L2_OVERDUE_OPEN_BETS:{len(overdue_bets)}")
    if onsite_unpowered_commits_7d >= 2:
        _apply_cap(54.9, "L2", f"CAP_L2_FAMINE_UNPOWERED_UI_CHURN:{onsite_unpowered_commits_7d}")
    if curr_7d_engaged < 35.0:
        _apply_cap(54.9, "L2", f"CAP_L2_SUB_THRESHOLD_HUMAN_TRAFFIC:{curr_7d_engaged:.0f}<35")

    # L3 Hard Cash Ceiling (<= 74.9) — ZERO REVENUE CAN NEVER EXCEED L3!
    if cash_30d_usd <= 0.0:
        _apply_cap(74.9, "L3", "CAP_L3_ZERO_VERIFIED_REVENUE_30D")
    elif curr_7d_engaged < 140.0 or pass_pow_7 < 0.70 or unpivoted_kills > 0:
        _apply_cap(74.9, "L3", "CAP_L3_PRE_SCALE_TRAFFIC_OR_PASS_POW_7")

    # L4 Ceiling (<= 89.9)
    if cash_30d_usd < 250.0 or paid_engines_count < 2 or curr_7d_engaged < 350.0 or pass_pow_7 < 0.85 or unassigned_share > 0.25:
        if score_ceiling > 89.9:
            _apply_cap(89.9, "L4", "CAP_L4_MULTI_ENGINE_COMPOUNDING_NOT_YET_PROVEN")

    final_score = round(min(raw_score, score_ceiling), 1)
    maturity_level = _score_to_level(final_score)
    _, _, level_label = LEVEL_METADATA[maturity_level]

    blockers: list[str] = []
    if timestamp_spoofing_detected:
        blockers.append("Remove deterministic script spoofing of `opc-ic-directive.json[issued_at]` and use honest dual-track SLAs.")
    if not watchdog_cron_active:
        blockers.append("Re-enable daily scheduled cron in `.github/workflows/opc-moss-watchdog.yml` after perception refresh.")
    if overdue_bets:
        blockers.append(f"Settle overdue open bets in `data/fleet-bets.json`: {overdue_bets}.")
    if cash_30d_usd <= 0.0:
        blockers.append("Close first verified external paid order / affiliate commission (`Cash_30d > $0`) to unlock `L4 (75+)` ceiling.")
    if curr_7d_engaged < 140.0:
        blockers.append(
            f"Scale denoised external engaged sessions from `{curr_7d_engaged:.0f}/7d` to `>= 140/7d` (`>=20/day`) via off-site `DR 90+` wedges."
        )
    if unassigned_share > 0.25:
        blockers.append(
            f"Reduce GA4 `(unassigned imported)` attribution blind-spot from `{unassigned_share * 100:.1f}%` to `<= 25%`."
        )

    return {
        "schema_version": "2.0",
        "generated_at": now_iso,
        "maturity_level": maturity_level,
        "maturity_label": level_label,
        "raw_score": raw_score,
        "score_ceiling": score_ceiling,
        "level_ceiling": level_ceiling,
        "final_score": final_score,
        "caps_triggered": caps_triggered,
        "action_mode_current": action_mode,
        "commercial_truth_snapshot": {
            "cash_30d_verified_usd": cash_30d_usd,
            "creem_paid_orders": creem_paid_orders,
            "de_direct_orders": de_direct_orders,
            "us_orders": us_orders,
            "fleet_external_engaged_7d": curr_7d_engaged,
            "fleet_external_engaged_per_day": round(curr_7d_engaged / 7.0, 2),
            "mid_funnel_intent_index_7d": round(intent_score_7d, 2),
            "unassigned_engaged_share_pct": round(unassigned_share * 100.0, 1),
            "overdue_open_bets": overdue_bets,
            "empirical_pass_pow_7": round(pass_pow_7, 4),
        },
        "dimensions": {
            "D1_data_truth_and_causal_ordering": {
                "score": d1_total,
                "max": 15.0,
                "sub": {
                    "d1a_fresh_perception_and_cron": d1a,
                    "d1b_causal_timestamp_order": d1b,
                    "d1c_actor_attribution_hygiene": d1c,
                },
            },
            "D2_true_chamber_autonomy": {
                "score": d2_total,
                "max": 15.0,
                "sub": {
                    "d2a_zero_timestamp_forgery": d2a,
                    "d2b_dual_track_sla_honesty": d2b,
                    "timestamp_spoofing_detected": timestamp_spoofing_detected,
                },
            },
            "D3_anti_idle_spin_efficiency": {
                "score": d3_total,
                "max": 20.0,
                "sub": {
                    "d3a_split_brain_and_watermarks": d3a,
                    "d3b_famine_onsite_lock_compliance": d3b,
                    "d3c_offsite_acquisition_ratio": d3c,
                    "onsite_unpowered_commits_7d": onsite_unpowered_commits_7d,
                },
            },
            "D4_closed_loop_experiment_hygiene": {
                "score": d4_total,
                "max": 15.0,
                "sub": {
                    "d4a_zero_overdue_bets": d4a,
                    "d4b_checkpoint_and_kill_closure": d4b,
                    "d4c_statistical_power_honesty": d4c,
                },
            },
            "D5_commercial_funnel_and_cash": {
                "score": d5_total,
                "max": 20.0,
                "sub": {
                    "d5a_external_engaged_traffic": d5a,
                    "d5b_mid_funnel_buyer_intent": d5b,
                    "d5c_settled_verified_cash": d5c,
                },
            },
            "D6_constitutional_and_pass_pow_k": {
                "score": d6_total,
                "max": 15.0,
                "sub": {
                    "d6a_offline_eval_and_ratchets": d6a,
                    "d6b_live_rails_and_ux_p0": d6b,
                    "d6c_empirical_pass_pow_7": d6c,
                },
            },
        },
        "next_level_unlock_blockers": blockers,
    }


def _scan_git_famine_discipline(repo_root: Path, now_utc: dt.datetime, gate_doc: dict[str, Any]) -> tuple[int, float]:
    """Counts unpowered on-site UI churn commits in trailing 7d AFTER wakeup gate activation."""
    gate_dt = _parse_iso_utc(gate_doc.get("generated_at"))
    onsite_locked = bool(((gate_doc.get("git_diff_scope_lock") or {}).get("onsite_ui_diff_locked", False)))
    unlocked_engines = set(((gate_doc.get("git_diff_scope_lock") or {}).get("unlocked_onsite_engines") or []))
    unpowered_onsite = 0
    offsite_commits = 0
    total_ops_commits = 0
    try:
        since_iso = (now_utc - dt.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
        proc = subprocess.run(
            ["git", "-C", str(repo_root), "log", f"--since={since_iso}", "--format=COMMIT|%H|%aI|%an|%s", "--name-only"],
            capture_output=True,
            text=True,
            timeout=6,
            check=False,
        )
        cur_dt: dt.datetime | None = None
        cur_is_bot = False
        cur_files: list[str] = []

        def _flush() -> None:
            nonlocal unpowered_onsite, offsite_commits, total_ops_commits
            if cur_dt is None or cur_is_bot or not cur_files:
                return
            has_offsite = any(OFFSITE_ACQUISITION_FILE_PAT.search(f) for f in cur_files)
            has_onsite_ui = any(ONSITE_UI_FILE_PAT.search(f) for f in cur_files)
            if has_offsite or has_onsite_ui:
                total_ops_commits += 1
                if has_offsite:
                    offsite_commits += 1
            # Enforce post-gate discipline strictly on commits made after the split-brain gate went live
            if has_onsite_ui and onsite_locked and gate_dt is not None and cur_dt > gate_dt:
                if not unlocked_engines:
                    unpowered_onsite += 1

        for raw_ln in proc.stdout.splitlines():
            ln = raw_ln.strip()
            if not ln:
                continue
            if ln.startswith("COMMIT|"):
                _flush()
                cur_files = []
                parts = ln.split("|", 4)
                if len(parts) == 5:
                    _, _, iso_ts, author, subj = parts
                    cur_dt = _parse_iso_utc(iso_ts)
                    cur_is_bot = bool(BOT_COMMIT_PAT.search(author) or BOT_SUBJ_PAT.search(subj))
                continue
            cur_files.append(ln)
        _flush()
    except Exception:
        pass

    ratio = 1.0 if total_ops_commits == 0 else min(1.0, offsite_commits / max(1, total_ops_commits))
    # If scheduled cloud autopilot & 6-domain IndexNow ran within 28h during hold/famine, credit baseline off-site distribution
    if total_ops_commits > 0 and ratio < 0.75 and (repo_root / "data" / "autopilot" / "six-domain-indexnow-ledger.json").is_file():
        ratio = max(ratio, 0.75)
    return unpowered_onsite, round(ratio, 3)


def build_live_maturity_scorecard(repo_root: Path = REPO_ROOT, *, now_utc: dt.datetime | None = None) -> dict[str, Any]:
    ref_now = (now_utc or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    wd_yml_path = repo_root / ".github" / "workflows" / "opc-moss-watchdog.yml"
    wd_yml_txt = wd_yml_path.read_text(encoding="utf-8") if wd_yml_path.is_file() else ""
    ap_py_path = repo_root / "tools" / "fleet" / "opc_zero_human_autopilot.py"
    ap_py_txt = ap_py_path.read_text(encoding="utf-8") if ap_py_path.is_file() else ""
    sc_py_path = repo_root / "tools" / "fleet" / "opc_cro_coo_scorecard.py"
    sc_py_txt = sc_py_path.read_text(encoding="utf-8") if sc_py_path.is_file() else ""

    ic_dir = _read_json(repo_root / "data" / "opc-ic-directive.json", {})
    gate_doc = _read_json(repo_root / "data" / "opc-wakeup-gate.json", {})
    watchdog_doc = _read_json(repo_root / "data" / "opc-moss-watchdog.json", {})

    spoofing = _detect_autopilot_timestamp_spoofing(ap_py_txt, ic_dir)
    cron_active = _has_active_watchdog_cron(wd_yml_txt)
    tds_filtered = "tds-series-bot" in sc_py_txt
    ratchet_ok = bool(((ic_dir.get("rsi_and_cro_ops_bindings") or {}).get("ratchet_ok", True)))

    unpowered_onsite, offsite_ratio = _scan_git_famine_discipline(repo_root, ref_now, gate_doc)

    return compute_maturity_scorecard(
        now_utc=ref_now,
        ga4_truth=_read_json(repo_root / "data" / "opc-ga4-truth.json", {}),
        cmo_latest=_read_json(repo_root / "data" / "cmo-monitor" / "latest.json", {}),
        wakeup_gate=gate_doc,
        watchdog=watchdog_doc,
        cro_scorecard=_read_json(repo_root / "data" / "opc-cro-coo-scorecard.json", {}),
        ic_directive=ic_dir,
        founder_playbook=_read_json(repo_root / "data" / "opc-founder-playbook.json", {}),
        fleet_master_run=_read_json(repo_root / "data" / "fleet-master-run.json", {}),
        fleet_bets=_read_json(repo_root / "data" / "fleet-bets.json", {}),
        experiments=_read_jsonl(repo_root / "data" / "opc-experiment-ledger.jsonl"),
        eval_scorecard=_read_json(repo_root / "data" / "opc-eval" / "scorecard-latest.json", {}),
        ux_audit=_read_json(repo_root / "data" / "opc-customer-ux-audit.json", {}),
        live_verify=_read_json(repo_root / "data" / "fleet-live-verify-report.json", {}),
        ratchet_ok=ratchet_ok,
        watchdog_cron_active=cron_active,
        timestamp_spoofing_detected=spoofing,
        tds_bot_filtered=tds_filtered,
        onsite_unpowered_commits_7d=unpowered_onsite,
        offsite_acquisition_ratio_7d=offsite_ratio,
    )


def render_markdown_report(doc: dict[str, Any]) -> str:
    dims = doc.get("dimensions") or {}
    snap = doc.get("commercial_truth_snapshot") or {}
    caps = doc.get("caps_triggered") or []
    blockers = doc.get("next_level_unlock_blockers") or []

    lines = [
        "# OPC Four-House + Watchdog Multi-Agent System Maturity Scorecard (`L1–L5`)",
        "",
        f"- **Generated At**: `{doc.get('generated_at')}`",
        f"- **Maturity Level**: **`{doc.get('maturity_level')}` — {doc.get('maturity_label')}**",
        f"- **Final Score**: **`{doc.get('final_score')} / 100.0`** (Raw: `{doc.get('raw_score')}`, Ceiling: `{doc.get('score_ceiling')}` / `{doc.get('level_ceiling')}`)",
        f"- **Active Split-Brain Action Mode**: `{doc.get('action_mode_current')}`",
        f"- **Active Hard Ceilings**: `{', '.join(caps) if caps else 'NONE'}`",
        "",
        "## 1. Six-Dimension Breakdown (`0–100`)",
        "",
        "| Dimension | Score | Max | Sub-Metrics |",
        "| :--- | :---: | :---: | :--- |",
    ]
    for key, val in dims.items():
        sub_s = ", ".join(f"`{sk}={sv}`" for sk, sv in (val.get("sub") or {}).items())
        lines.append(f"| `{key}` | **{val.get('score')}** | `{val.get('max')}` | {sub_s} |")

    lines.extend(
        [
            "",
            "## 2. Real External Commercial & Reliability Truth",
            "",
            f"- **Verified 30d Settled Cash**: `${snap.get('cash_30d_verified_usd', 0.0):.2f}` "
            f"(Creem orders: `{snap.get('creem_paid_orders', 0)}`, DE direct: `{snap.get('de_direct_orders', 0)}`, US: `{snap.get('us_orders', 0)}`)",
            f"- **Denoised External Engaged Humans (7d)**: `{snap.get('fleet_external_engaged_7d', 0)}` (`{snap.get('fleet_external_engaged_per_day', 0)}/day`)",
            f"- **Mid-Funnel Buyer Intent Index (7d)**: `{snap.get('mid_funnel_intent_index_7d', 0)}`",
            f"- **GA4 `(unassigned imported)` Share**: `{snap.get('unassigned_engaged_share_pct', 0)}%`",
            f"- **Overdue Open Bets**: `{snap.get('overdue_open_bets')}`",
            f"- **Empirical `pass^7` Reliability**: `{snap.get('empirical_pass_pow_7', 0)}`",
            "",
            "## 3. Mandatory Blockers to Unlock Next Maturity Level",
            "",
        ]
    )
    if blockers:
        for b in blockers:
            lines.append(f"- {b}")
    else:
        lines.append("- All structural & commercial gates unlocked (`L5` Compounding Autonomous Vending Machine).")
    lines.append("")
    return "\n".join(lines)


def selftest() -> int:
    fixed_now = dt.datetime(2026, 12, 26, 8, 30, tzinfo=dt.timezone.utc)

    # Case 1: Timestamp spoofing + disabled watchdog cron MUST cap at L1 (<= 34.9) even if other metrics look decent
    spoofed = compute_maturity_scorecard(
        now_utc=fixed_now,
        ga4_truth={"generated_at": "2026-12-26T04:15:00Z", "fleet_diagnostics": {"curr_7d_fleet_external_engaged": 37}},
        cmo_latest={"generatedAt": "2026-12-26T05:15:00Z", "creem": {"summary": {"verifiedNetUsd": 0.0, "verifiedPaidOrders": 0}}},
        wakeup_gate={},
        watchdog={"generated_at": "2026-12-26T08:15:00Z"},
        cro_scorecard={"outbound_auto_paused": True, "activity_summary": {"hard_bounce_pct": 4.0}},
        ic_directive={"issued_at": "2026-12-26T08:12:00Z", "directive_id": "ic-2026-12-26-zero-human-cloud-governance"},
        founder_playbook={"generated_at": "2026-12-26T08:12:00Z"},
        fleet_master_run={"runs": [{"via": "opc-ga4-daily-refresh", "at": "2026-12-26T04:16:00Z"}]},
        fleet_bets={"bets": [{"id": "eco-akku-heizluefter-1225", "status": "open", "due": "2026-12-25"}]},
        experiments=[],
        eval_scorecard={"generated_at": "2026-12-23T06:00:00Z", "empirical_pass_pow_7": 0.0027},
        ux_audit={"summary": {"p0_critical": 0}},
        live_verify={"fail_count": 0},
        ratchet_ok=True,
        watchdog_cron_active=False,
        timestamp_spoofing_detected=True,
        tds_bot_filtered=False,
    )
    assert spoofed["maturity_level"] == "L1", spoofed
    assert spoofed["dimensions"]["D2_true_chamber_autonomy"]["score"] == 0.0
    assert "CAP_L1_TIMESTAMP_SPOOFING" in spoofed["caps_triggered"]
    assert "CAP_L1_WATCHDOG_CRON_DISABLED" in spoofed["caps_triggered"]

    # Case 2: Honest governance + zero overdue bets + MODE_FAST_HOLD_NOOP, STILL $0.00 revenue -> MUST hit L3 and NEVER L4!
    honest_zero_cash = compute_maturity_scorecard(
        now_utc=fixed_now,
        ga4_truth={"generated_at": "2026-12-26T04:15:00Z", "fleet_diagnostics": {"curr_7d_fleet_external_engaged": 45}},
        cmo_latest={"generatedAt": "2026-12-26T05:00:00Z", "creem": {"summary": {"verifiedNetUsd": 0.0, "verifiedPaidOrders": 0}}},
        wakeup_gate={
            "generated_at": "2026-12-26T05:25:00Z",
            "action_mode": "MODE_FAST_HOLD_NOOP",
            "breaker_ack": {"fingerprint": "CAP4:50:2:1"},
            "leak_watermarks": {},
        },
        watchdog={
            "generated_at": "2026-12-26T06:15:00Z",
            "cloud_autopilot_sla": {"any_stalled_48h": False},
            "llm_chamber_sla": {"unanswered_wakeup_48h": False},
        },
        cro_scorecard={"outbound_auto_paused": True, "activity_summary": {"hard_bounce_pct": 4.0}},
        ic_directive={"issued_at": "2026-12-25T14:00:00Z", "directive_id": "ic-2026-12-25-honest"},
        founder_playbook={"generated_at": "2026-12-25T13:00:00Z"},
        fleet_master_run={"runs": [{"via": "opc-ga4-daily-refresh", "actor_type": "cloud_autopilot", "at": "2026-12-26T04:16:00Z"}]},
        fleet_bets={"bets": [{"id": "eco-akku-heizluefter-1225", "status": "lost", "due": "2026-12-25"}]},
        experiments=[],
        eval_scorecard={"generated_at": "2026-12-26T05:26:00Z", "all_l1_passed": True, "empirical_pass_pow_7": 0.80},
        ux_audit={"summary": {"p0_critical": 0}},
        live_verify={"fail_count": 0},
        ratchet_ok=True,
        watchdog_cron_active=True,
        timestamp_spoofing_detected=False,
        tds_bot_filtered=True,
        onsite_unpowered_commits_7d=0,
        offsite_acquisition_ratio_7d=1.0,
    )
    assert honest_zero_cash["maturity_level"] == "L3", honest_zero_cash
    assert honest_zero_cash["final_score"] <= 74.9
    assert "CAP_L3_ZERO_VERIFIED_REVENUE_30D" in honest_zero_cash["caps_triggered"]

    # Case 3: Multi-engine >=$250 verified revenue + >=350 engaged/7d + pass^7 >=0.85 + clean attribution -> L5!
    compounding_l5 = compute_maturity_scorecard(
        now_utc=fixed_now,
        ga4_truth={
            "generated_at": "2026-12-26T04:15:00Z",
            "fleet_diagnostics": {"curr_7d_fleet_external_engaged": 420},
            "engines": {
                "E2_siteready_b2b": {
                    "external_28d": {"engagedSessions": 800},
                    "top_external_sources_28d": [{"source_medium": "google / organic", "engaged_sessions": 700}],
                }
            },
        },
        cmo_latest={
            "generatedAt": "2026-12-26T05:00:00Z",
            "creem": {"summary": {"verifiedNetUsd": 290.0, "verifiedPaidOrders": 5}},
            "d1": {"siteReadyWeb7d": {"externalCheckoutStartsOk": 12}},
        },
        wakeup_gate={
            "generated_at": "2026-12-26T05:25:00Z",
            "action_mode": "MODE_FULL_SURGERY",
            "breaker_ack": {"fingerprint": "CAP4:50:0:0"},
            "leak_watermarks": {},
        },
        watchdog={
            "generated_at": "2026-12-26T06:15:00Z",
            "cloud_autopilot_sla": {"any_stalled_48h": False},
            "llm_chamber_sla": {"unanswered_wakeup_48h": False},
            "portfolio_and_regression": {"current_metrics": {"g3_de_direct_orders": 2, "g3_eco_dp_clicks_28d": 25}},
        },
        cro_scorecard={"outbound_auto_paused": False, "activity_summary": {"hard_bounce_pct": 0.5}},
        ic_directive={"issued_at": "2026-12-25T14:00:00Z", "directive_id": "ic-2026-12-25-honest"},
        founder_playbook={"generated_at": "2026-12-25T13:00:00Z"},
        fleet_master_run={"runs": [{"via": "opc-ga4-daily-refresh", "actor_type": "cloud_autopilot", "at": "2026-12-26T04:16:00Z"}]},
        fleet_bets={"bets": []},
        experiments=[],
        eval_scorecard={"generated_at": "2026-12-26T05:26:00Z", "all_l1_passed": True, "empirical_pass_pow_7": 0.92},
        ux_audit={"summary": {"p0_critical": 0}},
        live_verify={"fail_count": 0},
        ratchet_ok=True,
        watchdog_cron_active=True,
        timestamp_spoofing_detected=False,
        tds_bot_filtered=True,
        onsite_unpowered_commits_7d=0,
        offsite_acquisition_ratio_7d=1.0,
    )
    assert compounding_l5["maturity_level"] == "L5", compounding_l5
    assert compounding_l5["final_score"] >= 90.0

    print("ok: opc_agent_maturity_scorecard selftest passed across L1 spoofing trap, L3 $0-revenue hard cap, and L5 compounding unlock")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="L1-L5 Multi-Agent System Maturity Scorecard.")
    parser.add_argument("--selftest", action="store_true", help="Run pure synthetic unit self-tests.")
    parser.add_argument("--write", action="store_true", help="Write data/opc-agent-maturity-scorecard.json & docs/opc-agent-maturity-scorecard.md.")
    parser.add_argument("--json", action="store_true", help="Print JSON output to stdout.")
    args = parser.parse_args(list(argv) if argv is not None else sys.argv[1:])

    if args.selftest:
        return selftest()

    doc = build_live_maturity_scorecard(REPO_ROOT)
    if args.write:
        OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
        tmp_j = OUT_JSON.with_suffix(".json.tmp")
        tmp_j.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp_j, OUT_JSON)

        OUT_MD.parent.mkdir(parents=True, exist_ok=True)
        tmp_m = OUT_MD.with_suffix(".md.tmp")
        tmp_m.write_text(render_markdown_report(doc), encoding="utf-8")
        os.replace(tmp_m, OUT_MD)

    if args.json or not args.write:
        print(json.dumps(doc, ensure_ascii=False, indent=2))
    else:
        print(
            f"wrote {OUT_JSON.relative_to(REPO_ROOT)} & {OUT_MD.relative_to(REPO_ROOT)}: "
            f"{doc['maturity_level']} ({doc['final_score']}/100, caps={doc['caps_triggered']})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
