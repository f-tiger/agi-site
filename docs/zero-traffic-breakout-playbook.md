# 无流量创业产品破局复制实战手册（SiteReady AI 30 天单点打穿 SOP）

> **核心结论**：从 0 到 1 的冷启动阶段，**「你不是缺功能，也不是缺自动化基建，而是把 100% 的算力花在了 DR≈0 的自有域名内部，却把 0% 的人类信任投放到目标买家真正聚集的外部高权重阵地。」**
> 本手册提炼了 5 个与您产品形态高度同构、曾同样长期困在 0 流量泥潭并最终突破 \$500K–\$1M+ ARR 的独立产品实战经验，并将其固化为您**每天仅需 20 分钟真人执行**的标准化流水线。

---

## 一、病灶复盘：为什么 733 个 PR + 6 个站点依然只有日均 ~5 个活跃访客？

基于 `docs/opc-ga4-truth.md`（2026-12-25 去噪快照：全矩阵 28 天外部活跃仅 `274` 人、昨日 `5` 人、Creem 已结算实收 `$0`），过去阻碍破局的三个核心死结如下：

| 常见独立开发者冷启动陷阱 | 您此前的实际表现（`agi-site` 实证） | 破局者的反共识做法 |
| :--- | :--- | :--- |
| **1. 错把 DR-90 巨头的「收割打法」当成 DR-0 的「破冰打法」** | 模仿 HubSpot / Ahrefs / Wirecutter 在新域名内部连发 20 个榜单、对比页（`/vs/profound`）、A2A JSON，但在无外链权重（DR≈0）时搜索引擎根本不收录，外部曝光为 `0`。 | **在 DR<30 前停止堆砌站内空页面**；去 Hacker News / Reddit / LinkedIn / GitHub 等 DR 90+ 外部阵地发**不点外链也能看完 95% 干货**的实测数据帖，靠外部爆帖反向把权重灌回主站。 |
| **2. 迷信早期「徽章裂变飞轮」（`0 × b_c = 0`）** | 反复打磨 SVG 徽章与分享卡片，但在没有前 50–100 个真实高流量宿主嵌入之前，任何裂变系数乘以 `0` 依然等于 `0`。 | **先做不可扩展的人工「预诊断投喂」**（Senja 创始人人工送出 500 份带对方域名的具体缺陷诊断），攒够首批真实客户后裂变飞轮才会自转。 |
| **3. 6 站跨语种撒胡椒面 + 找错 B2B 触达人** | 同时维护德语除湿机、欧盟合规、美国潮玩、中美关税、中文 AI 目录、AGI 预测 6 个站；且向不懂代码的德国小网店发冷邮件，触发 `1/147 = 0.68%` 投诉熔断与德国 `UWG § 7` 风险。 | **冻结其余 5 站（`KEEPALIVE_ONLY`）**，单点压注离钱最近、有法定死线（`2027-02-18` 欧盟电池护照 + 已生效 BFSG/EAA）的 **SiteReady AI**；且找 **Web 建站代理商（1 家代理商 = 30 家客户网店）** 而非终端小店主。 |

---

## 二、5 大同构「0 流量 → 破局」标杆案例拆解与直接复制映射

### 案例 1：Senja.io（Olly Meakings & Wilson）——「500 次预诊断定制切片」破零法
- **冷启动困境**：上线后**整整 6 个月 \$0 MRR**，没有 SEO 流量，免费组件也没人嵌入。
- **破局动作**：Olly 暂停写新功能，开启 **"Roast My Landing Page"**——每天在 X、IndieHackers、Reddit 找正在发产品或问转化率的创始人，**先替对方把网页诊断完，列出 3 条对方一眼能看懂的具体缺陷**，再附上零门槛修复入口。累计手工送出 **500+ 份定制诊断**。
- **结果**：7 个月突破 \$10K MRR，随后靠首批客户嵌入的 `"Collected with Senja"` 组件自然裂变至 **\$83K/月（\$1M ARR，4 人团队）**。
- **SiteReady AI 1:1 复制**：
  - `opc_chairman_20min_ammo.py` 每天自动替您对目标域名跑完静态 HTTP 预检（抓出缺失 `aria-label` 的空链接、跳级的 `<h1->h4>`、无 `<label>` 的表单、拦截 `OAI-SearchBot` 的 `robots.txt`），并生成免重输链接 `https://siteready.agiscorecard.com/check/<对方域名>`。
  - 您只需花 **10 分钟/天**，用真人账号把这 3 条实测缺陷作为同行技术提醒发给对方。

