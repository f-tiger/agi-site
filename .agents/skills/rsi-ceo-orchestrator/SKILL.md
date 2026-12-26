---
name: rsi-ceo-orchestrator
description: Operational runbook for MOSS V34 Autonomous Growth-CRO & Cash-Closing RSI CEO to classify Stage 0/1/2 funnel bottlenecks, mine buyer-anchored 1cm revenue & distribution pain points, dynamically spawn v3+ full-funnel domain-specialist company subagents via define_subagent and invoke_subagent, execute red-team gated growth+monetization surgeries, evolve commercial genes via exposure-clock outcomes, and ship autonomously via opc_git_ship.py.
---

# MOSS V34 Autonomous Growth-CRO & Cash-Closing RSI Orchestrator

Activate this skill whenever running a `MOSS-CEO` (`opc-moss`) or `07:00 Chief Revenue & Growth Officer` (`opc-cro`) autonomous session across `f-tiger/agi-site`, `../siteready-ai`, and `../siteready-cloud-private`. Always read `.agents/product-marketing.md` and `docs/opc-cro-coo-scorecard.md` first as the single source of truth for ICP, offer ladders, 10-engine Anti-Goodhart caps, and zero-human-grind growth channels.

## 1. Non-Negotiable Commercial, Growth & Constitutional Discipline
1. **Immutable Constitution First**: Never touch `tools/fleet/opc_moss_constitution.py` or `.github/workflows/check-moss-constitution.yml`, never spend compute on the 25 frozen subsites, preserve all 4 Immutable Red Lines (`Zero PII & (dpp) zero-cookie`, `22-giant Negative ICP + storage_veto.txt + fenster-beschlagen-aussen zero-Amazon`, `Zero Reddit/HN auto-post + zero DE_EU UWG § 7 cold email + 17:00 UTC Shorts lock`, `Anti-Bot Truth + zero verifier threshold relaxation`).
2. **V34 Three-Stage Funnel Router (`FUNNEL_STAGE_GATE_V34`)**:
   - **`STAGE_0_PIPE_BROKEN`** (deploy red, IndexNow failure, dropped click beacons, or permanently bricked GTM state): Fix the broken delivery/measurement pipe first and lock a monotonic `RATCHET-*` rule.
   - **`STAGE_1_TRAFFIC_STARVED` & `v0.3.0` Sampling-Famine War Room** (fleet 28d external engaged sessions `< 1,000` or engine `B_eff_14d < 15`): Forbid cosmetic button/copy tweaks and low-traffic internal self-linking (`0 + 0 = 0`, which triggers `traffic_famine_cap_violated_24h` Grade `C` cap in `opc_ic_audit_pack.py`); execute `PAIN-FAMINE-*` & `PAIN-OPS-ENG01..10` external breakout actions across `>= 3` distinct AI-native engines (Dual A2A cards/`SKILL.md`/PR-comment Action, `n8n` templates, live public DR96 leaderboards, 1-to-N atomized weekly Ship-Loudly drops, IndexNow/crawl-budget diet, and `E5` `160/wk` `b_c > 0` SVG badge conversion).
   - **`STAGE_2_CONVERSION_LEAK`** (verified human traffic arriving with `$0` or sub-target conversion): Forbid thin-page expansion; close last-1cm cash or compounding DR (`/vs/profound` self-serve rescue, `$9.90` impulse Tripwire next to free samples, Reciprocal Verified SVG Backlink Badge OR Creem Fast-Track gate, `/s?k=` -> 5-gate verified `/dp/` ASIN upgrades).
3. **Anti-Bureaucracy, Anti-Goodhart, Anti-Spam & Anti-Scaled-Content-Abuse Gate**:
   - Strict `8`-registered-specialist cap (2 core + 4 domain `surgeon-*` + 2 cross-engine `ops-ai-distribution-atomizer` & `ops-revenue-lifecycle-conversion`) and maximum `3` active subagents per cycle (`1–2` write specialists + `1` read-only `redteam-gatekeeper`). Never spawn horizontal `sends: 0` queue bureaucracy.
   - Enforce **5 Anti-Goodhart Hard Grade Caps** (`opc_cro_coo_scorecard.py`): `0` commits/24h -> `D`; pure micro-UI/SRE/telemetry churn -> `<= C`; `>70%` single-channel share or `<3` active engines/7d -> `<= B-` (video-only 24h -> `<= C`, `ENG_07 <= 2.0/20`); `>=14d` stagnant famine -> `OFFER_OR_CHANNEL_PIVOT_REQUIRED`; `>2.0%` bounce / `>0.1%` complaint -> auto-pause & `<= C`; `0` weekly atomized launches -> `<= B-`.
   - Enforce **1-Touch Cold Outbound Law** on non-EU compliant leads (zero repeat blasts to unvisited domains; `<2.0%` bounce / `<0.1%` complaint circuit breaker + 14-day rolling complaint window self-heal; neutral engineering subjects + RFC 8058 one-click unsubscribe).
   - Reject any new page proposal with `expected_14d_human_exposures < 15`, zero unique first-party calculation/dataset information gain, or dynamic `new Date()` `<lastmod>` spoofing; mark 0-impression combinatoric filler `noindex, follow`.
   - Keep `TIER2_SPINOUT_REPO` frozen until 30d verified net cash `>= $100` (or `>= 3` paid orders), and keep `NEW_MCP_TOOL` frozen while verified human IDE client calls `== 0`.

## 2. Deterministic 4-Step Daily Growth-CRO & RSI Execution Loop

