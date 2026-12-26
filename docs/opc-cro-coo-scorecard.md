# OPC Anti-Goodhart CRO/COO 10-Engine KPI Scorecard

- **Generated (UTC)**: `2026-12-26T11:56:54Z`
- **Final Grade**: **`F`** (Raw: `F` · Programmatic Ceiling: `C`)
- **Final Multiplicative KPI Score**: **`21.6/100`** (`base=50.9` × `multiplier=0.425`)
- **Mandatory Consequence Action**: `PAUSE_OUTBOUND_AND_REPAIR_REPUTATION` | `outbound_auto_paused=True` | `kpi_miss_streak_days=3`
- **Repos Scanned**: `agi-site, agiscorecard-mcp, getecoback-mcp, shopify-woocommerce-eu-battery-dpp, siteready-ai, siteready-cloud-private, verified-ai-free-tiers`

## Multiplicative Anti-Goodhart Breakdown

| Component | Score | Max / Range | Notes |
| :--- | ---: | ---: | :--- |
| Revenue & Pipeline | `11.48` | `35.0` | Settled Creem/Amazon cash + checkouts + `/dp/` + rails |
| External Traffic, Citations & `b_c` | `9.46` | `30.0` | GA4 v2 external sessions, WoW trend, SiteReady cookieless, IDE MCP, badges |
| 10-Engine Launch Ops | `20.0` | `20.0` | `ENG_07_AI_VIDEO_SPOKE` hard-capped `2.0/2.0` |
| Reliability & Compliance | `10.0` | `15.0` | Live verify, D1 `<=80%`, UX P0=0, reputation/redlines |
| **`m_diversity`** | `1.0` | `0.50..1.00` | `active_engines_7d=10/10`, `max_share=19.0%` |
| **`m_reputation`** | `0.5` | `0.50..1.00` | `bounce=4.0%`, `complaint=2.0%`, `shorts_1700_utc=True` |
| **`m_experiment_closure`** | `0.85` | `0.85..1.00` | `0/0` due T+7 graded (`None%`) |

## Active Hard Grade Caps (5 Anti-Goodhart Circuit Breakers)

- **`CAP_4_REPUTATION_ANTI_SLOP_BREAKER`** (Ceiling **`C`**): Reputation/anti-slop breaker tripped (siteready_paused=False, bpj_breaker=True, bounce=4.0%, complaint=2.0%, telemetry_malformed=False, un_noindexed_filler=False, shorts_off_1700_utc=False, redline_breach=False); outbound_auto_paused=True.

## Expanded 10-Engine AI-Native Operations Matrix (7d Activity)

| Ops Engine ID | Description | 24h | 7d | 7d Share | Pts | Status |
| :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| `ENG_01_SEARCH_GEO_DIET` | Search + AI-Search GEO/AEO + Crawl-Budget Diet | `4` | `17` | `12.4%` | `5.0/5.0` | `ACTIVE` |
| `ENG_02_PROTOCOL_AGENT_DIST` | Protocol & Agent-Led Distribution (MCP/A2A/SKILL/CLI/Action) | `7` | `26` | `19.0%` | `5.0/5.0` | `ACTIVE` |
| `ENG_03_WORKFLOW_TEMPLATES` | Workflow & Template Marketplace (n8n / GH Actions / Kits) | `2` | `16` | `11.7%` | `5.0/5.0` | `ACTIVE` |
| `ENG_04_OSS_LEADERBOARDS` | Open-Source Wedge & Public Live Leaderboards (DR96) | `5` | `22` | `16.1%` | `5.0/5.0` | `ACTIVE` |
| `ENG_05_VIRAL_ARTIFACTS_BC` | Artifact-as-Distribution & Viral Embed Flywheel (b_c > 0) | `3` | `13` | `9.5%` | `5.0/5.0` | `ACTIVE` |
| `ENG_06_ATOMIZER_SHIP_LOUDLY` | 1-to-N Content Atomization & Ship-Loudly Social/RSS | `4` | `8` | `5.8%` | `5.0/5.0` | `ACTIVE` |
| `ENG_07_AI_VIDEO_SPOKE` | AI Video Spoke (Shorts/TikTok 17:00 UTC — Capped <= 2/20) | `4` | `6` | `4.4%` | `2.0/2.0` | `ACTIVE` |
| `ENG_08_COMPETITOR_VACUUM` | Competitor-Vacuum & High-Intent Comparison Warfare | `1` | `6` | `4.4%` | `5.0/5.0` | `ACTIVE` |
| `ENG_09_MONETIZATION_LIFECYCLE` | Full-Funnel Monetization, Price Ladder & Lifecycle Ops | `5` | `19` | `13.9%` | `5.0/5.0` | `ACTIVE` |
| `ENG_10_EXPERIMENTS_GOVERNANCE` | Closed-Loop Experiment Ledger & Anti-Goodhart Governance | `4` | `4` | `2.9%` | `5.0/5.0` | `ACTIVE` |

