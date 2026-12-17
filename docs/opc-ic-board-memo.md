# OPC 独立投委会暨红蓝军变现督战备忘录（2026-12-17 V26 反泡沫现金线扩张版）

- **指令编号**：`ic-2026-12-17-v26-cashline-expansion`
- **执行模式令**：**`REVENUE_FIRST_CONVERSION_UNLOCK`**（正式解除全局连坐 `SAMPLE_LOCK_HOLD`；强制执行 **`<=20%` SRE 清障上限 + `>=80%` 真现金线扩张必交令**）
- **历史 8 日复盘定性**：过去 8 天 `$0.00` B2B 营收的根本原因，是三院被「白嫖计 `/submit` 代投机器人泡沫 + SiteReady MCP 目录爬虫泡沫」误导，同时被全局 `SAMPLE_LOCK_HOLD` 与 100% CI/WAF 保洁杂活锁死，既未修复德国站真实出点击页的 `14/18` `/s?k=` 漏损，也未察觉 `DB_EU.gtm_autonomy_state` 6.0% 退信静默停机与 Google GSC `1/44` 收录瓶颈。

---

## 一、红蓝军现金线对抗检验裁决（Red/Blue-Team Adversarial Verdict）

| 现金线 | 红军实盘刺破（Live D1 / GSC 底牌） | 蓝军 10x 扩张强制军令 |
| :--- | :--- | :--- |
| **现金线 1：`getecoback.com` DE（唯一已出单 `€30.83 / 20 件`）** | 28 天 18 次真实人类点击中 **14 次（`77.8%`）落入 `amazon.de/s?k=`**（`heizung-30/40/50-qm`、`schmidbauer-infrarotheizung-test`、`midea-portasplit-ausverkauft-alternativen`、`wohnmobil-feuchtigkeit-winter` 首屏 `toppick` 均跳搜索），致 Direct 单为 `0`；且只推 Bing IndexNow，GSC 巡检数为 `0`。 | **① 48h 止漏**：优先把 D1 `ev` 真实出点击页面的 `toppick` 与首屏对比卡 100% 换成 5 门禁核验 `/dp/` 直链；**② 赢家母题扩流**：围绕已被 Google.de 验证给点击的 `[型号] Test`、`[断货款] Alternativen`、`[品类] [20-50] qm` 扩建高意图对比页并盯 GSC 收录；**③ 高 CPA 叠乘**：在电费 TCO 下方紧挂 `EnWG § 20a` 换电比价。 |
| **现金线 2：`siteready.agiscorecard.com` B2B（`T-62d` 电池法 + `BFSG`）** | `DB_EU.gtm_autonomy_state` 已于 `12-16T07:04Z` 因 `3/50 = 6.0%` 退信静默暂停（62 封泛客服邮件仅 `1` 家 `WARM_VISITED`，497 次为邮件网关预扫）；Google GSC 仅收录 `1/44` 页（`/eu-battery`），但**仅这 1 页自然搜索就带来了 1 位点击价格 CTA 的真人买家**！ | **① 退信提纯解封**：纳管 `DB_EU` 监控，剔除 `gtm_send_queue` 死信泛客服别名（压至 `<3%`）后恢复非巨头 SKU 级缺口外联；**② Google 买方词突围**：借 `agiscorecard.com` 母站权重与 GSC 巡检把 `44` 页德/英/中电池二维码与 `BFSG` 工具推进 Google 索引，强化「自家品牌半成品预览 -> `$9.90/$79` 一键去水印解锁」。 |
| **现金线 3：`baipiaoji.com/submit`（日均 35–51 条代投脚本反薅）** | 920 条提交中 `authenticated_founder` 仅 `6` 条，85–90%+ 为 `@mail.grokbot.com`、`@thereisnomoat.fyi` 及出海套壳站群 Playwright 外链群发机。 | **关门变现**：永久禁止向未登录 `/submit` 发邮件；免费 `nofollow` 排队强制 Google OAuth 实名登录，未登录/代投脚本唯一上链通道锁定 `$29`（`prod_5wDp6TvjQW1lnPSMG8yypV`）/ `$79`（`prod_6JCAqhQP33y51EnElMNwJ9`）Creem 即刻 `dofollow` 自动上架。 |

---

## 二、明日 `07:00` CRO 强制考核标准

1. **前置顺手清障（硬限 `<=20%` 耗时）**：快速补齐 `PROBE_UA`、`about.html` `coverage.py --site agi --write`、`deploy-getecoback.yml` Step 92 与 `storage_veto.txt` `!datenspeicherung` 白名单。**若明日仅提交此类内部脚本修复而无现金线交付，直接判 `C`！**
2. **必交赚钱主刀（`>=80%` 算力）**：必须完成上述现金线 1 / 2 / 3 中至少 1 项面向真实买家的线上转化或获客扩容交付，并在 `data/fleet-bets.json` 登记 7–14 天真金白银/真买家点击判定线。
