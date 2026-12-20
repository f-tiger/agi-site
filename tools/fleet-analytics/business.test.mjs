import test from 'node:test';
import assert from 'node:assert/strict';
import {products,sites} from '../revenue-studio/catalog.mjs';
import {businessEvent,funnelName} from './business.mjs';

test('autonomous product tools keep scenarios out of analytics and distinguish example actions', () => {
 for (const path of ['/guide/trotec-ttk-66-e-betriebskosten.html','/en/guide/meaco-arete-two-12l-running-cost.html']) {
  for (const action of ['view','example','calculate','share']) {
   const name='eco_auto_'+action;
   assert.deepEqual(businessEvent('getecoback.com',path,{name}),{name:'auto_'+action,tool_id:'manufacturer-cost-scenario',repeat:true});
   for (const field of ['model','hours','price','cost','input','url','email','text']) assert.equal(businessEvent('getecoback.com',path,{name,[field]:'PRIVATE'}),null);
   assert.equal(businessEvent('example.com',path,{name}),null);
   assert.equal(businessEvent('getecoback.com',path+'?tariff=PRIVATE',{name}),null);
  }
 }
 for(const path of ['/account','/api/private-running-cost.html','/guide/../private-betriebskosten.html','/guide/user@example-betriebskosten.html','/guide/a%2fb-betriebskosten.html'])
  assert.equal(businessEvent('getecoback.com',path,{name:'eco_auto_calculate'}),null);
 for(const name of ['eco_auto_purchase','eco_auto_revenue','eco_auto_published']) assert.equal(businessEvent('getecoback.com','/guide/trotec-ttk-66-e-betriebskosten.html',{name}),null);
});

test('English AI-work actions have an exact route and no private search or viewing payload', () => {
 for (const action of ['view','search','filter','preview','outbound','save','unsave','related']) {
  const name = 'ai_video_' + action;
  assert.deepEqual(businessEvent('baipiaoji.com','/en/ai-video/',{name}), {name,tool_id:'ai-video',repeat:true});
  for (const route of ['/manju/','/en/ai-video/private','/ai-video/','/en/ai-video/catalog.json','/account'])
   assert.equal(businessEvent('baipiaoji.com',route,{name}),null);
  for (const host of ['getecoback.com','baipiaoji.com.evil.test']) assert.equal(businessEvent(host,'/en/ai-video/',{name}),null);
  for (const key of ['query','title','id','url','saved','email']) assert.equal(businessEvent('baipiaoji.com','/en/ai-video/',{name,[key]:'PRIVATE'}),null);
 }
 for (const name of ['ai_video_play','ai_video_purchase','ai_video_viral','manju_save'])
  assert.equal(businessEvent('baipiaoji.com','/en/ai-video/',{name}),null);
});

