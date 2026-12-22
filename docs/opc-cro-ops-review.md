# OPC 5-Engine Automated CRO Operations & Funnel Review

- **Generated (UTC)**: `2026-12-22T21:39:21Z`
- **Overall Status**: `CRITICAL_LEAK` (P0=`1`, P1=`9`, P2=`2`, Optional Token Info=`2`)
- **GitHub Actions Deep Probe**: `True`

## V34 Three-Stage Funnel Router (`FUNNEL_STAGE_GATE_V34`)

- **`E1_getecoback_de_au`**: `STAGE_2_CONVERSION_LEAK`
- **`E2_siteready_b2b`**: `STAGE_1_TRAFFIC_STARVED`
- **`E4_buysomething_sourceradar`**: `STAGE_1_TRAFFIC_STARVED`
- **`E5_baipiaoji`**: `STAGE_2_CONVERSION_LEAK`
- **`E3_thedollscout_us`**: `STAGE_2_CONVERSION_LEAK`

## Ranked Auto-Remediation Queue (Consumed by 21:00 Rainmaker / 22:00 IC / 07:00 Growth-CRO / MOSS)

| Sev | Engine | Owner | Leak ID | Evidence & Auto-Fix |
| :-: | :--- | :--- | :--- | :--- |
| `P0` | `FLEET_ALL_ENGINES` | `morning_cro_0700` | `CRO_FLEET_WOW_SEVERE_CONTRACTION` | GA4 v2 fleet external engaged sessions contracted -29.1% WoW (prev_7d=55). **Fix:** Execute multi-engine external acquisition breakout (DR96 leaderboard/dataset + Dual A2A/SKILL + IndexNow + Ship-Loudly drop). |
| `P1` | `E1_getecoback_de_au` | `morning_cro_0700` | `CRO_ECO_LOW_DP_CLICK_SHARE` | getecoback 28d direct /dp/ click share is 25.0% (4/16 clicks < 50% target). **Fix:** Audit top-clicked German pages in fleet-money.json and replace remaining /s?k= links with 5-gate verified /dp/ ASINs. |
| `P1` | `E1_getecoback_de_au` | `morning_cro_0700` | `CRO_GA4_E1_HIGH_DWELL_ZERO_CLICK_URLS` | Live GA4 v2 caught high-dwell German/EN guides with 0 commercial clicks: /guide/was-bedeutet-btu.html (6u, 354.0s), /en/guide/portable-ac-leaking-water.html (4u, 49.0s), /guide/heizung-20-qm.html (2u, 93.0s). **Fix:** Surface intent-matched verified /dp/ quick-pick cards and mobile-visible above-fold calculator CTA on these exact trafficked guides. |
| `P1` | `E2_siteready_b2b` | `morning_cro_0700` | `CRO_GA4_F0_DEEP_ARTICLES_ZERO_BRIDGE_CLICKS` | Live GA4 v2 shows Bing/ChatGPT readers dwelling on agiscorecard deep articles with 0 BOFU bridge clicks: /aschenbrenner-q3-2026-letter (7u, 78.9s), /situational-awareness-predictions (5u, 50.6s), /how-fast-is-ai-improving (4u, 59.2s). **Fix:** Inject contextual SiteReady AI-Readiness / SourceRadar BOFU bridge card onto top trafficked agiscorecard deep articles. |
| `P1` | `E2_siteready_b2b` | `morning_cro_0700` | `CRO_SR_GA4_ENGAGED_NO_PAID` | GA4 Property 569305475 recorded sr_audit_viewed=17, sr_audit_engaged=5, sr_pricing_cta_clicked=1 (ext_users_7d=23) with 0 verified paid orders. **Fix:** Surface /vs/profound self-serve rescue ($9.90/$29/$79/$499) and 1-click badge drawer next to live audit scorecards. |
| `P1` | `E3_thedollscout_us` | `morning_cro_0700` | `CRO_TDS_US_KEEPALIVE_ZERO_CLICKS` | TheDollScout Amazon US keepalive is 0/3 orders with 0 affiliate clicks in 28d. **Fix:** Grow US collector entry traffic and keep verified US /dp/ links above the fold on Google US entry pages (/brands/smiski, /rarity, /collection-tracker); TDS is an ACTIVE engine (freeze abolished 2026-12-20). |
| `P1` | `E5_baipiaoji` | `morning_cro_0700` | `CRO_BPJ_POST_SUBMIT_LOW_CTR` | BaiPiaoJi post-submit CTR is 0.0% (0/159 views < 2.0%). **Fix:** Sharpen post-submit OAuth/Creem $29/$79 instant dofollow value proof and keep search_empty < 25%. |
| `P1` | `E5_baipiaoji` | `morning_cro_0700` | `CRO_GA4_WOW_CONTRACTION_E5` | E5_baipiaoji external engaged sessions contracted -37.5% WoW (prev_7d=24). **Fix:** Clone top sprouting external queries, verify IndexNow/crawl-diet, and ship an off-site DR96/viral artifact drop. |
| `P1` | `F0_agiscorecard_feeder` | `morning_cro_0700` | `CRO_GA4_WOW_CONTRACTION_F0` | F0_agiscorecard_feeder external engaged sessions contracted -64.3% WoW (prev_7d=14). **Fix:** Clone top sprouting external queries, verify IndexNow/crawl-diet, and ship an off-site DR96/viral artifact drop. |
| `P1` | `FLEET_UX` | `07_cro_and_moss` | `CRO_UX_IOS_AUTO_ZOOM_INPUT_AGISCORECARD` | [mobile_web] agiscorecard.com/home_cn: 1 visible input(s) have font-size < 16px on mobile_web **Fix:** Fix the customer-visible Web/Mobile/App-WebView or cloud config defect and re-verify via `python3 tools/fleet/opc_customer_ux_audit.py --mode local/live --write --fail-on-p0`. |
| `P2` | `E1_getecoback_de_au` | `morning_cro_0700` | `CRO_GA4_MOBILE_ENGAGEMENT_DROP_E1` | GA4 v2 device split shows mobile carries 31.1% of external users on E1_getecoback_de_au but <45% of desktop average dwell. **Fix:** Audit top mobile landing URLs at 375px/360px so primary calculator/action card appears above the first mobile fold. |
| `P2` | `E5_baipiaoji` | `morning_cro_0700` | `CRO_GA4_MOBILE_ENGAGEMENT_DROP_E5` | GA4 v2 device split shows mobile carries 43.7% of external users on E5_baipiaoji but <45% of desktop average dwell. **Fix:** Audit top mobile landing URLs at 375px/360px so primary calculator/action card appears above the first mobile fold. |
| `INFO` | `E1_getecoback_de_au` | `optional_human_token` | `TOKEN_OPT_TIKTOK_REFRESH` | Latest daily_ecoback_short.yml log reported TikTok refresh token invalid_grant. **Fix:** Optional non-blocking: refresh TIKTOK_REFRESH_TOKEN secret when convenient (MOSS/CRO do not wait). |
| `INFO` | `E1_getecoback_de_au` | `optional_human_token` | `TOKEN_OPT_YOUTUBE_FORCE_SSL` | Latest daily_ecoback_short.yml log reported upload-only YouTube scope (comment_id=null; public view counts already collected via zero-token Atom RSS). **Fix:** Optional non-blocking: add youtube.force-ssl scope to YOUTUBE_REFRESH_TOKEN only if you want auto-posted first comments or videos.update edits (MOSS/CRO do not wait). |

