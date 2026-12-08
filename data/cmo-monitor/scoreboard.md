# Autonomous CMO Revenue & Funnel Scoreboard

- **Last 6h Check (UTC)**: `2026-12-08T11:44:19.289Z`
- **CMO Diagnosis**: **POST-SUBMIT CTR BOTTLENECK (88 post-submit views, 0 live scans, 0 CTA clicks): Tighten headline hook on #vendorSponsor diagnostic card.**
- **Automated Actions Executed**: `auto_healed_bpj_web3_watch_heartbeat`

## 1. Verified Revenue vs. Checkout Intent (Strict Separation)

| Metric | Reading | Evidence Class |
| --- | --- | --- |
| **Creem Verified Net Revenue (USD)** | **$0.00** (0 paid orders) | Verified Paid Revenue (`amount_paid > 0`) |
| Creem $0 Test / Promo Rows Excluded | 1 | Test / Non-Revenue (Excluded) |
| BaiPiaoJi Card Checkout Drafts Created | 0 (Paid: 0) | Checkout Intent -> Verified Paid |
| BaiPiaoJi Web3 BSC USDT Orders Created | 0 (Paid: 0) | Checkout Intent -> On-Chain Paid |

## 2. Inbound Founder & IDE Acquisition Funnel (7-Day Rolling Window)

| Stage | Count | Notes |
| --- | --- | --- |
| New Real Tool Submissions (Last 24h / 7d / Total) | **live_edge** / **live_edge** / 658 | Organic Feishu/Tencent-doc founder inflow |
| Post-Submit Receipt Views (`/biz/from-submit/view`) | 88 | Founders seeing post-submit receipt card |
| Live 1.5s Domain Preflight Scans (`/biz/preflight/ok`) | 0 | Auto-audited WCAG 2.2 AA & `llms.txt` on founder URL |
| SiteReady $9.90 Fix-Pack Clicks (`/biz/siteready/click`) | 0 | High-intent clicks to `siteready.agiscorecard.com/?url=` |
| BaiPiaoJi $9.90 / 14d Sponsor Clicks (`vendor-sponsor`) | 0 | High-intent clicks to prefilled `/advertise#adForm` |
| **Post-Submit Commercial CTR** | **0.00%** | Closed-window `(SiteReady + Sponsor clicks) / Post-submit views` |
| SiteReady Remote MCP Calls (External vs CI Excluded) | **127** (CI excluded: 834) | Bounded zero-PII counter (`io.github.f-tiger/siteready-ai`) |
| S-Tier 1-to-1 Founder Outreach Queue | Sent: **0** / Remaining: **247** (Mode: `skipped_outreach_log_unavailable`) | Resend `verify@baipiaoji.com` + SHA-256 dedupe + 5% bounce breaker |

## 3. 4-Site Payment & Affiliate Rail Health

| Property / Rail | Status |
| --- | --- |
| `baipiaoji.com` $9.90 Creem Card + 9.90 USDT Dual-Rail | **PASS** (Web3 watch: `healthy`) |
| `siteready.agiscorecard.com/pricing.md` ($9.90 / $29 / $99) | **PASS** |
| `siteready.agiscorecard.com/api/mcp` (v1.0.0 Streamable-HTTP) | **PASS** |
| `agentready.agiscorecard.com` 301 Consolidation (`?url=` passthrough) | **PASS** |
| `getecoback.com` Amazon DE Affiliate (`getecoback-21`) | **PASS** |
| `thedollscout.com` Amazon US Affiliate (`ecoback0d-20`) | **PASS** |
