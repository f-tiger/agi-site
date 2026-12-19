# 舰队需求摘要 · 2026-12-19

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
- softwarerecs: ok, 1 条
- bluesky_wish: **不可用** — "is there an app that" HTTP 403; "is there a tool that" HTTP 403; "i wish there was an app" HTTP 403
- lemmy_wish: **不可用** — is there an app The operation was aborted due to timeout
- producthunt: ok, 30 条
- reddit_requests: **不可用** — stopped 2026-09-28: public JSON 403 for 14+ days (pre-registered rule); runs again only via OAuth
- reddit_vertical: **不可用** — stopped 2026-09-28: public JSON 403 for 14+ days (pre-registered rule); runs again only via OAuth
- reddit_wish: **不可用** — stopped 2026-09-28: public JSON 403 for 14+ days (pre-registered rule); runs again only via OAuth
- hn_ask: ok, 4 条
- hn_show: ok, 30 条
- hn_top_ai: ok, 5 条
- 雷达快照日期:2026-12-18(1 天前)

## 候选 idea 源探针(只报状态,200 且有内容才值得写解析器)
- betalist: HTTP 404 text/html; charset=UTF-8 3069B
- indiehackers_rss: HTTP 403 text/html; charset=UTF-8 5458B
- producthunt_topic_ai: HTTP 403 text/html; charset=UTF-8 5562B
- yc_rfs: HTTP 200 text/html; charset=utf-8 84196B
- reddit_rss_public: HTTP 404 application/atom+xml; charset=UTF-8 266B
- reddit_json_public: HTTP 403 text/html 190238B
- reddit_oauth_endpoint: HTTP 401 application/json; charset=UTF-8 41B
- stackexchange_softwarerecs: HTTP 200 application/json; charset=utf-8 380B
- bluesky_public_search: HTTP 403 text/html 2334B
- bluesky_alt_host: HTTP 200 application/json; charset=utf-8 1538B
- lemmy_world_search: HTTP 200 application/json 23391B

- Reddit 访问通道:public-json(oauth = owner 已注册官方 app;public-json = 未鉴权,runner 09-13 起逐板 403)
## 求做帖(Reddit request 板 + wish 句式 + Ask HN + Software Recommendations SE + Bluesky 求做搜索)
只读,机器永不发帖。出现在这里 ≠ 有人在搜它。
- ↑60 · ask_hn · How unsafe are old devices? — https://news.ycombinator.com/item?id=50869932
- ↑46 · ask_hn · How should I securely shred documents now? — https://news.ycombinator.com/item?id=50939678
- ↑12 · ask_hn · NBC's "Peacock" Streaming Service Still Doesn't Support Linux (6 Years Later) — https://news.ycombinator.com/item?id=50930350
- ↑2 · ask_hn · is there a way to resume codex review from Claude code? — https://news.ycombinator.com/item?id=50913300
- ↑1 · softwarerecs · Anti-virus to install on an off-line PC — https://softwarerecs.stackexchange.com/questions/95913/anti-virus-to-install-on-an-off-line-pc

## Reddit 垂直板块 · 14 天内重现的问题(这才是需求信号)
按站给定板块 + 句式(startup_radar.mjs 的 VERTICAL),只读。同一标题出现在 ≥2 个不同日期才列。
- (尚无重现:源刚接入或 14 天内没有重复出现的问题)

## agiscorecard
**Trends rising(逐 seed 时效)**
- [7d] **artificial general intelligence** → agi meaning (61750), what is agi artificial general intelligence (180), artificial general intelligence examples (110), what is agi (100)
- [7d] **agi timeline** → (空)
- [6d] **13f filings** → when are 13f filings due (545900)
- [6d] **ai stocks** → top tourist attractions in paris (42300), greg abel berkshire hathaway ai stocks (39700), cheapest flights to tokyo (36250), best time to visit maldives (34650)
**创业雷达词表命中(PH/HN/Reddit)**
- agentcall
- B8Grid
- Gemini Titanium
- Tandem for Mac
- NanoCorp
- Copostr
- TinySearch
- MAO
**autopilot 需求队列**:gaps **4** / covered 5 · heat: measured 2026-12-19 (2 pages); no notes(gaps 量的是标题与开篇有没有接住,不是站内有没有这一页——建页前先 grep 正文)
- kind=value · match=0.5 · page=ai-stock-exposure.html · q=ant stock
- kind=value · match=0.47 · page=invest/cathie-wood.html · q=ai boom top stocks nvidia tsmc
- kind=value · match=0.5 · page=ai-stock-exposure.html · q=rzai stock
**第一方需求**:`{"search_no_result": [], "site_search": []}`

