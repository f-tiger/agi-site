# OPC Closed-Loop Experiment Attribution Ledger (`T+1 / T+3 / T+7`)

- **Generated (UTC)**: `2026-12-22T13:15:24Z`
- **Isolation Contract**: Stored strictly in `data/opc-experiment-ledger.jsonl` (zero coupling to `data/opc-eval/results/bet-outcomes.jsonl`).
- **Total Campaigns**: `0` | **Due T+7**: `0` | **Graded Due T+7**: `0` (`100.0%` closure)
- **Verdicts**: `WIN=0` · `FLAT=0` · `KILL=0` · `PENDING=0`
- **7d Velocity**: `campaigns_shipped_7d=0` · `atomized_launches_7d=0`

## Auto-Grading Rubric
- **`T+1` (24h)**: Live sanity & initial exposure snapshot.
- **`T+3` (72h)**: Early sprouting & click/action momentum.
- **`T+7` (168h)**:
  - **`WIN` -> `SCALE`**: `>= +25%` real human exposure lift vs `baseline_t0` OR `>= 1` verified conversion/badge/checkout/order/IDE-call delta.
  - **`FLAT` -> `ITERATE_ONCE`**: `0% .. +24.9%` lift with `0` verified conversion delta and `> 0` exposures.
  - **`KILL` -> `KILL_AND_PIVOT`**: `0` external human exposures OR negative regression (`< 0%`).

## Registered Campaigns

_No operational campaigns registered yet (awaiting Weekly Ship-Loudly Launch #1 via `opc_experiment_ledger.py --register ... --write`)._
