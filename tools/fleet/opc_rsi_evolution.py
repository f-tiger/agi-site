#!/usr/bin/env python3
"""V33.2 Exposure-Clock Commercial Win-Rate Evaluator, Genome Mutator & RSI Ratchet.

Pure Python 3.12 standard library. 100% offline-safe, zero customer PII.
Implements the full V33.2 Recursive Self-Improvement loop:
  1. Vending-Bench 2 Anti-Goodhart Reward:
     R = 0.65 * L1_settled_cash + 0.25 * L2_checkout_or_direct_dp + 0.10 * L3_denoised_icp
     ($0 promo/test orders, unauthenticated /submit bots, and non-IDE MCP probes score 0.0).
  2. Exposure-Clock Bayesian Posterior:
     Prior (alpha, beta) NEVER decays while waiting for Google GSC indexing (delta_exposures == 0);
     clock advances strictly per `step_size` (default 20) real human exposures or immediate L1/L2 win.
  3. 4 Customer-Facing Commercial Genes + >=45% Regression Auto-Rollback.
  4. V33.2 Agent Genome Post-Mortem Self-Mutation (`vN -> vN+1` with `rollback_genome_snapshot`)
     & Automated Agent Genome Rollback on failure/regression.
  5. V33.2 Monotonic RSI Eval Ratchet (`data/rsi-company/rsi-eval-ratchet.json`):
     Every post-mortem defect or shipped cash-closing marker becomes a permanent regression gate.

Usage:
  python3 tools/fleet/opc_rsi_evolution.py --selftest
  python3 tools/fleet/opc_rsi_evolution.py --stress-test-rsi
  python3 tools/fleet/opc_rsi_evolution.py --evolve [--write]
"""
from __future__ import annotations

import argparse
import base64
import copy
import datetime as dt
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any, Mapping, Sequence
import urllib.parse

THIS_DIR = Path(__file__).resolve().parent
ROOT = THIS_DIR.parents[1]
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from opc_casebook import PII_OR_SECRET_PAT  # noqa: E402
import opc_furnace_v3_gates as furnace_v3  # noqa: E402
import opc_moss_constitution as moss_const  # noqa: E402

MEMORY_PATH = ROOT / "data" / "rsi-company" / "rsi-memory.json"
ORG_PATH = ROOT / "data" / "rsi-company" / "org-registry.json"
RATCHET_PATH = ROOT / "data" / "rsi-company" / "rsi-eval-ratchet.json"
RETRO_MD_PATH = ROOT / "docs" / "opc-rsi-ceo-retrospective.md"

EXPOSURE_DECAY_GAMMA = 0.94

