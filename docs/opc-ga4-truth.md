# OPC GA4-First Daily Page-Level Operator Report (4-House Mandatory Deep-Dive)

- **Generated (UTC)**: `2026-12-21T15:52:23Z` | **Schema**: `v2` | **Status**: `success`
- **Fleet Daily Pulse (Closed UTC)**: Yesterday (D-1) = **`11`** ext users (`6` engaged) | 7d Engaged = **`37`** (WoW `-47.9%` vs prev 7d `71`)
- **Residual Bot Filter**: `Direct + Windows + 1920x1080` cluster = `570` users/28d (stripped from primary external decisions).

## 1. Executive Engine Pulse (D-1 Yesterday · 7d WoW · 28d MoM · Bayesian Cash EV)

| Engine | D-1 Yest (u/eng) | 7d Ext Users (WoW) | 28d Ext Users (MoM) | Ext Engaged 28d | Avg Dwell | Google Org | Commercial Events (28d) | P(>=1/30d) | E[USD/mo] |
| --- | :---: | :---: | :---: | ---: | ---: | ---: | --- | ---: | ---: |
| `E1_getecoback_de_au` | **2** / 2 | **11** (-15%) | **65** (-25.3%) | 59 | 129.6s | 2 | `affiliate_click:9, affiliate_outbound_click:3, popup_click:2, tool_complete:2` | **30.7%** | **$0.61** |
| `E2_siteready_b2b` *(cookieless)* | **3** / 0 | **25** (+317%) | **31** | 0 | 0.0s | 0 | `sr_audit_viewed:17, sr_audit_engaged:5, sr_pricing_cta_clicked:1` | **18.4%** | **$30.58** |
| `E3_thedollscout_us` | **2** / 2 | **12** (+20%) | **46** (+170.6%) | 25 | 24.4s | 34 | `collector_checklist_save:4, collector_odds_complete:1, fleet_account_entry:4` | **2.0%** | **$0.02** |
| `E4_buysomething_sourceradar` | **0** / 0 | **2** (+0%) | **7** | 8 | 235.4s | 0 | `none` | **12.5%** | **$4.29** |
| `E5_baipiaoji` | **3** / 1 | **26** (-49%) | **218** (-9.9%) | 128 | 37.9s | 4 | `click_tool:12` | **0.5%** | **$0.08** |
| `F0_agiscorecard_feeder` | **1** / 1 | **15** (+7%) | **73** (+37.7%) | 63 | 80.6s | 0 | `siteready_audit_cta_click:2, tool_use_verified:4, tool_click:4` | **0.0%** | **$0.00** |

## 2. 7-Day Day-by-Day External User Pulse (`D-7 -> D-1` Anomaly Check)

| Engine | Daily External Users (`Date:Users`) | 7d Total | D-1 vs 7d Avg | Mobile Share | Mobile Gap? |
| --- | --- | ---: | ---: | ---: | :---: |
| `E1_getecoback_de_au` | `12-15:2` · `12-16:1` · `12-17:4` · `12-18:2` · `12-19:2` · `12-20:2` | 11 | `1.27x` | 33.8% | `WARN_DROP` |
| `E2_siteready_b2b` | `12-14:4` · `12-15:4` · `12-16:1` · `12-17:4` · `12-18:3` · `12-19:6` · `12-20:3` | 25 | `0.84x` | 0.0% | `OK` |
| `E3_thedollscout_us` | `12-14:1` · `12-15:1` · `12-16:3` · `12-17:1` · `12-18:3` · `12-19:1` · `12-20:2` | 12 | `1.17x` | 51.1% | `OK` |
| `E4_buysomething_sourceradar` | `12-16:1` · `12-19:1` | 2 | `0.00x` | 57.1% | `OK` |
| `E5_baipiaoji` | `12-14:3` · `12-15:5` · `12-16:2` · `12-17:7` · `12-18:3` · `12-19:3` · `12-20:3` | 26 | `0.81x` | 44.0% | `WARN_DROP` |
| `F0_agiscorecard_feeder` | `12-14:6` · `12-15:5` · `12-16:1` · `12-17:1` · `12-18:1` · `12-20:1` | 15 | `0.47x` | 27.4% | `OK` |

## 3. Top Sprouting External Landing URLs (Last 7d — Clone Query Clusters & Push IndexNow)

