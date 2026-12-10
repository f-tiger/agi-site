# OPC V23 逆向商业飞轮作战备忘录（21:00 Rainmaker Council · 2026-12-10）

- **剧本版本与编号**：`schema_version: 23` · `rainmaker-v23-2026-12-10`（生成于 `2026-12-10T13:06Z` = 北京时间 `21:06`）
- **三院协同节律**：`21:00` 开拓院（S1–S6 逆向商业侦察与弹药预装）→ `22:00` 监察院（Blue-Team IC 反作弊终审与司法锁签发）→ `07:00` 执行院（Morning CRO 领命单刀履约）
- **当前绑定蓝军军令**：`ic-2026-12-09-2200-v12`（`directive_mode: CODE_FREEZE_DISTRIBUTION_ONLY`）
- **本轮强制执行航道（`execution_lane`）**：**`ZERO_UI_DATA_AND_DISTRIBUTION_ONLY`**（双仓前端 HTML / CSS / TSX / 网页文案 / 价格 **100% 冻结**，`ui_code_mutation_blocked = true`）
- **取证账本绑定**：[`data/opc-founder-scout.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-founder-scout.json)、[`data/opc-founder-playbook.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-founder-playbook.json)（零外部依赖、零真实客户 PII）

---

## 一、 今晚实盘真话与数据源时效审计（Truth-First Scorecard）

1. **现金收银台真话（`amount_paid > 0` 硬口径）**：
   - **Creem 实付净额仍为 `\$0.00`**（`verifiedPaidOrders = 0`，已剥离 `1` 单 `\$0` 促销测试单 `zeroDollarTestOrPromoOrders = 1`）。
   - **SiteReady 7d Web 漏斗**：外部结账拉起 **`2` 次**（`starter` `\$9.90` + `pro` `\$29`，`externalCheckoutErrors = 0`），扣除测试单后仍有 **`1` 次真实未完付弃单**；但外部手动扫描停留在 **`1` 次**、`email_s30 = 0`。
   - **BaiPiaoJi**：真实工具提交量在官方只读端点数上已从 **`691 → 700`（`+9`）**，但 `badgeVerifiedCount = 0`、`ad_web3_orders = 0`、`bpjCardDraftsCreated = 0`。
   - **Amazon DE / US**：`getecoback` 累计已赚 **`€30.83`**（20 件连带成交，Direct 仍为 `0`，且因收款/税务表未核对锁定后台）；`thedollscout` 美区 **`0/3` 单**且 28d 联盟点击 **`0`**。
