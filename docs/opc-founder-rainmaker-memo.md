# OPC V23 逆向商业飞轮作战备忘录（21:00 Commercial Flywheel Rainmaker Memo）

- **剧本版本与编号**：`schema_version: 23` · `rainmaker-v23-2026-12-09`
- **三院协同节律**：`21:00` 开拓院（Rainmaker 六步逆向侦察与弹药预装）→ `22:00` 监察院（Blue-Team IC 反作弊终审与司法锁签发）→ `07:00` 执行院（Morning CRO 领命单刀履约）
- **当前绑定蓝军军令**：`ic-2026-12-09-2200-v12`（`directive_mode: CODE_FREEZE_DISTRIBUTION_ONLY`）
- **本轮强制执行航道（`execution_lane`）**：**`ZERO_UI_DATA_AND_DISTRIBUTION_ONLY`**（双仓前端 HTML / CSS / TSX / 网页文案 / 价格 100% 冻结，仅允许零 UI 数据补齐与既有水道分发）
- **取证账本绑定**：`data/opc-founder-scout.json`、`data/opc-founder-playbook.json`（零外部依赖、零真实客户 PII）

---

## 一、 十位亿万富翁六步逆向商业飞轮（`S1 → S6`）实盘穿透诊断

### `S1` 流血痛点与饥饿买单人捕捉（Blakely / Graham / PULL）
1. **欧盟法定合规 `T-7` 天生死窗（`CRITICAL_7D_COUNTDOWN`）**：距离 **`2026-12-16` 欧盟官方公报援引 `EN 301 549 v4.1.1`** 仅剩 **`7` 天**，叠加德国网店 `BFSG § 14` 缺失 `Barrierefreiheitserklärung` 警告函（Abmahnungen）高压——欧洲电商与代建站 Agency 急需的是“今天就能挂上页脚的线上真实 DOM 实测双语法定无障碍声明”，绝非已被 Coding Agent 免费吞噬的独立 `llms.txt`。
2. **白嫖计高意向同域创始人现成鱼塘**：真实工具提交池累计 `676+`（边端实时 `683`），其中严格同域创始人待触达存量 **`191` 家**（`pilot_990_v2_fasttrack` 新活动已发 `0/30` 封，跨批次 SHA-256 永久去重 + 30 封零转化硬熔断护航）。
3. **德国冬季寒潮飙升但未直链吃透的 8 款流血型号**：`winter-products-de.json` 共 `29` 款冬季刚需品（已通过 `storage_veto.txt` 储能/阳台光伏硬清洗），已核验 `/dp/` 直链 `21` 款，仍有 **`8` 款高意图型号处于 `asin: null` 搜索兜底**（头号缺口为需求飙升 **`+19250%` 的 `Bosch Dry 4000`**，以及 `Trotec TTK 127 E / 52 E / 66 E`、`MeacoDry Arete One 20L`、`Stadler Form Lukas`、`TP-Link Kasa KE100`、`ThermoPro TP50`）。

### `S2` 不可拒绝要约与前置验钞生死门（Bezos Working Backwards / Hormozi / Cuban）
1. **收银机穿透取证（`cash_register_forensics`）**：
   - Creem 实付净额 **`\$0.00`**（`verifiedPaidOrders = 0`；已强制剥离 `1` 单 `100%` 全免折扣码测试单 `zeroDollarTestOrPromoOrders = 1`）。
   - SiteReady 7 天内已出现 **`2` 次外部结账拉起（`starter` `\$9.90` 1 次 + `pro` `\$29` 1 次，`externalCheckoutErrors = 0`）**，扣除上述 1 次 `\$0` 核销后存在 **`1` 次真实收银台未完付意向**；双仓 4 款主力商品现已全量切换 Creem **`tax_mode: "inclusive"`（含税一口价，消除欧盟 `+19% VAT` 最后一秒跳涨）+ `abandoned_cart_recovery_enabled: true`（官方弃单邮件自动召回）**。
2. **置顶警报：`CRITICAL_HUMAN_CASH_BLOCKER`（3 项仅需人类 CEO 15 分钟即可开闸的真钱卡点）**——详见第二部分「弹药包 ①」。
3. **前置验钞通行证裁决**：
   - `getecoback` 德站冬季与换电线：**PASS**（已验 `€30.83` / `20` 件实销佣金，放行 ASIN 数据自愈与 IndexNow）；
   - `siteready-ai` + `baipiaoji` B2B 线：**仅放行零 UI 水道分发**（`?url=` 预填深链 + S-Tier v2 30 封样本验证，禁止盲改 UI）；
   - 一切新域名 / `probes-rising` 新赛道（`mattress fiberglass` 等）：**FAIL 验钞门**，代码层硬拦截禁止进入 `S4`。

