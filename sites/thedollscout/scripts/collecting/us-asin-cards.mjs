import {
  US_ASIN_SYNC_DATE,
  US_VERIFIED_BY_ID,
  verifiedAsinsForTarget,
  fallbacksForTarget,
} from '../../collector-assets/us-verified-asins.mjs';

const escHtml = value =>
  String(value ?? '').replace(/[&<>"']/g, ch => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;',
  }[ch]));

const COPY = Object.freeze({
  en: {
    eyebrow: 'Verified US Amazon.com Collector Picks',
    disclosure: 'Ad · Affiliate links. As an Amazon Associate I earn from qualifying purchases.',
    ftcMicro: 'Ad · Amazon affiliate link (*)',
    noPriceNote: 'Listings verified on Amazon.com without fabricated prices, ratings or live stock promises. Confirm "Sold by" and dimensions on the listing before checkout.',
    officialBadge: 'Official Brand Store Verified',
    gearBadge: 'Display & Carry Gear',
    openDp: 'Check Price on Amazon ↗ *',
    openOfficial: 'Check Price · Official Store ↗ *',
    openSearch: 'Search on Amazon ↗ *',
    checked: 'Verified',
    checkLabel: 'Buyer check',
    tabsLabel: 'Filter verified collector picks',
    statusTpl: 'Showing {visible} of {total} verified picks',
    showAll: 'Show all {total} verified picks',
    tabs: [
      ['top6', 'Top 6 Picks'],
      ['pouches', 'Plush Pouches (15–17cm)'],
      ['cases', 'Acrylic Cases & Risers'],
      ['official', 'Official Store & Putty'],
      ['all', 'All {total} Verified'],
    ],
  },
  zh: {
    eyebrow: '已核验美国 Amazon.com 收藏与防尘精选',
    disclosure: '广告 · 联盟链接。As an Amazon Associate I earn from qualifying purchases.',
    ftcMicro: '广告 · Amazon 联盟链接 (*)',
    noPriceNote: '以下美国亚马逊具体商品页经五道防伪与有效性核验，不虚构实时价格、评分或库存。结账前请核对页面 Sold by 卖家栏与具体内尺寸。',
    officialBadge: '官方品牌旗舰已核验',
    gearBadge: '防尘展示与随行配件',
    openDp: '前往 Amazon.com 查看 ↗ *',
    openOfficial: '在 Amazon 官方店核验 ↗ *',
    openSearch: '在 Amazon.com 搜索 ↗ *',
    checked: '核验日期',
    checkLabel: '下单前核对',
    tabsLabel: '按类别筛选已核验商品',
    statusTpl: '当前展示 {visible} / {total} 款已核验选品',
    showAll: '展开全部 {total} 款已核验选品',
    tabs: [
      ['top6', '精选 6 款主力'],
      ['pouches', '毛绒挂件包 (15–17cm)'],
      ['cases', '亚克力盒与阶梯架'],
      ['official', '官方旗舰店与防倒胶'],
      ['all', '全部 {total} 款已核验'],
    ],
  },
});

const TOP6_IDS = new Set([
  'pvc-plush-pendant-pouch',
  'magnetic-case-3tier',
  'wide-cabinet-step-riser',
  'clear-museum-mounting-gel',
  'popmart-labubu-1',
  'popmart-labubu-2',
]);

const QUICK_LABEL_BY_ID = Object.freeze({
  'smiski-official-1': 'SMISKI Living Blind Box',
  'smiski-official-2': 'SMISKI Exercising Box',
  'niubee-risers': 'Acrylic Risers (2 Set)',
  'sonny-angel-official-1': 'Sonny Angel Hippers Box',
  'sonny-angel-official-2': 'Sonny Angel Marine Box',
  'popmart-labubu-1': 'POP MART THE MONSTERS',
  'magnetic-case-3tier': '3-Tier Acrylic Case',
  'popmart-dimoo-1': 'DIMOO Stories in the Cup',
  'popmart-dimoo-2': 'DIMOO World × Disney Box',
  'magnetic-case-stackable': 'Stackable 3-Tier Case',
  'popmart-hirono-1': 'Hirono Echo Single Box',
  'popmart-hirono-2': 'HIRONO Reshape Box',
  'tiered-cupcake-figure-stand': '4-Tier Lineup Stand',
  'jellycat-plush-1': 'Jellycat Bashful Bunny',
  'jellycat-plush-2': 'Amuseables Rene Waffle',
  'tall-plush-display-box': '7" Single Plush Case',
  'popmart-molly-1': 'Space Molly Whole Set (9)',
  'popmart-molly-2': 'Space Molly Single Box',
  'popmart-skullpanda-1': 'SKULLPANDA Plush Box',
  'popmart-skullpanda-2': 'SKULLPANDA Warmth Box',
});