### 案例 2：Insites（原 Silktide Prospect）& AccessGO ——「1 家建站代理商 = 30 家网店」B2B 渠道杠杆
- **冷启动困境**：向中小网店老板卖无障碍/SEO 扫描报告，老板看不懂 WCAG 2.2 DOM 树，觉得 \$29 都嫌麻烦，冷触达极易被举报垃圾邮件。
- **破局动作**：把客户画像从「网店老板」切换为 **Shopify Plus / WooCommerce / Shopware 建站代理商（Web Agencies）的技术总监/合伙人**。直接扫描代理商官网 `Case Studies / Portfolio`（客户案例墙）里的网店，告诉代理商：*「你们以前交付的老客户案例站有 11 处欧盟 EAA / BFSG 报错，拿这份免登录预检链接发给老客户，你们每单能收 €500–€1,500 的主题无障碍升级服务费。」*
- **结果**：把扫描工具从「向你要钱的推销员」变成了**「帮代理商向老客户二次收钱的印钞机」**，单次合作直接卖出 \$99–\$299 多站点代理商包，且彻底避开德国终端冷邮件红线。
- **SiteReady AI 1:1 复制**：
  - 优先锁定英国、荷兰、比利时、北欧及北美做欧盟跨境业务的 Shopify / WooCommerce 代理商（不在德国 `UWG § 7` 限制内，但他们的客户卖货到欧盟必须遵守 EAA 与 `2027-02-18` 欧盟电池法）。

### 案例 3：Starter Story（Pat Walls）& Plausible Analytics（Marko Saric）——「95% 干货留在帖内」的社区原生实证帖
- **冷启动困境**：Plausible 上线第一年长期卡在 **\$400 MRR**；Starter Story 早期在 Reddit 直接贴网站链接被版主封禁。
- **破局动作**：彻底戒掉宣传腔，改为发布**一手样本实测调查帖**（Zero-Click Native Data Post）——**把 95% 的统计结论、错误分布、自查修复步骤直接写在 Hacker News 或 Reddit 帖子正文里**，让读者不离开当前页面就能获得完整价值；仅在正文末尾或第一条评论里克制地放上开源 MIT 工具/原始 CC-BY-4.0 数据集链接。
- **结果**：Starter Story 单篇帖子最高一天涌入 **35,000 精准访客**（后成长至 160 万月访、\$1.1M+/年）；Plausible 多次登上 HN 首页并被科技媒体自然引用，域名权重飙升至 DR 70+，突破 **\$1M+ ARR**。
- **SiteReady AI 1:1 复制**：
  - 您手里已有极具新闻冲击力的一手实测库（`siteready-ai/benchmarks/eu-273-aggregate-2026.json`）：
    - 距离 `2027-02-18` 欧盟电池护照强制生效仅剩 **55 天**，抽检的 **177 家**卖电助力车/户外电源/储能电池的欧盟网店中，**`0 家（0.0%）`** 部署了合规 `/01/{gtin14}` GS1 路由；
    - 德国 BFSG 生效一年半后，**202 家**欧盟中小网店中 **89.1%** 仍找不到 §14 无障碍声明链接，**94.6%** 存在可自动检出的 WCAG 2.2 AA DOM 错误（3 家装了付费 JS 浮层插件的店铺 DOM 零错误通过率依然是 **0/3**）。

### 案例 4：Bannerbear（Jon Yongfook）& Nomad List（Pieter Levels）—— 串行单点饱和攻击
- **冷启动困境**：Jon Yongfook 连续上线 **7 个产品全部 \$0 收入**。
- **破局动作**：果断停掉前 7 个无起色项目，把第 8 个产品定位于 B2B 开发者/代理商刚需，连续几个月在 X / 社区只围绕这**唯一产品**做公开复盘（Build in Public）与客户对话，成长至 **\$630K ARR**。
- **SiteReady AI 1:1 复制**：
  - 宪章层面已将 `E1 / E3 / E4 / E5` 四站锁定为 `KEEPALIVE_ONLY`（零人工时间、零 UI 改动），未来 30 天人类注意力 **100% 只打 SiteReady AI 一口深井**。

### 案例 5：There's An AI For That & Landingfolio（Danny Postma）—— 被动外链静默副油箱
- **破局动作**：目录站/免费工具站一旦搭好自助「嵌徽章换优先展示 / 付费免排队」门禁后，即转入全自动无人值守，被动吃进其他创业者提交时带来的外链与长尾权重，不消耗创始人日常精力。
- **SiteReady AI 1:1 复制**：`baipiaoji.com` 保持 PR #726 上线的二元提交门禁自动静默运行即可，不花日常一分钟。

---

## 三、创始人每日 20 分钟实战执行 SOP（只做真人不可替代的那 5%）

每天早上（`04:15 UTC` GitHub Actions 自动刷新后），直接打开仓库中的 **[`docs/opc-chairman-daily-20min-ammo.md`](./opc-chairman-daily-20min-ammo.md)**：