## 5-Engine Funnel Snapshot

- **E1 GetEcoBack (`STAGE_2_CONVERSION_LEAK`)**: latest Short=`wTujRV1e52A` -> `https://getecoback.com/guide/beheizter-waeschestaender.html`; `/go.html` missing=`[]`; `casefold_ok=True`; 28d `/dp/` clicks=`4/16` (`25.0%`); public Shorts=`13` live / `2274` views (top=`yGdM8JrY268` `628` views).
- **E2 SiteReady B2B (`STAGE_1_TRAFFIC_STARVED`)**: 7d scans(fused)=`4` (D1=`0`, GA4 `569305475` audit_viewed_28d=`17`, engaged_28d=`5`, pricing_cta_28d=`1`, ext_users_7d=`23`), checkout_starts=`0`, errors=`0`, bounce=`0.0%`, paid=`0`.
- **E4 BuySomething (`STAGE_1_TRAFFIC_STARVED`)**: `card_checkout_ok=True`, newest CSV=`sample-2026-W51.csv` (`0.0d`), paid=`0`.
- **E5 BaiPiaoJi (`STAGE_2_CONVERSION_LEAK`)**: `rails_ok=True`, post-submit CTR=`0.0%` (`0/159`).
- **E3 TheDollScout US (`STAGE_2_CONVERSION_LEAK`)**: `0/3` PA-API floor orders, 28d clicks=`0`.
- **Multi-Viewport Customer UX (`1440px` / `375px` / `360px` App WebView)**: `checked=True`, `P0=0`, `P1=2`, `checks=27`.
- **10-Engine AI Ops & WoW Health**: `scorecard_checked=True`, `active_engines_7d=10`, `fleet_wow_pct=-29.1`.

