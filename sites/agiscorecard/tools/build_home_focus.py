#!/usr/bin/env python3
"""Render marked discovery/status fragments. Never regrade or date-stamp evidence.

Run after generators and before feed/agent mirrors. --check is read-only.
The ledger date and score come from data.json; site changes come from changelog.json.
"""
from pathlib import Path
import json
import re
import sys
from html import escape

ROOT = Path(__file__).resolve().parents[1]
WEIGHTS = {'On track': 1, 'Holding': 1, 'Exceeded': 1, 'Open': .5, 'Pending': .5, 'Wrong': 0}

def region(text, key, body):
    pattern = rf'<!-- {key}:start -->.*?<!-- {key}:end -->'
    replacement = f'<!-- {key}:start -->\n{body}\n<!-- {key}:end -->'
    if not re.search(pattern, text, re.S):
        raise ValueError(f'Missing managed region: {key}')
    return re.sub(pattern, lambda _: replacement, text, flags=re.S)

def action(href, label, key, cls=''):
    return f'<a href="{escape(href, quote=True)}" data-focus-action="{key}" class="{cls}">{label}</a>'

def assets(text):
    if '/home-focus/focus.css' not in text:
        text = text.replace('</head>', '<link rel="stylesheet" href="/home-focus/focus.css?v=1">\n<script type="module" src="/home-focus/focus.js?v=1"></script>\n</head>')
    if '/evidence-assets/evidence.js' not in text:
        text=text.replace('</head>', '<script type="module" src="/evidence-assets/evidence.js"></script>\n</head>')
    return text

def countdown(zh):
    base='/zh' if zh else ''
    units=[('days','天','Days'),('hours','时','Hours'),('min','分','Minutes'),('sec','秒','Seconds')]
    cells=''.join(f'<div class="focus-clock-unit"><span id="cd-{key}" class="focus-clock-number">—</span><span class="focus-clock-unit-label">{cn if zh else en}</span></div>' for key,cn,en in units)
    return f'''<section class="focus-countdown" id="milestones" aria-labelledby="countdown-title" data-release="agi-countdown-20261002" data-countdown-target="2027-01-01T00:00:00Z" data-countdown-lang="{'zh' if zh else 'en'}">
<h2 id="countdown-title">{'AGI 2027 倒计时' if zh else 'AGI 2027 countdown'}</h2>
<div class="focus-clock" role="timer" aria-live="off" aria-label="{'距离 2027 年元旦的剩余时间' if zh else 'Time remaining until the start of 2027'}">{cells}</div>
<p class="focus-clock-date">{'观察节点：' if zh else 'Observation point: '}<time datetime="2027-01-01T00:00:00Z">2027-01-01 00:00 UTC</time></p>
<p class="focus-clock-note">{'追踪 2027 年窗口的开启，不代表 AGI 会在当天到来。本站对“2027 年底前实现”预测的判定截止为 2028-01-01。' if zh else 'Counting down to the start of the 2027 window, not a promised AGI arrival date. Our deadline for judging the by-end-of-2027 prediction is January 1, 2028.'}</p>
<div class="focus-clock-links"><a href="#vote">{'你认为哪年实现？参与投票' if zh else 'When do you think AGI arrives? Vote'}</a><button type="button" id="cd-pause" aria-pressed="false" hidden>{'暂停计时' if zh else 'Pause clock'}</button></div>
<details class="focus-clock-embed"><summary>{'把倒计时或实时 SVG 徽章嵌入你的网站 / README' if zh else 'Embed live countdown widget or SVG badges'}</summary><p><a href="/widget.html">{'预览倒计时组件' if zh else 'Preview countdown widget'}</a> · <a href="/badge">{'全部 3 款实时 SVG 徽章' if zh else 'All 3 live SVG badges'}</a></p><p style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;"><img src="/badge/agi-2027.svg" alt="AGI by 2027" height="20" loading="lazy"><img src="/badge/scorecard.svg" alt="Scorecard tally" height="20" loading="lazy"><img src="/badge/thesis-tracker.svg" alt="Thesis Tracker" height="20" loading="lazy"></p><code id="home-embed-iframe">&lt;iframe src="https://agiscorecard.com/widget" width="360" height="200" style="border:0;border-radius:12px" title="AGI 2027 countdown" loading="lazy"&gt;&lt;/iframe&gt;</code><div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:8px;"><button type="button" style="min-height:44px;padding:6px 12px;cursor:pointer;" onclick="var c=this.closest('details').querySelector('code');if(c&&navigator.clipboard){{navigator.clipboard.writeText(c.textContent);this.textContent='{'已复制 ✓' if zh else 'Copied ✓'}';}}">{'复制 iframe 代码' if zh else 'Copy iframe snippet'}</button><button type="button" style="min-height:44px;padding:6px 12px;cursor:pointer;" onclick="if(navigator.clipboard){{navigator.clipboard.writeText('[![AGI-2027 Thesis Tracker](https://agiscorecard.com/badge/thesis-tracker.svg)](https://agiscorecard.com/progress-index?utm_source=badge)');this.textContent='{'已复制 ✓' if zh else 'Copied ✓'}';}}">{'复制 README 徽章 Markdown' if zh else 'Copy README Badge Markdown'}</button></div></details>
<noscript><p class="focus-clock-note">{'启用 JavaScript 可显示实时倒计时；观察节点如上。' if zh else 'Enable JavaScript for the live clock; the observation date is shown above.'}</p></noscript>
</section>'''

