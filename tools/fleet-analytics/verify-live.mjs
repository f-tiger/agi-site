import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {verifyPublishedAsset} from './verify-asset.mjs';
import {SHIELD_HEADER,probeHeaders} from './shield.mjs';

const registry=JSON.parse(fs.readFileSync(new URL('registry.json',import.meta.url),'utf8'));
const staticRegistry=Object.fromEntries(Object.entries(registry).filter(([,c])=>!c.external));
const rawArgs=process.argv.slice(2);
const siteArg=rawArgs.find(a=>!a.startsWith('--'));
const targetSites=(!siteArg||siteArg==='all')?Object.keys(registry):[siteArg];
for(const s of targetSites)assert(registry[s],'Pass a site key from registry.json: '+s);

const names=['consent.mjs','collector.mjs','consent.css','frame.html','frame-loader.mjs','business.mjs','legacy.mjs','campaign.mjs','engagement.mjs'];
const local=names.map(n=>fs.readFileSync(new URL(n,import.meta.url)));
const staticRegistryBuf=Buffer.from(JSON.stringify(staticRegistry,null,2)+'\n');
const version=createHash('sha256').update(Buffer.concat([...local,staticRegistryBuf])).digest('hex').slice(0,12);
assert.equal(version,'8f23635de1cb','Static analytics release hash drifted: '+version);
const allowed=Object.fromEntries(Object.values(staticRegistry).flatMap(c=>c.hosts.map(h=>[h,c.id])));
const FOREIGN_FLEET_IDS=['G-E2V0Q9SJ9V','G-H79D948F4Z','G-2SEHFY33H8','G-0Z9Z1D3R98'];

async function read(host,path,{allowedStatuses=[200],withProbeQuery=true}={}){
 const origin='https://'+host,url=new URL(path,origin);assert.equal(url.origin,origin);
 if(withProbeQuery)url.searchParams.set('__probe','1');
 let failure;
 for(let attempt=0;attempt<4;attempt++){
  try{
   // Every live check announces itself (UA + X-Agi-Probe + DNT) so shielded edges never
   // let this verification traffic reach GA4 or first-party business counts.
   const r=await fetch(url,{headers:probeHeaders('fleet analytics release verification'),signal:AbortSignal.timeout(25000)});
   if(allowedStatuses.includes(r.status))return {status:r.status,text:await r.text(),headers:r.headers};
   failure=new Error(url.pathname+' returned HTTP '+r.status);
  }catch(error){failure=error;}
  if(attempt<3)await new Promise(resolve=>setTimeout(resolve,5000));
 }
 throw failure;
}

