// This module only runs in the empty, consent-created same-origin frame.
const {businessEvent, shouldAllowGa4, contentGroupFor} = await import('./business.mjs' + location.search);
const {allowed} = await import('./registry.mjs' + location.search);
const {validatedCampaign} = await import('./campaign.mjs' + location.search);
let started = false;
let send, page;
const sent = new Set();
window.addEventListener('message', event => {
if (event.source !== window.parent || event.origin !== location.origin) return;
if (started && event.data?.type === 'fleet-ga4-business') {
  const action = businessEvent(page.host, new URL(page.page).pathname, event.data.detail, allowed);
  if (!action || (!action.repeat && sent.has(action.name))) return;
  sent.add(action.name);
  const {name, repeat, ...fields} = action;
  send('event', action.name, {send_to:page.id, ...fields, page_location:page.page, page_title:page.title, page_referrer:page.referrer});
  return;
}
if (started || event.data?.type !== 'fleet-ga4-page') return;
const data = event.data.data || {};
let url;
try { url = new URL(data.page); } catch { return; }
let optOut = '', legacyChoice = '', parentHost = '', parentSearch = '';
try {
  optOut = localStorage.getItem('analytics_opt_out') || '';
  const choiceKey = data.host === 'thedollscout.com' ? 'tds_analytics_choice_v1' : 'fleet_ga4_choice_v1';
  legacyChoice = localStorage.getItem(choiceKey) || '';
  parentHost = window.parent.location.hostname;
  parentSearch = window.parent.location.search;
} catch { return; }
const allowedToLoad = shouldAllowGa4({
  hostname: parentHost, expectedHost: data.host, id: data.id, allowed,
  search: parentSearch, pathname: url.pathname, userAgent: navigator.userAgent,
  webdriver: navigator.webdriver, doNotTrack: navigator.doNotTrack,
  globalPrivacyControl: navigator.globalPrivacyControl,
  optOutValue: optOut, legacyChoice, edgeExcluded: false, isIframe: false, strictRegistry: true,
});
if (allowedToLoad && window !== window.parent && url.hostname === data.host &&
    url.protocol === 'https:' && !url.search && !url.hash && !/^\/analytics-assets(?:\/|$)/i.test(url.pathname)) {
  started = true;
  window.dataLayer = [];
  function gtag(){window.dataLayer.push(arguments);}
  const contentGroup = contentGroupFor(data.host, url.pathname);
  send = gtag; page = {...data, contentGroup};
  gtag('consent','default',{analytics_storage:'granted',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
  gtag('js',new Date());
  // Pin global defaults before config so GA4 Enhanced Measurement inside frame.html
  // never falls back to the iframe's own /analytics-assets/frame(.html) location.
  gtag('set',{page_location:url.href,page_title:data.title,page_referrer:data.referrer});
  const fields = {...validatedCampaign(data.campaign), content_group:contentGroup, page_location:url.href,page_title:data.title,page_referrer:data.referrer,
    send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false,cookie_domain:'none', cookie_prefix:'fleet_'+data.host.replaceAll('.','_'),cookie_flags:'SameSite=Lax;Secure'};
  gtag('config',data.id,fields);
  if (data.sendPageView) gtag('event','page_view',{send_to:data.id,content_group:contentGroup,...validatedCampaign(data.campaign),page_location:url.href,page_title:data.title,page_referrer:data.referrer});
  if (data.sendPageView && data.host === 'baipiaoji.com' && ['/', '/en/', '/en'].includes(url.pathname)) gtag('event','home_view',{send_to:data.id,content_group:contentGroup,site_edition:url.pathname.startsWith('/en')?'en':'zh',page_location:url.href,page_title:data.title,page_referrer:data.referrer});
  const tag = document.createElement('script'); tag.async=true;
  tag.src='https://www.googletagmanager.com/gtag/js?id='+encodeURIComponent(data.id);
  document.head.append(tag);
  window.parent.postMessage({type:'fleet-ga4-started'},location.origin);
}
});
if (window !== window.parent) window.parent.postMessage({type:'fleet-ga4-ready'},location.origin);

