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
const { spawnSync } = require('node:child_process');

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
    durationSec: 6.0,
  };
  for (const arg of argv.slice(2)) {
    if (arg.startsWith('--route=')) out.route = arg.slice('--route='.length).trim() || out.route;
    else if (arg.startsWith('--out=')) out.outDir = arg.slice('--out='.length).trim() || out.outDir;
    else if (arg.startsWith('--duration=')) {
      const v = Number(arg.slice('--duration='.length));
      if (Number.isFinite(v) && v >= 3.5 && v <= 30) out.durationSec = v;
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
    // Viewport matches the Shorts browser-card slot aspect (834x1014 ≈ 417x507 CSS @2x).
    // NOTE: Playwright `recordVideo` ignores deviceScaleFactor — it paints the CSS-pixel
    // screencast into the top-left corner of a larger frame and fills the rest with grey,
    // which left every Short with a half-empty browser card. We therefore record crisp
    // 2x retina screenshots on a timed loop and encode them with ffmpeg instead.
    const width = 417;
    const height = 507;
    const videoWidth = width * 2;
    const videoHeight = height * 2;
    const context = await browser.newContext({
      viewport: { width, height },
      deviceScaleFactor: 2,
    });
    const page = await context.newPage();
    const framesDir = path.join(args.outDir, 'frames');
    fs.rmSync(framesDir, { recursive: true, force: true });
    fs.mkdirSync(framesDir, { recursive: true });
    const frameLog = [];
    let recording = false;
    let recorderDone = Promise.resolve();
    const startFrameRecorder = () => {
      recording = true;
      const t0 = Date.now();
      recorderDone = (async () => {
        while (recording) {
          const tShot = (Date.now() - t0) / 1000;
          const file = path.join(framesDir, `f${String(frameLog.length).padStart(5, '0')}.jpg`);
          try {
            await page.screenshot({ path: file, type: 'jpeg', quality: 90, animations: 'allow', caret: 'initial' });
            frameLog.push({ file, t: tShot });
          } catch {
            await new Promise((r) => setTimeout(r, 30));
          }
        }
        frameLog.push({ file: null, t: (Date.now() - t0) / 1000 });
      })();
    };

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

    await page.waitForLoadState('load', { timeout: 4000 }).catch(() => {});
    await page.evaluate(() => (document.fonts ? document.fonts.ready : null)).catch(() => {});

    startFrameRecorder();
    const zeroMs = Date.now();
    const offsetSec = 0;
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
    const t1 = dur * 0.14;
    const t2 = dur * 0.54;
    const t3 = dur * 0.84;

    // Phase A (0 -> t1): Brief headline anchor then immediate jump to interactive calculator
    const h1Text = (await page.locator('h1').first().textContent({ timeout: 1500 }).catch(() => '')) || '';
    await page.mouse.move(width * 0.52, 160, { steps: 8 });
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
      await page.evaluate(() => window.scrollBy({ top: 340, behavior: 'smooth' }));
      await page.waitForTimeout(420);
      await page.mouse.move(width * 0.58, height * 0.46, { steps: 10 });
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
      await page.waitForTimeout(450);
    } else {
      await page.evaluate(() => window.scrollBy({ top: 360, behavior: 'smooth' }));
      await page.waitForTimeout(420);
      await page.mouse.move(width * 0.44, height * 0.54, { steps: 10 });
    }
    await waitUntilSec(t3);

    // Phase D (t3 -> dur + 0.5s): Highlight verified Amazon.de / Schnell-Check action cleanly
    await page.evaluate(() => window.scrollBy({ top: 180, behavior: 'smooth' }));
    await page.mouse.move(width * 0.5, height * 0.5, { steps: 10 });
    await waitUntilSec(dur + 0.5);

    recording = false;
    await recorderDone;
    await context.close();

    const shots = frameLog.filter((f) => f.file);
    if (shots.length < 8) throw new Error(`frame recorder captured only ${shots.length} frames`);
    const endT = frameLog[frameLog.length - 1].t;
    const concatLines = ['ffconcat version 1.0'];
    shots.forEach((f, i) => {
      const next = i + 1 < shots.length ? shots[i + 1].t : endT;
      concatLines.push(`file '${f.file.replace(/'/g, "'\\''")}'`);
      concatLines.push(`duration ${Math.max(0.01, next - f.t).toFixed(4)}`);
    });
    concatLines.push(`file '${shots[shots.length - 1].file.replace(/'/g, "'\\''")}'`);
    const concatPath = path.join(args.outDir, 'frames.ffconcat');
    fs.writeFileSync(concatPath, concatLines.join('\n') + '\n');
    const uiVideoPath = path.join(args.outDir, 'ui_demo_2x.mp4');
    const enc = spawnSync(
      'ffmpeg',
      [
        '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', concatPath,
        '-vf', `scale=${videoWidth}:${videoHeight}:flags=lanczos,fps=30,format=yuv420p`,
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-movflags', '+faststart',
        uiVideoPath,
      ],
      { stdio: 'inherit' }
    );
    if (enc.status !== 0) throw new Error(`ffmpeg frame encode failed (status ${enc.status})`);
    const captureFps = Number((shots.length / Math.max(0.1, endT)).toFixed(2));

    const metaOut = {
      videoPath: uiVideoPath,
      offsetSec: Number(offsetSec.toFixed(3)),
      durationSec: dur,
      width: videoWidth,
      height: videoHeight,
      route: args.route,
      h1: h1Text.trim().slice(0, 140),
      interactedCalculator,
      foundSchnellCheck,
      captureFps,
      frameCount: shots.length,
      fillsSlot: true,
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