def poll(zh):
    options=[('accelerationist','2025–26','2025–26'),('true-believer','2027','2027'),('realist','2028–30','2028–30'),('skeptic','2030 年代','2030s'),('contrarian','永不 / 2040+','Never / 2040+')]
    buttons=''.join(f'<button type="button" data-vote="{slug}" aria-pressed="false">{cn if zh else en}</button>' for slug,cn,en in options)
    return f'''<section class="focus-poll" id="vote" aria-labelledby="vote-title" data-home-vote="{'zh' if zh else 'en'}" data-release="agi-vote-20261002">
<h2 id="vote-title">{'你认为 AGI 会在哪年到来？' if zh else 'When do you think AGI arrives?'}</h2>
<p>{'投下一票，看看你的 AGI 类型与大家的选择。无需注册。' if zh else 'Make your call. See your AGI type and how others answered. No account needed.'}</p>
<div class="focus-vote-options" role="group" aria-label="{'选择时间' if zh else 'Choose a time window'}">{buttons}</div>
<div id="vote-result" hidden><h3 id="vote-verdict" aria-live="polite"></h3><div id="vote-crowd" aria-live="polite"></div>
<div class="focus-vote-actions"><button type="button" id="vote-share">{'邀请朋友投票' if zh else 'Invite a friend'}</button><button type="button" id="vote-copy">{'复制我的判断' if zh else 'Copy my prediction'}</button><button type="button" id="vote-lock">{'保存判断（本机）' if zh else 'Save on this device'}</button></div>
<p id="vote-status" role="status"></p><textarea id="vote-copy-fallback" readonly hidden aria-label="{'手动复制的分享内容' if zh else 'Share text to copy manually'}"></textarea>
<p><a href="https://agiscorecard.beehiiv.com/subscribe?utm_source=agiscorecard&amp;utm_medium=post_vote" id="vote-subscribe">{'关注预测是否兑现' if zh else 'Follow whether the predictions hold up'}</a> · <a href="{'/zh' if zh else ''}/will-agi-arrive-2027#cite-evidence">{'核对判定条件' if zh else 'Inspect the criteria'}</a></p></div>
<p id="vote-saved" hidden></p><p class="focus-vote-note">{'统计为已记录的匿名作答次数，可能包含重复，不代表独立人数或民意调查。' if zh else 'Counts are recorded anonymous answers, may include repeats, and are not unique people or a representative survey.'}</p>
<noscript><p>{'请启用 JavaScript 参与投票。' if zh else 'Enable JavaScript to take part.'}</p></noscript>
</section>'''

def capital_radar(zh):
    title='沿着资本，观察 AI 的下一步。' if zh else 'Follow the capital. Watch what comes next.'
    description='融资与创业线索、时序变化、经过回测的预测。注册 AGI 免费账号后进入你的资本观察台。' if zh else 'Funding and startup signals, time series, and forecasts tested against a baseline. Free AGI registration required; dashboard in Chinese.'
    topics=[('agents','AI Agent','AI agents'),('models','基础模型','Foundation models'),('robotics','机器人','Robotics'),('infrastructure','基础设施','Infrastructure')]
    links=''.join(action('/capital-radar?sector='+key,cn if zh else en,'capital_'+key) for key,cn,en in topics)
    return f'''<section class="home-capital" aria-labelledby="home-capital-title" data-capital-radar-entry>
<div class="home-capital-copy"><p class="home-capital-label">{'硅谷 AI 资本雷达' if zh else 'Silicon Valley AI capital radar'}</p><h2 id="home-capital-title">{title}</h2><p>{description}</p><nav class="home-capital-sectors" aria-label="{'选择关注赛道' if zh else 'Choose a sector'}">{links}</nav></div>
<div class="home-capital-entry">{action('/capital-radar','进入资本雷达' if zh else 'Open capital radar','capital_open','focus-primary')}{action('/capital-radar-about','了解来源与预测方法' if zh else 'Sources and forecasting method','capital_method')}<small>{'每条回到来源；历史不足，不发布预测。' if zh else 'Trace each signal. No forecast without enough history.'}</small></div>
</section>'''