2. **数据快照滞后与 `2026-12-10T13:02Z` 实网只读对照**：
   - 仓内 [`data/cmo-monitor/latest.json`](file:///home/antigravity/f-tiger/agi-site/data/cmo-monitor/latest.json) 停在 `2026-12-09T20:45:24Z`、[`data/fleet-d1-budget.json`](file:///home/antigravity/f-tiger/agi-site/data/fleet-d1-budget.json) 停在 `2026-12-09T22:58:28Z`（**早于今日早间 CRO 提交 `ea59ee5` 的 `thedollscout` 1800s 缓存修复 9 分钟**），今日 UTC 尚未有新的 GitHub Actions 自动推送。
   - **实网只读公共端点（`2026-12-10T13:02Z`）**显示：SiteReady MCP 外部总调用 **`681 → 942`**，其中 **`851` 次（`90.34%`）为注册表爬虫空握手（`initialize: 395` + `tools/list: 456`）**，真实业务审计调用 **`12 → 15` 次（`1.59%`：`audit_site_readiness: 8`, `get_fix_pack_options: 6`, `preview_llms_txt: 1`）**；`getecoback` 28d `human_pv = 847`（`search: 255`）、`affiliate_click_28d = 23`（`product: 4` vs `search: 19`，**`82.6%` 出站点击仍被迫走 `/s?k=` 搜索兜底**）；`thedollscout` 28d `human_pv = 2,664`、`affiliate_click_28d = 0`。
3. **递交 `22:00` 蓝军监察院的冻结边界告警**：
   - 今早 `ea59ee5`（`2026-12-09T23:07:35Z`）严守零 UI 修改完成了 `thedollscout` D1 1800s 缓存急救；但 `11:48Z` 的 Shorts v3 升级提交 `a32c6ef` 同步修改了 `sites/getecoback/site/go.html` 与 `build_go_hub.py`（叠加 `c198caa` 更新 `thedollscout/series.html`），导致 `agi_site_72h.ui_copy_distinct_utc_dates` 跨满 **`2026-12-08 / 09 / 10`** 三日。
   - **本委员会强烈建议 `22:00` 蓝军明日继续锁定 `CODE_FREEZE_DISTRIBUTION_ONLY`**，严禁 `07:00` CRO 触碰任何站点前端 HTML / CSS / TSX / 文案 / 定价！

---

## 二、 十位亿万富翁六步逆向商业飞轮（`S1 → S6`）穿透与在 `S2` 枪毙的伪需求

### `S1` 流血痛点捕捉（PULL · Blakely / Graham）
1. **欧盟 `EN 301 549 V4.1.1` 预期援引日倒计时 `T-6` 天（`2026-12-16` · `CRITICAL_7D_COUNTDOWN`）**：
   - 外部实证核验：欧盟委员会 [AccessibleEU Centre](https://accessible-eu-centre.ec.europa.eu/content-corner/news/european-accessibility-standard-en-301-549-has-been-updated-2026-09-07_en) 与 [ETSI 官方标准文本](https://www.etsi.org/deliver/etsi_en/301500_301599/301549/04.01.01_60/en_301549v040101p.pdf) 确认，`EN 301 549 V4.1.1 (2026-09)` 已将第 9/10/11 章对齐 **WCAG 2.2 AA** 并新增直接映射 **欧盟无障碍法案（EAA, Directive (EU) 2019/882）** 的 `Annex ZB`；爱尔兰国家残障局（NDA）等行业资料（[accessibility.build](https://accessibility.build/blog/en-301-549-v4-1-1-wcag-2-2-eaa)）预期欧委会官方公报（OJ）援引窗落在 **2026 年 12 月 16 日**。*诚实边界*：在 OJ 正式援引前，`V3.2.1` 仍是现行法律推定合规基线；德国网站另受 `BFSG § 14` 与反馈机制约束（[Bundesfachstelle Barrierefreiheit](https://www.bundesfachstelle-barrierefreiheit.de/DE/Fachwissen/Informationstechnik/EU-Webseitenrichtlinie/Feedbackmechanismus/feedbackmechanismus-anforderungen_node)）。
2. **白嫖计现成同域创始人池**：`total_real_submissions = 691`（边端 `700`），严格同域 S-Tier 待发存量 **`187–191` 家**，`pilot_990_v2_fasttrack` 等待跨日 UTC 窗口首轮验证与 30 封熔断监控。
3. **德国深冬高电价与 `8` 款缺 `/dp/` 刚需型号**：
   - 外部实证核验：德国 2026 年标准居民电价高达 **`37.00 ct/kWh`（基础供电均价 `37.28 ct/kWh`）**，而新户对比价可低至 **`24–32.71 ct/kWh`**（[maxstrom.de](https://www.maxstrom.de/stromvergleich/)、[checkalle.de](https://checkalle.de/stromvergleich/)），在 `EnWG § 20a` 工作日 24 小时换电规则下具备强换电刚需。
   - [`sites/getecoback/data/winter-products-de.json`](file:///home/antigravity/f-tiger/agi-site/sites/getecoback/data/winter-products-de.json) 中 `21/29` 款已稳定 `/dp/` 直链，其余 **`8` 款因 Amazon.de 对数据中心返回 `503` 卡在 Gate 2**：`asin-sync-report.json` 实际上已用 SERP 找出了全套候选 ASIN（头号飙升 `+19250%` 的 **`Bosch Dry 4000` [`B0HNBRS2LM`]**、`Stadler Form Lukas` [`B0HMRMFB72`]、`MeacoDry Arete One 20L` [`B0HTPHTF4V`]、`TP-Link Kasa KE100` [`B0HMFZR6NS`]、`Trotec TTK 127 E` [`B0DG5YQM6P`]、`Trotec TTK 52 E` [`B0HTDQNZZY`]、`Trotec TTK 66 E` [`B0HKNLBM15`]、`ThermoPro TP50` [`B0FQ62QLJC`]），全部卡在 Amazon `503` 无法过活体 `/dp/` 200 门禁。

### `S2` 验钞生死门与今晚被直接枪毙的伪需求（Working Backwards / Bezos / Cuban）
- **被 `S2` 枪毙的 5 类伪需求（禁止进入 `S4` 造码）**：
  1. **枪毙 `KILL_STANDALONE_LLMSTXT_TOOL`**：单卖独立 `llms.txt` 生成器没有护城河（Coding Agent 原生一句生成，且无痛感），只保留作为 **欧盟 `BFSG § 14` + 真实 DOM 无障碍预检包** 的附带交付物。
  2. **枪毙 `KILL_SPECULATIVE_UI_COPY_PRICING_REBUILD`**：在 SiteReady `externalScansOk = 1 < 50`、白嫖计 v2 发信 `0/30` 样本未满前，禁止任何首页/定价页/回执卡 UI 改版。
  3. **枪毙 `KILL_NEW_NICHES_OR_DEAD_SUBSITES`**：`probes-rising.json` 中的 `mattress fiberglass (+118200%)`、`counterfeit makeup`、`leg compression boots` 与 `probes-de-rising.json` 的 `matratze mit fiberglas` 均无验钞信号且违反 30 天零扩张铁律，一律“只看不动”。
  4. **枪毙 `KILL_VANITY_MCP_HANDSHAKE_AND_ZERO_PROMO_SIGNAL`**：严禁把 `851` 次 MCP 注册表空握手或 `1` 单 `\$0` 促销解锁当成转化；严禁为美区 `thedollscout` 开发任何新功能（仅限 `82.8% /dp/` 自然搜索凑满 3 单保号）。
  5. **枪毙 `KILL_PRE_FIX_D1_PANIC_REFACTOR`**：`fleet-d1-budget.json`（`2026-12-09T22:58:28Z`）早于 `ea59ee5`（`23:07:35Z`），未见跨日后新快照前，严禁重复折腾已缓存的 D1 接口。

### `S3` 既有水道截流与零阻尼入口（Thiel / Musk / Huang）
- 所有外发触达强制使用免手输 **`?url=https%3A%2F%2F{{founder_domain}}`** 深链（2 步直达缺口预览 → 含税一口价结账），消除 `scans = 1` 的手输损耗。
- **修正既有水道 URL 死链隐患**：清理了此前剧本中不存在的 `https://thedollscout.com/guides/` 路径，改用实盘验收过 `/dp/` 的 5 个真实页面（`/`、`/shop.html`、`/brands/labubu.html`、`/brands/sonny-angel.html`、`/fake-check.html`）；德站同步纳入 **`https://getecoback.com/guide/schimmel-am-fenster.html`**（对应 **3 天后即 `2026-12-13` 到期的赌注 `eco-schimmel-fenster-1213`**）。

### `S4` 最小成品履约门禁与明日 `07:00` CRO 唯一最高赔率单刀（Lütke）
- `closing_surgery_exemption_request = null`（收银台零报错、双轨健康，无需申请破冰改码豁免）。
- **明日 `07:00` CRO 唯一最高赔率单刀（`P1_ZERO_UI_DE_WINTER_ASIN_AND_HIGH_DP_INDEXNOW`）**：
  1. **Step 0（防误判门禁）**：先核对 [`data/fleet-d1-budget.json`](file:///home/antigravity/f-tiger/agi-site/data/fleet-d1-budget.json) 的 `generated` 时间戳是否晚于 `2026-12-09T23:07:35Z`（`ea59ee5`）；若仍为旧快照或已回落 `<= 55%`，严禁重改 D1 缓存。
  2. **Step 1（纯数据单刀，零 UI 改动）**：运行 `python3 sites/getecoback/tools/sync_asins.py --browser --refresh --apply` 尝试突破上述 8 款冬季除湿/温控 SKU 的 Gate 2（遇 Amazon `503` 绝不硬写伪 ASIN，维持诚实 `/s?k=` 兜底，严守 `storage_veto.txt`）；**并将德站（含 `/guide/schimmel-am-fenster.html`）、美站真实高 `/dp/` 页与 SiteReady `/benchmarks`、`/pricing` 批量推送 IndexNow**；核验 `pilot_990_v2_fasttrack` 跨日自动发信与 `eco-schimmel-fenster-1213`（`2026-12-13` 到期）前置监测。

### `S5` 复购阶梯与 Bloomberg 一手实测武器（Benioff / Bloomberg / 7 Powers）
- 价格阶梯维持 `\$9.90`（单站 48h 含税钩子）→ `\$29`（5 域 Indie Pro）→ `\$99`（25 域 Agency，单域 `\$3.96`），配合白嫖计 `\$0` 反向徽章推高 DR。
- **今日（`2026-12-10T04:15:44Z`）最新自动实测红黑榜**（来自 `../siteready-ai/apps/web/src/data/benchmark-snapshot.json`）：`12` 个旗舰标准与前端框架官网中仍有 **`8/12（66.7%）` 未通过自动化 WCAG 2.2 AA DOM 基础检测**（`nodejs.org` 7 错、`react.dev` 6 错、`vite.dev` 4 错、`example.com` 2 错、`iana.org` 2 错、`w3.org` / `developer.mozilla.org` / `hono.dev` 各 1 错），`6/12（50%）` 仍缺原生 `/llms.txt`。

### `S6` 单位经济与冷血资本重配（Munger / Buffett）
- `DOUBLE_DOWN`：**`getecoback`**（唯一已验证商家实销 `€30.83`，28d 外部访问 `257`，冬季除湿峰值 + `€20–€55+` 换电 CPA）
- `HOLD_FOR_SAMPLE`：**`siteready-ai + baipiaoji`**（UI 锁死，仅推无代码 `?url=` 触达与实测红黑榜引流至 `N >= 50`）
- `MAINTENANCE_ONLY`：**`thedollscout`**（1800s 缓存已部署，零新功能，靠既有 `82.8% /dp/` 凑满 3 单保号）、**`agiscorecard`**（控 D1 配额 `<=50%`，向 `siteready` 导流）

---

## 三、 给人类 CEO 的 3 张 `<= 10` 分钟确定性拿钱行动卡（`CRITICAL_HUMAN_CASH_BLOCKER`）

1. **【卡 1 · 5 分钟 · 立即提现 `€30.83`】Amazon.de PartnerNet 收款解除**
   - 登录 **Amazon.de PartnerNet**（追踪码 `getecoback-21`），完成 SEPA/Payoneer 收款账户与税务核对清单（`Complete your onboarding checklist`），直接释放已发货 `20` 件商品的 `€30.83` 净佣金。
2. **【卡 2 · 5 分钟 · 解除税务冻结与保号防线】Amazon.com Associates W-8BEN**
   - 登录 **Amazon.com Associates**（追踪码 `ecoback0d-20`），在线提交非美税务表 `W-8BEN`（消除 `Steuerdaten unvollständig`），并记录 `180` 天内凑满 `3` 个合格订单解锁 PA-API 的精确截止日（当前 `0/3`）。
3. **【卡 3 · 5 分钟 · 一键开闸每单 `€20–€55+` 德国换电高佣水龙头】Verivox 联盟直链**
   - 打开 [**Verivox 官方合作计划页**](https://www.verivox.de/partnerprogramm/)（页面明示 **2 分钟免费注册、个人或企业网站主均可加入、支持 Textlinks/Click-outs、无最低门槛满 `€1` 即月结**；第三方联盟平台 [100partnerprogramme.de](https://www.100partnerprogramme.de/p/verivox-de-4739/) 显示电/气/热泵电价 CPS 最高可达 `€55.00`）。
   - 审核通过后，把 Strom Click-out 推广链接直接粘贴进 [`sites/getecoback/data/energy-partner.json`](file:///home/antigravity/f-tiger/agi-site/sites/getecoback/data/energy-partner.json) 的 `"partnerUrl"` 字段（零前端改动即刻生效）。
- *顺手加分项（若人类 CEO 在德国住宅网络下顺便核对）*：用本地浏览器打开 Amazon.de 核对上方 8 个候选 ASIN（首推 **`Bosch Dry 4000` [`B0HNBRS2LM`]**）是否为现货自营/高评分直链，可立即消除德站 `82.6%` 搜索兜底流失。

---

## 四、 现成高信任分发文案（零客户 PII，直接可用）

### A. S-Tier 创始人 Working Backwards 触达模板（占位符，零 PII）
- **Subject**：`[BaiPiaoJi Fast-Track] {{tool_name}} ({{founder_domain}}): 7d/48h review upgrade + {{issue_count}} preflight finding(s)`
- **Body**：
  > Hi {{tool_name}} team,
  >
  > 1) **Value delivered first**: Your free-tier entry is queued on BaiPiaoJi, and our lightweight stateless preflight spotted **{{issue_count}}** machine-testable DOM/metadata gap(s) on `https://{{founder_domain}}` (ahead of the expected 2026-12-16 EU OJ citation of EN 301 549 v4.1.1 / German BFSG § 14).
  >
  > 2) **Zero-typing live preview (prefilled for your domain)**:
  > `https://siteready.agiscorecard.com/?url=https%3A%2F%2F{{founder_domain}}&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=pilot_990_v2_fasttrack`
  >
  > 3) **Pick your BaiPiaoJi review track (optional — free queue stays open)**:
  > - **\$0 Reverse-Badge Fast-Track (7-day priority review + permanent dofollow link)**: paste the Verified snippet and click instant verify at `https://baipiaoji.com/submit?check=https%3A%2F%2F{{founder_domain}}&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=pilot_990_v2_fasttrack#vendorBadgeTrack`
  > - **\$9.90 (VAT-inclusive) 48h Express Human Audit SLA + 14-Day Category Top Card** (100% full refund if free tier fails verification): `https://baipiaoji.com/advertise?source=email_s30&fasttrack=1&domain={{founder_domain}}&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=pilot_990_v2_fasttrack#adForm`

### B. Bloomberg 式实测数据社区帖草稿（HN / Reddit `r/webdev` & `r/de_EDV` / IndieHackers）
- **Title**：`6 days before expected EU OJ citation of EN 301 549 v4.1.1 (Dec 16): 66.7% (8/12) of flagship web framework & standards homepages fail basic automated WCAG 2.2 AA DOM checks`
- **Body**：
  > Ahead of the European Accessibility Act's shift toward EN 301 549 v4.1.1 (WCAG 2.2 AA alignment; V3.2.1 remains the formal Official Journal baseline until citation, expected around Dec 16, 2026 per EU/NDA notices) and ongoing German BFSG § 14 *Barrierefreiheitserklärung* scrutiny, we re-ran a stateless live DOM + `/llms.txt` benchmark on `2026-12-10T04:15Z` across 12 flagship web standards & framework homepages (`w3.org`, `developer.mozilla.org`, `nodejs.org`, `react.dev`, `vite.dev`, `astro.build`, `svelte.dev`, `hono.dev`, `python.org`, `iana.org`, `example.com`, `siteready.agiscorecard.com`):
  > - **8 of 12 (`66.7%`) failed machine-testable WCAG 2.2 AA DOM checks** (`nodejs.org`: 7 errors, `react.dev`: 6 errors, `vite.dev`: 4 errors, `iana.org`: 2, `example.com`: 2; even `w3.org`, `developer.mozilla.org`, and `hono.dev` each flagged 1 automated DOM error).
  > - **6 of 12 (`50%`) still lack a native `/llms.txt`**, and 1 (`hono.dev`) still uses the deprecated `## Optional` heading under the Nov 2026 v2.1 spec.
  > - Full live reproducible benchmark table (no login, no tracking): `https://siteready.agiscorecard.com/benchmarks`
  > - *Scope & Legal Disclaimer*: Automated DOM checks cover ~35% of machine-testable WCAG 2.2 AA rules and are not legal advice; manual keyboard and assistive-technology testing is required for full conformance.
