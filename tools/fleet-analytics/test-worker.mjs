import test from 'node:test';import assert from 'node:assert/strict';
import worker from '../../sites/agiscorecard/tools/analytics-worker/index.js';
test('internal analytics frame produces no extra D1 pageview or legacy script injection',async()=>{
 let writes=0;
 const env={ASSETS:{fetch:async()=>new Response('<html><body>frame</body></html>',{headers:{'content-type':'text/html'}})},EVENTS:{prepare:()=>{writes++;throw Error('unexpected D1 write');}}};
 const r=await worker.fetch(new Request('https://agiscorecard.com/analytics-assets/frame.html?v=test'),env,{waitUntil(){}});
 assert.equal(await r.text(),'<html><body>frame</body></html>');assert.equal(writes,0);
});

for (const site of ['goldrush','gridlings','buysomething','gamesledger','after35','learn','fanzha','firstjob','codeword','powerbill','getecoback/src','localebatch/src']) {
 test(site+': analytics frame bypasses first-party writes and unrelated HTML injection',async()=>{
  const {default:worker}=await import('../../sites/'+site+'/worker.'+(site==='localebatch/src'?'mjs':'js'));
  let writes=0;
  const db={prepare(){writes++;throw Error('Unexpected analytics-asset write');}};
  const env={ASSETS:{fetch:async()=>new Response('<html><body>empty</body></html>',{headers:{'content-type':'text/html'}})},EVENTS:db,EV:db,DB:db};
  const response=await worker.fetch(new Request('https://agiscorecard.com/analytics-assets/frame.html'),env,{waitUntil(){}});
  assert.equal(await response.text(),'<html><body>empty</body></html>');assert.equal(writes,0);
  assert.match(response.headers.get('cache-control'),/no-transform/);
 });
}

for(const site of ['baipiaoji','thedollscout'])test(site+': Pages clean frame alias receives isolation headers without crawler writes',async()=>{
 const {onRequest}=await import('../../sites/'+site+'/functions/_middleware.js');
 for(const path of ['frame','frame.html']){
  const response=await onRequest({request:new Request('https://'+site+'.com/analytics-assets/'+path),next:async()=>new Response('frame'),env:{},waitUntil(){throw Error('Unexpected analytics asset count');}});
  assert.equal(await response.text(),'frame');assert.match(response.headers.get('cache-control'),/no-transform/);assert.match(response.headers.get('content-security-policy'),/frame-ancestors 'self'/);
 }
});

// Analytics Shield (2026-12-04): scanner paths are answered before assets, D1,
// route handlers or account lookups, with one constant cacheable 404.
const scannerSites=[
 ['agiscorecard','../../sites/agiscorecard/tools/analytics-worker/index.js','https://agiscorecard.com'],
 ['buysomething','../../sites/buysomething/worker.js','https://source.agiscorecard.com'],
 ['getecoback','../../sites/getecoback/src/cached-worker.mjs','https://getecoback.com']
];
// web3-studio needs its generated release module; its own test/worker.test.mjs covers it.
for(const [site,module,origin] of scannerSites)test(site+': scanner paths short-circuit without assets or first-party writes',async()=>{
 const {default:worker}=await import(module);
 let touched=0;
 const db={prepare(){touched++;throw Error('Unexpected scanner write');}};
 const env={ASSETS:{fetch:async()=>{touched++;return new Response('asset');}},EVENTS:db,EV:db,DB:db};
 for(const path of ['/.env','/wp-login.php','/.git/config','/xmlrpc.php','/phpmyadmin/','/cgi-bin/luci']){
  const r=await worker.fetch(new Request(origin+path),env,{waitUntil(){touched++;}});
  assert.equal(r.status,404,site+path);assert.equal(r.headers.get('x-fleet-analytics-shield'),'scanner');
  assert.match(r.headers.get('cache-control'),/max-age=86400/);
 }
 assert.equal(touched,0);
});
test('baipiaoji: Pages middleware answers scanner paths before ctx.next()',async()=>{
 const {onRequest}=await import('../../sites/baipiaoji/functions/_middleware.js');
 const r=await onRequest({request:new Request('https://baipiaoji.com/wp-login.php'),next:async()=>{throw Error('Unexpected asset read');},env:{},waitUntil(){throw Error('Unexpected write');}});
 assert.equal(r.status,404);assert.equal(r.headers.get('x-fleet-analytics-shield'),'scanner');
});
test('Shielded HTML: probe requests receive a marked loader on Pages and Workers',async()=>{
 const html='<!doctype html><html><head><script type="module" src="/analytics-assets/consent.mjs?v=x" data-ga4-id="G-H79D948F4Z" data-ga4-host="baipiaoji.com"></script></head><body></body></html>';
 const {onRequest}=await import('../../sites/baipiaoji/functions/_middleware.js');
 const r=await onRequest({request:new Request('https://baipiaoji.com/github-tools/',{headers:{'X-Agi-Probe':'1','user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/143.0.0.0 Safari/537.36'}}),next:async()=>new Response(html,{headers:{'content-type':'text/html; charset=utf-8'}}),env:{},waitUntil(){}});
 const text=await r.text();
 assert.equal(r.headers.get('x-fleet-analytics-shield'),'probe');assert.equal((text.match(/data-ga4-exclude="probe"/g)||[]).length,1);
 assert.equal((text.match(/src="\/analytics-assets\/consent\.mjs\?v=/g)||[]).length,1);
 const human=await onRequest({request:new Request('https://baipiaoji.com/github-tools/',{headers:{'user-agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/143.0.0.0 Safari/537.36'}}),next:async()=>new Response(html,{headers:{'content-type':'text/html; charset=utf-8'}}),env:{},waitUntil(){}});
 assert.equal(human.headers.get('x-fleet-analytics-shield'),null);assert(!(await human.text()).includes('data-ga4-exclude'));
});
