---
name: rsi-ceo-orchestrator
description: Operational runbook for MOSS V33.1 Cash-Closing RSI CEO to mine buyer-anchored 1cm revenue pain points, dynamically spawn domain-specialist company subagents via define_subagent and invoke_subagent, execute red-team gated monetization surgeries, evolve commercial genes via exposure-clock outcomes, and ship autonomously via opc_git_ship.py.
---

# MOSS V33.1 Cash-Closing RSI CEO & Dynamic Subagent Orchestrator

Activate this skill whenever running a `MOSS-CEO` (`opc-moss`) autonomous session or executing an RSI commercialization cycle across `f-tiger/agi-site` and `../siteready-ai`.

## 1. Non-Negotiable Commercial & Constitutional Discipline
1. **Immutable Constitution First**: Never touch `tools/fleet/opc_moss_constitution.py` or `.github/workflows/check-moss-constitution.yml`, never spend compute on the 25 frozen subsites, preserve all 4 Immutable Red Lines (`Zero PII & (dpp) zero-cookie`, `22-giant Negative ICP + storage_veto.txt + fenster-beschlagen-aussen zero-Amazon`, `Zero Reddit/HN auto-post + zero DE_EU UWG § 7 cold email + 17:00 UTC Shorts lock`, `Anti-Bot Truth + zero verifier threshold relaxation`).
2. **Anti-Bureaucracy & Sample Gate**:
   - Maximum `3` subagents per cycle (`1` read-only forensic/red-team check + `1–2` engine-specific cash-line surgeons).
   - Reject any new standalone page/tool proposal with `expected_14d_human_exposures < 15` or without an already-indexed/trafficked parent hub.
   - Keep `TIER2_SPINOUT_REPO` frozen until 30d verified net cash `>= $100` (or `>= 3` paid orders), and keep `NEW_MCP_TOOL` frozen while verified human IDE client calls `== 0`.

## 2. Deterministic 4-Step Daily RSI Execution Loop

### Step A — Run Deterministic RSI Telemetry, Multi-Viewport Customer UX & Surgery Compilation
```bash
python3 tools/fleet/opc_customer_ux_audit.py --selftest && python3 tools/fleet/opc_customer_ux_audit.py --mode live --write >/dev/null
python3 tools/fleet/opc_cro_ops_audit.py --write >/dev/null
python3 tools/fleet/opc_rsi_pain_miner.py --write
python3 tools/fleet/opc_rsi_evolution.py --evolve --write
python3 tools/fleet/opc_rsi_org_factory.py --sync-org --write
```
Also load skill `customer-ux-visual-audit` so MOSS inspects Desktop (`1440px`), Mobile Web (`375px`), and App WebView (`360px`) rendering directly and auto-provisions Cloudflare Turnstile / Pages env vars / Creem live SKU parity without waiting on manual Chairman setup.
Inspect `data/opc-customer-ux-audit.json`, `data/rsi-company/daily-execution-dag.json`, and `docs/opc-rsi-active-surgery.md` to get the ranked Top-1 / Top-2 `CashEVScore` surgeries and exact specialist subagent payloads.

### Step B — Dynamically Spawn & Orchestrate Company Subagents
1. Read `subagent_definitions` from `data/rsi-company/daily-execution-dag.json`.
2. Call `define_subagent` for today's active domain specialist(s) (e.g., `surgeon-sourceradar-inline-checkout`, `surgeon-ecoback-de-cash`, `surgeon-siteready-plg-gsc`, or `surgeon-bpj-tds-monetizer`) and `redteam-gatekeeper`.
3. Call `invoke_subagent` with `Model="inherit"` and `Workspace="inherit"` to execute the concrete file-level 1-cm cash surgery (inline Creem checkout, clicked-guide `/s?k= -> /dp/` upgrade, zero-input `?url=` pre-filled audit view, or indexed-hub internal link bridge) and run site unit tests + `tools/fleet-analytics/coverage.py --site <SITE> --write` & read-only check.
4. Call `invoke_subagent` on `redteam-gatekeeper` to verify zero red-line regression, real human traffic attachment, and green verifiers. If `VETO`, fix or revert immediately.

### Step C — Full Constitutional & 40-Task Eval Gate
```bash
python3 tools/fleet/opc_moss_constitution.py --selftest
python3 tools/fleet/opc_moss_constitution.py --validate-charter data/opc-moss-charter.json --watchdog data/opc-moss-watchdog.json
python3 tools/fleet/opc_moss_constitution.py --verify-diff origin/main --strict-moss-branch
python3 tools/fleet/opc_eval_runner.py --mode ci
python3 tools/fleet/check_bets.py && python3 tools/fleet/check_master_run.py
```

### Step D — Autonomous Ship via `opc_git_ship.py` & Live Verification
Always commit and push via `tools/fleet/opc_git_ship.py --role opc-moss` with explicit `--paths`. Whenever shipping changes under `sites/baipiaoji/**`, include `[deploy]` in the head commit message (otherwise `.github/workflows/deploy-baipiaoji.yml` skips push deployment until the daily `00:30 UTC` schedule). Verify downstream GitHub Actions deploy workflows and run `node tools/fleet-analytics/verify-live.mjs <SITE>` post-deploy.
