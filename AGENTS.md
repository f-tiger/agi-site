# Delivery preference

For website launches and material product improvements, complete the product, live verification, marketing design, authorized marketing actions and measurement. Deployment alone does not complete the task.

Define the intended buyer, concrete free and paid value, actual payment readiness and evidence required to improve the offer. Use existing channels and reporting where appropriate. Distinguish tests, scheduled posts, published posts, visits, checkout intent and verified revenue. Record remaining uncertainties honestly.

This preference does not authorize new advertising spend, domain purchases, recurring expenses or unsolicited messages to people. Continue following the repository and site-specific instructions.

# Mandatory GA4 on future releases (owner instruction, 2026-10-03)

Every new website, subdomain, public page and tool must ship with working GA4
pageview measurement and the meaningful actions needed to assess its growth.
This includes pages added by scheduled generators. Analytics is a release
requirement alongside SEO, GEO and applicable IndexNow checks.

Register each hostname and its approved existing property in
`tools/fleet-analytics/registry.json`. After ALL page generators, run
`coverage.py --site SITE --write`, then the same command without `--write`.
Run `verify-live.mjs SITE` after deployment. Missing, duplicate or wrong-property
tags block release. New tools must wire fixed actions such as actual completion,
export, affiliate click or signup; examples and clicks are not revenue.

Use the shared opt-in channel, preserve refusal/withdrawal across templates,
keep first-party counts separate, and never send customer inputs or files.
Private account, purchase-delivery and customer-document exceptions must be
explicitly documented. Do not remove these privacy exclusions to pass a gate.
Documented exception (`siteready.agiscorecard.com`): public `(marketing)` routes
report via dedicated cookieless Consent Mode v2 stream `G-PJXS6PG6EG` (EU TDDDG § 25
`client_storage: "none"`), while statutory EU Battery Regulation (EU) 2023/1542
GS1 Digital Link customer documents under `(dpp)/01/*` and `/p/*` render via an
isolated root layout with zero cookies, zero GA4, and zero external Google Fonts.
Frontend tests are not proof of GA4 backend receipt; verify receipt separately
with genuine traffic, and report missing access or processing lag honestly.

# Fleet account integration (2026-10-04)

All new canonical fleet sites must support the shared Google registration entry. Follow `tools/fleet-account/README.md`: explicit hub consent, exact host allowlist, per-host sessions and private account routes. Include the shared module in deployment path filters and run account security/live checks. Registration does not grant paid access or subscribe users to marketing.

# Default analytics (owner instruction, 2026-10-05)
Public fleet pages start GA4 by default without a consent popup. This supersedes
the earlier opt-in startup requirement. Preserve explicit stored opt-outs, the
footer toggle, QA/DNT/GPC exclusions, isolated Google frame, fixed sanitized
events and private-page exclusions. Do not restore a first-visit consent panel.

# MCP observability release requirement (owner instruction, 2026-11-27)

Every new or materially changed fleet MCP must be traceable and measurable before
release. Use bounded, privacy-preserving server-side records for tool/outcome,
time window and available caller signals. Distinguish authenticated principals,
self-declared client metadata, User-Agent heuristics and unknown/unmeasured data;
never present those signals as verified people or referring websites. Separate
CI/operator/indexer/demo/probe traffic from business evidence, honor existing
QA/DNT/GPC exclusions, and expose aggregate reporting without raw credentials,
customer inputs or private identities. Verify coverage, exclusions and the
reporting window in tests; disclose unsupported routes and historical gaps.
Deployment must verify the live version before publishing its registry version.

# Unattended automation Git push protocol (owner instruction, 2026-12-15)

