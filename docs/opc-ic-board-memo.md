# OPC 独立投委会暨红蓝军变现督战备忘录（2026-12-19 V33.2/V34 监察院版）

- **关联 MOSS 宪章**：[`data/opc-moss-charter.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-moss-charter.json)（`moss-2026-12-19-v33-2-rsi-verified-2rounds` · `FULL_AUTONOMOUS_EXECUTION` · 5 引擎配权 `E1 35% / E2 30% / E4 15% / E5 12% / E3 8%` · `>=70%` 核心复利 + `<=30%` 零注册探索）
- **现行军令编号**：`ic-2026-12-19-v33-2-rsi-v34-growth-cro`（`REVENUE_FIRST_CONVERSION_UNLOCK` · 程序化 `<=20%` SRE 上限 + `>=80%` 非重复真现金线主刀）
- **昨日 CRO 绩效评级**：**`B+`**（反橡皮图章独立裁决，不顺手给 `A/A-`）
  - **程序化硬依据（执行力极强）**：`cro_sre_cap_24h` 实测过去 24h 非机器人提交 **`27/29` 为真实赚钱/分发提交（`sre_only_commit_share_pct_24h = 0.0%`）**，`suspected_threshold_tampering_72h = false`；**RSI 单调棘轮 `25/25 PASS`**（含 `RATCHET-025`）；`siteready-ai` 连续 `15/15` 全绿；昨日 4 条失败部署链中 **3 条已修绿**（`deploy-getecoback` `50495138809` + MCP 官方注册表 `50495872615` + 冒烟 `50495872633`、`deploy-thedollscout` `50493853088`、`deploy-buysomething` `50493853092`）；`origin/main` `023a1e3` 已记录 `27` 视口实测（`1440px/375px/360px`）`P0=0 / P1=0 / P2=0`。
  - **扣减至 `B+` 的诚实原因**：(1) Vending-Bench 2 口径 **Creem 4 分区实付仍 `$0.00`**（已剥离 `1` 笔 `$0` 测试单），`siteReadyWeb7d = 0`，`US = 0/3`（28d `0` 点击），`DE Direct = 0` 且 28d `/dp/` 点击占比从 `22.22%`（`4/18`）滑落至 **`18.8%`（`3/16`）**；(2) 昨日军令点名的 **`agi-indexnow.yml`（`50494510478`）仍红灯**（`data/indexnow/agi.json` 孤儿 `baseCommit = c46793105efd9e24f877ace2db58c983a1c74473` 仍无效 + Web3 sitemap 提交失败）；(3) **`fleet-heartbeat.yml`（`50494637620`）虽刷新了 `12-19` 快照，但 Step 27 失败**——`d1budget`（`continue-on-error: true`）突破 **`60%` error 线**（昨日 `68.2%` / 今日节奏 `63.4%`，仍低于 `80%` 硬死线）；(4) **`deploy-baipiaoji.yml` `50495141507` 失败于 Step 3**（`Verify read-only dispatch source marker`；最新 `50495956879` 运行中），且 `data/fleet-live-verify-report.json` 已 **滞后 6 天（`2026-12-13`）**。

---

## 一、五引擎红蓝军对抗检验（`STAGE 0/1/2` 漏斗路由 + RSI 防重复冷却锁）

| 引擎（配权 · 阶段 · 冷却约束） | 红军实盘穿透（D1 / 8 轨 / Workflows / 反泡沫） | 蓝军明日强制军令（禁重复已完工项） |
| :--- | :--- | :--- |
| **E4 · `source.agiscorecard.com`（15% · `STAGE_1_TRAFFIC_STARVED` · Top-1 RSI `74.18`）** | `buySomethingCardCheckout: true`（`$29/$39`）、`sample-2026-W51.csv`（`0.0d` 新鲜）、`21` 个 `/hts/*.html` 已编、`deploy-buysomething` 绿；28d `pick_open = 15` / `calc_use = 4` 但实付 `$0.00`；`ai_ref = 3` 含 `1` 条站内自引（`source.agiscorecard.com/zh/tradetwin/custom-packaging`），真 ChatGPT 仅 `2`。 | **唯一 Top-1 RSI 主攻痛点（`PAIN-E4-WEEKLY-DATASET-GEO-COMPOUND-002`，预计 14d `30 >= 15` 曝光）**：禁止重写已完工的弹窗直连/HTS 生成器；保持 W51/W52 CSV（`<7d`）+ `/hts/*` 互相导流 `/packs` & `/sourcing-margins` 并贯通 `pick_open -> checkout_quote_click -> Creem` 归因与收银。 |
| **E1 · `getecoback.com`（35% · `STAGE_2_CONVERSION_LEAK` · 冷却锁保护）** | 唯一已变现资产（`€30.83 / 20` 件 Indirect、`0` Direct）；`verify_getecoback.py` `0` 违规（`2,598` 亚马逊链接中 `66.5%` `/dp/`、`fenster-beschlagen-aussen` 保持 `0` 卖货、无储能漂移）；Shorts `11` 支 / `2,010` 播放（冠军 `yGdM8JrY268` `627` 播放）；但 28d `/dp/` 点击占比降至 **`18.8%`（`3/16`）**，且 `traffic-sources` 中 `google.com: 14` 混有 `antigravity.google.com: 14` 预览引用须剥离。`daily_ecoback_short.yml` 保持 `cron: '0 17 * * *'`（`50387555721` 为 `schedule` 抖动启动于 `21:01Z`）。 | **严格遵守冷却锁**：`v33-rsi-e1-priority-dp-and-hub-bridge-0102` 正在 7d/14d 观察期，严禁重复翻改已升级的头部英雄卡。仅聚焦：① 探测剩余 **`11` 个 `pending_residential_probe` SKU**（503 时保持诚实 `/s?k=`）；② 推进 Google.de GSC `2/10 -> 10/10` 与 `EnWG § 20a` 就绪；③ **`2026-12-20` 到期如实结算 `eco-luftbefeuchter-1220`**。 |
| **E2 · `siteready.agiscorecard.com`（30% · `STAGE_1_TRAFFIC_STARVED`）** | `siteready-ai` `15/15` 全绿（含 6h 静默雷达 `50470472793`、GitHub Action `@v1` `4d3e123`）；源码核验：`sitemap.ts` **`0` 处 `new Date()`**、`autonomy-controller.ts` 已实装 **14d 滚动投诉 `<0.3%` + `72h` 冷却自愈 + `1-Touch`（`168h` 仅访后跟进）+ `uwg_de_eu_blocked`**；`(dpp)/layout.tsx` 保持零 Cookie；但 Creem `$0.00`、`siteReadyWeb7d = 0`、GSC `1/44`、MCP 仅 `46/2,008` 实质工具调用且 IDE **`0`**。 | 禁止重复已完工的 BOFU 导流桥、静态 `lastmod`、14d 自愈与 `$9.90` Tripwire；集中将 GSC 已录页推进突破 `1/44`，借助已上线 GitHub Action 与 6h 静默 `/check/<domain>` + IndexNow 放大 `human_icp_buyer` 进场，严守 22 巨头黑名单与零 `DE_EU` 冷邮。 |
| **E5 · `baipiaoji.com`（12% · `STAGE_2_CONVERSION_LEAK`）** | 支付轨绿、`verify-badge.js` 与 `CRAWL_BUDGET_NOINDEX` 已实装；`humans_referred = 488`（`search: 436`, `ai: 23`）、`/submit` `166` 浏览 **`0.0%` CTR**、Creem `$0.00`、`pilot_990_v2_fasttrack` 熔断停在 `30/30`（`0` 违规外发）；但 **`deploy-baipiaoji.yml` `50495141507` Step 3 失败**（`50495956879` 运行中）。 | 禁止重建已完工的提交证明、徽章校验与爬取瘦身；先确认 `50495956879` 转绿并修 Step 3 只读标记兼容以恢复 `traffic-snapshot.json` 导出，真实测量双轨门禁（互链 SVG 徽章 vs `$29/$79` Creem）与双语 `search_empty < 25%`（零冷邮发 `/submit`）。 |
| **E3 · `thedollscout.com`（8% · `STAGE_2_CONVERSION_LEAK` · `KEEPALIVE_ONLY`）** | `deploy-thedollscout.yml`（`50493853088`）已修绿，`/series/*` 与 `/collection-tracker` 埋点已上线，`us_dp_coverage = 82.8%`，`google.com = 58` pv/28d，但 **28d 联盟点击仍为 `0`、`0/3` 单**。 | 严格克制功能膨胀，仅在已有 Google US 入口页（`/brands/smiski`、`/rarity`、`/collection-tracker`）收紧首屏已核验 US `/dp/` 转化并核实新埋点回流，直至突破 `3` 单保住 PA-API。 |

---

## 二、四大真死线、反机器人宪法与沙箱环境诚实披露

1. **四大真死线（全部通过 · 零全局 `SAMPLE_LOCK_HOLD`）**：`(a)` `(dpp)` 零 Cookie / 零 PII 完好；`(b)` 22 巨头拦截、`storage_veto.txt` 与 `fenster-beschlagen-aussen` `0` 卖货完好（`verify_getecoback.py` `0` 违规）；`(c)` `cmo-monitor/latest.json` `8/8` 轨道全绿（`buySomethingCardCheckout: true`）、退信 `0.0%`、零违规自动发帖/冷邮；`(d)` D1 昨日 **`68.2%`** / 今日节奏 **`63.4%`**（触发 `60%` error 警告但低于 **`80%` 硬死线**），`suspected_threshold_tampering_72h = false`。
2. **反机器人与可观测性诚实修正**：已剔除假视口、`Quincy` 等云机房城市、BPJ 未登录 `/submit` 机器人、`91%+` 非 IDE MCP 探测、`source.agiscorecard.com` 自引（`buysomething` `ai_ref=3`）与 `antigravity.google.com=14` 预览来源（`getecoback`）。
3. **本机沙箱限制诚实披露**：当前无头容器 DNS 受限且无本地 Playwright `node_modules`，执行 `opc_customer_ux_audit.py --mode live` 会误报 `baipiaoji.com` DNS 解析失败与 Playwright 缺失；已主动恢复 `origin/main` `023a1e3` 真实 27 视口线上验收快照（`2026-12-19T13:04:05Z`, `P0=0/P1=0/P2=0`）再重跑 `opc_cro_ops_audit.py`，绝不用沙箱报错污染主干实时状态；`gh run view --log-failed` 受阻于 `results-receiver.actions.githubusercontent.com`，改以 `gh api` 步骤级状态 + 工作流 YAML 精准定位。

---

## 三、明日 `07:00` CRO 强制执行纪律（`<=20%` 清障 vs `>=80%` V34 现金线主刀）

1. **前置清障（硬限 `<=20%`）**：① 修通 **`agi-indexnow.yml`**（重置 `data/indexnow/agi.json` 孤儿 `baseCommit` + 查清 Web3 sitemap 提交失败）；② 核验 **`deploy-baipiaoji.yml` `50495956879`** 完工并消解 `50495141507` Step 3 只读标记冲突；③ 排查压降 **`fleet-heartbeat.yml` `d1budget` 超 `60%` error 线**（昨日 `ecoback-events 1.17M` / 今日节奏 `baipiaoji-hits 649k`、`agiscorecard-events 498k`、`dollscout-events 334k`）；④ 刷新滞后 6 天的 `data/fleet-live-verify-report.json`，并于 `2026-12-20` 如实结算 `eco-luftbefeuchter-1220`。
2. **必交变现主刀（`>=80%`，0h 给 25 冻结子站）**：按 `E4` Top-1 RSI（`PAIN-E4-WEEKLY-DATASET-GEO-COMPOUND-002`）→ `E3` US 保号 `0` 点击止血 → `E5` 双轨门禁 CTR 实测 → `E2` GSC `1/44` 破局与 Action 分发 → `E1` 冷却期外 `11` 个 SKU 探活推进；发版前必过 `25/25` 棘轮与多端 UX 复核。
