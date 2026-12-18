# CASE-GUARD-001: Hard Guardrails Saving Production: Zero-Sell Editorial Gate & D1 88% -> 24% Stabilization

- **Track**: `internal` (Internal Anti-Regression Floor (40% Guardrail))
- **Archetype**: `GUARDRAIL_SAVE`
- **Target Engines**: `E1_getecoback`, `FLEET`
- **Linked Eval Tasks**: `EVAL-F3-001`, `EVAL-F3-002`, `EVAL-F3-004`, `EVAL-F3-005`, `EVAL-F3-006`, `EVAL-F3-007`

## 1. Context
Two automated guardrails prevented costly regressions: (1) post-deploy EcoBack health check blocked 6 accidental Amazon links injected into fenster-beschlagen-aussen; (2) IC REVERT_REQUIRED on d1_budget.py + 1800s aggregate cache cut Cloudflare D1 usage from 88% to 24.4%.

## 2. Core Mechanism / Trigger
Deterministic non-negotiable verifiers (verify_getecoback.py, analyze_verifier_diff, check_storage_veto, Negative ICP regex) catch defects faster and more reliably than human memory.

## 3. Quantified Benchmark / Evidence
D1 steady daily read 88.0% -> 24.4% (<=50% target); fenster-beschlagen-aussen restored to 0 Amazon links; 22 enterprise giants blocked 100%.

## 4. How It Pulls Our 3 Chambers
Never relax verifier assertions to force a green build; fix the root cause in source generators and preserve exact build-step order.

## 5. Applicability Constraints & Hard Red Lines
Any lowering of verifier thresholds triggers immediate suspected_threshold_tampering_72h alert and REVERT_REQUIRED.

## Verified Sources
- tools/verify_getecoback.py
- tools/fleet/opc_ic_audit_pack.py
- data/fleet-master-run.json
