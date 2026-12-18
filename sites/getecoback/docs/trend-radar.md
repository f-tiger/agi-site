# 趋势雷达（机器凝练层 · 每日自动生成）

> 本文件由 `tools/trend_radar.py` 在每日定时部署中生成。它只凝练信号，不做判断——
> 每小时 Routine 以此为常设选题输入，任何候选仍须过 KGR/SERP 判定与蚕食检查。

## 1. 天气前瞻（需求的领先指标）
- 未来 7 天最高温：**12 °C**（Frankfurt，2026-12-20）— 平静

## 2. 季节日历：距 **Frühjahr** 还有 **73 天**

## 3. 自有漏斗：周环比加速中的页面（n7 vs 前 7 天）
- `/` — 12 → 17
- `/kategorie/heizen.html` — 3 → 4
- `/kategorie/luftqualitaet.html` — 2 → 3
- `/guide/klimaanlage-wann-kaufen.html` — 0 → 3
- `/guide/infrarotheizung-gegen-schimmel.html` — 0 → 3
- `/eu-batteriepass-geprueft.html` — 0 → 3
- `/en/guide/electric-heater-40-sqm.html` — 1 → 3
- `/guide/luftentfeuchter-zieht-kein-wasser.html` — 1 → 2
- `/guide/luftentfeuchter-10-qm.html` — 0 → 2
- `/guide/lichterkette-stromkosten.html` — 0 → 2

## 4. 未满足需求（站内搜索零命中，28 天）
- 队列为空（搜索功能刚上线或所有查询都有命中）

## 5. 漏斗事件周环比
| 事件 | 前7天 | 近7天 |
|---|---|---|
| page_view | 114 | 114 |
| cold_now | 22 | 27 |
| popup_view | 10 | 9 |
| popup_close | 3 | 6 |
| feuchte_now | 18 | 6 |
| affiliate_click | 2 | 4 |
| popup_click | 0 | 3 |
| amz_click:card:schmidbauer-isp-t-700-inf | 0 | 2 |
| affiliate_outbound_click | 0 | 2 |
| video_play | 0 | 1 |
| btu_calc | 0 | 1 |
| strom_now | 1 | 0 |
| seal_fit | 1 | 0 |
| laundry_view | 1 | 0 |

## 6. 发现层：AI 引荐事件与未经验证的 MCP 请求
- 完整 UTC 窗口：2026-12-11 至 2026-12-18（不含结束日）。
- 可识别 AI 引荐的页面浏览事件：**2/109 = 1.8%**。分母含直接与站内引荐；不是独立用户或会话份额。
- 已剔除标记为机器人及 CI 路径；历史未知 UA 仍保留，不能认定全是真人。
- 引荐不是引用覆盖率；无 Referrer 的 AI 到访可能无法识别，Google AI 搜索无法由此单独拆分。
- 不以低基数的百分比触发 GEO 扩张；先核查落地页、任务完成及商家点击，再决定投入。
- MCP 请求计数（接口的近28天窗口，未验证独立采用）：hitzewelle_vorschau×77、entfeuchter_ablaufcheck×72、entfeuchter_leerer_tank_check×34、klimaanlage_filterpflege_check×33、mobile_klima_einlagern_check×32、entfeuchter_kalt_modellbeleg×32、luftreiniger_ersatzfilter_zuordnung×28、abluftplatte_lochposition_pruefen×13、ab_haushaltsversuch_stoerfaktoren×12、fenster_beschlag_einordnen×10
- 请求数不等于真实客户、AI 引用或到站访问；探针/自动化/重复调用仍需独立核验，不能据此触发扩工具集。

---
_生成于 2026-12-18（UTC 日界）_
