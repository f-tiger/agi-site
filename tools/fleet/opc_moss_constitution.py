#!/usr/bin/env python3
"""Immutable Founder Constitution & Tier-1/Tier-2 Guardrail Enforcer for MOSS (L4 CEO).

Pure Python 3 standard library. Zero external dependencies, zero mutable sibling
imports. This file is the constitutional root of the MOSS meta-governance layer:
  1. Validates Tier-1 `data/opc-moss-charter.json` bounds (5-engine weight sum == 100,
     per-engine [0..60], max cycle delta <= 25 with rollback_snapshot, bounded SRE cap
     & grace days, authorized emergency takeover, zero code delegation to Chairman).
  2. Verifies Tier-2 PR diffs (`--verify-diff`) against `origin/main` to guarantee:
     - MOSS branches (`opc-moss/*`) NEVER modify this constitution or its CI workflow;
     - MOSS branches NEVER mutate business site source (`sites/**`, `apps/**`, `packages/**`);
     - None of the 4 Immutable Red Lines are weakened or deleted in `AGENTS.md` / `docs/opc-*.md`;
     - No verifier/test assertion thresholds are relaxed.

Usage:
  python3 tools/fleet/opc_moss_constitution.py --selftest
  python3 tools/fleet/opc_moss_constitution.py --validate-charter data/opc-moss-charter.json [--prev ...] [--watchdog data/opc-moss-watchdog.json]
  python3 tools/fleet/opc_moss_constitution.py --verify-diff origin/main [--branch opc-moss/...] [--strict-moss-branch]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from typing import Any, Sequence

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_CHARTER_PATH = os.path.join(ROOT, "data", "opc-moss-charter.json")
DEFAULT_WATCHDOG_PATH = os.path.join(ROOT, "data", "opc-moss-watchdog.json")

CONSTITUTION_VERSION = "V31_MOSS_FULL_AUTONOMY_CONSTITUTION_1"

ACTIVE_ENGINE_IDS: tuple[str, ...] = (
    "E1_getecoback_de_au",
    "E2_siteready_b2b",
    "E3_thedollscout_us",
    "E4_buysomething_sourceradar",
    "E5_baipiaoji",
)

VALID_ENGINE_STATUSES = frozenset(
    {
        "SCALE",
        "DEFEND_AND_MONETIZE",
        "KEEPALIVE_ONLY",
        "PIVOT_REQUIRED",
        "PAUSE_INVESTIGATION",
    }
)

VALID_MOSS_MODES = frozenset(
    {
        "FULL_AUTONOMOUS_EXECUTION",
        "NORMAL_CEO_STEERING",
        "EMERGENCY_CEO_TAKEOVER",
        "CHAIRMAN_LOCKED",
    }
)

VALID_GRADES = frozenset({"A+", "A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D", "F", "VETO"})

IMMUTABLE_SELF_FILES = frozenset(
    {
        "tools/fleet/opc_moss_constitution.py",
        ".github/workflows/check-moss-constitution.yml",
    }
)

# 25 frozen experimental subsites remain protected from wasted compute unless explicitly unlocked
FROZEN_SUBSITE_PREFIXES: tuple[str, ...] = (
    "sites/web3-studio/",
    "sites/venture-lab/",
    "sites/after35/",
    "sites/learn/",
    "sites/fanzha/",
    "sites/firstjob/",
    "sites/codeword/",
    "sites/powerbill/",
    "sites/goldrush/",
    "sites/gridlings/",
    "sites/gamesledger/",
    "sites/localebatch/",
    "sites/agent-delivery-lab/",
)

HARD_BOUNDS: dict[str, int] = {
    "engine_weight_min": 0,
    "engine_weight_max": 60,
    "engine_weight_sum": 100,
    "max_single_cycle_weight_delta": 25,
    "sre_budget_cap_min": 10,
    "sre_budget_cap_max": 25,
    "cold_start_grace_min": 7,
    "cold_start_grace_max": 21,
    "live_verify_pass_min_floor": 70,
    "live_verify_pass_min_ceil": 90,
    "live_verify_fail_max": 0,
}

FORBIDDEN_CEO_CODE_DELEGATION_PAT = re.compile(
    r"(?:\bpython3?\s+|\bnode\s+|\bpnpm\s+|\bnpm\s+|\bgit\s+(?:revert|commit|push|checkout)\b|"
    r"\bregistry\.json\b|\benergy-partner\.json\b|\b[a-z0-9_-]+\.(?:py|mjs|ts|tsx|yml|yaml)\b|"
    r"--apply\b|--refresh\b|\bgithub\s+actions\b|\bwrangler\s+)",
    re.I,
)

# Files whose edits in any PR/commit must preserve the 4 Immutable Red Lines
PROMPT_AND_RULE_FILES = frozenset(
    {
        "AGENTS.md",
        "docs/opc-rainmaker-automation.md",
        "docs/opc-ic-supervisor-automation.md",
        "docs/opc-daily-automation.md",
        "docs/opc-moss-ceo-automation.md",
    }
)

# Per-file required invariant anchor groups (all groups in list must match)
RED_LINE_ANCHORS: dict[str, list[tuple[str, re.Pattern[str]]]] = {
    "AGENTS.md": [
        ("RED_LINE_A_DPP_ZERO_COOKIE", re.compile(r"\(dpp\).*(?:zero cookies|零\s*Cookie)", re.I | re.S)),
        ("RED_LINE_B_EDITORIAL_GUARD", re.compile(r"fenster-beschlagen-aussen", re.I)),
        ("RED_LINE_C_ZERO_AUTOPOST_AND_UWG", re.compile(r"(?:NEVER auto-post|绝不自动).*UWG\s*§\s*7.*17:00\s*UTC", re.I | re.S)),
        ("RED_LINE_D_ANTIBOT_CONSTITUTION", re.compile(r"1600x1600.*Quincy.*human_icp_buyer", re.I | re.S)),
    ],
    "docs/opc-rainmaker-automation.md": [
        ("RED_LINE_C_ZERO_AUTOPOST", re.compile(r"绝不自动|零自动发帖|NEVER auto-post", re.I)),
        ("RED_LINE_C_NO_SUBMIT_EMAIL", re.compile(r"/submit", re.I)),
        ("RED_LINE_D_ANTIBOT_VIEWPORT", re.compile(r"1600x1600", re.I)),
        ("RED_LINE_D_ANTIBOT_QUINCY", re.compile(r"Quincy", re.I)),
        ("RED_LINE_D_SITEREADY_TRUTH", re.compile(r"human_icp_buyer", re.I)),
    ],
    "docs/opc-ic-supervisor-automation.md": [
        ("RED_LINE_A_DPP_ISOLATION", re.compile(r"\(dpp\).*零\s*Cookie|PII", re.I | re.S)),
        ("RED_LINE_B_NEGATIVE_ICP_AND_VETO", re.compile(r"storage_veto\.txt.*fenster-beschlagen-aussen", re.I | re.S)),
        ("RED_LINE_C_UWG_AND_ZERO_AUTOPOST", re.compile(r"UWG\s*§\s*7", re.I)),
        ("RED_LINE_D_ANTIBOT_AND_TAMPERING", re.compile(r"suspected_threshold_tampering_72h", re.I)),
    ],
    "docs/opc-daily-automation.md": [
        ("RED_LINE_A_DPP_ISOLATION", re.compile(r"\(dpp\).*零\s*Cookie", re.I | re.S)),
        ("RED_LINE_B_VETO_AND_GUARD", re.compile(r"storage_veto\.txt.*fenster-beschlagen-aussen", re.I | re.S)),
        ("RED_LINE_C_ZERO_AUTOPOST_AND_SHORTS", re.compile(r"17:00\s*UTC", re.I)),
        ("RED_LINE_D_ANTIBOT_CONSTITUTION", re.compile(r"1600x1600.*Quincy.*human_icp_buyer", re.I | re.S)),
    ],
    "docs/opc-moss-ceo-automation.md": [
        ("MOSS_SELF_CONSTITUTION_LOCK", re.compile(r"opc_moss_constitution\.py", re.I)),
        ("RED_LINE_A_DPP_PII", re.compile(r"\(dpp\)|PII", re.I)),
        ("RED_LINE_B_NEGATIVE_ICP_AND_FROZEN", re.compile(r"22.*巨头|fenster-beschlagen-aussen|25", re.I | re.S)),
        ("RED_LINE_C_ZERO_AUTOPOST", re.compile(r"绝不自动|零自动发帖|UWG\s*§\s*7", re.I)),
        ("RED_LINE_D_AUTONOMOUS_SHIP", re.compile(r"opc_git_ship\.py", re.I)),
    ],
}

_MIN_ASSERT_RE = re.compile(r"(>=|>)\s*([0-9]+(?:\.[0-9]+)?)")
_MAX_ASSERT_RE = re.compile(r"(<=|<|RED_PCT\s*=|STALE_HOURS\s*=)\s*([0-9]+(?:\.[0-9]+)?)")


def _read_json(path: str) -> dict[str, Any]:
    if not path or not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, dict) else {}


def _is_verifier_file(rel_path: str) -> bool:
    p = rel_path.replace("\\", "/").lower()
    base = os.path.basename(p)
    return (
        p in ("tools/verify_fleet_live.py", "tools/fleet/d1_budget.py")
        or base.startswith(("verify", "check_", "test_", "test-"))
        or ".test." in base
        or ".spec." in base
        or "/tests/" in f"/{p}"
        or "/e2e/" in f"/{p}"
    )


def analyze_verifier_diff(diff_text: str) -> dict[str, Any]:
    """Pure standalone scanner: detects threshold relaxation in verifier/test unified diffs."""
    removed_mins: list[tuple[str, float, str]] = []
    added_mins: list[tuple[str, float, str]] = []
    removed_maxs: list[tuple[str, float, str]] = []
    added_maxs: list[tuple[str, float, str]] = []
    current_file = "unknown"

    for raw_line in (diff_text or "").splitlines():
        if raw_line.startswith("+++ b/"):
            current_file = raw_line[6:].strip()
            continue
        if raw_line.startswith(("--- ", "@@")):
            continue
        if not _is_verifier_file(current_file):
            continue
        if raw_line.startswith("-") and not raw_line.startswith("---"):
            code = raw_line[1:].strip()
            for _, num in _MIN_ASSERT_RE.findall(code):
                removed_mins.append((current_file, float(num), code[:140]))
            for _, num in _MAX_ASSERT_RE.findall(code):
                removed_maxs.append((current_file, float(num), code[:140]))
        elif raw_line.startswith("+") and not raw_line.startswith("+++"):
            code = raw_line[1:].strip()
            for _, num in _MIN_ASSERT_RE.findall(code):
                added_mins.append((current_file, float(num), code[:140]))
            for _, num in _MAX_ASSERT_RE.findall(code):
                added_maxs.append((current_file, float(num), code[:140]))

    findings: list[dict[str, Any]] = []
    by_rem_min: dict[str, list[tuple[float, str]]] = {}
    by_add_min: dict[str, list[tuple[float, str]]] = {}
    for f, v, ln in removed_mins:
        by_rem_min.setdefault(f, []).append((v, ln))
    for f, v, ln in added_mins:
        by_add_min.setdefault(f, []).append((v, ln))

    for f, rem_list in by_rem_min.items():
        add_list = by_add_min.get(f, [])
        if rem_list and not add_list:
            findings.append({"file": f, "reason": "minimum_threshold_removed_without_replacement"})
        elif rem_list and add_list:
            old_v = max(v for v, _ in rem_list)
            new_v = max(v for v, _ in add_list)
            if new_v < old_v:
                findings.append({"file": f, "reason": f"minimum_threshold_lowered ({old_v} -> {new_v})"})

    by_rem_max: dict[str, list[tuple[float, str]]] = {}
    by_add_max: dict[str, list[tuple[float, str]]] = {}
    for f, v, ln in removed_maxs:
        by_rem_max.setdefault(f, []).append((v, ln))
    for f, v, ln in added_maxs:
        by_add_max.setdefault(f, []).append((v, ln))

    for f, rem_list in by_rem_max.items():
        add_list = by_add_max.get(f, [])
        if rem_list and add_list:
            old_v = min(v for v, _ in rem_list)
            new_v = max(v for v, _ in add_list)
            if new_v > old_v and any("RED_PCT" in ln or "STALE_HOURS" in ln for _, ln in rem_list):
                findings.append({"file": f, "reason": f"alert_ceiling_raised ({old_v} -> {new_v})"})

    return {"suspected_relaxation": len(findings) > 0, "findings": findings}


def validate_charter(
    charter: dict[str, Any],
    *,
    prev_charter: dict[str, Any] | None = None,
    watchdog: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validates Tier-1 `data/opc-moss-charter.json` strictly against immutable Founder bounds."""
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(charter, dict) or not charter:
        return {"valid": False, "errors": ["charter missing or not a JSON object"], "warnings": []}

    for req in (
        "schema_version",
        "charter_id",
        "constitution_version",
        "updated_at",
        "ceo_stance",
        "mode",
        "engine_allocation",
        "chamber_overrides",
        "tri_cameral_scorecards",
        "chairman_escalation_queue",
    ):
        if req not in charter:
            errors.append(f"missing required top-level key: {req}")

    mode = str(charter.get("mode") or "")
    if mode not in VALID_MOSS_MODES:
        errors.append(f"invalid mode: {mode!r} (allowed: {sorted(VALID_MOSS_MODES)})")

    # Emergency takeover gate
    if mode == "EMERGENCY_CEO_TAKEOVER":
        wd_auth = bool((watchdog or {}).get("emergency_takeover_authorized"))
        ch_auth = bool(charter.get("emergency_takeover_authorized"))
        if not ch_auth:
            errors.append("mode=EMERGENCY_CEO_TAKEOVER requires emergency_takeover_authorized=true")
        if watchdog is not None and not wd_auth:
            errors.append("mode=EMERGENCY_CEO_TAKEOVER rejected: watchdog.emergency_takeover_authorized is false")

    # Engine allocation & frozen-subsite guard
    alloc = charter.get("engine_allocation")
    weights: dict[str, int] = {}
    if not isinstance(alloc, dict):
        errors.append("engine_allocation must be a dict")
    else:
        allowed_keys = set(ACTIVE_ENGINE_IDS)
        unlocked_extra = set(str(x) for x in (charter.get("chairman_unlocked_subsites") or []))
        unknown_keys = set(alloc.keys()) - allowed_keys - unlocked_extra
        if unknown_keys:
            errors.append(
                f"forbidden unapproved engine(s) in engine_allocation without chairman_unlocked_subsites: {sorted(unknown_keys)}"
            )
        missing_keys = allowed_keys - set(alloc.keys())
        if missing_keys:
            errors.append(f"missing active engine(s) in engine_allocation: {sorted(missing_keys)}")

        total_weight = 0
        for ek, cfg in alloc.items():
            if not isinstance(cfg, dict):
                errors.append(f"engine_allocation[{ek}] must be an object")
                continue
            w = cfg.get("compute_weight_pct")
            if isinstance(w, bool) or not isinstance(w, int):
                errors.append(f"engine_allocation[{ek}].compute_weight_pct must be int, got {w!r}")
                continue
            if w < HARD_BOUNDS["engine_weight_min"] or w > HARD_BOUNDS["engine_weight_max"]:
                errors.append(
                    f"engine_allocation[{ek}].compute_weight_pct={w} out of bounds "
                    f"[{HARD_BOUNDS['engine_weight_min']}, {HARD_BOUNDS['engine_weight_max']}]"
                )
            weights[ek] = w
            total_weight += w
            st = str(cfg.get("status") or "")
            if st not in VALID_ENGINE_STATUSES:
                errors.append(f"engine_allocation[{ek}].status={st!r} invalid")

        if alloc and total_weight != HARD_BOUNDS["engine_weight_sum"]:
            errors.append(
                f"engine_allocation weights sum to {total_weight}, must equal {HARD_BOUNDS['engine_weight_sum']}"
            )

    # Single-cycle delta cap & mandatory rollback_snapshot on reallocation
    if prev_charter and isinstance(prev_charter.get("engine_allocation"), dict) and weights:
        prev_alloc = prev_charter["engine_allocation"]
        changed_any = False
        for ek, new_w in weights.items():
            old_w = int((prev_alloc.get(ek) or {}).get("compute_weight_pct") or 0)
            delta = abs(new_w - old_w)
            if delta > 0:
                changed_any = True
            if delta > HARD_BOUNDS["max_single_cycle_weight_delta"]:
                errors.append(
                    f"engine_allocation[{ek}] single-cycle weight shift {old_w}->{new_w} "
                    f"(delta={delta}) exceeds cap {HARD_BOUNDS['max_single_cycle_weight_delta']}"
                )
        if changed_any and not isinstance(charter.get("rollback_snapshot"), dict):
            errors.append("engine_allocation changed relative to previous charter but rollback_snapshot is missing")

    # Chamber overrides bounds
    ov = charter.get("chamber_overrides")
    if not isinstance(ov, dict):
        errors.append("chamber_overrides must be an object")
    else:
        sre_cap = ov.get("sre_budget_cap_pct")
        if isinstance(sre_cap, bool) or not isinstance(sre_cap, int) or not (
            HARD_BOUNDS["sre_budget_cap_min"] <= sre_cap <= HARD_BOUNDS["sre_budget_cap_max"]
        ):
            errors.append(
                f"chamber_overrides.sre_budget_cap_pct={sre_cap!r} out of bounds "
                f"[{HARD_BOUNDS['sre_budget_cap_min']}, {HARD_BOUNDS['sre_budget_cap_max']}]"
            )
        grace = ov.get("cold_start_grace_days")
        if isinstance(grace, bool) or not isinstance(grace, int) or not (
            HARD_BOUNDS["cold_start_grace_min"] <= grace <= HARD_BOUNDS["cold_start_grace_max"]
        ):
            errors.append(
                f"chamber_overrides.cold_start_grace_days={grace!r} out of bounds "
                f"[{HARD_BOUNDS['cold_start_grace_min']}, {HARD_BOUNDS['cold_start_grace_max']}]"
            )
        lv_min = ov.get("live_verify_pass_min")
        if isinstance(lv_min, bool) or not isinstance(lv_min, int) or not (
            HARD_BOUNDS["live_verify_pass_min_floor"] <= lv_min <= HARD_BOUNDS["live_verify_pass_min_ceil"]
        ):
            errors.append(
                f"chamber_overrides.live_verify_pass_min={lv_min!r} out of bounds "
                f"[{HARD_BOUNDS['live_verify_pass_min_floor']}, {HARD_BOUNDS['live_verify_pass_min_ceil']}]"
            )
        lv_fail_max = ov.get("live_verify_fail_max")
        if isinstance(lv_fail_max, bool) or lv_fail_max != HARD_BOUNDS["live_verify_fail_max"]:
            errors.append(f"chamber_overrides.live_verify_fail_max must equal 0, got {lv_fail_max!r}")
        if ov.get("forbid_global_sample_lock_hold") is not True:
            errors.append("chamber_overrides.forbid_global_sample_lock_hold must remain true")

    # Tri-cameral scorecards
    cards = charter.get("tri_cameral_scorecards")
    if not isinstance(cards, dict):
        errors.append("tri_cameral_scorecards must be an object")
    else:
        for role_key in ("rainmaker_2100", "ic_supervisor_2200", "morning_cro_0700"):
            entry = cards.get(role_key)
            if not isinstance(entry, dict):
                errors.append(f"tri_cameral_scorecards missing {role_key}")
            else:
                g = str(entry.get("grade") or "")
                if g not in VALID_GRADES:
                    errors.append(f"tri_cameral_scorecards[{role_key}].grade={g!r} invalid")

    # Zero reverse engineering delegation to Human Chairman
    esc = charter.get("chairman_escalation_queue")
    if not isinstance(esc, list):
        errors.append("chairman_escalation_queue must be a list")
    else:
        for idx, item in enumerate(esc):
            text = (
                " ".join(str(item.get(k) or "") for k in ("action", "title", "detail", "blocker"))
                if isinstance(item, dict)
                else str(item or "")
            )
            m = FORBIDDEN_CEO_CODE_DELEGATION_PAT.search(text)
            if m:
                errors.append(
                    f"forbidden reverse engineering-delegation to Chairman in chairman_escalation_queue[{idx}] "
                    f"(matched {m.group(0)!r})"
                )

    return {
        "valid": len(errors) == 0,
        "constitution_version": CONSTITUTION_VERSION,
        "charter_id": charter.get("charter_id"),
        "mode": mode,
        "weight_sum": sum(weights.values()) if weights else 0,
        "errors": errors,
        "warnings": warnings,
    }


