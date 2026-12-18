# V31 MOSS 协同 · 五引擎脱水验钞与零注册分发备忘录（2026-12-18 · 21:00 Rainmaker）

> **治理对齐**：严格执行 L4 MOSS 最高自治宪章 [`data/opc-moss-charter.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-moss-charter.json)（`moss-2026-12-18-v31-full-autonomy` · `FULL_AUTONOMOUS_EXECUTION` · 5 引擎算力配权 `E1 35% / E2 30% / E4 15% / E5 12% / E3 8%` · 70% 核心复利 + ≤30% 零注册获客探索）、看门狗 [`data/opc-moss-watchdog.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-moss-watchdog.json)（`severity: GREEN` · `drift_count: 0` · `flag_count: 0`）、双锚点计分卡 [`docs/opc-eval-scorecard.md`](file:///home/antigravity/f-tiger/agi-site/docs/opc-eval-scorecard.md)（`pass^7 = 1.99%`、`L1 CI 40/40 = 100.0%`、Gap-to-Industry Top-1 `E2_siteready [91.0]` & Top-2 `E1_getecoback [81.9]`）与现行投委会军令 [`data/opc-ic-directive.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-ic-directive.json)（`REVENUE_FIRST_CONVERSION_UNLOCK`）。

---

## 一、永久反机器人脱水基线与 5 引擎穿透验钞（Closed UTC Window）

1. **永久反机器人度量宪法（已剥离泡沫）**：
   - 永久剔除 9 类 GA4 假视口（含 `1600x1600`、`baipiaoji Direct 390x844`、`Direct Linux 1440x900`）、11 个云机房城市（含 `Quincy`）、白嫖计未登录 `/submit` 机器人池（0 封冷邮）、`email_scanner_prefetch` / `ci_or_internal_probe`（`3,224` 次 CI 探针已剔除），以及 SiteReady 非 IDE MCP 注册表爬虫（`2,171` 次外部调用中 `1,976` 次握手/list + `144` 次不支持方法 = **`91.02%` 泡沫**；`51` 次工具调用中含 `22` 次 `get_fix_pack_options`，但经核验的 IDE 客户端家族 **`0/51`**）。
   - **沙箱只读诊断边界诚实披露**：环境中存在 `$GA4_SERVICE_ACCOUNT_JSON`，已运行只读 `python3 tools/fleet-reporting/denoised_ga4.py --output-dir /tmp/ga4_denoised --days 28`（仅写私有 `/tmp/`），因容器 Python 未装 `google-auth` 且沙箱阻断 `analyticsdata.googleapis.com`（退出码 2：`google_auth_dependency_missing`），今晚以仓库闭合 UTC 窗实盘为准（`cmo-monitor/latest.json` `12:33:44Z`、`data/autopilot/measure/*.json` `2026-12-18`、`sites/baipiaoji/data/reach.json` `2026-12-18`、`data/fleet-traffic-sources.json` `2026-12-17`）；`community_combat_desk.py` 因沙箱 DNS 不解析 `hn.algolia.com`，已通过 `--input-json` 保留并重算今日 `10:03:29Z`（`abbb7fb`）实时抓取的 6 条 HN 高意向线索（`ACTIVE_48H = 2`，未覆盖破坏）。
   - **25 个冻结子站**：严格锁死 **`0%`** 算力。

2. **5 大活跃引擎 + 1 权威枢纽实盘穿透（2026-12-18）**：
   - **E1 · `getecoback.com`（MOSS 35% · Eval Pull `81.9`）**：
     - PartnerNet DE（`getecoback-21`）累计实收 **`€30.83`**（`20` 件 Indirect / **`0` Direct**）；闭合 28d 点击 `18`（`/dp/` `4` = `22.22%`，`/s?k=` `14` = `77.78%`）。
     - **今日新信号**（`measure/getecoback.json` & `trend-radar.md`）：近 7 天 `n7` `affiliate_click` 环比翻倍 **`2 -> 4`**，且命中 **`amz_click:card:schmidbauer-isp-t-700-inf: 2`** 与 `affiliate_outbound_click: 2`（`popup_click: 0 -> 3`）。
     - 已点击指南实盘检查：`schmidbauer-infrarotheizung-test.html`（`13 /dp/`, `8 /s?k=`）、`midea-portasplit-ausverkauft-alternativen.html`（`12 /dp/`, `7 /s?k=`）、`heizung-30/40/50-qm.html`（各 `13–14 /dp/`, `4–5 /s?k=`）、`wohnmobil-feuchtigkeit-winter.html`（`10 /dp/`, `4 /s?k=`）；新上线 `[Model] Test` 页 `koenighaus-p600-eco-infrarotheizung-test.html`（`19/4`）与 `meaco-dd8l-junior-test.html`（`20/2`）。`winter-products-de.json` 核验 `14/25` ASIN（`11` null），`product-catalog.json` `37/48`（`11` null）；`check_storage_veto.py` 473 页全过；**`fenster-beschlagen-aussen.html` 已确认 `0` 条 Amazon 跳转链接**（守住零卖货红线）。
     - 澳洲盛夏 `/au/fan-running-cost.html` 等 7 页在线；`EnWG § 20a` 工作台就绪（`37.0` vs `29.4 ct/kWh`，`partnerUrl` 仍空待老板后台链接）；`daily_ecoback_short.yml`（`50157316301`）已累计 17 条 Shorts → `/go.html`（`n7=4`）。
     - **到期赌注预检**：`eco-luftbefeuchter-1220`（`due: 2026-12-20`, T-2d, 门槛 `pv >= 50` 或 `affiliate_click >= 5`），`/guide/luftbefeuchter-ratgeber.html` 未进近 7d Top 页（`n7 < 2`），当前偏 `insufficient/lost` 轨迹。
   - **E2 · `siteready.agiscorecard.com`（MOSS 30% · Eval Pull `91.0` Top-1）**：
     - 无 Cookie Consent Mode v2 边界下，Creem `siteready_core` + `siteready_eu_battery_dpp` = **`$0.00`（`0` 实付**，已剔 `1` 笔 `$0` 测试单）；`siteReadyWeb7d`（`2026-12-12` 清洗后）= `0` 扫描 / `0` 结账 / `0` 解锁 / `0` 报错。
     - `../siteready-ai` 已上线收银前 GS1 QR 证据条 + `$79/$499` 挽救按钮（`2955613`）、`SiteChrome` EU 工具枢纽与 `GETECOBACK_PRIORITY_INSPECTION_PATHS` GSC 送检（`69c9586` / `38994b3`）、预检退信护栏（`d5cf7d2`：`<3%` 退信阈值，严格屏蔽 `DE_EU` 与 22 家巨头）、6 小时 Telegram 只读社区雷达（`50214539188` 绿）及 `v1.2.0` Release。Google GSC 基准仍为 **`1/44`**（`1/10` 买家 HTML 页 `/eu-battery`）；私有 `DB_EU.gtm_autonomy_state` / `sr_edge_funnel_events` 实时详情随 GitHub Actions 产物 `gtm-governance-digest` 留存（沙箱不可直连 Azure blob）。
   - **E4 · `source.agiscorecard.com`（MOSS 15% · BuySomething / TradeTwin）**：
     - CMO 第 4 分区 `buysomething` = **`$0.00`（`0` 实付）**；第 8 轨探针 **`buySomethingCardCheckout: true`**（`$29` Pack `prod_3B8Y0pHvBSRI0Thk0Kmcm8` + `$39` TradeTwin `prod_4ZO9peMeuljWapzBTvjLpa` 信用卡收银全绿；注：`fleet-money.json` 12-17 旧快照仍显示 `false`，以 12-18 `cmo-monitor` 为准）。
     - `measure/buysomething.json`（2026-12-18）显示 28d `pick_open`: `veg-chopper=5`、`led-mask=4`、`bottle-warmer/carpet-cleaner/massage-gun/pruning-set/robot-pet/spin-scrubber` 各 `1`（`0` out_click）；`packs.html` 已搭载 `Product` + `Dataset` JSON-LD 与 `sample-2026-W51.csv`（10 SKU，最高 `4.22x` 价差），承接 ChatGPT `230.6s` 外贸买家。
   - **E5 · `baipiaoji.com` + `verified-ai-free-tiers`（MOSS 12%）**：
     - Creem `baipiaoji` 分区（`$29 fasttrack29` `prod_5wDp6TvjQW1lnPSMG8yypV` + `$79 homepage79` `prod_6JCAqhQP33y51EnElMNwJ9`）= **`$0.00`（`0` 实付、`0` 卡片草稿、`0` Web3 订单）**。
     - `functions/api/submit.js` 已上线 Google OAuth 免费 `nofollow` 门禁（未登录回 `401 auth_required_for_free_queue` + 引导 `$29/$79`），累计 `submissions=931`（`sTierUnsentReady=191`，0 封冷邮发向 `/submit` 池）；7d `submitPostViews=164`、`vendorWaitDismissals=41`、`adPageViews=4`、`siteReadyClicks=0`；`reach.json`（12-18）`humans_referred=480`（28d 闭合 `471`）；`go_28d=99`。`v27` 双语搜索（80+ 同义词与中文拆词）已合入待观察从 `85.9%` 回落至 `<25%`；`/video-quota-planner` 与 `/go/*` 就绪；`verified-ai-free-tiers` README 已挂认证徽章并发布 `v2026.12.18`（MCP 注册表在列、10 个 AI 爬虫 200 放行）。
   - **E3 · `thedollscout.com`（MOSS 8% · `KEEPALIVE_ONLY`）**：
     - Amazon US（`ecoback0d-20`）**`0 / 3` 保号单**（28d 点击 `0`），`us_dp_coverage=82.8%`（`35/35` 槽位已验）。`traffic.json`（12-17）边缘 `pageViews=2,554`（`US` 请求 `4,897`，`searchEngine=554`）。严禁功能扩张，仅守 `/brands/smiski`、`/rarity`、`/collection-tracker`、`/how-blind-boxes-work` 的 US `/dp/` 转化；本周木马原帖槽位（`2026-W51`）已分配给 TheDollScout US。
   - **权威枢纽 · `agiscorecard.com`**：
     - `measure/agiscorecard.json`（12-18）：`/agi-prediction-markets` **`22 -> 58`（+164% WoW）**、`/zh/when-will-agi-arrive` **`15 -> 40`（+167% WoW）**；已确认 14 个主力页面携带 SiteReady / BaiPiaoJi 输权内链。

---

## 二、隐蔽漏损与双仓 GitHub Actions 巡检（前置 `<=20%` 清障包）

> **铁律**：下列清障项合计严格控制在明日 `07:00` CRO **`<=20%` 预算内**，**严禁顶替 `>=80%` 主刀**。

1. **8/8 支付与联盟轨道全绿**：`cmo-monitor/latest.json`（12-18T12:33Z）8/8 轨道全部 `true`；Cloudflare D1 昨日历史 `56.1%` → `c9396c0` 后今日稳态 `24.4%`（`<=50%` 安全线，严禁在稳态回落前重折腾 `thedollscout` 缓存）。
2. **双仓 Workflows 巡检（`siteready-ai` 全绿，但 `agi-site` 抓出 3 条隐藏失败链）**：
   - **失败 #1（阻断 MCP 注册同步）**：`.github/workflows/deploy-getecoback.yml`（Run `50268524410`, `09:41Z`）在 Step 92 `Record the effective source of the completed MCP deployment` 失败，连带跳过 `Publish MCP server to the official registry`（`50269560207`）与 `MCP production smoke test`（`50269560026`）。**根因**：前序步骤 `Write the daily trend radar` 提交了 `0df3710`（改动 `sites/getecoback/docs/trend-radar.md`），导致随后 `git diff --quiet "$DEPLOY_SHA" HEAD -- sites/getecoback` 命中自身提交而误红。**修法**：在该 diff 路径中排除 `sites/getecoback/docs/trend-radar.md`（或提前记录 `$DEPLOY_SHA`）。
   - **失败 #2（阻断权威枢纽 IndexNow）**：`.github/workflows/agi-indexnow.yml`（Run `50214366946`, `03:04Z`；`49373136408`, 12-14）在 Step 5 失败。**实测根因**：[`data/indexnow/agi.json`](file:///home/antigravity/f-tiger/agi-site/data/indexnow/agi.json) 中 `baseCommit` 为无效孤立 SHA `c46793105efd9e24f877ace2db58c983a1c74473`，导致 `git merge-base --is-ancestor` 报错退出。**修法**：重置 `baseCommit` 为有效 `main` 祖先提交并验证 `node sites/agiscorecard/tools/indexnow.mjs --check`。
   - **失败 #3（连续 5 次阻断 BPJ 部署收尾）**：`.github/workflows/deploy-baipiaoji.yml`（Run `50235067242`, `05:48Z` 及前 4 次）在 Step 67 `verify-free-account-live.mjs` 失败，阻断自动导出 `traffic-snapshot.json`。**动作**：明日 `<=20%` 预算内定位该线上免费账号/跨站 OAuth 回调失败点。
   - **绝对禁区**：严禁非 `17:00 UTC` 手工触发 `daily_ecoback_short.yml`（`50157316301` 绿）。

---

## 三、次日 `07:00` CRO `>=80%` 核心赚钱与零注册分发主刀

结合 MOSS 5 引擎权重（`E1 35%` + `E2 30%`）与 Eval 商业断层排名（`E2 91.0` Top-1 / `E1 81.9` Top-2，且 `LOW_DISTRIBUTION` 占 `insufficient` 归因首位）：

1. **主刀 A · `E2 SiteReady` 零注册开发者/SMB 获客破冰 + Google GSC `1/44 -> 10/44`（最高赔率新单解锁）**：
   - 将 `@siteready/core-audit` 打包为零人工注册可复用的 **GitHub Action + `npx siteready-audit` CLI 开源发布（`siteready-ai v1.3.0` Release）**，面向 Shopify / WooCommerce / E-bike & 储能仓库提供免费 CI `llms.txt v2.1` + BFSG/WCAG + 电池护照预检与 README 徽章，直接导流 `/eu-battery` 与 `/bfsg-accessibility-checker`（`$79/$499/$9.90` Creem 收银）；
   - 核验 `DB_EU.gtm_autonomy_state` 退信率严格 `<2%`（`<200` 非德区 SMB 名单），并持续推进买家 HTML 页 GSC 收录突破 `1/44`。
   - **7–14 天量化验收**：GitHub Action/CLI Release 上线；14 天内非 CI 真人 `>=100` 访问或 `sr_checkout_started >= 3`，GSC 买家页收录 `>=4/10`，Creem 实付 `>=1` 笔（破 `$0`）。
2. **主刀 B · `E1 GetEcoBack` 德站已点击指南 `/dp/` 堵漏 + Google.de `2/10 -> 10/10`**：
   - 跑 5 门禁 `sync_asins.py` 定向把 D1 已点击但仍留 `/s?k=` 漏损的页面（`schmidbauer-infrarotheizung-test` 8 条、`midea-portasplit-ausverkauft-alternativen` 7 条、`heizung-30/40/50-qm` 各 4–5 条）转为已核验 `/dp/` 卡片（503 时保持诚实 `/s?k=`，严格守死 `fenster-beschlagen-aussen` 0 Amazon 链接与 `storage_veto.txt`）；加固站内向 `GETECOBACK_PRIORITY_INSPECTION_PATHS` 输权并推 IndexNow。
   - **7–14 天量化验收**：已点击页 `/dp/` 点击占比从 `22.22%` 升至 `>=60%`，Google.de 重点页收录 `>=5/10`，PartnerNet Direct 订单打破 `0`。
3. **协同复利（`E4 / E5 / E3` · 35% 配权）**：
   - **E4（15%）**：保持 `$29/$39` Creem 信用卡全绿，筹备下周 `sample-2026-W52.csv` + Dataset JSON-LD 转换 ChatGPT `230.6s` 访客；
   - **E5（12%）**：守护 `/submit` OAuth+`$29/$79` 付费墙，跟踪 `v27` 双语搜空率从 `85.9%` 回落至 `<25%` 并盯 `verified-ai-free-tiers` 反链；
   - **E3（8%）**：严格 `KEEPALIVE_ONLY`，聚焦 `/brands/smiski`、`/rarity`、`/collection-tracker` 冲刺 `>=3` 笔 US 保号订单。

---

## 四、20 秒黄金窗口只读社区作战卡 & 董事长纯真人后台拿钱卡

1. **只读社区黄金窗口（已过滤 22 巨头 · 绝不自动发帖）**：详见 [`docs/opc-community-combat-card.md`](file:///home/antigravity/f-tiger/agi-site/docs/opc-community-combat-card.md)（Top-2 `ACTIVE_48H`：HN `50940584` UserWay Magecart 供应链攻击 73pt 18.2h前 → `bfsg-accessibility-checker`；HN `50946037` 30大网站 `/llms.txt` 与 AI Bot WAF 封锁实测 70pt 10.8h前 → `benchmarks`；本周木马原帖：`TheDollScout US` 盲盒隐藏款概率帖）。
2. **纯真人外部后台拿钱卡（零工程动作 · 非阻塞加分项）**：
   - **Amazon.de PartnerNet（`getecoback-21`）**：完成 SEPA 银行与税务清单，释放已累计 **`€30.83`**；
   - **德国 Verivox / Tarifcheck 联盟后台**：免费申请 `EnWG § 20a` 换电推广直链（`€20–€55+/单` CPA）；
   - **Amazon Associates US（`ecoback0d-20`）**：补交 `W-8BEN` 非美税表；
   - **AI SaaS Affiliate**：Runway / HeyGen / Bolt.new / Kling / Fish Audio 联盟审批（供 BaiPiaoJi `/en/video-quota-planner` & `/go/*` 挂载）。