test('Eco upkeep actions are fixed, route-bound and contain no answers', () => {
 const routes = {'/guide/tineco-saugt-nicht-mehr.html':'tineco-care', '/guide/thermovorhang-ratgeber.html':'curtain-fit', '/en/guide/12l-vs-20l-dehumidifier-uk.html':'meaco-filter'};
 for (const [path, tool_id] of Object.entries(routes)) {
  for (const action of ['view','example','decision','share']) {
   const detail = {name:'eco_upkeep_' + action};
   assert.deepEqual(businessEvent('getecoback.com', path, detail), {name:'upkeep_' + action, tool_id, repeat:true});
   for (const field of ['model','answers','price','tool_id','url','email']) assert.equal(businessEvent('getecoback.com', path, {...detail,[field]:'PRIVATE'}), null);
   assert.equal(businessEvent('example.com', path, detail), null);
   assert.equal(businessEvent('getecoback.com', path + '?model=PRIVATE', detail), null);
  }
  for (const action of ['purchase','revenue','published']) assert.equal(businessEvent('getecoback.com', path, {name:'eco_upkeep_'+action}), null);
 }
 for (const path of ['/','/account.html','/api/private','/guide/unknown.html']) assert.equal(businessEvent('getecoback.com', path, {name:'eco_upkeep_decision'}), null);
});
import fs from 'node:fs';
const registry = JSON.parse(fs.readFileSync(new URL('./registry.json', import.meta.url), 'utf8'));
const registeredHosts = Object.fromEntries(Object.values(registry).flatMap(site => site.hosts.map(host => [host, site.id])));
test('TDS shortlist actions expose only fixed names on public shopping pages',()=>{
 for(const prefix of ['/','/de/','/zh/'])for(const slug of ['', 'shop', 'shop/display-cases', 'shop/storage-transport', 'shop/plush-display', 'shop/collector-gifts'])for(const name of ['shopping_compare','shopping_official_click']){
  const path=prefix+slug;
  assert.deepEqual(businessEvent('thedollscout.com',path,{name}),{name,tool_id:'shopping-shortlist',repeat:true});
  for(const host of ['getecoback.com','baipiaoji.com','preview.pages.dev'])assert.equal(businessEvent(host,path,{name}),null);
  for(const field of ['item','placement','ids','url','dimensions','email'])assert.equal(businessEvent('thedollscout.com',path,{name,[field]:'PRIVATE'}),null);
  assert.equal(businessEvent('thedollscout.com',path+'?selection=PRIVATE',{name}),null);
 }
 for(const name of ['shopping_compare','shopping_official_click'])for(const path of ['/account','/api/private','/shop/private','/collection-tracker','/shopping','/shop#PRIVATE','/it/shop','/en/shop','/fr/shop','/shop.html'])assert.equal(businessEvent('thedollscout.com',path,{name}),null);
 for(const name of ['shopping_purchase','shopping_revenue','shopping_saved'])assert.equal(businessEvent('thedollscout.com','/shop',{name}),null);
});
test('Fleet account intent uses the current registry and a public route, never signup or identity data', () => {
 for (const host of Object.keys(registeredHosts).filter(host => host !== 'baipiaoji.com')) {
  assert.deepEqual(businessEvent(host, '/en/tools/example', {name:'fleet_account_entry'}, registeredHosts), {name:'fleet_account_entry', tool_id:'fleet-free-account', repeat:true});
  for (const pathname of ['/auth/account','/auth/callback','/en/account','/account.html','/members/session','/api/private','/analytics-assets/frame.html','/packs-thanks.html','/en/studio/quote-builder','/discuss/moderate','/embed/tool','/__qa/probe','/%61ccount','/%2561ccount','/tools?email=SECRET','/tools#SECRET','/../account','//account']) {
   assert.equal(businessEvent(host, pathname, {name:'fleet_account_entry'}, registeredHosts), null, host + pathname);
  }
 }
 for (const host of ['baipiaoji.com','unknown.example','agiscorecard.com.evil.test','invest.agiscorecard.com']) assert.equal(businessEvent(host, '/', {name:'fleet_account_entry'}, registeredHosts), null);
 assert.equal(businessEvent('agiscorecard.com', '/', {name:'fleet_account_entry'}), null, 'no default implicit host list');
 for (const field of ['url','next','query','hash','email','username','site','source']) assert.equal(businessEvent('agiscorecard.com', '/', {name:'fleet_account_entry',[field]:'SECRET'}, registeredHosts), null);
 for (const name of ['fleet_account_created','fleet_signup_success','purchase']) assert.equal(businessEvent('agiscorecard.com', '/', {name}, registeredHosts), null);
});
test('Consumer discovery measures fixed destination and sharing actions without private selections',()=>{
 for(const action of ['official_open','platform_search','intro_open','share_native','share_copy']){
  const name='manju_'+action;
  for(const path of ['/manju/','/manju/beipai'])assert.deepEqual(businessEvent('baipiaoji.com',path,{name}),{name,tool_id:'manju',repeat:true});
  for(const field of ['query','url','list','title','saved'])assert.equal(businessEvent('baipiaoji.com','/manju/',{name,[field]:'PRIVATE'}),null);
  assert.equal(businessEvent('baipiaoji.com','/account',{name}),null);
  assert.equal(businessEvent('getecoback.com','/manju/',{name}),null);
 }
 for(const name of ['manju_playback_success','manju_share_published'])assert.equal(businessEvent('baipiaoji.com','/manju/',{name}),null);
});
test('Video publishing actions accept only fixed names, never files or report inputs',()=>{
 for(const action of ['file_ready','file_error','complete','example','export','compare','view','start','report_needs_info','report_revise','report_test']){
  const name='manju_video_'+action;
  assert.deepEqual(businessEvent('baipiaoji.com','/manju/video-fit',{name}),{name,tool_id:'manju',repeat:true});
  for(const field of ['filename','title','summary','report','audience'])assert.equal(businessEvent('baipiaoji.com','/manju/video-fit',{name,[field]:'PRIVATE'}),null);
  assert.equal(businessEvent('baipiaoji.com','/account',{name}),null);
  assert.equal(businessEvent('getecoback.com','/manju/video-fit',{name}),null);
 }
 assert.equal(businessEvent('baipiaoji.com','/manju/video-fit',{name:'manju_video_purchase'}),null);
 for(const action of ['view','start','report_needs_info','report_revise','report_test'])for(const path of ['/manju/','/manju/beipai','/manju/video-fit-private'])assert.equal(businessEvent('baipiaoji.com',path,{name:'manju_video_'+action}),null);
});
test('Fixed route and action whitelist excludes arbitrary labels and cross-site tools',()=>{
 assert.deepEqual(businessEvent('getecoback.com','/de/workbench/billlens.html',{name:'workbench_complete'}),{name:'tool_complete',tool_id:'billlens'});
 assert.deepEqual(businessEvent('baipiaoji.com','/en/workbench/creatorops',{name:'workbench_example_export'}),{name:'tool_example_export',tool_id:'creatorops'});
 for(const [host,path,detail]of [
 ['getecoback.com','/workbench/billlens',{name:'workbench_complete',value:99}],
 ['getecoback.com','/workbench/billlens',{name:'purchase'}],
 ['agiscorecard.com','/workbench/billlens',{name:'workbench_complete'}],
 ['getecoback.com','/members',{name:'workbench_complete'}],
 ['preview.pages.dev','/workbench/billlens',{name:'workbench_complete'}],
 ['thedollscout.com','/verify-file',{name:'doc_complete'}],
 ['thedollscout.com','/pdf-to-text',{name:'doc_partial'}],
 ['thedollscout.com','/pdf-to-text',{name:'doc_error'}]
 ])assert.equal(businessEvent(host,path,detail),null);
});

