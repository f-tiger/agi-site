#!/usr/bin/env node
/**
 * Persistent NDJSON Playwright Chromium worker for sites/getecoback/tools/sync_asins.py.
 *
 * Uses tools/revenue-studio/node_modules/playwright + /usr/bin/google-chrome (when present),
 * handles Amazon.de EU Cookie Consent (#sp-cc-accept / input[name="accept"]),
 * strips all sponsored cards (.AdHolder, sp-sponsored-result, Gesponsert),
 * supports Bing mkt=de-DE (&u=a1<base64url> + direct /dp/) and DuckDuckGo HTML SERP fallback,
 * and never solves or bypasses CAPTCHAs.
 */

import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, '../../..');

function resolvePlaywright() {
  const pkgPath = path.join(REPO_ROOT, 'tools/revenue-studio/package.json');
  if (fs.existsSync(pkgPath)) {
    const req = createRequire(pkgPath);
    return req('playwright');
  }
  const req = createRequire(import.meta.url);
  return req('playwright');
}

function resolveChromeExecutable() {
  if (process.env.CHROMIUM_PATH && fs.existsSync(process.env.CHROMIUM_PATH)) {
    return process.env.CHROMIUM_PATH;
  }
  for (const candidate of ['/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser']) {
    if (fs.existsSync(candidate)) return candidate;
  }
  return undefined;
}

