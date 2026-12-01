# 舰队需求摘要 · 2026-12-01

零 AI 汇总;每条带日期;它是**选题输入不是选题依据**,任何由此引出的页面仍过三门(数据/需求/变现)。

## 用户痛点雷达 → Jarvis 站点扩展

研究复核记录；不是实时 Reddit 抓取，也不是独立客户或付费验证。原始社区材料保留在私有工作记录。
每站最多一个待执行项；核验不足只派复核，已完成/进行中/阻塞/否决的任务不重复派发。

- **baipiaoji · 编程任务对应的额度、重置周期与续费选择** [hold]
  - ID: bpj-coding-quota-20261031；原帖与日期门通过来源数: 0；复盘: 2026-11-07
  - 下一步: 核对现有选型页的新旧订阅分组、额度单位与重置规则；先确认官方方案适用人群，再补具体事实缺口。
  - 门槛/反证: status is done；原帖回复有相反体验；现有 BPJ 选型器已覆盖多数决策。官方方案可能区分新旧订阅，不能把旧套餐一律判错或批量覆盖。
- **agiscorecard · AI 结论缺少业务背景与来源支撑** [hold]
  - ID: agi-claim-context-20261031；原帖与日期门通过来源数: 0；复盘: 2026-11-07
  - 下一步: 用合成任务复核现有 Jarvis 的证据与不确定性输出；先确认是否存在可复现缺口。
  - 门槛/反证: status is done；来源为代理商报告语境，与 AGI 使用者适配需要单独验证；一个帖子不是普遍需求。
- **baipiaoji · 试用、取消与续费条件核对** [hold]
  - ID: bpj-trial-terms-20261031；原帖与日期门通过来源数: 0；复盘: 2026-11-07
  - 下一步: 核验官方试用、退款和取消规则，与现有 BPJ 数据字段比对后决定是否补齐。
  - 门槛/反证: status is done；可能只需要链接官方帮助页，不需要新工具。
- **agiscorecard · 通用 AI 客户报告生成暂不扩建** [hold]
  - ID: agency-reporting-generic-20261031；原帖与日期门通过来源数: 0；复盘: 2026-11-14
  - 下一步: 仅保存反证；不建立新的代理商报告站或改变现有导师定位。
  - 门槛/反证: status is rejected；Swydo、AgencyAnalytics 与 Whatagraph 已覆盖通用 AI 报告；存在满意用户反证。

## 源状态(抓不到就写出来,不复用旧数据)
- softwarerecs: ok, 2 条
- bluesky_wish: **不可用** — "is there an app that" HTTP 403; "is there a tool that" HTTP 403; "i wish there was an app" HTTP 403
- lemmy_wish: **不可用** — is there an app The operation was aborted due to timeout
- producthunt: ok, 30 条
- reddit_requests: **不可用** — stopped 2026-09-28: public JSON 403 for 14+ days (pre-registered rule); runs again only via OAuth
- reddit_vertical: **不可用** — stopped 2026-09-28: public JSON 403 for 14+ days (pre-registered rule); runs again only via OAuth
- reddit_wish: **不可用** — stopped 2026-09-28: public JSON 403 for 14+ days (pre-registered rule); runs again only via OAuth
- hn_ask: ok, 5 条
- hn_show: ok, 30 条
- hn_top_ai: ok, 7 条
- 雷达快照日期:2026-11-30(1 天前)

## 候选 idea 源探针(只报状态,200 且有内容才值得写解析器)
- betalist: HTTP 404 text/html; charset=UTF-8 1722B
- indiehackers_rss: HTTP 403 text/html; charset=UTF-8 5659B
- producthunt_topic_ai: HTTP 403 text/html; charset=UTF-8 5781B
- yc_rfs: HTTP 200 text/html; charset=utf-8 101953B
- reddit_rss_public: HTTP 404 application/atom+xml; charset=UTF-8 266B
- reddit_json_public: HTTP 403 text/html 190238B
- reddit_oauth_endpoint: HTTP 401 application/json; charset=UTF-8 41B
- stackexchange_softwarerecs: HTTP 200 application/json; charset=utf-8 380B
- bluesky_public_search: HTTP 403 text/html 2334B
- bluesky_alt_host: HTTP 200 application/json; charset=utf-8 1058B
- lemmy_world_search: HTTP 200 application/json 6154B

