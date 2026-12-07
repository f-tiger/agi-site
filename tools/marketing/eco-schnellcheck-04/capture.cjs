// Continuous 9:16 mobile real-UI recording of upgraded German Schnell-Check & calculator.
// Zero analytics fired (?__probe=1 and external requests aborted).
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const { chromium } = require('../../../tools/revenue-studio/node_modules/playwright');

const out = process.env.ECO_MEDIA_OUT || '/tmp/eco-schnellcheck-04';
const root = path.resolve(__dirname, '../../../sites/getecoback/site');
fs.mkdirSync(out, { recursive: true });

(async () => {
  const server = http.createServer((req, res) => {
    let urlPath = new URL(req.url, 'http://127.0.0.1').pathname;
    if (urlPath === '/') urlPath = '/index.html';
    const filePath = path.join(root, urlPath);
    if (!filePath.startsWith(root + path.sep)) {
      res.writeHead(403).end();
      return;
    }
    try {
      const ext = path.extname(filePath);
      const mime = {
        '.html': 'text/html; charset=utf-8',
        '.js': 'application/javascript; charset=utf-8',
        '.mjs': 'application/javascript; charset=utf-8',
        '.css': 'text/css; charset=utf-8',
        '.svg': 'image/svg+xml',
        '.json': 'application/json; charset=utf-8',
        '.png': 'image/png',
        '.webp': 'image/webp',
      }[ext] || 'application/octet-stream';
      const buf = fs.readFileSync(filePath);
      res.writeHead(200, { 'content-type': mime });
      res.end(buf);
    } catch {
      if (!res.headersSent) res.writeHead(404);
      res.end();
    }
  });

  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  const base = 'http://127.0.0.1:' + server.address().port;

  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  try {
    const context = await browser.newContext({
      viewport: { width: 510, height: 680 },
      recordVideo: { dir: out, size: { width: 510, height: 680 } },
    });
    const page = await context.newPage();
    const started = Date.now();

    await page.route('**/*', (route) => {
      const u = route.request().url();
      if (u.startsWith(base) && !u.includes('/api/')) return route.continue();
      return route.abort();
    });

    await page.goto(base + '/waeschetrockner-oder-luftentfeuchter.html?__probe=1', {
      waitUntil: 'domcontentloaded',
    });

    await page.addStyleTag({
      content:
        '.demo-cursor{position:fixed;width:22px;height:22px;border:3px solid #087ca7;background:rgba(8,124,167,.22);border-radius:50%;z-index:100000;pointer-events:none;left:-40px;top:-40px;transition:transform .12s ease}',
    });
    await page.evaluate(() => {
      const c = document.createElement('div');
      c.className = 'demo-cursor';
      document.body.append(c);
      addEventListener('mousemove', (e) => {
        c.style.left = e.clientX - 11 + 'px';
        c.style.top = e.clientY - 11 + 'px';
      });
    });

    const smoothScrollTo = async (sel, block = 'center') => {
      const loc = page.locator(sel).first();
      if ((await loc.count()) > 0) {
        await loc.evaluate((el, b) => el.scrollIntoView({ behavior: 'smooth', block: b }), block);
        await page.waitForTimeout(700);
      }
    };

    const moveOver = async (sel) => {
      const loc = page.locator(sel).first();
      if ((await loc.count()) > 0) {
        const box = await loc.boundingBox();
        if (box) {
          await page.mouse.move(box.x + box.width * 0.5, box.y + Math.min(40, box.height * 0.5), { steps: 14 });
        }
      }
    };

    const zero = Date.now();
    const offset = (zero - started) / 1000;
    const until = async (sec) => {
      const ms = zero + sec * 1000 - Date.now();
      if (ms > 0) await page.waitForTimeout(ms);
    };

    // Scene 1 (0-5s): Hero & core winter drying question
    await page.mouse.move(250, 180, { steps: 10 });
    await page.screenshot({ path: path.join(out, 'frame-01.png') });
    await until(4.5);

    // Scene 2 (5-12s): Scroll to Two-Sided Schnell-Check (MeacoDry 12L vs Comfee 20L vs Bosch 9kg Dryer)
    await smoothScrollTo('.schnellcheck', 'start');
    await moveOver('.schnellcheck-card:nth-child(1)');
    await page.screenshot({ path: path.join(out, 'frame-02.png') });
    await until(8.5);
    await smoothScrollTo('.schnellcheck-card:nth-child(3)', 'center');
    await moveOver('.schnellcheck-card:nth-child(3)');
    await page.screenshot({ path: path.join(out, 'frame-03.png') });
    await until(12.5);

    // Scene 3 (12.5-20s): Interactive calculator / cost breakdown on page
    if ((await page.locator('#laundry-check').count()) > 0) {
      await smoothScrollTo('#laundry-check', 'start');
      if ((await page.locator('#laundry-check [data-example]').count()) > 0) {
        await moveOver('#laundry-check [data-example]');
        await page.locator('#laundry-check [data-example]').first().click();
      }
    } else {
      await page.evaluate(() => window.scrollBy({ top: 460, behavior: 'smooth' }));
      await page.waitForTimeout(800);
      await page.mouse.move(260, 320, { steps: 14 });
    }
    await page.screenshot({ path: path.join(out, 'frame-04.png') });
    await until(19.5);

    // Scene 4 (19.5-26.5s): Return to Schnell-Check decision cards & clear CTA
    await smoothScrollTo('.schnellcheck', 'start');
    await moveOver('.schnellcheck-card:nth-child(1) a');
    await until(26.5);

    const video = page.video();
    await context.close();
    const videoPath = await video.path();
    fs.writeFileSync(
      path.join(out, 'capture.json'),
      JSON.stringify(
        {
          path: videoPath,
          offset,
          duration: 26,
          route: '/waeschetrockner-oder-luftentfeuchter.html',
          source:
            'Continuous real EcoBack German Schnell-Check UI interaction at 1x (MeacoDry Arete Two 12L, Comfee 20L, Bosch WQG241001 9kg heat-pump dryer).',
        },
        null,
        2
      )
    );
    console.log('CAPTURED:', videoPath);
  } finally {
    await browser.close();
    server.close();
  }
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
