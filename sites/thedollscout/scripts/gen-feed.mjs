#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const DEFAULT_ORIGIN = 'https://thedollscout.com';
const escXml = (s) =>
  String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&apos;');

const toRfc822 = (iso) => {
  const m = /^(\d{4}-\d{2}-\d{2})/.exec(String(iso || ''));
  return m ? new Date(`${m[1]}T00:00:00Z`).toUTCString() : '';
};

const KNOWN_META = {
  '/leaderboard/pull-odds': {
    title: 'Blind-Box Pull-Odds & Fake-Risk Leaderboard (5 Formats + 8 Checks)',
    description:
      'Ranked blind-box secret pull probabilities (1:72, 1:120, 1:144, 1:168, 1:720), 50%/90% box thresholds, 8 physical Labubu/Lafufu authenticity signals, and 28 verified SMISKI & Sonny Angel series checklists.',
  },
  '/smiski-secret-odds-guide': {
    title: 'SMISKI Secret Odds & 1:144 Full-Case Pull-Rate Guide',
    description: 'Exact 1:144 SMISKI secret probability math across single boxes and 12-box inner cases with verified series checklists.',
  },
  '/smiski-weight-box-feel-guide': {
    title: 'SMISKI Box Weight & Feel Guide: Seal Checks vs. Loose-Box Myths',
    description: 'Why Dreams Inc. publishes no official box weights, why loose-box weighing leads to cherry-picked duds, and 5 factory seal checks.',
  },
  '/smiski-real-vs-fake-guide': {
    title: 'Real vs Fake SMISKI: 7 Physical Packaging, Glow & Stamp Checks (2026)',
    description: 'Spot counterfeit SMISKI glow-in-the-dark figures fast across matte ATBC-PVC finish, phosphorescent glow, Dreams stamp, and verified US stores.',
  },
  '/best-smiski-display-cases': {
    title: 'Best Display Cases & Acrylic Risers for SMISKI Figures (5–7 cm Fit Guide)',
    description: 'Usable inside-height and tier-depth clearance reference for 5–7 cm glow-in-the-dark SMISKI figures across open acrylic risers and dustproof cases.',
  },
  '/where-to-buy-smiski-us': {
    title: 'Where to Buy Authentic SMISKI in the US (Official Channels & Amazon Check)',
    description: 'Compare Dreams USA, 5-gate verified Amazon US brand listings, and authorized local boutiques to avoid counterfeits and weighed loose boxes.',
  },
  '/sonny-angel-secret-robby-odds': {
    title: 'Sonny Angel Secret & Robby Angel 1:144 Pull-Rate Guide',
    description: 'Exact 1:144 Sonny Angel secret and Robby Angel probability table with 10 verified regular series checklists.',
  },
  '/rarity': {
    title: 'Labubu Secret Odds Calculator: 1 in 72 Explained',
    description: 'Interactive secret pull calculator and sourced blind-box odds across 1:72, 1:120, 1:144, 1:168, and 1:720 formats.',
  },
  '/fake-check': {
    title: 'Real vs Fake Labubu: 8-Point Lafufu Authenticity Check',
    description: 'Sourced 8-point physical and anti-counterfeit seal checklist to separate genuine Labubu figures from Lafufu fakes.',
  },
  '/series': {
    title: 'SMISKI & Sonny Angel Series Checklist Directory (28 Series / 228 Figures)',
    description: 'Complete regular figure names and printable checklists across 18 SMISKI and 10 Sonny Angel series.',
  },
};

function labelFromPath(pathname) {
  if (pathname === '/' || !pathname) return 'The Doll Scout — Independent Blind-Box & Collectibles Guide';
  return pathname
    .replace(/^\/|\/$/g, '')
    .split('/')
    .map((seg) => seg.replace(/-/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()))
    .join(' — ');
}