## baipiaoji
**Trends rising(逐 seed 时效)**
- [10d] **deepseek** → deepseek ai (new), deepseek api (new), deepseek v4.1 flash (new), deepseek harness desktop (new)
- [STALE] **midjourney** → midjourney v8.2 (30800), seedance 2.5 (4900), runway gen-2 (4750), software testing strategies (2150)
- [STALE] **suno** → bmg suno (15100), jason isbell suno lawsuit (14150), suno artist incubator program (8050), treblo (6800)
- [9d] **sora** → sora dermatology (new), sora ai app (new)
- [8d] **gemini** → gemini argon 4 (29850), gemini argon (16000), gemini 4 neon (6550), gemini 4 hydrogen (3150)
- [8d] **perplexity** → how to bake a cake (102000), how to make sushi (92700), cheapest flights to tokyo (87550), best time to visit maldives (16900)
- [10d] **cursor** → cursor ai (new), cursory definition (new), cursory (new), cursor download (new)
- [9d] **claude code** → claude code usage limits (new), claude code mode (new)
**创业雷达词表命中(PH/HN/Reddit)**
- Gemini Titanium
- Show HN: My DeepSeek Harness Plugins: Kanban, Handoff, Sidecar, YAML Workflows
- Google suspended our whole GCP project on a suspected Gemini terms violation
**autopilot 需求队列**:该站未纳入 autopilot

