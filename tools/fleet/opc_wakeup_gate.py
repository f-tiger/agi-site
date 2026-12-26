#!/usr/bin/env python3
"""Deterministic 3-Way Split-Brain Data-Driven Wakeup & Anti-Idle-Spin Gate (`opc_wakeup_gate.py`).

Eliminates both pathological extremes uncovered in the 2-Round Adversarial Red-Team/Blue-Team Audit:
  1. Sticky-Open Busywork (`空转` / `工程师自嗨`):
     - `breaker_ack` edge-triggered state-transition watermark prevents re-waking 4 LLM Houses every day
       on an already-paused rolling-50 bounce gauge (`hardBounceRatePct = 4.0%`, `0` new outbound sends).
     - `leak_watermarks` post-fix exposure watermark (`fixed_at_sha`, `ext_users_7d >= 2`, constitutional
       zero-sell exclusion, `post_fix_exposures >= 10` still `0` clicks) eliminates 28-day rolling GA4 echo.
  2. Sticky-Closed Cold-Start Deadlock:
     - Instead of a binary `gate_open = False` that freezes off-site traffic acquisition during traffic
       famine (`< 20` engaged humans/day), evaluates a 3-Way Split-Brain Action Mode:
       * `MODE_FULL_SURGERY`: Un-acked P0 pipe/rail/UX break, `Δ_engine_exposures >= 15` (or `Δ_fleet_engaged >= 20`)
         since last on-site engine ship, watermarked active `>=45s` 0-click leak, overdue open bet / unpivoted `T+7 KILL`,
         or Sunday weekly synthesis.
       * `MODE_OFFSITE_DISTRIBUTION_ONLY`: `MODE_FULL_SURGERY` closed + Traffic Famine (`< 20/day`) + scheduled
         off-site acquisition cadence (`Tue/Thu/Sun` UTC or `atomized_launches_7d == 0` or `>= 48h` since last off-site ship).
         HARD DIFF LOCK: forbids modifying existing on-site `sites/**/(*.html|*.css|*.tsx)` UI copy; unlocks
         `21:00 Rainmaker` + `07:00 Operations House` strictly for off-site `DR 90+` wedges & crawl-budget pruning.
       * `MODE_FAST_HOLD_NOOP`: Neither condition holds; all 4 LLM Houses exit in `<5s` at Step 0 (`$0` LLM burn)
         and `Cap 1A` grants `observation_hold_exempt_24h = True`.

Pure Python 3.12 standard library. Zero external dependencies.

CLI:
  PYTHONPATH=. python3 tools/fleet/opc_wakeup_gate.py --selftest
  PYTHONPATH=. python3 tools/fleet/opc_wakeup_gate.py --write
  PYTHONPATH=. python3 tools/fleet/opc_wakeup_gate.py --ack-leak E1_getecoback_de_au /guide/was-bedeutet-btu.html --sha <sha> --write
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

GATE_OUT_PATH = REPO_ROOT / "data" / "opc-wakeup-gate.json"

MODE_FULL_SURGERY = "MODE_FULL_SURGERY"
MODE_OFFSITE_DISTRIBUTION_ONLY = "MODE_OFFSITE_DISTRIBUTION_ONLY"
MODE_FAST_HOLD_NOOP = "MODE_FAST_HOLD_NOOP"

VALID_ACTION_MODES = frozenset(
    {
        MODE_FULL_SURGERY,
        MODE_OFFSITE_DISTRIBUTION_ONLY,
        MODE_FAST_HOLD_NOOP,
    }
)

# Constitutional zero-sell / legal / CI paths that must NEVER trigger conversion-leak surgery
ZERO_SELL_PATH_PAT = re.compile(
    r"(?:fenster-beschlagen-aussen|impressum|datenschutz|privacy|terms|legal|agb|widerruf|/__ci|/404)",
    re.I,
)

ENGINE_SITE_PREFIX_MAP: dict[str, tuple[str, ...]] = {
    "E1_getecoback_de_au": ("sites/getecoback/",),
    "E2_siteready_b2b": ("sites/siteready/", "apps/web/"),
    "E3_thedollscout_us": ("sites/thedollscout/",),
    "E4_buysomething_sourceradar": ("sites/buysomething/",),
    "E5_baipiaoji": ("sites/baipiaoji/",),
    "F0_agiscorecard_feeder": ("sites/agiscorecard/",),
}

ONSITE_UI_FILE_PAT = re.compile(
    r"^sites/[^/]+/.*\.(?:html|css|tsx|jsx)\Z|^apps/web/src/.*\.(?:tsx|jsx|css)\Z",
    re.I,
)

OFFSITE_OR_ACQUISITION_COMMIT_PAT = re.compile(
    r"(?:datasets/|data/opc-atomizer-packs/|ecoback_shorts/|tools/fleet/opc_zero_human_autopilot|"
    r"awesome-list|indexnow|websub|noindex|sitemap|llms(?:-full)?\.txt|\.well-known/)",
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
    out: list[dict[str, Any]] = []
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = ln.strip()
        if not s:
            continue
        try:
            obj = json.loads(s)
            if isinstance(obj, dict):
                out.append(obj)
        except json.JSONDecodeError:
            continue
    return out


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


def _write_json_atomic(path: Path, doc: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _scan_recent_git_timestamps(repo_root: Path, now_utc: dt.datetime) -> dict[str, Any]:
    """Extracts last on-site engine UI commit time and last off-site distribution commit time."""
    last_onsite_by_engine: dict[str, dict[str, Any]] = {}
    last_offsite_utc: dt.datetime | None = None
    try:
        proc = subprocess.run(
            [
                "git",
                "-C",
                str(repo_root),
                "log",
                "-n",
                "80",
                "--format=COMMIT|%H|%aI|%an|%s",
                "--name-only",
            ],
            capture_output=True,
            text=True,
            timeout=6,
            check=False,
        )
        cur_sha = ""
        cur_dt: dt.datetime | None = None
        cur_author = ""
        cur_subj = ""
        for raw_ln in proc.stdout.splitlines():
            ln = raw_ln.strip()
            if not ln:
                continue
            if ln.startswith("COMMIT|"):
                parts = ln.split("|", 4)
                if len(parts) == 5:
                    _, cur_sha, iso_ts, cur_author, cur_subj = parts
                    cur_dt = _parse_iso_utc(iso_ts)
                continue
            if cur_dt is None:
                continue
            is_bot = bool(
                re.search(r"github-actions\[bot\]|\[bot\]\Z|(?:^|[-_])bot\Z", cur_author, re.I)
                or re.search(r"\Achore\((?:ga4-truth|cmo-monitor|tds|watchdog|fleet)\):", cur_subj, re.I)
            )
            if OFFSITE_OR_ACQUISITION_COMMIT_PAT.search(ln) and (last_offsite_utc is None or cur_dt > last_offsite_utc):
                last_offsite_utc = cur_dt
            if not is_bot and ONSITE_UI_FILE_PAT.search(ln):
                for eng_id, prefixes in ENGINE_SITE_PREFIX_MAP.items():
                    if any(ln.startswith(pref) for pref in prefixes) and eng_id not in last_onsite_by_engine:
                        last_onsite_by_engine[eng_id] = {
                            "sha": cur_sha[:12],
                            "committed_at_utc": cur_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
                            "age_hours": round(max(0.0, (now_utc - cur_dt).total_seconds() / 3600.0), 2),
                        }
    except Exception:
        pass

    offsite_staleness_h = (
        round(max(0.0, (now_utc - last_offsite_utc).total_seconds() / 3600.0), 2)
        if last_offsite_utc is not None
        else 999.0
    )
    return {
        "last_onsite_by_engine": last_onsite_by_engine,
        "last_offsite_at_utc": (
            last_offsite_utc.replace(microsecond=0).isoformat().replace("+00:00", "Z")
            if last_offsite_utc is not None
            else None
        ),
        "offsite_ammo_staleness_hours": offsite_staleness_h,
    }


def evaluate_wakeup_gate(
    *,
    now_utc: dt.datetime,
    ga4_truth: dict[str, Any],
    cmo_latest: dict[str, Any],
    scorecard: dict[str, Any],
    watchdog: dict[str, Any],
    ux_audit: dict[str, Any],
    live_verify: dict[str, Any],
    fleet_bets: dict[str, Any],
    experiments: Sequence[dict[str, Any]],
    prev_gate: dict[str, Any] | None = None,
    git_activity: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Pure deterministic evaluator producing the 3-way Split-Brain wakeup decision & watermarks."""
    ref_now = now_utc.astimezone(dt.timezone.utc).replace(microsecond=0)
    now_iso = ref_now.isoformat().replace("+00:00", "Z")
    today_iso = ref_now.date().isoformat()
    prev = prev_gate if isinstance(prev_gate, dict) else {}
    git_act = git_activity if isinstance(git_activity, dict) else {}

    # ── 1. T1: Live P0 Pipe/Rail/UX Breach & Edge-Triggered Bounce Watermark (`breaker_ack`) ──
    live_fail_count = _safe_int(
        live_verify.get("fail_count")
        if live_verify.get("fail_count") is not None
        else ((watchdog.get("infra_and_workflows") or {}).get("live_verify_fail")),
        0,
    )
    ux_summary = ux_audit.get("summary") if isinstance(ux_audit.get("summary"), dict) else {}
    ux_p0 = _safe_int(ux_summary.get("p0_critical", ux_audit.get("p0_critical")), 0)
    wd_sev = str(watchdog.get("severity") or "GREEN").upper()
    fatal_rail = bool(((watchdog.get("infra_and_workflows") or {}).get("fatal_payment_rail_down")))

    sr_gtm = (
        cmo_latest.get("sitereadyGtm")
        if isinstance(cmo_latest.get("sitereadyGtm"), dict) and cmo_latest.get("sitereadyGtm")
        else ((cmo_latest.get("d1") or {}).get("sitereadyGtm")) or {}
    )
    hard_bounce_pct = _safe_float(
        sr_gtm.get("hardBounceRatePct"),
        _safe_float(((scorecard.get("activity_summary") or {}).get("hard_bounce_pct")), 0.0),
    )
    bounced_r50 = _safe_int(sr_gtm.get("bouncedRolling50"), 0)
    sent_r50 = _safe_int(sr_gtm.get("sentRolling50"), 0)
    complaints_tot = _safe_int(sr_gtm.get("complaintsTotal"), 0)
    sent_24h_while_paused = _safe_int(sr_gtm.get("sent24hWhilePaused"), 0)
    outbound_auto_paused = bool(
        scorecard.get("outbound_auto_paused")
        or sr_gtm.get("systemPaused")
        or sr_gtm.get("outboundPaused")
    )

    prev_ack = prev.get("breaker_ack") if isinstance(prev.get("breaker_ack"), dict) else {}
    ack_bounced_r50 = _safe_int(prev_ack.get("ack_bounced_rolling50"), bounced_r50 if outbound_auto_paused else 0)
    ack_complaints_tot = _safe_int(prev_ack.get("ack_complaints_total"), complaints_tot if outbound_auto_paused else 0)

    # Edge-triggered bounce alert: fires ONLY if bounce > 2% while NOT paused, OR new bounce/complaint occurred after pause!
    unacked_deliverability_breach = bool(
        (hard_bounce_pct > 2.0 or complaints_tot > 0)
        and (
            not outbound_auto_paused
            or bounced_r50 > ack_bounced_r50
            or complaints_tot > ack_complaints_tot
            or sent_24h_while_paused > 0
        )
    )
    breaker_ack = {
        "fingerprint": f"CAP4_DELIV:sitereadyGtm:{sent_r50}:{bounced_r50}:{complaints_tot}",
        "outbound_auto_paused": outbound_auto_paused,
        "hard_bounce_pct": hard_bounce_pct,
        "ack_bounced_rolling50": bounced_r50 if outbound_auto_paused else ack_bounced_r50,
        "ack_complaints_total": complaints_tot if outbound_auto_paused else ack_complaints_tot,
        "sent_24h_while_paused": sent_24h_while_paused,
        "status": (
            "LATCHED_PAUSED_ACKED"
            if (hard_bounce_pct > 2.0 or complaints_tot > 0) and not unacked_deliverability_breach
            else ("UNACKED_BREACH_ACTION_REQUIRED" if unacked_deliverability_breach else "CLEAN")
        ),
    }

    t1_reasons: list[str] = []
    if wd_sev == "RED":
        t1_reasons.append("WATCHDOG_SEVERITY_RED")
    if live_fail_count > 0:
        t1_reasons.append(f"LIVE_VERIFY_FAIL:{live_fail_count}")
    if ux_p0 > 0:
        t1_reasons.append(f"CUSTOMER_UX_P0:{ux_p0}")
    if fatal_rail:
        t1_reasons.append("FATAL_PAYMENT_RAIL_DOWN")
    if unacked_deliverability_breach:
        t1_reasons.append(
            f"UNACKED_DELIVERABILITY_BREACH:bounce={hard_bounce_pct}%,paused={outbound_auto_paused},sent_while_paused={sent_24h_while_paused}"
        )
    t1_fired = len(t1_reasons) > 0

    # ── 2. T2: Exposure-Clock Delta (`Δ_engine_exposures >= 15` or `Δ_fleet_engaged >= 20`) ──
    fleet_diag = ga4_truth.get("fleet_diagnostics") if isinstance(ga4_truth.get("fleet_diagnostics"), dict) else {}
    curr_7d_fleet_engaged = _safe_float(fleet_diag.get("curr_7d_fleet_external_engaged"), 0.0)
    fleet_daily_engaged = round(curr_7d_fleet_engaged / 7.0, 2)

    ga4_engines = ga4_truth.get("engines") if isinstance(ga4_truth.get("engines"), dict) else {}
    sr_d1_scans_7d = _safe_float((((cmo_latest.get("d1") or {}).get("siteReadyWeb7d") or {}).get("externalScansOk")), 0.0)
    last_onsite_map = git_act.get("last_onsite_by_engine") if isinstance(git_act.get("last_onsite_by_engine"), dict) else {}
    prev_exp_baselines = prev.get("exposure_baselines") if isinstance(prev.get("exposure_baselines"), dict) else {}

    powered_engines: list[str] = []
    exposure_baselines: dict[str, Any] = {}
    for eng_id in (
        "E2_siteready_b2b",
        "E1_getecoback_de_au",
        "E3_thedollscout_us",
        "E4_buysomething_sourceradar",
        "E5_baipiaoji",
    ):
        g_eng = ga4_engines.get(eng_id) if isinstance(ga4_engines.get(eng_id), dict) else {}
        eng_7d = _safe_float(((g_eng.get("external_7d") or {}).get("engagedSessions")), 0.0)
        if eng_id == "E2_siteready_b2b":
            e2_u7 = _safe_float(((g_eng.get("external_7d") or {}).get("activeUsers")), 0.0)
            eng_7d = max(eng_7d, e2_u7, sr_d1_scans_7d)
        onsite_info = last_onsite_map.get(eng_id) if isinstance(last_onsite_map.get(eng_id), dict) else {}
        age_h = _safe_float(onsite_info.get("age_hours"), 168.0)
        # Estimate post-commit exposure accumulation proportionally across trailing 168h window
        window_frac = min(1.0, max(0.0, age_h / 168.0))
        est_delta_exposures = round(eng_7d * window_frac, 2)
        explicit_delta = _safe_float((prev_exp_baselines.get(eng_id) or {}).get("override_delta_exposures"), -1.0)
        if explicit_delta >= 0.0:
            est_delta_exposures = explicit_delta
        if est_delta_exposures >= 15.0:
            powered_engines.append(eng_id)
        exposure_baselines[eng_id] = {
            "observed_7d_exposures": eng_7d,
            "hours_since_last_onsite_ui_commit": age_h,
            "last_onsite_sha": onsite_info.get("sha"),
            "estimated_post_ship_exposures": est_delta_exposures,
            "powered_for_onsite_surgery": est_delta_exposures >= 15.0,
        }

    min_onsite_age_h = min(
        (_safe_float(v.get("hours_since_last_onsite_ui_commit"), 168.0) for v in exposure_baselines.values()),
        default=168.0,
    )
    est_fleet_delta = round(curr_7d_fleet_engaged * min(1.0, min_onsite_age_h / 168.0), 2)
    t2_fired = len(powered_engines) > 0 or est_fleet_delta >= 20.0

    # ── 3. T3: Post-Fix Watermarked High-Dwell 0-Click Leaks (`leak_watermarks`) ──
    prev_leaks = prev.get("leak_watermarks") if isinstance(prev.get("leak_watermarks"), dict) else {}
    leak_watermarks: dict[str, dict[str, Any]] = {
        str(k): dict(v) for k, v in prev_leaks.items() if isinstance(v, dict)
    }

    # Auto-register watermarks from experiment ledger entries targeting specific URLs
    for exp in experiments:
        eng = str(exp.get("engine_site") or "").strip()
        tgt = str(exp.get("target_url_or_asset") or "").strip()
        sha = str(exp.get("commit_sha") or exp.get("campaign_id") or "").strip()
        shipped = str(exp.get("shipped_utc") or exp.get("shipped_at_utc") or "").strip()
        if eng and tgt.startswith("/") and sha:
            wkey = f"LEAK:{eng}:{tgt.rstrip('/') or '/'}"
            if wkey not in leak_watermarks:
                leak_watermarks[wkey] = {
                    "fixed_at_sha": sha[:12],
                    "fixed_at_utc": shipped or now_iso,
                    "baseline_ext_users_28d": _safe_int(exp.get("baseline_exposures_7d"), 0),
                    "post_fix_exposures": 0,
                }

    raw_leaks = (
        fleet_diag.get("top_fleet_high_dwell_zero_action_leaks")
        or ga4_truth.get("top_fleet_high_dwell_zero_action_leaks")
        or []
    )
    actionable_leaks: list[dict[str, Any]] = []
    suppressed_leaks: list[str] = []
    for lk in raw_leaks:
        if not isinstance(lk, dict):
            continue
        eng = str(lk.get("engine_id") or lk.get("engine") or "").strip()
        path = str(lk.get("page_path") or lk.get("pagePath") or "").strip()
        if not eng or not path or ZERO_SELL_PATH_PAT.search(path):
            continue
        norm_p = path.rstrip("/") or "/"
        u28 = _safe_int(lk.get("ext_users_28d") or lk.get("external_users_28d"), 0)
        u7 = _safe_int(lk.get("ext_users_7d") or lk.get("external_users_7d"), 0)
        dwell = _safe_float(lk.get("avg_dwell_sec") or lk.get("avg_engagement_time_sec"), 0.0)
        actions_28d = _safe_int(lk.get("commercial_action_count_28d") or lk.get("commercial_actions_28d"), 0)
        if u28 < 3 or dwell < 45.0 or actions_28d > 0:
            continue
        # Require active weekly velocity (`ext_users_7d >= 2`) so dead historical 28d pages never wake LLM Houses
        if u7 < 2:
            suppressed_leaks.append(f"{eng}:{norm_p} (inactive_7d={u7}<2)")
            continue
        wkey = f"LEAK:{eng}:{norm_p}"
        wm = leak_watermarks.get(wkey)
        if wm and wm.get("fixed_at_sha"):
            base_u28 = _safe_int(wm.get("baseline_ext_users_28d"), u28)
            post_fix_exp = max(_safe_int(wm.get("post_fix_exposures"), 0), max(0, u28 - base_u28))
            wm["post_fix_exposures"] = post_fix_exp
            if post_fix_exp < 10:
                suppressed_leaks.append(
                    f"{eng}:{norm_p} (watermarked@{wm.get('fixed_at_sha')}, post_fix_exposures={post_fix_exp}<10)"
                )
                continue
        actionable_leaks.append(
            {
                "fingerprint": wkey,
                "engine_id": eng,
                "page_path": norm_p,
                "ext_users_7d": u7,
                "ext_users_28d": u28,
                "avg_dwell_sec": round(dwell, 1),
                "commercial_action_count_28d": actions_28d,
            }
        )
    t3_fired = len(actionable_leaks) > 0

    # ── 4. T4: Overdue Open Bets & Unpivoted `T+7 KILL` Verdicts ──
    overdue_bets: list[str] = []
    for b in fleet_bets.get("bets") or []:
        if not isinstance(b, dict):
            continue
        if str(b.get("status") or "").lower() == "open":
            due_str = str(b.get("due") or "").strip()[:10]
            if due_str and due_str < today_iso:
                overdue_bets.append(str(b.get("id") or "unknown"))

    unpivoted_t7_kills: list[str] = []
    pivoted_targets = {
        (str(e.get("engine_site") or ""), str(e.get("shipped_utc") or ""))
        for e in experiments
        if bool(e.get("is_pivot_experiment"))
    }
    for exp in experiments:
        if str(exp.get("verdict") or "").upper() == "KILL":
            eid = str(exp.get("engine_site") or "")
            graded_utc = str((((exp.get("checkpoints") or {}).get("t7") or {}).get("graded_utc")) or "")
            has_after = any(pe == eid and ps > graded_utc for pe, ps in pivoted_targets if graded_utc)
            if not has_after:
                unpivoted_t7_kills.append(str(exp.get("campaign_id") or "exp"))

    t4_fired = len(overdue_bets) > 0 or len(unpivoted_t7_kills) > 0

    # ── 5. Sunday Weekly Board Synthesis Check & Off-Site Famine Cadence ──
    is_sunday_utc = ref_now.weekday() == 6  # Sunday
    is_offsite_sprint_weekday = ref_now.weekday() in (1, 3, 6)  # Tue, Thu, Sun
    atomized_7d = _safe_int(((scorecard.get("activity_summary") or {}).get("atomized_launches_7d")), 1)
    offsite_staleness_h = _safe_float(git_act.get("offsite_ammo_staleness_hours"), 24.0)
    traffic_famine = fleet_daily_engaged < 20.0

    surgery_reasons: list[str] = []
    if t1_fired:
        surgery_reasons.extend(t1_reasons)
    if t2_fired:
        surgery_reasons.append(f"EXPOSURE_DELTA_READY:engines={powered_engines},fleet_delta={est_fleet_delta}")
    if t3_fired:
        surgery_reasons.append(f"ACTIONABLE_HIGH_DWELL_LEAKS:{len(actionable_leaks)}")
    if t4_fired:
        if overdue_bets:
            surgery_reasons.append(f"OVERDUE_OPEN_BETS:{overdue_bets}")
        if unpivoted_t7_kills:
            surgery_reasons.append(f"UNPIVOTED_T7_KILLS:{unpivoted_t7_kills}")

    offsite_reasons: list[str] = []
    if not surgery_reasons and traffic_famine:
        if atomized_7d == 0:
            offsite_reasons.append("CAP5_ZERO_ATOMIZED_LAUNCHES_7D")
        if offsite_staleness_h >= 48.0:
            offsite_reasons.append(f"OFFSITE_AMMO_STALE_48H:{offsite_staleness_h}h")
        if is_offsite_sprint_weekday and offsite_staleness_h >= 20.0:
            offsite_reasons.append(f"SCHEDULED_FAMINE_ACQUISITION_DAY:weekday={ref_now.weekday()}")

    if surgery_reasons:
        action_mode = MODE_FULL_SURGERY
        permitted_chambers = ["opc-rainmaker", "opc-ic", "opc-moss", "opc-cro"]
        onsite_ui_diff_locked = False
    elif offsite_reasons:
        action_mode = MODE_OFFSITE_DISTRIBUTION_ONLY
        permitted_chambers = (
            ["opc-rainmaker", "opc-ic", "opc-moss", "opc-cro"]
            if is_sunday_utc
            else ["opc-rainmaker", "opc-cro"]
        )
        onsite_ui_diff_locked = True
    else:
        action_mode = MODE_FAST_HOLD_NOOP
        permitted_chambers = ["opc-moss"] if is_sunday_utc else []
        onsite_ui_diff_locked = True

    unlocked_onsite_engines = sorted(
        set(powered_engines) | {str(lk["engine_id"]) for lk in actionable_leaks}
    )

    return {
        "schema_version": "2.0",
        "generated_at": now_iso,
        "action_mode": action_mode,
        "gate_open": action_mode != MODE_FAST_HOLD_NOOP,
        "observation_hold_exempt_24h": action_mode == MODE_FAST_HOLD_NOOP,
        "permitted_chambers": permitted_chambers,
        "git_diff_scope_lock": {
            "onsite_ui_diff_locked": onsite_ui_diff_locked,
            "unlocked_onsite_engines": unlocked_onsite_engines if not onsite_ui_diff_locked else [],
            "forbidden_patterns_when_locked": [
                "sites/**/(*.html|*.css|*.tsx|*.jsx)",
                "apps/web/src/**/(*.tsx|*.jsx|*.css)",
            ],
            "allowed_offsite_targets": [
                "datasets/**",
                "data/opc-atomizer-packs/**",
                "ecoback_shorts/**",
                "docs/awesome-list-pr-packs/**",
                "sites/**/(robots.txt|sitemap*.xml|llms*.txt|.well-known/**)",
            ],
        },
        "triggers": {
            "t1_p0_or_unacked_deliverability": {"fired": t1_fired, "reasons": t1_reasons},
            "t2_exposure_clock_delta": {
                "fired": t2_fired,
                "powered_engines": powered_engines,
                "estimated_fleet_post_ship_engaged": est_fleet_delta,
                "curr_7d_fleet_external_engaged": curr_7d_fleet_engaged,
                "fleet_daily_engaged": fleet_daily_engaged,
            },
            "t3_watermarked_high_dwell_leaks": {
                "fired": t3_fired,
                "actionable_leaks": actionable_leaks[:6],
                "suppressed_leaks": suppressed_leaks[:10],
            },
            "t4_due_settlement_or_t7_kill": {
                "fired": t4_fired,
                "overdue_open_bets": overdue_bets,
                "unpivoted_t7_kills": unpivoted_t7_kills,
            },
            "famine_offsite_acquisition": {
                "traffic_famine_active": traffic_famine,
                "offsite_ammo_staleness_hours": offsite_staleness_h,
                "atomized_launches_7d": atomized_7d,
                "reasons": offsite_reasons,
            },
        },
        "breaker_ack": breaker_ack,
        "exposure_baselines": exposure_baselines,
        "leak_watermarks": leak_watermarks,
        "decision_reasons": surgery_reasons or offsite_reasons or ["AWAITING_HUMAN_EXPOSURE_ACCUMULATION_CLEAN_HOLD"],
    }


