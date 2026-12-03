# SkillShield: AI Agent Skill (SKILL.md) & MCP Supply-Chain Auditor | AGI Scorecard

_Last updated: December 3, 2026 · No signup · Zero local file upload · Keyless HTTP MCP_

**Answer:** Before running npx skills add, claude plugin install, or handing an AI-coded repository to a client, check any public GitHub skill/MCP repo or local workspace config across 6 deterministic static gates: version pinning, Trojan Unicode & hidden prompt overrides, secret & host-mount hygiene, Codex TOML / YAML / SKILL.md schema & AGPL/CC-BY-NC license safety, network binds, and hardened policy output. Local files stay 100% in browser memory; static manifest check only, never runtime safety certification.

## FAQ

**How does SkillShield differ from Perplexity Bumblebee (v0.1)?**

Perplexity Bumblebee (Apache-2.0, Go 1.25 CLI) inventories local lockfiles and JSON MCP host configs on macOS/Linux endpoints, and documents in its README that Codex config.toml, Continue YAML, and loose SKILL.md files are out of v0.1 scope. SkillShield runs in your browser or over keyless HTTP MCP without installing Go, parses Codex config.toml, Continue YAML, and loose SKILL.md / CLAUDE.md files, and scans for Trojan Unicode, hidden HTML-comment prompt overrides, unpinned npx/curl pipes, and AGPL/CC-BY-NC commercial license traps.

**Are my local mcp.json,.claude.json, or SKILL.md files uploaded to your server?**

No. Local drag-and-drop and pasted files are parsed 100% inside browser memory using our shared zero-dependency ESM engine (/skillshield-assets/core.mjs). Detected API keys are masked locally (for example sk-ant-•••[REDACTED]) and never transmitted. Only public GitHub owner/repo scans call /api/skillshield/gh-scan to read public repository manifests.

**Does a 90+/100 score certify that an MCP server or skill is safe to execute?**

No. SkillShield performs deterministic static inspection of manifests, lockfiles, license metadata, and instruction text. It does not execute code, decompile binaries, or replace runtime sandboxing, network firewalls, or a formal security audit.

**What is free forever vs. included in the 29.00 USDT One-Time Pass?**

Public GitHub repository scans (?gh=owner/repo), 1-3 file local browser audits, hardened single-config exports (.mcp.json and.claude/settings.json), and the 4-tool keyless MCP server (https://agiscorecard.com/api/skillshield/mcp) are free without registration. The optional 29.00 USDT (BNB Smart Chain BEP-20) one-time pass unlocks 50-file full-repo batch compilation in browser memory, an OWASP LLM Top 10 AI-BOM Markdown report with SHA-256 digests, a zero-dependency Node 20+ CI gate script + GitHub Actions workflow, and a printable browser-memory Commercial Receipt / Technical Service Voucher.

**Can Claude Code, Cursor, or Codex call SkillShield directly via MCP before installing a skill?**

Yes. Connect the keyless Streamable-HTTP MCP server at https://agiscorecard.com/api/skillshield/mcp (registered as io.github.f-tiger/agent-skill-audit v1.0.0) and invoke audit_github_skill_repo or audit_agent_config_manifest before running npx skills add or claude mcp add.

---
Canonical page: https://agiscorecard.com/skillshield
Machine-readable verdicts: https://agiscorecard.com/data.json (CC BY 4.0)
This Markdown mirror is generated from the page; the HTML page is canonical.