| Engine | Sanitized `pagePath` | 7d Users | 28d Users | Avg Dwell | Top 7d Acquisition Source | 28d Commercial Actions |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| `E2_siteready_b2b` | `/` | **12** | 14 | 0.0s | `(unassigned imported) / (unassigned imported) (12u)` | 0 |
| `E2_siteready_b2b` | `/eu-battery` | **7** | 11 | 0.0s | `(unassigned imported) / (unassigned imported) (7u)` | 2 |
| `E3_thedollscout_us` | `/brands/smiski` | **5** | 17 | 14.1s | `google / organic (4u), yahoo / organic (1u)` | 0 |
| `F0_agiscorecard_feeder` | `/` | **4** | 7 | 20.6s | `forum.effectivealtruism.org / referral (2u), chatgpt.com / ai-assistant (1u), ecosia.org / organic (1u)` | 2 |
| `E5_baipiaoji` | `/` | **4** | 8 | 14.4s | `cn.bing.com / referral (2u), bing / organic (1u), free.overme.cn / referral (1u)` | 0 |
| `F0_agiscorecard_feeder` | `/aschenbrenner-q3-2026-letter` | **3** | 7 | 78.9s | `bing / organic (1u), duckduckgo / organic (1u), yahoo / organic (1u)` | 0 |
| `E4_buysomething_sourceradar` | `/` | **2** | 7 | 229.6s | `chatgpt.com / ai-assistant (2u)` | 0 |
| `F0_agiscorecard_feeder` | `/situational-awareness-predictions` | **2** | 5 | 50.6s | `chatgpt.com / ai-assistant (2u)` | 0 |
| `F0_agiscorecard_feeder` | `/how-fast-is-ai-improving` | **2** | 7 | 44.0s | `duckduckgo / organic (1u), ecosia.org / organic (1u)` | 0 |
| `E3_thedollscout_us` | `/collection-tracker` | **2** | 4 | 19.5s | `google / organic (2u)` | 4 |
| `E3_thedollscout_us` | `/series` | **2** | 10 | 11.3s | `google / organic (2u)` | 0 |
| `E5_baipiaoji` | `/tools/google-flow` | **2** | 0 | 8.0s | `cn.bing.com / referral (2u)` | 0 |

## 4. High-Dwell Zero-Action Leak URLs (`>=2` Ext Users & `>=30s` Dwell With `0` Commercial Clicks)

| Engine | Leak `pagePath` | 28d Ext Users | Avg Dwell | Total Attention | Top External Sources | Required 1cm Operator Action |
| --- | --- | ---: | ---: | ---: | --- | --- |
| `E1_getecoback_de_au` | `/guide/was-bedeutet-btu.html` | **5** | **423.4s** | 2117.0s | `bing / organic (3u), de.search.yahoo.com / referral (2u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `E4_buysomething_sourceradar` | `/` | **7** | **229.6s** | 1607.0s | `chatgpt.com / ai-assistant (7u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `F0_agiscorecard_feeder` | `/aschenbrenner-q3-2026-letter` | **7** | **78.9s** | 552.0s | `bing / organic (2u), chatgpt.com / ai-assistant (2u), cn.bing.com / referral (1u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `F0_agiscorecard_feeder` | `/how-fast-is-ai-improving` | **7** | **44.0s** | 308.0s | `bing / organic (3u), duckduckgo / organic (2u), ecosia.org / organic (2u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `F0_agiscorecard_feeder` | `/situational-awareness-predictions` | **5** | **50.6s** | 253.0s | `chatgpt.com / ai-assistant (3u), bing / organic (2u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `F0_agiscorecard_feeder` | `/dario-amodei-agi-prediction` | **3** | **75.0s** | 225.0s | `bing / organic (2u), duckduckgo / organic (1u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `E5_baipiaoji` | `/tools/consensus` | **4** | **49.2s** | 197.0s | `cn.bing.com / referral (4u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `E1_getecoback_de_au` | `/guide/heizung-20-qm.html` | **2** | **93.0s** | 186.0s | `bing / organic (1u), de.search.yahoo.com / referral (1u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `E1_getecoback_de_au` | `/en/guide/portable-ac-leaking-water.html` | **4** | **45.2s** | 181.0s | `bing / organic (3u), yahoo / organic (1u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `E1_getecoback_de_au` | `/guide/heizluefter-stromverbrauch.html` | **2** | **71.5s** | 143.0s | `de.search.yahoo.com / referral (2u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `E1_getecoback_de_au` | `/` | **2** | **63.5s** | 127.0s | `tiktok.com / referral (1u), youtube.com / referral (1u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `F0_agiscorecard_feeder` | `/cn` | **3** | **36.3s** | 109.0s | `baipiaoji / referral (1u), chatgpt.com / ai-assistant (1u), cn.bing.com / referral (1u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
