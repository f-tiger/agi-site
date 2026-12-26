# OPC Closed-Loop Experiment Attribution Ledger (`T+1 / T+3 / T+7`)

- **Generated (UTC)**: `2026-12-26T07:25:19Z`
- **Isolation Contract**: Stored strictly in `data/opc-experiment-ledger.jsonl` (zero coupling to `data/opc-eval/results/bet-outcomes.jsonl`).
- **Total Campaigns**: `28` | **Due T+7**: `0` | **Graded Due T+7**: `0` (`100.0%` closure)
- **Verdicts**: `WIN=0` · `FLAT=0` · `KILL=0` · `PENDING=28`
- **7d Velocity**: `campaigns_shipped_7d=28` · `atomized_launches_7d=3`

## Auto-Grading Rubric
- **`T+1` (24h)**: Live sanity & initial exposure snapshot.
- **`T+3` (72h)**: Early sprouting & click/action momentum.
- **`T+7` (168h)**:
  - **`WIN` -> `SCALE`**: `>= +25%` real human exposure lift vs `baseline_t0` OR `>= 1` verified conversion/badge/checkout/order/IDE-call delta.
  - **`FLAT` -> `ITERATE_ONCE`**: `0% .. +24.9%` lift with `0` verified conversion delta and `> 0` exposures.
  - **`KILL` -> `KILL_AND_PIVOT`**: `0` external human exposures OR negative regression (`< 0%`).

## Registered Campaigns

