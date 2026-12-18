# CASE-BOT-003: 28-Day Fleet GA4 Denoising: 90-99% Fake Viewports & 25 Zombie Subsites

- **Track**: `internal` (Internal Anti-Regression Floor (40% Guardrail))
- **Archetype**: `BOT_ILLUSION`
- **Target Engines**: `FLEET`
- **Linked Eval Tasks**: `EVAL-F1-003`, `EVAL-F1-004`

## 1. Context
Raw GA4 pageviews across 30+ subdomains created false confidence until cross-filtering stripped fake viewports (800x600, 1280x1200, 1366x1366, 1600x1600, bpj Direct 390x844) and cloud cities (Council Bluffs, Boardman, Quincy, Ashburn).

## 2. Core Mechanism / Trigger
25 experimental subsites had 96-100% bot noise, while authentic human engagement concentrated strictly on 5 active engines + 1 authority feeder (agiscorecard.com). Meanwhile cookieless SiteReady GA4 undercounted real D1 buyers.

## 3. Quantified Benchmark / Evidence
~270 real external engaged sessions/28d concentrated on 5 engines + 1 feeder; 0 hours allocated to 25 frozen subsites.

## 4. How It Pulls Our 3 Chambers
Enforce tools/fleet-reporting/denoised_ga4.py filters permanently; report raw vs denoised side-by-side over closed UTC windows; use DB_EU human_icp_buyer for cookieless SiteReady.

## 5. Applicability Constraints & Hard Red Lines
Never commit private GA4 exports into git worktrees; keep output strictly under /tmp.

## Verified Sources
- tools/fleet-reporting/denoised_ga4.py
- tools/fleet/opc_founder_scout.py
