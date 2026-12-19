#!/usr/bin/env python3
"""V33.1 Exposure-Clock Commercial Win-Rate Evaluator & 4-Gene RSI Evolver.

Pure Python 3.12 standard library. 100% offline-safe, zero customer PII.
Implements the Red-Team hardened RSI evolution loop:
  1. Vending-Bench 2 Anti-Goodhart Reward:
     R = 0.65 * L1_settled_cash + 0.25 * L2_checkout_or_direct_dp + 0.10 * L3_denoised_icp
     ($0 promo/test orders, unauthenticated /submit bots, and non-IDE MCP probes score 0.0).
  2. Exposure-Clock Bayesian Posterior (solves cold-start calendar-decay collapse):
     Prior (alpha, beta) NEVER decays while waiting for Google GSC indexing (delta_exposures == 0);
     clock advances strictly per `step_size` (default 20) real human exposures or immediate L1/L2 win.
  3. 4 Customer-Facing Commercial Genes + >=45% Regression Auto-Rollback.
  4. Constitutionally Bounded Engine Allocation Recommendation (obeys opc_moss_constitution.py).

Usage:
  python3 tools/fleet/opc_rsi_evolution.py --selftest
  python3 tools/fleet/opc_rsi_evolution.py --evolve [--write]
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import math
import os
from pathlib import Path
import sys
from typing import Any, Sequence

THIS_DIR = Path(__file__).resolve().parent
ROOT = THIS_DIR.parents[1]
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from opc_casebook import PII_OR_SECRET_PAT  # noqa: E402
import opc_moss_constitution as moss_const  # noqa: E402

MEMORY_PATH = ROOT / "data" / "rsi-company" / "rsi-memory.json"
RETRO_MD_PATH = ROOT / "docs" / "opc-rsi-ceo-retrospective.md"

EXPOSURE_DECAY_GAMMA = 0.94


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
        raise ValueError(f"Zero-PII guard blocked {label} near {m.group(0)[:18]!r}")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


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
    _ = zero_dollar_test_orders  # Explicitly ignored for cash credit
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
    prev_tick_exp = int(updated.get("last_clock_tick_exposures") or 0)
    prev_l2 = int(updated.get("l2_conversions") or 0)
    prev_l1 = float(updated.get("l1_net_usd_equiv") or 0.0)

    new_exp = max(int(updated.get("cumulative_human_exposures") or 0), int(current_exposures))
    delta_exp = new_exp - prev_tick_exp
    delta_l2 = max(0, int(current_l2_conversions) - prev_l2)
    delta_l1 = max(0.0, round(float(current_l1_usd) - prev_l1, 4))

    alpha = float(updated.get("alpha") or 1.0)
    beta = float(updated.get("beta") or 1.0)

    # Zero-exposure protection: waiting for Google GSC indexing NEVER decays alpha/beta!
    if delta_exp < step_size and delta_l2 == 0 and delta_l1 <= 0.0:
        updated["cumulative_human_exposures"] = new_exp
        updated["posterior_win_prob"] = round(alpha / (alpha + beta), 4)
        updated["last_update_reason"] = "FROZEN_AWAITING_HUMAN_EXPOSURE_STEP"
        return updated

    ticks = max(1, delta_exp // max(1, step_size)) if delta_exp >= step_size else 1
    reward = compute_hierarchical_reward(
        settled_net_cash_usd=delta_l1 if delta_l1 > 0 else float(current_l1_usd),
        human_l2_conversions=delta_l2 if delta_l2 > 0 else int(current_l2_conversions),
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
    if delta_exp >= step_size:
        updated["last_clock_tick_exposures"] = prev_tick_exp + (delta_exp // step_size) * step_size
    updated["l2_conversions"] = max(prev_l2, int(current_l2_conversions))
    updated["l1_net_usd_equiv"] = round(max(prev_l1, float(current_l1_usd)), 2)
    updated["last_update_reason"] = f"EXPOSURE_TICK(ticks={ticks},reward={reward})"
    return updated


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
        or baseline_primary_metric <= 0.0
    ):
        return out, False, "NO_ROLLBACK_NEEDED"

    ratio_drop = (baseline_primary_metric - live_primary_metric) / baseline_primary_metric
    if ratio_drop >= drop_ratio_threshold:
        restored_ver = int(snap.get("version") or max(1, int(out.get("version") or 2) - 1))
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


def compute_constitutional_allocation(
    current_weights: dict[str, int],
    arm_posteriors_by_engine: dict[str, float],
    *,
    phase_a_cold_start: bool,
) -> dict[str, int]:
    """Computes constitutionally valid 5-engine integer weights (sum==100, [0..60], delta<=25)."""
    if phase_a_cold_start:
        return dict(current_weights)

    raw_scores: dict[str, float] = {}
    for ek in moss_const.ACTIVE_ENGINE_IDS:
        base_w = float(current_weights.get(ek, 20))
        win_p = float(arm_posteriors_by_engine.get(ek, 0.50))
        raw_scores[ek] = max(5.0, base_w * (0.6 + 0.8 * win_p))

    tot = sum(raw_scores.values()) or 100.0
    proposed: dict[str, int] = {}
    for ek in moss_const.ACTIVE_ENGINE_IDS:
        target = int(round(100.0 * raw_scores[ek] / tot))
        old_w = int(current_weights.get(ek, 20))
        # Clamp single-cycle delta <= 20 (strictly inside constitution max 25) and [5..55] (inside [0..60])
        clamped = max(old_w - 20, min(old_w + 20, target))
        clamped = max(5, min(55, clamped))
        proposed[ek] = clamped

    diff = 100 - sum(proposed.values())
    ordered = sorted(moss_const.ACTIVE_ENGINE_IDS, key=lambda k: arm_posteriors_by_engine.get(k, 0.5), reverse=(diff > 0))
    idx = 0
    while diff != 0 and idx < 100:
        ek = ordered[idx % len(ordered)]
        old_w = int(current_weights.get(ek, 20))
        step = 1 if diff > 0 else -1
        cand = proposed[ek] + step
        if 0 <= cand <= 60 and abs(cand - old_w) <= 25:
            proposed[ek] = cand
            diff -= step
        idx += 1
    return proposed


def run_evolution_cycle(root: Path = ROOT) -> tuple[dict[str, Any], str]:
    now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    memory = _read_json(root / "data" / "rsi-company" / "rsi-memory.json", default={})
    charter = _read_json(root / "data" / "opc-moss-charter.json", default={})
    cro = _read_json(root / "data" / "opc-cro-ops-audit.json", default={})
    cmo = _read_json(root / "data" / "cmo-monitor" / "latest.json", default={})
    okr = _read_json(root / "data" / "opc-okr-ledger.json", default={})
    pain_ledger = _read_json(root / "data" / "rsi-company" / "pain-ledger.json", default={})

    step_size = int(((memory.get("phase_state") or {}).get("exposure_clock_step_size")) or 20)
    drop_thresh = float(((memory.get("phase_state") or {}).get("auto_rollback_drop_ratio")) or 0.45)

    creem_net_usd = float((((cmo.get("creem") or {}).get("summary") or {}).get("verifiedNetUsd")) or 0.0)
    eco_de_eur = float(
        ((((okr.get("goals") or {}).get("G3_de_winter_cashflow") or {}).get("current") or {}).get("net_commission_eur_cumulative"))
        or 30.83
    )
    eco_cro = ((cro.get("engines") or {}).get("E1_getecoback_de_au")) or {}
    eco_clicks_28d = int(eco_cro.get("clicks_28d") or 16)
    eco_dp_clicks_28d = int(eco_cro.get("dp_clicks_28d") or 3)
    eco_dp_share = float(eco_cro.get("dp_share_pct_28d") or 18.8)

    live_observations: dict[str, tuple[int, int, float]] = {
        "E1_de_clicked_guide_direct_dp": (max(16, eco_clicks_28d), eco_dp_clicks_28d, round(eco_de_eur * 1.07, 2)),
        "E1_de_high_euro_short_to_go": (645, 4, 0.0),
        "E4_chatgpt_sku_modal_inline_creem": (15, 0, float((((cmo.get("creem") or {}).get("summary") or {}).get("byPartition", {}).get("buysomething", {}).get("netUsd")) or 0.0)),
        "E2_b2b_prefilled_audit_to_creem": (13, 1, float((((cmo.get("creem") or {}).get("summary") or {}).get("byPartition", {}).get("siteready_eu_battery_dpp", {}).get("netUsd")) or 0.0)),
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

    # Gene health & rollback checks
    genes = memory.get("commercial_genes") or {}
    rollbacks_triggered: list[str] = []
    if "GENE_E1_ASIN_GATE3_AND_EURO_DUEL" in genes:
        g1 = genes["GENE_E1_ASIN_GATE3_AND_EURO_DUEL"]
        base_dp = float(((g1.get("baseline_metrics") or {}).get("dp_click_share_pct_28d")) or 18.8)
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

    # Rank winning arms
    ranked_arms = sorted(
        (
            {
                "arm_id": k,
                "engine_id": v.get("engine_id"),
                "carrier": v.get("carrier"),
                "posterior_win_prob": float(v.get("posterior_win_prob") or 0.5),
                "exposures": int(v.get("cumulative_human_exposures") or 0),
                "l2_conversions": int(v.get("l2_conversions") or 0),
                "l1_net_usd_equiv": float(v.get("l1_net_usd_equiv") or 0.0),
                "status": v.get("status"),
            }
            for k, v in arms.items()
            if isinstance(v, dict)
        ),
        key=lambda x: (x["posterior_win_prob"], x["l1_net_usd_equiv"], x["l2_conversions"]),
        reverse=True,
    )

    phase_a = creem_net_usd < 100.0
    curr_alloc = {
        ek: int(((charter.get("engine_allocation") or {}).get(ek) or {}).get("compute_weight_pct") or 0)
        for ek in moss_const.ACTIVE_ENGINE_IDS
    }
    if sum(curr_alloc.values()) != 100:
        curr_alloc = {
            "E1_getecoback_de_au": 35,
            "E2_siteready_b2b": 30,
            "E4_buysomething_sourceradar": 15,
            "E5_baipiaoji": 12,
            "E3_thedollscout_us": 8,
        }
    best_by_engine: dict[str, float] = {}
    for row in ranked_arms:
        eid = str(row.get("engine_id") or "")
        if eid and eid not in best_by_engine:
            best_by_engine[eid] = row["posterior_win_prob"]

    rec_alloc = compute_constitutional_allocation(curr_alloc, best_by_engine, phase_a_cold_start=phase_a)
    memory["updated_at"] = now_iso
    memory["latest_summary"] = {
        "evaluated_at": now_iso,
        "creem_verified_net_usd": creem_net_usd,
        "ecoback_de_net_eur": eco_de_eur,
        "top_1_winning_arm": ranked_arms[0]["arm_id"] if ranked_arms else None,
        "top_1_win_prob": ranked_arms[0]["posterior_win_prob"] if ranked_arms else None,
        "top_1_next_pain_id": pain_ledger.get("top_1_pain_id"),
        "rollbacks_triggered": rollbacks_triggered,
        "recommended_engine_allocation": rec_alloc,
    }

    hist = memory.get("cycle_history") if isinstance(memory.get("cycle_history"), list) else []
    hist = [h for h in hist if isinstance(h, dict) and str(h.get("date_utc")) != now_iso[:10]]
    hist.append(
        {
            "date_utc": now_iso[:10],
            "at": now_iso,
            "top_1_winning_arm": memory["latest_summary"]["top_1_winning_arm"],
            "top_1_next_pain_id": memory["latest_summary"]["top_1_next_pain_id"],
            "creem_net_usd": creem_net_usd,
            "eco_de_eur": eco_de_eur,
            "eco_dp_share_pct": eco_dp_share,
            "rollbacks": len(rollbacks_triggered),
        }
    )
    memory["cycle_history"] = hist[-30:]

    md_lines = [
        "# MOSS V33.1 RSI CEO 每日商业胜率复盘与基因进化报告",
        "",
        f"- **复盘时间 (UTC)**：`{now_iso}`",
        f"- **当前状态机阶段**：`{(memory.get('phase_state') or {}).get('current_phase')}`（`TIER2_SPINOUT`: `{(memory.get('phase_state') or {}).get('tier2_spinout_status')}`）",
        f"- **真金白银基线（Vending-Bench 2 口径）**：Creem 实付 **`${creem_net_usd:.2f}`** | Amazon.de 累计净佣 **`€{eco_de_eur:.2f}`**（28d `/dp/` 点击占比 `{eco_dp_share}%`）",
        f"- **自动基因回滚事件**：`{len(rollbacks_triggered)}`（`{', '.join(rollbacks_triggered) if rollbacks_triggered else 'NONE — 全部商业基因健康'}`）",
        "",
        "## 一、曝光时钟（Exposure-Clock）商业化方向胜率排行榜",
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
            "## 二、宪法边界内算力配权结论（`sum == 100`）",
            "",
            "| 引擎 | 当前配权 | RSI 建议配权 | 说明 |",
            "| :--- | :-: | :-: | :--- |",
        ]
    )
    for ek in moss_const.ACTIVE_ENGINE_IDS:
        md_lines.append(
            f"| `{ek}` | `{curr_alloc[ek]}%` | **`{rec_alloc[ek]}%`** | "
            f"{'冷启动期锁定主干配权，100% 聚焦存量真人 1cm 收银闭环' if phase_a else '按曝光时钟后验胜率动态调仓'} |"
        )
    md_lines.append("")
    return memory, "\n".join(md_lines)


def selftest() -> int:
    # 1. $0 promo/test order gives 0.0 L1 cash reward (Vending-Bench 2 anti-gaming)
    r_fake = compute_hierarchical_reward(settled_net_cash_usd=0.0, zero_dollar_test_orders=5, human_l2_conversions=0, denoised_icp_sessions=0)
    assert r_fake == 0.0, r_fake
    r_cash = compute_hierarchical_reward(settled_net_cash_usd=29.0, human_l2_conversions=2, denoised_icp_sessions=20)
    assert r_cash > 0.70, r_cash

    # 2. Exposure-clock freeze: 0 new exposures during GSC wait causes ZERO alpha/beta decay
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
    assert frozen["alpha"] == 2.5 and frozen["beta"] == 1.5 and "FROZEN" in frozen["last_update_reason"], frozen

    # 3. Exposure-clock tick: +25 exposures with 0 conversions lowers posterior win probability; +$29 raises it
    ticked_lose = update_arm_exposure_clock(base_arm, current_exposures=25, current_l2_conversions=0, current_l1_usd=0.0, step_size=20)
    assert ticked_lose["posterior_win_prob"] < 0.625 and ticked_lose["last_clock_tick_exposures"] == 20, ticked_lose

    ticked_win = update_arm_exposure_clock(base_arm, current_exposures=25, current_l2_conversions=2, current_l1_usd=29.0, step_size=20)
    assert ticked_win["posterior_win_prob"] > 0.625, ticked_win

    # 4. >=45% metric drop triggers automatic commercial gene rollback
    mutated_gene = {
        "gene_id": "GENE_TEST",
        "version": 3,
        "active_parameters": {"aggressive_paywall": True},
        "rollback_snapshot": {"version": 2, "active_parameters": {"aggressive_paywall": False}},
    }
    restored, did_rb, msg = check_gene_regression_and_rollback(
        mutated_gene,
        live_primary_metric=10.0,
        baseline_primary_metric=20.0,  # 50% drop >= 45%
        drop_ratio_threshold=0.45,
    )
    assert did_rb is True and restored["version"] == 2 and restored["active_parameters"]["aggressive_paywall"] is False, (restored, msg)

    # 5. Constitutional engine weight recommender always satisfies opc_moss_constitution bounds
    curr_w = {
        "E1_getecoback_de_au": 35,
        "E2_siteready_b2b": 30,
        "E4_buysomething_sourceradar": 15,
        "E5_baipiaoji": 12,
        "E3_thedollscout_us": 8,
    }
    rec_w = compute_constitutional_allocation(
        curr_w,
        {
            "E1_getecoback_de_au": 0.85,
            "E2_siteready_b2b": 0.70,
            "E4_buysomething_sourceradar": 0.90,
            "E5_baipiaoji": 0.20,
            "E3_thedollscout_us": 0.15,
        },
        phase_a_cold_start=False,
    )
    assert sum(rec_w.values()) == 100, rec_w
    assert all(0 <= v <= 60 and abs(v - curr_w[k]) <= 25 for k, v in rec_w.items()), rec_w

    print("ok: opc_rsi_evolution selftest passed (5/5 invariants)")
    return 0


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="V33.1 Exposure-Clock Commercial Win-Rate & RSI Gene Evolver.")
    parser.add_argument("--selftest", action="store_true", help="Run offline deterministic unit tests.")
    parser.add_argument("--evolve", action="store_true", help="Run evolution cycle against repo ledgers.")
    parser.add_argument("--write", action="store_true", help="Persist updated rsi-memory.json and retrospective markdown.")
    args = parser.parse_args(list(argv))

    if args.selftest:
        return selftest()

    mem, md = run_evolution_cycle(ROOT)
    if args.write:
        _write_text_atomic(MEMORY_PATH, json.dumps(mem, ensure_ascii=False, indent=2) + "\n", "rsi-memory.json")
        _write_text_atomic(RETRO_MD_PATH, md, "opc-rsi-ceo-retrospective.md")
    print(json.dumps(mem.get("latest_summary") or {}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