def siteready_hero(zh):
    if zh:
        return '''<section class="home-siteready home-builder-strip" id="siteready-entry" aria-labelledby="home-siteready-title">
<article class="home-builder-card home-builder-primary">
<p class="home-siteready-label">SiteReady AI · 独立站无障碍与 AI 搜索秒级预检</p>
<h2 id="home-siteready-title">输入网址，秒查 DOM 无障碍与 llms.txt 就绪度</h2>
<form class="home-builder-form" action="https://siteready.agiscorecard.com/" method="get" target="_blank" rel="noopener" data-siteready-cta="agi_cn_home" data-slot-position="agi_cn_home" onsubmit="var i=this.querySelector('[name=url]');if(i&&i.value.trim()&&!/^https?:\\/\\//i.test(i.value.trim()))i.value='https://'+i.value.trim();">
<label class="home-builder-label" for="agi-siteready-url-zh">待检测的公开网址</label>
<div class="home-builder-row"><input id="agi-siteready-url-zh" type="text" inputmode="url" name="url" required placeholder="yourdomain.com（自动补全 https://）" autocomplete="url" autocapitalize="none" autocorrect="off" spellcheck="false"><input type="hidden" name="utm_source" value="agiscorecard_cn"><input type="hidden" name="utm_medium" value="cn_home"><input type="hidden" name="utm_campaign" value="builder_strip"><button type="submit" class="focus-primary">免费秒检网站 ↗</button></div>
</form>
<nav class="home-bofu-strip" data-rsi-sr-bofu-bridge="1" aria-label="出海合规与 AI 搜索专项直检"><span class="home-bofu-kicker">专项直检：</span><a href="https://siteready.agiscorecard.com/woocommerce-ai-shopping-rescue" target="_blank" rel="noopener" data-siteready-cta="agi_cn_home">WooCommerce AI 购物搜索救援 ↗</a><a href="https://siteready.agiscorecard.com/benchmarks" target="_blank" rel="noopener" data-siteready-cta="agi_cn_home">独立站 AI 就绪度实测基准 ↗</a><a href="https://siteready.agiscorecard.com/eu-battery" target="_blank" rel="noopener" data-siteready-cta="agi_cn_home">欧盟电池护照 DPP 二维码 (2027-02-18) ↗</a><a href="https://siteready.agiscorecard.com/eu-battery-passport-qr-generator" target="_blank" rel="noopener" data-siteready-cta="agi_cn_home">电池护照 GS1 二维码生成器 ↗</a><a href="https://siteready.agiscorecard.com/eu-battery/tools/gs1-battery-qr-checker" target="_blank" rel="noopener" data-siteready-cta="agi_cn_home">GS1 Digital Link 扫码校验 ↗</a><a href="https://siteready.agiscorecard.com/de/lieferanten-batteriepass-check" target="_blank" rel="noopener" data-siteready-cta="agi_cn_home">德语供应商电池护照自检 ↗</a><a href="https://siteready.agiscorecard.com/bfsg-accessibility-checker" target="_blank" rel="noopener" data-siteready-cta="agi_cn_home">BFSG / WCAG 2.2 AA 无障碍检测 ↗</a><a href="https://siteready.agiscorecard.com/eu-battery/tools/bfsg-statement-generator" target="_blank" rel="noopener" data-siteready-cta="agi_cn_home">BFSG 无障碍声明生成器 ↗</a><a href="https://siteready.agiscorecard.com/ai-agent-readiness-checker" target="_blank" rel="noopener" data-siteready-cta="agi_cn_home">AI Agent 就绪度与 CI 检测 ↗</a><a href="https://siteready.agiscorecard.com/llms-txt-generator" target="_blank" rel="noopener" data-siteready-cta="agi_cn_home">2026.11 llms.txt v2.1 生成器 ↗</a></nav>
<p class="home-builder-note">覆盖约 35% 可机器自动检测的 WCAG 2.2 AA DOM 项与脱敏 llms.txt v2.1 预览；属工程自检工具，非法律意见。<a href="https://siteready.agiscorecard.com/?utm_source=agiscorecard_cn&amp;utm_medium=cn_home&amp;utm_campaign=builder_strip" target="_blank" rel="noopener" data-siteready-cta="agi_cn_home">打开扫描台 ↗</a></p>
</article>
<article class="home-builder-card home-builder-companion">
<p class="home-siteready-label">白嫖计 BPJ · AI 编程订阅与免费额度核验库</p>
<h3>官方出处核验：Codex、Claude Code 与 API 免费上限</h3>
<p>按任务对比 AI 工具免费额度、撞墙限制、商用条款与 API 防爆表预算计算器，每条记录附厂商出处与核查日期。</p>
<div class="home-builder-links"><a class="focus-secondary" href="https://baipiaoji.com/coding-access/?utm_source=agiscorecard_cn&amp;utm_medium=cn_home" target="_blank" rel="noopener">AI 编程订阅与中转对比 ↗</a><a class="home-builder-textlink" href="https://baipiaoji.com/?utm_source=agiscorecard_cn&amp;utm_medium=cn_home" target="_blank" rel="noopener">进入白嫖计免费额度库 ↗</a></div>
</article>
<nav class="home-bofu-strip home-e4-bridge" data-rsi-e4-geo-bridge="1" aria-label="SourceRadar 2026 跨境关税与选品毛利数据"><span class="home-bofu-kicker">SourceRadar 跨境选品与美国关税：</span><a href="https://source.agiscorecard.com/hts" target="_blank" rel="noopener">HTS 与 301 条款拆解矩阵 ↗</a><a href="https://source.agiscorecard.com/packs" target="_blank" rel="noopener">31 款选品与关税情报包 ↗</a><a href="https://source.agiscorecard.com/sourcing-margins" target="_blank" rel="noopener">31 款毛利与头程测算基线 ↗</a><a href="https://source.agiscorecard.com/landed-cost" target="_blank" rel="noopener" data-matrix-bridge="sourceradar">2026 美国到岸成本计算器 ↗</a></nav>
</section>'''
    return '''<section class="home-siteready home-builder-strip" id="siteready-entry" aria-labelledby="home-siteready-title">
<article class="home-builder-card home-builder-primary">
<p class="home-siteready-label">SiteReady AI · Accessibility &amp; AI Search Pre-Scan</p>
<h2 id="home-siteready-title">Audit any website’s DOM &amp; llms.txt readiness</h2>
<form class="home-builder-form" action="https://siteready.agiscorecard.com/" method="get" target="_blank" rel="noopener" data-siteready-cta="agi_hero" data-slot-position="agi_hero" onsubmit="var i=this.querySelector('[name=url]');if(i&&i.value.trim()&&!/^https?:\\/\\//i.test(i.value.trim()))i.value='https://'+i.value.trim();">
<label class="home-builder-label" for="agi-siteready-url">Public website URL</label>
<div class="home-builder-row"><input id="agi-siteready-url" type="text" inputmode="url" name="url" required placeholder="yourdomain.com (auto-adds https://)" autocomplete="url" autocapitalize="none" autocorrect="off" spellcheck="false"><input type="hidden" name="utm_source" value="agiscorecard"><input type="hidden" name="utm_medium" value="home_scanner"><input type="hidden" name="utm_campaign" value="builder_strip"><button type="submit" class="focus-primary">Scan DOM &amp; llms.txt ↗</button></div>
</form>
<nav class="home-bofu-strip" data-rsi-sr-bofu-bridge="1" aria-label="BOFU Compliance and AI-Readiness Direct Checkers"><span class="home-bofu-kicker">Direct checkers:</span><a href="https://siteready.agiscorecard.com/woocommerce-ai-shopping-rescue" target="_blank" rel="noopener" data-siteready-cta="agi_hero">WooCommerce AI Shopping Rescue ↗</a><a href="https://siteready.agiscorecard.com/benchmarks" target="_blank" rel="noopener" data-siteready-cta="agi_hero">Live AI-Readiness Benchmarks ↗</a><a href="https://siteready.agiscorecard.com/eu-battery" target="_blank" rel="noopener" data-siteready-cta="agi_hero">EU Battery Passport DPP GS1 QR · 2027-02-18 ↗</a><a href="https://siteready.agiscorecard.com/eu-battery-passport-qr-generator" target="_blank" rel="noopener" data-siteready-cta="agi_hero">Battery Passport QR Generator ↗</a><a href="https://siteready.agiscorecard.com/eu-battery/tools/gs1-battery-qr-checker" target="_blank" rel="noopener" data-siteready-cta="agi_hero">GS1 Battery QR Checker ↗</a><a href="https://siteready.agiscorecard.com/de/lieferanten-batteriepass-check" target="_blank" rel="noopener" data-siteready-cta="agi_hero">DE Lieferanten-Batteriepass Check ↗</a><a href="https://siteready.agiscorecard.com/bfsg-accessibility-checker" target="_blank" rel="noopener" data-siteready-cta="agi_hero">BFSG / WCAG 2.2 AA Checker ↗</a><a href="https://siteready.agiscorecard.com/eu-battery/tools/bfsg-statement-generator" target="_blank" rel="noopener" data-siteready-cta="agi_hero">BFSG Statement Generator ↗</a><a href="https://siteready.agiscorecard.com/ai-agent-readiness-checker" target="_blank" rel="noopener" data-siteready-cta="agi_hero">AI Agent Readiness &amp; CI Action ↗</a><a href="https://siteready.agiscorecard.com/llms-txt-generator" target="_blank" rel="noopener" data-siteready-cta="agi_hero">Nov 2026 llms.txt v2.1 Generator ↗</a></nav>
<p class="home-builder-note">Covers ~35% automated WCAG 2.2 AA DOM checks + sanitized llms.txt v2.1 generator; developer tool, not legal advice. <a href="https://siteready.agiscorecard.com/?utm_source=agiscorecard&amp;utm_medium=home_scanner&amp;utm_campaign=builder_strip" target="_blank" rel="noopener" data-siteready-cta="agi_hero">Open full scanner ↗</a></p>
</article>
<article class="home-builder-card home-builder-companion">
<p class="home-siteready-label">BPJ · Verified AI Free-Tier &amp; Coding Quota Hub</p>
<h3>Source-verified Cursor, Claude Code &amp; LLM API limits</h3>
<p>Compare vendor-sourced coding allowances, relay disclosures, commercial-use terms, and monthly budget-guard calculators for builders.</p>
<div class="home-builder-links"><a class="focus-secondary" href="https://baipiaoji.com/en/coding-access/?utm_source=agiscorecard&amp;utm_medium=home_builder_strip" target="_blank" rel="noopener">Coding quotas &amp; relays ↗</a><a class="home-builder-textlink" href="https://baipiaoji.com/en/?utm_source=agiscorecard&amp;utm_medium=home_builder_strip" target="_blank" rel="noopener">BPJ free-tier directory ↗</a></div>
</article>
<nav class="home-bofu-strip home-e4-bridge" data-rsi-e4-geo-bridge="1" aria-label="SourceRadar 2026 Import Tariff and Sourcing Datasets"><span class="home-bofu-kicker">SourceRadar tariff &amp; margin data:</span><a href="https://source.agiscorecard.com/hts" target="_blank" rel="noopener">HTS &amp; §301 Tear-Down Matrix ↗</a><a href="https://source.agiscorecard.com/packs" target="_blank" rel="noopener">31-SKU Sourcing &amp; Duty Packs ↗</a><a href="https://source.agiscorecard.com/sourcing-margins" target="_blank" rel="noopener">31-Pick Margin Spread ↗</a><a href="https://source.agiscorecard.com/landed-cost" target="_blank" rel="noopener" data-matrix-bridge="sourceradar">2026 US Landed-Cost Calculator ↗</a></nav>
</section>'''

