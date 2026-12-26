import {affiliateEvent, legacyEvent, outboundEvent} from './legacy.mjs';
// Public route + fixed action only. Never accept labels, values or customer data.
const workbench = {
  'agiscorecard.com': ['evidencewatch','agentfit','filinglens-workspace','tradecheck-team','localebatch-qa','rfq-roundbook','evidencebrief','modelmeter-reconcile','workflowcost','job-evidence','scamchecklist'],
  'baipiaoji.com': ['launchdesk','quotawatch-pro','creatorops'],
  'getecoback.com': ['billlens','appliancepayback','homeenergy-log'],
  'thedollscout.com': ['collectorledger','dropcalendar','displayfit']
};
const documents = {
  'verify-file': ['doc_verify_create','doc_verify_match','doc_verify_mismatch','doc_verify_sample'],
  'pdf-accessibility-checker': ['doc_start','doc_complete','doc_export','doc_sample'],
  'pdf-batch-audit': ['doc_start','doc_complete','doc_export','doc_sample'],
  'pdf-to-text': ['doc_start','doc_complete','doc_export','doc_sample'],
  'compare-pdf-text': ['doc_start','doc_complete','doc_export','doc_sample'],
  'image-compressor': ['doc_image_complete','doc_image_sample','doc_utility_export'],
  'json-compare': ['doc_json_complete','doc_json_sample','doc_utility_export'],
  'time-zone-planner': ['doc_meeting_complete','doc_meeting_sample','doc_utility_export'],
  'delivery-evidence': ['doc_delivery_complete','doc_delivery_sample','doc_delivery_export'],
  'ai-portrait-background-remover': ['doc_ai_portrait_complete','doc_ai_portrait_sample','doc_ai_portrait_export'],
  'ai-audio-to-text': ['doc_ai_speech_complete','doc_ai_speech_sample','doc_ai_speech_export'],
  'ai-text-summarizer': ['doc_ai_summary_complete','doc_ai_summary_sample','doc_ai_summary_export']
};
const uaBackupPaths = new Set([
  '/ua/internet-bez-svitla',
  '/ua/dbzh/archer-c6-xz000-g3',
  '/ua/dbzh/archer-ax23-xz000-g7',
  '/ua/dbzh/archer-ax55-xz000-g3'
]);
// Registration intent is allowed only on a registered public page. Reject URL
// context and encoded private routes; no origin path or identity enters fields.
export function publicAccountEntryPath(pathname) {
  if (typeof pathname !== 'string' || !pathname.startsWith('/') || /[?#\\\u0000-\u0020\u007f]/.test(pathname)) return false;
  let path;
  try { path = decodeURIComponent(pathname); } catch { return false; }
  if (/[?#\\\u0000-\u0020\u007f]/.test(path) || /%[0-9a-f]{2}/i.test(path) || path.includes('//')) return false;
  if (path.split('/').some(part => /^(?:auth|api|analytics-assets|\.well-known|account|accounts|member|members|private|share|shared|delivery|download|downloads|packs-thanks|checkout|payment|receipt|embed|widget|widgets)(?:[.~-]|$)/i.test(part) || /^__(?:ci|qa|probe)/i.test(part) || part === '.' || part === '..')) return false;
  return !/^\/(?:[a-z]{2}\/)?(?:discuss\/moderate|studio\/quote-builder)(?:[/.]|$)/i.test(path);
}
// Human-verified funnel (owner instruction, 2026-12-04). Five canonical GA4
// names sit on top of the route-bound actions below; consent.mjs only asks for
// them after a trusted pointer/key/touch interaction on a non-webdriver page.
// A funnel event is product intent, never a purchase or verified revenue.
const FUNNEL = {
  scan_submit: ['tradetwin_scan_own', 'tradetwin_autofill_own', 'tradetwin_autocrawl_own', 'tradetwin_sitemap_audit_own', 'skillshield_scan_repo_own', 'skillshield_scan_local_own'],
  tool_use_verified: ['tradetwin_pack_own', 'tradetwin_export_own', 'tradetwin_batch_free_own', 'skillshield_export_own', 'skillshield_batch_free_own', 'workbench_complete', 'futures_run_own', 'tianya_calculate_own', 'thesis_check_own', 'web3_own_run', 'web3_report_export', 'sourceradar_calc_use'],
  checkout_quote_click: ['tradetwin_checkout_quote', 'skillshield_checkout_quote', 'sourceradar_checkout_click', 'sourceradar_sample_csv'],
  fiat_demand_click: ['tradetwin_fiat_demand', 'skillshield_fiat_demand']
};
export const FUNNEL_EVENTS = Object.freeze([...Object.keys(FUNNEL), 'matrix_bridge_click', 'affiliate_outbound_click', 'siteready_audit_cta_click']);
export function funnelName(name) {
  if (typeof name !== 'string') return '';
  return Object.keys(FUNNEL).find(canon => FUNNEL[canon].includes(name)) || '';
}
// Cross-site bridge cards may only point at these live product surfaces.
export const BRIDGE_TARGETS = Object.freeze({
  skillshield: ['agiscorecard.com', /^\/(?:zh\/)?skillshield$/],
  sourceradar: ['source.agiscorecard.com', /^\/(?:zh\/)?(?:mcp|landed-cost|hts|tariff-shock-index|packs\/sample-[a-z0-9-]+\.csv)?$/],
  tradetwin: ['source.agiscorecard.com', /^\/(?:zh\/)?tradetwin(?:\/[a-z0-9-]{1,64})?$/],
  baipiaoji: ['baipiaoji.com', /^\/(?:en\/)?(?:video-quota-planner|coding-quota-board|chat-limits-board|c\/[a-z0-9-]+)?$/]
});
export function bridgeTarget(target, href) {
  if (typeof target !== 'string' || !Object.hasOwn(BRIDGE_TARGETS, target)) return '';
  try {
    const url = new URL(href);
    const [host, path] = BRIDGE_TARGETS[target];
    return url.protocol === 'https:' && url.hostname === host && path.test(url.pathname) ? target : '';
  } catch { return ''; }
}
export const SITEREADY_SURFACES = Object.freeze(['agi_hero', 'agi_banner', 'agi_footer', 'agi_cn_home', 'web3_banner', 'web3_footer', 'bpj_submit', 'bpj_claim', 'bpj_discover', 'bpj_launchpad', 'bpj_manju', 'bpj_drawer', 'bpj_status_lookup', 'inline']);
export const SITEREADY_HOSTS = Object.freeze(['siteready-eu.com', 'siteready.agiscorecard.com']);
export function sitereadySurface(surface, href) {
  const slot = surface === null || surface === undefined || surface === '' ? 'inline' : surface;
  if (typeof slot !== 'string' || !SITEREADY_SURFACES.includes(slot)) return '';
  try {
    const url = new URL(href);
    return url.protocol === 'https:' && SITEREADY_HOSTS.includes(url.hostname) && !url.username && !url.password ? slot : '';
  } catch { return ''; }
}
// Unified GA4 net-funnel guard: block preview/local hosts, headless browsers, CI audit flags & opt-outs.
export const GA4_BOT_UA_RE = /FleetAnalyticsProbe|fleet-analytics-probe|FleetRegistrationProbe|agi-site-fleet-heartbeat|fleet-heartbeat\/|deploy-selfcheck|deploy-smoke|agi-site-deploy|getecoback-ci|HeadlessChrome|Playwright|Puppeteer|PhantomJS|Selenium|WebDriver|SlimerJS|HtmlUnit|jsdom|Chrome-Lighthouse|Google-InspectionTool|PTST\/|bot|crawler|spider|slurp|lighthouse|pagespeed|\bprobe\b/i;
export function isBlockedPreviewHost(hostname) {
  const h = String(hostname || '').trim().toLowerCase();
  if (!h) return true;
  return /^(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\]|::1)$/.test(h) || /\.(?:pages|workers)\.dev$/.test(h);
}
export function shouldAllowGa4({
  hostname = '', expectedHost = '', id = '', allowed = null, search = '', pathname = '/',
  userAgent = '', webdriver = false, doNotTrack = '', globalPrivacyControl = false,
  optOutValue = '', legacyChoice = '', edgeExcluded = false, isIframe = false, strictRegistry = false
} = {}) {
  if (!/^G-[A-Z0-9]+$/.test(id || '')) return false;
  if (isIframe || edgeExcluded || webdriver === true) return false;
  const host = String(hostname || '').trim().toLowerCase();
  const target = String(expectedHost || '').trim().toLowerCase();
  if (!host || host !== target || isBlockedPreviewHost(host)) return false;
  if (strictRegistry && (!allowed || !Object.hasOwn(allowed, host) || allowed[host] !== id)) return false;
  if (doNotTrack === '1' || globalPrivacyControl === true) return false;
  if (String(optOutValue || '') === '1' || String(legacyChoice || '') === 'denied') return false;
  const q = typeof search === 'string' ? new URLSearchParams(search) : (search || new URLSearchParams());
  if (['ci', '__ci', '__probe', 'qa', '__qa', 'ci_audit'].some(k => q.has(k)) || q.get('utm_source') === 'verify') return false;
  const p = String(pathname || '');
  if (p.startsWith('/__ci') || /^\/analytics-assets(?:\/|$)/i.test(p)) return false;
  const ua = String(userAgent || '').replace(/\bCubot\b/gi, '');
  if (GA4_BOT_UA_RE.test(ua)) return false;
  return true;
}
export function contentGroupFor(host, pathname) {
  const h = String(host || '').toLowerCase();
  const p = String(pathname || '/').toLowerCase();
  if (h === 'baipiaoji.com') {
    if (/^\/manju(?:\/|$)|^\/en\/ai-video(?:\/|$)/.test(p)) return 'zhenxuan_drama';
    if (/^\/(?:en\/)?(?:studio|video|workbench)(?:\/|$)/.test(p)) return 'bpj_studio';
    if (/^\/(?:en\/)?(?:agents|mcp|github-tools)(?:\/|$)/.test(p)) return 'mcp_directory';
    if (/^\/(?:en\/)?(?:submit|advertise|for-vendors|claim)(?:\.html|\/|$)/.test(p)) return 'maker_funnel';
    return 'ai_quota_hub';
  }
  if (h === 'agiscorecard.com') {
    return /^\/(?:zh\/)?(?:skillshield|jarvis|invest|matrix-odds|portfolio-tracker|ai-futures|ai-infrastructure|tianya)(?:\/|$)/.test(p)
      ? 'agi_tools' : 'agi_scorecard';
  }
  if (h === 'source.agiscorecard.com') return 'tradetwin_b2b';
  if (h === 'getecoback.com') return 'ecoback_guides';
  if (h === 'thedollscout.com') return 'dollscout_guides';
  return 'fleet_public';
}
export const KEY_CONVERSION_EVENTS = Object.freeze([
  'siteready_audit_launch',
  'tool_submit_verified',
  'fast_track_checkout_click',
  'badge_verified_fasttrack',
  'quota_vendor_outbound',
]);
export const KEY_EVENT_SLOTS = Object.freeze([
  'hero', 'header', 'footer', 'homepage_launchpad', 'submit_drawer', 'submit_page', 'submit_post',
  'submit_sidebar', 'status_lookup', 'category_banner', 'category_table', 'product_card',
  'quota_board', 'tool_top', 'tool_page', 'upgrade_page', 'upgrade_ledger', 'comparison_table',
  'plan_step', 'hustle_step', 'dev_buying', 'coding_access', 'claim_page', 'advertise_page',
  'agi_hero', 'agi_banner', 'agi_footer', 'agi_cn_home', 'web3_banner', 'web3_footer',
  'manju_creator', 'inline',
]);
export function cleanPublicDomain(raw) {
  let s = String(raw || '').trim();
  if (!s) return '';
  try {
    const u = /^https?:\/\//i.test(s) ? new URL(s) : new URL('https://' + s);
    if (!/^https?:$/.test(u.protocol) || u.username || u.password) return '';
    s = u.hostname.replace(/^www\./i, '').replace(/\.$/, '').toLowerCase();
  } catch { return ''; }
  if (!s || s.length > 120 || /^[\d.]+$/.test(s) || s.includes(':')) return '';
  if (s === 'localhost' || /\.(?:localhost|local|internal|invalid)$/.test(s)) return '';
  return /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$/.test(s) ? s : '';
}
export function cleanSourcePage(pathname) {
  const raw = String(pathname || '/').split(/[?#]/)[0];
  let clean = raw.replace(/\.html$/i, '') || '/';
  if (!clean.startsWith('/')) clean = '/' + clean;
  if (clean.length > 1 && clean.endsWith('/') && clean !== '/en/') clean = clean.slice(0, -1);
  return clean.replace(/[^a-zA-Z0-9/_-]/g, '').slice(0, 100) || '/';
}
export function keyConversionAction(eventName, { targetDomain = '', slotPosition = 'inline' } = {}) {
  if (!KEY_CONVERSION_EVENTS.includes(eventName)) return null;
  const domain = cleanPublicDomain(targetDomain);
  if (!domain) return null;
  const slot = KEY_EVENT_SLOTS.includes(slotPosition) ? slotPosition : 'inline';
  return { name: `key:${eventName}:${slot}:${domain}` };
}
const WEB3_TOOLS = ['reconcile', 'evidence', 'route', 'protocol', 'permit', 'compute', 'incentives', 'proof', 'calls', 'disclosures'];

export function businessEvent(host, pathname, detail, allowed = {}) {
  if (!detail || typeof detail !== 'object' || Object.keys(detail).some(k => k !== 'name') || typeof detail.name !== 'string') return null;
  if (detail.name.startsWith('key:')) {
    const isPublic = publicAccountEntryPath(pathname) || /^\/(?:en\/)?c\/api(?:\.html)?$/i.test(pathname);
    if (!Object.hasOwn(allowed, host) || !/^G-[A-Z0-9]+$/.test(allowed[host]) || !isPublic) return null;
    const parts = detail.name.split(':');
    if (parts.length !== 4) return null;
    const [, eventName, slotPosition, rawDomain] = parts;
    const targetDomain = cleanPublicDomain(rawDomain);
    if (!KEY_CONVERSION_EVENTS.includes(eventName) || !KEY_EVENT_SLOTS.includes(slotPosition) || !targetDomain || targetDomain !== rawDomain) return null;
    return {
      name: eventName,
      content_group: contentGroupFor(host, pathname),
      source_page: cleanSourcePage(pathname),
      target_domain: targetDomain,
      slot_position: slotPosition,
      human_verified: 'yes',
      repeat: true,
    };
  }
  if (detail.name.startsWith('funnel:')) {
    const source = detail.name.slice(7), canon = funnelName(source);
    if (!canon || !Object.hasOwn(allowed, host) || !/^G-[A-Z0-9]+$/.test(allowed[host])) return null;
    const base = businessEvent(host, pathname, {name: source}, allowed);
    if (!base) return null;
    return {name: canon, tool_id: base.tool_id, funnel_source: source, human_verified: 'yes', repeat: true};
  }
  if (detail.name.startsWith('bridge:')) {
    const target = detail.name.slice(7);
    if (!Object.hasOwn(BRIDGE_TARGETS, target) || !Object.hasOwn(allowed, host) || !/^G-[A-Z0-9]+$/.test(allowed[host]) || !publicAccountEntryPath(pathname)) return null;
    return {name: 'matrix_bridge_click', tool_id: 'matrix-bridge', bridge_target: target, human_verified: 'yes', repeat: true};
  }
  if (detail.name.startsWith('siteready:')) {
    const surface = detail.name.slice(10);
    if (!SITEREADY_SURFACES.includes(surface) || !Object.hasOwn(allowed, host) || !/^G-[A-Z0-9]+$/.test(allowed[host]) || !publicAccountEntryPath(pathname)) return null;
    return {name: 'siteready_audit_cta_click', tool_id: 'siteready-ai', slot: surface, site: host, human_verified: 'yes', repeat: true};
  }
  if (detail.name.startsWith('outbound:')) {
    // consent.mjs only sends this after the trusted-interaction latch.
    if (!Object.hasOwn(allowed, host) || !/^G-[A-Z0-9]+$/.test(allowed[host]) || !publicAccountEntryPath(pathname)) return null;
    return outboundEvent(host, pathname, detail);
  }
  const web3Tool = /^([a-z]+)\.agiscorecard\.com$/.exec(host)?.[1];
  if (WEB3_TOOLS.includes(web3Tool) && pathname === '/' && ['web3_own_run', 'web3_report_export'].includes(detail.name)) {
    return {name: detail.name, tool_id: web3Tool, repeat: true};
  }
  if (detail.name === 'fleet_account_entry') {
    // BPJ keeps its existing tool account_entry and homepage entry definitions.
    if (host === 'baipiaoji.com' || !Object.hasOwn(allowed, host) || !/^G-[A-Z0-9]+$/.test(allowed[host]) || !publicAccountEntryPath(pathname)) return null;
    return {name: 'fleet_account_entry', tool_id: 'fleet-free-account', repeat: true};
  }
  if (host === 'baipiaoji.com' && ['/dev-buying/', '/en/dev-buying/'].includes(pathname) && ['dev_buy_guidance','dev_buy_calculate','dev_buy_export','dev_buy_official'].includes(detail.name)) return {name:detail.name,tool_id:'dev-buying',repeat:true};
  // Ordinary local merchant/source clicks are distinct from affiliate commissions.
  if(host==='thedollscout.com' && ['/uk/','/uk/storage-boxes','/uk/indoor-laundry','/uk/smart-plugs','/nl/','/nl/opbergboxen','/nl/binnenklimaat','/nl/slimme-stekkers'].includes(pathname) && ['tds_market_shop','tds_market_source'].includes(detail.name))return {name:detail.name,tool_id:'local-buying-guide',repeat:true};
  const affiliate = affiliateEvent(host, detail);
  if (affiliate) return affiliate;
  const name = detail.name;
  // The Ukrainian pilot counts ordinary shop exits separately from commission.
  if (host === 'thedollscout.com' && uaBackupPaths.has(pathname) &&
      ['tds_ua_backup_result', 'tds_ua_backup_shop'].includes(name)) {
    return {name, tool_id: 'tds-ua-router-backup', repeat: true};
  }
  if (host === 'thedollscout.com' && /^\/(?:de\/|zh\/)?ai-tools\/uk-laundry-session$/.test(pathname) &&
      ['tds_paid_offer_view', 'tds_paid_member_open', 'tds_paid_workspace_saved', 'tds_paid_workspace_restored'].includes(name)) {
    return {name, tool_id: 'tds-uk-laundry-review', repeat: true};
  }
  if (host === 'thedollscout.com' && /^\/(?:de\/|zh\/)?ai-tools\/(?:dach-meter-fit|uk-laundry-session)$/.test(pathname) &&
      ['tds_regional_result', 'tds_regional_handoff'].includes(name)) {
    return {name, tool_id: pathname.split('/').pop(), repeat: true};
  }
  if (host === 'agiscorecard.com' && ['/agents/', '/zh/agents/'].includes(pathname) &&
      ['mcp_catalog_search', 'mcp_catalog_open'].includes(name)) {
    return {name, tool_id: 'mcp-directory', repeat: name === 'mcp_catalog_open'};
  }
  if (host === 'agiscorecard.com' && ['/skillshield', '/zh/skillshield'].includes(pathname) &&
      ['skillshield_scan_repo_own', 'skillshield_scan_local_own', 'skillshield_scan_demo', 'skillshield_export_own', 'skillshield_export_demo', 'skillshield_badge_copy', 'skillshield_share_copy', 'skillshield_batch_free_own', 'skillshield_batch_paid_own', 'skillshield_checkout_open', 'skillshield_checkout_quote', 'skillshield_checkout_verified', 'skillshield_fiat_demand'].includes(name)) {
    return {name, tool_id: 'skillshield', site_edition: pathname.startsWith('/zh/') ? 'zh' : 'en', repeat: true};
  }
  if (host === 'source.agiscorecard.com' &&
      /^\/(?:zh\/)?tradetwin(?:\/(?:cnc-enclosures|custom-packaging|electronics-assemblies|led-industrial-lighting|injection-molding-silicone|solar-energy-hardware|casters-material-handling|custom-fasteners-valves|hvac-ec-fans-blowers|robotics-motion-actuators|ev-charging-power-cables|nema-electrical-enclosures|cleanroom-hepa-filtration|hydraulic-cylinders-manifolds|linear-motion-guides-ballscrews|industrial-heat-exchangers-chillers|pneumatic-valves-air-prep|optical-transceivers-fiber-cables|machine-vision-telecentric-optics|technical-ceramics-alumina-aln))?$/.test(pathname) &&
      ['tradetwin_scan_own', 'tradetwin_scan_demo', 'tradetwin_autofill_own', 'tradetwin_autocrawl_own', 'tradetwin_sitemap_audit_own', 'tradetwin_pack_own', 'tradetwin_pack_demo', 'tradetwin_export_own', 'tradetwin_export_demo', 'tradetwin_batch_free_own', 'tradetwin_batch_free_demo', 'tradetwin_batch_paid_own', 'tradetwin_checkout_open', 'tradetwin_checkout_quote', 'tradetwin_checkout_verified', 'tradetwin_fiat_demand', 'tradetwin_pilot_intent', 'tradetwin_playbook_copy'].includes(name)) {
    return {name, tool_id: 'tradetwin', site_edition: pathname.startsWith('/zh/') ? 'zh' : 'en', repeat: true};
  }
  if (host === 'source.agiscorecard.com' &&
      /^\/(?:(?:packs|sourcing-margins|landed-cost|tariff-shock-index)(?:\.html)?|hts(?:\/[a-z0-9-]{1,64}(?:\.html)?)?)?\/?$/.test(pathname) &&
      ['sourceradar_pick_open', 'sourceradar_calc_use', 'sourceradar_sample_csv', 'sourceradar_checkout_click'].includes(name)) {
    return {name, tool_id: 'sourceradar', repeat: true};
  }
  const tdsSuiteTool = /^\/(?:de\/|zh\/)?ai-tools\/([a-z0-9]+(?:-[a-z0-9]+)*)$/.exec(pathname);
  if (host === 'thedollscout.com' && tdsSuiteTool && tdsSuiteTool[1].length <= 64 &&
      ['tds_suite_complete', 'tds_suite_example', 'tds_suite_export'].includes(name)) {
    return { name, tool_id: tdsSuiteTool[1], repeat: true };
  }
  const suiteTool = /^\/(?:en\/)?studio\/ai\/([a-z0-9-]{1,60})$/.exec(pathname);
  if(host==='baipiaoji.com' && suiteTool && /^ai_suite_result_(demo|own)$/.test(name))return {name,tool_id:suiteTool[1],repeat:true};
  if (host==='baipiaoji.com' && suiteTool?.[1]==='trade-export-quote' &&
      /^trade_quote_(?:signup_open|(?:ready|needs_info)_(?:own|demo))$/.test(name)) {
    return {name,tool_id:'trade-export-quote',repeat:true};
  }
  const tradeTool = /^\/(?:en\/)?studio\/trade-tools\/([a-z0-9]+(?:-[a-z0-9]+)*)$/.exec(pathname);
  if (host === 'baipiaoji.com' && ['/studio/trade-tools/','/en/studio/trade-tools/'].includes(pathname) && name === 'trade_workbench_signup') {
    return {name,tool_id:'trade-workbench',repeat:true};
  }
  if (host === 'baipiaoji.com' && tradeTool && tradeTool[1].length <= 64 &&
      /^trade_workbench_(signup|guest_run|run|example|membership_open|csv)$/.test(name)) {
    return {name, tool_id: tradeTool[1], repeat: true};
  }
  if (host === 'baipiaoji.com' && /^\/(?:en\/)?tools\/(chatgpt|kimi|qingying)$/.test(pathname) && name === 'catalog_task_open') {
    return {name, tool_id: pathname.split('/').pop(), repeat: true};
  }
  if (host === 'getecoback.com' && pathname === '/ersatzfilter.html' &&
      ['eco_filter_save','eco_filter_care_save','eco_filter_source'].includes(name))
    return {name,tool_id:'filter-care-de',repeat:true};
  if (host === 'baipiaoji.com' && ['/studio/table-review','/en/studio/table-review'].includes(pathname) && /^table_review_(import|handoff|check|blocked|preview|report|export)_(demo|own)$/.test(name)) return {name,tool_id:'table-review',repeat:true};
  if (host === 'baipiaoji.com' && ['/studio/listing-pack','/en/studio/listing-pack'].includes(pathname) && /^listing_(import|check|handoff|draft|review|export|inquiry)_(demo|own)$/.test(name)) return {name,tool_id:'listing-pack',repeat:true};
  if(host==='baipiaoji.com' && ((pathname==='/tools/kimi' && ['plan_select','plan_save','plan_copy','plan_export'].some(a=>name==='bpj_depth_'+a)) || (/^\/manju(?:\/[a-z0-9-]*)?\/?$/.test(pathname) && ['watch_save','watch_resume','watch_export'].some(a=>name==='bpj_depth_'+a)))) return {name,tool_id:'bpj-depth',repeat:true};
  if(host==='baipiaoji.com'&&['/studio/testimonial-kit','/en/studio/testimonial-kit'].includes(pathname)&&/^proofkit_(preview|backup|export|image|canva)_(demo|own)$|^proofkit_(member_open|import_own)$/.test(name))return {name,tool_id:'testimonial-kit',repeat:true};
  if (host === 'getecoback.com' &&
      (/^\/guide\/[a-z0-9]+(?:-[a-z0-9]+)*-betriebskosten\.html$/.test(pathname) ||
       /^\/en\/guide\/[a-z0-9]+(?:-[a-z0-9]+)*-running-cost\.html$/.test(pathname)) &&
      ['view','example','calculate','share'].some(action => name === 'eco_auto_' + action))
    return {name: name.slice(4), tool_id: 'manufacturer-cost-scenario', repeat: true};
  // English AI-work discovery is a separate product and never enters manju signals.
  // These are UI actions, not video plays, people, referrals paid or popularity.
  if (host === 'baipiaoji.com' && pathname === '/en/ai-video/' &&
      ['view','search','filter','preview','outbound','save','unsave','related'].some(action => name === 'ai_video_' + action))
    return {name, tool_id:'ai-video', repeat:true};
  if(host==='getecoback.com' && ['/familienwerkstatt.html','/en/home-workshop.html'].includes(pathname) && /^eco_workshop_(pool|garden|repair)_(decision|export|official|shop|stl)$/.test(name)) {
    const [,mode,action]=/^eco_workshop_(pool|garden|repair)_(.+)$/.exec(name);
    if(action==='stl' && mode!=='repair')return null;
    if(action==='shop' && mode==='repair')return null;
    return {name:'eco_workshop_'+action,tool_id:'eco-workshop-'+mode,repeat:true};
  }
  const upkeepRoutes = {
    '/guide/tineco-saugt-nicht-mehr.html': 'tineco-care',
    '/guide/thermovorhang-ratgeber.html': 'curtain-fit',
    '/en/guide/12l-vs-20l-dehumidifier-uk.html': 'meaco-filter'
  };
  if (host === 'getecoback.com' && Object.hasOwn(upkeepRoutes, pathname) &&
      ['view','example','decision','share'].some(action => name === 'eco_upkeep_' + action))
    return {name: name.slice(4), tool_id: upkeepRoutes[pathname], repeat: true};
  if(host==='baipiaoji.com' && pathname==='/manju/video-fit' && ['view','start','report_needs_info','report_revise','report_test'].some(action=>name==='manju_video_'+action)) return {name,tool_id:'manju',repeat:true};
  if(host==='getecoback.com' && pathname==='/waeschetrockner-oder-luftentfeuchter.html' && name==='eco_laundry_single_calculate')
    return {name:'laundry_single_calculate',tool_id:'laundry-single-cost',repeat:true};
  if (host === 'getecoback.com' && ['/waeschetrockner-oder-luftentfeuchter.html','/en/guide/dehumidifier-drying-clothes-cost.html'].includes(pathname) &&
      ['view','example','calculate','compare','example_export','export','share','guide'].some(action=>name==='eco_laundry_'+action))
    return {name:name.slice(4),tool_id:'laundry-cost',repeat:true};
  if (host === 'getecoback.com' && /^\//.test(pathname) && !/^\/(?:(?:en|it|fr|es|zh)\/)?(?:members|account|api|private)(?:[/.]|$)/.test(pathname) &&
      ['example','share_prepare','tool_share','share_reddit','share_x','copy','image'].some(action=>name==='eco_tool_'+action))
    return {name,tool_id:'eco-tool-experience',repeat:true};

  if (host === 'getecoback.com' && ['/rechner.html','/wohnen.html','/geraete-austausch-rechner.html','/en/solution-calculator.html','/fr/calculateur.html','/nl/wonen.html','/guide/duschen-kosten-rechner.html','/en/guide/shower-cost-calculator.html'].includes(pathname) && /^eco_buy_(label|dish|shower)_(example|compare|share_prepare|copy|share_reddit|share_x|print)$/.test(name)) { const [,mode,action]=/^eco_buy_(label|dish|shower)_(.+)$/.exec(name); return {name:'eco_buy_'+action,tool_id:'eco-product-'+mode,repeat:true}; }

  if (host === 'getecoback.com' && ['/rechner.html','/en/solution-calculator.html','/nl/wonen.html','/fr/calculateur.html','/guide/midea-portasplit-kaufen.html','/guide/waesche-trocknen-wohnung.html','/en/guide/dehumidifier-drying-clothes-cost.html'].includes(pathname) && /^eco_fit_(robot|laundry|ac|floor)_(example|complete|share_prepare|copy|share_reddit|share_x|print)$/.test(name)) { const [,mode,action]=/^eco_fit_(robot|laundry|ac|floor)_(.+)$/.exec(name); return {name:'eco_fit_'+action,tool_id:'eco-fit-'+mode,repeat:true}; }

  if(host==='baipiaoji.com' && /^\/manju(?:\/[a-z0-9-]*)?\/?$/.test(pathname) && ['view','filter','empty','open','source','save','unsave','share','export','feed','inquiry_start','inquiry_ok','inquiry_error','return','preview_open','rank_sort','topic_complete','topic_empty','topic_export','search_start','search_submit','search_results','search_empty','suggest_view','suggest_select','recommend_select','discover_start','discover_found','discover_empty','discover_error','discover_limited','discover_cached','video_file_ready','video_file_error','video_complete','video_example','video_export','video_compare','official_open','platform_search','intro_open','share_native','share_copy','cloud_signup','cloud_save','cloud_restore','cloud_delete'].some(a=>name==='manju_'+a)) return {name,tool_id:'manju',repeat:true};
  if (name.startsWith('legacy:')) return legacyEvent(host, pathname, name.slice(7));
  const route = String(pathname).replace(/^\/(?:en|de|zh|it)\//, '/').replace(/\.html$/, '');
  if (host === 'agiscorecard.com' && route === '/tianya' && /^(?:tianya_(?:calculate|local_save|export)_(?:demo|own)|tianya_(?:member_open|register_open|research_open|restore|import))$/.test(name)) return {name,tool_id:'tianya-validation',repeat:true};
  if(host==='agiscorecard.com'&&['/ai-infrastructure','/zh/ai-infrastructure'].includes(route)&&/^thesis_(add|check|blocked|review|export|save|recheck|member)_(sample|own)$/.test(name))return {name,tool_id:'ai-infrastructure',repeat:true};
  if(host==='agiscorecard.com'&&['/matrix-odds','/zh/matrix-odds'].includes(pathname)&&name==='matrix_calculate')return {name,tool_id:'matrix-odds'};
  // BPJ video production is distinct from manju discovery and AI-work browsing.
  // Demos never become own exports, and cloud intent is never a payment event.
  if(host==='baipiaoji.com'){
    const hub=route==='/video/',editor=route==='/studio/video-variants';
    const entry=hub||editor||['/','/en','/c/video'].includes(route)||/^\/tools\/[a-z0-9-]+$/.test(route);
    if(entry&&['hub_open','example_open','editor_open','membership_open'].some(a=>name==='video_'+a))return {name,tool_id:'video-studio',repeat:true};
    if((hub||editor)&&['compare','brief_open','cloud_open','projects_open','directory_open','quota_open','rights_open','sponsor_open','share_copy'].some(a=>name==='video_'+a))return {name,tool_id:'video-studio',repeat:true};
    if(hub&&/^video_example_(select|opening|format|play|download)$/.test(name))return {name,tool_id:'video-studio',repeat:true};
    if(editor&&(name==='video_example_start'||/^video_(attach_media|import_project|export_video|export_batch|export_project|export_brief|export_handoff|cloud_open|cloud_saved|restore_cloud)_(demo|own)$/.test(name)))return {name,tool_id:'video-variants',repeat:true};
  }
  if(host==='baipiaoji.com' && /^\/ai-solo(?:\/[a-z0-9/-]*)?\/?$/.test(route) &&
      ['plan_complete','plan_export','case_open','filter','source_open','example','skill_export','save_local','mcp_preview','mcp_setup'].some(a=>name==='ai_solo_'+a))
    return {name,tool_id:'ai-solo',repeat:true};
  if(host==='baipiaoji.com'&&/^\/ai-solo\/mcp\/?$/.test(route)&&name==='ai_solo_mcp_checkout')
    return {name,tool_id:'ai-solo',repeat:true};
  if (host === 'baipiaoji.com' && !/^\/(?:account|members)(?:\/|$)/.test(route) && ['search_suggestions','search_results','search_empty','search_suggestion_select','search_result_select','search_error'].includes(name)) return {name, tool_id:'site-search', repeat:true};
  if (host === 'baipiaoji.com' && /^\/tools\/[a-z0-9-]+$/.test(route) && name === 'account_entry') return {name, tool_id:'free-account', repeat:true};
  if (host === 'baipiaoji.com' && route === '/subscription-audit' &&
      ['subscription_review','subscription_copy'].includes(name)) {
    return {name, tool_id:'subscription-audit', repeat:true};
  }
  if (host === 'agiscorecard.com' && route === '/invest' && ['route','scenario','watch','export','source_open','tool_open','telegram_open'].some(a => name === 'roadmap_' + a)) return {name, tool_id:'ai-investment-roadmap', repeat:true};
  if (host === 'agiscorecard.com' && route === '/jarvis' &&
      ['start','report_ready','source_pack','source_open','export','memory_save','pause','resume','delete','feedback','membership_open','member_verified','registration_open','followup_prepare','followup_start','correction_prepare','correction_start','action_progress'].some(a => name === 'jarvis_' + a)) {
    return {name, tool_id:'jarvis', repeat:true};
  }
  if (host === 'agiscorecard.com' && /^\/future-guide(?:\/[a-z0-9-]+)?$/.test(route) &&
      ['future_medium','future_topic','future_video_open','future_audio_open'].includes(name)) {
    return {name, tool_id:'future-guide', repeat:true};
  }
  if (host === 'agiscorecard.com' && ['/ai-futures','/zh/ai-futures'].includes(pathname) &&
      ['futures_run_own','futures_export_own','futures_save_local','futures_cloud_intent','futures_source_open','futures_neural','futures_research_open','futures_register_intent'].includes(name)) {
    return {name, tool_id:'ai-futures', repeat:true};
  }
  if (host === 'agiscorecard.com' && ['/', '/cn'].includes(route) &&
      ['home_library','home_audio','home_video_open','home_view','home_topic','home_latest','home_notebook','home_jarvis'].includes(name)) {
    return {name, tool_id:'agi-home', site_edition:route==='/cn'?'zh':'en', repeat:true};
  }
  if (host === 'agiscorecard.com' && !/^\/(?:members|discuss\/(?:account|moderate))(?:\/|$)/.test(route) &&
      ['menu_open','home','videos','evidence','jarvis','tools','invest','discuss','search','workbench','earn','mentor','create','agents','bpj','portfolio','infrastructure','futures','tianya','exposure','notebook','account','members','newsletter','language'].some(a=>name==='nav_'+a)) {
    return {name, tool_id:'agi-navigation', site_edition:pathname.startsWith('/zh/')||pathname==='/cn'?'zh':'en',repeat:true};
  }
  // Homepage events use fixed public labels only, never destinations or search input.
  if (host === 'baipiaoji.com' && ['/', '/en', '/en/'].includes(pathname)) {
    const parts = name.split(':');
    const blocks = ['ai-solo','ai-tools','github-tools','hero','site-header','site-footer','featured-tools','task-lanes','directory','dirs','money','agents','agent-watch','limit-check','plans','studio','video','agent','siteready','nav','footer','header','other','legacy-other'];
    const destinations = ['ai-solo','ai-solo-agent','ai-solo-success','ai-solo-failure','github-tools','homepage','tool-directory','toolbox','free-account','membership','pdf-tools','product-images','video-variants','quote-builder','quote-compare','proposal-deck','ai-tools','codex-efficiency','work-plan','video-hub','agents','feature-map','mcp','developers','workbench','creatorops','launchdesk','quotawatch','work-plans','business-workflows','workflow-packs','coding-quota','coding-access','dev-buying','chat-limits','siteready-audit','agiscorecard','tokenizer','api-calculator','subscription-audit','stack-builder','paid-tiers','comparisons','external-link','tool-profile','tool-category','agent-directory','other-destination',
      'manju','ai-video','trade-workbench','trade-leads','allowance-changes','commercial-use','site-report','source-method','table-review','ai-tool-workspace'];
    if (parts.length === 3 && parts[0] === 'home' && blocks.includes(parts[1]) && destinations.includes(parts[2]))
      return {name:'home_click', home_block:parts[1], home_destination:parts[2], site_edition:pathname.startsWith('/en')?'en':'zh', repeat:true};
  }
  if (host === 'agiscorecard.com' && route === '/portfolio-tracker' && ['stress','dca','leverage','save_local','export','share','performance_export','cloud_intent'].some(a => name === 'portfolio_' + a)) {
    return {name, tool_id:'portfolio-tracker'};
  }
  const match = /^\/workbench\/([a-z0-9-]+)$/.exec(route);
  if (match && workbench[host]?.includes(match[1])) {
    const action = /^workbench_(example_)?(start|complete|export)$/.exec(name);
    if (action) return {name:'tool_' + (action[1] || '') + action[2], tool_id:match[1]};
  }
  if (host === 'thedollscout.com') {
    if(['/','/de/','/zh/'].some(prefix=>['','shop','shop/display-cases','shop/storage-transport','shop/plush-display','shop/collector-gifts'].some(slug=>pathname===prefix+slug))&&['shopping_compare','shopping_official_click'].includes(name))return {name,tool_id:'shopping-shortlist',repeat:true};
    if(route==='/collecting/event-kit'&&['collector_event_prepare','collector_event_card','collector_event_share','collector_event_text','collector_event_recipient','collector_event_reuse','collector_event_print'].includes(name))return {name,tool_id:'event-kit'};
    if(route==='/collecting/wish-card'&&['collector_wish_generate','collector_wish_export','collector_wish_response_reported','collector_wish_fulfilled_reported'].includes(name))return {name,tool_id:'wish-card'};
    if(route==='/collecting/trading-meetup-checklist'&&['collector_swap_print_request','collector_swap_link_copy'].includes(name))return {name,tool_id:'trading-meetup-checklist'};
    if(route==='/for-agents'&&name==='collector_mcp_copy')return {name,tool_id:'collector-mcp'};
    if(/^\/series\/(?:smiski|sonny-angel)-[a-z0-9-]+$/.test(route)&&name==='collector_series_export')return {name:'collector_checklist_export',tool_id:'series-checklist'};
    if(/^\/series\/(?:smiski|sonny-angel)-[a-z0-9-]+$/.test(route)&&name==='collector_series_save')return {name:'collector_checklist_save',tool_id:'series-checklist'};
    if(['/','/series','/collection-tracker'].includes(route)&&['collection_cloud_save','collection_cloud_restore','collection_cloud_delete'].includes(name))return {name,tool_id:'collection-tracker'};
    if(route==='/collection-tracker'&&['collection_save','collection_export','collection_import'].includes(name))return {name,tool_id:'collection-tracker'};
    if(route==='/display-calculator'&&['display_calc','display_plan_export','display_plan_example'].includes(name))return {name,tool_id:'display-calculator'};
    if(/^\/series\/(?:smiski|sonny-angel)-[a-z0-9-]+$/.test(route)&&name==='collector_series_calc')return {name:'collector_series_complete',tool_id:'series-style-probability'};
    const planning={'/collecting/budget':'collector_budget_calc','/collecting/duplicates':'collector_progress_calc'};
    if(planning[route]===name)return {name:'tool_complete',tool_id:route.slice(1).replaceAll('/','-')};
    const brand=/^\/brands\/(labubu|skullpanda|jellycat|sonny-angel|smiski|hirono|dimoo|molly)$/.exec(route);
    if(brand&&(name==='display_calc'||name==='odds_calc'&&brand[1]!=='jellycat'))return {name:name==='display_calc'?'collector_display_complete':'collector_odds_complete',tool_id:brand[1]+(name==='display_calc'?'-display-fit':'-style-odds')};
    const tool = route.slice(1);
    if (documents[tool]?.includes(name)) {
      const action = name.endsWith('_sample') ? 'example_run' : name.endsWith('_export') ? 'export' : name.endsWith('_start') ? 'start' : 'complete';
      return {name:'tool_' + action, tool_id:tool};
    }
  }
  return null;
}
