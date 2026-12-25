# 趋势雷达（机器凝练层 · 每日自动生成）

> 本文件由 `tools/trend_radar.py` 在每日定时部署中生成。它只凝练信号，不做判断——
> 每小时 Routine 以此为常设选题输入，任何候选仍须过 KGR/SERP 判定与蚕食检查。

## 1. 天气前瞻（需求的领先指标）
- 未来 7 天最高温：**12 °C**（Frankfurt，2026-12-25）— 平静

## 2. 季节日历：距 **Frühjahr** 还有 **66 天**

## 3. 自有漏斗：周环比加速中的页面（n7 vs 前 7 天）
- `/go.html` — 4 → 26
- `/kategorie/luftqualitaet.html` — 3 → 6
- `/guide/fritz-smart-thermo-302-batterie-leer.html` — 0 → 4
- `/kategorie/klimaanlagen.html` — 2 → 3
- `/it/` — 0 → 3
- `/guide/heizluefter-schaltet-sich-aus.html` — 1 → 3
- `/guide/adsorptionsentfeuchter-vs-kompressor-keller.html` — 0 → 3
- `/feuchte-entfeuchtung.html` — 0 → 3
- `/en/guide/desiccant-vs-compressor-dehumidifier.html` — 0 → 3
- `/en/` — 0 → 3

## 4. 未满足需求（站内搜索零命中，28 天）
- 队列为空（搜索功能刚上线或所有查询都有命中）

## 5. 漏斗事件周环比
| 事件 | 前7天 | 近7天 |
|---|---|---|
| page_view | 109 | 145 |
| cold_now | 26 | 24 |
| popup_view | 9 | 10 |
| popup_close | 6 | 8 |
| feuchte_now | 6 | 8 |
| affiliate_click | 4 | 2 |
| strom_now | 0 | 1 |
| buyer_view | 0 | 1 |
| video_play | 1 | 0 |
| popup_click | 3 | 0 |
| btu_calc | 1 | 0 |
| amz_click:card:schmidbauer-isp-t-700-inf | 2 | 0 |
| affiliate_outbound_click | 2 | 0 |

## 6. 发现层：AI 引荐事件与未经验证的 MCP 请求
- 完整 UTC 窗口：2026-12-18 至 2026-12-25（不含结束日）。
- 可识别 AI 引荐的页面浏览事件：**5/135 = 3.7%**。分母含直接与站内引荐；不是独立用户或会话份额。
- 已剔除标记为机器人及 CI 路径；历史未知 UA 仍保留，不能认定全是真人。
- 引荐不是引用覆盖率；无 Referrer 的 AI 到访可能无法识别，Google AI 搜索无法由此单独拆分。
- 不以低基数的百分比触发 GEO 扩张；先核查落地页、任务完成及商家点击，再决定投入。
- MCP 请求计数（接口的近28天窗口，未验证独立采用）：entfeuchter_ablaufcheck×104、hitzewelle_vorschau×94、luftreiniger_ersatzfilter_zuordnung×47、entfeuchter_kalt_modellbeleg×22、fenster_beschlag_einordnen×20、klimaanlage_filterpflege_check×18、mobile_klima_einlagern_check×17、entfeuchter_leerer_tank_check×17、saugroboter_station_aufstellcheck×13、geraet_wahl×12
- 请求数不等于真实客户、AI 引用或到站访问；探针/自动化/重复调用仍需独立核验，不能据此触发扩工具集。

---
_生成于 2026-12-25（UTC 日界）_