function decodeBingBase64Urls(html) {
  const asins = [];
  const re = /[?&]u=a1([A-Za-z0-9_-]+)/g;
  let m;
  while ((m = re.exec(html)) !== null) {
    const raw = m[1];
    const padded = raw + '='.repeat((4 - (raw.length % 4)) % 4);
    try {
      const decoded = Buffer.from(padded.replace(/-/g, '+').replace(/_/g, '/'), 'base64').toString('utf8');
      if (/amazon\.de/i.test(decoded)) {
        const dp = decoded.match(/\/(?:dp|gp\/product)\/(B0[A-Z0-9]{8})(?:[/?#"'\s<>]|$)/i);
        if (dp) {
          const a = dp[1].toUpperCase();
          if (!asins.includes(a)) asins.push(a);
        }
      }
    } catch {
      /* ignore malformed */
    }
  }
  return asins;
}

function extractDirectDeAsins(html) {
  const out = [];
  const unq = (() => {
    try { return decodeURIComponent(html); } catch { return html; }
  })();
  const re = /amazon\.de\/(?:[^"'\s<>]+\/)?(?:dp|gp\/product)\/(B0[A-Z0-9]{8})(?:[/?#"'\s<>]|$)/gi;
  let m;
  while ((m = re.exec(unq)) !== null) {
    const a = m[1].toUpperCase();
    if (!out.includes(a)) out.push(a);
  }
  return out;
}

async function acceptEuCookiesIfPresent(page) {
  try {
    const btn = page.locator('#sp-cc-accept, input[name="accept"], button[name="accept"]');
    if ((await btn.count()) > 0 && (await btn.first().isVisible().catch(() => false))) {
      await btn.first().click({ timeout: 2500 }).catch(() => {});
      await page.waitForTimeout(450);
      return true;
    }
  } catch {
    /* ignore */
  }
  return false;
}

async function detectCaptcha(page, status) {
  if (status === 429 || status === 503) {
    const title = await page.title().catch(() => '');
    if (/Tut uns Leid|Robot Check|Captcha/i.test(title)) return true;
  }
  return page.evaluate(() => Boolean(
    document.querySelector('form[action*="/errors/validateCaptcha"], form[action*="opfcaptcha"], #captchacharacters') ||
    /Robot Check|Geben Sie die Zeichen unten ein|Enter the characters you see below|automated access to Amazon data|Automatische Zugriffe|api-services-support@amazon\.com|mit dem Einkaufen fortzufahren|Continue shopping/i.test(
      (document.title || '') + ' ' + (document.body?.innerText?.slice(0, 1200) || '')
    )
  )).catch(() => false);
}

async function searchAmazonDe(page, query) {
  const searchUrl = `https://www.amazon.de/s?k=${encodeURIComponent(query)}`;
  try {
    const res = await page.goto(searchUrl, { waitUntil: 'domcontentloaded', timeout: 20000 });
    const status = res ? res.status() : 0;
    await acceptEuCookiesIfPresent(page);
    if (await detectCaptcha(page, status)) {
      return { status, is_bot: true, asins: [] };
    }
    await page.waitForSelector('[data-component-type="s-search-result"][data-asin]', { timeout: 6500 }).catch(() => {});
    await acceptEuCookiesIfPresent(page);
    if (status !== 200) {
      return { status, is_bot: status === 429 || status === 503, asins: [] };
    }
    const asins = await page.evaluate(() => {
      document.querySelectorAll(
        '.AdHolder, [data-component-type="sp-sponsored-result"], .s-sponsored-list-item, [data-cel-widget*="AdHolder"]'
      ).forEach(el => el.remove());

      const out = [];
      for (const card of document.querySelectorAll('[data-component-type="s-search-result"][data-asin]')) {
        const asin = (card.getAttribute('data-asin') || '').trim().toUpperCase();
        if (!/^B0[A-Z0-9]{8}$/.test(asin)) continue;
        const textSample = (card.textContent || '');
        const hasSponsoredBadge = Boolean(
          card.querySelector('.puis-sponsored-label-text, .s-sponsored-label-info-icon, [aria-label*="Gesponsert"], [aria-label*="Sponsored"]') ||
          card.querySelector('a[href*="/sspa/click"]') ||
          /\bGesponsert\b/i.test(textSample.slice(0, 260))
        );
        if (hasSponsoredBadge) continue;
        if (!out.includes(asin)) out.push(asin);
        if (out.length >= 6) break;
      }
      return out;
    });
    return { status, is_bot: false, asins };
  } catch (err) {
    return { status: 0, is_bot: false, error: String(err?.message || err).slice(0, 120), asins: [] };
  }
}

async function searchSerpDe(page, query) {
  const out = [];
  const urls = [
    `https://html.duckduckgo.com/html/?kl=de-de&q=${encodeURIComponent('site:amazon.de/dp ' + query)}`,
    `https://www.bing.com/search?mkt=de-DE&setlang=de&q=${encodeURIComponent('site:amazon.de/dp ' + query)}`,
  ];
  for (const u of urls) {
    try {
      const r = await page.goto(u, { waitUntil: 'domcontentloaded', timeout: 12000 });
      if (!r || !r.ok()) continue;
      const html = await page.content();
      const hrefBlob = await page.evaluate(() =>
        [...document.querySelectorAll('a[href]')].map(a => a.href || a.getAttribute('href') || '').join('\n')
      ).catch(() => '');
      const combined = html + '\n' + hrefBlob;
      for (const a of [...decodeBingBase64Urls(combined), ...extractDirectDeAsins(combined)]) {
        if (!out.includes(a)) out.push(a);
      }
      if (out.length >= 4) break;
    } catch {
      /* continue */
    }
  }
  return out.slice(0, 6);
}

async function fetchAmazonDeDp(page, asin) {
  const url = `https://www.amazon.de/dp/${asin}`;
  try {
    const res = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 20000 });
    const status = res ? res.status() : 0;
    await acceptEuCookiesIfPresent(page);
    if (await detectCaptcha(page, status)) {
      return { asin, status, title: '', byline: '', details: '', is_bot: true, unavailable: false, sponsored: false };
    }
    if (status !== 200) {
      return {
        asin,
        status,
        title: '',
        byline: '',
        details: '',
        is_bot: status === 429 || status === 503,
        unavailable: status === 404,
        sponsored: false,
      };
    }
    await page.waitForSelector('#productTitle, #title', { timeout: 6000 }).catch(() => {});
    const info = await page.evaluate(() => {
      const clean = s => (s || '').replace(/\s+/g, ' ').trim();
      const titleEl = document.querySelector('#productTitle') || document.querySelector('#title');
      const bylineEl =
        document.querySelector('#bylineInfo') ||
        document.querySelector('#visitStoreDesktopUrl') ||
        document.querySelector('#visitStoreMobileUrl') ||
        document.querySelector('#brandByline_feature_div a');
      const availText = clean(
        (document.querySelector('#availability')?.textContent || '') + ' ' +
        (document.querySelector('#outOfStock')?.textContent || '')
      );
      const detailSelectors = [
        '#productDetails',
        '#detailBullets_feature_div',
        '#prodDetails',
        '#technicalSpecifications_section_1',
        '#productOverview_feature_div',
        '#feature-bullets',
      ];
      const details = clean(detailSelectors.map(sel => document.querySelector(sel)?.textContent || '').join(' ')).slice(0, 3500);
      const dogPage =
        Boolean(document.querySelector('img[alt*="Hunde von Amazon"], img[alt*="Dogs of Amazon"]')) ||
        /Seite wurde nicht gefunden|Page Not Found|Looking for something\?/i.test(document.title || '');
      const hasBuyOption = Boolean(
        document.querySelector('#add-to-cart-button, #buy-now-button, #buybox-see-all-buying-choices, [data-action="show-all-offers-display"]')
      );
      const unavailableMatch = /derzeit nicht verfügbar|aktuell nicht verfügbar|nicht auf lager|nicht mehr verfügbar|currently unavailable/i.test(availText);
      const productTitle = dogPage ? '' : clean(titleEl?.textContent || '');
      const emptyNonDogInterstitial = !dogPage && !productTitle;
      return {
        title: productTitle,
        byline: clean(bylineEl?.textContent || ''),
        details,
        availabilityText: availText,
        dogPage,
        isBotInterstitial: emptyNonDogInterstitial,
        unavailable: dogPage || (Boolean(productTitle) && unavailableMatch && !hasBuyOption),
      };
    });
    return {
      asin,
      status,
      title: info.title,
      byline: info.byline,
      details: `${info.byline} ${info.details}`.trim(),
      availabilityText: info.availabilityText,
      is_bot: Boolean(info.isBotInterstitial),
      unavailable: info.unavailable,
      sponsored: false,
      source: 'playwright-google-chrome-de',
    };
  } catch (err) {
    return {
      asin,
      status: 0,
      title: '',
      byline: '',
      details: String(err?.message || err).slice(0, 120),
      is_bot: false,
      unavailable: false,
      sponsored: false,
      source: 'playwright-error',
    };
  }
}

async function main() {
  const { chromium } = resolvePlaywright();
  const executablePath = resolveChromeExecutable();
  const browser = await chromium.launch({
    headless: true,
    ...(executablePath ? { executablePath } : {}),
    args: ['--no-sandbox', '--disable-blink-features=AutomationControlled'],
  });
  const chromeVer = browser.version() || '131.0.0.0';
  const context = await browser.newContext({
    locale: 'de-DE',
    timezoneId: 'Europe/Berlin',
    viewport: { width: 1366, height: 900 },
    userAgent: `Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/${chromeVer} Safari/537.36`,
  });
  const page = await context.newPage();

  const rl = readline.createInterface({ input: process.stdin, terminal: false });
  try {
    for await (const line of rl) {
      if (!line.trim()) continue;
      let msg;
      try {
        msg = JSON.parse(line);
      } catch {
        process.stdout.write(JSON.stringify({ error: 'invalid_json' }) + '\n');
        continue;
      }
      if (msg.cmd === 'quit') break;
      if (msg.cmd === 'search_amz') {
        const out = await searchAmazonDe(page, msg.query || '');
        process.stdout.write(JSON.stringify(out) + '\n');
      } else if (msg.cmd === 'search_serp') {
        const asins = await searchSerpDe(page, msg.query || '');
        process.stdout.write(JSON.stringify({ asins }) + '\n');
      } else if (msg.cmd === 'fetch_dp') {
        const out = await fetchAmazonDeDp(page, msg.asin || '');
        process.stdout.write(JSON.stringify(out) + '\n');
      } else {
        process.stdout.write(JSON.stringify({ error: 'unknown_cmd' }) + '\n');
      }
    }
  } finally {
    await context.close().catch(() => {});
    await browser.close().catch(() => {});
  }
}

main().catch(err => {
  process.stderr.write(String(err?.stack || err) + '\n');
  process.exit(1);
});