In scheduled or unattended automation sessions (`MOSS-CEO`, `21:00` Rainmaker, `22:00` IC Chair, `07:00` CRO, or any automated repository sync across `agi-site` and `../siteready-ai`), never rely on bare `git push origin main`:
1. Unattended sandbox policy may reject direct `POST git-receive-pack` to `refs/heads/main` with `HTTP 403`, fresh VMs require a standalone `gh auth status` call before git's credential helper is wired, isolated Git worktrees may run on detached `HEAD`, and hourly bots frequently advance `origin/main`.
2. Always commit and push via `python3 /home/antigravity/f-tiger/agi-site/tools/fleet/opc_git_ship.py --repo <repo_path> --role <opc-moss|opc-rainmaker|opc-ic|opc-cro> --message "<commit_msg>" --paths <file1> <file2> ...` (run `--selftest` when modifying the shipper). It bootstraps `gh auth status`, rebases with `--autostash` onto latest `origin/main`, pushes `HEAD:refs/heads/main`, and on `HTTP 403` automatically falls back to pushing `opc-auto/*` + `gh pr create --base main` + `gh pr merge --rebase --delete-branch` (zero manual PR review bottleneck for MOSS).

# V31 Full-Autonomy MOSS-CEO & 4-role scheduled automation hot-reload override (owner instruction, 2026-12-18)

In scheduled or unattended OPC sessions (`MOSS-CEO`, `21:00` Rainmaker, `22:00` IC Chair, `07:00` CRO), this rule supersedes any older V12/V23/V24/V26/V29/V30 prompt wording still stored in the host `Scheduled Tasks` / `Automations` trigger UI:
1. Immediately after syncing latest `origin/main` on `agi-site` (and `../siteready-ai`), read `data/opc-moss-charter.json` (L4 MOSS dynamic 5-engine weights & bounded overrides) and execute the authoritative in-repo V31 prompt mirror for your role as your primary instructions:
   - `MOSS-CEO` (`opc-moss`, daily `23:00` + watchdog wakeup): `docs/opc-moss-ceo-automation.md`
   - `21:00` Rainmaker (`opc-rainmaker`): `docs/opc-rainmaker-automation.md`
   - `22:00` IC Supervisor (`opc-ic`): `docs/opc-ic-supervisor-automation.md`
   - `07:00` Morning CRO (`opc-cro`): `docs/opc-daily-automation.md`
