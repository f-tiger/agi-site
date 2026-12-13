# OPC V24 三院制治理升级与晚间投委会督察备忘录（IC Board Memo · 2026-12-13）

- **签发席位**：OPC 独立投资委员会主席兼蓝军总督察（V24 Governance Overhaul — `ADOPT_AND_SURGICALLY_REFINE`）
- **军令编号与时间**：`ic-2026-12-13-2200-v24` · `2026-12-13T15:15:00Z`
- **强制军令状态**：**`ACTIVE_GROWTH_AND_DISTRIBUTION`**（由旧版机械 `CODE_FREEZE_DISTRIBUTION_ONLY` 正式升级；`cro_last_commit_grade = "A"`；`revert_commits = []`；**14 天冷启动宽限期** `2026-12-13` 至 `2026-12-27` 生效）
- **核心治理范式升级**：废除将创始人主动拓收动作一刀切打成“路灯病违令冻结”的僵化教条，确立 **「采纳创始人增长意图 + 工程外科微创精修（`ADOPT_AND_SURGICALLY_REFINE`）」**：
  1. **`FOUNDER_GROWTH_COMMIT` 豁免与保护**：凡创始人在 `07:00` 常规窗口之外推进的获客工具页、邮件转化升级、Creem 自助收银桥接、无 Cookie 漏斗埋点与联盟 `/dp/` 覆盖扩容，一律归为 `FOUNDER_GROWTH_COMMIT`——**绝不计入路灯空转惩罚，绝不回滚**。
  2. **14 天冷启动宽限期（14-Day Cold-Start Grace Window）**：新上线 SEO/GEO 页面、新邮件模板与新 Creem 变现桥接在首 14 天内不会因搜索引擎收录或收件箱阅读的自然延迟而被误触发冻结。
  3. **硬否决/冻结权严格收敛至 4 条真红线**：(a) 客户 PII 泄露或破坏 [`(dpp)/layout.tsx`](file:///home/antigravity/f-tiger/siteready-ai/apps/web/src/app/%28dpp%29/layout.tsx) 零 Cookie GDPR 隔离；(b) 削弱 Negative ICP 22 家巨头黑名单；(c) 破坏线上 Creem 收银或触发 `> 6%` 硬退信率；(d) 耗尽 Cloudflare D1/Worker 硬配额（`> 80%`）。
  4. **严禁向人类 CEO 反向委派工程杂活**：[`opc_ic_audit_pack.py`](file:///home/antigravity/f-tiger/agi-site/tools/fleet/opc_ic_audit_pack.py) 与 [`opc_okr_reconcile.py`](file:///home/antigravity/f-tiger/agi-site/tools/fleet/opc_okr_reconcile.py) 已内置正则硬校验，禁止将任何脚本执行、`registry.json` / `energy-partner.json` 配置或工作流开关推给人类 CEO。

---

## Step 1：今日创始人增长战果全量采纳与 5 项外科微创精修验真

### 1. 今日保留并采纳的核心增长资产（评级：**`A`**）
1. **SiteReady 3 大高意图 GEO 获客落地工具页**：
   - `/ai-agent-readiness-checker`（实网 HTTP `200`）
   - `/bfsg-accessibility-checker`（实网 HTTP `200`）
   - `/eu-battery-passport-qr-generator`（实网 HTTP `200`）
   - 均已确认收录于 [`sitemap.ts`](file:///home/antigravity/f-tiger/siteready-ai/apps/web/src/app/sitemap.ts) 并享 14 天冷启动宽限期。
2. **惩罚前置高转化视觉外联邮件与首屏 `$79` 印厂锁码架构**：100% 保留 [`auto-dispatcher.mjs`](file:///home/antigravity/f-tiger/siteready-ai/tools/gtm/auto-dispatcher.mjs) 高视觉冲击力首屏卡片与「回复样张免点外链」防钓鱼信任设计。
3. **白嫖计（BaiPiaoJi）Creem 全自动验单与上站桥接（`90c8859`）**：保留 [`bpj-creem-verify/handler.ts`](file:///home/antigravity/f-tiger/siteready-ai/apps/web/src/app/api/internal/bpj-creem-verify/handler.ts) 与 [`webhooks/creem/handler.ts`](file:///home/antigravity/f-tiger/siteready-ai/apps/web/src/app/api/webhooks/creem/handler.ts)，在 [`opc_okr_reconcile.py`](file:///home/antigravity/f-tiger/agi-site/tools/fleet/opc_okr_reconcile.py) `G1_b2b_net_usd` 中正式建立三线 SKU 独立分区核算（`fasttrack29`: `prod_5wDp6TvjQW1lnPSMG8yypV` `\$29`；`homepage79`: `prod_6JCAqhQP33y51EnElMNwJ9` `\$79`），与 SiteReady Core（3 SKUs）及 EU Battery DPP（5 SKUs）严格分区，零交叉污染。
4. **GetEcoBack 冬季目录 `/dp/` 跃升（`a4ed612`）与早间 D1 止血（`08a3245`）**：100% 保留德站 UI 与实网 **`78.4%`（`98/125`, `52` 个唯一 ASIN）** `/dp/` 直链覆盖率；D1 今日读速降至 **`31.8%`**（远低于 `80%` 硬红线）。

### 2. 已落地并全门禁验真的 5 项外科微创精修（双仓零回滚、零功能阉割）
1. **Track A1 — `G-PJXS6PG6EG` 无 Cookie 漏斗流正式合规确权**：
   - 在 [`tools/fleet-analytics/registry.json`](file:///home/antigravity/f-tiger/agi-site/tools/fleet-analytics/registry.json) 中正式注册 `"siteready"` -> `G-PJXS6PG6EG`（`external: true`, `opennext-cloudflare-ssr`），同时在 [`coverage.py`](file:///home/antigravity/f-tiger/agi-site/tools/fleet-analytics/coverage.py)、[`verify-live.mjs`](file:///home/antigravity/f-tiger/agi-site/tools/fleet-analytics/verify-live.mjs) 与 [`check-registry.py`](file:///home/antigravity/f-tiger/agi-site/tools/fleet-analytics/check-registry.py) 中按 `STATIC_REGISTRY` 隔离哈希计算，确保全舰队 18 个静态站线上版本哈希 **`baa85eb672f2` 100% 零变动**（`verify-live.mjs siteready / agi / eco / bpj` 实网全绿），并同步对齐 [`FleetGa4Bridge.tsx`](file:///home/antigravity/f-tiger/siteready-ai/apps/web/src/components/FleetGa4Bridge.tsx)、[`GEMINI.md`](file:///home/antigravity/f-tiger/siteready-ai/GEMINI.md) 与 [`AGENTS.md`](file:///home/antigravity/f-tiger/agi-site/AGENTS.md)，严格守护 `/(dpp)/01/*` 与 `/(dpp)/p/*` 零 Cookie、零 GA4 法定隔离。
2. **Track A2 — 真值驱动 `/llms.txt` 实时探测与 `EN 301 549 V3.2.1 + V4.1.1` 法规精准对齐**：
   - 在 [`auto-dispatcher.mjs`](file:///home/antigravity/f-tiger/siteready-ai/tools/gtm/auto-dispatcher.mjs) 新增 SSRF 安全 `probeDomainLlmsTxtStatus`：仅当目标域名实测确认返回 HTTP `404`/`410`（或快照确证 `404`）时才渲染「`另实测 /llms.txt 返回 404`」，否则动态切换至已验证的「`叠加 § 14 BFSG 现行 EN 301 549 V3.2.1 / V4.1.1 前瞻基准与 EU 2023/1542 Art. 77 扫码履约缺口`」；同步校准 [`drip-templates.ts`](file:///home/antigravity/f-tiger/siteready-ai/apps/web/src/lib/gtm/drip-templates.ts) 法规表述。
3. **Track A3 — 以增值序列 `FOLLOWUP_GEO_AND_DPP_UPGRADE` 替代粗暴 `SENT` 重置 + 三域 IndexNow 实网 `200` 推送**：
   - 新增 D1 迁移 [`0010_followup_geo_and_dpp_upgrade.sql`](file:///home/antigravity/f-tiger/siteready-ai/apps/web/migrations/0010_followup_geo_and_dpp_upgrade.sql) 并升级 [`gtm-telemetry/handler.ts`](file:///home/antigravity/f-tiger/siteready-ai/apps/web/src/app/api/internal/gtm-telemetry/handler.ts)：保留历史 `INITIAL_CNY_AUDIT` `SENT` 审计记录不可篡改，通过 `INSERT OR IGNORE` 投递增值步 `FOLLOWUP_GEO_AND_DPP_UPGRADE`，严格受每日域名预热配额、`.outOfScope` 22 巨头黑名单、`DE_EU` 冷邮拦截与已付费自动取消保护。
   - 修复 [`post-deploy-fleet-index-sync.mjs`](file:///home/antigravity/f-tiger/siteready-ai/tools/seo/post-deploy-fleet-index-sync.mjs) 跨域名单密钥 404 漏洞，绑定三域各自托管密钥并完成实网推送：`siteready.agiscorecard.com`（`191` URLs -> `SUBMITTED_OK 200`）、`agiscorecard.com`（`365` URLs -> `SUBMITTED_OK 200`）、`getecoback.com`（`197` URLs -> `SUBMITTED_OK 200`）。
4. **Track B1 & B2 — CMO 监控 MCP `v1.1.0` SemVer 解锁与 GetEcoBack ASIN 真值卫生**：
   - 修复 [`run_cmo_loop.mjs`](file:///home/antigravity/f-tiger/agi-site/tools/cmo-monitor/run_cmo_loop.mjs) 使其支持 SemVer `>= 1.0.0`（消除 `/api/mcp` `v1.1.0` 假告警）。
   - 在保持 `getecoback` 25 款冬季型号 `/dp/` 链接在线的同时，将 16 款受亚马逊数据中心 `503` 拦截尚未经住宅网络实测的型号在 [`winter-products-de.json`](file:///home/antigravity/f-tiger/agi-site/sites/getecoback/data/winter-products-de.json) 与 [`winter-asin-verify-report.json`](file:///home/antigravity/f-tiger/agi-site/sites/getecoback/data/winter-asin-verify-report.json) 中诚实标注为 `asin_verified: false, verify_state: "pending_residential_probe"`（仅对确认 `404` 降级 `/s?k=`，零误伤、零虚报），并对 `product-catalog.json` 19 款 `null` SKU 执行自动化巡检（受数据中心 `503` 阻断项保持安全 `/s?k=`）。
5. **Track B3 — EcoBack Shorts 话题门禁加固与 Dec 12 YouTube Short (`HSUZAluYFpQ`) 截断尾注清洗**：
   - 加固 [`geo_citation_footer.py`](file:///home/antigravity/f-tiger/agi-site/ecoback_shorts/geo_citation_footer.py) 与 [`b2b_dealer_hook_rotator.py`](file:///home/antigravity/f-tiger/agi-site/ecoback_shorts/b2b_dealer_hook_rotator.py)，杜绝室内供暖/除湿视频混入 `Art. 41 EU-Batterieverordnung`，精确剥离 `--- Art. 41 EU-Batterieveror` 截断残尾，并新增 [`scrub_youtube_short_description.py`](file:///home/antigravity/f-tiger/agi-site/ecoback_shorts/scrub_youtube_short_description.py) 与 [`daily_ecoback_short.yml`](file:///home/antigravity/f-tiger/agi-site/.github/workflows/daily_ecoback_short.yml) 一键清洗工作流。

---

## Step 2：S1–S6 逆向商业飞轮终审裁决（`rainmaker-v23-2026-12-13`）

| 关卡 | V24 投委会裁决 | 核心依据与增长配置 |
| --- | --- | --- |
| **S1 流血痛点关** | **PASS（全量采纳）** | 紧扣 `2027-02-18` 欧盟电池护照强制红线（`2/6` 春节印厂截单倒计时）、德国 `BFSG § 14/§ 37`（现行 `EN 301 549 V3.2.1` 法定基线 + `V4.1.1` 前瞻）、白嫖计开发者极速上站刚需与德国深冬除湿省电刚需。 |
| **S2 前置验钞生死关** | **PASS（三线 SKU 收银完备）** | SiteReady Core（`\$9.90/\$29/\$99`）、EU Battery DPP（`\$79–\$1,499`）、BaiPiaoJi `90c8859` 自助桥（`\$29/\$79`）与德国 Amazon.de `78.4%` `/dp/` 四大变现通道全部在线且独立分账。 |
| **S3 水道截流关** | **PASS（三域 753 URL IndexNow `200`）** | 3 大 GEO 工具页、三域各自密钥 IndexNow 实网 `200` 推送与真值驱动 `FOLLOWUP_GEO_AND_DPP_UPGRADE` 跟进序列全面打通。 |
| **S4 最小成品履约关** | **`ACTIVE_GROWTH_AND_DISTRIBUTION`** | 14 天冷启动宽限期护航，聚焦漏斗转化监测、预热限额内增值跟进投递、德国站 ASIN 存活/补齐与到期赌注如实结算。 |
| **S5 复购与数据壁垒关** | **PASS（高复利护城河）** | 白嫖计 `$0` 反向徽章 DR 复利 + `90c8859` 零人工上站桥 + SiteReady CMYK K100 印厂矢量与实测 DOM 报告。 |
| **S6 单位经济与真人卡点** | **PASS（零工程甩锅）** | D1 今日增速 `31.8%` 健康可控；人类 CEO 待办严格限定为 3 项外部平台实名收款/税务/开户动作。 |

---

## Step 3：明日 `07:00` CRO 执行军令（`ACTIVE_GROWTH_AND_DISTRIBUTION`）

1. **Step 0（D1 跨日稳态复核 + 三线 Creem SKU 与 GEO 净漏斗对账）**：核实跨自然日 D1 稳态读速维持 `<= 50%`（严禁重改 `thedollscout` 缓存）；读取 `G-PJXS6PG6EG` 与 `sr_edge_funnel_events` 在 3 大新 GEO 工具页的真实访问与扫描转化，并对账 Creem 三线 SKU 分区（含 BaiPiaoJi `prod_5wDp6TvjQW1lnPSMG8yypV` `\$29` 与 `prod_6JCAqhQP33y51EnElMNwJ9` `\$79`）。
2. **Step 1（真值驱动外联与 `FOLLOWUP_GEO_AND_DPP_UPGRADE` 安全投递）**：在域名每日预热配额内投递经实测校验的视觉外联与增值跟进邮件（严守 22 巨头黑名单、`DE_EU` 禁冷邮与 `<= 6%` 硬退信红线；旧纯文本 `pilot_990_v2_fasttrack` 维持 `30/30` 熔断停发，由 `90c8859` 自助桥承接付费上站）。
3. **Step 2（GetEcoBack ASIN 5 门禁持续补齐 + IndexNow 增量同步）**：守护德站 `78.4%` `/dp/` 覆盖率，对 `product-catalog.json` 剩余 `19/48` `null` SKU 与 `16` 款 `pending_residential_probe` 冬季型号持续做非破坏性验真（仅确认 `404` 时降级，遇 `503` 绝不误砍线上 `/dp/`）。
4. **Step 3（到期赌注如实结算）**：如实结算 `2026-12-14` `after35-reveal-1214`（严禁扩写冻结实验子站），运行全套门禁并更新 [`fleet-master-run.json`](file:///home/antigravity/f-tiger/agi-site/data/fleet-master-run.json)。
5. **仅限人类 CEO 外部实名卡点（零代码杂活）**：
   - **#1（5 分钟 · 提现 `€30.83`）**：Amazon.de PartnerNet（`getecoback-21`）完成 SEPA 收款与税务清单；
   - **#2（5 分钟 · 美区税务）**：Amazon.com Associates（`ecoback0d-20`）在线提交 `W-8BEN` 税表；
   - **#3（5 分钟 · 德国换电高佣开户）**：在 [Verivox 合作计划](https://www.verivox.de/partnerprogramm/) 完成商户注册并获取比价推广链接（工程接入由自动化代理全权负责）。