### ⏱️ 第 1–10 分钟：发出 3 条「带真实 DOM 缺陷证据」的同行预检（Slot A）
1. 看当日自动生成的 **Card #1（建站代理商）**、**Card #2（欧盟跨境/电池类独立站）**、**Card #3（实时公开求助帖）**。
2. 先点击每张卡上的 `Zero-Re-Entry Check URL`（形如 `https://siteready.agiscorecard.com/check/<domain>`），花 10 秒确认线上页面打开即展示该域名诊断结果。
3. 去 LinkedIn（找该代理商 Technical Lead / Founder 动态评论或连接留言）、X（引用或回复公开建站讨论）或 GitHub/HN 原帖，粘贴 `Copy-Paste Peer Engineering Draft`（发出前可按对方最新一句话微调开头 5 个词，真人感拉满）。
4. **随时狙击模式**：当您在刷 X / Reddit / LinkedIn 看到任何电商店主或代理商晒网站时，终端运行一行命令即可在 3 秒内拿到专属预检卡：
   ```bash
   python3 tools/fleet/opc_chairman_20min_ammo.py --url https://对方网店域名.com --live-scan
   ```

### ⏱️ 第 11–20 分钟：发布/互动 1 篇「95% 干货在帖内」的社区原生实证帖（Slot B）
按弹药单排好的 6 日轮播表（HN -> `r/shopify` -> `r/webdev` -> LinkedIn/X 代理商帖 -> `r/de_EDV` 纯德语技术讨论 -> X/IndieHackers「733 PR 砍 5 站」创始人真实复盘），每周发 3–5 篇，其余天数花这 10 分钟认真回复前一天帖子底下的每一条技术评论（评论区互动密度是 Reddit/HN/X 二次推流的第一权重）。

### 🚫 社区防删帖 / 防封号「正反话术红宝书」

| 场景 | ❌ 必死硬广句式（秒删帖 / 0 回复 / 招投诉） | ✅ 破局者高赞工程师原生句式（高信任 / 高点击） |
| :--- | :--- | :--- |
| **Reddit / HN 标题** | *"Check out SiteReady AI — the best BFSG & llms.txt compliance scanner!"* | *"We ran static DOM & GS1 checks on 202 EU online stores 55 days before the Feb 2027 Battery Passport cutoff: 0/177 battery shops passed (raw breakdown inside)"* |
| **正文放链接方式** | 第一段就放付费落地页链接，或者把核心检查清单藏在注册墙后面。 | 正文直接把 **6 类高频 DOM 错误比例 + 4 步 Liquid/HTML 修复方法**全部写透；正文末尾只放 MIT 开源 GitHub 仓库，有人在评论问在线自测时再贴 `/check/` 免登录链接。 |
| **找 Web 代理商破冰** | *"Hi, buy our \$99 accessibility audit SaaS for your agency."* | *"Hey [Name], noticed on [Client/Agency site] 5 header SVG links lack `aria-label` and headings jump H2->H5 under EN 301 549. Many UK/NL Shopify Plus agencies are using this 10s pre-check to pitch €1k EAA remediation sprints to past clients — prefilled link for your domain (no login): ..."* |
| **德国市场红线** | 爬德国网店 Impressum 邮箱群发冷推销邮件（违反德国 `UWG § 7`，触发投诉熔断）。 | **绝不向德国邮箱发未经请求冷邮件**；德语区仅在 `r/de_EDV`、LinkedIn 公开技术帖下做 **100% 纯技术数据探讨（正文零商业链接）**。 |

---

## 四、30 天生死线与果断裁决标尺（只认去噪外部真数据）

每周五对照 `docs/opc-chairman-daily-20min-ammo.md` 顶部的 **北极星真实漏斗计分板** 做一次 5 分钟复盘：

1. **Day 1 – Day 7（破冰验证期：累计发出 21 条定制预检 + 3 篇原生数据帖）**
   - **合格线**：`E2_siteready_b2b` 7 天外部真实访客从 `26` 提升至 **`>= 120`**，`sr_audit_viewed >= 50`，`sr_audit_engaged >= 15`。
   - **调整动作**：对比「代理商 1对1 预检」与「HN/Reddit 实证帖」两边带来的 `utm_medium` 停留时长，哪边能带来 `>30s` 深度阅读就将下周 70% 精力压向哪边。
2. **Day 8 – Day 14（购买意向验证期：累计 ~40 条精准预检 + 代理商二次跟进）**
   - **合格线**：`sr_pricing_cta_clicked >= 5`，收到 **`>= 2` 家建站代理商或跨境卖家的真人技术回复/咨询**。
   - **调整动作**：若预检浏览高但无人点付费包（`sr_pricing_cta_clicked < 3`），说明免费报告给得太满或付费包交付物不够「拿来即用」——立即在报告页把「可一键导入主题的修复补丁包 / 印刷级 CMYK K100 电池二维码锁码包（\$79/\$99）」前置到第一条报错旁边。
3. **Day 15 – Day 30（现金流破零裁决期）**
   - **胜出线（SCALE）**：**Creem 已结算真实订单 `> $0`**（哪怕首单 \$29 或 \$99 代理商包，即证明 0→1 商业闭环跑通，立即复制同套代理商名单放大 5 倍）。
   - **止损/换切口线（PIVOT）**：若严格执行满 60 次真人精准预检 + 8 篇实证帖后依然 `0` 付费点击，不再恋战无障碍泛需求，100% 收缩到唯一硬强制死线切口——**`2027-02-18` 欧盟电池护照跨境卖家印箱锁码（\$79 / \$499）**。
