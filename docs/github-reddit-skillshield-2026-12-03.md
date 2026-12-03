# GitHub + Reddit Late-2026 Commercialization Research & Red/Blue Adversarial Review: SkillShield (`智盾`)

- **Date**: `2026-12-03`
- **Method**: 3-Round Prompt Optimization + Primary GitHub API & Nov-Dec 2026 Reddit Evidence + 2-Round Structured Self-Adversarial Review (`CLAUDE.md` `2026-10-01` & `AGENTS.md` Delivery Preference; explicitly disclosed as structured self-review, never an independent third-party audit)
- **Shipped Canonical Surfaces**:
  - English Web Workbench: `https://agiscorecard.com/skillshield`
  - Chinese Web Workbench: `https://agiscorecard.com/zh/skillshield`
  - Private Delivery Vault (`noindex`, GA4-exempt): `https://agiscorecard.com/delivery/skillshield-pack`
  - Official Keyless HTTP MCP (`v1.0.0`): `https://agiscorecard.com/api/skillshield/mcp` (`io.github.f-tiger/agent-skill-audit`)
  - 28-Day Bounded MCP Observability: `https://agiscorecard.com/api/skillshield/mcp-usage`
  - Live Self-Serve Checkout Status: `https://agiscorecard.com/api/skillshield/status` (`29.00 USDT` BNB Smart Chain BEP-20, disjoint micro-units `29000001-29009999`)

---

## 1. Three-Round Prompt Optimization (`2026-10-01 默认执行流程`)

### Round 1 — De-buzzwording & Anchoring Real Commercial Intent
- **Raw Prompt**: `"你是一个资深30年专家，深度调研下github的有趣项目，可以快速部署到网站，带来用户价值，并快速变现。需要红蓝军对抗检查，并且是近期Reddit最热门讨论，从用户需求角度出发，做完后马上能够推广给客户"`
- **30-Year Product/Security/Commercialization Translation**:
  1. **"Interesting GitHub project"** != raw star count or toy wrapper; it must be a fast-moving late-2026 open-source primitive (`Apache-2.0` / `MIT`) whose CLI/runtime friction prevents immediate adoption by teams and clients.
  2. **"Recent hottest Reddit discussions"** = primary, dated Nov-Dec 2026 developer/operator threads (`r/ClaudeAI`, `r/LangChain`, `r/cursor`, `r/git`, `r/SaaS`) exhibiting acute loss-aversion, security fear, or compliance handover pain rather than casual curiosity.
  3. **"Fast website deployment + fast monetization + immediate customer promotion"** = zero-Docker serverless deployment onto our highest-authority existing domain (`agiscorecard.com`, `217` verified search+AI visits/28d, `728` MCP calls/28d), wired to an already-funded 24/7 payment rail (`ADS_WALLET` / `MEMBER_WALLET` BEP-20 USDT) plus an honest fiat-demand probe, with shareable `?gh=owner/repo` diagnostic links ready for immediate `$0`-spend customer outreach.

### Round 2 — Hard Fleet Constraints & Redlines (`AGENTS.md` & `CLAUDE.md`)
- **Domain Rule (`2026-08-23 子域铁律`)**: Do **not** open a zero-authority subdomain; ship inside `agiscorecard.com` (`/skillshield`, `/zh/skillshield`) where organic search (`210`/28d), AI assistant citations (`7`/28d), and `search_mcp_catalog` (`92` calls/28d) already compound.
- **Zero-Fabrication & Privacy**: Local `mcp.json`, `.claude.json`, Codex `config.toml`, and `SKILL.md` files must stay 100% in browser memory; mask secrets locally (`sk-ant-•••[REDACTED]`); strip `?gh=` via `history.replaceState` before GA4/D1 fires; exempt `/delivery/skillshield-pack` from sitemap and GA4.
- **Observability & Spend**: Default GA4 (`G-FZXLMBB5QB`) with footer opt-out + QA/DNT/GPC exclusions; bounded 28-day MCP observability (`/api/skillshield/mcp-usage`); `$0` ad spend (`Paused` CSVs only); `sends: 0` on external posts/messages.

