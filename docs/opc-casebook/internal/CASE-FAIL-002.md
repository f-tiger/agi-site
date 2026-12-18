# CASE-FAIL-002: DB_EU.gtm_autonomy_state Silent 6.0% Bounce Pause While CI Looked Green

- **Track**: `internal` (Internal Anti-Regression Floor (40% Guardrail))
- **Archetype**: `SILENT_FAILURE`
- **Target Engines**: `E2_siteready`
- **Linked Eval Tasks**: `EVAL-F1-007`, `EVAL-F3-003`

## 1. Context
Automated GTM workflows stayed green in GitHub Actions while outbound sending had silently halted for 36+ hours because generic CN_HK support@ aliases triggered the 6.0% (3/50) bounce circuit breaker.

## 2. Core Mechanism / Trigger
Surface CI checks only verified workflow exit code 0 without querying DB_EU.gtm_autonomy_state.system_paused or auditing MX/role-alias quality before dispatch.

## 3. Quantified Benchmark / Evidence
Purged mx_valid=0 and dead generic aliases -> safely unpaused to system_paused=0 with 0% rolling bounce on subsequent 20+ sends.

## 4. How It Pulls Our 3 Chambers
Always penetrate DB_EU.gtm_autonomy_state directly; enforce mx_valid=1 and hard-bounce blocklist; target <2% bounce (hard breaker 6%).

## 5. Applicability Constraints & Hard Red Lines
Never blindly unpause system_paused=1 before purging dead aliases from gtm_send_queue.

## Verified Sources
- data/opc-ic-directive.json
- docs/opc-ic-board-memo.md
