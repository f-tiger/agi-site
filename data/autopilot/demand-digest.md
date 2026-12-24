# 舰队需求摘要 · 2026-12-24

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
- softwarerecs: ok, 3 条
- bluesky_wish: **不可用** — "is there an app that" HTTP 403; "is there a tool that" HTTP 403; "i wish there was an app" HTTP 403
- lemmy_wish: **不可用** — is there an app The operation was aborted due to timeout
- producthunt: ok, 30 条
- reddit_requests: **不可用** — stopped 2026-09-28: public JSON 403 for 14+ days (pre-registered rule); runs again only via OAuth
- reddit_vertical: **不可用** — stopped 2026-09-28: public JSON 403 for 14+ days (pre-registered rule); runs again only via OAuth
- reddit_wish: **不可用** — stopped 2026-09-28: public JSON 403 for 14+ days (pre-registered rule); runs again only via OAuth
- hn_ask: ok, 10 条
- hn_show: ok, 30 条
- hn_top_ai: ok, 11 条
- 雷达快照日期:2026-12-23(1 天前)

## 候选 idea 源探针(只报状态,200 且有内容才值得写解析器)
- betalist: HTTP 404 text/html; charset=UTF-8 3069B
- indiehackers_rss: HTTP 403 text/html; charset=UTF-8 5466B
- producthunt_topic_ai: HTTP 403 text/html; charset=UTF-8 5572B
- yc_rfs: HTTP 200 text/html; charset=utf-8 84537B
- reddit_rss_public: HTTP 404 application/atom+xml; charset=UTF-8 266B
- reddit_json_public: HTTP 403 text/html 190238B
- reddit_oauth_endpoint: HTTP 401 application/json; charset=UTF-8 41B
- stackexchange_softwarerecs: HTTP 200 application/json; charset=utf-8 380B
- bluesky_public_search: HTTP 403 text/html 2334B
- bluesky_alt_host: HTTP 200 application/json; charset=utf-8 2469B
- lemmy_world_search: HTTP 200 application/json 8666B

- Reddit 访问通道:public-json(oauth = owner 已注册官方 app;public-json = 未鉴权,runner 09-13 起逐板 403)
## 求做帖(Reddit request 板 + wish 句式 + Ask HN + Software Recommendations SE + Bluesky 求做搜索)
只读,机器永不发帖。出现在这里 ≠ 有人在搜它。
- ↑542 · ask_hn · Cloudflare's Responsible AI page stops saying they don't train LLMs on your data — https://news.ycombinator.com/item?id=51016411
- ↑79 · ask_hn · AI Labs, are there adults in the room? — https://news.ycombinator.com/item?id=51017485
- ↑56 · ask_hn · How should I securely shred documents now? — https://news.ycombinator.com/item?id=50939678
- ↑12 · ask_hn · NBC's "Peacock" Streaming Service Still Doesn't Support Linux (6 Years Later) — https://news.ycombinator.com/item?id=50930350
- ↑9 · ask_hn · Claude won't convert cm to inches for me — https://news.ycombinator.com/item?id=51006290
- ↑6 · ask_hn · Has anyone found a decent way of immortalising 'chats' alongside code? — https://news.ycombinator.com/item?id=51002942
- ↑3 · ask_hn · Where do hackers manage source code today? — https://news.ycombinator.com/item?id=50995816
- ↑3 · ask_hn · What are the most pressing scientific issues facing the world today? — https://news.ycombinator.com/item?id=50976013
- ↑3 · ask_hn · Is there any organization working on ensuring open intelligence? — https://news.ycombinator.com/item?id=50981684
- ↑1 · ask_hn · Video/Podcast Leaderboard — https://news.ycombinator.com/item?id=51007878

## Reddit 垂直板块 · 14 天内重现的问题(这才是需求信号)
按站给定板块 + 句式(startup_radar.mjs 的 VERTICAL),只读。同一标题出现在 ≥2 个不同日期才列。
- (尚无重现:源刚接入或 14 天内没有重复出现的问题)

