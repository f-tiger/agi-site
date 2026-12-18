# CASE-FAIL-004: BuySomething USDT-Only Wall & Nested rails.card_checkout Probe Bug

- **Track**: `internal` (Internal Anti-Regression Floor (40% Guardrail))
- **Archetype**: `SILENT_FAILURE`
- **Target Engines**: `E4_buysomething`
- **Linked Eval Tasks**: `EVAL-F2-006`

## 1. Context
ChatGPT delivered 230.6s-engaged global importers to source.agiscorecard.com while card_checkout was false (USDT-only); later, adding CMO Rail #8 initially read top-level card_checkout instead of nested rails.card_checkout and falsely alerted.

## 2. Core Mechanism / Trigger
Two lessons in one: (1) crypto-only checkout kills mainstream B2B conversion; (2) unit-test mocks diverge from production JSON if not verified live via curl immediately after deploy.

## 3. Quantified Benchmark / Evidence
Activated live Creem $29/$39 SKUs (10 Worker secrets synced) and fixed nested rails.card_checkout -> 8/8 CMO rails PASS (run #50218391427).

## 4. How It Pulls Our 3 Chambers
Always pair code/mock tests with live production curl/Actions verification before declaring a payment rail complete.

## 5. Applicability Constraints & Hard Red Lines
Never print or commit Creem or Cloudflare secret values.

## Verified Sources
- tools/cmo-monitor/run_cmo_loop.mjs
- tools/cmo-monitor/run_cmo_loop.test.mjs