const FIT_SPEC_BY_ID = Object.freeze({
  'pvc-plush-pendant-pouch': {en:'Fits ≤17cm Plush · 19 × 10.6 cm Pouch', zh:'适配 ≤17cm 毛绒 · 19×10.6cm 保护袋', svg:'pouch-17', dims:'19 × 10.6 cm Bag'},
  'pvc-mini-figure-pouch': {en:'Fits 7–10cm Mini Figures · Keychain Bag', zh:'适配 7–10cm 迷你公仔 · 随行挂袋', svg:'pouch-mini', dims:'7–10 cm Mini Slot'},
  'oval-doll-travel-bag': {en:'Fits 12–17cm Plush · Rounded Clear PVC', zh:'适配 12–17cm 挂件 · 加厚圆弧袋', svg:'pouch-17', dims:'Rounded Clear PVC'},
  'magnetic-case-3tier': {en:'3-Tier Magnetic Door · Removable Steps', zh:'三层磁吸防尘 · 可拆阶梯架', svg:'case-3tier', dims:'3-Tier Magnetic'},
  'magnetic-case-stackable': {en:'Stackable 3-Tier · Interlocking Grooves', zh:'可叠放三层 · 顶部防滑卡槽', svg:'case-3tier', dims:'Stackable 3-Tier'},
  'wall-mount-figure-case': {en:'Fits 5–9cm Mini Figures · Wall / Desk', zh:'适配 5–9cm 迷你公仔 · 桌面/壁挂', svg:'case-3tier', dims:'5–9 cm Mini Case'},
  'tall-plush-display-box': {en:'Fits ≤7 in (17.8cm) Tall Single Figure', zh:'适配 ≤7 英寸 (17.8cm) 单只站姿', svg:'single-tall', dims:'7 in (17.8 cm) H'},
  'single-cube-acrylic-case': {en:'Inner 15 × 15 × 25 cm · Hero Cube', zh:'内径 15×15×25cm · 单只隐藏款罩', svg:'single-tall', dims:'15×15×H25 cm'},
  'wide-cabinet-step-riser': {en:'12 in Wide · 3-Tier Cabinet Riser', zh:'12 英寸宽版 · 玻璃柜三层阶梯', svg:'riser', dims:'12 in W · 3 Tiers'},
  'niubee-risers': {en:'2 Sets · 3 / 4 / 5 in Graduated Steps', zh:'2 组共 6 个 · 3/4/5 英寸梯级', svg:'riser', dims:'3" / 4" / 5" Steps'},
  'tiered-cupcake-figure-stand': {en:'9 × 8.3 × 6.8 in · 4-Tier Lineup Stand', zh:'4 层阶梯 · 9×8.3×6.8 英寸', svg:'riser', dims:'4-Tier · 2-Pack'},
  'led-cabinet-puck-lights': {en:'12V Low-Heat LED · Wireless Dimmer', zh:'12V 低温 LED · 无线调光射灯', svg:'lighting', dims:'12V Warm LED'},
  'clear-museum-mounting-gel': {en:'3 oz Clear Removable Putty · Anti-Tip', zh:'3 oz 透明无痕防倒胶 · 底座固定', svg:'stability', dims:'3 oz Clear Putty'},
  'rub-4l': {en:'Inner 12½ × 8½ × 2¾ in · Clip-Lock Box', zh:'内径约 12.5×8.5×2.75 英寸卡扣盒', svg:'storage', dims:'4L Clear · US 4C'},
  'adjustable-divider-figure-box': {en:'2-Pack Divider Box · Mini Accessories', zh:'双盒装可调分格 · 配件收纳', svg:'storage', dims:'Adjustable Slots'},
});

