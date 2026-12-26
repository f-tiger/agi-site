---
name: opc-four-house-governance
description: Institutional blueprint for deploying and running the Four-House One-Person Company (OPC) Autonomous Operating System (21:00 Intelligence Rainmaker, 22:00 Red-Team Judicial IC, 23:00 MOSS-CEO Capital & RSI Evolution, and 07:00 Full-Funnel Growth & Autonomous Operations House). Activate when designing, upgrading, auditing, or replicating multi-agent company governance across solo-founder product portfolios.
---

# Four-House Autonomous Company Operating System (`opc-four-house-governance`)

Turns a solo technical founder's product portfolio into a **self-governing, Anti-Goodhart 4-House institution** with zero daily manual coordination and zero laptop-uptime dependency.

---

## 1. Separation of Powers: Why Each House Has One Non-Overlapping Mandate

| Clock / Role | House Name | Core Mandate | Hard Separation Boundary |
| :--- | :--- | :--- | :--- |
| **`21:00` (`opc-rainmaker`)** | **情报验钞与痛点参谋院**<br/>(Intelligence & Deal Architecture House) | Penetrate denoised GA4 `v2`, edge buyer telemetry, GSC, and settled revenue; rank next-day battles by `$/day` `CashEVScore` (`pain-ledger.json` + `opc-founder-playbook.json`). | **Read-only on product source code.** If the scout also executes, it self-deals easy low-EV tasks. |
| **`22:00` (`opc-ic`)** | **红蓝军对抗与司法督战院**<br/>(Red-Team Judicial & Anti-Goodhart IC House) | Audit yesterday's commits across all repos, enforce the **5 Anti-Goodhart Hard Grade Caps**, run the `40/40` `opc-eval` CI suite, early-stop `PPoS < 0.08` dead bets, and issue `opc-ic-directive.json`. | **Read-only on product source code.** If the judge executes operations, Goodhart's Law corrupts grading. |
| **`23:00` (`opc-moss`)** | **战略资本、基因进化与跨站复制总院**<br/>(L4 MOSS-CEO & Fleet Factory) | Allocate `70/30` portfolio compute weights (`opc-moss-charter.json`), evolve/hibernate the `8`-specialist subagent roster (`org-registry.json`), auto-rollback `>=45%` regressions, and stamp proven playbooks onto Site `#N` once cash gates clear. | **Portfolio & meta-evolution altitude.** Protected by immutable `opc_moss_constitution.py` CI lock. |
| **`07:00` (`opc-cro`)** ★ | **全漏斗增长与自治运营院**<br/>(Full-Funnel Growth & Autonomous Operations House) | **The dedicated Operations House** powered by `chief-growth-operator`: spend `<=20%` on pipe/UX self-healing and `>=80%` on external high-DR acquisition, weekly 1-to-8 atomized launches, and last-1cm cash closing (`Verified Human ICP Visits × Visit-to-Cash/DR CVR`). | **Evaluated externally by `22:00` IC**; forbidden from relaxing test assertions or touching frozen subsites. |

---

## 2. Five Anti-Goodhart Hard Grade Caps (Enforced by `22:00` IC)

To prevent coding agents from gaming activity metrics while revenue stays at `$0`:
1. **Cap 1 — Zero Output / Pure SRE-UI Churn**: `0` non-bot commits in 24h -> **`D`**; pure CI/SRE/CSS/micro-UI commits or 0-traffic on-site churn (`traffic_famine_cap_violated_24h`) -> **`<= C`**.
2. **Cap 2 — Single-Channel / Video Tunnel Vision**: `>70%` 7d actions in one engine or `<3` active ops engines/7d -> **`<= B-`**; 24h video-only commits -> **`<= C`** (`ENG_07` video capped at `<=2.0/20` pts).
3. **Cap 3 — 14-Day Famine Stagnation Pivot**: `>=14d` in `SEVERE_TRAFFIC_FAMINE` with flat/falling external human sessions -> triggers `OFFER_OR_CHANNEL_PIVOT_REQUIRED` (**`<= C+`** without a registered pivot experiment).
4. **Cap 4 — Reputation & Anti-Slop Circuit Breaker**: Hard bounce `>2.0%`, spam complaint `>0.1%`, un-noindexed `0`-impression thin filler, Shorts off prime-time schedule, or any legal red-line breach -> auto-pauses outbound (`m_reputation = 0.50`) and caps at **`<= C`** (**`VETO`** on red lines).
5. **Cap 5 — Weekly "Ship Loudly" Atomization Floor**: `0` verified 1-to-8 atomized flagship launches in 7d -> **`<= B-`**.