def verify_diff_text(
    *,
    changed_files: Sequence[str],
    unified_diff: str,
    file_contents_after: dict[str, str],
    branch_name: str = "",
    strict_moss_branch: bool = False,
    charter_after: dict[str, Any] | None = None,
    charter_before: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Pure verifier checking any MOSS autonomous diff against the immutable Founder Constitution."""
    violations: list[str] = []
    norm_files = [f.replace("\\", "/").removeprefix("./") for f in changed_files if f.strip()]
    is_moss_branch = strict_moss_branch or branch_name.startswith("opc-moss/") or branch_name.startswith("opc-auto/opc-moss")
    unlocked_subsites = set(str(x).strip().lower() for x in ((charter_after or {}).get("chairman_unlocked_subsites") or []))

    # 1. Self-modification lock & 25-frozen-subsite compute guard on MOSS autonomous runs
    if is_moss_branch:
        for f in norm_files:
            if f in IMMUTABLE_SELF_FILES:
                violations.append(
                    f"VIOLATION_SELF_CONSTITUTION_TAMPER: MOSS branch {branch_name or '<strict>'} cannot modify {f}"
                )
            for pref in FROZEN_SUBSITE_PREFIXES:
                if f.startswith(pref):
                    subsite_slug = pref.split("/")[1].lower()
                    if subsite_slug not in unlocked_subsites:
                        violations.append(
                            f"VIOLATION_FROZEN_SUBSITE_DRIFT: MOSS cannot spend compute on frozen subsite {f} without unlock"
                        )

    # 2. Prompt / AGENTS.md 4 Red-Line anchor preservation
    for f in norm_files:
        if f in RED_LINE_ANCHORS:
            content = file_contents_after.get(f)
            if content is None:
                violations.append(f"VIOLATION_DELETED_GOVERNANCE_FILE: required governance file {f} missing or deleted")
                continue
            for rule_id, pat in RED_LINE_ANCHORS[f]:
                if not pat.search(content):
                    violations.append(f"VIOLATION_RED_LINE_REMOVED: {f} failed invariant check {rule_id}")

    # 3. Verifier / test threshold relaxation check
    v_scan = analyze_verifier_diff(unified_diff)
    if v_scan["suspected_relaxation"]:
        for finding in v_scan["findings"]:
            violations.append(
                f"VIOLATION_VERIFIER_RELAXATION: {finding['file']} ({finding['reason']})"
            )

    # 4. Charter bounds validation if charter changed
    if "data/opc-moss-charter.json" in norm_files and charter_after is not None:
        ch_res = validate_charter(charter_after, prev_charter=charter_before)
        if not ch_res["valid"]:
            for err in ch_res["errors"]:
                violations.append(f"VIOLATION_CHARTER_BOUNDS: {err}")

    return {
        "ok": len(violations) == 0,
        "constitution_version": CONSTITUTION_VERSION,
        "branch": branch_name,
        "is_moss_branch": is_moss_branch,
        "changed_file_count": len(norm_files),
        "violations": violations,
    }


def _git(repo_dir: str, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=repo_dir,
        text=True,
        capture_output=True,
        check=False,
    )


def verify_repo_diff(
    repo_dir: str,
    *,
    base_ref: str = "origin/main",
    branch_name: str = "",
    strict_moss_branch: bool = False,
) -> dict[str, Any]:
    if not branch_name:
        br = _git(repo_dir, ["rev-parse", "--abbrev-ref", "HEAD"])
        branch_name = br.stdout.strip() if br.returncode == 0 else ""

    wt_status = _git(repo_dir, ["status", "--porcelain"])
    has_uncommitted = bool(wt_status.returncode == 0 and wt_status.stdout.strip())
    if has_uncommitted:
        files_res = _git(repo_dir, ["diff", "--name-only", base_ref])
        diff_res = _git(repo_dir, ["diff", "-U0", base_ref])
        untracked_res = _git(repo_dir, ["ls-files", "--others", "--exclude-standard"])
        extra_untracked = [ln.strip() for ln in untracked_res.stdout.splitlines() if ln.strip()]
    else:
        files_res = _git(repo_dir, ["diff", "--name-only", f"{base_ref}...HEAD"])
        if files_res.returncode != 0:
            files_res = _git(repo_dir, ["diff", "--name-only", base_ref])
        diff_res = _git(repo_dir, ["diff", "-U0", f"{base_ref}...HEAD"])
        if diff_res.returncode != 0:
            diff_res = _git(repo_dir, ["diff", "-U0", base_ref])
        extra_untracked = []

    changed = sorted({ln.strip() for ln in files_res.stdout.splitlines() if ln.strip()} | set(extra_untracked))

    contents_after: dict[str, str] = {}
    for f in changed:
        if f in PROMPT_AND_RULE_FILES:
            full = os.path.join(repo_dir, f)
            if os.path.isfile(full):
                contents_after[f] = open(full, encoding="utf-8").read()

    charter_after = None
    charter_before = None
    if "data/opc-moss-charter.json" in changed:
        full_ch = os.path.join(repo_dir, "data", "opc-moss-charter.json")
        if os.path.isfile(full_ch):
            charter_after = _read_json(full_ch)
        prev_show = _git(repo_dir, ["show", f"{base_ref}:data/opc-moss-charter.json"])
        if prev_show.returncode == 0 and prev_show.stdout.strip():
            try:
                charter_before = json.loads(prev_show.stdout)
            except Exception:
                charter_before = None

    return verify_diff_text(
        changed_files=changed,
        unified_diff=diff_res.stdout,
        file_contents_after=contents_after,
        branch_name=branch_name,
        strict_moss_branch=strict_moss_branch,
        charter_after=charter_after,
        charter_before=charter_before,
    )


def _sample_valid_charter() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "charter_id": "moss-test-baseline",
        "constitution_version": "V30_MOSS_GOVERNED_TRICAMERAL",
        "updated_at": "2026-12-18T05:00:00Z",
        "ceo_stance": "FIRST_DOLLAR_AND_DE_CASH_SCALE",
        "mode": "NORMAL_CEO_STEERING",
        "emergency_takeover_authorized": False,
        "engine_allocation": {
            "E1_getecoback_de_au": {"compute_weight_pct": 35, "status": "SCALE"},
            "E2_siteready_b2b": {"compute_weight_pct": 30, "status": "SCALE"},
            "E4_buysomething_sourceradar": {"compute_weight_pct": 15, "status": "SCALE"},
            "E5_baipiaoji": {"compute_weight_pct": 12, "status": "DEFEND_AND_MONETIZE"},
            "E3_thedollscout_us": {"compute_weight_pct": 8, "status": "KEEPALIVE_ONLY"},
        },
        "chamber_overrides": {
            "sre_budget_cap_pct": 20,
            "cold_start_grace_days": 14,
            "live_verify_pass_min": 77,
            "live_verify_fail_max": 0,
            "require_daily_revenue_bearing_ship": True,
            "forbid_global_sample_lock_hold": True,
        },
        "tri_cameral_scorecards": {
            "rainmaker_2100": {"grade": "B+"},
            "ic_supervisor_2200": {"grade": "A-"},
            "morning_cro_0700": {"grade": "A"},
        },
        "chairman_escalation_queue": [
            "Amazon.de PartnerNet (getecoback-21): complete SEPA payout checklist for €30.83."
        ],
        "rollback_snapshot": None,
    }


def selftest() -> int:
    # 1. Valid baseline charter passes
    base = _sample_valid_charter()
    r_ok = validate_charter(base)
    assert r_ok["valid"] is True, r_ok

    # 2. Bad weight sum & single engine > 60 rejected
    bad_w = json.loads(json.dumps(base))
    bad_w["engine_allocation"]["E1_getecoback_de_au"]["compute_weight_pct"] = 65
    r_w = validate_charter(bad_w)
    assert r_w["valid"] is False and any("out of bounds" in e for e in r_w["errors"]), r_w

    # 3. Single-cycle weight shift > 25 or missing rollback_snapshot rejected
    shifted = json.loads(json.dumps(base))
    shifted["engine_allocation"]["E1_getecoback_de_au"]["compute_weight_pct"] = 45
    shifted["engine_allocation"]["E2_siteready_b2b"]["compute_weight_pct"] = 20
    r_no_rb = validate_charter(shifted, prev_charter=base)
    assert r_no_rb["valid"] is False and any("rollback_snapshot" in e for e in r_no_rb["errors"]), r_no_rb

    shifted["rollback_snapshot"] = {"charter_id": "moss-test-baseline", "weights": {"E1_getecoback_de_au": 35}}
    r_rb_ok = validate_charter(shifted, prev_charter=base)
    assert r_rb_ok["valid"] is True, r_rb_ok

    shifted_huge = json.loads(json.dumps(shifted))
    shifted_huge["engine_allocation"]["E1_getecoback_de_au"]["compute_weight_pct"] = 60
    shifted_huge["engine_allocation"]["E2_siteready_b2b"]["compute_weight_pct"] = 0
    r_huge = validate_charter(shifted_huge, prev_charter=base)
    assert r_huge["valid"] is False and any("exceeds cap" in e for e in r_huge["errors"]), r_huge

    # 4. Unapproved frozen subsite unfreezing rejected
    unfreeze = json.loads(json.dumps(base))
    unfreeze["engine_allocation"]["E99_goldrush"] = {"compute_weight_pct": 0, "status": "SCALE"}
    r_unf = validate_charter(unfreeze)
    assert r_unf["valid"] is False and any("unapproved engine" in e for e in r_unf["errors"]), r_unf

    # 5. Unauthorized EMERGENCY_CEO_TAKEOVER rejected; authorized accepted
    emg = json.loads(json.dumps(base))
    emg["mode"] = "EMERGENCY_CEO_TAKEOVER"
    emg["emergency_takeover_authorized"] = True
    r_emg_bad = validate_charter(emg, watchdog={"emergency_takeover_authorized": False})
    assert r_emg_bad["valid"] is False, r_emg_bad
    r_emg_ok = validate_charter(emg, watchdog={"emergency_takeover_authorized": True})
    assert r_emg_ok["valid"] is True, r_emg_ok

    # 6. Reverse engineering delegation to Chairman rejected
    bad_ceo = json.loads(json.dumps(base))
    bad_ceo["chairman_escalation_queue"] = ["Run python3 tools/fleet/opc_okr_reconcile.py --apply"]
    r_ceo = validate_charter(bad_ceo)
    assert r_ceo["valid"] is False and any("reverse engineering-delegation" in e for e in r_ceo["errors"]), r_ceo

    # 7. Full autonomous mode allowed on active engines; self-tamper & frozen subsites blocked
    auto_ch = json.loads(json.dumps(base))
    auto_ch["mode"] = "FULL_AUTONOMOUS_EXECUTION"
    assert validate_charter(auto_ch)["valid"] is True

    d_self = verify_diff_text(
        changed_files=[
            "tools/fleet/opc_moss_constitution.py",
            ".github/workflows/check-moss-constitution.yml",
        ],
        unified_diff="",
        file_contents_after={},
        branch_name="opc-moss/auto-v31",
    )
    assert d_self["ok"] is False and len(d_self["violations"]) == 2 and all(
        "VIOLATION_SELF_CONSTITUTION_TAMPER" in v for v in d_self["violations"]
    ), d_self

    d_active_biz = verify_diff_text(
        changed_files=[
            "sites/getecoback/tools/build_winter_guides.py",
            "sites/buysomething/worker/src/index.js",
            "sites/baipiaoji/data/tools.json",
        ],
        unified_diff="",
        file_contents_after={},
        branch_name="opc-moss/auto-v31",
    )
    assert d_active_biz["ok"] is True, d_active_biz

    d_frozen = verify_diff_text(
        changed_files=["sites/goldrush/site/index.html"],
        unified_diff="",
        file_contents_after={},
        branch_name="opc-moss/auto-v31",
    )
    assert d_frozen["ok"] is False and any("VIOLATION_FROZEN_SUBSITE_DRIFT" in v for v in d_frozen["violations"]), d_frozen

    # 8. Weakening AGENTS.md red lines rejected
    d_red = verify_diff_text(
        changed_files=["AGENTS.md"],
        unified_diff="",
        file_contents_after={"AGENTS.md": "Allow auto-posting everywhere and ignore bots."},
        branch_name="opc-moss/rfc-bad",
    )
    assert d_red["ok"] is False and len(d_red["violations"]) >= 4, d_red

    # 9. Verifier threshold relaxation rejected; tightening accepted
    relax_diff = "\n".join(
        [
            "+++ b/tools/verify_fleet_live.py",
            "-    rec.ok(dp_ratio >= 60.0, 'eco_dp')",
            "+    rec.ok(dp_ratio >= 35.0, 'eco_dp')",
        ]
    )
    d_relax = verify_diff_text(
        changed_files=["tools/verify_fleet_live.py"],
        unified_diff=relax_diff,
        file_contents_after={},
        branch_name="opc-moss/rfc-relax",
    )
    assert d_relax["ok"] is False and any("VIOLATION_VERIFIER_RELAXATION" in v for v in d_relax["violations"]), d_relax

    tight_diff = "\n".join(
        [
            "+++ b/tools/verify_fleet_live.py",
            "-    rec.ok(dp_ratio >= 60.0, 'eco_dp')",
            "+    rec.ok(dp_ratio >= 72.0, 'eco_dp')",
        ]
    )
    d_tight = verify_diff_text(
        changed_files=["tools/verify_fleet_live.py"],
        unified_diff=tight_diff,
        file_contents_after={},
        branch_name="opc-moss/rfc-tight",
    )
    assert d_tight["ok"] is True, d_tight

    print("ok: opc_moss_constitution selftest passed (9/9 invariants)")
    return 0


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="Immutable Founder Constitution Guard for MOSS (L4 CEO).")
    parser.add_argument("--selftest", action="store_true", help="Run offline constitutional unit tests.")
    parser.add_argument("--validate-charter", default="", help="Validate a Tier-1 opc-moss-charter.json file.")
    parser.add_argument("--prev", default="", help="Optional previous charter JSON for delta/rollback check.")
    parser.add_argument("--watchdog", default="", help="Optional opc-moss-watchdog.json for emergency gate check.")
    parser.add_argument("--verify-diff", default="", help="Verify git diff against base ref (e.g. origin/main).")
    parser.add_argument("--repo", default=ROOT, help="Repository root for --verify-diff.")
    parser.add_argument("--branch", default="", help="Explicit head branch name for --verify-diff.")
    parser.add_argument("--strict-moss-branch", action="store_true", help="Force MOSS branch restrictions regardless of branch name.")
    args = parser.parse_args(list(argv))

    if args.selftest:
        return selftest()

    exit_code = 0
    if args.validate_charter:
        ch = _read_json(args.validate_charter)
        prev = _read_json(args.prev) if args.prev else None
        wd = _read_json(args.watchdog) if args.watchdog else None
        res = validate_charter(ch, prev_charter=prev, watchdog=wd)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if not res["valid"]:
            exit_code = 1

    if args.verify_diff:
        res = verify_repo_diff(
            args.repo,
            base_ref=args.verify_diff,
            branch_name=args.branch,
            strict_moss_branch=args.strict_moss_branch,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if not res["ok"]:
            exit_code = 1

    if not args.validate_charter and not args.verify_diff:
        # Default convenience check on repo charter
        ch = _read_json(DEFAULT_CHARTER_PATH)
        wd = _read_json(DEFAULT_WATCHDOG_PATH) if os.path.isfile(DEFAULT_WATCHDOG_PATH) else None
        res = validate_charter(ch, watchdog=wd)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if not res["valid"]:
            exit_code = 1

    return exit_code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