function specForItem(item) {
  if (FIT_SPEC_BY_ID[item.id]) return FIT_SPEC_BY_ID[item.id];
  if (item.bucket === 'B') {
    if (item.brandId === 'labubu') return {en:'15–17cm Vinyl Plush · Official POP MART', zh:'15–17cm 搪胶毛绒 · POP MART 官方店', svg:'official-pendant', dims:'Official POP MART'};
    if (item.brandId === 'jellycat') return {en:'Plush Size Tier · Official Jellycat Store', zh:'核对毛绒尺寸档 · Jellycat 官方店', svg:'official-plush', dims:'Official Jellycat'};
    if (item.brandId === 'molly') return {en:'100% Scale (7.5cm) · Official POP MART', zh:'100% 比例 · POP MART 官方店', svg:'official-figure', dims:'100% · POP MART'};
    if (item.brandId === 'sonny-angel') return {en:'~7.5cm Mini Blind Box · Verified Brand', zh:'~7.5cm 迷你盲盒 · 品牌栏已核验', svg:'official-figure', dims:'7.5 cm · Verified'};
    if (item.brandId === 'smiski') return {en:'~5–7cm Glow Blind Box · Verified Brand', zh:'~5–7cm 夜光盲盒 · 品牌栏已核验', svg:'official-figure', dims:'5–7 cm · Verified'};
    return {en:'7–12cm Blind Box · Official POP MART', zh:'7–12cm 盲盒系列 · POP MART 官方店', svg:'official-figure', dims:'Official POP MART'};
  }
  const kind = item.fitProfile?.kind || 'enclosed-case';
  if (kind === 'carry-pouch') return {en:'Clear PVC Carry Protection Pouch', zh:'透明 PVC 防尘随行保护包', svg:'pouch-17', dims:'Check Inner Height'};
  if (kind === 'riser') return {en:'Clear Acrylic Step Display Riser', zh:'透明亚克力阶梯展示架', svg:'riser', dims:'Check Tier Depth'};
  return {en:'Clear Dustproof Collector Enclosure', zh:'透明防尘收藏展示盒', svg:'case-3tier', dims:'Check Clearance'};
}

function shelfCatsForItem(item) {
  const cats = [];
  if (TOP6_IDS.has(item.id)) cats.push('top6');
  const kind = item.fitProfile?.kind || '';
  if (kind === 'carry-pouch' || item.id === 'tall-plush-display-box') cats.push('pouches');
  if (['enclosed-case', 'single-enclosure', 'wall-case', 'riser', 'lighting', 'storage'].includes(kind)) cats.push('cases');
  if (item.bucket === 'B' || kind === 'stability') cats.push('official');
  return cats.join(' ');
}

