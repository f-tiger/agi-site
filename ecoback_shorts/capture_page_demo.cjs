#!/usr/bin/env node
/**
 * Universal 9:16 mobile live-UI recorder for EcoBack landing pages (Scene 3 of YouTube Shorts).
 *
 * Launches a local static HTTP server over `sites/getecoback/site` (with live HTTP fallback),
 * aborts external analytics/tracker calls (`?__probe=1`), injects a visible highlight cursor,
 * interacts with any on-page calculator inputs/presets, and smoothly scrolls through verified
 * Schnell-Check comparison cards or technical specification tables.
 */
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');

function resolvePlaywright() {
  const candidates = [
    path.resolve(__dirname, '../tools/revenue-studio/node_modules/playwright'),
    'playwright',
  ];
  for (const mod of candidates) {
    try {
      return require(mod);
    } catch {
      // try next
    }
  }
  throw new Error('Playwright module not found. Run npm ci --prefix tools/revenue-studio.');
}

function parseArgs(argv) {
  const out = {
    route: '/waeschetrockner-oder-luftentfeuchter.html',
    outDir: '/tmp/ecoback-ui-demo',
    durationSec: 13.5,
  };
  for (const arg of argv.slice(2)) {
    if (arg.startsWith('--route=')) out.route = arg.slice('--route='.length).trim() || out.route;
    else if (arg.startsWith('--out=')) out.outDir = arg.slice('--out='.length).trim() || out.outDir;
    else if (arg.startsWith('--duration=')) {
      const v = Number(arg.slice('--duration='.length));
      if (Number.isFinite(v) && v >= 6 && v <= 30) out.durationSec = v;
    }
  }
  if (!out.route.startsWith('/')) out.route = '/' + out.route;
  return out;
}

