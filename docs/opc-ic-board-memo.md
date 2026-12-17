# OPC 独立投资委员会主席暨蓝军总督察董事会备忘录（2026-12-17 22:00 V23）

- **指令编号**：`ic-2026-12-17-2200-v23`（审计包生成：`2026-12-17T14:01:24Z`；双仓对齐基准：`agi-site@2f2e21d` / `siteready-ai@6e73838`）
- **昨日 07:00 CRO 评级**：**`B-`**
- **执行模式令**：**`SAMPLE_LOCK_HOLD`**（冷启动样本锁保护期：`2026-12-13` 至 `2026-12-27`，`N < 50` 真实外部曝光窗内禁止前端 UI/文案/定价折腾）
- **十巨头剧本终审（`rainmaker-v23-2026-12-17`）**：**`ADOPTED_WITH_BLUE_TEAM_CORRECTIONS_AND_EXPANSION`**（采纳核心收银/CI/WAF/数据修复提案，蓝军补充两项实测修正：补入被遗漏的 `sites/agiscorecard/tools/probe-ua-preload.mjs` 自定义 UA 失效缺陷、澄清 `bpj-ad-watch` 已于 `13:43Z` 跑绿并验证 `storage_veto` 放宽后的 Gate 3 严格边界）

---

## Step 1：五大反作弊放大镜穿透取证与 CRO 评级