## getecoback
**Trends rising(逐 seed 时效)**
- [5d] **klimaanlage** → aeg roomovi (7500), black friday klimaanlage (3550), infrarotheizung (1200), daikin klimaanlage bedienungsanleitung deutsch (750)
- [5d] **schimmel entfernen** → isopropylalkohol (66350), schimmel am fenstergummi entfernen (64900), hausmittel gegen schimmel (47000), schimmel im schlafzimmer entfernen (43950)
- [3d] **infrarotheizung** → könighaus infrarotheizung standgerät (61850), infrarotheizung schreibtisch (47050), infrarotheizung wohnmobil (37550), könighaus infrarotheizung 1000 watt (37350)
- [7d] **luftentfeuchter** → avreno (54200), ukraine krim brücke (45750), rentennachzahlung (45350), amazon verliert 40 satelliten (45000)
- [6d] **heizlüfter** → heizlüfter auto 12v (59550), akku heizlüfter makita (59450), makita akku heizlüfter (57800), 9 kw heizlüfter (52850)
- [2d] **kaffeevollautomat** → (空)
- [1d] **akku staubsauger** → vekto v18 akkusauger (15650), cleanmaxx akku zyklon staubsauger 30427 (15550), akkustaubsauger vergleich (13850), dyson v8 origin akku staubsauger kabellos, handstaubsauger, beutellos (9850)
- [1d] **matratze** → emma original flip matratze (700), beco maxima plus (400), betten 180x200 mit matratze und lattenrost (120), emma flip matratze (100)
- [3d] **condizionatore portatile** → condizionatore caldo freddo portatile (700), pompa di calore (400), condizionatore portatile pompa di calore (350), condizionatore portatile con pompa di calore (300)
- [2d] **deumidificatore** → deumidificatore termosifone (49950), deumidificatore per asciugare i panni (31250), deumidificatore per termosifoni (28800), umidificatore ambiente (21900)
- [4d] **portable air conditioner** → portable air conditioner pick up today (new)
- [3d] **dehumidifier** → dehumidifier black friday (600), dehumidifier for gun safe (200), can a dehumidifier help with mold (160), aprilaire humidifier (150)
**创业雷达词表命中(PH/HN/Reddit)**
- (无)
**autopilot 需求队列**:gaps **23** / covered 27 · heat: measured 2026-12-19 (23 pages); no notes(gaps 量的是标题与开篇有没有接住,不是站内有没有这一页——建页前先 grep 正文)
- kind=value · match=0.333 · page=guide/saugwischer-kaufberatung.html · q=kobold sp600 saugwischer
- kind=value · match=0.5 · page=guide/akku-heizluefter.html · q=parkside heizlüfter
- kind=value · match=0.5 · page=guide/akku-heizluefter.html · q=heizlüfter baustelle
**第一方需求**:`{"zero_hit_records": 0}`
**季节日历**(5 年季节性 × 德语页标题覆盖;峰值月在 42 天内开始;数据 2026-12-08,11 天前,锚 heizlüfter)
| 词 | 峰值 | 峰值月 | 距峰值月 | 冬÷九月 | 标题覆盖页 | 状态 |
|---|---|---|---|---|---|---|
| luftbefeuchter | 21.0 | 12 月 | 本月 | 2.76 | 3 | 已覆盖 3 页 |
| schimmel wand | 11.1 | 12 月 | 本月 | 2.69 | 1 | 已覆盖 1 页 |
| schimmel fenster | 4.2 | 12 月 | 本月 | 4.63 | 3 | 已覆盖 3 页 |
| schimmel schlafzimmer | 2.2 | 12 月 | 本月 | 4.01 | 0 | 已裁定:预登记:eco-schimmel-fenster-1213 赢了才补(2026-09-15) |
| schimmel tapete | 2.2 | 12 月 | 本月 | 2.22 | 0 | 已裁定:预登记:eco-schimmel-fenster-1213 赢了才补(2026-09-15) |
| schimmel | 115.9 | 1 月 | 13 天 | 1.43 | 11 | 已覆盖 11 页 |
| schwarzer schimmel | 2.7 | 1 月 | 13 天 | 1.58 | 0 | 已裁定:菌种/健康声明边界;扩展条件挂 eco-schimmel-fenster-1213(2026-09-09) |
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
**autopilot 需求队列**:gaps **0** / covered 0 · heat: measured 2026-12-19 (0 pages); no notes
**第一方需求**:`{"picks": {"bottle-warmer": {"open": 1, "out": 0}, "carpet-cleaner": {"open": 1, "out": 0}, "led-mask": {"open": 4, "out": 0}, "massage-gun": {"open": 1, "out": 0}, "pruning-set": {"open": 1, "out": 0`
**扩展队列**(更新 2026-12-05;built 13 · queued 2 · rejected 3 · verified_ready 7;**可建 <3,当天先补货**)
- `tradetwin/precision-spring-probes-test-sockets` — Kelvin BGA/QFN Semiconductor Burn-In Test Sockets & Gold-Plated Pogo Spring Probes: Pitch/Contact Resistance Schema & §301 Guide · 待办:Wave-4 CMI industrial reserve (semiconductor ATE/burn-in sockets & spring probes, 0% §232, zero AD/CVD): author bilingual playbook + register route in business.
- `tradetwin/ultrasonic-welding-transducers-horns` — 20kHz/40kHz Titanium Ultrasonic Welding Horns, Boosters & Piezo Transducers: FEA Resonance Schema & §301 Guide · 待办:Wave-4 CMI industrial reserve (ultrasonic welding tooling & piezo stacks, 0% §232 steel/aluminum, zero AD/CVD): author bilingual playbook + register route in bu

## gridlings
**Trends rising(逐 seed 时效)**
- (无 rising 文件)
**创业雷达词表命中(PH/HN/Reddit)**
- Gamabl
**autopilot 需求队列**:gaps **0** / covered 0 · heat: no public aggregate endpoint on this site — heat needs eithe

