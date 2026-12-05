#!/usr/bin/env node
// Amazon affiliate link compliance gate for getecoback.com and thedollscout.com
// (owner instruction 2026-12-04). Static scan of BUILT HTML; no network.
//
//   node tools/affiliate-growth/link-compliance.mjs --site eco --root sites/getecoback/site
//   node tools/affiliate-growth/link-compliance.mjs --site tds --root sites/thedollscout/dist
//
// Fails on: malformed Amazon URLs, missing/duplicated/mixed store tags
// (amazon.de must carry getecoback-21, amazon.com ecoback0d-20), German-store
// links on English/Chinese TDS pages or US-store links on German TDS pages,
// links without rel=sponsored (and noopener when opening a new tab), pages with
// Amazon links but no Amazon disclosure, and hard-coded product prices beside
// an Amazon call to action on the strict page list. Prints a JSON summary.
import fs from 'node:fs';
import path from 'node:path';

export const STORE = {'amazon.de': 'getecoback-21', 'amazon.com': 'ecoback0d-20'};
const DISCLOSURE = {
  de: /Amazon-Partner verdien|Amazon-Partnerprogramm|Als Amazon-Partner/i,
  en: /As an Amazon Associate,? (?:I|we|TDS|The Doll Scout) earns? from qualifying purchases/i,
  zh: /亚马逊联盟|Amazon Associate|亚马逊合作|佣金/i,
  any: /Amazon-Partner|Amazon Associate|Partner von Amazon|affiliati Amazon|Affiliato Amazon|Partenaire Amazon|Afiliado de Amazon|partner Amazon|亚马逊联盟|Amazon-partner|programme Partenaires d'Amazon|Programa de Afiliados de Amazon|Programma Affiliazione Amazon|Amazon EU Associates/i
};
// Purchase prices next to a CTA. Operating costs (€/kWh, per hour/day/year),
// savings and dated live overlays ("Stand") are not product prices.
const PRICE = /(?:\b(?:ab|ca\.|rund|um|unter|nur|approx\.|from|only|about)\s+)?(?:\d[\d.]*(?:,\d+)?(?:\s?[–-]\s?\d[\d.]*(?:,\d+)?)?\s?(?:€|EUR\b|Euro\b)|[€$]\s?\d[\d.,]*)/;
const NOT_PRODUCT_PRICE = /kWh|Strom|Stand\b|pro (?:Jahr|Monat|Stunde|Tag|Ladung)|per (?:year|month|hour|day|load)|im Jahr|\/Jahr|\/Monat|\/h\b|jährlich|monatlich|Heizkosten|Ersparnis|sparen|spart|gespart|Cent|Folgekosten|Betriebskosten|running cost|savings?\b/i;

export function langOf(html) {
  return (/<html\b[^>]*\blang="([a-zA-Z-]+)"/.exec(html)?.[1] || '').toLowerCase().split('-')[0];
}

function stripNonContent(html) {
  return html.replace(/<script\b[\s\S]*?<\/script>|<style\b[\s\S]*?<\/style>|<!--[\s\S]*?-->/gi, m => ' '.repeat(m.length));
}