def hero(d, zh):
    score=d['thesisTracker']['score']; date=d['thesisTracker']['asOf']; base='/zh' if zh else ''
    snapshot=json.loads((ROOT/'foresight-assets/home.json').read_text()); content=snapshot['locales']['zh' if zh else 'en']
    headline='看懂 AI 的变化，找到你的下一步。' if zh else 'Make sense of AI. Find your next step.'
    intro='从一条值得看的观点开始，了解工作、学习与未来正在发生什么。' if zh else 'Start with a perspective worth watching. Explore what AI means for work, learning and the future.'
    return f'''<section class="focus-intro home-editorial" aria-labelledby="focus-title" data-release="agi-focus-20261001">
<div class="home-opening"><div><h1 id="focus-title">{headline}</h1><p class="home-lead">{intro}</p></div><a class="focus-primary" href="{base}/future-guide" data-home-action="library">{'探索视频与观点' if zh else 'Explore videos & ideas'} ↗</a></div>
<div class="home-stats" id="home-stats">{content['stats']}</div>
<div class="home-hero-grid"><div class="home-feature-column">{siteready_hero(zh)}{evidence_desk(d,zh)}<div id="home-feature">{content['feature']}</div></div><aside class="home-outlook" aria-label="{'AGI 倒计时与投票' if zh else 'AGI countdown and poll'}">{countdown(zh)}{poll(zh)}</aside></div>
{capital_radar(zh)}
<div id="home-feed">{content['feed']}</div>
<section class="home-next"><div><h2>{'看完之后，继续追问。' if zh else 'Turn a good question into a next step.'}</h2><p>{'收藏观点、核对证据，或让贾维斯围绕你的问题继续研究。' if zh else 'Save a perspective, inspect the evidence, or give Jarvis a question to investigate.'}</p></div><nav><a href="{base}/future-guide#notebook" data-home-action="notebook">{'我的收藏与行动' if zh else 'My saved views & actions'}</a><a href="{base}/jarvis" data-home-action="jarvis">{'让贾维斯继续研究' if zh else 'Research with Jarvis'}</a></nav></section>
<div class="home-evidence"><div><h2>{'用证据检验未来。' if zh else 'Check the future against the evidence.'}</h2><p>{'追踪《态势感知》的 8 项预测，了解哪些已兑现、哪些仍有待观察。' if zh else 'Track 8 predictions from Situational Awareness: what has held up, and what remains open.'}</p><div class="focus-actions">{action(base+'/progress-index','查看预测证据' if zh else 'Inspect the evidence','hero_evidence','focus-secondary')}{action('#grade-game','给出我的判断' if zh else 'Make my assessment','hero_grade','focus-secondary')}</div></div><aside class="focus-reading"><p>{'AGI-2027 命题追踪指数' if zh else 'AGI-2027 Thesis Tracker'}</p><div class="focus-score">{score}<span>/100</span></div><p>{'判定综合分数，不是 AGI 发生概率。' if zh else 'A composite of verdicts, not an AGI probability.'}</p><p class="focus-date">{'台账日期' if zh else 'Ledger dated'} <time datetime="{date}">{date}</time></p></aside></div>
</section>'''

