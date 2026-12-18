# IND-AGENT-002: Anthropic Agent Evals & tau-bench: pass@k Exploration vs pass^k Production Consistency

- **Track**: `industry` (Industry Commercialization Pull (60% Ceiling Anchor))
- **Archetype**: `INDUSTRY_AGENT_BENCHMARK`
- **Target Engines**: `FLEET`
- **Linked Eval Tasks**: `EVAL-C3-003`, `EVAL-C3-005`

## 1. Context
Anthropic's Jan 2026 agent evaluation guide highlights that a 75%-reliable agent achieves 98.4% pass@3 (capability ceiling) but collapses to 42.2% pass^3 and 23.7% pass^5 (consecutive reliability), and recommends outcome-based grading over trajectory micromanagement.

## 2. Core Mechanism / Trigger
Match the metric to the chamber: reward Rainmaker for pass@k commercial upside discovery, enforce pass^k = 100% production reliability on IC red lines and CRO deploys, and judge by real environment state changes.

## 3. Quantified Benchmark / Evidence
75% per-run reliability => 23.7% pass^5; target pass^7 = 100% on red lines and live payment rails.

## 4. How It Pulls Our 3 Chambers
Track rolling pass^7 consecutive compliance (zero red-line breaches, zero pure-SRE days, 8/8 rails green) in docs/opc-eval-scorecard.md alongside 7d/14d business outcome deltas.

## 5. Applicability Constraints & Hard Red Lines
Keep all CI eval checks deterministic ($0 API cost) and export standardized L2 rubrics for on-demand model/prompt A/B evaluation.

## Verified Sources
- https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
- https://arxiv.org/abs/2412.14161
