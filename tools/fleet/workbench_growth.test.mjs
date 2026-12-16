import test from 'node:test';
import assert from 'node:assert/strict';
import {audit,inventory,inspectPage,hreflangTag} from './workbench_growth.mjs';
import {sites} from '../revenue-studio/catalog.mjs';
import {languages,siteLanguages,route} from '../revenue-studio/i18n.mjs';
import {collectorHomeLinks} from '../revenue-studio/collector-discovery.mjs';
const rows=inventory();
function html(r){return `<html lang="${languages[r.lang].tag}"><link rel="canonical" href="${r.url}">${r.archived?'<meta name="robots" content="noindex, nofollow">':''}${siteLanguages[r.site].map(l=>`<link rel="alternate" hreflang="${hreflangTag(r.site,l)}" href="${sites[r.site].origin+route(r.site,l,r.id==='hub'?'':r.id)}">`).join('')}<link rel="alternate" hreflang="x-default" href="${r.url}"><script type="application/ld+json">{"@type":"WebApplication"}</script><body data-product="${r.id==='hub'?'':r.id}"><section id="method"></section><section id="sharing"></section><button id="create-widget"></button></body></html>`;}
async function fixture(url){let text;const row=rows.find(r=>r.url===url);if(row)text=html(row);else if(url===sites.tds.origin+'/'||url===sites.tds.origin+'/de/')text=collectorHomeLinks(url.endsWith('/de/')?'de':'en').map(h=>`<a href="${h}">Task</a>`).join('');else if(url.endsWith('/manifest.json'))text=JSON.stringify({site:Object.keys(sites).find(s=>url.startsWith(sites[s].origin)),wired:[]});else if(url.endsWith('.mjs')||url.includes('/locales/'))text='x'.repeat(150);else if(url.endsWith('/sitemap.xml'))text=rows.filter(r=>!r.archived).map(r=>'<loc>'+r.url+'</loc>').join('');else if(url.includes('?doctor='))text=JSON.stringify({ok:true,selling:true,mode:'live',rails:{wallet:true},web3:{watch_healthy:true},private_field:'NEVER_STORE_THIS'});else if(url.endsWith('.md'))text='Canonical: '+rows.find(r=>r.url.replace(/\.html$/,'')+'.md'===url).url;else if(url.endsWith('.txt'))text='<!doctype html>'+url;else throw Error('unexpected fixture');return {status:200,url,text,headers:{}};}
test('all supported routes pass; no raw payment response or invented metrics',async()=>{const r=await audit({get:fixture});assert.equal(r.ok,true);assert.equal(r.counts.pages,rows.length);assert.equal(r.checkout.ready,true);assert.equal(r.outcomes.paid_buyers,null);assert.ok(!JSON.stringify(r).includes('NEVER_STORE_THIS'));assert.equal(r.marketing.draft_ready,null);});
test('canonical, header noindex, malformed schema and redirects turn report red',async()=>{const row=rows[0];assert.ok(inspectPage(row,html(row),{'x-robots-tag':'noindex'}).includes('indexable'));assert.ok(inspectPage(row,html(row).replace(row.url,'https://example.com')).includes('canonical'));assert.ok(inspectPage(row,html(row).replace('{"@type":"WebApplication"}','not json')).includes('structured_data'));const r=await audit({get:async url=>({...await fixture(url),url:url===row.url?url+'/':url})});assert.equal(r.ok,false);assert.ok(r.pages[0].errors.includes('redirected_canonical'));});
test('network failure is recorded and does not erase other domain results',async()=>{const r=await audit({get:async url=>{if(url.startsWith(sites.bpj.origin))throw Error('private diagnostic');return fixture(url);}});assert.equal(r.ok,false);assert.equal(r.counts.failed,rows.filter(r=>r.site==='bpj').length);assert.equal(r.checkout.ready,null);assert.ok(!JSON.stringify(r).includes('private diagnostic'));});
test('stale campaign readiness is not reused; current blockers preserved',async()=>{const queue={as_of:'2026-09-18',campaigns:[{id:'x',state:'blocked',blockers:['live_checkout_not_ready']}]};let r=await audit({get:fixture,now:'2026-09-19T12:00:00Z',queue});assert.equal(r.marketing.blocked,null);queue.as_of='2026-09-19';r=await audit({get:fixture,now:'2026-09-19T12:00:00Z',queue});assert.equal(r.marketing.blocked[0].reasons[0],'live_checkout_not_ready');assert.equal(r.marketing.sends,0);});