def evidence_desk(d,zh):
    base='/zh' if zh else ''
    predictions={p['id']:p for p in d['predictions']}
    notes=[('agi-2027','will-agi-arrive-2027','asset_agi2027','2027 年预测仍未决。查阅 11 月的自主研发证据。','The 2027 prediction remains open. Read the November research evidence.'),
           ('open-source-fades','did-open-source-ai-fade','asset_open','开放权重差距：区分 5 月测量和 11 月方法更新。','Open weights: the May measurement and the November method change.')]
    entries=[]
    for prediction,slug,key,cn,en in notes:
        date=predictions[prediction]['reviewedAt']
        link=action(base+'/'+slug+'#review-'+date,cn if zh else en,key)
        entries.append(f'<p><time datetime="{date}">{date}</time> · {link}</p>')
    links=action(base+'/progress-index#cite-evidence','分数与历史' if zh else 'Score and history','asset_progress')
    links+=action(base+'/ai-and-your-job#cite-evidence','工作变化的证据' if zh else 'Evidence on how work is changing','asset_work')
    return f'''<section class="focus-evidence-desk" id="evidence-desk" aria-labelledby="desk-heading"><h2 id="desk-heading">{'最新证据核对' if zh else 'Latest evidence reviews'}</h2>{''.join(entries)}<p class="focus-boundary">{'判定与分数沿用台账 ' if zh else 'Verdicts and score remain those of the ledger dated '}{d['thesisTracker']['asOf']}{'。' if zh else '.'}</p><nav aria-label="{'更多证据' if zh else 'More evidence'}">{links}</nav></section>'''

