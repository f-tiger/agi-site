// Known routes from retired site eras and legacy crawl drains. 404 and 410 both
// communicate permanent removal; never redirect unrelated retired material to '/'.
export const RETIRED_PREFIXES = Object.freeze([
  '/scam-check', '/picks', '/quiz', '/guides', '/importing', '/weight', '/vendors',
  '/after-you-order', '/payment-protection', '/cost-calculator', '/price-check',
  '/checklist', '/faq', '/for-creators', '/trust', '/ga-check', '/feed.xml',
  '/search-index.json', '/server.json', '/document-sitemap.xml',
  // Legacy WordPress / e-commerce / retired adult-era crawl drains causing 404 spikes:
  '/wp-admin', '/wp-login.php', '/wp-content', '/wp-includes', '/wp-json', '/xmlrpc.php',
  '/product', '/products', '/product-category', '/product-tag', '/category', '/tag',
  '/author', '/blog', '/reviews', '/brands-review', '/best-sex-dolls', '/sex-dolls',
  '/tpe-dolls', '/silicone-dolls', '/mini-sex-dolls', '/anime-sex-dolls', '/real-doll',
  '/love-doll', '/torso', '/deals', '/coupons', '/cart', '/checkout', '/my-account',
]);

const RETIRED_EXACT_HTML = Object.freeze([
  '/ai-audio-to-text.html',
  '/ai-portrait-background-remover.html',
  '/ai-text-summarizer.html',
]);

export function isRetiredPath(pathname) {
  let p = String(pathname || '');
  try {
    for (let i = 0; i < 2; i++) {
      const next = decodeURIComponent(p);
      if (next === p) break;
      p = next;
    }
  } catch {
    /* Match the decodable portion without ever serving archived content. */
  }
  p = p.toLowerCase().replace(/\/{2,}/g, '/').replace(/^\/(?:en|de|zh|th)(?=\/)/, '');
  if (RETIRED_EXACT_HTML.includes(p)) return true;
  return RETIRED_PREFIXES.some(
    prefix => p === prefix || p.startsWith(prefix + '/') || p === prefix + '.html' || p === prefix + '.htm'
  );
}