export function buildFeed({ out, origin = DEFAULT_ORIGIN, sitemapXml = '', records = [] } = {}) {
  const xmlText = sitemapXml || fs.readFileSync(path.join(out, 'sitemap.xml'), 'utf8');
  const recByUrl = new Map();
  for (const r of records || []) {
    if (r && r.url) recByUrl.set(r.url, r);
  }

  const parsed = [...xmlText.matchAll(/<url>\s*<loc>([^<]+)<\/loc>(?:\s*<lastmod>([^<]+)<\/lastmod>)?/g)]
    .map((m) => ({ loc: m[1].trim(), lastmod: (m[2] || '').trim() }))
    .filter((entry) => {
      try {
        const u = new URL(entry.loc);
        if (u.origin !== origin) return false;
        // Keep primary English canonical feed clean (exclude /de/, /zh/, /uk/, /nl/ duplicates)
        if (/^\/(?:de|zh|uk|nl)(?:\/|$)/.test(u.pathname)) return false;
        return /^\d{4}-\d{2}-\d{2}$/.test(entry.lastmod);
      } catch {
        return false;
      }
    });

  // Always prioritize leaderboard & high-signal guides, then sort newest-first by real lastmod
  const items = parsed
    .map((entry) => {
      const u = new URL(entry.loc);
      const rec = recByUrl.get(entry.loc);
      const known = KNOWN_META[u.pathname];
      const title = known?.title || rec?.title || labelFromPath(u.pathname);
      const description =
        known?.description ||
        rec?.description ||
        `Independent blind-box pull-rate reference and collector guide at ${entry.loc}.`;
      const priority = u.pathname === '/leaderboard/pull-odds' ? 2 : known ? 1 : 0;
      return {
        loc: entry.loc,
        lastmod: entry.lastmod,
        title,
        description,
        priority,
      };
    })
    .sort((a, b) => b.lastmod.localeCompare(a.lastmod) || b.priority - a.priority || a.loc.localeCompare(b.loc))
    .slice(0, 40);

  if (!items.length) {
    throw new Error('gen-feed: no dated English URLs found in sitemap.xml');
  }

  const latestDate = items.reduce((max, it) => (it.lastmod > max ? it.lastmod : max), items[0].lastmod);
  const lastBuildDate = toRfc822(latestDate);

  const lines = [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">',
    '  <channel>',
    '    <title>The Doll Scout — Blind-Box Pull Odds, Fake Checks &amp; Collector Guides</title>',
    `    <link>${escXml(origin)}/</link>`,
    `    <atom:link href="${escXml(origin)}/feed.xml" rel="self" type="application/rss+xml"/>`,
    '    <description>Sourced blind-box secret pull-rate math, 8-point Labubu/Lafufu authenticity signals, and verified SMISKI &amp; Sonny Angel series checklists.</description>',
    '    <language>en-US</language>',
    `    <lastBuildDate>${escXml(lastBuildDate)}</lastBuildDate>`,
  ];

  for (const it of items) {
    lines.push('    <item>');
    lines.push(`      <title>${escXml(it.title)}</title>`);
    lines.push(`      <link>${escXml(it.loc)}</link>`);
    lines.push(`      <description>${escXml(it.description)}</description>`);
    lines.push(`      <pubDate>${escXml(toRfc822(it.lastmod))}</pubDate>`);
    lines.push(`      <guid isPermaLink="false">${escXml(`${it.loc}#${it.lastmod}`)}</guid>`);
    lines.push('    </item>');
  }

  lines.push('  </channel>');
  lines.push('</rss>');
  const outXml = lines.join('\n') + '\n';
  fs.writeFileSync(path.join(out, 'feed.xml'), outXml, 'utf8');
  return { count: items.length, latestDate };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
  const args = process.argv.slice(2);
  const out = args.includes('--out') ? path.resolve(args[args.indexOf('--out') + 1]) : root;
  const info = buildFeed({ out });
  console.log(`thedollscout feed.xml written (${info.count} items, latest ${info.latestDate})`);
}
