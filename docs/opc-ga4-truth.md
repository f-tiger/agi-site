# OPC GA4-First Daily Page-Level Operator Report (4-House Mandatory Deep-Dive)

- **Generated (UTC)**: `2026-12-26T05:57:21Z` | **Schema**: `v2` | **Status**: `success`
- **Fleet Daily Pulse (Closed UTC)**: Yesterday (D-1) = **`20`** ext users (`5` engaged) | 7d Engaged = **`37`** (WoW `-9.8%` vs prev 7d `41`)
- **Residual Bot Filter**: `Direct + Windows + 1920x1080` cluster = `485` users/28d (stripped from primary external decisions — `E1:66u/0eng`, `E3:73u/1eng`, `E5:230u/63eng`, `F0:116u/4eng`).

## 1. Executive Engine Pulse (D-1 Yesterday · 7d WoW · 28d MoM · Bayesian Cash EV)

| Engine | D-1 Yest (u/eng) | 7d Ext Users (WoW) | 28d Ext Users (MoM) | Ext Engaged 28d | Avg Dwell | Google Org | Commercial Events (28d) | P(>=1/30d) | E[USD/mo] |
| --- | :---: | :---: | :---: | ---: | ---: | ---: | --- | ---: | ---: |
| `E1_getecoback_de_au` | **2** / 1 | **11** (-8%) | **57** (-33.7%) | 51 | 116.2s | 2 | `affiliate_click:8, affiliate_outbound_click:4, popup_click:2, tool_complete:2` | **27.8%** | **$0.54** |
| `E2_siteready_b2b` *(cookieless)* | **9** / 0 | **32** (+46%) | **54** | 0 | 1.3s | 0 | `sr_audit_viewed:30, sr_audit_engaged:12, sr_pricing_cta_clicked:1` | **26.0%** | **$45.20** |
| `E3_thedollscout_us` | **1** / 1 | **5** (-50%) | **44** (+131.6%) | 24 | 24.9s | 32 | `collector_checklist_save:3, collector_odds_complete:1, fleet_account_entry:4` | **2.0%** | **$0.02** |
| `E4_buysomething_sourceradar` | **0** / 0 | **1** (+0%) | **7** | 8 | 235.4s | 0 | `none` | **12.5%** | **$4.29** |
| `E5_baipiaoji` | **5** / 1 | **25** (-17%) | **187** (-18.3%) | 106 | 43.1s | 4 | `click_tool:15, tool_submit_verified:49, quota_vendor_outbound:6` | **8.0%** | **$1.25** |
| `F0_agiscorecard_feeder` | **3** / 2 | **11** (-42%) | **68** (+25.9%) | 58 | 76.4s | 0 | `siteready_audit_cta_click:2, tool_use_verified:4, tool_click:3` | **0.0%** | **$0.00** |

## 2. 7-Day Day-by-Day External User Pulse (`D-7 -> D-1` Anomaly Check)

| Engine | Daily External Users (`Date:Users`) | 7d Total | D-1 vs 7d Avg | Mobile Share | Mobile Gap? |
| --- | --- | ---: | ---: | ---: | :---: |
| `E1_getecoback_de_au` | `12-19:2` · `12-20:2` · `12-22:4` · `12-23:1` · `12-24:3` · `12-25:2` | 11 | `1.27x` | 28.1% | `OK` |
| `E2_siteready_b2b` | `12-19:6` · `12-20:3` · `12-21:2` · `12-22:2` · `12-23:4` · `12-24:6` · `12-25:9` | 32 | `1.97x` | 0.0% | `OK` |
| `E3_thedollscout_us` | `12-19:1` · `12-20:2` · `12-21:1` · `12-24:0` · `12-25:1` | 5 | `1.41x` | 55.6% | `OK` |
| `E4_buysomething_sourceradar` | `12-19:1` | 1 | `0.00x` | 57.1% | `OK` |
| `E5_baipiaoji` | `12-19:3` · `12-20:3` · `12-21:6` · `12-22:2` · `12-23:4` · `12-24:2` · `12-25:5` | 25 | `1.40x` | 42.2% | `WARN_DROP` |
| `F0_agiscorecard_feeder` | `12-20:1` · `12-21:2` · `12-22:2` · `12-24:3` · `12-25:3` | 11 | `1.91x` | 29.4% | `OK` |

## 3. Top Sprouting External Landing URLs (Last 7d — Clone Query Clusters & Push IndexNow)

