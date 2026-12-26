# f-tiger Fleet Product Marketing & Autonomous Growth Context (V34 Single Source of Truth)

> Read by `MOSS-CEO`, `07:00 Chief Revenue & Growth Officer (Growth-CRO)`, `21:00 Rainmaker`, `22:00 IC Supervisor`, and all `v3+` domain `surgeon-*` subagents alongside `marketing-loops`, `cro`, `ai-seo`, and `content-strategy`.

## 1. Solo-Founder Non-Negotiable Operating Constraints
1. **$0 Paid Ad Spend & $0 Paid Marketing SaaS**: Zero Google/Meta ad spend, zero paid outbound SaaS subscriptions, zero domain purchases without explicit Chairman sign-off.
2. **Zero Daily Human Marketing Grind**: Never generate tasks requiring the Chairman to manually reply on Reddit/HN, manually DM on LinkedIn/X, manually edit videos, or manually approve `marketing_queue.py` JSON drafts (`RATCHET-011`).
3. **Hard Legal & Anti-Ban Red Lines**:
   - **Zero Automated Forum Spam**: Never auto-post or script-comment on Reddit, Hacker News, or third-party communities; never create fake accounts or fake reviews.
   - **EU Anti-Spam & Privacy (`UWG § 7` + GDPR + EU TDDDG § 25)**: Zero cold email to `DE_EU` recipients (`enqueuedDeEuCount == 0`); zero cold email to unauthenticated `baipiaoji.com/submit` rows; zero PII stored in repo artifacts; `siteready.agiscorecard.com/(dpp)/01/*` and `/(dpp)/p/*` strictly isolated (`zero cookies`, `zero GA4`, `zero external Google Fonts`).
   - **1-Touch Cold Outbound Law (Non-EU Compliant Leads Only)**: Cold non-EU engineering diagnostic emails are strictly **1-Touch Maximum** for unengaged domains (`0` repeat blasts when `sr_edge_funnel_events` shows `0` verified `human_icp_buyer` visits). A single neutral engineering follow-up (`>= 168h` delay, RFC 8058 one-click `List-Unsubscribe-Post`) is permitted **only** after a verified `human_icp_buyer` visit/interaction without purchase. Auto-heal outbound pauses via a **14-day rolling complaint window (`< 0.3%`) + 72h cooldown** instead of a permanent lifetime counter brick.
   - **YouTube Shorts Cadence Lock**: Strictly `1/day` at `17:00 UTC` via `daily_ecoback_short.yml` (never burst off-peak).
   - **22-Giant Negative ICP Denylist**: Never target, audit, or email `ecoflow.com`, `anker.com`, `ankersolix.com`, `sigenergy.com`, `jackery.com`, `bluettipower.com`, `bluettipower.eu`, `zendure.com`, `byd.com`, `huawei.com`, `sungrowpower.com`, `growatt.com`, `goodwe.com`, `deyeinverter.com`, `catl.com`, `sonnen.de`, `senec.com`, `tesla.com`, `bosch-ebike.com`, `shimano.com`, `giant-bicycles.com`, `specialized.com`, or listed companies (`NYSE:`, `NASDAQ:`, `HKEX:`, `SSE:`, `SZSE:`).

---

## 1.5 GA4-First Truth & Calibrated Compute Allocation (Owner Directive 2026-12-20)

- **Mandatory Startup Rule for All 4 Houses**: Read `docs/opc-ga4-truth.md` & `data/opc-ga4-truth.json` FIRST (never rank engines from raw server-side D1 endpoints or Direct counts, which are polluted by the `Direct + Windows + 1920x1080` 562-user bot cluster). Pair cookieless `siteready.agiscorecard.com` (`569305475`) with `DB_EU.sr_edge_funnel_events`.
- **GA4-Calibrated Weights (`data/opc-moss-charter.json`)**: `E2 SiteReady 30%` (highest expected USD: 15 human ICP/28d, 1 `$420` pricing click) | `E1 getecoback 25%` (highest affiliate CTR 16.9%, 172s DE dwell, but Google=2 & -21% MoM; de-prioritize 3u/28d Shorts) | `E3 thedollscout 20%` (#1 Google Organic 33u = 80% of fleet Google humans, +144% users / +229% engS MoM, 55% US) | `E4 SourceRadar 15%` (0->7 ChatGPT users @ 235.4s dwell; fix 0 commercial events) | `E5 baipiaoji 10%` (GA4 Google=5, 77% CN manju, 0/700 affiliate links wired, `/submit` paywall 0/265 falsified — wire Top-20 overseas AI affiliates first).

## 2. V34 Three-Stage Funnel Router (`FUNNEL_STAGE_GATE_V34`)

Every daily cycle (`MOSS-CEO` + `07:00 Growth-CRO`) classifies each of the 5 Active Engines into its binding bottleneck stage before allocating `>= 80%` execution compute:

| Stage | Diagnostic Trigger | Mandatory Action | Forbidden Waste |
| :--- | :--- | :--- | :--- |
| **`STAGE_0_PIPE_BROKEN`** | Deploy red, IndexNow failing, outbound GTM permanently bricked, click beacon dropped (`0%` capture on active paths), or checkout rail HTTP != 200 | Fix the broken pipe immediately + add a monotonic `RATCHET-*` rule | Cosmetic UI/copy tweaks while telemetry or delivery is broken |
| **`STAGE_1_TRAFFIC_STARVED`** | High buyer dwell/product readiness (`269s` ChatGPT dwell, `1/44` GSC indexed, or buried high-margin guides with `0` live Shorts) but `< 15` biweekly human exposures per money page | Ship deterministic zero-human-grind acquisition: static truthful `<lastmod>`, IndexNow push, first-party high-information-gain data pages, Shorts `#code` visual bridge, or indexed-hub internal crawl bridges | Button-color A/B tests on 0-traffic pages or Scaled-Content-Abuse combinatoric thin pages |
| **`STAGE_2_CONVERSION_LEAK`** | GA4-verified human traffic is already arriving (`14+` SiteReady human ICP buyers & `1` sample download, `16` EcoBack affiliate clicks with `81%` `/s?k=` leakage, BPJ `/c/api` & `/tools/*` human readers; NEVER count `CASE-BOT-005` `/submit` bots) yet `$0` or sub-target close | Close last-1cm cash or compounding DR: `$9.90` impulse Tripwire next to free sample, Reciprocal Verified SVG Backlink Badge OR `$9.90/$29` fast-track gate, `/s?k=` -> 5-gate `/dp/` direct ASIN upgrade | Minting unindexed vanity pages or tweaking `/submit` UI for directory bots |

---

## 2.5 Dual-Cadence 10-Engine AI-Native Growth Architecture & Anti-Goodhart Ops Matrix (2026-12-22)

- **Strategic Paradigm**: Invert legacy SaaS/SEO/drip-email checklists to **95% new-value launch-engine innovation / 5% micro-optimization** and obey the **McKinsey 99% third-party AI citation law** (`IND-XAI-001`..`IND-XAI-006`). Video (`ENG_07_AI_VIDEO_SPOKE`) is strictly **1 of 10 engines** (hard-capped `<= 2.0/20` ops pts; `17:00 UTC` locked).
- **Expanded 10-Engine AI-Native Ops Matrix**: `ENG_01_SEARCH_GEO_DIET` (6-host IndexNow, `llms.txt` v2.1, `noindex` diet) · `ENG_02_PROTOCOL_AGENT_DIST` (Dual `/.well-known/agent-card.json` + `agent.json`, `SKILL.md`, zero-auth GET, PR-comment GitHub Action, MCP 1.0.1) · `ENG_03_WORKFLOW_TEMPLATES` (importable `n8n` JSON + GH Actions YAML) · `ENG_04_OSS_LEADERBOARDS` (5 live public CC-BY-4.0 "Ego-Bait" leaderboards on DR96 GitHub + fleet) · `ENG_05_VIRAL_ARTIFACTS_BC` (1-click SVG badges, iframe widgets, shareable cards) · `ENG_06_ATOMIZER_SHIP_LOUDLY` (`tools/fleet/opc_content_atomizer.py` compiling 1 weekly flagship drop into 8 synchronized native outputs) · `ENG_07_AI_VIDEO_SPOKE` (`17:00 UTC` Shorts/TikTok/demo spoke) · `ENG_08_COMPETITOR_VACUUM` (`/vs/profound` self-serve exit rescue, `2027-02-18` EU Battery DPP, exact-model comparisons) · `ENG_09_MONETIZATION_LIFECYCLE` (`$9.90/$29 -> $79/$99/$499/$1,499` ladder, Creem checkout rescue, compliant non-DE `<2.0%` bounce / `<0.1%` complaint outbound) · `ENG_10_EXPERIMENTS_GOVERNANCE` (`tools/fleet/opc_cro_coo_scorecard.py` + 5 Hard Grade Caps + `tools/fleet/opc_experiment_ledger.py` `T+1/T+3/T+7` `WIN`/`FLAT`/`KILL` closure).
- **Dual-Cadence Execution**: Daily Autonomous Heartbeat (`D-1` GA4 leak triage + multi-channel dispatch + experiment grading) + Mandatory Weekly **"Ship Loudly"** Flagship Launch Sprint (`>= 1` atomized 8-output launch/7d across `>= 3` active engines).

---

## 3. Five Active Engines + One Authority Feeder: ICP, Offer Ladder & Open-Source Growth Stack

### E1 · `getecoback.com` (DE/AT/CH Winter Heating Cost & AU Summer Cooling)
- **Intended Buyer (ICP)**: German/Austrian homeowner or renter calculating acute winter heating/dehumidification electricity costs (`20–50 qm` rooms, mold prevention, infrared panel vs heat-pump AC).
- **Editorial & Veto Boundaries**: Obey `sites/getecoback/tools/storage_veto.txt` (zero balcony solar/home battery drift) and preserve zero-Amazon editorial integrity on `fenster-beschlagen-aussen`, `klimaanlage-mit-heizfunktion`, and `mobile-klimaanlage-ueberwintern`.
- **Self-Built / Open-Source Growth Loop**:
  1. **FFmpeg + Playwright + Edge-TTS Visual Short-Code Bridge**: Burn persistent high-contrast `getecoback.com/go · Rechner #XX` capsule on Scenes 3–4 + generate instant static `/XX/` redirect + pin `#XX` atop `/go.html`; deduplicate candidate selection strictly by `status == "live"` so all 6 prime winter money guides stay covered at `17:00 UTC` (`1/day`).
  2. **Bing / DDG / Google.de `/dp/` Closing**: Upgrade remaining `/s?k=` search fallbacks on clicked German guides to 5-gate verified `/dp/<ASIN>?tag=ecoback-21` direct product cards (`>= 50%` `/dp/` click share target) + `EnWG § 20a` tariff CPA.

### E2 · `siteready.agiscorecard.com` (Track 1: WooCommerce & Non-Shopify AI Shopping Rescue | Track 2: EU Battery DPP Regulation 2023/1542 & BFSG WCAG 2.2 AA)
- **Intended Buyers (ICP)**:
  1. **Beachhead A (Track 1 — Non-Shopify Storefronts & SEO/Web Agencies)**: WooCommerce, Shopware, Magento, PrestaShop, and custom D2C store owners (plus agencies managing 5–25 client stores) locked out of Google AI Mode (`UCP`) & ChatGPT Shopping (`ACP`) after Shopify enabled free native `/api/ucp/mcp`, or losing AI recommendations due to CDN WAF `403` bot blocks (`73%` prevalence) and JS-hidden prices (`60% -> 37%` pricing accuracy drop).
  2. **Track 2 (Regulated EU Hardware Exporters)**: Non-enterprise SMB / Mid-Market D2C hardware & e-commerce exporters (`CN/HK/US/UK` agile OEMs and `.eu` Shopify/WooCommerce brands selling E-bikes, portable power, or consumer electronics into the EU).
- **Customer-Language Positioning Rule**: Lead with concrete order-loss proof (*"Human Shopper View vs. AI Crawler View: WAF 403 block, hidden JS price, missing UCP/ACP feed vs Shopify peers"*), never raw protocol acronyms in primary headlines; falsifiable 30d Beachhead A gate: `>= 2` verified Creem `$9.90/$29/$99` orders (or `>= 5` verified external SVG badge embeds) within first `100` denoised human store scans.
- **Value & Tripwire Pricing Ladder (Creem Live)**:
  - **Free**: Instant 10s live URL pre-check (`/`, `/woocommerce-ai-shopping-rescue`, `/check/<domain>`, `?url=` zero-input scan, Human-vs-AI-Crawler Split-View evidence, ~35% automated WCAG 2.2 AA rule coverage disclaimer) + downloadable sample GS1 DPP bundle.
  - **`$9.90` Impulse Tripwire (`starter`) / `$29` Pro (5 domains) / `$99` Agency (25 domains)**: Instant `<8KB` no-code WooCommerce AI Shopping Rescue plugin (`siteready-ai-shopping-rescue.zip` publishing `/.well-known/ucp` & `?siteready_ai_feed=1` + SSR `Product`/`Offer` JSON-LD + zero-cookie AI referral hook) + Cloudflare WAF AI-search allowlist + 1-command Bing/ChatGPT IndexNow push kit + DE/EN BFSG § 14 DOM Fix Pack (Track 2 `$9.90` 100% credited toward `$79` / `$499` upgrade).
  - **`$79` Early-Bird Lock (`CREEM_SKU_LOCK_79`)** -> **`$499` Single-Line Passport (`CREEM_SKU_SINGLE_499` / `$420` upgrade)** -> **`$1,499` Pro Multi-SKU + BYOC Escape Hatch (`CREEM_SKU_PRO_1499` / `$1,420` upgrade)**.
- **Self-Built / Open-Source Growth Loop**:
  1. **Deterministic `<lastmod>` GSC Unfreeze & Competitor-Vacuum Capture (`/vs/profound`)**: Truthful static content timestamps in `sitemap.ts` + factual, source-cited `/vs/profound` self-serve rescue page capturing SMB/Agency refugees after Profound retired `$399` Starter & `$499` Growth self-serve plans in Sept 2026 + `n=273` live EU SMB & Battery DPP Leaderboard (`ENG_04`) + 1-click `/api/scorecard/badge/[domain]` SVG badge drawer (`ENG_05`) + Dual A2A cards, zero-auth `GET /api/public/audit-json`, `SKILL.md`, `n8n` templates, and sticky PR-comment Action (`ENG_02`/`ENG_03`).
  2. **Silent Community Domain Harvester + 1-Touch UWG-Safe Outbound**: 6h HN/public feed harvester pre-warms `/check/<domain>`, submits IndexNow, filters out 22 giants & `DE_EU`, sends at most `1` neutral engineering report via Resend under a strict **`< 2.0%` bounce / `< 0.1%` complaint** automatic circuit breaker + D1 14d rolling self-healing governor.

### E3 · `thedollscout.com` (US Blind-Box Collector Amazon Associates — ACTIVE Revenue Engine)
- **Status**: Owner directive 2026-12-20 — freeze/keepalive-only limit abolished. `>=3` qualifying US orders per 180d is the PA-API survival floor, not a growth ceiling; new collector content, tools and acquisition loops are authorized.
- **Intended Buyer (ICP)**: US Sonny Angel / Smiski / Pop Mart collectors searching Google US for series checklists, pull odds, rarity, and authentic US Amazon boxes (`tag=ecoback0d-20`).
- **Self-Built Growth & Attribution Loop**: Full `affiliate_click` beacon coverage across `/series/*`, `/where-to-buy*`, and `/collection-tracker*`; live public Blind-Box Pull-Odds Leaderboard + CC-BY-4.0 DR96 dataset (`ENG_04`), Dual A2A cards + `SKILL.md` + `n8n` pull-odds alert template (`ENG_02`/`ENG_03`), 1-click shareable watermarked PNG/URL ISO Wish & Pull-Odds Card (`ENG_05`, `b_c > 0`), and verified US `/dp/` cards above the fold; `noindex, nofollow` on 15 legacy off-topic AI/PDF utility pages.

### E4 · `source.agiscorecard.com` (`BuySomething` / `TradeTwin` US Landed-Cost & Section 301 Radar)
- **Intended Buyer (ICP)**: Cross-border e-commerce importers & Amazon FBA/TikTok Shop sourcers arriving from ChatGPT / Perplexity / Bing (`269s` verified average engagement) verifying US CBP HTS + Section 301 tariff stacks and CPSC recall risk.
- **Value & Pricing Ladder (Creem Live)**:
  - **Free**: Weekly `sample-2026-W*.csv` + live 2026 US-China Tariff Shock & Recall Leaderboard (`ENG_04`) + deterministic `/hts/<code-slug>.html` calculators + Dual A2A cards, `SKILL.md`, `llms-full.txt`, `n8n` tariff/recall template, and 1-click TradeTwin embed widget (`ENG_02`/`ENG_03`/`ENG_05`).
  - **Paid**: Above-fold 0-hop inline `$29` Verified Margin Pack (`/api/creem/checkout?sku=pack`) & `$39` TradeTwin Supplier Pack (`/api/creem/checkout?sku=tradetwin`).

### E5 · `baipiaoji.com` (Bilingual Verified AI Free-Tier & Quota Directory)
- **Intended Buyer (ICP)**:
  1. **Developers / Builders (`187u/28d` denoised search/AI readers on `/c/api`, `/tools/*`, `/en/video-quota-planner`)**: Compare free LLM/video API quotas and click verified `/go/*` outbound offers.
  2. **Genuine Indie SaaS Founders (`~3–5/wk` GA4-verified human `/submit` visitors — `CASE-BOT-005`)**: 2026-12-26 forensic D1 audit proved 80–90% of raw logged-in `/submit` submissions came from LLM Browser Agents (`@agentmail.to`, `@mail.grokbot.com`, `@546899.xyz`, `maker_<slug>_<4hex>`, `listings+baipiaoji@`, `email_verified=0`, `>=3`-domain farms). Never spend CRO compute tweaking `/submit` UI while GA4 `/submit` humans `< 15/7d`.
- **Self-Built / Open-Source Growth & DR Flywheel**:
  1. **Passive Anti-Agent Post-Submit Dual Gate (`RATCHET-072..073`)**: Automated submitters are tagged `ai_agent_delegate` (zero GA4/D1 funnel beacon inflation, zero Resend receipts, zero outreach). Real verified `authenticated_founder` submitters passively choose **(a) Free Verified Reciprocal Backlink Fast-Track** (`/api/verify-badge`) or **(b) Paid Instant Fast-Track** (`$29` `fasttrack29` / `$79` Sponsor via Creem).
  2. **Live Shrinkflation Leaderboard, Affiliate Wiring & Crawl-Budget Diet**: Prioritize wiring recurring SaaS/API affiliate programs on real human-visited `/go/*` & `/c/api` pages, maintain DR96 `verified-ai-free-tiers` CSV/badge mirror (`ENG_04`), root `llms.txt`/`llms-full.txt` + Dual A2A cards + `/api/mcp` observability (`ENG_01`/`ENG_02`/`ENG_03`), and `noindex, follow` on zero-impression combinatoric filler pages.
