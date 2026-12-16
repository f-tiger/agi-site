# 趋势雷达（机器凝练层 · 每日自动生成）

> 本文件由 `tools/trend_radar.py` 在每日定时部署中生成。它只凝练信号，不做判断——
> 每小时 Routine 以此为常设选题输入，任何候选仍须过 KGR/SERP 判定与蚕食检查。

## 1. 天气前瞻（需求的领先指标）
- 未来 7 天最高温：**12 °C**（München，2026-12-20）— 平静

## 2. 季节日历：距 **Frühjahr** 还有 **75 天**

## 3. 自有漏斗：周环比加速中的页面（n7 vs 前 7 天）
- `/go.html` — 0 → 8
- `/guide/richtig-lueften-im-winter.html` — 1 → 2
- `/guide/luftentfeuchter-zieht-kein-wasser.html` — 1 → 2
- `/guide/lichterkette-stromkosten.html` — 0 → 2
- `/guide/klimaanlage-vs-luftkuehler.html` — 0 → 2
- `/guide/klimaanlage-kippfenster.html` — 0 → 2
- `/guide/infrarotheizung-gegen-schimmel.html` — 0 → 2
- `/guide/heizung-30-qm.html` — 0 → 2
- `/guide/heizung-20-qm.html` — 0 → 2
- `/guide/heizdecke-stromverbrauch.html` — 0 → 2

## 4. 未满足需求（站内搜索零命中，28 天）
- 队列为空（搜索功能刚上线或所有查询都有命中）

## 5. 漏斗事件周环比
| 事件 | 前7天 | 近7天 |
|---|---|---|
| page_view | 135 | 105 |
| cold_now | 37 | 22 |
| feuchte_now | 14 | 8 |
| popup_view | 13 | 7 |
| popup_close | 5 | 4 |
| affiliate_click | 3 | 4 |
| popup_click | 0 | 3 |
| amz_click:card:schmidbauer-isp-t-700-inf | 0 | 2 |
| affiliate_outbound_click | 0 | 2 |
| video_play | 0 | 1 |
| laundry_view | 0 | 1 |
| btu_calc | 0 | 1 |
| strom_now | 1 | 0 |
| seal_fit | 1 | 0 |

## 6. 发现层：AI 引荐事件与未经验证的 MCP 请求
- 完整 UTC 窗口：2026-12-09 至 2026-12-16（不含结束日）。
- 可识别 AI 引荐的页面浏览事件：**0/99 = 0.0%**。分母含直接与站内引荐；不是独立用户或会话份额。
- 已剔除标记为机器人及 CI 路径；历史未知 UA 仍保留，不能认定全是真人。
- 引荐不是引用覆盖率；无 Referrer 的 AI 到访可能无法识别，Google AI 搜索无法由此单独拆分。
- 不以低基数的百分比触发 GEO 扩张；先核查落地页、任务完成及商家点击，再决定投入。
- MCP 请求计数（接口的近28天窗口，未验证独立采用）：hitzewelle_vorschau×77、entfeuchter_ablaufcheck×64、klimaanlage_filterpflege_check×36、entfeuchter_leerer_tank_check×36、mobile_klima_einlagern_check×35、entfeuchter_kalt_modellbeleg×32、geraet_wahl×25、luftreiniger_ersatzfilter_zuordnung×24、abluftplatte_lochposition_pruefen×12、ab_haushaltsversuch_stoerfaktoren×11
- 请求数不等于真实客户、AI 引用或到站访问；探针/自动化/重复调用仍需独立核验，不能据此触发扩工具集。

---
_生成于 2026-12-16（UTC 日界）_
