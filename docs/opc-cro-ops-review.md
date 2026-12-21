# OPC 5-Engine Automated CRO Operations & Funnel Review

- **Generated (UTC)**: `2026-12-21T23:13:39Z`
- **Overall Status**: `ACTION_NEEDED` (P0=`0`, P1=`5`, P2=`2`, Optional Token Info=`2`)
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
| `P1` | `E1_getecoback_de_au` | `morning_cro_0700` | `CRO_ECO_LOW_DP_CLICK_SHARE` | getecoback 28d direct /dp/ click share is 26.7% (4/15 clicks < 50% target). **Fix:** Audit top-clicked German pages in fleet-money.json and replace remaining /s?k= links with 5-gate verified /dp/ ASINs. |
| `P1` | `E1_getecoback_de_au` | `morning_cro_0700` | `CRO_GA4_E1_HIGH_DWELL_ZERO_CLICK_URLS` | Live GA4 v2 caught high-dwell German/EN guides with 0 commercial clicks: /guide/was-bedeutet-btu.html (5u, 423.4s), /guide/heizung-20-qm.html (2u, 93.0s), /guide/infrarotheizung-watt-rechner.html (2u, 93.0s). **Fix:** Surface intent-matched verified /dp/ quick-pick cards and mobile-visible above-fold calculator CTA on these exact trafficked guides. |
| `P1` | `E2_siteready_b2b` | `morning_cro_0700` | `CRO_GA4_F0_DEEP_ARTICLES_ZERO_BRIDGE_CLICKS` | Live GA4 v2 shows Bing/ChatGPT readers dwelling on agiscorecard deep articles with 0 BOFU bridge clicks: /aschenbrenner-q3-2026-letter (7u, 78.9s), /how-fast-is-ai-improving (7u, 44.0s), /situational-awareness-predictions (5u, 50.6s). **Fix:** Inject contextual SiteReady AI-Readiness / SourceRadar BOFU bridge card onto top trafficked agiscorecard deep articles. |
| `P1` | `E3_thedollscout_us` | `morning_cro_0700` | `CRO_TDS_US_KEEPALIVE_ZERO_CLICKS` | TheDollScout Amazon US keepalive is 0/3 orders with 0 affiliate clicks in 28d. **Fix:** Grow US collector entry traffic and keep verified US /dp/ links above the fold on Google US entry pages (/brands/smiski, /rarity, /collection-tracker); TDS is an ACTIVE engine (freeze abolished 2026-12-20). |
| `P1` | `E5_baipiaoji` | `morning_cro_0700` | `CRO_BPJ_POST_SUBMIT_LOW_CTR` | BaiPiaoJi post-submit CTR is 0.0% (0/175 views < 2.0%). **Fix:** Sharpen post-submit OAuth/Creem $29/$79 instant dofollow value proof and keep search_empty < 25%. |
| `P2` | `E1_getecoback_de_au` | `morning_cro_0700` | `CRO_GA4_MOBILE_ENGAGEMENT_DROP_E1` | GA4 v2 device split shows mobile carries 32.8% of external users on E1_getecoback_de_au but <45% of desktop average dwell. **Fix:** Audit top mobile landing URLs at 375px/360px so primary calculator/action card appears above the first mobile fold. |
| `P2` | `E5_baipiaoji` | `morning_cro_0700` | `CRO_GA4_MOBILE_ENGAGEMENT_DROP_E5` | GA4 v2 device split shows mobile carries 43.7% of external users on E5_baipiaoji but <45% of desktop average dwell. **Fix:** Audit top mobile landing URLs at 375px/360px so primary calculator/action card appears above the first mobile fold. |
| `INFO` | `E1_getecoback_de_au` | `optional_human_token` | `TOKEN_OPT_TIKTOK_REFRESH` | Latest daily_ecoback_short.yml log reported TikTok refresh token invalid_grant. **Fix:** Optional non-blocking: refresh TIKTOK_REFRESH_TOKEN secret when convenient (MOSS/CRO do not wait). |
| `INFO` | `E1_getecoback_de_au` | `optional_human_token` | `TOKEN_OPT_YOUTUBE_FORCE_SSL` | Latest daily_ecoback_short.yml log reported upload-only YouTube scope (comment_id=null; public view counts already collected via zero-token Atom RSS). **Fix:** Optional non-blocking: add youtube.force-ssl scope to YOUTUBE_REFRESH_TOKEN only if you want auto-posted first comments or videos.update edits (MOSS/CRO do not wait). |

## 5-Engine Funnel Snapshot

- **E1 GetEcoBack (`STAGE_2_CONVERSION_LEAK`)**: latest Short=`j0B88yeQnBg` -> `https://getecoback.com/guide/heizluefter-stromverbrauch.html`; `/go.html` missing=`[]`; `casefold_ok=True`; 28d `/dp/` clicks=`4/15` (`26.7%`); public Shorts=`12` live / `2164` views (top=`yGdM8JrY268` `628` views).
- **E2 SiteReady B2B (`STAGE_1_TRAFFIC_STARVED`)**: 7d scans=`0`, checkout_starts=`0`, errors=`0`, bounce=`0.0%`, paid=`0`.
- **E4 BuySomething (`STAGE_1_TRAFFIC_STARVED`)**: `card_checkout_ok=True`, newest CSV=`sample-2026-W51.csv` (`0.0d`), paid=`0`.
- **E5 BaiPiaoJi (`STAGE_2_CONVERSION_LEAK`)**: `rails_ok=True`, post-submit CTR=`0.0%` (`0/175`).
- **E3 TheDollScout US (`STAGE_2_CONVERSION_LEAK`)**: `0/3` keepalive orders, 28d clicks=`0`.
- **Multi-Viewport Customer UX (`1440px` / `375px` / `360px` App WebView)**: `checked=True`, `P0=0`, `P1=0`, `checks=27`.

