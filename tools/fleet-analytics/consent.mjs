// MIME recovery: refresh the release hash so old incorrectly typed cache entries are not reused.
const {installPublicEngagement} = await import('./engagement.mjs' + new URL(import.meta.url).search);
// One optional Google channel for every public template; first-party callbacks remain independent.
// The Google tag runs in an empty frame, not alongside user forms or file inputs.
const {campaignFields} = await import('./campaign.mjs' + new URL(import.meta.url).search);
const {affiliateAction, outboundAction, bpjOutboundAction, legacyEvent} = await import('./legacy.mjs' + new URL(import.meta.url).search);
const {businessEvent, publicAccountEntryPath, funnelName, bridgeTarget, sitereadySurface, shouldAllowGa4, contentGroupFor, keyConversionAction, cleanPublicDomain} = await import('./business.mjs' + new URL(import.meta.url).search);
const {allowed} = await import('./registry.mjs' + new URL(import.meta.url).search);
const script = document.querySelector('script[data-ga4-id][data-ga4-host]');
const id = script?.dataset.ga4Id, host = script?.dataset.ga4Host;
const query = new URLSearchParams(location.search);
let storedOptOut = '';
try { storedOptOut = localStorage.getItem('analytics_opt_out') || ''; } catch {}
const excluded = !shouldAllowGa4({
  hostname: location.hostname, expectedHost: host, id, allowed,
  search: query, pathname: location.pathname, userAgent: navigator.userAgent,
  webdriver: navigator.webdriver, doNotTrack: navigator.doNotTrack,
  globalPrivacyControl: navigator.globalPrivacyControl,
  edgeExcluded: !!script?.dataset.ga4Exclude, isIframe: window.top !== window.self,
  strictRegistry: false,
});
const key = host === 'thedollscout.com' ? 'tds_analytics_choice_v1' : 'fleet_ga4_choice_v1';
const copy = {
 en:['Disable analytics','Enable analytics'], zh:['关闭访问统计','开启访问统计'],
 uk:['Вимкнути аналітику','Увімкнути аналітику'],
 de:['Analyse deaktivieren','Analyse aktivieren'], it:['Disattiva statistiche','Attiva statistiche'],
 fr:['Désactiver les statistiques','Activer les statistiques'], es:['Desactivar estadísticas','Activar estadísticas']
};
// Default on for new visitors; preserve an explicit existing opt-out (both fleet key & analytics_opt_out=1).
let choice = 'granted';
try { if (localStorage.getItem(key) === 'denied' || storedOptOut === '1') choice = 'denied'; } catch {}
let frame, frameData, pageViewSent = false, ready = false;
const sentActions = new Set(), pending = [];
function accept(detail) {
 if (excluded || choice !== 'granted' || !frame || !detail) return;
 const action = businessEvent(host, new URL(canonical).pathname, detail, allowed);
 if (!action || (!action.repeat && (sentActions.has(action.name) || pending.some(p => p.key === action.name)))) return;
 if (!ready) { if (pending.length < 100) pending.push({key:action.name, detail:{name:detail.name}}); }
 else { sentActions.add(action.name); frame.contentWindow.postMessage({type:'fleet-ga4-business',detail:{name:detail.name}},'https://'+host); }
}
const canonical = script?.dataset.ga4Page;
function start() {
  if (excluded || frame || choice !== 'granted' || !canonical) return;
  const url = new URL(canonical);
  if (url.hostname !== host || url.protocol !== 'https:') return;
  url.search = ''; url.hash = '';
  let referrer = '';
  try { referrer = new URL(document.referrer).origin + '/'; } catch {}
  frameData = { id, host, page:url.href, title:script.dataset.ga4Title, referrer, sendPageView:!pageViewSent, campaign:campaignFields(query), contentGroup:contentGroupFor(host, url.pathname) };
  frame = document.createElement('iframe');
  frame.hidden = true; frame.setAttribute('aria-hidden', 'true'); frame.title = 'Optional analytics';
  frame.referrerPolicy = 'no-referrer';
  // Only sanitized, build-time public metadata crosses into the empty frame.
  // The AGI edge collector explicitly excludes this internal asset from D1 counts.
  frame.src = 'https://' + host + '/analytics-assets/frame.html' + new URL(script.src).search;
  document.body.append(frame);
  pageViewSent = true;
}
function stop() {
  ready = false; pending.length = 0;
  if (frame) {
    try { frame.contentWindow['ga-disable-' + id] = true; } catch {}
    frame.remove(); frame = null;
  }
  for (const cookie of document.cookie.split(';')) {
    const name = cookie.trim().split('=')[0];
    if (!/^_ga(?:_|$)/.test(name) && !name.startsWith('fleet_'+host.replaceAll('.','_')+'_')) continue;
    for (const domain of ['', '; domain=' + host, '; domain=.' + host]) document.cookie = name + '=; Max-Age=0; path=/' + domain;
  }
}
// Human-verified funnel: canonical events need one trusted pointer, key, touch
// or wheel interaction on a non-webdriver page. Only fixed names cross over.
let human = false;
const latch = event => { if (event.isTrusted !== false && !navigator.webdriver) human = true; };
function funnel(name, tool) {
  try { window.dispatchEvent(new CustomEvent('fleet:funnel', {detail:{name, tool}})); } catch {}
}
const srSlotMap = {
  bpj_launchpad: 'homepage_launchpad', bpj_submit: 'submit_page', bpj_drawer: 'submit_drawer',
  bpj_claim: 'claim_page', bpj_manju: 'manju_creator', bpj_status_lookup: 'status_lookup',
  bpj_discover: 'inline', agi_hero: 'agi_hero', agi_banner: 'agi_banner', agi_footer: 'agi_footer',
  agi_cn_home: 'agi_cn_home', web3_banner: 'web3_banner', web3_footer: 'web3_footer', inline: 'inline'
};
const vendorSlotMap = {
  card: 'product_card', product_card: 'product_card', quota_board: 'quota_board',
  tool_top: 'tool_top', tool_page: 'tool_page', upgrade_page: 'upgrade_page',
  upgrade_ledger: 'upgrade_ledger', plan_step: 'plan_step', hustle_step: 'hustle_step',
  comparison_table: 'comparison_table', category_table: 'category_table',
  dev_buying: 'dev_buying', coding_access: 'coding_access'
};
if (!excluded && !document.getElementById('fleet-analytics-settings')) {
  for (const type of ['pointerdown','keydown','touchstart','wheel']) window.addEventListener(type, latch, {capture:true, passive:true});
  window.addEventListener('fleet:business', event => {
    const source = event.detail?.name;
    if (typeof source === 'string' && source.startsWith('key:')) {
      if (!human || choice !== 'granted') return;
      accept(event.detail);
      return;
    }
    accept(event.detail);
    const canon = funnelName(source);
    if (!human || !canon || choice !== 'granted' || !businessEvent(host, new URL(canonical).pathname, {name:source}, allowed)) return;
    accept({name:'funnel:'+source}); funnel(canon, source);
  });
  // Legacy gtag calls continue through their existing D1 wrappers. Listen to the
  // queue only for NEW fixed actions; never replay pre-consent dataLayer entries.
  window.dataLayer = window.dataLayer || [];
  const push = window.dataLayer.push;
  window.dataLayer.push = function (...entries) {
    for (const args of entries) if (args?.[0] === 'event' && legacyEvent(host, new URL(canonical).pathname, args[1])) accept({name:'legacy:'+args[1]});
    return push.apply(this, entries);
  };
  if (!window.gtag) window.gtag = function () { window.dataLayer.push(arguments); };
  if (!window.dsTrack && host === 'thedollscout.com') window.dsTrack = (name) => accept({name:'legacy:'+name});
  // One capture listener owns GA4 affiliate clicks. Older gtag affiliate calls
  // are intentionally NOT mirrored, eliminating local/global listener doubles.
  document.addEventListener('click', event => {
    if (event.isTrusted === false) return;
    const a=event.target?.closest?.('a[href]');if(!a)return;
    // Only this fixed intent crosses the analytics frame. Keep navigation and
    // its private next/query context untouched; a click is not registration.
    if ((a.matches?.('[data-fleet-account-entry]') || a.closest('.fleet-account-entry')) &&
        allowed[host] === id && publicAccountEntryPath(location.pathname)) {
      try { const destination = new URL(a.href); if (destination.origin === location.origin && destination.pathname === '/auth/account') accept({name:'fleet_account_entry'}); } catch {}
    }
    const target = human && bridgeTarget(a.getAttribute?.('data-matrix-bridge'), a.href);
    if (target && choice === 'granted') { accept({name:'bridge:'+target}); funnel('matrix_bridge_click', target); }
    const rawSiteready = a.getAttribute?.('data-siteready-cta');
    let srHost = '';
    try { const su = new URL(a.href); if (su.protocol === 'https:' && !su.username && !su.password && (su.hostname === 'siteready-eu.com' || su.hostname === 'siteready.agiscorecard.com')) srHost = su.hostname; } catch {}
    const isSitereadyHref = Boolean(srHost);
    if (human && choice === 'granted' && (rawSiteready !== null && rawSiteready !== undefined || isSitereadyHref)) {
      const srSurface = sitereadySurface(rawSiteready !== null && rawSiteready !== undefined ? rawSiteready : 'inline', a.href);
      if (srSurface) {
        accept({name:'siteready:'+srSurface});
        funnel('siteready_audit_cta_click', srSurface);
        const srSlot = a.getAttribute?.('data-slot-position') || srSlotMap[srSurface] || 'inline';
        const srKey = keyConversionAction('siteready_audit_launch', {targetDomain:srHost || 'siteready-eu.com', slotPosition:srSlot});
        if (srKey) accept(srKey);
      }
    }
    const selectors=[['#eb-herbst','home-herbst'],['#eb-rising','home-rising'],['[data-eb-tp]','toppick'],['[data-winter-table]','winter-table'],['[data-winter-compare]','models'],['#eb-models','models'],['#eb-ac-finder','ac-finder'],['.eb-shop-grid','grid'],['#eb-seal-fit, #eb-heater-cost, [data-tool]','tool'],['.notice-bar','notice-bar'],['.hero','hero'],['.card','card'],['article','article']];
    const placement=selectors.find(([selector])=>a.closest(selector))?.[1]||'other';
    const action=affiliateAction(a.href,placement);if(action)accept(action);
    // Human-verified outbound layer: one fixed slot, only after the trusted
    // interaction latch; headless/webdriver/probe pages never reach this point.
    if (action && human && choice === 'granted') {
      const affEvent=a.getAttribute?.('data-affiliate-event');
      const declaredTag=a.getAttribute?.('data-store-tag');
      const expectedTag=action.name.split(':')[2]==='de'?'getecoback-21':'ecoback0d-20';
      if ((!affEvent || affEvent === 'affiliate_outbound_click') && (!declaredTag || declaredTag === expectedTag)) {
        const marked=a.getAttribute?.('data-slot')||a.closest?.('[data-slot]')?.getAttribute?.('data-slot')||a.closest?.('[data-aff-slot]')?.getAttribute?.('data-aff-slot');
        const slot=marked||(a.closest('[data-eb-tp], .winter-picks, .eb-schnellcheck')?'hero_quickpick':a.closest('[data-winter-table], [data-winter-compare], #eb-models, table')?'comparison_table':'inline');
        const outbound=outboundAction(a.href,slot);
        if (outbound) { accept(outbound); funnel('affiliate_outbound_click', outbound.name.split(':')[3]); }
      }
    } else if (!action && host === 'baipiaoji.com' && human && choice === 'granted') {
      const affEvent=a.getAttribute?.('data-affiliate-event');
      const isAffTool=a.getAttribute?.('data-aff')==='1'&&a.getAttribute?.('data-tool');
      if (affEvent === 'affiliate_outbound_click' || (!affEvent && isAffTool)) {
        const marked=a.getAttribute?.('data-slot')||a.closest?.('[data-slot]')?.getAttribute?.('data-slot')||'product_card';
        const bpjOut=bpjOutboundAction(a.href,marked);
        if (bpjOut) { accept(bpjOut); funnel('affiliate_outbound_click', bpjOut.name.split(':')[2]); }
      }
      // Fast-track Creem checkout intent
      const ftAttr=a.getAttribute?.('data-fast-track-checkout');
      const commAction=a.getAttribute?.('data-commercial-action')||'';
      const isFastTrack=ftAttr !== null && ftAttr !== undefined || commAction.startsWith('vendor-sponsor') || /(?:fasttrack=1|tier=fasttrack|tier=homepage79|creem\.io)/i.test(a.href||'');
      if (isFastTrack) {
        const ftDomain=cleanPublicDomain(a.href)||'baipiaoji.com';
        const ftSlot=a.getAttribute?.('data-slot-position')||(ftAttr&&ftAttr!=='1'?ftAttr:'')||(a.closest?.('#bpj-submit-drawer')?'submit_drawer':a.closest?.('.cat-maker-banner')?'category_banner':a.closest?.('#for-makers')?'hero':a.closest?.('footer')?'footer':'submit_page');
        const ftKey=keyConversionAction('fast_track_checkout_click',{targetDomain:ftDomain,slotPosition:ftSlot});
        if (ftKey) accept(ftKey);
      }
      // Vendor official outbound clicks from tool cards & quota comparison tables
      const isVendorOut=Boolean(a.getAttribute?.('data-tool')||a.getAttribute?.('data-db-out')!==null&&a.getAttribute?.('data-db-out')!==undefined||a.getAttribute?.('data-vendor-outbound')!==null&&a.getAttribute?.('data-vendor-outbound')!==undefined);
      if (isVendorOut && !isSitereadyHref) {
        const vDomain=cleanPublicDomain(a.getAttribute?.('data-target-domain')||a.href);
        if (vDomain && vDomain !== 'baipiaoji.com' && vDomain !== 'siteready.agiscorecard.com' && vDomain !== 'siteready-eu.com') {
          const rawPlace=a.getAttribute?.('data-slot-position')||a.getAttribute?.('data-place')||a.getAttribute?.('data-slot')||'';
          const vSlot=vendorSlotMap[rawPlace]||(a.closest?.('.ticket')?'product_card':a.closest?.('table, .limits-table')?'comparison_table':a.closest?.('.db-options')?'dev_buying':'inline');
          const vKey=keyConversionAction('quota_vendor_outbound',{targetDomain:vDomain,slotPosition:vSlot});
          if (vKey) accept(vKey);
        }
      }
    } else if (!action && host === 'source.agiscorecard.com' && human && choice === 'granted') {
      try {
        const su = new URL(a.href, location.href);
        if (su.origin === location.origin && su.pathname === '/api/creem/checkout') {
          accept({name:'sourceradar_checkout_click'}); accept({name:'funnel:sourceradar_checkout_click'}); funnel('checkout_quote_click', 'sourceradar_checkout_click');
        } else if (su.origin === location.origin && su.pathname.startsWith('/packs/sample-') && su.pathname.endsWith('.csv')) {
          accept({name:'sourceradar_sample_csv'}); accept({name:'funnel:sourceradar_sample_csv'}); funnel('checkout_quote_click', 'sourceradar_sample_csv');
        }
      } catch {}
    }
  },true);
  document.addEventListener('submit', event => {
    if (event.isTrusted === false || !human || choice !== 'granted') return;
    const form = event.target?.closest?.('form[action]');
    if (!form) return;
    const actionAttr = form.getAttribute?.('action') || '';
    const rawSiteready = form.getAttribute?.('data-siteready-cta');
    let actionHref = '', srHost = '';
    try { const su = new URL(actionAttr, location.href); actionHref = su.href; if (su.protocol === 'https:' && !su.username && !su.password && (su.hostname === 'siteready-eu.com' || su.hostname === 'siteready.agiscorecard.com')) srHost = su.hostname; } catch {}
    const isSitereadyHref = Boolean(srHost);
    if (actionHref && (rawSiteready !== null && rawSiteready !== undefined || isSitereadyHref)) {
      const srSurface = sitereadySurface(rawSiteready !== null && rawSiteready !== undefined ? rawSiteready : 'inline', actionHref);
      if (srSurface) {
        accept({name:'siteready:'+srSurface});
        funnel('siteready_audit_cta_click', srSurface);
        const srSlot = form.getAttribute?.('data-slot-position') || srSlotMap[srSurface] || 'inline';
        const srKey = keyConversionAction('siteready_audit_launch', {targetDomain:srHost || 'siteready-eu.com', slotPosition:srSlot});
        if (srKey) accept(srKey);
      }
    }
  },true);
  window.addEventListener('message', event => {
    if (choice === 'granted' && frame && event.source === frame.contentWindow && event.origin === 'https://'+host && event.data?.type === 'fleet-ga4-started') {
      ready = true;
      for (const {key:name,detail} of pending) { sentActions.add(name); frame.contentWindow.postMessage({type:'fleet-ga4-business',detail},'https://'+host); }
      pending.length = 0;
    }
    if (choice === 'granted' && frame && event.source === frame.contentWindow && event.origin === 'https://'+host && event.data?.type === 'fleet-ga4-ready') {
      frame.contentWindow.postMessage({type:'fleet-ga4-page',data:frameData},'https://'+host);
    }
  });
  const t = copy[document.documentElement.lang.split('-')[0]] || copy.en;
  const settings = document.createElement('button');
  settings.id='fleet-analytics-settings'; settings.type='button';
  const render = () => {
    settings.textContent = choice === 'granted' ? t[0] : t[1];
    settings.dataset.analyticsChoice = choice === 'granted' ? 'denied' : 'granted';
    settings.setAttribute('aria-pressed', String(choice === 'granted'));
  };
  settings.addEventListener('click', () => {
    choice = choice === 'granted' ? 'denied' : 'granted';
    try {
      localStorage.setItem(key,choice);
      localStorage.setItem('analytics_opt_out', choice === 'denied' ? '1' : '0');
    } catch {}
    render(); if (choice === 'granted') start(); else stop();
  });
  render(); (document.querySelector('footer') || document.body).append(settings);
  window.addEventListener('storage', event => {
    if (event.key !== key && event.key !== 'analytics_opt_out') return;
    choice = event.key === 'analytics_opt_out'
      ? (event.newValue === '1' ? 'denied' : 'granted')
      : (event.newValue === 'denied' ? 'denied' : 'granted');
    render(); if (choice === 'granted') start(); else stop();
  });
  if (choice === 'granted') start(); else stop();
}

if (!excluded) installPublicEngagement({allowed,publicAccountEntryPath});