- Reddit 访问通道:public-json(oauth = owner 已注册官方 app;public-json = 未鉴权,runner 09-13 起逐板 403)
## 求做帖(Reddit request 板 + wish 句式 + Ask HN + Software Recommendations SE + Bluesky 求做搜索)
只读,机器永不发帖。出现在这里 ≠ 有人在搜它。
- ↑14 · ask_hn · Security for the Small Developer — https://news.ycombinator.com/item?id=50650947
- ↑13 · ask_hn · YC startup not paying for a take-home. What to do? — https://news.ycombinator.com/item?id=50673800
- ↑5 · ask_hn · How do you make friends? — https://news.ycombinator.com/item?id=50648339
- ↑3 · ask_hn · Is there a way to get a human at OpenAI support? — https://news.ycombinator.com/item?id=50620290
- ↑1 · ask_hn · Is there a "Firebase" for agentic backends — https://news.ycombinator.com/item?id=50671359
- ↑1 · softwarerecs · Converter from 3D movie to normal movie — https://softwarerecs.stackexchange.com/questions/95854/converter-from-3d-movie-to-normal-movie
- ↑0 · softwarerecs · How do I give my Hermes agents permanent memory, institutional knowledge, and intelligent model routing? — https://softwarerecs.stackexchange.com/questions/95836/how-do-i-give-my-hermes-agents-permanent-memory-institutional-knowledge-and-in

## Reddit 垂直板块 · 14 天内重现的问题(这才是需求信号)
按站给定板块 + 句式(startup_radar.mjs 的 VERTICAL),只读。同一标题出现在 ≥2 个不同日期才列。
- (尚无重现:源刚接入或 14 天内没有重复出现的问题)

## agiscorecard
**Trends rising(逐 seed 时效)**
- [STALE] **artificial general intelligence** → (空)
- [STALE] **agi timeline** → (空)
- [10d] **13f filings** → when are 13f filings due (420250)
- [10d] **ai stocks** → top tourist attractions in paris (45100), how to bake a cake (37350), cheapest flights to tokyo (33850), how to make sushi (32800)
**创业雷达词表命中(PH/HN/Reddit)**
- How do I give my Hermes agents permanent memory, institutional knowledge, and intelligent model routing?
- Episode
- fastn
- Trophy 2.0
- Superserve
- Fere AI 2.0
- Adject 3.0
- Rystic
**autopilot 需求队列**:gaps **4** / covered 2 · heat: measured 2026-12-01 (0 pages); no notes(gaps 量的是标题与开篇有没有接住,不是站内有没有这一页——建页前先 grep 正文)
- kind=value · match=0.5 · page=ai-stock-exposure.html · q=rzai stock
- kind=value · match=0.47 · page=invest/cathie-wood.html · q=ai boom top stocks nvidia tsmc
- kind=value · match=0.517 · page=ai-tools.html · q=energy fuels stock
**第一方需求**:`{"search_no_result": [], "site_search": [{"n": 7, "q": "tool:verdicts"}, {"n": 7, "q": "tool:portfolio_returns"}, {"n": 6, "q": "tool:thesis_tracker"}, {"n": 6, "q": "tool:search_mcp_catalog"}, {"n": `

## baipiaoji
**Trends rising(逐 seed 时效)**
- [3d] **deepseek** → deepseek v4.1 flash 1017 (61700), deepseek flash v4.1 (31700), deepseek 1017 (20600), deepseek deepinfer (19200)
- [STALE] **midjourney** → midjourney v8.2 (30800), seedance 2.5 (4900), runway gen-2 (4750), software testing strategies (2150)
- [STALE] **suno** → bmg suno (15100), jason isbell suno lawsuit (14150), suno artist incubator program (8050), treblo (6800)
- [2d] **sora** → sora kingdom hearts (new), sora 2 (new), sora fortnite (new), sorana cirstea (new)
- [1d] **gemini** → gemini 4 (new), gemini cli (new), gemini spark (new), gemini api (new)
- [1d] **perplexity** → perplexity ceo (new), perplexity jobs (new), perplexity finance (new), perplexity ai careers (new)
- [3d] **cursor** → lurker (47000), spammer (37000), lurker meaning (21750), now that i can control reality with a mouse cursor (16750)
- [2d] **claude code** → claude code download (new), claude code pricing (new), claude code install (new), claude code cli (new)
**创业雷达词表命中(PH/HN/Reddit)**
- Kogvio 2.0
- HeyDot
- ContentIn for Agents
- Google account banned due to Gemini usage?
**autopilot 需求队列**:该站未纳入 autopilot