### Round 3 — Concrete Deliverable & Falsifiable Acceptance Gate
- Ship a deterministic zero-dependency ESM audit engine (`sites/agiscorecard/skillshield-assets/core.mjs`) shared across Browser UI and Cloudflare Worker + MCP (`io.github.f-tiger/agent-skill-audit` `v1.0.0`), pair a generous permanent free tier (public GitHub repo checks + 1-3 local files + 4-tool MCP) with a live `29.00 USDT` BEP-20 **50-File AI-BOM & CI Handover Pass**, pass all CI/Playwright/GA4/routing gates, deploy to `main`, verify live production + Official MCP Registry convergence, and stage a zero-AI-tell customer promotion pack.

---

## 2. Primary-Source GitHub & Reddit Research Matrix (`2026-12-03`)

All repository metrics below were queried live via `gh api repos/<owner>/<repo>` on `2026-12-03 UTC`; Reddit threads were verified from Nov-Dec 2026 public discussions.

| # | GitHub Project (Queried `2026-12-03`) | Stars / License / Last Push | Matched Nov-Dec 2026 Reddit Pain Threads | Commercialization & Deployment Verdict |
|---|---------------------------------------|-----------------------------|------------------------------------------|----------------------------------------|
| **1** | **`perplexityai/bumblebee`** (Perplexity Security CLI for AI tooling) + `SKILL.md` ecosystem (`ComposioHQ/awesome-claude-skills` `54,284`★) | `5,179`★ · `Apache-2.0` · pushed `2026-12-02` | `r/ClaudeAI` (`1y2kuum`, Nov 22: security audit horror stories & account hijack PSA); `r/LangChain` (`1y5aghl`, Nov 25: `claude-haiku-5-5` invoking hidden `delete_data` tool in 5/6 runs); `r/cursor` (`1y240bt`, Nov 21: repo permission governance for coding agents); `r/git` (`1xy8jtl`, Nov 17: `CVE-2026-111760` submodule RCE) | **SELECTED WINNER (`SkillShield`)**: `bumblebee` requires Go 1.25+ CLI and explicitly omits Codex `config.toml`, Continue YAML, loose `SKILL.md` files, Trojan Unicode prompt-injection checks, and commercial license traps (`AGPL-3.0`/`CC-BY-NC`). High B2B agency/CTO handover WTP (`29 USDT` one-time pass). |
| 2 | `yetone/magpie` (Unified local proxy/quota dashboard for Claude/Codex/Gemini) | `45,227`★ · `MIT` · pushed `2026-12-03` | `r/ClaudeAI` (`1y48igd`, Nov 24: 48h usage limit megathreads) | **REJECTED (Red-Team Veto)**: Hosting multi-account OAuth token pooling on a public site violates provider ToS and repo secret redlines; fleet `ModelMeter` (`€29/mo`) already tested LLM spend CSV normalization with `0` paid conversions. |
| 3 | `KnifeLemon/Filee` (Local file converter/toolkit) | `33,540`★ · `MIT` · pushed `2026-12-01` | General productivity threads | **REJECTED (Red-Team Veto)**: Fleet `v8` outcome audit (`thedollscout.com` local document tools) already proved `0` validated willingness to pay for generic browser file utilities. |
| 4 | `heydamir/unslop` (`SKILL.md` anti-AI-slop writing/UI filter) | `25,572`★ · `CC-BY-4.0` · pushed `2026-12-02` | `r/ClaudeAI` / `r/SaaS` "stop AI slop" threads | **REJECTED AS STANDALONE PRODUCT (Adopted as Audit Target)**: 1-line free CLI install (`npx skills add heydamir/unslop`) gives users zero reason to pay on a website; however, auditing `unslop` and other trending skills via `?gh=heydamir/unslop` is an ideal acquisition hook for SkillShield. |
| 5 | `NVIDIA/auto-ontology` (Multi-LLM knowledge-graph builder) | `18,993`★ · `Apache-2.0` · pushed `2026-12-02` | `r/LocalLLaMA` / `r/RAG` ontology threads | **REJECTED (Red-Team Veto)**: Requires heavy Docker + Postgres + 4-LLM inference pipeline; violates serverless Worker budget and zero-new-recurring-cost constraint. |
| 6 | `backnotprop/plannotator` (Interactive agent plan review) & `kajisho5/ffmpeg-skill` (`13,901`★, `MIT`) | `16,295`★ · `Apache-2.0` · pushed `2026-12-02` | `r/ClaudeAI` / `r/cursor` plan-mode workflows | **REJECTED AS PAID SAAS (Included in Quick-Audit Chips)**: `plannotator` shines inside local IDE loops rather than stateless web checkout, whereas teams installing `plannotator` or `ffmpeg-skill` need pre-install supply-chain & license checks. |

