# OPC 独立投委会暨红蓝军变现督战备忘录（2026-12-23 V33.2/V34 双节奏 10 引擎 & 反古德哈特 Cap 4 审计版）

- **关联 MOSS 宪章**：[`data/opc-moss-charter.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-moss-charter.json)（`moss-2026-12-22-dual-cadence-10engine-anti-goodhart` · `FULL_AUTONOMOUS_EXECUTION` · `DUAL_CADENCE_10_ENGINE_AI_NATIVE_GROWTH_WAR_ROOM` · 配权 `E2 30% / E1 25% / E3 20% / E4 15% / E5 10%` · 实时热加载 `f-tiger/evolutionary-furnace v0.3.0` [`b3a009c96317`]）
- **现行军令编号**：[`ic-2026-12-23-v33-2-anti-goodhart-wow-cap4-audit`](file:///home/antigravity/f-tiger/agi-site/data/opc-ic-directive.json)（`REVENUE_FIRST_CONVERSION_UNLOCK` · **严禁全局冻结** · 解除 `ic_supervisor_2200` `40.18h` SLA 逾期告警）
- **昨日 CRO 绩效评级**：**`C`**（自 `2026-12-21` 的 `C+` 下调，严格执行反橡皮图章、[`cro_blind_spot_guard`](file:///home/antigravity/f-tiger/agi-site/docs/opc-cro-ops-review.md) 与 Cap 4 保守裁决——**`P0=1` + 线上自动停发盲区，严禁打 `A`！**）
  - **已核实硬核增量（原样采纳 `ADOPT_AND_SURGICALLY_REFINE`）**：过去 24h 跨 3 仓非机器人提交 **`19` 笔（`agi-site=11` / `siteready-ai=4` / `siteready-cloud-private=4`）**，`sre_only_commit_share_pct_24h = 0.0%`，`13` 笔外部获客/变现提交，`0` 笔饥荒站内微 UI 自嗨；[`opc-cro-coo-scorecard.md`](file:///home/antigravity/f-tiger/agi-site/docs/opc-cro-coo-scorecard.md) 实测 **10/10 AI-Native 引擎全激活**（最高单引擎占比 `20.6%`、`ENG_07` 封顶 `2.0/2.0`、`7d` 含 `1` 次 1-to-N 原子发射、`11` 笔实验登记 `0` 到期）；**`65/65` RSI 棘轮全绿**（`hard=42` / `soft=23`）；**先前全部部署故障已恢复全绿**（`deploy-buysomething` `51198764899`、`deploy-getecoback` `51198764983`、`deploy-agiscorecard` `51232029137`、`deploy-baipiaoji` `51265753064`、`agi-odds` `50837118704`、`agi-indexnow` `50937108697`、`D1 TTL Prune` `51290483266`、`siteready-ai@v1.3.0` CI/OIDC/Release 及 `siteready-cloud-private` 近 15 次全绿）；D1 稳态 **`2,375,589`（`47.5% <= 50%`）**、半日节奏 **`26.6%`**；`27` 视口真机 **`P0=0 / P1=0 / P2=0`**；[`fleet-live-verify-report.json`](file:///home/antigravity/f-tiger/agi-site/data/fleet-live-verify-report.json) **`77 PASS / 1 WARN (skip-checkout) / 0 FAIL`**；`7/7` 核心收银轨 + `bpjWeb3WatchHealthy` 全绿。
  - **逐行 Diff 排除 `suspected_threshold_tampering_72h` 误报**：自动正则因修改测试文件报 `true`，但逐笔人工核验 `agi-site`、`siteready-ai` 与 `siteready-cloud-private` 全部 `[THRESHOLD!]` 提交确认为 **0 条断言放水**——`b0f47d3` 将投诉熔断 `0.3% → 0.10%` **收紧**、`ef21bdd` 将 `wrangler.jsonc` 退信熔断 `6% → 2%` **收紧**、`08ac6a0` 加固 SSRF/KV、`0b18575` 新增 `RATCHET-063..065` 与隔离夹具、`bea3280` 新增 `allow_redirects=False` 安全断言与 `3600→7200` 缓存、`3cbb359`/`82caa8b` 更新哈希/版本 pin、`siteready-ai` `8bd60eb`/`674ed56`/`6f18d95` 纯新增测试。
  - **扣减至 `C` 的五项程序化铁证**：
    1. **🚨 P0 流量严重收缩（`CRO_FLEET_WOW_SEVERE_CONTRACTION`）**：[`docs/opc-ga4-truth.md`](file:///home/antigravity/f-tiger/agi-site/docs/opc-ga4-truth.md)（`2026-12-23T06:25:09Z`，**`2.6h` 新鲜有效**）实测舰队 7d 外部互动会话从 **`55 → 39`（`-29.1% WoW`）**，其中 `E5 -37.5%`、`F0 -64.3%`；昨日 `D-1` 仅 `11u / 7 engaged`。
    2. **🚨 红军刺破 Cap 4 遥测盲区（纸面 `0.0%` vs 线上自动停发）**：[`data/opc-cro-coo-scorecard.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-cro-coo-scorecard.json) 报告 `m_reputation=1.0`、`complaint=0.0%`、`bounce=0.0%`、`outbound_auto_paused=false`（`opc-ic-audit-input.json` 亦报 `hard_bounce_rate_pct=0.0`），但 MOSS `2026-12-22 23:00Z` 实测线上 `DB_EU.gtm_autonomy_state` **`system_paused=1`（14d 投诉 `1/147=0.68% >= 0.10%`、50 封滚动退信 `1/50=2.0%`）**，且 [`data/cmo-monitor/latest.json`](file:///home/antigravity/f-tiger/agi-site/data/cmo-monitor/latest.json)（`2026-12-23T05:52Z`）实测 **`outreach.circuitBreakerTripped=true`（`pilot_990_v2_fasttrack` 30 封 `0` `email_s30` 转化已停发）**！计分卡未接线真实停发态，构成重大漏报盲区。
    3. **10 引擎计分卡原始分偏低（`55.5/100` `C-`）**：`kpi_miss_streak_days=2`，触发 **`OFFER_OR_CHANNEL_PIVOT_REQUIRED`**（`E3`/`E4` 滞留 `SEVERE_TRAFFIC_FAMINE` `>=14d`，虽已登记 `is_pivot_experiment=true` 免除硬封顶 `C+`，但结果分仍为 `C-`）。
    4. **Vending-Bench 2 实收仍 `$0.00`**：Creem 4 分区 `$0.00`（剥离 `1` 笔 `$0` 测试单），DE `€30.83` Indirect / `0` Direct（`/dp/` 点击占比 `4/16 = 25.0%`），US `0/3` 单（`0` 点击），BPJ 提交后 CTR `0.0%`（`0/152`，`badgeVerifiedCount=0`，`0/700` 联盟直链）。
    5. **工作流与交付残缺**：`fleet-heartbeat.yml` **连续第 2 次失败**（`51095778306` step 27，`fleet-d1-budget.json` 陈旧 `17.6h`）；`daily_ecoback_short.yml`（`51179155231` step 9 `test_topic_diversity.py`——已在 `0b18575` 修复，待 `17:00 UTC` 定时验证，**严禁偏峰手动触发**）；E4 `f-tiger/us-china-hts-section-301-dataset`（`e02ca07`）仍缺写权限令牌未推；E3 `shopping-growth.js` 漏计 `SHOPPING_BRAND_PATHS`/`/series/*` 且 `llms.txt` 缺 `series-matrix`。

---

## 一、GA4-First 每日 `v2` 页面级深度运营前置核查 & `21:00` 剧本纠偏

- **数据新鲜度与去噪**：[`docs/opc-ga4-truth.md`](file:///home/antigravity/f-tiger/agi-site/docs/opc-ga4-truth.md) 生成于 `2026-12-23T06:25:09Z`（`schema=v2`、`2.6h <= 18h` 达标；已剔除 `Direct+Windows+1920x1080` 残余机器人 **`564` 名/28d**；当前 shell `GA4_SERVICE_ACCOUNT_JSON` 报 `google_readonly_credentials_missing_or_invalid`，沿用 watchdog 新鲜缓存）。
- **四问实盘对账**：
  1. **昨日（`D-1` `12-22`）与 `7d` 波动**：`D-1 = 11` 外部用户（`7` engaged；`E1=4u/3eng`、`E5=3u/2eng`、`E2=2u/0eng`、`F0=2u/2eng`、`E3/E4=0u`）；7d 互动会话 **`39` vs `55`（`-29.1% WoW`）**。
  2. **7d 冒头着陆 URL × 来源**：`E2 /`（`9u`）& `/eu-battery`（`4u, 2 actions`）；`E5 /`（`5u` `cn.bing/bing/doubao`）、`/c/api`（`2u, 114s, 5 actions`）& `/tools/google-flow`（`2u, 8s cn.bing`）；`E3 /brands/smiski`（`5u, 14.1s Google/Yahoo`）& `/series`（`2u, 11.0s Google`）；`E1 /guide/was-bedeutet-btu.html`（`2u, 354.0s Bing`）& `/go.html`（`2u YouTube`）；`E4 /`（`2u, 229.6s ChatGPT`）；`F0 /aschenbrenner-q3-2026-letter`（`2u, 78.9s`）& `/how-close-is-agi`（`2u, 30.2s, 1 action`）。
  3. **高停留零点击漏损 URL（明日精确主刀）**：`E1 /guide/was-bedeutet-btu.html`（`6u, 354.0s`）、`E4 /`（`7u, 229.6s ChatGPT`）、`F0 /aschenbrenner-q3-2026-letter`（`7u, 78.9s`）、`F0 /situational-awareness-predictions`（`5u, 50.6s`）、`F0 /how-fast-is-ai-improving`（`4u, 59.2s`）、`E5 /tools/consensus`（`4u, 49.2s cn.bing`）、`E1 /en/guide/portable-ac-leaking-water.html`（`4u, 49.0s`）、`E1 /guide/heizung-20-qm.html`（`2u, 93.0s`）、`E1 /guide/heizluefter-stromverbrauch.html`（`2u, 71.5s`）。
  4. **移动/桌面断层**：`E1`（移动占比 `31.1%`、`WARN_DROP`）与 `E5`（`43.7%`、`WARN_DROP`）。
- **对 `21:00` Rainmaker（`rainmaker-v30-2026-12-22`）的驳回与补盲**：仍绑定旧军令 `ic-2026-12-21-v33-2-famine-ratchet-regression-guard`，未披露 `DB_EU` `0.68%` 投诉停发、未披露 BPJ `pilot_990_v2_fasttrack` 熔断、未点名 `fleet-heartbeat.yml` 连续第 2 次 step-27 失败及 Cap 4 计分卡盲区。

---

## 二、五引擎红蓝军对抗检验（`v0.3.0` + `STAGE 0/1/2` + 今日到期赌注预判）

| 引擎（权重 · 饥荒态 / `B_eff` · 阶段 · 期望月收） | 红军实盘穿透 | 蓝军明日强制军令（禁饥荒微 UI 自嗨） |
| :--- | :--- | :--- |
| **E2 · `siteready.agiscorecard.com`（30% · `SEVERE_TRAFFIC_FAMINE` `9.0/15.0` · `STAGE_1` · `$31.91/mo`）** | 无 Cookie GA4 `569305475` 7d `21u`（`+50% WoW`）、`sr_audit_viewed=18`、`sr_audit_engaged=5`、`sr_pricing_cta_clicked=1`，但 **Creem `$0.00`**；`DB_EU` **自动停发中**（`0.68%` 投诉）；MCP 7d `1,763/1,948`（`90.5%`）为握手爬虫泡沫，仅 `53` 次真实工具调用。`v1.3.0`（`a65045f`）CI/OIDC 全绿。 | **Top-1 `PAIN-FAMINE-E2-DR96-GITHUB-OSS-AND-GSC-UNBLOCK-001`**：**严禁重启 `DB_EU` 冷邮**；靠 DR96 GitHub OSS / Action / n8n / `/vs/profound` / 273 站数据集破 GSC `1/44`；同步在 `F0` 5 篇高停留深度文（`7u/78.9s` 等）补齐 SiteReady BOFU 桥遏制 `F0 -64.3% WoW`。 |
| **E1 · `getecoback.com`（25% · `MODERATE_TRAFFIC_DEFICIT` `27.0/15.0` · `STAGE_2` · `$0.54/mo`）** | D-1 回暖 `4u/3eng`，但 28d `-31.5% MoM`；`/dp/` 点击占比 **`4/16 = 25.0%`**（`<50%` 警戒）；13 条在播 Shorts / `2,276` 观看（冠军 `yGdM8JrY268` `628` 次），最新 `wTujRV1e52A` `/go.html` 齐全、`casefold_ok=true`；`daily_ecoback_short.yml` 昨日失败已于 `0b18575` 修复。 | 精修 4 篇高停留 0 点击 URL（`was-bedeutet-btu.html` `354s`、`portable-ac-leaking-water.html` `49s`、`heizung-20-qm.html` `93s`、`heizluefter-stromverbrauch.html` `71.5s`）首屏 `/dp/` 与移动折叠卡（修 `31.1%` 移动断层，推 `/dp/` `25%→50%+`）；严守 `fenster-beschlagen-aussen` 零卖货与 `17:00 UTC` 档期。 |
| **E3 · `thedollscout.com`（20% · `SEVERE_TRAFFIC_FAMINE` `11.5/15.0` · `STAGE_2` · `#1 Google Org 34u +150% MoM`）** | 外部 `45u`（`+150% MoM`）、7d `11u`（`+57% WoW`）、Google Org `34u`（`/brands/smiski` `5u`、`/series` `2u`）；但 **`0` 点击、`0/3` 单**。`dollscout-events` 已压至 **`103,104`（`-80.2% <= 220k`）**；暴露 `shopping-growth.js` 与 `llms.txt` 统计缺口。 | 修 `shopping-growth.js`（补 `SHOPPING_BRAND_PATHS` & `/series/*`）与 `llms.txt`（`series-matrix`），保持冒头页首屏 US `/dp/` 可见（禁微 UI 杂活）；**禁对 `tds-aggregate-cache-d1-1223` 早停止损（实为达标赢家！）**。 |
| **E4 · `source.agiscorecard.com`（15% · `SEVERE_TRAFFIC_FAMINE` `4.0/15.0` · `STAGE_1` · `$4.29/mo`）** | `deploy-buysomething`（`51198764899`）已转绿；`card_checkout_ok=true`、`sample-2026-W51.csv` `0.0d`；但 **`/` 承接 `7u` ChatGPT `229.6s` 却 `0` 动作**，`$0.00`；公共数据集仓 `us-china-hts-section-301-dataset`（`e02ca07`）缺令牌未推。 | 令牌就绪后即推送公开 CC-BY-4.0 行（**严禁混入付费 JSON**）；针对 `/` ChatGPT 采购访客消解零动作断点并推 Bing/ChatGPT IndexNow 直连 Creem `$29/$39` 信用卡结账。 |
| **E5 · `baipiaoji.com`（10% · `TRAFFIC_HEALTHY_SCALE` `62.5/15.0` · `STAGE_2` · `$0.79/mo`）** | **7d 互动 `-37.5% WoW`**（28d `-11.2% MoM`）；`/submit` `152` 浏览 **`0.0%` CTR、`badgeVerifiedCount=0`**、`27` 关闭弹窗；`pilot_990_v2_fasttrack` 熔断器拦截（`30/30` 封 `0` 转化）；`baipiaoji-hits` 占全账号 D1 **`41.3%`**（`980,966` 行）。 | 修 `/tools/consensus`（`4u/49.2s`）与 `/tools/google-flow`（`2u/8s`）移动折叠漏斗（修 `43.7%` 移动断层）；转 `152/wk` 真实提交者为 `b_c > 0` SVG 徽章（零冷邮发 `/submit`）；保持 `pilot_990_v2_fasttrack` 停发直至改写报价/主题。 |

- **今日（`2026-12-23`）3 笔到期赌注诚实预审**：
  1. `tds-aggregate-cache-d1-1223`：`dollscout-events` `519,716 → 103,104`（`-80.2% <= 220k`）且整账号 `47.5% <= 50%` → **真实达标（绝不可误杀为 `EARLY_STOP_FUTILITY`！）**；
  2. `agi-owner-alerts-d1-cache-1223`：`agiscorecard-events` `625,483 → 379,241`（`-39.4%`）且整账号 `47.5% <= 50%` → 待新 `fleet-heartbeat` 落地后依阈值核销；
  3. `bpj-sr-creem-tax-inclusive-recovery-1223`：`verifiedPaidOrders=0`、`externalCheckoutStartsOk=0`、`bpjCardDraftsCreated=0` → **无真金白银转化（禁将 RSI 启发式标签误报为付费胜利）**。

---

## 三、四大真死线、评估结果集与沙箱诚实披露

1. **四大真死线**：`(a)` 零 PII & `(dpp)/layout.tsx` 零跟踪 ✅；`(b)` 22 巨头禁区、`storage_veto.txt` & `fenster-beschlagen-aussen` 零卖货（`65/65` 棘轮全绿）✅；`(c)` `7/7` 主收银轨 + `bpjWeb3WatchHealthy` 全绿、`DB_EU` 合法自动停发（`0.68%` 投诉）+ `pilot_990_v2_fasttrack` 熔断生效、零违规自动发帖/冷邮（**注：需补接 Cap 4 计分卡遥测盲区！**）⚠️；`(d)` D1 稳态 `47.5%` / 半日 `26.6%`（`<=80%`），`suspected_threshold_tampering_72h` 已逐行 Diff 证伪，**但 `fleet-heartbeat.yml` 连续 2 次失败致读数陈旧 `17.6h`** ⚠️。
2. **双锚点评测与实验闭环**：今日为周三（非周日晋升窗口），`candidates.json` 存量 `5` 条；本次归档 `ep-2026-12-23`、执行到期 `T+7` 自动判分（`0/0`，`100%` 闭环）与 40 题 CI 门禁及 [`docs/opc-eval-scorecard.md`](file:///home/antigravity/f-tiger/agi-site/docs/opc-eval-scorecard.md) 刷新。
3. **本机沙箱诚实披露**：① shell 内 `GA4_SERVICE_ACCOUNT_JSON` 报 `google_readonly_credentials_missing_or_invalid`，校验沿用 `2.6h` 新鲜 watchdog 快照；② `results-receiver.actions.githubusercontent.com` 受限无法下载 `51095778306` 日志文本，已通过 GitHub API 精确定位失败步骤（`heartbeat` step `27`、`run-daily-short` step `9`）；③ 远端容器未直跑 `--mode live` Chromium，通过 `--mode ci-read` 消费 GH Actions 最新 `27` 视口报告；④ `opc-moss-watchdog.json` 当前运行在 `embedded_v4_fallback` 而本机引导使用 `live_sibling_git:b3a009c96317`。

---

## 四、明日 `07:00` CRO 强制执行纪律（`<=20%` 清障 vs `>=80%` 止跌扩流与精确 URL 堵漏）

1. **前置清障（硬限 `<=20%`）**：① 将线上 `DB_EU.gtm_autonomy_state` 与 `cmo-monitor` `circuitBreakerTripped` 接入 [`opc_cro_coo_scorecard.py`](file:///home/antigravity/f-tiger/agi-site/tools/fleet/opc_cro_coo_scorecard.py) 与 `opc_ic_audit_pack.py`，消灭 Cap 4 纸面假绿；② 修复 `fleet-heartbeat.yml` step `27`（`51095778306`）刷新 D1 稳态并确认 `daily_ecoback_short.yml` 在 `17:00 UTC` 自动转绿；③ 诚实核销 `2026-12-23` 三笔到期赌注（`tds-aggregate-cache-d1-1223` 为赢家，禁误杀）。
2. **必交外部破局与页面级转化主刀（`>=80%`，0h 给 25 冻结子站，禁饥荒引擎微 UI 自嗨）**：按 **`E2 30%`**（DR96 OSS/Dataset 破 GSC `1/44` + 补 `F0` 高停留文章 BOFU 桥）→ **`E1 25%`**（4 篇高停留 0 点击德/英页首屏 `/dp/` & 移动折叠，推 `25%→50%+`）→ **`E3 20%`**（修 `shopping-growth.js` & `llms.txt` + 承接 Google `/brands/smiski`/`/series` 冲 `>=3` 单）→ **`E4 15%`**（推公开数据集仓 `e02ca07` + 修 `/` ChatGPT `229.6s` 零动作断点）→ **`E5 10%`**（修 `/tools/consensus` & `/tools/google-flow` 移动漏斗 + `152/wk` 真实提交者 `b_c>0` 徽章飞轮）。