## getecoback
**Trends rising(逐 seed 时效)**
- [8d] **portable air conditioner** → (空)
- [7d] **dehumidifier** → drieaz dehumidifier (140), what is the difference between a humidifier and a dehumidifier (130), difference between humidifier and dehumidifier (110), best small dehumidifier for bathroom (100)
- [7d] **condizionatore portatile** → condizionatore portatile 12v per auto camper furgone (32600), condizionatore portatile caldo freddo (250), equation condizionatore portatile (250), condizionatore portatile con pompa di calore (130)
- [6d] **deumidificatore** → deumidificatore casa (new), deumidificatore portatile (new), deumidificatore dyson (new), deumidificatore in inglese (new)
- [5d] **klimaanlage** → (空)
- [4d] **schimmel entfernen** → (空)
- [3d] **infrarotheizung** → (空)
- [7d] **luftentfeuchter** → ukraine krim brücke (66850), mogelpackung (58650), amazon verliert 40 satelliten (58200), christian lell privatinsolvenz (50900)
- [6d] **heizlüfter** → akku heizlüfter auto (171250), auto heizlüfter mit akku (113100), makita heizlüfter (88050), makita akku heizlüfter (59550)
- [2d] **kaffeevollautomat** → (空)
- [1d] **akku staubsauger** → cleanmaxx akku zyklon staubsauger 30427 (10450), dripl akku staubsauger (1100), black friday akku staubsauger (1050), vekto v18 akkusauger (300)
- [1d] **matratze** → beco maxima plus (250), emma flip matratze (140), bett 120x200 mit matratze und lattenrost (100), betten 180x200 mit matratze und lattenrost (100)
**创业雷达词表命中(PH/HN/Reddit)**
- (无)
**autopilot 需求队列**:gaps **14** / covered 8 · heat: measured 2026-12-01 (25 pages); no notes(gaps 量的是标题与开篇有没有接住,不是站内有没有这一页——建页前先 grep 正文)
- kind=value · match=0.5 · page=guide/akku-heizluefter.html · q=makita heizlüfter
- kind=value · match=0.5 · page=guide/akku-heizluefter.html · q=9kw heizlüfter
- kind=value · match=0.2 · page=guide/akku-heizluefter.html · q=cleanmaxx akku zyklon staubsauger 30427
**第一方需求**:`{"zero_hit_records": 0}`
**季节日历**(5 年季节性 × 德语页标题覆盖;峰值月在 42 天内开始;数据 2026-11-10,21 天前,锚 heizlüfter)
| 词 | 峰值 | 峰值月 | 距峰值月 | 冬÷九月 | 标题覆盖页 | 状态 |
|---|---|---|---|---|---|---|
| schimmel | 119.9 | 12 月 | 本月 | 1.44 | 8 | 已覆盖 8 页 |
| luftbefeuchter | 21.7 | 12 月 | 本月 | 2.72 | 3 | 已覆盖 3 页 |
| schimmel wand | 11.8 | 12 月 | 本月 | 2.66 | 1 | 已覆盖 1 页 |
| schimmel fenster | 4.6 | 12 月 | 本月 | 4.03 | 1 | 已覆盖 1 页 |
| fenster abdichten | 3.0 | 12 月 | 本月 | 0.96 | 2 | 已覆盖 2 页 |
| schwarzer schimmel | 2.9 | 12 月 | 本月 | 1.62 | 0 | 已裁定:菌种/健康声明边界;扩展条件挂 eco-schimmel-fenster-1213(2026-09-09) |
| schimmel schlafzimmer | 2.3 | 12 月 | 本月 | 4.12 | 0 | 已裁定:预登记:eco-schimmel-fenster-1213 赢了才补(2026-09-15) |
| schimmel tapete | 2.3 | 12 月 | 本月 | 2.18 | 0 | 已裁定:预登记:eco-schimmel-fenster-1213 赢了才补(2026-09-15) |
读法:数值只在本文件内可比(与 rising 不可比);「未覆盖 · 待过三门」才是候选,仍要过需求/变现门;过了门的写进扩展队列,每天最多建一页(2026-09-24 起不再等 eco-new-page-discovery-1020,新页的发现面由首页「Neu im Ratgeber」块承担,是否奏效看 eco-newest-block-1008)。
**扩展队列**(更新 2026-11-06;blocked 1 · built 11 · gated 1 · queued 1 · rejected 9 · removed 1 · withdrawn 3;**可建 <3,当天先补货**)
- `heizluefter-riecht-verbrannt` — Heizlüfter riecht verbrannt: Staub, Erstbetrieb oder Defekt? · 待办:Find a manufacturer manual or safety source for the first-use smell before stating it; otherwise leave that paragraph out. Safety wording as schaltet-sich-aus: 
**Deal-Kalender**(Amazon 活动;data/deal-calendar.json)
- (没有未结束的活动)

