import test from 'node:test';
import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import worker, {FOCUS_SQL, validFocusEvent, pulseResponse} from './analytics-worker/index.js';

test('assessment collector accepts fixed actions, drops arbitrary scores, QA and privacy opt-outs', async()=>{
  const writes=[], waits=[];
  const env={EVENTS:{prepare(sql){return {bind(...args){return {run:async()=>writes.push({sql,args})};}};}}};
  const ctx={waitUntil(p){waits.push(p);}};
  async function send(body,headers={}){
    const r=await worker.fetch(new Request('https://agiscorecard.com/api/e',{method:'POST',headers:{'content-type':'application/json','user-agent':'Mozilla/5.0',...headers},body:JSON.stringify({p:'/',...body})}),env,ctx);
    await Promise.all(waits.splice(0));assert.equal(r.status,204);
  }
  for(const n of ['task_start','task_complete','result_copy'])await send({n,l:'grade_game_en',b:'assessment'});
  await send({n:'focus_entry',l:'home_focus_zh',b:'route_evidence'});
  assert.equal(writes.length,4);
  for(const b of ['score:62.5','knowledge-work:failed','reader@example.org'])await send({n:'task_complete',l:'grade_game_en',b});
  await send({n:'task_complete',l:'arbitrary',b:'assessment'});
  for(const u of ['?ci=1','?__qa=1','?__probe=1','?utm_source=verify'])await send({n:'task_complete',l:'grade_game_en',b:'assessment',u});
  for(const headers of [{dnt:'1'},{'sec-gpc':'1'}])await send({n:'task_complete',l:'grade_game_en',b:'assessment'},headers);
  assert.equal(writes.length,4);
  assert.ok(validFocusEvent('focus_entry','evidence_context_en','context_data'));
  for(const label of ['capital_open','capital_method','capital_agents','capital_models','capital_robotics','capital_infrastructure','capital_applications'])assert.ok(validFocusEvent('focus_entry','home_focus_zh',label));
  assert.equal(validFocusEvent('focus_entry','home_focus_zh','capital_private_search'),false);
  await send({n:'vote_cast',l:'home_vote_en',b:'true-believer',p:'/'});
  await send({n:'vote_cast',l:'home_vote_zh',b:'true-believer',p:'/cn'});
  assert.equal(writes.length,6,'both homepages can record the existing poll event');
  assert.ok(writes[5].args.includes('/cn'));
  await send({n:'vote_cast',l:'home_vote_zh',b:'true-believer',p:'/cn'},{dnt:'1'});
  assert.equal(writes.length,6,'privacy opt-out also suppresses a vote event');
});

test('focus aggregate uses the existing name index and excludes bots, old dates and unrelated events',()=>{
  const db=new DatabaseSync(':memory:');
  db.exec('CREATE TABLE events(day,name,location,label,ua_class); CREATE INDEX idx_events_name ON events(name)');
  const add=(offset,name='task_complete',ua='human',loc='grade_game_en')=>db.prepare("INSERT INTO events VALUES(date('now',?),?,?,?,?)").run(offset,name,loc,'assessment',ua);
  add('0 days');add('0 days');add('-35 days');add('0 days','task_complete','bot');add('0 days','task_complete',null);add('0 days','task_complete','human','unrelated');add('0 days','calc_use');
  const rows=db.prepare(FOCUS_SQL).all();assert.equal(rows.length,1);assert.equal(rows[0].n,2);
  assert.match(db.prepare('EXPLAIN QUERY PLAN '+FOCUS_SQL).all().map(r=>r.detail).join(' '),/SEARCH events USING INDEX idx_events_name/);
  db.close();
});

test('a failed focus query stays unknown and marks pulse partial so it is not cached',async()=>{
  const env={EVENTS:{prepare(sql){return {all:async()=>{if(sql===FOCUS_SQL)throw Error('fixture failure');return {results:[]};}};}}};
  const body=await (await pulseResponse(env,new URL('https://agiscorecard.com/api/pulse'))).json();
  assert.equal(body.focus,null);assert.equal(body.partial,true);
});

