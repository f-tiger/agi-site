# OPC Closed-Loop Experiment Attribution Ledger (`T+1 / T+3 / T+7`)

- **Generated (UTC)**: `2026-12-22T22:42:22Z`
- **Isolation Contract**: Stored strictly in `data/opc-experiment-ledger.jsonl` (zero coupling to `data/opc-eval/results/bet-outcomes.jsonl`).
- **Total Campaigns**: `7` | **Due T+7**: `0` | **Graded Due T+7**: `0` (`100.0%` closure)
- **Verdicts**: `WIN=0` · `FLAT=0` · `KILL=0` · `PENDING=7`
- **7d Velocity**: `campaigns_shipped_7d=7` · `atomized_launches_7d=1`

## Auto-Grading Rubric
- **`T+1` (24h)**: Live sanity & initial exposure snapshot.
- **`T+3` (72h)**: Early sprouting & click/action momentum.
- **`T+7` (168h)**:
  - **`WIN` -> `SCALE`**: `>= +25%` real human exposure lift vs `baseline_t0` OR `>= 1` verified conversion/badge/checkout/order/IDE-call delta.
  - **`FLAT` -> `ITERATE_ONCE`**: `0% .. +24.9%` lift with `0` verified conversion delta and `> 0` exposures.
  - **`KILL` -> `KILL_AND_PIVOT`**: `0` external human exposures OR negative regression (`< 0%`).

## Registered Campaigns

| Campaign ID | Engine | Ops Engine | Shipped (UTC) | Pivot? | Verdict | Action | Target Asset |
| :--- | :--- | :--- | :--- | :-: | :-: | :--- | :--- |
| `exp-2026-12-22-e1-tco-leaderboard-widgets` | `E1_getecoback_de_au` | `ENG_04_OSS_LEADERBOARDS` | `2026-12-22T16:46:48Z` | no | `PENDING` | `OBSERVE` | `https://getecoback.com/leaderboard/tco-entfeuchter-2026.html` |
| `exp-2026-12-22-e3-pull-odds-wish-card` | `E3_thedollscout_us` | `ENG_05_VIRAL_ARTIFACTS_BC` | `2026-12-22T16:46:48Z` | YES | `PENDING` | `OBSERVE` | `https://thedollscout.com/leaderboard/pull-odds.html` |
| `exp-2026-12-22-e4-tariff-shock-index` | `E4_buysomething_sourceradar` | `ENG_04_OSS_LEADERBOARDS` | `2026-12-22T16:46:48Z` | YES | `PENDING` | `OBSERVE` | `https://source.agiscorecard.com/tariff-shock-index.html` |
| `exp-2026-12-22-e5-bpj-badge-flywheel` | `E5_baipiaoji` | `ENG_05_VIRAL_ARTIFACTS_BC` | `2026-12-22T16:46:48Z` | YES | `PENDING` | `OBSERVE` | `https://baipiaoji.com/submit` |
| `launch-2026-12-22-siteready-profound-rescue-n273` | `E2_siteready_b2b` | `ENG_06_ATOMIZER_SHIP_LOUDLY` | `2026-12-22T17:00:00Z` | YES | `PENDING` | `OBSERVE` | `https://siteready.agiscorecard.com/vs/profound` |
| `exp-2026-12-22-e5-badge-telemetry-consensus` | `E5_baipiaoji` | `ENG_05_VIRAL_ARTIFACTS_BC` | `2026-12-22T22:27:05Z` | YES | `PENDING` | `OBSERVE` | `https://baipiaoji.com/submit` |
| `exp-2026-12-22-e2-siteready-ai-v130-release` | `E2_siteready_b2b` | `ENG_04_OSS_LEADERBOARDS` | `2026-12-22T22:27:19Z` | YES | `PENDING` | `OBSERVE` | `https://github.com/f-tiger/siteready-ai/releases/tag/v1.3.0` |