test('Every form workbench has the correct property and fixed tool id',()=>{
 const forms=products.filter(p=>!p.kind);assert.equal(forms.length,20);
 for(const p of forms)assert.deepEqual(businessEvent(new URL(sites[p.site].origin).hostname,'/workbench/'+p.id,{name:'workbench_complete'}),{name:'tool_complete',tool_id:p.id});
});

test('BPJ homepage accepts fixed labels only and keeps repeated clicks',()=>{
 for(const destination of ['manju','trade-workbench','ai-tool-workspace','allowance-changes','site-report','agiscorecard']){
  assert.deepEqual(businessEvent('baipiaoji.com','/en/',{name:'home:ai-tools:'+destination}),{name:'home_click',home_block:'ai-tools',home_destination:destination,site_edition:'en',repeat:true});
 }
 assert.deepEqual(businessEvent('baipiaoji.com','/',{name:'home:siteready:agiscorecard'}),{name:'home_click',home_block:'siteready',home_destination:'agiscorecard',site_edition:'zh',repeat:true});
 assert.deepEqual(businessEvent('baipiaoji.com','/en/',{name:'home:hero:tool-directory'}),{name:'home_click',home_block:'hero',home_destination:'tool-directory',site_edition:'en',repeat:true});
 assert.deepEqual(businessEvent('baipiaoji.com','/',{name:'siteready:bpj_launchpad'},registeredHosts),{name:'siteready_audit_cta_click',tool_id:'siteready-ai',slot:'bpj_launchpad',site:'baipiaoji.com',human_verified:'yes',repeat:true});
 assert.deepEqual(businessEvent('agiscorecard.com','/cn',{name:'siteready:agi_cn_home'},registeredHosts),{name:'siteready_audit_cta_click',tool_id:'siteready-ai',slot:'agi_cn_home',site:'agiscorecard.com',human_verified:'yes',repeat:true});
 assert.deepEqual(businessEvent('agiscorecard.com','/',{name:'nav_bpj'}),{name:'nav_bpj',tool_id:'agi-navigation',site_edition:'en',repeat:true});
 assert.deepEqual(businessEvent('agiscorecard.com','/cn',{name:'nav_bpj'}),{name:'nav_bpj',tool_id:'agi-navigation',site_edition:'zh',repeat:true});
 for(const [host,path,detail] of [['baipiaoji.com','/tools/grok',{name:'home:hero:toolbox'}],['getecoback.com','/',{name:'home:hero:toolbox'}],['baipiaoji.com','/',{name:'home:SECRET:toolbox'}],['baipiaoji.com','/',{name:'home:hero:https://private.invalid'}],['baipiaoji.com','/',{name:'home:hero:toolbox',query:'SECRET'}],['baipiaoji.com','/',{name:'siteready:bpj_launchpad',url:'https://secret.example'}]])assert.equal(businessEvent(host,path,detail,registeredHosts),null);
});

test('AI Solo actions stay on public BPJ routes and exclude consultation payloads',()=>{
 for(const action of ['plan_complete','plan_export','case_open','filter','source_open','example','skill_export','save_local']){
  const name='ai_solo_'+action;
  assert.deepEqual(businessEvent('baipiaoji.com','/en/ai-solo/agent/',{name}),{name,tool_id:'ai-solo',repeat:true});
  for(const route of ['/account','/members','/api/private','/'])assert.equal(businessEvent('baipiaoji.com',route,{name}),null);
  assert.equal(businessEvent('getecoback.com','/ai-solo/agent/',{name}),null);
  assert.equal(businessEvent('baipiaoji.com','/ai-solo/agent/',{name,question:'private customer problem'}),null);
 }
 assert.equal(businessEvent('baipiaoji.com','/ai-solo/agent/',{name:'ai_solo_income'}),null);
 assert.equal(businessEvent('baipiaoji.com','/ai-solo/agent/',{name:'ai_solo_purchase'}),null);
 const checkout={name:'ai_solo_mcp_checkout'};
 assert.deepEqual(businessEvent('baipiaoji.com','/en/ai-solo/mcp/',checkout),{...checkout,tool_id:'ai-solo',repeat:true});
 assert.equal(businessEvent('baipiaoji.com','/ai-solo/agent/',checkout),null);
 assert.equal(businessEvent('baipiaoji.com','/members',checkout),null);
 assert.deepEqual(businessEvent('baipiaoji.com','/',{name:'home:ai-solo:ai-solo-agent'}),{name:'home_click',home_block:'ai-solo',home_destination:'ai-solo-agent',site_edition:'zh',repeat:true});
});

test('BPJ subscription checklist measures review and successful copy without form values',()=>{
 for(const path of ['/subscription-audit','/en/subscription-audit.html'])
  for(const name of ['subscription_review','subscription_copy'])
   assert.deepEqual(businessEvent('baipiaoji.com',path,{name}),{name,tool_id:'subscription-audit',repeat:true});
 for(const [host,path,detail] of [
  ['baipiaoji.com','/members',{name:'subscription_copy'}],
  ['getecoback.com','/subscription-audit',{name:'subscription_copy'}],
  ['baipiaoji.com','/subscription-audit',{name:'subscription_copy',fee:200}],
  ['baipiaoji.com','/subscription-audit',{name:'subscription_review',usage:30}],
  ['baipiaoji.com','/subscription-audit',{name:'subscription_purchase'}]
 ])assert.equal(businessEvent(host,path,detail),null);
});


test('TDS collecting measurements keep exact route/action pairs and exclude input values',()=>{
 assert.deepEqual(businessEvent('thedollscout.com','/zh/collecting/budget',{name:'collector_budget_calc'}),{name:'tool_complete',tool_id:'collecting-budget'});
 assert.deepEqual(businessEvent('thedollscout.com','/de/brands/smiski',{name:'odds_calc'}),{name:'collector_odds_complete',tool_id:'smiski-style-odds'});
 for(const [p,d]of [['/collecting/duplicates',{name:'collector_budget_calc'}],['/brands/jellycat',{name:'odds_calc'}],['/collecting/budget',{name:'collector_budget_calc',value:100}],['/brands/unknown',{name:'display_calc'}]])assert.equal(businessEvent('thedollscout.com',p,d),null);
});

test('TDS daily series calculation has one fixed metric, never collector inputs',()=>{
 assert.deepEqual(businessEvent('thedollscout.com','/zh/series/sonny-angel-snack-series',{name:'collector_series_calc'}),{name:'collector_series_complete',tool_id:'series-style-probability'});
 assert.deepEqual(businessEvent('thedollscout.com','/zh/series/sonny-angel-snack-series',{name:'collector_series_save'}),{name:'collector_checklist_save',tool_id:'series-checklist'});
 assert.equal(businessEvent('thedollscout.com','/series/smiski-living',{name:'collector_series_save',styles:['private']}),null);
 assert.equal(businessEvent('thedollscout.com','/series',{name:'collector_series_save'}),null);
 for(const name of ['collection_save','collection_export','collection_import'])assert.deepEqual(businessEvent('thedollscout.com','/de/collection-tracker',{name}),{name,tool_id:'collection-tracker'});
 for(const path of ['/display-calculator','/de/display-calculator'])assert.deepEqual(businessEvent('thedollscout.com',path,{name:'display_calc'}),{name:'display_calc',tool_id:'display-calculator'});
 for(const [p,d]of [['/series',{name:'collector_series_calc'}],['/series/unknown-series',{name:'collector_series_calc'}],['/series/smiski-living',{name:'collector_series_calc',probability:10}]])assert.equal(businessEvent('thedollscout.com',p,d),null);
});

test('TDS MCP copy and generated series downloads stay route-bound and fixed across locales',()=>{
 for(const prefix of ['/','/de/','/zh/']){
  assert.deepEqual(businessEvent('thedollscout.com',prefix+'for-agents',{name:'collector_mcp_copy'}),{name:'collector_mcp_copy',tool_id:'collector-mcp'});
  assert.deepEqual(businessEvent('thedollscout.com',prefix+'series/smiski-living',{name:'collector_series_export'}),{name:'collector_checklist_export',tool_id:'series-checklist'});
 }
 for(const name of ['collector_mcp_copy','collector_series_export']){
  for(const path of ['/','/members','/series','/collection-tracker'])assert.equal(businessEvent('thedollscout.com',path,{name}),null);
  for(const host of ['baipiaoji.com','agiscorecard.com','getecoback.com','preview.pages.dev'])for(const path of ['/for-agents','/series/smiski-living'])assert.equal(businessEvent(host,path,{name}),null);
 }
 for(const [path,name]of [['/for-agents','collector_mcp_copy'],['/series/smiski-living','collector_series_export']])for(const key of ['url','collection','filename','styles','input'])assert.equal(businessEvent('thedollscout.com',path,{name,[key]:'PRIVATE'}),null);
 assert.equal(businessEvent('thedollscout.com','/series/smiski-living',{name:'collector_series_preview'}),null);
});

test('Future guide media events record fixed actions, never search or media URLs',()=>{
 assert.deepEqual(businessEvent('agiscorecard.com','/zh/future-guide',{name:'future_video_open'}),{name:'future_video_open',tool_id:'future-guide',repeat:true});
 for(const [host,p,d]of [['baipiaoji.com','/future-guide',{name:'future_audio_open'}],['agiscorecard.com','/members',{name:'future_medium'}],['agiscorecard.com','/future-guide',{name:'future_topic',query:'private'}],['agiscorecard.com','/future-guide',{name:'future_unknown'}]])assert.equal(businessEvent(host,p,d),null);
});

test('AGI home funnel uses fixed actions and route-derived language only',()=>{
 for(const path of ['/','/cn'])assert.deepEqual(businessEvent('agiscorecard.com',path,{name:'home_video_open'}),{name:'home_video_open',tool_id:'agi-home',site_edition:path==='/cn'?'zh':'en',repeat:true});
 for(const [host,path,detail]of [['agiscorecard.com','/members',{name:'home_library'}],['other.example','/',{name:'home_library'}],['agiscorecard.com','/',{name:'home_library',video:'private'}],['agiscorecard.com','/cn',{name:'home_unknown'}]])assert.equal(businessEvent(host,path,detail),null);
});

 test('BPJ tool signup intent accepts no private context',()=>{
 for(const path of ['/tools/grok','/en/tools/kimi.html']) assert.deepEqual(businessEvent('baipiaoji.com',path,{name:'account_entry'}),{name:'account_entry',tool_id:'free-account',repeat:true});
 for(const [host,path,detail] of [['getecoback.com','/tools/grok',{name:'account_entry'}],['baipiaoji.com','/account',{name:'account_entry'}],['baipiaoji.com','/tools/grok',{name:'account_entry',email:'private'}]]) assert.equal(businessEvent(host,path,detail),null);
});

for (const name of ['search_suggestions','search_results','search_empty','search_suggestion_select','search_result_select','search_error']) {
 assert.deepEqual(businessEvent('baipiaoji.com','/en/',{name}),{name,tool_id:'site-search',repeat:true});
 assert.equal(businessEvent('baipiaoji.com','/en/account',{name}),null);
 assert.equal(businessEvent('baipiaoji.com','/members',{name}),null);
 assert.equal(businessEvent('baipiaoji.com','/',{name,query:'private@example.test'}),null);
 assert.equal(businessEvent('getecoback.com','/',{name}),null);
}

test('Eco tool distribution measures fixed preparation actions without input payloads',()=>{
 for(const action of ['example','share_prepare','tool_share','share_reddit','share_x','copy','image'])assert.equal(businessEvent('getecoback.com','/guide/stromkosten-rechner.html',{name:'eco_tool_'+action}).name,'eco_tool_'+action);
 for(const pathname of ['/members.html','/account/session','/en/members.html','/it/account.html','/api/private','/zh/account.html'])assert.equal(businessEvent('getecoback.com',pathname,{name:'eco_tool_copy'}),null);
 assert.equal(businessEvent('getecoback.com','/rechner.html',{name:'eco_tool_share_prepare',values:{rate:0.4}}),null);
 assert.equal(businessEvent('getecoback.com','/rechner.html',{name:'eco_tool_published'}),null);
 assert.equal(businessEvent('baipiaoji.com','/rechner.html',{name:'eco_tool_copy'}),null);
});

test('Eco purchase decisions retain only fixed mode/action labels on public pages',()=>{
 for(const mode of ['label','dish','shower'])for(const action of ['example','compare','share_prepare','copy','share_reddit','share_x','print'])assert.deepEqual(businessEvent('getecoback.com','/nl/wonen.html',{name:'eco_buy_'+mode+'_'+action}),{name:'eco_buy_'+action,tool_id:'eco-product-'+mode,repeat:true});
 for(const pathname of ['/members.html','/account','/api/private','/'])assert.equal(businessEvent('getecoback.com',pathname,{name:'eco_buy_dish_compare'}),null);
 assert.equal(businessEvent('getecoback.com','/rechner.html',{name:'eco_buy_dish_compare',values:{rate:0.3}}),null);
 for(const name of ['eco_buy_dish_purchase','eco_buy_unknown_compare','eco_buy_email@example.com_compare'])assert.equal(businessEvent('getecoback.com','/rechner.html',{name}),null);
});

