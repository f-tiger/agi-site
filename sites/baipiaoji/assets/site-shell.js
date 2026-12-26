(()=>{const zh=document.documentElement.lang.startsWith('zh'),base=zh?'':'/en';
const params=new URLSearchParams(location.search);
const qa=['__ci','__probe','__qa','qa','ci','ci_audit'].some(k=>params.has(k));
const blockedUa=/HeadlessChrome|Playwright|Puppeteer|PhantomJS|Selenium|WebDriver|Chrome-Lighthouse|bot|crawler|spider/i.test(String(navigator.userAgent||'').replace(/\bCubot\b/gi,''));
function isAnalyticsBlocked(){
  let optOut='',choice='';
  try{optOut=localStorage.getItem('analytics_opt_out')||'';choice=localStorage.getItem('fleet_ga4_choice_v1')||'';}catch{}
  return qa||location.hostname!=='baipiaoji.com'||navigator.webdriver===true||blockedUa||navigator.doNotTrack==='1'||navigator.globalPrivacyControl===true||optOut==='1'||choice==='denied';
}
function cleanPublicDomain(raw){
  try{
    const s=String(raw||'').trim();
    const u=/^https?:\/\//i.test(s)?new URL(s):new URL('https://'+s);
    if(!/^https?:$/.test(u.protocol)||u.username||u.password)return '';
    const h=u.hostname.replace(/^www\./i,'').replace(/\.$/,'').toLowerCase();
    if(!h||/^[\d.]+$/.test(h)||h==='localhost'||/\.(?:localhost|local|internal|invalid)$/.test(h))return '';
    return /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$/.test(h)?h:'';
  }catch{return '';}
}
window.bpjTrackKeyEvent=function(eventName,{targetDomain='baipiaoji.com',slotPosition='inline'}={}){
  if(isAnalyticsBlocked())return false;
  const dom=cleanPublicDomain(targetDomain);
  if(!dom)return false;
  try{
    window.dispatchEvent(new CustomEvent('fleet:business',{detail:{name:'key:'+eventName+':'+slotPosition+':'+dom}}));
    return true;
  }catch{return false;}
};
const main=document.querySelector('main');if(main&&!document.getElementById('bpj-main')){const anchor=document.createElement('span');anchor.id='bpj-main';anchor.tabIndex=-1;main.prepend(anchor);}
const emit=(a)=>{if(!isAnalyticsBlocked()&&window.bpjEv)window.bpjEv('home','/discovery/'+a);};
document.querySelectorAll('[data-bpj-next]').forEach(a=>a.addEventListener('click',()=>emit('next'+new URL(a.href).pathname)));
document.querySelectorAll('[data-bpj-share]').forEach(button => {
  const box = button.closest('[data-share-url]');
  const toolShare = box.hasAttribute('data-tool-share');
  const mode = button.dataset.bpjShare;
  if (toolShare) button.hidden = mode === 'native' && typeof navigator.share !== 'function';
  button.addEventListener('click', async () => {
    const status = box.querySelector('[role=status]');
    let target;
    try {
      target = new URL(box.dataset.shareUrl);
      if (target.origin !== location.origin) return;
    } catch {
      return;
    }
    target.hash = '';
    target.search = toolShare ? 'utm_source=reader_share&utm_medium=share&utm_campaign=free-tools' : '';
    const title = box.dataset.shareTitle || document.title;
    const url = target.href;
    const native = mode === 'native' && typeof navigator.share === 'function';
    status.replaceChildren();
    try {
      if (native) await navigator.share({title, url});
      else await navigator.clipboard.writeText(mode === 'cite' ? `[${title}](${url}) — BPJ` : url);
      if (toolShare) {
        status.textContent = native ? (zh ? '已调用系统分享。' : 'Opened system sharing.') : (zh ? '分享链接已复制。' : 'Share link copied.');
        if (!isAnalyticsBlocked()) {
          emit('share/ai-featured/' + (native ? 'native' : 'copy'));
        }
      } else {
        status.textContent = zh ? '已完成。分享的是公开页面链接，不包含你的文件或项目内容。' : 'Done. Only the public page link is shared, without your files or project contents.';
        emit('share/' + mode);
      }
    } catch (error) {
      if (native && error.name === 'AbortError') return;
      status.append(document.createTextNode(zh ? '请复制这个公开链接：' : 'Copy this public link: '));
      const input = document.createElement('input');
      input.readOnly = true;
      input.value = url;
      input.setAttribute('aria-label', zh ? '公开页面链接' : 'Public page link');
      status.append(input);
      input.select();
    }
  });
});

// Dual-track Submit Tool slide-over drawer (keeps real humans submitting smoothly while /submit is noindex)
let submitConfigPromise=null,turnstileScriptPromise=null,drawerEl=null,drawerOpenedAt=0,drawerWidgetId=null,drawerTurnstileToken='';
function fetchSubmitConfig(){
  if(!submitConfigPromise){
    submitConfigPromise=fetch('/api/submit?config=1',{cache:'no-store'})
      .then(r=>r.ok?r.json():null)
      .catch(()=>null)
      .then(d=>({
        turnstile_site_key:String(d?.turnstile_site_key||'').trim(),
        fast_track_checkout_url:String(d?.fast_track_checkout_url||'').trim(),
        min_dwell_ms:Number(d?.min_dwell_ms)||2500
      }));
  }
  return submitConfigPromise;
}
function loadTurnstileApi(){
  if(window.turnstile)return Promise.resolve(window.turnstile);
  if(!turnstileScriptPromise){
    turnstileScriptPromise=new Promise((resolve)=>{
      const s=document.createElement('script');
      s.src='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
      s.async=true;s.defer=true;
      s.onload=()=>resolve(window.turnstile||null);
      s.onerror=()=>resolve(null);
      document.head.appendChild(s);
    });
  }
  return turnstileScriptPromise;
}
function safeOrigin(raw){
  try{
    let s=String(raw||'').trim();
    if(s&&!/^https?:\/\//i.test(s)&&/^[a-z0-9.-]+\.[a-z]{2,}(?:\/.*)?$/i.test(s))s='https://'+s;
    const u=new URL(s);
    const dom=cleanPublicDomain(u.hostname);
    return u.protocol==='https:'&&dom?u.origin:'';
  }catch{return '';}
}
function ensureSubmitDrawer(){
  if(drawerEl)return drawerEl;
  const wrap=document.createElement('div');
  wrap.id='bpj-submit-drawer';
  wrap.className='bpj-drawer-backdrop';
  wrap.hidden=true;
  wrap.setAttribute('role','dialog');
  wrap.setAttribute('aria-modal','true');
  wrap.setAttribute('aria-labelledby','bpj-drawer-title');
  const fallbackFastHref=base+'/advertise?source=submit&fasttrack=1&tier=fasttrack29'+(qa?'&__ci=1':'')+'#adForm';
  const accountHref=base+'/account?from=submit&next='+encodeURIComponent((base||'')+'/submit');
  wrap.innerHTML=`<div class="bpj-drawer-panel">
    <div class="bpj-drawer-head">
      <div>
        <span class="bpj-drawer-eyebrow">${zh?'零人工客服 · 双轨透明收录':'Zero-support dual-track submission'}</span>
        <h2 id="bpj-drawer-title">${zh?'提交 AI 工具 / 免费额度勘误':'Submit an AI tool or quota fix'}</h2>
      </div>
      <button type="button" class="bpj-drawer-close" data-drawer-close aria-label="${zh?'关闭抽屉':'Close drawer'}">✕</button>
    </div>
    <div class="bpj-drawer-body">
      <section class="bpj-drawer-track bpj-drawer-track-fast" aria-label="${zh?'付费极速核实通道':'Paid Fast-Track Verification'}">
        <div class="bpj-drawer-track-head">
          <strong>${zh?'⚡ 通道 B：24–48h 优先核实 + 14 天类目赞助位':'⚡ Track B: 24–48h Priority Verify + 14d Sponsored Slot'}</strong>
          <span class="bpj-drawer-pill bpj-drawer-pill-fast">$29</span>
        </div>
        <p>${zh?'一次性 $29 极速核实与上架（Creem 国际卡 / Apple Pay）：24–48 小时内优先完成官方额度条款人工+脚本双核实，点亮「已核实出处」徽章并附带 14 天类目标注赞助位（含 rel="sponsored"）。':'One-time $29 fast-track fee via Creem (Card / Apple Pay): 24–48h priority manual + automated verification of official quota terms, Verified Source badge, and a 14-day labeled category sponsored card (rel="sponsored").'}</p>
        <p class="bpj-drawer-promise">${zh?'🛡️ 明确承诺：审核不通过 100% 全额原路退款；绝不出售收录结论，零流量造假承诺。':'🛡️ Explicit guarantee: 100% full refund if eligibility fails. Payment buys queue priority &amp; labeled ad space only — zero fake traffic guarantees.'}</p>
        <a class="bpj-drawer-btn-fast" id="bpjDrawerFastCta" href="${fallbackFastHref}" data-fast-track-checkout="submit_drawer" data-slot-position="submit_drawer">${zh?'⚡ $29 极速核实与上架（Creem）→':'⚡ $29 Fast-Track Checkout (Creem) →'}</a>
      </section>
      <section class="bpj-drawer-track" aria-label="${zh?'免费社区收录通道':'Free Community Listing Track'}">
        <div class="bpj-drawer-track-head">
          <strong>${zh?'📋 通道 A：免费社区收录 / 额度勘误':'📋 Track A: Free Community Listing / Quota Fix'}</strong>
          <span class="bpj-drawer-pill">${zh?'$0 · 常规核实队列':'$0 · Standard queue'}</span>
        </div>
        <p class="bpj-drawer-note">${zh?'常规社区核实周期约 7–30 个工作日（按提交顺序逐条核对官方定价页出处）。为拦截目录群发机器人，免费队列需先 10 秒 Google / 账户登录并填写官方定价/额度来源 URL。':'Standard review queue takes ~7–30 business days in order received. To stop directory spam bots, the free queue requires a 10s Google / account sign-in plus the official pricing/docs source URL.'}</p>
        <div id="bpjDrawerAccountBar" class="bpj-drawer-account-bar" hidden></div>
        <div id="bpjDrawerAuthPrompt" class="bpj-drawer-auth-prompt">
          <span>${zh?'🛡️ 免费提交前需先 10 秒 Google / 账户登录验证真人（草稿自动保留，登录后自动回填）：':'🛡️ Free submission requires a 10s Google / account sign-in (draft auto-saves):'}</span>
          <a id="bpjDrawerAuthLink" href="${accountHref}">${zh?'🔐 10 秒登录验证真人 →':'🔐 10s human sign-in →'}</a>
        </div>
        <form id="bpjDrawerForm" class="bpj-drawer-form">
          <label><span>${zh?'工具名称 *':'Tool name *'}</span><input type="text" name="name" required maxlength="80" placeholder="${zh?'例如：Cursor / DeepSeek':'e.g. Cursor / DeepSeek'}"></label>
          <label><span>${zh?'工具官方网址 *':'Tool official URL *'}</span><input type="text" inputmode="url" autocapitalize="none" autocorrect="off" spellcheck="false" name="url" required maxlength="300" placeholder="example.com（自动补全 https://）"></label>
          <label><span>${zh?'官方定价页 / 免费额度出处 URL *':'Official pricing / free-tier source URL *'}</span><input type="text" inputmode="url" autocapitalize="none" autocorrect="off" spellcheck="false" name="source_url" required maxlength="300" placeholder="example.com/pricing"></label>
          <label><span>${zh?'免费额度说明或勘误内容（可选）':'Free-tier summary or correction note (optional)'}</span><textarea name="note" rows="2" maxlength="400" placeholder="${zh?'例如：每天 50 次请求，重置周期为 UTC 0 点':'e.g. 50 requests/day resetting at 00:00 UTC'}"></textarea></label>
          <label><span>${zh?'通知邮箱（可选，仅用于回复结果）':'Email (optional, status notice only)'}</span><input type="email" name="email" maxlength="254" placeholder="you@domain.com"></label>
          <input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true" class="bpj-drawer-hp">
          <div id="bpjDrawerTurnstile" class="bpj-drawer-turnstile" hidden></div>
          <button type="submit" id="bpjDrawerSubmitBtn" class="bpj-drawer-btn-submit">${zh?'提交免费核实队列':'Submit to free review queue'}</button>
          <div id="bpjDrawerMsg" class="bpj-drawer-msg" role="status" aria-live="polite"></div>
        </form>
        <div id="bpjDrawerPost" class="bpj-drawer-post" data-dual-fasttrack-gate="1" hidden>
          <p id="bpjDrawerPostText" style="margin:0;font-weight:700;font-size:13.5px"></p>
          <div class="bpj-drawer-gate-opt bpj-drawer-gate-opt-badge">
            <div class="bpj-drawer-track-head" style="margin-bottom:2px">
              <strong>${zh?'🏅 选项 1：免费挂 SVG 徽章 · 7 天优先人工核实':'🏅 Option 1: Free SVG Badge · 7-Day Priority Review'}</strong>
              <span class="bpj-drawer-pill">$0</span>
            </div>
            <p style="margin:0;font-size:12.4px">${zh?'代码已自动预选，选格式一键复制并挂至官网首页，点击实时核验即升 7 天优先人工核实队列（跳过 30 天常规排队）：':'Pre-selected below — pick HTML, Markdown, or Next.js, paste on your homepage, and verify live for the 7-day priority review queue (skip the 30-day backlog):'}</p>
            <div class="bpj-drawer-badge-swatches">
              <span class="bpj-drawer-badge-swatch"><img src="/assets/featured-badge.svg" alt="Featured on BaiPiaoJi" width="176" height="32" style="display:block;width:176px;height:32px;max-width:100%"></span>
              <span class="bpj-drawer-badge-swatch is-dark"><img src="/assets/featured-badge.svg" alt="Featured on BaiPiaoJi" width="176" height="32" style="display:block;width:176px;height:32px;max-width:100%"></span>
            </div>
            <div class="bpj-drawer-badge-tabs" role="tablist" aria-label="${zh?'选择徽章格式':'Badge snippet format'}">
              <button type="button" class="bpj-drawer-badge-tab" role="tab" aria-selected="true" data-drawer-badge-tab="html">HTML</button>
              <button type="button" class="bpj-drawer-badge-tab" role="tab" aria-selected="false" data-drawer-badge-tab="md">Markdown</button>
              <button type="button" class="bpj-drawer-badge-tab" role="tab" aria-selected="false" data-drawer-badge-tab="nextjs">Next.js</button>
            </div>
            <textarea id="bpjDrawerBadgeCode" class="bpj-drawer-code" readonly rows="2" aria-label="${zh?'预选徽章代码':'Pre-selected badge snippet'}"></textarea>
            <p class="bpj-drawer-fmt-note" data-drawer-badge-md-note="1" role="note" hidden>${zh?'说明：GitHub README 会自动给外链加上 rel="nofollow"，因此 Markdown 徽章适合仓库展示；若要通过 /api/verify-badge 实时核验并激活 7 天优先队列，请把 HTML 或 Next.js 代码放在你自己的官网首页或页脚。':'Heads-up: GitHub READMEs automatically add rel="nofollow" to external links. Use Markdown for README visibility, or paste HTML / Next.js on your own homepage/footer to pass /api/verify-badge for 7-day priority review.'}</p>
            <label class="bpj-drawer-url-label"><span>${zh?'徽章所在公开页面 URL（可选，支持 /about 或 /partners 子路径）：':'Public page URL where you placed the badge (optional, supports /about or /partners):'}</span><input type="text" id="bpjDrawerBadgeUrl" class="bpj-drawer-url-input" inputmode="url" autocapitalize="none" autocomplete="off" spellcheck="false" maxlength="300" placeholder="https://your-tool.com/"></label>
            <div class="bpj-drawer-gate-actions">
              <button type="button" id="bpjDrawerCopyBadge" class="bpj-drawer-btn-copy">${zh?'📋 复制 HTML 徽章':'📋 Copy HTML Snippet'}</button>
              <button type="button" id="bpjDrawerVerifyBadge" class="bpj-drawer-btn-verify">${zh?'✅ 立即测试并实时核验徽章':'✅ Test & Verify My Badge Live'}</button>
            </div>
            <div id="bpjDrawerVerifyPreview" class="bpj-drawer-verify-preview" data-verify-badge-preview="1">${zh?'将核验：HTTP 200 可抓取 <a>（无 rel="nofollow"）指向 https://baipiaoji.com，可选保留 featured-badge.svg。':'Checks: HTTP 200 crawlable <a href="https://baipiaoji.com"> (no rel="nofollow"), plus optional featured-badge.svg.'}</div>
            <div id="bpjDrawerVerifyMsg" class="bpj-drawer-msg" role="status" aria-live="polite"></div>
          </div>
          <div class="bpj-drawer-gate-opt bpj-drawer-gate-opt-paid">
            <div class="bpj-drawer-track-head" style="margin-bottom:2px">
              <strong>${zh?'⚡ 选项 2：免挂徽章 · Creem 优先核实与标注赞助位':'⚡ Option 2: No-Badge Paid Fast-Track (Creem)'}</strong>
              <span class="bpj-drawer-pill bpj-drawer-pill-fast">$29 / $79</span>
            </div>
            <div class="bpj-drawer-gate-actions">
              <a class="bpj-drawer-btn-fast" id="bpjDrawerPostFast29" href="${fallbackFastHref}" data-fast-track-checkout="submit_drawer_post" data-slot-position="submit_drawer">${zh?'⚡ $29 优先核实 + 14 天类目赞助位 →':'⚡ $29 Priority + 14d Sponsored Slot →'}</a>
              <a class="bpj-drawer-btn-ghost" id="bpjDrawerPostHome79" href="${base+'/advertise?source=submit&fasttrack=1&tier=homepage79'+(qa?'&__ci=1':'')+'#adForm'}" data-fast-track-checkout="submit_drawer_post" data-slot-position="submit_drawer">${zh?'🌟 $79 首页精选赞助 (30d) →':'🌟 $79 Homepage Sponsor (30d) →'}</a>
            </div>
          </div>
          <a id="bpjDrawerSiteReady" class="bpj-drawer-btn-ghost" href="https://siteready.agiscorecard.com/?utm_source=bpj&amp;utm_medium=prescan" target="_blank" rel="noopener" data-siteready-cta="bpj_drawer" data-slot-position="submit_drawer">${zh?'🔍 顺便免费秒检官网 WCAG 与 llms.txt ↗':'🔍 Run free WCAG & llms.txt pre-scan ↗'}</a>
        </div>
      </section>
      <p class="bpj-drawer-foot"><a href="${accountHref}">${zh?'已注册厂商？登录查看排期 →':'Founder account sign-in →'}</a> · <a href="${base}/submit" rel="nofollow">${zh?'打开完整提交与进度查询页 →':'Open full submission & queue lookup →'}</a></p>
    </div>
  </div>`;
  document.body.appendChild(wrap);
  const close=()=>{wrap.hidden=true;document.body.classList.remove('bpj-drawer-open');};
  wrap.addEventListener('click',e=>{if(e.target===wrap||e.target.closest('[data-drawer-close]'))close();});
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!wrap.hidden)close();});
  const BADGE_SNIPPETS={
    html:'<a href="https://baipiaoji.com" target="_blank" rel="noopener"><img src="https://baipiaoji.com/assets/featured-badge.svg" alt="Featured on BaiPiaoJi" width="176" height="32" /></a>',
    md:'[![Featured on BaiPiaoJi](https://baipiaoji.com/assets/featured-badge.svg)](https://baipiaoji.com)',
    nextjs:'<a href="https://baipiaoji.com" target="_blank" rel="noopener"><img src="https://baipiaoji.com/assets/featured-badge.svg" alt="Featured on BaiPiaoJi" width={176} height={32} /></a>'
  };
  const BADGE_LABELS={html:'HTML',md:'Markdown',nextjs:'Next.js'};
  const form=wrap.querySelector('#bpjDrawerForm'),msg=wrap.querySelector('#bpjDrawerMsg'),postBox=wrap.querySelector('#bpjDrawerPost'),postText=wrap.querySelector('#bpjDrawerPostText'),srLink=wrap.querySelector('#bpjDrawerSiteReady');
  const badgeCodeEl=wrap.querySelector('#bpjDrawerBadgeCode'),badgeMdNote=wrap.querySelector('[data-drawer-badge-md-note]'),badgeUrlInput=wrap.querySelector('#bpjDrawerBadgeUrl'),copyBadgeBtn=wrap.querySelector('#bpjDrawerCopyBadge'),verifyBadgeBtn=wrap.querySelector('#bpjDrawerVerifyBadge'),verifyMsgEl=wrap.querySelector('#bpjDrawerVerifyMsg'),verifyPreviewEl=wrap.querySelector('#bpjDrawerVerifyPreview');
  const badgeTabs=[...wrap.querySelectorAll('[data-drawer-badge-tab]')];
  let lastSubmittedUrl='',activeBadgeFmt='html';
  const safeBadgeTargetUrl=(raw)=>{
    let s=String(raw||'').trim().slice(0,300);
    if(!s)return '';
    if(!/^[a-z][a-z0-9+.-]*:/i.test(s)&&/^[a-z0-9.-]+\.[a-z]{2,}(?:\/.*)?$/i.test(s))s='https://'+s;
    try{const u=new URL(s);if(u.protocol!=='https:'&&u.protocol!=='http:')return '';if(u.username||u.password)return '';u.hash='';return u.href;}catch{return '';}
  };
  const mapBadgeFailSlug=(code)=>{
    if(code==='nofollow_present')return 'nofollow';
    if(code==='page_robots_nofollow'||code==='header_robots_nofollow')return 'robots_nofollow';
    if(code==='sponsored_or_ugc_present')return 'sponsored_ugc';
    if(code==='empty_anchor_rejected')return 'empty_anchor';
    if(code==='backlink_not_found'||code==='empty_html')return 'not_found';
    if(code==='unsafe_redirect_target'||code==='cross_domain_redirect_blocked'||code==='redirect_limit_exceeded'||code==='invalid_redirect_location')return 'redirect_blocked';
    if(code==='non_html_content_type')return 'non_html';
    if(code==='doh_lookup_failed')return 'doh_fail';
    if(code==='fetch_timeout_or_unreachable')return 'timeout';
    if(code==='rate_limited')return 'rate_limited';
    if(String(code||'').indexOf('upstream_http_')===0)return 'http_err';
    return 'other';
  };
  const selectDrawerSnippet=(focus=false)=>{
    if(!badgeCodeEl)return;
    try{if(focus)badgeCodeEl.focus({preventScroll:true});badgeCodeEl.select();badgeCodeEl.setSelectionRange?.(0,badgeCodeEl.value.length);}catch{}
  };
  const setDrawerCopyLabel=(done=false)=>{
    if(!copyBadgeBtn)return;
    const lbl=BADGE_LABELS[activeBadgeFmt]||'HTML';
    copyBadgeBtn.textContent=done?(zh?`✓ 已复制 ${lbl}`:`✓ Copied ${lbl}`):(zh?`📋 复制 ${lbl} 徽章`:`📋 Copy ${lbl} Snippet`);
  };
  if(badgeCodeEl){
    badgeCodeEl.value=BADGE_SNIPPETS.html;
    badgeCodeEl.addEventListener('focus',()=>selectDrawerSnippet(false));
    badgeCodeEl.addEventListener('click',()=>selectDrawerSnippet(false));
  }
  for(const tab of badgeTabs){
    tab.addEventListener('click',()=>{
      activeBadgeFmt=tab.dataset.drawerBadgeTab||'html';
      for(const t of badgeTabs)t.setAttribute('aria-selected',String(t===tab));
      if(badgeCodeEl)badgeCodeEl.value=BADGE_SNIPPETS[activeBadgeFmt]||BADGE_SNIPPETS.html;
      if(badgeMdNote)badgeMdNote.hidden=(activeBadgeFmt!=='md');
      setDrawerCopyLabel(false);
      selectDrawerSnippet(true);
    });
  }
  if(copyBadgeBtn){
    copyBadgeBtn.addEventListener('click',()=>{
      const txt=BADGE_SNIPPETS[activeBadgeFmt]||BADGE_SNIPPETS.html;
      if(!qa&&!isAnalyticsBlocked()&&window.bpjEv)window.bpjEv('biz','/biz/badge/copy/'+activeBadgeFmt);
      const onCopied=()=>{setDrawerCopyLabel(true);setTimeout(()=>setDrawerCopyLabel(false),2000);};
      const fallback=()=>{
        try{selectDrawerSnippet(true);if(document.execCommand?.('copy')){onCopied();return;}}catch{}
        if(verifyMsgEl){verifyMsgEl.className='bpj-drawer-msg';verifyMsgEl.textContent=zh?'代码已全选，请按 Ctrl+C / ⌘+C 复制。':'Snippet selected — press Ctrl+C / ⌘+C.';}
      };
      if(navigator.clipboard?.writeText)navigator.clipboard.writeText(txt).then(onCopied).catch(fallback);
      else fallback();
    });
  }
  if(verifyBadgeBtn&&verifyMsgEl){
    verifyBadgeBtn.addEventListener('click',async()=>{
      const rawUrl=(badgeUrlInput&&badgeUrlInput.value||'').trim();
      const targetUrl=safeBadgeTargetUrl(rawUrl||lastSubmittedUrl||form.elements.url.value);
      if(!targetUrl){
        verifyMsgEl.className='bpj-drawer-msg is-err';
        verifyMsgEl.textContent=zh?'请先提交或输入有效的公开 https:// 网址（如 https://your-tool.com/）。':'Please submit or enter a valid public https:// URL first (e.g. https://your-tool.com/).';
        return;
      }
      if(badgeUrlInput)badgeUrlInput.value=targetUrl;
      if(!qa&&!isAnalyticsBlocked()&&window.bpjEv)window.bpjEv('biz','/biz/badge/verify-attempt');
      verifyBadgeBtn.disabled=true;
      verifyMsgEl.className='bpj-drawer-msg';
      verifyMsgEl.textContent=zh?('⏳ 正在实时核验 '+targetUrl+' 的反链徽章…'):('⏳ Checking live backlink on '+targetUrl+'…');
      try{
        const vr=await fetch('/api/verify-badge'+(qa?'?__qa=1':''),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:targetUrl})});
        const vd=await vr.json().catch(()=>({ok:false}));
        if(vd&&vd.ok&&vd.verified){
          if(!qa&&!isAnalyticsBlocked()&&window.bpjEv)window.bpjEv('biz','/biz/badge/verify-ok');
          verifyBadgeBtn.textContent=zh?'✓ 已激活 7 天优先队列':'✓ 7-Day Priority Active';
          verifyMsgEl.className='bpj-drawer-msg is-ok';
          verifyMsgEl.textContent=zh?'🎉 徽章核验通过！已升级至 7 天优先人工核实队列（跳过 30 天常规排队）。':'🎉 Live badge verified! Upgraded to the 7-day priority editorial review queue.';
          window.bpjTrackKeyEvent('badge_verified_fasttrack',{targetDomain:'baipiaoji.com',slotPosition:'submit_drawer'});
          return;
        }
        const failReason=vd&&vd.reason||'';
        if(!qa&&!isAnalyticsBlocked()&&window.bpjEv)window.bpjEv('biz','/biz/badge/verify-fail/'+mapBadgeFailSlug(failReason));
        verifyBadgeBtn.disabled=false;
        verifyMsgEl.className='bpj-drawer-msg is-err';
        verifyMsgEl.textContent=failReason==='nofollow_present'
          ?(zh?'⚠️ 检测到链接带有 rel="nofollow"，请移除 nofollow 后再点核验。':'⚠️ Link found with rel="nofollow" — remove nofollow and verify again.')
          :failReason==='page_robots_nofollow'||failReason==='header_robots_nofollow'
          ?(zh?'⚠️ 目标页面或响应头含有 nofollow 指令，请移除后再试。':'⚠️ Target page or header carries a nofollow directive — remove it and retry.')
          :failReason==='sponsored_or_ugc_present'
          ?(zh?'⚠️ 检测到链接带有 sponsored / ugc 属性，请改为常规 <a> 链接后重试。':'⚠️ Link carries sponsored/ugc rel attribute — use a standard <a> link and retry.')
          :(zh?'尚未在目标页面检测到指向 https://baipiaoji.com 的有效链接，请发布徽章代码后重试（如放在 /about 等子页请填完整 URL）。':'No live link to https://baipiaoji.com detected yet — publish the snippet and retry (enter full URL if placed on /about or /partners).');
      }catch{
        if(!qa&&!isAnalyticsBlocked()&&window.bpjEv)window.bpjEv('biz','/biz/badge/verify-fail/network');
        verifyBadgeBtn.disabled=false;
        verifyMsgEl.className='bpj-drawer-msg is-err';
        verifyMsgEl.textContent=zh?'网络异常，请稍后重试。':'Network error — please retry shortly.';
      }
    });
  }
  const normUrlInput=(raw)=>{const s=String(raw||'').trim();return (s&&!/^https?:\/\//i.test(s))?('https://'+s):s;};
  const drawerAccountBar=wrap.querySelector('#bpjDrawerAccountBar');
  const drawerAuthPrompt=wrap.querySelector('#bpjDrawerAuthPrompt');
  const drawerAuthLink=wrap.querySelector('#bpjDrawerAuthLink');
  const drawerSubmitBtn=wrap.querySelector('#bpjDrawerSubmitBtn');
  const drawerTurnstileMount=wrap.querySelector('#bpjDrawerTurnstile');
  let drawerTurnstileSiteKey='';
  const saveDrawerDraft=()=>{
    try{
      const d={
        name:form.elements.name.value,
        url:normUrlInput(form.elements.url.value),
        source_url:normUrlInput(form.elements.source_url.value),
        note:form.elements.note.value,
        email:form.elements.email.value,
        expires:Date.now()+900000
      };
      if(d.name||d.url||d.source_url||d.note)sessionStorage.setItem('bpj_submit_draft_v1',JSON.stringify(d));
    }catch{}
  };
  if(drawerAuthLink){
    drawerAuthLink.addEventListener('click',()=>{saveDrawerDraft();if(!qa&&!isAnalyticsBlocked()&&window.bpjEv)window.bpjEv('biz','/biz/from-submit/account-claim');});
  }
  const ensureDrawerTurnstile=async()=>{
    const u=window.bpjAccount?.state?.user;
    if(!drawerTurnstileMount)return;
    drawerTurnstileMount.hidden=!u||!drawerTurnstileSiteKey;
    if(!u||!drawerTurnstileSiteKey||drawerWidgetId!==null)return;
    const api=await loadTurnstileApi();
    if(api&&typeof api.render==='function'&&drawerWidgetId===null){
      drawerWidgetId=api.render(drawerTurnstileMount,{
        sitekey:drawerTurnstileSiteKey,
        action:'tool_submit',
        callback:tok=>{drawerTurnstileToken=String(tok||'');},
        'expired-callback':()=>{drawerTurnstileToken='';},
        'error-callback':()=>{drawerTurnstileToken='';}
      });
    }
  };
  const syncDrawerAccountState=()=>{
    const accState=window.bpjAccount?.state;
    const u=accState?.user;
    const knownSignedOut=!!(accState&&accState.loaded&&!accState.error&&!u);
    if(drawerAccountBar){
      if(u){
        drawerAccountBar.hidden=false;
        drawerAccountBar.textContent=zh
          ?(`✓ 已登录厂商账户 ${u.username}（真人已验证）—— 本次提交将自动归入你的账户控制台。`)
          :(`✓ Signed in as ${u.username} (human verified) — submissions bind to your Founder Console.`);
        if(u.email&&form.elements.email&&!form.elements.email.value.trim())form.elements.email.value=u.email;
      }else{
        drawerAccountBar.hidden=true;
        drawerAccountBar.textContent='';
      }
    }
    if(drawerAuthPrompt)drawerAuthPrompt.hidden=!!u;
    if(drawerSubmitBtn){
      drawerSubmitBtn.textContent=knownSignedOut
        ?(zh?'先 10 秒登录并提交免费队列 →':'Sign in (10s) to submit for free →')
        :(zh?'提交免费核实队列':'Submit to free review queue');
    }
    ensureDrawerTurnstile().catch(()=>{});
  };
  document.addEventListener('bpj-account-state',syncDrawerAccountState);
  syncDrawerAccountState();
  wrap.__syncAccountState=syncDrawerAccountState;
  wrap.__setTurnstileSiteKey=k=>{drawerTurnstileSiteKey=String(k||'').trim();ensureDrawerTurnstile().catch(()=>{});};
  form.addEventListener('submit',async e=>{
    e.preventDefault();
    const btn=form.querySelector('button[type="submit"]');
    const website=String(form.elements.website.value||'');
    const dwellMs=Math.max(0,Date.now()-drawerOpenedAt);
    msg.className='bpj-drawer-msg';msg.textContent='';
    if(dwellMs<2500&&!qa){
      msg.className='bpj-drawer-msg is-err';
      msg.textContent=zh?'请先核对官方网址与定价出处后再提交（人机防刷校验中）。':'Please review the tool URL and official pricing source for a moment before submitting.';
      return;
    }
    const normToolUrl=normUrlInput(form.elements.url.value);
    const normSrcUrl=normUrlInput(form.elements.source_url.value);
    form.elements.url.value=normToolUrl;
    form.elements.source_url.value=normSrcUrl;
    btn.disabled=true;
    const payload={
      name:form.elements.name.value,
      url:normToolUrl,
      source_url:normSrcUrl,
      note:form.elements.note.value,
      email:form.elements.email.value,
      website,
      _t:dwellMs,
      cf_turnstile_response:drawerTurnstileToken
    };
    try{
      const r=await fetch('/api/submit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
      const d=await r.json().catch(()=>({ok:false}));
      btn.disabled=false;
      if(window.turnstile&&drawerWidgetId!==null){try{window.turnstile.reset(drawerWidgetId);drawerTurnstileToken='';}catch{}}
      if(!r.ok||!d.ok){
        msg.className='bpj-drawer-msg is-err';
        if(d.code==='auth_required_for_free_queue'){
          saveDrawerDraft();
          msg.innerHTML='';
          const span=document.createElement('span');
          span.textContent=zh?'🛡️ 为拦截目录群发机器人，免费队列需先 10 秒登录验证真人（草稿已保存，登录后自动回填），或免登录走上方 $29 极速通道： ':'🛡️ To stop spam bots, the free queue requires a 10s sign-in (your draft is saved) or use the $29 Fast-Track option above: ';
          const a=document.createElement('a');
          a.href=accountHref;a.textContent=zh?'立即登录验证真人 →':'Sign in to verify →';
          a.addEventListener('click',()=>{saveDrawerDraft();if(!qa&&!isAnalyticsBlocked()&&window.bpjEv)window.bpjEv('biz','/biz/from-submit/account-claim');});
          msg.append(span,a);
        }else if(d.code==='email_verification_required'){
          saveDrawerDraft();
          msg.innerHTML='';
          const span=document.createElement('span');
          span.textContent=zh?'📧 未验证邮箱的账户最多可先提交 2 个免费工具。请验证邮箱或关联 Google 后继续提交（草稿已保存），或走上方 $29 极速通道： ':'📧 Unverified email accounts can submit up to 2 free tools. Verify your email or link Google to continue (draft saved), or use $29 Fast-Track above: ';
          const a=document.createElement('a');
          a.href=accountHref;a.textContent=zh?'前往验证邮箱 →':'Verify email →';
          msg.append(span,a);
        }else if(d.code==='turnstile_failed'){
          msg.textContent=zh?'人机验证未通过，请重新完成 Cloudflare Turnstile 验证后再试。':'Bot check did not pass. Please complete the Turnstile widget and try again.';
          ensureDrawerTurnstile().catch(()=>{});
        }else if(d.code==='badsourceurl'){
          msg.textContent=zh?'官方定价页出处 URL 无效，请填写完整的 https:// 地址。':'Official pricing/source URL is invalid — use a full https:// URL.';
        }else if(d.code==='badurl'){
          msg.textContent=zh?'工具官方网址无效，请填写完整的 https:// 地址。':'Tool official URL is invalid — use a full https:// URL.';
        }else if(d.code==='bot_blocked'){
          msg.textContent=zh?'提交速度过快或触发自动化防刷规则，请稍等 3 秒后重试。':'Submission blocked by anti-bot timing check. Wait 3 seconds and retry.';
        }else{
          msg.textContent=zh?'提交未成功，请稍后重试。':'Could not submit right now — please try again.';
        }
        return;
      }
      // Strictly emit GA4 tool_submit_verified ONLY after verified non-agent authenticated_founder backend 200 + empty honeypot + >=2500ms dwell
      if(d.verified===true&&d.submitter_class==='authenticated_founder'&&!website.trim()&&dwellMs>=2500&&(d.code==='ok'||d.code==='already')){
        window.bpjTrackKeyEvent('tool_submit_verified',{targetDomain:'baipiaoji.com',slotPosition:'submit_drawer'});
      }
      const cleanOrig=safeOrigin(payload.url);
      lastSubmittedUrl=cleanOrig||payload.url;
      if(badgeUrlInput)badgeUrlInput.value=lastSubmittedUrl;
      if(verifyBadgeBtn){verifyBadgeBtn.disabled=false;verifyBadgeBtn.textContent=zh?'✅ 立即测试并实时核验徽章':'✅ Test & Verify My Badge Live';}
      if(verifyMsgEl){verifyMsgEl.className='bpj-drawer-msg';verifyMsgEl.textContent='';}
      if(srLink){
        srLink.href=cleanOrig
          ?('https://siteready.agiscorecard.com/?url='+encodeURIComponent(cleanOrig)+'&utm_source=bpj&utm_medium=prescan')
          :'https://siteready.agiscorecard.com/?utm_source=bpj&utm_medium=prescan';
      }
      msg.className='bpj-drawer-msg is-ok';
      const baseOk=d.code==='already'
        ?(zh?'✅ 该工具已在核实队列中，感谢补充官方出处。':'✅ This URL is already in our review queue. Thanks for sharing the official source.')
        :(zh?'✅ 已通过核验并进入免费社区核实队列！':'✅ Verified and added to the free community review queue!');
      msg.textContent=baseOk+(d.receipt_queued===true?(zh?' · 已向你的认证账户发送即时回执。':' · Instant receipt emailed to your verified account.'):'');
      if(verifyPreviewEl){
        verifyPreviewEl.textContent=zh
          ?(`将核验 ${lastSubmittedUrl}（及首页 /）：需 HTTP 200 可抓取 <a href="https://baipiaoji.com">（无 rel="nofollow"），可选保留 featured-badge.svg。`)
          :(`Will verify ${lastSubmittedUrl} (+ /): HTTP 200 crawlable <a href="https://baipiaoji.com"> (no rel="nofollow"), optional featured-badge.svg.`);
      }
      if(postBox&&postText){
        postText.textContent=zh?'🚀 已自动预选 SVG 徽章（二选一跳过 30 天常规排队）：':'🚀 Badge pre-selected — pick your queue-jump track:';
        postBox.hidden=false;
        selectDrawerSnippet(true);
      }
      form.reset();
    }catch{
      btn.disabled=false;
      msg.className='bpj-drawer-msg is-err';
      msg.textContent=zh?'网络异常，请稍后重试。':'Network error — please retry shortly.';
    }
  });
  drawerEl=wrap;
  return wrap;
}
async function openSubmitDrawer(){
  const wrap=ensureSubmitDrawer();
  wrap.hidden=false;
  document.body.classList.add('bpj-drawer-open');
  drawerOpenedAt=Date.now();
  wrap.__syncAccountState?.();
  const cfg=await fetchSubmitConfig();
  const fastCta=wrap.querySelector('#bpjDrawerFastCta');
  if(fastCta&&cfg.fast_track_checkout_url){
    fastCta.href=cfg.fast_track_checkout_url;
    fastCta.target='_blank';
    fastCta.rel='noopener';
  }
  if(cfg.turnstile_site_key)wrap.__setTurnstileSiteKey?.(cfg.turnstile_site_key);
  const first=wrap.querySelector('input[name="name"]');
  if(first)setTimeout(()=>first.focus(),40);
}
document.addEventListener('click',e=>{
  const trigger=e.target.closest?.('[data-bpj-submit-drawer]');
  if(!trigger||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey||e.button!==0)return;
  if(/^\/(?:en\/)?submit(?:\.html)?$/i.test(location.pathname))return;
  e.preventDefault();
  openSubmitDrawer();
});
// Existing tool-specific share actions keep their own opt-in parameter semantics.
})();

function revealTarget(){let id;try{id=decodeURIComponent(location.hash.slice(1));}catch{return;}if(!id)return;const node=document.getElementById(id);if(node){for(let p=node.parentElement;p;p=p.parentElement)if(p.tagName==='DETAILS')p.open=true;node.scrollIntoView();}}
window.addEventListener('hashchange',revealTarget);revealTarget();

