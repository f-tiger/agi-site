import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import {campaignFields,validatedCampaign} from './campaign.mjs';
import {businessEvent,publicAccountEntryPath,funnelName,bridgeTarget,sitereadySurface,shouldAllowGa4,contentGroupFor,keyConversionAction,cleanPublicDomain} from './business.mjs';
import {affiliateAction,outboundAction,bpjOutboundAction,legacyEvent} from './legacy.mjs';
import {analyticsResponse,isAnalyticsPath} from './edge.mjs';

test('Only registered campaign fields survive, including inside the frame',()=>{
 const fields=campaignFields('?utm_source=youtube&utm_medium=organic_video&utm_campaign=bpj-ai-service-01&email=SECRET&utm_content=SECRET');
 assert.deepEqual(fields,{campaign_source:'youtube',campaign_medium:'organic_video',campaign_name:'bpj-ai-service-01'});
 assert.deepEqual(campaignFields('?utm_source=PRIVATE_EMAIL&utm_medium=social&token=SECRET'),{campaign_medium:'social'});
 assert.deepEqual(campaignFields('?utm_source=reddit&utm_source=SECRET'),{});
 assert.deepEqual(validatedCampaign({...fields,filename:'SECRET',campaign_content:'SECRET'}),fields);
 assert.deepEqual(validatedCampaign({campaign_source:'PRIVATE_EMAIL'}),{});
 assert.deepEqual(campaignFields('?utm_source=tiktok&utm_medium=social&utm_campaign=eco-dach-catalog-01'),{campaign_source:'tiktok',campaign_medium:'social',campaign_name:'eco-dach-catalog-01'});
 assert.deepEqual(campaignFields('?utm_source=tiktok&utm_medium=social&utm_campaign=eco-dach-thermostat-01'),{campaign_source:'tiktok',campaign_medium:'social',campaign_name:'eco-dach-thermostat-01'});
 assert.deepEqual(campaignFields('?utm_source=chatgpt.com&secret=PRIVATE'),{campaign_source:'chatgpt.com'});
 assert.deepEqual(campaignFields('?utm_source=perplexity.ai&utm_medium=ai-assistant&q=PRIVATE'),{campaign_source:'perplexity.ai',campaign_medium:'ai-assistant'});
 assert.deepEqual(campaignFields('?utm_source=doubao.com&utm_medium=referral'),{campaign_source:'doubao.com',campaign_medium:'referral'});
 assert.deepEqual(campaignFields('?utm_source=youtube&utm_medium=organic-video'),{campaign_source:'youtube',campaign_medium:'organic-video'});
 assert.deepEqual(campaignFields('?utm_source=google_ads&utm_medium=paid_search&utm_campaign=tradetwin-audit-zh&gclid=SECRET'),{campaign_source:'google_ads',campaign_medium:'paid_search',campaign_name:'tradetwin-audit-zh'});
 assert.deepEqual(campaignFields('?utm_source=owned&utm_medium=owned&utm_campaign=tradetwin-batch50-pass&utm_content=v1'),{campaign_source:'owned',campaign_medium:'owned',campaign_name:'tradetwin-batch50-pass'});
 assert.deepEqual(campaignFields('?utm_source=agiscorecard&utm_medium=referral&utm_campaign=matrix-bridge-web3'),{campaign_source:'agiscorecard',campaign_medium:'referral',campaign_name:'matrix-bridge-web3'});
 assert.deepEqual(campaignFields('?utm_source=baipiaoji&utm_medium=tool_submit&utm_campaign=maker_funnel'),{campaign_source:'baipiaoji',campaign_medium:'tool_submit',campaign_name:'maker_funnel'});
 assert.deepEqual(campaignFields('?utm_source=agiscorecard&utm_medium=internal_banner'),{campaign_source:'agiscorecard',campaign_medium:'internal_banner'});
});
test('One merchant click classification, no raw URLs, arbitrary merchants or purchase events',()=>{
 const action=affiliateAction('https://www.amazon.de/s?k=SECRET&tag=getecoback-21','home-herbst');
 assert.deepEqual(action,{name:'affiliate:amazon:de:home-herbst'});
 assert.deepEqual(businessEvent('getecoback.com','/',action),{name:'affiliate_click',merchant:'amazon',market:'de',placement:'home-herbst',repeat:true});
 for(const href of ['https://amazon.de.evil.test/?tag=getecoback-21','https://amazon.de/?tag=someone-21','http://amazon.de/?tag=getecoback-21','https://amazon.com/?tag=getecoback-21'])assert.equal(affiliateAction(href),null);
 assert.equal(legacyEvent('getecoback.com','/','affiliate_click'),null);
 assert.equal(legacyEvent('getecoback.com','/','purchase'),null);
 assert.equal(legacyEvent('preview.invalid','/','seal_fit'),null);
});
const consentSource=fs.readFileSync(new URL('./consent.mjs',import.meta.url),'utf8').replace(/^const \{[^}]+\} = await import\([^\n]+\);\n/gm,'');
const registry=JSON.parse(fs.readFileSync(new URL('./registry.json',import.meta.url),'utf8'));
const allowed=Object.fromEntries(Object.values(registry).flatMap(site=>site.hosts.map(host=>[host,site.id])));
function fixture({choice='',optOut='',query='',privacy={},host='getecoback.com',path='/',title='Public title',exclude=''}={}) {
 const listeners={},clicks=[],elements=[],posts=[],cookies=[],store=new Map([...(choice?[['fleet_ga4_choice_v1',choice]]:[]),...(optOut?[['analytics_opt_out',optOut]]:[])]);
 const on=(name,fn)=>{(listeners[name]??=[]).push(fn);};
 const element=tag=>{const e={tag,dataset:{},children:[],hidden:false,append(...v){this.children.push(...v);},setAttribute(){},addEventListener(n,f){this[n]=f;},querySelector(){return this.children.find(x=>x.tag==='button');},focus(){},remove(){this.removed=true;}};if(tag==='iframe')e.contentWindow={postMessage:(d,origin)=>posts.push({d,origin})};elements.push(e);return e;};
 const script={dataset:{ga4Id:allowed[host]||'G-E2V0Q9SJ9V',ga4Host:host,ga4Page:'https://'+host+path,ga4Title:title,...(exclude?{ga4Exclude:exclude}:{})},src:'https://'+host+'/analytics-assets/consent.mjs?v=test'};
 const document={documentElement:{lang:'en'},referrer:'https://www.google.com/search?q=SECRET',body:element('body'),getElementById:()=>null,querySelector:s=>s.startsWith('script[')?script:null,createElement:element,addEventListener:(n,f)=>{if(n==='click')clicks.push(f);}};
 Object.defineProperty(document,'cookie',{get:()=>'_ga=old; fleet_'+host.replaceAll('.','_')+'_ga=new; unrelated=keep',set:v=>cookies.push(v)});
 const funnels=[];
 const window={addEventListener:on,dataLayer:[],dispatchEvent:e=>{if(e.type==='fleet:funnel')funnels.push(e.detail);return true;}};window.self=window;window.top=window;
 window.gtag=function(){window.dataLayer.push(arguments);};
 const firstParty=[];const original=window.gtag;window.gtag=function(){firstParty.push(Array.from(arguments));original(...arguments);};
 const context={window,document,location:new URL('https://'+host+path+query),navigator:privacy,localStorage:{getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)},URL,URLSearchParams,Date,Set,CustomEvent:class{constructor(type,init){this.type=type;this.detail=init?.detail;}},installPublicEngagement:()=>{},campaignFields,businessEvent,publicAccountEntryPath,funnelName,bridgeTarget,sitereadySurface,shouldAllowGa4,contentGroupFor,keyConversionAction,cleanPublicDomain,allowed,affiliateAction,outboundAction,bpjOutboundAction,legacyEvent};
 vm.runInNewContext(consentSource.replaceAll('new URL(import.meta.url).search',"'?v=test'"),context);
 const frame=()=>elements.filter(e=>e.tag==='iframe'&&!e.removed).at(-1);
 const emit=(n,e)=>{for(const f of listeners[n]||[])f(e);};
 const click=value=>elements.find(e=>e.dataset.analyticsChoice===value)?.click();
 const handshake=()=>{const f=frame();emit('message',{source:f.contentWindow,origin:'https://'+host,data:{type:'fleet-ga4-ready'}});emit('message',{source:f.contentWindow,origin:'https://'+host,data:{type:'fleet-ga4-started'}});};
 const affiliateClick=()=>{const a={href:'https://www.amazon.de/s?k=SECRET&tag=getecoback-21',closest:s=>s==='#eb-herbst'?a:null};for(const f of clicks)f({isTrusted:true,target:{closest:()=>a}});window.gtag('event','affiliate_click',{source:'home-herbst',link_url:a.href});window.gtag('event','affiliate_click',{link_url:a.href});};
 const accountClick=({native=false,marked=true,trusted=true,href='https://'+host+'/auth/account?next=SECRET_NEXT&lang=en#SECRET_HASH'}={})=>{
  const a={href,matches:s=>marked&&native&&s==='[data-fleet-account-entry]',closest:s=>marked&&!native&&s==='.fleet-account-entry'?{}:null};
  for(const f of clicks)f({isTrusted:trusted,target:{closest:()=>a}});
 };
 const bridgeClick=({target='skillshield',href='https://agiscorecard.com/skillshield?utm_source=agiscorecard&utm_medium=referral&utm_campaign=matrix-bridge-web3',trusted=true}={})=>{
  const a={href,getAttribute:n=>n==='data-matrix-bridge'?target:null,matches:()=>false,closest:()=>null};
  for(const f of clicks)f({isTrusted:trusted,target:{closest:()=>a}});
 };
 const sitereadyClick=({surface='bpj_submit',href='https://siteready.agiscorecard.com/?utm_source=baipiaoji&utm_medium=tool_submit&utm_campaign=maker_funnel',trusted=true}={})=>{
  const a={href,getAttribute:n=>n==='data-siteready-cta'?surface:null,matches:()=>false,closest:()=>null};
  for(const f of clicks)f({isTrusted:trusted,target:{closest:()=>a}});
 };
 const outboundClick=({href='https://www.amazon.de/dp/B0D2Q8DF1M?tag=getecoback-21',slot='',dataSlot='',storeTag='',affEvent='',dataAff='',dataTool='',within='',trusted=true}={})=>{
  const zones={hero:'[data-eb-tp], .winter-picks, .eb-schnellcheck',table:'[data-winter-table], [data-winter-compare], #eb-models, table'};
  const attrs={'data-slot':dataSlot||null,'data-store-tag':storeTag||null,'data-affiliate-event':affEvent||null,'data-aff':dataAff||null,'data-tool':dataTool||null};
  const a={href,getAttribute:n=>attrs[n]??null,matches:()=>false,closest:s=>s==='[data-slot]'?(dataSlot?{getAttribute:n=>n==='data-slot'?dataSlot:null}:null):s==='[data-aff-slot]'?(slot?{getAttribute:n=>n==='data-aff-slot'?slot:null}:null):(zones[within]===s?{}:null)};
  for(const f of clicks)f({isTrusted:trusted,target:{closest:()=>a}});
 };
 const interact=(trusted=true)=>emit('pointerdown',{isTrusted:trusted});
 return {window,posts,cookies,store,frame,click,handshake,affiliateClick,accountClick,bridgeClick,sitereadyClick,outboundClick,interact,funnels,firstParty,emit,elements};
}
test('Shared and native account links emit one fixed entry action per trusted click without context',()=>{
 const f=fixture({host:'agiscorecard.com',query:'?private=SECRET_QUERY'});f.handshake();
 f.accountClick();f.accountClick({native:true});
 f.accountClick({trusted:false});f.accountClick({marked:false});
 f.accountClick({href:'https://other.example/auth/account'});f.accountClick({href:'https://agiscorecard.com/auth/google'});
 const hits=f.posts.filter(x=>x.d.type==='fleet-ga4-business');
 assert.equal(hits.length,2);assert(hits.every(x=>Object.keys(x.d.detail).join(',')==='name'&&x.d.detail.name==='fleet_account_entry'));
 assert(!JSON.stringify(f.posts).includes('SECRET'));
 f.click('denied');const n=f.posts.length;f.accountClick();assert.equal(f.posts.length,n);
});
test('Account entry stays excluded for BPJ existing tracking, unknown hosts, private routes and privacy signals',()=>{
 for(const config of [{host:'baipiaoji.com'},{host:'preview.example'},{path:'/auth/account'},{path:'/en/account.html'},{path:'/api/private'},{path:'/studio/quote-builder'}]) {
  const f=fixture(config);f.handshake();f.accountClick();assert.equal(f.posts.filter(x=>x.d.type==='fleet-ga4-business').length,0);
 }
 for(const config of [{choice:'denied'},{privacy:{doNotTrack:'1'}},{privacy:{globalPrivacyControl:true}},{privacy:{webdriver:true}},{query:'?__qa=1'}]) {
  const f=fixture(config);f.accountClick();assert.equal(f.posts.length,0);assert.equal(f.frame(),undefined);
 }
});
test('Consent runtime keeps D1 callbacks while exactly one GA affiliate action crosses the frame',()=>{
 const f=fixture({choice:'denied',query:'?utm_source=youtube&utm_medium=organic_video&utm_campaign=bpj-ai-service-01&private=SECRET'});
 f.affiliateClick();assert.equal(f.posts.length,0);assert.equal(f.firstParty.length,2);
 f.click('granted');f.handshake();f.affiliateClick();
 const business=f.posts.filter(x=>x.d.type==='fleet-ga4-business');
 assert.equal(business.length,1);assert.equal(business[0].d.detail.name,'affiliate:amazon:de:home-herbst');
 assert.equal(f.firstParty.length,4);assert(!JSON.stringify(f.posts).includes('SECRET'));
 const page=f.posts.find(x=>x.d.type==='fleet-ga4-page').d.data;
 assert.equal(page.campaign.campaign_source,'youtube');assert.equal(page.page,'https://getecoback.com/');assert.equal(page.referrer,'https://www.google.com/');
 f.click('denied');assert.equal(f.frame(),undefined);const n=f.posts.length;f.affiliateClick();assert.equal(f.posts.length,n);
 assert(f.cookies.some(x=>x.startsWith('fleet_getecoback_com_ga=')));assert(f.cookies.every(x=>!x.startsWith('unrelated=')));
});
test('Legacy fixed actions are bridged only after consent and never with user fields',()=>{
 const f=fixture({choice:'denied'});f.window.gtag('event','seal_fit',{len:99,customer:'SECRET'});
 f.click('granted');f.handshake();f.window.gtag('event','seal_fit',{len:55,customer:'SECRET'});f.window.gtag('event','unregistered_action',{private:'SECRET'});
 const hits=f.posts.filter(x=>x.d.type==='fleet-ga4-business');assert.equal(hits.length,1);assert.equal(hits[0].d.detail.name,'legacy:seal_fit');assert(!JSON.stringify(f.posts).includes('SECRET'));
 f.emit('storage',{key:'fleet_ga4_choice_v1',newValue:'denied'});assert.equal(f.frame(),undefined);
});
test('Stored decline and every probe/privacy signal prevent the Google frame',()=>{
 assert.equal(fixture({choice:'denied'}).frame(),undefined);
 for(const query of ['?ci=1','?__ci=1','?__probe=1','?qa=1','?__qa=1','?utm_source=verify'])assert.equal(fixture({choice:'granted',query}).frame(),undefined);
 for(const privacy of [{webdriver:true},{doNotTrack:'1'},{globalPrivacyControl:true},{userAgent:'FleetAnalyticsProbe/1.0'},{userAgent:'agi-site-fleet-heartbeat'},{userAgent:'Mozilla/5.0 (compatible; Googlebot/2.1)'},{userAgent:'Mozilla/5.0 Chrome-Lighthouse'}])assert.equal(fixture({choice:'granted',privacy}).frame(),undefined);
 assert(fixture({choice:'granted',privacy:{userAgent:'Mozilla/5.0 (Linux; Android 13; Cubot KingKong) Chrome/142.0.0.0 Mobile Safari/537.36'}}).frame());
});
test('Analytics Shield mark from the edge prevents the Google frame and every business action',()=>{
 for(const exclude of ['probe','automation','datacenter']){
  const f=fixture({choice:'granted',exclude,host:'source.agiscorecard.com',path:'/tradetwin'});
  f.interact();f.emit('fleet:business',{detail:{name:'tradetwin_scan_own'}});f.bridgeClick();
  assert.equal(f.frame(),undefined,exclude);assert.equal(f.posts.length,0,exclude);assert.equal(f.funnels.length,0,exclude);
 }
});
test('Canonical funnel events need a trusted interaction and a valid route-bound source',()=>{
 const f=fixture({host:'source.agiscorecard.com',path:'/tradetwin',query:'?private=SECRET_QUERY'});f.handshake();
 const names=()=>f.posts.filter(x=>x.d.type==='fleet-ga4-business').map(x=>x.d.detail.name);
 f.emit('fleet:business',{detail:{name:'tradetwin_scan_own'}});
 assert.deepEqual(names(),['tradetwin_scan_own'],'No funnel event before a trusted interaction');
 f.interact(false);f.emit('fleet:business',{detail:{name:'tradetwin_scan_own'}});
 assert.equal(names().filter(n=>n.startsWith('funnel:')).length,0,'Synthetic events never latch');
 f.interact();
 for(const name of ['tradetwin_scan_own','tradetwin_export_own','tradetwin_checkout_quote','tradetwin_fiat_demand','tradetwin_scan_demo','skillshield_scan_repo_own'])f.emit('fleet:business',{detail:{name}});
 assert.deepEqual(names().filter(n=>n.startsWith('funnel:')),['funnel:tradetwin_scan_own','funnel:tradetwin_export_own','funnel:tradetwin_checkout_quote','funnel:tradetwin_fiat_demand']);
 assert.deepEqual(f.funnels.map(x=>x.name),['scan_submit','tool_use_verified','checkout_quote_click','fiat_demand_click']);
 assert(f.posts.every(x=>x.d.type!=='fleet-ga4-business'||Object.keys(x.d.detail).join(',')==='name'));
 assert(!JSON.stringify(f.posts).includes('SECRET'));
 assert.deepEqual(businessEvent('source.agiscorecard.com','/tradetwin',{name:'funnel:tradetwin_scan_own'},allowed),{name:'scan_submit',tool_id:'tradetwin',funnel_source:'tradetwin_scan_own',human_verified:'yes',repeat:true});
 assert.equal(businessEvent('agiscorecard.com','/tradetwin',{name:'funnel:tradetwin_scan_own'},allowed),null,'Route binding still applies');
 assert.equal(businessEvent('source.agiscorecard.com','/tradetwin',{name:'funnel:tradetwin_scan_demo'},allowed),null,'Demo actions are not funnel events');
 assert.deepEqual(businessEvent('compute.agiscorecard.com','/',{name:'funnel:web3_own_run'},allowed),{name:'tool_use_verified',tool_id:'compute',funnel_source:'web3_own_run',human_verified:'yes',repeat:true});
 assert.equal(businessEvent('web3.agiscorecard.com','/',{name:'web3_own_run'},allowed),null,'Hub is not a tool');
 f.click('denied');const n=f.posts.length;f.emit('fleet:business',{detail:{name:'tradetwin_scan_own'}});assert.equal(f.posts.length,n);
});
test('Matrix bridge clicks are fixed targets on registered public pages after a trusted interaction',()=>{
 const f=fixture({host:'evidence.agiscorecard.com',path:'/'});f.handshake();
 const bridges=()=>f.posts.filter(x=>x.d.type==='fleet-ga4-business'&&x.d.detail.name.startsWith('bridge:')).map(x=>x.d.detail.name);
 f.bridgeClick();assert.deepEqual(bridges(),[],'No bridge event without prior interaction');
 f.interact();f.bridgeClick();f.bridgeClick({trusted:false});f.bridgeClick({target:'evil'});f.bridgeClick({href:'https://agiscorecard.com.evil.test/skillshield'});f.bridgeClick({target:'tradetwin',href:'https://agiscorecard.com/skillshield'});
 f.bridgeClick({target:'tradetwin',href:'https://source.agiscorecard.com/tradetwin/optical-transceivers-fiber-cables?utm_source=agiscorecard'});
 assert.deepEqual(bridges(),['bridge:skillshield','bridge:tradetwin']);
 assert.equal(JSON.stringify(f.funnels),JSON.stringify([{name:'matrix_bridge_click',tool:'skillshield'},{name:'matrix_bridge_click',tool:'tradetwin'}]));
 assert.deepEqual(businessEvent('evidence.agiscorecard.com','/',{name:'bridge:skillshield'},allowed),{name:'matrix_bridge_click',tool_id:'matrix-bridge',bridge_target:'skillshield',human_verified:'yes',repeat:true});
 assert.equal(businessEvent('evidence.agiscorecard.com','/members',{name:'bridge:skillshield'},allowed),null);
 assert.equal(businessEvent('preview.example','/',{name:'bridge:skillshield'},allowed),null);
 assert.equal(funnelName('tradetwin_scan_demo'),'');assert.equal(bridgeTarget('sourceradar','https://source.agiscorecard.com/mcp'),'sourceradar');
});
test('Outbound affiliate clicks are human-verified, slot-bound and never mix store tags',()=>{
 const f=fixture({host:'getecoback.com',path:'/guide/luftentfeuchter-gegen-schimmel.html'});f.handshake();
 const out=()=>f.posts.filter(x=>x.d.type==='fleet-ga4-business'&&x.d.detail.name.startsWith('outbound:')).map(x=>x.d.detail.name);
 f.outboundClick({slot:'hero_quickpick'});assert.deepEqual(out(),[],'No outbound event before a trusted interaction');
 f.interact(false);f.outboundClick({slot:'hero_quickpick'});assert.deepEqual(out(),[],'Synthetic interactions never latch');
 f.interact();
 f.outboundClick({dataSlot:'product_card',storeTag:'getecoback-21',affEvent:'affiliate_outbound_click'});
 f.outboundClick({within:'hero'});f.outboundClick({within:'table'});
 f.outboundClick({slot:'bounty',href:'https://www.amazon.de/prime?tag=getecoback-21'});
 f.outboundClick({href:'https://www.amazon.de/s?k=Bosch+Dry+4000&tag=getecoback-21',dataSlot:'catalog_card',storeTag:'getecoback-21',affEvent:'affiliate_outbound_click'});
 f.outboundClick({slot:'evil_slot'});
 f.outboundClick({dataSlot:'product_card',storeTag:'ecoback0d-20',affEvent:'affiliate_outbound_click'});
 f.outboundClick({dataSlot:'product_card',storeTag:'getecoback-21',affEvent:'evil_event'});
 f.outboundClick({href:'https://www.amazon.com/dp/B000KN4DQ4?tag=getecoback-21'});f.outboundClick({href:'https://www.amazon.de/dp/B0D2Q8DF1M?tag=ecoback0d-20'});
 f.outboundClick({href:'https://www.amazon.de/dp/B0D2Q8DF1M'});f.outboundClick({trusted:false});
 assert.deepEqual(out(),['outbound:amazon:de:product_card:dp','outbound:amazon:de:hero_quickpick:dp','outbound:amazon:de:comparison_table:dp','outbound:amazon:de:bounty:search','outbound:amazon:de:catalog_card:search','outbound:amazon:de:inline:dp']);
 assert(f.posts.filter(x=>x.d.type==='fleet-ga4-business').every(x=>Object.keys(x.d.detail).join(',')==='name'));
 assert(f.funnels.length===6&&f.funnels.every(x=>x.name==='affiliate_outbound_click'));
 assert.deepEqual(businessEvent('getecoback.com','/guide/luftentfeuchter-gegen-schimmel.html',{name:'outbound:amazon:de:hero_quickpick:dp'},allowed),
  {name:'affiliate_outbound_click',merchant:'amazon',market:'de',store_tag:'getecoback-21',site:'getecoback.com',slug:'guide/luftentfeuchter-gegen-schimmel',slot:'hero_quickpick',destination_type:'dp',human_verified:'yes',repeat:true});
 assert.deepEqual(businessEvent('thedollscout.com','/shop/display-cases',{name:'outbound:amazon:us:guide_exit:search'},allowed),
  {name:'affiliate_outbound_click',merchant:'amazon',market:'us',store_tag:'ecoback0d-20',site:'thedollscout.com',slug:'shop/display-cases',slot:'guide_exit',destination_type:'search',human_verified:'yes',repeat:true});
 assert.equal(businessEvent('thedollscout.com','/en/smiski-checklist',{name:'outbound:amazon:us:inline'},allowed).store_tag,'ecoback0d-20');
 assert.equal(businessEvent('thedollscout.com','/',{name:'outbound:amazon:us:evil:dp'},allowed),null);
 assert.equal(businessEvent('thedollscout.com','/',{name:'outbound:amazon:us:inline:evil'},allowed),null);
 assert.equal(businessEvent('agiscorecard.com','/',{name:'outbound:amazon:us:inline:dp'},allowed),null,'Only the two affiliate sites');
 assert.equal(businessEvent('getecoback.com','/members/x',{name:'outbound:amazon:de:inline:dp'},allowed),null,'Private routes excluded');
 assert.equal(businessEvent('getecoback.com','/',{name:'outbound:amazon:de:inline:dp',slug:'x'},allowed),null,'No extra fields');
 assert.equal(outboundAction('https://www.amazon.com/s?k=Luftentfeuchter&tag=getecoback-21','inline'),null);
 for(const config of [{privacy:{webdriver:true}},{privacy:{doNotTrack:'1'}},{query:'?__probe=1'},{exclude:'automation'},{choice:'denied'}]){
  const g=fixture({...config,host:'getecoback.com',path:'/'});try{g.handshake();}catch{}g.interact();g.outboundClick({slot:'hero_quickpick'});
  assert.equal(g.posts.filter(x=>x.d.type==='fleet-ga4-business').length,0,JSON.stringify(config));
 }
});
test('Analytics edge assets bypass private tool policies narrowly, not for arbitrary files',async()=>{
 assert(isAnalyticsPath('/analytics-assets/frame'));
 assert(!isAnalyticsPath('/analytics-assets/../../members.html'));assert(!isAnalyticsPath('/analytics-assets/private.json'));
 let requested;
 const response=await analyticsResponse(new Request('https://rfqdesk.agiscorecard.com/analytics-assets/frame.html?v=1'),{ASSETS:{fetch:async r=>{requested=r.url;return new Response('empty frame');}}},'rfqdesk');
 assert.equal(requested,'https://rfqdesk.agiscorecard.com/rfqdesk/analytics-assets/frame.html');
 assert.match(response.headers.get('Cache-Control'),/no-transform/);assert.match(response.headers.get('Content-Security-Policy'),/frame-ancestors 'self'/);assert.equal(response.headers.get('X-Frame-Options'),'SAMEORIGIN');
});