## agiscorecard
**Trends rising(逐 seed 时效)**
- [1d] **artificial general intelligence** → artificial general intelligence definition (new), artificial general intelligence (agi) (new), artificial general intelligence stocks (new), artificial general intelligence examples (new)
- [1d] **agi timeline** → agi timeline sam altman (new)
- [STALE] **13f filings** → when are 13f filings due (545900)
- [STALE] **ai stocks** → top tourist attractions in paris (42300), greg abel berkshire hathaway ai stocks (39700), cheapest flights to tokyo (36250), best time to visit maldives (34650)
**创业雷达词表命中(PH/HN/Reddit)**
- Claude 3D Builds
- Lelu
- Bob
- Devin for iPhone and iPad
- Statefold
- Osaurus for iPhone and iPad
- MusicXML Singer
- Axiom MCP
**autopilot 需求队列**:gaps **1** / covered 3 · heat: measured 2026-12-24 (5 pages); no notes(gaps 量的是标题与开篇有没有接住,不是站内有没有这一页——建页前先 grep 正文)
- kind=autocomplete-new · match=0.575 · page=what-is-agi.html · q=artificial general intelligence stocks
**第一方需求**:`{"search_no_result": [], "site_search": []}`

## baipiaoji
**Trends rising(逐 seed 时效)**
- [4d] **deepseek** → deepseek 1017 (170850), deepseek v4.1 flash 1017 (84900), deepseek 1214 (73800), deepseek v4.1 flash 1214 (27800)
- [STALE] **midjourney** → midjourney v8.2 (30800), seedance 2.5 (4900), runway gen-2 (4750), software testing strategies (2150)
- [STALE] **suno** → bmg suno (15100), jason isbell suno lawsuit (14150), suno artist incubator program (8050), treblo (6800)
- [3d] **sora** → zootopia sora (50150), furry sora kingdom hearts (12700), teachhub (9900), sora zootopia (5350)
- [2d] **gemini** → gemini argon 4 (30750), gemini argon (11600), gemini 4 neon (5400), gemini 4 hydrogen (2950)
- [2d] **perplexity** → headway careers (14100), vanta careers (11600), cheapest flights to tokyo (10900), ramp careers (9550)
- [4d] **cursor** → how to bake a cake (8450), best time to visit maldives (8300), how to make sushi (7450), cheapest flights to tokyo (6000)
- [3d] **claude code** → how to bake a cake (23150), cheapest flights to tokyo (21300), best time to visit maldives (18950), how to make sushi (18900)
**创业雷达词表命中(PH/HN/Reddit)**
- Pointy
- DeepSeek prices may be causing Anthropic to influence government regulations
- Google got Gemini back to the frontier
**autopilot 需求队列**:该站未纳入 autopilot

