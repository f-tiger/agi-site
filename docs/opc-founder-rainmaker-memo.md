# V33.2/V34 MOSS 协同 · 五引擎脱水验钞、自动 CRO 漏损复盘与零注册分发备忘录（2026-12-19 · 21:00 Rainmaker）

> **治理对齐**：严格执行 L4 MOSS 最高自治宪章 [`data/opc-moss-charter.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-moss-charter.json)（`moss-2026-12-19-v33-2-rsi-verified-2rounds` · `FULL_AUTONOMOUS_EXECUTION` · 5 引擎算力配权 `E1 35% / E2 30% / E4 15% / E5 12% / E3 8%` · ≥70% 核心复利 + ≤30% 零注册获客探索）、看门狗 [`data/opc-moss-watchdog.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-moss-watchdog.json)（`severity: GREEN` · `drift_count: 0` · `flag_count: 0` · `ratchet_ok: true [10/10]`）、双锚点计分卡 [`docs/opc-eval-scorecard.md`](file:///home/antigravity/f-tiger/agi-site/docs/opc-eval-scorecard.md)（`pass^7 = 1.99%`、`L1 CI 40/40 = 100.0%`、Gap-to-Industry Top-1 `E2_siteready [91.0]` & Top-2 `E1_getecoback [81.9]`、赌注校准命中率 `33.78% [25/74]`）及 [`data/rsi-company/pain-ledger.json`](file:///home/antigravity/f-tiger/agi-site/data/rsi-company/pain-ledger.json)（`accepted=1`、`resolved_in_code=3`、`deferred_cooldown=1`）。

---

## 一、永久反机器人脱水基线与 5 引擎穿透验钞（Closed UTC Window）

1. **永久反机器人度量宪法 & 沙箱边界诚实披露**：
   - 永久剔除 9 类 GA4 假视口（含 `1600x1600`、`baipiaoji Direct 390x844`、`Direct Linux 1440x900`）、11 个云机房城市（含 `Quincy`）、白嫖计未登录 `/submit` 机器人池（0 封冷邮）、`email_scanner_prefetch` / `ci_or_internal_probe`（`3,034` 次 CI 探针已剔除），以及 SiteReady 非 IDE MCP 注册表爬虫（`2,008` 次外部调用中 `1,833` 次握手/list + `129` 次不支持方法 = **`91.28%` 泡沫**；`46` 次工具调用中含 `20` 次 `get_fix_pack_options`，但经核验的 IDE 客户端家族 **`0/46`**）。
   - **只读沙箱探测边界**：
     - 环境变量存在 `$GA4_SERVICE_ACCOUNT_JSON`，已运行只读 `denoised_ga4.py --output-dir /tmp/ga4_denoised --days 28`（仅写 `/tmp/`），容器缺少 Python `google-auth`（退出码 `0` / JSON `status: failure`, `error: google_auth_dependency_missing`），今晚以仓库闭合 UTC 窗实盘为准（`cmo-monitor/latest.json` `2026-12-19T05:00:29Z`、`fleet-money.json` `2026-12-18T14:33:32Z`、`data/autopilot/measure/*.json` `2026-12-19`、`sites/baipiaoji/data/reach.json` `2026-12-19`、`ecoback-shorts-metrics.json` `2026-12-19T05:33:18Z`）。
     - **多端 UX 实测边界**：本机缺少 Node `playwright` 且机房出口 `curl` 访问 5 站（`baipiaoji`/`getecoback`/`siteready`/`source`/`thedollscout`）全量命中 Cloudflare `403` 防护；因此**未覆盖破坏** `origin/main` 已通过的 `local` 审计快照（[`data/opc-customer-ux-audit.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-customer-ux-audit.json)：`2026-12-19T11:53:10Z`、`27/27` 视口、`P0=0 / P1=0 / P2=0`），并重跑干净版 [`data/opc-cro-ops-audit.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-cro-ops-audit.json)（`2026-12-19T13:03:38Z`：`P0=0 / P1=3 / INFO=2`，排除沙箱假阳性）。
     - `community_combat_desk.py --fetch-live` **实时抓取成功**：扫描 `88` 条、合格 `6` 条、`GOLDEN_6H=0`、`ACTIVE_48H=3`。
   - **25 个冻结子站**：严格锁死 **`0%`** 算力。

2. **5 大活跃引擎 + 1 权威枢纽实盘穿透（2026-12-19）**：
   - **E1 · `getecoback.com`（MOSS 35% · Eval Pull `81.9`）**：
     - PartnerNet DE（`getecoback-21`）累计实收 **`€30.83`**（`20` 件 Indirect / **`0` Direct**）；闭合 28d 点击 **`16`**（`/dp/` **`3` = `18.8%`**, `/s?k=` `13` = `81.2%`；`recent_7d=4` vs `previous_7d=2`）。
     - `measure/getecoback.json`（`2026-12-19`）：`n7` `page_view=129`（`p7=118`）、`affiliate_click=4`（`p7=1`）、`affiliate_outbound_click=2`、`amz_click:card:schmidbauer-isp-t-700-inf=2`、`popup_click=3`（`popup_view=9`）、`cold_now=32`、`feuchte_now=7`。Top 页面：`/` (`15`)、`/go.html` (`12`)、`/kategorie/heizen.html` (`4`)、`/kategorie/luftqualitaet.html` (`4`)、`/en/guide/electric-heater-40-sqm.html` (`3`)、`/eu-batteriepass-geprueft.html` (`3`)。
     - **Shorts & CRO 对齐**：最新 Short `kxvGnYZtDyE` -> `/feuchte-entfeuchtung.html`（`18 /dp/`、`0 /s?k=`）；`/go.html` 缺失路径 **`[]`**；`casefold_integrity_ok=True`；公开 Shorts 追踪 `11` 在线 / `2,010` 播放（中位 `118.0`，冠军 `yGdM8JrY268` **`627` 播放** -> `/guide/heizkosten-vergleich-rechner.html` `4 /dp/`, `0 /s?k=`）。`fenster-beschlagen-aussen.md` 正文 `0` 条 Amazon 链接（HTML 仅含全站 `<!--EB_PROFILE-->` 已存户型客户端脚本）。
     - **观察锁**：`PAIN-E1-CLICKED-GUIDE-DP-001` 已处于 **`deferred_open_bet_cooldown`**（`v33-rsi-e1-priority-dp-and-hub-bridge-0102`，`priority_dp_ratio=82.8%`、`EB_INDEX_CRAWL_BRIDGE=True`，等待 7–14d 真人点击窗）；另 `eco-luftbefeuchter-1220` **明日 `2026-12-20` 到期**需结算复盘。
   - **E2 · `siteready.agiscorecard.com`（MOSS 30% · Eval Pull `91.0` Top-1 · 电池法 `T-61d`）**：
     - 无 Cookie Consent Mode v2 边界下，Creem `siteready_core` + `siteready_eu_battery_dpp` = **`$0.00`（`0` 实付**，剔 `1` 笔 `$0` 测试单）；`siteReadyWeb7d`（`2026-12-12` 清洗后）= `0` 扫描 / `0` 结账 / `0` 解锁 / `0` 报错；GSC 基准 `1/44`。
     - **关键告警（`siteready-ai` `GTM Funnel Governance` `50447498387`, `2026-12-19T05:12Z`）**：**`system_paused=1`（`PAUSED_CIRCUIT_BREAKER`）**，外呼队列暂停（`Primed DB_EU Leads: 255 [CN_HK=96 | DE_EU=79 | live200=203]`, `QUEUED=6 | SENT=139`, Creem `$0`）；**放行前必须先做退信卫生检查（strict `<2%` / `<3%` 线，严禁冷邮 `DE_EU` 与 22 家巨头）**。
     - **6h 社区雷达已升级静默自治（`50470472793`, `2026-12-19T09:24Z`, `success`）**：`mode=AUTONOMOUS_PIPELINE_SILENT`、`telegramSent=false`（`AUTONOMOUS_PIPELINE_NO_MANUAL_HOMEWORK`，零人工回帖作业！）、`qualifiedCount=3`、自动预热 `5` 张 `/check/<domain>` 评分卡（`toast.al`、`beamfar.com`、`backpackforlaravel.com`、`richardlemon.com`、`geoseotest.com`）、`indexNowSubmittedCount=5`（HTTP `200`）、`harvested/synced=5`、`enqueuedCnHkCount=0`、`enqueuedDeEuCount=0`。
   - **E4 · `source.agiscorecard.com`（MOSS 15% · Top-1 非冷却 RSI 痛点）**：
     - Creem `buysomething` 分区 = **`$0.00`（`0` 实付）**；第 8 轨 **`buySomethingCardCheckout: true`**（`$29` Pack `prod_3B8Y0pHvBSRI0Thk0Kmcm8` + `$39` TradeTwin `prod_4ZO9peMeuljWapzBTvjLpa`）；`sample-2026-W51.csv` 年龄 **`0.0d`**。
     - `measure/buysomething.json`（`2026-12-19`）：28d `pick_open` 合计 **`15`**（`veg-chopper=5`、`led-mask=4`、`bottle-warmer/carpet-cleaner/massage-gun/pruning-set/robot-pet/spin-scrubber` 各 `1`），**`out=0`**；`PAIN-E4-MODAL-INLINE-CREEM-001` 已在代码中闭环（`resolved_in_code`），下一步聚焦 `PAIN-E4-WEEKLY-DATASET-GEO-COMPOUND-002`（`CashEVScore=69.68`）转化 ChatGPT `230.6s/269s` 外贸买家。
   - **E5 · `baipiaoji.com` + `verified-ai-free-tiers`（MOSS 12%）**：
     - Creem `baipiaoji` 分区 = **`$0.00`（`0` 实付、`0` 卡片草稿、`0` Web3 订单）**；`submissions=938`（`sTierUnsentReady=191`，**0 封冷邮发向 `/submit` 池**；旧 `pilot_990_v2_fasttrack` 熔断器保持 `30/30` 零转化暂停保护余下 `5` 位 S-Tier 创始人）。
     - 7d `submitPostViews=166`、`vendorWaitDismissals=39`、`adPageViews=3`、**`postSubmitActionCtrPct=0.0%`（`P1` 漏损 `CRO_BPJ_POST_SUBMIT_LOW_CTR`）**；`reach.json`（`2026-12-19`）`humans_referred=481`；`go_28d=91`。`PAIN-E5-SUBMIT-PROOF-AND-SEARCH-001` 已 `resolved_in_code`（勿盲目重复改文案），**当前首要阻碍是 `deploy-baipiaoji.yml` 连续失败卡死 `e21bc46` 收尾**（详见第二节）。
   - **E3 · `thedollscout.com`（MOSS 8% · `KEEPALIVE_ONLY`）**：
     - Amazon US（`ecoback0d-20`）**`0 / 3` 保号单**、28d 点击 **`0`**（`P1` `CRO_TDS_US_KEEPALIVE_ZERO_CLICKS`）；严守零功能扩张，仅调优已有 Google US 入口页 `/brands/smiski`、`/rarity`、`/collection-tracker`、`/how-blind-boxes-work`；本周 `2026-W51` 木马原帖槽位已就绪。
   - **权威枢纽 · `agiscorecard.com`**：
     - `measure/agiscorecard.json`（`2026-12-19`）：`/agi-prediction-markets` **`n7=57` (`p7=25`)**、`/zh/when-will-agi-arrive` **`n7=41` (`p7=14`)**；`PAIN-E2-PREFILL-GSC-BRIDGE-001`（`data-rsi-sr-bofu-bridge=1`）已 `resolved_in_code`。

---

## 二、自动 CRO 漏损告警与双仓 GitHub Actions 巡检（前置 `<=20%` 清障包）

> **铁律**：下列清障项合计严格控制在明日 `07:00` CRO **`<=20%` 预算内**，**严禁顶替 `>=80%` 主刀**。

1. **自动 CRO 漏损清单（`data/opc-cro-ops-audit.json` · `2026-12-19T13:03:38Z` · `P0=0 / P1=3 / INFO=2`）**：
   - **`P1` #1 · `CRO_ECO_LOW_DP_CLICK_SHARE`（`E1`）**：28d `/dp/` 点击 `3/16`（`18.8% < 50%`）。**注：受 `pain-ledger.json` 观察锁约束**（`PAIN-E1-CLICKED-GUIDE-DP-001` 处于 `deferred_open_bet_cooldown`），**勿重做已上线的 `priority_dp_ratio=82.8%` 手术**，改为盯 `eco-luftbefeuchter-1220` 到期结算与新点击窗自然爬坡。
   - **`P1` #2 · `CRO_TDS_US_KEEPALIVE_ZERO_CLICKS`（`E3`）**：`0/3` 保号单 + `0` 点击（28d），严控仅限 4 张已有 Google US 入口页 `/dp/` 曝光优化。
   - **`P1` #3 · `CRO_BPJ_POST_SUBMIT_LOW_CTR`（`E5`）**：`0/166`（`0.0% < 2.0%`）；证明卡/同义词已 `resolved_in_code`，**需先打通下方 `e21bc46` CI 绿灯收尾再观察转化**。
   - **`INFO`（非阻塞可选人类 Token）**：`TIKTOK_REFRESH_TOKEN` `invalid_grant`、`YOUTUBE_REFRESH_TOKEN` 仅 `youtube.upload` 权限（Atom RSS 已自动采集公开播放量）。
2. **8/8 支付与联盟轨道全绿**（`cmo-monitor/latest.json`）；D1 稳态 `54.0%`（`yesterday=49.6%`，`dollscout-events=190,058/d <= 220k` —— **严禁重折腾 `thedollscout` 缓存**；持续盯 `baipiaoji-hits` `48.5%` 与共享 `DB_EU` `ecoback-events`）。
3. **双仓 Workflows 精确根因定位（`siteready-ai` 全绿；`agi-site` 剩 2 条阻断 + 3 条已恢复）**：
   - **阻断 #1（最新！`Daily update & deploy` Run `50489684341` on `e21bc46`）**：`submit(config)` **已返 `HTTP 200`**（`turnstile_site_key: 0x4AAAAAAG3b4lpllV0ijCUX` + `fast_track_checkout_url: https://www.creem.io/product/prod_5wDp6TvjQW1lnPSMG8yypV` 确认上线！），但 `Self-test submit endpoint` 三条 POST 探测均返回 **`HTTP 403 {"ok":false,"code":"bot_blocked"}`** —— **精确根因**：CI 脚本使用 `UA='curl/8.0 bpj-ci-selfcheck'`，被 `submit.js` 的 `curl` UA 反爬守卫提前拦截，未能到达 `400` 非法 URL / `200` 蜜罐 / `403` Turnstile 校验分支。**修法**：在不削弱真实 `curl` 反爬的前提下，调整 CI 自测请求头/合法浏览器 UA 或签名测试通道并重跑 `[deploy]` 绿灯。
   - **阻断 #2（`agi-indexnow.yml` Run `50214366946`）**：[`data/indexnow/agi.json`](file:///home/antigravity/f-tiger/agi-site/data/indexnow/agi.json) `baseCommit` 仍为孤立 SHA `c46793105efd9e24f877ace2db58c983a1c74473`（`git cat-file` 报错）。**修法**：重置为有效 `main` 祖先提交并验证 `--check`。
   - **已恢复绿灯**：`deploy-getecoback.yml`（`12:04:24Z` `success`）、`deploy-thedollscout.yml`（`12:04:24Z` `success`）、`Publish MCP server to the official registry` & `MCP production smoke test`（`12:11:56Z` `success`）、`opc-moss-watchdog.yml`（`05:33:00Z` `success`）。
   - **绝对禁区**：严禁非 `17:00 UTC` 触发 `daily_ecoback_short.yml`。

---

## 三、次日 `07:00` CRO `>=80%` 核心赚钱与非冷却主刀（严守 `resolved_in_code` 与观察锁）

> **去重约束**：不重派 `PAIN-E4-MODAL-INLINE-CREEM-001` / `PAIN-E2-PREFILL-GSC-BRIDGE-001` / `PAIN-E5-SUBMIT-PROOF-AND-SEARCH-001`（已 `resolved_in_code`），也不重复折腾 `PAIN-E1-CLICKED-GUIDE-DP-001`（`deferred_open_bet_cooldown` 观察期）。

1. **主刀 A · `E4 BuySomething / SourceRadar`（Top-1 非冷却 RSI 痛点 `PAIN-E4-WEEKLY-DATASET-GEO-COMPOUND-002` · `CashEVScore=69.68` · `expected_14d_human_exposures=20`）**：
   - 挂载母页：`https://source.agiscorecard.com/packs` & `/sourcing-margins`（`sites/buysomething/tools/gen_idea_packs.py`）；
   - 诊断 `pick_open=15 -> out_click=0 / $0` 断点，确保每周 `sample-2026-W*.csv`（`W51` 刚刷新 `0.0d`，预备 `W52` 滚动节奏）+ `Dataset`/`Product` JSON-LD 持续新鲜，核验 `$29/$39` Creem 弹窗直跳链路与 ChatGPT `230.6s/269s` 访客承接。
   - **7–14 天验收**：`out_click >= 2` 或 `sr_checkout_started >= 1`，冲刺 `buysomething` 分区首笔 `$29/$39` 实付。
2. **主刀 B · `E2 SiteReady B2B`（Eval #1 Pull=`91.0` · 解除 `system_paused=1` 退信护栏与 GSC 突围）**：
   - 检查 `DB_EU.gtm_autonomy_state` 为什么触发 `system_paused=1`（`50447498387`），完成退信卫生清理（严守 `<2%` 退信目标、`0` 封冷邮发给 `DE_EU` 与 22 家巨头），只有在退信确认安全后方可恢复非德区 `<200` SMB 外呼；同步推进买家 HTML 页 GSC 收录突破 `1/44` 与零注册 GitHub Action/CLI（`v1.3.0`）获客杠杆。
   - **7–14 天验收**：`system_paused` 处置清晰、非德区退信 `<2%`、GSC 买家页收录 `>=4/10`、Creem 破 `$0`。
3. **协同收口（`E5 / E3` 非冷却 P1 + `E1` 到期赌注结算）**：
   - **E5（12%）**：先通过 `<=20%` 清障修好 `deploy-baipiaoji.yml` `bot_blocked` 自测让 `e21bc46` 绿灯收尾，观察新上线 Turnstile + `$29` Creem 链接下的 `postSubmitActionCtrPct`（`0.0% -> >=2.0%`）；严守 `0` 封冷邮发往 `/submit` 池；
   - **E3（8% · `KEEPALIVE_ONLY`）**：聚焦 4 张 Google US 入口页 `/dp/` 曝光，严禁新增功能，冲刺 `>=3` 单保号；
   - **E1（35% · 观察期）**：结算 `2026-12-20` 到期的 `eco-luftbefeuchter-1220` 赌注，保护 `fenster-beschlagen-aussen.md` 正文零卖货与 `storage_veto.txt`。

---

## 四、20 秒黄金窗口只读社区作战卡 & 董事长纯真人后台加分卡

1. **只读社区黄金窗口（已过滤 22 巨头 · 零自动发帖 · 详见 [`docs/opc-community-combat-card.md`](file:///home/antigravity/f-tiger/agi-site/docs/opc-community-combat-card.md)）**：
   - **#1 `ACTIVE_48H` (73pt, 18.7h ago)**: HN `50955175` *Magecart Supply Chain Attack: UserWay Accessibility Widget Compromised* → `https://siteready.agiscorecard.com/bfsg-accessibility-checker`
   - **#2 `ACTIVE_48H` (73pt, 42.2h ago)**: HN `50940584` *Magecart Supply Chain Attack: UserWay Accessibility Widget Compromised* → `https://siteready.agiscorecard.com/bfsg-accessibility-checker`
   - **#3 `ACTIVE_48H` (70pt, 34.8h ago)**: HN `50946037` *We audited 30 major websites for /llms.txt, robots.txt, and AI bot WAF blocks* → `https://siteready.agiscorecard.com/benchmarks`
   - **本周木马原帖 (`2026-W51`)**: `TheDollScout US` 盲盒隐藏款概率计算帖（`r/smiski`, `r/PopMart`, `r/Designertoys` → `/rarity`，纯人类手动发布）。
   - **`siteready-ai` 静默自治管道（零人工回帖作业）**：`community-radar-telegram.yml`（`50470472793`）已静默预热 `5` 张 `/check/<domain>` + IndexNow `200`（`0` DE_EU，`0` Telegram 人工打扰）。
2. **纯真人外部后台加分卡（非阻塞 · 零工程动作）**：
   - **Amazon.de PartnerNet（`getecoback-21`）**：完成 SEPA 与税务清单，释放已累计 **`€30.83`**；
   - **德国 Verivox / Tarifcheck 联盟后台**：免费获取 `EnWG § 20a` 换电直链（`€20–€55+/单` CPA）；
   - **Amazon Associates US（`ecoback0d-20`）**：补交 `W-8BEN` 非美税表；
   - **AI SaaS Affiliate & 可选 Token**：Runway / HeyGen / Bolt.new / Kling / Fish Audio 联盟审批；可选按需刷新 `TIKTOK_REFRESH_TOKEN` / 扩容 `YOUTUBE_REFRESH_TOKEN`（`youtube.force-ssl`）。
