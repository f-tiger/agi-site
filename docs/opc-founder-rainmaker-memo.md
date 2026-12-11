# OPC V23 逆向商业飞轮作战备忘录（21:00 Rainmaker Council · 2026-12-11）

- **剧本版本与编号**：`schema_version: 23` · `rainmaker-v23-2026-12-11`（生成于 `2026-12-11T13:06Z` = 北京时间 `21:06`）
- **三院协同节律**：`21:00` 开拓院（S1–S6 逆向商业侦察与弹药预装）→ `22:00` 监察院（Blue-Team IC 反作弊终审与司法锁签发）→ `07:00` 执行院（Morning CRO 领命单刀履约）
- **当前绑定蓝军军令**：`ic-2026-12-10-2200-v23`（`directive_mode: CODE_FREEZE_DISTRIBUTION_ONLY`）
- **本轮强制执行航道（`execution_lane`）**：**`ZERO_UI_DATA_AND_DISTRIBUTION_ONLY`**（双仓前端 HTML / CSS / TSX / 网页文案 / 价格 **100% 冻结**，`ui_code_mutation_blocked = true`）
- **闭门抢修豁免申请（`closing_surgery_exemption_request`）**：**`null`**（实盘 `externalCheckoutErrors = 0`、支付与联盟七轨全绿，驳回一切生产 UI 改码）
- **取证账本绑定**：[`data/opc-founder-scout.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-founder-scout.json)、[`data/opc-founder-playbook.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-founder-playbook.json)（零外部依赖、零真实客户 PII）

---

## 一、 今晚实盘真话与作弊泡沫剥离（Truth-First Scorecard）