### `S3` 既有水道截流与零阻尼两步直付（Thiel / Musk 5-Step Delete / Huang）
1. **砍掉“手动敲网址”摩擦**：SiteReady 7d 外部手动扫描仅 `1` 次（甚至低于直奔价格页拉起结账的 `2` 次），证明让忙于业务的创始人自己复制粘贴 URL 损耗极大——所有外发触达一律强制采用 **`https://siteready.agiscorecard.com/?url=https%3A%2F%2F{{founder_domain}}`** 预填免输入两步直达深链。
2. **90%+ MCP 爬虫泡沫剥离**：`siteReadyMcp7d` 账本中 `381/416`（`91.59%`，实时边端 `533/590 = 90.34%`）全是注册表爬虫的 `initialize` + `tools/list` 空握手；**唯一有效北极星是真实业务审计调用 `actualAuditToolCalls`（已从 `5` 次升至 `11` 次，含 `4` 次主动调取 `get_fix_pack_options` 付费方案）**。
3. **德美双站高 `/dp/` 直链水道就绪**：德站核心页 `/dp/` 覆盖率 **`69.7%`**（`83 dp / 36 search, 43 unique ASINs`），美站核心页 **`82.8%`**（`82/99 dp, 35 unique ASINs`，失效 404/400 死链已暴跌 `-91% / -97%`，两站物理域名严格隔离），具备立即通过 IndexNow 催熟搜索收录的水道条件。

### `S4` 按单最小成品履约门禁（Tobi Lütke / Christensen JTBD）
- 受 `CODE_FREEZE_DISTRIBUTION_ONLY` 约束，`allowed_manufacturing_scope` 硬锁为 **`ZERO_UI_DATA_AND_DISTRIBUTION_ONLY`**，`ui_code_mutation_blocked = true`。
- 收银探针 `externalCheckoutErrors = 0` 且双轨健康，`closing_surgery_exemption_request = null`（无需申请破冰改码豁免）。

### `S5` 复购锁客与专有数据终端壁垒（Benioff / Bloomberg / Helmer 7 Powers）
- **阶梯扩张就绪**：`\$9.90` 单站 48h 快照钩子 → `\$29` 5 域 Indie Pro 永久 License Key → `\$99` 25 域 Agency 批量合规包（单域仅 `\$3.96`），配合白嫖计 `\$0` 反向徽章攒高域名 DR。
- **Bloomberg 式一手实测异动武器**：只读提取 `../siteready-ai/apps/web/src/data/benchmark-snapshot.json`（12 个全球顶级标准组织与主流前端框架官网实测）——在 `2026-12-16` 欧盟新标前夕，**高达 `66.7%`（`8/12`）的标杆技术官网未能通过最基础的自动化 WCAG 2.2 AA DOM 检测**（`nodejs.org` 检出 `7` 处错误、`react.dev` `6` 处、`vite.dev` `4` 处，连 `w3.org` 与 `developer.mozilla.org` 各有 `1` 处 DOM 违规；同时 `50.0%` 缺失原生 `/llms.txt`）。

### `S6` 单位经济冷血裁决与资本重配（Munger / Buffett）
- **D1 快照时效防误判**：当前仓内 `data/fleet-d1-budget.json` 生成于 `04:17Z`，早于 `08:59Z` `agiscorecard` `1800s` 缓存上线时间（`snapshot_predates_latest_cache_fix = true`），明早严禁拿旧快照盲目重改已缓存接口。
- **四大资产冷血分级**：
  - `DOUBLE_DOWN`：**`getecoback`（德国冬季除湿采暖 + `EnWG § 20a` 换电 CPA）**
  - `HOLD_FOR_SAMPLE`：**`siteready-ai` + `baipiaoji`（UI 冻结，全力推 30 封 S-Tier v2 队列与基准帖引流攒够 `N >= 50`）**
  - `MAINTENANCE_ONLY`：**`thedollscout`（仅保美区 180 天满 3 单拿 PA-API，零新功能开发）**、**`agiscorecard`（控 D1 读配额 `<=50%`，向 `siteready` 导流）**

---

## 二、 即拿即用三件套作战弹药库（明早 `07:00` CRO 与人类 CEO 直接执行）

### 弹药包 ①：人类 CEO 15 分钟三大确定性现金解锁清单（`CRITICAL_HUMAN_CASH_BLOCKER`）
1. **［5 分钟 · 即刻解锁 `€30.83` 已赚净佣金］** 登录 **Amazon.de PartnerNet（`getecoback-21`）**，完成收款银行（SEPA/Payoneer）与税务核对清单，解除 `20` 件已发货订单的 `payout_blocked` 锁定。
2. **［5 分钟 · 解除美区税务冻结并核实保号死线］** 登录 **Amazon.com Associates（`ecoback0d-20`）**，在线签署非美居民 `W-8BEN` 电子税务表（消除 `Steuerdaten unvollständig`），并记下 `180` 天凑满 `3` 单的精确截止日。
3. **［5 分钟 · 开启单笔 `€20~€70` 德国换电高 CPA 水龙头］** 在 **Verivox / Tarifcheck / CHECK24** 联盟后台复制电力比价推广链接，粘贴进 `sites/getecoback/data/energy-partner.json` 的 `"partnerUrl"` 字段——全站 3 个电费/采暖计算器无需改任何前端代码即刻激活出站高额分佣。