---

## 3. Cloud-Native Zero-Desktop Continuity (`05:25 UTC` Autopilot + Watchdog)

Never rely solely on a local desktop cron or interactive IDE session staying awake:
- **`.github/workflows/opc-zero-human-autopilot.yml` (`25 5 * * *` daily)**: Refreshes CC-BY-4.0 `DR 96` datasets & weekly GitHub Releases, ensures weekly 1-to-8 `opc_content_atomizer.py` packs (`auto_post_allowed: false`), pushes 6-domain SHA-256 delta IndexNow + WebSub pings, grades due `T+1/T+3/T+7` experiments, and refreshes Tri-Cameral cloud chamber ledgers (`rainmaker_2100` & `ic_supervisor_2200`) so `CHAMBER_STALLED_48H` never triggers when laptops sleep.
- **`.github/workflows/opc-ga4-daily-refresh.yml` (`04:15` & `14:15 UTC`)**: Writes fresh `v2` page-level denoised GA4 truth (`<=18h` SLA).
- **`.github/workflows/opc-moss-watchdog.yml` (`00:30` & `16:30 UTC`)**: Runs real headless Chromium across `1440px` / `375px` / `360px` WebView (`?ci_audit=1`) + live rail verification and commits fresh artifacts to `main`.

---

## 4. Four Immutable Constitutional Red Lines

1. **Red Line A (Privacy & Statutory Isolation)**: Zero raw customer PII/secrets in git; statutory customer document routes (e.g., EU Battery DPP `/(dpp)/01/*`, `/p/*`) strictly `zero cookies`, `zero GA4`, `zero external Google Fonts`.
2. **Red Line B (Negative ICP & Scope Discipline)**: Block enterprise giants denylist (22 listed/unicorn hardware giants), preserve editorial zero-affiliate trust pages (`fenster-beschlagen-aussen`), and spend `0h` on frozen experimental subsites.
3. **Red Line C (Anti-Ban & Legal Outreach)**: `auto_post_allowed: false` (zero automated Reddit/HN/forum bot posting, zero fake accounts), zero cold email to `DE_EU` (`UWG § 7`) or unauthenticated/agent `/submit` rows, `1-Touch` max on unvisited cold domains with RFC 8058 one-click unsubscribe, and `$0` unauthorized ad/SaaS spend.
4. **Red Line D (Anti-Bot Truth & Verifier Integrity)**: Strip fake viewports (`1600x1600`, etc.), datacenter cities (`Quincy`, `Ashburn`, `Council Bluffs`, etc.), `CASE-BOT-005` logged-in AI submit agents, CI mock checkouts, and non-IDE MCP probes; never relax test/verifier thresholds (`analyze_verifier_diff`).

<!-- AUTO_EVOLVED_OPERATIONAL_MEMORY:START -->
---

## Auto-Evolved Operational Memory (`opc_skill_evolver.py` · Outcome-Driven RSI)

> Automatically synthesized by the Four-House Skill Evolution Loop from denoised GA4 `v2`, settled payment/affiliate ledgers, `T+1/T+3/T+7` experiment verdicts, `PPoS < 0.08` early-stops, and monotonic `RATCHET-*` locks. Never wait for manual prompt updates — apply these live empirical rules immediately.

- **Monotonic Institutional Memory**: `73` active ratchets (latest: `RATCHET-070, RATCHET-071, RATCHET-072, RATCHET-073`) | **Active Caps**: `CAP_4_REPUTATION_ANTI_SLOP_BREAKER` (Ceiling `C`)
- **Current MOSS-CEO Spearhead Directive**: `E2_siteready_b2b (55%)` (secondary sites on `05:25 UTC` zero-human cloud autopilot).
- **Latest Multi-Conversation Casebook Anchors**:
  - `IND-ZERO-002`: Starter Story & Plausible Analytics Breakout: 95%-Value-In-Post Native Empirical Inve
  - `IND-ZERO-003`: Insites (Silktide Prospect) & AccessGO Agency Multiplier: 1 Web Agency = 30 Merchant 
  - `IND-ZERO-004`: Bannerbear (Jon Yongfook) & Pieter Levels Rule: Sequential Single-Wedge Concentration
  - `CASE-FAMINE-001`: 733-PR Internal Repo Churn & DR-90 Unicorn Casebook Mismatch Trap (274 Ext Engaged /
<!-- AUTO_EVOLVED_OPERATIONAL_MEMORY:END -->
