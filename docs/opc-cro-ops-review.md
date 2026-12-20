# OPC 5-Engine Automated CRO Operations & Funnel Review

- **Generated (UTC)**: `2026-12-20T02:43:48Z`
- **Overall Status**: `CRITICAL_LEAK` (P0=`2`, P1=`2`, P2=`0`, Optional Token Info=`2`)
- **GitHub Actions Deep Probe**: `True`

## V34 Three-Stage Funnel Router (`FUNNEL_STAGE_GATE_V34`)

- **`E1_getecoback_de_au`**: `STAGE_0_PIPE_BROKEN`
- **`E2_siteready_b2b`**: `STAGE_1_TRAFFIC_STARVED`
- **`E4_buysomething_sourceradar`**: `STAGE_1_TRAFFIC_STARVED`
- **`E5_baipiaoji`**: `STAGE_0_PIPE_BROKEN`
- **`E3_thedollscout_us`**: `STAGE_2_CONVERSION_LEAK`

## Ranked Auto-Remediation Queue (Consumed by 21:00 Rainmaker / 22:00 IC / 07:00 Growth-CRO / MOSS)

| Sev | Engine | Owner | Leak ID | Evidence & Auto-Fix |
| :-: | :--- | :--- | :--- | :--- |
| `P0` | `E1_getecoback_de_au` | `morning_cro_0700` | `CRO_ECO_POST_SHORT_DEPLOY_FAILED` | Latest deploy-getecoback.yml run 50552424134 (workflow_dispatch) concluded failure after Short run 50534128410 **Fix:** Diagnose failing deploy-getecoback.yml gate immediately and push green fix so /go.html reflects the live Short during peak surge. |
| `P0` | `E5_baipiaoji` | `morning_cro_0700` | `CRO_BPJ_CHECKOUT_RAIL_DOWN` | CMO rail bpjDualRail990 or bpjWeb3WatchHealthy is false. **Fix:** Repair BaiPiaoJi $29/$79 Creem or Web3 payment rail and verify live. |
| `P1` | `E1_getecoback_de_au` | `morning_cro_0700` | `CRO_ECO_LOW_DP_CLICK_SHARE` | getecoback 28d direct /dp/ click share is 18.8% (3/16 clicks < 50% target). **Fix:** Audit top-clicked German pages in fleet-money.json and replace remaining /s?k= links with 5-gate verified /dp/ ASINs. |
| `P1` | `E3_thedollscout_us` | `morning_cro_0700` | `CRO_TDS_US_KEEPALIVE_ZERO_CLICKS` | TheDollScout Amazon US keepalive is 0/3 orders with 0 affiliate clicks in 28d. **Fix:** Tighten above-the-fold verified US /dp/ links strictly on existing Google US entry pages (/brands/smiski, /rarity, /collection-tracker); zero feature bloat. |
| `INFO` | `E1_getecoback_de_au` | `optional_human_token` | `TOKEN_OPT_TIKTOK_REFRESH` | Latest daily_ecoback_short.yml log reported TikTok refresh token invalid_grant. **Fix:** Optional non-blocking: refresh TIKTOK_REFRESH_TOKEN secret when convenient (MOSS/CRO do not wait). |
| `INFO` | `E1_getecoback_de_au` | `optional_human_token` | `TOKEN_OPT_YOUTUBE_FORCE_SSL` | Latest daily_ecoback_short.yml log reported upload-only YouTube scope (comment_id=null; public view counts already collected via zero-token Atom RSS). **Fix:** Optional non-blocking: add youtube.force-ssl scope to YOUTUBE_REFRESH_TOKEN only if you want auto-posted first comments or videos.update edits (MOSS/CRO do not wait). |

## 5-Engine Funnel Snapshot

- **E1 GetEcoBack (`STAGE_0_PIPE_BROKEN`)**: latest Short=`kxvGnYZtDyE` -> `https://getecoback.com/feuchte-entfeuchtung.html`; `/go.html` missing=`[]`; `casefold_ok=True`; 28d `/dp/` clicks=`3/16` (`18.8%`); public Shorts=`11` live / `2017` views (top=`yGdM8JrY268` `629` views).
- **E2 SiteReady B2B (`STAGE_1_TRAFFIC_STARVED`)**: 7d scans=`0`, checkout_starts=`0`, errors=`0`, bounce=`0.0%`, paid=`0`.
- **E4 BuySomething (`STAGE_1_TRAFFIC_STARVED`)**: `card_checkout_ok=True`, newest CSV=`sample-2026-W51.csv` (`0.0d`), paid=`0`.
- **E5 BaiPiaoJi (`STAGE_0_PIPE_BROKEN`)**: `rails_ok=False`, post-submit CTR=`0.0%` (`0/0`).
- **E3 TheDollScout US (`STAGE_2_CONVERSION_LEAK`)**: `0/3` keepalive orders, 28d clicks=`0`.
- **Multi-Viewport Customer UX (`1440px` / `375px` / `360px` App WebView)**: `checked=True`, `P0=0`, `P1=0`, `checks=27`.

