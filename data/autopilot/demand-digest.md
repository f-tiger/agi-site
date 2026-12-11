# 舰队需求摘要 · 2026-12-11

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
- hn_ask: ok, 7 条
- hn_show: ok, 30 条
- hn_top_ai: ok, 2 条
- 雷达快照日期:2026-12-10(1 天前)

## 候选 idea 源探针(只报状态,200 且有内容才值得写解析器)
- betalist: HTTP 404 text/html; charset=UTF-8 3069B
- indiehackers_rss: HTTP 403 text/html; charset=UTF-8 5452B
- producthunt_topic_ai: HTTP 403 text/html; charset=UTF-8 5558B
- yc_rfs: HTTP 200 text/html; charset=utf-8 84085B
- reddit_rss_public: HTTP 404 application/atom+xml; charset=UTF-8 266B
- reddit_json_public: HTTP 403 text/html 190238B
- reddit_oauth_endpoint: HTTP 401 application/json; charset=UTF-8 41B
- stackexchange_softwarerecs: HTTP 200 application/json; charset=utf-8 380B
- bluesky_public_search: HTTP 403 text/html 2334B
- bluesky_alt_host: HTTP 200 application/json; charset=utf-8 1999B
- lemmy_world_search: HTTP 200 application/json 45881B

- Reddit 访问通道:public-json(oauth = owner 已注册官方 app;public-json = 未鉴权,runner 09-13 起逐板 403)
## 求做帖(Reddit request 板 + wish 句式 + Ask HN + Software Recommendations SE + Bluesky 求做搜索)
只读,机器永不发帖。出现在这里 ≠ 有人在搜它。
- ↑20 · ask_hn · Is there a real need for agentic transactions? — https://news.ycombinator.com/item?id=50796130
- ↑10 · ask_hn · How would you verify a developer's skills in the age of AI? — https://news.ycombinator.com/item?id=50821360
- ↑4 · ask_hn · How do I delete an older HN comment? — https://news.ycombinator.com/item?id=50794427
- ↑3 · ask_hn · Why do I see so many secure connection warnings? — https://news.ycombinator.com/item?id=50829644
- ↑2 · ask_hn · Is there a model that can validate pptx edits? — https://news.ycombinator.com/item?id=50792845
- ↑2 · ask_hn · Could rumorored crypto advances break Bitcoin? — https://news.ycombinator.com/item?id=50769416
- ↑2 · softwarerecs · Lightweight alternatives to Tailwind CSS for static sites? — https://softwarerecs.stackexchange.com/questions/95881/lightweight-alternatives-to-tailwind-css-for-static-sites
- ↑1 · ask_hn · Where OpenAI's planned Git repository went? — https://news.ycombinator.com/item?id=50800485

## Reddit 垂直板块 · 14 天内重现的问题(这才是需求信号)
按站给定板块 + 句式(startup_radar.mjs 的 VERTICAL),只读。同一标题出现在 ≥2 个不同日期才列。
- (尚无重现:源刚接入或 14 天内没有重复出现的问题)

## agiscorecard
**Trends rising(逐 seed 时效)**
- [10d] **artificial general intelligence** → artificial general intelligence companies (new)
- [10d] **agi timeline** → agi timeline 2026 (new)
- [STALE] **13f filings** → when are 13f filings due (420250)
- [STALE] **ai stocks** → top tourist attractions in paris (45100), how to bake a cake (37350), cheapest flights to tokyo (33850), how to make sushi (32800)
**创业雷达词表命中(PH/HN/Reddit)**
- Paranormal Activity Monitor
- Crew Chief
- camelRun by camelAI
- baton
- Encore
- Kilo Desktop
- MiniMax Code
- Gemini Minis
**autopilot 需求队列**:gaps **0** / covered 1 · heat: measured 2026-12-11 (4 pages); no notes
**第一方需求**:`{"search_no_result": [], "site_search": []}`