test('missing collector homepage task makes site red without hiding healthy tool pages',async()=>{
 for(const lang of ['en','de'])for(const href of collectorHomeLinks(lang)){
  const target=sites.tds.origin+(lang==='de'?'/de/':'/');
  const r=await audit({get:async url=>{const r=await fixture(url);return url===target?{...r,text:r.text.replace(`href="${href}"`,'href="/wrong"')}:r;}});
  assert.equal(r.ok,false);assert.equal(r.counts.passed,60);
  assert.ok(r.site_checks.find(s=>s.site==='tds').errors.includes('collector_entry:'+href));
 }
});

test('archived winter locales must be noindex and out of the sitemap; published pages need only published hreflang',async()=>{
 const archivedPolicy={eco:['en','it']};
 const archivedRows=inventory(archivedPolicy);
 const archived=archivedRows.filter(r=>r.archived);
 const archivedHtml=Object.fromEntries(archivedRows.map(r=>[r.url,html(r)]));
 const archivedMap=archivedRows.filter(r=>!r.archived).map(r=>'<loc>'+r.url+'</loc>').join('');
 const archivedFixture=async url=>url.endsWith('/sitemap.xml')?{ok:true,status:200,url,text:archivedMap}:archivedHtml[url]?{ok:true,status:200,url,text:archivedHtml[url]}:{ok:false,status:404,url,text:''};
 assert.ok(archived.length>0&&archived.every(r=>r.site==='eco'&&r.lang!=='de'),'explicit archived policy targets eco non-de');
 assert.ok(rows.filter(r=>r.archived).every(r=>r.site==='eco'&&r.lang!=='de'),'current winter policy archives only eco non-de if configured');
 const page=archived[0];
 assert.deepEqual(inspectPage(page,html(page)),[]);
 assert.ok(inspectPage(page,html(page).replace(/<meta name="robots"[^>]*>/,'')).includes('archived_indexable'));
 const de=archivedRows.find(r=>r.site==='eco'&&r.lang==='de'&&r.id===page.id);
 const stripped=html(de).replace(/<link rel="alternate" hreflang="(en|it)"[^>]*>/g,'');
 assert.deepEqual(inspectPage(de,stripped),[]);
 assert.ok(inspectPage(de,html(de).replace(/<link rel="alternate" hreflang="de"[^>]*>/,'')).includes('hreflang:de'));
 const listed=await audit({get:async url=>url.endsWith('/sitemap.xml')?{...await archivedFixture(url),text:archivedRows.map(r=>'<loc>'+r.url+'</loc>').join('')}:archivedFixture(url),archived:archivedPolicy});
 assert.equal(listed.ok,false);assert.ok(listed.pages.find(r=>r.url===page.url).errors.includes('archived_in_sitemap'));
 const strict=await audit({get:archivedFixture,archived:{}});
 assert.equal(strict.ok,false);assert.ok(strict.pages.find(r=>r.url===page.url).errors.includes('indexable'));
});

test('BPJ zh alternates follow the site-wide zh-CN convention',()=>{
 const row=rows.find(r=>r.site==='bpj'&&r.lang==='en');
 assert.ok(html(row).includes('hreflang="zh-CN"'));assert.deepEqual(inspectPage(row,html(row)),[]);
 assert.ok(inspectPage(row,html(row).replace('hreflang="zh-CN"','hreflang="zh-Hans"')).includes('hreflang:zh'));
 const agi=rows.find(r=>r.site==='agi'&&r.lang==='en');assert.ok(html(agi).includes('hreflang="zh-Hans"'));
});
