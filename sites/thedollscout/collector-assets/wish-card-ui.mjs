export const DRAFT_KEY='tds-wish-card-v1';
export const localDay=(date=new Date())=>`${date.getFullYear()}-${String(date.getMonth()+1).padStart(2,'0')}-${String(date.getDate()).padStart(2,'0')}`;
export function validateDraft(input,today=localDay(),allowExpired=false){
 const out={};for(const [key,max]of Object.entries({item:120,region:60,condition:180,offer:180})){if(typeof input[key]!=='string'||input[key].length>max)throw Error('invalid');out[key]=input[key].trim().replace(/[\r\n\t]+/g,' ');}
 if(!out.item||!out.region||!out.condition||!['buy','swap','either'].includes(input.mode)||!['USD','EUR','GBP','CAD','AUD','JPY','CNY','HKD','SGD'].includes(input.currency)||typeof input.budget!=='string'||!/^\d+(?:\.\d{1,2})?$/.test(input.budget)||Number(input.budget)>1000000||!/^\d{4}-\d{2}-\d{2}$/.test(input.expiry)||!Number.isFinite(Date.parse(input.expiry+'T12:00:00Z'))||new Date(input.expiry+'T12:00:00Z').toISOString().slice(0,10)!==input.expiry||(!allowExpired&&input.expiry<today)||(input.mode!=='buy'&&!out.offer))throw Error('invalid');
 return {...out,mode:input.mode,currency:input.currency,budget:input.budget,expiry:input.expiry};
}
export function cardText(d,c,url,created){return [c[d.mode],d.item,`${c.region}: ${d.region}`,`${c.currencyLabel}: ${d.budget} ${d.currency}`,`${c.condition}: ${d.condition}`,`${c.offerLabel}: ${d.mode==='buy'?c.emptyOffer:d.offer}`,`${c.validLabel}: ${d.expiry}`,`${c.generated}: ${created}`,'',c.reply,'',c.terms,'The Doll Scout · '+url].join('\n');}
export function readDraft(raw){const value=JSON.parse(raw);if(value?.schema!==1||!['open','response','fulfilled','closed'].includes(value.status)||!/^\d{4}-\d{2}-\d{2}$/.test(value.created))throw Error('draft');return {schema:1,draft:validateDraft(value.draft,localDay(),true),status:value.status,created:value.created};}
export function buildShareUrl(draft,baseUrl){
 const q=new URLSearchParams();
 q.set('iso',String(draft.item||'').slice(0,120));
 if(draft.mode&&['buy','swap','either'].includes(draft.mode))q.set('mode',draft.mode);
 if(draft.region)q.set('region',String(draft.region).slice(0,60));
 if(draft.currency)q.set('currency',String(draft.currency).slice(0,8));
 return `${baseUrl}?${q.toString()}`;
}
export function initWishCard(app,record=()=>{}){
 const {labels:c,url}=JSON.parse(app.querySelector('[data-wish-labels]').textContent),q=s=>app.querySelector(s),form=q('[data-wish-form]'),preview=q('[data-wish-preview]'),review=q('[data-wish-review]'),status=q('[data-wish-status]'),outcome=q('[data-wish-outcome]');
 let current=null,dirty=true,snapshot=null,storageOK=true;
 const say=text=>{status.textContent=text;};
 const shareUrlBtn=q('[data-wish-share-url]'),shareLinkInput=q('[data-wish-share-link]');
 const buttons=['copy','png','text'].map(x=>q('[data-wish-'+x+']')).concat(shareUrlBtn?[shareUrlBtn]:[]);
 function gate(){const valid=!!current&&!dirty&&current.draft.expiry>=localDay()&&current.status==='open';review.disabled=!valid;for(const button of buttons)button.disabled=!valid||!review.checked;outcome.disabled=!current||dirty;if(shareLinkInput&&(!valid||!review.checked))shareLinkInput.hidden=true;}
 function show(){preview.hidden=false;q('[data-wish-empty]').hidden=true;preview.textContent=cardText(current.draft,c,url,current.created);review.checked=false;outcome.value=current.status;gate();}
 function save(){try{if(!storageOK||localStorage.getItem(DRAFT_KEY)!==snapshot)throw Error('storage');const raw=JSON.stringify(current);localStorage.setItem(DRAFT_KEY,raw);snapshot=raw;return true;}catch{storageOK=false;return false;}}
 function invalidated(){dirty=true;review.checked=false;gate();if(current)say(c.stale);}
 form.addEventListener('input',invalidated);form.addEventListener('change',invalidated);
 form.elements.namedItem('expiry').min=localDay();q('[data-wish-generate]').disabled=false;q('[data-wish-delete]').disabled=false;
 try{snapshot=localStorage.getItem(DRAFT_KEY);if(snapshot!==null){current=readDraft(snapshot);for(const [key,value]of Object.entries(current.draft))form.elements.namedItem(key).value=value;dirty=false;show();say(current.draft.expiry<localDay()?c.expired:c.restore);}}catch{storageOK=false;say(c.storageError);}
 // Optional URL prefill (?iso= or ?wish=) ONLY when no local draft exists (never overwrites stored draft).
 if(current===null&&typeof location!=='undefined'){
  try{
   const sp=new URLSearchParams(location.search||'');
   const iso=String(sp.get('iso')||sp.get('wish')||'').trim().slice(0,120);
   if(iso){
    form.elements.namedItem('item').value=iso;
    const mode=sp.get('mode');if(mode&&['buy','swap','either'].includes(mode))form.elements.namedItem('mode').value=mode;
    const reg=String(sp.get('region')||'').trim().slice(0,60);if(reg)form.elements.namedItem('region').value=reg;
    const cur=sp.get('currency');if(cur&&['USD','EUR','GBP','CAD','AUD','JPY','CNY','HKD','SGD'].includes(cur))form.elements.namedItem('currency').value=cur;
   }
  }catch{}
 }
 form.addEventListener('submit',event=>{event.preventDefault();try{const draft=validateDraft(Object.fromEntries(new FormData(form)));current={schema:1,draft,status:'open',created:localDay()};dirty=false;show();say(save()?c.saved:c.unsaved);record('collector_wish_generate');}catch{say(c.invalid);}});
 review.addEventListener('change',gate);
 function content(){gate();if(!current||dirty||!review.checked||current.draft.expiry<localDay()||current.status!=='open'){say(c.review);return null;}return preview.textContent;}
 function download(blob,name){const address=URL.createObjectURL(blob),a=document.createElement('a');a.href=address;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(address),1000);say(c.downloaded);record('collector_wish_export');}
 function downloadDataUrl(dataUrl,name){const a=document.createElement('a');a.href=dataUrl;a.download=name;a.click();say(c.downloaded);record('collector_wish_export');}
 q('[data-wish-copy]').addEventListener('click',async()=>{const text=content();if(text===null)return;try{await navigator.clipboard.writeText(text);say(c.copied);record('collector_wish_export');}catch{say(c.copyFail);}});
 q('[data-wish-text]').addEventListener('click',()=>{const text=content();if(text!==null)download(new Blob([text],{type:'text/plain;charset=utf-8'}),'tds-wanted-card.txt');});
 q('[data-wish-png]').addEventListener('click',()=>{const text=content();if(text===null)return;const canvas=document.createElement('canvas');canvas.width=1080;const ctx=canvas.getContext('2d');if(!ctx){say(c.copyFail);return;}ctx.font='30px Arial, sans-serif';const lines=[];for(const paragraph of text.split('\n')){let line='';const tokens=paragraph.match(/[A-Za-z0-9:/._-]+|[^A-Za-z0-9:/._-]/gu)||[''];for(const token of tokens){if(ctx.measureText(line+token).width<=936){line+=token;continue;}if(line){lines.push(line.trimEnd());line='';}for(const ch of Array.from(token)){if(ctx.measureText(line+ch).width>936){lines.push(line);line=ch;}else line+=ch;}}lines.push(line.trimEnd());}canvas.height=240+lines.length*46;ctx.fillStyle='#fbfbf9';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.fillStyle='#416a38';ctx.fillRect(0,0,canvas.width,18);ctx.fillStyle='#eaf2e7';ctx.fillRect(72,42,460,40);ctx.fillStyle='#2b4a24';ctx.font='bold 22px Arial, sans-serif';ctx.fillText('ISO / WANTED CARD · THE DOLL SCOUT',88,69);ctx.save();ctx.fillStyle='rgba(65,106,56,0.06)';ctx.font='bold 42px Arial, sans-serif';ctx.translate(canvas.width/2,canvas.height/2);ctx.rotate(-0.22);ctx.textAlign='center';ctx.fillText('thedollscout.com',0,0);ctx.restore();ctx.fillStyle='#20231f';ctx.font='30px Arial, sans-serif';for(const [i,line]of lines.entries())ctx.fillText(line,72,132+i*46);ctx.fillStyle='#20231f';ctx.fillRect(0,canvas.height-66,canvas.width,66);ctx.fillStyle='#f0f4ed';ctx.font='bold 21px Arial, sans-serif';ctx.fillText('thedollscout.com/collecting/wish-card  ·  Pull Odds: thedollscout.com/leaderboard/pull-odds',48,canvas.height-26);if(typeof canvas.toBlob==='function'){canvas.toBlob(blob=>{if(blob)download(blob,'tds-wanted-card.png');else{try{downloadDataUrl(canvas.toDataURL('image/png'),'tds-wanted-card.png');}catch{say(c.copyFail);}}},'image/png');}else{try{downloadDataUrl(canvas.toDataURL('image/png'),'tds-wanted-card.png');}catch{say(c.copyFail);}}});
 if(shareUrlBtn){
  shareUrlBtn.addEventListener('click',async()=>{
   const text=content();if(text===null||!current)return;
   const shareLink=buildShareUrl(current.draft,url);
   if(shareLinkInput){shareLinkInput.value=shareLink;shareLinkInput.hidden=false;}
   try{await navigator.clipboard.writeText(shareLink);say(c.shareUrlCopied||c.copied);record('collector_wish_export');}catch{if(shareLinkInput){shareLinkInput.select();}say(c.copyFail);}
  });
 }
 outcome.addEventListener('change',()=>{if(!current||dirty)return;current.status=outcome.value;review.checked=false;gate();const ok=save();say(ok?c.statusSaved:c.statusError);if(ok&&current.status==='response')record('collector_wish_response_reported');if(ok&&current.status==='fulfilled')record('collector_wish_fulfilled_reported');});
 q('[data-wish-delete]').addEventListener('click',()=>{try{localStorage.removeItem(DRAFT_KEY);snapshot=null;storageOK=true;current=null;dirty=true;form.reset();review.checked=false;preview.hidden=true;q('[data-wish-empty]').hidden=false;outcome.value='open';gate();say(c.deleted);}catch{say(c.statusError);}});
 q('[data-wish-import]').addEventListener('click',()=>{const select=q('[data-wish-select]');select.replaceChildren(new Option(c.choose,''));try{const {items}=globalThis.DSCollector.readCollection(localStorage),wanted=items.filter(x=>x.status==='wish'&&!x.checklistMissing);for(const x of wanted){const name=[x.series,x.name].filter(Boolean).join(' / ');if(name.length<=120)select.add(new Option(name,name));}select.hidden=select.options.length<2;q('[data-wish-import-status]').textContent=select.hidden?c.importEmpty:'';}catch{q('[data-wish-import-status]').textContent=c.storageError;}});
 q('[data-wish-select]').addEventListener('change',event=>{if(event.target.value){form.elements.namedItem('item').value=event.target.value;invalidated();}});
 window.addEventListener('storage',event=>{if(event.key===DRAFT_KEY||event.key===null){storageOK=false;invalidated();say(c.storageError);}});
}