### 弹药包 ②：明早 `07:00` CRO 零 UI 数据自愈与 IndexNow 水道推送指令
1. **德国冬季 8 款缺 ASIN 痛点型号门禁刷新**（严禁伪造，503 则保留诚实搜索链，严守 `storage_veto.txt`）：
   ```bash
   python3 sites/getecoback/tools/sync_asins.py --refresh --apply
   # 重点核验 8 款缺口：Bosch Dry 4000 (+19250%)、Trotec TTK 127 E / 52 E / 66 E、
   # MeacoDry Arete One 20L、Stadler Form Lukas、TP-Link Kasa KE100、ThermoPro TP50
   ```
2. **德 / 美 / SiteReady 高转化核心页 IndexNow 催熟清单**（严格分域名隔离提交）：
   - `getecoback.com`：`/`、`/produkte.html`、`/go.html`、`/guide/luftentfeuchter-keller.html`、`/guide/infrarotheizung-ratgeber.html`、`/guide/midea-portasplit-ausverkauft-alternativen.html`、`/guide/stromkosten-rechner.html`、`/guide/heizkosten-vergleich-rechner.html`
   - `thedollscout.com`：`/`、`/guides/`（及美区高直链潮玩防伪/收纳指南页）
   - `siteready.agiscorecard.com`：`/`、`/benchmarks`、`/pricing`、`/pricing.md`

### 弹药包 ③：高信任逆向要约模板 + Bloomberg 式一手实测社区帖草稿（零客户 PII）

#### A. S-Tier 创始人逆向要约触达模板（先白送价值 + 免输入深链 + 徽章/`\$9.90` 二选一）
- **Subject**：`[BaiPiaoJi] {{tool_name}}收录进度与 {{founder_domain}} 的 {{issue_count}} 项欧盟 BFSG / 无障碍预检发现`
- **Body**：
  > 你好 {{tool_name}} 团队：
  >
  > 1. **先奉上实测结果（无需注册）**：你的免费额度词条已进入白嫖计收录队列。顺带用我们的无状态引擎对 `https://{{founder_domain}}` 做了一次 1.5 秒公开页面预检——在 `2026-12-16` 欧盟 `EN 301 549 v4.1.1` / 德国 `BFSG § 14` 法定节点前，检出了 **{{issue_count}} 项机器可测 DOM / 元数据待完善项**。
  > 2. **免输入一键查看你的预检摘要（已预填你的域名）**：
  >    `https://siteready.agiscorecard.com/?url=https%3A%2F%2F{{founder_domain}}&utm_source=baipiaoji&utm_medium=email_s30`
  > 3. **白嫖计收录提速二选一（完全自愿，普通免费队照常保留）**：
  >    - **`\$0` 反向徽章快车道（7 天优先核验 + 永久 `dofollow` 权重外链）**：在官网页脚挂上 Verified 徽章后，点此免登录实时核验自动入队：`https://baipiaoji.com/submit?check=https%3A%2F%2F{{founder_domain}}`
  >    - **`\$9.90`（含税一口价）48 小时极速人工核验 SLA + 14 天类目置顶新品卡**：若核实免费额度不达标拒绝收录，**100% 原路全额退款**：`https://baipiaoji.com/advertise?url=https%3A%2F%2F{{founder_domain}}`

#### B. Bloomberg 式外部技术社区（HN / Reddit `r/webdev` & `r/de_EDV` / IndieHackers）一手实测数据帖草稿
- **标题**：`7 days before the EU cites EN 301 549 v4.1.1 (Dec 16): 66.7% (8/12) of flagship web framework & standards homepages fail basic automated WCAG 2.2 AA DOM checks`
- **正文核心数据骨架**：
  > With Germany's BFSG warning letters (*Abmahnungen*) targeting missing *Barrierefreiheitserklärungen* and the EU Official Journal citation window for EN 301 549 v4.1.1 arriving on Dec 16, 2026, we ran a stateless live DOM benchmark across 12 flagship developer & web-standards homepages (`w3.org`, `developer.mozilla.org`, `nodejs.org`, `react.dev`, `vite.dev`, `astro.build`, `svelte.dev`, `hono.dev`, `python.org`, `iana.org`, etc.):
  > - **8 of 12 (`66.7%`) triggered machine-testable WCAG 2.2 AA DOM errors** (`nodejs.org`: 7 errors, `react.dev`: 6 errors, `vite.dev`: 4 errors; even `w3.org` and `developer.mozilla.org` had 1 automated DOM violation each).
  > - **Only 4 of 12 (`astro.build`, `svelte.dev`, `python.org`, and our control site)** scored 0 automated DOM errors (`python.org` still raised 6 warnings).
  > - **6 of 12 (`50%`) still ship no `/llms.txt`**, and 1 (`hono.dev`) still uses the deprecated `## Optional` section under the Nov 2026 v2.1 spec.
  > - Full reproducible live table (zero login, zero tracking): `https://siteready.agiscorecard.com/benchmarks`
  > - *Methodology & Legal Scope Disclaimer*: Automated DOM checks cover ~35% of machine-testable WCAG 2.2 AA rules and are not legal advice; full EN 301 549 / BFSG conformance still requires manual keyboard and screen-reader verification.