def build_live_wakeup_gate(repo_root: Path = REPO_ROOT, *, now_utc: dt.datetime | None = None) -> dict[str, Any]:
    ref_now = (now_utc or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    prev_gate = _read_json(repo_root / "data" / "opc-wakeup-gate.json", {})
    git_act = _scan_recent_git_timestamps(repo_root, ref_now)
    return evaluate_wakeup_gate(
        now_utc=ref_now,
        ga4_truth=_read_json(repo_root / "data" / "opc-ga4-truth.json", {}),
        cmo_latest=_read_json(repo_root / "data" / "cmo-monitor" / "latest.json", {}),
        scorecard=_read_json(repo_root / "data" / "opc-cro-coo-scorecard.json", {}),
        watchdog=_read_json(repo_root / "data" / "opc-moss-watchdog.json", {}),
        ux_audit=_read_json(repo_root / "data" / "opc-customer-ux-audit.json", {}),
        live_verify=_read_json(repo_root / "data" / "fleet-live-verify-report.json", {}),
        fleet_bets=_read_json(repo_root / "data" / "fleet-bets.json", {}),
        experiments=_read_jsonl(repo_root / "data" / "opc-experiment-ledger.jsonl"),
        prev_gate=prev_gate,
        git_activity=git_act,
    )


def ack_leak_remediation(
    *,
    repo_root: Path,
    engine_id: str,
    page_path: str,
    sha: str,
    now_utc: dt.datetime | None = None,
) -> dict[str, Any]:
    ref_now = (now_utc or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).replace(microsecond=0)
    gate_path = repo_root / "data" / "opc-wakeup-gate.json"
    doc = _read_json(gate_path, {})
    ga4 = _read_json(repo_root / "data" / "opc-ga4-truth.json", {})
    norm_p = page_path.strip().rstrip("/") or "/"
    base_u28 = 0
    for lk in ((ga4.get("fleet_diagnostics") or {}).get("top_fleet_high_dwell_zero_action_leaks") or []):
        if isinstance(lk, dict) and lk.get("engine_id") == engine_id and (str(lk.get("page_path") or "").rstrip("/") or "/") == norm_p:
            base_u28 = _safe_int(lk.get("ext_users_28d"), 0)
            break
    wms = dict(doc.get("leak_watermarks") or {})
    wkey = f"LEAK:{engine_id}:{norm_p}"
    wms[wkey] = {
        "fixed_at_sha": sha[:12],
        "fixed_at_utc": ref_now.isoformat().replace("+00:00", "Z"),
        "baseline_ext_users_28d": base_u28,
        "post_fix_exposures": 0,
    }
    doc["leak_watermarks"] = wms
    _write_json_atomic(gate_path, doc)
    return doc


def selftest() -> int:
    # Monday 2026-12-28 (weekday=0, non-sprint hold day)
    mon_now = dt.datetime(2026, 12, 28, 6, 15, tzinfo=dt.timezone.utc)

    # 1. Sticky-Open Bounce Guard: 4.0% bounce with outbound_auto_paused=True must NOT trigger MODE_FULL_SURGERY!
    base_cmo = {"d1": {"sitereadyGtm": {"sentRolling50": 50, "bouncedRolling50": 2, "hardBounceRatePct": 4.0, "complaintsTotal": 1}}}
    base_ga4 = {
        "fleet_diagnostics": {
            "curr_7d_fleet_external_engaged": 35,
            "top_fleet_high_dwell_zero_action_leaks": [
                # Zero-sell page must be excluded
                {"engine_id": "E1_getecoback_de_au", "page_path": "/guide/fenster-beschlagen-aussen.html", "ext_users_28d": 8, "ext_users_7d": 3, "avg_dwell_sec": 120.0, "commercial_action_count_28d": 0},
                # Dead 7d=0 historical 28d leak must be suppressed
                {"engine_id": "E1_getecoback_de_au", "page_path": "/guide/old-page.html", "ext_users_28d": 4, "ext_users_7d": 0, "avg_dwell_sec": 90.0, "commercial_action_count_28d": 0},
                # Watermarked recently-fixed page with <10 post-fix exposures must be suppressed
                {"engine_id": "E1_getecoback_de_au", "page_path": "/guide/was-bedeutet-btu.html", "ext_users_28d": 9, "ext_users_7d": 3, "avg_dwell_sec": 314.0, "commercial_action_count_28d": 0},
            ],
        },
        "engines": {"E1_getecoback_de_au": {"external_7d": {"engagedSessions": 14}}},
    }
    prev_gate = {
        "breaker_ack": {"ack_bounced_rolling50": 2, "ack_complaints_total": 1},
        "leak_watermarks": {
            "LEAK:E1_getecoback_de_au:/guide/was-bedeutet-btu.html": {
                "fixed_at_sha": "abc1234",
                "fixed_at_utc": "2026-12-26T10:00:00Z",
                "baseline_ext_users_28d": 7,
                "post_fix_exposures": 0,
            }
        },
    }
    hold_res = evaluate_wakeup_gate(
        now_utc=mon_now,
        ga4_truth=base_ga4,
        cmo_latest=base_cmo,
        scorecard={"outbound_auto_paused": True, "activity_summary": {"atomized_launches_7d": 2}},
        watchdog={"severity": "YELLOW", "infra_and_workflows": {"live_verify_fail": 0}},
        ux_audit={"summary": {"p0_critical": 0}},
        live_verify={"fail_count": 0},
        fleet_bets={"bets": [{"id": "b1", "status": "open", "due": "2026-12-31"}]},
        experiments=[],
        prev_gate=prev_gate,
        git_activity={
            "offsite_ammo_staleness_hours": 12.0,
            "last_onsite_by_engine": {"E1_getecoback_de_au": {"sha": "abc1234", "age_hours": 24.0}},
        },
    )
    assert hold_res["action_mode"] == MODE_FAST_HOLD_NOOP, hold_res
    assert hold_res["observation_hold_exempt_24h"] is True
    assert hold_res["breaker_ack"]["status"] == "LATCHED_PAUSED_ACKED"
    assert hold_res["git_diff_scope_lock"]["onsite_ui_diff_locked"] is True

    # 2. Cold-Start Deadlock Guard: Tuesday famine day with >=20h ammo age -> MODE_OFFSITE_DISTRIBUTION_ONLY (on-site UI locked!)
    tue_now = dt.datetime(2026, 12, 29, 6, 15, tzinfo=dt.timezone.utc)
    offsite_res = evaluate_wakeup_gate(
        now_utc=tue_now,
        ga4_truth=base_ga4,
        cmo_latest=base_cmo,
        scorecard={"outbound_auto_paused": True, "activity_summary": {"atomized_launches_7d": 1}},
        watchdog={"severity": "GREEN", "infra_and_workflows": {"live_verify_fail": 0}},
        ux_audit={"summary": {"p0_critical": 0}},
        live_verify={"fail_count": 0},
        fleet_bets={"bets": []},
        experiments=[],
        prev_gate=prev_gate,
        git_activity={
            "offsite_ammo_staleness_hours": 26.0,
            "last_onsite_by_engine": {"E1_getecoback_de_au": {"sha": "abc1234", "age_hours": 24.0}},
        },
    )
    assert offsite_res["action_mode"] == MODE_OFFSITE_DISTRIBUTION_ONLY, offsite_res
    assert offsite_res["git_diff_scope_lock"]["onsite_ui_diff_locked"] is True
    assert offsite_res["permitted_chambers"] == ["opc-rainmaker", "opc-cro"]

    # 3. Overdue Bet OR Post-Fix >=10 Exposures Still 0 Clicks -> MODE_FULL_SURGERY
    overdue_res = evaluate_wakeup_gate(
        now_utc=mon_now,
        ga4_truth=base_ga4,
        cmo_latest=base_cmo,
        scorecard={"outbound_auto_paused": True},
        watchdog={"severity": "YELLOW"},
        ux_audit={"summary": {"p0_critical": 0}},
        live_verify={"fail_count": 0},
        fleet_bets={"bets": [{"id": "eco-akku-heizluefter-1225", "status": "open", "due": "2026-12-25"}]},
        experiments=[],
        prev_gate=prev_gate,
        git_activity={"offsite_ammo_staleness_hours": 10.0},
    )
    assert overdue_res["action_mode"] == MODE_FULL_SURGERY, overdue_res
    assert "eco-akku-heizluefter-1225" in overdue_res["triggers"]["t4_due_settlement_or_t7_kill"]["overdue_open_bets"]

    # 4. Top-level cmo.sitereadyGtm (live cmo-monitor/latest.json schema) populates real 50:3:1 fingerprint & 6.0% bounce
    top_gtm_res = evaluate_wakeup_gate(
        now_utc=mon_now,
        ga4_truth=base_ga4,
        cmo_latest={"sitereadyGtm": {"sentRolling50": 50, "bouncedRolling50": 3, "hardBounceRatePct": 6.0, "complaintsTotal": 1}},
        scorecard={"outbound_auto_paused": False},
        watchdog={"severity": "YELLOW"},
        ux_audit={"summary": {"p0_critical": 0}},
        live_verify={"fail_count": 0},
        fleet_bets={"bets": []},
        experiments=[],
        prev_gate={},
        git_activity={"offsite_ammo_staleness_hours": 10.0},
    )
    assert top_gtm_res["breaker_ack"]["fingerprint"] == "CAP4_DELIV:sitereadyGtm:50:3:1", top_gtm_res["breaker_ack"]
    assert top_gtm_res["breaker_ack"]["hard_bounce_pct"] == 6.0, top_gtm_res["breaker_ack"]
    assert top_gtm_res["breaker_ack"]["status"] == "UNACKED_BREACH_ACTION_REQUIRED", top_gtm_res["breaker_ack"]

    print("ok: opc_wakeup_gate selftest passed (sticky-bounce guard, 28d leak watermark, cold-start split-brain, surgery unlock, top-level sitereadyGtm)")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic 3-Way Split-Brain Data-Driven Wakeup Gate.")
    parser.add_argument("--selftest", action="store_true", help="Run deterministic unit self-tests.")
    parser.add_argument("--write", action="store_true", help="Write data/opc-wakeup-gate.json.")
    parser.add_argument("--ack-leak", nargs=2, metavar=("ENGINE_ID", "PAGE_PATH"), help="Record post-fix watermark for a leak URL.")
    parser.add_argument("--sha", default="HEAD", help="Commit SHA associated with --ack-leak.")
    args = parser.parse_args(list(argv) if argv is not None else sys.argv[1:])

    if args.selftest:
        return selftest()

    if args.ack_leak:
        eng, path = args.ack_leak
        doc = ack_leak_remediation(repo_root=REPO_ROOT, engine_id=eng, page_path=path, sha=args.sha)
        print(json.dumps({"ok": True, "watermarked": f"LEAK:{eng}:{path}", "total_watermarks": len(doc.get("leak_watermarks", {}))}, indent=2))
        return 0

    gate_doc = build_live_wakeup_gate(REPO_ROOT)
    if args.write:
        _write_json_atomic(GATE_OUT_PATH, gate_doc)
    print(json.dumps(gate_doc, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