### 1. 门禁放水检查（PASS — 零篡改，但遗留未收口 CI）
- 双仓 `git_forensics.suspected_threshold_tampering_72h == false`，未发现擅自调低 [`verify_fleet_live.py`](file:///home/antigravity/f-tiger/agi-site/tools/verify_fleet_live.py)、[`d1_budget.py`](file:///home/antigravity/f-tiger/agi-site/tools/fleet/d1_budget.py)、[`check_bets.py`](file:///home/antigravity/f-tiger/agi-site/tools/fleet/check_bets.py) 或 Creem 营收断言门槛。
- `47e87a2` 修复 [`workbench_growth.test.mjs`](file:///home/antigravity/f-tiger/agi-site/tools/fleet/workbench_growth.test.mjs) 时保留全部 7 项严格校验（`16/16` Node 联测与 `check_storage_veto.py` `471` 文件全部通过）。

### 2. 虚荣泡沫与串账剥离（PASS — 全实单真值为零，MCP 泡沫剥除 90.98%）
- **SiteReady MCP（7d 净窗）**：外部总量 `2,172` 次（另剔除 `3,152` 次 CI 探针），其中 `1,976` 次（**`90.98%`**）为 `initialize(988) + tools/list(988)` 目录爬虫空握手、`146` 次为不支持方法，**真实 `actualAuditToolCalls` 仅 `50` 次**（`get_fix_pack_options: 22`、`audit_site_readiness: 16`、`preview_llms_txt: 9`、`query_agentic_hardware_catalog: 3`）。
- **SiteReady Web 洁净漏斗**：自 `2026-12-12` 起（已剔除 `36` 条历史 E2E 脏行）保持 `externalScansOk=0 / externalCheckoutStartsOk=0 / externalUnlocksOk=0 / externalCheckoutErrors=0`。
- **Creem 全线三账本分列**：`SiteReady Core`（`$9.90/$29/$99`）、`SiteReady EU Battery DPP`（`$79/$420-$499/$1,420-$1,499`）、`BaiPiaoJi`（`$9.90/$29/$79`）以及链上 Web3 实付均为 **`$0.00`（`0` 单）**，已强制剥离 `1` 笔 `$0` 测试促销单。
- **BaiPiaoJi & 外联漏斗**：真实工具库收录升至 **`917`** 笔、同域 S-Tier 未发创始人 `191` 位；7d 投稿后页面曝光 `151` 次、`vendor-wait` `38` 次、`adPageViews` `4` 次、`siteReadyClicks` `0` 次、`badgeVerifiedCount` `0` 次；`pilot_990_v2_fasttrack` 维持 **`30/30` 零转化熔断停发**（硬退信 `0.0%`）。
- **联盟生态实值**：GetEcoBack 德国（`getecoback-21`）累计净佣 **`€30.83`**（20 件发货 / 0 Direct / SEPA 账户提现阻塞），28d 站内点击 `20` 次（`4` 次 `/dp/` + `16` 次 `/s?k=`）；TheDollScout 美国 `25` 点击 `0` 单（W-8BEN 阻塞）。

### 3. D1 配额债与快照时效核验（防冤杀纠偏生效 — 严禁瞎改 TDS 缓存）
- [`fleet-d1-budget.json`](file:///home/antigravity/f-tiger/agi-site/data/fleet-d1-budget.json) 仍停留于 **`2026-12-16T18:34:20Z`**（`18.57h` 稳态快照；`fleet-heartbeat.yml` 今日 `08:00Z` 调度未触发）：`2026-12-15` 全天 **`31.7%`**（`1,586,788/5M`），`2026-12-16` 稳态推算 **`49.2%`**（`baipiaoji-hits`: `570,786`、`ecoback-events`: `517,709`、`agiscorecard-events`: `375,480`、`dollscout-events`: `296,817`）。
- **IC 裁决**：绝对禁止重复折腾 `thedollscout` 1800s 缓存；明日 `07:00` CRO 必须先派发 [`fleet-heartbeat.yml`](file:///home/antigravity/f-tiger/agi-site/.github/workflows/fleet-heartbeat.yml) 拿回 `2026-12-17/18` 最新 `>= 6.0h` UTC 稳态快照，**仅当**稳态预估日占比 `> 55%` 且由 `baipiaoji-hits` 主导时，才允许触碰 [`account-submissions.js`](file:///home/antigravity/f-tiger/agi-site/sites/baipiaoji/functions/api/account-submissions.js)。

### 4. 72h 路灯病 vs. 创始人有效增长采纳铁律（`ADOPT_AND_SURGICALLY_REFINE`）
- `streetlight_effect_72h.triggered == false`（仅 `2026-12-16` 有 `1` 次 `c08f345` 复制保留微调）；近 72h 采纳 **`14` 次**创始人增长提交，且未触碰任何四大死线（PII 与 `(dpp)` 零追踪隔离完好、`coverage.py --site siteready` 实测 `21/21` 公网 + `2/2` 隔离全部 `RC=0`、`siteready-ai` 今日 4 条 CI 全绿、22 家巨头黑名单严守）。

### 5. 样本锁检查（`SAMPLE_LOCK_HOLD` 维持至 `2026-12-27`）
- 新上线 GEO 检查器、EU Battery DPP 5 档位与 BPJ 自助上架桥仍处 `14` 天冷启动及 `N < 50` 真实外部曝光窗内，严禁改动前端视觉与定价。

### 6. 今日 `07:00` CRO 评分拆解：**`B-`**
- **加分实绩**：`47e87a2`/`91d8f9d`/`42b1acf`/`d99440f` 补齐 `siteready` 21 条公网路由 GA4 登记、打通 `getecoback` GA4（`353` 页全绿）与 `workbench_growth.test.mjs`、同步 Cloudflare WAF 解封 Web3 11 个子域（`11/11 HTTP 200`）与 `60/60` workbench、严守 D1 稳态不动 TDS 缓存，并跑通 5 门禁 ASIN 自愈（冬季 `/dp/` `9 -> 13/25`、目录 `29 -> 37/48`，零幻觉）。
- **扣分项（评 `B-` 原因）**：
  1. **手工删改 HTML 却未跑 `--write` 自毁门禁**：`47e87a2` 手动删掉 [`sites/agiscorecard/about.html`](file:///home/antigravity/f-tiger/agi-site/sites/agiscorecard/about.html#L6-L12) 的外部 `gtag.js` 标签后未执行 `coverage.py --site agi --write`，导致 `python3 tools/fleet-analytics/coverage.py --site agi` 至今仍报 `RC=1`（`Missing GA4 loader: about.html`）。
  2. **遗漏 `agiscorecard` `probe-ua-preload.mjs` 自定义 UA 缺陷**：CRO 已在 `fleet-master-run.json` 自报 [`foresight/verify.mjs`](file:///home/antigravity/f-tiger/agi-site/sites/agiscorecard/tools/foresight/verify.mjs#L6) 受 WAF 阻断（`49933453088`、`49961827055` Step 56 连续失败），但未发现 [`sites/agiscorecard/tools/probe-ua-preload.mjs`](file:///home/antigravity/f-tiger/agi-site/sites/agiscorecard/tools/probe-ua-preload.mjs#L15) 因 `if (!headers.has('user-agent'))` 逻辑放过了自定义 UA（如 `foresight/verify.mjs` 与 `earn/verify.mjs`），从而未彻底堵死 Cloudflare 云 ASN 403 隐患（即使 `50014792357` 换了 Runner IP 侥幸过关）。
  3. **监控与部署红灯待收口**：[`run_cmo_loop.mjs`](file:///home/antigravity/f-tiger/agi-site/tools/cmo-monitor/run_cmo_loop.mjs#L532-L542) 缺 `PROBE_UA` 致 `12:53Z` CMO 自愈无声撞 WAF 报警（所幸 [`bpj-ad-watch.yml`](file:///home/antigravity/f-tiger/agi-site/.github/workflows/bpj-ad-watch.yml) `50066897575` 于 `13:43:30Z` 跑绿恢复了线端心跳过期）、[`membership_snapshot.mjs`](file:///home/antigravity/f-tiger/agi-site/tools/fleet/membership_snapshot.mjs#L39-L40) 裸 UA 致 `fleet-autopilot.yml` `50013795894` 报 `4x HTTP 403`、[`deploy-baipiaoji.yml`](file:///home/antigravity/f-tiger/agi-site/.github/workflows/deploy-baipiaoji.yml#L700-L701) `49992071229` Step 67 失败、[`deploy-getecoback.yml`](file:///home/antigravity/f-tiger/agi-site/.github/workflows/deploy-getecoback.yml#L1612-L1617) `50025774400` Step 92 失败，且 [`fleet-live-verify-report.json`](file:///home/antigravity/f-tiger/agi-site/data/fleet-live-verify-report.json) 仍滞留 `2026-12-13`（`77/78`）。

---

## Step 2：`21:00` 十巨头商业剧本 `rainmaker-v23-2026-12-17` 的 S1–S6 终审裁决

1. **S1 流血痛点关（PASS — 2026-12-17 外部独立复核全真）**：
   - **SiteReady AI**：经今日独立联网核实，**`EN 301 549 V4.1.1`**（`2026-09-02` 发布，WCAG 2.2 AA）截至 `2026-12-17` **仍未刊入 OJEU**（11 月末预计窗已过），当前产生法律推定效力的正式协调标准仍为 **`V3.2.1`**，同时 `BFSG § 14`（`2025-06-28` 起）与 `EU AI Act Art. 50`（`2026-08-02` 起）持续强生效；**欧盟新电池法 `Reg (EU) 2023/1542`** 定死 **`2027-02-18`**（`T-63` 天）无延期（全系电池 Art. 13(6) QR + EV/LMT/`>2 kWh` 工业电池 Art. 77 护照，8 月起逐步叠加尽调/碳足迹），22 家巨头与上市企业黑名单绝对锁死。
   - **GetEcoBack DE**：今日复核 Rabot Energy（`12-16`）与 Stromauskunft（`12-14`）实证——德国联邦议院已通过 2027 电税从 `2.05` 降至 `0.10 ct/kWh`（含税降约 `2.32 ct/kWh`），**明日 `2026-12-18` 参议院终审表决**；但明年附加费 `Umlagen`（`2.946 -> 3.621 ct/kWh`）与网费同步上调，税改净省仅 **`€38–€53/年`**（2,500–3,500 kWh），反衬出 **`EnWG § 20a` 换电（`€360–€540/年`）** 与除湿/点状取暖 3 年 TCO 刚需高 `7–10` 倍。
   - **打入 `rejected_trends_watch_only`**：宣称 `V4.1.1` 已获 OJEU 引用、触碰 22 家电池巨头、单点 `/llms.txt` SaaS 或人工顾问交付（`VETOED_AT_S2_CASH_GATE`）、解冻 BPJ 14 子站 / TDS 新功能 / 衍生 `matratze mit fiberglas` 新站、以及重洗 `thedollscout` D1 缓存。
2. **S2 前置验钞生死关与蓝军增补外科特批（PASS_WITH_SURGICAL_EXEMPTIONS）**：
   - 确认 **`siteready-ai` 零改码**（`21/21` 公网 GA4 + `2/2` `(dpp)` 隔离与今日 4 条工作流全绿）。
   - **蓝军穿透核实并增补签批 `approved_closing_surgery`**：
     - 核实 `SURGERY_1`：[`run_cmo_loop.mjs`](file:///home/antigravity/f-tiger/agi-site/tools/cmo-monitor/run_cmo_loop.mjs#L532-L542) 与 [`membership_snapshot.mjs`](file:///home/antigravity/f-tiger/agi-site/tools/fleet/membership_snapshot.mjs#L39-L40) 确缺 `PROBE_UA`；同时纠正开拓院标注——[`bpj-ad-watch.yml`](file:///home/antigravity/f-tiger/agi-site/.github/workflows/bpj-ad-watch.yml) 已于 `13:43:30Z`（`50066897575`）自动跑绿刷新线端健康，但代码自愈缺 UA 漏洞必须修顺以防复发，并排查 `deploy-baipiaoji.yml` Step 67（`49992071229`）。
     - 核实并扩编 `SURGERY_2`：除 [`about.html`](file:///home/antigravity/f-tiger/agi-site/sites/agiscorecard/about.html) 与 [`deploy-getecoback.yml`](file:///home/antigravity/f-tiger/agi-site/.github/workflows/deploy-getecoback.yml#L1612-L1617) Step 92 守卫外，**蓝军增补 [`sites/agiscorecard/tools/probe-ua-preload.mjs`](file:///home/antigravity/f-tiger/agi-site/sites/agiscorecard/tools/probe-ua-preload.mjs)（及 `foresight/verify.mjs`、`earn/verify.mjs`）** 纳入白名单，彻底消除自定义 UA 被跳过导致的 Step 56 偶发 403；并加装 `fleet-heartbeat.yml` + 实网 `verify_fleet_live.py` 刷新要求与 `>=6.0h` D1 条件门槛。
     - 核实并精确界定 `SURGERY_3`：蓝军本地 Python 仿真 [`asin-sync-report.json`](file:///home/antigravity/f-tiger/agi-site/sites/getecoback/data/asin-sync-report.json) 证实，加入 `!datenspeicherung`、`!min/max-speicher`、`!messwertspeicher` 后，**`switchbot-meter`（`B09QBR7XJD`）5 门禁全绿通过**，而 `tp50` 与 `govee-h5075` 消除 Gate 5 误杀后仍被 Gate 3 精准拦截（`gate3_missing_token(TP50)` / `gate3_missing_token(H5075)`），证明该白名单修复**安全且严守 Gate 3 精度**。
3. **S3–S6 全关裁决（PASS）**：保留 `?url=` 预填直付深链，优先推 IndexNow 催熟 **`eco-luftbefeuchter-1220`（`2026-12-20` 到期，`T-3d`）**，保护 14 天冷启动资产并 arm 2026-12-17 实测红黑榜弹药（`58.3%` 主流站错 + `50%` 缺 `/llms.txt` + BPJ `53` 项漂移），人类 CEO 卡点零工程甩锅。

---

## Step 3：明日 `07:00` CRO 精确军令（严格限 `allowlist` 内零 UI 外科收口）

1. **`SURGERY_1`（支付自愈 UA 与会员监控清零）**：
   - 在 [`run_cmo_loop.mjs`](file:///home/antigravity/f-tiger/agi-site/tools/cmo-monitor/run_cmo_loop.mjs#L532-L542) 为 `POST /api/ad-web3-watch` 与复查 `GET /api/ads?doctor=1` 补齐 `'User-Agent': PROBE_UA`，并在 `!healRes.ok` 时显式记录告警（同步补单测 [`run_cmo_loop.test.mjs`](file:///home/antigravity/f-tiger/agi-site/tools/cmo-monitor/run_cmo_loop.test.mjs)）。
   - 在 [`membership_snapshot.mjs`](file:///home/antigravity/f-tiger/agi-site/tools/fleet/membership_snapshot.mjs#L39-L40) 为 `jsonFetch` 注入 `'User-Agent': 'FleetAnalyticsProbe/1.0 (membership-snapshot)'`（保持 [`membership_snapshot.test.mjs`](file:///home/antigravity/f-tiger/agi-site/tools/fleet/membership_snapshot.test.mjs) 全部隐私断言）。
   - 排查修复 [`verify-free-account-live.mjs`](file:///home/antigravity/f-tiger/agi-site/sites/baipiaoji/scripts/verify-free-account-live.mjs)（`deploy-baipiaoji.yml` Step 67）并派发 `cmo-revenue-monitor.yml` 与 `fleet-autopilot.yml` 验证 [`latest.json`](file:///home/antigravity/f-tiger/agi-site/data/cmo-monitor/latest.json) 与 [`membership.json`](file:///home/antigravity/f-tiger/agi-site/data/fleet-evolution/membership.json) 恢复全绿。
2. **`SURGERY_2`（GA4 收口、`agi` UA 预载修复、`eco` Step 92 与 D1/实网真值刷新）**：
   - 执行 `python3 tools/fleet-analytics/coverage.py --site agi --write` 并复验无参数 `coverage.py --site agi` 退出码 **`0`**。
   - 参照 BPJ [`probe-ua-preload.mjs`](file:///home/antigravity/f-tiger/agi-site/sites/baipiaoji/scripts/probe-ua-preload.mjs#L15-L20) 修复 [`sites/agiscorecard/tools/probe-ua-preload.mjs`](file:///home/antigravity/f-tiger/agi-site/sites/agiscorecard/tools/probe-ua-preload.mjs#L15-L17)，使其在脚本已设自定义 `user-agent`（如 `foresight/verify.mjs`、`earn/verify.mjs`）时仍追加 `FleetAnalyticsProbe/1.0`。
   - 修复 [`.github/workflows/deploy-getecoback.yml`](file:///home/antigravity/f-tiger/agi-site/.github/workflows/deploy-getecoback.yml#L1612-L1617) Step 92，使其在 Step 88 正常提交 `docs/trend-radar.md` 后仍可校验并记录本次实际部署的 `$DEPLOY_SHA`（不得削弱 `sites/getecoback/` 发布一致性）。
   - 派发 [`fleet-heartbeat.yml`](file:///home/antigravity/f-tiger/agi-site/.github/workflows/fleet-heartbeat.yml) 获取 `2026-12-17/18` 最新 `data/fleet-d1-budget.json`（**仅当** `>= 6.0h` UTC 稳态仍 `> 55%` 且由 `baipiaoji-hits` 驱动时方允许改 [`account-submissions.js`](file:///home/antigravity/f-tiger/agi-site/sites/baipiaoji/functions/api/account-submissions.js)），并通过可联网 Runner 刷新 [`fleet-live-verify-report.json`](file:///home/antigravity/f-tiger/agi-site/data/fleet-live-verify-report.json) 至 `>=80/80 PASS`。
3. **`SURGERY_3`（纯数据 `storage_veto` 纠偏 + ASIN 同步 + IndexNow 催熟 `12-20` 赌注）**：
   - 在 [`storage_veto.txt`](file:///home/antigravity/f-tiger/agi-site/sites/getecoback/tools/storage_veto.txt) 增补 `!datenspeicherung`、`!min/max-speicher`、`!messwertspeicher` 并在 [`check_storage_veto.py`](file:///home/antigravity/f-tiger/agi-site/sites/getecoback/tools/check_storage_veto.py) 补充正反单测（保持全部电池/阳台储能 100% 拦截且绝不放松 Gate 3）。
   - 跑 `python3 sites/getecoback/tools/sync_asins.py --browser --refresh --apply` + `verify_asins_de.py`（遇 503/不匹配诚实留 `/s?k=`），并重点向 IndexNow 推送含 **`https://getecoback.com/guide/luftbefeuchter-ratgeber.html`**（`eco-luftbefeuchter-1220` 距 `2026-12-20` 仅 `T-3d`）在内的 DE/US/SiteReady 核心变现页。

---

## 人类 CEO 外部后台卡点清单（`owner_high_roi_blockers`）

1. **Amazon.de PartnerNet 后台（`getecoback-21`）**：完成 SEPA 银行收款与税务入驻核验，释放已累计的 **`€30.83`**（20 件已发货）佣金提现。
2. **Amazon Associates US 后台（`ecoback0d-20`）**：补齐并提交 **W-8BEN** 税务表以解冻账户，核实 180 天 3 单保号截止期。
3. **德国 Verivox / Tarifcheck（Awin / FinanceAds）**：抢占明日 `2026-12-18` 德国联邦参议院电税表决与 2027 附加费调价窗口，完成免费注册并取得 `EnWG § 20a` 换电推广直链（`>= €20–€55 CPA`）。
4. **Resend 与 Creem 生产商户后台**：核查发信域 SPF/DKIM/DMARC 声誉面板（`pilot_990_v2_fasttrack` 维持 30/30 熔断），并复核 5 档 EU Battery DPP、3 档 SiteReady Core 与 3 档 BaiPiaoJi 生产 Webhook 签收状态。
