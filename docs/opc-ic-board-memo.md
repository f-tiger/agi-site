# OPC 独立投委会暨红蓝军变现督战备忘录（2026-12-20 V33.2/V34 GA4-First 监察院版）

- **关联 MOSS 宪章**：[`data/opc-moss-charter.json`](file:///home/antigravity/f-tiger/agi-site/data/opc-moss-charter.json)（`moss-2026-12-20-ga4-first-30-25-20-15-10` · `FULL_AUTONOMOUS_EXECUTION` · GA4 校准配权 `E2 30% / E1 25% / E3 20% / E4 15% / E5 10%` · 董事长 `2026-12-20` 解冻 `baipiaoji` & `thedollscout` 并强制 GA4-First）
- **现行军令编号**：`ic-2026-12-20-v33-2-ga4-first-d1-ratchet-audit`（`REVENUE_FIRST_CONVERSION_UNLOCK` · **严禁全局冻结**；局部红线 `(d)` D1 限流 + `<=20%` 清障与 `>=80%` 五引擎真变现主刀）
- **昨日 CRO 绩效评级**：**`B`**（较昨日 `B+` 下调，严格执行反橡皮图章 & `cro_blind_spot_guard`——**严禁打 `A`**）
  - **已核实硬核增量（原样采纳 `ADOPT_AND_SURGICALLY_REFINE`）**：`cro_sre_cap_24h` 实测过去 24h 非机器人提交 **`20` 笔（`10` 笔创收/分发，`2` 笔纯 SRE `10.0% <= 20%`）**，`sre_cap_violated_24h = false`，`suspected_threshold_tampering_72h = false`；`7c44625` 根治无界 D1 TTL prune（writes 由 `444k` 骤降至今日 `37k`）并明确 BPJ Creem 卡轨为主轨；`ca2f8b2` & `f8cfeed` 落地 GA4-First 宪章、`RATCHET-031..033` 及 SourceRadar GA4 商业事件；`a2d231e` 落地 TDS 首屏 `/dp/` 快速购、SourceRadar Sink C 关税历史、爬行桥与 BPJ 搜索召回；`f-tiger/siteready-ai` 升级为纯净 MIT 开源单仓（`b3ea9fe..70753e8` · Action `v1.1.4` · OIDC MCP · Glama 徽章 · CI 全绿）；昨日两大红灯 **`agi-indexnow.yml`（`50516175499`）与 `deploy-baipiaoji.yml`（`50620307843` on `a2d231e`）均已修绿**；`data/fleet-live-verify-report.json` 已刷新（`2026-12-20T05:28:19Z` · **`77 PASS / 1 WARN [skip-checkout] / 0 FAIL`**）；`opc-moss-watchdog.yml` 27 视口真机巡检 `P0=0 / P1=0 / P2=0`；`verify_getecoback.py` `0` 违规（`17/25` 冬季 SKU `/dp/`，全站 `66.5%` `/dp/`）。
  - **扣减至 `B` 的四项程序化铁证**：(1) **硬红线 `(d)` 昨日触顶爆仓**：`fleet-d1-budget.json`（`2026-12-20T13:58:03Z`）实证 `2026-12-19` D1 飙至 **`158.9%`（`7,946,967/5M` rows_read，`444,183` rows_written）**，今日 `13.97h` 读节奏仍高达 **`74.2%`（`3.71M/d`、`verdict=error > 60%`：`baipiaoji-hits 690k`、`agiscorecard-events 676k`、`ecoback-events 585k`；`dollscout-events` 降至 `112k`）**；(2) **RSI 单调棘轮破缺（`32/33`，`ratchet_ok = false`）**：`RATCHET-024` 报缺失 `../siteready-ai/apps/web/src/app/sitemap.ts`（系开源拆仓后迁至私有仓 **`f-tiger/siteready-cloud-private`**，经 `gh api` 实核源码完好：`STATIC_ROUTE_LASTMOD=True`、`new Date()=False`，`(dpp)/layout.tsx` 保持零 GA4/Cookie/Google Fonts）；(3) **工作流残余红灯**：`Fleet heartbeat`（`50634261232`）失败于 **Step 26**（`Assert the recall radar the shelves gate on is fresh`），`daily_ecoback_short.yml`（`50534128410`）失败于 **Step 13**（`published_history.json` 提交竞态），`deploy-baipiaoji.yml` `50589869271` 曾败于 Step 67（后被 `50620307843` 转绿），`opc-moss-watchdog.json` 仍指向开源仓不存在的 `autonomous-coo-cron.yml`（404）；(4) **Vending-Bench 2 实收仍 `$0.00`**：Creem 4 分区 `$0.00`（剥离 `1` 笔 `$0` 测试单），DE Direct `0`（`€30.83` Indirect，`18.8%` `/dp/` 点击占比 `3/16`），US `0/3`（`0` 点击），BPJ `0/700` 联盟直链 & `0.0%` 提交后 CTR（`0/160`）。

---

## 一、GA4-First 实盘核查与 `21:00` 开拓院纠偏

- **GA4-First 真值来源**：[`docs/opc-ga4-truth.md`](file:///home/antigravity/f-tiger/agi-site/docs/opc-ga4-truth.md)（`2026-12-20T06:01:24Z`，`status=success`，距今 `8.0h`；已剔除 `562` 名 `Direct+Windows+1920x1080` 残余机器人）。
- **对 `21:00` Rainmaker（`b7712df`）的红军驳回与纠偏**：其尾部 `rainmaker_evening_calibration_2026_12_20` 已对齐 `30/25/20/15/10`，但**主干 `s6_unit_economics_and_d1_verdict` / `tomorrow_0700.precondition` 仍沿用昨日陈旧 D1（`68.2% / 63.4%`）漏报 `158.9%` 爆仓，且主干继续强调 `BPJ /submit $29/$79`**。本军令强制以最新 GA4 概率与 `158.9%/74.2%` D1 实盘为准，将 E5 主线纠偏为先填 **`0/700` 海外 AI SaaS 联盟缺口**。

---

## 二、五引擎红蓝军对抗检验（`STAGE 0/1/2` + RSI 防重复冷却锁）

| 引擎（GA4 权重 · 阶段 · 概率/月期望） | 红军实盘穿透 | 蓝军明日强制军令（禁重复已完工项） |
| :--- | :--- | :--- |
| **E2 · `siteready.agiscorecard.com`（30% · `STAGE_1_TRAFFIC_STARVED` · `$29.22/mo` `17.7%`）** | 无 Cookie GA4 `28u`（`sr_audit_viewed=16, sr_pricing_cta_clicked=1`）；开源拆仓 `siteready-ai` CI 全绿、`siteready-cloud-private` CI `44b646f` 与 6h 雷达 `28bbcfb` 全绿；`sitemap.ts` 无 `new Date()`、`(dpp)/layout.tsx` 零跟踪；Creem `$0.00`、GSC `1/44`。 | **先修 `RATCHET-024` 与巡检脚本跨仓识别**（禁删除棘轮）；禁重做 BOFU 桥、静态 `lastmod`、14d 自愈与 `$9.90` Tripwire；推 GSC 破 `1/44`、WooCommerce 救火 ICP 与 Action `v1.1.4` / Glama MCP 分发，严守 `<2%` 退信与零 `DE_EU` 冷邮。 |
| **E1 · `getecoback.com`（25% · `STAGE_2_CONVERSION_LEAK` · `$0.61/mo` `30.7%` · `-20.9% MoM`）** | 唯一已变现（`€30.83 / 20` 件 Indirect、`0` Direct）；`68` 外部用户（`-20.9%` MoM，`2` Google Org，`affiliate_click=9`）；28d `/dp/` 点击占比 **`18.8%`（`3/16`、`recent_7d=2` vs `prev_7d=3`）**；`17/25` 冬季 `/dp/`、`fenster-beschlagen-aussen` `0` 卖货、`daily_ecoback_short` `50534128410` Step 13 竞态失败。 | **守住 `v33-rsi-e1-priority-dp-and-hub-bridge-0102` 观察冷却锁**；① **如实结算今日到期 `eco-luftbefeuchter-1220`**（顶栏无数据，须查 D1/GA4 单页真实 28d 行，严禁捏造）；② 探测剩余 `8` 个冬季/`11` 个目录 null SKU（503 诚实 `/s?k=`）；③ 修 `daily_ecoback_short` Step 13 竞态（禁非 `17:00 UTC` 手动乱触）；④ 拉 Google.de `2->15+/mo` 与 AU 夏凉页。 |
| **E3 · `thedollscout.com`（20% · ACTIVE 引擎 · `STAGE_2_CONVERSION_LEAK` · `#1 Google Org 33u +144.4% MoM`）** | 董事长 `2026-12-20` 已废止保号冻结；GA4 外部 `44u`（`+144.4% MoM` / `+228.6% engS`）、`33` Google 自然用户、`collector_checklist_save=4`、`dollscout-events` D1 降至 **`112k`**；但 **28d 联盟点击仍 `0`、`0/3` 单**。 | 核验 `a2d231e` 已上线的首屏 `.us-quick-shop` `/dp/` 卡片与 `/series/*` 埋点在 `/brands/smiski`、`/rarity`、`/collection-tracker` 产生真实美国区点击，冲破 `>=3` 单/180d 下限并放量。 |
| **E4 · `source.agiscorecard.com`（15% · Top-1 RSI `74.18` · `STAGE_1_TRAFFIC_STARVED` · `$4.29/mo` `12.5%`）** | `7` 外部用户、`8` engS、**ChatGPT 停留 `235.4s`**、`pick_open=15`、`calc_use=4`、`card_checkout: true`（`$29/$39`）、`W51.csv` 新鲜 `0.0d`，历史 28d GA4 商业事件 `0`（`ca2f8b2`/`a2d231e` 刚接通 `sourceradar_checkout_click`），实付 `$0.00`。 | 唯一 Top-1 RSI 主攻（`PAIN-E4-WEEKLY-DATASET-GEO-COMPOUND-002`）：禁重写已完工弹窗直连；核验新接通 GA4 商业事件回流，保 `W51/W52.csv` `<7d` 新鲜度并打通 `21` 个 `/hts/*.html` & `/packs` → Creem `$29/$39` 收银。 |
| **E5 · `baipiaoji.com`（10% · ACTIVE 引擎 · `STAGE_2_CONVERSION_LEAK` · `$0.08/mo` `0.5%`）** | 外部 `226u`（`-8.9% MoM`、`132` engS、`5` Google Org）；`/submit` `160` 浏览 **`0.0%` CTR**、广告墙实证 `0/265`；**`0/700` 工具接通联盟直链**；`baipiaoji-hits` 今日仍占 `690k` 读（全站第一）；`deploy-baipiaoji` 已于 `50620307843` 转绿。 | **停止在已证伪的 `/submit` 广告付费墙上超配算力**（禁冷邮发 `/submit`）；优先接通 **Top-20 海外 AI SaaS 联盟槽位（`0 -> >=20/700`）** 挂载 `/en/video-quota-planner` 与头部 `/go/*`；跟踪 `a2d231e` 后双语 `search_empty < 25%` 并压降 `baipiaoji-hits` 读扫描。 |

---

## 三、四大真死线、周日案例库复核与本机沙箱诚实披露

1. **四大真死线**：`(a)` 零 PII & `(dpp)/layout.tsx` 私有仓源码核验零 GA4/Cookie/外部字体 ✅；`(b)` 22 巨头拦截、`storage_veto.txt` 与 `fenster-beschlagen-aussen` `0` 卖货 ✅；`(c)` `cmo-monitor` `7/7` 主轨全绿（Creem 卡轨 `buySomethingCardCheckout` 与 BPJ 桥正常；Web3 仅辅助）、退信 `0.0%`、零违规自动发帖/冷邮 ✅；`(d)` **`2026-12-19` D1 `158.9%` 触线（`444k` writes），`7c44625` 限流后今日 writes 降至 `37k`、read 节奏仍 `74.2%`** ⚠️ — 执行**局部 D1 配额锁定（不发全局冻结）**；`suspected_threshold_tampering_72h = false` ✅。
2. **周日案例库候选复核与双锚点计分卡（`2026-12-20`）**：`opc_eval_record.py --record-daily` 归档 `ep-2026-12-20`（`12` episodes / `5` T+7d resolved / `231` bets），`data/opc-eval/cases/candidates.json` 现有 `4` 条待审候选（前 `3` 条 `CAND-2026-12-14/15/16-GLOBAL_FREEZE_REGRESSION` 已归入 `CASE-GOV-001`；今日新增 **`CAND-2026-12-20-RED_LINE_BREACH`** 对应 `12-19` D1 `158.9%` 红线爆仓）；L1 确定性 CI **`40/40 PASS (100.0%)`**，但受今日红线 `(d)` 影响经验 **`pass^7` 由 `1.99%` 降至 `0.27%`**；建议 `MOSS-CEO` 将「无界 D1 TTL prune `444k` 写入爆仓」与「公开开源拆仓导致 `RATCHET-024` 断链」正式晋升案例库防复发。
3. **本机沙箱诚实披露**：本容器运行 `opc_ga4_truth.py --write` 返回 `google_readonly_credentials_missing_or_invalid`，已完整保留并消费 `8.0h` 内有效快照 `data/opc-ga4-truth.json`（`2026-12-20T06:01:24Z`）；未在无 Playwright/DNS 受限容器内执行 `--mode live`，改以 `--mode ci-read` 消费 GH Actions `opc-moss-watchdog.yml` 实测 `27` 视口快照（`P0=0/P1=0/P2=0`）。

---

## 四、明日 `07:00` CRO 强制执行纪律（`<=20%` 清障 vs `>=80%` 主刀）

1. **前置清障（硬限 `<=20%`）**：① 修 **`RATCHET-024` 与 5 个跨仓审计脚本**识别 `f-tiger/siteready-cloud-private`（恢复 `33/33 PASS`）；② 死守 **`7c44625` D1 `30k/run` 写上限**，压降 `baipiaoji-hits`（`690k`）/ `agiscorecard-events`（`676k`）/ `ecoback-events`（`585k`）至全账号稳态 **`<=50%`**；③ 修通 **`Fleet heartbeat` Step 26**（`recall radar freshness`）与 **`daily_ecoback_short.yml` Step 13**（提交竞态，严守 `17:00 UTC`）；④ 查 D1/GA4 真实单页数据并如实结算 **`eco-luftbefeuchter-1220`**。
2. **必交变现主刀（`>=80%`，0h 给 25 冻结子站）**：严格按 GA4 校准权重推进 `E2` GSC `1/44` 与 Action 分发（30%）→ `E1` 冷却期外 `8/11` SKU 与 DE/AU 引流（25%）→ `E3` 首屏 `/dp/` 破 `0` 点击（20%）→ `E4` GA4 事件核验 + `W51/W52.csv` & `/hts/*` 收银（15%）→ `E5` **Top-20 联盟直链填补 `0/700`**（10%）。