test('Eco home fit actions accept only fixed mode and action without user data',()=>{
 for(const mode of ['robot','laundry','ac','floor'])assert.deepEqual(businessEvent('getecoback.com','/rechner.html',{name:'eco_fit_'+mode+'_complete'}),{name:'eco_fit_complete',tool_id:'eco-fit-'+mode,repeat:true});
 assert.equal(businessEvent('getecoback.com','/account.html',{name:'eco_fit_robot_complete'}),null);
 assert.equal(businessEvent('getecoback.com','/rechner.html',{name:'eco_fit_robot_complete',answers:{}}),null);
});

for(const action of ['search_start','search_submit','search_results','search_empty','suggest_view','suggest_select','recommend_select','discover_start','discover_found','discover_empty','discover_error','discover_limited','discover_cached']) { const name='manju_'+action; assert.equal(businessEvent('baipiaoji.com','/manju/',{name})?.name,name); assert.equal(businessEvent('baipiaoji.com','/manju/',{name,query:'PRIVATE'}),null); assert.equal(businessEvent('baipiaoji.com','/account',{name}),null); }

test('BPJ video production keeps examples, own exports and intent separate on exact public routes',()=>{
 for(const route of ['/studio/video-variants','/en/studio/video-variants'])for(const kind of ['demo','own']){
  const name='video_export_video_'+kind;
  assert.deepEqual(businessEvent('baipiaoji.com',route,{name}),{name,tool_id:'video-variants',repeat:true});
  for(const host of ['getecoback.com','evil.baipiaoji.com'])assert.equal(businessEvent(host,route,{name}),null);
  assert.equal(businessEvent('baipiaoji.com',route,{name,filename:'private.mp4'}),null);
 }
 for(const route of ['/members','/account','/studio/quote-builder','/manju/','/en/ai-video/','/video/secret','/studio/video-variants/private'])assert.equal(businessEvent('baipiaoji.com',route,{name:'video_export_video_own'}),null);
 assert.equal(businessEvent('baipiaoji.com','/video/',{name:'video_export_video_own'}),null);
 assert.equal(businessEvent('baipiaoji.com','/video/',{name:'video_example_play'}).tool_id,'video-studio');
 assert.equal(businessEvent('baipiaoji.com','/video/',{name:'video_membership_open'}).name,'video_membership_open');
 assert.equal(businessEvent('baipiaoji.com','/video/',{name:'video_purchase'}),null);
});

test('Matrix calculation uses a fixed public action without slider values',()=>{
 for(const path of ['/matrix-odds','/zh/matrix-odds'])assert.deepEqual(businessEvent('agiscorecard.com',path,{name:'matrix_calculate'}),{name:'matrix_calculate',tool_id:'matrix-odds'});
 assert.equal(businessEvent('agiscorecard.com','/matrix-odds',{name:'matrix_calculate',probability:50}),null);
 assert.equal(businessEvent('agiscorecard.com','/account',{name:'matrix_calculate'}),null);
 assert.equal(businessEvent('baipiaoji.com','/matrix-odds',{name:'matrix_calculate'}),null);
});

test('display checklist export is distinct from demo, route bound and contains no dimensions',()=>{
 for(const name of ['display_plan_export','display_plan_example']) {
  for(const route of ['/display-calculator','/de/display-calculator'])assert.deepEqual(businessEvent('thedollscout.com',route,{name}),{name,tool_id:'display-calculator'});
  assert.equal(businessEvent('thedollscout.com','/members',{name}),null);
  assert.equal(businessEvent('thedollscout.com','/display-calculator',{name,width:51}),null);
 }
});