## baipiaoji
**Trends rising(逐 seed 时效)**
- [2d] **deepseek** → deepseek ai (new), deepseek api (new), deepseek v4.1 flash (new), deepseek harness desktop (new)
- [STALE] **midjourney** → midjourney v8.2 (30800), seedance 2.5 (4900), runway gen-2 (4750), software testing strategies (2150)
- [STALE] **suno** → bmg suno (15100), jason isbell suno lawsuit (14150), suno artist incubator program (8050), treblo (6800)
- [1d] **sora** → sora dermatology (new), sora ai app (new)
- [STALE] **gemini** → gemini 4 (new), gemini cli (new), gemini spark (new), gemini api (new)
- [STALE] **perplexity** → perplexity ceo (new), perplexity jobs (new), perplexity finance (new), perplexity ai careers (new)
- [2d] **cursor** → cursor ai (new), cursory definition (new), cursory (new), cursor download (new)
- [1d] **claude code** → claude code usage limits (new), claude code mode (new)
**创业雷达词表命中(PH/HN/Reddit)**
- AI Search Console by Writesonic
- Gemini Minis
- Dotmail by OpenAI
- Show HN: TechGenerous – A directory of 68 genuinely free AI tool alternatives
- Kimi K3.1 Pro performs comparably to Claude Mythos 5 on our new cyber ranges
**autopilot 需求队列**:该站未纳入 autopilot

## getecoback
**Trends rising(逐 seed 时效)**
- [7d] **portable air conditioner** → portable air conditioner and heater (new), portable air conditioner for camping (new)
- [6d] **dehumidifier** → dehumidifier for basement (new), dehumidifier for house (new), dehumidifier for bathroom (new), dehumidifier home depot (new)
- [6d] **condizionatore portatile** → condizionatore portatile senza tubo (new), condizionatore portatile caldo freddo (new), condizionatore portatile 12000 btu (new), condizionatore portatile silenzioso (new)
- [5d] **deumidificatore** → deumidificatore black friday (73650), deumidificatore termosifone (39550), deumidificatore per armadi (25150), bosch dry 4000 (19250)
- [6d] **klimaanlage** → (空)
- [5d] **schimmel entfernen** → schimmel an der wand dauerhaft entfernen (108850), schimmel am fenster entfernen (107400), schimmel am fenster (71150), isopropylalkohol (48000)
- [4d] **infrarotheizung** → (空)
- [8d] **luftentfeuchter** → (空)
- [7d] **heizlüfter** → (空)
- [3d] **kaffeevollautomat** → (空)
- [2d] **akku staubsauger** → (空)
- [1d] **matratze** → emma original flip matratze (500), beco maxima plus (300), beco matratzen (140), emma flip matratze (110)
**创业雷达词表命中(PH/HN/Reddit)**
- (无)
**autopilot 需求队列**:gaps **8** / covered 5 · heat: measured 2026-12-11 (25 pages); no notes(gaps 量的是标题与开篇有没有接住,不是站内有没有这一页——建页前先 grep 正文)
- kind=value · match=0.5 · page=guide/infrarotheizung-decke-oder-wand.ht · q=schimmelentferner wand
- kind=value · match=0.25 · page=guide/klimaanlage-40-qm.html · q=emma original flip matratze
- kind=value · match=0.0 · page=None · q=beco matratzen
**第一方需求**:`{"zero_hit_records": 0}`
**季节日历**(5 年季节性 × 德语页标题覆盖;峰值月在 42 天内开始;数据 2026-12-08,3 天前,锚 heizlüfter)
| 词 | 峰值 | 峰值月 | 距峰值月 | 冬÷九月 | 标题覆盖页 | 状态 |
|---|---|---|---|---|---|---|
| luftbefeuchter | 21.0 | 12 月 | 本月 | 2.76 | 3 | 已覆盖 3 页 |
| schimmel wand | 11.1 | 12 月 | 本月 | 2.69 | 1 | 已覆盖 1 页 |
| schimmel fenster | 4.2 | 12 月 | 本月 | 4.63 | 1 | 已覆盖 1 页 |
| schimmel schlafzimmer | 2.2 | 12 月 | 本月 | 4.01 | 0 | 已裁定:预登记:eco-schimmel-fenster-1213 赢了才补(2026-09-15) |
| schimmel tapete | 2.2 | 12 月 | 本月 | 2.22 | 0 | 已裁定:预登记:eco-schimmel-fenster-1213 赢了才补(2026-09-15) |
| schimmel | 115.9 | 1 月 | 21 天 | 1.43 | 8 | 已覆盖 8 页 |
| schwarzer schimmel | 2.7 | 1 月 | 21 天 | 1.58 | 0 | 已裁定:菌种/健康声明边界;扩展条件挂 eco-schimmel-fenster-1213(2026-09-09) |
读法:数值只在本文件内可比(与 rising 不可比);「未覆盖 · 待过三门」才是候选,仍要过需求/变现门;过了门的写进扩展队列,每天最多建一页(2026-09-24 起不再等 eco-new-page-discovery-1020,新页的发现面由首页「Neu im Ratgeber」块承担,是否奏效看 eco-newest-block-1008)。
**扩展队列**(更新 2026-11-06;blocked 1 · built 11 · gated 1 · queued 1 · rejected 9 · removed 1 · withdrawn 3;**可建 <3,当天先补货**)
- `heizluefter-riecht-verbrannt` — Heizlüfter riecht verbrannt: Staub, Erstbetrieb oder Defekt? · 待办:Find a manufacturer manual or safety source for the first-use smell before stating it; otherwise leave that paragraph out. Safety wording as schaltet-sich-aus: 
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
- [9d] **leg compression boots** → leg compression boots benefits (new), leg compression boots costco (new), leg compression boots near me (new), leg compression boots sharper image (new)
- [8d] **solar camping lights** → (空)
**创业雷达词表命中(PH/HN/Reddit)**
- (无)
**autopilot 需求队列**:gaps **1** / covered 0 · heat: measured 2026-12-11 (0 pages); no notes(gaps 量的是标题与开篇有没有接住,不是站内有没有这一页——建页前先 grep 正文)
- kind=autocomplete-new · match=0.188 · page=tradetwin/robotics-motion-actuators.html · q=leg compression boots costco
**第一方需求**:`{"picks": {"bottle-warmer": {"open": 2, "out": 0}, "carpet-cleaner": {"open": 1, "out": 0}, "hair-dryer": {"open": 1, "out": 0}, "led-mask": {"open": 6, "out": 0}, "mamian-skirt": {"open": 2, "out": 0`
**扩展队列**(更新 2026-12-05;built 13 · queued 2 · rejected 3 · verified_ready 7;**可建 <3,当天先补货**)
- `tradetwin/precision-spring-probes-test-sockets` — Kelvin BGA/QFN Semiconductor Burn-In Test Sockets & Gold-Plated Pogo Spring Probes: Pitch/Contact Resistance Schema & §301 Guide · 待办:Wave-4 CMI industrial reserve (semiconductor ATE/burn-in sockets & spring probes, 0% §232, zero AD/CVD): author bilingual playbook + register route in business.
- `tradetwin/ultrasonic-welding-transducers-horns` — 20kHz/40kHz Titanium Ultrasonic Welding Horns, Boosters & Piezo Transducers: FEA Resonance Schema & §301 Guide · 待办:Wave-4 CMI industrial reserve (ultrasonic welding tooling & piezo stacks, 0% §232 steel/aluminum, zero AD/CVD): author bilingual playbook + register route in bu

