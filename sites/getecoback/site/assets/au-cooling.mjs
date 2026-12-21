const f=(n,d=2)=>n.toLocaleString('en-AU',{minimumFractionDigits:d,maximumFractionDigits:d});
const event=name=>!window.__ecoToolExample&&window.dispatchEvent(new CustomEvent('fleet:business',{detail:{name:'legacy:'+name}}));
const costRoots=document.querySelectorAll('[data-au-cost]');
let latestSummary=null;
let shareTracked=false;
const canTrackShare=()=>{
 if(shareTracked||window.__ecoToolExample)return false;
 try{
  const h=location.hostname.toLowerCase();
  if(h!=='getecoback.com')return false;
  if(navigator.webdriver||navigator.doNotTrack==='1'||navigator.globalPrivacyControl===true)return false;
  const q=new URLSearchParams(location.search);
  if(['ci','__ci','__probe','qa','__qa'].some(k=>q.has(k))||q.get('utm_source')==='verify')return false;
  if(localStorage.getItem('fleet_ga4_choice_v1')==='denied')return false;
 }catch{return false;}
 return true;
};
const recordShare=()=>{
 if(!canTrackShare())return;
 shareTracked=true;
 try{
  const payload=JSON.stringify({n:'share',p:location.pathname,r:'',m:{src:'au_cooling_copy'}});
  if(navigator.sendBeacon){navigator.sendBeacon('/api/ev',new Blob([payload],{type:'text/plain'}));}
  else{fetch('/api/ev',{method:'POST',keepalive:true,headers:{'Content-Type':'text/plain'},body:payload}).catch(()=>{});}
 }catch{}
};
if(costRoots.length){
 const {calculate}=await import('./au-cooling-math.mjs'+new URL(import.meta.url).search);
 for(const root of costRoots){
  const form=root.querySelector('form'),result=root.querySelector('[data-result]'),error=root.querySelector('[data-error]'),download=root.querySelector('[data-export]'),seen=new Set();let latest=null,started=false;
  const reset=()=>{latest=null;latestSummary=null;result.hidden=true;download.hidden=true;error.textContent='';};
  form.addEventListener('input',()=>{reset();if(!started&&!window.__ecoToolExample){started=true;event('tool_start');}});form.addEventListener('change',reset);
  form.addEventListener('submit',ev=>{ev.preventDefault();reset();if(!form.reportValidity())return;
   const data=Object.fromEntries(new FormData(form)),own=data.own==='on';delete data.own;
   try{const r=calculate(data),lines=[own?'Your checked inputs · scenario estimate':'Illustrative example · not a measurement',`Daily electricity: ${f(r.dailyKwh,3)} kWh`,`Daily usage cost: AUD ${f(r.dailyAud,3)}`,`Selected period: ${f(r.periodKwh,3)} kWh · AUD ${f(r.periodAud)}`,'Usage charges only. Supply and demand charges, purchase and installation are excluded. The same daily schedule and average input power are assumed.'];
    result.replaceChildren(...lines.map(t=>{const p=document.createElement('p');p.textContent=t;return p;}));result.hidden=false;if(!window.__ecoToolExample)result.focus();download.hidden=false;
    latestSummary=lines.slice(0,4);
    latest={own,text:[document.title,...lines,'','Inputs:',...Object.entries(data).map(([k,v])=>form.elements[k].closest('label').childNodes[0].textContent.trim()+': '+v),'','Source: '+document.querySelector('link[rel=canonical]').href].join('\n')};
    const signature=JSON.stringify(data);if(own&&!seen.has(signature)){seen.add(signature);event('tool_complete');}
   }catch(e){error.textContent=e.message;}
  });
  download.addEventListener('click',()=>{if(!latest)return;const u=URL.createObjectURL(new Blob([latest.text],{type:'text/plain;charset=utf-8'})),a=document.createElement('a');a.href=u;a.download='ecoback-australia-cooling-cost.txt';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);if(latest.own)event('tool_export');});root.dataset.ready='true';
 }
}
const canonicalUrl=()=>{
 const link=document.querySelector('link[rel="canonical"]');
 if(link?.href)return link.href;
 return location.origin+location.pathname;
};
const buildShareText=()=>{
 const url=canonicalUrl();
 if(latestSummary)return [document.title,...latestSummary,'Source: '+url].join('\n');
 const desc=document.querySelector('meta[name="description"]')?.content||'';
 return [document.title,desc,'Source: '+url].filter(Boolean).join('\n');
};
const copyFallback=text=>{
 try{
  const ta=document.createElement('textarea');
  ta.value=text;ta.setAttribute('readonly','');
  ta.style.position='fixed';ta.style.opacity='0';
  document.body.appendChild(ta);ta.select();
  const ok=document.execCommand('copy');
  document.body.removeChild(ta);
  return !!ok;
 }catch{return false;}
};
for(const bar of document.querySelectorAll('[data-au-share]')){
 const btn=bar.querySelector('[data-au-share-btn]'),status=bar.querySelector('[data-au-share-status]');
 if(!btn||!status)continue;
 btn.addEventListener('click',async ev=>{
  const text=buildShareText(),url=canonicalUrl();
  let copied=false;
  if(navigator.clipboard&&typeof navigator.clipboard.writeText==='function'){
   try{await navigator.clipboard.writeText(text);copied=true;}catch{}
  }
  if(!copied)copied=copyFallback(text);
  status.textContent=copied?(latestSummary?'Link & summary copied — no inputs sent.':'Link & summary copied.'):url;
  if(ev.isTrusted&&copied)recordShare();
 });
 bar.dataset.ready='true';
}

