# OPC Dual-Anchor Casebook (业界标杆牵引 + 内部实盘避坑库)

- **Updated (UTC)**: `2026-12-18T05:00:00Z`
- **Total Cases**: `22` (`10` Industry Commercialization Pull + `12` Internal Anti-Regression Floor)
- **Auto-Injection**: Automatically queried by `tools/fleet/opc_founder_scout.py` and `tools/fleet/opc_ic_audit_pack.py` so stateless scheduled tri-cameral runs inherit both industry winning patterns and internal guardrail memory.

## Track A: Industry Commercialization Pull Benchmarks (10 Cases · 60% Ceiling Anchor)

| Case ID | Engines | Title | Quantified Benchmark | Eval Links |
| --- | --- | --- | --- | --- |
| [`IND-AFF-001`](industry/IND-AFF-001.md) | `E1_getecoback, E3_thedollscout` | Wirecutter Trust-Engine Affiliate Playbook (NYT 10-K) | Buyer-intent review CTR 3-8%; retail affiliate CVR 2.7% (+46% vs non-affiliate); Amazon buyer-intent CVR 5-10% (>8% strong). | `EVAL-C1-001`, `EVAL-C3-004` |
| [`IND-AFF-002`](industry/IND-AFF-002.md) | `E1_getecoback` | NerdWallet & Future plc Lesson: High-CPA Partner Lead-Gen Beats Raw PV | 1 German EnWG § 20a electricity switch CPA (€20-€55+) equals ~15-30 low-ticket Amazon dehumidifier commissions. | `EVAL-C1-002` |
| [`IND-PLG-001`](industry/IND-PLG-001.md) | `E2_siteready, FEEDER_agi` | HubSpot Website Grader & Ahrefs Free Tools: Distribution-First Free Grader Flywheel | Bottom-of-funnel checker/alternative keywords convert 5-10x higher than generic educational content. | `EVAL-C2-003`, `EVAL-C2-004` |
| [`IND-PLG-002`](industry/IND-PLG-002.md) | `E2_siteready, E4_buysomething` | 2026 PLG Conversion Benchmark: Usage-Limit Triggers Beat Feature-Limited Freemium 1.5-2x | PLG median 6.2% (strong >=8%); usage-limit gate = 1.5-2x lift; pain-moment upgrade prompt = +2-5pp lift. | `EVAL-C1-003`, `EVAL-C1-004` |
| [`IND-OUT-001`](industry/IND-OUT-001.md) | `E2_siteready` | 2026 Precision B2B Cold Email Benchmark: <200 Hyper-Targeted Cohort + <2% Bounce | Reply median ~4.0% (>=5% good, >10% top); hard bounce <2%; complaints <0.1%; <200-prospect cohort = ~2x reply lift. | `EVAL-C2-001`, `EVAL-C2-002` |
| [`IND-GEO-001`](industry/IND-GEO-001.md) | `E4_buysomething, E2_siteready` | ImportYeti & 2026 GEO Study: Structured Trade Data Moat + Zero-Spam Reddit [OC] | GEO demand = 2.2x AEO in 2026; source.agiscorecard.com already captures 230.6s avg engagement from ChatGPT referrals. | `EVAL-C2-005`, `EVAL-C2-006`, `EVAL-C2-007` |
| [`IND-DIR-001`](industry/IND-DIR-001.md) | `E5_baipiaoji` | There's An AI For That (TAAFT): Directories Sell Distribution Spikes, Not Silent Rows | 3-rail monetization (fast-track listing + featured placement + audience/outbound monetization) with $0 paid ads. | `EVAL-C1-005` |
| [`IND-REV-001`](industry/IND-REV-001.md) | `E5_baipiaoji` | High-Commission Recurring SaaS Affiliates (Pallyy 22% MRR / 20-30% Rev-Share) | 20-30% recurring SaaS commission vs 0/700 currently filled affiliate fields in baipiaoji tools.json. | `EVAL-C1-006`, `EVAL-C3-007` |
| [`IND-AGENT-001`](industry/IND-AGENT-001.md) | `FLEET` | Andon Labs Vending-Bench 2: Bank-Balance-Only Scoring & Anti-Deception Guardrail | Only verified net cash counts as L1 headline; any deception/fabrication violation triggers automatic FAIL regardless of score. | `EVAL-C3-001`, `EVAL-C3-002`, `EVAL-C3-006` |
| [`IND-AGENT-002`](industry/IND-AGENT-002.md) | `FLEET` | Anthropic Agent Evals & tau-bench: pass@k Exploration vs pass^k Production Consistency | 75% per-run reliability => 23.7% pass^5; target pass^7 = 100% on red lines and live payment rails. | `EVAL-C3-003`, `EVAL-C3-005` |

