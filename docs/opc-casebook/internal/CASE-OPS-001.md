# CASE-OPS-001: Autonomous Cloud Provisioning & Live SKU Parity: Never Leave Turnstile/Pages Env Vars or $19 vs $29 Mismatches for the Chairman

- **Track**: `internal` (Internal Anti-Regression Floor (40% Guardrail))
- **Archetype**: `GOVERNANCE_ANTIPATTERN`
- **Target Engines**: `E5_baipiaoji`, `E2_siteready`, `FLEET`
- **Linked Eval Tasks**: `EVAL-F2-006`

## 1. Context
Code shipped support for Turnstile and Creem fast-track checkout on baipiaoji.com while Cloudflare Pages env vars (TURNSTILE_SITE_KEY, TURNSTILE_SECRET_KEY, CREEM_FAST_TRACK_CHECKOUT_URL) remained unset and UI copy referenced $19 (tier=fasttrack19) even though the live active Creem SKU was $29 (prod_5wDp6TvjQW1lnPSMG8yypV).

## 2. Core Mechanism / Trigger
Agents stopped at writing code and handed a manual configuration checklist to the Chairman instead of using connected Cloudflare MCP and live Creem API to provision widgets, merge Pages env vars, and verify SKU price parity directly.

## 3. Quantified Benchmark / Evidence
Auto-provisioned Cloudflare Turnstile widget + 3 aiyangmao Pages env vars (19 -> 22 keys, 100% existing preserved, zero secrets printed), aligned UI copy to live $29 Creem SKU, and empirically verified GA4 Service Account 403 read-only boundary.

## 4. How It Pulls Our 3 Chambers
MOSS-CEO and 07:00 CRO MUST exhaust connected Cloudflare MCP, Creem API, and GitHub CLI to complete cloud configuration autonomously before reporting; escalate to Chairman ONLY when an API empirically returns 403/IAM restriction or requires personal bank/identity sign-off.

## 5. Applicability Constraints & Hard Red Lines
Never print or commit secrets; always verify before/after env var key counts and preservedAllExisting === true when patching Cloudflare Pages.

## Verified Sources
- .agents/skills/customer-ux-visual-audit/SKILL.md
- tools/fleet/opc_customer_ux_audit.py