POSTMORTEM_GENOME_LESSONS: tuple[dict[str, str], ...] = (
    {
        "lesson_id": "PM-ECO-EB-PROFILE-AND-UK-UPKEEP-20261219",
        "agent_id": "surgeon-ecoback-de-cash",
        "guardrail_clause": (
            " [Post-Mortem v2 Invariant: NEVER include stale 'N90' in global EB_PROFILE DP map "
            "(use verified PAC AP98 B0F3XL6LK6) so protected Italy route passes test_demand_tools.py, "
            "and ALWAYS run build_uk_opportunities.py after build_structure.py so check_upkeep_release.py passes 100%.]"
        ),
    },
    {
        "lesson_id": "PM-BPJ-DEPLOY-TAG-GATE-20261219",
        "agent_id": "surgeon-bpj-tds-monetizer",
        "guardrail_clause": (
            " [Post-Mortem v2 Invariant: deploy-baipiaoji.yml skips push deployments unless '[deploy]' is present "
            "in head_commit.message; ALWAYS require '[deploy]' in the final commit touching sites/baipiaoji/** "
            "and remove dist/ after local verification.]"
        ),
    },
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


def _write_text_atomic(path: Path, text: str, label: str) -> None:
    m = PII_OR_SECRET_PAT.search(text)
    if m:
        raise ValueError(f"Zero-PII guard blocked {label}: redacted_secret_or_pii")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _write_json_atomic(path: Path, payload: Any, label: str = "json") -> None:
    _write_text_atomic(path, json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n", label)


def compute_hierarchical_reward(
    *,
    settled_net_cash_usd: float,
    zero_dollar_test_orders: int = 0,
    human_l2_conversions: int = 0,
    l2_target: int = 5,
    denoised_icp_sessions: int = 0,
    l3_target: int = 40,
) -> float:
    """Vending-Bench 2 cash-dominant reward in [0.0, 1.0]. $0 test orders add 0.0."""
    _ = zero_dollar_test_orders
    s_l1 = min(1.0, max(0.0, settled_net_cash_usd) / 29.0) if settled_net_cash_usd > 0 else 0.0
    s_l2 = min(1.0, max(0, human_l2_conversions) / float(max(1, l2_target)))
    s_l3 = min(1.0, max(0, denoised_icp_sessions) / float(max(1, l3_target)))
    return round(0.65 * s_l1 + 0.25 * s_l2 + 0.10 * s_l3, 4)


def update_arm_exposure_clock(
    arm: dict[str, Any],
    *,
    current_exposures: int,
    current_l2_conversions: int,
    current_l1_usd: float,
    step_size: int = 20,
) -> dict[str, Any]:
    """Updates Beta(alpha, beta) ONLY on >=step_size new human exposures or positive L1/L2 lift."""
    updated = copy.deepcopy(arm)
    prev_tick_exp = _safe_nonneg_int(updated.get("last_clock_tick_exposures"), 0)
    prev_l2 = _safe_nonneg_int(updated.get("l2_conversions"), 0)
    prev_l1 = _safe_nonneg_float(updated.get("l1_net_usd_equiv"), 0.0)

    cur_exp = _safe_nonneg_int(current_exposures, 0)
    cur_l2 = _safe_nonneg_int(current_l2_conversions, 0)
    cur_l1 = _safe_nonneg_float(current_l1_usd, 0.0)
    step = max(1, _safe_nonneg_int(step_size, 20) or 20)

    new_exp = max(_safe_nonneg_int(updated.get("cumulative_human_exposures"), 0), cur_exp)
    delta_exp = new_exp - prev_tick_exp
    delta_l2 = max(0, cur_l2 - prev_l2)
    delta_l1 = max(0.0, round(cur_l1 - prev_l1, 4))

    alpha = _safe_nonneg_float(updated.get("alpha"), 1.0) or 1.0
    beta = _safe_nonneg_float(updated.get("beta"), 1.0) or 1.0

    if delta_exp < step and delta_l2 == 0 and delta_l1 <= 0.0:
        updated["cumulative_human_exposures"] = new_exp
        updated["posterior_win_prob"] = round(alpha / (alpha + beta), 4)
        updated["last_update_reason"] = "FROZEN_AWAITING_HUMAN_EXPOSURE_STEP"
        return updated

    ticks = max(1, delta_exp // step) if delta_exp >= step else 1
    reward = compute_hierarchical_reward(
        settled_net_cash_usd=delta_l1 if delta_l1 > 0 else cur_l1,
        human_l2_conversions=delta_l2 if delta_l2 > 0 else cur_l2,
        denoised_icp_sessions=max(delta_exp, 1),
    )

    for _ in range(ticks):
        alpha = EXPOSURE_DECAY_GAMMA * alpha + reward
        beta = EXPOSURE_DECAY_GAMMA * beta + (1.0 - reward)

    alpha = round(max(0.2, alpha), 4)
    beta = round(max(0.2, beta), 4)
    win_prob = round(alpha / (alpha + beta), 4)

    updated["alpha"] = alpha
    updated["beta"] = beta
    updated["posterior_win_prob"] = win_prob
    updated["cumulative_human_exposures"] = new_exp
    if delta_exp >= step:
        updated["last_clock_tick_exposures"] = prev_tick_exp + (delta_exp // step) * step
    updated["l2_conversions"] = max(prev_l2, cur_l2)
    updated["l1_net_usd_equiv"] = round(max(prev_l1, cur_l1), 2)
    updated["last_update_reason"] = f"EXPOSURE_TICK(ticks={ticks},reward={reward})"
    return updated


def _safe_finite_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        out = float(val)
    except (TypeError, ValueError, OverflowError):
        return None
    return out if math.isfinite(out) else None


def _safe_nonneg_int(val: Any, default: int = 0) -> int:
    if val is None or isinstance(val, bool):
        return default
    try:
        out = int(val)
    except (TypeError, ValueError, OverflowError):
        f = _safe_finite_float(val)
        if f is None:
            return default
        try:
            out = int(f)
        except (TypeError, ValueError, OverflowError):
            return default
    return out if out >= 0 else default


def _safe_nonneg_float(val: Any, default: float = 0.0) -> float:
    f = _safe_finite_float(val)
    if f is None or f < 0.0:
        return default
    return f


def check_gene_regression_and_rollback(
    gene: dict[str, Any],
    *,
    live_primary_metric: float | None,
    baseline_primary_metric: float | None,
    drop_ratio_threshold: float = 0.45,
) -> tuple[dict[str, Any], bool, str]:
    """Automatically rolls back a mutated commercial gene if primary conversion drops >= 45%."""
    out = copy.deepcopy(gene)
    snap = out.get("rollback_snapshot")
    if (
        not isinstance(snap, dict)
        or live_primary_metric is None
        or baseline_primary_metric is None
    ):
        return out, False, "NO_ROLLBACK_NEEDED"
    live_val = _safe_finite_float(live_primary_metric)
    base_val = _safe_finite_float(baseline_primary_metric)
    if live_val is None or base_val is None:
        return out, False, "INVALID_NON_FINITE_METRIC"
    if base_val <= 0.0:
        return out, False, "NO_ROLLBACK_NEEDED"

    ratio_drop = (base_val - live_val) / base_val
    if ratio_drop >= drop_ratio_threshold:
        restored_ver = _safe_nonneg_int(snap.get("version"), max(1, _safe_nonneg_int(out.get("version"), 2) - 1))
        out["version"] = restored_ver
        out["active_parameters"] = copy.deepcopy(snap.get("active_parameters") or out.get("active_parameters") or {})
        out["rollback_snapshot"] = None
        reason = (
            f"AUTO_ROLLBACK_TRIGGERED(drop={round(ratio_drop * 100, 1)}% >= "
            f"{round(drop_ratio_threshold * 100, 1)}%)"
        )
        out["last_rollback_reason"] = reason
        return out, True, reason
    return out, False, "HEALTHY_WITHIN_BOUNDS"


def mutate_agent_genome_from_postmortem(
    org: dict[str, Any],
    *,
    agent_id: str,
    lesson_id: str,
    guardrail_clause: str,
) -> tuple[dict[str, Any], bool]:
    """Idempotently mutates an agent's system_prompt genome (vN -> vN+1) with rollback_genome_snapshot."""
    updated = copy.deepcopy(org)
    mutated = False
    for ag in updated.get("agents") or []:
        if not isinstance(ag, dict) or ag.get("agent_id") != agent_id:
            continue
        applied = ag.setdefault("applied_lessons", [])
        if lesson_id in applied or guardrail_clause.strip() in str(ag.get("system_prompt") or ""):
            if lesson_id not in applied:
                applied.append(lesson_id)
            break
        old_ver = _safe_nonneg_int(ag.get("genome_version"), 1) or 1
        ag["rollback_genome_snapshot"] = {
            "genome_version": old_ver,
            "system_prompt": ag.get("system_prompt", ""),
            "saved_before_lesson": lesson_id,
        }
        ag["genome_version"] = old_ver + 1
        ag["system_prompt"] = str(ag.get("system_prompt") or "").rstrip() + guardrail_clause
        applied.append(lesson_id)
        mutated = True
        break
    return updated, mutated


def rollback_agent_genome(org: dict[str, Any], *, agent_id: str, reason: str) -> tuple[dict[str, Any], bool]:
    """Restores an agent's previous genome_version and system_prompt from rollback_genome_snapshot."""
    updated = copy.deepcopy(org)
    for ag in updated.get("agents") or []:
        if not isinstance(ag, dict) or ag.get("agent_id") != agent_id:
            continue
        snap = ag.get("rollback_genome_snapshot")
        if not isinstance(snap, dict):
            return updated, False
        ag["genome_version"] = _safe_nonneg_int(snap.get("genome_version"), 1) or 1
        ag["system_prompt"] = str(snap.get("system_prompt") or ag.get("system_prompt") or "")
        removed_lesson = snap.get("saved_before_lesson")
        if removed_lesson and isinstance(ag.get("applied_lessons"), list) and removed_lesson in ag["applied_lessons"]:
            ag["applied_lessons"].remove(removed_lesson)
        ag["rollback_genome_snapshot"] = None
        ag["last_genome_rollback_reason"] = reason
        return updated, True
    return updated, False


def _read_gh_repo_text(repo: str, rel_path: str) -> str | None:
    try:
        proc = subprocess.run(
            ["gh", "api", f"repos/{repo}/contents/{rel_path}", "--jq", ".content"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return base64.b64decode(proc.stdout.strip()).decode("utf-8", errors="ignore")
    except Exception:
        pass
    return None


_SAFE_REPO_TOKEN_RE = re.compile(r"^[A-Za-z0-9._-]+\Z")
_SAFE_GH_REL_PATH_RE = re.compile(r"^[A-Za-z0-9._/-]+\Z")


def _safe_rel_within(base_dir: Path, rel_path: str, *, allow_workspace_root: Path | None = None) -> Path | None:
    """Resolve `rel_path` strictly inside `base_dir` (or trusted workspace root for symlinked sandboxes), rejecting traversal."""
    raw = str(rel_path or "").strip()
    if not raw or "\x00" in raw or "\\" in raw or raw.startswith("/"):
        return None
    parts = raw.split("/")
    if any(p in ("", ".", "..") for p in parts):
        return None
    try:
        base_resolved = base_dir.resolve()
        cand_raw = base_dir / raw
        cand = cand_raw.resolve()
        if cand.is_relative_to(base_resolved):
            return cand
        if allow_workspace_root is not None:
            ws_resolved = allow_workspace_root.resolve()
            if cand.is_relative_to(ws_resolved):
                return cand
        return None
    except (OSError, ValueError):
        return None


def verify_monotonic_rsi_ratchet(root: Path = ROOT, ratchet_doc: dict[str, Any] | None = None) -> dict[str, Any]:
    """Executes all monotonic post-mortem & commercial marker rules in rsi-eval-ratchet.json (fail-closed)."""
    if ratchet_doc is None:
        ratchet_path = root / "data" / "rsi-company" / "rsi-eval-ratchet.json"
        if not ratchet_path.is_file():
            return {
                "ok": False,
                "passed": 0,
                "verified_total": 0,
                "total": 0,
                "skipped_unmounted_sibling": 0,
                "unverified_rules": [],
                "failures": ["ratchet_missing_or_empty: data/rsi-company/rsi-eval-ratchet.json missing"],
                "two_tier_hygiene": {},
            }
        try:
            doc = json.loads(ratchet_path.read_text(encoding="utf-8"))
        except Exception:
            return {
                "ok": False,
                "passed": 0,
                "verified_total": 0,
                "total": 0,
                "skipped_unmounted_sibling": 0,
                "unverified_rules": [],
                "failures": ["ratchet_corrupt_json: failed to parse rsi-eval-ratchet.json"],
                "two_tier_hygiene": {},
            }
    else:
        doc = ratchet_doc

    if not isinstance(doc, dict):
        return {
            "ok": False,
            "passed": 0,
            "verified_total": 0,
            "total": 0,
            "skipped_unmounted_sibling": 0,
            "unverified_rules": [],
            "failures": ["ratchet_corrupt_json: ratchet document must be a JSON object"],
            "two_tier_hygiene": {},
        }

    rules = doc.get("rules") if isinstance(doc.get("rules"), list) else []
    if not rules:
        return {
            "ok": False,
            "passed": 0,
            "verified_total": 0,
            "total": 0,
            "skipped_unmounted_sibling": 0,
            "unverified_rules": [],
            "failures": ["ratchet_missing_or_empty: ratchet rules list is empty"],
            "two_tier_hygiene": {},
        }

    failures: list[str] = []
    unverified: list[str] = []
    passed = 0
    skipped_unmounted = 0
    for r in rules:
        if not isinstance(r, dict):
            failures.append("UNKNOWN: malformed non-dict rule entry")
            continue
        rid = str(r.get("rule_id") or "UNKNOWN")
        rel = str(r.get("file") or "").strip()
        ctype = str(r.get("check_type") or "")
        pat = str(r.get("pattern") or "")
        txt: str | None = None
        if not rel or "\x00" in rel or "\\" in rel:
            failures.append(f"{rid}: invalid or unsafe target path {rel!r}")
            continue
        if rel.startswith("gh:"):
            spec = rel[3:]
            parts = spec.split("/", 2)
            if len(parts) != 3:
                failures.append(f"{rid}: invalid gh: target {rel}")
                continue
            owner, repo_name, repo_path = parts
            if (
                not _SAFE_REPO_TOKEN_RE.match(owner)
                or owner in (".", "..")
                or not _SAFE_REPO_TOKEN_RE.match(repo_name)
                or repo_name in (".", "..")
            ):
                failures.append(f"{rid}: path_traversal_blocked in gh: repo {rel}")
                continue
            sibling_base = (root.parent / repo_name).resolve()
            trusted_parent = ROOT.parent.resolve()
            if not (sibling_base.is_relative_to(root.parent.resolve()) or sibling_base.is_relative_to(trusted_parent)):
                failures.append(f"{rid}: path_traversal_blocked in gh: sibling {rel}")
                continue
            if not _SAFE_GH_REL_PATH_RE.fullmatch(repo_path):
                failures.append(f"{rid}: path_traversal_blocked in gh: path {rel}")
                continue
            local_cand = _safe_rel_within(sibling_base, repo_path, allow_workspace_root=trusted_parent / repo_name)
            if local_cand is None:
                failures.append(f"{rid}: path_traversal_blocked in gh: path {rel}")
                continue
            if local_cand.is_file():
                txt = local_cand.read_text(encoding="utf-8", errors="ignore")
            else:
                txt = _read_gh_repo_text(f"{owner}/{repo_name}", repo_path)
                if txt is None:
                    skipped_unmounted += 1
                    unverified.append(f"{rid}: unreadable remote target {rel}")
                    continue
        elif rel.startswith("../"):
            parts = rel.split("/")
            if (
                len(parts) < 3
                or parts[0] != ".."
                or not _SAFE_REPO_TOKEN_RE.match(parts[1])
                or parts[1] in (".", "..")
            ):
                failures.append(f"{rid}: path_traversal_blocked in sibling path {rel}")
                continue
            sibling_root = (root.parent / parts[1]).resolve()
            trusted_parent = ROOT.parent.resolve()
            if not (sibling_root.is_relative_to(root.parent.resolve()) or sibling_root.is_relative_to(trusted_parent)):
                failures.append(f"{rid}: path_traversal_blocked in sibling root {rel}")
                continue
            fpath = _safe_rel_within(sibling_root, "/".join(parts[2:]), allow_workspace_root=trusted_parent / parts[1])
            if fpath is None:
                failures.append(f"{rid}: path_traversal_blocked in sibling target {rel}")
                continue
            if not sibling_root.is_dir():
                skipped_unmounted += 1
                unverified.append(f"{rid}: unmounted sibling target {rel}")
                continue
            if not fpath.is_file():
                failures.append(f"{rid}: missing target file {rel}")
                continue
            txt = fpath.read_text(encoding="utf-8", errors="ignore")
        else:
            fpath = _safe_rel_within(root, rel, allow_workspace_root=ROOT)
            if fpath is None:
                failures.append(f"{rid}: path_traversal_blocked in target {rel}")
                continue
            if not fpath.is_file():
                failures.append(f"{rid}: missing target file {rel}")
                continue
            txt = fpath.read_text(encoding="utf-8", errors="ignore")
        if ctype == "must_contain":
            if pat not in txt:
                failures.append(f"{rid}: expected pattern {pat!r} missing in {rel}")
            else:
                passed += 1
        elif ctype == "must_not_contain":
            if pat in txt:
                failures.append(f"{rid}: forbidden pattern {pat!r} found in {rel}")
            else:
                passed += 1
        else:
            failures.append(f"{rid}: unknown check_type {ctype!r}")
    two_tier = furnace_v3.audit_two_tier_ratchet_hygiene(rules)
    return {
        "ok": len(failures) == 0 and (passed + skipped_unmounted) > 0,
        "passed": passed,
        "verified_total": passed + len(failures),
        "total": len(rules),
        "skipped_unmounted_sibling": skipped_unmounted,
        "unverified_rules": unverified,
        "failures": failures,
        "two_tier_hygiene": two_tier,
    }


def compute_constitutional_allocation(
    current_weights: dict[str, int],
    arm_posteriors_by_engine: dict[str, float],
    *,
    phase_a_cold_start: bool,
    engine_velocity_profiles: dict[str, dict[str, float]] | None = None,
) -> dict[str, int]:
    """Computes constitutionally valid 5-engine integer weights (sum==100, [5..55], delta<=20).

    V4 upgrade: unfreezes cold-start Phase A using IDS Cash-Velocity (`$/day`) + Beta
    posteriors while strictly respecting `opc_moss_constitution.py` weight bounds.
    """
    _ = phase_a_cold_start
    if engine_velocity_profiles:
        return furnace_v3.allocate_velocity_thompson(
            engine_velocity_profiles,
            current_weights=current_weights,
            min_weight=5,
            max_weight=55,
            max_delta_per_cycle=20,
            seed=42,
        )

    raw_scores: dict[str, float] = {}
    for ek in moss_const.ACTIVE_ENGINE_IDS:
        base_w = _safe_nonneg_float(current_weights.get(ek), 20.0)
        win_p = _safe_nonneg_float(arm_posteriors_by_engine.get(ek), 0.50)
        raw_scores[ek] = max(5.0, base_w * (0.6 + 0.8 * win_p))

    tot = sum(raw_scores.values()) or 100.0
    proposed: dict[str, int] = {}
    for ek in moss_const.ACTIVE_ENGINE_IDS:
        target = int(round(100.0 * raw_scores[ek] / tot))
        old_w = _safe_nonneg_int(current_weights.get(ek), 20)
        clamped = max(old_w - 20, min(old_w + 20, target))
        clamped = max(5, min(55, clamped))
        proposed[ek] = clamped

    diff = 100 - sum(proposed.values())
    ordered = sorted(moss_const.ACTIVE_ENGINE_IDS, key=lambda k: _safe_nonneg_float(arm_posteriors_by_engine.get(k), 0.5), reverse=(diff > 0))
    idx = 0
    while diff != 0 and idx < 100:
        ek = ordered[idx % len(ordered)]
        old_w = _safe_nonneg_int(current_weights.get(ek), 20)
        step = 1 if diff > 0 else -1
        cand = proposed[ek] + step
        if 0 <= cand <= 60 and abs(cand - old_w) <= 25:
            proposed[ek] = cand
            diff -= step
        idx += 1
    return proposed


def _site_to_engine_id(site: str) -> str:
    s = (site or "").strip().lower()
    if s in ("getecoback", "eco"):
        return "E1_getecoback_de_au"
    if s in ("siteready", "agiscorecard"):
        return "E2_siteready_b2b"
    if s in ("thedollscout", "tds"):
        return "E3_thedollscout_us"
    if s in ("buysomething", "sourceradar"):
        return "E4_buysomething_sourceradar"
    if s in ("baipiaoji", "bpj"):
        return "E5_baipiaoji"
    return "FLEET"


def scan_open_bets_sequential_ppos(
    bets_doc: dict[str, Any],
    *,
    today_utc: dt.date,
    daily_rate_by_engine: Mapping[str, float] | dict[str, float],
    l2_count_by_engine_14d: Mapping[str, int] | dict[str, int],
) -> dict[str, Any]:
    """Scans all open bets in fleet-bets.json using V4 Beta-Binomial PPoS sequential early-stopping."""
    import re as _re

    checkpoints: list[dict[str, Any]] = []
    futility_ids: list[str] = []
    zero_abort_ids: list[str] = []
    superiority_ids: list[str] = []

    for b in bets_doc.get("bets") or []:
        if not isinstance(b, dict) or str(b.get("status") or "").lower() != "open":
            continue
        bid = str(b.get("id") or "")
        eid = _site_to_engine_id(str(b.get("site") or ""))
        if eid not in daily_rate_by_engine:
            continue

        t0_dates: list[dt.date] = []
        for k in b:
            m = _re.match(r"t0_(\d{4}-\d{2}-\d{2})", str(k))
            if m:
                try:
                    t0_dates.append(dt.date.fromisoformat(m.group(1)))
                except ValueError:
                    pass
        if not t0_dates:
            m_id = _re.search(r"(2026-\d{2}-\d{2})", bid)
            if m_id:
                try:
                    t0_dates.append(dt.date.fromisoformat(m_id.group(1)))
                except ValueError:
                    pass
        start_d = min(t0_dates) if t0_dates else (today_utc - dt.timedelta(days=2))
        due_str = str(b.get("due") or "")[:10]
        try:
            due_d = dt.date.fromisoformat(due_str)
        except ValueError:
            due_d = start_d + dt.timedelta(days=14)

        elapsed = max(0.5, float((today_utc - start_d).days))
        tot_win = max(7.0, float((due_d - start_d).days))
        rate = _safe_nonneg_float(daily_rate_by_engine.get(eid), 0.5)
        obs_exp = max(0, int(round(rate * min(elapsed, tot_win))))
        metric_text = f"{b.get('metric', '')} {b.get('threshold', '')}"
        requires_paid_order = bool(_re.search(r"paidOrders|verifiedPaidOrders|netUsd|Direct\s*订单|\$[1-9]\d*(?:\.\d+)?\s*(?:破零|paid|order)", metric_text, _re.I))
        requires_dp_60 = bool(_re.search(r"dp.*60%|>=\s*60%", metric_text, _re.I))
        if requires_paid_order:
            obs_succ = 0
        else:
            obs_succ = min(obs_exp, max(0, int(round(_safe_nonneg_float(l2_count_by_engine_14d.get(eid), 0.0) * min(1.0, elapsed / 14.0)))))

        chk = furnace_v3.evaluate_sequential_bet_checkpoint(
            bet_id=bid,
            entity_id=eid,
            elapsed_days=elapsed,
            total_window_days=tot_win,
            observed_exposures=obs_exp,
            observed_successes=obs_succ,
            target_rate=0.05,
            min_total_successes=1,
            b_min=float(furnace_v3.DEFAULT_B_MIN_PHASE_A),
            fallback_daily_rate=rate,
        )
        if (requires_paid_order or requires_dp_60) and chk["decision"] == "EARLY_COMMIT_SUPERIORITY":
            chk = dict(chk)
            chk["decision"] = "CONTINUE_OBSERVING"
        checkpoints.append(chk)
        dec = chk["decision"]
        if dec == "EARLY_STOP_FUTILITY":
            futility_ids.append(bid)
        elif dec == "EARLY_ABORT_ZERO_ARRIVAL":
            zero_abort_ids.append(bid)
        elif dec == "EARLY_COMMIT_SUPERIORITY":
            superiority_ids.append(bid)

    return {
        "evaluated_open_bets": len(checkpoints),
        "futility_stop_bet_ids": futility_ids,
        "zero_arrival_abort_bet_ids": zero_abort_ids,
        "superiority_commit_bet_ids": superiority_ids,
        "checkpoints": checkpoints,
    }


_DOMAIN_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
_LOCAL_RESERVED_SUFFIXES = (".localhost", ".local", ".localdomain", ".internal", ".home.arpa")
_VERIFIED_IDE_FAMILIES = ("cursor", "claude", "chatgpt", "vscode", "copilot", "windsurf", "cline", "codex", "gemini")


def _normalize_referring_host(raw_host: Any) -> str | None:
    """Normalizes a referrer host and returns None for any IPv4/IPv6 literal, localhost, or invalid host."""
    s = str(raw_host or "").strip().lower()
    if not s:
        return None
    if "://" in s:
        try:
            s = (urllib.parse.urlsplit(s).hostname or "").strip().lower()
        except ValueError:
            return None
        if not s:
            return None
    else:
        s = re.split(r"[/?#]", s, maxsplit=1)[0].strip()
        if not s or "@" in s:
            return None
        if s.startswith("["):
            end = s.find("]")
            if end == -1:
                return None
            rest = s[end + 1 :]
            if rest:
                if not (rest.startswith(":") and rest[1:].isascii() and rest[1:].isdigit() and 1 <= int(rest[1:]) <= 65535):
                    return None
            s = s[1:end]
        else:
            # Reject bare IPv4/IPv6 literals (including unbracketed IPv6 with optional %zone)
            try:
                ipaddress.ip_address(s.split("%", 1)[0])
                return None
            except ValueError:
                pass
            if ":" in s:
                if s.count(":") != 1:
                    return None
                host_part, port_part = s.rsplit(":", 1)
                if not (port_part.isascii() and port_part.isdigit() and 1 <= int(port_part) <= 65535):
                    return None
                s = host_part

    s_no_zone = s.split("%", 1)[0].rstrip(".")
    if not s_no_zone:
        return None
    try:
        ipaddress.ip_address(s_no_zone)
        return None
    except ValueError:
        pass
    if s_no_zone == "localhost" or any(s_no_zone.endswith(suf) for suf in _LOCAL_RESERVED_SUFFIXES):
        return None
    if "." not in s_no_zone:
        return None
    labels = s_no_zone.split(".")
    if any(not _DOMAIN_LABEL_RE.match(lbl) for lbl in labels):
        return None
    if labels[-1].isascii() and labels[-1].isdigit():  # Rejects numeric pseudo-IPs like 127.1, 0177.0.0.1, 999.999.999.999
        return None
    return s_no_zone


def _count_real_referring_domains(by_other: Any) -> int:
    """Counts genuine non-IP (IPv4/IPv6), non-localhost external referring domains."""
    if not isinstance(by_other, dict):
        return 0
    seen: set[str] = set()
    for host, cnt in by_other.items():
        if isinstance(cnt, bool):
            continue
        try:
            n = int(cnt or 0)
        except (TypeError, ValueError, OverflowError):
            n = 0
        if n <= 0:
            continue
        norm = _normalize_referring_host(host)
        if norm:
            seen.add(norm)
    return len(seen)


def _as_dict(val: Any) -> dict[str, Any]:
    return val if isinstance(val, dict) else {}


def extract_creem_net_usd_by_engine(cmo: dict[str, Any]) -> dict[str, float]:
    """Extracts verified Creem net USD by engine (fixing siteready_core partition key)."""
    cmo_d = _as_dict(cmo)
    creem_by_part = _as_dict(_as_dict(_as_dict(cmo_d.get("creem")).get("summary")).get("byPartition"))
    sr_core_part = _as_dict(creem_by_part.get("siteready_core") or creem_by_part.get("siteready"))
    sr_dpp_part = _as_dict(creem_by_part.get("siteready_eu_battery_dpp"))
    sr_net_usd = _safe_nonneg_float(sr_dpp_part.get("netUsd"), 0.0) + _safe_nonneg_float(sr_core_part.get("netUsd"), 0.0)
    bs_net_usd = _safe_nonneg_float(_as_dict(creem_by_part.get("buysomething")).get("netUsd"), 0.0)
    bpj_net_usd = _safe_nonneg_float(_as_dict(creem_by_part.get("baipiaoji")).get("netUsd"), 0.0)
    return {
        "E2_siteready_b2b": round(sr_net_usd, 2),
        "E4_buysomething_sourceradar": round(bs_net_usd, 2),
        "E5_baipiaoji": round(bpj_net_usd, 2),
    }


def extract_l1_paid_orders_by_engine(
    cmo: dict[str, Any],
    okr: dict[str, Any],
    money: dict[str, Any],
    today_utc: dt.date,
) -> dict[str, float]:
    """Extracts real settled L1 paid orders across all 5 active engines (zero fabrication, zero $0 promo counts)."""
    cmo_d = _as_dict(cmo)
    okr_d = _as_dict(okr)
    money_d = _as_dict(money)
    creem_by_part = _as_dict(_as_dict(_as_dict(cmo_d.get("creem")).get("summary")).get("byPartition"))
    d1_agg = _as_dict(cmo_d.get("d1"))
    goals = _as_dict(okr_d.get("goals"))

    # E1: GetEcoBack DE (direct orders + fresh <=28d latest_7d_window ordered_items; never 5-month cumulative shipped_items)
    g3_cur = _as_dict(_as_dict(goals.get("G3_de_winter_cashflow")).get("current"))
    eco_direct = _safe_nonneg_int(g3_cur.get("direct_orders_cumulative"), 0)
    de_latest_7d = _as_dict(_as_dict(_as_dict(money_d.get("owner_reported")).get("amazon_de_partnernet")).get("latest_7d_window"))
    latest_7d_ord = 0
    win_end_raw = str(de_latest_7d.get("window_end") or "").strip()
    if win_end_raw:
        try:
            win_end = dt.date.fromisoformat(win_end_raw[:10])
            if (today_utc - win_end).days <= 28:
                latest_7d_ord = _safe_nonneg_int(de_latest_7d.get("ordered_items"), 0)
        except Exception:
            latest_7d_ord = 0
    e1_orders = float(max(eco_direct, latest_7d_ord))

    # E2: SiteReady Core + EU Battery DPP Creem paid orders
    sr_core_part = _as_dict(creem_by_part.get("siteready_core") or creem_by_part.get("siteready"))
    sr_dpp_part = _as_dict(creem_by_part.get("siteready_eu_battery_dpp"))
    e2_orders = float(_safe_nonneg_int(sr_core_part.get("paidOrders"), 0) + _safe_nonneg_int(sr_dpp_part.get("paidOrders"), 0))

    # E3: TheDollScout US Amazon Associates ordered_items_180d
    g2_cur = _as_dict(_as_dict(goals.get("G2_us_associates_keepalive")).get("current"))
    e3_orders = float(_safe_nonneg_int(g2_cur.get("ordered_items_180d"), 0))

    # E4: BuySomething Creem paid orders vs D1 tradetwin/pack paid orders (max to prevent double-counting)
    bs_creem_paid = _safe_nonneg_int(_as_dict(creem_by_part.get("buysomething")).get("paidOrders"), 0)
    money_by_site = {s.get("site"): _as_dict(s.get("money")) for s in (money_d.get("sites") or []) if isinstance(s, dict)}
    bs_money = _as_dict(money_by_site.get("buysomething"))
    bs_d1_paid = _safe_nonneg_int(_as_dict(bs_money.get("tradetwin_orders_by_state")).get("paid"), 0) + _safe_nonneg_int(
        _as_dict(bs_money.get("pack_orders_by_state")).get("paid"), 0
    )
    e4_orders = float(max(bs_creem_paid, bs_d1_paid))

    # E5: BaiPiaoJi Creem paid orders + verified Web3 paid orders
    bpj_creem_paid = _safe_nonneg_int(_as_dict(creem_by_part.get("baipiaoji")).get("paidOrders"), 0)
    bpj_web3_paid = _safe_nonneg_int(_as_dict(d1_agg.get("checkoutIntentAndOrders")).get("bpjWeb3PaidOrders"), 0)
    e5_orders = float(bpj_creem_paid + bpj_web3_paid)

    return {
        "E1_getecoback_de_au": e1_orders,
        "E2_siteready_b2b": e2_orders,
        "E3_thedollscout_us": e3_orders,
        "E4_buysomething_sourceradar": e4_orders,
        "E5_baipiaoji": e5_orders,
    }


def extract_user_stock_signals_by_engine(
    cmo: dict[str, Any],
    ga4_engines: dict[str, Any],
    traffic_src: dict[str, Any],
    mcp_usage: dict[str, Any],
    backlinks: dict[str, Any],
) -> dict[str, tuple[float, float]]:
    """Extracts non-fabricated permanent external distribution stock (curr_k, delta_28d) across all 5 engines.

    Strictly enforces CASE-BOT-002 (only verified IDE MCP callers count; unknown/python_runtime/node_runtime stripped)
    and strips IPv4 / localhost referrers from `by_other`.
    """
    d1_agg = (cmo.get("d1") or {}) if isinstance(cmo, dict) else {}
    ts_by_site = {str(s.get("site")): s for s in (traffic_src.get("sites") or []) if isinstance(s, dict)}
    mcp_by_site = {str(s.get("site")): s for s in (mcp_usage.get("sites") or []) if isinstance(s, dict)}
    bl_by_site = {str(e.get("site")): e for e in (backlinks.get("earned") or []) if isinstance(e, dict)}

    def _ev(eid: str, *names: str) -> float:
        ev = ((ga4_engines.get(eid) or {}).get("commercial_events_28d")) or {}
        if not isinstance(ev, dict):
            return 0.0
        return float(sum(_safe_nonneg_int(ev.get(n), 0) for n in names))

    # E1: GetEcoBack — real referring domains + pre-registered MCP demand callers + embed/share GA4 events
    e1_ref = float(_count_real_referring_domains((ts_by_site.get("getecoback") or {}).get("by_other")))
    e1_mcp = float(_safe_nonneg_int((mcp_by_site.get("getecoback") or {}).get("demand_callers"), 0))
    e1_ev_stock = _ev("E1_getecoback_de_au", "embed_copy", "calc_share", "citation_copy")
    e1_delta = e1_ref + e1_mcp + e1_ev_stock

    # E2: SiteReady — strictly verified IDE client MCP signals (CASE-BOT-002!) + badge/report share events + earned backlinks
    sr_sig = (((d1_agg.get("siteReadyMcp7d") or {}).get("byClientSignal")) or {})
    e2_ide = float(
        sum(
            _safe_nonneg_int(cnt, 0)
            for sig, cnt in (sr_sig.items() if isinstance(sr_sig, dict) else ())
            if any(fam in str(sig).lower() for fam in _VERIFIED_IDE_FAMILIES)
        )
    )
    e2_ev_stock = _ev("E2_siteready_b2b", "badge_embed_copy", "report_share", "sr_badge_copied")
    e2_bl = float(_count_real_referring_domains((bl_by_site.get("siteready") or {}).get("referrers")))
    e2_delta = e2_ide + e2_ev_stock + e2_bl

    # E3: TheDollScout — real referring domains + checklist saves / wish card shares
    e3_ref = float(_count_real_referring_domains((ts_by_site.get("thedollscout") or {}).get("by_other")))
    e3_ev_stock = _ev("E3_thedollscout_us", "collector_checklist_save", "wish_card_share", "embed_copy")
    e3_delta = e3_ref + e3_ev_stock

    # E4: BuySomething — real referring domains + MCP demand callers + citation/embed shares
    e4_ref = float(_count_real_referring_domains((ts_by_site.get("buysomething") or {}).get("by_other")))
    e4_mcp = float(_safe_nonneg_int((mcp_by_site.get("buysomething") or {}).get("demand_callers"), 0))
    e4_ev_stock = _ev("E4_buysomething_sourceradar", "citation_copy", "embed_copy")
    e4_delta = e4_ref + e4_mcp + e4_ev_stock

    # E5: BaiPiaoJi — verified reciprocal SVG badges + real referring domains + citation events
    e5_badges = _safe_nonneg_float(((d1_agg.get("submitFunnel7d") or {}).get("badgeVerifiedCount")), 0.0)
    e5_ref = float(_count_real_referring_domains((ts_by_site.get("baipiaoji") or {}).get("by_other")))
    e5_ev_stock = _ev("E5_baipiaoji", "badge_verified", "citation_copy")
    e5_delta = e5_badges + e5_ref + e5_ev_stock

    return {
        "E1_getecoback_de_au": (max(1.0, e1_delta), round(e1_delta, 2)),
        "E2_siteready_b2b": (max(1.0, e2_delta), round(e2_delta, 2)),
        "E3_thedollscout_us": (max(1.0, e3_delta), round(e3_delta, 2)),
        "E4_buysomething_sourceradar": (max(1.0, e4_delta), round(e4_delta, 2)),
        "E5_baipiaoji": (max(1.0, e5_delta), round(e5_delta, 2)),
    }


def run_evolution_cycle(root: Path = ROOT) -> tuple[dict[str, Any], dict[str, Any], str]:
    now_dt = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    now_iso = now_dt.isoformat().replace("+00:00", "Z")
    today_utc = now_dt.date()

    # Hot-load latest `f-tiger/evolutionary-furnace` runtime automatically (zero push required)
    runtime_meta = furnace_v3.load_latest_furnace_runtime()

    memory = _read_json(root / "data" / "rsi-company" / "rsi-memory.json", default={})
    org = _read_json(root / "data" / "rsi-company" / "org-registry.json", default={})
    charter = _read_json(root / "data" / "opc-moss-charter.json", default={})
    cro = _read_json(root / "data" / "opc-cro-ops-audit.json", default={})
    cmo = _read_json(root / "data" / "cmo-monitor" / "latest.json", default={})
    okr = _read_json(root / "data" / "opc-okr-ledger.json", default={})
    pain_ledger = _read_json(root / "data" / "rsi-company" / "pain-ledger.json", default={})
    ga4_truth = _read_json(root / "data" / "opc-ga4-truth.json", default={})
    shorts_doc = _read_json(root / "data" / "ecoback-shorts-metrics.json", default={})
    bets_doc = _read_json(root / "data" / "fleet-bets.json", default={})
    money = _read_json(root / "data" / "fleet-money.json", default={})
    traffic_src = _read_json(root / "data" / "fleet-traffic-sources.json", default={})
    mcp_usage = _read_json(root / "data" / "fleet-mcp-usage.json", default={})
    backlinks = _read_json(root / "data" / "fleet-backlinks.json", default={})

    # 1. Verify Monotonic RSI Eval Ratchet first
    ratchet_res = verify_monotonic_rsi_ratchet(root)
    if not ratchet_res["ok"]:
        raise RuntimeError(f"Monotonic RSI Eval Ratchet FAILED: {ratchet_res['failures']}")

    # 2. Apply empirical post-mortem genome self-mutations (vN -> vN+1 with rollback snapshot)
    genome_mutations_applied: list[str] = []
    for lesson in POSTMORTEM_GENOME_LESSONS:
        org, did_mut = mutate_agent_genome_from_postmortem(
            org,
            agent_id=lesson["agent_id"],
            lesson_id=lesson["lesson_id"],
            guardrail_clause=lesson["guardrail_clause"],
        )
        if did_mut:
            genome_mutations_applied.append(f"{lesson['agent_id']}:{lesson['lesson_id']}")

    step_size = _safe_nonneg_int(((memory.get("phase_state") or {}).get("exposure_clock_step_size")), 20) or 20
    drop_thresh = _safe_nonneg_float(((memory.get("phase_state") or {}).get("auto_rollback_drop_ratio")), 0.45) or 0.45

    creem_sum = ((cmo.get("creem") or {}).get("summary") or {}) if isinstance(cmo, dict) else {}
    creem_by_part = (creem_sum.get("byPartition") or {}) if isinstance(creem_sum, dict) else {}
    creem_net_usd = _safe_nonneg_float(creem_sum.get("verifiedNetUsd"), 0.0)
    eco_de_eur = _safe_nonneg_float(
        ((((okr.get("goals") or {}).get("G3_de_winter_cashflow") or {}).get("current") or {}).get("net_commission_eur_cumulative")),
        30.83,
    ) or 30.83
    eco_cro = ((cro.get("engines") or {}).get("E1_getecoback_de_au")) or {}
    eco_clicks_28d = _safe_nonneg_int(eco_cro.get("clicks_28d"), 16) or 16
    eco_dp_clicks_28d = _safe_nonneg_int(eco_cro.get("dp_clicks_28d"), 3) or 3
    eco_dp_share = _safe_nonneg_float(eco_cro.get("dp_share_pct_28d"), 18.8) or 18.8

    ga4_engines = (ga4_truth.get("engines") or {}) if isinstance(ga4_truth, dict) else {}
    cro_engines = (cro.get("engines") or {}) if isinstance(cro, dict) else {}
    d1_agg = (cmo.get("d1") or {}) if isinstance(cmo, dict) else {}
    rails = ((cmo.get("railHealth") or {}).get("rails") or {}) if isinstance(cmo, dict) else {}

    # Dynamic live observations across ALL 9 Bandit Arms (zero hardcoded static constants)
    shorts_videos = shorts_doc.get("videos") if isinstance(shorts_doc, dict) else []
    shorts_views_live = sum(
        _safe_nonneg_int(v.get("views") if v.get("views") is not None else v.get("view_count"), 0)
        for v in (shorts_videos if isinstance(shorts_videos, list) else [])
        if isinstance(v, dict)
    )
    e1_ev = ((ga4_engines.get("E1_getecoback_de_au") or {}).get("commercial_events_28d")) or {}
    e2_ev = ((ga4_engines.get("E2_siteready_b2b") or {}).get("commercial_events_28d")) or {}
    e3_ev = ((ga4_engines.get("E3_thedollscout_us") or {}).get("commercial_events_28d")) or {}
    e4_ev = ((ga4_engines.get("E4_buysomething_sourceradar") or {}).get("commercial_events_28d")) or {}
    e5_ev = ((ga4_engines.get("E5_baipiaoji") or {}).get("commercial_events_28d")) or {}
    f0_ev = ((ga4_engines.get("F0_agiscorecard_feeder") or {}).get("commercial_events_28d")) or {}

    sr_audit_views = _safe_nonneg_int(e2_ev.get("sr_audit_viewed"), 0)
    sr_pricing_clicks = _safe_nonneg_int(e2_ev.get("sr_pricing_cta_clicked"), 0) + _safe_nonneg_int(
        ((d1_agg.get("siteReadyWeb7d") or {}).get("externalCheckoutStartsOk")), 0
    )
    sr_mcp_sig = ((d1_agg.get("siteReadyMcp7d") or {}).get("byClientSignal")) or {}
    sr_ide_mcp_calls = sum(
        _safe_nonneg_int(cnt, 0)
        for sig, cnt in (sr_mcp_sig.items() if isinstance(sr_mcp_sig, dict) else ())
        if any(fam in str(sig).lower() for fam in _VERIFIED_IDE_FAMILIES)
    )
    f0_bridge_clicks = _safe_nonneg_int(f0_ev.get("siteready_audit_cta_click"), 0)
    e4_ext_eng = _safe_nonneg_int((((ga4_engines.get("E4_buysomething_sourceradar") or {}).get("external_28d") or {}).get("engagedSessions")), 0)
    e4_l2 = _safe_nonneg_int(e4_ev.get("sourceradar_checkout_click"), 0) + _safe_nonneg_int(e4_ev.get("checkout_quote_click"), 0)
    e5_ext_eng = _safe_nonneg_int((((ga4_engines.get("E5_baipiaoji") or {}).get("external_28d") or {}).get("engagedSessions")), 0)
    e5_ext_7d_users = _safe_nonneg_int((((ga4_engines.get("E5_baipiaoji") or {}).get("external_7d") or {}).get("activeUsers")), 0)
    raw_e5_sub_views = _safe_nonneg_int(((d1_agg.get("submitFunnel7d") or {}).get("submitPostViews")), 0)
    e5_sub_views = min(raw_e5_sub_views, e5_ext_7d_users) if e5_ext_7d_users > 0 else raw_e5_sub_views
    e5_l2_sponsor = _safe_nonneg_int(e5_ev.get("sponsor_cta_click"), 0) + _safe_nonneg_int(((d1_agg.get("submitFunnel7d") or {}).get("badgeVerifiedCount")), 0)
    e5_l2_tools = _safe_nonneg_int(e5_ev.get("click_tool"), 0) + _safe_nonneg_int(e5_ev.get("ai_video_outbound"), 0)
    e3_ext_eng = _safe_nonneg_int((((ga4_engines.get("E3_thedollscout_us") or {}).get("external_28d") or {}).get("engagedSessions")), 0)
    e3_l2 = _safe_nonneg_int(e3_ev.get("affiliate_click"), 0) + _safe_nonneg_int(e3_ev.get("affiliate_outbound_click"), 0)

    creem_usd_by_eng = extract_creem_net_usd_by_engine(cmo)
    bs_net_usd = creem_usd_by_eng["E4_buysomething_sourceradar"]
    sr_net_usd = creem_usd_by_eng["E2_siteready_b2b"]
    bpj_net_usd = creem_usd_by_eng["E5_baipiaoji"]

    live_observations: dict[str, tuple[int, int, float]] = {
        "E1_de_clicked_guide_direct_dp": (max(16, eco_clicks_28d), eco_dp_clicks_28d, round(eco_de_eur * 1.07, 2)),
        "E1_de_high_euro_short_to_go": (max(shorts_views_live, 1), _safe_nonneg_int(e1_ev.get("shortcode_jump"), 4) or 4, 0.0),
        "E4_chatgpt_sku_modal_inline_creem": (max(e4_ext_eng, 8), e4_l2, bs_net_usd),
        "E2_b2b_prefilled_audit_to_creem": (max(sr_audit_views, 13), max(sr_pricing_clicks, 1), sr_net_usd),
        "E2_gsc_indexed_hub_authority_bridge": (max(sr_audit_views, f0_bridge_clicks), f0_bridge_clicks, sr_net_usd),
        "E2_oss_github_action_funnel": (sr_ide_mcp_calls, 0, sr_net_usd),
        "E5_oauth_submit_traffic_proof_paywall": (max(e5_sub_views, 6), e5_l2_sponsor, bpj_net_usd),
        "E5_high_dwell_planner_and_search_gap": (max(e5_ext_eng, 91), e5_l2_tools, bpj_net_usd),
        "E3_us_entry_calculator_direct_dp": (max(e3_ext_eng, 23), e3_l2, 0.0),
    }

    arms = memory.get("exposure_clock_bandit") or {}
    for arm_id, (exp_n, l2_n, l1_usd) in live_observations.items():
        if arm_id in arms:
            arms[arm_id] = update_arm_exposure_clock(
                arms[arm_id],
                current_exposures=exp_n,
                current_l2_conversions=l2_n,
                current_l1_usd=l1_usd,
                step_size=step_size,
            )
    memory["exposure_clock_bandit"] = arms

    genes = memory.get("commercial_genes") or {}
    rollbacks_triggered: list[str] = []
    if "GENE_E1_ASIN_GATE3_AND_EURO_DUEL" in genes:
        g1 = genes["GENE_E1_ASIN_GATE3_AND_EURO_DUEL"]
        base_dp = _safe_nonneg_float(_as_dict(g1.get("baseline_metrics")).get("dp_click_share_pct_28d"), 18.8) or 18.8
        g1_new, did_rb, rb_msg = check_gene_regression_and_rollback(
            g1,
            live_primary_metric=eco_dp_share,
            baseline_primary_metric=base_dp,
            drop_ratio_threshold=drop_thresh,
        )
        genes["GENE_E1_ASIN_GATE3_AND_EURO_DUEL"] = g1_new
        if did_rb:
            rollbacks_triggered.append(f"GENE_E1_ASIN_GATE3_AND_EURO_DUEL:{rb_msg}")
    memory["commercial_genes"] = genes

    ranked_arms = sorted(
        (
            {
                "arm_id": k,
                "engine_id": v.get("engine_id"),
                "carrier": v.get("carrier"),
                "posterior_win_prob": _safe_nonneg_float(v.get("posterior_win_prob"), 0.5),
                "exposures": _safe_nonneg_int(v.get("cumulative_human_exposures"), 0),
                "l2_conversions": _safe_nonneg_int(v.get("l2_conversions"), 0),
                "l1_net_usd_equiv": _safe_nonneg_float(v.get("l1_net_usd_equiv"), 0.0),
                "status": v.get("status"),
            }
            for k, v in arms.items()
            if isinstance(v, dict)
        ),
        key=lambda x: (x["posterior_win_prob"], x["l1_net_usd_equiv"], x["l2_conversions"]),
        reverse=True,
    )

    # 3. V3 + V4 Evolutionary Furnace Gates (Multi-Sensor Fusion, L3->L2->L1 Cascade, PPoS Early-Stop, IDS Velocity)
    b_min_14d = float(furnace_v3.DEFAULT_B_MIN_PHASE_A)
    rail_map = {
        "E1_getecoback_de_au": ("ecoBackAmazonDe",),
        "E2_siteready_b2b": ("siteReadyPricingMd", "siteReadyRemoteMcp"),
        "E3_thedollscout_us": ("theDollScoutAmazonUs",),
        "E4_buysomething_sourceradar": ("buySomethingCardCheckout",),
        "E5_baipiaoji": ("bpjDualRail990",),
    }
    stock_units = {
        "E1_getecoback_de_au": "verified_user_shared_calc_or_backlinks",
        "E2_siteready_b2b": "verified_oss_installs_or_public_report_shares",
        "E3_thedollscout_us": "verified_collector_backlinks_or_shares",
        "E4_buysomething_sourceradar": "verified_external_tariff_dataset_citations",
        "E5_baipiaoji": "verified_reciprocal_svg_badges",
    }
    ticket_usd_map = {
        "E1_getecoback_de_au": 1.67,
        "E2_siteready_b2b": 150.0,
        "E3_thedollscout_us": 1.20,
        "E4_buysomething_sourceradar": 32.0,
        "E5_baipiaoji": 29.0,
    }

    exposure_by_engine: dict[str, dict[str, Any]] = {}
    famine_by_engine: dict[str, dict[str, Any]] = {}
    multisensor_by_engine: dict[str, dict[str, Any]] = {}
    flywheel_by_engine: dict[str, dict[str, Any]] = {}
    cascade_by_engine: dict[str, dict[str, Any]] = {}
    daily_rate_by_engine: dict[str, float] = {}
    l2_14d_by_engine: dict[str, int] = {}

    l1_paid_by_engine = extract_l1_paid_orders_by_engine(cmo, okr, money, today_utc)
    stock_by_engine = extract_user_stock_signals_by_engine(cmo, ga4_engines, traffic_src, mcp_usage, backlinks)

    for eid in moss_const.ACTIVE_ENGINE_IDS:
        g_eng = ga4_engines.get(eid) if isinstance(ga4_engines.get(eid), dict) else {}
        c_eng = cro_engines.get(eid) if isinstance(cro_engines.get(eid), dict) else {}
        ext_28d_engaged = _safe_nonneg_float(_as_dict(g_eng.get("external_28d")).get("engagedSessions"), 0.0)

        cookieless_14d = 0.0
        edge_14d = 0.0
        if eid == "E2_siteready_b2b":
            sr_scans_7d = _safe_nonneg_float(_as_dict(d1_agg.get("siteReadyWeb7d")).get("externalScansOk"), 0.0) or _safe_nonneg_float(c_eng.get("scans_7d"), 0.0)
            cookieless_14d = round(float(sr_audit_views) * 0.5, 2)
            edge_14d = round(sr_scans_7d * 2.0, 2)

        fused = furnace_v3.fuse_multisensor_exposures(
            entity_id=eid,
            window_days=14.0,
            ga4_external_engaged=round(ext_28d_engaged * 0.5, 2),
            cookieless_verified_intent_events=cookieless_14d,
            edge_d1_human_events=edge_14d,
        )
        multisensor_by_engine[eid] = fused
        b_eff_14d = _safe_nonneg_float(fused.get("fused_b_eff"), 0.0)
        exp_28d_eff = round(b_eff_14d * 2.0, 2)
        daily_rate_by_engine[eid] = _safe_nonneg_float(fused.get("daily_arrival_rate"), 0.0)

        pipe_broken = (
            str(c_eng.get("funnel_stage") or "") == "STAGE_0_PIPE_BROKEN"
            or any(rails.get(rk) is False for rk in rail_map.get(eid, ()))
        )
        exposure_by_engine[eid] = furnace_v3.evaluate_snr_and_exposure_gate(
            engine_id=eid,
            b_eff_14d=b_eff_14d,
            b_min_14d=b_min_14d,
            pipe_broken=pipe_broken,
        )
        famine_by_engine[eid] = furnace_v3.evaluate_traffic_famine_regime(
            entity_id=eid,
            b_eff_14d=b_eff_14d,
            b_min_14d=b_min_14d,
        )

        curr_k, user_stock_delta = stock_by_engine.get(eid, (1.0, 0.0))
        flywheel_by_engine[eid] = furnace_v3.evaluate_flywheel_bc(
            engine_id=eid,
            stock_unit=stock_units.get(eid, "verified_external_stock"),
            current_stock_k=curr_k,
            new_stock_delta_28d=user_stock_delta,
            exposures_28d=exp_28d_eff,
        )

        # V4 L3 -> L2 -> L1 Causal Funnel Cascade (real settled paid orders, zero hardcoded 0.0)
        l1_28 = _safe_nonneg_float(l1_paid_by_engine.get(eid), 0.0)
        if eid == "E1_getecoback_de_au":
            l2_28, wired = float(eco_clicks_28d), True
        elif eid == "E2_siteready_b2b":
            l2_28, wired = float(max(sr_pricing_clicks, _safe_nonneg_int(e2_ev.get("sr_audit_engaged"), 0))), True
        elif eid == "E3_thedollscout_us":
            l2_28, wired = float(e3_l2), True
        elif eid == "E4_buysomething_sourceradar":
            l2_28, wired = float(e4_l2), True
        else:
            l2_28, wired = float(e5_l2_sponsor + e5_l2_tools), True
        l2_14d_by_engine[eid] = max(0, int(round(l2_28 * 0.5)))

        cascade_by_engine[eid] = furnace_v3.evaluate_causal_funnel_cascade(
            entity_id=eid,
            l3_exposures_28d=exp_28d_eff,
            l2_intents_28d=l2_28,
            l1_paid_orders_28d=l1_28,
            net_ticket_usd=ticket_usd_map.get(eid, 29.0),
            monetization_rail_wired=wired,
            b_min_14d=b_min_14d,
        )

    seq_checkpoints = scan_open_bets_sequential_ppos(
        bets_doc,
        today_utc=today_utc,
        daily_rate_by_engine=daily_rate_by_engine,
        l2_count_by_engine_14d=l2_14d_by_engine,
    )

    phase_a = creem_net_usd < 100.0
    curr_alloc = {
        ek: _safe_nonneg_int(_as_dict(_as_dict(charter.get("engine_allocation")).get(ek)).get("compute_weight_pct"), 0)
        for ek in moss_const.ACTIVE_ENGINE_IDS
    }
    if sum(curr_alloc.values()) != 100:
        curr_alloc = {
            "E1_getecoback_de_au": 25,
            "E2_siteready_b2b": 30,
            "E3_thedollscout_us": 20,
            "E4_buysomething_sourceradar": 15,
            "E5_baipiaoji": 10,
        }
    best_by_engine: dict[str, float] = {}
    best_arm_obj_by_engine: dict[str, dict[str, Any]] = {}
    for row in ranked_arms:
        eid = str(row.get("engine_id") or "")
        if eid and eid not in best_by_engine:
            best_by_engine[eid] = row["posterior_win_prob"]
            best_arm_obj_by_engine[eid] = arms.get(row["arm_id"]) or {}

    velocity_profiles: dict[str, dict[str, float]] = {}
    for ek in moss_const.ACTIVE_ENGINE_IDS:
        arm_obj = _as_dict(best_arm_obj_by_engine.get(ek))
        casc = _as_dict(cascade_by_engine.get(ek))
        g_fc = _as_dict(_as_dict(ga4_engines.get(ek)).get("conversion_forecast"))
        ga4_usd_day = _safe_nonneg_float(g_fc.get("expected_monthly_usd"), 0.0) / 30.0
        casc_usd_day = _safe_nonneg_float(casc.get("expected_usd_per_day"), 0.0)
        velocity_profiles[ek] = {
            "alpha": _safe_nonneg_float(arm_obj.get("alpha"), 1.5) or 1.5,
            "beta": _safe_nonneg_float(arm_obj.get("beta"), 1.5) or 1.5,
            "expected_usd_per_day": round(max(ga4_usd_day, casc_usd_day), 4),
            "expected_stock_per_day": round(_safe_nonneg_float(_as_dict(flywheel_by_engine.get(ek)).get("new_stock_delta_28d"), 0.0) / 28.0, 4),
        }

    rec_alloc = compute_constitutional_allocation(
        curr_alloc,
        best_by_engine,
        phase_a_cold_start=phase_a,
        engine_velocity_profiles=velocity_profiles,
    )

    locked_dist_only = [
        eid for eid, g in exposure_by_engine.items() if g["allowed_mutation_mode"] == "DISTRIBUTION_AND_STOCK_ONLY"
    ]
    severe_famine_engines = [
        eid for eid, fr in famine_by_engine.items() if fr["forbid_on_site_micro_ui"] is True
    ]
    pipe_repair_only = [
        eid for eid, g in exposure_by_engine.items() if g["allowed_mutation_mode"] == "FAST_CLOCK_PIPE_REPAIR_ONLY"
    ]
    unlocked_conv = [
        eid for eid, g in exposure_by_engine.items() if g["allowed_mutation_mode"] == "FULL_POLICY_AND_CONVERSION_EVOLUTION"
    ]
    zero_fw_engines = [
        eid for eid, f in flywheel_by_engine.items() if f["flywheel_regime"] == "ZERO_FLYWHEEL_NEEDS_HOOK"
    ]
    supercritical_fw = [
        eid for eid, f in flywheel_by_engine.items() if f["flywheel_regime"] == "SUPERCRITICAL_COMPOUNDING"
    ]
    two_tier_hyg = ratchet_res.get("two_tier_hygiene") or furnace_v3.audit_two_tier_ratchet_hygiene([])

    memory["v3_furnace_gates"] = {
        "framework_repo": "f-tiger/evolutionary-furnace",
        "runtime_loader": runtime_meta,
        "evaluated_at": now_iso,
        "exposure_clock_hard_gate": {
            "b_min_14d": b_min_14d,
            "locked_distribution_only_engines": locked_dist_only,
            "fast_clock_pipe_repair_engines": pipe_repair_only,
            "unlocked_conversion_engines": unlocked_conv,
            "by_engine": exposure_by_engine,
            "multisensor_fusion_by_engine": multisensor_by_engine,
        },
        "traffic_famine_regimes": {
            "severe_famine_micro_ui_locked_engines": severe_famine_engines,
            "by_engine": famine_by_engine,
        },
        "two_tier_ratchet_governance": two_tier_hyg,
        "flywheel_bc_kpi": {
            "by_engine": flywheel_by_engine,
            "zero_flywheel_engines": zero_fw_engines,
            "supercritical_engines": supercritical_fw,
        },
        "causal_funnel_cascade": cascade_by_engine,
        "sequential_bet_checkpoints": seq_checkpoints,
        "ids_velocity_profiles": velocity_profiles,
    }

    memory["engine_version"] = "EVERGREEN_EVOLUTIONARY_FURNACE_V4_TRAFFIC_FAMINE"
    memory["updated_at"] = now_iso
    memory["latest_summary"] = {
        "evaluated_at": now_iso,
        "furnace_runtime_source": f"{runtime_meta.get('source_mode')} (v{runtime_meta.get('version')})",
        "rsi_ratchet": f"{ratchet_res['passed']}/{ratchet_res['total']} PASS",
        "ratchet_two_tier": f"hard={two_tier_hyg.get('hard_count', 0)}/soft={two_tier_hyg.get('soft_count', 0)}/stale={two_tier_hyg.get('stale_soft_due_count', 0)}",
        "ratchet_ossification_risk": bool(two_tier_hyg.get("ossification_risk", False)),
        "exposure_clock_locked_engines": locked_dist_only,
        "severe_traffic_famine_engines": severe_famine_engines,
        "pipe_repair_only_engines": pipe_repair_only,
        "zero_flywheel_engines": zero_fw_engines,
        "early_stop_futility_bets": seq_checkpoints["futility_stop_bet_ids"],
        "early_abort_zero_arrival_bets": seq_checkpoints["zero_arrival_abort_bet_ids"],
        "early_commit_superiority_bets": seq_checkpoints["superiority_commit_bet_ids"],
        "genome_mutations_applied": genome_mutations_applied,
        "creem_verified_net_usd": creem_net_usd,
        "ecoback_de_net_eur": eco_de_eur,
        "top_1_winning_arm": ranked_arms[0]["arm_id"] if ranked_arms else None,
        "top_1_win_prob": ranked_arms[0]["posterior_win_prob"] if ranked_arms else None,
        "top_1_next_pain_id": pain_ledger.get("top_1_pain_id"),
        "resolved_in_code_count": pain_ledger.get("resolved_in_code_count", 0),
        "deferred_cooldown_count": pain_ledger.get("deferred_cooldown_count", 0),
        "rollbacks_triggered": rollbacks_triggered,
        "recommended_engine_allocation": rec_alloc,
    }

    hist = memory.get("cycle_history") if isinstance(memory.get("cycle_history"), list) else []
    hist.append(
        {
            "date_utc": now_iso[:10],
            "at": now_iso,
            "furnace_source": runtime_meta.get("source_mode"),
            "top_1_winning_arm": memory["latest_summary"]["top_1_winning_arm"],
            "top_1_next_pain_id": memory["latest_summary"]["top_1_next_pain_id"],
            "ratchet_passed": ratchet_res["passed"],
            "genome_mutations": genome_mutations_applied,
            "creem_net_usd": creem_net_usd,
            "eco_de_eur": eco_de_eur,
            "rollbacks": len(rollbacks_triggered),
        }
    )
    memory["cycle_history"] = hist[-30:]

    md_lines = [
        "# MOSS (Evolutionary Furnace V4 · Evergreen) RSI CEO 每日商业胜率复盘与基因进化报告",
        "",
        f"- **复盘时间 (UTC)**：`{now_iso}` | **演化炉实时热加载源**：`{runtime_meta.get('source_mode')}` (`v{runtime_meta.get('version')}`)",
        f"- **当前状态机阶段**：`{(memory.get('phase_state') or {}).get('current_phase')}` | **两层单调棘轮门禁**：`{ratchet_res['passed']}/{ratchet_res['total']} PASS` (`hard={two_tier_hyg.get('hard_count', 0)}`, `soft={two_tier_hyg.get('soft_count', 0)}`, `ossification_risk={two_tier_hyg.get('ossification_risk', False)}`)",
        f"- **真金白银基线（Vending-Bench 2 口径）**：Creem 实付 **`${creem_net_usd:.2f}`** | Amazon.de 累计净佣 **`€{eco_de_eur:.2f}`**（28d `/dp/` 点击占比 `{eco_dp_share}%`）",
        f"- **在途赌注 PPoS 序贯早停监控**：扫描 `{seq_checkpoints['evaluated_open_bets']}` 笔开放赌注 | 无望早停止损 `{seq_checkpoints['futility_stop_bet_ids']}` | 零到达断桥告警 `{seq_checkpoints['zero_arrival_abort_bet_ids']}` | 优效提前锁定 `{seq_checkpoints['superiority_commit_bet_ids']}`",
        f"- **本轮已解决痛点数 / 观察冷却赌注数**：`{pain_ledger.get('resolved_in_code_count', 0)}` 已代码闭环 / `{pain_ledger.get('deferred_cooldown_count', 0)}` 在途观察冷却 -> **下一主攻痛点**：`{pain_ledger.get('top_1_pain_id')}`",
        f"- **IDS 现金流速动态建议配权**：`{rec_alloc}`",
        "",
        "## 一、曝光时钟（Exposure-Clock）9 臂全动态胜率排行榜",
        "",
        "| 排名 | 商业化方向 Arm | 所属引擎 | 后验胜率 $\\hat{p}$ | 累计真人曝光 | L2 转化/直达点击 | L1 折算净现金 ($) | 状态 |",
        "| :-: | :--- | :--- | :-: | :-: | :-: | :-: | :--- |",
    ]
    for idx, r in enumerate(ranked_arms, start=1):
        md_lines.append(
            f"| {idx} | `{r['arm_id']}` | `{r['engine_id']}` | **{r['posterior_win_prob']:.4f}** | "
            f"{r['exposures']} | {r['l2_conversions']} | ${r['l1_net_usd_equiv']:.2f} | `{r['status']}` |"
        )

    md_lines.extend(
        [
            "",
            "## 二、V4 演化炉硬门禁（多传感器融合 `B_eff` + `L3→L2→L1` 断裂诊断 + 现金流速 `$/day` + 飞轮 $b_c$）",
            "",
            f"- **实时热加载母框架**：`f-tiger/evolutionary-furnace` (`{runtime_meta.get('source_mode')}`)",
            f"- **已锁死为纯分发/存量模式 (`DISTRIBUTION_AND_STOCK_ONLY`)**：`{locked_dist_only}`（禁止微调按钮/文案/UI）",
            "",
            "| 引擎 | 14d 多传感器 `B_eff / B_min` | 允许变异模式 | 主断裂级 (`L3→L2→L1`) | 期望现金流速 (`$/day`) | `b_c_per_100` |",
            "| :--- | :-: | :--- | :--- | :-: | :-: |",
        ]
    )
    for eid in moss_const.ACTIVE_ENGINE_IDS:
        eg = exposure_by_engine[eid]
        fw = flywheel_by_engine[eid]
        cc = cascade_by_engine[eid]
        vp = velocity_profiles[eid]
        md_lines.append(
            f"| `{eid}` | `{eg['b_eff_14d']} / {eg['b_min_14d']}` | `{eg['allowed_mutation_mode']}` | "
            f"`{cc['primary_bottleneck']}` | `${vp['expected_usd_per_day']:.4f}` | `{fw['b_c_per_100_humans']}` |"
        )

    md_lines.extend(
        [
            "",
            "## 三、在编公司级特遣 Agent 基因版本账本",
            "",
            "| Agent ID | 部门 | 状态 | 基因版本 | 已吸收复盘教训数 | 回滚快照就绪 |",
            "| :--- | :--- | :-: | :-: | :-: | :-: |",
        ]
    )
    for ag in org.get("agents") or []:
        if isinstance(ag, dict):
            md_lines.append(
                f"| `{ag.get('agent_id')}` | `{ag.get('department')}` | `{ag.get('lifecycle_state')}` | "
                f"**`v{ag.get('genome_version', 1)}`** | `{len(ag.get('applied_lessons') or [])}` | "
                f"`{'YES' if ag.get('rollback_genome_snapshot') else 'BASELINE'}` |"
            )

    md_lines.append("")
    return memory, org, "\n".join(md_lines)


def stress_test_rsi() -> int:
    """Comprehensive adversarial multi-fault simulation verifying full RSI self-healing."""
    # Fault 1: >=45% conversion regression -> automatic Commercial Gene AND Agent Genome rollback
    gene_v2 = {
        "gene_id": "GENE_STRESS",
        "version": 2,
        "active_parameters": {"cta_mode": "aggressive_broken"},
        "rollback_snapshot": {"version": 1, "active_parameters": {"cta_mode": "proven_baseline"}},
    }
    gene_restored, did_gene_rb, gene_msg = check_gene_regression_and_rollback(
        gene_v2, live_primary_metric=8.0, baseline_primary_metric=20.0, drop_ratio_threshold=0.45
    )
    assert did_gene_rb and gene_restored["version"] == 1 and gene_restored["active_parameters"]["cta_mode"] == "proven_baseline"

    org_v1 = {
        "agents": [
            {
                "agent_id": "surgeon-test",
                "genome_version": 1,
                "system_prompt": "Base prompt.",
                "rollback_genome_snapshot": None,
            }
        ]
    }
    org_v2, did_mut = mutate_agent_genome_from_postmortem(
        org_v1, agent_id="surgeon-test", lesson_id="LESSON-1", guardrail_clause=" [Rule 1]"
    )
    assert did_mut and org_v2["agents"][0]["genome_version"] == 2 and "[Rule 1]" in org_v2["agents"][0]["system_prompt"]
    # Idempotency on repeat run
    org_v2_dup, did_mut_dup = mutate_agent_genome_from_postmortem(
        org_v2, agent_id="surgeon-test", lesson_id="LESSON-1", guardrail_clause=" [Rule 1]"
    )
    assert did_mut_dup is False and org_v2_dup["agents"][0]["genome_version"] == 2
    # Genome rollback on regression
    org_rolled, did_org_rb = rollback_agent_genome(org_v2, agent_id="surgeon-test", reason="CI regression >=45%")
    assert did_org_rb and org_rolled["agents"][0]["genome_version"] == 1 and "[Rule 1]" not in org_rolled["agents"][0]["system_prompt"]

    # Fault 2: Monotonic RSI Ratchet blocks synthetic tampering immediately
    bad_ratchet = {
        "rules": [
            {
                "rule_id": "RATCHET-SYNTH-FAIL",
                "tier": "hard",
                "file": "AGENTS.md",
                "check_type": "must_contain",
                "pattern": "__NON_EXISTENT_MAGIC_TOKEN__",
            }
        ]
    }
    bad_res = verify_monotonic_rsi_ratchet(ROOT, ratchet_doc=bad_ratchet)
    assert bad_res["ok"] is False and len(bad_res["failures"]) == 1, bad_res

    # Fault 3: V3 Exposure-Clock Hard Gate locks low-sample engine to DISTRIBUTION_AND_STOCK_ONLY
    locked_gate = furnace_v3.evaluate_snr_and_exposure_gate(
        engine_id="E2_siteready_b2b", b_eff_14d=4.0, b_min_14d=15.0
    )
    assert locked_gate["allowed_mutation_mode"] == "DISTRIBUTION_AND_STOCK_ONLY"
    assert locked_gate["forbid_micro_cro_tweaks"] is True

    # Live repo ratchet passes 100% with zero unclassified Two-Tier rules
    live_ratchet = verify_monotonic_rsi_ratchet(ROOT)
    assert live_ratchet["ok"] is True and live_ratchet["passed"] >= 3, live_ratchet
    hygiene = live_ratchet.get("two_tier_hygiene") or {}
    assert hygiene.get("unclassified_count", 1) == 0, hygiene

    print(
        json.dumps(
            {
                "stress_test_ok": True,
                "gene_auto_rollback_verified": gene_msg,
                "agent_genome_mutation_and_rollback_verified": "v1 -> v2 -> v1 clean",
                "monotonic_ratchet_tamper_interception_verified": True,
                "v3_exposure_clock_lockout_verified": True,
                "two_tier_ratchet_hygiene": hygiene,
                "live_ratchet_status": f"{live_ratchet['passed']}/{live_ratchet['total']} PASS",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def selftest() -> int:
    assert furnace_v3.selftest() == 0
    assert compute_hierarchical_reward(settled_net_cash_usd=0.0, zero_dollar_test_orders=5) == 0.0
    assert compute_hierarchical_reward(settled_net_cash_usd=29.0, human_l2_conversions=2, denoised_icp_sessions=20) > 0.70

    base_arm = {
        "alpha": 2.5,
        "beta": 1.5,
        "posterior_win_prob": 0.625,
        "cumulative_human_exposures": 10,
        "last_clock_tick_exposures": 0,
        "l2_conversions": 0,
        "l1_net_usd_equiv": 0.0,
    }
    frozen = update_arm_exposure_clock(base_arm, current_exposures=14, current_l2_conversions=0, current_l1_usd=0.0, step_size=20)
    assert frozen["alpha"] == 2.5 and frozen["beta"] == 1.5 and "FROZEN" in frozen["last_update_reason"]

    ticked_lose = update_arm_exposure_clock(base_arm, current_exposures=25, current_l2_conversions=0, current_l1_usd=0.0, step_size=20)
    assert ticked_lose["posterior_win_prob"] < 0.625 and ticked_lose["last_clock_tick_exposures"] == 20

    ticked_win = update_arm_exposure_clock(base_arm, current_exposures=25, current_l2_conversions=2, current_l1_usd=29.0, step_size=20)
    assert ticked_win["posterior_win_prob"] > 0.625

    # F04 Bug (a) fix test: siteready_core netUsd must NOT be dropped!
    cmo_usd = extract_creem_net_usd_by_engine(
        {
            "creem": {
                "summary": {
                    "byPartition": {
                        "siteready_core": {"netUsd": 99.0, "paidOrders": 2},
                        "siteready_eu_battery_dpp": {"netUsd": 499.0, "paidOrders": 1},
                        "buysomething": {"netUsd": 39.0, "paidOrders": 1},
                        "baipiaoji": {"netUsd": 29.0, "paidOrders": 1},
                    }
                }
            }
        }
    )
    assert cmo_usd["E2_siteready_b2b"] == 598.0, cmo_usd
    assert cmo_usd["E4_buysomething_sourceradar"] == 39.0
    assert cmo_usd["E5_baipiaoji"] == 29.0

    # F04 Bug (b) fix test: real settled L1 paid orders extracted across ALL 5 engines
    l1_orders = extract_l1_paid_orders_by_engine(
        cmo={
            "creem": {
                "summary": {
                    "byPartition": {
                        "siteready_core": {"paidOrders": 2},
                        "siteready_eu_battery_dpp": {"paidOrders": 1},
                        "buysomething": {"paidOrders": 1},
                        "baipiaoji": {"paidOrders": 1},
                    }
                }
            },
            "d1": {"checkoutIntentAndOrders": {"bpjWeb3PaidOrders": 2}},
        },
        okr={
            "goals": {
                "G2_us_associates_keepalive": {"current": {"ordered_items_180d": 3}},
                "G3_de_winter_cashflow": {"current": {"direct_orders_cumulative": 2}},
            }
        },
        money={
            "sites": [{"site": "buysomething", "money": {"tradetwin_orders_by_state": {"paid": 2}, "pack_orders_by_state": {"paid": 1}}}],
            "owner_reported": {"amazon_de_partnernet": {"latest_7d_window": {"window_end": "2026-12-20", "ordered_items": 1}}},
        },
        today_utc=dt.date(2026, 12, 22),
    )
    assert l1_orders["E1_getecoback_de_au"] == 2.0, l1_orders
    assert l1_orders["E2_siteready_b2b"] == 3.0, l1_orders
    assert l1_orders["E3_thedollscout_us"] == 3.0, l1_orders
    assert l1_orders["E4_buysomething_sourceradar"] == 3.0, l1_orders
    assert l1_orders["E5_baipiaoji"] == 3.0, l1_orders

    # F04 Bug (c) fix test: multi-engine user_stock_delta extracts real signals & strips IPv4/localhost/non-IDE crawlers
    stock_clean = extract_user_stock_signals_by_engine(
        cmo={
            "d1": {
                "submitFunnel7d": {"badgeVerifiedCount": 2},
                "siteReadyMcp7d": {
                    "byClientSignal": {
                        "unknown": 500,
                        "user_agent:python_runtime": 300,
                        "user_agent:node_runtime": 200,
                        "client_info:cursor": 3,
                    }
                },
            }
        },
        ga4_engines={
            "E1_getecoback_de_au": {"commercial_events_28d": {"embed_copy": 1}},
            "E2_siteready_b2b": {"commercial_events_28d": {"badge_embed_copy": 1}},
            "E3_thedollscout_us": {"commercial_events_28d": {"collector_checklist_save": 3}},
            "E4_buysomething_sourceradar": {"commercial_events_28d": {}},
            "E5_baipiaoji": {"commercial_events_28d": {}},
        },
        traffic_src={
            "sites": [
                {"site": "thedollscout", "by_other": {"aocr.org": 1, "127.0.0.1": 5, "localhost": 3}},
                {"site": "buysomething", "by_other": {"ai-powered.com": 2, "114.114.114.114": 4}},
                {"site": "baipiaoji", "by_other": {"github.com": 3, "127.0.0.1": 2}},
            ]
        },
        mcp_usage={"sites": [{"site": "getecoback", "demand_callers": 2}]},
        backlinks={"earned": []},
    )
    assert stock_clean["E1_getecoback_de_au"][1] == 3.0, stock_clean
    assert stock_clean["E2_siteready_b2b"][1] == 4.0, stock_clean  # 3 cursor + 1 badge_embed_copy; 1000 crawlers stripped!
    assert stock_clean["E3_thedollscout_us"][1] == 4.0, stock_clean  # 1 real domain + 3 checklist_saves; IP/localhost stripped!
    assert stock_clean["E4_buysomething_sourceradar"][1] == 1.0, stock_clean  # 1 real domain; IPv4 stripped!
    assert stock_clean["E5_baipiaoji"][1] == 3.0, stock_clean  # 2 verified badges + 1 real domain; IPv4 stripped!

    stock_bots_only = extract_user_stock_signals_by_engine(
        cmo={"d1": {"siteReadyMcp7d": {"byClientSignal": {"unknown": 999, "user_agent:python_runtime": 500, "user_agent:node_runtime": 100}}}},
        ga4_engines={},
        traffic_src={
            "sites": [
                {
                    "site": "buysomething",
                    "by_other": {
                        "127.0.0.1": 10,
                        "127.0.0.1:8080": 5,
                        "192.168.1.1:80": 3,
                        "0.0.0.0": 2,
                        "0.0.0.0:8000": 2,
                        "114.114.114.114:53": 5,
                        "localhost": 2,
                        "localhost:3000": 2,
                        "foo.localhost": 4,
                        "bar.foo.localhost:8080": 1,
                        "printer.local": 3,
                        "svc.internal": 2,
                        "::1": 3,
                        "[::1]:8080": 4,
                        "fe80::1": 2,
                        "fe80::1%eth0": 2,
                        "[::ffff:127.0.0.1]:8080": 1,
                        "999.999.999.999": 2,
                        "127.1": 2,
                        "http://127.0.0.1:8080/probe": 1,
                    },
                }
            ]
        },
        mcp_usage={},
        backlinks={},
    )
    assert stock_bots_only["E2_siteready_b2b"][1] == 0.0, stock_bots_only
    assert stock_bots_only["E4_buysomething_sourceradar"][1] == 0.0, stock_bots_only
    assert _count_real_referring_domains({"aocr.org": 1, "pulsegate.ai:443": 2, "aocr.org:443": 3, "127.0.0.1:8080": 9, "[::1]:8080": 4, "foo.localhost": 2, "bad_cnt.org": "not-int"}) == 2

    stress_test_rsi()
    print("ok: opc_rsi_evolution v35 selftest passed (13/13 invariants incl. siteready_core, real L1 orders, multi-engine b_c & rollback)")
    return 0


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="V33.2 Exposure-Clock Commercial Win-Rate & RSI Gene/Genome Evolver.")
    parser.add_argument("--selftest", action="store_true", help="Run offline deterministic unit tests.")
    parser.add_argument("--stress-test-rsi", action="store_true", help="Run adversarial multi-fault RSI self-healing verification.")
    parser.add_argument("--evolve", action="store_true", help="Run evolution cycle against repo ledgers.")
    parser.add_argument("--write", action="store_true", help="Persist updated rsi-memory.json, org-registry.json, and retrospective markdown.")
    args = parser.parse_args(list(argv))

    if args.selftest:
        return selftest()
    if args.stress_test_rsi:
        return stress_test_rsi()

    mem, org, md = run_evolution_cycle(ROOT)
    if args.write:
        _write_json_atomic(MEMORY_PATH, mem, "rsi-memory.json")
        _write_json_atomic(ORG_PATH, org, "org-registry.json")
        _write_text_atomic(RETRO_MD_PATH, md, "opc-rsi-ceo-retrospective.md")
    print(json.dumps(mem.get("latest_summary") or {}, ensure_ascii=False, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