## getecoback
**Trends rising(逐 seed 时效)**
- [1d] **klimaanlage** → aeg roomovi (9700), klimaanlage black friday (2900), infrarotheizung (750), split-klimaanlage zum heizen (700)
- [1d] **schimmel entfernen** → fenster silikon schimmel entfernen (100700), schimmel aus silikon entfernen (52400), schimmel richtig entfernen (36650), essig gegen schimmel (34350)
- [8d] **infrarotheizung** → könighaus infrarotheizung standgerät (61850), infrarotheizung schreibtisch (47050), infrarotheizung wohnmobil (37550), könighaus infrarotheizung 1000 watt (37350)
- [3d] **luftentfeuchter** → aldi ambiano luftentfeuchter (203400), ukraine krim brücke (54950), amazon verliert 40 satelliten (52600), pingi luftentfeuchter (51450)
- [2d] **heizlüfter** → heizlüfter mit fernbedienung (91750), heizlüfter mit zeitschaltuhr (83100), heizlüfter auto 12v (66100), makita akku heizlüfter (65850)
- [7d] **kaffeevollautomat** → (空)
- [6d] **akku staubsauger** → vekto v18 akkusauger (15650), cleanmaxx akku zyklon staubsauger 30427 (15550), akkustaubsauger vergleich (13850), dyson v8 origin akku staubsauger kabellos, handstaubsauger, beutellos (9850)
- [5d] **matratze** → emma original flip matratze (600), beco maxima plus (300), beco matratzen (250), h3 matratze bis wieviel kg (170)
- [8d] **condizionatore portatile** → condizionatore caldo freddo portatile (700), pompa di calore (400), condizionatore portatile pompa di calore (350), condizionatore portatile con pompa di calore (300)
- [7d] **deumidificatore** → deumidificatore termosifone (49950), deumidificatore per asciugare i panni (31250), deumidificatore per termosifoni (28800), umidificatore ambiente (21900)
- [9d] **portable air conditioner** → portable air conditioner pick up today (new)
- [8d] **dehumidifier** → dehumidifier black friday (600), dehumidifier for gun safe (200), can a dehumidifier help with mold (160), aprilaire humidifier (150)
**创业雷达词表命中(PH/HN/Reddit)**
- (无)
**autopilot 需求队列**:gaps **19** / covered 31 · heat: measured 2026-12-24 (21 pages); no notes(gaps 量的是标题与开篇有没有接住,不是站内有没有这一页——建页前先 grep 正文)
- kind=value · match=0.5 · page=guide/akku-heizluefter.html · q=9kw heizlüfter
- kind=value · match=0.5 · page=guide/akku-heizluefter.html · q=heizlüfter 9kw
- kind=value · match=0.5 · page=guide/akku-heizluefter.html · q=parkside heizlüfter
**第一方需求**:`{"zero_hit_records": 0}`
**季节日历**(5 年季节性 × 德语页标题覆盖;峰值月在 42 天内开始;数据 2026-12-08,16 天前,锚 heizlüfter)
| 词 | 峰值 | 峰值月 | 距峰值月 | 冬÷九月 | 标题覆盖页 | 状态 |
|---|---|---|---|---|---|---|
| luftbefeuchter | 21.0 | 12 月 | 本月 | 2.76 | 3 | 已覆盖 3 页 |
| schimmel wand | 11.1 | 12 月 | 本月 | 2.69 | 1 | 已覆盖 1 页 |
| schimmel fenster | 4.2 | 12 月 | 本月 | 4.63 | 3 | 已覆盖 3 页 |
| schimmel schlafzimmer | 2.2 | 12 月 | 本月 | 4.01 | 0 | 已裁定:预登记:eco-schimmel-fenster-1213 赢了才补(2026-09-15) |
| schimmel tapete | 2.2 | 12 月 | 本月 | 2.22 | 0 | 已裁定:预登记:eco-schimmel-fenster-1213 赢了才补(2026-09-15) |
| schimmel | 115.9 | 1 月 | 8 天 | 1.43 | 11 | 已覆盖 11 页 |
| schwarzer schimmel | 2.7 | 1 月 | 8 天 | 1.58 | 0 | 已裁定:菌种/健康声明边界;扩展条件挂 eco-schimmel-fenster-1213(2026-09-09) |
| saugwischer | 7.1 | 2 月 | 39 天 | 1.37 | 1 | 已裁定:业主授权的具名选购路径，增长未验证(2026-11-12) |
读法:数值只在本文件内可比(与 rising 不可比);「未覆盖 · 待过三门」才是候选,仍要过需求/变现门;过了门的写进扩展队列,每天最多建一页(2026-09-24 起不再等 eco-new-page-discovery-1020,新页的发现面由首页「Neu im Ratgeber」块承担,是否奏效看 eco-newest-block-1008)。
**扩展队列**(更新 2026-12-15;blocked 1 · built 22 · gated 1 · queued 4 · rejected 9 · removed 1 · withdrawn 5)
- `schimmel-hinter-kleiderschrank-aussenwand` — Schimmel hinter dem Kleiderschrank an der Außenwand: Mindestabstand & Taupunkt · 待办:Verify Umweltbundesamt furniture-clearance guidance (5–10 cm wall gap + plinth ventilation).
- `sommerkondensation-keller-lueften-taupunkt` — Sommerkondensation im Keller: Ab welchem Außentaupunkt Lüften den Keller nass macht · 待办:Check cannibalization against /guide/keller-lueften-sommer.html before drafting.
- `luftentfeuchter-schlafzimmer-lautstaerke-nacht` — Luftentfeuchter im Schlafzimmer: 35 dB(A) vs. 46 dB(A) & Intervall-Betrieb vor dem Schlafen · 待办:Cross-check sound pressure measurement distance (1 m) in Meaco and Bosch datasheets.
**Deal-Kalender**(Amazon 活动;data/deal-calendar.json)
- (没有未结束的活动)

