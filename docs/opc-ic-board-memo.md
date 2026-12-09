# OPC V12 双院制投委会蓝军督察备忘录（IC Board Memo）

- **签发时间（UTC）**：`2026-12-09T10:00:00Z`（首期基线建制 · `ic-2026-12-09-v12-init`）
- **绑定军令契约**：`data/opc-ic-directive.json`
- **确定性取证输入**：`data/opc-ic-audit-input.json`（由 `python3 tools/fleet/opc_ic_audit_pack.py` 生成）
- **双院制错峰节律**：晚 `19:30` PT 蓝军投委会审计签发军令 ⇄ 早 `07:30` PT 红军 CRO 无条件领命执行单刀

---

## 一、上轮 CRO 执行审计与评级（Grade：`A-`）

- **被审提交**：`f-tiger/agi-site` `495149e`（及配套基础设施 `c2fce59`、`f-tiger/siteready-ai` `227578e`）
- **单刀纪律核查**：**合规**。早间 CRO 在发现 `data/fleet-d1-budget.json` 处于 `verdict: "error"`（昨日 `71.0%`、今日配速 `124.4%`）时，严格遵循 P0 最高优先级止血，未在配额红灯期间盲目铺摊改版，仅针对第二大耗读库 `agiscorecard-events`（昨日 `62.5` 万行）为 `/api/owner-alerts`（鉴权后 `1800s` `aggregateCache` + `ua_class='human'` 命中 `pageviews_human` 覆盖索引）与 `/api/experiment`（`300s` `aggregateCache`）加装边缘缓存。
- **反作弊阈值扫描（72h Diff Forensics）**：
  - `suspected_threshold_tampering_72h`: **`false`**（零放水）。
  - 反向收紧记录：`tools/verify_fleet_live.py` 将德国站 `/dp/` 覆盖率门禁从 `> 0` 收紧为硬指标 `>= 60.0%`（实测 `69.7%`），美区收紧为 `>= 75.0%`（实测 `82.8%`），线上 8 大模块 `80/80 PASS (WARN: 0, FAIL: 0)`。
- **扣分项（为何是 `A-` 而非 `A+`）**：D1 账单按 UTC 自然日聚合，缓存上线后的跨日真实衰减斜率需在次日快照中闭环验证；第三大耗读库 `dollscout-events`（昨日 `51.9` 万行）仍需盯防。

---

## 二、商业漏斗真值、样本锁（`N >= 50`）与 72h 路灯效应诊断

| 核心漏斗面 | 窗口曝光量 `N` | 转化 / 动作真值 | 样本锁状态（门槛 `N >= 50`） | 投委会裁决 |
| --- | ---: | ---: | --- | --- |
| **SiteReady AI + 白嫖计 B2B 实付（G1）** | `scans=1`, `checkout_starts=2` | `verifiedNetUsd = $0.00` | 顶层扫描未解锁（`1 < 50`）；**收银台弃单豁免激活（`2 > 0`）** | 冻结首页顶层盲改；**特批 P1 收银台交付物确定性预览单刀** |
| **白嫖计提交后三轨回执卡** | `submitPostViews = 90` | `badge=0, sponsor=0, sr=0` | 已达标（`90 >= 50`），刚上线三轨飞轮 | 刚完成三轨改版，等待新版本积累 `+50` 真实回执曝光再评判 |
| **白嫖计 S-Tier v2 创始人发信** | `campaignSent = 0 / 30` | `clicks = 0`（旧版 60 封永久去重） | **严格锁定（`0 < 50`，30 封熔断器生效）** | 维持每 6h 最多 5 封（日限 15 封）匀速试跑，满 30 封看熔断结果前禁改文案 |
| **德国站 `getecoback` 冬季现金流（G3）** | `external_pv_28d = 254` | `affiliate_click_28d = 24`；累计 `€30.83`（`18` 单，`0 Direct`） | 已解锁（`254 >= 50`），`/dp/` `69.7%` | 直链贯通刚上线，保持页面稳定接单，催办 Owner 填入换电 CPA `partnerUrl` |
| **美国站 `thedollscout` 保号（G2）** | `external_pv_28d = 71` | `affiliate_click_28d = 0`（累计 `37` 点击，`0/3` 单） | 已解锁（`71 >= 50`），`/dp/` `82.8%` | 核心潮玩页直链已达 `82.8%`，禁止无意义重排 UI，重点观察自然搜索点击转化 |
| **SiteReady MCP 真实度拆分** | 总外部调用 `416` | **真实审计工具 `5` 次** vs 握手/列表爬虫 `381` 次 | 泡沫已戳穿（`1.3%` 真实业务率） | 严禁用 `416` 次爬虫握手自嗨汇报增长，只考核 `actualAuditToolCalls` |

- **72h 路灯效应预警（Streetlight-Effect Watch）**：过去 72h 跨 `2026-12-06` 至 `2026-12-09` 共产生 `23` 个涉及 UI/模板的构建提交（因今日集中完成双仓大改版），当前 `early_warning = true`。**警告早间 CRO**：若未来 48h 内无新样本沉淀却继续连续堆叠纯 UI 样式改动，本投委会将立即切入 `CODE_FREEZE_DISTRIBUTION_ONLY` 冻结前端代码！

---

## 三、本期签发军令（`directive_mode: NORMAL_EXECUTION`）

1. **强制下一刀（`mandatory_next_focus`）**：
   - **第一顺位（P0 配额复核）**：早 `07:30` PT 唤醒后先读跨 UTC 日刷新的 `data/fleet-d1-budget.json`。若 D1 日读配速仍 `> 60%`，唯一动作锁定为 `dollscout-events` 聚合查询加装边缘缓存。
   - **第二顺位（P1 离钱半步弃单挽回）**：若 D1 配速已回落安全区，针对 **SiteReady Web 已有 `2` 次真实拉起结账却 `0` 完付** 的最痛堵点，在 `../siteready-ai` 的 `PreviewResultView.tsx` / `PricingPlans.tsx` 强化结账前交付确定性清单（明确列出解锁即下载的完整 `llms.txt` 行数、具体 DOM 修复代码补丁数、以及应对 `2026-12-16` 欧盟 `EN 301 549 v4.1.1` / 德国 `BFSG § 14` 的德英双语成品无障碍声明 `.html` + `.md` 文件）。
2. **严令禁止（`forbidden_actions`）**：
   - 严禁触碰 `probes-rising` 中的新探针词（如 `mattress fiberglass`、`counterfeit makeup`）去新建站点或解冻 14 个实验子站；
   - 严禁在 `pilot_990_v2_fasttrack` 未满 30 封前改动邮件文案或上调 15 封/日限额；
   - 严禁放宽任何实网验收、D1 预算或赌注门禁阈值。

---

## 四、仅限 CEO（Owner）本人拍板的高 ROI 外部阻塞项

1. **Amazon 德美双区税务/收款信息闭环**：登录德国 `getecoback-21`（已有 `€30.83` 待提现佣金）与美区 `ecoback0d-20`（180 天 3 单保号期）后台完成收款与税务认证。
2. **德国电力比价高 CPA 链接注入**：注册 `Tarifcheck` / `CHECK24` / `Verivox` 电力联盟，将推广 URL 填入 `sites/getecoback/data/energy-partner.json` 的 `partnerUrl` 字段（单笔换电佣金 `€35~€70`，远高于普通百货分佣）。
