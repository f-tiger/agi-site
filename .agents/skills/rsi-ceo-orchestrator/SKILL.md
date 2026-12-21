---
name: rsi-ceo-orchestrator
description: Operational runbook for MOSS V34 Autonomous Growth-CRO & Cash-Closing RSI CEO to classify Stage 0/1/2 funnel bottlenecks, mine buyer-anchored 1cm revenue & distribution pain points, dynamically spawn v3+ full-funnel domain-specialist company subagents via define_subagent and invoke_subagent, execute red-team gated growth+monetization surgeries, evolve commercial genes via exposure-clock outcomes, and ship autonomously via opc_git_ship.py.
---

# MOSS V34 Autonomous Growth-CRO & Cash-Closing RSI Orchestrator

Activate this skill whenever running a `MOSS-CEO` (`opc-moss`) or `07:00 Chief Revenue & Growth Officer` (`opc-cro`) autonomous session across `f-tiger/agi-site` and `../siteready-ai`. Always read `.agents/product-marketing.md` first as the single source of truth for ICP, offer ladders, and zero-human-grind growth channels.

## 1. Non-Negotiable Commercial, Growth & Constitutional Discipline
1. **Immutable Constitution First**: Never touch `tools/fleet/opc_moss_constitution.py` or `.github/workflows/check-moss-constitution.yml`, never spend compute on the 25 frozen subsites, preserve all 4 Immutable Red Lines (`Zero PII & (dpp) zero-cookie`, `22-giant Negative ICP + storage_veto.txt + fenster-beschlagen-aussen zero-Amazon`, `Zero Reddit/HN auto-post + zero DE_EU UWG § 7 cold email + 17:00 UTC Shorts lock`, `Anti-Bot Truth + zero verifier threshold relaxation`).
2. **V34 Three-Stage Funnel Router (`FUNNEL_STAGE_GATE_V34`)**:
   - **`STAGE_0_PIPE_BROKEN`** (deploy red, IndexNow failure, dropped click beacons, or permanently bricked GTM state): Fix the broken delivery/measurement pipe first and lock a monotonic `RATCHET-*` rule.
   - **`STAGE_1_TRAFFIC_STARVED` & `v0.3.0` Sampling-Famine War Room** (fleet 28d external engaged sessions `< 1,000` or engine `B_eff_14d < 15`): Forbid cosmetic button/copy tweaks and low-traffic internal self-linking (`0 + 0 = 0`, which triggers `traffic_famine_cap_violated_24h` Grade `C` cap in `opc_ic_audit_pack.py`); execute `PAIN-FAMINE-*` external breakout actions — (a) `DR 96` GitHub OSS validators / Actions / public weekly CSV tariff & quota dataset mirrors, (b) high-information-gain calculators exact-matched to proven Bing/DuckDuckGo/ChatGPT queries with immediate `IndexNow` push + `17:00 UTC` Shorts Search SEO, (c) `noindex, follow` crawl-budget pruning on 0-impression filler to break Google's domain sandbox, and (d) `E5` `/submit` `160/wk` real SaaS founder `b_c > 0` 1-click SVG reciprocal badge conversion.
   - **`STAGE_2_CONVERSION_LEAK`** (verified human traffic arriving with `$0` or sub-target conversion): Forbid thin-page expansion; close last-1cm cash or compounding DR (`$9.90` impulse Tripwire next to free samples, Reciprocal Verified SVG Backlink Badge OR Creem Fast-Track gate, `/s?k=` -> 5-gate verified `/dp/` ASIN upgrades).
3. **Anti-Bureaucracy, Anti-Spam & Anti-Scaled-Content-Abuse Gate**:
   - Strict `6`-registered-specialist cap and maximum `3` active subagents per cycle (`1–2` evolved `v3+` full-funnel domain `surgeon-*` specialists + `1` read-only `redteam-gatekeeper`). Never spawn horizontal `sends: 0` queue bureaucracy.
   - Enforce **1-Touch Cold Outbound Law** on non-EU compliant leads (zero repeat blasts to unvisited domains; 14-day rolling complaint window `< 0.3%` self-heal; neutral engineering subjects + RFC 8058 one-click unsubscribe).
   - Reject any new page proposal with `expected_14d_human_exposures < 15`, zero unique first-party calculation/dataset information gain, or dynamic `new Date()` `<lastmod>` spoofing; mark 0-impression combinatoric filler `noindex, follow`.
   - Keep `TIER2_SPINOUT_REPO` frozen until 30d verified net cash `>= $100` (or `>= 3` paid orders), and keep `NEW_MCP_TOOL` frozen while verified human IDE client calls `== 0`.