2. Full Autonomous Commercial Execution under Immutable Constitutional Guard (`tools/fleet/opc_moss_constitution.py` + `.github/workflows/check-moss-constitution.yml`):
   - **Zero PR-Review Bottleneck & Zero-Human-Registration Commercial Exploration**: Per explicit Chairman directive (`2026-12-18`), `MOSS-CEO` operates in `FULL_AUTONOMOUS_EXECUTION` mode with maximum commercial authority — no Chairman PR review is required, and MOSS must NEVER wait on the Chairman to register external websites/accounts as an excuse for inaction. MOSS autonomously explores, builds, tests, and ships directly to `main` via `opc_git_ship.py --role opc-moss` across: (a) `data/opc-moss-charter.json` / `data/opc-moss-history.json` / `docs/opc-moss-ceo-brief.md` (`>=70%` core 5 engines + `<=30%` zero-registration growth exploration), (b) tri-cameral prompts (`docs/opc-*.md`, `AGENTS.md`) and governance scripts (`tools/fleet/opc_*.py`), (c) direct commercial improvements across the 5 active engines + 1 authority feeder (`sites/getecoback/**`, `sites/baipiaoji/**`, `sites/thedollscout/**`, `sites/buysomething/**`, `sites/agiscorecard/**`, `../siteready-ai/apps/**`), and (d) self-owned zero-registration acquisition/monetization assets (GitHub OSS tools, reusable GitHub Actions, MCP servers with OIDC registry publishing, public GEO benchmark/tariff Datasets, already-authenticated `X`/`YouTube Shorts`/`TikTok`/compliant non-DE `Resend` pipelines, and Creem self-serve SKUs), protected by mandatory pre-ship self-tests, 40-task `opc-eval` CI gate, and 14-day auto-rollback on regression. Only `tools/fleet/opc_moss_constitution.py`, `.github/workflows/check-moss-constitution.yml`, the 4 legal/safety red lines, and the 25 frozen subsites remain CI-locked against `opc-moss/*` self-modification.
   - **5 Active Revenue Engines + 1 Authority Feeder vs 25 Frozen Subsites**: Concentrate 100% growth effort on (1) `getecoback.com` (DE/AT/CH `/dp/` + winning `[Model] Test / Alternativen / [X] qm` + Google.de GSC `2/10 -> 10/10` + AU summer cooling + `EnWG § 20a` CPA, preserving `fenster-beschlagen-aussen` zero-Amazon editorial guard), (2) `siteready.agiscorecard.com` (`DB_EU.gtm_autonomy_state` `<3%` bounce hygiene + pre-checkout proof & `$79/$499/$1,499` rescue + Google GSC `1/44 -> 44/44` + 6h Telegram radar), (3) `thedollscout.com` (bounded Amazon US `ecoback0d-20` 3-order keepalive on existing Google US entry pages only), (4) `source.agiscorecard.com` (`BuySomething`/`TradeTwin` `$29`/`$39` Creem card checkout + weekly `sample-2026-W*.csv` Dataset GEO for ChatGPT `230.6s` importers), and (5) `baipiaoji.com` (Google OAuth free `nofollow` + `$29/$79` Creem instant `dofollow` paywall + bilingual search `<25%` empty + `/en/video-quota-planner` & `/go/*` affiliate), fed by `agiscorecard.com` authority bridges. Spend `0` hours on the 25 frozen subsites unless explicitly unlocked in `chairman_unlocked_subsites`.
   - **Permanent Anti-Bot Measurement Constitution**: Strip fake viewports (`800x600`, `1280x1200`, `1366x1366`, `1024x1024`, `1280x1280`, `1600x1200`, `1600x1600`, `bpj Direct 390x844`, `Direct Linux 1440x900`), datacenter cities (`Council Bluffs`, `Boardman`, `The Dalles`, `Ashburn`, `Glenview`, `North Charleston`, `Lenoir`, `Prineville`, `Des Moines`, `Boydton`, `Quincy`), unauthenticated `baipiaoji.com/submit` bots, `email_scanner_prefetch`, and non-IDE MCP registry probes (`unknown`/`python_runtime`/`node_runtime`). Because `siteready.agiscorecard.com` runs cookieless Consent Mode v2, use `DB_EU.sr_edge_funnel_events` (`human_icp_buyer`) + GSC + Creem `verifiedNetUsd` as its source of truth. Always use closed UTC windows ending yesterday.
   - **Programmatic `<=20%` SRE Cap & Zero Global Freeze**: Never issue a fleet-wide `SAMPLE_LOCK_HOLD` freeze; default to `REVENUE_FIRST_CONVERSION_UNLOCK` unless one of the 4 hard red lines breaks. `opc_ic_audit_pack.py` (`evaluate_cro_sre_cap_24h`) programmatically caps `07:00` CRO at grade `C` if non-bot 24h commits are SRE/CI-only with zero revenue-bearing ships.
   - **Zero-Registration Active Distribution & Anti-Ban Law**: Keep `tools/fleet/community_combat_desk.py` (daily `03:45 UTC` + `21:00` Rainmaker) and `siteready-ai/.github/workflows/community-radar-telegram.yml` (6h Telegram push) strictly READ-ONLY for human review — NEVER auto-post to Reddit/HN, NEVER create fake accounts, NEVER send cold email to `DE_EU` (UWG § 7) or unauthenticated `baipiaoji.com/submit` rows, NEVER dispatch `daily_ecoback_short.yml` off-peak (keep `17:00 UTC` prime time), and NEVER invent ad spend or fake metrics.
   - **Dual-Anchor Eval, Outcomes & Casebook Memory Loop**: Every `22:00` IC run records daily outcomes (`tools/fleet/opc_eval_record.py --record-daily` -> `data/opc-eval/results/episodes.jsonl` + `bet-outcomes.jsonl`) and runs the 40-task L1 CI gate & Gap-to-Industry scorecard (`tools/fleet/opc_eval_runner.py --mode ci --mode online` -> `docs/opc-eval-scorecard.md`). `MOSS-CEO`, `21:00` Rainmaker, and `07:00` CRO read `docs/opc-eval-scorecard.md` and `relevant_casebook_reminders` (Top-2 verified Industry Pull + Top-2 Internal Guardrail cases from `data/opc-eval/cases/index.json`) at startup, review `data/opc-eval/cases/candidates.json` weekly, and recalibrate `data/opc-eval/benchmarks/industry-targets.json` quarterly.
   - **Automated CRO Operations & Funnel Self-Audit Loop (Zero Manual Chairman Monitoring)**: All 3 houses (`21:00` Rainmaker, `22:00` IC Supervisor, `07:00` Morning CRO), `MOSS-CEO`, and the twice-daily `opc-moss-watchdog.yml` cron (`00:30` & `16:30 UTC`) MUST run `python3 tools/fleet/opc_cro_ops_audit.py --write --check-gh-runs` (`data/opc-cro-ops-audit.json` + `docs/opc-cro-ops-review.md`) to detect and close conversion leaks automatically without waiting for manual screenshots: (a) Shorts-to-`/go.html` sync & permanent winner pinning, (b) recent landing-page direct `/dp/` coverage & `casefold` integrity, (c) post-Short `deploy-getecoback.yml` blackout failures, (d) 5-engine funnel drop-offs (`getecoback` `/dp/` click share `<50%`, `siteready` checkout friction / bounce `>2%`, `buysomething` weekly CSV `>9d` staleness, `baipiaoji` post-submit CTR `<2%`, `thedollscout` US 3-order keepalive drought), and (e) empirical winner feedback back into generators & `candidates.json`. Open `P0` CRO leaks forbid rubber-stamp `A` grades in `22:00` IC (`cro_blind_spot_guard`), trigger `MOSS` wakeup in `opc_moss_watchdog.py`, and become immediate P0 remediation work for `07:00` CRO (verified resolved by re-running `opc_cro_ops_audit.py` before shipping).
   - **V33.2 Cash-Closing RSI-CEO, 3-House Unified Automation & Dynamic Company-OS Loop (`rsi-ceo-orchestrator`)**: Across the daily 4-role `/automation` clockwork (`21:00` Rainmaker -> `22:00` IC Supervisor -> `23:00` `MOSS-CEO` -> `07:00` Morning CRO) plus twice-daily `opc-moss-watchdog.yml` (`00:30` & `16:30 UTC`): (a) `21:00` Rainmaker runs `opc_rsi_pain_miner.py --write` before `opc_founder_scout.py` so `data/opc-founder-playbook.json` embeds AST-verified `resolved_in_code` and 7-day open-bet observation locks (`deferred_open_bet_cooldown`), preventing repeat churn; (b) `22:00` IC runs `opc_rsi_evolution.py --selftest` and audits `rsi_company_forensics` in `opc_ic_audit_pack.py` (blocking Grade `A` on any broken rule in `data/rsi-company/rsi-eval-ratchet.json`); (c) `23:00` `MOSS-CEO` (and `opc-moss-watchdog.yml`) runs the full RSI pipeline (`opc_rsi_pain_miner.py --write`, `opc_rsi_evolution.py --evolve --write` + `--stress-test-rsi`, `opc_rsi_org_factory.py --sync-org --write` -> `data/rsi-company/rsi-memory.json`, `org-registry.json`, `pain-ledger.json`, `daily-execution-dag.json`, `rsi-eval-ratchet.json`), mutates specialist subagent genomes (`vN -> vN+1` with rollback snapshots) from empirical CI/deploy post-mortems, updates Bayesian posteriors via Exposure-Clock steps (`20` real human exposures, never penalizing unindexed GSC pages via calendar decay), and auto-rolls back any commercial gene regressing primary conversion by `>= 45%`; and (d) both `MOSS-CEO` and `07:00` Morning CRO activate `.agents/skills/rsi-ceo-orchestrator/SKILL.md` to dynamically spawn `<= 3` evolved `v2+` specialist company subagents (`define_subagent` + `invoke_subagent` with `Model="inherit"`, `Workspace="inherit"`, pairing domain `surgeon-*` specialists with read-only `redteam-gatekeeper` VETO verification), enforcing `expected_14d_human_exposures >= 15` (freezing orphan 0-parent-hub pages, Tier-2 repo spin-outs while 30d net cash `< $100`, and new MCP tools while verified IDE client calls `== 0`), including `[deploy]` whenever shipping `sites/baipiaoji/**`, and verifying `rsi-eval-ratchet.json` + `verify-live.mjs` on every release.


