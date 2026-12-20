#!/usr/bin/env python3
"""V3 Real-World Evolutionary Furnace Hard-Gate Kernel for MOSS (Testbed #1).

Pure Python 3.12 standard library. Zero external dependencies, zero PII.
Canonical theory & model-agnostic library mirror: private repo `f-tiger/evolutionary-furnace`.

Implements the 3 V3 mathematical invariants inside `f-tiger/agi-site`:
  1. Exposure-Clock & Gradient SNR Hard Gate (`B_eff < B_min`):
     Computes denoised effective human exposures `b_eff`, SNR, and Descent-Lemma
     learnability. When `b_eff < b_min`, programmatically locks an engine into
     `DISTRIBUTION_AND_STOCK_ONLY` (forbidding micro-UI/copy/button CRO tweaks).
  2. Two-Tier Ratchet Governance (`hard` immutable constitution vs `soft` prunable
     operational ratchets with `review_after` anti-ossification garbage collection).
  3. First-Class Compounding Stock Flywheel Coefficient `b_c` (`delta_k_per_100_humans`):
     Tracks how many permanent external distribution stock units (verified backlink
     SVG badges, indexed GSC money URLs, GitHub Action/Dataset citations, Shorts
     subscribers) accrue per 100 denoised human exposures, plus criticality status.

Usage:
  python3 tools/fleet/opc_furnace_v3_gates.py --selftest
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sys
from typing import Any, Sequence


DEFAULT_B_MIN_PHASE_A = 15.0  # Coarse non-zero falsifiability gate per 14d cycle
DEFAULT_B_MIN_PHASE_B = 75.0  # Statistical A/B power gate (alpha=0.05, p=2%)
DEFAULT_SOFT_OSSIFICATION_LIMIT = 60


def compute_kish_effective_sample_size(
    raw_exposures: float,
    *,
    human_purity: float = 1.0,
    icp_match: float = 1.0,
    weight_cv: float = 0.0,
) -> float:
    """Computes Kish Effective Sample Size B_eff = purity * icp_match * N / (1 + CV^2)."""
    n = max(0.0, float(raw_exposures))
    pi = min(1.0, max(0.0, float(human_purity)))
    q = min(1.0, max(0.0, float(icp_match)))
    cv = max(0.0, float(weight_cv))
    return round(n * pi * q / (1.0 + cv * cv), 2)


def compute_min_sample_size_nonzero(target_cvr: float = 0.02, alpha: float = 0.05) -> int:
    """Minimum denoised human exposures so P(0 conversions | p=target_cvr) <= alpha."""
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
    """Evaluates V3 Exposure-Clock Hard Gate and Descent-Lemma SNR per engine.

    Modes:
      - `FAST_CLOCK_PIPE_REPAIR_ONLY`: Stage-0 pipe failure overrides all tuning.
      - `DISTRIBUTION_AND_STOCK_ONLY`: `b_eff_14d < b_min_14d` -> micro-CRO/copy/UI
        tweaks are programmatically forbidden; 100% compute routes to S_c & K_t.
      - `FULL_POLICY_AND_CONVERSION_EVOLUTION`: `b_eff_14d >= b_min_14d` and pipe green.
    """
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
    """Computes first-class V3 Flywheel Coefficient b_c (Delta K per 100 denoised humans)."""
    exp = max(0.0, float(exposures_28d))
    delta_k = max(0.0, float(new_stock_delta_28d))
    b_c_per_100 = round((delta_k / exp) * 100.0, 3) if exp > 0 else 0.0
    b_c = b_c_per_100 / 100.0
    # Supercritical threshold approximation: alpha * b_c * (dB_eff/dK) > delta_K
    compounding_index = round((authority_elasticity * b_c * max(1.0, exp / max(1.0, current_stock_k))) / max(1e-4, decay_rate_delta), 3) if exp > 0 and b_c > 0 else 0.0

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
    """Audits Hard Constitution vs Soft Prunable Ratchets to prevent Ratchet Ossification."""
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


def selftest() -> int:
    assert compute_kish_effective_sample_size(100, human_purity=0.5, icp_match=0.8) == 40.0
    assert compute_min_sample_size_nonzero(0.02, 0.05) == 149

    locked = evaluate_snr_and_exposure_gate(engine_id="E2_siteready_b2b", b_eff_14d=6.0, b_min_14d=15.0)
    assert locked["allowed_mutation_mode"] == "DISTRIBUTION_AND_STOCK_ONLY"
    assert locked["forbid_micro_cro_tweaks"] is True

    pipe_locked = evaluate_snr_and_exposure_gate(engine_id="E5_baipiaoji", b_eff_14d=120.0, b_min_14d=15.0, pipe_broken=True)
    assert pipe_locked["allowed_mutation_mode"] == "FAST_CLOCK_PIPE_REPAIR_ONLY"

    unlocked = evaluate_snr_and_exposure_gate(engine_id="E1_getecoback_de_au", b_eff_14d=45.0, b_min_14d=15.0)
    assert unlocked["allowed_mutation_mode"] == "FULL_POLICY_AND_CONVERSION_EVOLUTION"
    assert unlocked["forbid_micro_cro_tweaks"] is False

    fw_zero = evaluate_flywheel_bc(engine_id="E2", stock_unit="verified_badges", current_stock_k=1.0, new_stock_delta_28d=0.0, exposures_28d=25.0)
    assert fw_zero["flywheel_regime"] == "ZERO_FLYWHEEL_NEEDS_HOOK"
    fw_pos = evaluate_flywheel_bc(engine_id="E5", stock_unit="verified_badges", current_stock_k=10.0, new_stock_delta_28d=8.0, exposures_28d=200.0)
    assert fw_pos["b_c_per_100_humans"] == 4.0 and fw_pos["flywheel_regime"] == "SUPERCRITICAL_COMPOUNDING"

    hygiene = audit_two_tier_ratchet_hygiene(
        [
            {"rule_id": "R-1", "tier": "hard"},
            {"rule_id": "R-2", "tier": "soft", "review_after": "2027-03-20"},
            {"rule_id": "R-3", "tier": "soft", "review_after": "2026-01-01"},
        ],
        today_utc=dt.date(2026, 12, 20),
    )
    assert hygiene["hard_count"] == 1 and hygiene["soft_count"] == 2 and hygiene["stale_soft_due_count"] == 1
    assert hygiene["ossification_risk"] is False

    print("ok: opc_furnace_v3_gates selftest passed (Exposure-Clock SNR gate, Flywheel b_c, Two-Tier Ratchet hygiene)")
    return 0


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="V3 Evolutionary Furnace Hard-Gate Kernel for MOSS.")
    parser.add_argument("--selftest", action="store_true", help="Run deterministic unit tests.")
    args = parser.parse_args(list(argv))
    if args.selftest:
        return selftest()
    print(json.dumps({"ok": True, "module": "opc_furnace_v3_gates"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
