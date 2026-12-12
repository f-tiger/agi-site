import {checkGenreOutput} from './manju-genre-checks.mjs';
import {workURL,hasWorkPage,validateWorkEvidence} from './manju-work-urls.mjs';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {DatabaseSync} from 'node:sqlite';
import {GENRES,discoveryPaths} from './manju-discovery.mjs';
import {INSIGHTS,validateInsights} from './manju-insights.mjs';
import {MANJU,MANJU_REVISION,manjuEvidenceSummary,DIRECTORY_PAGE_SIZE,directoryPath} from './manju-pages.mjs';
import {importFacts,validateManju} from './manju-catalog.mjs';
import {onRequestPost as inquiry} from '../functions/api/manju-inquiry.js';
import {onRequestPost as hit} from '../functions/api/hit.js';
import {businessEvent} from '../../../tools/fleet-analytics/business.mjs';
import {parseManjuEvent,readManjuSignals,VIDEO_TASK_ACTIONS,MANJU_MEASUREMENT_VERSION} from '../lib/manju.mjs';
const live=process.argv.includes('--live'),base='https://baipiaoji.com',ids=MANJU.items.map(x=>x.id);
assert.equal(new Set(ids).size,ids.length);assert.ok(MANJU.items.length>=300,'Expanded directory must retain at least 300 sourced records');validateManju(MANJU);
const example=MANJU.items.find(x=>x.recordType==='discovery'),fact={title:example.title,source:example.source,sourceTitle:example.evidence.sourceTitle,sourceClaim:example.evidence.sourceClaim,sourceHash:example.evidence.sourceHash,reportedTags:example.evidence.reportedTags,reportedReleaseDate:example.reportedReleaseDate.replace(/^(\d+)-(\d+)-(\d+)$/,'$1年$2月$3日'),checkedAt:example.checkedAt},empty={...MANJU,items:[]};
assert.equal(importFacts([fact,fact],empty).items.length,1);
for(const change of [{sourceTitle:'普通短剧资料'},{source:'https://unknown.example/title'},{sourceHash:''},{reportedTags:['虚构类别']},{reportedReleaseDate:'2030年1月1日'},{title:'桃花簪',sourceTitle:'AI漫剧《桃花簪》-短剧百科'}])assert.equal(importFacts([{...fact,...change}],empty).items.length,0);
const bad=structuredClone(MANJU);bad.items.find(x=>x.recordType==='discovery').destination='https://unverified.example/watch';assert.throws(()=>validateManju(bad));
assert.deepEqual(MANJU.items.filter(x=>x.channel==='culture').map(x=>x.id),['qianqiu','dianji']);
assert.ok(MANJU.items.filter(x=>x.category==='fantasy').length>=2);
assert.ok(MANJU.items.every(x=>MANJU.taxonomy.genres.some(g=>g.id===x.category&&g.label===x.genre)&&x.tags.every(t=>MANJU.taxonomy.tags.includes(t))));
const js=readFileSync(new URL('../assets/manju.js',import.meta.url),'utf8');
for(const x of MANJU.items){assert.match(x.id,/^[a-z0-9-]+$/);assert.ok(x.source&&x.sourceDate&&x.checkedAt&&x.aiEvidence&&x.angle);assert.ok(['collection','intro','search'].includes(x.linkType));assert.equal(x.watched,false);assert.equal(x.sponsored,false);assert.equal(x.affiliate,false);assert.equal(new URL(x.source).protocol,'https:');}
async function get(path){if(!live)return readFileSync(new URL('../dist/'+path,import.meta.url),'utf8');const u=new URL(path.replace(/index\.html$/,'').replace(/\.html$/,''),base+'/');u.searchParams.set('__probe','1');u.searchParams.set('revision',MANJU_REVISION);let r;for(let i=0;i<4;i++){r=await fetch(u,{headers:{'user-agent':'bpj-ci-selfcheck'},signal:AbortSignal.timeout(25000)});if(r.status!==429&&r.status<500)break;if(i<3)await new Promise(w=>setTimeout(w,2500*(i+1)));}assert.equal(r.status,200,path);return r.text();}
let home;for(let attempt=0;attempt<(live?12:1);attempt++){home=await get('manju/index.html');if(home.includes('name="manju-catalog-revision" content="'+MANJU_REVISION+'"'))break;if(live&&attempt<11)await new Promise(r=>setTimeout(r,5000));}assert.ok(home.includes('name="manju-catalog-revision" content="'+MANJU_REVISION+'"'),'Published catalogue revision has not propagated');assert.ok(home.includes('rel="canonical" href="'+base+'/manju/"'));assert.ok(home.includes('CollectionPage'));assert.ok(home.includes('data-channel-choice="culture"'));assert.ok(home.includes('data-genre-choice="suspense"'));assert.ok(home.includes('data-tag-choice="种田"'));assert.ok(home.includes('mj-platform'));assert.ok(!home.includes('<video')&&!home.includes('<iframe'));assert.equal((home.match(/data-item=/g)||[]).length,DIRECTORY_PAGE_SIZE);assert.ok(home.includes('mj-pagination'));assert.ok(js.includes('workMap'));assert.ok(home.includes('data-mj-thumbnail'));assert.ok(home.includes('data-browse="hot-ai"'));assert.ok(!home.includes('data-hot-cohort'));assert.equal((home.match(/class="mj-grid"/g)||[]).length,1);assert.equal((home.match(/<h1[ >]/g)||[]).length,1);
const homeSchemas=[...home.matchAll(/<script type="application\/ld\+json">(.*?)<\/script>/gs)].map(x=>JSON.parse(x[1]));const collection=homeSchemas.find(s=>s['@type']==='CollectionPage');assert.equal(collection.mainEntity.numberOfItems,DIRECTORY_PAGE_SIZE);assert.equal(collection.dateModified,[MANJU.updatedAt,INSIGHTS.reviewedAt].sort().at(-1));assert.ok(home.includes('<h1>AI 漫剧与短剧推荐</h1>'));assert.ok(home.includes('href="/manju/catalog.md"'));assert.ok((await get('llms.txt')).includes(manjuEvidenceSummary()));
// Every record remains reachable without JavaScript, exactly once, through
// ordinary pagination links. Schema describes only the visible page slice.
const directoryPages=[home],directoryIds=[],directoryCount=Math.ceil(ids.length/DIRECTORY_PAGE_SIZE),sitemap=await get('sitemap.xml');
for(let n=1;n<=directoryCount;n++){
  const path=directoryPath(n),html=n===1?home:await get('manju/'+path+'.html');if(n>1)directoryPages.push(html);
  const onPage=[...html.matchAll(/data-item="([^"]+)"/g)].map(m=>m[1]);directoryIds.push(...onPage);
  assert.ok(onPage.length>0&&onPage.length<=DIRECTORY_PAGE_SIZE);
  const schema=[...html.matchAll(/<script type="application\/ld\+json">(.*?)<\/script>/gs)].map(m=>JSON.parse(m[1])).find(x=>x['@type']==='CollectionPage');
  assert.equal(schema.mainEntity.numberOfItems,onPage.length);
  assert.deepEqual(schema.mainEntity.itemListElement.map(x=>x.name),onPage.map(id=>MANJU.items.find(x=>x.id===id).title));
  assert.ok(html.includes('rel="canonical" href="'+base+'/manju/'+path+'"'));
  assert.ok(sitemap.includes('<loc>'+base+'/manju/'+path+'</loc>'));
  if(n<directoryCount)assert.ok(html.includes('rel="next" href="'+base+'/manju/'+directoryPath(n+1)+'"'));
  if(n>1)assert.ok(html.includes('rel="prev" href="'+base+'/manju/'+directoryPath(n-1)+'"'));
  assert.ok(Buffer.byteLength(html)<250000,'Directory page must not re-embed the full catalogue');
}
assert.deepEqual([...directoryIds].sort(),[...ids].sort(),'No missing or duplicate crawlable records');
const directoryHTML=directoryPages.join(''),directoryIndex=JSON.parse((await get('manju/directory.js')).replace(/^globalThis.ManjuWorks=/,'').replace(/;$/,''));
assert.deepEqual(directoryIndex.map(x=>x.id),directoryIds,'Interactive index follows crawlable catalogue order');
for(const x of directoryIndex)assert.ok(directoryPages[x.directoryPage-1].includes('id="work-'+x.id+'"'),'Search result has a real static page');
assert.ok(!(await get('manju/guide.md')).includes('undefined'),'Source dates must exist in machine-readable guides');
for(const x of MANJU.items.filter(x=>x.recordType!=='discovery')){const h=await get('manju/'+x.id+'.html');assert.ok(h.includes(x.title));assert.ok(h.includes(x.sourceDate));assert.ok(h.includes('CreativeWork'));assert.ok(h.includes('BreadcrumbList'));assert.ok(h.includes(x.destination.replaceAll('&','&amp;')));assert.ok(h.includes('没有独立审计'));}
assert.equal(JSON.parse(await get('manju/catalog.json')).items.length,ids.length);assert.ok((await get('manju/feed.xml')).includes('不是剧集追更'));assert.ok((await get('index.html')).includes('/manju/'));assert.ok(JSON.parse(await get('search-index.json')).some(x=>x.u===base+'/manju/beipai'));assert.ok((await get('llms.txt')).includes('/manju/catalog.json'));assert.ok((await get('sitemap.xml')).includes(base+'/manju/'));
for(const action of ['official_open','platform_search','intro_open','share_native','share_copy','view','open','save','inquiry_ok','search_start','search_submit','search_results','search_empty','suggest_view','suggest_select','recommend_select','discover_start','discover_found','discover_empty','discover_error','discover_limited','discover_cached']){assert.ok(parseManjuEvent('/manju/'+action+'/catalog',ids));assert.ok(businessEvent('baipiaoji.com','/manju/',{name:'manju_'+action}));}
assert.equal(parseManjuEvent('/manju/open/private@email.test',ids),false);assert.equal(businessEvent('baipiaoji.com','/account',{name:'manju_open'}),null);assert.equal(businessEvent('baipiaoji.com','/manju/',{name:'manju_open',email:'sensitive'}),null);
// Report units/windows stay independent; enrichment cannot invent a work identity.
assert.equal(validateInsights(INSIGHTS,MANJU),true);
for(const mutate of [d=>d.cohorts[1].unit='次',d=>d.reports[0].periodEnd='2099-01-01',d=>d.cohorts[0].records[0].value=-1,d=>d.previews[0].mode='embed',d=>d.previews[0].url='https://example.test/fake',d=>d.plots[0].id='missing']){const d=structuredClone(INSIGHTS);mutate(d);assert.throws(()=>validateInsights(d,MANJU));}
for(const route of ['rankings','topics','previews',...INSIGHTS.topics.map(t=>'topic-'+t.id)]){const h=await get('manju/'+route+'.html');assert.ok(h.includes('<link rel="canonical" href="'+base+'/manju/'+route+'">'));assert.ok(!/<(?:video|iframe)\b/i.test(h.replace(/<iframe[^>]*analytics[^>]*>/g,'')));}
const insightData=JSON.parse(await get('manju/insights.json'));assert.equal(insightData.cohorts[0].records[0].value,2579000000);assert.equal(insightData.cohorts[1].metric,'peak_heat');assert.equal(insightData.plots.length,20);assert.equal(insightData.previews.length,4);
const ranking=await get('manju/rankings.html');assert.ok(ranking.includes('不是播放量'));assert.ok(ranking.includes('2026-08-31'));assert.ok(ranking.includes('不是实时全网排名')||ranking.includes('历史快照'));
// Official current snapshots must not masquerade as September or monthly play totals.
const snapshots=INSIGHTS.cohorts.filter(c=>c.metric==='snapshot_heat');assert.equal(snapshots.length,2);assert.equal(snapshots.reduce((n,c)=>n+c.records.length,0),200);
assert.ok(ranking.includes('9 月：尚未核实'));assert.ok(ranking.includes(INSIGHTS.reviewedAt));assert.ok(ranking.includes('官方详情'));
for(const c of snapshots){const report=INSIGHTS.reports.find(r=>r.id===c.reportId);assert.equal(report.observedAt,c.id.slice(-10));assert.equal(c.records.length,100);assert.equal(new Set(c.records.map(r=>r.url)).size,100);assert.ok(ranking.includes(report.url));}
assert.ok(snapshots.every(c=>c.records.every(r=>r.value===Number.parseFloat(r.displayValue)*10000)),'Displayed source heat must convert without title digits');
for(const id of ['urban','mountain','child','cultivation'])assert.ok(INSIGHTS.topics.find(t=>t.id===id)?.sample,'Missing dated topic evidence: '+id);
for(const mutate of [d=>d.cohorts[2].metric='play_increment',d=>d.cohorts[2].records[0].url='https://example.com/fake',d=>d.cohorts[2].records[0].displayValue='1万',d=>d.reports[1].observedAt='2026-09-30',d=>d.reports[1].url='https://example.com/rank/hot-ai-drama',d=>d.topics.find(t=>t.id==='cultivation'&&t.sample).sample.count=99,d=>d.cohorts[2].records[0].title='桃花簪']){const copy=structuredClone(INSIGHTS);mutate(copy);assert.throws(()=>validateInsights(copy,MANJU));}
const markdown=await get('manju/insights.md');for(const r of INSIGHTS.reports)assert.ok(markdown.includes(r.url));assert.ok(markdown.includes('9 月覆盖'));
for(const action of ['preview_open','rank_sort','topic_complete','topic_empty','topic_export']){assert.ok(parseManjuEvent('/manju/'+action+'/catalog',ids));assert.ok(businessEvent('baipiaoji.com','/manju/topics',{name:'manju_'+action}));assert.equal(businessEvent('baipiaoji.com','/manju/topics',{name:'manju_'+action,input:'private'}),null);}
for(const c of snapshots){assert.ok(c.records.every(r=>r.thumbnail&&r.thumbnail.source.startsWith('https://hongguoduanju.com/rank/')));for(const r of [...c.records].sort((a,b)=>b.value-a.value).slice(0,12))assert.ok(directoryHTML.includes(r.thumbnail.url.replaceAll('&','&amp;')));}
for(const change of [t=>t.url='https://attacker.example/a.png',t=>t.url='http://p3-novel.byteimg.com/novel-pic/a.image',t=>t.source='https://unknown.example/rank',t=>t.url+='?token=secret']){const copy=structuredClone(INSIGHTS);change(copy.cohorts.find(c=>c.metric==='snapshot_heat').records[0].thumbnail);assert.throws(()=>validateInsights(copy,MANJU));}
// Crawlable genre pages must expose real catalogue records, evidence and conversion paths.
for(const g of GENRES){const h=await get('manju/genre-'+g.id+'.html'),rows=MANJU.items.filter(x=>x.category===g.id);assert.ok(rows.length>=10);assert.ok(h.includes('rel="canonical" href="'+base+'/manju/genre-'+g.id+'"'));assert.ok(h.includes('CollectionPage'));assert.ok(h.includes('ItemList'));assert.ok(h.includes('不是热度排名'));for(const x of rows){assert.ok(h.includes(x.title.replaceAll('&','&amp;')));assert.ok(h.includes(x.source.replaceAll('&','&amp;')));}assert.ok((await get('manju/genre-'+g.id+'.md')).includes(g.angle));assert.ok(home.includes('/manju/genre-'+g.id));assert.ok((await get('sitemap.xml')).includes(base+'/manju/genre-'+g.id));}
await checkGenreOutput({get,catalog:MANJU,genres:GENRES});
const guide=await get('manju/guide.html');assert.ok(guide.includes('FAQPage'));assert.ok(guide.includes('红果热度能当播放量吗'));assert.ok(guide.includes('/manju/topics'));assert.ok(guide.includes('/manju/insights.json'));
const index=JSON.parse(await get('search-index.json'));for(const path of discoveryPaths())assert.ok(index.some(r=>r.u===base+'/manju/'+path));
validateWorkEvidence(MANJU);
const promoted=MANJU.items.filter(x=>x.recordType==='discovery'&&x.searchEvidence?.length);assert.ok(promoted.length>=40);
const workSitemap=await get('sitemap.xml');
// Independent gate oracle: an official row cites its exact source identity. A
// historical name alone cannot add a second, same-named retained ID to the board.
// Deliberately do not reuse the renderer's resolver to generate expectations.
function expectedCitedIDs(items,cohorts){
 const norm=s=>s.normalize('NFKC').replace(/[\s\p{P}\p{S}]/gu,'').toLowerCase(),rows=cohorts.flatMap(c=>c.records),current=cohorts.filter(c=>c.metric==='snapshot_heat').flatMap(c=>c.records),cited=new Set();
 for(const item of items){
  const official=item.evidence?.sourceKind==='hongguo-ranking',title=norm(item.title),names=items.filter(x=>norm(x.title)===title),namedRows=current.filter(r=>norm(r.title)===title);
  const exactURL=official&&item.destination==='https://hongguoduanju.com/detail?series_id='+item.id.slice(3);
  if(exactURL&&rows.some(r=>r.url===item.destination)){cited.add(item.id);continue;}
  if(names.length!==1)continue;
  const targets=new Set([...namedRows.map(r=>r.url),...(official?[item.destination]:(item.searchEvidence||[]).map(e=>e.url))]);
  if(targets.size>1)continue;
  if(!official&&namedRows.length&&namedRows.every(r=>/^https:\/\/hongguoduanju\.com\/detail\?series_id=\d+$/.test(r.url))){cited.add(item.id);continue;}
  if(rows.some(r=>!r.url&&norm(r.title)===title))cited.add(item.id);
 }
 return cited;
}
{
 const old={id:'hg-101',title:'合成同名来源',destination:'https://hongguoduanju.com/detail?series_id=101',evidence:{sourceKind:'hongguo-ranking'}},active={...old,id:'hg-102',destination:'https://hongguoduanju.com/detail?series_id=102'},snapshot={metric:'snapshot_heat',records:[{title:active.title,url:active.destination}]},history={metric:'peak_heat',records:[{title:old.title}]};
 assert.deepEqual([...expectedCitedIDs([old,active],[snapshot,history])],[active.id],'A retained same-title ID must not inherit the current row or ambiguous history');
 assert.deepEqual([...expectedCitedIDs([old,active],[{...snapshot,records:[{title:'合成更名',url:active.destination}]}])],[active.id],'Current source identity survives renaming');
 assert.deepEqual([...expectedCitedIDs([old],[history])],[old.id],'Unambiguous historical title remains eligible');
 const directory={id:'mj-test',title:old.title,searchEvidence:[{url:old.destination}]};
 assert.deepEqual([...expectedCitedIDs([directory],[snapshot,history])],[],'Conflicting current and retained nonofficial targets must not acquire a cited identity');
}
const rankedIDs=expectedCitedIDs(MANJU.items,INSIGHTS.cohorts);
for(const x of MANJU.items.filter(x=>hasWorkPage(x)&&rankedIDs.has(x.id)))assert.ok(ranking.includes('href="'+workURL(x)+'"'),'Ranked work must link to its evidence page: '+x.id);
for(const x of (live?[promoted[0],promoted.at(-1)]:promoted)){const url=workURL(x),h=await get('manju/'+x.id+'.html'),md=await get('manju/'+x.id+'.md'),json=JSON.parse(await get('manju/'+x.id+'.json'));assert.ok(h.includes('rel="canonical" href="'+url+'"'));assert.equal((h.match(/<h1[ >]/g)||[]).length,1);assert.ok(h.includes('href="'+url+'.md"'));assert.ok(h.includes('FAQPage'));assert.ok(!h.includes('VideoObject')&&!h.includes('AggregateRating'));assert.ok(h.includes('热度不是播放量'));assert.equal(json.url,url);assert.ok(Buffer.byteLength(h)<80000,'Work page must not embed full catalogue');assert.ok(h.includes(json.answer.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')));assert.ok(md.includes(json.answer));assert.equal(json.observations.length,x.searchEvidence.length);for(const e of x.searchEvidence){assert.ok(h.includes(e.url));assert.ok(md.includes(e.source));assert.ok(md.includes(e.observedAt));}assert.ok(directoryHTML.includes('href="'+url+'"'));if(rankedIDs.has(x.id))assert.ok(ranking.includes('href="'+url+'"'),'Ranked work link missing: '+x.id);else {assert.ok(!ranking.includes('href="'+url+'"'),'Discovery-only identity must not acquire a ranked link: '+x.id);assert.ok(!ranking.includes('data-depth-work="'+x.id+'"'),'Discovery-only identity must not acquire a ranked depth marker: '+x.id);}assert.ok(index.some(r=>r.u===url));assert.ok(workSitemap.includes(url));}
const indexedOfficial=index.find(r=>r.u.includes('/manju/rankings#rank-'));assert.ok(indexedOfficial);assert.ok(ranking.includes('id="'+new URL(indexedOfficial.u).hash.slice(1)+'"'));
const good={kind:'cooperate',name:'__ci Manju validation',url:base+'/manju/',email:'test@example.test',note:'Automated validation only; never a customer lead.',consent:true};
if(live){const r=await fetch(base+'/api/manju-inquiry?qa=1',{method:'POST',headers:{origin:base,'content-type':'application/json','user-agent':'bpj-ci-selfcheck'},body:JSON.stringify(good)});assert.equal(r.status,200);assert.deepEqual(await r.json(),{ok:true,code:'validated',persisted:false,schemaReady:true});}
else{
 const manifest=JSON.parse(readFileSync(new URL('../data/page-lastmod.json',import.meta.url),'utf8'));
 for(const path of [...MANJU.items.filter(hasWorkPage).map(x=>x.id),'method','cooperate','rankings','topics','previews',...INSIGHTS.topics.map(t=>'topic-'+t.id)])assert.ok(manifest[base+'/manju/'+path+'.html']?.h,'Detail routes must enter substantive-change/IndexNow tracking: '+path);
 const sql=new DatabaseSync(':memory:');sql.exec("CREATE TABLE hits(d TEXT,path TEXT,lang TEXT,country TEXT,ref TEXT,ev TEXT); CREATE INDEX hits_events ON hits(d,ev) WHERE ev != ''; CREATE INDEX hits_ev_d ON hits(ev,d) WHERE ev != '';");
 const env={HITS:{prepare(q){let args=[];const st={bind(...a){args=a;return st;},async run(){const r=sql.prepare(q).run(...args);return {meta:{changes:Number(r.changes)}};},async all(){return {results:sql.prepare(q).all(...args)};}};return st;}}};
 const post=(body=good,headers={},suffix='')=>inquiry({env,request:new Request(base+'/api/manju-inquiry'+suffix,{method:'POST',headers:{origin:base,'content-type':'application/json',...headers},body:JSON.stringify(body)})});
 assert.equal((await post(good,{},'?qa=1')).status,200);assert.equal(sql.prepare('SELECT COUNT(*) n FROM manju_inquiries').get().n,0);
 assert.equal((await post(good)).status,200);assert.equal((await (await post(good)).json()).code,'already');assert.equal(sql.prepare('SELECT COUNT(*) n FROM manju_inquiries').get().n,1);assert.equal(sql.prepare('SELECT email FROM manju_inquiries').get().email,good.email);
 for(const body of [{...good,email:'a b@example.test'},{...good,kind:'purchase'},{...good,url:'javascript:alert(1)'},{...good,url:'https://secret@site.test/'},{...good,note:'x'.repeat(1501)},{...good,consent:false},{...good,email:''}])assert.equal((await post(body)).status,400);
 assert.equal((await post(good,{origin:'https://evil.test'})).status,403);assert.equal((await post({...good,website:'spam'})).status,200);assert.equal(sql.prepare('SELECT COUNT(*) n FROM manju_inquiries').get().n,1);
 const req=(p,h={})=>new Request(base+'/api/hit',{method:'POST',headers:{'content-type':'application/json','user-agent':'Mozilla/5.0',referer:base+'/manju/',...h},body:JSON.stringify({e:'manju',p,l:'zh',r:'https://private.example'})});
 await hit({env,request:req('/manju/open/beipai')});assert.equal(sql.prepare('SELECT ref FROM hits').get().ref,'');
 for(const [p,h] of [['/manju/open/private@example.test',{}],['/manju/open/beipai',{DNT:'1'}],['/manju/open/beipai',{'sec-gpc':'1'}],['/manju/open/beipai',{'user-agent':'bpj-ci-selfcheck'}],['/manju/open/beipai',{referer:base+'/manju/?qa=1'}]])await hit({env,request:req(p,h)});
 assert.equal(sql.prepare('SELECT COUNT(*) n FROM hits').get().n,1);const report=await readManjuSignals(env.HITS,'2026-01-01');assert.equal(report.actions.open,1);assert.equal(report.inquiries.cooperate,1);assert.ok(!JSON.stringify(report).includes('example.test'));assert.ok(sql.prepare("EXPLAIN QUERY PLAN SELECT path, COUNT(*) FROM hits INDEXED BY hits_ev_d WHERE d >= ? AND ev != '' AND ev = 'manju' GROUP BY path").all('2026-01-01').some(x=>x.detail.includes('hits_ev_d')));
 for(const action of VIDEO_TASK_ACTIONS){
  assert.ok(parseManjuEvent('/manju/'+action+'/catalog',['beipai']));
  assert.equal(parseManjuEvent('/manju/'+action+'/beipai',['beipai']),false);
  await hit({env,request:req('/manju/'+action+'/catalog',{referer:base+'/manju/video-fit'})});
 }
 const measured=await readManjuSignals(env.HITS,'2026-01-01');assert.equal(measured.measurement_version,MANJU_MEASUREMENT_VERSION);for(const action of VIDEO_TASK_ACTIONS)assert.equal(measured.actions[action],1);
 const unavailable=await readManjuSignals({prepare(){throw Error('quota');}},'2026-01-01');assert.equal(unavailable.measurement_version,MANJU_MEASUREMENT_VERSION);assert.equal(unavailable.actions,null);
 const failure=await inquiry({request:new Request(base+'/api/manju-inquiry',{method:'POST',headers:{origin:base,'content-type':'application/json'},body:JSON.stringify(good)}),env:{HITS:{prepare(){throw Error('quota');}}}});assert.equal(failure.status,503);
}
console.log('PASS manju '+(live?'live':'local')+': source distinctions, real routes, discovery, analytics privacy, inquiry validation'+(live?' and D1 schema (no synthetic lead).':', SQL persistence/dedup/failure and indexed aggregate report.'));
