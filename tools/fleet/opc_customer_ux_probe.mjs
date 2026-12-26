#!/usr/bin/env node
/**
 * Multi-Viewport Customer UX & Visual Inspector (Web + Mobile Web + App WebView 360px)
 *
 * Uses headless Chromium (Playwright) to audit customer-facing pages the way real
 * buyers see them on:
 *   - desktop_web    (1440x900)
 *   - mobile_web     (375x812, touch, DPR 2)
 *   - app_webview_360 (360x740, touch, DPR 2 — simulates narrow in-app WebViews)
 *
 * Zero GA4 self-pollution: live URLs always append ?ci_audit=1 and verify that
 * ZERO Google Analytics requests escape while navigator.webdriver === true.
 */

import http from 'node:http';
import { createReadStream, existsSync, mkdirSync, statSync, writeFileSync } from 'node:fs';
import { extname, join, resolve } from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);

function loadPlaywright() {
  const candidates = [
    process.env.PLAYWRIGHT_MODULE_PATH || '',
    resolve(process.cwd(), 'tools/revenue-studio/node_modules/playwright'),
    'playwright',
    'playwright-core',
    '/tmp/pw-runner/node_modules/playwright',
    '/home/antigravity/f-tiger/siteready-ai/node_modules/playwright',
    '/home/antigravity/f-tiger/agi-site/node_modules/playwright',
    '/home/antigravity/f-tiger/agi-site/sites/baipiaoji/node_modules/playwright',
  ].filter(Boolean);
  for (const candidate of candidates) {
    try {
      const mod = require(candidate);
      if (mod?.chromium) return mod;
    } catch {}
  }
  throw new Error('Playwright not found in node_modules search paths');
}

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.htm': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.cjs': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.ico': 'image/x-icon',
  '.xml': 'application/xml; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8',
  '.woff2': 'font/woff2',
};

function startStaticServer(rootDir) {
  const absRoot = resolve(rootDir);
  return new Promise((resolvePromise, rejectPromise) => {
    const server = http.createServer((req, res) => {
      try {
        const u = new URL(req.url || '/', 'http://127.0.0.1');
        let pathname = decodeURIComponent(u.pathname);
        if (pathname.endsWith('/')) pathname += 'index.html';
        let filePath = resolve(absRoot, '.' + pathname);
        if (!filePath.startsWith(absRoot)) {
          res.writeHead(403);
          res.end('Forbidden');
          return;
        }
        if (!existsSync(filePath) || statSync(filePath).isDirectory()) {
          if (existsSync(filePath + '.html')) {
            filePath = filePath + '.html';
          } else if (existsSync(join(filePath, 'index.html'))) {
            filePath = join(filePath, 'index.html');
          } else {
            res.writeHead(404);
            res.end('Not found');
            return;
          }
        }
        const ext = extname(filePath).toLowerCase();
        res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
        createReadStream(filePath).pipe(res);
      } catch (err) {
        res.writeHead(500);
        res.end(String(err));
      }
    });
    server.on('error', rejectPromise);
    server.listen(0, '127.0.0.1', () => {
      const addr = server.address();
      resolvePromise({ server, baseUrl: `http://127.0.0.1:${addr.port}` });
    });
  });
}

const VIEWPORTS = [
  {
    name: 'desktop_web',
    width: 1440,
    height: 900,
    deviceScaleFactor: 1,
    isMobile: false,
    hasTouch: false,
    userAgent:
      'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
  },
  {
    name: 'mobile_web',
    width: 375,
    height: 812,
    deviceScaleFactor: 2,
    isMobile: true,
    hasTouch: true,
    userAgent:
      'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1',
  },
  {
    name: 'app_webview_360',
    width: 360,
    height: 740,
    deviceScaleFactor: 2,
    isMobile: true,
    hasTouch: true,
    userAgent:
      'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/131.0.0.0 Mobile Safari/537.36 MicroMessenger/8.0.50',
  },
];