// Pure geometric architectural blueprint diagrams (zero copyrighted character artwork or photos).
function clearanceBlueprintSVG(svgKind, dimsText) {
  const safeDims = escHtml(dimsText);
  let shape = '';
  if (svgKind === 'pouch-17' || svgKind === 'pouch-mini') {
    const hLabel = svgKind === 'pouch-17' ? '≤17cm' : '7-10cm';
    shape = `
      <rect x="34" y="14" width="44" height="58" rx="14" fill="#ffffff" stroke="#0f172a" stroke-width="1.8"/>
      <path d="M48 14V8a8 8 0 0 1 16 0v6" fill="none" stroke="#475569" stroke-width="1.8"/>
      <rect x="41" y="21" width="30" height="44" rx="9" fill="#f1f5f9" stroke="#e11d48" stroke-width="1.2" stroke-dasharray="3 2"/>
      <line x1="23" y1="14" x2="23" y2="72" stroke="#64748b" stroke-width="1.1"/>
      <line x1="19" y1="14" x2="27" y2="14" stroke="#64748b" stroke-width="1.1"/>
      <line x1="19" y1="72" x2="27" y2="72" stroke="#64748b" stroke-width="1.1"/>
      <text x="56" y="46" text-anchor="middle" font-size="8.5" font-weight="700" fill="#0f172a">${hLabel}</text>`;
  } else if (svgKind === 'case-3tier') {
    shape = `
      <rect x="20" y="12" width="76" height="58" rx="4" fill="#ffffff" stroke="#0f172a" stroke-width="1.8"/>
      <path d="M26 56h18v10M44 44h20v22M64 32h26v34" fill="none" stroke="#334155" stroke-width="1.5"/>
      <rect x="24" y="16" width="68" height="50" fill="none" stroke="#e11d48" stroke-width="1.1" stroke-dasharray="3 2"/>
      <circle cx="91" cy="41" r="2.2" fill="#e11d48"/>
      <text x="58" y="26" text-anchor="middle" font-size="7.5" font-weight="700" fill="#475569">CLEARANCE</text>`;
  } else if (svgKind === 'single-tall') {
    shape = `
      <rect x="34" y="10" width="46" height="60" rx="3" fill="#ffffff" stroke="#0f172a" stroke-width="1.8"/>
      <rect x="28" y="66" width="58" height="6" rx="2" fill="#0f172a"/>
      <rect x="40" y="15" width="34" height="48" fill="#f1f5f9" stroke="#e11d48" stroke-width="1.2" stroke-dasharray="3 2"/>
      <line x1="22" y1="10" x2="22" y2="66" stroke="#64748b" stroke-width="1.1"/>
      <line x1="18" y1="10" x2="26" y2="10" stroke="#64748b" stroke-width="1.1"/>
      <line x1="18" y1="66" x2="26" y2="66" stroke="#64748b" stroke-width="1.1"/>
      <text x="57" y="42" text-anchor="middle" font-size="8.5" font-weight="700" fill="#0f172a">TALL</text>`;
  } else if (svgKind === 'riser') {
    shape = `
      <path d="M18 68V52h24v16M42 68V38h24v30M66 68V24h28v44M14 68h84" fill="none" stroke="#0f172a" stroke-width="1.8" stroke-linecap="round"/>
      <line x1="20" y1="48" x2="40" y2="48" stroke="#e11d48" stroke-width="1.2" stroke-dasharray="2 2"/>
      <line x1="44" y1="34" x2="64" y2="34" stroke="#e11d48" stroke-width="1.2" stroke-dasharray="2 2"/>
      <line x1="68" y1="20" x2="92" y2="20" stroke="#e11d48" stroke-width="1.2" stroke-dasharray="2 2"/>`;
  } else if (svgKind === 'lighting') {
    shape = `
      <rect x="20" y="14" width="76" height="54" rx="4" fill="#ffffff" stroke="#0f172a" stroke-width="1.6"/>
      <rect x="43" y="16" width="30" height="6" rx="3" fill="#0f172a"/>
      <path d="M46 24L32 62M58 24V62M70 24L84 62" stroke="#e11d48" stroke-width="1.2" stroke-dasharray="3 2"/>`;
  } else if (svgKind === 'stability') {
    shape = `
      <line x1="18" y1="64" x2="96" y2="64" stroke="#0f172a" stroke-width="2"/>
      <rect x="44" y="20" width="26" height="36" rx="4" fill="#f1f5f9" stroke="#0f172a" stroke-width="1.7"/>
      <ellipse cx="57" cy="60" rx="14" ry="4" fill="#ffe4e6" stroke="#e11d48" stroke-width="1.4"/>
      <text x="57" y="42" text-anchor="middle" font-size="8" font-weight="700" fill="#0f172a">BASE</text>`;
  } else if (svgKind === 'storage') {
    shape = `
      <rect x="22" y="24" width="72" height="44" rx="4" fill="#ffffff" stroke="#0f172a" stroke-width="1.8"/>
      <path d="M18 24h80v6H18zM46 30v38M70 30v38" fill="none" stroke="#334155" stroke-width="1.4"/>
      <rect x="26" y="34" width="64" height="30" fill="none" stroke="#e11d48" stroke-width="1.1" stroke-dasharray="3 2"/>`;
  } else {
    // Verified official brand storefront seal + sealed geometric cube (zero IP art)
    const sub = svgKind === 'official-pendant' ? '15-17cm' : svgKind === 'official-plush' ? 'PLUSH' : 'SEALED';
    shape = `
      <rect x="24" y="18" width="46" height="48" rx="5" fill="#ffffff" stroke="#0f172a" stroke-width="1.8"/>
      <path d="M24 31h46M47 18v13" stroke="#94a3b8" stroke-width="1.3"/>
      <circle cx="76" cy="26" r="13" fill="#fff1f2" stroke="#e11d48" stroke-width="1.7"/>
      <path d="M70.5 26l3.6 3.8 7.4-7.6" fill="none" stroke="#e11d48" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
      <text x="47" y="52" text-anchor="middle" font-size="8.5" font-weight="700" fill="#0f172a">${sub}</text>`;
  }
  return `<figure class="tds-clearance-visual" aria-hidden="true"><svg viewBox="0 0 240 82" width="240" height="82" focusable="false"><rect x="0.5" y="0.5" width="239" height="81" rx="8" fill="#f8fafc" stroke="#e2e8f0"/>${shape}<text x="108" y="34" font-size="8.5" font-weight="700" fill="#64748b" letter-spacing="0.04em">INNER FIT SPEC</text><text x="108" y="51" font-size="10.5" font-weight="700" fill="#0f172a">${safeDims}</text><line x1="108" y1="60" x2="226" y2="60" stroke="#cbd5e1" stroke-width="1" stroke-dasharray="2 2"/></svg></figure>`;
}