## buysomething
**Trends rising(逐 seed 时效)**
- [STALE] **electric spin scrubber** → electric spin scrubber for bathroom (new), electric spin scrubber amazon (new), electric spin scrubber charger (new), electric spin scrubber near me (new)
- [STALE] **portable carpet cleaner** → (空)
- [STALE] **flip straw water bottle** → (空)
- [STALE] **heatless curls** → heatless curls headband tutorial (new)
- [STALE] **high speed hair dryer** → (空)
- [STALE] **mini massage gun** → (空)
- [STALE] **leg compression boots** → leg compression boots benefits (new), leg compression boots costco (new), leg compression boots near me (new), leg compression boots sharper image (new)
- [STALE] **solar camping lights** → (空)
**创业雷达词表命中(PH/HN/Reddit)**
- (无)
**autopilot 需求队列**:gaps **0** / covered 0 · heat: measured 2026-12-24 (0 pages); no notes
**第一方需求**:`{"picks": {"bottle-warmer": {"open": 1, "out": 0}, "carpet-cleaner": {"open": 1, "out": 0}, "led-mask": {"open": 4, "out": 0}, "massage-gun": {"open": 1, "out": 0}, "pruning-set": {"open": 1, "out": 0`
**扩展队列**(更新 2026-12-21;built 15 · queued 2 · rejected 3 · verified_ready 5;**可建 <3,当天先补货**)
- `tradetwin/precision-spring-probes-test-sockets` — Kelvin BGA/QFN Semiconductor Burn-In Test Sockets & Gold-Plated Pogo Spring Probes: Pitch/Contact Resistance Schema & §301 Guide · 待办:Wave-4 CMI industrial reserve (semiconductor ATE/burn-in sockets & spring probes, 0% §232, zero AD/CVD): author bilingual playbook + register route in business.
- `tradetwin/ultrasonic-welding-transducers-horns` — 20kHz/40kHz Titanium Ultrasonic Welding Horns, Boosters & Piezo Transducers: FEA Resonance Schema & §301 Guide · 待办:Wave-4 CMI industrial reserve (ultrasonic welding tooling & piezo stacks, 0% §232 steel/aluminum, zero AD/CVD): author bilingual playbook + register route in bu

## gridlings
**Trends rising(逐 seed 时效)**
- (无 rising 文件)
**创业雷达词表命中(PH/HN/Reddit)**
- Straphanger
**autopilot 需求队列**:gaps **0** / covered 0 · heat: no public aggregate endpoint on this site — heat needs eithe

