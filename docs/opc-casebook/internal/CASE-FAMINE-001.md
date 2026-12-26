# CASE-FAMINE-001: 733-PR Internal Repo Churn & DR-90 Unicorn Casebook Mismatch Trap (274 Ext Engaged / 28d)

- **Track**: `internal` (Internal Anti-Regression Floor (40% Guardrail))
- **Archetype**: `INTERNAL_TRAFFIC_FAMINE_TRAP`
- **Target Engines**: `FLEET`, `E2_siteready`
- **Linked Eval Tasks**: `EVAL-F2-001`, `EVAL-C3-001`

## 1. Context
By Dec 25 2026, agi-site accumulated 733+ merged PRs and 20 shipped internal campaigns in 7 days across 6 separate domains, yet denoised GA4 truth recorded only ~274 external engaged users over 28 days (5 engaged yesterday) and $0 settled Creem revenue.

## 2. Core Mechanism / Trigger
Two coupled failure modes caused the famine: (1) mimicking DR-90 unicorn tactics (publishing on-site comparison pages, leaderboards, and A2A JSONs on DR-0 domains with zero external human distribution), and (2) splitting daily commits across 5 engines to satisfy multi-engine diversity optics while community-combat-digest sat unread without live domain pre-scan evidence.

## 3. Quantified Benchmark / Evidence
733 PRs + 20 on-site campaigns/7d -> 14 D-1 external users (5 engaged across 6 sites) & $0 Creem paid orders; 1/147 (0.68%) automated DB_EU cold-email complaint triggered auto-pause.

## 4. How It Pulls Our 3 Chambers
Freeze zero-traffic internal UI/page churn across secondary engines (KEEPALIVE_ONLY), stop automated cold email to non-technical German shops, and pair automated live HTTP pre-scanning (opc_chairman_20min_ammo.py) with 20 min/day of real human peer teardowns and n=273 empirical community posts.

## 5. Applicability Constraints & Hard Red Lines
Never relax GA4 de-noising filters or fake traffic metrics to exit famine; only real external human engaged sessions and settled Creem/affiliate orders count.

## Verified Sources
- docs/opc-ga4-truth.md
- docs/opc-experiment-ledger.md
- data/opc-moss-charter.json
