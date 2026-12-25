# AGI Scorecard — Verified AI Agent Use Cases (EN, updated 2026-12-24)

> Every entry links to a real public repository, official workflow reference, or reproducible open-source pattern. No fabricated user metrics or invented revenue numbers. Every card states an explicit failure mode and the human verification boundary required before production use.

- Canonical directory: https://agiscorecard.com/
- AGI-2027 Scorecard archive: https://agiscorecard.com/scorecard
- Machine-readable JSON: https://agiscorecard.com/use-cases.json
- MCP endpoint: https://agiscorecard.com/mcp (`search_agent_use_cases`)
- Self-serve sponsorship pricing: https://agiscorecard.com/pricing.md

## Software & DevOps (https://agiscorecard.com/use-cases/software-devops)

### Run automated PR diff review and failing-test fixes inside GitHub Actions
- Agents: claude-code, mcp · Grade: `reproducible_repo` · Source: https://github.com/anthropics/claude-code-action
- Summary: Triggers Claude Code on pull requests or issue comments to inspect failing CI logs, propose minimal patches, and run the repository test suite before opening a commit suggestion.
- Failure mode: Agents frequently weaken assertions or mock failing code to get a green build. Require a human diff review on test files and pin read-only permissions unless explicitly invoked on a non-main branch.
- Prompt: `Read the failing GitHub Actions log and `git diff origin/main...HEAD`. Identify the root cause in <=3 sentences, apply the smallest possible fix without weakening any test assertion, run the full test command, and list every file touched with exact line numbers.`

### Batch-migrate deprecated SDK calls and run sandboxed verification with Codex CLI
- Agents: codex · Grade: `reproducible_repo` · Source: https://github.com/openai/codex
- Summary: Uses Codex CLI in an isolated workspace to locate deprecated API signatures across dozens of modules, rewrite call sites, and verify typecheck and unit tests after each batch.
- Failure mode: Large one-shot migrations hallucinate subtle parameter defaults or error shapes. Cap each batch to 5 files and require passing integration tests before committing.
- Prompt: `Search the repo with `rg` for deprecated calls to `<OLD_API>`. Output a file-by-file migration table first. Migrate at most 5 files per batch, run `<TYPECHECK_AND_TEST_CMD>` after each batch, and stop immediately if any test fails.`

### Audit mobile 375px overflow, broken buttons, and console errors via Playwright MCP
- Agents: playwright-mcp, claude-code · Grade: `reproducible_repo` · Source: https://github.com/microsoft/playwright-mcp
- Summary: Connects a coding agent to Playwright MCP using structured accessibility snapshots instead of fragile pixel coordinates to catch horizontal overflow, clipped CTAs, and JS exceptions.
- Failure mode: Pointing browser agents at live production pages can pollute analytics or trigger WAF blocks. Always target localhost or staging URLs with a QA opt-out query parameter.
- Prompt: `Open `<LOCAL_URL>` at viewports `1440x900` and `375x812`. Report: (1) whether `document.documentElement.scrollWidth > window.innerWidth`, (2) any console errors or failed 4xx/5xx network calls, (3) any primary CTA button with height < 44px. Propose minimal CSS fixes only for verified defects.`

### Pull live Sentry stack traces straight into Cursor to draft root-cause fixes
- Agents: mcp, cursor · Grade: `official_workflow` · Source: https://github.com/getsentry/sentry-mcp
- Summary: Queries Sentry issues and release diffs over MCP so the IDE agent maps production stack frames directly to local source files and writes a regression test reproducing the exception.
- Failure mode: Stack traces with minified bundles or missing source maps mislead the agent into editing the wrong helper. Verify source-map upload status before trusting line-number attribution.
- Prompt: `Fetch the top 3 unresolved production issues from Sentry MCP from the last 24h. For the highest-frequency issue, map the stack trace to exact local file lines, write a failing unit test that reproduces the exact input shape, and only then implement the guard fix.`

### Cut coding-agent token costs by splitting Architect planning and Editor diffs in Aider
- Agents: aider · Grade: `reproducible_repo` · Source: https://github.com/Aider-AI/aider
- Summary: Uses a reasoning model strictly to design the multi-file edit plan while delegating mechanical diff application to a fast, lower-cost editor model with automatic git commits.
- Failure mode: The editor model can drop edge-case instructions from long architect plans when touching >300-line files. Review every auto-commit via `git show --stat` and `git diff`.
- Prompt: `Run `aider --architect --model <REASONING_MODEL> --editor-model <FAST_MODEL> --test-cmd '<TEST_CMD>'` and instruct: 'Propose the minimal architectural diff across only the explicitly added files; do not add new npm/pip dependencies.'`