def grade(zh):
    return f'''<section class="focus-grade section" id="grade-game" aria-labelledby="grade-title" data-grade-lang="{'zh' if zh else 'en'}">
<h2 id="grade-title">{'你会给这 8 项预测打几分？' if zh else 'How would you grade these 8 predictions?'}</h2>
<p>{'逐项选择已兑现、未决或落空，得到你的分数与台账的分歧。无需注册。' if zh else 'Choose delivered, unresolved or failed for each prediction. See your score and where you differ from the ledger. No account needed.'}</p>
<p class="focus-boundary">{'权重：已兑现 1、未决 0.5、落空 0；各项等权取平均。' if zh else 'Equal weights: delivered = 1, unresolved = 0.5, failed = 0. The score is their mean × 100.'}</p>
<button type="button" id="gg-start" class="focus-secondary">{'开始逐项判断' if zh else 'Start my assessment'}</button>
<div id="gg-wrap" hidden><p id="gg-status" role="status"></p><div id="gg-rows"></div><p id="gg-live" aria-live="polite"></p>
<div id="gg-result" hidden><h3>{'我的分数' if zh else 'My score'} <span id="gg-score"></span>/100</h3><p id="gg-verdict-line"></p><div id="gg-diffs"></div>
<div class="focus-actions"><button type="button" id="gg-copy" class="focus-primary">{'复制判断摘要' if zh else 'Copy result summary'}</button>{action('/zh/progress-index' if zh else '/progress-index','核对台账' if zh else 'Inspect the ledger','grade_evidence','focus-secondary')}<button type="button" id="gg-reset" class="focus-secondary">{'重新判断' if zh else 'Start again'}</button></div>
<p id="gg-copy-status" role="status"></p><textarea id="gg-copy-fallback" readonly hidden aria-label="{'可手动复制的结果' if zh else 'Result to copy manually'}"></textarea>
<p class="focus-boundary">{'每项选择与分数仅在本页计算；统计只记录开始、完成及复制成功，不包含你的评分。复制内容是文字摘要与页面链接，不会生成公开个人档案。' if zh else 'Choices and scores stay in this page. Analytics counts starts, completions and successful copies without your grades. The copy contains a text summary and a page link; no public profile is created.'}</p><p><a href="https://agiscorecard.beehiiv.com/subscribe" onclick="gtag('event','subscribe_click',{{location:'grade_result'}});">{'登记邮箱，关注判定变化' if zh else 'Register for verdict-change updates'}</a></p></div></div>
<noscript><p>{'请启用 JavaScript 使用评分；你仍可阅读' if zh else 'Enable JavaScript for the assessment, or read the'} <a href="{'/zh' if zh else ''}/progress-index">{'完整台账与方法' if zh else 'full ledger and method'}</a>。</p></noscript>
</section>'''

