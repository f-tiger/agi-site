# Autonomous CMO Revenue & Funnel Scoreboard

- **Last 6h Check (UTC)**: `2026-12-09T03:41:41.802Z`
- **CMO Diagnosis**: **POST-SUBMIT CTR BOTTLENECK (152 post-submit views, 20 live scans, 0 CTA clicks): Tighten headline hook on #vendorSponsor diagnostic card.**
- **Automated Actions Executed**: `auto_healed_bpj_web3_watch_heartbeat, dispatched_s_tier_receipts_15`

## 1. Verified Revenue vs. Checkout Intent (Strict Separation)

| Metric | Reading | Evidence Class |
| --- | --- | --- |
| **Creem Verified Net Revenue (USD)** | **$0.00** (0 paid orders) | Verified Paid Revenue (`amount_paid > 0`) |
| Creem $0 Test / Promo Rows Excluded | 1 | Test / Non-Revenue (Excluded) |
| SiteReady Web Checkout Starts / Unlocks | 0 starts (Errors: 0 / Unlocked: 0) | Checkout Intent -> Verified Unlock |
| BaiPiaoJi Card Checkout Drafts Created | 0 (Paid: 0) | Checkout Intent -> Verified Paid |
| BaiPiaoJi Web3 BSC USDT Orders Created | 0 (Paid: 0) | Checkout Intent -> On-Chain Paid |

## 2. Inbound Founder & IDE Acquisition Funnel (7-Day Rolling Window)

| Stage | Count | Notes |
| --- | --- | --- |
| New Real Tool Submissions (Last 24h / 7d / Total) | **live_edge** / **live_edge** / 676 | Organic Feishu/Tencent-doc founder inflow |
| Post-Submit Receipt Views (`/biz/from-submit/view`) | 152 (Status lookups: 1) | Founders seeing post-submit or `?check=` card |
| Live 1.5s Domain Preflight Scans (`/biz/preflight/ok`) | 20 | Auto-audited WCAG 2.2 AA & `/llms.txt` on founder URL |
| SiteReady Free Preview Clicks (`/biz/siteready/click`) | 0 | High-intent clicks to `siteready.agiscorecard.com/?url=` |
| SiteReady Direct Web Scans (Total / Email S-30) | **0** (Email S-30 events: 0) | Zero-PII direct `siteready.agiscorecard.com` scans |
| BaiPiaoJi $9.90 / 14d Sponsor Clicks (`vendor-sponsor`) | 0 | High-intent clicks to prefilled `/advertise#adForm` |
| **Post-Submit Commercial CTR** | **0.00%** | Closed-window `(SiteReady + Sponsor clicks) / Post-submit views` |
| SiteReady Remote MCP Calls (External vs CI Excluded) | **406** (CI excluded: 1054) | Bounded zero-PII counter (`io.github.f-tiger/siteready-ai`) |
| S-Tier 1-to-1 Founder Outreach Queue | Sent: **75** / Remaining: **182** (Mode: `active_resend_edge`) | Resend `verify@baipiaoji.com` + SHA-256 dedupe + 5% bounce breaker |

## 3. 4-Site Payment & Affiliate Rail Health

| Property / Rail | Status |
| --- | --- |
| `baipiaoji.com` $9.90 Creem Card + 9.90 USDT Dual-Rail | **PASS** (Web3 watch: `healthy`) |
| `siteready.agiscorecard.com/pricing.md` ($9.90 / $29 / $99) | **PASS** |
| `siteready.agiscorecard.com/api/mcp` (v1.0.0 Streamable-HTTP) | **PASS** |
| `agentready.agiscorecard.com` 301 Consolidation (`?url=` passthrough) | **PASS** |
| `getecoback.com` Amazon DE Affiliate (`getecoback-21`) | **PASS** |
| `thedollscout.com` Amazon US Affiliate (`ecoback0d-20`) | **PASS** |
