// Serialized into bpj.js; intentionally self-contained.
export function installSearch(searchResults, ZH) {
 const cache=new Map();
 function load(url){if(!cache.has(url))cache.set(url,fetch(url).then(r=>{if(!r.ok)throw Error('index');return r.json()}).catch(e=>{cache.delete(url);throw e}));return cache.get(url)}
 document.querySelectorAll('.gs').forEach((g,index)=>{
  const input=g.querySelector('input'),drop=g.querySelector('.gs-drop');if(!input||!drop)return;
  let timer,measurement,revision=0,active=-1,composing=false,kind='suggestion';
  const id='bpj-search-options-'+index;
  drop.id=id;drop.setAttribute('role','listbox');drop.setAttribute('aria-label',ZH?'搜索推荐与结果':'Search suggestions and results');
  input.setAttribute('role','combobox');input.setAttribute('aria-autocomplete','list');input.setAttribute('aria-controls',id);input.setAttribute('aria-expanded','false');
  const live=document.createElement('span');live.className='gs-status';live.setAttribute('role','status');g.append(live);
  const privatePage=/^\/(?:en\/)?(?:account|members)(?:\.html|\/|$)/.test(location.pathname);
  const suppressed=()=>privatePage||navigator.webdriver||navigator.doNotTrack==='1'||navigator.globalPrivacyControl||/[?&](?:__ci|__probe|qa)(?:=|&|$)/.test(location.search);
  function track(action,destination=''){if(suppressed())return;const label='/search-ui/'+(g.dataset.tag?'agents':'site')+'/'+action+destination;if(window.bpjEv){if(action.endsWith('select'))window.bpjEv('gs_go',label);else window.bpjEv('gs',label);}window.dispatchEvent(new CustomEvent('fleet:business',{detail:{name:'search_'+action}}))}
  function close(){revision++;clearTimeout(timer);clearTimeout(measurement);drop.hidden=true;input.setAttribute('aria-expanded','false');input.removeAttribute('aria-activedescendant');active=-1}
  function highlight(n){const options=[...drop.querySelectorAll('[role=option]')];if(!options.length)return;active=(n+options.length)%options.length;options.forEach((a,i)=>a.setAttribute('aria-selected',String(i===active)));input.setAttribute('aria-activedescendant',options[active].id);options[active].scrollIntoView({block:'nearest'})}
  async function render(){
   const ticket=++revision,query=input.value.trim().toLowerCase();clearTimeout(measurement);active=-1;input.removeAttribute('aria-activedescendant');drop.textContent='';drop.hidden=false;input.setAttribute('aria-expanded','true');live.textContent=ZH?'正在搜索':'Searching';
   try{
    const rows=await load(g.dataset.idx);if(ticket!==revision||document.activeElement!==input)return;
    kind=query?'result':'suggestion';
    // Editorial shortcuts, not measured popularity or personal search history.
    const terms=g.dataset.tag?['claude','cursor','mcp']:['grok','kimi','pdf','image','github','coding',...(ZH?['AI漫剧']:[])];
    const seen=new Set();const hits=query?searchResults(rows,query):terms.flatMap(t=>searchResults(rows,t,1)).filter(h=>!seen.has(h.u)&&seen.add(h.u));
    if(query&&ZH&&!g.dataset.tag&&/漫剧|短剧|视频|重生|逆袭|修仙|甜宠/.test(query)&&globalThis.ManjuSearch){const media=rows.filter(r=>r.u.includes('/manju/#work-')).map(r=>({id:r.u,title:r.n,genre:r.genre||'',tags:r.tags||[],search:r.q,url:r.u}));for(const suggestion of globalThis.ManjuSearch.suggestions(media,query,hits.map(h=>h.u)).slice(0,3)){hits.push({u:suggestion.url,n:suggestion.title,k:'相关推荐 · '+suggestion.reason});}}
    drop.textContent='';const title=document.createElement('p');title.className='gs-heading';title.textContent=query?(ZH?'匹配结果':'Matching results'):(ZH?'推荐入口 · 输入可搜全站':'Suggested shortcuts · type to search');drop.append(title);
    if(!hits.length){const p=document.createElement('p');p.className='gs-none';p.textContent=ZH?'没有直接匹配项，可直接查看高频额度与购买决策总表：':'No direct match. Jump straight to verified quota & pricing boards:';drop.append(p);const safeQuery=!g.dataset.tag&&query.length>=2&&query.length<=60&&/^[\p{L}\p{N}\s《》：:，,。.!！?？、·（）()—-]+$/u.test(query);if(safeQuery){if(ZH&&/漫剧|短剧|选剧|番剧|剧名|重生|逆袭|修仙|甜宠|穿越|古装|悬疑/.test(query)){const a=document.createElement('a');a.href='/manju/?q='+encodeURIComponent(query);a.textContent='按剧名补查公开资料，并查看相关推荐 →';a.setAttribute('role','option');a.setAttribute('aria-selected','false');a.tabIndex=-1;a.id=id+'-discover';a.addEventListener('click',()=>{track('result_select','/manju/');close()});drop.append(a)}else{const base=ZH?'':'/en';const fallbacks=[[base+'/video-quota-planner',ZH?'视频生成免费额度与商用对照板（13 家）':'Free AI video quota & commercial-use board (13 vendors)',ZH?'视频额度':'Video quotas'],[base+'/upgrade/',ZH?'该买哪档：AI 工具付费档位与单价对照':'Which tier to buy: verified AI paid plans & unit costs',ZH?'付费决策':'Paid tiers'],[base+'/coding-quota-board',ZH?'编程助手免费额度对照板':'AI coding assistant free-tier board',ZH?'编程额度':'Coding quotas'],[base+'/llm-api-calculator',ZH?'免费 LLM API 额度计算器':'Free LLM API quota calculator',ZH?'免费API':'Free API'],[base+'/image-quota-board',ZH?'AI 出图免费额度对照板':'Free AI image quota board',ZH?'出图额度':'Image quotas'],[base+'/coding-access/',ZH?'编程订阅、API 与中转购买导航':'Coding subscriptions, API & access guide',ZH?'购买导航':'Buying guide']];fallbacks.forEach(([href,name,tag],fi)=>{const a=document.createElement('a');a.href=href;a.id=id+'-fb-'+fi;a.setAttribute('role','option');a.setAttribute('aria-selected','false');a.tabIndex=-1;const b=document.createElement('b');b.textContent=name;const s=document.createElement('span');s.textContent=tag;a.append(b,s);a.addEventListener('click',()=>{track('result_select',href);close()});drop.append(a)})}}}
    hits.forEach((hit,i)=>{const url=new URL(hit.u,location.origin);if(url.origin!==location.origin)return;const a=document.createElement('a');a.href=url.href;a.id=id+'-'+i;a.setAttribute('role','option');a.setAttribute('aria-selected','false');a.tabIndex=-1;const b=document.createElement('b');b.textContent=hit.n;const label=document.createElement('span');label.textContent=hit.k;a.append(b,label);a.addEventListener('click',()=>{track(kind+'_select',url.pathname+url.hash);close()});drop.append(a)});
    live.textContent=hits.length+(ZH?' 个可选结果':' results available');measurement=setTimeout(()=>{if(ticket===revision&&!drop.hidden)track(query?(hits.length?'results':'empty'):'suggestions')},query?700:0);
   }catch{if(ticket!==revision)return;drop.textContent=ZH?'搜索暂时不可用，请重新输入重试。':'Search unavailable. Type again to retry.';live.textContent=drop.textContent;track('error')}
  }
  input.addEventListener('focus',render);
  input.addEventListener('compositionstart',()=>{composing=true;clearTimeout(timer);close()});input.addEventListener('compositionend',()=>{composing=false;render()});
  input.addEventListener('input',()=>{clearTimeout(timer);close();if(!composing)timer=setTimeout(render,120)});
  input.addEventListener('keydown',e=>{if(e.isComposing||composing)return;if(e.key==='Escape'||e.key==='Tab'){if(e.key==='Escape')e.preventDefault();close();return}if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();if(drop.hidden){render();return}highlight(active<0?(e.key==='ArrowDown'?0:drop.querySelectorAll('[role=option]').length-1):active+(e.key==='ArrowDown'?1:-1))}if(e.key==='Enter'&&!drop.hidden){const a=drop.querySelectorAll('[role=option]')[Math.max(0,active)];if(a){e.preventDefault();a.click()}}});
  g.addEventListener('focusout',e=>{if(!g.contains(e.relatedTarget))setTimeout(()=>{if(!g.contains(document.activeElement))close()},150)});document.addEventListener('click',e=>{if(!g.contains(e.target))close()});
  if(g.closest('.bpj-home-copy')){const q=new URLSearchParams(location.search).get('q');if(q){input.value=q.slice(0,200);input.focus()}}
 });
}