test('siteready-entry renders crawlable BOFU direct checkers strip and preserves ?url= scanner + ~35% WCAG disclaimer on index.html and cn.html',async()=>{
  const {readFileSync}=await import('node:fs');
  const {sitereadySurface,bridgeTarget}=await import('../analytics-assets/business.mjs');
  const bofuUrls=[
    'https://siteready-eu.com/woocommerce-ai-shopping-rescue',
    'https://siteready-eu.com/benchmarks',
    'https://siteready-eu.com/eu-battery',
    'https://siteready-eu.com/bfsg-accessibility-checker',
    'https://siteready-eu.com/ai-agent-readiness-checker',
    'https://siteready-eu.com/llms-txt-generator'
  ];
  const e4BridgeUrls=[
    'https://source.agiscorecard.com/hts',
    'https://source.agiscorecard.com/packs',
    'https://source.agiscorecard.com/sourcing-margins',
    'https://source.agiscorecard.com/landed-cost'
  ];
  for(const [file,expectedCta,disclaimerRe] of [
    ['scorecard.html','agi_hero',/~35% automated WCAG 2\.2 AA DOM checks[\s\S]*not legal advice/],
    ['zh/scorecard.html','agi_cn_home',/35%[\s\S]*WCAG 2\.2 AA DOM[\s\S]*非法律意见/]
  ]){
    const html=readFileSync(new URL('../'+file,import.meta.url),'utf8');
    const entryMatch=html.match(/<section[^>]*id="siteready-entry"[^>]*>([\s\S]*?)<\/section>/);
    assert.ok(entryMatch,`${file} renders #siteready-entry`);
    const entry=entryMatch[1];
    assert.match(entry,/<form[^>]*action="https:\/\/siteready-eu\.com\/"[^>]*method="get"/,`${file} preserves ?url= GET scanner form`);
    assert.match(entry,/name="url"/,`${file} preserves ?url= input`);
    assert.match(entry,disclaimerRe,`${file} preserves ~35% WCAG 2.2 AA not-legal-advice disclaimer`);
    const stripMatch=entry.match(/<nav[^>]*data-rsi-sr-bofu-bridge="1"[^>]*>([\s\S]*?)<\/nav>/);
    assert.ok(stripMatch,`${file} renders data-rsi-sr-bofu-bridge="1" strip inside #siteready-entry`);
    const strip=stripMatch[1];
    for(const url of bofuUrls){
      const escaped=url.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
      const linkRe=new RegExp(`<a\\s+href="${escaped}"[^>]*target="_blank"[^>]*rel="noopener"[^>]*data-siteready-cta="${expectedCta}"[^>]*>[^<]+<\\/a>`);
      assert.match(strip,linkRe,`${file} BOFU strip links cleanly to ${url} with ${expectedCta}`);
      assert.equal(sitereadySurface(expectedCta,url),expectedCta,`${url} CTA surface is allowlisted in fleet analytics`);
    }
    const e4Match=entry.match(/<nav[^>]*data-rsi-e4-geo-bridge="1"[^>]*>([\s\S]*?)<\/nav>/);
    assert.ok(e4Match,`${file} renders data-rsi-e4-geo-bridge="1" strip inside #siteready-entry`);
    const e4Strip=e4Match[1];
    assert.doesNotMatch(e4Strip,/sample-2026-W\d+/,`${file} E4 bridge avoids week-stamped CSV URLs that could break on rollover`);
    for(const url of e4BridgeUrls){
      const escaped=url.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
      const linkRe=new RegExp(`<a\\s+href="${escaped}"[^>]*target="_blank"[^>]*rel="noopener"[^>]*>[^<]+<\\/a>`);
      assert.match(e4Strip,linkRe,`${file} E4 bridge links cleanly to ${url}`);
    }
    assert.equal(bridgeTarget('sourceradar','https://source.agiscorecard.com/landed-cost'),'sourceradar','landed-cost bridge target is allowlisted');
  }
});

test('top external-search EN & ZH deep articles render topic-matched BOFU tool launcher after </h1> and tracked footer links',async()=>{
  const {readFileSync}=await import('node:fs');
  const {sitereadySurface,bridgeTarget}=await import('../analytics-assets/business.mjs');
  const articles=[
    ['aschenbrenner-q3-2026-letter.html','compute'],
    ['zh/aschenbrenner-q3-2026-letter.html','compute'],
    ['dario-amodei-agi-prediction.html','readiness'],
    ['how-fast-is-ai-improving.html','readiness'],
    ['zh/how-fast-is-ai-improving.html','readiness'],
    ['situational-awareness-predictions.html','compute'],
    ['ai-infrastructure.html','compute'],
    ['what-is-agi.html','readiness'],
  ];
  for(const [file,cluster] of articles){
    const html=readFileSync(new URL('../'+file,import.meta.url),'utf8');
    const h1Idx=html.indexOf('</h1>');
    const bridgeIdx=html.indexOf('data-agi-bofu-bridge="1"');
    assert.ok(h1Idx>0 && bridgeIdx>h1Idx,`${file} renders BOFU bridge strictly after </h1>`);
    assert.equal((html.match(/class="sr-companion-bridge"/g)||[]).length,0,`${file} does not double-stack legacy sr-companion-bridge`);
    assert.equal(sitereadySurface('agi_banner','https://siteready-eu.com/ai-agent-readiness-checker'),'agi_banner');
    const primaryMatch=html.match(/<div class="agi-bofu-primary-ctas"[^>]*>([\s\S]*?)<\/div>/);
    assert.ok(primaryMatch,`${file} renders concise primary BOFU CTA row`);
    assert.equal((primaryMatch[1].match(/<a\b/gi)||[]).length,3,`${file} keeps exactly 3 primary CTA pills visible above secondary disclosure`);
    if(cluster==='compute'){
      assert.match(html,/data-matrix-bridge="tradetwin"/,`${file} includes TradeTwin matrix bridge`);
      assert.equal(bridgeTarget('tradetwin','https://source.agiscorecard.com/tradetwin'),'tradetwin');
    }else{
      assert.match(html,/woocommerce-ai-shopping-rescue/,`${file} includes WooCommerce AI Shopping Rescue link`);
    }
    const untrackedFooterLinks=html.match(/<a\b(?![^>]*\bdata-siteready-cta=)[^>]*\bhref="https:\/\/siteready(?:-eu\.com|\.agiscorecard\.com)\/[^"]*"[^>]*>/gi)||[];
    assert.equal(untrackedFooterLinks.length,0,`${file} has zero untracked siteready-eu.com or siteready.agiscorecard.com anchor links`);
  }
});