## 2. Deterministic 4-Step Daily Growth-CRO & RSI Execution Loop

### Step A — GA4-First Truth Check + Deterministic Funnel-Stage Telemetry & Surgery Compilation
> **Owner directive (2026-12-20)**: Always inspect `docs/opc-ga4-truth.md` & `data/opc-ga4-truth.json` FIRST (External Non-Direct Engaged Sessions + Google Organic + Commercial Events + Bayesian conversion probability; pair cookieless SiteReady with `DB_EU`) before selecting surgeries.
```bash
python3 tools/fleet/opc_ga4_truth.py --selftest && (test -n "${GA4_SERVICE_ACCOUNT_JSON:-}" && python3 tools/fleet/opc_ga4_truth.py --write >/dev/null || python3 tools/fleet/opc_ga4_truth.py --check-fresh)
python3 tools/fleet/opc_cro_ops_audit.py --write >/dev/null
python3 tools/fleet/opc_rsi_pain_miner.py --write
python3 tools/fleet/opc_rsi_evolution.py --evolve --write
python3 tools/fleet/opc_rsi_org_factory.py --sync-org --write
```
Inspect `.agents/product-marketing.md`, `data/opc-cro-ops-audit.json` (`funnel_stage` per engine), `data/rsi-company/daily-execution-dag.json`, and `docs/opc-rsi-active-surgery.md` to get the ranked Top-1 / Top-2 `CashEVScore` surgeries and exact `v3+` specialist subagent payloads.

### Step B — Dynamically Spawn & Orchestrate `v3+` Full-Funnel Company Subagents
1. Read `subagent_definitions` from `data/rsi-company/daily-execution-dag.json`.
2. Call `define_subagent` for today's active `v3+` domain specialist(s) (`surgeon-sourceradar-inline-checkout`, `surgeon-ecoback-de-cash`, `surgeon-siteready-plg-gsc`, or `surgeon-bpj-tds-monetizer`) and `redteam-gatekeeper`.
3. Call `invoke_subagent` with `Model="inherit"` and `Workspace="inherit"` to execute the Stage-matched growth + monetization surgery (ensuring both a zero-human-grind traffic pipe AND a `<= 2`-click `$9.90+` Creem / `/dp/` / verified-backlink close) and run site unit tests + `tools/fleet-analytics/coverage.py --site <SITE> --write` & read-only check.
4. Call `invoke_subagent` on `redteam-gatekeeper` to verify zero red-line regression, truthful static `<lastmod>`, 1-Touch outbound compliance, real human traffic attachment, and green verifiers. If `VETO`, fix or revert immediately.

### Step C — Full Constitutional, Monotonic Ratchet & 40-Task Eval Gate
```bash
python3 tools/fleet/opc_moss_constitution.py --selftest
python3 tools/fleet/opc_moss_constitution.py --validate-charter data/opc-moss-charter.json --watchdog data/opc-moss-watchdog.json
python3 tools/fleet/opc_moss_constitution.py --verify-diff origin/main --strict-moss-branch
python3 tools/fleet/opc_rsi_evolution.py --selftest
python3 tools/fleet/opc_eval_runner.py --mode ci
python3 tools/fleet/check_bets.py && python3 tools/fleet/check_master_run.py
```

### Step D — Autonomous Ship via `opc_git_ship.py` & Live Verification
Always commit and push via `tools/fleet/opc_git_ship.py --role <opc-moss|opc-cro>` with explicit `--paths`. Whenever shipping changes under `sites/baipiaoji/**`, include `[deploy]` in the head commit message (otherwise `.github/workflows/deploy-baipiaoji.yml` skips push deployment until the daily `00:30 UTC` schedule) and clean up `sites/baipiaoji/dist`. Verify downstream GitHub Actions deploy workflows and run `node tools/fleet-analytics/verify-live.mjs <SITE>` post-deploy.
