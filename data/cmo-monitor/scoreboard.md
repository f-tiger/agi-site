# Autonomous CMO Revenue & Funnel Scoreboard

> ⚠️ **[CIRCUIT BREAKER TRIPPED — OUTREACH PAUSED FOR REVIEW]** Campaign `pilot_990_v2_fasttrack` reached **30** sent emails with **0** `email_s30` conversions (status lookups + badge verifications + checkout/SiteReady clicks = 0). Outbound sending is automatically halted to protect the remaining **10** S-Tier founders. Review offer/copy positioning before resuming.

- **Last 6h Check (UTC)**: `2026-12-21T05:26:16.249Z`
- **CMO Diagnosis**: **OUTREACH CIRCUIT BREAKER TRIPPED (pilot_990_v2_fasttrack reached 30 sent with 0 email_s30 conversions): Sending halted to protect remaining S-Tier founder pool; review subject & offer before resuming.**
- **Automated Actions Executed**: `auto_healed_bpj_web3_watch_heartbeat`

## 1. Verified Revenue vs. Checkout Intent (Strict Separation)

| Metric | Reading | Evidence Class |
| --- | --- | --- |
| **Creem Verified Net Revenue (USD)** | **$0.00** (0 paid orders) | Verified Paid Revenue (`amount_paid > 0`) |
| ├─ SiteReady Core (`$9.90 / $29 / $99`) | $0.00 (0 paid) | Creem Partition: Core Audit |
| ├─ SiteReady EU Battery DPP (`$79 / $420 / $499 / $1420 / $1499`) | $0.00 (0 paid) | Creem Partition: EU Battery DPP |
| ├─ BaiPiaoJi Sponsor / Fast-Track (`$9.90 / $29 / $79`) | $0.00 (0 paid) | Creem Partition: BaiPiaoJi (`90c8859`) |
| └─ SourceRadar / TradeTwin (`$29 / $39`) | $0.00 (0 paid) | Creem Partition: SourceRadar (`buysomething`) |
| Creem $0 Test / Promo Rows Excluded | 1 | Test / Non-Revenue (Excluded) |
| SiteReady Web Checkout Starts / Unlocks | 0 starts (Errors: 0 / Unlocked: 0) | Checkout Intent -> Verified Unlock |
| BaiPiaoJi Card Checkout Drafts Created | 0 (Paid: 0) | Checkout Intent -> Verified Paid |
| BaiPiaoJi Web3 BSC USDT Orders Created | 0 (Paid: 0) | Checkout Intent -> On-Chain Paid |

## 2. Inbound Founder & IDE Acquisition Funnel (7-Day Rolling Window)

| Stage | Count | Notes |
| --- | --- | --- |
| New Real Tool Submissions (Last 24h / 7d / Total) | **live_edge** / **live_edge** / 959 | Organic Feishu/Tencent-doc founder inflow |
| Post-Submit Receipt Views (`/biz/from-submit/view`) | 164 (Status lookups: 0 / Email S-30 clicks: 0) | Founders seeing 3-track post-submit or `?check=` card |
| Live 1.5s Domain Preflight Scans (`/biz/preflight/ok`) | 0 | Auto-audited WCAG 2.2 AA & `/llms.txt` on founder URL |
| Track 2: $0 Reverse-Badge Verified (`/biz/badge/verified`) | **0** | Live dofollow footer backlink verified -> 7d priority queue |
| Track 3: $9.90 48h Fast-Track / 14d Sponsor Clicks (`vendor-sponsor`) | 0 | High-intent clicks to prefilled `/advertise#adForm` |
| Auxiliary: SiteReady Free Preview Clicks (`/biz/siteready/click`) | 0 | Clicks to `siteready.agiscorecard.com/?url=` |
| SiteReady Direct Web Scans (Total / Email S-30) | **0** (Email S-30 events: 0) | Zero-PII direct `siteready.agiscorecard.com` scans |
| **Post-Submit Commercial CTR** | **0.00%** | Closed-window `(Badge + Sponsor + SiteReady) / Post-submit views` |
| SiteReady Remote MCP Total External Calls | **1967** (CI excluded: 2926) | Bounded zero-PII counter (`io.github.f-tiger/siteready-ai`) |
| ├─ MCP Handshake & Discovery (`initialize` + `tools/list`) | 1792 | Registry indexers, crawler handshakes & session startups |
| ├─ MCP Actual Audit Tool Calls (`audit_*` + `preview_*` + `get_fix_*`) | **45** | Real audit / llms.txt / Fix-Pack tool invocations |
| └─ MCP Caller Signals (`byClientSignal`) | `unknown`: 1798, `user_agent:python_runtime`: 120, `user_agent:node_runtime`: 46, `user_agent:mcp_sdk`: 1, `user_agent:browser_runtime`: 1, `client_info:mcp_sdk`: 1 | Self-declared `client_info:*` & `user_agent:*` heuristics |
| S-Tier 1-to-1 Founder Outreach (`pilot_990_v2_fasttrack`) | Total Sent (All): **105** / V2 Sent: **30** / Remaining: **10** (Mode: `circuit_breaker_tripped_v2_30_zero_conversion`) | <=5/6h (<=15/day) + cross-campaign SHA-256 dedupe + 30-email 0-conv breaker |

## 3. 5-Engine Payment & Affiliate Rail Health

| Property / Rail | Status |
| --- | --- |
| `baipiaoji.com` $9.90 Creem Card (required) | **PASS** (Web3 USDT aux, non-blocking: `healthy`) |
| `siteready.agiscorecard.com/pricing.md` ($9.90 / $29 / $99) | **PASS** |
| `siteready.agiscorecard.com/api/mcp` (v1.0.0 Streamable-HTTP) | **PASS** |
| `agentready.agiscorecard.com` 301 Consolidation (`?url=` passthrough) | **PASS** |
| `getecoback.com` Amazon DE Affiliate (`getecoback-21`) | **PASS** |
| `thedollscout.com` Amazon US Affiliate (`ecoback0d-20`) | **PASS** |
| `source.agiscorecard.com` Creem Card Checkout ($29 Pack + $39 TradeTwin) | **PASS** |
