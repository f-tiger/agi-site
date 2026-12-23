# 趋势雷达（机器凝练层 · 每日自动生成）

> 本文件由 `tools/trend_radar.py` 在每日定时部署中生成。它只凝练信号，不做判断——
> 每小时 Routine 以此为常设选题输入，任何候选仍须过 KGR/SERP 判定与蚕食检查。

## 1. 天气前瞻（需求的领先指标）
- 天气数据本轮不可用（open-meteo 未响应）— heat 层自身有独立降级，无需处理

## 2. 季节日历：距 **Frühjahr** 还有 **68 天**

## 3. 自有漏斗：周环比加速中的页面（n7 vs 前 7 天）
- `/go.html` — 8 → 26
- `/` — 12 → 15
- `/kategorie/luftqualitaet.html` — 3 → 6
- `/kategorie/heizen.html` — 2 → 5
- `/guide/fritz-smart-thermo-302-batterie-leer.html` — 0 → 4
- `/waeschetrockner-oder-luftentfeuchter.html` — 2 → 3
- `/kategorie/klimaanlagen.html` — 2 → 3
- `/kategorie/energie-sparen.html` — 2 → 3
- `/guide/was-bedeutet-btu.html` — 1 → 3
- `/guide/richtig-lueften-im-winter.html` — 2 → 3

## 4. 未满足需求（站内搜索零命中，28 天）
- 队列为空（搜索功能刚上线或所有查询都有命中）

## 5. 漏斗事件周环比
| 事件 | 前7天 | 近7天 |
|---|---|---|
| page_view | 99 | 155 |
| cold_now | 22 | 27 |
| popup_view | 7 | 12 |
| popup_close | 4 | 8 |
| feuchte_now | 8 | 8 |
| affiliate_click | 4 | 2 |
| strom_now | 0 | 1 |
| video_play | 1 | 0 |
| popup_click | 3 | 0 |
| laundry_view | 1 | 0 |
| btu_calc | 1 | 0 |
| amz_click:card:schmidbauer-isp-t-700-inf | 2 | 0 |
| affiliate_outbound_click | 2 | 0 |

## 6. 发现层：AI 引荐事件与未经验证的 MCP 请求
- 完整 UTC 窗口：2026-12-16 至 2026-12-23（不含结束日）。
- 可识别 AI 引荐的页面浏览事件：**5/141 = 3.5%**。分母含直接与站内引荐；不是独立用户或会话份额。
- 已剔除标记为机器人及 CI 路径；历史未知 UA 仍保留，不能认定全是真人。
- 引荐不是引用覆盖率；无 Referrer 的 AI 到访可能无法识别，Google AI 搜索无法由此单独拆分。
- 不以低基数的百分比触发 GEO 扩张；先核查落地页、任务完成及商家点击，再决定投入。
- MCP 请求计数（接口的近28天窗口，未验证独立采用）：entfeuchter_ablaufcheck×94、hitzewelle_vorschau×91、luftreiniger_ersatzfilter_zuordnung×41、klimaanlage_filterpflege_check×22、entfeuchter_leerer_tank_check×22、mobile_klima_einlagern_check×21、entfeuchter_kalt_modellbeleg×20、fenster_beschlag_einordnen×15、ab_haushaltsversuch_stoerfaktoren×12、abluftplatte_lochposition_pruefen×11
- 请求数不等于真实客户、AI 引用或到站访问；探针/自动化/重复调用仍需独立核验，不能据此触发扩工具集。

---
_生成于 2026-12-23（UTC 日界）_