| Engine | Sanitized `pagePath` | 7d Users | 28d Users | Avg Dwell | Top 7d Acquisition Source | 28d Commercial Actions |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| `E2_siteready_b2b` | `/` | **10** | 19 | 0.0s | `(unassigned imported) / (unassigned imported) (10u)` | 0 |
| `E2_siteready_b2b` | `/eu-battery` | **8** | 17 | 1.8s | `(unassigned imported) / (unassigned imported) (8u)` | 5 |
| `E5_baipiaoji` | `/submit` | **3** | 3 | 33.0s | `(not set) (3u)` | 15 |
| `E5_baipiaoji` | `/` | **3** | 12 | 14.3s | `(not set) (1u), bing / organic (1u), doubao.com / referral (1u)` | 0 |
| `E2_siteready_b2b` | `/check/[domain]` | **3** | 3 | 0.0s | `(unassigned imported) / (unassigned imported) (3u)` | 0 |
| `E1_getecoback_de_au` | `/guide/was-bedeutet-btu.html` | **2** | 7 | 314.0s | `bing / organic (1u), de.search.yahoo.com / referral (1u)` | 0 |
| `E5_baipiaoji` | `/c/api` | **2** | 0 | 114.0s | `(not set) (1u), chatgpt.com / ai-assistant (1u)` | 5 |
| `F0_agiscorecard_feeder` | `/aschenbrenner-q3-2026-letter` | **2** | 8 | 70.0s | `cn.bing.com / referral (1u), duckduckgo / organic (1u)` | 0 |
| `F0_agiscorecard_feeder` | `/how-fast-is-ai-improving` | **2** | 4 | 34.2s | `bing / organic (1u), cn.bing.com / referral (1u)` | 0 |
| `E5_baipiaoji` | `/tools/marscode` | **2** | 2 | 29.0s | `cn.bing.com / referral (2u)` | 0 |
| `E2_siteready_b2b` | `/benchmarks` | **2** | 2 | 0.0s | `(unassigned imported) / (unassigned imported) (2u)` | 0 |
| `E2_siteready_b2b` | `/bfsg-accessibility-checker` | **2** | 3 | 0.0s | `(unassigned imported) / (unassigned imported) (2u)` | 0 |

## 4. High-Dwell Zero-Action Leak URLs (`>=2` Ext Users & `>=30s` Dwell With `0` Commercial Clicks)

| Engine | Leak `pagePath` | 28d Ext Users | Avg Dwell | Total Attention | Top External Sources | Required 1cm Operator Action |
| --- | --- | ---: | ---: | ---: | --- | --- |
| `E1_getecoback_de_au` | `/guide/was-bedeutet-btu.html` | **7** | **314.0s** | 2198.0s | `bing / organic (4u), de.search.yahoo.com / referral (3u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `E4_buysomething_sourceradar` | `/` | **7** | **229.6s** | 1607.0s | `chatgpt.com / ai-assistant (7u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `F0_agiscorecard_feeder` | `/aschenbrenner-q3-2026-letter` | **8** | **70.0s** | 560.0s | `bing / organic (2u), chatgpt.com / ai-assistant (2u), cn.bing.com / referral (2u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `F0_agiscorecard_feeder` | `/situational-awareness-predictions` | **5** | **50.6s** | 253.0s | `chatgpt.com / ai-assistant (3u), bing / organic (2u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `F0_agiscorecard_feeder` | `/dario-amodei-agi-prediction` | **3** | **75.0s** | 225.0s | `bing / organic (2u), duckduckgo / organic (1u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `E5_baipiaoji` | `/tools/consensus` | **4** | **49.2s** | 197.0s | `cn.bing.com / referral (4u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `E1_getecoback_de_au` | `/en/guide/portable-ac-leaking-water.html` | **3** | **59.3s** | 178.0s | `bing / organic (3u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `E1_getecoback_de_au` | `/guide/heizluefter-stromverbrauch.html` | **2** | **71.5s** | 143.0s | `de.search.yahoo.com / referral (2u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `E1_getecoback_de_au` | `/` | **2** | **69.0s** | 138.0s | `tiktok.com / referral (1u), youtube.com / referral (1u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `F0_agiscorecard_feeder` | `/how-fast-is-ai-improving` | **4** | **34.2s** | 137.0s | `bing / organic (2u), ecosia.org / organic (2u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `E1_getecoback_de_au` | `/guide/klimaanlage-40-qm.html` | **2** | **68.0s** | 136.0s | `ch.search.yahoo.com / referral (1u), duckduckgo / organic (1u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
| `F0_agiscorecard_feeder` | `/cn` | **3** | **36.3s** | 109.0s | `baipiaoji / referral (1u), chatgpt.com / ai-assistant (1u), cn.bing.com / referral (1u)` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |
