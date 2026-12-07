import assert from 'node:assert/strict';
import {SERVER,TOOLS,RESOURCES,DEMO_INPUT} from '../../collector-assets/mcp-contract.mjs';
import {verifyMcpGrowth,verifyModernMcp} from './verify-mcp-modern.mjs';
const origin='https://thedollscout.com';
async function rpc(method,params={}){const r=await fetch(origin+'/mcp?ci=1',{method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json, text/event-stream','User-Agent':'tds-ci-selfcheck/1.0 FleetAnalyticsProbe/1.0','x-probe':'mcp-release'},body:JSON.stringify({jsonrpc:'2.0',id:1,method,params}),signal:AbortSignal.timeout(20000)});assert.equal(r.status,200);const j=await r.json();assert.ok(!j.error,JSON.stringify(j.error));return j.result;}
assert.deepEqual((await rpc('initialize',{protocolVersion:'2025-06-18',capabilities:{},clientInfo:{name:'tds-ci-selfcheck',version:'1'}})).serverInfo,SERVER);
assert.deepEqual((await rpc('tools/list')).tools,TOOLS);
assert.deepEqual((await rpc('resources/list')).resources,RESOURCES);
const fit=await rpc('tools/call',{name:'plan_display_fit',arguments:DEMO_INPUT});assert.equal(fit.isError,false);assert.equal(fit.structuredContent.count,12);assert.equal(fit.structuredContent.columns,4);
const style=await rpc('tools/call',{name:'calculate_style_probability',arguments:{target:'regular',regularStyles:6,secretOddsN:72,boxes:12}});assert.equal(style.isError,false);assert.ok(Math.abs(style.structuredContent.probabilityPerBox-71/432)<1e-12);assert.match(style.structuredContent.model,/Assumption/);
const guide=await rpc('tools/call',{name:'get_collecting_guide',arguments:{brand:'jellycat',language:'zh'}});assert.equal(guide.structuredContent.language,'zh');assert.match(guide.structuredContent.officialSource,/jellycat.com/);
const catalog=await rpc('tools/call',{name:'find_collector_tools',arguments:{task:'collection',language:'zh'}});assert.ok(catalog.structuredContent.tools.filter(t=>t.execution==='browser-only').every(t=>t.languageFallback===(t.id!=='series-checklists')));
for(const resource of RESOURCES){const r=await rpc('resources/read',{uri:resource.uri});assert.equal(r.contents[0].uri,resource.uri);assert.ok(JSON.parse(r.contents[0].text));}
for(const p of ['/for-agents','/de/for-agents','/zh/for-agents','/.well-known/mcp.json','/mcp/server.json']){const r=await fetch(origin+p,{headers:{'x-probe':'mcp-release','User-Agent':'tds-ci-selfcheck/1.0 FleetAnalyticsProbe/1.0'},signal:AbortSignal.timeout(20000)});assert.equal(r.status,200,p);}
const budget=await rpc('tools/call',{name:'compare_blind_box_budget',arguments:{budget:100,boxCost:15,fixedCost:10,confirmedCost:80,probabilityPercent:5}});assert.equal(budget.structuredContent.boxes,6);assert.equal(budget.structuredContent.maxSpend,100);
const progress=await rpc('tools/call',{name:'estimate_collection_progress',arguments:{regularStyles:6,ownedStyles:4,boxes:6,secretPercent:0}});assert.ok(Math.abs(progress.structuredContent.expectedNewRegularStyles-2*(1-(5/6)**6))<1e-12);
const smiski=await rpc('tools/call',{name:'get_collecting_guide',arguments:{brand:'smiski',language:'de'}});assert.equal(smiski.structuredContent.brand,'smiski');
console.log(JSON.stringify({mcp:'verified',version:SERVER.version,tools:TOOLS.map(t=>t.name),resources:RESOURCES.length,displayExample:fit.structuredContent.count,privateCollectionAccess:false}));

const seriesTool=catalog.structuredContent.tools.find(t=>t.id==='series-checklists');assert.equal(seriesTool.selectedUrl,'https://thedollscout.com/zh/series');assert.equal(seriesTool.seriesCatalog,'https://thedollscout.com/collector-assets/series-catalog.json');

const search=await rpc('tools/call',{name:'search_collection_series',arguments:{query:'museum',brand:'smiski',language:'en'}});assert.equal(search.isError,false);
const museum=search.structuredContent.series.find(s=>s.seriesId==='smiski-museum');assert.ok(museum);assert.ok(museum.source.startsWith('https://smiski.com/'));assert.ok(museum.checked);
const supplied=['Smiski Dali','Smiski Pearl Earring'];
const checklist=await rpc('tools/call',{name:'prepare_collection_checklist',arguments:{seriesId:museum.seriesId,owned:supplied,wanted:[],language:'en'}});assert.equal(checklist.isError,false);assert.deepEqual(checklist.structuredContent.owned,museum.styles.filter(n=>supplied.includes(n)));assert.deepEqual(checklist.structuredContent.notMarkedOwned,museum.styles.filter(n=>!supplied.includes(n)));assert.deepEqual(checklist.structuredContent.wanted,[]);assert.equal(checklist.structuredContent.source,museum.source);assert.ok(checklist.structuredContent.markdown.includes(museum.source));
console.log(JSON.stringify({collectionTasks:'verified',series:museum.seriesId,owned:checklist.structuredContent.owned.length,notMarkedOwned:checklist.structuredContent.notMarkedOwned.length,qa:true,adoption:'not-measured'}));
await verifyModernMcp(origin,'/mcp',SERVER,{name:'plan_display_fit',arguments:DEMO_INPUT});
await verifyMcpGrowth(origin);