---

## 3. Two-Round Red-Team vs. Blue-Team Self-Adversarial Check

*(Explicitly conducted as a structured internal self-adversarial review per `CLAUDE.md`, not an external audit.)*

### Round 1 — Challenging Commercial Viability & Differentiation
1. **Red-Team Attack #1 ("Why wouldn't an engineer just run Perplexity's free `bumblebee` CLI?")**
   - *Evidence*: `perplexityai/bumblebee` (`v0.1`) requires installing Go 1.25+ locally and documents in its own README that OpenAI Codex `config.toml`, Continue YAML, and loose `SKILL.md` directories are out of scope, nor does it inspect Trojan Source bidirectional/Tag Unicode (`U+202A..U+202E`, `U+E0000..U+E007F`), HTML-comment system overrides, or `AGPL-3.0`/`CC-BY-NC` client handover contamination.
   - *Blue-Team Counter-Design*: Zero-install web + keyless HTTP MCP (`io.github.f-tiger/agent-skill-audit`) that natively parses JSON + Codex `config.toml` + YAML + loose `SKILL.md`/`CLAUDE.md` + `.gitmodules` (`CVE-2026-111760` check) + SPDX/LICENSE obligations in 2 seconds.
2. **Red-Team Attack #2 ("Why would any security-conscious developer upload `.mcp.json` or `.claude.json` containing live `ANTHROPIC_API_KEY` secrets to a website?")**
   - *Blue-Team Counter-Design*: **100% Browser-Memory Local Execution**. `sites/agiscorecard/skillshield-assets/app.mjs` imports `/skillshield-assets/core.mjs` directly in the browser; local drag-and-drop and pasted files never touch `fetch()`, detected secrets are immediately masked (`sk-ant-•••[REDACTED]`) and rewritten to `${ENV_VAR}` indirection, and `?gh=owner/repo` query params are stripped synchronously via `history.replaceState` before GA4 or `/api/e` runs.
3. **Red-Team Attack #3 ("Why would someone pay 29 USDT if single-repo and 1-3 file checks are free?")**
   - *Blue-Team Counter-Design*: Separate **individual developer habit** (free forever: public GitHub repo scan, 1-3 local files, hardened `.mcp.json` export, 4-tool MCP) from **B2B repo handover & compliance pain** (`29.00 USDT` one-time pass: batch-compile up to 50 workspace files locally in browser memory into a client-signoff OWASP LLM Top 10 AI-BOM Markdown report with SHA-256 digests + zero-dependency Node 20+ `skillshield-ci.mjs` PR gate + printable browser-memory Commercial Receipt / Technical Service Voucher).

### Round 2 — Challenging Payment Rail Failure Modes, Overclaiming & SSRF Risks
1. **Red-Team Attack #4 ("`agiscorecard.com/api/member?action=status` had `ready: false` due to its 4-hour cron window, and micro-USDT collisions could cross-contaminate existing orders!")**
   - *Blue-Team Fix*: Built dedicated `/api/skillshield/{status,quote,verify,token-check}` routes in `sites/agiscorecard/tools/skillshield/server.mjs` performing live 45s-cached BSC (`chain_id: 56`) finalized-head RPC probes across 3 public BSC endpoints using existing `MEMBER_WALLET`/`ADS_WALLET` secrets, isolated in `skillshield_orders` with `CHECK(amount_units >= 29000001 AND amount_units <= 29009999)` — 100% disjoint from `wb_orders` (`9000001-9039999`), `ce_orders` (`19000001-19009999`), `tradetwin_orders` (`39000001-39009999`), and `bpj_ad_checkout` (`49000001-49009999`), plus cross-table `tx_hash` replay rejection against `wb_receipts`.
2. **Red-Team Attack #5 ("What if a buyer wants to pay $29 by corporate card instead of BEP-20 USDT?")**
   - *Blue-Team Fix*: Honest `rails: { web3_bsc_usdt: true, card_checkout: false }` disclosure paired with a zero-PII **"Need Card / Corporate Invoice?"** button (`skillshield_fiat_demand`) so card-only buyer intent is measured cleanly without fake checkout forms or collecting emails.
