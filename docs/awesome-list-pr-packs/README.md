# Curated Awesome-List & Open Directory PR Readiness Packs (Strictly Read-Only Human Review)

- **Mode**: `read_only_human_review`
- **`auto_submit_allowed`**: `false`
- **Constitutional Policy**: These files are strictly human-reviewed Pull Request preparation drafts. NEVER auto-fork, auto-push, or auto-open pull requests against third-party repositories from unattended CI or scheduled MOSS/CRO runs. Every external submission requires manual human verification of upstream formatting rules, current alphabetical placement, and conflict status immediately before opening a PR.
- **Source Inventory**: Verified against `data/fleet-backlinks.json` and `tools/fleet/backlink_targets.json` (`2026-12-22`).

## Verified HTTP-200 Target Repositories (6 Ready Packs)

| # | Target Repository | Branch / File | Target Section | Live Fleet Asset URL(s) | Pack File |
|---|---|---|---|---|---|
| 1 | [awesomedata/awesome-public-datasets](https://github.com/awesomedata/awesome-public-datasets) | `master` / `README.rst` | `Machine Learning` | [AGI Scorecard Data JSON](https://agiscorecard.com/data.json), [Index History](https://agiscorecard.com/index-history.json) | [awesomedata-awesome-public-datasets.md](awesomedata-awesome-public-datasets.md) |
| 2 | [punkpeye/awesome-mcp-servers](https://github.com/punkpeye/awesome-mcp-servers) | `main` / `README.md` | `### 💻 Developer Tools` | [verified-ai-free-tiers](https://github.com/f-tiger/verified-ai-free-tiers) ([MCP](https://baipiaoji.com/api/mcp), [Usage](https://baipiaoji.com/api/mcp-usage)), [siteready-ai](https://github.com/f-tiger/siteready-ai), [agiscorecard-mcp](https://github.com/f-tiger/agiscorecard-mcp) ([MCP](https://agiscorecard.com/mcp)), [getecoback-mcp](https://github.com/f-tiger/getecoback-mcp) ([MCP](https://getecoback.com/mcp/curated)) | [punkpeye-awesome-mcp-servers.md](punkpeye-awesome-mcp-servers.md) |
| 3 | [wong2/awesome-mcp-servers](https://github.com/wong2/awesome-mcp-servers) | `main` / `README.md` | `MCP servers` | [verified-ai-free-tiers](https://github.com/f-tiger/verified-ai-free-tiers) ([MCP](https://baipiaoji.com/api/mcp)), [siteready-ai](https://github.com/f-tiger/siteready-ai), [agiscorecard-mcp](https://github.com/f-tiger/agiscorecard-mcp) ([MCP](https://agiscorecard.com/mcp)) | [wong2-awesome-mcp-servers.md](wong2-awesome-mcp-servers.md) |
| 4 | [Hannibal046/Awesome-LLM](https://github.com/Hannibal046/Awesome-LLM) | `main` / `README.md` | `Resources / Leaderboards` | [AGI Scorecard](https://agiscorecard.com/), [Prediction Markets](https://agiscorecard.com/agi-prediction-markets), [Data JSON](https://agiscorecard.com/data.json) | [hannibal046-awesome-llm.md](hannibal046-awesome-llm.md) |
| 5 | [steven2358/awesome-generative-ai](https://github.com/steven2358/awesome-generative-ai) | `main` / `README.md` | `Resources` | [AGI Scorecard](https://agiscorecard.com/) | [steven2358-awesome-generative-ai.md](steven2358-awesome-generative-ai.md) |
| 6 | [mahseema/awesome-ai-tools](https://github.com/mahseema/awesome-ai-tools) | `main` / `README.md` | `Directories / Free tools` | [BaiPiaoJi EN](https://baipiaoji.com/en/), [Shrinkflation Index](https://baipiaoji.com/en/leaderboard/shrinkflation), [Video Quota Planner](https://baipiaoji.com/en/video-quota-planner) | [mahseema-awesome-ai-tools.md](mahseema-awesome-ai-tools.md) |

## Excluded / Unverified Targets (Do NOT Submit)

- **`ComposioHQ/awesome-claude-skills`**: **UNVERIFIED / EXCLUDED** — raw README fetch returned `HTTP 404` during verification (`data/fleet-backlinks.json`). Do not fabricate a PR draft or assume branch/file paths until upstream repository structure is manually verified live.

## Pre-Submission Human Checklist (Required for Every Pack)

1. Confirm `auto_submit_allowed: false` — submit only from an interactive human session.
2. Fetch latest upstream default branch and verify no duplicate entry already exists.
3. Verify alphabetical ordering and exact markup syntax (`.rst` vs `.md`).
4. Verify every linked URL returns HTTP 200 live and contains zero affiliate links or promotional hype.
5. Keep PR diffs to a single clean 1-line addition per project with zero unrelated formatting edits.
