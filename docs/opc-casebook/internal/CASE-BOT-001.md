# CASE-BOT-001: BaiPiaoJi /submit 85-90% Directory-Submission Bot Illusion

- **Track**: `internal` (Internal Anti-Regression Floor (40% Guardrail))
- **Archetype**: `BOT_ILLUSION`
- **Target Engines**: `E5_baipiaoji`
- **Linked Eval Tasks**: `EVAL-F1-001`

## 1. Context
920+ unauthenticated /submit entries & 151 post-submit views looked like thriving B2B founder demand, triggering a 30-email outreach pilot that yielded 0 clicks and 0 conversions.

## 2. Core Mechanism / Trigger
Forensic D1 audit proved only 6 rows were authenticated_founder; 85-90%+ came from SEO directory-submission SaaS and wrapper-farm Playwright bots (@mail.grokbot.com, @thereisnomoat.fyi, @546899.xyz, @agent.qq.com).

## 3. Quantified Benchmark / Evidence
30/30 emails sent -> 0% CTR, 0% conversion; 920 raw rows vs 6 real OAuth founders.

## 4. How It Pulls Our 3 Chambers
Permanently ban all cold email to unauthenticated /submit rows; gate free queue behind Google OAuth (nofollow) and route automated submitters onto $29/$79 Creem instant dofollow paywall.

## 5. Applicability Constraints & Hard Red Lines
Verified live in commit 62e5419 / f902b3c6; never reopen unauthenticated free submission or email /submit rows.

## Verified Sources
- data/opc-ic-directive.json
- tools/fleet/opc_ic_audit_pack.py