## buysomething
**Trends rising(逐 seed 时效)**
- [5d] **electric spin scrubber** → electric spin scrubber for bathroom (new), electric spin scrubber amazon (new), electric spin scrubber charger (new), electric spin scrubber near me (new)
- [4d] **portable carpet cleaner** → (空)
- [3d] **flip straw water bottle** → (空)
- [2d] **heatless curls** → heatless curls headband tutorial (new)
- [1d] **high speed hair dryer** → (空)
- [1d] **mini massage gun** → (空)
- [STALE] **leg compression boots** → costco (250), best leg compression sleeves (250), compression boots for legs (190), therabody (150)
- [STALE] **solar camping lights** → (空)
**创业雷达词表命中(PH/HN/Reddit)**
- Episode
**autopilot 需求队列**:gaps **0** / covered 0 · heat: measured 2026-12-01 (0 pages); no notes
**第一方需求**:`{"picks": {"bottle-warmer": {"open": 1, "out": 0}, "hair-dryer": {"open": 1, "out": 0}, "led-mask": {"open": 7, "out": 0}, "mamian-skirt": {"open": 3, "out": 0}, "massage-gun": {"open": 1, "out": 0}, `
**扩展队列**(更新 2026-12-01;built 9 · queued 3 · rejected 1 · verified_ready 5)
- `tradetwin/linear-motion-guides-ballscrews` — ISO 3408 / DIN 69051 C3/C5 Ground Ball Screws & Profiled Linear Guideways: Preload Schema & §232/§301 Guide · 待办:Wave-2 industrial reserve: author bilingual playbook (8483.40 vs 8482.10 + A-570-601 bearing AD scope check) + register in business.mjs after robotics-motion-ac
- `tradetwin/industrial-heat-exchangers-chillers` — ASME BPVC Sec VIII / UL 1995 Brazed Plate Heat Exchangers & Datacenter Liquid Cold Plates: Thermal Schema & §301 Guide · 待办:Wave-2 industrial reserve: verify HTS 8419.50 vs §232 copper/stainless derivative scope + author bilingual playbook + register route in business.mjs.
- `tradetwin/pneumatic-valves-air-prep` — ISO 15407 / ISO 8573-1 Industrial Solenoid Valve Islands & FRL Air Preparation Units: Cv Flow Schema & §301 Guide · 待办:Wave-2 industrial reserve: verify HTS 8481.20 pneumatic transmission valves vs 8421.39 FRL dryers + author bilingual playbook + register route in business.mjs.

## gridlings
**Trends rising(逐 seed 时效)**
- (无 rising 文件)
**创业雷达词表命中(PH/HN/Reddit)**
- Show HN: Building an ancient city builder game
**autopilot 需求队列**:gaps **0** / covered 0 · heat: no public aggregate endpoint on this site — heat needs eithe

## thedollscout
**Trends rising(逐 seed 时效)**
- [9d] **labubu** → cat mode labubu (86750), labubu cat mode on (30600), labubu costume for kids (12050), maine coon labubu (10550)
- [STALE] **fake labubu** → fake labubu dolls (new), fake labubu name (new), fake labubu amazon (new), fake labubu feet (new)
- [STALE] **pop mart** → hirono mist walker (9350), hirono after dark (7950), pop mart monster hunter (1200), nightmare before christmas pop mart (800)
- [STALE] **pdf accessibility** → how to bake a cake (1300), best time to visit maldives (1250), cheapest flights to tokyo (900), best laptop for work (850)
- [STALE] **pdf remediation** → (空)
- [STALE] **compare pdf** → cheapest flights to tokyo (9100), compare and contrast essay examples pdf (1500), how to bake a cake (1450), how to make sushi (600)
- [9d] **jellycat** → bizzlestomp bear jellycat (25800), costco jellycat advent calendar (21350), advent calendar (8050), jellycat advent calendar (7400)
- [8d] **sonny angel** → sonny angel cat christmas series (new)
**创业雷达词表命中(PH/HN/Reddit)**
- (无)
**autopilot 需求队列**:gaps **14** / covered 3 · heat: no public aggregate endpoint on this site — heat needs eithe(gaps 量的是标题与开篇有没有接住,不是站内有没有这一页——建页前先 grep 正文)
- kind=value · match=0.333 · page=rarity.html · q=cat mode labubu
- kind=value · match=0.333 · page=rarity.html · q=labubu cat mode on
- kind=value · match=0.5 · page=series/sonny-angel-animal-series-1.html · q=bizzlestomp bear jellycat