test('New visitors start automatically without a consent panel or stored choice',()=>{
 const f=fixture();assert(f.frame());assert(!f.elements.some(e=>e.id==='fleet-analytics-choice'));
 assert.equal(f.store.size,0);f.handshake();
 assert.equal(f.posts.filter(x=>x.d.type==='fleet-ga4-page').length,1);
 f.click('denied');assert.equal(f.frame(),undefined);assert.equal(f.store.get('fleet_ga4_choice_v1'),'denied');
 f.click('granted');f.handshake();assert.equal(f.posts.filter(x=>x.d.type==='fleet-ga4-page').at(-1).d.data.sendPageView,false);
});

test('Laundry bridge is route-bound, opt-out aware and sends no input data',()=>{
 const path='/en/guide/dehumidifier-drying-clothes-cost.html';
 const germanPath='/waeschetrockner-oder-luftentfeuchter.html';
 assert.deepEqual(businessEvent('getecoback.com',germanPath,{name:'eco_laundry_single_calculate'}),{name:'laundry_single_calculate',tool_id:'laundry-single-cost',repeat:true});
 assert.equal(businessEvent('getecoback.com',path,{name:'eco_laundry_single_calculate'}),null);
 assert.equal(businessEvent('getecoback.com',germanPath,{name:'eco_laundry_single_calculate',kwh:1.8}),null);
 assert.deepEqual(businessEvent('getecoback.com',path,{name:'eco_laundry_compare'}),{name:'laundry_compare',tool_id:'laundry-cost',repeat:true});
 assert.equal(businessEvent('getecoback.com','/members.html',{name:'eco_laundry_compare'}),null);
 assert.equal(businessEvent('getecoback.com',path,{name:'eco_laundry_compare',kwh:123}),null);
 const f=fixture({choice:'denied',path});
 f.emit('fleet:business',{detail:{name:'eco_laundry_compare'}});assert.equal(f.posts.length,0);
 f.click('granted');f.handshake();
 for(const action of ['example','compare','export'])f.emit('fleet:business',{detail:{name:'eco_laundry_'+action}});
 const hits=f.posts.filter(x=>x.d.type==='fleet-ga4-business');
 assert.deepEqual(hits.map(x=>x.d.detail.name),['eco_laundry_example','eco_laundry_compare','eco_laundry_export']);
 assert(hits.every(x=>Object.keys(x.d.detail).join(',')==='name'));
 f.click('denied');const n=f.posts.length;f.emit('fleet:business',{detail:{name:'eco_laundry_compare'}});assert.equal(f.posts.length,n);
});