async function verifyExternalSsrSite(site,cfg){
 const results=[];
 const allowedIds=new Set([cfg.id,'G-FZXLMBB5QB']);
 for(const host of cfg.hosts){
  const publicRoutes=cfg.publicRoutes||['/'];
  assert(publicRoutes.length>0,'Empty publicRoutes for '+site);
  const chunkPaths=new Set();
  const dynamicSamples={
   '/check/[domain]':'/check/example.com',
   '/scorecard/eu-audit/[domain]':'/scorecard/eu-audit/example.com',
   '/eu-battery/guides/[locale]/[slug]':'/eu-battery/guides/en/lmt-ebike-battery-passport-2027',
  };
  for(const route of publicRoutes){
   const probeRoute=dynamicSamples[route]||route;
   assert(!probeRoute.includes('['),'Unmapped dynamic route template for '+site+': '+route);
   const page=await read(host,probeRoute);
   assert.equal(page.status,200,host+probeRoute);
   for(const fid of FOREIGN_FLEET_IDS)assert(!page.text.includes(fid),`Foreign GA4 ID ${fid} leaked on ${host}${probeRoute}`);
   for(const m of page.text.matchAll(/src="(\/_next\/static\/chunks\/[^"]+\.js)"/g))chunkPaths.add(m[1]);
  }
  assert(chunkPaths.size>0,'No Next.js client chunks discovered on '+host);
  const bundleIds=new Set();
  await Promise.all([...chunkPaths].map(async chunkPath=>{
   const chunk=await read(host,chunkPath,{withProbeQuery:false});
   for(const m of chunk.text.matchAll(/\bG-[A-Z0-9]{8,12}\b/g))bundleIds.add(m[0]);
  }));
  assert(bundleIds.has(cfg.id),`Expected dedicated GA4 ID ${cfg.id} in client bundle on ${host}, found: ${[...bundleIds].join(',')}`);
  for(const id of bundleIds){
   assert(!FOREIGN_FLEET_IDS.includes(id),`Foreign fleet GA4 ID ${id} in client bundle on ${host}`);
   assert(allowedIds.has(id),`Unexpected GA4 ID ${id} in client bundle on ${host}`);
  }

  // Statutory EU 2023/1542 GS1 Digital Link customer-document exclusion check (/01/*)
  const dppProbeRoute='/01/04260000000012/21/DEMO-SN-001';
  const dppPage=await read(host,dppProbeRoute,{allowedStatuses:[200,404],withProbeQuery:false});
  const setCookies=typeof dppPage.headers.getSetCookie==='function'?dppPage.headers.getSetCookie():(dppPage.headers.get('set-cookie')?[dppPage.headers.get('set-cookie')]:[]);
  assert.equal(setCookies.length,0,`Set-Cookie forbidden on statutory DPP route ${host}${dppProbeRoute}`);
  assert(!dppPage.text.includes('googletagmanager.com/gtag/js'),`gtag/js forbidden on statutory DPP route ${host}${dppProbeRoute}`);
  assert(!dppPage.text.includes(cfg.id)&&!dppPage.text.includes('G-FZXLMBB5QB'),`GA4 ID forbidden on statutory DPP route ${host}${dppProbeRoute}`);
  assert(!dppPage.text.includes('fonts.googleapis.com'),`External Google Fonts forbidden on statutory DPP route ${host}${dppProbeRoute}`);

  const dppChunks=[...new Set([...dppPage.text.matchAll(/src="(\/_next\/static\/chunks\/[^"]+\.js)"/g)].map(m=>m[1]))];
  await Promise.all(dppChunks.map(async chunkPath=>{
   const chunk=await read(host,chunkPath,{withProbeQuery:false});
   assert(!chunk.text.includes('googletagmanager.com/gtag/js'),`gtag/js leaked in DPP chunk ${chunkPath}`);
   assert(!chunk.text.includes(cfg.id)&&!chunk.text.includes('G-FZXLMBB5QB'),`GA4 ID leaked in DPP chunk ${chunkPath}`);
  }));

  results.push({
   host,
   runtime:cfg.runtime,
   liveRoutesVerified:publicRoutes.length,
   clientBundleIds:[...bundleIds].sort(),
   excludedDppVerified:dppProbeRoute,
   excludedDppStatus:dppPage.status,
  });
 }
 return {site,version,hosts:results,ga4BackendReceipt:'not-tested'};
}

async function verifyStaticSite(site,cfg){
 const results=[];
 for(const host of cfg.hosts){
  let report=JSON.parse((await read(host,'/analytics-assets/coverage.json')).text);
  for(let attempt=0;report.version!==version&&attempt<6;attempt++){
   await new Promise(resolve=>setTimeout(resolve,5000));
   report=JSON.parse((await read(host,'/analytics-assets/coverage.json')).text);
  }
  assert.equal(report.site,site);assert.equal(report.measurementId,cfg.id);
  assert.deepEqual(report.hosts,cfg.hosts);assert.equal(report.version,version,'Production analytics release is stale: '+host);
  await Promise.all(names.map((name,i)=>verifyPublishedAsset({host,name,version,expected:local[i].toString(),read})));
  const registryText=(await read(host,'/analytics-assets/registry.mjs')).text;
  assert.deepEqual(JSON.parse(registryText.replace(/^export const allowed = /,'').replace(/;\s*$/,'')),allowed,host+'/registry.mjs');
  const all=[...new Set(report.records.filter(r=>r.mode==='consent'&&new URL(r.url).hostname===host).map(r=>r.url))].sort();
  assert(all.length>0,'Empty coverage for '+host);
  // Build scans every output; live checks every host and shared asset, plus a
  // bounded deterministic spread of routes and important template families.
  const chosen=new Set(all.length<=80||rawArgs.includes('--all')?all:[]);
  if(!chosen.size){
   for(let i=0;i<48;i++)chosen.add(all[Math.floor(i*(all.length-1)/47)]);
   const groups=new Set();
   for(const url of all){
    const path=new URL(url).pathname,group=path.split('/').slice(0,3).join('/');
    if((/^\/$|\/privacy|\/legal|\/workbench\/?$|\/earn$|stromtarif-werkstatt|\/datenschutz|\/start/.test(path))||(!groups.has(group)&&groups.size<24)){chosen.add(url);groups.add(group);}
   }
  }
  const routes=[...chosen];let next=0,shielded=0,retired410=0;
  await Promise.all(Array.from({length:6},async()=>{while(next<routes.length){
   const route=routes[next++];let page=await read(host,route,{allowedStatuses:[200,410]}),html=page.text;
   if(page.status===410){
    assert(!/<script\b[^>]*src=["']https:\/\/(?:www\.)?googletagmanager\.com\/gtag\/js/.test(html),'Legacy Google loader on 410 tombstone: '+route);
    retired410++;
    continue;
   }
   // An edge may serve the new manifest before replacing a cached HTML page.
   // Retry that version transition briefly; never accept missing/wrong tags.
   for(let attempt=0;!html.includes('/analytics-assets/consent.mjs?v='+version)&&attempt<6;attempt++){
    if((html.match(/src="\/analytics-assets\/consent\.mjs\?v=/g)||[]).length>1)break;
    await new Promise(resolve=>setTimeout(resolve,5000));
    page=await read(host,route,{allowedStatuses:[200,410]});html=page.text;
    if(page.status===410)break;
   }
   if(page.status===410){
    assert(!/<script\b[^>]*src=["']https:\/\/(?:www\.)?googletagmanager\.com\/gtag\/js/.test(html),'Legacy Google loader on 410 tombstone: '+route);
    retired410++;
    continue;
   }
   // Informational: shielded edges answer probes with a marked (not removed) loader.
   if(page.headers.get(SHIELD_HEADER)==='probe'&&html.includes('data-ga4-exclude="probe"'))shielded++;
   assert.equal((html.match(/src="\/analytics-assets\/consent\.mjs\?v=/g)||[]).length,1,route);
   assert(html.includes('data-ga4-id="'+cfg.id+'"'),route);
   assert(html.includes('data-ga4-host="'+host+'"'),route);
   assert(html.includes('/analytics-assets/consent.mjs?v='+version),route);
   assert(!/<script\b[^>]*src=["']https:\/\/(?:www\.)?googletagmanager\.com\/gtag\/js/.test(html),'Legacy Google loader: '+route);
  }}));
  assert(routes.length-retired410>0,'Zero live HTTP 200 routes verified on '+host);
  results.push({host,buildCoveredRoutes:all.length,liveRoutesVerified:routes.length-retired410,retired410Routes:retired410,probeShieldedRoutes:shielded});
 }
 return {site,version,hosts:results,ga4BackendReceipt:'not-tested'};
}

const reports=[];
for(const s of targetSites){
 const cfg=registry[s];
 reports.push(cfg.external?await verifyExternalSsrSite(s,cfg):await verifyStaticSite(s,cfg));
}
if(reports.length===1){
 console.log(JSON.stringify(reports[0]));
}else{
 console.log(JSON.stringify({mode:'all',version,sites:reports,ga4BackendReceipt:'not-tested'}));
}
