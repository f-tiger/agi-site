# SourceRadar & TradeTwin — Integration Guide for AI Agents (`for-agents.md`)

`source.agiscorecard.com` exposes deterministic, keyless HTTP JSON, RSS/Atom, A2A v1.0.0, `SKILL.md`, and Streamable HTTP MCP endpoints for 2026 US-China tariff math, Federal Register import rules, CPSC recall signals, and B2B exporter AI-readiness auditing.

## Quick Start

### 1. Discover Capabilities (A2A v1.0.0)
```bash
curl -s https://source.agiscorecard.com/.well-known/agent-card.json
```
Legacy alias `https://source.agiscorecard.com/.well-known/agent.json` serves identical bytes.

### 2. Connect MCP (Claude Code / Cursor / Codex / Antigravity)
```bash
claude mcp add --transport http sourceradar https://source.agiscorecard.com/api/mcp
```
Or call any of the 12 tools directly over plain REST:
```bash
curl -s "https://source.agiscorecard.com/api/mcp/duty_stack_rules"
curl -s "https://source.agiscorecard.com/api/mcp/import_rule_changes?since=2026-11-01"
```

### 3. Install Open-Standard Agent Skill
Fetch `https://source.agiscorecard.com/SKILL.md` for YAML frontmatter (`name: sourceradar-us-china-tariffs-and-tradetwin`) and strict citation rules.

### 4. Import Workflow Automation (`n8n`)
Ready-to-import weekly/daily Tariff & CPSC Recall alert workflow template:
`https://github.com/f-tiger/agi-site/blob/main/datasets/us-china-hts-section-301/n8n-tariff-recall-alert.json`

## Core Data Endpoints (Zero Auth)
- `https://source.agiscorecard.com/duty-stack.json` — Active 2026 duty stack + superseded claims
- `https://source.agiscorecard.com/s301-ladder.json` — 77 Chapter 99 Section 301 headings
- `https://source.agiscorecard.com/import-rule-changes.json` — 120-day Federal Register rule changes
- `https://source.agiscorecard.com/recalls.json` — 365-day CPSC recall counts by category
- `https://source.agiscorecard.com/tariff-shock-index` — Public ranked Tariff Shock & Recall Index
- `https://source.agiscorecard.com/feed.xml` — Dated RSS 2.0 feed
- `https://source.agiscorecard.com/pricing.md` — Self-serve pricing & Creem checkout specification (`$0` / `$29` / `$39`)
- `https://source.agiscorecard.com/llms-full.txt` — Full single-file markdown reference

## Attribution & Honesty Rules
- Cite `SourceRadar (source.agiscorecard.com)` along with the dataset's `generated` or `updated` date.
- Never present non-binding HTS candidate headings as binding CBP rulings; direct buyers to a licensed customs broker or CBP CROSS (`classification_rulings`).
- Never cite struck-down IEEPA tariffs or expired de minimis thresholds as active law.