test('quote workflow accepts fixed public outcomes, never content or private member events',()=>{
 for(const path of ['/studio/testimonial-kit','/en/studio/testimonial-kit'])for(const name of ['proofkit_import_own','proofkit_export_demo','proofkit_export_own','proofkit_canva_own','proofkit_member_open']){
  assert.ok(businessEvent('baipiaoji.com',path,{name}));assert.equal(businessEvent('baipiaoji.com',path,{name,quote:'PRIVATE'}),null);
 }
 assert.equal(businessEvent('baipiaoji.com','/members',{name:'proofkit_export_own'}),null);
 assert.equal(businessEvent('baipiaoji.com','/studio/testimonial-kit',{name:'proofkit_paid'}),null);
});
test('trade workbench measures fixed actions on exact BPJ tool routes',()=>{
 const slug='fx-bank-quote-unit', route='/studio/trade-tools/'+slug;
 const signup={name:'trade_workbench_signup'};
 for(const hub of ['/studio/trade-tools/','/en/studio/trade-tools/']) {
  assert.deepEqual(businessEvent('baipiaoji.com',hub,signup),{...signup,tool_id:'trade-workbench',repeat:true});
  assert.equal(businessEvent('baipiaoji.com',hub,{...signup,email:'private'}),null);
 }
 for(const pathname of [route,'/en'+route])for(const action of ['signup','guest_run','run','example','membership_open','csv']){
  const name='trade_workbench_'+action;
  assert.deepEqual(businessEvent('baipiaoji.com',pathname,{name}),{name,tool_id:slug,repeat:true});
 }
 const event={name:'trade_workbench_run'};
 for(const pathname of ['/studio/trade-tools/','/members','/zh'+route,route+'/extra',route+'.html',route+'?amount=1285',route+'\n','/studio/trade-tools/'+'a'.repeat(65)]){
  assert.equal(businessEvent('baipiaoji.com',pathname,event),null,pathname);
 }
 assert.equal(businessEvent('example.test',route,event),null);
 assert.equal(businessEvent('baipiaoji.com',route,{...event,customer:'private'}),null);
 assert.equal(businessEvent('baipiaoji.com',route,{name:'trade_workbench_revenue'}),null);
});

test('export quote accepts only the localized tool and fixed outcome names',()=>{
 const route='/studio/ai/trade-export-quote';
 for (const pathname of [route,'/en'+route]) {
  for (const action of ['signup_open','ready_own','ready_demo','needs_info_own','needs_info_demo']) {
   const name='trade_quote_'+action;
   assert.deepEqual(businessEvent('baipiaoji.com',pathname,{name}),{name,tool_id:'trade-export-quote',repeat:true});
   assert.equal(businessEvent('baipiaoji.com',pathname,{name,quote:'private'}),null);
  }
 }
 assert.equal(businessEvent('baipiaoji.com','/account',{name:'trade_quote_signup_open'}),null);
 assert.equal(businessEvent('baipiaoji.com',route,{name:'trade_quote_registered'}),null);
});

test('TradeTwin exporter workbench keeps own vs demo actions separate on exact source.agiscorecard.com routes without customer data',()=>{
 const actions=['scan_own','scan_demo','autofill_own','autocrawl_own','sitemap_audit_own','pack_own','pack_demo','export_own','export_demo','batch_free_own','batch_free_demo','batch_paid_own','checkout_open','checkout_quote','checkout_verified','fiat_demand','pilot_intent','playbook_copy'];
 const routes=[['/tradetwin','en'],['/zh/tradetwin','zh'],['/tradetwin/cnc-enclosures','en'],['/zh/tradetwin/custom-packaging','zh'],['/tradetwin/electronics-assemblies','en'],['/zh/tradetwin/led-industrial-lighting','zh'],['/tradetwin/injection-molding-silicone','en'],['/zh/tradetwin/solar-energy-hardware','zh'],['/tradetwin/casters-material-handling','en'],['/zh/tradetwin/custom-fasteners-valves','zh'],['/tradetwin/hvac-ec-fans-blowers','en'],['/zh/tradetwin/robotics-motion-actuators','zh'],['/tradetwin/ev-charging-power-cables','en'],['/zh/tradetwin/ev-charging-power-cables','zh'],['/tradetwin/nema-electrical-enclosures','en'],['/zh/tradetwin/nema-electrical-enclosures','zh'],['/tradetwin/cleanroom-hepa-filtration','en'],['/zh/tradetwin/cleanroom-hepa-filtration','zh'],['/tradetwin/hydraulic-cylinders-manifolds','en'],['/zh/tradetwin/hydraulic-cylinders-manifolds','zh'],['/tradetwin/linear-motion-guides-ballscrews','en'],['/zh/tradetwin/linear-motion-guides-ballscrews','zh'],['/tradetwin/industrial-heat-exchangers-chillers','en'],['/zh/tradetwin/industrial-heat-exchangers-chillers','zh'],['/tradetwin/pneumatic-valves-air-prep','en'],['/zh/tradetwin/pneumatic-valves-air-prep','zh'],['/tradetwin/optical-transceivers-fiber-cables','en'],['/zh/tradetwin/optical-transceivers-fiber-cables','zh'],['/tradetwin/machine-vision-telecentric-optics','en'],['/zh/tradetwin/machine-vision-telecentric-optics','zh'],['/tradetwin/technical-ceramics-alumina-aln','en'],['/zh/tradetwin/technical-ceramics-alumina-aln','zh']];
 for(const [path,ed] of routes){
  for(const action of actions){
   const name='tradetwin_'+action;
   assert.deepEqual(businessEvent('source.agiscorecard.com',path,{name}),{name,tool_id:'tradetwin',site_edition:ed,repeat:true});
   for(const field of ['url','sku','fob','email','html','product','hts','csv','token'])assert.equal(businessEvent('source.agiscorecard.com',path,{name,[field]:'PRIVATE'}),null);
   assert.equal(businessEvent('source.agiscorecard.com',path+'?url=https://secret.example',{name}),null);
  }
  for(const bad of ['tradetwin_purchase','tradetwin_revenue','tradetwin_paid'])assert.equal(businessEvent('source.agiscorecard.com',path,{name:bad}),null);
 }
 for(const badPath of ['/','/landed-cost','/auth/account','/packs-thanks','/delivery/tradetwin-pack','/embed/tradetwin-widget.js','/tradetwin.html','/tradetwin/unknown-slug','/tradetwin/medical-lab-consumables','/zh/tradetwin/medical-lab-consumables','/tradetwin/precision-die-casting-heatsinks','/zh/tradetwin/precision-die-casting-heatsinks','/tradetwin/lithium-ion-ess-battery-packs','/zh/tradetwin/lithium-ion-ess-battery-packs','/tradetwin/precision-spring-probes-test-sockets','/tradetwin/ultrasonic-welding-transducers-horns','/de/tradetwin'])
  assert.equal(businessEvent('source.agiscorecard.com',badPath,{name:'tradetwin_scan_own'}),null);
 for(const badHost of ['agiscorecard.com','baipiaoji.com','evil.source.agiscorecard.com'])
  assert.equal(businessEvent(badHost,'/tradetwin',{name:'tradetwin_scan_own'}),null);
});

