# CASE-GOV-001: 8-Day Paralysis: Global SAMPLE_LOCK_HOLD & 'Full-Time CI Janitor' Syndrome

- **Track**: `internal` (Internal Anti-Regression Floor (40% Guardrail))
- **Archetype**: `GOVERNANCE_ANTIPATTERN`
- **Target Engines**: `FLEET`
- **Linked Eval Tasks**: `EVAL-F2-001`, `EVAL-F2-002`, `EVAL-F2-003`, `EVAL-F2-004`

## 1. Context
For 8 straight days, global SAMPLE_LOCK_HOLD froze all UI/conversion improvements across the entire fleet because one new page had N<50, causing 07:00 CRO to spend 100% effort on internal CI/UA scripts with $0 cash progress.

## 2. Core Mechanism / Trigger
Over-broad compliance freezes + unmeasured SRE busywork turned a revenue-seeking OPC into a self-policing bureaucracy.

## 3. Quantified Benchmark / Evidence
Replaced global freeze with REVENUE_FIRST_CONVERSION_UNLOCK + programmatic <=20% SRE cap (evaluate_cro_sre_cap_24h caps SRE-only CRO runs at Grade C).

## 4. How It Pulls Our 3 Chambers
Default to REVENUE_FIRST_CONVERSION_UNLOCK unless one of the 4 true hard red lines breaks; programmatically enforce >=1 revenue-bearing ship per CRO cycle.

## 5. Applicability Constraints & Hard Red Lines
Never weaken the 4 true hard red lines (PII/DPP zero-cookie, 22 Negative ICP giants, live checkout/6% bounce, >80% D1 quota).

## Verified Sources
- tools/fleet/opc_ic_audit_pack.py
- docs/opc-ic-supervisor-automation.md
