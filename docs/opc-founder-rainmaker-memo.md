# V34 GA4-First 晚间 `21:00` 开拓院 · 五引擎脱水验钞、自动 CRO 漏损复盘与零注册分发备忘录（2026-12-20 · `opc-rainmaker`）

> **治理对齐**：严格执行最新 `origin/main`（`agi-site` @ `ef277b1`、`siteready-ai` @ `224c3e6`）、董事长 `2026-12-20` GA4-First 指令与 [`data/opc-moss-charter.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-moss-charter.json)（`moss-2026-12-20-ga4-first-30-25-20-15-10` · `FULL_AUTONOMOUS_EXECUTION` · 配权 **`E2 30% / E1 25% / E3 20% / E4 15% / E5 10%`** · `baipiaoji.com` 与 `thedollscout.com` 冻结已废除）、[`docs/opc-ga4-truth.md`](file:///home/antigravity/f-tiger/agi-site/docs/opc-ga4-truth.md)（`2026-12-20T06:01:24Z`，`status=success`，`7.0h` 新鲜）、[`.agents/product-marketing.md`](file:///home/antigravity/f-tiger/agi-site/.agents/product-marketing.md)、[`data/opc-moss-watchdog.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-moss-watchdog.json)（`severity: YELLOW` · `FAILED_WORKFLOWS:3` · `drift_count: 0` · `flag_count: 0`）、[`docs/opc-eval-scorecard.md`](file:///home/antigravity/f-tiger/agi-site/docs/opc-eval-scorecard.md)（`pass^7 = 1.99%`、`L1 CI 40/40 = 100.0%`、Gap-to-Industry Top-1 `E2_siteready [91.0]` & Top-2 `E1_getecoback [86.8]`、赌注校准命中率 `33.78% [25/74]`、行业基准下次核校 `2027-03-18`）及 [`data/rsi-company/pain-ledger.json`](file:///home/antigravity/f-tiger/agi-site/data/rsi-company/pain-ledger.json)（`origin/main`: `accepted=1`、`resolved_in_code=8`、`deferred_cooldown=1`）。

---

## 一、永久反机器人脱水基线与 GA4-First 五引擎穿透验钞（Closed UTC Window）

1. **永久反机器人度量宪法 & 沙箱探测边界诚实披露**：
   - 永久剔除 9 类 GA4 假视口（含 `1600x1600`、`baipiaoji Direct 390x844`、`Direct Linux 1440x900`）、11 个云机房城市（含 `Quincy`）、`Direct + Windows + 1920x1080` 残余机器人簇（**`562` 用户/28d**，已从外部非 Direct 排名剔除）、白嫖计未登录 `/submit` 代投机器人（0 封冷邮）、`email_scanner_prefetch` / `ci_or_internal_probe`（`2,903` 次 CI 探针已剔除），以及 SiteReady 非 IDE MCP 爬虫（`1,905` 次外部未核验调用中 `1,739` 次握手/list + `121` 次不支持方法 = **`97.6%`** 噪声；`45` 次工具调用中 IDE 客户端家族 **`0/45`**，仅 `mcp_sdk:1`）。
   - **GA4 刷新说明**：沙箱中 `opc_ga4_truth.py --write` 返回 `google_readonly_credentials_missing_or_invalid`（未覆盖现有快照）；`--check-fresh` 验证 `data/opc-ga4-truth.json` 仍新鲜有效（`7.0h`、`status=success`、`2026-12-20T06:01:24Z`），本晚全部决策以此脱水实盘为准。
   - **多端 UX 消费（远端无头容器零外网 `--mode live`）**：消费 GitHub Actions 真机 Chromium 产出的 [`data/opc-customer-ux-audit.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-customer-ux-audit.json)（`2026-12-20T05:28:42Z`、`mode=live`、`27/27` 视口 `P0=0 / P1=0 / P2=0`）与 [`data/fleet-live-verify-report.json`](file:///home/antigravity/f-tiger/agi-site/data/fleet-live-verify-report.json)（`PASS=77, WARN=1, FAIL=0`）。`ci-read` 报出的 1 条静态 `[P1] SITEREADY_URL_STORE_MISSING` 系下文仓库拆分路径误报。
   - **25 个冻结子站**：严格锁死 **`0%`** 算力。

2. **GA4-First 实盘排名与 5 引擎 + 1 权威枢纽验钞（闭合 UTC 窗）**：

   | 引擎（MOSS 权重 · 漏斗阶段） | GA4 外部非 Direct（MoM） | Google 自然用户 | 关键商业事件 / D1 实盘 | P(≥1单/30d) / 预期月 USD | 核心诊断 |
   | :--- | :---: | :---: | :--- | :---: | :--- |
   | **E2 `siteready.agiscorecard.com`**（`30%` · `STAGE_1_TRAFFIC_STARVED` · *无 Cookie，联动 DB_EU*） | `28`（7d=`28`） | `0`（GSC `1/44` 基准） | `sr_audit_viewed:16, sr_audit_engaged:5, sr_pricing_cta_clicked:1`；Creem `$0.00`（剔 `1` 笔 `$0` 测试单）；`siteReadyWeb7d` 清洗后 `0/0/0/0` | **`17.7%` / `$29.22`**（#1 赔率） | `STATIC_ROUTE_LASTMOD`、`14d` 滚动投诉自愈、`$9.90` Tripwire、`scanned-url-store.ts` **已在 `siteready-cloud-private` 实盘存在**，勿重复建设；专注 GSC 破冰、WooCommerce 救单与 `<2%` 退信外呼 |
   | **E1 `getecoback.com`**（`25%` · `STAGE_2_CONVERSION_LEAK`） | **`68`**（**-20.9%**，互动 `61`，均停 `130.7s`，DE `42` 人 `172.2s`） | **`2`** | GA4: `affiliate_click:9, outbound:3, popup_click:2, tool_complete:2`；PartnerNet 累计 **`€30.83`**（`20` 件 Indirect / `0` Direct）；D1 28d `16` 点击（`/dp/` `3` = **`18.8%`**，`n7=4` vs `p7=1`）；`EnWG § 20a` `partnerUrl=""` | **`30.7%` / `$0.61`** | 转化率最高但 Google.de 仅 `2` 人且外部流量 `-20.9%` MoM；`PAIN-E1-CLICKED-GUIDE-DP-001` 处于 **`deferred_open_bet_cooldown`**（`priority_dp_ratio=82.8%`），**明日必须结算今日到期的 `eco-luftbefeuchter-1220`**；`fenster-beschlagen-aussen` 正文 `0` 条 Amazon 链接完好 |
   | **E3 `thedollscout.com`**（`20%` · `STAGE_2_CONVERSION_LEAK` · **已解除冻结**） | **`44`**（**+144.4%**，互动 `23` **+228.6%**，US `24` 人） | **`33`**（**占全舰队 Google 真人 80%**） | GA4: `collector_checklist_save:4, collector_odds_complete:1, fleet_account_entry:4`；**D1 28d `affiliate_click=0`**，`0/3` 保号单（`ecoback0d-20`）；`noindex` 隔离 `130` 处命中 | **`2.0%` / `$0.02`** | 最大自然增长引擎，**瓶颈在 33 个 Google 用户 → `0` 个 `/dp/` 点击**；主攻首屏 `/dp/` 卡片与点击埋点转化（`>=3` 单是 PA-API 保号底线，非天花板） |
   | **E4 `source.agiscorecard.com`**（`15%` · `STAGE_1_TRAFFIC_STARVED`） | `7`（互动 `8`，**100% ChatGPT，均停 `235.4s`**） | `0` | **GA4 商业事件为 `0`（黑洞！）**；`measure/buysomething.json` `pick_open=15`（`veg-chopper=5, led-mask=4`）**`out=0`**；Creem `$0.00`；`sample-2026-W51.csv`（`0.0d`）；`21` 个 `/hts/*.html` 页在线 | **`12.5%` / `$4.29`**（#2 赔率） | **当前 `origin/main` `pain-ledger.json` Top-1 非冷却 RSI 痛点**（`PAIN-E4-WEEKLY-DATASET-GEO-COMPOUND-002`, `CashEVScore=74.18`）；需打通 `235.4s` 停留 → `commercial_events` & `$29/$39` 结账点击 |
   | **E5 `baipiaoji.com`**（`10%` · `STAGE_2_CONVERSION_LEAK` · **已解除冻结**） | **`226`**（-8.9%，互动 `132`，**CN `174` 人占 `77%`**，US `20` 人 `171.8s`） | `5` | GA4: `click_tool:12`；**`affiliate_links_wired = 0 / 700`**；`submissions=950`（`sTierUnsentReady=191`，0 封冷邮）；7d `submitPostViews=160, vendorWaitDismissals=42, adPageViews=4, postSubmitActionCtrPct=0.0%`；Creem `$0.00` | **`0.5%` / `$0.08`** | **`deploy-baipiaoji.yml` 已恢复绿灯！** 依据 GA4 宪章停止过度押注已证伪的 `/submit` 广告付费墙（`0/265`），**先为 Top-20 海外 AI SaaS 接通联盟链接（`0/700 -> 20/700`）** |
   | **F0 `agiscorecard.com`**（权威枢纽） | **`75`**（**+38.9%**，互动 `64`：`bing=32, ddg=15, chatgpt=10`） | `0` | `siteready_audit_cta_click:2, tool_use_verified:4, tool_click:4`；`/when-will-agi-arrive` `n7=515 (p7=247)`、`/agi-prediction-markets` `n7=73 (p7=24)` | Feeder Only | 持续向 SiteReady & BaiPiaoJi 输权 |

---

## 二、仓库拆分根因取证 · 自动 CRO 漏损告警与工作流健康（前置 `<=20%` 清障包）

> **铁律**：下列清障项合计严格控制在明日 `07:00` CRO **`<=20%` 预算内**，**严禁顶替 `>=80%` 主刀**。

1. **重大根因发现：`f-tiger/siteready-ai` 与 `f-tiger/siteready-cloud-private` 仓库拆分导致 4 个本地脚本误报**：
   - `../siteready-ai`（`@ 224c3e6`）现为纯 MIT 开源单仓（`packages/core-audit`、`packages/eu-battery-dpp`、`packages/mcp-server`、Marketplace Action `v1.1.4`）；私有的 Next.js 云端主站位于 **`f-tiger/siteready-cloud-private`**（本 VM 未挂载至 `../siteready-ai`）。
   - 经只读 `gh api` 逐项核实，`siteready-cloud-private` 中以下 4 项**全部真实存在且在线**：
     1. `apps/web/src/app/sitemap.ts`（含 `STATIC_ROUTE_LASTMOD`）
     2. `apps/web/src/lib/gtm/autonomy-controller.ts`（含 `COMPLAINT_WINDOW_DAYS = 14`、`COMPLAINT_BREAKER_RATE_14D = 0.003`）
     3. `apps/web/src/app/(marketing)/eu-battery/EuBatteryCheckoutForm.tsx`（含 `$9.90` `starter` tripwire）
     4. `apps/web/src/lib/scanned-url-store.ts`（`2,496` bytes）
   - **受影响的本地校验（今晚已回滚 `data/rsi-company/pain-ledger.json` 至 `origin/main`，避免写入假 `STAGE_0_PIPE_BROKEN` 警报）**：`opc_rsi_evolution.py`（`RATCHET-024: missing target file ../siteready-ai/apps/web/src/app/sitemap.ts`）、`opc_founder_scout.py --selftest`（`rsi_ratchet_ok == False`）、`opc_customer_ux_audit.py --mode ci-read`（`[P1] SITEREADY_URL_STORE_MISSING`）、`opc_rsi_pain_miner.py`。**请 `MOSS-CEO`/`07:00` CRO 在 `<=20%` 清障内修复 `SIBLING_SITEREADY` 路径探测逻辑（兼容 `siteready-cloud-private` 或 unmounted skip）。**

2. **自动 CRO 漏损清单（[`data/opc-cro-ops-audit.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-cro-ops-audit.json) · `2026-12-20T13:01:42Z` · `P0=0 / P1=3 / P2=0 / INFO=0`）**：
   - **`P1` #1 · `CRO_ECO_LOW_DP_CLICK_SHARE`（`E1`）**：28d `/dp/` 点击 `3/16`（`18.8% < 50%`），受 `deferred_open_bet_cooldown` 观察锁约束，勿重折腾已改的 8 篇德语钱页（`priority_dp_ratio=82.8%`），聚焦结算 `eco-luftbefeuchter-1220` 与提升 Google.de 收录。
   - **`P1` #2 · `CRO_TDS_US_KEEPALIVE_ZERO_CLICKS`（`E3`）**：`0/3` 单且 28d `0` 点击（但 Google 自然用户已达 `33` 人！）。
   - **`P1` #3 · `CRO_BPJ_POST_SUBMIT_LOW_CTR`（`E5`）**：`0/160`（`0.0% < 2.0%`）；勿盲目扩投 `/submit` 广告墙，转而优先接通 Top-20 海外 SaaS 联盟链接。

3. **三仓 GitHub Actions & D1 预算健康**：
   - **已全绿恢复**：`deploy-baipiaoji.yml`（`50620307843` `success`, `11:39Z`）、`agi-indexnow.yml`（`50516175499` `success`）、`d1-ttl-archive.yml`（`50600457513` `success`）、`deploy-getecoback/buysomething/thedollscout/agiscorecard.yml`（全绿）、`opc-moss-watchdog.yml`（`50586018628` `success`）、`siteready-ai` 全绿（CI/OIDC/`.mcpb`）、`siteready-cloud-private` 最新 `CI` / `Community Intent Radar (50600332737)` / `GTM Funnel Governance (50583523710)` / `Autonomous Growth` 全绿！
   - **仅剩 2 条失败待查（`agi-site`，沙箱 `gh run view --log-failed` 受 `results-receiver.actions.githubusercontent.com` 网络隔离限制）**：
     1. `fleet-heartbeat.yml`（`50494637620`, `2026-12-19T13:44Z`）→ 导致 `fleet-money.json` 与 `fleet-d1-budget.json` 仍停在 `2026-12-19T13:44Z`（昨日 `68.2%` / 今日半日pace `63.4%`）；
     2. `daily_ecoback_short.yml`（`50534128410`, `2026-12-19T20:10Z`）→ 严禁非 `17:00 UTC` 手工补发，仅排查脚本报错；公开 Shorts 现有 `11` 在线 / `2,018` 播放（冠军 `yGdM8JrY268` `629` 播放）。
   - **8/8 支付与联盟轨道全绿**；`siteready` `outreach` 熔断器保持 `30/30` 零转化保护（BPJ）。

---

## 三、次日 `07:00` Growth-CRO `>=80%` 核心赚钱主刀（严格对齐 GA4-First `30/25/20/15/10` 配权）

> **去重与冷却约束**：不重派 8 项 `resolved_in_code` 已完工手术，不重 churn `PAIN-E1-CLICKED-GUIDE-DP-001`（`deferred_open_bet_cooldown`）；新动作均满足 `expected_14d_human_exposures >= 15`。

1. **主刀 #1 · `E4 SourceRadar / BuySomething`（`15%` · `$4.29/mo` #2 赔率 · `pain-ledger` Top-1 `PAIN-E4-WEEKLY-DATASET-GEO-COMPOUND-002` `CashEV=74.18`）**：
   - 穿透 `7` 名 ChatGPT 访客（均停 `235.4s`）**`0` GA4 商业事件 + `pick_open=15 -> out=0`** 黑洞：核验 `/packs`、21 个 `/hts/*.html` 专页与弹窗内联 `/api/creem/checkout?sku=pack|tradetwin` 埋点与点击阻力；保持 `sample-2026-W51.csv`（`0.0d`）新鲜并筹备 `W52`。
   - **7–14d 验收**：GA4 商业事件 `> 0`、`out_click >= 2` 或 `checkout_start >= 1`、冲刺首笔 `$29/$39`。
2. **主刀 #2 · `E2 SiteReady B2B`（`30%` · `$29.22/mo` #1 赔率 · Eval Pull `91.0`）**：
   - 勿重复修已在线的 `STATIC_ROUTE_LASTMOD` / `14d` 自愈 / `$9.90` Tripwire / `scanned-url-store.ts`。聚焦拉升 `DB_EU.sr_edge_funnel_events` `human_icp_buyer`（`15 -> 45/mo`）、Google GSC（`1/44 -> >=4/10` 买家页）、WooCommerce AI Shopping Rescue 漏斗与非德区 `<2%` 退信外呼（严禁 `DE_EU` 与 22 巨头）。
3. **主刀 #3 · `E3 TheDollScout US`（`20%` · **全舰队 Google 自然 #1 = `33` 人, `+144.4%` MoM** · `CRO_TDS_US_KEEPALIVE_ZERO_CLICKS`）**：
   - 冻结已废除！针对已有 `33` 名 Google 自然用户与 `collector_checklist_save:4`，排查为何 `affiliate_click=0`：强化 `/brands/smiski`、`/rarity`、`/collection-tracker`、`/series/*` 首屏已验美区 `/dp/` 卡片与点击事件上报。
   - **7–14d 验收**：美区 `/dp/` 点击 `0 -> >=8/mo`，冲刺 `>=3` 单/180d 保号底线并继续扩张。
4. **主刀 #4 · `E5 BaiPiaoJi`（`10%` · `CRO_BPJ_POST_SUBMIT_LOW_CTR`）**：
   - 停止过度打磨已证伪的 `/submit` 广告墙（`0/265`、`0/160`、0 封冷邮）；**优先接通 Top-20 海外 AI SaaS 联盟直链（填平 `0/700` 缺口）**，聚焦 `/en/video-quota-planner` 与 `/go/*` 高停留美区用户（`20` 人 `171.8s`）；跟踪 `bpj-sr-creem-tax-inclusive-recovery-1223`。
5. **主刀 #5 · `E1 GetEcoBack DE/AU`（`25%` · 赌注到期结算 + 逆转 `-20.9%` MoM）**：
   - **立即结算今日到期赌注 `eco-luftbefeuchter-1220`（`due 2026-12-20`；该页未进入 `getecoback.json` 头部，按实盘结算不再扩页除非满足 `pv>=50` 或 `affiliate_click>=5`）**；保护 `fenster-beschlagen-aussen` 正文零卖货与 `v33-rsi-e1-priority-dp-and-hub-bridge-0102` 观察期；推进 Google.de（`2 -> 15+/mo`）与澳洲盛夏 `/au/fan-running-cost.html`；同时登记 3 天内到期赌注：`agi-owner-alerts-d1-cache-1223`、`bpj-sr-creem-tax-inclusive-recovery-1223`、`tds-aggregate-cache-d1-1223`。

---

## 四、只读社区意图消化 & 纯真人外部后台加分卡（零人工回帖作业）

1. **只读社区黄金窗口存档（[`docs/opc-community-combat-card.md`](file:///home/antigravity/f-tiger/agi-site/docs/opc-community-combat-card.md) · `2026-12-20T09:45:57Z` · 扫描 `89` / 合格 `6` / `ACTIVE_48H=1`）**：
   - `#1 ACTIVE_48H (73pt, 39.5h ago)` HN `50955175` *Magecart Supply Chain Attack: UserWay Accessibility Widget Compromised* → `https://siteready.agiscorecard.com/bfsg-accessibility-checker`（已过滤 22 巨头，严禁自动发帖、严禁给董事长派手工回帖作业）。
   - 本周木马原帖槽位（`2026-W51`）：`TheDollScout US` 盲盒隐藏款概率计算（`r/smiski`, `r/PopMart`, `r/Designertoys` → `/rarity`）。
   - `siteready-cloud-private` `Community Intent Radar (6h Silent Loop)` Run `50600332737`（`08:11Z`）已静默 `success` 完成评分卡预热与 IndexNow 链路。
2. **纯真人外部后台加分卡（非阻塞 · 零工程动作）**：
   - **Amazon.de PartnerNet（`getecoback-21`）**：完成 SEPA 银行收款与税务核验，释放已累计 **`€30.83`**；
   - **德国 Verivox / Tarifcheck 联盟后台**：免费注册获取 `EnWG § 20a` 换电直链（`€20–€55+/单` CPA，当前 `partnerUrl=""`）；
   - **Amazon Associates US（`ecoback0d-20`）**：在线补交 `W-8BEN` 非美税表；
   - **AI SaaS Affiliate 审批**：申请 Runway / HeyGen / Bolt.new / Kling / Fish Audio 联盟链接（支撑 E5 `0/700 -> 20/700`）。
