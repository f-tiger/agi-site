#!/usr/bin/env node
/**
 * High-information-gain US Google SMISKI buyer, authenticity, box-seal, and display-fit guides.
 *
 * Strictly zero-fabrication:
 * - Never fabricates per-figure gram weights, live prices, stock counts, or star ratings.
 * - Uses verified US Amazon.com listings strictly from `collector-assets/us-verified-asins.mjs`.
 * - Every FAQPage JSON-LD Q&A matches visible HTML verbatim (passes `check-structured-data.mjs`).
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { edition } from './collecting/content.mjs';
import { renderQuickVerifiedStrip, renderVerifiedAsinSection } from './collecting/us-asin-cards.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SITE_ROOT = path.resolve(__dirname, '..');
export const SMISKI_GUIDES_MODIFIED = '2026-12-24';

const esc = s =>
  String(s ?? '').replace(/[&<>"']/g, ch => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;',
  }[ch]));

export const SMISKI_BUYER_GUIDES = [
  {
    slug: 'smiski-weight-box-feel-guide',
    title: 'SMISKI Box Weight & Feel Guide: Why Loose Boxes Get Weighed & Seal Checks',
    description:
      'Why Dreams Inc. does not publish official SMISKI box weights, why loose-box weighing leads to cherry-picked duds from 144-box cartons, and 5 factory seal checks before buying.',
    eyebrow: 'SMISKI Blind-Box Integrity & Seal Reference',
    h1: 'SMISKI Box Weight & Feel Guide: Seal Checks vs. Loose-Box Myths',
    directAnswer:
      'Dreams Inc. does not publish official per-figure gram weights for SMISKI blind boxes. Identical poses can vary by several grams due to cardboard moisture, inner foil thickness, silica packets, and leaflet batch changes. Worse, buying loose single boxes from unverified third-party sellers carries a high risk of receiving pre-weighed duds picked over from a 144-box master carton.',
    brandHref: '/brands/smiski#brand-series',
    brandLabel: 'Open All 18 SMISKI Checklists →',
    secondaryHref: '/smiski-secret-odds-guide',
    secondaryLabel: 'SMISKI 1:144 Secret Odds Math',
    tertiaryHref: '/where-to-buy-smiski-us',
    tertiaryLabel: 'Where to Buy Sealed SMISKI US',
    quickIds: ['smiski-official-1', 'smiski-official-2', 'niubee-risers'],
    quickSectionId: 'quick-verified-smiski-weight',
    verifiedTarget: 'brands/smiski',
    verifiedIds: ['smiski-official-1', 'smiski-official-2', 'niubee-risers', 'wall-mount-figure-case'],
    verifiedHeading: 'Verified US Sealed SMISKI Storefront Listings & Display Risers (Amazon.com)',
    verifiedIntro:
      'Skip weighed loose third-party singles: compare 5-gate verified Amazon.com official SMISKI / Dreams brand listings and clear acrylic risers. Confirm "Sold by" before checkout.',
    tableHeading: '5 Physical Box & Seal Checks Before Opening or Buying a SMISKI Box',
    tableIntro:
      'Rather than chasing unverified gram charts posted on social media, inspect these 5 physical packaging signals to verify your blind box has not been resealed or swapped.',
    tableCols: ['Check Point', 'Genuine Factory Sealed Box', 'Red Flag (Weighed / Resealed / Swap)'],
    tableRows: [
      ['Top & Bottom Glue Flaps', 'Clean factory hot-melt glue bead; tearing the perforated pull tab leaves uniform paper fibers.', 'Re-glued bottom flap, lifted cardboard fibers, glossy craft-glue residue, or knife slit along the crease.'],
      ['Inner Plastic Foil Bag', 'Opaque/frosted factory heat-sealed inner pouch with crisp uniform crimp ridges on both ends.', 'Pinhole air slits, tape patches, uneven home-sealer melts, or a loose figure rattling without an inner bag.'],
      ['Series Insert Leaflet', 'Sharp bilingual JP/EN print matching the exact series name printed on the outer carton.', 'Missing leaflet, blurry photocopied colors, or leaflet from a different SMISKI series.'],
      ['Seller & Carton Origin', 'Sold via official Dreams USA storefront, authorized brick-and-mortar shops, or verified brand store listings.', 'Unverified loose single boxes priced well below retail or sold by accounts also flipping opened secrets separately.'],
      ['Weight Variance Reality', 'No official gram table exists; minor cardboard, glue, and batch plastic tolerances overlap across figures.', 'Any seller claiming "unopened guaranteed secret by weight" without official brand verification.'],
    ],
    calloutTitle: 'Why We Intentionally Refuse to Publish Fabricated Gram Tables',
    calloutBody:
      'Community gram spreadsheets mix different production batches, scales calibrated to +/-1g, and regional packaging runs — and Dreams Inc. publishes no official figure weights. Relying on unverified gram tables causes collectors to misidentify regular poses and encourages destructive squeezing in retail stores. Buying sealed boxes from verified official brand listings protects both your baseline pull odds and the community.',
    faqs: [
      [
        'Does Dreams Inc. publish official weights for SMISKI figures?',
        'No. Dreams Inc. only publishes regular figure names and series galleries; no official per-figure gram weights or box-shake guides are published.',
      ],
      [
        'Why do loose SMISKI boxes from unverified resellers rarely contain the 1:144 secret?',
        'When a reseller opens a 144-box master carton, they can weigh or inspect cases to keep high-resale secrets and sell the remaining loose regular boxes online. Buying sealed boxes from verified official listings avoids cherry-picked stock.',
      ],
      [
        'How can I check if a SMISKI blind box was opened from the bottom?',
        'Inspect the bottom tuck seam under angled light for torn fibers, excess clear glue, or a softer crease compared to the factory-glued top flap, and confirm the inner foil pouch crimp is intact.',
      ],
    ],
  },
  {
    slug: 'smiski-real-vs-fake-guide',
    title: 'Real vs Fake SMISKI: 7 Physical Packaging, Glow & Stamp Checks (2026)',
    description:
      'Spot counterfeit SMISKI glow-in-the-dark figures in 60 seconds: 7 physical checks covering matte ATBC-PVC finish, glow brightness, box typography, Dreams copyright stamp, and official US stores.',
    eyebrow: 'SMISKI Counterfeit Prevention & Authenticity Guide',
    h1: 'Real vs Fake SMISKI: 7 Physical Checks to Spot Bootlegs Fast',
    directAnswer:
      'Authentic SMISKI figures are molded from matte phosphorescent ATBC-PVC with a soft powdery texture, clean seams, sharp Dreams Inc. box typography, and an even green glow after light exposure. Counterfeits typically look overly glossy or oily, show sloppy mold flash lines, use misspelled or washed-out boxes, and have weak or patchy glow pigment.',
    brandHref: '/brands/smiski#brand-series',
    brandLabel: 'Browse All 18 Official SMISKI Series →',
    secondaryHref: '/where-to-buy-smiski-us',
    secondaryLabel: 'Where to Buy Authentic SMISKI US',
    tertiaryHref: '/fake-check',
    tertiaryLabel: 'Labubu 8-Point Fake Check',
    quickIds: ['smiski-official-1', 'smiski-official-2', 'wall-mount-figure-case'],
    quickSectionId: 'quick-verified-smiski-fake',
    verifiedTarget: 'brands/smiski',
    verifiedIds: ['smiski-official-1', 'smiski-official-2', 'niubee-risers', 'wall-mount-figure-case'],
    verifiedHeading: 'Verified US SMISKI Official Brand Storefront Listings (Amazon.com)',
    verifiedIntro:
      'Avoid counterfeit marketplace listings: each link below passed our 5-gate check for official SMISKI / Dreams brand attribution (#bylineInfo). Always verify "Sold by" before checkout.',
    tableHeading: '7-Point Real vs. Fake SMISKI Inspection Matrix',
    tableIntro:
      'Use these 7 physical cues together — never judge by a single photo filter, as camera white balance can shift the pale yellow-green tint.',
    tableCols: ['Inspection Area', 'Authentic SMISKI (Dreams Inc.)', 'Common Bootleg / Counterfeit Sign'],
    tableRows: [
      ['1. Surface Finish (ATBC-PVC)', 'Distinct matte, softly frosted finish with uniform pale chartreuse-green body tone.', 'Shiny, greasy, or overly bright neon-green hard plastic that reflects overhead light sharply.'],
      ['2. Phosphorescent Glow', 'Charges cleanly under indoor LED/daylight and emits a smooth, even green glow in a dark room.', 'Barely glows, glows unevenly in blotches, or loses luminescence within seconds.'],
      ['3. Face & Eye Print', 'Crisp, flat matte black minimalist eyes and mouth with clean edges and balanced placement.', 'Smudged, oversized, off-center, or glossy painted eyes that chip easily.'],
      ['4. Mold Seams & Edges', 'Minimal, tidy parting lines; smooth hands, toes, and small accessories.', 'Thick raised plastic flash ridges along the head/sides, rough burrs, or crooked limbs.'],
      ['5. Base / Back Copyright Stamp', 'Clean, legible recessed Dreams / SMISKI copyright mark molded sharply into the figure.', 'Missing stamp, shallow blurry embossing, or misspelled brand text.'],
      ['6. Outer Box Print & Color', 'Sharp series artwork, accurate Dreams Inc. copyright block, clean barcode, and crisp cardstock folds.', 'Washed-out/oversaturated box print, blurry microtext, spelling errors, or flimsy thin cardboard.'],
      ['7. Seller & Bundle Signals', 'Sold at normal retail tier via Dreams USA, authorized boutiques, or verified brand storefront listings.', 'Unboxed bulk lots of 6–12 figures in clear zip bags or deep-discount unverified overseas dropshippers.'],
    ],
    calloutTitle: 'Rule of Thumb: If It Arrives Loose in a Clear Ziploc Without a Box',
    calloutBody:
      'Genuine new SMISKI figures are sold sealed inside an opaque inner bag inside a printed series box with an illustrated paper leaflet. Bulk unboxed lots sold cheaply on third-party marketplaces are the single highest-risk source of glossy bootlegs.',
    faqs: [
      [
        'Why does my SMISKI look shiny instead of matte?',
        'Authentic SMISKI figures use matte phosphorescent ATBC-PVC. While heavy skin-oil handling over years can polish high-contact spots slightly, a brand-new figure that looks glossy or slick out of the bag is a strong counterfeit warning sign.',
      ],
      [
        'How do I test if a SMISKI glow is authentic?',
        'Hold the figure 15–20 cm under a bright white LED lamp or sunlight for 30 seconds, then step into a completely dark room. Genuine SMISKI figures emit an even, soft green glow across the entire body rather than patchy spots.',
      ],
      [
        'Do all authentic SMISKI series have 6 regular figures?',
        'Yes — across all 18 official SMISKI series tracked in our verified catalog (108 regular figures total), each regular series contains 6 named regular poses plus an unlisted secret variant in select series.',
      ],
    ],
  },
  {
    slug: 'best-smiski-display-cases',
    title: 'Best Display Cases & Acrylic Risers for SMISKI Figures (5–7 cm Fit Guide)',
    description:
      'Usable inside-height and step-depth sizing guide for displaying 5–7 cm glow-in-the-dark SMISKI figures: open acrylic risers for UV light charging vs dustproof magnetic and wall-mount cases.',
    eyebrow: 'SMISKI Display & Shelf Clearance Reference',
    h1: 'Best Display Cases & Acrylic Risers for 5–7 cm SMISKI Figures',
    directAnswer:
      'Most standing and sitting SMISKI figures measure roughly 5–7 cm tall (2.0–2.8 in) with compact bases around 3–4.5 cm wide. For 1–2 series (6–12 figures), clear 3/4/5-inch stepped acrylic risers give open-air light exposure so the phosphorescent PVC charges evenly; for 18+ figures in dusty rooms, pick a clear magnetic front-door or wall-mount case with at least 8–10 cm of usable tier clearance.',
    brandHref: '/brands/smiski#display-fit',
    brandLabel: 'Open SMISKI Display Fit Calculator →',
    secondaryHref: '/display-calculator',
    secondaryLabel: 'Full Shelf Clearance Calculator',
    tertiaryHref: '/brands/smiski#brand-series',
    tertiaryLabel: 'SMISKI Series Checklists',
    quickIds: ['niubee-risers', 'wall-mount-figure-case', 'magnetic-case-3tier'],
    quickSectionId: 'quick-verified-smiski-display',
    verifiedTarget: 'shop/display-cases',
    verifiedIds: ['niubee-risers', 'wall-mount-figure-case', 'magnetic-case-3tier', 'clear-museum-mounting-gel'],
    verifiedHeading: 'Verified US Acrylic Risers, Dustproof Cases & Anti-Tip Putty (Amazon.com)',
    verifiedIntro:
      'Every display accessory below passed our 5-gate Amazon.com verification with explicit inner-clearance notes — zero fabricated prices or unverified load claims. Always confirm exact shelf depth before ordering.',
    tableHeading: 'SMISKI Collection Size → Recommended Display Geometry',
    tableIntro:
      'Match your setup to figure count, room dust level, and whether you want maximum daytime glow-charging exposure.',
    tableCols: ['Collection Size', 'Best Display Format', 'Min. Usable Clearance / Depth', 'Key Collector Trade-Off'],
    tableRows: [
      ['6–12 figures (1–2 series)', 'Graduated Clear Acrylic Risers (3" / 4" / 5" steps)', 'Step depth >= 6 cm; open top clearance', 'Best light absorption for bright night glow; requires light dusting.'],
      ['12–24 figures (2–4 series)', 'Wall-Mount / Desk Mini-Figure Case (5–9 cm tiers)', 'Inner tier height >= 8.5 cm; depth >= 5.5 cm', 'Keeps narrow bases dust-free and off crowded desks; confirm wall anchors.'],
      ['24–36+ figures (Multi-series)', '3-Tier Magnetic Front-Door Acrylic Showcase', 'Usable tier height >= 9–10 cm; removable steps', 'Dustproof door opens cleanly for rearranging; pair with museum gel for tall poses.'],
      ['Uneven / Lying / Climbing Poses', 'Clear Removable Museum Mounting Gel (3 oz)', 'Pea-sized dot under base or knees', 'Prevents domino tip-overs when opening cabinet doors or dusting shelves.'],
    ],
    calloutTitle: 'Don’t Forget Glow Charging & Base Stability',
    calloutBody:
      'UV-blocking dark cases mute SMISKI’s signature glow-in-the-dark effect. Clear acrylic keeps ambient daylight reaching the figures during the day, and a tiny dab of removable museum mounting putty stops narrow standing poses (like SMISKI Exercising or Living poses) from tipping over when you close a magnetic door.',
    faqs: [
      [
        'How tall are SMISKI figures for display case sizing?',
        'Most regular SMISKI figures stand or sit between 5 cm and 7 cm tall (roughly 2.0 to 2.8 inches), with a few stacked or accessory poses reaching slightly higher. Aiming for at least 8–10 cm of usable inside tier height gives comfortable headroom.',
      ],
      [
        'Will an enclosed acrylic case stop my SMISKI from glowing?',
        'Standard clear acrylic transmits visible daylight and indoor LED light well enough to charge phosphorescent SMISKI figures, though open acrylic risers placed near a lamp or window deliver the fastest, brightest charge.',
      ],
      [
        'How do I stop SMISKI figures from falling over on acrylic risers?',
        'Use a rice-grain dab of clear removable museum mounting gel under the feet or base. Avoid permanent superglue or foam tape, which can damage the matte ATBC-PVC finish.',
      ],
    ],
  },
  {
    slug: 'where-to-buy-smiski-us',
    title: 'Where to Buy Authentic SMISKI in the US (Official Channels & Amazon Check)',
    description:
      'Compare official Dreams USA, verified Amazon US brand storefront listings, and authorized local boutiques so you buy sealed authentic SMISKI blind boxes without counterfeit or weighed-box risk.',
    eyebrow: 'US Collector Sourcing & Official Storefront Guide',
    h1: 'Where to Buy Authentic SMISKI in the US Safely',
    directAnswer:
      'US collectors have three reliable ways to buy sealed authentic SMISKI blind boxes: (1) the official Dreams USA online store when series are in stock, (2) 5-gate verified official SMISKI / Dreams brand listings on Amazon.com (always checking the "Sold by" line before checkout), and (3) authorized local toy, stationery, and museum gift shops listed on Dreams USA’s store locator.',
    brandHref: '/brands/smiski#brand-series',
    brandLabel: 'Compare All 18 SMISKI Series First →',
    secondaryHref: '/smiski-real-vs-fake-guide',
    secondaryLabel: '7-Point Real vs Fake Check',
    tertiaryHref: '/smiski-weight-box-feel-guide',
    tertiaryLabel: 'Box Seal & Weight Guide',
    quickIds: ['smiski-official-1', 'smiski-official-2', 'niubee-risers'],
    quickSectionId: 'quick-verified-smiski-buy',
    verifiedTarget: 'brands/smiski',
    verifiedIds: ['smiski-official-1', 'smiski-official-2', 'niubee-risers', 'wall-mount-figure-case'],
    verifiedHeading: 'Verified US SMISKI Official Brand Listings & Display Gear (Amazon.com)',
    verifiedIntro:
      'Direct Amazon.com product pages verified for SMISKI / Dreams brand storefront attribution (#bylineInfo) — zero fabricated prices or live stock guarantees. Confirm exact series name and "Sold by" at checkout.',
    tableHeading: 'US Authentic SMISKI Buying Channels Compared',
    tableIntro:
      'Compare convenience, sealing integrity, and what to verify before placing an order on each US channel.',
    tableCols: ['US Buying Channel', 'Best For', 'What to Verify Before Checkout', 'Main Risk to Watch'],
    tableRows: [
      ['Dreams USA Official Store', 'New series drops & full sealed 12-box inner displays', 'Official domain (dreams6 / sonnyangelusa) & shipping threshold', 'Popular series sell out quickly between restocks.'],
      ['Amazon US Verified Brand Listings', 'Fast US Prime delivery on core series (Living, Exercising) & acrylic cases', 'Check brand byline ("Visit the SMISKI / Dreams Store") AND confirm "Sold by" seller name', 'Third-party marketplace sellers can hijack the Buy Box — always check "Sold by".'],
      ['Authorized Local Boutiques & Bookstores', 'Inspecting physical box seal & picking a series in person', 'Confirm shop appears on Dreams USA authorized retailer list', 'Limited series inventory per store; avoid open display bins with broken glue flaps.'],
      ['Peer Resale / Mercari / eBay', 'Buying a confirmed opened figure instead of chasing 1:144 odds', 'Ask for natural-light photos of matte texture, base stamp, and box + leaflet', 'Highest counterfeit & weighed loose-box risk — never pay sealed premiums without proof.'],
    ],
    calloutTitle: '2-Second Amazon Checkout Habit That Prevents Third-Party Swaps',
    calloutBody:
      'Even on a genuine SMISKI product page (ASIN), Amazon rotates the Buy Box across sellers when official inventory sells out. Always glance directly beneath the Buy Now button to confirm "Sold by" and "Ships from" before completing checkout.',
    faqs: [
      [
        'Are SMISKI figures on Amazon US real?',
        'Official SMISKI / Dreams brand listings on Amazon.com carry authentic sealed blind boxes, but third-party resellers can occasionally appear on the same ASIN. Always check both the brand byline and the "Sold by" seller line before paying.',
      ],
      [
        'Is it cheaper to buy a confirmed SMISKI or keep opening blind boxes for a specific pose?',
        'For a specific regular pose (6 styles per series) or a 1:144 secret, opening loose boxes gets expensive quickly — at 1:144, even 12 boxes only give an 8.0% chance of a secret. Use our SMISKI Secret Odds Guide to check exact probabilities before buying multiple boxes.',
      ],
      [
        'Which SMISKI series are easiest to find in the US?',
        'Core ongoing series such as Living, Exercising, Bath, Bed, Museum, and Work restock more frequently across Dreams USA and verified Amazon US listings than limited seasonal or discontinued series.',
      ],
    ],
  },
];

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
    sectionId: 'verified-smiski-guide-picks',
    heading: g.verifiedHeading,
    intro: g.verifiedIntro,
    withShoppingItemAttrs: true,
    placement: 'card',
    maxItems: 4,
    officialFirst: true,
  });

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
      dateModified: SMISKI_GUIDES_MODIFIED,
      isPartOf: { '@id': `${origin}/#website` },
    },
    {
      '@type': 'BreadcrumbList',
      itemListElement: [
        { '@type': 'ListItem', position: 1, name: 'Home', item: `${origin}/` },
        { '@type': 'ListItem', position: 2, name: 'SMISKI', item: `${origin}/brands/smiski` },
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

  const siblingNav = SMISKI_BUYER_GUIDES.filter(x => x.slug !== g.slug)
    .map(
      x =>
        `<a class="button tds-secondary-btn" href="/${x.slug}" style="text-align:left;">${esc(x.h1)} →</a>`
    )
    .join('');

  const tableRowsHtml = g.tableRows
    .map(
      row =>
        `<tr>${row
          .map((cell, idx) =>
            idx === 0
              ? `<td style="padding:9px 8px;border-bottom:1px solid #e2e8f0;"><strong>${esc(cell)}</strong></td>`
              : `<td style="padding:9px 8px;border-bottom:1px solid #e2e8f0;">${esc(cell)}</td>`
          )
          .join('')}</tr>`
    )
    .join('');

  const faqHtml = g.faqs
    .map(
      ([q, a]) =>
        `<details open style="margin-bottom:10px;padding:12px 14px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;"><summary style="font-weight:700;cursor:pointer;color:#0f172a;">${esc(q)}</summary><p style="margin:8px 0 0;color:#334155;">${esc(a)}</p></details>`
    )
    .join('');

  return (
    `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">` +
    `<title>${esc(g.title)} | The Doll Scout</title>` +
    `<meta name="description" content="${esc(g.description)}">` +
    `<meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#e4002b">` +
    `<link rel="canonical" href="${url}">` +
    `<link rel="icon" type="image/svg+xml" href="/collector-assets/icon.svg?v=${edition}">` +
    `<meta property="og:type" content="article"><meta property="og:site_name" content="The Doll Scout">` +
    `<meta property="og:title" content="${esc(g.title)}"><meta property="og:description" content="${esc(g.description)}">` +
    `<meta property="og:url" content="${url}"><meta property="og:locale" content="en_US">` +
    `<meta property="og:image" content="${origin}/collector-assets/collection-guide.jpg"><meta name="twitter:card" content="summary_large_image">` +
    `<link rel="stylesheet" href="/css/brand.css?v=${edition}">` +
    `<link rel="stylesheet" href="/collector-assets/collecting.css?v=${edition}">` +
    `<link rel="stylesheet" href="/collector-assets/shopping.css?v=20261107.shortlist1">` +
    `<link rel="stylesheet" href="/collector-assets/field-guide.css?v=${edition}">` +
    `<link rel="stylesheet" href="/collector-assets/home-cro.css?v=20261220.cro2">` +
    `<script type="application/ld+json">${JSON.stringify({ '@context': 'https://schema.org', '@graph': graph }).replace(/</g, '\\u003c')}</script>` +
    `</head><body data-collector-edition="${edition}"><a class="skip" href="#main">Skip to content</a>` +
    `<header class="collect-header"><div class="wrap header-inner"><a class="wordmark" href="/" aria-label="The Doll Scout — Home"><span class="mark">t<span>d</span>s<span class="dot">.</span></span><span>The Doll Scout</span></a><nav class="site-nav" aria-label="Home"><a href="/">Home</a><a href="/brands">Brands</a><a href="/series">Series</a><a href="/fake-check">Fake Check</a><a href="/collection-tracker">Your collection</a><a href="/shop">Collector Shop</a></nav></div></header>` +
    `<main id="main" class="wrap"><nav class="breadcrumb" aria-label="Breadcrumb"><a href="/">Home</a><span>/</span><a href="/brands/smiski">SMISKI</a><span>/</span><span>${esc(g.h1)}</span></nav>` +
    `<section class="field-hero"><div><p class="eyebrow">${esc(g.eyebrow)} · Updated <time datetime="${SMISKI_GUIDES_MODIFIED}">${SMISKI_GUIDES_MODIFIED}</time></p><h1>${esc(g.h1)}</h1>` +
    `<p class="brand-lead" style="background:#f8fafc;border-left:4px solid #e11d48;padding:12px 14px;border-radius:8px;color:#0f172a;"><strong>Quick answer:</strong> ${esc(g.directAnswer)}</p>` +
    `${quickStrip}` +
    `<div class="actions" style="display:flex;flex-wrap:wrap;gap:10px;margin:14px 0 4px;">` +
    `<a class="button primary" href="${g.brandHref}">${esc(g.brandLabel)}</a>` +
    `<a class="button" href="${g.secondaryHref}">${esc(g.secondaryLabel)}</a>` +
    `<a class="button" href="${g.tertiaryHref}">${esc(g.tertiaryLabel)}</a></div></div></section>` +
    `<section style="margin:1.5rem 0;padding:1.25rem;background:#ffffff;border:1px solid #e2e8f0;border-radius:14px;"><h2 style="margin-top:0;">${esc(g.tableHeading)}</h2><p style="color:#475569;font-size:0.95rem;">${esc(g.tableIntro)}</p><div style="overflow-x:auto;"><table style="width:100%;border-collapse:collapse;font-size:0.93rem;text-align:left;"><thead><tr style="border-bottom:2px solid #cbd5e1;color:#0f172a;">${g.tableCols.map(c => `<th style="padding:10px 8px;">${esc(c)}</th>`).join('')}</tr></thead><tbody>${tableRowsHtml}</tbody></table></div></section>` +
    `<section class="callout" style="margin:1.5rem 0;padding:1.2rem 1.4rem;background:#fff1f2;border-left:4px solid #e11d48;border-radius:10px;"><h2 style="margin-top:0;font-size:1.15rem;">${esc(g.calloutTitle)}</h2><p style="margin:0;color:#1e293b;">${esc(g.calloutBody)}</p></section>` +
    verifiedSection +
    `<section aria-labelledby="faq-heading" style="margin:1.75rem 0;"><h2 id="faq-heading">Frequently Asked Questions</h2>${faqHtml}</section>` +
    `<section aria-label="More SMISKI collector guides" style="margin:1.5rem 0;padding:1.1rem;background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;"><h2 style="margin-top:0;font-size:1.05rem;">More SMISKI Collector &amp; Authenticity Guides</h2><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px;">${siblingNav}<a class="button tds-secondary-btn" href="/smiski-secret-odds-guide" style="text-align:left;">SMISKI Secret Odds (1:144 Math) →</a></div></section>` +
    `</main><footer class="wrap collect-footer"><p>Independent collector reference — not affiliated with Dreams Inc., SMISKI, Sonny Angel or POP MART. As an Amazon Associate I earn from qualifying purchases.</p><nav><a href="/">Home</a><a href="/brands/smiski">SMISKI Hub</a><a href="/series">All Series Checklists</a><a href="/rarity">Rarity &amp; Odds</a><a href="/collection-tracker">Collection Tracker</a><a href="/legal/privacy">Privacy</a><a href="/legal/affiliate-disclosure">Affiliate Disclosure</a></nav></footer>` +
    `<script src="/js/collector-core.js?v=${edition}" defer></script><script type="module" src="/collector-assets/collecting.mjs?v=${edition}.us1"></script></body></html>\n`
  );
}

export function buildSmiskiBuyerGuides({ write, origin = 'https://thedollscout.com' }) {
  const emitted = [];
  for (const g of SMISKI_BUYER_GUIDES) {
    write(`${g.slug}.html`, renderGuideHtml(g, origin));
    emitted.push({
      lang: 'en',
      slug: g.slug,
      url: `${origin}/${g.slug}`,
      title: g.title,
      description: g.description,
      modified: SMISKI_GUIDES_MODIFIED,
    });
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
  const res = buildSmiskiBuyerGuides({ write });
  console.log(`gen-smiski-buyer-guides: built ${res.length} US SMISKI buyer guides`);
}