## goldrush
**Trends rising(逐 seed 时效)**
- (无 rising 文件)
**创业雷达词表命中(PH/HN/Reddit)**
- (无)
**autopilot 需求队列**:gaps **0** / covered 0 · heat: no public aggregate endpoint on this site — heat needs eithe

## gamesledger
**Trends rising(逐 seed 时效)**
- (无 rising 文件)
**创业雷达词表命中(PH/HN/Reddit)**
- (无)
**autopilot 需求队列**:该站未纳入 autopilot

## 机会撮合(reddit 请求 × Trends rising × PH/HN 供给;data/autopilot/opportunities.json)
- 候选 6 · 趋势主题重合 0 · 重现 0 · 已有人做 0(生成 2026-11-30;Reddit 源 ok:{'reddit_requests': False, 'reddit_wish': False, 'reddit_vertical': False, 'hn_ask': True, 'softwarerecs': True, 'bluesky_wish': False, 'lemmy_wish': False, 'reddit_access': 'public-json'})
- 旧字段 demand-confirmed 仅指与 Google Trends 的主题重合，不代表客户确认、独立买家数或付费意愿；以下候选仍须读取原帖和核验客户行动。
- [scout] yc startup not paying for a take home what to do · 1 天 · 站 -
- [scout] security for the small developer · 1 天 · 站 -
- [scout] converter from 3d movie to normal movie · 1 天 · 站 -
- [scout] is there a way to get a human at openai support · 1 天 · 站 -
- [scout] how do i give my hermes agents permanent memory institutional knowledge and inte · 1 天 · 站 -
- [scout] is there a firebase for agentic backends · 1 天 · 站 -

## AI 助手引荐(28 天窗,真人 pv 里 referrer 是 ChatGPT/Perplexity/Claude/Copilot 等)
- 舰队合计 **16** 次 / 真人 pv 81164,剔除已标记噪音站 9635(快照 2026-12-01;09-12 手测基线 69)
- 其中 claude.ai **2** 次(可能含舰队自己在 claude.ai/code 里的点击,分不开所以不剔除;不含它是 14 次。判定线照旧读合计)
- agiscorecard: 7 / 66653 pv · perplexity.ai 4, claude.ai 2, kagi.com 1 · ⚠ pv 不是读者数:server-side pageviews; JS page_view beacon 1,641/28d on 2026-09-23
- baipiaoji: 6 / 536 pv · www.perplexity.ai 4, kagi.com 2
- gridlings: 1 / 3537 pv · https://kagi.com/ 1
- buysomething: 1 / 289 pv · https://source.agiscorecard.com/?utm_source=chatgpt.com 1
- gamesledger: 1 / 1009 pv · kagi.com 1
- getecoback: 0 / 791 pv · —
- thedollscout: 0 / 3053 pv · —
- goldrush: 0 / 420 pv · —
- after35: 0 / 1206 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- learn: 0 / 594 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- fanzha: 0 / 596 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- firstjob: 0 / 568 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- codeword: 0 / 1032 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- powerbill: 0 / 880 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- AI 占外部到达(渠道构成快照 2026-12-01,pulse 口径,agi 为服务端计数;只列外部到达 ≥20 且 AI>0 的站):agiscorecard 7/342 = 2.0% · baipiaoji 19/536 = 3.5% · gridlings 1/60 = 1.7% · gamesledger 1/54 = 1.9%

