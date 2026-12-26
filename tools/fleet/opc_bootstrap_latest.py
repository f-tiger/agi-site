#!/usr/bin/env python3
"""Evergreen Version-Agnostic Bootstrap & Step-0 Causal Gate Entrypoint for All 4 OPC Scheduled Roles.

Eliminates hardcoded version tags (`V29` / `V31` / `V34` / `V35`), enforces post-truth causal
execution order (`GA4/CMO Truth -> Rainmaker -> IC -> MOSS-CEO -> Operations House`), and
executes the 3-Way Split-Brain Anti-Idle-Spin Wakeup Gate (`opc_wakeup_gate.py`) at Step 0.

At wake-up, any of the 4 scheduled houses runs:
  python3 /home/antigravity/f-tiger/agi-site/tools/fleet/opc_bootstrap_latest.py --role <opc-moss|opc-rainmaker|opc-ic|opc-cro> [--check-gate]

What it does automatically:
  1. Bootstraps `gh auth status` once so Git credential helpers & `gh api` are ready.
  2. Discovers all mounted companion repositories (`agi-site`, `evolutionary-furnace`,
     `siteready-ai`, `siteready-cloud-private`) and fast-forwards clean working trees
     to latest `origin/main` (skipping dirty trees safely so local work is never lost).
  3. Hot-loads the latest `main` version of private framework `f-tiger/evolutionary-furnace`.
  4. Evaluates Step-0 Execution Permit (`evaluate_step0_execution_permit`):
     - `PRE_TRUTH_BARRIER`: blocks out-of-order legacy triggers (e.g. Sunday `03:00..07:00 CST` /
       `Sat 19:00..23:00 UTC`) when closed-day GA4 truth is `> 13.5h` stale and no P0 RED emergency exists.
     - `CAUSAL_ORDER_BARRIER`: blocks `opc-ic` running before `opc-rainmaker` on the same UTC cycle date.
     - `SPLIT_BRAIN_WAKEUP_GATE`: returns `permit=False, fast_exit_noop=True` on `MODE_FAST_HOLD_NOOP`
       (or non-permitted chamber under `MODE_OFFSITE_DISTRIBUTION_ONLY`), preventing zero-exposure churn.
  5. Outputs a structured JSON manifest pointing the agent to `AGENTS.md`, `data/opc-moss-charter.json`,
     `data/opc-wakeup-gate.json`, and the authoritative role prompt file.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any, Sequence

THIS_DIR = Path(__file__).resolve().parent
ROOT = THIS_DIR.parents[1]
WORKSPACE_OWNER_DIR = ROOT.parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import opc_furnace_v3_gates as furnace_v3  # noqa: E402
import opc_wakeup_gate  # noqa: E402

HOUSE_LOCK_PATH = ROOT / "data" / "opc-house-execution-lock.json"

ROLE_TO_PROMPT: dict[str, str] = {
    "opc-moss": "docs/opc-moss-ceo-automation.md",
    "opc-rainmaker": "docs/opc-rainmaker-automation.md",
    "opc-ic": "docs/opc-ic-supervisor-automation.md",
    "opc-cro": "docs/opc-daily-automation.md",
}

COMPANION_REPOS: tuple[str, ...] = (
    "agi-site",
    "evolutionary-furnace",
    "siteready-ai",
    "siteready-cloud-private",
)


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
        return obj if isinstance(obj, dict) else {}
    except Exception:
        return {}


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


def _sync_mounted_repo(repo_dir: Path, *, allow_network: bool = True) -> dict[str, Any]:
    git_marker = repo_dir / ".git"
    if not git_marker.exists():
        return {"mounted": False, "status": "unmounted"}

    dirty = False
    try:
        st = subprocess.run(
            ["git", "-C", str(repo_dir), "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        dirty = bool(st.stdout.strip())
    except Exception:
        pass

    synced = False
    if allow_network:
        try:
            subprocess.run(
                ["git", "-C", str(repo_dir), "fetch", "origin", "main", "--quiet"],
                capture_output=True,
                timeout=10,
                check=False,
            )
            if not dirty:
                ff = subprocess.run(
                    ["git", "-C", str(repo_dir), "merge", "--ff-only", "origin/main", "--quiet"],
                    capture_output=True,
                    timeout=8,
                    check=False,
                )
                synced = ff.returncode == 0
        except Exception:
            synced = False

    head_sha = None
    try:
        rev = subprocess.run(
            ["git", "-C", str(repo_dir), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=4,
            check=False,
        )
        if rev.returncode == 0:
            head_sha = rev.stdout.strip()
    except Exception:
        pass

    return {
        "mounted": True,
        "dirty_preserved": dirty,
        "fast_forwarded": synced,
        "head_sha": head_sha,
    }


def _probe_remote_repo_head(owner_repo: str, *, allow_network: bool = True) -> str | None:
    if not allow_network:
        return None
    try:
        proc = subprocess.run(
            ["gh", "api", f"repos/{owner_repo}/commits/main", "--jq", ".sha"],
            capture_output=True,
            text=True,
            timeout=6,
            check=False,
        )
        sha = proc.stdout.strip() if proc.returncode == 0 else ""
        return sha if len(sha) == 40 else None
    except Exception:
        return None


def evaluate_step0_execution_permit(
    role: str,
    *,
    now_utc: dt.datetime | None = None,
    ga4_truth: dict[str, Any] | None = None,
    watchdog: dict[str, Any] | None = None,
    wakeup_gate: dict[str, Any] | None = None,
    house_lock: dict[str, Any] | None = None,
    max_truth_age_hours: float = 13.5,
) -> dict[str, Any]:
    """Evaluates causal ordering, closed-day truth freshness, idempotency, and 3-way wakeup gate."""
    if role not in ROLE_TO_PROMPT:
        raise ValueError(f"Unknown OPC role {role!r}")

    ref_now = (now_utc or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    cycle_date = ref_now.date().isoformat()

    ga4_doc = ga4_truth if isinstance(ga4_truth, dict) else _read_json(ROOT / "data" / "opc-ga4-truth.json")
    wd_doc = watchdog if isinstance(watchdog, dict) else _read_json(ROOT / "data" / "opc-moss-watchdog.json")
    gate_doc = wakeup_gate if isinstance(wakeup_gate, dict) else (
        _read_json(ROOT / "data" / "opc-wakeup-gate.json") or opc_wakeup_gate.build_live_wakeup_gate(ROOT, now_utc=ref_now)
    )
    lock_doc = house_lock if isinstance(house_lock, dict) else _read_json(HOUSE_LOCK_PATH)

    wd_red = str(wd_doc.get("severity") or "").upper() == "RED"
    moss_wakeup_rec = bool(wd_doc.get("moss_wakeup_recommended"))

    # 1. Once-per-cycle idempotency check
    role_lock = (lock_doc.get("roles") or {}).get(role) if isinstance(lock_doc.get("roles"), dict) else {}
    if isinstance(role_lock, dict) and role_lock.get("last_completed_date_utc") == cycle_date and not wd_red:
        return {
            "permit": False,
            "fast_exit_noop": True,
            "barrier": "ALREADY_EXECUTED_THIS_CYCLE",
            "action_mode": gate_doc.get("action_mode", opc_wakeup_gate.MODE_FAST_HOLD_NOOP),
            "reason": f"{role} already completed cycle {cycle_date} at {role_lock.get('completed_at_utc')}",
        }

    # 2. Pre-Truth Freshness Barrier (blocks legacy Sat 19:00..23:00 UTC / Sun 03:00..07:00 CST triggers!)
    ga4_dt = _parse_iso_utc(ga4_doc.get("generated_at"))
    ga4_age_h = round(max(0.0, (ref_now - ga4_dt).total_seconds() / 3600.0), 2) if ga4_dt else 999.0
    # Note: opc-cro at 23:00 UTC (07:00 CST next morning) sees 04:15 UTC GA4 at ~18.75h on normal evening-to-morning handoff;
    # Saturday 19:00..22:00 UTC legacy Rainmaker/IC/MOSS triggers hit >13.5h, whereas 13:00..15:00 UTC (21:00..23:00 CST) is 8.75..10.75h!
    role_truth_max_h = 21.0 if role == "opc-cro" else max_truth_age_hours
    if ga4_age_h > role_truth_max_h and not wd_red:
        return {
            "permit": False,
            "fast_exit_noop": True,
            "barrier": "PRE_TRUTH_BARRIER",
            "ga4_age_hours": ga4_age_h,
            "max_allowed_hours": role_truth_max_h,
            "action_mode": gate_doc.get("action_mode", opc_wakeup_gate.MODE_FAST_HOLD_NOOP),
            "reason": (
                f"GA4 truth is {ga4_age_h}h old (> {role_truth_max_h}h pre-refresh window); "
                "refusing out-of-order pre-truth execution."
            ),
        }

    # 3. Causal Ordering Barrier: IC must NEVER run before Rainmaker in the same cycle!
    roles_map = lock_doc.get("roles") if isinstance(lock_doc.get("roles"), dict) else {}
    rainmaker_done_today = ((roles_map.get("opc-rainmaker") or {}).get("last_completed_date_utc") == cycle_date)
    ic_done_today = ((roles_map.get("opc-ic") or {}).get("last_completed_date_utc") == cycle_date)

    if role == "opc-ic" and not rainmaker_done_today and not wd_red:
        # Also allow if opc-founder-playbook.json was genuinely generated today before now_utc
        pb_dt = _parse_iso_utc(_read_json(ROOT / "data" / "opc-founder-playbook.json").get("generated_at"))
        pb_today = pb_dt is not None and pb_dt.date().isoformat() == cycle_date and pb_dt <= ref_now
        if not pb_today:
            return {
                "permit": False,
                "fast_exit_noop": True,
                "barrier": "CAUSAL_ORDER_BARRIER",
                "action_mode": gate_doc.get("action_mode", opc_wakeup_gate.MODE_FAST_HOLD_NOOP),
                "reason": "Causal inversion blocked: opc-ic (Judge) cannot execute before opc-rainmaker (Scout) refreshes today's playbook.",
            }

    if role == "opc-moss" and not ic_done_today and not wd_red and ref_now.weekday() != 6:
        dir_dt = _parse_iso_utc(_read_json(ROOT / "data" / "opc-ic-directive.json").get("issued_at"))
        dir_today = dir_dt is not None and dir_dt.date().isoformat() == cycle_date and dir_dt <= ref_now
        if not dir_today and not moss_wakeup_rec:
            return {
                "permit": False,
                "fast_exit_noop": True,
                "barrier": "CAUSAL_ORDER_BARRIER",
                "action_mode": gate_doc.get("action_mode", opc_wakeup_gate.MODE_FAST_HOLD_NOOP),
                "reason": "opc-moss skipped: neither watchdog wakeup nor today's post-IC directive nor Sunday board window is active.",
            }

    # 4. 3-Way Split-Brain Action Mode Gate
    action_mode = str(gate_doc.get("action_mode") or opc_wakeup_gate.MODE_FULL_SURGERY)
    permitted_chambers = list(gate_doc.get("permitted_chambers") or [])
    if role == "opc-moss" and (wd_red or moss_wakeup_rec or ref_now.weekday() == 6):
        if "opc-moss" not in permitted_chambers:
            permitted_chambers.append("opc-moss")

    if action_mode == opc_wakeup_gate.MODE_FAST_HOLD_NOOP and role not in permitted_chambers and not wd_red:
        return {
            "permit": False,
            "fast_exit_noop": True,
            "barrier": "SPLIT_BRAIN_FAST_HOLD_NOOP",
            "action_mode": action_mode,
            "observation_hold_exempt_24h": True,
            "reason": "MODE_FAST_HOLD_NOOP active: awaiting human exposure sample accumulation (0 P0s, 0 overdue bets). Exit cleanly in <5s with 0 commits.",
        }

    if role not in permitted_chambers and not wd_red:
        return {
            "permit": False,
            "fast_exit_noop": True,
            "barrier": "SPLIT_BRAIN_CHAMBER_SKIPPED",
            "action_mode": action_mode,
            "reason": f"{role} not required in {action_mode} (permitted={permitted_chambers}). Exit cleanly in <5s.",
        }

    return {
        "permit": True,
        "fast_exit_noop": False,
        "barrier": "NONE",
        "action_mode": action_mode,
        "ga4_age_hours": ga4_age_h,
        "git_diff_scope_lock": gate_doc.get("git_diff_scope_lock") or {},
        "decision_reasons": gate_doc.get("decision_reasons") or [],
    }


def ack_house_completion(role: str, *, note: str = "", now_utc: dt.datetime | None = None) -> dict[str, Any]:
    if role not in ROLE_TO_PROMPT:
        raise ValueError(f"Unknown OPC role {role!r}")
    ref_now = (now_utc or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).replace(microsecond=0)
    now_iso = ref_now.isoformat().replace("+00:00", "Z")
    doc = _read_json(HOUSE_LOCK_PATH)
    roles = dict(doc.get("roles") or {})
    roles[role] = {
        "last_completed_date_utc": ref_now.date().isoformat(),
        "completed_at_utc": now_iso,
        "note": note[:200],
    }
    doc["schema_version"] = "1.0"
    doc["updated_at_utc"] = now_iso
    doc["roles"] = roles
    HOUSE_LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = HOUSE_LOCK_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, HOUSE_LOCK_PATH)
    return doc


def bootstrap_role(role: str, *, allow_network: bool = True, check_gate: bool = False) -> dict[str, Any]:
    if role not in ROLE_TO_PROMPT:
        raise ValueError(f"Unknown OPC role {role!r}; expected one of {sorted(ROLE_TO_PROMPT)}")

    ref_now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    now_iso = ref_now.isoformat().replace("+00:00", "Z")
    gh_auth_ok = False
    if allow_network:
        try:
            proc = subprocess.run(["gh", "auth", "status"], capture_output=True, timeout=5, check=False)
            gh_auth_ok = proc.returncode == 0
        except Exception:
            gh_auth_ok = False

    repo_states: dict[str, Any] = {}
    for rname in COMPANION_REPOS:
        rpath = ROOT if rname == "agi-site" else (WORKSPACE_OWNER_DIR / rname)
        state = _sync_mounted_repo(rpath, allow_network=allow_network)
        if not state["mounted"] and allow_network and gh_auth_ok:
            rem_sha = _probe_remote_repo_head(f"f-tiger/{rname}", allow_network=allow_network)
            if rem_sha is not None:
                try:
                    WORKSPACE_OWNER_DIR.mkdir(parents=True, exist_ok=True)
                    cl = subprocess.run(
                        ["gh", "repo", "clone", f"f-tiger/{rname}", str(rpath), "--", "--depth=50"],
                        capture_output=True,
                        timeout=45,
                        check=False,
                    )
                    if cl.returncode == 0 and (rpath / ".git").exists():
                        state = _sync_mounted_repo(rpath, allow_network=False)
                        state["auto_cloned"] = True
                except Exception:
                    pass
            if not state["mounted"]:
                state["remote_gh_api_head_sha"] = rem_sha
                state["remote_reachable"] = rem_sha is not None
        elif not state["mounted"] and rname in ("evolutionary-furnace", "siteready-cloud-private"):
            rem_sha = _probe_remote_repo_head(f"f-tiger/{rname}", allow_network=allow_network)
            state["remote_gh_api_head_sha"] = rem_sha
            state["remote_reachable"] = rem_sha is not None
        repo_states[rname] = state

    private_ok = any(
        bool(repo_states.get(priv, {}).get("mounted")) or bool(repo_states.get(priv, {}).get("remote_reachable"))
        for priv in ("evolutionary-furnace", "siteready-cloud-private")
    )
    project_scope_ok = True if not allow_network else private_ok

    furnace_meta = furnace_v3.load_latest_furnace_runtime(
        force_offline=not allow_network,
        force_reload=True,
    )

    charter_path = ROOT / "data" / "opc-moss-charter.json"
    charter_id = None
    moss_mode = None
    if charter_path.is_file():
        try:
            ch = json.loads(charter_path.read_text(encoding="utf-8"))
            charter_id = ch.get("charter_id")
            moss_mode = ch.get("mode") or ch.get("moss_governance_mode")
        except Exception:
            pass

    prompt_rel = ROLE_TO_PROMPT[role]
    prompt_abs = str((ROOT / prompt_rel).resolve())
    agents_abs = str((ROOT / "AGENTS.md").resolve())
    gate_abs = str((ROOT / "data" / "opc-wakeup-gate.json").resolve())

    manifest: dict[str, Any] = {
        "ok": True,
        "bootstrapped_at_utc": now_iso,
        "bootstrap_protocol": "EVERGREEN_VERSION_AGNOSTIC_LATEST_MAIN",
        "role": role,
        "gh_auth_ok": gh_auth_ok,
        "project_scope_ok": project_scope_ok,
        "active_charter_id": charter_id,
        "moss_governance_mode": moss_mode,
        "furnace_runtime": furnace_meta,
        "repositories": repo_states,
        "mandatory_next_read": {
            "agents_rules_path": agents_abs,
            "authoritative_role_prompt_path": prompt_abs,
            "charter_path": str(charter_path.resolve()),
            "wakeup_gate_path": gate_abs,
            "instruction": (
                f"Re-read freshly synced {agents_abs} and {prompt_abs} from disk NOW; "
                "they supersede any older V* version string stored in the Scheduled Tasks trigger UI."
            ),
        },
    }
    if not project_scope_ok:
        manifest["project_scope_warning"] = (
            "STANDALONE_CONVERSATION_OUTSIDE_PROJECT: Private companion repos returned HTTP 403, meaning this "
            "conversation is NOT attached to Project 'f-tiger/agi-site' (<project_resources>) and `git push` will "
            "fail with HTTP 403. Recreate scheduled triggers inside Project 'f-tiger/agi-site' with "
            "`resume_current_conversation=true` (or move this conversation via `move_conversation_to_project`)."
        )
    if check_gate:
        manifest["step0_execution_permit"] = evaluate_step0_execution_permit(role, now_utc=ref_now)
    return manifest


def selftest() -> int:
    for r in ROLE_TO_PROMPT:
        manifest = bootstrap_role(r, allow_network=False)
        assert manifest["ok"] is True and manifest["role"] == r
        assert Path(manifest["mandatory_next_read"]["authoritative_role_prompt_path"]).is_file(), manifest
        assert manifest["furnace_runtime"]["source_mode"] == "embedded_v4_fallback"

    # Verify Pre-Truth Barrier blocks legacy Sunday 03:00 CST (Saturday 19:00 UTC) trigger when GA4 is 14.75h old
    sat_1900 = dt.datetime(2026, 12, 26, 19, 0, tzinfo=dt.timezone.utc)
    stale_permit = evaluate_step0_execution_permit(
        "opc-ic",
        now_utc=sat_1900,
        ga4_truth={"generated_at": "2026-12-26T04:15:00Z"},
        watchdog={"severity": "GREEN"},
        wakeup_gate={"action_mode": "MODE_FULL_SURGERY", "permitted_chambers": ["opc-rainmaker", "opc-ic", "opc-moss", "opc-cro"]},
        house_lock={"roles": {}},
    )
    assert stale_permit["permit"] is False and stale_permit["barrier"] == "PRE_TRUTH_BARRIER", stale_permit

    # Verify Causal Order Barrier blocks opc-ic running before opc-rainmaker even when GA4 is fresh
    sun_1400 = dt.datetime(2026, 12, 27, 14, 0, tzinfo=dt.timezone.utc)
    inv_permit = evaluate_step0_execution_permit(
        "opc-ic",
        now_utc=sun_1400,
        ga4_truth={"generated_at": "2026-12-27T04:15:00Z"},
        watchdog={"severity": "GREEN"},
        wakeup_gate={"action_mode": "MODE_FULL_SURGERY", "permitted_chambers": ["opc-rainmaker", "opc-ic", "opc-moss", "opc-cro"]},
        house_lock={"roles": {}},
    )
    assert inv_permit["permit"] is False and inv_permit["barrier"] == "CAUSAL_ORDER_BARRIER", inv_permit

    # Once opc-rainmaker completes, opc-ic is permitted
    ok_permit = evaluate_step0_execution_permit(
        "opc-ic",
        now_utc=sun_1400,
        ga4_truth={"generated_at": "2026-12-27T04:15:00Z"},
        watchdog={"severity": "GREEN"},
        wakeup_gate={"action_mode": "MODE_FULL_SURGERY", "permitted_chambers": ["opc-rainmaker", "opc-ic", "opc-moss", "opc-cro"]},
        house_lock={"roles": {"opc-rainmaker": {"last_completed_date_utc": "2026-12-27"}}},
    )
    assert ok_permit["permit"] is True, ok_permit

    # MODE_FAST_HOLD_NOOP cleanly instructs <5s fast exit
    noop_permit = evaluate_step0_execution_permit(
        "opc-cro",
        now_utc=dt.datetime(2026, 12, 28, 23, 0, tzinfo=dt.timezone.utc),
        ga4_truth={"generated_at": "2026-12-28T04:15:00Z"},
        watchdog={"severity": "GREEN"},
        wakeup_gate={"action_mode": "MODE_FAST_HOLD_NOOP", "permitted_chambers": []},
        house_lock={"roles": {}},
    )
    assert noop_permit["permit"] is False and noop_permit["fast_exit_noop"] is True, noop_permit

    print("ok: opc_bootstrap_latest selftest passed across all 4 roles + Pre-Truth, Causal Order & Fast-Hold barriers")
    return 0


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="Evergreen Version-Agnostic Bootstrap for OPC Scheduled Roles.")
    parser.add_argument("--role", choices=sorted(ROLE_TO_PROMPT.keys()), default="opc-moss")
    parser.add_argument("--no-network", action="store_true", help="Skip network git fetch / gh api calls.")
    parser.add_argument("--check-gate", action="store_true", help="Include Step-0 causal & split-brain wakeup permit check.")
    parser.add_argument("--ack-complete", action="store_true", help="Record role completion for current UTC cycle.")
    parser.add_argument("--note", default="", help="Optional completion note for --ack-complete.")
    parser.add_argument("--selftest", action="store_true", help="Run offline deterministic unit tests.")
    args = parser.parse_args(list(argv))

    if args.selftest:
        return selftest()

    if args.ack_complete:
        lock_doc = ack_house_completion(args.role, note=args.note)
        print(json.dumps({"ok": True, "acked_role": args.role, "lock": lock_doc["roles"][args.role]}, ensure_ascii=False, indent=2))
        return 0

    manifest = bootstrap_role(args.role, allow_network=not args.no_network, check_gate=args.check_gate)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
