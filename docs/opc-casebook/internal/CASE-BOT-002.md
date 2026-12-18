# CASE-BOT-002: SiteReady 50 MCP Calls = 0 Human IDE Clients (Registry Crawler Foam)

- **Track**: `internal` (Internal Anti-Regression Floor (40% Guardrail))
- **Archetype**: `BOT_ILLUSION`
- **Target Engines**: `E2_siteready`
- **Linked Eval Tasks**: `EVAL-F1-002`

## 1. Context
CMO telemetry showed ~50 actualAuditToolCalls on siteready.agiscorecard.com/api/mcp, tempting engineering to prioritize MCP UI work over B2B web conversion.

## 2. Core Mechanism / Trigger
Breakdown by byClientSignal showed 0 calls from cursor/claude/chatgpt/vscode/windsurf/cline/codex/gemini — 100% came from unknown, python_runtime, and node_runtime MCP registry crawlers probing zero-arg tools.

## 3. Quantified Benchmark / Evidence
0/50 verified IDE client calls; 91%+ of total calls were initialize/tools/list handshakes.

## 4. How It Pulls Our 3 Chambers
Only count verified IDE client families as developer demand; never prioritize MCP over verified web/GSC/outbound revenue tracks while IDE calls == 0.

## 5. Applicability Constraints & Hard Red Lines
Preserve server-side MCP observability and honest client_signal classification (AGENTS.md 2026-11-27).

## Verified Sources
- data/cmo-monitor/latest.json
- tools/fleet/opc_ic_audit_pack.py