(async () => {
  const { chromium } = resolvePlaywright();
  const args = parseArgs(process.argv);
  const siteRoot = path.resolve(__dirname, '../sites/getecoback/site');
  fs.mkdirSync(args.outDir, { recursive: true });

  const server = http.createServer((req, res) => {
    let urlPath = new URL(req.url, 'http://127.0.0.1').pathname;
    if (urlPath === '/') urlPath = '/index.html';
    let filePath = path.join(siteRoot, urlPath);
    if (!fs.existsSync(filePath) && !path.extname(filePath) && fs.existsSync(filePath + '.html')) {
      filePath = filePath + '.html';
    } else if (fs.existsSync(filePath) && fs.statSync(filePath).isDirectory()) {
      filePath = path.join(filePath, 'index.html');
    }
    if (!filePath.startsWith(siteRoot + path.sep) && filePath !== siteRoot) {
      res.writeHead(403).end();
      return;
    }
    try {
      const ext = path.extname(filePath).toLowerCase();
      const mime = {
        '.html': 'text/html; charset=utf-8',
        '.js': 'application/javascript; charset=utf-8',
        '.mjs': 'application/javascript; charset=utf-8',
        '.css': 'text/css; charset=utf-8',
        '.svg': 'image/svg+xml',
        '.json': 'application/json; charset=utf-8',
        '.png': 'image/png',
        '.webp': 'image/webp',
        '.jpg': 'image/jpeg',
      }[ext] || 'application/octet-stream';
      res.writeHead(200, { 'content-type': mime });
      res.end(fs.readFileSync(filePath));
    } catch {
      if (!res.headersSent) res.writeHead(404);
      res.end('Not found');
    }
  });

  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  const base = `http://127.0.0.1:${server.address().port}`;

  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  try {
    const width = 540;
    const height = 860;
    const context = await browser.newContext({
      viewport: { width, height },
      deviceScaleFactor: 1,
      recordVideo: { dir: args.outDir, size: { width, height } },
    });
    const page = await context.newPage();
    const recordingStartedMs = Date.now();

    await page.route('**/*', (route) => {
      const u = route.request().url();
      if (u.startsWith(base) && !u.includes('/api/') && !u.includes('analytics-assets')) {
        return route.continue();
      }
      return route.abort();
    });

    const targetLocalUrl = `${base}${args.route}?__probe=1`;
    await page.goto(targetLocalUrl, { waitUntil: 'domcontentloaded', timeout: 15000 });

    await page.addStyleTag({
      content: `
        ::-webkit-scrollbar { width: 0 !important; height: 0 !important; }
        .demo-cursor {
          position: fixed;
          width: 26px;
          height: 26px;
          border: 3px solid #0284c7;
          background: rgba(2, 132, 199, 0.25);
          box-shadow: 0 0 0 5px rgba(2, 132, 199, 0.14);
          border-radius: 50%;
          z-index: 2147483647;
          pointer-events: none;
          left: -50px;
          top: -50px;
          transition: transform 0.14s ease;
        }
        .demo-cursor.is-clicking {
          transform: scale(0.78);
          background: rgba(16, 185, 129, 0.42);
          border-color: #059669;
        }
      `,
    });

    await page.evaluate(() => {
      const c = document.createElement('div');
      c.className = 'demo-cursor';
      c.id = '__ecoDemoCursor';
      document.body.appendChild(c);
      window.addEventListener('mousemove', (e) => {
        c.style.left = `${e.clientX - 13}px`;
        c.style.top = `${e.clientY - 13}px`;
      });
    });

    const zeroMs = Date.now();
    const offsetSec = Math.max(0, (zeroMs - recordingStartedMs) / 1000);
    const waitUntilSec = async (sec) => {
      const remain = zeroMs + sec * 1000 - Date.now();
      if (remain > 0) await page.waitForTimeout(remain);
    };

    const pulseClickVisual = async () => {
      await page.evaluate(() => {
        const el = document.getElementById('__ecoDemoCursor');
        if (el) {
          el.classList.add('is-clicking');
          setTimeout(() => el.classList.remove('is-clicking'), 240);
        }
      });
    };

    const smoothScrollSelector = async (selectors, block = 'start') => {
      for (const sel of selectors) {
        const loc = page.locator(sel).first();
        if ((await loc.count()) > 0 && (await loc.isVisible().catch(() => false))) {
          await loc.evaluate((el, b) => el.scrollIntoView({ behavior: 'smooth', block: b }), block);
          await page.waitForTimeout(650);
          return loc;
        }
      }
      return null;
    };

    const moveCursorToLocator = async (loc) => {
      if (!loc) return false;
      const box = await loc.boundingBox().catch(() => null);
      if (!box) return false;
      const tx = Math.max(30, Math.min(width - 30, box.x + box.width * 0.48));
      const ty = Math.max(40, Math.min(height - 40, box.y + Math.min(44, box.height * 0.5)));
      await page.mouse.move(tx, ty, { steps: 16 });
      return true;
    };

    const dur = args.durationSec;
    const t1 = dur * 0.20;
    const t2 = dur * 0.52;
    const t3 = dur * 0.80;

    // Phase A (0 -> t1): Hero headline & opening move
    const h1Text = (await page.locator('h1').first().textContent().catch(() => '')) || '';
    await page.mouse.move(width * 0.52, 180, { steps: 12 });
    await waitUntilSec(t1);

    // Phase B (t1 -> t2): Interactive calculator / presets / range or number input
    let interactedCalculator = false;
    const calcLoc = await smoothScrollSelector(
      [
        '[data-example]',
        'input[type="range"]',
        'input[type="number"]',
        'input[inputmode="decimal"]',
        'form input',
        'table',
      ],
      'center'
    );
    if (calcLoc) {
      await moveCursorToLocator(calcLoc);
      const tagInfo = await calcLoc
        .evaluate((el) => ({
          tag: el.tagName.toLowerCase(),
          type: (el.getAttribute('type') || '').toLowerCase(),
          hasExample: el.hasAttribute('data-example'),
        }))
        .catch(() => ({ tag: '', type: '', hasExample: false }));

      if (tagInfo.hasExample || tagInfo.tag === 'button') {
        await pulseClickVisual();
        await calcLoc.click().catch(() => {});
        interactedCalculator = true;
      } else if (tagInfo.type === 'range') {
        await pulseClickVisual();
        await calcLoc
          .evaluate((el) => {
            const min = Number(el.min) || 0;
            const max = Number(el.max) || 100;
            el.value = String(Math.round(min + (max - min) * 0.68));
            el.dispatchEvent(new Event('input', { bubbles: true }));
            el.dispatchEvent(new Event('change', { bubbles: true }));
          })
          .catch(() => {});
        interactedCalculator = true;
      } else if (tagInfo.tag === 'input') {
        await pulseClickVisual();
        await calcLoc.focus().catch(() => {});
        interactedCalculator = true;
      }
    } else {
      await page.evaluate(() => window.scrollBy({ top: 380, behavior: 'smooth' }));
      await page.waitForTimeout(650);
      await page.mouse.move(width * 0.58, height * 0.46, { steps: 14 });
    }
    await waitUntilSec(t2);

    // Phase C (t2 -> t3): Scroll to Schnell-Check verified product comparison cards or spec table
    let foundSchnellCheck = false;
    const cardLoc = await smoothScrollSelector(
      ['.schnellcheck-card', '.schnellcheck', 'table', 'dl', 'h2:nth-of-type(2)'],
      'center'
    );
    if (cardLoc) {
      foundSchnellCheck = true;
      await moveCursorToLocator(cardLoc);
      await page.waitForTimeout(700);
      const secondCard = page.locator('.schnellcheck-card').nth(1);
      if ((await secondCard.count()) > 0) {
        await secondCard.evaluate((el) => el.scrollIntoView({ behavior: 'smooth', block: 'center' })).catch(() => {});
        await page.waitForTimeout(550);
        await moveCursorToLocator(secondCard);
      }
    } else {
      await page.evaluate(() => window.scrollBy({ top: 420, behavior: 'smooth' }));
      await page.waitForTimeout(650);
      await page.mouse.move(width * 0.44, height * 0.54, { steps: 14 });
    }
    await waitUntilSec(t3);

    // Phase D (t3 -> dur + 0.6s): Highlight final comparison or primary table row cleanly
    await page.evaluate(() => window.scrollBy({ top: 240, behavior: 'smooth' }));
    await page.mouse.move(width * 0.5, height * 0.48, { steps: 12 });
    await waitUntilSec(dur + 0.6);

    const video = page.video();
    await context.close();
    const rawWebmPath = await video.path();

    const metaOut = {
      videoPath: rawWebmPath,
      offsetSec: Number(offsetSec.toFixed(3)),
      durationSec: dur,
      width,
      height,
      route: args.route,
      h1: h1Text.trim().slice(0, 140),
      interactedCalculator,
      foundSchnellCheck,
    };
    fs.writeFileSync(path.join(args.outDir, 'ui_capture.json'), JSON.stringify(metaOut, null, 2));
    console.log(JSON.stringify({ ok: true, ...metaOut }));
  } finally {
    await browser.close();
    server.close();
  }
})().catch((err) => {
  console.error('capture_page_demo failed:', err);
  process.exit(1);
});