/**
 * Render server-side (no-JS clickable) verified US Amazon.com /dp/<ASIN>?tag=ecoback0d-20
 * product cards with FTC/Amazon Associates disclosure and unified GA4 + first-party tracking.
 * Never renders US tags on German ('de') pages.
 */
export function renderVerifiedAsinSection({
  target,
  ids,
  lang = 'en',
  heading,
  intro,
  sectionId = 'us-collector-picks',
  placement = 'card',
  withShoppingItemAttrs = false,
  maxItems = 12,
  includeFallbacks = false,
  officialFirst,
  withShelfTabs = false,
  amzSlot = 'featured-shelf',
}) {
  if (lang === 'de') return '';
  const c = COPY[lang] || COPY.en;
  const targets = Array.isArray(target) ? target : (target ? [target] : []);
  const primaryTarget = targets[0] || 'curated';
  const seen = new Set();
  const collected = [];
  if (Array.isArray(ids) && ids.length) {
    for (const id of ids) {
      const item = Object.hasOwn(US_VERIFIED_BY_ID, id) ? US_VERIFIED_BY_ID[id] : null;
      if (item && !seen.has(item.asin)) {
        seen.add(item.asin);
        collected.push(item);
      }
    }
  }
  for (const t of targets) {
    for (const item of verifiedAsinsForTarget(t)) {
      if (!seen.has(item.asin)) {
        seen.add(item.asin);
        collected.push(item);
      }
    }
  }
  const prioritizeOfficial = officialFirst ?? primaryTarget.startsWith('brands/');
  if (prioritizeOfficial) {
    collected.sort((a, b) => (a.bucket === 'B' ? 0 : 1) - (b.bucket === 'B' ? 0 : 1));
  }
  const items = collected.slice(0, maxItems);
  const fallbacks = includeFallbacks ? fallbacksForTarget(primaryTarget).slice(0, 3) : [];
  if (!items.length && !fallbacks.length) return '';

  const totalCount = items.length;
  const top6Count = items.filter(it => TOP6_IDS.has(it.id)).length;

  const cardsHtml = items.map(item => {
    const label = lang === 'zh' ? item.labelZh : item.labelEn;
    const check = lang === 'zh' ? item.checkZh : item.checkEn;
    const isOfficial = item.bucket === 'B';
    const badge = isOfficial ? c.officialBadge : c.gearBadge;
    const spec = specForItem(item);
    const fitPill = lang === 'zh' ? spec.zh : spec.en;
    const ctaText = isOfficial ? c.openOfficial : c.openDp;
    const shelfCats = withShelfTabs ? ` data-shelf-cats="${escHtml(shelfCatsForItem(item))}"` : '';
    const shoppingAttrs = withShoppingItemAttrs
      ? ` data-shopping-item="${escHtml(item.id)}" data-shopping-placement="${escHtml(placement)}" data-shopping-destination`
      : '';
    const fitAttr = item.fitProfile?.kind ? ` data-fit-kind="${escHtml(item.fitProfile.kind)}"` : '';
    return `<article class="us-asin-card" data-us-asin="${escHtml(item.asin)}" data-us-bucket="${escHtml(item.bucket)}"${fitAttr}${shelfCats}>
  <div class="us-asin-meta">
    <span class="us-asin-fit-pill">${escHtml(fitPill)}</span>
    <span class="us-asin-badge${isOfficial ? ' is-official' : ''}">${escHtml(badge)}</span>
  </div>
  ${clearanceBlueprintSVG(spec.svg, spec.dims)}
  <h3>${escHtml(label)}</h3>
  <p class="us-asin-listing-title">${escHtml(item.title)}</p>
  <p class="us-asin-check"><strong>${escHtml(c.checkLabel)}:</strong> ${escHtml(check)}</p>
  <div class="us-asin-actions">
    <a class="button amz-cta btn" href="${escHtml(item.dpUrl)}" target="_blank" rel="sponsored noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="ecoback0d-20" data-slot="product_card" data-amz-slot="${escHtml(amzSlot)}"${shoppingAttrs}>${escHtml(ctaText)}</a>
    <p class="tds-ftc-micro">${escHtml(c.ftcMicro)}</p>
  </div>
  <p class="us-asin-verified small">${item.byline ? `${escHtml(item.byline)} · ` : ''}${escHtml(c.checked)} <time datetime="${escHtml(item.verifiedAt || US_ASIN_SYNC_DATE)}">${escHtml(item.verifiedAt || US_ASIN_SYNC_DATE)}</time> · ASIN <code>${escHtml(item.asin)}</code></p>
</article>`;
  }).join('\n');

  const fallbackHtml = fallbacks.map(fb => {
    const label = lang === 'zh' ? fb.labelZh : fb.labelEn;
    const check = lang === 'zh' ? fb.checkZh : fb.checkEn;
    return `<article class="us-asin-card is-search-fallback">
  <div class="us-asin-meta"><span class="us-asin-badge">${lang === 'zh' ? '类别搜索入口' : 'Labeled Search Fallback'}</span></div>
  <h3>${escHtml(label)}</h3>
  <p class="us-asin-check"><strong>${escHtml(c.checkLabel)}:</strong> ${escHtml(check)}</p>
  <div class="us-asin-actions">
    <a class="button tds-secondary-btn btn" href="${escHtml(fb.fallbackSearchUrl)}" target="_blank" rel="sponsored noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="ecoback0d-20" data-slot="guide_exit" data-amz-slot="${escHtml(amzSlot)}"${withShoppingItemAttrs ? ' data-shopping-merchant' : ''}>${escHtml(c.openSearch)}</a>
    <p class="tds-ftc-micro">${escHtml(c.ftcMicro)}</p>
  </div>
</article>`;
  }).join('\n');

  const shelfTabsHtml = withShelfTabs
    ? `<div class="tds-shelf-tabs-wrap"><div class="tds-shelf-tabs" role="group" aria-label="${escHtml(c.tabsLabel)}">${c.tabs.map(([id, text], idx) => `<button type="button" class="tds-shelf-tab" data-shelf-tab="${id}" aria-pressed="${idx === 0 ? 'true' : 'false'}">${escHtml(text.replace('{total}', String(totalCount)))}</button>`).join('')}</div><p class="tds-shelf-status" data-shelf-status data-template="${escHtml(c.statusTpl)}" aria-live="polite">${escHtml(c.statusTpl.replace('{visible}', String(top6Count)).replace('{total}', String(totalCount)))}</p></div>`
    : '';
  const shelfFooterHtml = withShelfTabs
    ? `<div class="tds-shelf-footer"><button type="button" class="button tds-secondary-btn" data-shelf-show-all>${escHtml(c.showAll.replace('{total}', String(totalCount)))} ↓</button></div><noscript><style>.us-verified-picks[data-shelf-filterable] .us-asin-card{display:flex!important}</style></noscript>`
    : '';

  return `<section class="us-verified-picks" id="${escHtml(sectionId)}" data-us-verified-section="${escHtml(target)}"${withShelfTabs ? ' data-shelf-filterable data-shelf-active="top6"' : ''}>
  <header class="us-verified-header">
    <p class="eyebrow">${escHtml(c.eyebrow)}</p>
    <h2>${escHtml(heading)}</h2>
    ${intro ? `<p class="us-verified-intro">${escHtml(intro)}</p>` : ''}
    <p class="shop-disclosure us-verified-disclosure">${escHtml(c.disclosure)} ${escHtml(c.noPriceNote)}</p>
  </header>
  ${shelfTabsHtml}
  <div class="us-asin-grid">
${cardsHtml}
${fallbackHtml}
  </div>
  ${shelfFooterHtml}
</section>`;
}