test('SkillShield agent supply-chain auditor keeps own vs demo actions separate on exact agiscorecard.com routes without secrets or repo payloads',()=>{
 const actions=['scan_repo_own','scan_local_own','scan_demo','export_own','export_demo','badge_copy','share_copy','batch_free_own','batch_paid_own','checkout_open','checkout_quote','checkout_verified','fiat_demand'];
 for(const [path,ed] of [['/skillshield','en'],['/zh/skillshield','zh']]){
  for(const action of actions){
   const name='skillshield_'+action;
   assert.deepEqual(businessEvent('agiscorecard.com',path,{name}),{name,tool_id:'skillshield',site_edition:ed,repeat:true});
   for(const field of ['repo','gh','file','content','secret','token','tx','email','url'])assert.equal(businessEvent('agiscorecard.com',path,{name,[field]:'PRIVATE'}),null);
   assert.equal(businessEvent('agiscorecard.com',path+'?gh=owner/private',{name}),null);
  }
  for(const bad of ['skillshield_purchase','skillshield_revenue','skillshield_paid'])assert.equal(businessEvent('agiscorecard.com',path,{name:bad}),null);
 }
 for(const badPath of ['/','/agents/','/delivery/skillshield-pack','/delivery/skillshield-pack.html','/auth/account','/skillshield.html','/de/skillshield'])
  assert.equal(businessEvent('agiscorecard.com',badPath,{name:'skillshield_scan_repo_own'}),null);
 for(const badHost of ['source.agiscorecard.com','baipiaoji.com','evil.agiscorecard.com'])
  assert.equal(businessEvent(badHost,'/skillshield',{name:'skillshield_scan_repo_own'}),null);
});

test('SourceRadar commercial events on source.agiscorecard.com allow fixed actions only and reject PII or private paths', () => {
  for (const path of ['/', '/packs', '/sourcing-margins', '/landed-cost', '/hts/', '/hts/led-mask']) {
    for (const name of ['sourceradar_pick_open', 'sourceradar_calc_use', 'sourceradar_sample_csv', 'sourceradar_checkout_click']) {
      assert.deepEqual(businessEvent('source.agiscorecard.com', path, { name }), { name, tool_id: 'sourceradar', repeat: true });
      assert.equal(businessEvent('source.agiscorecard.com', path, { name, email: 'buyer@example.test' }), null);
    }
  }
  assert.equal(businessEvent('source.agiscorecard.com', '/packs-thanks', { name: 'sourceradar_checkout_click' }), null);
  assert.equal(businessEvent('agiscorecard.com', '/', { name: 'sourceradar_checkout_click' }), null);
  assert.equal(funnelName('sourceradar_checkout_click'), 'checkout_quote_click');
  assert.equal(funnelName('sourceradar_sample_csv'), 'checkout_quote_click');
  assert.equal(funnelName('sourceradar_calc_use'), 'tool_use_verified');
});