## thedollscout
**Trends rising(逐 seed 时效)**
- [10d] **labubu** → cat mode labubu (120300), labubu cat mode on (46100), labubu cat mode secret (13200), littlest pet shop labubu (4050)
- [STALE] **fake labubu** → fake labubu dolls (new), fake labubu name (new), fake labubu amazon (new), fake labubu feet (new)
- [STALE] **pop mart** → hirono mist walker (9350), hirono after dark (7950), pop mart monster hunter (1200), nightmare before christmas pop mart (800)
- [STALE] **pdf accessibility** → how to bake a cake (1300), best time to visit maldives (1250), cheapest flights to tokyo (900), best laptop for work (850)
- [STALE] **pdf remediation** → (空)
- [STALE] **compare pdf** → cheapest flights to tokyo (9100), compare and contrast essay examples pdf (1500), how to bake a cake (1450), how to make sushi (600)
- [10d] **jellycat** → costco jellycat advent calendar (17900), does jellycat have a black friday sale (4650), advent calendar (3650), jellycat advent calendar (3650)
- [9d] **sonny angel** → sonny angel christmas cat (359800), sonny angel shu uemura (38700), shu uemura (37600), sonny angel christmas cats (22800)
**创业雷达词表命中(PH/HN/Reddit)**
- (无)
**autopilot 需求队列**:gaps **19** / covered 6 · heat: no public aggregate endpoint on this site — heat needs eithe(gaps 量的是标题与开篇有没有接住,不是站内有没有这一页——建页前先 grep 正文)
- kind=value · match=0.333 · page=rarity.html · q=cat mode labubu
- kind=value · match=0.333 · page=rarity.html · q=labubu cat mode on
- kind=value · match=0.5 · page=index.html · q=sonny angel shu uemura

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
- 候选 13 · 趋势主题重合 0 · 重现 0 · 已有人做 1(生成 2026-12-23;Reddit 源 ok:{'reddit_requests': False, 'reddit_wish': False, 'reddit_vertical': False, 'hn_ask': True, 'softwarerecs': True, 'bluesky_wish': False, 'lemmy_wish': False, 'reddit_access': 'public-json'})
- 旧字段 demand-confirmed 仅指与 Google Trends 的主题重合，不代表客户确认、独立买家数或付费意愿；以下候选仍须读取原帖和核验客户行动。
- [scout] cloudflare s responsible ai page stops saying they don t train llms on your data · 1 天 · 站 -
- [scout] ai labs are there adults in the room · 1 天 · 站 -
- [scout] how should i securely shred documents now · 1 天 · 站 -
- [scout] has anyone found a decent way of immortalising chats alongside code · 1 天 · 站 -
- [scout] nbc s peacock streaming service still doesn t support linux 6 years later · 1 天 · 站 -
- [scout] where do hackers manage source code today · 1 天 · 站 -
- [scout] what are the most pressing scientific issues facing the world today · 1 天 · 站 -
- [scout] is there any organization working on ensuring open intelligence · 1 天 · 站 -

## AI 助手引荐(28 天窗,真人 pv 里 referrer 是 ChatGPT/Perplexity/Claude/Copilot 等)
- 舰队合计 **38** 次 / 真人 pv 63852,剔除已标记噪音站 7952(快照 2026-12-23;09-12 手测基线 69)
- 其中 claude.ai **1** 次(可能含舰队自己在 claude.ai/code 里的点击,分不开所以不剔除;不含它是 37 次。判定线照旧读合计)
- baipiaoji: 15 / 465 pv · chatgpt.com 6, www.doubao.com 6, l.meta.ai 2, yuanbao.tencent.com 1
- agiscorecard: 10 / 51626 pv · chatgpt.com 5, perplexity.ai 4, claude.ai 1 · ⚠ pv 不是读者数:server-side pageviews; JS page_view beacon 1,641/28d on 2026-09-23
- getecoback: 7 / 733 pv · chatgpt.com 7
- buysomething: 3 / 1249 pv · https://chatgpt.com/ 2, https://source.agiscorecard.com/zh/tradetwin/custom-packaging 1
- thedollscout: 2 / 822 pv · chatgpt.com 2
- gridlings: 1 / 2999 pv · https://kagi.com/ 1
- goldrush: 0 / 396 pv · —
- gamesledger: 0 / 1288 pv · —
- after35: 0 / 1241 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- learn: 0 / 576 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- fanzha: 0 / 493 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- firstjob: 0 / 573 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- codeword: 0 / 800 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- powerbill: 0 / 591 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- AI 占外部到达(渠道构成快照 2026-12-23,pulse 口径,agi 为服务端计数;只列外部到达 ≥20 且 AI>0 的站):agiscorecard 10/874 = 1.1% · baipiaoji 13/459 = 2.8% · getecoback 7/202 = 3.5% · thedollscout 2/73 = 2.7% · gridlings 1/125 = 0.8% · buysomething 2/181 = 1.1%