/**
 * Render a compact, honest above-the-fold verified US Amazon.com quick-check strip
 * reusing strictly existing entries from US_VERIFIED_BY_ID (zero fabricated ASINs).
 * Never renders US tags on German ('de') pages.
 */
export function renderQuickVerifiedStrip({
  ids,
  lang = 'en',
  heading = 'Shop Verified Authentic on Amazon US',
  sectionId = 'quick-verified-us',
  placement = 'card',
  withShoppingItemAttrs = true,
  amzSlot = 'hero-quick-strip',
}) {
  if (lang === 'de' || !Array.isArray(ids) || !ids.length) return '';
  const items = [];
  const seen = new Set();
  for (const id of ids) {
    const item = Object.hasOwn(US_VERIFIED_BY_ID, id) ? US_VERIFIED_BY_ID[id] : null;
    if (item && !seen.has(item.asin)) {
      seen.add(item.asin);
      items.push(item);
    }
  }
  if (!items.length) return '';
  const rows = items.map(item => {
    const isOfficial = item.bucket === 'B';
    const title = QUICK_LABEL_BY_ID[item.id] || item.labelEn;
    const tag = isOfficial ? 'Official Brand' : 'Display Gear';
    const cta = isOfficial ? 'Official Store · Check Price ↗ *' : 'Check Price on Amazon ↗ *';
    const slot = amzSlot === 'hero-quick-strip' ? 'hero_quickpick' : 'product_card';
    const shoppingAttrs = withShoppingItemAttrs
      ? ` data-shopping-item="${escHtml(item.id)}" data-shopping-placement="${escHtml(placement)}" data-shopping-destination`
      : '';
    return `<div class="us-quick-item" data-us-asin="${escHtml(item.asin)}"><div class="us-quick-meta"><span class="us-quick-title">${escHtml(title)}</span><span class="us-quick-tag${isOfficial ? ' is-official' : ''}">${escHtml(tag)}</span></div><a class="button amz-cta" href="${escHtml(item.dpUrl)}" target="_blank" rel="sponsored noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="ecoback0d-20" data-slot="${escHtml(slot)}" data-amz-slot="${escHtml(amzSlot)}"${shoppingAttrs}>${escHtml(cta)}</a></div>`;
  }).join('');
  return `<aside class="us-quick-shop" id="${escHtml(sectionId)}" aria-label="${escHtml(heading)}"><div class="us-quick-head"><strong>${escHtml(heading)}</strong><span class="us-quick-disclosure">Ad · Affiliate links (*). As an Amazon Associate I earn from qualifying purchases. Confirm &ldquo;Sold by&rdquo; at checkout.</span></div><div class="us-quick-grid">${rows}</div></aside>`;
}

/**
 * Plain-text mirror summary (intentionally omits affiliate URLs and tracking tags
 * to comply with TDS GEO/MCP machine-mirror rules).
 */
export function verifiedAsinPlainText({ target, lang = 'en', heading, maxItems = 12 }) {
  if (lang === 'de') return [];
  const items = verifiedAsinsForTarget(target).slice(0, maxItems);
  if (!items.length) return [];
  const clean = value => String(value ?? '').replace(/(?:https?:\/\/)?(?:www\.)?amazon\.(?:com|de|co\.uk)\b/gi, 'Amazon US');
  return [
    clean(heading),
    ...items.map(item => {
      const label = lang === 'zh' ? item.labelZh : item.labelEn;
      const check = lang === 'zh' ? item.checkZh : item.checkEn;
      return clean(`${label} (${item.title}) — ${check} [Verified ${item.verifiedAt || US_ASIN_SYNC_DATE}]`);
    }),
  ];
}
