// Local fixtures only: no production analytics, APIs or clipboard are contacted.
import {createRequire} from 'node:module';
import fs from 'node:fs';import path from 'node:path';import assert from 'node:assert/strict';
const require=createRequire(import.meta.url),{chromium}=require(require.resolve('playwright',{paths:[path.resolve('tools/revenue-studio/node_modules')]}));
const root=path.resolve('sites/agiscorecard');
const launch={headless:true};
if(process.env.AGI_CHROMIUM){const c=require(process.env.AGI_CHROMIUM);launch.executablePath=await c.executablePath();launch.args=c.args.filter(a=>!['--disable-web-security','--single-process'].includes(a));}
const browser=await chromium.launch(launch);
const focused=new Set(['focus_entry','task_start','task_complete','result_copy']);
async function fixture(url,{failData=false,privacy=false,copyFail=false,crowdFail=false,width=390,now=null,timezoneId='UTC'}={}){
  const ctx=await browser.newContext({viewport:{width,height:900},timezoneId}),p=await ctx.newPage();
  if(now){await p.clock.install({time:new Date(Date.parse(now)-60000)});await p.clock.pauseAt(new Date(now));}
  let failed=false,crowdRequests=0;
  await p.addInitScript(({privacy,copyFail})=>{
    window.__copied='';
    Object.defineProperty(navigator,'clipboard',{value:{writeText:async s=>{if(copyFail)throw Error('blocked');window.__copied=s;}}});
    if(privacy)Object.defineProperty(navigator,'doNotTrack',{value:'1'});
  },{privacy,copyFail});
  await p.route('**/*',async r=>{
    const u=new URL(r.request().url());if(u.origin!=='https://agiscorecard.com')return r.abort();
    if(u.pathname==='/api/crowd'){
      crowdRequests++;
      return r.fulfill({status:crowdFail?503:200,contentType:'application/json',body:JSON.stringify(crowdFail?{ok:false}:{ok:true,n:30,buckets:{accelerationist:2,'true-believer':10,realist:8,skeptic:6,contrarian:4}})});
    }
    if(u.pathname==='/data.json'&&failData&&!failed){failed=true;return r.fulfill({status:503,body:'unavailable'});}
    const slug=u.pathname==='/'?'/index.html':u.pathname;
    const f=path.join(root,path.extname(slug)?slug:slug+'.html');
    if(!f.startsWith(root+path.sep)||!fs.existsSync(f))return r.fulfill({status:404,body:'fixture missing'});
    const type={'.html':'text/html','.css':'text/css','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.svg':'image/svg+xml'}[path.extname(f)]||'text/plain';
    return r.fulfill({body:fs.readFileSync(f),contentType:type});
  });
  await p.goto('https://agiscorecard.com'+url);
  await p.waitForFunction(()=>document.querySelector('.focus-intro'));
  assert.equal(await p.locator('h1').count(),1);
  assert.equal(await p.locator('.home-topics a').count(),6);
  assert.equal(await p.locator('.home-latest-card').count(),4);
  assert.equal(await p.locator('#home-feature iframe').count(),0);
  assert.equal(await p.locator('.agi-primary-nav a[aria-current=page]').count(),1);
  await p.waitForFunction(()=>/^\d+$/.test(document.getElementById('cd-days')?.textContent||''));
  assert.equal(await p.locator('#milestones').count(),1,'one countdown, in the hero');
  assert.equal(await p.locator('.focus-intro #milestones').count(),1);
  assert.equal(await p.locator('#vote').count(),1);
  assert.equal(await p.locator('#milestones + #vote').count(),1,'poll follows the countdown directly');
  const clockBox=await p.locator('.focus-clock').boundingBox();
  assert.ok(clockBox.y+clockBox.height<640,'clock digits visible without scrolling on a short phone');
  assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'no horizontal overflow');
  return {ctx,p,crowdRequests:()=>crowdRequests};
}
const events=p=>p.evaluate(()=>Array.from(window.dataLayer||[]).filter(x=>x[0]==='event').map(x=>({name:x[1],params:x[2]})));
const count=async(p,n)=>(await events(p)).filter(x=>x.name===n).length;
async function assess(p){await p.locator('#gg-start').click();await p.locator('.grade-row').first().waitFor();for(let i=0;i<8;i++)await p.locator('.grade-row').nth(i).getByRole('button',{name:/^(Delivered|已兑现)$/}).click();}
try{
  for(const lang of ['en','zh']){
    const {ctx,p}=await fixture(lang==='en'?'/scorecard':'/zh/scorecard');
    const errors=[];p.on('pageerror',e=>errors.push(e.message));
    await p.screenshot({path:'/tmp/agi-focus-'+lang+'-mobile.png',fullPage:false});
    await assess(p);assert.equal(await p.locator('#gg-score').textContent(),'100');
    assert.equal(await count(p,'task_start'),1);assert.equal(await count(p,'task_complete'),1);
    await p.locator('.grade-row').first().getByRole('button',{name:/^(Failed|落空)$/}).click();
    assert.equal(await p.locator('#gg-score').textContent(),'87.5');assert.equal(await count(p,'task_complete'),1);
    await p.locator('#gg-copy').click();assert.equal(await count(p,'result_copy'),1);
    assert.match(await p.evaluate(()=>window.__copied),/87\.5.*100/);assert.match(await p.evaluate(()=>window.__copied),/utm_source=reader_share/);
    for(const e of (await events(p)).filter(x=>focused.has(x.name)))assert.deepEqual(Object.keys(e.params).sort(),['label','location']);
    for(const href of await p.locator('.grade-evidence').evaluateAll(as=>as.map(a=>a.getAttribute('href'))))assert.ok(fs.existsSync(path.join(root,href+'.html')),href+' exists');
    await p.locator('#gg-reset').click();assert.ok(await p.locator('#gg-result').isHidden());
    for(let i=0;i<8;i++)await p.locator('.grade-row').nth(i).getByRole('button',{name:/^(Unresolved|未决)$/}).click();
    assert.equal(await p.locator('#gg-score').textContent(),'50');assert.equal(await count(p,'task_complete'),2);
    await p.setViewportSize({width:1365,height:950});await p.evaluate(()=>{document.documentElement.style.scrollBehavior='auto';scrollTo({top:0,behavior:'instant'});});await p.screenshot({path:'/tmp/agi-focus-'+lang+'-desktop.png',fullPage:false});
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));assert.deepEqual(errors,[]);await ctx.close();
  }
  for(const options of [{url:'/scorecard?ci=1'},{url:'/scorecard?__qa=1'},{url:'/scorecard',privacy:true}]){
    const {ctx,p}=await fixture(options.url,options);await assess(p);await p.locator('#gg-copy').click();assert.equal((await events(p)).filter(x=>focused.has(x.name)).length,0);await ctx.close();
  }
  {const {ctx,p}=await fixture('/scorecard',{failData:true,copyFail:true});await p.locator('#gg-start').click();await p.getByRole('button',{name:'Retry loading'}).waitFor();assert.equal(await count(p,'task_start'),0);await assess(p);await p.locator('#gg-copy').click();assert.ok(await p.locator('#gg-copy-fallback').isVisible());assert.equal(await count(p,'result_copy'),0);await ctx.close();}
  for(const [route,timezoneId] of [['/scorecard','America/Los_Angeles'],['/zh/scorecard','Asia/Shanghai']]){
    const {ctx,p}=await fixture(route,{width:360,now:'2026-12-31T23:59:55Z',timezoneId});
    assert.equal(await p.locator('#cd-sec').textContent(),'05');
    await p.clock.runFor(1000);assert.equal(await p.locator('#cd-sec').textContent(),'04');
    await p.locator('#cd-pause').click();await p.clock.runFor(2000);assert.equal(await p.locator('#cd-sec').textContent(),'04','pause freezes the display');
    await p.locator('#cd-pause').click();assert.equal(await p.locator('#cd-sec').textContent(),'02','resume catches up to wall time');
    await p.clock.runFor(5000);assert.equal(await p.locator('#cd-sec').textContent(),'00');assert.equal(await p.locator('#cd-days').textContent(),'0');
    assert.match(await p.locator('.focus-clock-date').textContent(),/opened|已开启/);assert.ok(await p.locator('#cd-pause').isHidden());
    await p.clock.fastForward(86400000);assert.equal(await p.locator('#cd-days').textContent(),'0','expired clock never resets to a new deadline');
    await ctx.close();
  }
  for(const route of ['/scorecard','/zh/scorecard']){
    const {ctx,p,crowdRequests}=await fixture(route);
    assert.equal(crowdRequests(),0,'no crowd priming before a choice');
    await p.locator('[data-vote="true-believer"]').click();
    await p.waitForFunction(()=>document.querySelectorAll('.focus-vote-bar').length===5);
    assert.equal(await count(p,'vote_cast'),1);assert.match(await p.locator('#vote-crowd').textContent(),/30/);
    assert.equal(await p.locator('.focus-vote-bar').nth(1).locator('span').last().textContent(),'10 (33%)','never fabricate an extra answer');
    await p.locator('[data-vote="true-believer"]').click();assert.equal(await count(p,'vote_cast'),1);assert.equal(crowdRequests(),1);
    await p.locator('#vote-copy').click();assert.match(await p.evaluate(()=>window.__copied),/2027.*\nhttps:\/\/agiscorecard.com\/.*#vote/s);
    await p.locator('#vote-lock').click();assert.match(await p.locator('#vote-saved').textContent(),/2027/);
    await p.reload();await p.locator('#vote-saved').waitFor();assert.equal(await count(p,'vote_cast'),0,'restoring saved choice is not a vote');
    await ctx.close();
  }
  for(const options of [{url:'/scorecard?ci=1'},{url:'/scorecard?__qa=1'},{url:'/zh/scorecard',privacy:true}]){
    const {ctx,p}=await fixture(options.url,options);await p.locator('[data-vote="realist"]').click();await p.waitForFunction(()=>document.querySelectorAll('.focus-vote-bar').length===5);assert.equal(await count(p,'vote_cast'),0);assert.equal(await count(p,'crowd_view'),0);await ctx.close();
  }
  {const {ctx,p}=await fixture('/zh/scorecard',{crowdFail:true,copyFail:true});await p.locator('[data-vote="skeptic"]').click();await p.getByText('暂时无法读取历史统计；你的选择仍可查看和分享。').waitFor();await p.locator('#vote-copy').click();assert.ok(await p.locator('#vote-copy-fallback').isVisible());assert.equal(await p.locator('.focus-vote-bar').count(),0);await ctx.close();}
  // Verify the clean Verified AI Agent Use-Case Directory on /, /cn, /ja/ at mobile 360px and desktop 1365px
  for(const route of ['/','/cn','/ja/']){
    const ctx=await browser.newContext({viewport:{width:360,height:800}}),p=await ctx.newPage();
    const errs=[];p.on('pageerror',e=>errs.push(e.message));
    await p.route('**/*',async r=>{
      const u=new URL(r.request().url());if(u.origin!=='https://agiscorecard.com')return r.abort();
      let slug=u.pathname==='/'?'/index.html':(u.pathname.endsWith('/')?u.pathname+'index.html':u.pathname);
      let f=path.join(root,path.extname(slug)?slug:slug+'.html');
      if(!f.startsWith(root+path.sep)||!fs.existsSync(f))return r.fulfill({status:404,body:'missing'});
      const type={'.html':'text/html','.css':'text/css','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json'}[path.extname(f)]||'text/plain';
      return r.fulfill({body:fs.readFileSync(f),contentType:type});
    });
    await p.goto('https://agiscorecard.com'+route+'?__qa=1');
    assert.equal(await p.locator('h1').count(),1,route+' single h1');
    assert.ok((await p.locator('[data-uc-card]').count())>=40,route+' >=40 verified cards');
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),route+' zero 360px overflow');
    await p.locator('[data-filter-cat="software-devops"]').click();
    assert.equal(await p.locator('[data-uc-card]:not([hidden])').count(),5,route+' category filter works');
    await p.setViewportSize({width:1365,height:900});
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),route+' zero desktop overflow');
    assert.deepEqual(errs,[],route+' zero page errors');
    await ctx.close();
  }
  console.log('Home focus + Use-Cases directory: EN/ZH scorecard countdown/poll/assessment AND clean EN/ZH/JA use-case homepages passed.');
}finally{await browser.close();}
