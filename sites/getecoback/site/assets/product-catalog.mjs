/* Local directory filtering and answer copying. No network calls, storage, URL queries or telemetry. */
const normalize=value=>String(value).normalize('NFKD').replace(/\p{M}/gu,'').toLocaleLowerCase('de').replace(/ß/g,'ss').replace(/\s+/g,' ').trim();
function searchText(value){
 const umlauts={ä:'ae',ö:'oe',ü:'ue'};
 const alternative=value.replace(/[äöü]/gi,letter=>umlauts[letter.toLocaleLowerCase('de')]);
 return normalize(alternative===value?value:value+' '+alternative);
}
const words=value=>value.match(/[\p{L}\p{N}]+/gu)||[];
const root=document.querySelector('[data-product-directory]');
if(root){
 const form=root.querySelector('#product-filters'),query=root.querySelector('#product-query'),category=root.querySelector('#product-category'),status=root.querySelector('#product-filter-status'),empty=root.querySelector('#product-filter-empty');
 const groups=[...root.querySelectorAll('[data-product-category]')];
 const categoryNames=new Map([...category.options].map(option=>[option.value,option.textContent]));
 const cards=[...root.querySelectorAll('[data-product-card]')].map(node=>({
  node,
  text:searchText([categoryNames.get(node.dataset.category),node.dataset.category,node.textContent].join(' ')),
  category:node.dataset.category
 }));
 const guideSection=root.querySelector('[data-specialist-guides]');
 const guides=[...root.querySelectorAll('[data-specialist-guide]')].map(node=>{
  const text=searchText(node.textContent+' '+(node.dataset.searchTerms||''));
  const exactTerms=node.hasAttribute('data-exact-guide-terms')?new Set(words(text)):null;
  return {node,text,exactTerms};
 });
 const partResults=root.querySelector('[data-part-results]');
 const partGuides=[...root.querySelectorAll('[data-part-guide]')].map(node=>({
  node, category:node.dataset.category,
  text:searchText(node.textContent+' '+node.dataset.searchTerms)
 }));
 const render=()=>{
  const input=normalize(query.value),terms=input.split(' ').filter(Boolean),modelTerms=words(input);
  const selected=category.value;let count=0,groupCount=0;
  const matches=text=>terms.every(term=>text.includes(term));
  for(const card of cards){const visible=(!selected||card.category===selected)&&matches(card.text);card.node.hidden=!visible;if(visible)count++;}
  for(const group of groups){const has=cards.some(card=>card.category===group.dataset.productCategory&&!card.node.hidden);group.hidden=!has;if(has)groupCount++;}
  let guideCount=0;
  for(const guide of guides){
   const match=guide.exactTerms
    ? !input||(modelTerms.length>0&&modelTerms.every(term=>guide.exactTerms.has(term)))
    : matches(guide.text);
   guide.node.hidden=Boolean(selected)||!match;
   if(!guide.node.hidden)guideCount++;
  }
  if(guideSection)guideSection.hidden=guideCount===0;
  if(partResults){
   const parts=terms.length ? partGuides.filter(part=>(!selected||part.category===selected)&&matches(part.text)) : [];
   partResults.replaceChildren(...parts.map(({node})=>node.parentElement.cloneNode(true)));
   partResults.hidden=parts.length===0;
   guideCount+=parts.length;
  }
  const guideStatus=selected&&!guideCount?'':` · ${guideCount} ${guideCount===1?'Kaufhilfe':'Kaufhilfen'}`;
  status.textContent=`${count} von ${cards.length} Modellen · ${groupCount} ${groupCount===1?'Produktgruppe':'Produktgruppen'}${guideStatus}.`;
  empty.hidden=count+guideCount>0;
 };
 const clearFragment=()=>{if(location.hash)history.replaceState(history.state,'',location.pathname+location.search);};
 const filter=()=>{clearFragment();render();};
 const followFragment=()=>{
  let id;try{id=decodeURIComponent(location.hash.slice(1));}catch{return;}
  if(!id){query.value='';category.value='';render();return;}
  const target=document.getElementById(id),group=target?.closest('[data-product-category]');
  if(!target||!root.contains(target))return;
  if(group||target===guideSection){
   query.value='';category.value=group?.dataset.productCategory||'';render();
  }
  // Reveal filtered model targets before scrolling and preserve same-page history.
  requestAnimationFrame(()=>target.scrollIntoView({block:'start'}));
 };
 form.addEventListener('submit',event=>{event.preventDefault();filter();});
 query.addEventListener('input',filter);category.addEventListener('change',filter);
 form.addEventListener('reset',event=>{event.preventDefault();query.value='';category.value='';filter();query.focus();});
 root.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',event=>{
  // Native fragment navigation owns history. Same-fragment clicks still reveal a filtered target.
  if(event.defaultPrevented||event.button!==0||event.metaKey||event.ctrlKey||event.shiftKey||event.altKey)return;
  if(a.hash===location.hash){event.preventDefault();followFragment();}
 }));
 window.addEventListener('hashchange',followFragment);
 form.hidden=false;render();followFragment();

 const share = root.querySelector('[data-product-share]');
 if (share) {
  const text = share.querySelector('textarea');
  const copy = share.querySelector('[data-product-share-copy]');
  const notice = share.querySelector('[role="status"]');
  copy.addEventListener('click', async () => {
   try {
    await navigator.clipboard.writeText(text.value);
    notice.textContent = 'Antwort kopiert.';
   } catch {
    text.focus();
    text.select();
    notice.textContent = 'Der Text ist markiert. Bitte manuell kopieren.';
   }
  });
  copy.hidden = false;
 }

 const tray = root.querySelector('[data-compare-tray]');
 const checks = [...root.querySelectorAll('[data-compare-check]')];
 if (tray && checks.length) {
  const cols = tray.querySelector('[data-compare-cols]');
  const countNode = tray.querySelector('[data-compare-count]');
  const clearBtn = tray.querySelector('[data-compare-clear]');
  const selectedIds = [];
  const syncTray = () => {
   if (!selectedIds.length) {
    tray.hidden = true;
    cols.replaceChildren();
    return;
   }
   tray.hidden = false;
   countNode.textContent = `${selectedIds.length} ${selectedIds.length === 1 ? 'Modell' : 'Modelle'} im Direktvergleich (max. 3)`;
   const items = selectedIds.map(id => {
    const cb = checks.find(c => c.dataset.compareId === id);
    const card = cb?.closest('[data-product-card]');
    if (!card) return null;
    const box = document.createElement('div');
    box.className = 'pc-compare-col';
    const title = document.createElement('strong');
    title.textContent = cb.dataset.compareName || '';
    const role = document.createElement('div');
    role.textContent = cb.dataset.compareRole || '';
    const lim = document.createElement('div');
    lim.style.color = '#cbd5e1';
    lim.style.marginTop = '4px';
    lim.textContent = 'Grenze: ' + (cb.dataset.compareLimit || '');
    const jump = document.createElement('a');
    jump.href = '#' + card.id;
    jump.textContent = 'Zur Modellkarte ↑';
    box.append(title, role, lim, jump);
    return box;
   }).filter(Boolean);
   cols.replaceChildren(...items);
  };
  for (const cb of checks) {
   cb.closest('.pc-compare-toggle')?.removeAttribute('hidden');
   cb.addEventListener('change', () => {
    const id = cb.dataset.compareId;
    if (cb.checked) {
     if (selectedIds.length >= 3) {
      const oldest = selectedIds.shift();
      const oldCb = checks.find(c => c.dataset.compareId === oldest);
      if (oldCb) oldCb.checked = false;
     }
     if (!selectedIds.includes(id)) selectedIds.push(id);
    } else {
     const idx = selectedIds.indexOf(id);
     if (idx !== -1) selectedIds.splice(idx, 1);
    }
    syncTray();
   });
  }
  clearBtn?.addEventListener('click', () => {
   selectedIds.length = 0;
   for (const cb of checks) cb.checked = false;
   syncTray();
  });
 }
}