## gridlings
**Trends rising(逐 seed 时效)**
- (无 rising 文件)
**创业雷达词表命中(PH/HN/Reddit)**
- Show HN: I built a retro game console for my kids
**autopilot 需求队列**:gaps **0** / covered 0 · heat: no public aggregate endpoint on this site — heat needs eithe

## thedollscout
**Trends rising(逐 seed 时效)**
- [8d] **labubu** → labubu doll (new), labubu meaning (new), labubu cats (new), labubu costume (new)
- [STALE] **fake labubu** → fake labubu dolls (new), fake labubu name (new), fake labubu amazon (new), fake labubu feet (new)
- [STALE] **pop mart** → hirono mist walker (9350), hirono after dark (7950), pop mart monster hunter (1200), nightmare before christmas pop mart (800)
- [STALE] **pdf accessibility** → how to bake a cake (1300), best time to visit maldives (1250), cheapest flights to tokyo (900), best laptop for work (850)
- [STALE] **pdf remediation** → (空)
- [STALE] **compare pdf** → cheapest flights to tokyo (9100), compare and contrast essay examples pdf (1500), how to bake a cake (1450), how to make sushi (600)
- [8d] **jellycat** → jellycat advent calendar (new), jellycat bunny (new), jellycat dragon (new), jellycat iowa (new)
- [7d] **sonny angel** → sonny angel advent calendar 2026 (new), sonny angel costume (new)
**创业雷达词表命中(PH/HN/Reddit)**
- (无)
**autopilot 需求队列**:gaps **11** / covered 9 · heat: no public aggregate endpoint on this site — heat needs eithe(gaps 量的是标题与开篇有没有接住,不是站内有没有这一页——建页前先 grep 正文)
- kind=autocomplete-new · match=0.5 · page=rarity.html · q=labubu meaning
- kind=autocomplete-new · match=0.5 · page=rarity.html · q=labubu cats
- kind=autocomplete-new · match=0.5 · page=rarity.html · q=labubu costume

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
- 候选 8 · 趋势主题重合 0 · 重现 0 · 已有人做 0(生成 2026-12-10;Reddit 源 ok:{'reddit_requests': False, 'reddit_wish': False, 'reddit_vertical': False, 'hn_ask': True, 'softwarerecs': True, 'bluesky_wish': False, 'lemmy_wish': False, 'reddit_access': 'public-json'})
- 旧字段 demand-confirmed 仅指与 Google Trends 的主题重合，不代表客户确认、独立买家数或付费意愿；以下候选仍须读取原帖和核验客户行动。
- [scout] is there a real need for agentic transactions · 1 天 · 站 -
- [scout] how would you verify a developer s skills in the age of ai · 1 天 · 站 -
- [scout] how do i delete an older hn comment · 1 天 · 站 -
- [scout] why do i see so many secure connection warnings · 1 天 · 站 -
- [scout] could rumorored crypto advances break bitcoin · 1 天 · 站 -
- [scout] is there a model that can validate pptx edits · 1 天 · 站 -
- [scout] lightweight alternatives to tailwind css for static sites · 1 天 · 站 -
- [scout] where openai s planned git repository went · 1 天 · 站 -

