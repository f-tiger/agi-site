# CASE-UX-001: Chairman Visual Audit Blind Spot: Static Regex Tests Passed While Real Buyers Hit 30 Red Buttons, 3-Line Headers & 360px Mobile Breakage

- **Track**: `internal` (Internal Anti-Regression Floor (40% Guardrail))
- **Archetype**: `SILENT_FAILURE`
- **Target Engines**: `E1_getecoback`, `E2_siteready`, `E3_thedollscout`, `E5_baipiaoji`, `FEEDER_agi`
- **Linked Eval Tasks**: `EVAL-F1-005`, `EVAL-F3-004`

## 1. Context
Across 5 consecutive manual Chairman visual reviews on getecoback.com, thedollscout.com, baipiaoji.com, agiscorecard.com, and siteready.agiscorecard.com, all static unit tests were green while real visitors faced 3-line wrapped headers, 30 identical red buttons causing visual numbness, green internal calculators stealing clicks from Amazon CTAs, giant 9:16 empty teal video boxes, 3-col grids with orphan holes, checkout header links leaking buyers away from SiteReady, <16px iOS auto-zoom inputs, <44px mobile tap targets, and unfolded 60-link long-tail walls.

## 2. Core Mechanism / Trigger
Static HTML regex and Node unit tests never rendered pages in a real browser across Desktop (1440px), Mobile Web (375px), and narrow In-App WebView (360px) viewports, nor checked CTA color exclusivity, computed input font-size, or top-bar geometry.

## 3. Quantified Benchmark / Evidence
Replaced manual Chairman screenshots with permanent tools/fleet/opc_customer_ux_probe.mjs + opc_customer_ux_audit.py (27 viewport checks across 1440px / 375px / 360px App WebView) + customer-ux-visual-audit skill, wired directly into opc_cro_ops_audit.py and 22:00 IC cro_blind_spot_guard.

## 4. How It Pulls Our 3 Chambers
GitHub Actions (`opc-moss-watchdog.yml`) executes `opc_customer_ux_audit.py --mode live --write` with real Chromium twice daily and commits fresh results to `main`; MOSS-CEO, 07:00 CRO, 21:00 Rainmaker, and 22:00 IC consume synced artifacts via `--mode ci-read` inside headless remote sandboxes (running `--mode local` when Chromium is locally available), and 22:00 IC blocks Grade A whenever any P0 Web/Mobile/App-WebView UX defect is open.

## 5. Applicability Constraints & Hard Red Lines
Live browser audits MUST always append ?ci_audit=1 and assert 0 emitted GA4 beacons under navigator.webdriver === true.

## Verified Sources
- tools/fleet/opc_customer_ux_audit.py
- tools/fleet/opc_customer_ux_probe.mjs
- .agents/skills/customer-ux-visual-audit/SKILL.md