test('TDS native tool actions are confined to public tool URLs and have no user data', () => {
 for (const action of ['tds_suite_complete','tds_suite_example','tds_suite_export']) {
  const allowedPath = '/de/ai-tools/plan-display-fit';
  assert.deepEqual(businessEvent('thedollscout.com', allowedPath, {name:action}),
    {name:action,tool_id:'plan-display-fit',repeat:true});
  for (const path of ['/de/ai-tools','/api/home-mcp','/ai-tools/room?name=user','/ai-tools/room%2Dfit']) {
   assert.equal(businessEvent('thedollscout.com',path,{name:action}), null);
  }
  assert.equal(businessEvent('thedollscout.com',allowedPath,{name:action,input:'private'}), null);
  assert.equal(businessEvent('preview.example',allowedPath,{name:action}), null);
 }
});

test('SiteReady audit CTA and BPJ partner outbound clicks require trusted interaction and sanitize context', () => {
 const bpj = fixture({host:'baipiaoji.com', path:'/submit.html', query:'?private=SECRET'}); bpj.handshake();
 const srNames = () => bpj.posts.filter(x => x.d.type === 'fleet-ga4-business' && x.d.detail.name.startsWith('siteready:')).map(x => x.d.detail.name);
 bpj.sitereadyClick({surface:'bpj_submit'});
 assert.deepEqual(srNames(), [], 'No SiteReady event before trusted interaction');
 bpj.interact();
 bpj.sitereadyClick({surface:'bpj_submit'});
 bpj.sitereadyClick({surface:'evil_surface'});
 bpj.sitereadyClick({surface:'bpj_submit', href:'https://evil.example/'});
 bpj.sitereadyClick({surface:'bpj_claim', trusted:false});
 bpj.outboundClick({href:'https://cursor.com/?ref=bpj', dataAff:'1', dataTool:'cursor', dataSlot:'product_card'});
 assert.deepEqual(srNames(), ['siteready:bpj_submit']);
 assert.deepEqual(bpj.posts.filter(x => x.d.type === 'fleet-ga4-business' && x.d.detail.name.startsWith('outbound:')).map(x => x.d.detail.name), ['outbound:bpj:product_card']);
 assert.deepEqual(businessEvent('baipiaoji.com', '/submit.html', {name:'siteready:bpj_submit'}, allowed), {
  name:'siteready_audit_cta_click', tool_id:'siteready-ai', slot:'bpj_submit', site:'baipiaoji.com', human_verified:'yes', repeat:true
 });
 assert.deepEqual(businessEvent('permit.agiscorecard.com', '/', {name:'siteready:web3_banner'}, allowed), {
  name:'siteready_audit_cta_click', tool_id:'siteready-ai', slot:'web3_banner', site:'permit.agiscorecard.com', human_verified:'yes', repeat:true
 });
 assert.deepEqual(businessEvent('baipiaoji.com', '/tools/cursor.html', {name:'outbound:bpj:product_card'}, allowed), {
  name:'affiliate_outbound_click', merchant:'partner', site:'baipiaoji.com', slug:'tools/cursor', slot:'product_card', destination_type:'outbound', human_verified:'yes', repeat:true
 });
 assert.equal(businessEvent('baipiaoji.com', '/account.html', {name:'siteready:bpj_submit'}, allowed), null);
 assert.equal(businessEvent('baipiaoji.com', '/submit.html', {name:'siteready:evil'}, allowed), null);
 assert(!JSON.stringify(bpj.posts).includes('SECRET'));
});