def changes(cl, zh):
    entries=sorted(cl['entries'],key=lambda x:x['date'],reverse=True)[:3]
    if zh and any(not e.get('title_zh') for e in entries):
        raise ValueError('Recent changelog entries need title_zh for the Chinese homepage')
    rows=''.join(f'<li><time datetime="{e["date"]}">{e["date"]}</time><span>{escape(e["title_zh"] if zh else e["title"])}</span></li>' for e in entries)
    return f'''<section class="focus-changes section" id="changelog"><h2>{'最近的网站更新' if zh else 'Recent site changes'}</h2><p>{'这些是功能或证据展示的变更；判定日期见上方台账。' if zh else 'Changes to features and evidence presentation. Verdict dates remain attached to the ledger.'}</p><ol>{rows}</ol>{action('/changelog','完整变更记录（英文）' if zh else 'Full change history','changelog')}</section>'''

def context(d,zh,page_date):
    base='/zh' if zh else '';score=d['thesisTracker']['score'];date=d['thesisTracker']['asOf']
    sr_copy=('独立站体检：免费秒级检测 DOM 无障碍项（约 35% 机器可测 WCAG 2.2 AA）与 llms.txt 就绪度 — '
             if zh else
             'Website audit: free instant DOM accessibility (~35% automated WCAG 2.2 AA) & llms.txt readiness scan — ')
    sr_cta='打开 SiteReady AI ↗' if zh else 'Run SiteReady AI scan ↗'
    return f'''<aside class="evidence-context" aria-label="{'证据与版本' if zh else 'Evidence and versions'}"><p>{'本文版本日期' if zh else 'Article version dated'}: <time>{page_date}</time> · {'台账读数日期' if zh else 'Ledger reading dated'}: <time>{date}</time></p><p>{'命题追踪分数' if zh else 'Thesis score'}: <strong>{score}/100</strong> — {'编辑判定综合分数，不是概率。' if zh else 'an editorial composite, not a probability.'}</p><nav>{action(base+'/progress-index','方法与历史' if zh else 'Method and history','context_method')} {action('/data.json','公开判定数据 JSON' if zh else 'Public verdict data (JSON)','context_data')} {action('/index-history.json','分数历史 JSON' if zh else 'Score history (JSON)','context_history')}</nav><p style="margin-top:10px;padding-top:8px;border-top:1px solid var(--border);">{sr_copy}<a href="https://siteready.agiscorecard.com/?utm_source=agiscorecard&amp;utm_medium=internal_banner" target="_blank" rel="noopener" data-siteready-cta="agi_banner">{sr_cta}</a></p></aside>'''

