# Evergreen 晚间 `21:00` 开拓院 · 五引擎脱水验钞、流量饥荒破局与 10 引擎双节奏作战剧本（2026-12-23 · `opc-rainmaker`）

> **治理对齐与热重载基线（`2026-12-23T20:01Z`）**：经 [`opc_bootstrap_latest.py`](file:///home/antigravity/f-tiger/agi-site/tools/fleet/opc_bootstrap_latest.py) 同步最新 `origin/main`：`agi-site` @ `00eaf66`、`evolutionary-furnace` `v0.3.0` @ `b3a009c96317`（`live_sibling_git`）、`siteready-ai` @ `a65045f`、`siteready-cloud-private` @ `c08e3ca`。严格对齐 [`data/opc-moss-charter.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-moss-charter.json)（`moss-2026-12-22-dual-cadence-10engine-anti-goodhart` · `FULL_AUTONOMOUS_EXECUTION` · `DUAL_CADENCE_10_ENGINE_AI_NATIVE_GROWTH_WAR_ROOM` · 配权 **`E2 30% / E1 25% / E3 20% / E4 15% / E5 10%`** · 25 冻结子站 `0%`）、最新 IC 指令 [`data/opc-ic-directive.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-ic-directive.json)（`ic-2026-12-23-v33-2-anti-goodhart-wow-cap4-audit` · `REVENUE_FIRST_CONVERSION_UNLOCK` · 上轮 CRO 评级 **`C`**）、[`.agents/product-marketing.md`](file:///home/antigravity/f-tiger/agi-site/.agents/product-marketing.md)、[`docs/opc-ga4-truth.md`](file:///home/antigravity/f-tiger/agi-site/docs/opc-ga4-truth.md)（`v2` · `2026-12-23T19:56:40Z` · **`0.1h` 新鲜有效**）、[`docs/opc-cro-coo-scorecard.md`](file:///home/antigravity/f-tiger/agi-site/docs/opc-cro-coo-scorecard.md)（`55.5/100` `C-`）、[`docs/opc-experiment-ledger.md`](file:///home/antigravity/f-tiger/agi-site/docs/opc-experiment-ledger.md)（`11` 个实验 / `0` 到期 T+7 / `100.0%` 闭环）、[`docs/opc-eval-scorecard.md`](file:///home/antigravity/f-tiger/agi-site/docs/opc-eval-scorecard.md)（`pass^7 = 0.27%` [3/7]、`40/40` L1 CI `PASS`、赌注校准命中率 `33.33% [25/75]`、样本不足 `44.67% [109/244]`）及 [`data/rsi-company/pain-ledger.json`](file:///home/antigravity/f-tiger/agi-site/data/rsi-company/pain-ledger.json)（`fleet_traffic_famine_emergency=true`：`265.0 / 1,000` 28d 外部活跃会话、`accepted=7`、`resolved_in_code=8`、`deferred_cooldown=1`）。

---

## 一、永久反机器人脱水基线与 GA4-First `v2` 每日四问对账（Closed UTC Window）

1. **永久反机器人宪法 & 门禁自检**：
   - 剥离 9 类 GA4 假视口、11 个云机房城市、`Direct + Windows + 1920x1080` 残余机器人簇（**`494` 用户/28d**：`E1:70u/0eng`、`E3:74u/1eng`、`E5:231u/64eng`、`F0:119u/4eng`）、白嫖计未登录 `/submit` 代投机器人（0 封冷邮）、`email_scanner_prefetch` / `ci_or_internal_probe`（剔除 **`2,911`** 次 CI 探针），以及 SiteReady 非 IDE MCP 爬虫（7d 外部未核验 **`2,056`** 次：`initialize:968` + `tools/list:894` = `1,862` 次泡沫 + `140` 次不支持方法 = **`90.56%` 爬虫泡沫**；`54` 次实际工具调用中 `get_fix_pack_options=15`、`audit_site_readiness=16`、`preview_llms_txt=8`、`query_agentic_hardware_catalog=8`、`generate_german_bfsg_accessibility_statement=4`、`verify_eu_battery_gs1_dpp=3`，但客户端信号为 `unknown:1852, python_runtime:126, node_runtime:68, mcp_sdk:5, browser_runtime:5` —— **已核实人类 IDE 调用 `0`**）。
   - **GA4 / UX / 棘轮自检全部实测通过**：
     - `opc_ga4_truth.py --selftest && --check-fresh --max-age-hours 18` -> **`True`（`0.1h` old, `schema=v2`, `status=success`）**（注：GHA `opc-ga4-daily-refresh.yml` `51424390847` 已于 `19:55Z` 刷新完成，未把私有 GA4 输出写入仓库）。
     - `opc_customer_ux_audit.py --selftest && --mode ci-read` -> 消费 GHA 真机 Chromium 产物（`2026-12-23T06:24:06.384Z`，`mode=live`，**`27` 视口 `P0=0 / P1=0 / P2=0`**；2 条 `INFO` 为 GHA 未挂载私有仓 `siteready-cloud-private`）。
     - [`data/fleet-live-verify-report.json`](file:///home/antigravity/f-tiger/agi-site/data/fleet-live-verify-report.json)（`2026-12-23T06:23:44Z`）-> **`PASS=77, WARN=1 (--skip-checkout), FAIL=0`**。
     - `opc_rsi_evolution.py --selftest` -> **`65/65 PASS`**（`42` hard / `23` soft，`ossification_risk=false`）。

2. **GA4-First 每日精细运营四问对账**：
   - **① 昨日（`D-1`）与近 7 天逐日异动（`daily_trend_7d`）**：昨日全舰队外部 **`10` 用户 / `2` 互动**；近 7 天外部互动会话 **`38`** vs 前 7 天 `46`（**WoW `-17.4%`**；相较 `06:25Z` 快照 `-29.1%`，系 `3bf6bf8` 加固去噪过滤器与固定 `frame.html` `page_location` 后重算，**不可误读为流量回暖**）。分引擎看：`E1` `D-1=1u/1eng`（`0.54x` 均线）、`E2` `D-1=2u`（`0.67x`，cookieless）、`E3` `D-1=0u`（`0.00x`）、`E4` `D-1=0u`（`0.00x`）、`E5` `D-1=7u/1eng`（`1.58x`，均停 `149.1s`）、`F0` `D-1=0u`（**7d 互动 `-61.5%` WoW**，`5` vs `13`）。
   - **② 近 7 天真实冒头 URL × 来源（`top_fleet_sprouting_pages_7d`）**：
     - `E2`: `/`（`9u`, imported cookieless）、`/eu-battery`（`4u`, `2` actions）；
     - `E5`: `/`（`4u`, `cn.bing`/`bing`/`doubao`）、`/submit`（`3u`, `308.7s`, `7` actions）、`/c/api`（`2u`, `114.0s`, `5` actions, `chatgpt.com`）、`/tools/google-flow`（`2u`, `8.0s`, `cn.bing`）；
     - `E3`: `/brands/smiski`（`3u`, `14.1s`, `google`/`yahoo`）、`/series`（`2u`, `11.0s`, `google`）；
     - `E1`: `/guide/was-bedeutet-btu.html`（`2u`, `354.0s`, `bing`）、`/guide/unterschied-klimaanlage-lueftungsanlage.html`（`2u`, `35.5s`, `bing`/`google`）；
     - `F0`: `/aschenbrenner-q3-2026-letter`（`2u`, `78.9s`, `ddg`/`yahoo`）、`/how-close-is-agi`（`2u`, `30.2s`, `1` action, `duckduckgo`/`ecosia`）。
   - **③ 高停留零转化漏损 URL（`>=2u & >=30s & 0 actions`）**：
     - `E1`: `/guide/was-bedeutet-btu.html`（`6u, 354.0s`）、`/en/guide/portable-ac-leaking-water.html`（`4u, 49.0s`）、`/guide/heizung-20-qm.html`（`2u, 93.0s`）、`/guide/heizluefter-stromverbrauch.html`（`2u, 71.5s`）、`/`（`2u, 63.5s` `tiktok`/`youtube`）；
     - `E4`: `/`（`7u, 229.6s` `chatgpt.com` —— 0 商业事件！）；
     - `E5`: `/tools/consensus`（`4u, 49.2s` `cn.bing`）；
     - `F0`: `/aschenbrenner-q3-2026-letter`（`7u, 78.9s`）、`/situational-awareness-predictions`（`5u, 50.6s`）、`/dario-amodei-agi-prediction`（`3u, 75.0s`）、`/how-fast-is-ai-improving`（`2u, 55.5s`）、`/cn`（`3u, 36.3s`）。
   - **④ 桌面 vs 移动端停留断层（`device_breakdown_28d`）**：
     - **`E1` `WARN_DROP`**：桌面 `42u / 40eng / 164.0s (95.2%)` vs 移动 `19u / 14eng / 58.0s (73.7%)`（移动占比 **`31.1%`**，停留仅桌面的 `35.4%`）；
     - **`E5` `WARN_DROP`**：桌面 `116u / 86eng / 71.8s (74.1%)` vs 移动 `83u / 31eng / 10.9s (37.3%)`（移动占比 **`41.1%`**，停留仅桌面的 `15.2%`）。

3. **5 大活跃变现引擎 + 1 权威枢纽验钞总表**：

   | 引擎（权重 · 饥荒分级 · 漏斗阶段） | D-1 / 7d (WoW) / 28d (MoM) | Google 自然 | 商业事件 / CMO (`2026-12-23T13:37Z`) & 实盘 | P(≥1单/30d) / 预期月 USD | 核心诊断 |
   | :--- | :---: | :---: | :--- | :---: | :--- |
   | **E2 `siteready.agiscorecard.com`**（`30%` · **`SEVERE_TRAFFIC_FAMINE` `B_eff=9.0/15`** · `STAGE_1` · *cookieless 联动 DB_EU*） | `2u` / `21u (+50%)` / `35u` | `0`（GSC `1/44` 基准） | `sr_audit_viewed:18, sr_audit_engaged:5, sr_pricing_cta_clicked:1`；Creem `$0.00`（剔 `1` 笔 `$0` 测试单）；`DB_EU.gtm_autonomy_state` 按 IC 核验 **处于投诉自愈暂停**（`1/147=0.68% >= 0.10%`） | **`19.2%` / `$31.91`**（#1 赔率） | 禁做站内微 UI；主攻 **DR 96 GitHub OSS / Action + GSC 破沙盒 + 保持 DB_EU 暂停守红线** |
   | **E1 `getecoback.com`**（`25%` · `MODERATE_TRAFFIC_DEFICIT` `B_eff=27.0/15` · `STAGE_2`） | `1u/1eng` / `13u (+18.2%)` / `61u (-27.4%)` · 均停 `131.0s` | **`2`** | `affiliate_click:8, outbound:4, popup_click:2, tool_complete:2`；PartnerNet 累计 **`€30.83`**（`20` Indirect / `0` Direct）；D1 28d `/dp/` 点击 **`4/16 = 25.0%`**（`<50%`）；全站 `/dp/` **`85.3%`**（`59` ASINs）；`13` 条存活 Shorts / `2,276` 播放（最新 `wTujRV1e52A`，冠军 `yGdM8JrY268` `628` 播放） | **`27.8%` / `$0.54`** | 堵截 `btu`/`portable-ac-leaking`/`heizung-20-qm` 零点击高停留漏损 + 移动首屏断层 + Google.de `noindex` 瘦身 |
   | **E3 `thedollscout.com`**（`20%` · **`SEVERE_TRAFFIC_FAMINE` `B_eff=11.5/15`** · `STAGE_2` · **已解除冻结**） | `0u` / `8u (0%)` / `45u (+150.0%)` | **`34`**（#1 Google 自然） | `collector_checklist_save:3, collector_odds_complete:1, fleet_account_entry:4`；D1 28d **`affiliate_click=0`**，`0/3` 保号单（`ecoback0d-20`）；`/dp/` `84.4%` (`92/109`)；**触发 14d 停滞转向警告** | **`2.0%` / `$0.02`** | 严禁零流量微 UI；扩写高意图美区系列/隐藏款表 + IndexNow + 保持 `/brands/smiski` & `/series` 首屏美区 `/dp/` |
   | **E4 `source.agiscorecard.com`**（`15%` · **`SEVERE_TRAFFIC_FAMINE` `B_eff=4.0/15`** · `STAGE_1`） | `0u` / `1u (-50%)` / `7u` (`8` engS, **`235.4s` ChatGPT**) | `0` | **GA4 商业事件 `0`**；Creem `buysomething` 分区 `$0.00`；`sample-2026-W51.csv`（`0.0d`）新鲜；`Deploy buysomething` 已恢复绿灯 (`51379648420`)；**触发 14d 停滞转向警告** | **`12.5%` / `$4.29`**（#2 赔率） | 同步公开 DR 96 `f-tiger/us-china-hts-section-301-dataset`（严禁上传付费 JSON）+ 消除 `/` 229.6s 零转化漏损 |
   | **E5 `baipiaoji.com`**（`10%` · `TRAFFIC_HEALTHY_SCALE` `B_eff=62.5/15` · `STAGE_2` · **已解除冻结**） | `7u/1eng` / `31u (-11.4%)` / `202u (-12.2%)` | `4` | `click_tool:15, tool_submit_verified:34, quota_vendor_outbound:6`；CMO 7d `submitPostViews=153, vendorCardViews=153, vendorWaitDismissals=28, adPageViews=2, badgeVerifiedCount=0, postSubmitActionCtrPct=0%`；`totalReal=986` (`sTierUnsentReady=191`)；**`pilot_990_v2_fasttrack` 熔断器触发 (`30/30 sent, 0 email_s30`)** | **`5.6%` / `$0.87`** | 解锁 `153/周` 提交者 1-Click SVG 徽章 (`b_c>0`) + 补 `/tools/consensus` & 移动首屏 `10.9s` 断层（0 封冷邮至 `/submit`） |
   | **F0 `agiscorecard.com`**（权威枢纽） | `0u` / `7u (-63.2%)` / `71u (+44.9%)` | `0` | `siteready_audit_cta_click:2, tool_use_verified:4, tool_click:3` | Feeder Only | **P1 WoW `-61.5%` 收缩**：在 5 篇高停留零点击深度文补齐 SiteReady / SourceRadar BOFU 导流桥 |

- **Creem 四分区实付核验（`2026-12-23T13:37Z`）**：`verifiedPaidOrders=0` / `verifiedNetUsd=$0.00`（`siteready_core=$0`、`siteready_eu_battery_dpp=$0`、`baipiaoji=$0`、`buysomething=$0`；剥离 `1` 笔 `$0` 测试单）；`7/7` 条核心轨道 + `bpjWeb3WatchHealthy` 全绿（`alerts=[]`）。
- **10 引擎反古德哈特计分卡（`2026-12-23T09:05Z`）**：`55.5/100`（**`C-`**，`kpi_miss_streak_days=2`、`active_engines_7d=10/10`、`max_single_engine_share_7d=20.6%`、`ENG_07_AI_VIDEO_SPOKE=2.0/2.0`、`atomized_launches_7d=1` [`launch-2026-12-22-siteready-profound-rescue-n273`]）。**重大失明告警见第二节 #1**。

---

## 二、自动 CRO 漏损、Cap 4 失明与 GitHub Actions 故障（前置 `<=20%` 清障包）

> **铁律**：Rainmaker 绝不改动业务源码；以下缺陷已核实至 Run ID 与精确 JSON 证据，由 `22:00` IC、`23:00` MOSS 与次日 `07:00` CRO 按 `<=20%` 清障配额处理，**禁止顶替 `>=80%` 外部获客主刀**。

1. **【CRITICAL · Cap 4 计分卡遥测失明未修】**：[`data/opc-cro-coo-scorecard.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-cro-coo-scorecard.json)（`09:05:19Z`）仍报 `m_reputation=1.0`、`hard_bounce_pct=0.0`、`complaint_rate_pct=0.0`、`outbound_auto_paused=false`、`active_caps=[]` —— 与实盘矛盾：① [`data/cmo-monitor/latest.json`](file:///home/antigravity/f-tiger/agi-site/data/cmo-monitor/latest.json)（`13:37Z`）明确 `outreach.circuitBreakerTripped=true`（`pilot_990_v2_fasttrack` `30/30` 零转化）；② [`data/opc-ic-directive.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-ic-directive.json) 记录 `DB_EU.gtm_autonomy_state` `system_paused=1`（14d 投诉率 `1/147 = 0.68% >= 0.10%`、rolling-50 退信 `2.0%`）。**要求**：接入真实 pause/complaint/bounce 数据源至 `opc_cro_coo_scorecard.py`。
2. **【GitHub Actions 新增与持续故障（`agi-site`）】**：
   - **`bpj-ad-watch.yml`**（**新增红灯** · `51416616070`, `2026-12-23T19:16:19Z`, Step 10 `Match on-chain payments to pending ad slots`）；
   - **`fleet-heartbeat.yml`**（**连续第 3 次失败** · `51367959330`, `2026-12-23T15:23:33Z`, Step 27；[`data/fleet-money.json`](file:///home/antigravity/f-tiger/agi-site/data/fleet-money.json) 停留在 `2026-12-22T15:28:10+00:00`；[`data/fleet-d1-budget.json`](file:///home/antigravity/f-tiger/agi-site/data/fleet-d1-budget.json) 已更新至 `15:24:13Z`：昨日 `56.4%` = `2,819,815` 行 → 今日 `15.4h` pace 降至 **`21.7%`** = `1,084,016` 行）；
   - **`daily_ecoback_short.yml`**：最新运行仍为昨日 `51179155231`（`2026-12-22T21:51:33Z`, Step 9 失败，已在 `0b18575` 修复）；**注：截至 `20:02 UTC`，今日 `17:00 UTC` 定时任务未出现在 `gh run list` 中，请排查 cron 调度（严禁非 `17:00 UTC` 手工补发！）**。
   - **已全绿 / 恢复**：`Deploy buysomething` (`51379648420`, `16:17Z`)、`deploy-getecoback` (`51376424473`)、`deploy-baipiaoji` (`51376424536`)、`opc-ga4-daily-refresh` (`51424390847`)、`opc-moss-watchdog` (`51265159380`)、`tds-indexnow` (`51347899998`)、`agi-indexnow` (`50937108697`)、`d1-ttl-archive` (`51290483266`)、`MCP smoke/registry` (`51378143809`/`51378143796`)、`siteready-ai`（`CI`/`OIDC`/`.mcpb` 全绿）、`siteready-cloud-private` 最新 10/10 全绿（含 6h 雷达 `51424938551` `19:58Z`）。冻结子站 `Deploy powerbill/gridlings/goldrush` 失败不占用活跃工时。
3. **自动 CRO 队列（[`data/opc-cro-ops-audit.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-cro-ops-audit.json) · `2026-12-23T20:01:36Z` · `P0=0 / P1=8 / P2=2`）**：
   - *注*：`P0` 由 `1` 降至 `0` 系最新去噪 GA4 `v2` 将全舰队 WoW 从 `-29.1%` 调整至 `-17.4%`（仍在收缩！），**不代表转化改善**；
   - `P1` 8 项：`CRO_ECO_LOW_DP_CLICK_SHARE`（`4/16 = 25.0%`）、`CRO_GA4_E1_HIGH_DWELL_ZERO_CLICK_URLS`、`CRO_GA4_F0_DEEP_ARTICLES_ZERO_BRIDGE_CLICKS`、`CRO_SR_GA4_ENGAGED_NO_PAID`、`CRO_TDS_US_KEEPALIVE_ZERO_CLICKS`、`CRO_BPJ_POST_SUBMIT_LOW_CTR`（`0/153`）、`CRO_GA4_WOW_CONTRACTION_F0`（`-61.5%`）、`CRO_OPS_STAGNATION_PIVOT_REQUIRED`（`E3` & `E4`）；
   - `P2` 2 项：`CRO_GA4_MOBILE_ENGAGEMENT_DROP_E1`（`31.1%`）、`CRO_GA4_MOBILE_ENGAGEMENT_DROP_E5`（`41.1%`）。
4. **到期赌注核校（`2026-12-23`）**：
   - `eco-luftbefeuchter-1220`：已在 `bet-outcomes.jsonl` 结算为 **`lost`**；
   - **`tds-aggregate-cache-d1-1223`（T-0d）**：`dollscout-events` `519,716 -> 81,132`（`-84.4% <= 220k`），今日 `15.4h` pace 仅 `~31k` 且整号 pace `21.7% <= 50%` —— **严禁按 watchdog 误标止损（`early_stop_futility_bets`），应按 `WON` 诚实结算！**
   - **`agi-owner-alerts-d1-cache-1223`（T-0d）**：`agiscorecard-events` 昨日 `606,573`（仍 `>250k`），今日 `15.4h` 读 `202,154`（pace `~315k > 250k`），需待完整 UTC 日终切分后核定；
   - **`bpj-sr-creem-tax-inclusive-recovery-1223`（T-0d）**：`$0.00` 实付 / `0` 拉起 —— **未达标（非赢单）**；
   - `eco-akku-heizluefter-1225`（T-2d）：保留观察至 `12-25`。

---

## 三、次日 `07:00` Growth-CRO `>=80%` 双节奏 10 引擎增长与成交主刀（[`pain-ledger.json`](file:///home/antigravity/f-tiger/agi-site/data/rsi-company/pain-ledger.json) · `20:01:42Z`）

> **流量饥荒战时法 + 双节奏 10 引擎纪律**：全舰队 28d 外部活跃会话 **`265.0 < 1,000`**，`E2`（`B_eff=9.0`）、`E3`（`11.5`）、`E4`（`4.0`）处于 `SEVERE_TRAFFIC_FAMINE` —— **严禁对上述 3 引擎做纯站内微 UI/CSS/低流互链**，严禁重派 `8` 项 `resolved_in_code` 已完工手术及 `1` 项冷却期赌注（`PAIN-E1-CLICKED-GUIDE-DP-001` / `v33-rsi-e1-priority-dp-and-hub-bridge-0102`），严禁纯视频单引擎凑数，所有新实验必须登记 `opc_experiment_ledger.py`（`T+1/T+3/T+7` 归因）。

| 排位 | 痛点 ID（引擎 · 权重） | IDS 流速 / CashEV | 30d 预期 Δ$ / 泊松功效 | 次日 `>=80%` 核心主刀（覆盖 `>=3` 非视频引擎） |
| :-: | :--- | :---: | :---: | :--- |
| **1** | **`PAIN-FAMINE-E2-DR96-GITHUB-OSS-AND-GSC-UNBLOCK-001`**（`E2` · `30%`） | **`133.84`** / `83.48` | **`$311.27`** / `70.95%` | 严守 `DB_EU` 投诉暂停红线（绝不冷发）；借助 `DR 96` `f-tiger/siteready-ai` `v1.3.0` Action/校验器/数据集与 `/vs/profound` 自助承接破 GSC `1/44` 并转化 `sr_audit_viewed=18` → 首单 Creem `$9.90/$29/$79/$499`；同步补齐 `F0` 高停留 5 篇深度文向 SiteReady/SourceRadar 的 BOFU 桥接 |
| **2** | **`PAIN-FAMINE-E5-BC-RECIPROCAL-FLYWHEEL-001`**（`E5` · `10%`） | **`118.38`** / `82.50` | **`$116.33`** / **`100.0%`** | 激活 `153/周` 真实 SaaS 提交者（`badgeVerifiedCount=0 -> >=3/周`）：极简 1-Click 预选 SVG 徽章复制 + `/api/verify-badge` 插队即时预览，同步 `DR 96` `verified-ai-free-tiers` + IndexNow；排查 `/tools/consensus`（`4u, 49.2s`）与移动首屏 `10.9s` 断层（零冷邮至 `/submit` 池） |
| **3** | **`PAIN-FAMINE-E1-BING-QUERY-CLONE-AND-GOOGLE-DIET-001`**（`E1` · `25%`） | **`114.90`** / `85.06` | `$4.58` / **`98.87%`** | 零曝光页 `noindex,follow` 瘦身破 Google.de `2/10` 沙盒；复刻 Bing/DDG 赢家 `[Model] Test / [X] qm` 计算表 + IndexNow；叠加 #7 **`PAIN-GA4-E1-LIVE-HIGH-DWELL-LEAK-URLS-001`**（`IDS=14.58`），在 `/guide/was-bedeutet-btu.html`（`6u, 354.0s`）、`/en/guide/portable-ac-leaking-water.html`（`4u, 49.0s`）、`/guide/heizung-20-qm.html`（`2u, 93.0s`）移动端首屏挂载 5 门已验 `/dp/` 速选卡（严守 `fenster-beschlagen-aussen` 零卖货与 `storage_veto.txt`） |
| **4** | **`PAIN-FAMINE-E4-DR96-TARIFF-DATASET-AND-INDEXNOW-001`**（`E4` · `15%`） | **`70.99`** / `83.98` | **`$38.22`** / `0.04%` | 衔接 #6 `PAIN-E4-WEEKLY-DATASET-GEO-COMPOUND-002`（`IDS=23.06`）：推动公开 `DR 96` `f-tiger/us-china-hts-section-301-dataset`（仅限 CC-BY-4.0 公开行，严禁上传付费 JSON）+ `IndexNow`，解决 `/` `7u / 229.6s` ChatGPT 零动作漏损（直达 `$29/$39` Creem 卡结账） |
| **5** | **`PAIN-FAMINE-E3-GOOGLE-ORGANIC-SERIES-EXPANSION-001`**（`E3` · `20%`） | **`58.56`** / `80.40` | `$1.59` / `5.59%` | 放大全舰队 Google 自然 #1（`34u`, `+150.0%` MoM）：扩写高意图美区系列/隐藏款概率表 + IndexNow，保持 `/brands/smiski` & `/series` 首屏美区 `ecoback0d-20` `/dp/` 卡片突破 `0/3` 保号单 |

- **本周「Ship Loudly」1-to-N 原子化发射规划（`opc_content_atomizer.py`）**：本周已计 `1` 次（`launch-2026-12-22-siteready-profound-rescue-n273`）；下一周旗舰发射槽位锁定 **`2026-W52` GetEcoBack 12 款德区空气除湿机 3 年电费 TCO 实时排行榜**（`https://getecoback.com/leaderboard/tco-entfeuchter-2026.html`，联动 `ENG_04`/`ENG_05`/`ENG_01`/`ENG_06`，8 路原生输出 + 只读社区卡，零自动发帖），并为 `E3`/`E4` 保持 `is_pivot_experiment=true` 跟踪。

---

## 四、只读社区意图消化 & 纯真人外部后台加分卡（零自动发帖 · 零人工回帖作业）

1. **只读社区雷达（[`docs/opc-community-combat-card.md`](file:///home/antigravity/f-tiger/agi-site/docs/opc-community-combat-card.md) · `2026-12-23T10:59:45Z` · 扫描 `208` / 合格 `10` / `GOLDEN_6H=3` / `ACTIVE_48H=1` · 已过滤 22 巨头）**：
   - `#1 ACTIVE_48H (82pt)` `APIs-guru/openapi-directory#5551` *Add VoltPass EU Battery Passport API* → `/eu-battery/tools/gs1-battery-qr-checker`；
   - `#2–#4 GOLDEN_6H (78/78/70pt)` 3 个 `llms.txt` / AI 读取 GitHub Issue（`awesome-ai-game-platforms#4`, `ngdpbase#2992`, `BSWebSaaS#1936`）→ `/benchmarks`；
   - `#5 WEEKLY (65pt)` HN `50955175` UserWay 无障碍组件供应链攻击 → `/bfsg-accessibility-checker`；
   - 本周木马原帖槽位（`2026-W52`）：`GetEcoBack DE` *3-Jahres-Stromkosten-Matrix für 12 Luftentfeuchter (BDEW 37 ct/kWh)*（`r/wohnen`, `r/Energiewende`, `r/heimwerken`，仅限真人审阅，严禁脚本发帖）；
   - `siteready-cloud-private` 6h 静默雷达 `51424938551`（`19:58:07Z`）已 `success`。
2. **纯真人外部后台加分卡（非阻塞 · 零工程动作）**：
   - **Amazon.de PartnerNet（`getecoback-21`）**：完成 SEPA 收款与税务核验清单，释放累计 **`€30.83`**；
   - **德国 Verivox / Tarifcheck 联盟后台**：免费注册获取 `EnWG § 20a` 换电推广直链（`€20–€55+/单` CPA）；
   - **Amazon Associates US（`ecoback0d-20`）**：在线提交 `W-8BEN` 非美税表；
   - **AI SaaS Affiliate 审批**：申请 Runway / HeyGen / Bolt.new / Kling / Fish Audio 联盟链接；
   - **可选令牌刷新**：YouTube 补 `youtube.force-ssl`；TikTok 刷新 `TIKTOK_REFRESH_TOKEN`。