## 渠道构成(28 天窗;`search` 指真正的搜索引擎引荐,不是排名)
- 舰队合计(快照 2026-12-01):search 1164 · ai 28 · fleet 48 · social 2 · self 20443 · direct 59327 · other 152
- baipiaoji: 搜索 479 / AI 19 / 舰队内 0 / 社交 2 / 直接 0 · Google 210 · 前三 google.com 210, cn.bing.com 186, bing.com 41
- getecoback: 搜索 271 / AI 0 / 舰队内 0 / 社交 0 / 直接 481 · Google 10 · 前三 bing.com 130, duckduckgo.com 79, ecosia.org 29
- agiscorecard: 搜索 205 / AI 7 / 舰队内 30 / 社交 0 / 直接 51136 · Google 81 · 前三 google.com 81, duckduckgo.com 54, bing.com 44
- gridlings: 搜索 54 / AI 1 / 舰队内 3 / 社交 0 / 直接 829 · Google 5 · 前三 cn.bing.com 29, bing.com 12, google.com 5
- gamesledger: 搜索 49 / AI 1 / 舰队内 3 / 社交 0 / 直接 485 · Google 17 · 前三 google.com 17, duckduckgo.com 17, bing.com 9
- thedollscout: 搜索 44 / AI 0 / 舰队内 0 / 社交 0 / 直接 2973 · Google 34 · 前三 google.com 34, search.yahoo.com 7, ecosia.org 1
- powerbill: 搜索 15 / AI 0 / 舰队内 3 / 社交 0 / 直接 444 · Google 12 · 前三 google.com 12, m.baidu.com 2, baidu.com 1
- buysomething: 搜索 11 / AI 0 / 舰队内 0 / 社交 0 / 直接 254 · Google 11 · 前三 google.com 11
- codeword: 搜索 9 / AI 0 / 舰队内 2 / 社交 0 / 直接 555 · Google 7 · 前三 google.com 7, m.baidu.com 2
- goldrush: 搜索 8 / AI 0 / 舰队内 0 / 社交 0 / 直接 323 · Google 8 · 前三 google.com 8
- fanzha: 搜索 8 / AI 0 / 舰队内 0 / 社交 0 / 直接 438 · Google 8 · 前三 google.com 8
- after35: 搜索 6 / AI 0 / 舰队内 4 / 社交 0 / 直接 751 · Google 6 · 前三 google.com 6
- firstjob: 搜索 3 / AI 0 / 舰队内 1 / 社交 0 / 直接 315 · Google 2 · 前三 google.com 2, baidu.com 1
- learn: 搜索 2 / AI 0 / 舰队内 2 / 社交 0 / 直接 343 · Google 1 · 前三 google.com 1, baidu.com 1
- **读法**:自己这一行 Google = 0,就不要做「给 Google 看」的优化(eco 09-15 的教训);`舰队内` 是兄弟站互链真的送来的人,不是链接数。
## 钱线仪表盘(28 天窗,各站自己的口径;owner 亲报的 PartnerNet 数字带数据窗)
- 快照 2026-12-01
- getecoback: 联盟点击 38 / 付费订单 0 / 订阅 1 · us-market 0 · amazon.com 0 (endpoint)
- agiscorecard: 联盟点击 — / 付费订单 0 / 订阅 5 · invest_tool_click 1 · /advertise pv 165 · /audits pv 280 (endpoint)
- baipiaoji: 联盟点击 — / 付费订单 0 / 订阅 0 · go 206 · 厂商 biz 600 · 投稿累计 532 · watches 0 (endpoint)
- thedollscout: 联盟点击 0 / 付费订单 0 / 订阅 — (endpoint)
- buysomething: 联盟点击 — / 付费订单 0 / 订阅 0 · mcp_call 151 · out_click — (endpoint)
- owner 亲报 PartnerNet DE(30 天窗至 2026-09-14):佣金 €11.2 · 112 点击 · 待办 Complete your onboarding checklist(付款/税务信息未填完)
- 预测记录线(Metaculus bot,快照 2026-12-01):状态 never · 账本 0 条 · 北极星(赛前记录且已结算)0 · house prior Brier 差 None(n=0) · 30 天花费 $0 · 奖金 未报 · 净 —
- FutureEval 覆盖探针:抽样 1 题,舰队已存档来源覆盖 0(占比 0.0)

---
读法:gaps>0 且对应 rising 不是 STALE,才值得进第②层选题;Reddit 命中要再查搜索需求;
PH/HN 命中里的产品名不是需求词。三门(数据/需求/变现)不变。
