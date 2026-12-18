# CASE-FAIL-003: SiteReady Organic Buyer Dropped Off at $420 Upgrade Due to Missing $79 Key Prompt

- **Track**: `internal` (Internal Anti-Regression Floor (40% Guardrail))
- **Archetype**: `SILENT_FAILURE`
- **Target Engines**: `E2_siteready`
- **Linked Eval Tasks**: `EVAL-C1-004`

## 1. Context
The single Google-indexed page (/eu-battery) brought a real human ICP buyer who clicked the $420 upgrade tier and exited without starting Creem checkout.

## 2. Core Mechanism / Trigger
The upgrade form required an existing $79 LOCK_79 license key with no 1-click rescue path to buy $79 Lock or $499 Direct right inside the prompt, and lacked an inline sample GS1 QR / live DPP preview bar above checkout.

## 3. Quantified Benchmark / Evidence
Shipped pre-checkout GS1 QR proof bar + live /01/04260000000011/21/RV2027001 link + 1-click $79/$499 rescue buttons in siteready-ai commit 2955613.

## 4. How It Pulls Our 3 Chambers
Whenever real human buyers click pricing without starting checkout, remove gating friction immediately and show verifiable live deliverables before the payment button.

## 5. Applicability Constraints & Hard Red Lines
Keep statutory /01/* sample route 100% cookie-free and GA4-free.

## Verified Sources
- ../siteready-ai/apps/web/src/app/(marketing)/eu-battery/EuBatteryCheckoutForm.tsx