## thedollscout
**Trends rising(逐 seed 时效)**
- [5d] **labubu** → cat mode labubu (120300), labubu cat mode on (46100), labubu cat mode secret (13200), littlest pet shop labubu (4050)
- [STALE] **fake labubu** → fake labubu dolls (new), fake labubu name (new), fake labubu amazon (new), fake labubu feet (new)
- [STALE] **pop mart** → hirono mist walker (9350), hirono after dark (7950), pop mart monster hunter (1200), nightmare before christmas pop mart (800)
- [STALE] **pdf accessibility** → how to bake a cake (1300), best time to visit maldives (1250), cheapest flights to tokyo (900), best laptop for work (850)
- [STALE] **pdf remediation** → (空)
- [STALE] **compare pdf** → cheapest flights to tokyo (9100), compare and contrast essay examples pdf (1500), how to bake a cake (1450), how to make sushi (600)
- [5d] **jellycat** → costco jellycat advent calendar (17900), does jellycat have a black friday sale (4650), advent calendar (3650), jellycat advent calendar (3650)
- [4d] **sonny angel** → sonny angel christmas cat (359800), sonny angel shu uemura (38700), shu uemura (37600), sonny angel christmas cats (22800)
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
- 候选 5 · 趋势主题重合 1 · 重现 0 · 已有人做 1(生成 2026-12-18;Reddit 源 ok:{'reddit_requests': False, 'reddit_wish': False, 'reddit_vertical': False, 'hn_ask': True, 'softwarerecs': True, 'bluesky_wish': False, 'lemmy_wish': False, 'reddit_access': 'public-json'})
- 旧字段 demand-confirmed 仅指与 Google Trends 的主题重合，不代表客户确认、独立买家数或付费意愿；以下候选仍须读取原帖和核验客户行动。
- [scout] how unsafe are old devices · 1 天 · 站 -
- [scout] how should i securely shred documents now · 1 天 · 站 -
- [scout] nbc s peacock streaming service still doesn t support linux 6 years later · 1 天 · 站 -
- [scout] anti virus to install on an off line pc · 1 天 · 站 -
- [demand-confirmed] is there a way to resume codex review from claude code · 1 天 · 站 - · rising「claude code usage limits」(new) · 已有人做

## AI 助手引荐(28 天窗,真人 pv 里 referrer 是 ChatGPT/Perplexity/Claude/Copilot 等)
- 舰队合计 **40** 次 / 真人 pv 67614,剔除已标记噪音站 8161(快照 2026-12-18;09-12 手测基线 69)
- 其中 claude.ai **1** 次(可能含舰队自己在 claude.ai/code 里的点击,分不开所以不剔除;不含它是 39 次。判定线照旧读合计)
- baipiaoji: 23 / 490 pv · www.doubao.com 8, chatgpt.com 6, l.meta.ai 4, yuanbao.tencent.com 3, www.perplexity.ai 2
- agiscorecard: 9 / 55505 pv · perplexity.ai 4, chatgpt.com 4, claude.ai 1 · ⚠ pv 不是读者数:server-side pageviews; JS page_view beacon 1,641/28d on 2026-09-23
- buysomething: 3 / 827 pv · https://chatgpt.com/ 2, https://source.agiscorecard.com/zh/tradetwin/custom-packaging 1
- getecoback: 2 / 736 pv · chatgpt.com 2
- thedollscout: 1 / 1445 pv · chatgpt.com 1
- gridlings: 1 / 3242 pv · https://kagi.com/ 1
- gamesledger: 1 / 1045 pv · kagi.com 1
- goldrush: 0 / 376 pv · —
- after35: 0 / 1153 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- learn: 0 / 504 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- fanzha: 0 / 471 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- firstjob: 0 / 511 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- codeword: 0 / 764 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- powerbill: 0 / 545 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- AI 占外部到达(渠道构成快照 2026-12-18,pulse 口径,agi 为服务端计数;只列外部到达 ≥20 且 AI>0 的站):agiscorecard 9/407 = 2.2% · baipiaoji 17/483 = 3.5% · getecoback 2/218 = 0.9% · thedollscout 1/74 = 1.4% · gridlings 1/58 = 1.7% · buysomething 2/40 = 5.0% · gamesledger 1/51 = 2.0%