test('Net-funnel GA4 guard blocks preview hosts, headless UAs, ?ci_audit=1, and analytics_opt_out=1', () => {
 for (const host of ['localhost', '127.0.0.1', 'aiyangmao.pages.dev', 'preview.pages.dev', 'staging.workers.dev']) {
  assert.equal(shouldAllowGa4({hostname: host, expectedHost: host, id: 'G-H79D948F4Z', allowed, strictRegistry: true}), false, host);
  assert.equal(fixture({host}).frame(), undefined, host);
 }
 for (const ua of [
  'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/131.0.0.0 Safari/537.36',
  'Mozilla/5.0 Playwright/1.49',
  'Mozilla/5.0 Puppeteer/23.0',
  'Mozilla/5.0 PhantomJS/2.1.1',
 ]) {
  assert.equal(fixture({host:'baipiaoji.com', privacy:{userAgent:ua}}).frame(), undefined, ua);
 }
 assert.equal(fixture({host:'baipiaoji.com', query:'?ci_audit=1'}).frame(), undefined);
 assert.equal(fixture({host:'baipiaoji.com', optOut:'1'}).frame(), undefined);
 for (const framePath of ['/analytics-assets/frame.html', '/analytics-assets/frame', '/analytics-assets/consent.mjs']) {
  assert.equal(shouldAllowGa4({hostname:'agiscorecard.com', expectedHost:'agiscorecard.com', id:'G-FZXLMBB5QB', allowed, pathname:framePath, userAgent:'Mozilla/5.0 Chrome/142.0', strictRegistry:true}), false, framePath);
 }
 assert.match(fs.readFileSync(new URL('collector.mjs', import.meta.url), 'utf8'), /gtag\('set',\{page_location:url\.href,page_title:data\.title,page_referrer:data\.referrer\}\)/);
 assert.equal(shouldAllowGa4({hostname:'baipiaoji.com', expectedHost:'baipiaoji.com', id:'G-H79D948F4Z', allowed, userAgent:'Mozilla/5.0 Chrome/142.0', strictRegistry:true}), true);
 assert.equal(contentGroupFor('baipiaoji.com', '/c/coding'), 'ai_quota_hub');
 assert.equal(contentGroupFor('baipiaoji.com', '/manju/'), 'zhenxuan_drama');
 assert.equal(contentGroupFor('baipiaoji.com', '/en/ai-video/'), 'zhenxuan_drama');
 assert.equal(contentGroupFor('baipiaoji.com', '/studio/pdf-tools'), 'bpj_studio');
 const f = fixture({host:'baipiaoji.com', path:'/manju/'}); f.handshake();
 assert.equal(f.posts.find(x => x.d.type === 'fleet-ga4-page').d.data.contentGroup, 'zhenxuan_drama');
 // Verify expanded cross-engine bridge targets on agiscorecard.com BOFU pills
 assert.deepEqual(businessEvent('agiscorecard.com', '/aschenbrenner-q3-2026-letter', {name:'bridge:sourceradar'}, allowed), {
  name:'matrix_bridge_click', tool_id:'matrix-bridge', bridge_target:'sourceradar', human_verified:'yes', repeat:true
 });
 assert.deepEqual(businessEvent('agiscorecard.com', '/progress-index', {name:'bridge:baipiaoji'}, allowed), {
  name:'matrix_bridge_click', tool_id:'matrix-bridge', bridge_target:'baipiaoji', human_verified:'yes', repeat:true
 });
});