1. **现金收银台真话（`amount_paid > 0` 硬口径）**：
   - **Creem 实付净额仍为 `\$0.00`**（`verifiedPaidOrders = 0`，已剔除 `1` 单 `\$0` 促销测试单 `zeroDollarTestOrPromoOrders = 1`）。
   - **【重大取证发现】`siteReadyWeb7d`（`9 / 18 / 9`）遭 `siteready-ai` CI `test:e2e` 模拟结账严重污染（`88.9%` 虚胖）**：
     - 今早 [`data/cmo-monitor/latest.json`](file:///home/antigravity/f-tiger/agi-site/data/cmo-monitor/latest.json)（`2026-12-11T09:10:44Z`）报告 `externalScansOk = 9`、`externalCheckoutStartsOk = 18`、`externalUnlocksOk = 9`、`externalCheckoutErrors = 0`，直接触发 `CHECKOUT DROPOFF DETECTED (18 order/checkout draft(s) created, $0 paid)` 假警报，甚至导致 `opc_ic_audit_pack.py` 的 72h 路灯检测器误判 `external_signal_delta_72h = +13.0`（`triggered = false`）。
     - 穿透核对 [`../siteready-ai/tests/e2e/global-setup.ts`](file:///home/antigravity/f-tiger/siteready-ai/tests/e2e/global-setup.ts) 与 [`../siteready-ai/apps/web/src/lib/mcp-observability.ts`](file:///home/antigravity/f-tiger/siteready-ai/apps/web/src/lib/mcp-observability.ts#L217-L223) 确认：CI 的 `pnpm test:e2e` 启动 `next dev` 时固定设置 `NODE_ENV=development`（绕过 `NODE_ENV === "test"` 静默开关），且未注入 `SITEReady_MCP_TELEMETRY_URL=disabled` 或 `x-probe`，导致每次 CI 跑 [`checkout-flow.e2e.test.ts`](file:///home/antigravity/f-tiger/siteready-ai/tests/e2e/checkout-flow.e2e.test.ts) 都会向生产 `baipiaoji.com/api/sr-mcp-telemetry` 写入精确 **`1 : 2 : 1`（`1` 扫描 / `2` 结账 / `1` Mock 解锁）**的 `external_unverified` 假计数（继 `f03b373` 记录 `8/16/8` 后，今日 `e33c528` 再次触发 CI 将其推至 `9/18/9`）。
     - 剥离无法对账的 **`8` 次 CI Mock 解锁（`9 - 1` 张 `\$0` 促销单 `= 8`）** 后，真实外部 Web 漏斗仅约 **`1` 次外部扫描 / `2` 次结账拉起 / `1` 次 `\$0` 促销解锁（真实弃单 `1` 次）**！
   - **BaiPiaoJi**：真实工具提交总量 **`691 → 713`（`+22`）**，`sTierUnsentReady = 191`；`pilot_990_v2_fasttrack` 经昨夜调度恢复已真实发出 **`15 / 30` 封**（今日 UTC `5` 封，累计全活动 `90` 封，剩余 `178` 位，`emailS30Conversions = 0`）；`submitPostViews = 146`、`siteReadyClicks = 0`、`badgeVerifiedCount = 0`、`bpjCardDraftsCreated = 0`、`bpjWeb3PaidOrders = 0`。
   - **Amazon DE / US**：`getecoback` DE PartnerNet 累计 **`€30.83`**（`20` 件连带成交、`0` Direct，收款仍锁定）；站内 `affiliate_click_28d` 由 **`24 → 23 → 22`** 继续小幅滑落（`product: 4` vs `search: 18`，**`81.8%` 仍走 `/s?k=` 搜索兜底**，近 7d 仅 `2` 次 vs 前 7d `6` 次）；`thedollscout` 美区 **`0/3` 单**、`affiliate_click_28d = 0`。
2. **D1 配额真话（`ea59ee5` 已见效，主耗大户转移）**：
   - [`data/fleet-d1-budget.json`](file:///home/antigravity/f-tiger/agi-site/data/fleet-d1-budget.json)（`2026-12-11T00:55:37Z`，已晚于 `ea59ee5`）证实：昨日（`12-10`）总读取由 `71.0% / 88.0%` 降至 **`56.0%`（`2,800,658` 行）**，今日（`12-11` `0.93h`）节奏 **`35.2%`（`1,757,853` 行预测）**，预警降级为 `warning`；`dollscout-events` 昨日读量骤降至 **`163,977` 行（已达标 `<= 220,000` 赌注线）**。
   - **新风险警示**：`baipiaoji-hits` 昨日读取达 **`1,785,710` 行（占全账号 `63.8%`，`8,998` 次查询）**，而 `siteready-ai` `625a4db` / `e33c528` 将 `DB_EU` 与 `autonomous-coo` 共用挂载于 `ecoback-events`（昨日 `350,276` 行），须严防越界写码拉爆免费额度。
3. **递交 `22:00` 蓝军监察院的跨仓冻结告警**：
   - 过去 72 小时双仓 `ui_copy_distinct_utc_dates_72h` 已连占 **`4` 个 UTC 日（`2026-12-08 / 09 / 10 / 11`，`16` 次 UI 提交）**——包含今晨 `05:54Z` `siteready-ai` 推入的 `e33c528`（Round-5 Autonomous COO 23 文件）与昨日下午 `c66104c` / `2be9502` / `a874aa9`。
   - 剥离 CI `test:e2e` 假信号后，72h 外部真实商业增量 **实际为负（`-2` 德站点击、`\$0.00` 实付、`0` 徽章）**。本委员会建议 `22:00` 蓝军继续维持 **`CODE_FREEZE_DISTRIBUTION_ONLY`**，同时特批一项**零生产 UI 改动**的测试夹具隔离（允许为 `tests/e2e/global-setup.ts` 补 `SITEReady_MCP_TELEMETRY_URL=disabled`）。

---

## 二、 十位亿万富翁六步逆向商业飞轮（`S1 → S6`）与 `S2` 枪毙清单

### `S1` 流血痛点捕捉（PULL · Blakely / Graham）
1. **欧盟 `EN 301 549 V4.1.1` 预期援引窗 `T-5` 天（`2026-12-16` · 严守法定诚实边界）**：
   - 外部实证核查：欧盟委员会 [AccessibleEU Centre](https://accessible-eu-centre.ec.europa.eu/content-corner/news/european-accessibility-standard-en-301-549-has-been-updated-2026-09-07_en)、[ETSI 官方 PDF](https://www.etsi.org/deliver/etsi_en/301500_301599/301549/04.01.01_60/en_301549v040101p.pdf) 及 [sitebrunch 法律状态跟踪](https://www.sitebrunch.com/en/facts/en-301-549) 确认：ETSI 于 `2026-09-02` 发布对齐 **WCAG 2.2 AA** 与 **EAA `Annex ZB`** 的 `V4.1.1`，但 **截至目前尚未在欧盟官方公报（OJEU）正式援引**——在此之前 **`V3.2.1` 仍为现行推定合规基线**，`2026-12-16` 仅属行业预期窗口（非 EC 法定死线）；而德国 **`BFSG § 14`** 自 `2025-06-28` 已具强制执法效力（[Bundesfachstelle Barrierefreiheit](https://www.bundesfachstelle-barrierefreiheit.de/DE/Fachwissen/Informationstechnik/EU-Webseitenrichtlinie/Feedbackmechanismus/feedbackmechanismus-anforderungen_node)）。
2. **白嫖计现成 S-Tier 同域创始人池**：`713` 份真实提交，严格同域待发池 `191` 家（已发出 `15/30` 封，剩余 `178` 家）。
3. **德国深冬电价与 `8` 款缺 `/dp/` 刚需型号**：
   - 今日（`2026-12-11`）外部实证核查：[Strom-Report `2026-12-11` 实盘](https://strom-report.com/strompreise/)显示德国老客户均价 **`36.4 ct/kWh`**、基础供电（*Grundversorgung*）高达 **`42.83 ct/kWh`**，而新签 12 个月固定价低至 **`27 ct/kWh`（均价 `34.1 ct/kWh`）**，换电可省 **`8%–26%`（`~€284–€850+/年`，[StromAuskunft `12-10`](https://www.stromauskunft.de/strompreise/) / [Verivox](https://www.verivox.de/strom/strompreise/) / [BDEW](https://www.bdew.de/service/daten-und-grafiken/bdew-strompreisanalyse/)）**；12 月 EEX 批发电价飙至 `322 €/MWh`，强化 `EnWG § 20a` 24 小时换电刚需。
   - [`winter-products-de.json`](file:///home/antigravity/f-tiger/agi-site/sites/getecoback/data/winter-products-de.json) `21/29` 款已锁 `/dp/`，剩余 `8` 款（含 `+19,250%` 的 `Bosch Dry 4000`）在 `12-10` 自动巡检（`f03b373`）中 `7` 款因数据中心 IP 返回 `no_organic_candidates_discovered`、`ThermoPro TP50`（`B01H1R0K68`）因 Amazon.de `503` 卡在 Gate 2。
4. **欧盟电池法规 `(EU) 2023/1542` Art. 77（`2027-02-18` · `T-69` 天）**：
   - [EUR-Lex 原文 `CELEX:32023R1542`](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32023R1542) 与 `12-09` 行业指南（[Ledger Consortium](https://www.ledgerconsortium.com/news/battery-passport-2027/) / [BASE](https://base-batterypassport.com/blog/regulations-4/battery-passport-regulations-standards-specifications-162)）确认 `2027-02-18` 为硬性法定生效日且无顺延条款；`/eu-battery` 与 5 档 Creem SKU 已部署，**但因实付 `$0.00` 必须完全冻结后续编码**。

### `S2` 验钞生死门与今晚被枪毙的 6 项伪需求（Bezos / Cuban）
- **在 `S2` 直接枪毙，严禁流入 `S4` 造码**：
  1. **枪毙 `KILL_STANDALONE_LLMSTXT_TOOL`**：孤立 `llms.txt` 生成器零壁垒，只附着于 `BFSG § 14` + 实抓 DOM 预检交付。
  2. **枪毙 `KILL_SPECULATIVE_UI_COPY_PRICING_REBUILD`**：剥离 CI 污染后真实外部扫描仅 `~1 < 50`、v2 发信 `15/30` 且处于 `CODE_FREEZE_DISTRIBUTION_ONLY`，禁改任何文案/定价/首页。
  3. **枪毙 `KILL_NEW_NICHES_OR_DEAD_SUBSITES`**：`mattress fiberglass`、`counterfeit makeup`、`leg compression boots` 与 `matratze mit fiberglas` 均 `$0` 验钞且违背 30 天零扩张铁律。
  4. **枪毙 `KILL_VANITY_MCP_HANDSHAKE_AND_CI_E2E_POLLUTION`**：彻底剥离 **`90.50%（1,086/1,200）`** MCP 空握手泡沫（真实审计仍卡在 **`15` 次 = `1.25%`**，零增长）、`1` 单 `\$0` 促销单、以及 **`8/16/8` `siteready-ai` CI `test:e2e` Mock 污染**；`thedollscout` 严禁新建任何功能。
  5. **枪毙 `KILL_UNVALIDATED_EUBATTERY_AND_AUTONOMOUS_COO_UI_CHURN`**：冻结 `siteready-ai` 过去 24h 新增的 Round-2..5 EU Battery DPP 与 Autonomous COO 一切后续 UI/前端迭代，直到实付 `verifiedNetUsd > \$0.00`。
  6. **枪毙 `KILL_REDUNDANT_TDS_D1_CHURN`**：`12-11T00:55Z` 快照已证 `thedollscout` 缓存生效（`163,977 <= 220k`、今日节奏 `35.2%`），严禁反复折腾 `thedollscout` 缓存，焦点转盯 `baipiaoji-hits`（`63.8%`）与共用 `ecoback-events`。

### `S3` 既有水道截流与零阻尼入口（Thiel / Musk / Huang）
- 外发继续强制使用 `?url={{founder_domain}}` 免手输 2 步直达深链；
- **修正 `thedollscout` IndexNow 规范 URL**：对齐 [`sites/thedollscout/sitemap.xml`](file:///home/antigravity/f-tiger/agi-site/sites/thedollscout/sitemap.xml) 的无 `.html` 规范路径（`/`、`/shop`、`/brands/labubu`、`/brands/sonny-angel`、`/fake-check`），并把 `siteready` `/eu-battery` 保留在规范索引列表。

### `S4` 最小成品履约门禁与明日 `07:00` CRO 唯一最高赔率单刀（Lütke）
- `closing_surgery_exemption_request = null`（收银台零硬报错）；严禁动任何前端 UI。
- **明日 `07:00` CRO 唯一合规单刀（`P1_ZERO_UI_DE_WINTER_ASIN_INDEXNOW_AND_BETS_PRECHECK`）**：
  1. **零 UI 冬季 SKU 与水道**：运行 `python3 sites/getecoback/tools/sync_asins.py --browser --refresh --apply` 复核 8 款缺 ASIN 德站冬季型号（遇 `503` 维持 `/s?k=`，严守 `storage_veto.txt`）；仅对数据/lastmod 有实质变更的 DE/US（无 `.html`）/SiteReady URL 推 IndexNow。
  2. **到期赌注前置核查与防越界**：**`eco-schimmel-fenster-1213`** 距到期仅 **`2` 天（`2026-12-13`）**（当前 [`data/autopilot/measure/getecoback.json`](file:///home/antigravity/f-tiger/agi-site/data/autopilot/measure/getecoback.json) 近 14 天前 25 活跃页未见该页，做好 12-13 如实结算准备）；**`after35-reveal-1214`** 距到期 **`3` 天（`2026-12-14`）**（仅限冻结子站到期如实结算，严禁顺手扩张）。
  3. **队列与读预算盯防**：核查 `pilot_990_v2_fasttrack`（`15/30` 向 `30` 封零转化熔断线推进）、排查 `baipiaoji-hits` 昨日 `1,785,710`（`63.8%`）D1 读量来源，并在获 `22:00` 蓝军授权后仅修 `../siteready-ai/tests/e2e/global-setup.ts` 测试遥测屏蔽（零 UI 改动）。

### `S5` 复购阶梯与今日 Bloomberg 一手实测弹药（Benioff / Bloomberg / 7 Powers）
- 维持 `\$9.90`（48h 含税钩子）→ `\$29`（5 域 Pro）→ `\$99`（25 域 Agency，单域 `\$3.96`）与白嫖计 `\$0` SSRF 反向徽章 DR 复利（EU Battery DPP `\$79–\$1,499` 代码冻结待首单）。
- **今日（`2026-12-11T06:39:17Z`）最新自动实测红黑榜**（来自 [`benchmark-snapshot.json`](file:///home/antigravity/f-tiger/siteready-ai/apps/web/src/data/benchmark-snapshot.json)）：`www.w3.org` 今日修复至 `0` 错，但 `12` 个旗舰标准与框架官网仍有 **`7/12（58.3%）` 未通过基础自动化 WCAG 2.2 AA DOM 检测**（共 `23` 错 `9` 警：`nodejs.org` 7 错、`react.dev` 6 错、`vite.dev` 4 错、`example.com` 2 错、`www.iana.org` 2 错、`developer.mozilla.org` 1 错、`hono.dev` 1 错且含已废弃 `## Optional`），**`6/12（50%）` 仍缺原生 `/llms.txt`**。必须附带 `~35%` 自动化覆盖率与非法律建议声明。

### `S6` 单位经济与冷血资本重配（Munger / Buffett）
- `DOUBLE_DOWN`：**`getecoback`**（`244` 外部访问、唯一已验证商销 `€30.83`、冬季峰值 + `EnWG § 20a` 高佣，同时紧盯共用的 `ecoback-events` D1 读预算）
- `HOLD_FOR_SAMPLE`：**`siteready-ai + baipiaoji`**（`504` 外部访问、UI 锁死，紧盯 `baipiaoji-hits` `63.8%` D1 读量与 `pilot_990_v2_fasttrack` 30 封熔断）
- `MAINTENANCE_ONLY`：**`thedollscout`**（`163,977` 读量已达标、零新功能、靠规范无 `.html` URL 冲 3 单保号）、**`agiscorecard`**（`417k` 读量、守住 D1 `<=50%` 向 `siteready` 导流）

---

## 三、 给人类 CEO 的 3 张 `<= 10` 分钟确定性拿钱行动卡（`CRITICAL_HUMAN_CASH_BLOCKER`）

1. **【卡 1 · 5 分钟 · 立即解锁 `€30.83` 提现】Amazon.de PartnerNet 收款清单**
   - 登录 **Amazon.de PartnerNet**（追踪码 `getecoback-21`），完成 SEPA 收款与税务核对清单（`Complete your onboarding checklist`），直接释放已发货 `20` 件商品的 **`€30.83`** 净佣金。
2. **【卡 2 · 5 分钟 · 解除美区税务冻结与保号防线】Amazon.com Associates W-8BEN**
   - 登录 **Amazon.com Associates**（追踪码 `ecoback0d-20`），在线提交非美税务表 `W-8BEN`（消除 `Steuerdaten unvollständig`），核对 `180` 天内凑满 `3` 个合格订单解锁 PA-API 的剩余天数（当前 `0/3`）。
3. **【卡 3 · 5 分钟 · 开闸德国每单 `€20–€55+` 换电佣金】Verivox 联盟直链**
   - 今日（`12-11`）德国基础供电 `42.83 ct/kWh` vs 新户低至 `27 ct/kWh` 价差巨大。注册 [**Verivox 合作计划**](https://www.verivox.de/partnerprogramm/)（2 分钟免费注册、个人/企业均可、满 `€1` 月结，[100partnerprogramme](https://www.100partnerprogramme.de/p/verivox-de-4739/) 披露电/气 CPS 最高 `€55`），把 Strom Click-out 推广 URL 填入 [`sites/getecoback/data/energy-partner.json`](file:///home/antigravity/f-tiger/agi-site/sites/getecoback/data/energy-partner.json) 的 `"partnerUrl"` 字段（零前端改动立即激活）。
- *顺手加分项（德国本地住宅浏览器 5 分钟）*：因云端 IP 遭 Amazon.de `503` 拦截，在德国住宅网络打开 Amazon.de 核验 `Bosch Dry 4000`、`Stadler Form Lukas`、`MeacoDry Arete One 20L`、`TP-Link Kasa KE100`、`Trotec TTK 127/52/66 E`、`ThermoPro TP50`（候选 `B01H1R0K68`）真实自营 ASIN，即可一举消除德站 `81.8%` 搜索兜底流失。

---

## 四、 现成高信任分发文案（零客户 PII，直接可用）

### A. S-Tier 创始人 Working Backwards 触达模板（占位符，零 PII）
- **Subject**：`[BaiPiaoJi Fast-Track] {{tool_name}} ({{founder_domain}}): 7d/48h review upgrade + {{issue_count}} preflight finding(s)`
- **Body**：
  > Hi {{tool_name}} team,
  >
  > 1) **Value delivered first**: Your free-tier entry is queued on BaiPiaoJi, and our lightweight stateless preflight spotted **{{issue_count}}** machine-testable DOM/metadata gap(s) on `https://{{founder_domain}}` (supporting German BFSG § 14 compliance and EN 301 549 v4.1.1 / WCAG 2.2 AA readiness; V3.2.1 stays formal EU OJ baseline until V4.1.1 citation).
  >
  > 2) **Zero-typing live preview (prefilled for your domain)**:
  > `https://siteready.agiscorecard.com/?url=https%3A%2F%2F{{founder_domain}}&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=pilot_990_v2_fasttrack`
  >
  > 3) **Pick your BaiPiaoJi review track (optional — free queue stays open)**:
  > - **\$0 Reverse-Badge Fast-Track (7-day priority review + permanent dofollow link)**: paste the Verified snippet and click instant verify at `https://baipiaoji.com/submit?check=https%3A%2F%2F{{founder_domain}}&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=pilot_990_v2_fasttrack#vendorBadgeTrack`
  > - **\$9.90 (VAT-inclusive) 48h Express Human Audit SLA + 14-Day Category Top Card** (100% full refund if free tier fails verification): `https://baipiaoji.com/advertise?source=email_s30&fasttrack=1&domain={{founder_domain}}&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=pilot_990_v2_fasttrack#adForm`

### B. Bloomberg 式实测数据社区帖草稿（HN / Reddit `r/webdev` & `r/de_EDV` / IndieHackers）
- **Title**：`58.3% (7/12) of flagship web standards & framework homepages fail basic automated WCAG 2.2 AA DOM checks ahead of anticipated EN 301 549 v4.1.1 EU OJ citation`
- **Body**：
  > Ahead of the anticipated EU Official Journal citation of EN 301 549 v4.1.1 (industry window around Dec 16, 2026; V3.2.1 remains the formal baseline until cited, while German BFSG § 14 is already enforceable), we ran our daily stateless DOM + `/llms.txt` benchmark on `2026-12-11T06:39Z` across 12 flagship web standards & framework homepages (`w3.org`, `developer.mozilla.org`, `nodejs.org`, `react.dev`, `vite.dev`, `astro.build`, `svelte.dev`, `hono.dev`, `python.org`, `iana.org`, `example.com`, `siteready.agiscorecard.com`):
  > - **7 of 12 (`58.3%`) failed machine-testable WCAG 2.2 AA DOM checks** (23 total errors, 9 warnings: `nodejs.org`: 7 errors, `react.dev`: 6, `vite.dev`: 4, `iana.org`: 2, `example.com`: 2, `developer.mozilla.org`: 1, `hono.dev`: 1; `w3.org` improved to 0 errors today).
  > - **6 of 12 (`50%`) still lack a native `/llms.txt`**, and 1 (`hono.dev`) still emits the deprecated `## Optional` heading under the Nov 2026 v2.1 spec.
  > - Full live reproducible benchmark table (zero DB, zero login): `https://siteready.agiscorecard.com/benchmarks`
  > - *Scope & Legal Disclaimer*: Automated DOM checks cover ~35% of machine-testable WCAG 2.2 AA rules and are not legal advice; manual keyboard and assistive-technology testing is required for full conformance.
