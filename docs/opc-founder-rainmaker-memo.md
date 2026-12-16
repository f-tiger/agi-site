# V23 逆向商业飞轮委员会晚间备忘录（2026-12-16 21:00 CST / 13:12 UTC）

> **治理对齐**：严格服从现行投委会指令 [`ic-2026-12-15-2200-v23`](file:///home/antigravity/f-tiger/agi-site/data/opc-ic-directive.json)（`directive_mode: "SAMPLE_LOCK_HOLD"`），`execution_lane` 锁死为 **`ZERO_UI_DATA_AND_DISTRIBUTION_ONLY`**（`ui_code_mutation_blocked: true`）。本期严格执行 **S1 → S6 逆向商业闭环** 与 **「采纳创始人战略意图 + 14 天冷启动保护窗 + 外科收口特批」** 原则，绝不触碰任何业务站点前端视觉与定价代码。（本日为周三，不触发周日 7 天 ROI 破局专章。）

---

## 首屏红牌督办：人类 CEO `<= 10` 分钟纯外部账号拿钱行动卡（零工程任务）

> **红线声明**：以下仅包含必须由创始人本人登录外部商业账号完成的收款/税表/联盟注册动作；**不包含任何代码修改、配置登记或脚本命令**。

1. **【~4 分钟 | 立即解锁 €30.83】登录德国亚马逊联盟（PartnerNet，`getecoback-21`）**：
   - 现状：账户已产生 **20 件已发货商品、净佣金 €30.83**（近期 12-08 至 12-14 仍有 4 次点击 / 0 单，Direct 直链单 0），但收款状态仍卡在 `payout_blocked`（上次记录：`Complete your onboarding checklist`，未复核）。
   - 动作：完成 SEPA 收款账户、税务信息及入驻检查清单提交，释放已赚取现金。
2. **【~4 分钟 | 美区账号保号与 PA-API 解锁】登录美国亚马逊联盟（Associates，`ecoback0d-20`）**：
   - 现状：美区当前 **25 次点击 / 0 笔订单**，税务状态为 `Steuerdaten unvollständig`（未完成），且需在 180 天窗口内达成 **3 笔合规订单**以保号并解锁 PA-API。
   - 动作：提交非美税务声明（W-8BEN）并核实美区 180 天 3 单截止日倒计时。
3. **【~2 分钟 | 解锁 €20–€55+/单 CPA 水道】注册德国户用换电联盟账号**：
   - 现状：`getecoback` DE 站电价与高耗能内容已备齐，仍缺外部德国户用换电联盟审批链接（`EnWG § 20a` 24 小时换电刚需）。
   - 动作：免费注册 [Verivox Partnerprogramm](https://www.verivox.de/partnerprogramm/)（或 Tarifcheck / CHECK24），取得审批通过的换电联盟直链 URL 后交给自动化系统接入即可。

---

## S1 流血痛点捕捉（2026-12-16 外部实证核验）

| 痛点赛道 | 今日（2026-12-16）外部合规/市场真值 | 目标流血人群 | 实证来源 |
| :--- | :--- | :--- | :--- |
| **德国 `BFSG § 14` + `EN 301 549` + `EU AI Act Art. 50`** | `BFSG § 14` 已于 `2025-06-28` 强制执行；`EU AI Act Art. 50`（AI 聊天助手与 AI 生成/合成商品图透明披露）已于 `2026-08-02` 生效；ETSI 于 `2026-09-02` 发布的 `EN 301 549 V4.1.1`（WCAG 2.2 AA）截至 **12-10/11 仍未被 EU 官方公报（OJEU）正式引用**——当前法定基线仍为 **`V3.2.1`**，`2026-12-16` 仅为行业预期切换窗，面向客户报价必须如实陈述。 | 面临 BFSG 律师函/无障碍声明缺失风险、及 AI 聊天与 AI 商品图披露合规焦虑的德国/欧盟 D2C 独立站与代建机构 | [Hyperdigital (Dec 2026)](https://www.hyperdigital.de/en/testing-accessibility-web-accessibility-according-to-wcag-2-2/), [SiteBrunch](https://www.sitebrunch.com/en/facts/en-301-549), [Accessiway BFSG](https://www.accessiway.com/legal-guidance/bfsg-germany), [RivalSweeper Art. 50](https://www.rivalsweeper.com/blog/eu-ai-act-article-50-ecommerce), [Browne Jacobson](https://www.brownejacobson.com/insights/new-transparency-obligations-under-the-eu-ai-act) |
| **欧盟新电池法 `Reg (EU) 2023/1542`（`T-64 天`）** | `2027-02-18`（距今 **64 天**）Art. 13(6) QR 码、Art. 77 / Annex XIII 电池护照与 Art. 41 德国经销商/安装商前置查验大限无延期（恰与 2027 年 2 月初春节印厂停工重叠，**此刻即华南/宁波/德企印厂彩盒锁码最后窗口**）。EU DPP 注册测试 API 已于 `2026-07-20` 上线，而碳足迹与性能等级强制最早 `2028+`（无实测必须留 `null` + `missing_reason`）。**严格剔除 22 家 Tier-1 巨头（EcoFlow、Anker/Anker SOLIX、Sigenergy 等）**。 | 出口欧洲的腰部 E-Bike / `>2 kWh` 便携储能与户储 OEM/D2C 品牌，以及需查验上游合规的德国安装商/进口商 | [EUR-Lex 2023/1542](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32023R1542), [Sustainista (Dec 2026)](https://www.sustainista.net/en/produkte/batteriepass), [DigiProdPass (Dec 2026)](https://digiprodpass.com/blogs/eu-battery-regulation-passport-or-qr-code) |
| **白嫖计冷启动池** | 真实提交池 **`838`** 笔（`reach.json` 口径 `841`），同域 S-Tier 未发创始人 **`191`** 位（总剩余 **`236`** 位）；`pilot_990_v2_fasttrack` 发出 **`30/30` 零转化已触达熔断线**。 | 需快速上线曝光与 dofollow 外链、但不愿忍受长队列等待的 AI/DevTool 自助厂商 | [`cmo-monitor/latest.json`](file:///home/antigravity/f-tiger/agi-site/data/cmo-monitor/latest.json) |
| **德国深冬高电价与潮湿防霉刚需** | BDEW 2026 德国户均电价 **`37.3 ct/kWh`**（库内基准 `37.0 ct/kWh`，10 月回弹 `38.9 ct/kWh` vs 新签参考 `29.4 ct/kWh`）；`2026-12-14` Verivox 与 Stromauskunft 确认 **2027 年电网费 `Netzentgelte` 上调**。 | 地下室结露发霉选购除湿机 / 点状电暖气衡量 3 年 TCO、及换低价电合同的德国家庭 | [BDEW](https://www.bdew.de/service/daten-und-grafiken/bdew-strompreisanalyse/), [Stromauskunft (Dec 14)](https://www.stromauskunft.de/service/energienachrichten/19822318.strompreise-2027-prognose/), [Verivox Netzentgelte](https://www.verivox.de/strom-gas/nachrichten/netzentgelte-fuer-strom-und-gas-steigen-2027-leicht-an-grosse-regionale-unterschiede-1121708/) |

---

## S2 收银台真话、伪需求枪毙与创始人新动作 14 天采纳

### 1. Creem 三账本与联盟现金实盘（严禁将 `$0` 测试单与空握手算作需求）

| 账本 / 渠道 | SKU / 标价 | 实付订单 / 净现金 | 真实漏斗信号与弃单诊断（已剥离泡沫） |
| :--- | :--- | :--- | :--- |
| **SiteReady Classic Web** | `$9.90` / `$29` / `$99`（VAT-inclusive） | **`0 单 / $0.00`** | 自 `2026-12-12` 清洗窗滚动归零后：`externalScansOk=0`、`externalCheckoutStartsOk=0`、`externalUnlocksOk=0`、`externalCheckoutErrors=0`（历史 `64` 条预清洗 E2E 与 `1` 笔 `$0` 测试单已全部剔除）。 |
| **SiteReady EU Battery DPP** | `$79` / `$420–$499` / `$1,420–$1,499` | **`0 单 / $0.00`** | 5 个 Creem SKU 全链路就绪，新上线 `/de/lieferanten-batteriepass-check` 等高意图页面刚进入 14 天收录保护窗，暂无站外实单。 |
| **BaiPiaoJi 自助免审直通** | `$9.90` / `$29` / `$79` | **`0 单 / $0.00`** | CMO 7 日：`submitPostViews=162`、`vendorWaitDismissals=29`、`adPageViews=8`、`siteReadyClicks=0`、`badgeVerifiedCount=0`、`cardDrafts=0`、`web3Intents=0`；28 日 `reach.json`：`vendor-view=342`、`ad-view=20`、`vendor-sponsor=0`、`ad-inquiry=0`、`go_28d=106`。 |
| **MCP 真实需求信号** | — | **`0` 单直接归因收入** | `siteReadyMcp7d` 外部 `2,090` 次呼叫中 **`1,888` 次（`90.33%`）为 `initialize + tools/list` 泡沫** + `158` 次不支持方法（另有 `3,004` CI 探针已剔除），真实有效工具调用仅 **`44` 次**（含 `get_fix_pack_options: 20`、`audit_site_readiness: 14`、`preview_llms_txt: 8`）；同级 `getecoback-mcp v1.27.0` `503` 次 / `259` 带参 / **`1` 位 `demand_caller`**，`buysomething` `220` 次 / `45` 带参 / `0` `demand_caller`。 |
| **Amazon DE / US 联盟** | — | **DE `€30.83`（挂起）/ US `$0.00`** | DE `20` 件已发货但受阻于个人入驻清单未复核（近 7 天 Dec 8–14 仅 `4` 次点击 / `0` 单，28 日站内点击 `20`）；US `25` 次点击 / `0` 单（未交 W-8BEN 税表，缺 3 单保号）。 |

### 2. 采纳创始人近 24–72h 战略增长资产（纳入 14 天冷启动分发保护）

- **GetEcoBack 冬季护城河大升级（`0ad22f5`、`4d62887`，保护窗 `2026-12-16` – `2026-12-30`）**：新增 27 + 11 篇除湿/结露/配件高意图指南、6 张 SVG 对比图、4 个交互式冬季小组件、18 工具 `getecoback-mcp v1.27.0`（全站扩展至 `365` 个 HTML 页，全仓 `verify_getecoback.py` `0` 违规），**全额采纳并送入 IndexNow 加速收录**，严禁因上线首日无直接成单而否定。
- **SiteReady AI + BaiPiaoJi 收银/工具护城河（`53847b9`、`197f2d3` 等，保护窗至 `2026-12-30` / `2026-12-27`）**：新增 Edge UTC+8 Telegram watchdog 与 D1+KV 原子去重账本（CI `49793507057` 已绿）、`/de/lieferanten-batteriepass-check`（经实查 [`importer-demand-generator.ts`](file:///home/antigravity/f-tiger/siteready-ai/apps/web/src/lib/gtm/importer-demand-generator.ts#L15-L27) 严格无服务端发信，纯客户端 `mailto:`/WeChat/PDF Einkaufszusatz 符合 `§ 7 UWG` 且严守巨头黑名单）、`/wcag-checker`、`/llms-txt-generator` 与 BPJ Creem 免审桥；`auto-dispatcher.mjs` 亦已自带真实探测 `/llms.txt`（未硬编码 404）。

### 3. S2 直接枪毙名单（零手软）

1. **枪毙纯 `/llms.txt` 单点收费工具**：Claude Code / Codex 一句话即可生成，唯有捆绑 `BFSG § 14 / EN 301 549 WCAG 2.2 AA` 与 `EU 2023/1542 GS1 QR` 才有付费刚需。
2. **枪毙 V2 熔断后继续盲发冷邮件**：`pilot_990_v2_fasttrack` 在 `30/30` 时 `0` 转化熔断，严禁放开群发，保住剩余 `191` 位同域 S-Tier 创始人声誉。
3. **枪毙所有前端 UI/定价/按钮重构提议**：`verifiedNetUsd=$0.00` 且处于 `SAMPLE_LOCK_HOLD` 期，严禁改任何业务页面排版或价签。
4. **枪毙由 `probes-rising`（床垫玻璃纤维、仿冒美妆等）衍生新站**，以及 **因早间 3.36h 线性推算误判而重复折腾 `thedollscout` D1 缓存**（昨日全天实测 `31.7%` 已证 `ea59ee5` 有效）。

---

## S3 既有水道截流与零阻尼入口

- **强制免输入直达预审深链**：所有生态外链与合规报告必须预填 `?url=https%3A%2F%2F{{target_domain}}` 直达 SiteReady 实时缺口页 -> 含税价 Creem 结账（`<3s` 全自动履约，零人工审核）；彻底解决 BPJ `162` 次提交后浏览、`0` 次点击 SiteReady 的断层。
- **高意图直链水位（纯数据保护）**：
  - `getecoback.com` DE：核心枢纽 `/dp/` **`78.4%`**（`52` 个唯一 ASIN），全站 `2,640` 条 Amazon.de 链接中 `1,446` 条为 `/dp/`（**`54.8%`**），`1,193` 条为精准品牌+型号 `/s?k=`，**`0` 条宽泛搜索**；冬季 25 款 `100%` 占位 `/dp/`（其中 `9` 已实证，`16` 诚实标为 `pending_residential_probe`）。
  - `thedollscout.com` US：`/dp/` **`82.8%`**（`82/99`，`35` 唯一 ASIN），保持零特征开发仅做 IndexNow。
  - **AI 引流实况（[`fleet-ai-referrals.json`](file:///home/antigravity/f-tiger/agi-site/data/fleet-ai-referrals.json)）**：`fleet_ai_ref=40`（`excl_claude_ai=39`），其中 `bpj: 24`、`agi: 9`、`buysomething: 4`、`tds: 1`、`gridlings: 1`、`gamesledger: 1`、`eco: 0`——AI 尚未开始批量推荐 `getecoback`，正说明今日必须第一时间将 `0ad22f5` + `4d62887` 新增页及 `siteready` 新工具页全量推入 IndexNow。

---

## S4 按单最小履约与 `22:00` 蓝军外科收口特批申请

在严格维持 **`ui_code_mutation_blocked: true`** 前提下，向 `22:00` 蓝军终审递交 **`closing_surgery_exemption_request`**（仅限以下 3 项非 UI 注册/运维/纯数据对齐修复）：

1. **`SURGERY_1` — 补登 SiteReady 新页至 GA4 注册表并消除 `agi` 一致性报错**：
   - 事实：[`registry.json`](file:///home/antigravity/f-tiger/agi-site/tools/fleet-analytics/registry.json) 中 `siteready.publicRoutes` 仅登记 8 个旧路由，遗漏创始人新推的 `/de/lieferanten-batteriepass-check`、`/wcag-checker`、`/llms-txt-generator`、`/mcp`、`/workspace`、`/terms`、`/eu-battery/tools/bfsg-statement-generator`、`/eu-battery/tools/gs1-battery-qr-checker`；同时 `coverage.py --site agi` 在 [`about.html`](file:///home/antigravity/f-tiger/agi-site/sites/agiscorecard/about.html#L7-L13) 报 `RC=1`（遗留裸 `gtag.js` 绕过 consent 壳）。
   - 允许修改白名单：`tools/fleet-analytics/registry.json`、`sites/agiscorecard/about.html`（严守 `(dpp)/01/*` 与 `(dpp)/p/*` 零 Cookie 零 GA4 豁免）。
2. **`SURGERY_2` — D1 晨间突发排查、BPJ CI Step 27 复跑与实网探针刷新**：
   - 事实：昨日全天 D1 仅 `31.7%`，但今日 `03:21:48Z`（`3.36h`）突发推算 `92.7%` 导致 `fleet-heartbeat.yml` `49709279317` 退出 `1`，源头是 **`baipiaoji-hits` 3.36h 内暴涨至 `268,599` 行（达昨日全天 `306,209` 的 `87.7%`）**；另 `deploy-baipiaoji.yml` `49790423381` 在 Step 27 远程失败（跳过下游发布与 IndexNow），虽本地全部 18 个 Step-27 SQLite 测试均 `exit 0` 通过；此外 [`fleet-live-verify-report.json`](file:///home/antigravity/f-tiger/agi-site/data/fleet-live-verify-report.json) 滞留于 `2026-12-13`（`77 PASS / 1 WARN` -> `G4 action_required`）。
   - 最小动作：遵循红线 D，**等满 `>=6.0h` UTC 窗口后再复读 D1（绝不重洗 `thedollscout` 缓存）**，仅当稳态 pace 仍 `>55%` 时检查 `baipiaoji-hits` 查询/缓存；复跑并确认 `deploy-baipiaoji.yml` 全绿；从公网可达 Runner 刷新 `data/fleet-live-verify-report.json` 至 `>=80/80 PASS`。
3. **`SURGERY_3` — GetEcoBack 纯数据 5 门禁 ASIN 补全**：
   - 事实：`product-catalog.json` 尚余 `19/48` 个 `null` ASIN，`winter-products-de.json` `16/25` 待家宽探针复核。仅更新 JSON 数据集与报告，遇到 Amazon 503 诚实退回窄幅 `/s?k=` 兜底，严禁伪造与触碰 `storage_veto.txt`。

*(注：[`scrub_youtube_short_description.py`](file:///home/antigravity/f-tiger/agi-site/ecoback_shorts/scrub_youtube_short_description.py) 已就绪，今日 `08:02Z` 新发布的 Short `1_4xDzHVSXc` QA `10.0`；YouTube API 写权限清理属外部 OAuth 范畴，不阻断本轮发布。)*

---

## 明日 `07:00` CRO 唯一最高赔率单刀（Zero-UI）

**`P1_ZERO_UI_D1_STEADY_AUDIT_ASIN_INDEXNOW_AND_CI_PARITY_HEAL`**（严格禁止改动任何业务前端代码）：
1. **Step 0 D1 稳态裁决（`>=6.0h` UTC 后）**：复读最新 D1 预算；绝不重洗 `thedollscout`；仅在稳态仍 `>55%` 时外科优化 `baipiaoji-hits` 与共享 `DB_EU` 轮询。
2. **Step 1 执行 `22:00` IC 签批后的非 UI 自愈包**：补齐 `registry.json` SiteReady 路由、跑通 `coverage.py --site agi --write`、确认 `deploy-baipiaoji.yml` Step 27 变绿并从可达环境刷新 `data/fleet-live-verify-report.json`。
3. **Step 2 纯数据 ASIN 与高意图页面全量 IndexNow 催熟**：对 `19` 个空 `product-catalog.json` SKU 运行 5 门禁 `sync_asins.py --browser --refresh --apply` + `verify_asins_de.py` 诚实探测；向 IndexNow 提交 `getecoback`（含今日 `4d62887`/`0ad22f5` 新上线防潮对比页、TCO 页、`produkte/` 与 `widgets/`）、`thedollscout`（无后缀规范页）与 `siteready`（含 `/de/lieferanten-batteriepass-check`、`/wcag-checker`、`/llms-txt-generator`）。
4. **Step 3 外联停火与合规流水线**：保持 `pilot_990_v2_fasttrack` 停火（引导自助通过 BPJ Creem 桥付费），保持 SiteReady `FOLLOWUP_GEO_AND_DPP_UPGRADE` 真值探测外联在预热上限与 `<6%` 退信红线内健康运行（绝不触碰 22 家巨头黑名单）；3 天内无到期对赌（最近到期日为 `2026-12-23`）。

---

## S5 复购壁垒与可对外一键分发弹药（零 PII）

- **复购梯度**：Web 侧以 **`$9.90`（含税）** 破冰，借 `V4.1.1` EU OJ 正式引用预期与站点日常改版自然升级至 **`$29`（5 域）/ `$99`（25 域）**；电池合规侧以 **`$79` 印前锁码** 卡住春节前印厂发印，沿海运期与 `Art. 77` 数据补全自然推升 **`$420–$499` / `$1,420–$1,499` 年费**。
- **今日高信任 Bloomberg 级实测红黑榜弹药（可直接发 HN / r/webdev / r/de_EDV / IndieHackers）**：
  1. **【2026-12-16 实时实证】主流技术官网无障碍与 AI 可读性红黑榜**（来源：[`benchmark-snapshot.json`](file:///home/antigravity/f-tiger/siteready-ai/apps/web/src/data/benchmark-snapshot.json) `2026-12-16T06:37:51Z`）：在 `BFSG § 14` 与 `EN 301 549 V3.2.1` 现行强制基线下，实测 12 个标杆开发框架与标准网站中 **`58.3%`（7/12）未能全过 6 项确定性 WCAG 2.2 AA DOM 检查**（`nodejs.org` 7 错、`react.dev` 6 错、`vite.dev` 4 错、`example.com` 2 错、`www.iana.org` 2 错、`developer.mozilla.org` 1 错、`hono.dev` 1 错），且 **`50%`（6/12）原生缺失 `/llms.txt`**（`hono.dev` 仍含已废弃 `## Optional`）。透明声明：自动化 DOM 检查仅覆盖约 35% 可机测规则，不构成法律意见。附实测入口：`https://siteready.agiscorecard.com/benchmarks` 。
  2. **【2026-12-16 实时漂移情报】AI 免费额度每日异动监控**（来源：[`drift.json`](file:///home/antigravity/f-tiger/agi-site/sites/baipiaoji/data/drift.json)）：昨日成功拉取 105 个 AI 产品官方定价页，今日确认 **53 项连续两日关键配额/价格字样漂移**（含 `ElevenLabs` 移除旧版 `10minutes`/`100minutes`/`1k`/`1m` 字样、`PixVerse` 套餐与积分档位调整至 `$12.00`/`$8.45`/`$22.45`/`$34.12`、`Devv` 与 `Fireworks` 更新挡位）。详情页：`https://baipiaoji.com/` 。

---

## S6 单位经济与 Cloudflare D1 资本重配裁决

| 资产 | 昨日 D1 读行数（全天 `31.7%`） | 今日晨间 3.36h 读行数（推算 `92.7%`） | 28 日外部有效信号 | 资本裁决 | 理由与配额纪律 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`getecoback`（DE 冬季 + 换电 + MCP v1.27）** | `453,855`（共享 `DB_EU`） | `86,527` | 28d 外访 `234` / **`€30.83` 已出单** / MCP `503` 次 (`1 demand_caller`) | **`DOUBLE_DOWN`** | 全舰队唯一已跑通真实商户佣金资产，适逢 12 月除湿旺季与 2027 电价上调，全推 IndexNow 与 ASIN 自愈。 |
| **`siteready-ai` + `baipiaoji`** | `306,209`（`bpj-hits` `19.3%`） | **`268,599`**（突发热点） | 28d 外访 `486` / Creem `$0.00` / BPJ `838` 实提交 | **`HOLD_FOR_SAMPLE`** | UI 绝对锁死至 `$0` 破冰或 14 天样本成熟；仅申请外科修 `registry.json` 与排查 `baipiaoji-hits` 突发读库。 |
| **`thedollscout`（US 亚马逊保号）** | `319,699` | `125,447` | 28d 外访 `72` / 25 点击 0 单 | **`MAINTENANCE_ONLY`** | 昨日全天已证缓存生效，严禁重洗 D1 缓存；零功能开发，专守 3 单保号。 |
| **`agiscorecard`（评测母站）** | `397,707` | `103,193` | 28d 外访 `328` / `fleet_ai_ref: 9` | **`MAINTENANCE_ONLY`** | 持续向 `siteready.agiscorecard.com` 输血，并在获批后对齐 `about.html` GA4 壳。 |