## AI 助手引荐(28 天窗,真人 pv 里 referrer 是 ChatGPT/Perplexity/Claude/Copilot 等)
- 舰队合计 **21** 次 / 真人 pv 78107,剔除已标记噪音站 8574(快照 2026-12-11;09-12 手测基线 69)
- 其中 claude.ai **2** 次(可能含舰队自己在 claude.ai/code 里的点击,分不开所以不剔除;不含它是 19 次。判定线照旧读合计)
- agiscorecard: 8 / 64831 pv · perplexity.ai 4, claude.ai 2, chatgpt.com 2 · ⚠ pv 不是读者数:server-side pageviews; JS page_view beacon 1,641/28d on 2026-09-23
- baipiaoji: 8 / 507 pv · www.perplexity.ai 4, chatgpt.com 3, kagi.com 1
- buysomething: 3 / 416 pv · https://source.agiscorecard.com/zh/tradetwin/custom-packaging 1, https://source.agiscorecard.com/?utm_source=chatgpt.com 1, https://chatgpt.com/ 1
- gridlings: 1 / 3029 pv · https://kagi.com/ 1
- gamesledger: 1 / 909 pv · kagi.com 1
- getecoback: 0 / 824 pv · —
- thedollscout: 0 / 2529 pv · —
- goldrush: 0 / 360 pv · —
- after35: 0 / 1260 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- learn: 0 / 593 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- fanzha: 0 / 579 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- firstjob: 0 / 586 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- codeword: 0 / 950 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- powerbill: 0 / 734 pv · — · ⚠ pv 不是读者数:0 outside referrers and 0 events in 28d on 2026-09-23
- AI 占外部到达(渠道构成快照 2026-12-11,pulse 口径,agi 为服务端计数;只列外部到达 ≥20 且 AI>0 的站):agiscorecard 8/382 = 2.1% · baipiaoji 18/504 = 3.6% · gridlings 1/48 = 2.1% · buysomething 1/23 = 4.3% · gamesledger 1/53 = 1.9%