## 渠道构成(28 天窗;`search` 指真正的搜索引擎引荐,不是排名)
- 舰队合计(快照 2026-12-23):search 1078 · ai 35 · fleet 1072 · social 20 · self 10108 · direct 51444 · other 89
- baipiaoji: 搜索 422 / AI 13 / 舰队内 0 / 社交 7 / 直接 0 · Google 212 · 前三 google.com 211, cn.bing.com 74, bing.com 58
- agiscorecard: 搜索 306 / AI 10 / 舰队内 495 / 社交 0 / 直接 43353 · Google 139 · 前三 google.com 139, duckduckgo.com 58, bing.com 48
- getecoback: 搜索 182 / AI 7 / 舰队内 0 / 社交 13 / 直接 496 · Google 29 · 前三 bing.com 79, duckduckgo.com 42, google.com 15
- thedollscout: 搜索 69 / AI 2 / 舰队内 0 / 社交 0 / 直接 704 · Google 56 · 前三 google.com 56, m.baidu.com 5, search.yahoo.com 5
- gamesledger: 搜索 38 / AI 0 / 舰队内 82 / 社交 0 / 直接 785 · Google 12 · 前三 bing.com 15, google.com 12, duckduckgo.com 7
- gridlings: 搜索 35 / AI 1 / 舰队内 86 / 社交 0 / 直接 2082 · Google 6 · 前三 cn.bing.com 18, google.com 6, bing.com 4
- buysomething: 搜索 11 / AI 2 / 舰队内 164 / 社交 0 / 直接 867 · Google 11 · 前三 google.com 10, google.de 1
- after35: 搜索 6 / AI 0 / 舰队内 24 / 社交 0 / 直接 820 · Google 6 · 前三 google.com 6
- codeword: 搜索 3 / AI 0 / 舰队内 90 / 社交 0 / 直接 536 · Google 1 · 前三 m.baidu.com 2, google.com 1
- powerbill: 搜索 3 / AI 0 / 舰队内 94 / 社交 0 / 直接 409 · Google 1 · 前三 m.baidu.com 2, google.com 1
- goldrush: 搜索 1 / AI 0 / 舰队内 1 / 社交 0 / 直接 319 · Google 1 · 前三 google.com 1
- learn: 搜索 1 / AI 0 / 舰队内 21 / 社交 0 / 直接 355 · Google 1 · 前三 google.com 1
- fanzha: 搜索 1 / AI 0 / 舰队内 5 / 社交 0 / 直接 354 · Google 1 · 前三 google.com 1
- firstjob: 搜索 0 / AI 0 / 舰队内 10 / 社交 0 / 直接 364 · Google 0 · 前三 —
- **读法**:自己这一行 Google = 0,就不要做「给 Google 看」的优化(eco 09-15 的教训);`舰队内` 是兄弟站互链真的送来的人,不是链接数。
## 钱线仪表盘(28 天窗,各站自己的口径;owner 亲报的 PartnerNet 数字带数据窗)
- 快照 2026-12-23
- getecoback: 联盟点击 14 / 付费订单 0 / 订阅 1 · us-market 0 · amazon.com 0 (endpoint)
- agiscorecard: 联盟点击 — / 付费订单 0 / 订阅 5 · invest_tool_click — · /advertise pv 292 · /audits pv 84 (endpoint)
- baipiaoji: 联盟点击 — / 付费订单 0 / 订阅 0 · go 106 · 厂商 biz 1732 · 投稿累计 991 · watches 0 (endpoint)
- thedollscout: 联盟点击 0 / 付费订单 0 / 订阅 — (endpoint)
- buysomething: 联盟点击 — / 付费订单 0 / 订阅 0 · mcp_call 252 · out_click — (endpoint)
- owner 亲报 PartnerNet DE(30 天窗至 2026-12-04):佣金 €30.83 · 528 点击 · 待办 未复核(上次记录:Complete your onboarding checklist)
- 预测记录线(Metaculus bot,快照 2026-12-23):状态 never · 账本 0 条 · 北极星(赛前记录且已结算)0 · house prior Brier 差 None(n=0) · 30 天花费 $0 · 奖金 未报 · 净 —
- FutureEval 覆盖探针:抽样 2 题,舰队已存档来源覆盖 0(占比 0.0) · **规则页有变化**

---
读法:gaps>0 且对应 rising 不是 STALE,才值得进第②层选题;Reddit 命中要再查搜索需求;
PH/HN 命中里的产品名不是需求词。三门(数据/需求/变现)不变。