def render():
    d=json.loads((ROOT/'data.json').read_text());cl=json.loads((ROOT/'changelog.json').read_text())
    score=round(sum(WEIGHTS[p['verdict']] for p in d['predictions'])/len(d['predictions'])*100,1)
    if score != d['thesisTracker']['score']: raise ValueError('Ledger score does not match published weights')
    out={}
    for name,zh in [('scorecard.html',False),('zh/scorecard.html',True)]:
        p=ROOT/name;s=assets(p.read_text())
        snapshot=json.loads((ROOT/'foresight-assets/home.json').read_text())
        s=re.sub(r'<header.*?</header>',lambda _:snapshot['locales']['zh' if zh else 'en']['header'],s,count=1,flags=re.S)
        s=re.sub(r'/home-focus/nav\.css\?v=[^\"]+', '/home-focus/nav.css?v=20261120-mcp', s)
        s=re.sub(r'/site-nav/app\.mjs\?v=[^\"]+', '/site-nav/app.mjs?v=20261120-mcp', s)
        if '/site-nav/app.mjs' not in s:s=s.replace('</head>','<script type="module" src="/site-nav/app.mjs?v=20261120-mcp"></script>\n</head>')
        s=re.sub(r'/home-focus/media\.mjs\?v=[^\"]+', '/home-focus/media.mjs?v=20261003-daily1', s)
        if '/home-focus/media.mjs' not in s:s=s.replace('</head>','<script type="module" src="/home-focus/media.mjs?v=20261003-daily1"></script>\n</head>')
        if '/home-focus/nav.css' not in s:s=s.replace('</head>','<link rel="stylesheet" href="/home-focus/nav.css?v=20261120-mcp">\n</head>')
        s=re.sub(r'/home-focus/focus\.css\?v=[^"\s]+', '/home-focus/focus.css?v=20261220-r1', s)
        if '/home-focus/countdown.js' not in s:
            s=s.replace('</head>', '<script type="module" src="/home-focus/countdown.js"></script>\n</head>')
        if '/home-focus/vote.js' not in s:
            s=s.replace('</head>', '<script type="module" src="/home-focus/vote.js"></script>\n</head>')
        if not zh:
            # Migrate the buried clock to the generated hero; keep its old anchor.
            s=re.sub(r'  <!-- MAIN COUNTDOWN -->.*?(?=  <!-- VOTE WIDGET -->)', '', s, count=1, flags=re.S)
            s=re.sub(r'const pageOpenTime = Date.now\(\);.*?setInterval\(updateCountdown, 1000\);\n', '', s, count=1, flags=re.S)
            s=re.sub(r'  <!-- VOTE WIDGET -->.*?(?=  <!-- MILESTONE CARDS -->)', '', s, count=1, flags=re.S)
            s=re.sub(r'let myVote = null, myArchetype = null;.*?(?=// Per-prediction actions,)', '', s, count=1, flags=re.S)
            s=re.sub(r'// Crowd reveal \(2026-09-27.*?try \{ renderLocked\(\); \} catch \(e\) \{\}', '', s, count=1, flags=re.S)
        s=region(s,'home-focus',hero(d,zh));s=region(s,'home-grade',grade(zh));s=region(s,'home-changes',changes(cl,zh))
        title='AI 视频、观点与 AGI 倒计时 | AGI 记分牌' if zh else 'AI Videos, Ideas & AGI Countdown | AGI Scorecard'
        desc='按工作、学习、商业与未来预判浏览 AI 访谈和博主视频。阅读观点总结、直接观看原片，追踪 AGI 倒计时与预测证据。' if zh else 'Explore AI interviews and creator videos by work, learning, business and future forecasts. Read takeaways, watch originals, and track the AGI countdown and prediction evidence.'
        s=re.sub(r'<title>.*?</title>',f'<title>{title}</title>',s,flags=re.S)
        for attr,key,val in [('name','description',desc),('property','og:title',title),('property','og:description',desc),('name','twitter:title',title),('name','twitter:description',desc)]:
            s=re.sub(rf'<meta {attr}="{key}" content="[^"]*">',f'<meta {attr}="{key}" content="{escape(val,quote=True)}">',s)
        if not zh:
            s=re.sub(r'Graded June 2026 · <span style="color:var\(--accent2\);">Last updated: [^<]+</span>',f'Ledger reading dated <span style="color:var(--accent2);">{d["thesisTracker"]["asOf"]}</span>',s)
            # Only Dataset date changes to its existing source date; no date is invented.
            def dataset(m):
                obj=json.loads(m[1])
                if obj.get('@type')=='Dataset':obj['dateModified']=d['dateModified']
                return '<script type="application/ld+json">'+json.dumps(obj,ensure_ascii=False)+'</script>'
            s=re.sub(r'<script type="application/ld\+json">(.*?)</script>',dataset,s,flags=re.S)
        out[p]=s
    for slug in ['progress-index','ai-and-your-job']:
        for zh in [False,True]:
            p=ROOT/('zh/' if zh else '')/(slug+'.html');s=assets(p.read_text())
            page_date=re.search(r'"dateModified":\s*"([0-9-]{10})"',s)[1]
            if '<!-- evidence-context:start -->' not in s:
                s=re.sub(r'(<div class="updated">.*?</div>)',r'\1\n<!-- evidence-context:start --><!-- evidence-context:end -->',s,count=1,flags=re.S)
            s=region(s,'evidence-context',context(d,zh,page_date))
            if zh and slug=='progress-index':
                s=re.sub(r'最后更新：[0-9年日月]+',f'最后更新：{page_date[:4]}年{int(page_date[5:7])}月{int(page_date[8:])}日',s)
            out[p]=s
    return out

if __name__=='__main__':
    changeset={p:s for p,s in render().items() if p.read_text()!=s}
    if '--check' in sys.argv:
        if changeset:sys.exit('Home/evidence fragments are stale: '+', '.join(str(p.relative_to(ROOT)) for p in changeset))
        print('Home focus and evidence dates: OK')
    else:
        for p,s in changeset.items():p.write_text(s)
        print(f'Home focus: updated {len(changeset)} pages; ledger and history unchanged')