3. **Red-Team Attack #6 ("Could `/api/skillshield/gh-scan` be abused for SSRF, or could a 95/100 score mislead users into thinking malicious runtime code is certified safe?")**
   - *Blue-Team Fix*: `parseRepoSlug()` enforces strict `^[A-Za-z0-9_.-]{1,100}$` owner/repo allowlists and fetches only `https://api.github.com/repos/<owner>/<repo>` and `https://raw.githubusercontent.com/...` with `redirect: 'manual'`, 5s timeouts, and 96 KB stream caps (verified in `test.mjs`). Every UI banner, AI-BOM export, MCP response, and checkout checkbox states explicitly: **deterministic static manifest & instruction-layer inspection only — never runtime code execution safety certification or formal legal advice.**

---

## 4. Offer, Telemetry Architecture & 28-Day Kill/Scale Thresholds

### Intended Buyer & Value Split
- **Intended Paying Buyer**: AI dev agencies, fractional CTOs, indie SaaS founders, and engineering leads handing over Claude Code / Cursor / Codex repositories to enterprise clients or enforcing team-wide MCP/skill PR gates.
- **Concrete Free Value (`$0`, No Login)**: Public GitHub `owner/repo` 6-gate static audit + shareable `?gh=` link, 1-3 file 100% in-browser secret-redacted local scan, single hardened `.mcp.json` & `.claude/settings.json` export, embeddable `?embed=1` widget, and 4-tool keyless HTTP MCP server (`io.github.f-tiger/agent-skill-audit`).
- **Concrete Paid Value (`29.00 USDT` One-Time BEP-20 Pass)**: Up to 50 workspace files batch-audited locally in browser memory, OWASP LLM Top 10 AI-BOM Markdown report with per-file SHA-256 provenance, drop-in Node 20+ `skillshield-ci.mjs` + GitHub Actions workflow, private `noindex` `/delivery/skillshield-pack` vault, and printable browser-memory Commercial Receipt / Technical Service Voucher.

### Sanitized Measurement & Honest T+0 Baseline (`2026-12-03`)
- **Fixed Browser Actions (`business.mjs` & D1 `events`)**: `skillshield_scan_demo` (synthetic fixtures, separated), `skillshield_scan_repo_own`, `skillshield_scan_local_own`, `skillshield_export_hardened`, `skillshield_export_bom`, `skillshield_share_copy`, `skillshield_checkout_open`, `skillshield_checkout_quote`, `skillshield_checkout_verified`, `skillshield_fiat_demand`.
- **MCP Observability (`/api/skillshield/mcp-usage`)**: 28-day complete UTC window, `first_observed_day: "2026-12-03"`, `authenticated_principals: null`, separating `client_info:*`, `user_agent:*`, `operator`, `indexer`, and `demo_or_probe` while excluding `DNT: 1`, `Sec-GPC: 1`, `X-Probe: 1`, and `?ci=1`.
- **T+0 Baseline (`2026-12-03` Launch)**: Visits `= 0`, `skillshield_*_own = 0`, non-probe MCP calls `= 0`, checkout quotes `= 0`, `paid = 0` (`$0.00` verified revenue), external posts sent `= 0` (`sends: 0`), ad spend `= $0.00`. Frontend tests and post-deploy `verify-live.mjs` checks prove deployment and tag/checkout wiring only, never GA4 backend receipt or customer demand.

### Pre-Registered 28-Day Evaluation Window (`2026-12-03` -> `2026-12-31`)
- **Validation Signal**: `>= 100` qualified non-bot visits + `>= 20` own audits (`skillshield_scan_repo_own` + `skillshield_scan_local_own` + non-indexer `audit_*` MCP calls) + `>= 5` checkout/fiat intent actions (`skillshield_checkout_open` + `skillshield_checkout_quote` + `skillshield_fiat_demand`).
- **Scale Gate**: `>= 3` independent settled `29.00 USDT` orders (`orders_by_state.paid >= 3`, `0` unresolved disputes) OR `>= 10` `skillshield_fiat_demand` signals justifying owner-approved Stripe/Creem card rail integration.
- **Kill / Freeze Gate**: If `own` audits `< 15` and `checkout_open + fiat_demand == 0` after 28 complete UTC days (`2026-12-31`) despite owned discovery links and owner-approved community distribution, freeze feature expansion on SkillShield and keep the zero-maintenance static/MCP utility running at `$0` marginal cost.
