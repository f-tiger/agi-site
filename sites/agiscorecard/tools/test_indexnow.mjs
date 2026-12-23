import test from 'node:test';import assert from 'node:assert/strict';
import {ORIGIN,canonical,sitemapUrls,selectUrls,checkPage,submit,resolveBaseCommit} from './indexnow.mjs';
const urls=['/', '/cn','/progress-index'].map(p=>ORIGIN+p);
test('only source HTML changes, new sitemap URLs and evidence dependencies are candidates',()=>{
 const html=()=>`<link href='${urls[1]}' rel='canonical'>`;assert.equal(canonical(html()),urls[1]);
 assert.deepEqual(selectUrls({current:urls,previous:urls,changed:['sites/agiscorecard/home-focus/focus.css','sites/agiscorecard/tools/analytics-worker/index.js'],html}),{updated:[],removed:[]});
 assert.deepEqual(selectUrls({current:urls,previous:[urls[0],urls[1]],changed:['sites/agiscorecard/cn.html'],html}).updated,[urls[1],urls[2]]);
 assert.deepEqual(selectUrls({current:urls,previous:urls,changed:['sites/agiscorecard/data.json'],html}).updated,[...urls].sort());
});
test('reject sitemap pollution, redirects, wrong canonicals and noindex',()=>{
 assert.deepEqual(sitemapUrls(`<urlset><url><loc>${urls[0]}</loc></url></urlset>`),[urls[0]]);
 for(const u of ['https://other.test/','https://agiscorecard.com/?ref=x'])assert.throws(()=>sitemapUrls(`<urlset><loc>${u}</loc></urlset>`));
 const r={status:200,url:urls[0],headers:new Headers()},html=`<link rel="canonical" href="${urls[0]}">`;checkPage(urls[0],r,html);
 for(const mutation of [{...r,status:302},{...r,url:urls[1]},{...r,headers:new Headers({'x-robots-tag':'noindex'})}])assert.throws(()=>checkPage(urls[0],mutation,html));
 assert.throws(()=>checkPage(urls[0],r,html+`<meta content='noindex, follow' name='robots'>`));
});
test('verify key, distinguish 200/202, fail on rejection and skip unchanged submissions',async()=>{
 let calls=0;assert.equal((await submit({urls:[],fetcher:()=>{throw Error('must not fetch');}})).submitted,0);
 for(const status of [200,202,403,429]){
  const fetcher=async(url,options)=>{calls++;if(!options.method)return new Response('test-key');assert.equal(JSON.parse(options.body).urlList.length,1);return new Response(null,{status});};
  if(status<300){const r=await submit({urls:[urls[0]],key:'test-key',fetcher});assert.equal(r.indexing,'unknown');assert.equal(r.outcome,status===200?'received':'received_key_validation_pending');}
  else await assert.rejects(submit({urls:[urls[0]],key:'test-key',fetcher}),/cursor unchanged/);
 }
 assert.equal(calls,8);await assert.rejects(submit({urls:[urls[0]],key:'test-key',fetcher:async()=>new Response('wrong')}),/key could not/);
});
test('resolveBaseCommit keeps reachable ancestor and falls back to HEAD~1 when baseCommit is orphan',()=>{
 const head='aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';
 const prev='bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb';
 const validBase='cccccccccccccccccccccccccccccccccccccccc';
 const ok=resolveBaseCommit(validBase,head,(...a)=>a[0]==='rev-parse'?prev:'');
 assert.deepEqual(ok,{baseCommit:validBase,fallback:false,requestedBase:validBase});
 const orphan=resolveBaseCommit('deadbeefdeadbeefdeadbeefdeadbeefdeadbeef',head,(...a)=>{
  if(a[0]==='cat-file')throw Error('missing');
  if(a[0]==='rev-parse'&&a[1]==='HEAD~1')return prev;
  return '';
 });
 assert.equal(orphan.baseCommit,prev);assert.equal(orphan.fallback,true);assert.equal(orphan.reason,'orphan_or_unreachable_base');
 const shallowSingle=resolveBaseCommit('deadbeefdeadbeef',head,()=>{throw Error('no parent');});
 assert.equal(shallowSingle.baseCommit,head);assert.equal(shallowSingle.fallback,true);
});

import {markdownCanonical} from './analytics-worker/index.js';
test('Markdown canonical maps to HTML and preserves installable skill semantics',()=>{
 assert.equal(markdownCanonical('/index.md'),'/');assert.equal(markdownCanonical('/cn.md'),'/cn');assert.equal(markdownCanonical('/zh/progress-index.md'),'/zh/progress-index');assert.equal(markdownCanonical('/skill.md'),null);
});

import worker from './analytics-worker/index.js';
test('actual mirror response carries canonical and noindex headers',async()=>{
 const env={ASSETS:{fetch:async()=>new Response('# Evidence',{headers:{'content-type':'text/markdown'}})}};
 for(const [path,expected] of [['/index.md','/'],['/cn.md','/cn'],['/skill.md',null]]){
  const r=await worker.fetch(new Request('https://agiscorecard.com'+path+'?ci=1'),env,{waitUntil(){}});
  assert.equal(r.headers.get('x-robots-tag'),'noindex');assert.equal(r.headers.get('link'),expected?'<https://agiscorecard.com'+expected+'>; rel="canonical"':null);assert.equal(await r.text(),'# Evidence');
 }
});

test('generated homepage source updates enter only the existing canonical homepage queue',()=>{
 const urls=[ORIGIN+'/',ORIGIN+'/cn',ORIGIN+'/invest'];
 for(const file of ['home-focus/rotation.mjs','home-focus/media.mjs','foresight-assets/home.mjs','foresight-assets/discovery.json']){
  const result=selectUrls({current:urls,previous:urls,changed:['sites/agiscorecard/'+file],html:()=>null});
  assert.deepEqual(result.updated,[ORIGIN+'/',ORIGIN+'/cn']);assert.deepEqual(result.removed,[]);
 }
});

test('pure fleet-analytics ?v=<hash> HTML churn is skipped by IndexNow while real content edits still submit',()=>{
 const pageUrl=ORIGIN+'/progress-index';
 const prev=`<link rel="canonical" href="${pageUrl}"><h1>AGI</h1><link rel="stylesheet" href="/analytics-assets/consent.css?v=9fff07b5cc70"><script type="module" src="/analytics-assets/consent.mjs?v=9fff07b5cc70"></script>`;
 const onlyHashBump=`<link rel="canonical" href="${pageUrl}"><h1>AGI</h1><link rel="stylesheet" href="/analytics-assets/consent.css?v=8f23635de1cb"><script type="module" src="/analytics-assets/consent.mjs?v=8f23635de1cb"></script>`;
 const realEdit=`<link rel="canonical" href="${pageUrl}"><h1>AGI 2026 Q4</h1><link rel="stylesheet" href="/analytics-assets/consent.css?v=8f23635de1cb"><script type="module" src="/analytics-assets/consent.mjs?v=8f23635de1cb"></script>`;
 assert.deepEqual(
  selectUrls({current:[pageUrl],previous:[pageUrl],changed:['sites/agiscorecard/progress-index.html'],html:()=>onlyHashBump,previousHtml:()=>prev}),
  {updated:[],removed:[]}
 );
 assert.deepEqual(
  selectUrls({current:[pageUrl],previous:[pageUrl],changed:['sites/agiscorecard/progress-index.html'],html:()=>realEdit,previousHtml:()=>prev}),
  {updated:[pageUrl],removed:[]}
 );
});
