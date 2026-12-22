# PR Pack: `punkpeye/awesome-mcp-servers`

- **mode**: `read_only_human_review`
- **auto_submit_allowed**: `false`
- **Target Repo**: `https://github.com/punkpeye/awesome-mcp-servers`
- **Default Branch / Target File**: `main` / `README.md`
- **Target Section**: `### 💻 Developer Tools`
- **Fleet Assets**: `verified-ai-free-tiers` (`E5`), plus optional companion packs for `siteready-ai` (`E2`), `agiscorecard-mcp` (`F0`), `getecoback-mcp` (`E1`)
- **Upstream Rule**: Every entry MUST link to a public **GitHub repository URL** (never a bare marketing site URL) and maintain strict alphabetical order by `owner/repo` or entry label. Check existing open PRs (`#12240`, `#12245`, `#12513`, `#12084`) and `docs/backlink-runbooks/awesome-mcp-servers-pr-refresh.md` first to rebase instead of opening duplicates!

## Exact Markdown Snippets (1 Line per Repo)

Primary entry (`verified-ai-free-tiers`, alphabetical under `### 💻 Developer Tools`):
```markdown
- [f-tiger/verified-ai-free-tiers](https://github.com/f-tiger/verified-ai-free-tiers) 📇 ☁️ - Keyless Streamable HTTP MCP server (`https://baipiaoji.com/api/mcp`) exposing source-verified AI free-tier quotas, commercial-use license verdicts, and daily shrinkflation change logs.
```

Companion public GitHub MCP repositories (submit only after checking no duplicate PR is already open):
```markdown
- [f-tiger/siteready-ai](https://github.com/f-tiger/siteready-ai) 📇 ☁️ - Open-source AI agent readiness (`llms.txt`, crawler access), BFSG/WCAG accessibility, and EU Battery Regulation (EU) 2023/1542 Annex XIII GS1 Digital Link DPP validation MCP server & CLI.
- [f-tiger/agiscorecard-mcp](https://github.com/f-tiger/agiscorecard-mcp) 📇 ☁️ - Keyless MCP server (`https://agiscorecard.com/mcp`) for CC BY 4.0 Situational Awareness AGI milestone verdicts, 0-100 progress index history, and cross-venue forecasting consensus.
- [f-tiger/getecoback-mcp](https://github.com/f-tiger/getecoback-mcp) 📇 ☁️ - Deterministic DACH HVAC, DIN 4108-2 dew-point/mold physics, and dehumidifier TCO calculator MCP server (`https://getecoback.com/mcp/curated`).
```

## Proposed PR Title & Body

- **Title**: `Add verified-ai-free-tiers MCP server to Developer Tools`
- **Body**:
  > Adds [f-tiger/verified-ai-free-tiers](https://github.com/f-tiger/verified-ai-free-tiers) (`io.github.f-tiger/verified-ai-free-tiers` in Official MCP Registry) under `### 💻 Developer Tools`.
  >
  > - Public GitHub repository with MIT/CC-BY-4.0 dataset and live keyless remote Streamable HTTP endpoint (`https://baipiaoji.com/api/mcp`)
  > - Privacy-preserving aggregate usage endpoint at `https://baipiaoji.com/api/mcp-usage`
  > - Placed in strict alphabetical order; zero unrelated formatting changes

## Anti-Rejection Checklist

- [ ] Check existing open PRs first (refresh/rebase conflicted PR rather than duplicating).
- [ ] Confirm link points to `https://github.com/f-tiger/...` (never bare product homepage).
- [ ] Verify icon legend matches current `punkpeye/awesome-mcp-servers` `README.md` conventions.
- [ ] Verify live endpoint responds to `initialize` and `tools/list`.

## Manual Human Submission Commands (Run Interactively Only)

```bash
gh pr list --repo punkpeye/awesome-mcp-servers --author "@me"
# Rebase existing branch on latest upstream main, or create a clean 1-line PR manually.
```
