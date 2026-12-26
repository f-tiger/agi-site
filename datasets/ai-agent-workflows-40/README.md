# Verified Production AI Agent Workflows & Failure Modes Dataset (`n=40`, CC-BY-4.0)

Reproducible engineering catalog of **40 real-world AI agent workflows** (Claude Code, OpenAI Codex CLI, MCP servers, Playwright, n8n, Cloudflare Workers) with documented production failure modes and human guardrails.

## Live Interactive Benchmarks & Protocol Endpoints
- **Interactive 40-Workflow Explorer & Filter**: https://agiscorecard.com/use-cases.html
- **Machine-Readable JSON Feed**: https://agiscorecard.com/use-cases.json
- **AI Agent Readiness & UCP Storefront Scanner**: https://siteready.agiscorecard.com/benchmarks
- **Official MCP Server (`com.agiscorecard/agi-scorecard@1.2.0`)**: https://agiscorecard.com/api/mcp

## Sample Verified Workflows (First 15 of 40)

| ID | Category | Agent Stack | Evidence | Verified Production Failure Mode | Source |
| --- | --- | --- | --- | --- | --- |
| `claude-code-ci-pr-triage` | software-devops | `claude-code, mcp` | `reproducible_repo` | Agents frequently weaken assertions or mock failing code to get a green build. | anthropics/claude-code-action |
| `codex-cli-legacy-migration` | software-devops | `codex` | `reproducible_repo` | Large one-shot migrations hallucinate subtle parameter defaults or error shapes. | openai/codex |
| `playwright-mcp-visual-regression` | software-devops | `playwright-mcp, claude-code` | `reproducible_repo` | Pointing browser agents at live production pages can pollute analytics or trigger WAF blocks. | microsoft/playwright-mcp |
| `sentry-mcp-incident-triage` | software-devops | `mcp, cursor` | `official_workflow` | Stack traces with minified bundles or missing source maps mislead the agent into editing the wrong helper. | getsentry/sentry-mcp |
| `aider-architect-editor-split` | software-devops | `aider` | `reproducible_repo` | The editor model can drop edge-case instructions from long architect plans when touching >300-line files. | Aider-AI/aider |
| `n8n-github-issue-triage` | ops-automation | `n8n, mcp` | `reproducible_repo` | Auto-posting public comments without human approval irritates users on edge-case bug reports. | n8n-io/n8n |
| `cloudflare-agents-scheduled-monitor` | ops-automation | `cloudflare-agents` | `reproducible_repo` | Unbounded alarm loops or missing fetch timeouts can burn Worker duration and create notification storms. | cloudflare/agents |
| `github-mcp-release-notes` | ops-automation | `mcp, claude-code` | `reproducible_repo` | Commit messages often exaggerate unfinished or feature-flagged work. | github/github-mcp-server |
| `n8n-bounce-hygiene-sync` | ops-automation | `n8n` | `verified_field_pattern` | Skipping webhook signature verification allows attackers to unsubscribe your entire mailing list via forged POSTs. | Resend Webhooks Docs |
| `gemini-cli-cron-log-digest` | ops-automation | `gemini-cli` | `reproducible_repo` | Feeding raw megabyte logs directly blows through context limits and obscures actual exit codes. | google-gemini/gemini-cli |
| `stripe-agent-toolkit-billing-ops` | finance-billing | `mcp, claude-code` | `reproducible_repo` | Never grant an autonomous agent unrestricted `refunds.create` or `charges.create` permissions. | stripe/agent-toolkit |
| `duckdb-agent-bank-csv-categorizer` | finance-billing | `claude-code, codex` | `reproducible_repo` | Asking an LLM to sum numbers directly in prose causes silent arithmetic errors. | duckdb/duckdb |
| `sec-edgar-companyfacts-diff` | finance-billing | `mcp, claude-code` | `reproducible_repo` | Companies change XBRL taxonomy tags across fiscal years or report YTD cumulative figures in Q2/Q3 10-Qs. | SEC EDGAR XBRL API / FilingLens |
| `po-vs-invoice-two-way-match` | finance-billing | `mcp, claude-code` | `reproducible_repo` | LLM PDF extraction can misread `0.85` vs `8.50` on low-DPI scans. | AGI Scorecard TradeCheck / PO-Invoice Verification |
| `saas-subscription-audit-agent` | finance-billing | `claude-code, chatgpt-agent` | `verified_field_pattern` | Annual plans billed 10 months ago won't appear in a 90-day export. | Anthropic Claude Code Best Practices |