async function inspectViewport(browser, target, vp, screenshotDir) {
  const liveProbe = Boolean(target.isLive);
  const context = await browser.newContext({
    viewport: { width: vp.width, height: vp.height },
    deviceScaleFactor: vp.deviceScaleFactor,
    isMobile: vp.isMobile,
    hasTouch: vp.hasTouch,
    userAgent: liveProbe
      ? `FleetAnalyticsProbe/1.0 (fleet-customer-ux-audit/${vp.name}; +https://github.com/f-tiger/agi-site)`
      : vp.userAgent,
    ...(liveProbe ? { extraHTTPHeaders: { 'X-Agi-Probe': '1', 'X-Probe': '1', DNT: '1' } } : {}),
  });
  const page = await context.newPage();
  const consoleErrors = [];
  const pageErrors = [];
  const ga4Requests = [];

  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text().slice(0, 240));
  });
  page.on('pageerror', (err) => {
    pageErrors.push(String(err?.message || err).slice(0, 240));
  });
  page.on('request', (req) => {
    const u = req.url();
    if (/(?:google-analytics\.com|googletagmanager\.com\/gtag|analytics\.google\.com|doubleclick\.net\/g\/collect)/i.test(u)) {
      ga4Requests.push(u.slice(0, 200));
    }
  });

  const targetUrl = new URL(target.url);
  if (target.isLive) {
    targetUrl.searchParams.set('ci_audit', '1');
  } else if (target.localDir && target.site) {
    // Intercept absolute same-origin asset URLs (e.g. https://baipiaoji.com/site-shell.css?v=...)
    // and serve them from localDir so uncommitted CSS/JS edits are audited accurately.
    const siteHost = target.site.replace(/^www\./i, '').toLowerCase();
    const absRoot = resolve(target.localDir);
    await page.route('**/*', async (route) => {
      try {
        const reqUrl = new URL(route.request().url());
        const reqHost = reqUrl.hostname.replace(/^www\./i, '').toLowerCase();
        if (reqHost === siteHost || reqHost === 'www.' + siteHost) {
          let p = decodeURIComponent(reqUrl.pathname);
          if (p.endsWith('/')) p += 'index.html';
          let fp = resolve(absRoot, '.' + p);
          if (!existsSync(fp) || statSync(fp).isDirectory()) {
            if (existsSync(fp + '.html')) fp = fp + '.html';
          }
          if (fp.startsWith(absRoot) && existsSync(fp) && !statSync(fp).isDirectory()) {
            const { readFileSync } = await import('node:fs');
            const ext = extname(fp).toLowerCase();
            await route.fulfill({
              status: 200,
              contentType: MIME[ext] || 'application/octet-stream',
              body: readFileSync(fp),
            });
            return;
          }
        }
      } catch {}
      await route.continue();
    });
  }

  let httpStatus = 0;
  let loadError = null;
  try {
    const resp = await page.goto(targetUrl.toString(), { waitUntil: 'domcontentloaded', timeout: 25000 });
    httpStatus = resp ? resp.status() : 0;
    await page.waitForTimeout(450);
  } catch (err) {
    loadError = String(err?.message || err).slice(0, 240);
  }

  let metrics = null;
  if (!loadError) {
    metrics = await page.evaluate(
      ({ vpName, checkoutHost, forbiddenHeaderHosts, isSubmitRoute }) => {
        const vw = window.innerWidth;
        const vh = window.innerHeight;
        const docEl = document.documentElement;
        const body = document.body;
        const overflowPx = Math.max(0, Math.round(docEl.scrollWidth - vw));
        const pageHeightPx = Math.round(Math.max(body ? body.scrollHeight : 0, docEl.scrollHeight));

        const isVisible = (el) => {
          if (!el) return false;
          const style = getComputedStyle(el);
          if (style.display === 'none' || style.visibility === 'hidden' || parseFloat(style.opacity) === 0) return false;
          const r = el.getBoundingClientRect();
          return r.width > 1 && r.height > 1;
        };

        const insideClosedDetails = (el) => {
          let cur = el.parentElement;
          while (cur) {
            if (cur.tagName === 'DETAILS' && !cur.open && el.tagName !== 'SUMMARY') return true;
            cur = cur.parentElement;
          }
          return false;
        };

        // 1. Top navigation bar metrics & checkout leak check (avoid mistaking hero <header> for top nav)
        const navHeader =
          document.querySelector('header.bpj-site-header, header.site-header, nav.eb-nav, header.topbar, nav.topbar, nav.site-nav, .site-nav, header:not(.hero):not(.wh-hero):not([class*="hero"])') ||
          document.querySelector('header');
        const headerRect = navHeader && isVisible(navHeader) ? navHeader.getBoundingClientRect() : null;
        const headerHeightPx = headerRect ? Math.round(headerRect.height) : 0;
        const headerLinks = navHeader
          ? [...navHeader.querySelectorAll('a[href]')].filter((a) => isVisible(a) && !insideClosedDetails(a))
          : [];
        const headerExternalLeaks = [];
        if (checkoutHost && forbiddenHeaderHosts?.length) {
          const currentHost = location.hostname.replace(/^www\./i, '').toLowerCase();
          for (const a of headerLinks) {
            const href = a.getAttribute('href') || '';
            try {
              const u = new URL(href, location.href);
              const host = u.hostname.replace(/^www\./i, '').toLowerCase();
              if (host !== currentHost && forbiddenHeaderHosts.some((f) => host === f || host.endsWith('.' + f))) {
                headerExternalLeaks.push({ text: (a.textContent || '').trim().slice(0, 50), href: u.href });
              }
            } catch {}
          }
        }

        // 2. Overflowing elements diagnostic (top 5 culprits)
        const overflowCulprits = [];
        if (overflowPx > 2) {
          for (const el of document.querySelectorAll('body *')) {
            if (!isVisible(el) || insideClosedDetails(el)) continue;
            const r = el.getBoundingClientRect();
            if (r.right > vw + 3 && r.width < vw * 3) {
              // Skip if an ancestor has overflow-x auto/scroll
              let scrollable = false;
              let p = el.parentElement;
              while (p && p !== body) {
                const ox = getComputedStyle(p).overflowX;
                if (ox === 'auto' || ox === 'scroll' || ox === 'hidden') {
                  scrollable = true;
                  break;
                }
                p = p.parentElement;
              }
              if (!scrollable) {
                overflowCulprits.push({
                  tag: el.tagName.toLowerCase(),
                  id: el.id || '',
                  cls: String(el.className || '').slice(0, 60),
                  right: Math.round(r.right),
                  width: Math.round(r.width),
                });
                if (overflowCulprits.length >= 5) break;
              }
            }
          }
        }

        // 3. iOS auto-zoom inputs (<16px font-size on visible text/url/search/email inputs)
        const iosZoomInputs = [];
        const skipInputTypes = new Set(['hidden', 'checkbox', 'radio', 'range', 'submit', 'button', 'reset', 'file', 'color']);
        for (const inp of document.querySelectorAll('input, textarea, select')) {
          if (inp.tagName === 'INPUT' && skipInputTypes.has((inp.type || 'text').toLowerCase())) continue;
          if (!isVisible(inp) || insideClosedDetails(inp)) continue;
          const fs = parseFloat(getComputedStyle(inp).fontSize || '16');
          if (fs < 15.5) {
            iosZoomInputs.push({
              tag: inp.tagName.toLowerCase(),
              id: inp.id || '',
              name: inp.getAttribute('name') || '',
              fontSize: Number(fs.toFixed(1)),
            });
          }
        }

        // 4. Undersized tap targets (<42px height on primary interactive buttons/CTAs on mobile/app-webview)
        const undersizedTargets = [];
        if (vpName !== 'desktop_web') {
          const interactive = document.querySelectorAll(
            'button, [role="button"], input[type="submit"], a[class*="btn"], a[class*="cta"], a[class*="primary"], a[data-amz-slot], a[data-fast-track-checkout], summary'
          );
          for (const el of interactive) {
            if (!isVisible(el) || insideClosedDetails(el)) continue;
            const r = el.getBoundingClientRect();
            if (r.height < 42) {
              undersizedTargets.push({
                tag: el.tagName.toLowerCase(),
                cls: String(el.className || '').slice(0, 60),
                text: (el.textContent || '').trim().slice(0, 40),
                height: Math.round(r.height),
              });
            }
          }
        }

        // 5. CTA color semantics (saturated solid button-like elements: monetization vs internal)
        const parseRgb = (str) => {
          const m = String(str || '').match(/rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?/);
          if (!m) return null;
          return { r: +m[1], g: +m[2], b: +m[3], a: m[4] !== undefined ? +m[4] : 1 };
        };
        const isSaturatedSolid = (bg) => {
          const c = parseRgb(bg);
          if (!c || c.a < 0.7) return false;
          const max = Math.max(c.r, c.g, c.b);
          const min = Math.min(c.r, c.g, c.b);
          const sat = max === 0 ? 0 : (max - min) / max;
          return sat > 0.35 && max > 80;
        };
        let monetizedSolidButtons = 0;
        let internalSolidButtons = 0;
        const solidBgCounts = {};
        for (const el of document.querySelectorAll('a[href], button')) {
          if (!isVisible(el) || insideClosedDetails(el)) continue;
          const r = el.getBoundingClientRect();
          if (r.height < 32 || r.width < 70) continue;
          const bg = getComputedStyle(el).backgroundColor;
          if (!isSaturatedSolid(bg)) continue;
          const href = (el.getAttribute('href') || '').toLowerCase();
          const isMoney =
            href.includes('amazon.') ||
            href.includes('creem.io') ||
            href.includes('/advertise') ||
            href.includes('/pricing') ||
            href.includes('/unlock') ||
            href.includes('/eu-battery') ||
            el.hasAttribute('data-amz-slot') ||
            el.hasAttribute('data-fast-track-checkout') ||
            el.hasAttribute('data-siteready-cta') ||
            el.closest('form[action*="siteready"]') !== null ||
            el.closest('form[data-siteready-cta]') !== null ||
            (el.tagName === 'BUTTON' && el.type === 'submit');
          if (isMoney) monetizedSolidButtons++;
          else internalSolidButtons++;
          solidBgCounts[bg] = (solidBgCounts[bg] || 0) + 1;
        }

        // 6. Desktop multi-column grid orphan gaps (last row <50% filled)
        const gridOrphanGaps = [];
        if (vpName === 'desktop_web') {
          for (const el of document.querySelectorAll('section, div, nav, ul')) {
            if (!isVisible(el) || insideClosedDetails(el)) continue;
            const st = getComputedStyle(el);
            if (st.display !== 'grid') continue;
            const cols = st.gridTemplateColumns.trim().split(/\s+/).filter(Boolean).length;
            if (cols < 3) continue;
            const children = [...el.children].filter((c) => isVisible(c));
            if (children.length <= cols) continue;
            const rem = children.length % cols;
            if (rem > 0 && rem / cols < 0.5) {
              gridOrphanGaps.push({
                id: el.id || '',
                cls: String(el.className || '').slice(0, 60),
                cols,
                items: children.length,
                lastRowItems: rem,
              });
            }
          }
        }

        // 7. Giant empty media boxes (tall blank vertical boxes like 9:16 video placeholders)
        const giantEmptyBoxes = [];
        for (const el of document.querySelectorAll('div, section, article, figure')) {
          if (!isVisible(el) || insideClosedDetails(el)) continue;
          const r = el.getBoundingClientRect();
          if (r.height < 360 || r.width < 160 || r.width > vw * 0.96) continue;
          if (r.height / r.width < 1.25) continue;
          const hasRichMedia = el.querySelector('img[src], video, iframe, canvas, table, form');
          const textLen = (el.textContent || '').trim().length;
          if (!hasRichMedia && textLen < 90 && el.children.length <= 4) {
            giantEmptyBoxes.push({
              cls: String(el.className || '').slice(0, 60),
              width: Math.round(r.width),
              height: Math.round(r.height),
              textLen,
            });
          }
        }

        // 8. Mobile overflowing wide tables & tiny scaled SVGs
        const overflowingTables = [];
        const tinyScaledSvgs = [];
        if (vpName !== 'desktop_web') {
          for (const tbl of document.querySelectorAll('table')) {
            if (!isVisible(tbl) || insideClosedDetails(tbl)) continue;
            const r = tbl.getBoundingClientRect();
            const parentScroll = tbl.parentElement && ['auto', 'scroll'].includes(getComputedStyle(tbl.parentElement).overflowX);
            if (r.width > vw + 4 && !parentScroll) {
              overflowingTables.push({
                id: tbl.id || '',
                cls: String(tbl.className || '').slice(0, 50),
                width: Math.round(r.width),
              });
            }
          }
          for (const svg of document.querySelectorAll('svg[viewBox]')) {
            if (!isVisible(svg) || insideClosedDetails(svg)) continue;
            const parts = (svg.getAttribute('viewBox') || '').trim().split(/[\s,]+/).map(Number);
            if (parts.length !== 4 || !(parts[2] > 420)) continue;
            const r = svg.getBoundingClientRect();
            const scale = r.width / parts[2];
            const hasText = svg.querySelectorAll('text').length >= 4;
            if (hasText && scale < 0.45) {
              tinyScaledSvgs.push({
                viewBoxW: parts[2],
                renderedW: Math.round(r.width),
                scale: Number(scale.toFixed(2)),
              });
            }
          }
        }

        // 9. Visible links outside <details>, SEO metadata & broken images
        const visibleLinksOutsideDetails = [...document.querySelectorAll('a[href]')].filter(
          (a) => isVisible(a) && !insideClosedDetails(a)
        ).length;
        const detailsCount = document.querySelectorAll('details').length;
        const h1Count = document.querySelectorAll('h1').length;
        const title = (document.title || '').trim();
        const metaDesc = document.querySelector('meta[name="description"]')?.getAttribute('content') || '';
        const canonical = document.querySelector('link[rel="canonical"]')?.getAttribute('href') || '';
        const robots = document.querySelector('meta[name="robots"]')?.getAttribute('content') || '';
        const brokenImages = [...document.querySelectorAll('img')].filter(
          (img) => isVisible(img) && img.complete && img.naturalWidth === 0
        ).length;
        const firstScreenHeightRatio = Number((pageHeightPx / Math.max(1, vh)).toFixed(1));

        return {
          viewport: { vw, vh },
          overflowPx,
          overflowCulprits,
          pageHeightPx,
          firstScreenHeightRatio,
          headerHeightPx,
          headerLinkCount: headerLinks.length,
          headerExternalLeaks,
          iosZoomInputs,
          undersizedTargetsCount: undersizedTargets.length,
          undersizedTargetsSample: undersizedTargets.slice(0, 6),
          monetizedSolidButtons,
          internalSolidButtons,
          gridOrphanGaps: gridOrphanGaps.slice(0, 5),
          giantEmptyBoxes: giantEmptyBoxes.slice(0, 4),
          overflowingTables: overflowingTables.slice(0, 4),
          tinyScaledSvgs: tinyScaledSvgs.slice(0, 4),
          visibleLinksOutsideDetails,
          detailsCount,
          h1Count,
          hasTitle: Boolean(title),
          hasMetaDesc: Boolean(metaDesc.trim()),
          hasCanonical: Boolean(canonical.trim()),
          robots,
          submitNoindexOk: !isSubmitRoute || /noindex/i.test(robots),
          brokenImages,
        };
      },
      {
        vpName: vp.name,
        checkoutHost: Boolean(target.checkoutHost),
        forbiddenHeaderHosts: target.forbiddenHeaderHosts || [],
        isSubmitRoute: Boolean(target.isSubmitRoute),
      }
    );
  }

  let screenshotPath = null;
  if (screenshotDir && !loadError) {
    mkdirSync(screenshotDir, { recursive: true });
    const safeName = `${target.site}_${target.pageId}_${vp.name}.png`.replace(/[^a-z0-9._-]+/gi, '_');
    screenshotPath = join(screenshotDir, safeName);
    await page.screenshot({ path: screenshotPath, fullPage: false });
  }

  await context.close();

  // Compute structured P0/P1 findings for this (site, page, viewport)
  const issues = [];
  const addIssue = (severity, code, summary, detail = null) => {
    issues.push({
      severity,
      code,
      site: target.site,
      pageId: target.pageId,
      viewport: vp.name,
      summary,
      detail,
    });
  };

  if (loadError) {
    addIssue('P0', 'PAGE_LOAD_FAILED', `Failed to load ${target.url}: ${loadError}`);
  } else {
    if (httpStatus >= 400) addIssue('P0', 'HTTP_ERROR', `HTTP ${httpStatus} on ${target.url}`);
    if (ga4Requests.length > 0) {
      addIssue('P0', 'GA4_CI_AUDIT_LEAK', `Emitted ${ga4Requests.length} GA4 requests under webdriver/?ci_audit=1`, ga4Requests.slice(0, 3));
    }
    if (pageErrors.length > 0) {
      addIssue('P0', 'JS_PAGE_ERROR', `Uncaught page error(s): ${pageErrors[0]}`, pageErrors);
    }
    if (metrics.headerExternalLeaks.length > 0) {
      addIssue('P0', 'CHECKOUT_HEADER_LEAK', `Checkout header leaks external navigation links`, metrics.headerExternalLeaks);
    }
    if (!metrics.submitNoindexOk) {
      addIssue('P0', 'SUBMIT_INDEXABLE_SPAM_TRAP', `/submit route is missing meta robots noindex`);
    }
    if (vp.name !== 'desktop_web' && metrics.overflowPx > 2) {
      addIssue('P0', 'MOBILE_HORIZONTAL_OVERFLOW', `Horizontal overflow of ${metrics.overflowPx}px at ${vp.width}px width`, metrics.overflowCulprits);
    }
    if (vp.name !== 'desktop_web' && metrics.iosZoomInputs.length > 0) {
      addIssue('P1', 'IOS_AUTO_ZOOM_INPUT', `${metrics.iosZoomInputs.length} visible input(s) have font-size < 16px on ${vp.name}`, metrics.iosZoomInputs);
    }
    if (vp.name === 'desktop_web' && metrics.headerHeightPx > 96) {
      addIssue('P1', 'HEADER_WRAPPING_BLOAT', `Desktop header height is ${metrics.headerHeightPx}px (>96px threshold)`);
    }
    if (vp.name !== 'desktop_web' && metrics.overflowingTables.length > 0) {
      addIssue('P1', 'MOBILE_WIDE_TABLE_OVERFLOW', `${metrics.overflowingTables.length} wide table(s) overflow on ${vp.name}`, metrics.overflowingTables);
    }
    if (vp.name !== 'desktop_web' && metrics.tinyScaledSvgs.length > 0) {
      addIssue('P1', 'MOBILE_UNREADABLE_SVG', `${metrics.tinyScaledSvgs.length} text-bearing SVG(s) shrunk <0.45x on ${vp.name}`, metrics.tinyScaledSvgs);
    }
    if (metrics.giantEmptyBoxes.length > 0) {
      addIssue('P1', 'GIANT_EMPTY_MEDIA_BOX', `${metrics.giantEmptyBoxes.length} giant blank vertical box(es) detected`, metrics.giantEmptyBoxes);
    }
    if (vp.name === 'desktop_web' && metrics.gridOrphanGaps.length > 0 && target.checkGridGaps !== false) {
      addIssue('P2', 'GRID_ORPHAN_GAP', `${metrics.gridOrphanGaps.length} multi-column grid(s) leave >=50% empty tail row`, metrics.gridOrphanGaps);
    }
    if (vp.name !== 'desktop_web' && metrics.undersizedTargetsCount > 0) {
      addIssue('P2', 'UNDERSIZED_TAP_TARGET', `${metrics.undersizedTargetsCount} primary control(s) shorter than 42px on ${vp.name}`, metrics.undersizedTargetsSample);
    }
    if (target.checkCtaDilution && metrics.internalSolidButtons >= 10 && metrics.internalSolidButtons > metrics.monetizedSolidButtons) {
      addIssue('P1', 'CTA_COLOR_DILUTION', `Internal saturated buttons (${metrics.internalSolidButtons}) outnumber monetization buttons (${metrics.monetizedSolidButtons})`);
    }
    if (metrics.brokenImages > 0) {
      addIssue('P1', 'BROKEN_IMAGES', `${metrics.brokenImages} visible broken image(s)`);
    }
    if (!metrics.hasTitle || !metrics.hasCanonical || metrics.h1Count < 1) {
      addIssue('P1', 'SEO_META_GAP', `Missing core SEO tags (title=${metrics.hasTitle}, canonical=${metrics.hasCanonical}, h1=${metrics.h1Count})`);
    }
  }

  return {
    site: target.site,
    pageId: target.pageId,
    url: target.url,
    viewport: vp.name,
    httpStatus,
    loadError,
    ga4RequestsCount: ga4Requests.length,
    consoleErrorsCount: consoleErrors.length,
    pageErrorsCount: pageErrors.length,
    metrics,
    screenshotPath,
    issues,
  };
}

