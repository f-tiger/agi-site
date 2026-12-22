#!/usr/bin/env python3
"""Zero-Push Live Hot-Loader & V4 Inference Kernel Bridge for `f-tiger/evolutionary-furnace`.

Pure Python 3.12 standard library. Zero external dependencies, zero PII.
Allows MOSS-CEO, all 3 Tri-Cameral Houses (21:00 Rainmaker, 22:00 IC, 07:00 CRO),
and the L4A Watchdog to automatically pull and execute the LATEST `main` version of
private framework `f-tiger/evolutionary-furnace` at runtime WITHOUT waiting for a
static copy commit to be pushed to `agi-site`.

Resolution Priority (`load_latest_furnace_runtime`):
  1. `live_sibling_git:<sha>` — If `../evolutionary-furnace/.git` is mounted, fetches
     latest `origin/main` (fast-forwarding clean working trees) and loads `furnace` live.
  2. `live_gh_api:<sha>` — Fetches latest 40-hex `main` commit SHA from allowlisted
     `f-tiger/evolutionary-furnace` (via `$FURNACE_READ_TOKEN` or authenticated `gh api`),
     extracts only `furnace/*.py` into `/tmp/evolutionary-furnace-live/<sha>/pkg/`,
     audits every file with `ast.parse`, and dynamically imports `furnace` live.
  3. `embedded_v4_fallback` — Seamless offline / restricted-CI pure-stdlib V4 fallback
     so `agi-site` CI and air-gapped sandboxes never fail when cross-repo network is absent.

Usage:
  python3 tools/fleet/opc_furnace_v3_gates.py --selftest
  python3 tools/fleet/opc_furnace_v3_gates.py --probe-live
  python3 tools/fleet/opc_furnace_v3_gates.py --selftest --offline
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import importlib
import io
import json
import math
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from typing import Any, Mapping, Sequence


ALLOWLISTED_REPO = "f-tiger/evolutionary-furnace"
EMBEDDED_FALLBACK_VERSION = "0.3.0-embedded-v4"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
CACHE_BASE = Path(tempfile.gettempdir()) / "evolutionary-furnace-live"

THIS_DIR = Path(__file__).resolve().parent
ROOT = THIS_DIR.parents[1]
SIBLING_FURNACE = ROOT.parent / "evolutionary-furnace"

DEFAULT_B_MIN_PHASE_A = 15.0
DEFAULT_B_MIN_PHASE_B = 75.0
DEFAULT_SOFT_OSSIFICATION_LIMIT = 60

_RUNTIME_MODULE: Any = None
_RUNTIME_META: dict[str, Any] = {
    "framework_repo": ALLOWLISTED_REPO,
    "source_mode": "uninitialized",
    "version": EMBEDDED_FALLBACK_VERSION,
    "commit_sha": None,
}


def _validate_python_tree(pkg_dir: Path) -> bool:
    init_py = pkg_dir / "__init__.py"
    if not init_py.is_file():
        return False
    py_files = list(pkg_dir.glob("*.py"))
    if not py_files:
        return False
    for pf in py_files:
        try:
            ast.parse(pf.read_text(encoding="utf-8"), filename=str(pf))
        except Exception:
            return False
    return True


def _import_furnace_from_parent(parent_dir: Path) -> Any | None:
    pkg_dir = parent_dir / "furnace"
    if not _validate_python_tree(pkg_dir):
        return None
    parent_str = str(parent_dir.resolve())
    # Purge any prior `furnace` modules so hot-reload picks up the exact target directory
    for mod_name in [k for k in list(sys.modules.keys()) if k == "furnace" or k.startswith("furnace.")]:
        sys.modules.pop(mod_name, None)
    if parent_str in sys.path:
        sys.path.remove(parent_str)
    sys.path.insert(0, parent_str)
    try:
        mod = importlib.import_module("furnace")
        if not hasattr(mod, "evaluate_snr_and_descent_bound"):
            return None
        return mod
    except Exception:
        return None


def _try_load_sibling_git() -> tuple[Any, dict[str, Any]] | None:
    git_dir = SIBLING_FURNACE / ".git"
    if not git_dir.exists():
        return None
    try:
        subprocess.run(
            ["git", "-C", str(SIBLING_FURNACE), "fetch", "origin", "main", "--quiet"],
            capture_output=True,
            timeout=6,
            check=False,
        )
        status_proc = subprocess.run(
            ["git", "-C", str(SIBLING_FURNACE), "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=4,
            check=False,
        )
        if status_proc.returncode == 0 and not status_proc.stdout.strip():
            subprocess.run(
                ["git", "-C", str(SIBLING_FURNACE), "merge", "--ff-only", "origin/main", "--quiet"],
                capture_output=True,
                timeout=5,
                check=False,
            )
        sha_proc = subprocess.run(
            ["git", "-C", str(SIBLING_FURNACE), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=4,
            check=False,
        )
        sha = sha_proc.stdout.strip() if sha_proc.returncode == 0 else ""
    except Exception:
        sha = ""

    mod = _import_furnace_from_parent(SIBLING_FURNACE)
    if mod is None:
        return None
    ver = str(getattr(mod, "__version__", "0.1.0"))
    return mod, {
        "framework_repo": ALLOWLISTED_REPO,
        "source_mode": f"live_sibling_git:{sha[:12]}" if sha else "live_sibling_git",
        "version": ver,
        "commit_sha": sha or None,
    }


def _fetch_remote_sha_and_tarball() -> tuple[str, bytes | None] | None:
    token = (os.environ.get("FURNACE_READ_TOKEN") or "").strip()
    sha = ""

    if token:
        try:
            req = urllib.request.Request(
                f"https://api.github.com/repos/{ALLOWLISTED_REPO}/commits/main",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/vnd.github+json",
                    "User-Agent": "moss-furnace-hotloader",
                },
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                cand_sha = str(data.get("sha") or "").strip()
                if SHA_RE.fullmatch(cand_sha):
                    sha = cand_sha
        except Exception:
            sha = ""

    if not sha:
        try:
            proc = subprocess.run(
                ["gh", "api", f"repos/{ALLOWLISTED_REPO}/commits/main", "--jq", ".sha"],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
            cand_sha = proc.stdout.strip() if proc.returncode == 0 else ""
            if SHA_RE.fullmatch(cand_sha):
                sha = cand_sha
        except Exception:
            sha = ""

    if not SHA_RE.fullmatch(sha):
        return None

    cached_pkg = CACHE_BASE / sha / "pkg" / "furnace" / "__init__.py"
    if cached_pkg.is_file():
        return sha, None

    if token:
        try:
            req_tar = urllib.request.Request(
                f"https://api.github.com/repos/{ALLOWLISTED_REPO}/tarball/{sha}",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/vnd.github+json",
                    "User-Agent": "moss-furnace-hotloader",
                },
            )
            with urllib.request.urlopen(req_tar, timeout=12) as resp:
                return sha, resp.read()
        except Exception:
            pass

    try:
        proc_tar = subprocess.run(
            ["gh", "api", f"repos/{ALLOWLISTED_REPO}/tarball/{sha}"],
            capture_output=True,
            timeout=12,
            check=False,
        )
        if proc_tar.returncode == 0 and proc_tar.stdout:
            return sha, proc_tar.stdout
    except Exception:
        pass
    return None


def _try_load_remote_gh_api() -> tuple[Any, dict[str, Any]] | None:
    fetched = _fetch_remote_sha_and_tarball()
    if fetched is None:
        return None
    sha, tar_bytes = fetched
    target_parent = CACHE_BASE / sha / "pkg"
    target_furnace = target_parent / "furnace"

    if tar_bytes is not None:
        tmp_dir = CACHE_BASE / f"{sha}.extracting.{os.getpid()}"
        tmp_furnace = tmp_dir / "furnace"
        tmp_furnace.mkdir(parents=True, exist_ok=True)
        try:
            with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz") as tf:
                for member in tf.getmembers():
                    if not member.isfile():
                        continue
                    parts = Path(member.name).parts
                    # Top-level folder in GitHub tarball is <owner>-<repo>-<shortsha>/furnace/<file>.py
                    if len(parts) == 3 and parts[1] == "furnace" and parts[2].endswith(".py"):
                        fname = parts[2]
                        if "/" in fname or "\\" in fname or fname.startswith("."):
                            continue
                        fobj = tf.extractfile(member)
                        if fobj is None:
                            continue
                        code_txt = fobj.read().decode("utf-8")
                        ast.parse(code_txt, filename=fname)
                        (tmp_furnace / fname).write_text(code_txt, encoding="utf-8")
            if not _validate_python_tree(tmp_furnace):
                return None
            target_parent.mkdir(parents=True, exist_ok=True)
            if not target_furnace.exists():
                os.replace(tmp_furnace, target_furnace)
        except Exception:
            return None

    mod = _import_furnace_from_parent(target_parent)
    if mod is None:
        return None
    ver = str(getattr(mod, "__version__", "0.1.0"))
    return mod, {
        "framework_repo": ALLOWLISTED_REPO,
        "source_mode": f"live_gh_api:{sha[:12]}",
        "version": ver,
        "commit_sha": sha,
    }


def load_latest_furnace_runtime(
    *,
    prefer_remote_only: bool = False,
    force_offline: bool = False,
    force_reload: bool = False,
) -> dict[str, Any]:
    """Resolves and hot-loads the latest `f-tiger/evolutionary-furnace` version."""
    global _RUNTIME_MODULE, _RUNTIME_META
    if not force_reload and _RUNTIME_META["source_mode"] != "uninitialized" and not prefer_remote_only and not force_offline:
        return dict(_RUNTIME_META)

    if not force_offline:
        if not prefer_remote_only:
            sib = _try_load_sibling_git()
            if sib is not None:
                _RUNTIME_MODULE, _RUNTIME_META = sib
                return dict(_RUNTIME_META)
        rem = _try_load_remote_gh_api()
        if rem is not None:
            _RUNTIME_MODULE, _RUNTIME_META = rem
            return dict(_RUNTIME_META)

    _RUNTIME_MODULE = None
    _RUNTIME_META = {
        "framework_repo": ALLOWLISTED_REPO,
        "source_mode": "embedded_v4_fallback",
        "version": EMBEDDED_FALLBACK_VERSION,
        "commit_sha": None,
    }
    return dict(_RUNTIME_META)


def get_furnace_runtime_metadata() -> dict[str, Any]:
    if _RUNTIME_META["source_mode"] == "uninitialized":
        load_latest_furnace_runtime()
    return dict(_RUNTIME_META)


def _ensure_loaded() -> Any:
    if _RUNTIME_META["source_mode"] == "uninitialized":
        load_latest_furnace_runtime()
    return _RUNTIME_MODULE


# ============================================================================
# V3 + V4 Unified API (Delegates to Live Hot-Loaded `furnace` -> Embedded Fallback)
# ============================================================================


def compute_kish_effective_sample_size(
    raw_exposures: float,
    *,
    human_purity: float = 1.0,
    icp_match: float = 1.0,
    weight_cv: float = 0.0,
) -> float:
    mod = _ensure_loaded()
    if mod is not None and hasattr(mod, "compute_kish_effective_sample_size"):
        return round(
            float(
                mod.compute_kish_effective_sample_size(
                    raw_exposures,
                    purity=human_purity,
                    target_match=icp_match,
                    weight_cv=weight_cv,
                )
            ),
            2,
        )
    n = max(0.0, float(raw_exposures))
    pi = min(1.0, max(0.0, float(human_purity)))
    q = min(1.0, max(0.0, float(icp_match)))
    cv = max(0.0, float(weight_cv))
    return round(n * pi * q / (1.0 + cv * cv), 2)


def compute_min_sample_size_nonzero(target_cvr: float = 0.02, alpha: float = 0.05) -> int:
    mod = _ensure_loaded()
    if mod is not None and hasattr(mod, "compute_min_sample_size_nonzero"):
        return int(mod.compute_min_sample_size_nonzero(target_rate=target_cvr, alpha=alpha))
    p = min(0.99, max(1e-4, float(target_cvr)))
    a = min(0.5, max(1e-4, float(alpha)))
    return int(math.ceil(math.log(a) / math.log(1.0 - p)))


def evaluate_snr_and_exposure_gate(
    *,
    engine_id: str,
    b_eff_14d: float,
    b_min_14d: float = DEFAULT_B_MIN_PHASE_A,
    pipe_broken: bool = False,
    expected_cvr_lift: float = 0.03,
    baseline_cvr: float = 0.02,
    relative_verifier_bias: float = 0.15,
) -> dict[str, Any]:
    mod = _ensure_loaded()
    if mod is not None and hasattr(mod, "evaluate_snr_and_descent_bound"):
        res = mod.evaluate_snr_and_descent_bound(
            arm_or_engine_id=engine_id,
            b_eff=b_eff_14d,
            b_min=b_min_14d,
            pipe_broken=pipe_broken,
            expected_lift=expected_cvr_lift,
            baseline_rate=baseline_cvr,
            relative_verifier_bias=relative_verifier_bias,
        )
        d = res.to_dict()
        return {
            "engine_id": engine_id,
            "b_eff_14d": d["b_eff"],
            "b_min_14d": d["b_min"],
            "sample_sufficiency_ratio": d["sample_sufficiency_ratio"],
            "snr": d["snr"],
            "normalized_descent_efficiency": d["normalized_descent_efficiency"],
            "pipe_broken": d["pipe_broken"],
            "allowed_mutation_mode": d["allowed_mutation_mode"],
            "forbid_micro_cro_tweaks": d["forbid_micro_policy_tweaks"],
            "reason": d["reason"],
        }

    b_eff = max(0.0, float(b_eff_14d))
    b_min = max(1.0, float(b_min_14d))
    p_bar = min(0.95, max(0.005, baseline_cvr + 0.5 * expected_cvr_lift))
    sigma_sq = max(1e-6, p_bar * (1.0 - p_bar))
    grad_sq = max(1e-8, float(expected_cvr_lift) ** 2)
    snr = round((b_eff * grad_sq) / sigma_sq, 4)
    bias = max(0.0, float(relative_verifier_bias))
    signal_factor = max(0.0, 1.0 - bias) ** 2
    denom = 1.0 + bias * bias + (1.0 / max(snr, 1e-6))
    normalized_descent_efficiency = round(signal_factor / denom, 4) if b_eff > 0 else 0.0

    if pipe_broken:
        mode = "FAST_CLOCK_PIPE_REPAIR_ONLY"
        allow_micro_cro = False
        reason = "Stage-0 pipe broken: halt commercial policy updates until deterministic probes are green."
    elif b_eff < b_min:
        mode = "DISTRIBUTION_AND_STOCK_ONLY"
        allow_micro_cro = False
        reason = (
            f"Exposure-Clock lockout (B_eff={b_eff:.1f} < B_min={b_min:.1f}, SNR={snr:.4f}): "
            "forbid micro-UI/copy/button CRO tweaks; route 100% compute to S_c indexation & K_t stock."
        )
    else:
        mode = "FULL_POLICY_AND_CONVERSION_EVOLUTION"
        allow_micro_cro = True
        reason = (
            f"Exposure-Clock unlocked (B_eff={b_eff:.1f} >= B_min={b_min:.1f}, SNR={snr:.4f}): "
            "authorized for conversion-closing and trust-region policy evolution."
        )

    return {
        "engine_id": engine_id,
        "b_eff_14d": round(b_eff, 2),
        "b_min_14d": round(b_min, 2),
        "sample_sufficiency_ratio": round(b_eff / b_min, 3),
        "snr": snr,
        "normalized_descent_efficiency": normalized_descent_efficiency,
        "pipe_broken": bool(pipe_broken),
        "allowed_mutation_mode": mode,
        "forbid_micro_cro_tweaks": not allow_micro_cro,
        "reason": reason,
    }


def evaluate_flywheel_bc(
    *,
    engine_id: str,
    stock_unit: str,
    current_stock_k: float,
    new_stock_delta_28d: float,
    exposures_28d: float,
    decay_rate_delta: float = 0.05,
    authority_elasticity: float = 0.35,
) -> dict[str, Any]:
    mod = _ensure_loaded()
    if mod is not None and hasattr(mod, "evaluate_flywheel_criticality"):
        res = mod.evaluate_flywheel_criticality(
            entity_id=engine_id,
            stock_unit=stock_unit,
            current_stock_k=current_stock_k,
            new_stock_delta=new_stock_delta_28d,
            exposures=exposures_28d,
            decay_rate_delta=decay_rate_delta,
            authority_elasticity=authority_elasticity,
        )
        d = res.to_dict()
        return {
            "engine_id": engine_id,
            "stock_unit": d["stock_unit"],
            "current_stock_k": d["current_stock_k"],
            "new_stock_delta_28d": d["new_stock_delta"],
            "exposures_28d": round(float(exposures_28d), 1),
            "b_c_per_100_humans": d["b_c_per_100_exposures"],
            "compounding_index": d["compounding_index"],
            "flywheel_regime": d["flywheel_regime"],
        }

    exp = max(0.0, float(exposures_28d))
    delta_k = max(0.0, float(new_stock_delta_28d))
    b_c_per_100 = round((delta_k / exp) * 100.0, 3) if exp > 0 else 0.0
    b_c = b_c_per_100 / 100.0
    compounding_index = (
        round(
            (authority_elasticity * b_c * max(1.0, exp / max(1.0, current_stock_k)))
            / max(1e-4, decay_rate_delta),
            3,
        )
        if exp > 0 and b_c > 0
        else 0.0
    )
    if b_c_per_100 <= 0.0:
        regime = "ZERO_FLYWHEEL_NEEDS_HOOK"
    elif compounding_index >= 1.0:
        regime = "SUPERCRITICAL_COMPOUNDING"
    else:
        regime = "SUBCRITICAL_GROWING"
    return {
        "engine_id": engine_id,
        "stock_unit": stock_unit,
        "current_stock_k": round(float(current_stock_k), 2),
        "new_stock_delta_28d": round(delta_k, 2),
        "exposures_28d": round(exp, 1),
        "b_c_per_100_humans": b_c_per_100,
        "compounding_index": compounding_index,
        "flywheel_regime": regime,
    }


def audit_two_tier_ratchet_hygiene(
    rules: Sequence[dict[str, Any]],
    *,
    today_utc: dt.date | None = None,
    soft_limit: int = DEFAULT_SOFT_OSSIFICATION_LIMIT,
) -> dict[str, Any]:
    today = today_utc or dt.datetime.now(dt.timezone.utc).date()
    hard_ids: list[str] = []
    soft_ids: list[str] = []
    unclassified_ids: list[str] = []
    stale_soft_due: list[dict[str, str]] = []

    for r in rules:
        if not isinstance(r, dict):
            continue
        rid = str(r.get("rule_id") or "UNKNOWN")
        tier = str(r.get("tier") or "").strip().lower()
        if tier == "hard":
            hard_ids.append(rid)
        elif tier == "soft":
            soft_ids.append(rid)
            review_after = str(r.get("review_after") or "").strip()
            if not review_after:
                stale_soft_due.append({"rule_id": rid, "review_after": "MISSING_DATE"})
            else:
                try:
                    due = dt.date.fromisoformat(review_after[:10])
                    if due <= today:
                        stale_soft_due.append({"rule_id": rid, "review_after": review_after[:10]})
                except ValueError:
                    stale_soft_due.append({"rule_id": rid, "review_after": f"INVALID:{review_after}"})
        else:
            unclassified_ids.append(rid)

    ossification_risk = (
        len(soft_ids) > soft_limit
        or len(stale_soft_due) > 10
        or len(unclassified_ids) > 0
    )
    return {
        "hard_count": len(hard_ids),
        "soft_count": len(soft_ids),
        "unclassified_count": len(unclassified_ids),
        "unclassified_ids": unclassified_ids,
        "stale_soft_due_count": len(stale_soft_due),
        "stale_soft_due": stale_soft_due,
        "soft_limit": soft_limit,
        "ossification_risk": ossification_risk,
    }


def fuse_multisensor_exposures(
    *,
    entity_id: str,
    window_days: float = 14.0,
    ga4_external_engaged: float = 0.0,
    cookieless_verified_intent_events: float = 0.0,
    edge_d1_human_events: float = 0.0,
    bot_contamination_rate: float = 0.0,
    icp_match: float = 1.0,
) -> dict[str, Any]:
    mod = _ensure_loaded()
    if mod is not None and hasattr(mod, "fuse_multisensor_exposures"):
        return mod.fuse_multisensor_exposures(
            entity_id=entity_id,
            window_days=window_days,
            ga4_external_engaged=ga4_external_engaged,
            cookieless_verified_intent_events=cookieless_verified_intent_events,
            edge_d1_human_events=edge_d1_human_events,
            bot_contamination_rate=bot_contamination_rate,
            icp_match=icp_match,
        ).to_dict()

    w = max(1.0, float(window_days))
    purity = min(1.0, max(0.0, 1.0 - float(bot_contamination_rate)))
    q = min(1.0, max(0.0, float(icp_match)))
    s_ga4 = max(0.0, float(ga4_external_engaged)) * purity * q
    s_intent = max(0.0, float(cookieless_verified_intent_events)) * purity * q
    s_edge = max(0.0, float(edge_d1_human_events)) * purity * q
    dominant, best_val = max(
        [("ga4_external_engaged", s_ga4), ("cookieless_verified_intent", s_intent), ("edge_d1_human", s_edge)],
        key=lambda x: x[1],
    )
    return {
        "entity_id": entity_id,
        "window_days": round(w, 2),
        "ga4_external_engaged": round(s_ga4, 2),
        "cookieless_verified_intent": round(s_intent, 2),
        "edge_d1_human": round(s_edge, 2),
        "fused_b_eff": round(best_val, 2),
        "daily_arrival_rate": round(best_val / w, 4),
        "dominant_sensor": dominant,
        "cookieless_rescued": (s_ga4 < 1.0) and (best_val >= 1.0),
    }


def _fb_poisson_tail_ge(k_min: int, lam: float) -> float:
    if k_min <= 0:
        return 1.0
    if lam <= 0.0:
        return 0.0
    if lam >= k_min + 6.0 * math.sqrt(max(1.0, float(k_min))) + 25.0:
        return 1.0
    cdf_lt = 0.0
    for k in range(k_min):
        lp = -lam + k * math.log(lam) - math.lgamma(k + 1.0)
        if lp > -700.0:
            cdf_lt += math.exp(lp)
    return round(min(1.0, max(0.0, 1.0 - cdf_lt)), 4)


def evaluate_ex_ante_bet_feasibility(
    *,
    bet_or_pain_id: str,
    entity_id: str,
    action_kind: str,
    sensor_instrumented: bool,
    sensor_truncated_top_k: bool = False,
    rate_7d_per_day: float = 0.0,
    rate_28d_per_day: float = 0.0,
    parent_hub_rate_per_day: float = 0.0,
    bridge_transfer_elasticity: float = 0.08,
    window_days: float = 14.0,
    b_min: float = 15.0,
    min_power: float = 0.60,
) -> dict[str, Any]:
    mod = _ensure_loaded()
    if mod is not None and hasattr(mod, "evaluate_ex_ante_bet_feasibility"):
        return mod.evaluate_ex_ante_bet_feasibility(
            bet_or_pain_id=bet_or_pain_id,
            entity_id=entity_id,
            action_kind=action_kind,
            sensor_instrumented=sensor_instrumented,
            sensor_truncated_top_k=sensor_truncated_top_k,
            rate_7d_per_day=rate_7d_per_day,
            rate_28d_per_day=rate_28d_per_day,
            parent_hub_rate_per_day=parent_hub_rate_per_day,
            bridge_transfer_elasticity=bridge_transfer_elasticity,
            window_days=window_days,
            b_min=b_min,
            min_power=min_power,
        ).to_dict()

    observable = bool(sensor_instrumented) and (not bool(sensor_truncated_top_k))
    lam_day = (
        0.60 * max(0.0, float(rate_7d_per_day))
        + 0.40 * max(0.0, float(rate_28d_per_day))
        + max(0.0, float(bridge_transfer_elasticity)) * max(0.0, float(parent_hub_rate_per_day))
    )
    eff_h = min(max(1.0, float(window_days)), 14.0)
    exp_win = lam_day * eff_h
    power = _fb_poisson_tail_ge(max(1, int(math.ceil(float(b_min)))), exp_win)
    if not observable:
        dec, feas, rsn = "BLOCK_MISSING_TELEMETRY", False, "Target metric uninstrumented or truncated."
    elif action_kind == "conversion_or_offer" and power < float(min_power):
        dec, feas, rsn = "REROUTE_TO_DISTRIBUTION_STOCK", False, f"Poisson power {power:.2%} < {float(min_power):.0%}."
    else:
        dec, feas, rsn = "ALLOW_LAUNCH", True, f"Powered (expected={exp_win:.1f}, power={power:.2%})."
    return {
        "bet_or_pain_id": bet_or_pain_id,
        "entity_id": entity_id,
        "action_kind": action_kind,
        "sensor_observable": observable,
        "estimated_daily_rate": round(lam_day, 4),
        "expected_window_exposures": round(exp_win, 2),
        "b_min": round(float(b_min), 2),
        "poisson_power_ge_b_min": power,
        "feasible": feas,
        "decision": dec,
        "reason": rsn,
    }


def evaluate_sequential_bet_checkpoint(
    *,
    bet_id: str,
    entity_id: str,
    elapsed_days: float,
    total_window_days: float,
    observed_exposures: int,
    observed_successes: int,
    target_rate: float,
    min_total_successes: int = 1,
    b_min: float = 15.0,
    fallback_daily_rate: float | None = None,
) -> dict[str, Any]:
    mod = _ensure_loaded()
    if mod is not None and hasattr(mod, "evaluate_sequential_bet_checkpoint"):
        return mod.evaluate_sequential_bet_checkpoint(
            bet_id=bet_id,
            entity_id=entity_id,
            elapsed_days=elapsed_days,
            total_window_days=total_window_days,
            observed_exposures=observed_exposures,
            observed_successes=observed_successes,
            target_rate=target_rate,
            min_total_successes=min_total_successes,
            b_min=b_min,
            fallback_daily_rate=fallback_daily_rate,
        ).to_dict()

    el = max(0.0, float(elapsed_days))
    tot_w = max(1.0, float(total_window_days))
    rem_d = max(0.0, tot_w - el)
    n_obs = max(0, int(observed_exposures))
    s_obs = max(0, min(n_obs, int(observed_successes)))
    tgt = min(0.99, max(1e-4, float(target_rate)))
    a_post = 0.5 + s_obs
    b_post = 9.5 + (n_obs - s_obs)
    p_mean = round(a_post / (a_post + b_post), 4)
    emp_r = (n_obs / el) if el >= 1.0 and n_obs > 0 else (
        float(fallback_daily_rate) if fallback_daily_rate is not None else 0.0
    )
    m_rem = min(400, max(0, int(round(emp_r * rem_d))))

    def _lb(a: float, b: float) -> float:
        return math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)

    # Midpoint integral for P(Beta >= tgt)
    h = (1.0 - tgt) / 160.0
    lb0 = _lb(a_post, b_post)
    p_above = 0.0
    for i in range(160):
        x = tgt + (i + 0.5) * h
        lp = (a_post - 1.0) * math.log(x) + (b_post - 1.0) * math.log(1.0 - x) - lb0
        if lp > -700.0:
            p_above += math.exp(lp)
    p_above = round(min(1.0, max(0.0, p_above * h)), 4)

    tot_proj = n_obs + m_rem
    if tot_proj <= 0:
        ppos = 0.0
    else:
        req_s = max(int(min_total_successes), int(math.ceil(tgt * tot_proj - 1e-9)))
        min_k = max(0, req_s - s_obs)
        ppos_acc = 0.0
        for k in range(min_k, m_rem + 1):
            lc = math.lgamma(m_rem + 1.0) - math.lgamma(k + 1.0) - math.lgamma(m_rem - k + 1.0)
            lp = lc + _lb(a_post + k, b_post + m_rem - k) - lb0
            if lp > -700.0:
                ppos_acc += math.exp(lp)
        ppos = round(min(1.0, max(0.0, ppos_acc)), 4)

    zero_cut = max(4.0, -math.log(0.01) / (max(1.0, float(b_min)) / 14.0))
    if n_obs >= int(math.ceil(b_min)) and s_obs >= min_total_successes and p_above >= 0.975:
        dec, saved, rsn = "EARLY_COMMIT_SUPERIORITY", round(rem_d, 2), "Superiority reached early."
    elif el >= zero_cut and n_obs == 0:
        dec, saved, rsn = "EARLY_ABORT_ZERO_ARRIVAL", round(rem_d, 2), "Zero arrivals past Poisson p<0.01 cutoff."
    elif (n_obs >= max(8, int(math.ceil(0.35 * b_min))) or el >= 0.5 * tot_w) and ppos < 0.08:
        dec, saved, rsn = "EARLY_STOP_FUTILITY", round(rem_d, 2), f"Futility stop (PPoS={ppos:.2%} < 8%)."
    else:
        dec, saved, rsn = "CONTINUE_OBSERVING", 0.0, f"In-flight (PPoS={ppos:.2%})."
    return {
        "bet_id": bet_id,
        "entity_id": entity_id,
        "elapsed_days": round(el, 2),
        "remaining_days": round(rem_d, 2),
        "observed_exposures": n_obs,
        "observed_successes": s_obs,
        "target_rate": tgt,
        "posterior_mean_rate": p_mean,
        "posterior_prob_above_target": p_above,
        "predictive_prob_of_success_ppos": ppos,
        "expected_remaining_exposures": m_rem,
        "decision": dec,
        "days_saved_estimate": saved,
        "reason": rsn,
    }


def evaluate_causal_funnel_cascade(
    *,
    entity_id: str,
    l3_exposures_28d: float,
    l2_intents_28d: float,
    l1_paid_orders_28d: float,
    net_ticket_usd: float,
    monetization_rail_wired: bool = True,
    b_min_14d: float = 15.0,
) -> dict[str, Any]:
    mod = _ensure_loaded()
    if mod is not None and hasattr(mod, "evaluate_causal_funnel_cascade"):
        return mod.evaluate_causal_funnel_cascade(
            entity_id=entity_id,
            l3_exposures_28d=l3_exposures_28d,
            l2_intents_28d=l2_intents_28d,
            l1_paid_orders_28d=l1_paid_orders_28d,
            net_ticket_usd=net_ticket_usd,
            monetization_rail_wired=monetization_rail_wired,
            b_min_14d=b_min_14d,
        ).to_dict()

    l3 = max(0.0, float(l3_exposures_28d))
    l2 = max(0.0, min(l3 if l3 > 0 else float(l2_intents_28d), float(l2_intents_28d)))
    l1 = max(0.0, float(l1_paid_orders_28d))
    p32 = (1.0 + l2) / (20.0 + l3)
    p21 = ((0.8 + l1) / (20.0 + max(0.0, l2))) if monetization_rail_wired else 0.0
    trust_w = min(1.0, p21 / 0.04) if monetization_rail_wired else 0.0
    usd_100 = 100.0 * p32 * p21 * max(0.0, float(net_ticket_usd))
    usd_day = (l3 / 28.0) * p32 * p21 * max(0.0, float(net_ticket_usd))
    if not monetization_rail_wired:
        bn = "MONETIZATION_RAIL_UNWIRED"
    elif (l3 * 0.5) < float(b_min_14d):
        bn = "STAGE_1_TRAFFIC_STARVED"
    elif l2 < max(2.0, 0.03 * l3):
        bn = "L3_TO_L2_HOOK_LEAK"
    elif l1 <= 0.0:
        bn = "L2_TO_L1_CHECKOUT_CLOSING_LEAK"
    else:
        bn = "HEALTHY_SCALE_FLYWHEEL"
    return {
        "entity_id": entity_id,
        "l3_exposures": round(l3, 2),
        "l2_intents": round(l2, 2),
        "l1_paid_orders": round(l1, 2),
        "net_ticket_usd": round(float(net_ticket_usd), 2),
        "monetization_rail_wired": bool(monetization_rail_wired),
        "p_l3_to_l2_mean": round(p32, 4),
        "p_l2_to_l1_mean": round(p21, 4),
        "l2_surrogate_trust_weight": round(trust_w, 4),
        "expected_usd_per_100_exposures": round(usd_100, 3),
        "expected_usd_per_day": round(usd_day, 4),
        "primary_bottleneck": bn,
    }


def score_action_ids_velocity(
    *,
    action_id: str,
    entity_id: str,
    expected_delta_usd_30d: float,
    expected_delta_stock: float,
    daily_arrival_rate: float,
    b_min: float = 15.0,
    ship_days: float = 0.5,
    attribution_lag_days: float = 2.0,
    arm_alpha: float = 1.0,
    arm_beta: float = 1.0,
    expected_delta_daily_arrival_rate: float = 0.0,
    action_kind: str = "policy_or_offer",
    target_daily_arrival_rate: float = 3.5,
) -> dict[str, Any]:
    mod = _ensure_loaded()
    if mod is not None and hasattr(mod, "score_action_ids_velocity"):
        try:
            return mod.score_action_ids_velocity(
                action_id=action_id,
                entity_id=entity_id,
                expected_delta_usd_30d=expected_delta_usd_30d,
                expected_delta_stock=expected_delta_stock,
                daily_arrival_rate=daily_arrival_rate,
                b_min=b_min,
                ship_days=ship_days,
                attribution_lag_days=attribution_lag_days,
                arm_alpha=arm_alpha,
                arm_beta=arm_beta,
                expected_delta_daily_arrival_rate=expected_delta_daily_arrival_rate,
                action_kind=action_kind,
                target_daily_arrival_rate=target_daily_arrival_rate,
            ).to_dict()
        except TypeError:
            pass

    raw_rate = max(0.0, float(daily_arrival_rate))
    eff_rate = max(0.25, raw_rate + 0.5 * max(0.0, float(expected_delta_daily_arrival_rate)))
    tau = max(1.0, float(ship_days) + min(30.0, float(b_min) / eff_rate) + float(attribution_lag_days))
    tgt_rate = max(0.5, float(target_daily_arrival_rate))
    famine_idx = max(0.0, min(1.0, 1.0 - (raw_rate / tgt_rate)))
    arrival_bonus_usd = max(0.0, float(expected_delta_daily_arrival_rate)) * 30.0 * (1.0 + 2.5 * famine_idx) * 5.0
    val_num = max(0.0, float(expected_delta_usd_30d)) + 5.0 * max(0.0, float(expected_delta_stock)) + arrival_bonus_usd
    n_p = max(2.0, float(arm_alpha) + float(arm_beta))
    p = float(arm_alpha) / n_p
    unc = round(min(1.0, max(0.0, math.sqrt(((p * (1.0 - p)) / (n_p + 1.0)) * 12.0))), 4)
    ui_penalty = 0.15 if (action_kind == "micro_ui_or_internal_link" and raw_rate < (float(b_min) / 14.0)) else 1.0
    v_vel = (val_num / tau) * ui_penalty
    i_vel = ((8.0 * unc) / tau) * ui_penalty
    return {
        "action_id": action_id,
        "entity_id": entity_id,
        "expected_delta_usd_30d": round(float(expected_delta_usd_30d), 3),
        "expected_delta_stock": round(float(expected_delta_stock), 3),
        "posterior_uncertainty_bits": unc,
        "expected_resolve_days": round(tau, 2),
        "value_velocity_per_day": round(v_vel, 4),
        "info_velocity_per_day": round(i_vel, 4),
        "ids_velocity_index": round(v_vel + i_vel, 4),
    }


def evaluate_traffic_famine_regime(
    *,
    entity_id: str,
    b_eff_14d: float,
    b_min_14d: float = 15.0,
    target_daily_arrival_rate: float = 3.5,
) -> dict[str, Any]:
    mod = _ensure_loaded()
    if mod is not None and hasattr(mod, "evaluate_traffic_famine_regime"):
        return mod.evaluate_traffic_famine_regime(
            entity_id=entity_id,
            b_eff_14d=b_eff_14d,
            b_min_14d=b_min_14d,
            target_daily_arrival_rate=target_daily_arrival_rate,
        ).to_dict()

    b_eff = max(0.0, float(b_eff_14d))
    b_min = max(1.0, float(b_min_14d))
    lam = b_eff / 14.0
    min_viable = b_min / 14.0
    tgt = max(min_viable, float(target_daily_arrival_rate))
    famine_idx = round(max(0.0, min(1.0, 1.0 - (lam / tgt))), 4)
    mult = round(1.0 + 2.5 * famine_idx, 4)

    if b_eff < b_min:
        return {
            "entity_id": entity_id,
            "daily_arrival_rate": round(lam, 4),
            "target_daily_arrival_rate": round(tgt, 4),
            "min_viable_daily_rate": round(min_viable, 4),
            "famine_severity_index": famine_idx,
            "regime": "SEVERE_TRAFFIC_FAMINE",
            "forbid_on_site_micro_ui": True,
            "arrival_gain_multiplier": mult,
            "mandatory_action_classes": [
                "off_site_dr96_ecosystem_parasite",
                "winning_query_indexnow_geo_expansion",
                "crawl_budget_noindex_pruning",
                "reciprocal_backlink_bc_flywheel",
            ],
            "reason": (
                f"B_eff_14d={b_eff:.1f} < B_min={b_min:.1f} ({lam:.2f}/day): "
                "SEVERE_TRAFFIC_FAMINE — 100% micro-UI/self-link lockout; mandate external traffic acquisition."
            ),
        }
    if lam < tgt:
        return {
            "entity_id": entity_id,
            "daily_arrival_rate": round(lam, 4),
            "target_daily_arrival_rate": round(tgt, 4),
            "min_viable_daily_rate": round(min_viable, 4),
            "famine_severity_index": famine_idx,
            "regime": "MODERATE_TRAFFIC_DEFICIT",
            "forbid_on_site_micro_ui": False,
            "arrival_gain_multiplier": mult,
            "mandatory_action_classes": [
                "winning_query_indexnow_geo_expansion",
                "reciprocal_backlink_bc_flywheel",
                "trafficked_hub_l2_to_l1_closing",
            ],
            "reason": f"Arrival rate {lam:.2f}/day < target {tgt:.2f}/day: prioritize external arrival expansion.",
        }
    return {
        "entity_id": entity_id,
        "daily_arrival_rate": round(lam, 4),
        "target_daily_arrival_rate": round(tgt, 4),
        "min_viable_daily_rate": round(min_viable, 4),
        "famine_severity_index": 0.0,
        "regime": "TRAFFIC_HEALTHY_SCALE",
        "forbid_on_site_micro_ui": False,
        "arrival_gain_multiplier": 1.0,
        "mandatory_action_classes": ["joint_distribution_and_conversion_scale"],
        "reason": f"Arrival rate {lam:.2f}/day >= target {tgt:.2f}/day: healthy scale regime.",
    }


def audit_commit_traffic_discipline(
    commits: Sequence[Mapping[str, Any]],
    entity_famine_regimes: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    mod = _ensure_loaded()
    if mod is not None and hasattr(mod, "audit_commit_traffic_discipline"):
        return mod.audit_commit_traffic_discipline(commits, entity_famine_regimes).to_dict()

    famine_locked = {
        str(eid)
        for eid, reg in entity_famine_regimes.items()
        if bool((reg or {}).get("forbid_on_site_micro_ui"))
    }
    ext_ids: list[str] = []
    famine_ui_ids: list[str] = []
    for c in commits:
        cid = str(c.get("commit_id") or c.get("sha") or "unknown")
        eids = [str(e) for e in (c.get("entity_ids") or []) if e]
        has_ext = bool(c.get("has_external_acquisition"))
        ui_only = bool(c.get("has_on_site_ui_only")) and (not has_ext)
        if has_ext:
            ext_ids.append(cid)
        elif ui_only and eids and all(e in famine_locked for e in eids):
            famine_ui_ids.append(cid)

    violated = len(famine_ui_ids) > 0 and len(ext_ids) == 0
    if len(commits) == 0:
        ceiling = "D"
        rsn = "Zero non-bot commits in evaluation window: idle period capped at Grade D."
    elif violated:
        ceiling = "C"
        rsn = (
            f"Traffic-Famine violation: {len(famine_ui_ids)} commit(s) ({famine_ui_ids[:3]}) touched only "
            "on-site UI/internal links on SEVERE_TRAFFIC_FAMINE entities with 0 external acquisition ships."
        )
    elif len(famine_ui_ids) > 0 and len(famine_ui_ids) > len(ext_ids):
        ceiling = "B"
        rsn = f"Partial self-circulation drag ({len(famine_ui_ids)} famine UI > {len(ext_ids)} external); cap at B."
    else:
        ceiling = "A"
        rsn = f"Traffic-First discipline satisfied (external_acquisition_commits={len(ext_ids)}, famine_ui_churn={len(famine_ui_ids)})."
    return {
        "total_commits_evaluated": len(commits),
        "external_acquisition_commit_ids": ext_ids,
        "famine_self_circulation_ui_commit_ids": famine_ui_ids,
        "famine_discipline_violated": violated,
        "recommended_grade_ceiling": ceiling,
        "reason": rsn,
    }


def allocate_velocity_thompson(
    engine_profiles: Mapping[str, Mapping[str, float]],
    *,
    current_weights: Mapping[str, int] | None = None,
    min_weight: int = 5,
    max_weight: int = 55,
    max_delta_per_cycle: int = 20,
    seed: int | None = 42,
) -> dict[str, int]:
    mod = _ensure_loaded()
    if mod is not None and hasattr(mod, "allocate_velocity_thompson"):
        return dict(
            mod.allocate_velocity_thompson(
                engine_profiles,
                current_weights=current_weights,
                min_weight=min_weight,
                max_weight=max_weight,
                max_delta_per_cycle=max_delta_per_cycle,
                seed=seed,
            )
        )

    keys = sorted(engine_profiles.keys())
    if not keys:
        return {}
    rng = random.Random(seed)
    raw_scores: dict[str, float] = {}
    for k in keys:
        prof = engine_profiles[k]
        a = max(0.2, float(prof.get("alpha", 1.0)))
        b = max(0.2, float(prof.get("beta", 1.0)))
        draw = (a / (a + b)) if seed is None else (0.5 * (a / (a + b)) + 0.5 * rng.betavariate(a, b))
        usd_vel = max(0.01, float(prof.get("expected_usd_per_day", 0.05)))
        stock_vel = max(0.0, float(prof.get("expected_stock_per_day", 0.0)))
        base_anchor = float((current_weights or {}).get(k, 100 // len(keys)))
        vel_mult = 0.55 + 0.45 * math.log1p(usd_vel * 30.0 + stock_vel * 10.0) / math.log1p(35.0)
        raw_scores[k] = max(1.0, base_anchor * (0.55 + 0.90 * draw) * vel_mult)

    tot = sum(raw_scores.values()) or 100.0
    proposed: dict[str, int] = {}
    for k in keys:
        target = int(round(100.0 * raw_scores[k] / tot))
        if current_weights and k in current_weights:
            old_w = int(current_weights[k])
            target = max(old_w - max_delta_per_cycle, min(old_w + max_delta_per_cycle, target))
        proposed[k] = max(min_weight, min(max_weight, target))

    diff = 100 - sum(proposed.values())
    ordered = sorted(keys, key=lambda k: raw_scores[k], reverse=(diff > 0))
    idx = 0
    while diff != 0 and idx < 200:
        k = ordered[idx % len(ordered)]
        step = 1 if diff > 0 else -1
        cand = proposed[k] + step
        in_bounds = min_weight <= cand <= max_weight
        in_delta = True
        if current_weights and k in current_weights:
            in_delta = abs(cand - int(current_weights[k])) <= max_delta_per_cycle
        if in_bounds and in_delta:
            proposed[k] = cand
            diff -= step
        idx += 1
    return proposed


def selftest(*, force_offline: bool = False) -> int:
    meta = load_latest_furnace_runtime(force_offline=force_offline, force_reload=True)
    if force_offline:
        assert meta["source_mode"] == "embedded_v4_fallback", meta

    assert compute_kish_effective_sample_size(100, human_purity=0.5, icp_match=0.8) == 40.0
    assert compute_min_sample_size_nonzero(0.02, 0.05) == 149

    locked = evaluate_snr_and_exposure_gate(engine_id="E2_siteready_b2b", b_eff_14d=6.0, b_min_14d=15.0)
    assert locked["allowed_mutation_mode"] == "DISTRIBUTION_AND_STOCK_ONLY" and locked["forbid_micro_cro_tweaks"] is True
    pipe_locked = evaluate_snr_and_exposure_gate(engine_id="E5_baipiaoji", b_eff_14d=120.0, b_min_14d=15.0, pipe_broken=True)
    assert pipe_locked["allowed_mutation_mode"] == "FAST_CLOCK_PIPE_REPAIR_ONLY"
    unlocked = evaluate_snr_and_exposure_gate(engine_id="E1_getecoback_de_au", b_eff_14d=45.0, b_min_14d=15.0)
    assert unlocked["allowed_mutation_mode"] == "FULL_POLICY_AND_CONVERSION_EVOLUTION"

    fw_pos = evaluate_flywheel_bc(engine_id="E5", stock_unit="verified_badges", current_stock_k=10.0, new_stock_delta_28d=8.0, exposures_28d=200.0)
    assert fw_pos["b_c_per_100_humans"] == 4.0 and fw_pos["flywheel_regime"] == "SUPERCRITICAL_COMPOUNDING"

    hygiene = audit_two_tier_ratchet_hygiene(
        [
            {"rule_id": "R-1", "tier": "hard"},
            {"rule_id": "R-2", "tier": "soft", "review_after": "2027-03-20"},
        ],
        today_utc=dt.date(2026, 12, 20),
    )
    assert hygiene["hard_count"] == 1 and hygiene["soft_count"] == 1 and hygiene["ossification_risk"] is False

    # V4 Multi-Sensor Cookieless Rescue
    fused = fuse_multisensor_exposures(
        entity_id="E2_siteready_b2b",
        window_days=14.0,
        ga4_external_engaged=0.0,
        cookieless_verified_intent_events=8.0,
    )
    assert fused["cookieless_rescued"] is True and fused["fused_b_eff"] == 8.0

    # V4 Ex-Ante Feasibility & Sequential PPoS Early-Stop
    ex_low = evaluate_ex_ante_bet_feasibility(
        bet_or_pain_id="p-low",
        entity_id="E4",
        action_kind="conversion_or_offer",
        sensor_instrumented=True,
        rate_7d_per_day=0.2,
        rate_28d_per_day=0.2,
    )
    assert ex_low["decision"] == "REROUTE_TO_DISTRIBUTION_STOCK"

    seq_fut = evaluate_sequential_bet_checkpoint(
        bet_id="b-fut",
        entity_id="E5",
        elapsed_days=5.0,
        total_window_days=14.0,
        observed_exposures=30,
        observed_successes=0,
        target_rate=0.10,
        min_total_successes=6,
    )
    assert seq_fut["decision"] == "EARLY_STOP_FUTILITY"

    casc = evaluate_causal_funnel_cascade(
        entity_id="E5",
        l3_exposures_28d=132.0,
        l2_intents_28d=12.0,
        l1_paid_orders_28d=0.0,
        net_ticket_usd=29.0,
        monetization_rail_wired=False,
    )
    assert casc["primary_bottleneck"] == "MONETIZATION_RAIL_UNWIRED"

    vel = score_action_ids_velocity(
        action_id="a1",
        entity_id="E2",
        expected_delta_usd_30d=30.0,
        expected_delta_stock=1.0,
        daily_arrival_rate=2.0,
    )
    assert vel["ids_velocity_index"] > 1.0

    # v0.3.0 Traffic Famine Regime & Discipline Audit
    fam = evaluate_traffic_famine_regime(entity_id="E4", b_eff_14d=4.0, b_min_14d=15.0)
    assert fam["regime"] == "SEVERE_TRAFFIC_FAMINE" and fam["forbid_on_site_micro_ui"] is True
    vel_ext = score_action_ids_velocity(
        action_id="a-ext",
        entity_id="E4",
        expected_delta_usd_30d=12.0,
        expected_delta_stock=2.0,
        daily_arrival_rate=0.29,
        expected_delta_daily_arrival_rate=1.5,
        action_kind="external_acquisition",
    )
    vel_ui = score_action_ids_velocity(
        action_id="a-ui",
        entity_id="E4",
        expected_delta_usd_30d=12.0,
        expected_delta_stock=0.0,
        daily_arrival_rate=0.29,
        action_kind="micro_ui_or_internal_link",
    )
    assert vel_ext["ids_velocity_index"] > vel_ui["ids_velocity_index"] * 8.0
    disc_bad = audit_commit_traffic_discipline(
        [{"commit_id": "c1", "entity_ids": ["E4"], "has_external_acquisition": False, "has_on_site_ui_only": True}],
        {"E4": fam},
    )
    assert disc_bad["famine_discipline_violated"] is True and disc_bad["recommended_grade_ceiling"] == "C"
    disc_zero = audit_commit_traffic_discipline([], {"E4": fam})
    assert disc_zero["famine_discipline_violated"] is False and disc_zero["recommended_grade_ceiling"] == "D", disc_zero

    alloc = allocate_velocity_thompson(
        {
            "E1": {"alpha": 3.0, "beta": 2.0, "expected_usd_per_day": 0.1},
            "E2": {"alpha": 3.0, "beta": 2.0, "expected_usd_per_day": 1.2},
            "E3": {"alpha": 2.0, "beta": 3.0, "expected_usd_per_day": 0.02},
            "E4": {"alpha": 3.0, "beta": 2.0, "expected_usd_per_day": 0.25},
            "E5": {"alpha": 2.5, "beta": 2.5, "expected_usd_per_day": 0.1},
        },
        current_weights={"E1": 25, "E2": 30, "E3": 20, "E4": 15, "E5": 10},
    )
    assert sum(alloc.values()) == 100

    print(
        f"ok: opc_furnace_v3_gates selftest passed (source={meta['source_mode']}, "
        f"version={meta['version']}, V3+V4+Famine inference verified)"
    )
    return 0


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="Live Hot-Loader & V4 Inference Bridge for f-tiger/evolutionary-furnace.")
    parser.add_argument("--selftest", action="store_true", help="Run deterministic unit tests.")
    parser.add_argument("--offline", action="store_true", help="Force offline embedded V4 fallback mode.")
    parser.add_argument("--probe-live", action="store_true", help="Force remote GitHub API live hot-load ignoring local sibling.")
    args = parser.parse_args(list(argv))

    if args.probe_live:
        meta = load_latest_furnace_runtime(prefer_remote_only=True, force_reload=True)
        print(json.dumps(meta, ensure_ascii=False, indent=2))
        return 0 if str(meta.get("source_mode", "")).startswith("live_gh_api:") else 1

    if args.selftest:
        return selftest(force_offline=args.offline)

    meta = load_latest_furnace_runtime(force_offline=args.offline)
    print(json.dumps({"ok": True, "runtime": meta}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