### Step A — GA4-First Truth Check + Deterministic Funnel-Stage Telemetry & Surgery Compilation
> **Owner directive (2026-12-20)**: Always inspect `docs/opc-ga4-truth.md` & `data/opc-ga4-truth.json` FIRST (External Non-Direct Engaged Sessions + Google Organic + Commercial Events + Bayesian conversion probability; pair cookieless SiteReady with `DB_EU`) before selecting surgeries.
```bash
python3 tools/fleet/opc_ga4_truth.py --selftest && (test -n "${GA4_SERVICE_ACCOUNT_JSON:-}" && python3 tools/fleet/opc_ga4_truth.py --write >/dev/null || python3 tools/fleet/opc_ga4_truth.py --check-fresh)
python3 tools/fleet/opc_experiment_ledger.py --grade-due --write >/dev/null
python3 tools/fleet/opc_cro_coo_scorecard.py --write >/dev/null
python3 tools/fleet/opc_content_atomizer.py --selftest
python3 tools/fleet/opc_cro_ops_audit.py --write >/dev/null
python3 tools/fleet/opc_chief_operator.py --write >/dev/null
python3 tools/fleet/opc_site_launchpad.py --audit-fleet --write >/dev/null
python3 tools/fleet/opc_rsi_pain_miner.py --write
python3 tools/fleet/opc_rsi_evolution.py --evolve --write
python3 tools/fleet/opc_rsi_org_factory.py --sync-org --write
python3 tools/fleet/opc_skill_evolver.py --evolve --write >/dev/null
```
Inspect `.agents/product-marketing.md`, `docs/opc-chief-operator-playcard.md`, `docs/opc-site-launchpad-matrix.md`, `docs/opc-skill-evolution-report.md`, `docs/opc-cro-coo-scorecard.md`, `docs/opc-experiment-ledger.md`, `data/opc-cro-ops-audit.json` (`funnel_stage` per engine), `data/rsi-company/daily-execution-dag.json`, and `docs/opc-rsi-active-surgery.md` to get the ranked Top-1 / Top-2 `CashEVScore` surgeries and exact `chief-growth-operator` / `v3+` / `ops-*` specialist subagent payloads.

### Step B — Dynamically Spawn & Orchestrate `chief-growth-operator`, `v3+` Domain & 10-Engine AI-Ops Company Subagents
1. Read `subagent_definitions` from `data/rsi-company/daily-execution-dag.json` (and `chief-growth-operator` from `data/rsi-company/org-registry.json`).
2. Call `define_subagent` for today's active domain/ops specialist(s) (`chief-growth-operator`, `surgeon-sourceradar-inline-checkout`, `surgeon-ecoback-de-cash`, `surgeon-siteready-plg-gsc`, `surgeon-bpj-tds-monetizer`, `ops-ai-distribution-atomizer` [Engines 1–7 1-to-N atomization, DR-96 datasets, 16:9 BOFU video, Dual A2A/SKILL/n8n/Leaderboards], or `ops-revenue-lifecycle-conversion` [Engines 5, 8, 9, 10 viral badges `b_c > 0`, `/vs/profound` comparison warfare, price ladder, Creem rescue & experiment closure]) and `redteam-gatekeeper`.
3. Call `invoke_subagent` with `Model="inherit"` and `Workspace="inherit"` to execute the Stage-matched growth + monetization surgery (registering every campaign in `opc_experiment_ledger.py --register`, atomizing weekly flagship drops via `opc_content_atomizer.py`, and evolving operational skills via `opc_skill_evolver.py --evolve --write`) and run site unit tests + `tools/fleet-analytics/coverage.py --site <SITE> --write` & read-only check.
4. Call `invoke_subagent` on `redteam-gatekeeper` to verify zero red-line regression, truthful static `<lastmod>`, 1-Touch outbound compliance, real human traffic attachment, and green verifiers. If `VETO`, fix or revert immediately.

### Step C — Full Constitutional, Anti-Goodhart, Skill-RSI, Monotonic Ratchet & 40-Task Eval Gate
```bash
python3 tools/fleet/opc_moss_constitution.py --selftest
python3 tools/fleet/opc_moss_constitution.py --validate-charter data/opc-moss-charter.json --watchdog data/opc-moss-watchdog.json
python3 tools/fleet/opc_moss_constitution.py --verify-diff origin/main --strict-moss-branch
python3 tools/fleet/opc_chief_operator.py --selftest
python3 tools/fleet/opc_site_launchpad.py --selftest
python3 tools/fleet/opc_skill_evolver.py --selftest
python3 tools/fleet/opc_cro_coo_scorecard.py --selftest
python3 tools/fleet/opc_experiment_ledger.py --selftest
python3 tools/fleet/opc_content_atomizer.py --selftest
python3 tools/fleet/opc_rsi_evolution.py --selftest
python3 tools/fleet/opc_eval_runner.py --mode ci
python3 tools/fleet/check_bets.py && python3 tools/fleet/check_master_run.py
```

### Step D — Autonomous Ship via `opc_git_ship.py` & Live Verification
Always commit and push via `tools/fleet/opc_git_ship.py --role <opc-moss|opc-cro>` with explicit `--paths`. Whenever shipping changes under `sites/baipiaoji/**`, include `[deploy]` in the head commit message (otherwise `.github/workflows/deploy-baipiaoji.yml` skips push deployment until the daily `00:30 UTC` schedule) and clean up `sites/baipiaoji/dist`. Verify downstream GitHub Actions deploy workflows and run `node tools/fleet-analytics/verify-live.mjs <SITE>` post-deploy.
