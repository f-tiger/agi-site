(()=>{'use strict';const zh=document.documentElement.lang.startsWith('zh'),pre=zh?'':'/en',T=(a,b)=>zh?a:b,qa=['qa','__ci','__probe'].some(k=>new URLSearchParams(location.search).has(k));const accountPage=!!document.querySelector('.bpj-account-page');const state={user:null,favorites:[],loaded:false,error:false,failureCode:null};let loading,epoch=0,identityVersion=0,providerPending=0;
const errors={invalid_username:T('显示名需为 3–32 个汉字、英文字母、数字、下划线或连字符。','Use a unique display name of 3–32 Chinese characters, letters, numbers, underscores or hyphens.'),invalid_password:T('密码需要 12–128 个字符。','Use a password of 12–128 characters.'),username_taken:T('这个显示名已被使用，请换一个。','This display name is already in use. Choose another.'),invalid_credentials:T('邮箱或密码不正确。','The email or password is incorrect.'),invalid_recovery:T('邮箱或恢复码不正确。','The email or recovery code is incorrect.'),unauthorized:T('请重新登录。','Please sign in again.'),rate_limited:T('操作太频繁，请稍后再试。','Too many attempts. Please try again later.'),favorite_limit:T('最多可关注 40 个工具，请先移除一个。','You can follow up to 40 tools. Remove one first.'),origin:T('请在 BPJ 网站内重试。','Please retry from the BPJ website.'),invalid_tool:T('这个工具暂时无法加入清单。','This tool cannot be added to the list.'),confirmation_required:T('请先确认账户操作。','Please confirm the account action.')};
errors.unavailable=T('账户服务暂不可用，暂时无法注册、登录或同步。请稍后重试；公开目录和本地工具仍可使用。','Account service is temporarily unavailable. Signup, sign-in and syncing are paused. Retry later; the public directory and local tools remain available.');errors.database_limit=errors.unavailable;Object.assign(errors,{invalid_email:T('请输入有效邮箱。','Enter a valid email address.'),email_unavailable:T('这个邮箱已被使用，请登录或找回账户。','This email is already in use. Sign in or recover your account.'),email_already_linked:T('这个账户已经绑定邮箱。','This account already has an email address.'),password_length:errors.invalid_password,username_unavailable:errors.username_taken,authentication_required:errors.unauthorized,origin_rejected:errors.origin,favorite_limit_or_session_changed:errors.favorite_limit,consent_required:errors.confirmation_required,session_changed:T('账号已变化，请刷新后重试。','The account changed. Refresh before retrying.'),already_signed_in:T('你已登录，请先退出再注册新账户。','You are already signed in. Sign out before creating another account.'),member_key_backup_required:T('请先在付费云项目页备份当前访问密钥，再删除免费账户。','Back up the current access key on the paid cloud page before deleting this account.')});
if(!accountPage&&!['/','/en/'].includes(location.pathname)&&!location.pathname.startsWith('/api/'))document.querySelectorAll('.bpj-account,.bpj-login,[data-free-account-nav]').forEach(a=>{try{const u=new URL(a.getAttribute('href'),location.origin);if(u.origin===location.origin&&/\/account$/.test(u.pathname)){u.searchParams.set('next',location.pathname);a.setAttribute('href',u.pathname+u.search);}}catch{}});
function message(code){return errors[code]||T('操作未完成，请重试。','The action could not be completed. Please retry.');}
function changed(){
 const user=!state.error&&state.user,name=user?.username||'',label=user?(name?'✓ '+name:T('我的账户','My account')):state.error?T('账户','Account'):null;
 document.querySelectorAll('.bpj-login').forEach(a=>a.hidden=!!user||state.error);
 document.querySelectorAll('.bpj-account,[data-free-account-nav]').forEach(a=>{
  if(!/\/account(?:\?|$)/.test(a.getAttribute('href')||''))return;
  a.textContent=label||(a.classList.contains('bpj-account')?T('免费注册','Join free'):T('免费注册 / 登录','Join free / Sign in'));
  a.title=user?T('已登录：','Signed in: ')+name:state.error?T('暂时无法确认登录状态','Could not confirm sign-in status'):'';
  a.setAttribute('aria-label',user?T('已登录：','Signed in: ')+name+T('，打开我的账户',', open my account'):a.textContent);
  a.dataset.accountState=user?'signed-in':state.error?'unknown':'signed-out';
 });
 document.dispatchEvent(new CustomEvent('bpj-account-state',{detail:{user:state.user,favorites:[...state.favorites]}}));
}
async function refresh(){if(providerPending)return null;if(loading)return loading;const ticket=epoch;loading=(async()=>{try{const r=await fetch('/api/account'+(accountPage?'?readiness=1':''),{credentials:'same-origin',cache:'no-store'}),j=await r.json();if(!r.ok||!j.ok){const e=Error(message(j.error||'unavailable'));e.code=j.error||'unavailable';throw e;}if(ticket!==epoch)return j;const oldId=state.user?.id,newId=j.user?.id;if(oldId!==newId){identityVersion++;document.dispatchEvent(new CustomEvent('bpj-account-identity',{detail:{oldId,newId,newUser:j.user||null}}));}state.user=j.user||null;state.favorites=Array.isArray(j.favorites)?j.favorites:[];state.loaded=true;state.error=false;state.failureCode=null;changed();return j;}catch(e){if(ticket===epoch){state.error=true;state.failureCode=e.code||'unavailable';state.loaded=true;changed();}throw e;}finally{if(ticket===epoch)loading=null;}})();return loading;}
async function api(action,data={}){
 const publicAction=['register','login','recover'].includes(action),owner=state.user?.id,identityTicket=identityVersion;
 if(!publicAction&&!owner)throw Error(errors.unauthorized);
 epoch++;loading=null;
 const sourceReferrer=action==='register'&&data.signup_source_claim
  ? {referrer:location.origin+pre+'/account',referrerPolicy:'same-origin'} : {};
 const body={action,...data,...(!publicAction?{account_id:data.account_id||owner}:{})};
 const r=await fetch('/api/account',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},
  ...sourceReferrer,body:JSON.stringify(body)});
 const j=await r.json();
 if(!r.ok||!j.ok){
  const code=j.code||j.error,e=Error(message(code));e.code=code;
  if(r.status===503){state.error=true;state.failureCode=code;changed();}
  if(code==='session_changed'||code==='authentication_required')refresh().catch(()=>{});
  throw e;
 }
 if((!publicAction&&(identityTicket!==identityVersion||state.user?.id!==owner))||
    (publicAction&&(identityTicket!==identityVersion||state.user&&state.user.id!==j.user?.id))){
  const e=Error(message('session_changed'));e.code='session_changed';throw e;
 }
 return j;
}
const local=()=>{try{const v=JSON.parse(localStorage.getItem('bpj_watch')||'[]');return Array.isArray(v)?v.filter(s=>typeof s==='string'&&/^[a-z0-9-]{1,80}$/.test(s)).slice(0,40):[];}catch{return [];}};
function accountHref(slug){const u=new URL(pre+'/account',location.origin);u.searchParams.set('save',slug);u.searchParams.set('next',location.pathname);if(qa)u.searchParams.set('__ci','1');return u.pathname+u.search;}
document.addEventListener('click',e=>{const a=e.target.closest?.('a[data-account-save]');if(!a||accountPage)return;if(qa){const u=new URL(a.href);u.searchParams.set('__ci','1');a.href=u.pathname+u.search;}if(!qa&&!navigator.webdriver&&navigator.doNotTrack!=='1'&&!navigator.globalPrivacyControl){window.bpjEv?.('calc','/account-growth/tool-entry');window.dispatchEvent(new CustomEvent('fleet:business',{detail:{name:'account_entry'}}));}});
function feedback(button,text,slug){let p=button.parentElement.querySelector('.bpj-account-feedback');if(!p){p=document.createElement('p');p.className='bpj-account-feedback';p.setAttribute('role','status');button.insertAdjacentElement('afterend',p);}p.textContent=text;if(slug){const a=document.createElement('a');a.href=accountHref(slug);a.dataset.accountSave=slug;a.textContent=T('保存到免费账户 →','Save to a free account →');p.append(' ',a);}}
async function toggle(slug,button){if(button.disabled)return;button.disabled=true;try{if(!state.loaded||state.error)await refresh();if(state.user){await api(state.favorites.includes(slug)?'favorite_remove':'favorite_add',{slug});await refresh();feedback(button,T('已同步到你的免费账户。','Synced to your free account.'));}else{let a=local();a=a.includes(slug)?a.filter(s=>s!==slug):[...a,slug].slice(0,40);try{localStorage.setItem('bpj_watch',JSON.stringify(a));}catch{}changed();feedback(button,a.includes(slug)?T('已保存在这个浏览器。','Saved in this browser.'):T('已从这个浏览器移除。','Removed from this browser.'),a.includes(slug)?slug:null);}if(!qa&&window.bpjEv)window.bpjEv('star','/star/'+slug);}catch(e){feedback(button,e.code?e.message:T('未确认同步结果，请刷新后重试。','Sync could not be confirmed. Refresh before retrying.'));}finally{button.disabled=false;}}
window.bpjAccount={state,refresh,api,toggle,local};const ready=refresh().catch(()=>null);window.addEventListener('focus',()=>refresh().catch(()=>{}));window.addEventListener('pageshow',e=>{if(e.persisted)refresh().catch(()=>{});});
// Public tool UI asks for a real session. LocalStorage flags are never identity.
const gate=document.querySelector('[data-account-gate]');if(gate){let authed=false;const guard=e=>{if(authed)return;const target=e.target?.closest?.('main input,main select,main textarea,main button,[contenteditable]');if(!target||target.closest('[data-account-gate],.gs,.bpj-account-cta'))return;e.preventDefault();e.stopImmediatePropagation();gate.hidden=false;gate.scrollIntoView({block:'center',behavior:'smooth'});};['pointerdown','click','keydown','focusin'].forEach(n=>document.addEventListener(n,guard,true));document.addEventListener('bpj-account-state',()=>{authed=!!state.user&&!state.error;gate.hidden=authed;});ready.then(()=>{gate.hidden=!!state.user&&!state.error;authed=gate.hidden;});}
if(!document.querySelector('.bpj-account-page'))return;
const $=id=>document.getElementById(id),status=(s,bad=false)=>{$('account-status').textContent=s;$('account-status').className=bad?'account-error':'';};let recovery='',recoveryUser='',catalog=null,changeData=null,googleOnboarding=false,googleAvailable=false,mailAvailable=false,googlePendingLink=false,googlePendingEmail='';
document.addEventListener('bpj-account-identity',e=>{clearSecrets();$('account-tool-search').value='';$('account-tool-results').replaceChildren();if(e.detail.oldId||e.detail.newUser&&(e.detail.newUser.email||e.detail.newUser.username).toLowerCase()!==recoveryUser.toLowerCase()){recovery='';recoveryUser='';$('account-recovery-code').textContent='';$('account-recovery').hidden=true;}});
// Local handoff only: no identity, inputs or analytics payload. Fleet consent remains explicit.
function accountFlow(stage){
 if(returnContext)accountReturn.hidden=!!recovery;
 if(stage==='signed_in'&&returnContext?.signupClaimKey)clearTradeSignupClaim();
 return document.dispatchEvent(new CustomEvent('bpj-account-flow',{detail:{stage,recoveryPending:!!recovery,mailAvailable,googleAvailable},cancelable:stage==='signed_in'||stage==='recovery_confirmed'}));
}
function tab(name){$('account-legacy-entry').hidden=name!=='login';$('account-request-reset').hidden=name!=='recover';for(const n of ['register','login','recover'])$('account-'+n).hidden=n!==name;document.querySelectorAll('[data-account-tab]').forEach(b=>{if(b.dataset.accountTab===name)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');});}
function download(name,text,type='text/plain'){const a=document.createElement('a'),u=URL.createObjectURL(new Blob([text],{type}));a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);}
function recoveryBox(code,username){recovery=code;recoveryUser=username;$('account-recovery-code').textContent=code;$('account-recovery').hidden=false;$('account-recovery').scrollIntoView({block:'center'});accountFlow('render');}
function clearSecrets(){for(const e of document.querySelectorAll('.bpj-account-page input[type=password]'))e.value='';}
const accountParams = new URLSearchParams(location.search), accountReturn = $('account-return');
const quoteSignupClaimKey = 'bpj_trade_signup_claim_v1';
const workbenchSignupClaimKey = 'bpj_trade_workbench_signup_claim_v1';
function ecoSignupIntent() {
  const one = key => accountParams.getAll(key).length===1 ? accountParams.get(key) : '';
  if (one('fleet')!=='getecoback.com' || one('eco_signup')!=='waesche-kosten') return;
 if (qa || ['ci','__qa'].some(key=>accountParams.has(key)) || navigator.webdriver || navigator.doNotTrack==='1' || window.doNotTrack==='1' || navigator.globalPrivacyControl) return;
 try { if (localStorage.getItem('fleet_ga4_choice_v1')==='denied') return; } catch { return; }
  const intent = [one('state'),one('challenge')];
  if (intent.every(value=>/^[A-Za-z0-9_-]{43}$/.test(value))) return intent;
}
let returnContext;
try {
 const next = accountParams.get('next');
 if (next) {
  const destination = new URL(next,location.origin);
  const path = destination.pathname;
  if (destination.origin===location.origin && !destination.username && !destination.password &&
      path.startsWith('/') && !path.startsWith('//') && !path.startsWith('/api/') && !path.includes('account')) {
   let fragment = '';
   if (!['fleet','state','challenge'].some(key=>accountParams.has(key))) {
    if (next==='/manju/#mj-cloud') {
     fragment = '#mj-cloud';
     returnContext = {
      label:T('返回片单保存区','Back to watchlist saving'),
      intro:T('登录或免费注册后，返回帧选手动保存这份片单，换台设备也能恢复。','Sign in or join free, then return to save your watchlist so you can restore it on another device.'),
      ready:T('返回片单保存区，先查看账户云片单，再选择保存本机片单。','Return to watchlist saving, check your account watchlist, then choose to save your local list.'),
     };
    } else if (next === pre+'/studio/ai/trade-export-quote' && accountParams.getAll('next').length===1) {
     returnContext = {
      signupClaimKey:quoteSignupClaimKey,
      label:T('重新打开外贸报价工具','Reopen the export quote tool'),
      intro:T('免费注册后可运行外贸工具。如果从报价工具打开此页，报价和结果还在原标签页。','Create a free account to run export trade tools. If you opened this from the quote tool, the quote and its results are still in your original tab.'),
      ready:T('账户已就绪。切回原来的报价标签页可继续核对结果，也可打开一个新的报价页。','Your account is ready. Switch back to the original quote tab to continue, or open a fresh quote page.'),
     };
    } else if (next === path && /^\/(?:en\/)?studio\/trade-tools\/mcp\/keys\/$/.test(path)) {
     returnContext = {
      label:T('返回外贸 MCP 密钥管理','Back to trade MCP keys'),
      intro:T('先登录或免费注册 BPJ，再返回生成外贸 MCP 专用密钥。','Sign in or create a free BPJ account, then return to create a scoped trade MCP key.'),
      ready:T('返回密钥管理，生成用于外贸工具的专用密钥。','Return to keys to create a scoped credential for the trade tools.'),
     };
    } else if (/^\/(?:en\/)?studio\/trade-tools\/(?:[a-z0-9]+(?:-[a-z0-9]+)*)?$/.test(path) && path.length<=86) {
     const directory = path.endsWith('/');
     returnContext = {
      signupClaimKey:next===path && path.startsWith(pre+'/studio/trade-tools/') && accountParams.getAll('next').length===1 ? workbenchSignupClaimKey : undefined,
      label:directory?T('返回外贸工具目录','Back to the trade tools'):T('返回刚才的外贸工具','Back to your trade tool'),
      intro:T('用 BPJ 免费账户运行外贸工具，每天共 10 次。登录或注册后可返回继续。','Use a free BPJ account to run export trade tools, with 10 runs a day across the directory. Sign in or join free to continue.'),
      ready:directory?T('返回外贸工具目录，选择需要运行的工具。','Return to the trade tools directory and choose a tool.'):T('返回刚才的外贸工具，即可开始试用。','Return to your trade tool to start a free run.'),
     };
    } else if (accountParams.get('from')==='submit' && /^\/(?:en\/)?submit(?:\.html)?$/.test(path)) {
     returnContext = {
      label:T('返回工具提交页','Back to tool submission'),
      intro:T('激活免费厂商账户：验证邮箱后自动归集你提交的工具、在线补充免费额度证据，并在收录后查看 7 天曝光与官网点击统计。','Activate your free Founder Console: verify your email to automatically claim your submitted tools, update free-tier proof, and view 7-day traffic stats.'),
      ready:T('免费厂商账户已就绪！下方可查看和补充你的工具提交；若尚未验证邮箱，请先点击上方“验证邮箱”自动认领历史提交。','Your Founder Console is ready! Review and update your submitted tools below, or verify your email above to auto-claim matching submissions.'),
     };
    }
   }
   accountReturn.href = path + (returnContext&&qa?'?__ci=1':'') + fragment;
   accountReturn.hidden = false;
   if (returnContext) {
    accountReturn.textContent = returnContext.label+' →';
    document.querySelector('.account-start .account-actions').prepend(accountReturn);
   }
  }
 }
} catch {}
const fromSubmitFlow = accountParams.get('from') === 'submit' && !['fleet','state','challenge'].some(k => accountParams.has(k));
if (fromSubmitFlow) {
 try {
  const rawHandoff = sessionStorage.getItem('bpj_submit_claim_v1');
  sessionStorage.removeItem('bpj_submit_claim_v1');
  if (rawHandoff) {
   const h = JSON.parse(rawHandoff);
   if (h && Number(h.expires) > Date.now()) {
    if (typeof h.email === 'string' && h.email.includes('@') && !$('register-email').value.trim()) {
     $('register-email').value = h.email.trim().slice(0, 254);
    }
    if (typeof h.host === 'string' && h.host && !$('register-username').value.trim()) {
     const base = h.host.split('.')[0].replace(/[^a-z0-9_-]/gi, '_').replace(/^_+|_+$/g, '').slice(0, 18);
     const rnd = new Uint8Array(2);
     crypto.getRandomValues(rnd);
     const suffix = Array.from(rnd, b => b.toString(16).padStart(2, '0')).join('');
     const candidate = ('maker_' + (base || 'tool') + '_' + suffix).slice(0, 30);
     if (/^[A-Za-z0-9_-]{3,32}$/.test(candidate)) $('register-username').value = candidate;
    }
   }
  }
 } catch {}
}
function clearTradeSignupClaim(key=returnContext?.signupClaimKey) {
 if (key) try { sessionStorage.removeItem(key); } catch {}
}
for (const key of [quoteSignupClaimKey,workbenchSignupClaimKey]) {
 if (returnContext?.signupClaimKey!==key) clearTradeSignupClaim(key);
}
function tradeSignupClaim() {
 const key=returnContext?.signupClaimKey;
 if (!key||location.pathname!==pre+'/account'||qa||navigator.webdriver||navigator.doNotTrack==='1'||window.doNotTrack==='1'||
     navigator.globalPrivacyControl||['__qa','ci'].some(flag=>accountParams.has(flag))) {
  clearTradeSignupClaim();
  return undefined;
 }
 try {
  if (localStorage.getItem('fleet_ga4_choice_v1')==='denied') {
   clearTradeSignupClaim();
   return undefined;
  }
  const stored=sessionStorage.getItem(key);
  const workbench=key===workbenchSignupClaimKey ? JSON.parse(stored) : null;
  const claim=key===quoteSignupClaimKey ? stored : workbench?.path===accountParams.get('next') ? workbench.claim : null;
  if (typeof claim==='string'&&/^[A-Za-z0-9_-]{43}$/.test(claim)) return claim;
  clearTradeSignupClaim();
  return undefined;
 } catch {
  clearTradeSignupClaim();
  return undefined;
 }
}
function focusAccountReturn() {
 if (accountReturn.hidden) return;
 if (returnContext) {
  accountReturn.scrollIntoView({block:'center'});
  status(returnContext.ready);
 }
 accountReturn.focus();
}
function element(tag,text){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e;}
async function loadData(){if(!catalog){const r=await fetch(pre+'/directory.json');if(!r.ok)throw Error('data');catalog=(await r.json()).tools||[];}if(!changeData){const r=await fetch(pre+'/changes.json');if(!r.ok)throw Error('data');changeData=(await r.json()).changes||[];}}
const requestedSave=new URLSearchParams(location.search).get('save');
const saveSlug=/^[a-z0-9-]{1,80}$/.test(requestedSave||'')?requestedSave:null;
async function renderSaveIntent(){
 const panel=$('account-save-intent'),button=$('account-save-tool'),owner=state.user?.id;
 if(!saveSlug){panel.hidden=true;return;}
 try{await loadData();}catch{panel.hidden=true;return;}
 if(state.user?.id!==owner)return;
 const tool=catalog.find(x=>x.slug===saveSlug);if(!tool){panel.hidden=true;return;}
 panel.hidden=false;$('account-save-title').textContent=T('保存到我的清单：','Save to my list: ')+tool.name;
 const saved=state.favorites.includes(saveSlug);
 $('account-save-description').textContent=saved?T('这个工具已在当前账户的清单中，可跨设备查看。','This tool is already in your account and available across devices.'):state.user?T('确认后仅将这个工具加入当前账户，不会导入其他本机关注。','Confirm to add only this tool to your current account. Other browser favorites are not imported.'):T('先完成下方免费注册或登录，再确认保存这个工具。无需付款，也不会订阅邮件。','Create a free account or sign in below, then confirm saving this tool. No payment or email subscription.');
 button.textContent=saved?T('已保存','Saved'):T('保存这个工具','Save this tool');
 button.disabled=!state.user||state.error||saved||state.favorites.length>=40;
 if(state.user&&!saved&&state.favorites.length>=40)$('account-save-description').textContent=errors.favorite_limit;
 button.onclick=async()=>{if(!owner||state.user?.id!==owner){status(message('session_changed'),true);return;}button.disabled=true;try{await api('favorite_add',{slug:saveSlug,account_id:owner});await refresh();await render();if(state.user?.id===owner)status(T('工具已保存，可在其他设备登录同一账户查看。','Tool saved. Sign in to the same account on another device to find it.'));}catch(e){status(e.message,true);await renderSaveIntent();}};
}
function pendingLocal(){return [...new Set(local())].filter(slug=>!state.favorites.includes(slug)&&catalog?.some(x=>x.slug===slug));}
function renderToolSearch(){const box=$('account-tool-results'),note=$('account-tool-search-status'),q=$('account-tool-search').value.trim().toLocaleLowerCase();box.replaceChildren();if(!state.user||!catalog)return;if(!q){note.textContent=T('输入名称，在当前账户中添加关注。','Enter a name to follow a tool in this account.');return;}const found=catalog.filter(x=>(x.name+' '+x.slug).toLocaleLowerCase().includes(q)).slice(0,8);note.textContent=found.length?T('显示最多 8 个匹配工具。','Showing up to 8 matching tools.'):T('没有匹配工具，请尝试其他名称。','No matching tools. Try another name.');const owner=state.user.id;for(const x of found){const row=element('article'),link=element('a',x.name),button=element('button',state.favorites.includes(x.slug)?T('已关注','Following'):T('关注','Follow'));row.className='account-item';link.href=pre+'/tools/'+encodeURIComponent(x.slug);button.type='button';button.disabled=state.error||state.favorites.includes(x.slug);button.onclick=async()=>{button.disabled=true;try{await api('favorite_add',{slug:x.slug,account_id:owner});await refresh();status(T('已保存到当前账户。','Saved to your account.'));}catch(e){status(e.message,true);if(state.user?.id===owner)renderToolSearch();}};row.append(link,button);box.append(row);}}
$('account-tool-search').oninput=renderToolSearch;
async function render(){const user=state.user;$('account-page-title').textContent=user?T('我的工具与账户','My tools and account'):T('免费注册 BPJ','Create your free BPJ account');$('account-page-intro').textContent=user?T('管理关注工具、账户安全和会员资料，继续完成你的工作。','Manage saved tools, account security and member resources, and continue your work.'):(returnContext?.intro||T('保存关注工具，跨设备继续使用。已有账户？下方直接登录。','Save your tools and pick up on any device. Already a member? Sign in below.'));accountFlow('render');$('account-retry').hidden=!state.error;for(const id of ['account-register','account-login','account-recover','account-rotate-recovery','account-change-password','account-delete','account-link-email','account-legacy-login','account-confirm-google','account-email-reset'])$(id).querySelector('button[type=submit]').disabled=state.error;$('account-request-reset').querySelector('button[type=submit]').disabled=state.error||!mailAvailable;if(state.error)status(message(state.failureCode),true);$('account-auth').hidden=!!user;$('account-dashboard').hidden=!user;await renderSaveIntent();if(state.user?.id!==user?.id)return;if(!user){$('account-google-link').hidden=true;$('account-send-verification').hidden=true;$('account-favorites').replaceChildren();$('account-changes').replaceChildren();$('account-tool-results').replaceChildren();$('account-tool-search').value='';return;}const owner=user.id;$('account-start-status').textContent=returnContext?.ready||T('已保存 '+state.favorites.length+' 个工具。搜索下方目录添加关注，或直接打开工具开始使用。','You have saved '+state.favorites.length+' tools. Search below to follow a tool, or open the toolbox to get started.');$('account-greeting').textContent=T('你好，','Hello, ')+user.username;$('account-email-status').textContent=user.email?user.email+' · '+(user.email_verified?T('邮箱已验证','Email verified'):T('邮箱待验证','Email not yet verified')):T('旧账户尚未绑定邮箱，请在账户安全中补充。','This legacy account has no email yet. Add one in account security.');$('account-link-email').hidden=!!user.email;$('account-send-verification').hidden=!user.email||user.email_verified||!mailAvailable;$('account-provider-note').textContent=!mailAvailable&&!user.email_verified?T('邮件验证通道暂未开放。未验证邮箱不能用于邮件找回；请保存恢复码。','Email verification is not available yet. Unverified email cannot be used for email reset; keep your recovery code.') : ''; $('account-google-link').hidden=!googleAvailable||!user.email;$('account-import').hidden=!local().length;try{await loadData();if(state.user?.id!==owner)return;renderToolSearch();const pending=pendingLocal();$('account-import').hidden=!pending.length;$('account-import').disabled=state.error||state.favorites.length>=40;$('account-import').textContent=T('导入本机 '+pending.length+' 个关注','Import '+pending.length+' tools from this browser');const box=$('account-favorites');box.replaceChildren();if(!state.favorites.length)box.append(element('p',T('还没有关注工具。去工具页点击“关注”开始。','No followed tools yet. Open a tool page and select Follow.')));for(const slug of state.favorites){const x=catalog.find(x=>x.slug===slug),row=element('article');row.className='account-item';const content=element('div'),a=element('a',x?.name||slug);a.href=pre+'/tools/'+encodeURIComponent(slug);content.append(a,element('p',x?.free||''));const remove=element('button',T('移除','Remove'));remove.type='button';remove.onclick=async()=>{remove.disabled=true;try{await api('favorite_remove',{slug,account_id:owner});await refresh();await render();}catch(e){status(e.message,true);remove.disabled=false;}};row.append(content,remove);box.append(row);}const changes=changeData.filter(x=>state.favorites.includes(x.slug)).slice(0,20),cb=$('account-changes');cb.replaceChildren();if(!changes.length)cb.append(element('p',T('公开日志里暂时没有与你当前关注清单匹配的记录。','There are no records matching your current list in the public log.')));for(const x of changes){const row=element('article');row.className='account-change';row.append(element('strong',x.name+' · '+x.date),element('p',x.current_quota||x.kind));const a=element('a',T('核对工具与来源','Check the tool and sources'));a.href=pre+'/tools/'+encodeURIComponent(x.slug);row.append(a);cb.append(row);}}catch{status(T('登录正常，但公开工具数据暂时无法读取，请刷新重试。','You are signed in, but tool data could not be loaded. Refresh to retry.'),true);}}
async function busy(form,fn){const button=form.querySelector('button[type=submit]');button.disabled=true;status(T('处理中…','Working…'));try{await fn();}catch(e){status(e.message||T('操作失败，请重试。','Please retry.'),true);}finally{button.disabled=state.error;}}
$('account-retry').onclick=async()=>{const b=$('account-retry');b.disabled=true;try{await refresh();await render();status(T('账户读取检查通过，请继续操作；提交结果以实际响应为准。','The account read check passed. You can retry your action.'));}catch{status(message(state.failureCode),true);}finally{b.disabled=false;}};
for(const b of document.querySelectorAll('[data-account-tab]'))b.onclick=()=>{tab(b.dataset.accountTab);status('');};
$('account-register').onsubmit=e=>{
 e.preventDefault();
 busy(e.currentTarget,async()=>{
  const username=$('register-username').value.trim(),email=$('register-email').value.trim();
  const j=await api('register',{username,email,google:googleOnboarding,password:$('register-password').value,
   consent:$('account-consent').checked,qa,src:location.pathname,signup_source_claim:tradeSignupClaim(),eco_intent:ecoSignupIntent()});
  if(returnContext?.signupClaimKey)clearTradeSignupClaim();
  clearSecrets();googleOnboarding=false;recoveryBox(j.recovery_code,email);
  await refresh();await render();
  status(T('账户已创建。请保存恢复码，再开始使用。','Account created. Save your recovery code before continuing.'));
  accountFlow('registered');
 });
};
$('account-login').onsubmit=e=>{e.preventDefault();busy(e.currentTarget,async()=>{await api('login',{email:$('login-email').value,password:$('login-password').value});clearSecrets();await refresh();await render();status(T('已登录，关注清单已同步。','Signed in. Your followed tools are synced.'));if(googlePendingLink)showGoogleLink();else if(mailReceipt?.action==='verify'&&mailReceipt.token){$('account-confirm-email').focus();status(T('已登录，请确认验证当前账户邮箱。','Signed in. Confirm verification of this account’s email.'));}else if(accountFlow('signed_in'))focusAccountReturn();});};
$('account-recover').onsubmit=e=>{e.preventDefault();busy(e.currentTarget,async()=>{const email=$('recover-email').value,j=await api('recover',{email,recovery_code:$('recover-code').value,new_password:$('recover-password').value});clearSecrets();recoveryBox(j.recovery_code,email);await refresh();await render();tab('login');status(T('密码已重置，旧会话已退出。保存新的恢复码后重新登录。','Password reset and old sessions revoked. Save the new recovery code, then sign in.'));});};
$('account-recovery-download').onclick=()=>download('bpj-account-recovery.txt','BPJ / baipiaoji.com\nSign-in email / legacy username: '+recoveryUser+'\nRecovery code: '+recovery+'\nKeep private. This code resets your password.\n');$('account-recovery-continue').onclick=()=>{recovery='';$('account-recovery-code').textContent='';$('account-recovery').hidden=true;if(state.user){if(!accountFlow('recovery_confirmed'))return;if(!$('account-save-intent').hidden&&!$('account-save-tool').disabled){$('account-save-intent').scrollIntoView({block:'center'});$('account-save-tool').focus();status(T('恢复码已保存，确认添加刚才的工具。','Recovery code saved. Confirm adding the tool you selected.'));}else if(!accountReturn.hidden){accountReturn.scrollIntoView({block:'center'});accountReturn.focus();status(returnContext?.ready||T('恢复码已确认保存，可以返回刚才的工具继续使用。','Recovery code saved. Return to your previous tool to continue.'));}else{$('account-dashboard').scrollIntoView({block:'start'});status(T('免费账户已就绪。现在可以搜索并关注工具。','Your free account is ready. Search and follow a tool to begin.'));}}};
$('account-logout').onclick=async()=>{try{await api('logout');await refresh();await render();clearSecrets();recovery='';$('account-recovery').hidden=true;status(T('已退出。','Signed out.'));tab('login');}catch(e){status(e.message,true);}};
$('account-import').onclick=async()=>{const b=$('account-import');b.disabled=true;let count=0,total=0;const owner=state.user?.id;try{await loadData();if(!owner||state.user?.id!==owner)throw Error(errors.unauthorized);const list=pendingLocal();total=list.length;for(const slug of list.slice(0,Math.max(0,40-state.favorites.length))){await api('favorite_add',{slug,account_id:owner});count++;}await refresh();await render();if(state.user?.id!==owner)throw Error(message('session_changed'));status(T('已导入 '+count+' 个；剩余 '+Math.max(0,total-count)+' 个未导入。每个账户最多关注 40 个工具。','Imported '+count+' tools; '+Math.max(0,total-count)+' remain. Each account can follow up to 40 tools.'));}catch(e){await refresh().catch(()=>{});await render();status(T('已成功导入 '+count+' 个，未完成的本机关注仍保留。','Imported '+count+' tools. Unfinished browser items are retained. ')+e.message,true);}finally{b.disabled=state.error||state.favorites.length>=40;}};
$('account-export').onclick=async()=>{try{await loadData();if(!state.favorites.length)throw Error(T('先关注至少一个工具。','Follow at least one tool first.'));const lines=['# '+T('我的 BPJ 工具清单','My BPJ tool list'),'','https://baipiaoji.com'+pre+'/account',''];for(const slug of state.favorites){const x=catalog.find(x=>x.slug===slug);if(!x)continue;lines.push('## '+x.name,'',x.free||'', 'https://baipiaoji.com'+pre+'/tools/'+slug,'Official source: '+(x.official_url||'Unknown'), 'Directory check date: '+(x.last_verified||'Unknown'), x.verified_limit?JSON.stringify(x.verified_limit,null,2):'Verified allowance: unavailable; do not infer an allowance from the directory check date.','');}download('bpj-my-tools.md',lines.join('\n'),'text/markdown');status(T('清单已下载，不含账号凭据。','Sheet downloaded, without account credentials.'));}catch(e){status(e.message,true);}};
$('account-legacy-login').onsubmit=e=>{e.preventDefault();busy(e.currentTarget,async()=>{await api('login',{username:$('legacy-username').value,password:$('legacy-password').value});clearSecrets();await refresh();await render();status(T('旧账户已登录，请绑定邮箱以便今后使用邮箱登录。','Legacy account signed in. Add your email for future sign-ins.'));if(accountFlow('signed_in')&&returnContext)focusAccountReturn();});};
$('account-link-email').onsubmit=e=>{e.preventDefault();busy(e.currentTarget,async()=>{await api('link_email',{email:$('link-email').value,password:$('link-password').value});clearSecrets();await refresh();await render();status(T('登录邮箱已绑定；验证状态见账户信息。','Sign-in email added. See its verification status above.'));});};
$('account-rotate-recovery').onsubmit=e=>{e.preventDefault();busy(e.currentTarget,async()=>{const username=state.user.email||state.user.username,j=await api('rotate_recovery',{password:$('rotate-password').value});clearSecrets();recoveryBox(j.recovery_code,username);status(T('旧恢复码已失效，请保存新恢复码。','The old recovery code is invalid. Save the new code.'));});};
$('account-change-password').onsubmit=e=>{e.preventDefault();busy(e.currentTarget,async()=>{await api('change_password',{old_password:$('change-current').value,new_password:$('change-new').value});clearSecrets();await refresh();await render();tab('login');status(T('密码已修改，请重新登录。','Password changed. Please sign in again.'));});};
$('account-delete').onsubmit=e=>{e.preventDefault();if(!confirm(T('删除免费账户和关注清单？付费项目不会在此删除。','Delete your free account and followed list? Paid projects are not deleted here.')))return;busy(e.currentTarget,async()=>{await api('delete_account',{password:$('delete-password').value,confirm:true});clearSecrets();await refresh();await render();recovery='';$('account-recovery').hidden=true;status(T('免费账户已删除。','Free account deleted.'));});};
document.addEventListener('bpj-account-state',()=>{render().catch(()=>{});});
ready.then(async()=>{tab(mailReceipt?.action==='verify'||new URLSearchParams(location.search).get('mode')==='login'?'login':'register');if(state.error)status(message(state.failureCode),true);else status(state.user?T('已登录免费账户。','Signed in to your free account.'):'');await render();});

const mailReceipt=window.__bpjMailReceipt||null;delete window.__bpjMailReceipt;
const providerErrors={google_unavailable:T('暂时无法连接 Google 身份验证服务，请稍后点击“重新选择 Google 账户”。也可改用邮箱注册或登录。','Google identity verification is temporarily unavailable. Choose your Google account again shortly, or use email registration/sign-in.'),not_configured:T('此登录或邮件服务尚未接通。','This sign-in or email service is not configured yet.'),invalid_token:T('链接已失效或已使用，请重新发起。','This link expired or was used. Start again.'),invalid_google_credential:T('Google 授权未通过，请重新尝试。','Google authorization was not accepted. Try again.'),google_nonce_expired:T('Google 授权已过期，请点击“重新选择 Google 账户”。','Google authorization expired. Choose a Google account again.'),google_proof_required:T('Google 确认已过期，请重新选择 Google 账户。','Google confirmation expired. Choose a Google account again.'),google_nonce_required:T('本次 Google 授权状态已失效。请点击“重新选择 Google 账户”，再继续登录。','This Google authorization is no longer active. Click “Choose a Google account again” to restart sign-in.'),google_proof_invalid:T('Google 确认已过期，请重新选择 Google 账户。','Google confirmation expired. Choose Google again.'),invalid_google_token:T('Google 授权未通过，请重新选择账户或使用邮箱登录。','Google authorization failed. Choose Google again or use email sign-in.'),google_link_conflict:T('此 Google 身份已关联账户，无法重复关联。','This Google identity is already linked to an account.'),google_email_mismatch:T('Google 邮箱与当前账户不一致。','The Google email does not match this account.'),invalid_password:errors.invalid_credentials};
for(const [code,text] of Object.entries(providerErrors))if(code.startsWith('google_')||code==='invalid_google_token')errors[code]=text;
async function providerApi(endpoint,body){const ticket=identityVersion,owner=state.user?.id;epoch++;loading=null;providerPending++;try{const r=await fetch('/api/'+endpoint,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}),j=await r.json();if(!r.ok||!j.ok){const e=Error(providerErrors[j.error]||message(j.error));e.code=j.error;throw e;}if(ticket!==identityVersion||state.user?.id!==owner)throw Error(message('session_changed'));return j;}finally{providerPending--;}}
$('account-request-reset').onsubmit=e=>{e.preventDefault();busy(e.currentTarget,async()=>{await providerApi('account-email',{action:'request_reset',email:$('reset-request-email').value,lang:zh?'zh':'en'});status(T('如果该邮箱对应已验证账户，我们会向它发送重置链接。请检查收件箱和垃圾邮件。','If this address has a verified account, we will send a reset link. Check your inbox and spam folder.'));});};
$('account-send-verification').onclick=async()=>{const b=$('account-send-verification');b.disabled=true;try{await providerApi('account-email',{action:'request_verify',account_id:state.user?.id,lang:zh?'zh':'en'});status(T('验证请求已接受，请检查登录邮箱。','Verification requested. Check your sign-in email.'));}catch(e){status(e.message,true);}finally{b.disabled=false;}};
if(mailReceipt){$('account-mail-action').hidden=false;$('account-mail-action-status').textContent=mailReceipt.action==='verify'?T('先登录接收邮件的账户，再确认邮箱验证。','Sign in to the account that received this email, then confirm verification.'):T('设置新密码后，旧登录会话与旧恢复码会失效。','Setting a new password invalidates old sessions and the old recovery code.');$('account-confirm-email').hidden=mailReceipt.action!=='verify';$('account-email-reset').hidden=mailReceipt.action!=='reset';}
$('account-confirm-email').onclick=async()=>{if(!mailReceipt)return;const b=$('account-confirm-email');b.disabled=true;try{if(!state.user)throw Error(errors.unauthorized);await providerApi('account-email',{action:'verify',account_id:state.user.id,token:mailReceipt.token});mailReceipt.token='';$('account-mail-action').hidden=true;await refresh();status(T('邮箱已验证。','Email verified.'));}catch(e){status(e.message,true);}finally{b.disabled=false;}};
$('account-email-reset').onsubmit=e=>{e.preventDefault();busy(e.currentTarget,async()=>{if(!mailReceipt?.token)throw Error(providerErrors.invalid_token);const j=await providerApi('account-email',{action:'reset',token:mailReceipt.token,new_password:$('email-reset-password').value});mailReceipt.token='';clearSecrets();$('account-mail-action').hidden=true;const oldId=state.user?.id;if(oldId){identityVersion++;document.dispatchEvent(new CustomEvent('bpj-account-identity',{detail:{oldId,newId:undefined,newUser:null}}));}state.user=null;state.favorites=[];changed();if(j.recovery_code)recoveryBox(j.recovery_code,j.email||'');await refresh().catch(()=>{});tab('login');status(T('密码已重置。保存新恢复码后，请使用邮箱和新密码登录。','Password reset. Save your new recovery code, then sign in with your email and new password.'));});};
let googleFlowVersion=0;function showGoogleLink(){if(googlePendingEmail&&state.user?.email?.toLowerCase()!==googlePendingEmail){$('account-confirm-google').hidden=true;status(T('请登录刚才授权的 Google 邮箱对应账户，或重新选择 Google 账户。','Sign in to the account matching the authorized Google email, or choose Google again.'),true);return;}$('account-confirm-google').hidden=false;const details=$('account-confirm-google').closest('details');if(details)details.open=true;$('account-confirm-google').scrollIntoView({block:'center'});status(T('请在账户安全中输入当前密码，确认关联 Google。','Enter your current password in account security to confirm Google linking.'));}
let gisPromise;function loadGIS(){if(gisPromise)return gisPromise;gisPromise=new Promise((resolve,reject)=>{if(window.google?.accounts?.id)return resolve();const script=document.createElement('script');script.src='https://accounts.google.com/gsi/client';script.async=true;script.onload=resolve;script.onerror=()=>{gisPromise=null;reject(Error(T('Google 登录暂时无法加载，请使用邮箱登录。','Google sign-in could not load. Use email sign-in.')));};document.head.append(script);});return gisPromise;}
// A non-identifying suggestion removes a naming decision, not an identity check.
// Keep anything the user typed; the server still enforces valid, unique names.
function suggestGoogleDisplayName(){const input=$('register-username');if(input.value.trim())return;try{const bytes=new Uint8Array(8);crypto.getRandomValues(bytes);input.value='member_'+Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');}catch{}}
function googleOnboard(j){$('account-google-button').hidden=true;$('account-google-button').replaceChildren();googlePendingEmail=(j.email||'').trim().toLowerCase();if(j.state==='needs_link'){googleOnboarding=false;googlePendingLink=true;tab('login');$('login-email').value=j.email||'';status(T('这个邮箱已有账户。请先使用密码登录，再在账户安全中确认关联 Google。','This email already has an account. Sign in with your password, then confirm Google linking in account security.'));return;}googleOnboarding=true;tab('register');suggestGoogleDisplayName();if(j.email)$('register-email').value=j.email;$('register-email').readOnly=!!j.email;status(T('Google 身份已确认。已提供可在提交前修改的显示名；设置备用密码后即可创建账户。','Google identity confirmed. You can edit the suggested display name before submitting. Set a backup password to create your account.'));}
async function beginGoogle(link=false){
 const flow=++googleFlowVersion,owner=state.user?.id,box=$(link?'account-google-link-button':'account-google-button');
 // A nonce is consumed once. A repeated GIS callback must not overwrite a
 // successful onboarding/sign-in with an error for the already-cleared cookie.
 let submitted=false;box.hidden=true;box.replaceChildren();
 await loadGIS();if(flow!==googleFlowVersion||owner!==state.user?.id)return;
 const j=await providerApi('account-google',{action:'start',intent:link?'link':'signin',...(link?{account_id:owner}:{})});
 if(flow!==googleFlowVersion||owner!==state.user?.id)return;
 window.google.accounts.id.initialize({client_id:j.client_id,nonce:j.nonce,auto_select:false,callback:async response=>{
  if(flow!==googleFlowVersion||owner!==state.user?.id||submitted)return;
  submitted=true;box.hidden=true;box.replaceChildren();
  try{
   const r=await providerApi('account-google',{action:'credential',credential:response.credential});
   if(flow!==googleFlowVersion||owner!==state.user?.id)return;
   box.hidden=true;box.replaceChildren();
   if(r.state==='signed_in'){await refresh();status(T('已通过 Google 登录。','Signed in with Google.'));if(accountFlow('signed_in')&&returnContext)focusAccountReturn();}
   else if(link){googlePendingEmail=(r.email||'').trim().toLowerCase();googlePendingLink=true;showGoogleLink();status(T('Google 身份已确认，请输入当前密码确认关联。','Google identity confirmed. Enter your current password to link.'));}
   else googleOnboard(r);
  }catch(e){if(flow===googleFlowVersion&&owner===state.user?.id)status(e.message,true);}
 }});
 box.hidden=false;
 window.google.accounts.id.renderButton(box,{type:'standard',theme:'outline',size:'large',text:link?'continue_with':'signin_with',width:Math.min(320,Math.max(200,box.clientWidth||280)),locale:zh?'zh_CN':'en'});
}
async function retryGoogle(link,button){if(!googleAvailable||state.error)return;button.disabled=true;try{await beginGoogle(link);googleOnboarding=false;googlePendingLink=false;googlePendingEmail='';$('register-email').readOnly=false;$('account-confirm-google').hidden=true;status(T('请选择 Google 账户继续。','Choose a Google account to continue.'));}catch(e){status(e.message,true);}finally{button.disabled=false;}}
$('account-google-email').onclick=()=>{googleFlowVersion++;googleOnboarding=false;googlePendingLink=false;googlePendingEmail='';$('register-email').readOnly=false;tab('register');status(T('请填写邮箱、显示名和密码完成注册，已有账户可切换到登录。','Register with email, display name and password, or switch to sign in.'));};
$('account-google-retry').onclick=()=>retryGoogle(false,$('account-google-retry'));
$('account-google-link-retry').onclick=()=>retryGoogle(true,$('account-google-link-retry'));
$('account-confirm-google').onsubmit=e=>{e.preventDefault();busy(e.currentTarget,async()=>{await providerApi('account-google',{action:'link',account_id:state.user?.id,password:$('google-link-password').value,confirmed:true});clearSecrets();googlePendingLink=false;$('account-confirm-google').hidden=true;await refresh();status(T('Google 已关联，以后可使用 Google 登录此账户。','Google linked. You can now use Google to sign in to this account.'));});};
let googleOwner;document.addEventListener('bpj-account-state',()=>{if(!googleAvailable||state.error)return;const owner=state.user?.id||null;if(owner===googleOwner)return;googleOwner=owner;if(owner&&googlePendingLink){showGoogleLink();return;}if(owner)beginGoogle(true).catch(e=>{$('account-provider-note').textContent=e.message;});else beginGoogle(false).catch(e=>{$('account-google-status').textContent=e.message;});});
document.addEventListener('bpj-account-identity',e=>{if(e.detail.oldId&&!e.detail.newUser){googlePendingLink=false;googlePendingEmail='';}googleFlowVersion++;googleOnboarding=false;$('register-email').readOnly=false;$('account-confirm-google').hidden=true;if($('account-submissions-list'))$('account-submissions-list').replaceChildren();if($('account-maker-status'))$('account-maker-status').textContent='';});
const genPwdBtn=$('account-gen-password');
if(genPwdBtn){
 genPwdBtn.onclick=async()=>{
  const alphabet='ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#';
  const bytes=new Uint8Array(16);
  crypto.getRandomValues(bytes);
  const pwd=Array.from(bytes,b=>alphabet[b%alphabet.length]).join('');
  const inp=$('register-password');
  inp.value=pwd;
  let copied=false;
  try{if(navigator.clipboard?.writeText){await navigator.clipboard.writeText(pwd);copied=true;}}catch{}
  status(copied
   ? T('已生成 16 位安全备用密码并复制到剪贴板（可直接使用浏览器密码管理器保存）。','Generated a 16-character backup password and copied it to your clipboard.')
   : T('已生成并填入 16 位安全备用密码，提交注册时可使用浏览器密码管理器保存。','Generated and filled a 16-character backup password. Save it in your browser password manager on submit.'));
 };
}
async function loadMakerSubmissions(){
 const box=$('account-submissions-list'),note=$('account-maker-status'),btn=$('account-load-submissions');
 if(!box||!note||!state.user)return;
 const owner=state.user.id;
 if(btn)btn.disabled=true;
 note.textContent=T('正在读取你的工具提交与收录统计…','Loading your submitted tools & traffic stats…');
 try{
  const r=await fetch('/api/account-submissions',{credentials:'same-origin',cache:'no-store'});
  const j=await r.json();
  if(state.user?.id!==owner)return;
  if(!r.ok||!j.ok)throw Error(message(j.error||'unavailable'));
  box.replaceChildren();
  const items=Array.isArray(j.submissions)?j.submissions:[];
  if(!j.email_verified&&Number(j.unverified_match_count)>0){
   note.textContent=T(
    `检测到当前登录邮箱下有 ${j.unverified_match_count} 条待认领的工具提交！请先点击上方“验证邮箱”按钮完成验证，验证后立即自动归入此处。`,
    `Found ${j.unverified_match_count} unlinked tool submission(s) under your email! Click “Verify email” above to confirm mailbox ownership and auto-claim them.`
   );
  }else if(!items.length){
   note.textContent=j.email_verified
    ? T('当前账户下暂无工具提交记录。去“提交新工具”入驻后将自动出现在这里。','No submitted tools under this account yet. Submit a tool and it will appear here automatically.')
    : T('当前账户下暂无直接提交记录。如果你曾用该邮箱提交过工具，请先点击上方“验证邮箱”自动认领。','No linked submissions yet. If you previously submitted with this email, click “Verify email” above to auto-claim.');
  }else{
   note.textContent=T(`已归集 ${items.length} 个提交工具。可随时补充免费额度官方出处，免重复排队。`,`Claimed ${items.length} submitted tool(s). You can update official free-tier proof anytime without losing queue position.`);
  }
  for(const item of items){
   const card=element('article');
   card.className='account-item';
   card.style.flexDirection='column';
   card.style.alignItems='stretch';
   const top=element('div');
   const titleStrong=element('strong',item.name+(item.host?` (${item.host})`:''));
   const badge=element('p',item.status==='listed'
    ? T(`状态：✅ 已正式收录 · 近 7 天详情页浏览 ${item.views_7d} 次 · 官网点击 ${item.outbound_clicks_7d} 次`+(item.domain_claimed?' · 已获域名认证徽章':''),
        `Status: ✅ Listed · 7-day views: ${item.views_7d} · Outbound clicks: ${item.outbound_clicks_7d}`+(item.domain_claimed?' · Domain badge verified':''))
    : T(`状态：⏳ 核实排队中（提交日期：${item.created||'近期'}）`,`Status: ⏳ In verification queue (submitted: ${item.created||'recently'})`));
   top.append(titleStrong,badge);
   if(item.listed_slug){
    const links=element('div');
    links.className='account-actions';
    const viewA=element('a',T('查看站内工具页 →','View listing →'));
    viewA.href=pre+'/tools/'+encodeURIComponent(item.listed_slug);
    const claimA=element('a',item.domain_claimed?T('域名认证已生效 ✓','Domain verified ✓'):T('申请官方域名认证徽章 →','Verify official domain badge →'));
    claimA.href=pre+'/claim';
    links.append(viewA,claimA);
    top.append(links);
   }
   const editForm=element('form');
   const lbl=element('label',T('免费额度与官方定价页出处（随时更新）：','Free-tier details & official pricing URL (editable anytime):'));
   const ta=element('textarea');
   ta.rows=2;ta.maxLength=500;ta.value=item.note||'';
   ta.style.width='100%';ta.style.boxSizing='border-box';ta.style.padding='8px';ta.style.marginTop='6px';
   const saveBtn=element('button',T('保存备注更新','Save note update'));
   saveBtn.type='submit';
   const saveMsg=element('small','');
   editForm.append(lbl,ta,saveBtn,saveMsg);
   editForm.onsubmit=async ev=>{
    ev.preventDefault();
    saveBtn.disabled=true;
    saveMsg.textContent=T('保存中…','Saving…');
    try{
     const resp=await fetch('/api/account-submissions',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'update_note',account_id:owner,submission_id:item.id,note:ta.value})});
     const resJ=await resp.json();
     if(!resp.ok||!resJ.ok)throw Error(message(resJ.error||'unavailable'));
     ta.value=resJ.note||'';
     saveMsg.textContent=T('✓ 已更新免费额度备注（队列位置保持不变）。','✓ Free-tier note updated (queue position preserved).');
    }catch(err){
     saveMsg.textContent=err.message||T('保存失败，请重试。','Save failed. Please retry.');
    }finally{
     saveBtn.disabled=false;
    }
   };
   card.append(top,editForm);
   box.append(card);
  }
 }catch(e){
  note.textContent=e.message||T('暂时无法读取工具提交记录，请稍后重试。','Submitted tools could not be loaded right now. Retry shortly.');
 }finally{
  if(btn)btn.disabled=state.error;
 }
}
if($('account-load-submissions'))$('account-load-submissions').onclick=()=>loadMakerSubmissions();
document.addEventListener('bpj-account-flow',e=>{
 if((fromSubmitFlow||location.hash==='#account-maker-panel')&&state.user&&(e.detail?.stage==='signed_in'||e.detail?.stage==='recovery_confirmed')){
  loadMakerSubmissions().catch(()=>{});
 }
});
ready.then(async()=>{const capabilities=await Promise.allSettled([fetch('/api/account-email',{credentials:'same-origin',cache:'no-store'}).then(r=>r.json()),fetch('/api/account-google',{credentials:'same-origin',cache:'no-store'}).then(r=>r.json())]);mailAvailable=capabilities[0].status==='fulfilled'&&capabilities[0].value.available===true;googleAvailable=capabilities[1].status==='fulfilled'&&capabilities[1].value.available===true;accountFlow('providers_ready');$('account-mail-availability').textContent=mailAvailable?T('仅向已验证邮箱发送找回邮件。','Reset emails are sent only to verified addresses.'):T('邮件找回暂未接通，请使用下方恢复码找回。','Email reset is not configured yet. Use your recovery code below.');$('account-google').hidden=!googleAvailable;if(googleAvailable){const g=capabilities[1].value;googleOwner=state.user?.id||null;if(g.onboarding){googlePendingEmail=(g.onboarding.email||'').trim().toLowerCase();if(state.user){googlePendingLink=true;showGoogleLink();}else googleOnboard(g.onboarding);}else if(!state.error)await beginGoogle(!!state.user).catch(e=>{$('account-google-status').textContent=e.message;});}await render();if(state.user&&(fromSubmitFlow||location.hash==='#account-maker-panel'))loadMakerSubmissions().catch(()=>{});});
})();
