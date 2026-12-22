# PR Pack: `wong2/awesome-mcp-servers`

- **mode**: `read_only_human_review`
- **auto_submit_allowed**: `false`
- **Target Repo**: `https://github.com/wong2/awesome-mcp-servers`
- **Default Branch / Target File**: `main` / `README.md`
- **Target Section**: `MCP servers` (check current category headings in `README.md` before inserting)
- **Fleet Assets**: `verified-ai-free-tiers` (`E5`, Official MCP Registry `io.github.f-tiger/verified-ai-free-tiers`) + companion MCP servers (`siteready-ai`, `agiscorecard-mcp`, `getecoback-mcp`)

## Exact Markdown Insertion Snippet

```markdown
- [verified-ai-free-tiers](https://github.com/f-tiger/verified-ai-free-tiers) - Keyless remote Streamable HTTP MCP server (`https://baipiaoji.com/api/mcp`) for source-verified AI free-tier limits, commercial-use license verdicts, and daily quota shrinkflation logs.
```

Optional companion entries (only if matching upstream's one-entry-per-PR or batch rule):
```markdown
- [siteready-ai](https://github.com/f-tiger/siteready-ai) - Open-core MCP server and CLI for AI agent readiness (`llms.txt`, crawler gates), BFSG/WCAG accessibility checks, and EU Battery Regulation (EU) 2023/1542 Annex XIII DPP validation.
- [agiscorecard-mcp](https://github.com/f-tiger/agiscorecard-mcp) - Keyless remote MCP server (`https://agiscorecard.com/mcp`) for CC BY 4.0 Situational Awareness AGI verdicts, progress index history, and cross-venue forecasting consensus.
```

## Proposed PR Title & Body

- **Title**: `Add verified-ai-free-tiers MCP server`
- **Body**:
  > Adds `f-tiger/verified-ai-free-tiers` (registered on the Official MCP Registry as `io.github.f-tiger/verified-ai-free-tiers`, live keyless endpoint `https://baipiaoji.com/api/mcp`).
  >
  > Provides structured, official-source-dated lookups of AI free-tier allowances, commercial license verdicts, and verified quota changes without fabricated numbers.

## Anti-Rejection Checklist

- [ ] Confirm repository is public, has clear README + installation instructions, and live MCP responds cleanly.
- [ ] Verify exact list style (`- [name](url) - description`) and alphabetical ordering on latest `main`.
- [ ] Confirm `auto_submit_allowed: false` (human-reviewed submission only).

## Manual Human Submission Commands (Run Interactively Only)

```bash
gh repo fork wong2/awesome-mcp-servers --clone=true
cd awesome-mcp-servers
git checkout -b add-verified-ai-free-tiers
# Insert single Markdown line cleanly, verify `git diff`, then open PR via `gh pr create`.
```
