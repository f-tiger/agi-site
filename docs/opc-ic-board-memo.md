# OPC 独立投委会暨红蓝军变现督战备忘录（2026-12-18 V31 MOSS 协同五引擎版）

- **关联 MOSS 宪章**：[`data/opc-moss-charter.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-moss-charter.json)（`moss-2026-12-18-v31-full-autonomy` · `FULL_AUTONOMOUS_EXECUTION` · 5 引擎算力配权 `E1 35% / E2 30% / E4 15% / E5 12% / E3 8%` · `>=70%` 核心复利 + `<=30%` 零注册获客探索 · 废除人工 PR 审查瓶颈）
- **现行军令编号**：`ic-2026-12-18-v31-5engine-moss-autonomy`（`REVENUE_FIRST_CONVERSION_UNLOCK` · 程序化 `<=20%` SRE 上限 + `>=80%` 真现金线/零注册分发必交令）
- **昨日 CRO 绩效评级**：**`A-`**
  - **程序化取证依据**：`cro_sre_cap_24h` 实测过去 24h 非机器人提交 **`19/21` 为真实赚钱/分发提交（`sre_only_commit_share_pct_24h = 0.0%`）**，`suspected_threshold_tampering_72h = false`，4 条真死线零触碰，且在 `2026-12-13..2026-12-27` 14 天冷启动宽限期内交付了全 5 引擎转化与只读社区分发资产（`E1` 近 7 日点击翻倍 `2 -> 4`，`E4` 信用卡收银翻转 `true`，`siteready-ai` 上线 6h Telegram 雷达）。
  - **按 MOSS `ic_calibration_note` 与 Vending-Bench 2 反橡皮图章扣减 `-` 原因**：(1) Creem 4 分区实付仍 **`$0.00`**（已剥离 `1` 笔 `$0` 测试单），SiteReady 干净后台扫描/结账 `0`，US 保号 `0/3`，DE Direct `0`；(2) 双仓巡检抓出 `agi-site` 目前有 **4 条红灯发布链**（`deploy-thedollscout.yml` `50309565853`、`deploy-getecoback.yml` `50268524410`、`deploy-baipiaoji.yml` `50235067242`、`agi-indexnow.yml` `50214366946`），且 `08:00 UTC` `fleet-heartbeat.yml` 今日漏跑、`data/fleet-live-verify-report.json` 滞后 5 天（12-13）。

---

## 一、五引擎红蓝军对抗检验裁决（对标 `21:00` 开拓院剧本 `rainmaker-v30-2026-12-18`）

| 引擎（MOSS 配权 · Eval 排名） | 红军实盘穿透（D1 / GSC / 8 轨 / Workflows） | 蓝军强制督战军令（驳回与升级项） |
| :--- | :--- | :--- |
| **E2 · `siteready.agiscorecard.com`（30% · Eval #1 Top Pull `91.0`）** | `siteready-ai` 连续 15 条工作流全绿（含 6h Telegram 只读雷达 `50214539188`）；但 Creem `siteready_core` + `eu_battery_dpp` 仍 `$0.00`、`siteReadyWeb7d = 0`、Google GSC 仍卡 **`1/44`**（仅 `/eu-battery`）；2,171 次 MCP 调用中 `91.02%` 为握手/不支持方法，IDE 客户端 **`0/51`**。 | **批准并护航 V31 零注册主刀**：将 `@siteready/core-audit` 打包为可复用 GitHub Action + `npx siteready-audit` CLI（`v1.3.0`）直接导流预填 `?url=` `/eu-battery` & `/bfsg-accessibility-checker`（`$79/$499/$9.90`）；必须严守 `GEMINI.md` SSRF、22 巨头黑名单、`(dpp)` 零 Cookie 与 `~35%` 声明。严控 `DB_EU` 退信 `<2%`（`<200` 非 DE 名单），推进 GSC 突破 `1/44`。 |
| **E1 · `getecoback.com`（35% · Eval #2 Pull `81.9`）** | 唯一已出单资产（`€30.83 / 20` 件 Indirect、`0` Direct）；近 7 日 `affiliate_click` 翻倍 `2 -> 4`（命中 `schmidbauer-isp-t-700-inf` `/dp/` 卡片 `2` 次）；`check_storage_veto.py` 473 页全过，**`fenster-beschlagen-aussen` 保持 `0` Amazon 链接**；但 28d `/dp/` 点击占比仅 **`22.22%`（`4/18`）**、Google.de **`2/10`**、`eco-luftbefeuchter-1220`（T-2d）偏弱，且 **`deploy-getecoback.yml`（`50268524410`）Step 92 失败阻断 MCP 注册表发布**。 | **双线强制指令**：`<=20%` 前置包排除 `sites/getecoback/docs/trend-radar.md` diff 误报以恢复 MCP 自动注册；`>=80%` 主刀跑 5 门禁 `sync_asins.py` 重点转换已点击页（`schmidbauer-test` 8 条、`midea-portasplit` 7 条、`heizung-30/40/50-qm` 各 4-5 条）的 `/s?k=` 漏损（503 时保持诚实 `/s?k=`），强化向 `GETECOBACK_PRIORITY_INSPECTION_PATHS` 输权冲刺 Google.de `10/10`，如实盯紧 `12-20` 赌注并保持 AU 与 `EnWG § 20a` 就绪。 |
| **E4 · `source.agiscorecard.com`（15% · Eval #3 Pull `63.8`）** | 第 8 轨 `buySomethingCardCheckout: true`（`$29` Pack + `$39` TradeTwin）；`sample-2026-W51.csv` + `Dataset` JSON-LD 已上线，28d `pick_open = 15`（`veg-chopper=5`, `led-mask=4`），但 **`out_click = 0`、Creem 实付 `$0.00`**（`fleet-money.json` 12-17 旧快照仍误显 `false`）。 | **穿透 `pick_open -> checkout` 漏斗断层**：保持 `$29/$39` 信用卡全绿，在 3-SKU 用量门禁与 `packs` 页面排查为何 `230.6s` ChatGPT 访客只点 `pick_open` 未拉起结账，同时筹备 `sample-2026-W52.csv` + GitHub Dataset 镜像巩固 AEO/GEO 引用。 |
| **E5 · `baipiaoji.com`（12% · Eval #4 Pull `58.0`）** | `/submit` Google OAuth `nofollow` 门禁 + `$29/$79` Creem 自动上架已上线（931 提交中 `191` S-Tier 待池，0 封违规冷邮），`humans_referred = 480`、`go_28d = 99`、`v27` 双语搜索修复已合入；但 **`deploy-baipiaoji.yml`（`50235067242`）在 Step 67 `verify-free-account-live.mjs` 连续 5 次红灯**，阻断 `traffic-snapshot.json` 自动更新。 | **先止血部署，再验搜索与联盟**：`<=20%` 预算内修复 `verify-free-account-live.mjs` 线上认证失败（严禁放水断言），永久禁止对未登录 `/submit` 池发任何冷邮，监测 `search_empty` 从 `85.9%` 降至 `<25%`，并保留 `/en/video-quota-planner` 与 `/go/*` 联盟接口。 |
| **E3 · `thedollscout.com`（8% · Eval #5 Pull `54.0`）** | Amazon US `ecoback0d-20` 累计 **`0/3` 单**（28d 点击 `0`），`us_dp_coverage = 82.8%`；但 **`deploy-thedollscout.yml`（`50309565853`）于 `13:54Z` 在 Step 9 失败**！同时 `dollscout-events` D1 昨日读 `384,965` → 盘中节奏 `116,390`（`14.78h`）。 | **严格 `KEEPALIVE_ONLY` + 清障发布**：`<=20%` 预算内排查并修复 Step 9 失败恢复发布流水线；严禁新建功能或重折腾缓存，仅在已有 Google US 入口页（`/brands/smiski`, `/rarity`, `/collection-tracker`, `/how-blind-boxes-work`）及 `2026-W51` 只读木马槽位冲刺 3 单保号。 |

---

## 二、四大真死线、反机器人宪法与只读分发合规核验

1. **四大真死线（全部绿灯 · 绝不滥发全局 `SAMPLE_LOCK_HOLD`）**：
   - `(a)` `(dpp)/layout.tsx` 保持零 Cookie / 零 GA4 / 零外部字体，仓库与评测产物零客户 PII；
   - `(b)` `human-intent-guard.ts` 严格拦截 22 家巨头，`check_storage_veto.py` 473 页全绿，`fenster-beschlagen-aussen` 保持 `0` 条 Amazon 链接；
   - `(c)` `cmo-monitor/latest.json` 8/8 支付/联盟轨道全绿，Creem 报错 `0`，退信率 `0.0%`（`<2%` 金线 / `<6%` 死线），`0` 违规自动发帖/冷邮；
   - `(d)` D1 昨日 `56.1%` → 盘中 `24.4%`（`<80%` 硬限），`suspected_threshold_tampering_72h = false`。
2. **反机器人与可观测性纠偏**：已剥离 `1600x1600` 假视口、`Quincy` 等云机房城市、BPJ `/submit` 机器人池、`email_scanner_prefetch`、`91.02%` 非 IDE MCP 泡沫与无 Cookie SiteReady GA4 假零值。诚实披露：`denoised_ga4.py` 因沙箱缺 `google-auth` 及外网受限退出码 2，`fleet-heartbeat.yml` 今日 `08:00 UTC` 漏跑致 `fleet-d1-budget.json` / `fleet-money.json` 停留在 `12-17`。
3. **只读主动分发台与防封审计**：`community_combat_desk.py`（`13:04:35Z` 更新，6 卡、`ACTIVE_48H = 2`）与 `siteready-ai` 6 小时 Telegram 雷达（`50214539188` 绿）严格保持 `read_only_human_review`，`daily_ecoback_short.yml` 严格锁在 `17:00 UTC`。

---

## 三、明日 `07:00` CRO 强制执行纪律（`<=20%` 清障 vs `>=80%` V31 自主变现）

1. **前置巡检与工作流止血（硬限 `<=20%` 算力，严禁顶替主刀）**：修通 `deploy-getecoback.yml` Step 92、`agi-indexnow.yml` `baseCommit`、`deploy-thedollscout.yml` Step 9（`50309565853`）与 `deploy-baipiaoji.yml` Step 67（`50235067242`），补跑/核验漏掉的 `fleet-heartbeat.yml` 并刷新 `data/fleet-live-verify-report.json`，确认 8/8 轨全绿且**严禁非 `17:00 UTC` 触发 Shorts 或重发当日外联上限**。
2. **必交核心赚钱与零注册探索主刀（`>=80%` 算力，0 小时给 25 个冻结子站）**：按 `E1 35% / E2 30% / E4 15% / E5 12% / E3 8%` 与 Eval Gap-to-Industry Top-1 牵引，优先交付 **`E2` `@siteready/core-audit` 可复用 GitHub Action / `npx` CLI（`v1.3.0`）直导 Creem 收银 + GSC 扩录** 与 **`E1` 已点击 DE 指南 `/dp/` 转换 + Google.de `2/10 -> 10/10`**，同时堵漏 **`E4` `pick_open -> out_click` 断层** 并如实跟进 `12-20` 赌注。