export function scanPage(rel, html, {site, strictPrice = false} = {}) {
  const issues = [];
  const body = stripNonContent(html);
  const lang = langOf(html);
  const links = [];
  for (const m of body.matchAll(/<a\b[^>]*>/gi)) {
    const tag = m[0];
    const rawHref = /\bhref\s*=\s*"([^"]*)"/i.exec(tag)?.[1];
    if (!rawHref || !/amazon\./i.test(rawHref)) continue;
    const href = rawHref.replace(/&#(\d+);/g, (_, n) => String.fromCharCode(Number(n))).replace(/&#x([0-9a-f]+);/gi, (_, n) => String.fromCharCode(parseInt(n, 16))).replace(/&amp;/g, '&');
    let url;
    try { url = new URL(href); } catch { issues.push({rel, rule: 'malformed', href: rawHref.slice(0, 160)}); continue; }
    const host = url.hostname.replace(/^www\./, '');
    if (!/^(?:www\.)?amazon\./.test(url.hostname)) continue; // e.g. aboutamazon.com, amazon blogs
    if (/^\/gp\/help\//.test(url.pathname)) continue; // policy/help pages are information, not shopping links
    if (!(host in STORE)) {
      // Other marketplaces: the fleet holds no tag there; never attach one.
      if (url.searchParams.has('tag')) issues.push({rel, rule: 'foreign-store-tag', href: href.slice(0, 160)});
      continue;
    }
    // Source citations (a dated reference to the listing an identity was checked
    // against) are not shopping links: they must stay untagged and unsponsored.
    if (/\bdata-source-citation\b/i.test(tag)) {
      if (url.searchParams.has('tag')) issues.push({rel, rule: 'tagged-citation', href: href.slice(0, 160)});
      continue;
    }
    links.push({host, start: m.index, end: m.index + tag.length});
    if (url.protocol !== 'https:') issues.push({rel, rule: 'not-https', href: href.slice(0, 160)});
    if ((href.match(/\?/g) || []).length > 1 || /\s/.test(href)) issues.push({rel, rule: 'malformed', href: href.slice(0, 160)});
    const tags = url.searchParams.getAll('tag');
    if (tags.length === 0) issues.push({rel, rule: 'untagged', href: href.slice(0, 160)});
    else if (tags.length > 1) issues.push({rel, rule: 'duplicate-tag', href: href.slice(0, 160)});
    else if (tags[0] !== STORE[host]) issues.push({rel, rule: 'mixed-tag', href: href.slice(0, 160)});
    if (url.pathname === '/s' && !url.searchParams.get('k')) issues.push({rel, rule: 'empty-search', href: href.slice(0, 160)});
    const dp = /^\/(?:[^/]+\/)?dp\/([^/?]+)/.exec(url.pathname);
    if (dp && !/^[A-Z0-9]{10}$/.test(dp[1])) issues.push({rel, rule: 'malformed-asin', href: href.slice(0, 160)});
    const relAttr = (/\brel\s*=\s*"([^"]*)"/i.exec(tag)?.[1] || '').toLowerCase().split(/\s+/);
    if (!relAttr.includes('sponsored')) issues.push({rel, rule: 'rel-sponsored', href: href.slice(0, 160)});
    if (/\btarget\s*=\s*"_blank"/i.test(tag) && !relAttr.includes('noopener') && !relAttr.includes('noreferrer')) issues.push({rel, rule: 'rel-noopener', href: href.slice(0, 160)});
    if (site === 'tds') {
      if ((lang === 'en' || lang === 'zh') && host === 'amazon.de') issues.push({rel, rule: 'market-mismatch', href: href.slice(0, 160)});
      if (lang === 'de' && host === 'amazon.com') issues.push({rel, rule: 'market-mismatch', href: href.slice(0, 160)});
    }
    if (strictPrice) {
      const windowText = body.slice(Math.max(0, m.index - 350), m.index + tag.length + 200).replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');
      for (const p of windowText.matchAll(new RegExp(PRICE, 'g'))) {
        const ctx = windowText.slice(Math.max(0, p.index - 50), p.index + p[0].length + 25);
        if (!NOT_PRODUCT_PRICE.test(ctx)) { issues.push({rel, rule: 'hardcoded-price', text: ctx.trim().slice(0, 120)}); break; }
      }
    }
  }
  if (links.length) {
    const text = body.replace(/<[^>]+>/g, ' ');
    const rx = DISCLOSURE[lang] || DISCLOSURE.any;
    if (!rx.test(text) && !DISCLOSURE.any.test(text)) issues.push({rel, rule: 'missing-disclosure', lang});
    if (site === 'tds' && lang === 'en' && !DISCLOSURE.en.test(text)) issues.push({rel, rule: 'missing-en-associate-statement'});
  }
  return {links: links.length, de: links.filter(l => l.host === 'amazon.de').length, us: links.filter(l => l.host === 'amazon.com').length, issues};
}

function walk(dir, out = []) {
  for (const e of fs.readdirSync(dir, {withFileTypes: true})) {
    if (e.name === 'node_modules' || e.name.startsWith('.')) continue;
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, out); else if (e.name.endsWith('.html')) out.push(p);
  }
  return out;
}

export function scanSite(root, {site, strictPages = []} = {}) {
  const totals = {pages: 0, pagesWithAmazon: 0, links: 0, de: 0, us: 0};
  const issues = [];
  for (const file of walk(root)) {
    const rel = path.relative(root, file).split(path.sep).join('/');
    const html = fs.readFileSync(file, 'utf8');
    const r = scanPage(rel, html, {site, strictPrice: strictPages.includes(rel)});
    totals.pages++; if (r.links) totals.pagesWithAmazon++;
    totals.links += r.links; totals.de += r.de; totals.us += r.us;
    issues.push(...r.issues);
  }
  const byRule = {};
  for (const i of issues) byRule[i.rule] = (byRule[i.rule] || 0) + 1;
  return {site, root, totals, byRule, issues};
}

// Pages whose purchase CTAs must not show any static product price.
export const STRICT = {
  eco: ['guide/luftentfeuchter-gegen-schimmel.html', 'guide/klimaanlage-wann-kaufen.html', 'waeschetrockner-oder-luftentfeuchter.html',
    'guide/smarte-heizkoerperthermostate-lohnen-sich.html', 'guide/richtig-lueften-im-winter.html', 'guide/luftbefeuchter-ratgeber.html',
    'guide/luftentfeuchter-ratgeber.html', 'guide/waesche-trocknen-wohnung.html', 'guide/schimmel-am-fenster.html', 'guide/beheizter-waeschestaender.html'],
  tds: []
};

if (import.meta.url === `file://${process.argv[1]}`) {
  const arg = k => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : undefined; };
  const site = arg('--site'), root = arg('--root');
  if (!['eco', 'tds'].includes(site) || !root) { console.error('usage: --site eco|tds --root DIR [--strict-page rel ...]'); process.exit(2); }
  const extra = process.argv.flatMap((v, i) => v === '--strict-page' ? [process.argv[i + 1]] : []);
  const result = scanSite(root, {site, strictPages: [...STRICT[site], ...extra]});
  console.log(JSON.stringify({...result, issues: result.issues.slice(0, 60)}, null, 1));
  process.exit(result.issues.length ? 1 : 0);
}