## 渠道构成(28 天窗;`search` 指真正的搜索引擎引荐,不是排名)
- 舰队合计(快照 2026-12-18):search 1094 · ai 33 · fleet 152 · social 16 · self 11009 · direct 55211 · other 92
- baipiaoji: 搜索 437 / AI 17 / 舰队内 0 / 社交 7 / 直接 0 · Google 220 · 前三 google.com 219, cn.bing.com 86, bing.com 58
- agiscorecard: 搜索 274 / AI 9 / 舰队内 65 / 社交 0 / 直接 47015 · Google 107 · 前三 google.com 107, duckduckgo.com 59, bing.com 54
- getecoback: 搜索 207 / AI 2 / 舰队内 0 / 社交 9 / 直接 478 · Google 28 · 前三 bing.com 94, duckduckgo.com 50, google.com 14
- thedollscout: 搜索 71 / AI 1 / 舰队内 0 / 社交 0 / 直接 1324 · Google 57 · 前三 google.com 57, search.yahoo.com 6, m.baidu.com 5
- gridlings: 搜索 37 / AI 1 / 舰队内 16 / 社交 0 / 直接 1917 · Google 5 · 前三 cn.bing.com 21, google.com 5, bing.com 4
- gamesledger: 搜索 37 / AI 1 / 舰队内 13 / 社交 0 / 直接 715 · Google 7 · 前三 bing.com 15, duckduckgo.com 10, google.com 7
- goldrush: 搜索 8 / AI 0 / 舰队内 0 / 社交 0 / 直接 316 · Google 8 · 前三 google.com 8
- buysomething: 搜索 8 / AI 2 / 舰队内 25 / 社交 0 / 直接 712 · Google 8 · 前三 google.com 7, google.de 1
- after35: 搜索 6 / AI 0 / 舰队内 5 / 社交 0 / 直接 817 · Google 6 · 前三 google.com 6
- powerbill: 搜索 4 / AI 0 / 舰队内 12 / 社交 0 / 直接 386 · Google 1 · 前三 m.baidu.com 2, google.com 1, baidu.com 1
- codeword: 搜索 3 / AI 0 / 舰队内 13 / 社交 0 / 直接 520 · Google 1 · 前三 m.baidu.com 2, google.com 1
- learn: 搜索 1 / AI 0 / 舰队内 2 / 社交 0 / 直接 322 · Google 1 · 前三 google.com 1
- fanzha: 搜索 1 / AI 0 / 舰队内 0 / 社交 0 / 直接 367 · Google 1 · 前三 google.com 1
- firstjob: 搜索 0 / AI 0 / 舰队内 1 / 社交 0 / 直接 322 · Google 0 · 前三 —
- **读法**:自己这一行 Google = 0,就不要做「给 Google 看」的优化(eco 09-15 的教训);`舰队内` 是兄弟站互链真的送来的人,不是链接数。
## 钱线仪表盘(28 天窗,各站自己的口径;owner 亲报的 PartnerNet 数字带数据窗)
- 快照 2026-12-18
- getecoback: 联盟点击 16 / 付费订单 0 / 订阅 1 · us-market 0 · amazon.com 0 (endpoint)
- agiscorecard: 联盟点击 — / 付费订单 0 / 订阅 5 · invest_tool_click 1 · /advertise pv 202 · /audits pv 149 (endpoint)
- baipiaoji: 联盟点击 — / 付费订单 0 / 订阅 0 · go 91 · 厂商 biz 1541 · 投稿累计 932 · watches 0 (endpoint)
- thedollscout: 联盟点击 0 / 付费订单 0 / 订阅 — (endpoint)
- buysomething: 联盟点击 — / 付费订单 0 / 订阅 0 · mcp_call 233 · out_click — (endpoint)
- owner 亲报 PartnerNet DE(30 天窗至 2026-12-04):佣金 €30.83 · 528 点击 · 待办 未复核(上次记录:Complete your onboarding checklist)
- 预测记录线(Metaculus bot,快照 2026-12-18):状态 never · 账本 0 条 · 北极星(赛前记录且已结算)0 · house prior Brier 差 None(n=0) · 30 天花费 $0 · 奖金 未报 · 净 —
- FutureEval 覆盖探针:抽样 5 题,舰队已存档来源覆盖 2(占比 0.4)

---
读法:gaps>0 且对应 rising 不是 STALE,才值得进第②层选题;Reddit 命中要再查搜索需求;
PH/HN 命中里的产品名不是需求词。三门(数据/需求/变现)不变。