| Campaign ID | Engine | Ops Engine | Shipped (UTC) | Pivot? | Verdict | Action | Target Asset |
| :--- | :--- | :--- | :--- | :-: | :-: | :--- | :--- |
| `exp-2026-12-22-e1-tco-leaderboard-widgets` | `E1_getecoback_de_au` | `ENG_04_OSS_LEADERBOARDS` | `2026-12-22T16:46:48Z` | no | `PENDING` | `OBSERVE` | `https://getecoback.com/leaderboard/tco-entfeuchter-2026.html` |
| `exp-2026-12-22-e3-pull-odds-wish-card` | `E3_thedollscout_us` | `ENG_05_VIRAL_ARTIFACTS_BC` | `2026-12-22T16:46:48Z` | YES | `PENDING` | `OBSERVE` | `https://thedollscout.com/leaderboard/pull-odds.html` |
| `exp-2026-12-22-e4-tariff-shock-index` | `E4_buysomething_sourceradar` | `ENG_04_OSS_LEADERBOARDS` | `2026-12-22T16:46:48Z` | YES | `PENDING` | `OBSERVE` | `https://source.agiscorecard.com/tariff-shock-index.html` |
| `exp-2026-12-22-e5-bpj-badge-flywheel` | `E5_baipiaoji` | `ENG_05_VIRAL_ARTIFACTS_BC` | `2026-12-22T16:46:48Z` | YES | `PENDING` | `OBSERVE` | `https://baipiaoji.com/submit` |
| `launch-2026-12-22-siteready-profound-rescue-n273` | `E2_siteready_b2b` | `ENG_06_ATOMIZER_SHIP_LOUDLY` | `2026-12-22T17:00:00Z` | YES | `PENDING` | `OBSERVE` | `https://siteready.agiscorecard.com/vs/profound` |
| `exp-2026-12-22-e5-badge-telemetry-consensus` | `E5_baipiaoji` | `ENG_05_VIRAL_ARTIFACTS_BC` | `2026-12-22T22:27:05Z` | YES | `PENDING` | `OBSERVE` | `https://baipiaoji.com/submit` |
| `exp-2026-12-22-e2-siteready-ai-v130-release` | `E2_siteready_b2b` | `ENG_04_OSS_LEADERBOARDS` | `2026-12-22T22:27:19Z` | YES | `PENDING` | `OBSERVE` | `https://github.com/f-tiger/siteready-ai/releases/tag/v1.3.0` |
| `exp-2026-12-22-cro-e1-dedup-healed-dp-f0-narrow-ai` | `E1_getecoback_de_au` | `ENG_08_COMPETITOR_VACUUM` | `2026-12-22T23:24:00Z` | no | `PENDING` | `OBSERVE` | `https://getecoback.com/guide/schmidbauer-infrarotheizung-test.html` |
| `exp-2026-12-22-cro-e2-check-domain-telemetry-mcp-rotate` | `E2_siteready_b2b` | `ENG_02_PROTOCOL_AGENT_DIST` | `2026-12-22T23:24:00Z` | YES | `PENDING` | `OBSERVE` | `https://siteready.agiscorecard.com/check/example.com` |
| `exp-2026-12-22-cro-e3-blank-beacon-28series-seo` | `E3_thedollscout_us` | `ENG_01_SEARCH_GEO_DIET` | `2026-12-22T23:24:00Z` | YES | `PENDING` | `OBSERVE` | `https://thedollscout.com/brands/smiski` |
| `exp-2026-12-22-cro-e5-mobile-fold-gflow-drawer` | `E5_baipiaoji` | `ENG_09_MONETIZATION_LIFECYCLE` | `2026-12-22T23:24:00Z` | no | `PENDING` | `OBSERVE` | `https://baipiaoji.com/tools/google-flow` |
| `exp-2026-12-23-e1-btu-heizkosten-verified-dp` | `E1_getecoback_de_au` | `ENG_09_MONETIZATION_LIFECYCLE` | `2026-12-23T22:30:00Z` | no | `PENDING` | `OBSERVE` | `https://getecoback.com/guide/heizkosten-senken-als-mieter.html` |
| `exp-2026-12-23-e2-siteready-n8n-woo-readiness` | `E2_siteready_b2b` | `ENG_03_WORKFLOW_TEMPLATES` | `2026-12-23T22:30:00Z` | YES | `PENDING` | `OBSERVE` | `https://github.com/f-tiger/siteready-ai/blob/main/templates/n8n/woocommerce-ai-shopping-readiness-check.json` |
| `exp-2026-12-23-e4-buysomething-n8n-tariff-alert` | `E4_buysomething_sourceradar` | `ENG_03_WORKFLOW_TEMPLATES` | `2026-12-23T22:30:00Z` | YES | `PENDING` | `OBSERVE` | `https://github.com/f-tiger/agi-site/blob/main/datasets/us-china-hts-section-301/templates/n8n/sourceradar-tariff-recall-alert.json` |
| `exp-2026-12-23-e5-badge-telemetry-consensus-cn` | `E5_baipiaoji` | `ENG_05_VIRAL_ARTIFACTS_BC` | `2026-12-23T22:30:00Z` | YES | `PENDING` | `OBSERVE` | `https://baipiaoji.com/submit#statusCheck` |
| `exp-2026-12-23-cro-e2-dpp-kit-v130-n8n` | `E2_siteready_b2b` | `ENG_02_PROTOCOL_AGENT_DIST` | `2026-12-23T23:08:40Z` | YES | `PENDING` | `OBSERVE` | `https://github.com/f-tiger/shopify-woocommerce-eu-battery-dpp/pull/2` |
| `exp-2026-12-23-cro-e3-brand-series-telemetry-llms` | `E3_thedollscout_us` | `ENG_01_SEARCH_GEO_DIET` | `2026-12-23T23:12:00Z` | YES | `PENDING` | `OBSERVE` | `https://thedollscout.com/llms.txt` |
| `exp-2026-12-23-cro-e1-leak-mobile-dp-btu` | `E1_getecoback_de_au` | `ENG_09_MONETIZATION_LIFECYCLE` | `2026-12-23T23:16:00Z` | no | `PENDING` | `OBSERVE` | `https://getecoback.com/en/guide/portable-ac-leaking-water.html` |
| `exp-2026-12-23-cro-e4-hero-n8n-shock-bridge` | `E4_buysomething_sourceradar` | `ENG_03_WORKFLOW_TEMPLATES` | `2026-12-23T23:16:00Z` | YES | `PENDING` | `OBSERVE` | `https://source.agiscorecard.com/` |
| `exp-2026-12-23-cro-e5-en-gflow-mobile-tool-top` | `E5_baipiaoji` | `ENG_05_VIRAL_ARTIFACTS_BC` | `2026-12-23T23:16:00Z` | no | `PENDING` | `OBSERVE` | `https://baipiaoji.com/en/tools/google-flow` |
| `exp-2026-12-26-e1-youtube-16x9-hub-ucp-ai-ready` | `E1_getecoback_de_au` | `ENG_07_AI_VIDEO_SPOKE` | `2026-12-26T03:00:57Z` | YES | `PENDING` | `OBSERVE` | `https://getecoback.com/.well-known/ucp` |
| `exp-2026-12-26-e2-siteready-ucp-offer-dogfood-6of6` | `E2_siteready_b2b` | `ENG_02_PROTOCOL_AGENT_DIST` | `2026-12-26T03:00:57Z` | YES | `PENDING` | `OBSERVE` | `https://siteready.agiscorecard.com/.well-known/ucp` |
| `exp-2026-12-26-e3-tds-reddit-bofu-wcag-ucp-rescue` | `E3_thedollscout_us` | `ENG_06_ATOMIZER_SHIP_LOUDLY` | `2026-12-26T03:00:58Z` | YES | `PENDING` | `OBSERVE` | `https://thedollscout.com/pricing.md` |
| `exp-2026-12-26-e4-sourceradar-reddit-tariff-ucp-wcag` | `E4_buysomething_sourceradar` | `ENG_08_COMPETITOR_VACUUM` | `2026-12-26T03:00:58Z` | YES | `PENDING` | `OBSERVE` | `https://source.agiscorecard.com/.well-known/ucp` |
| `exp-2026-12-26-e1-auto-youtube-bofu-16x9-rotator` | `E1_getecoback_de_au` | `ENG_07_AI_VIDEO_SPOKE` | `2026-12-26T07:25:19Z` | YES | `PENDING` | `OBSERVE` | `https://getecoback.com/leaderboard/tco-entfeuchter-2026.html` |
| `exp-2026-12-26-e3-dr96-blindbox-odds-6domain-sync` | `E3_thedollscout_us` | `ENG_04_OSS_LEADERBOARDS` | `2026-12-26T07:25:19Z` | YES | `PENDING` | `OBSERVE` | `https://github.com/f-tiger/agi-site/tree/main/datasets/blind-box-pull-rates` |
| `exp-2026-12-26-e4-dr96-hts-dataset-auto-release` | `E4_buysomething_sourceradar` | `ENG_04_OSS_LEADERBOARDS` | `2026-12-26T07:25:19Z` | YES | `PENDING` | `OBSERVE` | `https://github.com/f-tiger/us-china-hts-section-301-dataset` |
| `exp-2026-12-26-fleet-zero-human-6domain-autopilot` | `F0_agiscorecard_feeder` | `ENG_06_ATOMIZER_SHIP_LOUDLY` | `2026-12-26T07:25:19Z` | YES | `PENDING` | `OBSERVE` | `https://agiscorecard.com/use-cases.html` |
