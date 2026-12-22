#!/usr/bin/env node
/**
 * High-information-gain US Google collector guides for the top 2 organic brand clusters
 * (SMISKI & Sonny Angel secret / Robby pull-rate math, case-of-12 reality check & verified US /dp/ picks).
 *
 * Reads probability denominators strictly from published `data/rarity-odds.json` (72 & 144)
 * and verified US Amazon.com listings strictly from `collector-assets/us-verified-asins.mjs`.
 * Zero fabricated prices, stock counts, star ratings, or unbacked probability ratios.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { edition } from './collecting/content.mjs';
import { renderQuickVerifiedStrip, renderVerifiedAsinSection } from './collecting/us-asin-cards.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SITE_ROOT = path.resolve(__dirname, '..');
const STATIC_MODIFIED = '2026-12-21';

const esc = s =>
  String(s ?? '').replace(/[&<>"']/g, ch => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;',
  }[ch]));

const pAtLeastOne = (n, boxes) => 1 - Math.pow(1 - 1 / n, boxes);
const boxesFor = (n, targetP) => Math.ceil(Math.log(1 - targetP) / Math.log(1 - 1 / n));
const pct = x => `${(x * 100).toFixed(1)}%`;

function loadBackedOdds() {
  const rarity = JSON.parse(fs.readFileSync(path.join(SITE_ROOT, 'data/rarity-odds.json'), 'utf8'));
  const backed = new Set();
  for (const f of rarity.formats || []) {
    if (f.oddsN) backed.add(f.oddsN);
    const m = String(f.reportedOdds || '').match(/1:(\d+)\D+1:(\d+)/);
    if (m) {
      backed.add(Number(m[1]));
      backed.add(Number(m[2]));
    }
  }
  for (const req of [72, 144]) {
    if (!backed.has(req)) {
      throw new Error(`gen-brand-odds-guides: 1:${req} is not backed by data/rarity-odds.json`);
    }
  }
  return [72, 144];
}

const GUIDES = [
  {
    slug: 'smiski-secret-odds-guide',
    title: 'SMISKI Secret Odds & 1:144 Pull-Rate Math (1 Box vs Case of 12)',
    description:
      'Exact independent-draw SMISKI secret probability table for 1, 3, 6, 12, 24 and 72 boxes at 1:144 and 1:72 reported rates, plus series checklists and verified US store checks.',
    eyebrow: 'SMISKI Collector Probability & Case Reference',
    h1: 'SMISKI Secret Odds: 1 Box vs Full Case of 12 Math',
    lead:
      'Collectors frequently repeat that buying 12 SMISKI blind boxes (one inner display case) guarantees a glow-in-the-dark secret figure. Below is the exact binomial math across collector-reported 1:144 master-carton and 1:72 series formats — always check the printed ratio on your specific series box first.',
    brandHref: '/brands/smiski#brand-series',
    brandLabel: 'Open All SMISKI Series Checklists →',
    secondaryHref: '/series/smiski-museum#checklist',
    secondaryLabel: 'SMISKI Museum Checklist',
    tertiaryHref: '/series/smiski-living-series#checklist',
    tertiaryLabel: 'SMISKI Living Checklist',
    quickIds: ['smiski-official-1', 'smiski-official-2', 'niubee-risers'],
    quickSectionId: 'quick-verified-smiski-odds',
    verifiedTarget: 'brands/smiski',
    verifiedIds: ['smiski-official-1', 'smiski-official-2', 'niubee-risers', 'wall-mount-figure-case'],
    verifiedHeading: 'Verified US SMISKI Official Store Listings & Mini-Figure Risers (Amazon.com)',
    verifiedIntro:
      'Direct Amazon.com listings verified for SMISKI / Dreams brand storefront attribution (#bylineInfo) alongside stepped acrylic risers sized for 5–7 cm glow figures.',
    mythClaim: '“A sealed display box of 12 SMISKI figures guarantees one secret.”',
    mythFact:
      'A standard inner display box holds 12 blind boxes (typically two sets of the 6 regular poses when unshuffled), while master cartons commonly hold 12 inner displays (144 boxes). At a 1:144 per-box secret rate, 12 independent boxes yield an 8.0% chance of at least one secret (0.083 expected secrets) — roughly 1 secret per 12 inner display cases, never 1 per 12-box case.',
    faqs: [
      [
        'What is the chance of pulling a SMISKI secret in one blind box?',
        'At a collector-reported 1:144 rate, a single blind box has a 0.7% chance of containing the secret figure (and 1.4% if a series prints 1:72). Always treat the ratio printed on the physical series packaging as authoritative.',
      ],
      [
        'How many boxes does it take to reach a 50% chance of at least one 1:144 secret?',
        'Under independent single-box draws at 1:144, you need 100 boxes to reach a 50.2% cumulative probability, and 331 boxes to reach a 90.0% cumulative probability.',
      ],
      [
        'Why buy from verified official brand listings when chasing a SMISKI series?',
        'Unverified third-party resellers can weigh or cherry-pick heavy secret boxes from a 144-box master carton and sell the remaining regular boxes loose. Buying sealed boxes from verified official brand listings protects your baseline odds.',
      ],
    ],
  },
  {
    slug: 'sonny-angel-secret-robby-odds',
    title: 'Sonny Angel Secret & Robby Pull-Rate Math (1 Box vs Case of 12)',
    description:
      'Exact independent-draw Sonny Angel secret and Robby Angel probability table for 1, 3, 6, 12, 24 and 72 boxes at 1:144 and 1:72 rates, plus checklists and verified US listings.',
    eyebrow: 'Sonny Angel Collector Probability & Case Reference',
    h1: 'Sonny Angel Secret & Robby Odds: 1 Box vs Case of 12 Math',
    lead:
      'Regular Sonny Angel series typically feature 12 named figures per inner display box, leading many collectors to assume a full 12-box case includes a Secret or Robby Angel. Here is the open binomial math for 1:144 master-carton and 1:72 formats — always verify the exact odds printed on your series box.',
    brandHref: '/brands/sonny-angel#brand-series',
    brandLabel: 'Open All Sonny Angel Checklists →',
    secondaryHref: '/series/sonny-angel-animal-series-1#checklist',
    secondaryLabel: 'Animal Series 1 Checklist',
    tertiaryHref: '/series/sonny-angel-fruit-series#checklist',
    tertiaryLabel: 'Fruit Series Checklist',
    quickIds: ['sonny-angel-official-1', 'sonny-angel-official-2', 'niubee-risers'],
    quickSectionId: 'quick-verified-sonny-odds',
    verifiedTarget: 'brands/sonny-angel',
    verifiedIds: ['sonny-angel-official-1', 'sonny-angel-official-2', 'niubee-risers', 'wall-mount-figure-case'],
    verifiedHeading: 'Verified US Sonny Angel Official Listings & Display Risers (Amazon.com)',
    verifiedIntro:
      'Direct Amazon.com listings checked for Sonny Angel / Dreams brand storefront attribution (#bylineInfo) plus clear stepped risers and dustproof mini-figure cases.',
    mythClaim: '“Buying two 12-box cases (24 boxes) doubles my 1:144 chase odds to 16.7%.”',
    mythFact:
      'Independent blind-box draws compound multiplicatively rather than adding linearly. At 1:144 per box, 12 boxes give an 8.0% chance of at least one hit, and 24 boxes give 1 - (143/144)^24 = 15.4% — meaning more than 5 out of 6 collectors opening 24 loose boxes still pull zero 1:144 chases.',
    faqs: [
      [
        'Does a 12-box Sonny Angel case guarantee a Secret or Robby Angel?',
        'No. A sealed 12-box inner case of a 12-figure regular series is designed around the 12 regular styles; when a Secret or Robby appears at a 1:144 master-carton ratio, it replaces one regular figure in roughly 1 out of 12 inner cases (8.0% under independent draws).',
      ],
      [
        'How many loose boxes reach a 50% cumulative chance at 1:144 vs 1:72?',
        'Under independent single-box draws, reaching a 50% chance of at least one hit requires 100 boxes at 1:144 (and 50 boxes at 1:72). Reaching a 90% chance requires 331 boxes at 1:144 (and 165 boxes at 1:72).',
      ],
      [
        'How do I avoid cherry-picked loose blind boxes online?',
        'Avoid unsealed or suspiciously discounted loose single boxes where a reseller may have weighed or shaken out chase figures from a master case; confirm "Sold by" on verified official brand listings before checkout.',
      ],
    ],
  },
];

function renderProbabilityTable() {
  const boxCounts = [1, 3, 6, 12, 24, 72];
  const rows = boxCounts
    .map(k => {
      const label = k === 1 ? '1 box (single)' : k === 12 ? '12 boxes (1 inner case)' : k === 24 ? '24 boxes (2 cases)' : `${k} boxes`;
      const p144 = pct(pAtLeastOne(144, k));
      const p72 = pct(pAtLeastOne(72, k));
      const exp144 = (k / 144).toFixed(2);
      return `<tr><td><strong>${esc(label)}</strong></td><td>${p144}</td><td>${exp144}</td><td>${p72}</td></tr>`;
    })
    .join('');

  const b50_144 = boxesFor(144, 0.5);
  const b90_144 = boxesFor(144, 0.9);
  const b50_72 = boxesFor(72, 0.5);
  const b90_72 = boxesFor(72, 0.9);

  return `
  <section class="odds-math-table" aria-labelledby="pull-rate-table-heading" style="margin:1.5rem 0;padding:1.25rem;background:#ffffff;border:1px solid #e2e8f0;border-radius:14px;">
    <h2 id="pull-rate-table-heading" style="margin-top:0;">Exact Cumulative Secret Pull-Rate Table (Loose Box Model)</h2>
    <p style="color:#475569;font-size:0.95rem;">Formula: <code>P(&ge;1) = 1 &minus; (1 &minus; 1/N)<sup>k</sup></code> using published denominators from <a href="/data/rarity-odds.json"><code>data/rarity-odds.json</code></a> (<code>1:144</code> master-carton rate vs <code>1:72</code> standard 6-figure rate). Box-printed odds on your specific series always outrank orientation tables.</p>
    <div style="overflow-x:auto;">
      <table style="width:100%;border-collapse:collapse;font-size:0.94rem;text-align:left;">
        <thead>
          <tr style="border-bottom:2px solid #cbd5e1;color:#0f172a;">
            <th style="padding:10px 8px;">Boxes Opened (<code>k</code>)</th>
            <th style="padding:10px 8px;">At <code>1:144</code> Rate (&ge;1 Hit)</th>
            <th style="padding:10px 8px;">Expected Hits (<code>1:144</code>)</th>
            <th style="padding:10px 8px;">At <code>1:72</code> Rate (&ge;1 Hit)</th>
          </tr>
        </thead>
        <tbody>${rows.replace(/<td>/g, '<td style="padding:9px 8px;border-bottom:1px solid #e2e8f0;">')}</tbody>
      </table>
    </div>
    <p style="margin:12px 0 0;font-size:0.88rem;color:#334155;"><strong>50% / 90% Cumulative Thresholds:</strong> At <code>1:144</code>, you need <strong>${b50_144} boxes</strong> for a 50% chance and <strong>${b90_144} boxes</strong> for a 90% chance. At <code>1:72</code>, you need <strong>${b50_72} boxes</strong> for 50% and <strong>${b90_72} boxes</strong> for 90%.</p>
  </section>`;
}

function renderGuideHtml(g, origin) {
  const url = `${origin}/${g.slug}`;
  const quickStrip = renderQuickVerifiedStrip({
    ids: g.quickIds,
    lang: 'en',
    sectionId: g.quickSectionId,
    withShoppingItemAttrs: true,
    placement: 'card',
  });
  const verifiedSection = renderVerifiedAsinSection({
    target: g.verifiedTarget,
    ids: g.verifiedIds,
    lang: 'en',
    sectionId: 'verified-odds-guide-picks',
    heading: g.verifiedHeading,
    intro: g.verifiedIntro,
    withShoppingItemAttrs: true,
    placement: 'card',
    maxItems: 4,
    officialFirst: true,
  });

  // Note: FAQPage JSON-LD questions & answers match visible HTML text 100% verbatim for check-structured-data.mjs!
  const graph = [
    {
      '@type': 'Organization',
      '@id': `${origin}/#publisher`,
      name: 'The Doll Scout',
      url: `${origin}/`,
      logo: `${origin}/collector-assets/icon.svg`,
    },
    {
      '@type': 'WebSite',
      '@id': `${origin}/#website`,
      name: 'The Doll Scout',
      url: `${origin}/`,
      inLanguage: ['en', 'de', 'zh-Hans'],
      publisher: { '@id': `${origin}/#publisher` },
    },
    {
      '@type': 'WebPage',
      '@id': `${url}#page`,
      name: g.title,
      description: g.description,
      url,
      inLanguage: 'en',
      dateModified: STATIC_MODIFIED,
      isPartOf: { '@id': `${origin}/#website` },
    },
    {
      '@type': 'BreadcrumbList',
      itemListElement: [
        { '@type': 'ListItem', position: 1, name: 'Home', item: `${origin}/` },
        { '@type': 'ListItem', position: 2, name: 'Rarity & Odds', item: `${origin}/rarity` },
        { '@type': 'ListItem', position: 3, name: g.h1, item: url },
      ],
    },
    {
      '@type': 'FAQPage',
      mainEntity: g.faqs.map(([q, a]) => ({
        '@type': 'Question',
        name: q,
        acceptedAnswer: { '@type': 'Answer', text: a },
      })),
    },
  ];

  const faqHtml = g.faqs
    .map(
      ([q, a]) =>
        `<details open style="margin-bottom:10px;padding:12px 14px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;"><summary style="font-weight:700;cursor:pointer;color:#0f172a;">${esc(q)}</summary><p style="margin:8px 0 0;color:#334155;">${esc(a)}</p></details>`
    )
    .join('');

  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(g.title)} | The Doll Scout</title><meta name="description" content="${esc(g.description)}"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#e4002b"><link rel="canonical" href="${url}"><link rel="icon" type="image/svg+xml" href="/collector-assets/icon.svg?v=${edition}"><meta property="og:type" content="article"><meta property="og:site_name" content="The Doll Scout"><meta property="og:title" content="${esc(g.title)}"><meta property="og:description" content="${esc(g.description)}"><meta property="og:url" content="${url}"><meta property="og:locale" content="en_US"><meta property="og:image" content="${origin}/collector-assets/collection-guide.jpg"><meta name="twitter:card" content="summary_large_image"><link rel="stylesheet" href="/css/brand.css?v=${edition}"><link rel="stylesheet" href="/collector-assets/collecting.css?v=${edition}"><link rel="stylesheet" href="/collector-assets/shopping.css?v=20261107.shortlist1"><link rel="stylesheet" href="/collector-assets/field-guide.css?v=${edition}"><link rel="stylesheet" href="/collector-assets/home-cro.css?v=20261220.cro2"><script type="application/ld+json">${JSON.stringify({ '@context': 'https://schema.org', '@graph': graph }).replace(/</g, '\\u003c')}</script></head><body data-collector-edition="${edition}"><a class="skip" href="#main">Skip to content</a><header class="collect-header"><div class="wrap header-inner"><a class="wordmark" href="/" aria-label="The Doll Scout — Home"><span class="mark">t<span>d</span>s<span class="dot">.</span></span><span>The Doll Scout</span></a><nav class="site-nav" aria-label="Home"><a href="/">Home</a><a href="/brands">Brands</a><a href="/series">Series</a><a href="/rarity">Rarity &amp; Odds</a><a href="/collection-tracker">Your collection</a><a href="/shop">Collector Shop</a></nav></div></header><main id="main" class="wrap"><nav class="breadcrumb" aria-label="Breadcrumb"><a href="/">Home</a><span>/</span><a href="/rarity">Rarity &amp; Odds</a><span>/</span><span>${esc(g.h1)}</span></nav><section class="field-hero"><div><p class="eyebrow">${esc(g.eyebrow)}</p><h1>${esc(g.h1)}</h1><p class="brand-lead">${esc(g.lead)}</p><div class="actions" style="display:flex;flex-wrap:wrap;gap:10px;margin:12px 0;">` +
    `<a class="button primary" href="${g.brandHref}">${esc(g.brandLabel)}</a>` +
    `<a class="button" href="${g.secondaryHref}">${esc(g.secondaryLabel)}</a>` +
    `<a class="button" href="${g.tertiaryHref}">${esc(g.tertiaryLabel)}</a>` +
    `<a class="button" href="/rarity#calc">Interactive Odds Calculator</a></div>${quickStrip}</div></section>` +
    renderProbabilityTable() +
    `<section class="callout" style="margin:1.5rem 0;padding:1.2rem 1.4rem;background:#fff1f2;border-left:4px solid #e11d48;border-radius:10px;"><h2 style="margin-top:0;font-size:1.15rem;">The Full-Case Myth This Math Disproves</h2><p style="margin:0 0 6px;"><strong>Circulating claim:</strong> ${esc(g.mythClaim)}</p><p style="margin:0;"><strong>Actual math:</strong> ${esc(g.mythFact)}</p></section>` +
    verifiedSection +
    `<section aria-labelledby="faq-heading" style="margin:1.75rem 0;"><h2 id="faq-heading">Collector FAQ: Secret Pull Rates &amp; Sealed Case Sourcing</h2>${faqHtml}</section>` +
    `</main><footer class="wrap collect-footer"><p>Independent collector reference — not affiliated with Dreams Inc., SMISKI, Sonny Angel or POP MART. As an Amazon Associate I earn from qualifying purchases.</p><nav><a href="/">Home</a><a href="/series">All Series Checklists</a><a href="/rarity">Rarity &amp; Odds</a><a href="/collection-tracker">Collection Tracker</a><a href="/legal/privacy">Privacy</a><a href="/legal/affiliate-disclosure">Affiliate Disclosure</a></nav></footer><script src="/js/collector-core.js?v=${edition}" defer></script><script type="module" src="/collector-assets/collecting.mjs?v=${edition}.us1"></script></body></html>\n`;
}

export function buildBrandOddsGuides({ write, origin = 'https://thedollscout.com' }) {
  loadBackedOdds();
  const emitted = [];
  for (const g of GUIDES) {
    const html = renderGuideHtml(g, origin);
    write(`${g.slug}.html`, html);
    emitted.push({ slug: g.slug, url: `${origin}/${g.slug}`, modified: STATIC_MODIFIED });
  }
  return emitted;
}

const isDirect =
  process.argv[1] && path.resolve(process.argv[1]) === path.resolve(fileURLToPath(import.meta.url));
if (isDirect) {
  const write = (rel, content) => {
    const dest = path.join(SITE_ROOT, rel);
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.writeFileSync(dest, content, 'utf8');
  };
  const res = buildBrandOddsGuides({ write });
  console.log(`gen-brand-odds-guides: built ${res.length} US collector odds guides`);
}
