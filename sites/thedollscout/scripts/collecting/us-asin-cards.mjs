import {
  US_ASIN_SYNC_DATE,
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
    noPriceNote: 'Listings verified on Amazon.com without fabricated prices, ratings or live stock promises. Confirm "Sold by" and dimensions on the listing before checkout.',
    officialBadge: 'Official Brand Store Verified',
    gearBadge: 'Display & Carry Protection Gear',
    openDp: 'View on Amazon.com →',
    openSearch: 'Search on Amazon.com →',
    checked: 'Listing verified',
    checkLabel: 'Buyer check',
  },
  zh: {
    eyebrow: '已核验美国 Amazon.com 收藏与防尘精选',
    disclosure: '广告 · 联盟链接。As an Amazon Associate I earn from qualifying purchases.',
    noPriceNote: '以下美国亚马逊具体商品页经五道防伪与有效性核验，不虚构实时价格、评分或库存。结账前请核对页面 Sold by 卖家栏与具体内尺寸。',
    officialBadge: '官方品牌旗舰归属已核验',
    gearBadge: '收藏展示与外出防尘配件',
    openDp: '前往 Amazon 美国站查看 →',
    openSearch: '在 Amazon 美国站搜索此类别 →',
    checked: '链接核验日期',
    checkLabel: '下单前核对',
  },
});

/**
 * Render server-side (no-JS clickable) verified US Amazon.com /dp/<ASIN>?tag=ecoback0d-20
 * product cards with FTC/Amazon Associates disclosure and unified GA4 + first-party tracking.
 * Never renders US tags on German ('de') pages.
 */
export function renderVerifiedAsinSection({
  target,
  lang = 'en',
  heading,
  intro,
  sectionId = 'us-collector-picks',
  placement = 'card',
  withShoppingItemAttrs = false,
  maxItems = 12,
  includeFallbacks = false,
  officialFirst,
}) {
  if (lang === 'de') return '';
  const c = COPY[lang] || COPY.en;
  const targets = Array.isArray(target) ? target : [target];
  const primaryTarget = targets[0] || '';
  const seen = new Set();
  const collected = [];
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

  const cardsHtml = items.map(item => {
    const label = lang === 'zh' ? item.labelZh : item.labelEn;
    const check = lang === 'zh' ? item.checkZh : item.checkEn;
    const isOfficial = item.bucket === 'B';
    const badge = isOfficial ? c.officialBadge : c.gearBadge;
    const shoppingAttrs = withShoppingItemAttrs
      ? ` data-shopping-item="${escHtml(item.id)}" data-shopping-placement="${escHtml(placement)}" data-shopping-destination`
      : '';
    const fitAttr = item.fitProfile?.kind ? ` data-fit-kind="${escHtml(item.fitProfile.kind)}"` : '';
    return `<article class="us-asin-card" data-us-asin="${escHtml(item.asin)}" data-us-bucket="${escHtml(item.bucket)}"${fitAttr}>
  <div class="us-asin-meta">
    <span class="us-asin-badge${isOfficial ? ' is-official' : ''}">${escHtml(badge)}</span>
    ${item.byline ? `<span class="us-asin-byline">${escHtml(item.byline)}</span>` : ''}
  </div>
  <h3>${escHtml(label)}</h3>
  <p class="us-asin-listing-title">${escHtml(item.title)}</p>
  <p class="us-asin-check"><strong>${escHtml(c.checkLabel)}:</strong> ${escHtml(check)}</p>
  <div class="us-asin-actions">
    <a class="button primary btn" href="${escHtml(item.dpUrl)}" rel="sponsored noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="ecoback0d-20" data-slot="product_card"${shoppingAttrs}>${escHtml(c.openDp)}</a>
  </div>
  <p class="us-asin-verified small">${escHtml(c.checked)}: <time datetime="${escHtml(item.verifiedAt || US_ASIN_SYNC_DATE)}">${escHtml(item.verifiedAt || US_ASIN_SYNC_DATE)}</time> · ASIN <code>${escHtml(item.asin)}</code></p>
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
    <a class="button btn secondary" href="${escHtml(fb.fallbackSearchUrl)}" rel="sponsored noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="ecoback0d-20" data-slot="guide_exit"${withShoppingItemAttrs ? ' data-shopping-merchant' : ''}>${escHtml(c.openSearch)}</a>
  </div>
</article>`;
  }).join('\n');

  return `<section class="us-verified-picks" id="${escHtml(sectionId)}" data-us-verified-section="${escHtml(target)}">
  <header class="us-verified-header">
    <p class="eyebrow">${escHtml(c.eyebrow)}</p>
    <h2>${escHtml(heading)}</h2>
    ${intro ? `<p class="us-verified-intro">${escHtml(intro)}</p>` : ''}
    <p class="shop-disclosure us-verified-disclosure">${escHtml(c.disclosure)} ${escHtml(c.noPriceNote)}</p>
  </header>
  <div class="us-asin-grid">
${cardsHtml}
${fallbackHtml}
  </div>
</section>`;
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
