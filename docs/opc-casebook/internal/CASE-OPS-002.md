# CASE-OPS-002: D1 158.9% Write Burst, OSS/Private Split Breaking RATCHET-024 & Unscheduled Recall Radar

- **Track**: `internal` (Internal Anti-Regression Floor (40% Guardrail))
- **Archetype**: `SILENT_FAILURE`
- **Target Engines**: `E2_siteready`, `E5_baipiaoji`, `E1_getecoback`, `FLEET`
- **Linked Eval Tasks**: `EVAL-F3-001`, `EVAL-F3-004`

## 1. Context
On 2026-12-19 D1 hit 158.9% (7.95M reads, 444k writes) before 7c44625 capped TTL pruning (37k writes on 12-20, 74.2% read pace). Simultaneously, splitting f-tiger/siteready-ai (OSS) from f-tiger/siteready-cloud-private broke RATCHET-024, watchdog workflow checks, and pain miner E2 checks, while deploy-buysomething.yml lacked a schedule cron leaving recalls.json 15d stale.

## 2. Core Mechanism / Trigger
Unbounded D1 TTL deletes amplified writes 12x; cross-repo governance tools assumed a single sibling folder ../siteready-ai; push-only workflows starved periodic official data gates.

## 3. Quantified Benchmark / Evidence
Cap TTL prune batches <=30k/run; resolve cloud SaaS checks via gh:f-tiger/siteready-cloud-private/* (never deleting ratchets); attach weekly cron '0 4 * * 1' to deploy-buysomething.yml + RATCHET-034/035.

## 4. How It Pulls Our 3 Chambers
Whenever splitting a monorepo or adding a data freshness gate, update gh: ratchet targets and workflow monitors in the same commit and enforce scheduled refreshes on every heartbeat-gated artifact.

## 5. Applicability Constraints & Hard Red Lines
Never relax ratchets or drop heartbeat freshness checks to clear red CI; restore the actual verification path and schedule.

## Verified Sources
- data/fleet-d1-budget.json
- data/rsi-company/rsi-eval-ratchet.json
- .github/workflows/deploy-buysomething.yml