## 渠道构成(28 天窗;`search` 指真正的搜索引擎引荐,不是排名)
- 舰队合计(快照 2026-12-11):search 1142 · ai 29 · fleet 66 · social 5 · self 15343 · direct 61384 · other 135
- baipiaoji: 搜索 454 / AI 18 / 舰队内 0 / 社交 4 / 直接 0 · Google 210 · 前三 google.com 209, cn.bing.com 112, bing.com 67
- agiscorecard: 搜索 253 / AI 8 / 舰队内 31 / 社交 0 / 直接 53201 · Google 107 · 前三 google.com 107, duckduckgo.com 60, bing.com 50
- getecoback: 搜索 243 / AI 0 / 舰队内 0 / 社交 1 / 直接 541 · Google 24 · 前三 bing.com 120, duckduckgo.com 53, ecosia.org 22
- thedollscout: 搜索 69 / AI 0 / 舰队内 0 / 社交 0 / 直接 2418 · Google 52 · 前三 google.com 52, search.yahoo.com 8, m.baidu.com 5
- gamesledger: 搜索 46 / AI 1 / 舰队内 5 / 社交 0 / 直接 509 · Google 14 · 前三 google.com 14, bing.com 14, duckduckgo.com 14
- gridlings: 搜索 38 / AI 1 / 舰队内 7 / 社交 0 / 直接 986 · Google 4 · 前三 cn.bing.com 18, bing.com 9, google.com 4
- buysomething: 搜索 13 / AI 1 / 舰队内 5 / 社交 0 / 直接 315 · Google 13 · 前三 google.com 13
- goldrush: 搜索 8 / AI 0 / 舰队内 0 / 社交 0 / 直接 288 · Google 8 · 前三 google.com 8
- after35: 搜索 6 / AI 0 / 舰队内 5 / 社交 0 / 直接 836 · Google 6 · 前三 google.com 6
- powerbill: 搜索 5 / AI 0 / 舰队内 5 / 社交 0 / 直接 465 · Google 2 · 前三 google.com 2, m.baidu.com 2, baidu.com 1
- codeword: 搜索 3 / AI 0 / 舰队内 5 / 社交 0 / 直接 605 · Google 1 · 前三 m.baidu.com 2, google.com 1
- learn: 搜索 2 / AI 0 / 舰队内 2 / 社交 0 / 直接 386 · Google 1 · 前三 google.com 1, baidu.com 1
- fanzha: 搜索 1 / AI 0 / 舰队内 0 / 社交 0 / 直接 465 · Google 1 · 前三 google.com 1
- firstjob: 搜索 1 / AI 0 / 舰队内 1 / 社交 0 / 直接 369 · Google 0 · 前三 baidu.com 1
- **读法**:自己这一行 Google = 0,就不要做「给 Google 看」的优化(eco 09-15 的教训);`舰队内` 是兄弟站互链真的送来的人,不是链接数。
## 钱线仪表盘(28 天窗,各站自己的口径;owner 亲报的 PartnerNet 数字带数据窗)
- 快照 2026-12-11
- getecoback: 联盟点击 22 / 付费订单 0 / 订阅 1 · us-market 0 · amazon.com 0 (endpoint)
- agiscorecard: 联盟点击 — / 付费订单 0 / 订阅 5 · invest_tool_click 1 · /advertise pv 198 · /audits pv 217 (endpoint)
- baipiaoji: 联盟点击 — / 付费订单 0 / 订阅 0 · go 153 · 厂商 biz 897 · 投稿累计 707 · watches 0 (endpoint)
- thedollscout: 联盟点击 0 / 付费订单 0 / 订阅 — (endpoint)
- buysomething: 联盟点击 — / 付费订单 0 / 订阅 0 · mcp_call 201 · out_click — (endpoint)
- owner 亲报 PartnerNet DE(30 天窗至 2026-12-04):佣金 €30.83 · 528 点击 · 待办 未复核(上次记录:Complete your onboarding checklist)
- 预测记录线(Metaculus bot,快照 2026-12-11):状态 never · 账本 0 条 · 北极星(赛前记录且已结算)0 · house prior Brier 差 None(n=0) · 30 天花费 $0 · 奖金 未报 · 净 —
- FutureEval 覆盖探针:抽样 1 题,舰队已存档来源覆盖 0(占比 0.0)

---
读法:gaps>0 且对应 rising 不是 STALE,才值得进第②层选题;Reddit 命中要再查搜索需求;
PH/HN 命中里的产品名不是需求词。三门(数据/需求/变现)不变。