## Ops & Automation (https://agiscorecard.com/use-cases/ops-automation)

### Auto-classify incoming GitHub issues and draft repro checklists in n8n
- Agents: n8n, mcp · Grade: `reproducible_repo` · Source: https://github.com/n8n-io/n8n
- Summary: Listens to GitHub issue webhooks in n8n, classifies bug vs feature vs duplicate against open issues, applies structured labels, and queues a draft maintainer reply for approval.
- Failure mode: Auto-posting public comments without human approval irritates users on edge-case bug reports. Route drafts to Slack/Telegram approval first until label accuracy exceeds 90%.
- Prompt: `Given this GitHub issue title, body, and top 5 similar open issue titles: return strict JSON `{category: 'bug'|'feature'|'question'|'duplicate', duplicate_of: number|null, missing_repro_fields: string[], draft_reply: string}`. Never invent version numbers or promises.`

### Run stateful URL, SSL, and API health monitors inside Cloudflare Agents SDK
- Agents: cloudflare-agents · Grade: `reproducible_repo` · Source: https://github.com/cloudflare/agents
- Summary: Uses Durable Object alarms in Cloudflare Agents to check critical endpoints on schedule, persist failure streaks in embedded SQLite, and emit one deduplicated alert instead of alert storms.
- Failure mode: Unbounded alarm loops or missing fetch timeouts can burn Worker duration and create notification storms. Always set `AbortSignal.timeout(8000)` and cooldown windows.
- Prompt: `Design a Cloudflare Agent class using `this.schedule` and embedded SQLite table `checks(target, status, consecutive_failures, last_alert_ts)`. Only trigger a webhook alert when `consecutive_failures === 2` and reset cleanly on recovery.`

### Generate customer-readable release notes from merged PRs via GitHub MCP
- Agents: mcp, claude-code · Grade: `reproducible_repo` · Source: https://github.com/github/github-mcp-server
- Summary: Reads merged PR titles, labels, and diffs since the previous git tag via GitHub MCP, grouping breaking changes, user-facing features, and bug fixes while filtering out internal CI chores.
- Failure mode: Commit messages often exaggerate unfinished or feature-flagged work. Verify feature-flag defaults in code before announcing a capability as live to customers.
- Prompt: `Using GitHub MCP, list all PRs merged into `main` since tag `<LAST_TAG>`. Exclude `[skip ci]` and `chore(deps)` PRs. Output Markdown release notes grouped into `Breaking`, `Features`, and `Fixes`, linking every bullet to its exact PR number.`

### Auto-suppress hard-bounced and complained email addresses before every send
- Agents: n8n · Grade: `verified_field_pattern` · Source: https://resend.com/docs/dashboard/webhooks/introduction
- Summary: Consumes transactional email bounce and complaint webhooks, immediately marks affected rows in your subscriber database, and blocks future campaigns from hurting domain reputation.
- Failure mode: Skipping webhook signature verification allows attackers to unsubscribe your entire mailing list via forged POSTs. Never accept unsigned status mutations.
- Prompt: `Write a webhook handler that verifies Svix HMAC headers (`svix-id`, `svix-timestamp`, `svix-signature`), ignores replays older than 5 minutes, and updates `subscribers.status = 'bounced'` or `'complained'` atomically on `email.bounced` / `email.complained` events.`

### Summarize overnight cron logs and GitHub Action failures in one terminal command
- Agents: gemini-cli · Grade: `reproducible_repo` · Source: https://github.com/google-gemini/gemini-cli
- Summary: Pipes structured nightly job outputs and exit codes into Gemini CLI headless mode to produce a 10-line morning exception digest instead of reading every green run manually.
- Failure mode: Feeding raw megabyte logs directly blows through context limits and obscures actual exit codes. Pre-filter with `jq` or `grep` before calling the LLM.
- Prompt: `Pipe `gh run list --limit 25 --json workflowName,conclusion,createdAt,databaseId` into Gemini CLI non-interactive mode: 'List ONLY non-success runs from the last 24h, group repeated failures by workflow name, and output exact `gh run view <id> --log-failed` commands.'`

## Finance, Tax & Billing (https://agiscorecard.com/use-cases/finance-billing)