test('Four standardized GA4 key conversion events require human interaction and emit sanitized params', () => {
 assert.deepEqual(
  businessEvent('baipiaoji.com', '/c/coding.html', {name:'key:siteready_audit_launch:homepage_launchpad:siteready.agiscorecard.com'}, allowed),
  {name:'siteready_audit_launch', content_group:'ai_quota_hub', source_page:'/c/coding', target_domain:'siteready.agiscorecard.com', slot_position:'homepage_launchpad', human_verified:'yes', repeat:true}
 );
 assert.deepEqual(
  businessEvent('baipiaoji.com', '/c/api', {name:'key:tool_submit_verified:submit_drawer:baipiaoji.com'}, allowed),
  {name:'tool_submit_verified', content_group:'ai_quota_hub', source_page:'/c/api', target_domain:'baipiaoji.com', slot_position:'submit_drawer', human_verified:'yes', repeat:true}
 );
 assert.deepEqual(
  businessEvent('baipiaoji.com', '/submit.html', {name:'key:fast_track_checkout_click:submit_page:creem.io'}, allowed),
  {name:'fast_track_checkout_click', content_group:'maker_funnel', source_page:'/submit', target_domain:'creem.io', slot_position:'submit_page', human_verified:'yes', repeat:true}
 );
 assert.deepEqual(
  businessEvent('baipiaoji.com', '/submit.html', {name:'key:badge_verified_fasttrack:submit_page:baipiaoji.com'}, allowed),
  {name:'badge_verified_fasttrack', content_group:'maker_funnel', source_page:'/submit', target_domain:'baipiaoji.com', slot_position:'submit_page', human_verified:'yes', repeat:true}
 );
 assert.deepEqual(
  businessEvent('baipiaoji.com', '/coding-quota-board.html', {name:'key:quota_vendor_outbound:quota_board:cursor.com'}, allowed),
  {name:'quota_vendor_outbound', content_group:'ai_quota_hub', source_page:'/coding-quota-board', target_domain:'cursor.com', slot_position:'quota_board', human_verified:'yes', repeat:true}
 );
 // Reject private routes, evil slots, localhost/IP target domains, and unverified synthetic dispatches
 assert.equal(businessEvent('baipiaoji.com', '/account', {name:'key:tool_submit_verified:submit_drawer:baipiaoji.com'}, allowed), null);
 assert.equal(businessEvent('baipiaoji.com', '/account', {name:'key:badge_verified_fasttrack:submit_page:baipiaoji.com'}, allowed), null);
 assert.equal(businessEvent('baipiaoji.com', '/', {name:'key:tool_submit_verified:evil_slot:baipiaoji.com'}, allowed), null);
 assert.equal(businessEvent('baipiaoji.com', '/', {name:'key:quota_vendor_outbound:product_card:127.0.0.1'}, allowed), null);
 assert.equal(keyConversionAction('quota_vendor_outbound', {targetDomain:'http://localhost:3000', slotPosition:'product_card'}), null);

 const bpj = fixture({host:'baipiaoji.com', path:'/c/coding.html'}); bpj.handshake();
 const keyPosts = () => bpj.posts.filter(x => x.d.type === 'fleet-ga4-business' && x.d.detail.name.startsWith('key:')).map(x => x.d.detail.name);
 // Pre-interaction synthetic dispatch of tool_submit_verified is blocked
 bpj.emit('fleet:business', {detail:{name:'key:tool_submit_verified:submit_drawer:baipiaoji.com'}});
 assert.deepEqual(keyPosts(), []);
 bpj.interact();
 bpj.emit('fleet:business', {detail:{name:'key:tool_submit_verified:submit_drawer:baipiaoji.com'}});
 bpj.emit('fleet:business', {detail:{name:'key:badge_verified_fasttrack:submit_drawer:baipiaoji.com'}});
 bpj.sitereadyClick({surface:'bpj_launchpad', href:'https://siteready.agiscorecard.com/?url=https%3A%2F%2Fexample.com&utm_source=bpj&utm_medium=prescan'});
 bpj.outboundClick({href:'https://cursor.com/pricing', dataTool:'cursor', dataSlot:'quota_board'});
 assert.deepEqual(keyPosts(), [
  'key:tool_submit_verified:submit_drawer:baipiaoji.com',
  'key:badge_verified_fasttrack:submit_drawer:baipiaoji.com',
  'key:siteready_audit_launch:homepage_launchpad:siteready.agiscorecard.com',
  'key:quota_vendor_outbound:quota_board:cursor.com',
 ]);
 bpj.sitereadyClick({surface:'bpj_launchpad', href:'https://siteready-eu.com/?url=https%3A%2F%2Fexample.com&utm_source=bpj&utm_medium=prescan'});
 assert.equal(keyPosts().at(-1), 'key:siteready_audit_launch:homepage_launchpad:siteready-eu.com');
 assert.equal(sitereadySurface('agi_banner', 'https://siteready-eu.com/ai-agent-readiness-checker'), 'agi_banner');
 assert.equal(bpjOutboundAction('https://siteready-eu.com/pricing', 'product_card'), null);
 assert.deepEqual(campaignFields('?utm_source=bpj&utm_medium=prescan'), {campaign_source:'bpj', campaign_medium:'prescan'});
});

