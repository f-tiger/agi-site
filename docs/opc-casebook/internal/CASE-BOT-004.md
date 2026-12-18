# CASE-BOT-004: CI Playwright E2E Polluting SiteReady Web Funnel (17/34/17 Fake Checkouts)

- **Track**: `internal` (Internal Anti-Regression Floor (40% Guardrail))
- **Archetype**: `BOT_ILLUSION`
- **Target Engines**: `E2_siteready`
- **Linked Eval Tasks**: `EVAL-F1-005`, `EVAL-F1-006`

## 1. Context
siteReadyWeb7d reported 17 scans, 34 checkout starts, and 17 unlocks while Creem verified revenue was $0.00.

## 2. Core Mechanism / Trigger
siteready-ai/tests/e2e/global-setup.ts booted next dev without disabling telemetry, emitting 1 scan + 2 checkouts + 1 mock unlock per CI run.

## 3. Quantified Benchmark / Evidence
68 pre-clean E2E rows excluded; real post-clean web funnel reconciled accurately to 0 fake unlocks.

## 4. How It Pulls Our 3 Chambers
Always reconcile telemetry unlocks against Creem amount_paid > 0; isolate CI/QA/localhost traffic at ingestion and strip historical dirty windows explicitly.

## 5. Applicability Constraints & Hard Red Lines
Never count $0 promo/test orders or unverified unlock telemetry as paid revenue.

## Verified Sources
- data/fleet-master-run.json
- tools/cmo-monitor/run_cmo_loop.mjs