async function main() {
  const args = process.argv.slice(2);
  let configPath = '';
  let outPath = '';
  let screenshotDir = '';
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--config') configPath = args[++i];
    else if (args[i] === '--out') outPath = args[++i];
    else if (args[i] === '--screenshots') screenshotDir = args[++i];
  }
  if (!configPath) {
    console.error('Usage: node opc_customer_ux_probe.mjs --config <targets.json> [--out <result.json>] [--screenshots <dir>]');
    process.exit(2);
  }
  const { readFileSync } = await import('node:fs');
  const cfg = JSON.parse(readFileSync(configPath, 'utf8'));
  const pw = loadPlaywright();

  const servers = [];
  const serverBaseByDir = new Map();
  const resolvedTargets = [];

  for (const t of cfg.targets || []) {
    if (t.localDir) {
      const absDir = resolve(t.localDir);
      if (!serverBaseByDir.has(absDir)) {
        const started = await startStaticServer(absDir);
        servers.push(started.server);
        serverBaseByDir.set(absDir, started.baseUrl);
      }
      const base = serverBaseByDir.get(absDir);
      resolvedTargets.push({ ...t, url: new URL(t.path || '/', base).toString(), isLive: false });
    } else {
      resolvedTargets.push({ ...t, isLive: !/^http:\/\/(127\.0\.0\.1|localhost)/i.test(t.url) });
    }
  }

  const browser = await pw.chromium.launch({
    headless: true,
    ...(process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH
      ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH }
      : {}),
    args: ['--no-sandbox', '--disable-setuid-sandbox'],
  });
  const results = [];
  try {
    for (const target of resolvedTargets) {
      for (const vp of VIEWPORTS) {
        const res = await inspectViewport(browser, target, vp, screenshotDir);
        results.push(res);
      }
    }
  } finally {
    await browser.close();
    for (const s of servers) {
      await new Promise((r) => s.close(r));
    }
  }

  const allIssues = results.flatMap((r) => r.issues);
  const summary = {
    generated_at: new Date().toISOString(),
    viewports_tested: VIEWPORTS.map((v) => `${v.name} (${v.width}x${v.height})`),
    total_checks: results.length,
    counts: {
      p0_critical: allIssues.filter((i) => i.severity === 'P0').length,
      p1_high: allIssues.filter((i) => i.severity === 'P1').length,
      p2_medium: allIssues.filter((i) => i.severity === 'P2').length,
    },
    issues: allIssues,
    results,
  };

  if (outPath) {
    writeFileSync(outPath, JSON.stringify(summary, null, 2) + '\n', 'utf8');
  } else {
    process.stdout.write(JSON.stringify(summary, null, 2) + '\n');
  }
}

main().catch((err) => {
  console.error(err?.stack || String(err));
  process.exit(1);
});
