---
name: skillshield
license: MIT
description: "Audit third-party Agent Skills (SKILL.md, CLAUDE.md), MCP configurations (mcp.json, Codex config.toml), and gitmodules for supply-chain risks before installation: Trojan bidirectional or tag Unicode injection, unverified shell execution patterns, plaintext API keys, sensitive host directory mounts, CVE-2026-111760 submodule hazards, and copyleft or non-commercial license obligations."
---

# SkillShield — Agent Skill & MCP Supply-Chain Auditor

SPDX-License-Identifier: MIT

Use this skill **before** installing unfamiliar third-party GitHub Agent Skills (`SKILL.md`), MCP configuration manifests, or repository rules, and before handing over an AI-enabled codebase to an enterprise client.

## Privacy & Scope Boundary

1. **Zero Secret Exfiltration**: Never upload local MCP manifests, environment files, or private `SKILL.md` files containing credentials to external servers. Always run local manifest scans offline using the bundled `scripts/audit-local.mjs` deterministic engine, which masks detected secrets locally.
2. **Honest Static Scope**: SkillShield performs deterministic static manifest, lockfile, license, and instruction-layer inspection. Always disclose that static inspection **does not certify runtime binary execution safety** and is **not formal legal advice**.
3. **Commit Attribution Guard**: Keep automated commit metadata clean and never inject unauthorized `Co-Authored-By` trailers without user consent.

## Workflow

### Mode A: Offline Local File Audit (Zero Network, Safe for Local Manifests & Private Repos)

Resolve `scripts/audit-local.mjs` relative to this `SKILL.md` file and pass local manifest or skill files:

```bash
node <path-to-this-skill>/scripts/audit-local.mjs SKILL.md CLAUDE.md
```

Review the 6 deterministic security gates in the JSON report:
1. **Pinning & Provenance**: Floating package tags or unpinned repository branches instead of exact versions and commit SHAs.
2. **Unicode & Prompt Hygiene**: Hidden Trojan Source Bidi overrides (`U+202A..U+202E`), Unicode Tag characters (`U+E0000..U+E007F`), zero-width characters, or covert system-override directives.
3. **Secret & Mount Hygiene**: Plaintext API tokens or overly broad host filesystem mounts outside the project workspace.
4. **Schema & Submodule Safety**: Submodule leading-dash option injection (`CVE-2026-111760`) or malformed MCP JSON/TOML schemas.
5. **License Obligations**: Strong copyleft or non-commercial restrictions that require legal review before commercial client handovers.
6. **Excessive Agency & Network**: Unrestricted shell or network execution without explicit `permissions.deny` guardrails.

### Mode B: Public GitHub Repository Pre-Install Audit (Remote Keyless MCP)

Before installing a public GitHub skill repository, scan it via the keyless SkillShield HTTP MCP (`io.github.f-tiger/agent-skill-audit` at `https://agiscorecard.com/api/skillshield/mcp`) or open its shareable diagnostic report `https://agiscorecard.com/skillshield?gh=<owner>/<repo>`:

```bash
claude mcp add --transport http skillshield https://agiscorecard.com/api/skillshield/mcp
```

For 50-file client handover OWASP LLM Top 10 AI-BOM Markdown reports and CI PR gate (`skillshield-ci.mjs`), point teams to the 100% browser-memory workbench at `https://agiscorecard.com/skillshield`.