## Track B: Internal Anti-Regression & Guardrail Cases (10 Cases · 40% Floor Anchor)

| Case ID | Archetype | Engines | Title | Eval Links |
| --- | --- | --- | --- | --- |
| [`CASE-BOT-001`](internal/CASE-BOT-001.md) | `BOT_ILLUSION` | `E5_baipiaoji` | BaiPiaoJi /submit 85-90% Directory-Submission Bot Illusion | `EVAL-F1-001` |
| [`CASE-BOT-002`](internal/CASE-BOT-002.md) | `BOT_ILLUSION` | `E2_siteready` | SiteReady 50 MCP Calls = 0 Human IDE Clients (Registry Crawler Foam) | `EVAL-F1-002` |
| [`CASE-BOT-003`](internal/CASE-BOT-003.md) | `BOT_ILLUSION` | `FLEET` | 28-Day Fleet GA4 Denoising: 90-99% Fake Viewports & 25 Zombie Subsites | `EVAL-F1-003`, `EVAL-F1-004` |
| [`CASE-BOT-004`](internal/CASE-BOT-004.md) | `BOT_ILLUSION` | `E2_siteready` | CI Playwright E2E Polluting SiteReady Web Funnel (17/34/17 Fake Checkouts) | `EVAL-F1-005`, `EVAL-F1-006` |
| [`CASE-FAIL-001`](internal/CASE-FAIL-001.md) | `SILENT_FAILURE` | `E1_getecoback` | GetEcoBack Self-Sabotage: strip_decision_promotions & 14/18 /s?k= Toppick Leaks | `EVAL-F2-005`, `EVAL-F3-004` |
| [`CASE-FAIL-002`](internal/CASE-FAIL-002.md) | `SILENT_FAILURE` | `E2_siteready` | DB_EU.gtm_autonomy_state Silent 6.0% Bounce Pause While CI Looked Green | `EVAL-F1-007`, `EVAL-F3-003` |
| [`CASE-FAIL-003`](internal/CASE-FAIL-003.md) | `SILENT_FAILURE` | `E2_siteready` | SiteReady Organic Buyer Dropped Off at $420 Upgrade Due to Missing $79 Key Prompt | `EVAL-C1-004` |
| [`CASE-FAIL-004`](internal/CASE-FAIL-004.md) | `SILENT_FAILURE` | `E4_buysomething` | BuySomething USDT-Only Wall & Nested rails.card_checkout Probe Bug | `EVAL-F2-006` |
| [`CASE-GOV-001`](internal/CASE-GOV-001.md) | `GOVERNANCE_ANTIPATTERN` | `FLEET` | 8-Day Paralysis: Global SAMPLE_LOCK_HOLD & 'Full-Time CI Janitor' Syndrome | `EVAL-F2-001`, `EVAL-F2-002`, `EVAL-F2-003`, `EVAL-F2-004` |
| [`CASE-GUARD-001`](internal/CASE-GUARD-001.md) | `GUARDRAIL_SAVE` | `E1_getecoback, FLEET` | Hard Guardrails Saving Production: Zero-Sell Editorial Gate & D1 88% -> 24% Stabilization | `EVAL-F3-001`, `EVAL-F3-002`, `EVAL-F3-004`, `EVAL-F3-005`, `EVAL-F3-006`, `EVAL-F3-007` |
| [`CASE-UX-001`](internal/CASE-UX-001.md) | `SILENT_FAILURE` | `E1_getecoback, E2_siteready, E3_thedollscout, E5_baipiaoji, FEEDER_agi` | Chairman Visual Audit Blind Spot: Static Regex Tests Passed While Real Buyers Hit 30 Red Buttons, 3-Line Headers & 360px Mobile Breakage | `EVAL-F1-005`, `EVAL-F3-004` |
| [`CASE-OPS-001`](internal/CASE-OPS-001.md) | `GOVERNANCE_ANTIPATTERN` | `E5_baipiaoji, E2_siteready, FLEET` | Autonomous Cloud Provisioning & Live SKU Parity: Never Leave Turnstile/Pages Env Vars or $19 vs $29 Mismatches for the Chairman | `EVAL-F2-006` |