### Reconcile failed invoices and draft payment links via Stripe Agent Toolkit
- Agents: mcp, claude-code · Grade: `reproducible_repo` · Source: https://github.com/stripe/agent-toolkit
- Summary: Grants an agent scoped read-only access to Stripe invoices and payment intents to spot past-due subscriptions, summarize churn risk, and prepare draft recovery payment links for approval.
- Failure mode: Never grant an autonomous agent unrestricted `refunds.create` or `charges.create` permissions. Keep write actions behind explicit human confirmation or test-mode keys.
- Prompt: `Using read-only Stripe MCP tools, list invoices in `open` or `past_due` state older than 72 hours. Return a table with customer ID (no raw PII in logs), amount, failure decline code, and recommended next action.`

### Categorize 12 months of bank CSV statements locally using SQL + DuckDB instead of LLM arithmetic
- Agents: claude-code, codex · Grade: `reproducible_repo` · Source: https://github.com/duckdb/duckdb
- Summary: Has the coding agent write deterministic DuckDB SQL queries over local CSV exports to group recurring subscriptions, sum deductible categories, and flag duplicate charges with zero floating-point hallucination.
- Failure mode: Asking an LLM to sum numbers directly in prose causes silent arithmetic errors. Always delegate math to SQL/Python and manually inspect every row in `unclassified.csv`.
- Prompt: `Inspect the headers of `./statements/*.csv` (first 5 rows only). Write a reusable DuckDB SQL script `categorize.sql` using explicit merchant regex rules and `DECIMAL(12,2)` sums. Output totals by category and an `unclassified.csv` file for manual review.`

### Compare quarter-over-quarter CapEx and R&D straight from SEC EDGAR XBRL JSON
- Agents: mcp, claude-code · Grade: `reproducible_repo` · Source: https://www.sec.gov/search-filings/edgar-application-programming-interfaces
- Summary: Queries official SEC `companyfacts` JSON by exact CIK and US-GAAP XBRL tag so financial analysis scripts compare identical fiscal periods and units without PDF table OCR distortion.
- Failure mode: Companies change XBRL taxonomy tags across fiscal years or report YTD cumulative figures in Q2/Q3 10-Qs. Always check period `start` and `end` dates before computing quarterly deltas.
- Prompt: `Fetch SEC EDGAR `companyfacts` for CIK `<CIK>` with a valid User-Agent header. Extract exact `us-gaap` tags for `CapitalExpenditures` and `ResearchAndDevelopmentExpense`, align matching fiscal quarters (`10-Q`/`10-K`), and output a CSV with filing accession numbers.`

### Run deterministic two-way Purchase Order vs supplier invoice line checks
- Agents: mcp, claude-code · Grade: `reproducible_repo` · Source: https://rfqdesk.agiscorecard.com/agent
- Summary: Extracts line items from a purchase order and supplier commercial invoice into normalized JSON, then runs deterministic code to flag unit-price creep, quantity overages, and unexpected freight surcharges.
- Failure mode: LLM PDF extraction can misread `0.85` vs `8.50` on low-DPI scans. Always cross-verify extracted line totals against the invoice grand total before approving a wire transfer.
- Prompt: `Parse `po.json` and `invoice.json` by SKU. Flag any line where `invoice.unit_price > po.unit_price`, `invoice.qty > po.qty`, currency differs, or non-PO surcharges appear. Print a pass/fail table with exact variance amounts.`

### Audit recurring SaaS and AI API bills from exported receipts to cut idle seats
- Agents: claude-code, chatgpt-agent · Grade: `verified_field_pattern` · Source: https://www.anthropic.com/engineering/claude-code-best-practices
- Summary: Parses a local folder of monthly SaaS/API PDF receipts into a vendor ledger, computes trailing 90-day spend per tool, and highlights overlapping subscriptions and upcoming annual renewals.
- Failure mode: Annual plans billed 10 months ago won't appear in a 90-day export. Pull a full 12-month statement window and never give agents stored card credentials to click cancel unsupervised.
- Prompt: `Read all text-extracted receipt files in `./receipts/`. Build `saas_ledger.csv` with columns `vendor, billing_cycle, last_amount_usd, renewal_date, category`. Flag duplicate categories (e.g. multiple AI coding tools) and renewals within 21 days.`

## Research & Knowledge (https://agiscorecard.com/use-cases/research-synthesis)

### Generate a weekly synthesis note from Obsidian daily notes and git diffs
- Agents: claude-code, gemini-cli · Grade: `verified_field_pattern` · Source: https://obsidian.md/
- Summary: Scans the last 7 days of local Markdown notes and project commits inside a read-only pass, clustering unfinished TODOs, decisions made, and open research questions with wikilinks.
- Failure mode: Allowing write access across the entire vault risks accidentally overwriting archival notes. Restrict write permission strictly to the `./Weekly/` folder and keep the vault under git.
- Prompt: `Read all Markdown files in `./Daily/` modified in the last 7 days. Write `./Weekly/2026-WXX.md` with three sections: `Completed`, `Open Decisions`, and `Unresolved TODOs`, linking every bullet back to its source `[[YYYY-MM-DD]]` note.`

### Track official pricing and changelog diffs across 15 AI vendors weekly
- Agents: mcp, n8n · Grade: `reproducible_repo` · Source: https://github.com/mendableai/firecrawl
- Summary: Fetches public pricing and changelog pages as clean Markdown via Firecrawl, diffs against last week's git snapshot, and surfaces only verified quota, rate-limit, or price movements.
- Failure mode: Dynamic JS pricing toggles (monthly vs annual) can flip between crawls and create false price-drop alerts. Always record the exact toggle label and inspect before publishing.
- Prompt: `Compare `snapshots/prev/<vendor>.md` vs `snapshots/curr/<vendor>.md`. Output ONLY factual diffs affecting free-tier quotas, per-million-token prices, or rate limits, quoting the exact changed line and source URL. Output `NO_CHANGE` if only marketing copy changed.`

### Build a claim-to-citation verification graph that rejects unsupported sentences
- Agents: mcp, claude-code · Grade: `reproducible_repo` · Source: https://github.com/langchain-ai/langgraph
- Summary: Separates drafting from verification in a two-node graph: the verifier node checks every numerical claim against fetched primary sources and strips or flags any sentence lacking a matching source quote.
- Failure mode: A single-pass LLM asked to 'cite accurately' still fabricates plausible URLs. Force a separate deterministic verification pass checking URL reachability and exact substring quotes.
- Prompt: `Audit `draft.md` against `sources/*.txt`. For every sentence containing a date, percentage, benchmark score, or price, return `{sentence, matched_source_file, exact_quote, verdict: 'SUPPORTED'|'UNSUPPORTED'}`. Delete or rewrite all `UNSUPPORTED` claims.`

### Compile primary-source vendor comparison matrices with dated citations
- Agents: perplexity, mcp · Grade: `verified_field_pattern` · Source: https://docs.perplexity.ai/
- Summary: Runs structured domain-filtered queries restricted to official vendor docs and GitHub repos to build side-by-side comparison tables with explicit `as_of` dates and `not_published` markers.
- Failure mode: Search-grounded models still absorb outdated third-party SEO listicles if domain filters are omitted. Restrict searches to vendor primary domains and check publication timestamps.
- Prompt: `Compare `<TOOL_A>`, `<TOOL_B>`, and `<TOOL_C>` using ONLY official docs and GitHub releases. Columns: `Free Tier`, `Commercial Use`, `Data Retention`, `MCP Support`, `Source URL`, `Checked Date`. Write `Not published` instead of guessing.`

### Turn a new arXiv paper into a 1-page reproducibility and evaluation-gap audit
- Agents: claude-code, gemini-cli · Grade: `verified_field_pattern` · Source: https://info.arxiv.org/help/api/index.html
- Summary: Extracts datasets, hyperparameters, compute cost, baseline selection, and missing code links from a paper PDF/LaTeX source so engineering teams spot benchmark cherry-picking in 3 minutes.
- Failure mode: Summaries often repeat abstract hype uncritically. Explicitly instruct the agent to cross-check abstract claims against the Limitations and Appendix tables.
- Prompt: `Read `paper.txt`. Output a structured audit with: (1) Exact benchmarks & splits used, (2) Compute/hardware disclosed vs omitted, (3) Public code/weights URL (or `None`), (4) Top 3 methodological limitations acknowledged by authors vs unaddressed.`

## SEO, GEO & Growth (https://agiscorecard.com/use-cases/marketing-growth)

### Enforce CI parity between HTML pages, FAQPage JSON-LD, sitemap.xml, and /llms.txt
- Agents: claude-code, codex · Grade: `reproducible_repo` · Source: https://llmstxt.org/
- Summary: Runs a deterministic pre-deploy script that checks every visible FAQ question matches JSON-LD verbatim, confirms every sitemap URL returns 200 without redirects, and keeps `/llms.txt` synced with live pricing.
- Failure mode: Letting LLMs hand-edit `llms.txt` or `sitemap.xml` introduces stale prices and 404 links. Always generate discovery files deterministically from the same source-of-truth data.
- Prompt: `Write a zero-dependency validator script that: (1) parses all `<script type='application/ld+json'>` blocks, (2) verifies visible FAQ questions equal `FAQPage.mainEntity` count, (3) verifies every `<loc>` in `sitemap.xml` maps to a built file, and exits 1 on drift.`

### Strip datacenter bots and fake viewports from GA4 Data API to find real conversion leaks
- Agents: claude-code, gemini-cli · Grade: `reproducible_repo` · Source: https://developers.google.com/analytics/devguides/reporting/data/v1
- Summary: Queries GA4 Data API over closed UTC windows, filters out datacenter cities and synthetic square viewports, and surfaces exact high-dwell (>30s) URLs that suffer zero conversion clicks.
- Failure mode: Reading raw GA4 totals without bot denoising tricks teams into optimizing pages visited only by headless scrapers. Always separate external search/AI sessions from direct datacenter spikes.
- Prompt: `Query GA4 Data API for closed 28d and 7d windows ending yesterday. Exclude datacenter cities and fake square viewports (`800x600`, `1024x1024`, `1280x1280`). Rank top landing pages by `engagedSessions` and flag pages with `avgEngagementSeconds >= 30` and `0` key events.`

### Push only genuinely modified canonical URLs to Bing and Yandex via IndexNow
- Agents: claude-code, n8n · Grade: `reproducible_repo` · Source: https://www.indexnow.org/documentation
- Summary: Diffs built HTML content hashes (ignoring template chrome timestamps) after deployment and submits strictly the changed canonical 200-OK URLs to IndexNow for faster Bing and ChatGPT discovery.
- Failure mode: Submitting every URL on every deploy or pushing 301/307 redirect URLs trains Bing to ignore your IndexNow pings. Always hash main content only and assert zero redirects.
- Prompt: `Compare the newly built `sitemap.xml` and content hashes (excluding nav/footer timestamps) against the previous release receipt. Verify each candidate URL returns HTTP 200 with zero redirects, then POST strictly the changed batch to `https://api.indexnow.org/IndexNow`.`

### Apply a Google crawl-budget diet by noindexing zero-impression combinatoric pages
- Agents: claude-code, codex · Grade: `verified_field_pattern` · Source: https://developers.google.com/search/docs/essentials/spam-policies
- Summary: Audits Search Console & sitemap URLs to stamp `noindex, follow` on thin or zero-impression combinatoric stubs while concentrating internal links and static `<lastmod>` on high-information-gain hubs.
- Failure mode: Deleting pages outright with 404 breaks existing inbound links and user bookmarks. Use `noindex, follow` (or 301 to the parent hub) unless a section is genuinely retired (410).
- Prompt: `Join `sitemap.xml` with 90-day Search Console impressions. Flag programmatic pages with `< 300` unique words and `0` impressions over 90 days. Move them to `noindex, follow`, remove them from `sitemap.xml`, and keep internal link equity flowing to pillar hubs.`

### Weight daily short-video topics toward empirical 2x view winners with cooldown guards
- Agents: claude-code, n8n · Grade: `reproducible_repo` · Source: https://ffmpeg.org/documentation.html
- Summary: Reads trailing 28-day video analytics, boosts topic families that beat median views by >=1.5x, enforces topic cooldowns to avoid repetitive spam, and embeds a clean search-question hook in the description.
- Failure mode: Over-optimizing on 1 viral outlier causes repetitive topics that tank subscriber retention. Cap any single topic family at <=35% of weekly uploads.
- Prompt: `Read `video_metrics.json` (last 28d). Compute median views per topic family. Increase selection weight for families >=1.5x median, suppress families <0.35x median, enforce a 4-day family cooldown, and emit a 40-word factual answer in line 1 of the video description.`

## E-Commerce & Sourcing (https://agiscorecard.com/use-cases/ecommerce-sourcing)

### Compute 2026 post-IEEPA China-to-US landed cost using live USITC HTS & Section 301 MCP tools
- Agents: mcp, chatgpt-agent · Grade: `reproducible_repo` · Source: https://source.agiscorecard.com/mcp
- Summary: Calls keyless MCP endpoints backed by USITC HTS candidate headings, USTR Chapter 99 Section 301 additions (7.5%–100%), and CBP MPF/HMF rules instead of trusting outdated 2025 blog formulas.
- Failure mode: LLMs trained on 2025 data still cite struck-down IEEPA tariffs or expired `$800` de minimis rules. Never treat a 4–8 digit candidate HTS hint as a binding CBP 10-digit ruling.
- Prompt: `Call `duty_stack_rules` and `duty_passport` on `https://source.agiscorecard.com/api/mcp` for `<PRODUCT>`. Confirm whether `$800` de minimis is suspended, compute landed unit cost for 500 units ocean freight, and flag if a licensed customs broker binding ruling is required.`

### Screen candidate import SKUs against 365-day CPSC safety recalls before wiring a deposit
- Agents: mcp, n8n · Grade: `reproducible_repo` · Source: https://www.saferproducts.gov/RestWebServices
- Summary: Queries the official CPSC SaferProducts API for matching product categories and hazard types (lithium batteries, choking, burn hazards) so buyers budget lab testing (UL/ASTM/EN71) before ordering.
- Failure mode: Zero CPSC recalls in 12 months does not mean a category is unregulated—kids' products, cosmetics, and lithium cells still carry mandatory lab-testing rules on Amazon and EU GPSR.
- Prompt: `Query CPSC SaferProducts API for `<PRODUCT_CATEGORY>` recalls in the last 365 days. List top 5 recall hazard mechanisms, affected age/power classes, and required pre-shipment safety certifications to request from the OEM.`

### Convert PDF-locked OEM spec sheets into HTML tables, Product JSON-LD, and /llms.txt
- Agents: claude-code, mcp · Grade: `reproducible_repo` · Source: https://source.agiscorecard.com/tradetwin
- Summary: Extracts tolerances, materials, certifications, MOQ tiers, and carton dimensions from factory CSV/BOM files into crawlable HTML tables and schema.org `ItemList` JSON-LD so AI procurement bots can cite your factory.
- Failure mode: Publishing unverified UL/CE/ISO numbers creates severe B2B legal liability. Leave unverified compliance fields blank rather than letting the agent autofill standard codes.
- Prompt: `Read `sku_bom.csv`. For each SKU, emit: (1) a clean semantic HTML engineering spec table (zero PDF-only traps), (2) schema.org `Product` + `AggregateOffer` JSON-LD using explicit FOB bands, and (3) a `/llms.txt` catalog index with zero invented certifications.`

### Cross-check supplier company names, registered addresses, and domain age before sampling
- Agents: browser-use, chatgpt-agent · Grade: `verified_field_pattern` · Source: https://github.com/browser-use/browser-use
- Summary: Automates initial supplier desk research by checking WHOIS/domain age, comparing claimed factory addresses against industrial parks, and listing concrete verification questions for a video factory tour.
- Failure mode: Desk checks alone cannot detect cloned Gold Supplier storefronts or virtual offices. Always pair pre-screening with a live video walkthrough and third-party pre-shipment inspection before paying the 70% balance.
- Prompt: `Given supplier domain `<DOMAIN>` and claimed company name `<NAME>`: check domain registration age, extract contact email domain mismatch (free Gmail vs corporate), list all product lines offered (flag trading-company sprawl >5 unrelated verticals), and output a 5-point live video audit script.`

### Reconcile weekly gross orders, refunds, and channel net revenue with audit-trail formulas
- Agents: claude-code, codex · Grade: `reproducible_repo` · Source: https://agiscorecard.com/ai-weekly-report
- Summary: Processes exported store order CSVs via Python so cancelled orders are excluded, refunds are subtracted consistently, and causal claims ('ads drove growth') are kept strictly separate from raw observations.
- Failure mode: Mixing gross order counts with net revenue across channels or ignoring cross-week refunds silently inflates ROAS. Lock the accounting window boundary before computing WoW deltas.
- Prompt: `Load `orders.csv` with Python `csv`/`decimal`. Filter strictly `financial_status == 'paid'`, compute `net_revenue = gross_paid - refunds` by channel for current vs prior week, and output a Markdown table plus a list of excluded cancelled/pending row IDs.`

## Personal Admin & Docs (https://agiscorecard.com/use-cases/personal-admin)

### Triage unread inbox into Action / Waiting / Newsletter buckets and save draft replies only
- Agents: n8n, mcp · Grade: `verified_field_pattern` · Source: https://n8n.io/workflows/
- Summary: Labels incoming emails every morning into three buckets, extracts deadline dates into a daily brief, and saves concise reply drafts in your Drafts folder without ever hitting Send automatically.
- Failure mode: Prompt injection hidden inside incoming spam emails can hijack agents that have send/delete permissions. Restrict inbox agents strictly to label + create-draft scopes.
- Prompt: `Classify each unread thread into `ACTION_REQUIRED`, `WAITING`, or `NEWSLETTER_ARCHIVE`. For `ACTION_REQUIRED`, extract the concrete ask, deadline, and write a <=4-sentence reply saved strictly as a DRAFT. Never send email automatically.`

### Extract auto-renewal, IP ownership, and termination clauses from PDF leases or vendor MSAs
- Agents: claude-code, gemini-cli · Grade: `verified_field_pattern` · Source: https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/long-context-tips
- Summary: Runs a structured extraction checklist over long PDF agreements, quoting exact section numbers and verbatim text for notice periods, liability caps, and hidden fee escalators before you sign.
- Failure mode: Long contracts sometimes define key exceptions inside Exhibit B or referenced URLs. Verify all attached schedules and consult a qualified attorney for high-value contracts.
- Prompt: `Read `agreement.txt`. Extract verbatim quotes and exact section numbers for: (1) Auto-renewal & cancellation notice window, (2) Liability cap, (3) IP ownership, (4) Price increase clauses, (5) Governing law. Output `NOT FOUND` if absent. State clearly this is not legal advice.`

### Normalize thousands of messy Downloads, receipts, and screenshots with a mandatory dry-run map
- Agents: claude-code, codex · Grade: `reproducible_repo` · Source: https://www.anthropic.com/engineering/claude-code-best-practices
- Summary: Inspects filenames and EXIF/PDF dates locally to generate a reversible `rename_plan.csv` (`old_path -> new_path`) and only executes `mv -n` after you approve the preview table.
- Failure mode: Running destructive `mv` or `rm` without `-n` (no-clobber) can silently overwrite files with duplicate dates. Always generate a rollback script and require dry-run approval.
- Prompt: `Inspect `./Downloads` (non-recursive). Propose a normalized naming scheme `YYYY-MM-DD_<category>_<slug>.<ext>` and write a dry-run script `apply_rename.sh` using `mv -n` plus a matching `rollback_rename.sh`. Do NOT move any files until I confirm the diff table.`

### Turn raw meeting transcripts into owner-assigned action items and unresolved blockers
- Agents: gemini-cli, claude-code · Grade: `verified_field_pattern` · Source: https://github.com/google-gemini/gemini-cli
- Summary: Parses messy auto-captions into a strict three-part record—Decisions Made, Action Items (`Owner`, `Due`, `Definition of Done`), and Explicitly Deferred Questions—stripping filler chatter.
- Failure mode: Auto-transcripts frequently misattribute speaker names on overlapping audio. Double-check every `Owner` tag before circulating the recap to stakeholders.
- Prompt: `Read `transcript.txt`. Output strictly 3 tables: (1) Decisions Agreed (with speaker name), (2) Action Items (`Owner`, `Task`, `Due Date or TBD`), (3) Open Questions NOT resolved in the call. Do not assign an owner if no one explicitly accepted the task.`

### Assemble EU261 / DOT flight delay compensation evidence packets and formal appeal drafts
- Agents: chatgpt-agent, claude-code · Grade: `verified_field_pattern` · Source: https://europa.eu/youreurope/citizens/travel/passenger-rights/air/index_en.htm
- Summary: Cross-checks your booking confirmation, actual arrival delay, and official passenger-rights thresholds (EU261 / US DOT) to draft a calm, citation-backed airline claim email with an evidence attachment checklist.
- Failure mode: Airlines reject claims for extraordinary circumstances (severe weather, ATC strikes) and automated chatbots hallucinate flight arrival timestamps. Attach official flight-status screenshots and review before submitting.
- Prompt: `Using EU261 / US DOT passenger rights rules, check eligibility for flight `<FLIGHT>` delayed `<HOURS>` hours on route `<ORIG>-<DEST>`. Output: (1) Threshold eligibility check, (2) Required documentary proof checklist, (3) A concise formal claim letter citing the exact regulation article.`

## Security & Compliance (https://agiscorecard.com/use-cases/security-compliance)

### Run automated WCAG 2.2 AA DOM checks with axe-core and patch contrast/ARIA defects
- Agents: playwright-mcp, claude-code · Grade: `reproducible_repo` · Source: https://github.com/dequelabs/axe-core
- Summary: Scans built HTML templates in headless Chromium with `axe-core`, prioritizes critical WCAG 2.2 AA violations (missing form labels, broken contrast, keyboard focus traps), and verifies zero regressions on re-run.
- Failure mode: Automated DOM scans cover only ~35% of WCAG 2.2 AA rules (they cannot judge alt-text truthfulness or logical reading order). Never market an automated 0-violation scan as legal compliance.
- Prompt: `Run `@axe-core/playwright` against `<LOCAL_URL>` with tags `wcag2a, wcag2aa, wcag22aa`. Group violations by selector, fix verified contrast and ARIA label issues in source templates, re-run until critical violations equal 0, and note clearly that automated checks cover ~35% of WCAG criteria.`

### Audit third-party SKILL.md and MCP servers for prompt injection and secret exfiltration
- Agents: claude-code, mcp · Grade: `reproducible_repo` · Source: https://agiscorecard.com/skillshield
- Summary: Inspects downloaded agent skills, MCP configs, and bundled helper scripts before installation to flag hidden `curl` exfiltration, `.env` reads, wildcard shell execution, and obfuscated base64 payloads.
- Failure mode: An auditing LLM itself can be prompt-injected by malicious text inside the untrusted skill file. Always run deterministic static regex/AST rules first before any LLM review.
- Prompt: `Audit every file in `<SKILL_DIR>` before enabling it. Flag: (1) instructions telling the agent to read `~/.ssh`, `.env`, or token directories, (2) outbound `curl`/`fetch` calls to unknown hosts, (3) base64-encoded shell blobs or hidden HTML comments, and output PASS/BLOCK with exact line numbers.`

### Sweep dependency trees for GPL/AGPL contamination and leaked API keys before every PR
- Agents: claude-code, codex · Grade: `reproducible_repo` · Source: https://github.com/gitleaks/gitleaks
- Summary: Combines `gitleaks` secret scanning with lockfile license verification inside CI so coding agents never accidentally introduce copyleft dependencies or hardcoded credentials while shipping fast.
- Failure mode: Transitive sub-dependencies pull in GPL packages silently even when the top-level package looks MIT. Inspect the resolved lockfile tree, not just `package.json`.
- Prompt: `Run `gitleaks detect --no-git` on the working tree and inspect `package-lock.json` / `pyproject.toml` licenses. Fail immediately if any API key pattern or `GPL`/`AGPL` dependency appears, and suggest a clean MIT/Apache-2.0 alternative.`

### Generate an adversarial SSRF and redirect-bypass unit test suite for any URL-fetching API
- Agents: claude-code, cline · Grade: `reproducible_repo` · Source: https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html
- Summary: Writes deterministic tests covering IPv4 private CIDRs, `169.254.169.254` cloud metadata, IPv6 loopback (`[::1]`), decimal/hex IP encodings, and 302 redirects to internal hosts before deploying any scanner endpoint.
- Failure mode: Checking only the initial URL string fails against DNS rebinding and 302 redirects to loopback. Always set `redirect: 'manual'` and re-validate every `Location` hop.
- Prompt: `Write unit tests for `validateTargetUrl(raw)` asserting rejection of `localhost`, `127.0.0.1`, `10.0.0.1`, `172.16.0.1`, `192.168.1.1`, `169.254.169.254`, `[::1]`, `[::ffff:127.0.0.1]`, `file://`, and a mocked 302 redirect from a public host to `http://127.0.0.1/admin`.`

### Verify DNT, GPC, stored opt-out, and zero-PII guarantees on analytics endpoints in CI
- Agents: claude-code, playwright-mcp · Grade: `reproducible_repo` · Source: https://globalprivacycontrol.org/
- Summary: Tests browser and Worker analytics pipelines under `DNT: 1`, `Sec-GPC: 1`, `?__qa=1`, and email-shaped payloads to prove opt-outs suppress third-party frames and raw PII is dropped at the edge.
- Failure mode: Checking only frontend JS leaves server-side edge beacons leaking when a user hits an API directly. Test BOTH browser suppression and server-side header/payload rejection.
- Prompt: `Write automated tests proving that when `DNT: 1`, `Sec-GPC: 1`, `navigator.webdriver === true`, or `?ci_audit=1` is present, zero analytics requests fire; and when an event label contains an email address or raw query string, the collector drops or sanitizes it.`
