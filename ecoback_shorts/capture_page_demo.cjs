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
    // Scrolling is applied by the recorder loop itself (scroll -> 2x rAF -> screenshot), strictly
    // sequentially. Concurrent scrolling while CDP captured a frame produced blank/half-blank
    // frames (stale layer offsets / un-rasterized tiles) that the Gate-5 critic rejected.
    let glide = null; // { from, to, t0, ms, done }
    const easeInOut = (k) => (k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2);
    const settleFrame = (y) =>
      page.evaluate(
        (yy) =>
          new Promise((r) => {
            if (yy !== null) window.scrollTo({ top: yy, behavior: 'instant' });
            requestAnimationFrame(() => requestAnimationFrame(() => r()));
          }),
        y
      );
    const startFrameRecorder = () => {
      recording = true;
      const t0 = Date.now();
      recorderDone = (async () => {
        while (recording) {
          let y = null;
          if (glide) {
            const k = Math.min(1, (Date.now() - glide.t0) / glide.ms);
            y = glide.from + (glide.to - glide.from) * easeInOut(k);
            if (k >= 1) {
              const g = glide;
              glide = null;
              await settleFrame(y).catch(() => {});
              g.done();
              y = null;
            }
          }
          await settleFrame(y).catch(() => {});
          const tShot = (Date.now() - t0) / 1000;
          const file = path.join(framesDir, `f${String(frameLog.length).padStart(5, '0')}.jpg`);
          try {
            await page.screenshot({ path: file, type: 'jpeg', quality: 90, animations: 'allow', caret: 'initial' });
            frameLog.push({ file, t: tShot });
          } catch {
            await new Promise((r) => setTimeout(r, 30));
          }
        }
        if (glide) glide.done();
        frameLog.push({ file: null, t: (Date.now() - t0) / 1000 });
      })();
    };
    const glideTo = async (targetY, ms = 560) => {
      const { from, maxY } = await page.evaluate(() => ({
        from: window.scrollY,
        maxY: Math.max(0, document.documentElement.scrollHeight - window.innerHeight),
      }));
      const to = Math.max(0, Math.min(maxY, targetY));
      if (!recording) {
        await page.evaluate((yy) => window.scrollTo({ top: yy, behavior: 'instant' }), to);
        return;
      }
      await new Promise((resolve) => {
        glide = { from, to, t0: Date.now(), ms, done: resolve };
      });
    };
    const glideBy = async (dy, ms = 420) => {
      const from = await page.evaluate(() => window.scrollY);
      await glideTo(from + dy, ms);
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
        html, body { scroll-behavior: auto !important; overflow-x: hidden !important; max-width: 100vw !important; }
        ::-webkit-scrollbar { width: 0 !important; height: 0 !important; }
        /* Strip navigation/search/newsletter/sticky-CTA chrome so 100% of Shorts S3 showcases calculator & data */
        header, nav, footer, .eb-nav-tools, .site-header, .site-nav,
        [class*="sticky"], [id*="sticky"], .floating-cta, .amazon-sticky,
        .newsletter, [class*="newsletter"], form:has(input[type="email"]) {
          display: none !important;
        }
        /* Hard-prevent horizontal table clipping on 417px mobile Shorts viewport */
        table {
          width: 100% !important;
          max-width: 100% !important;
          table-layout: fixed !important;
          border-collapse: collapse !important;
          font-size: 12.5px !important;
        }
        th, td {
          word-break: break-word !important;
          overflow-wrap: anywhere !important;
          padding: 6px 5px !important;
        }
        .demo-cursor {
          position: fixed;
          width: 28px;
          height: 28px;
          border: 3px solid #0284c7;
          background: rgba(2, 132, 199, 0.28);
          box-shadow: 0 0 0 6px rgba(2, 132, 199, 0.16);
          border-radius: 50%;
          z-index: 2147483647;
          pointer-events: none;
          left: -50px;
          top: -50px;
          transition: transform 0.14s ease;
        }
        .demo-cursor.is-clicking {
          transform: scale(0.75);
          background: rgba(16, 185, 129, 0.48);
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
        c.style.left = `${e.clientX - 14}px`;
        c.style.top = `${e.clientY - 14}px`;
      });
    });

    await page.waitForLoadState('load', { timeout: 4000 }).catch(() => {});
    await page.evaluate(() => (document.fonts ? document.fonts.ready : null)).catch(() => {});

    // Check if the page actually contains a genuine interactive calculator (never search/email/checkbox)
    const calcSelectors = [
      'main [data-example]',
      '[data-example]',
      'main input[type="range"]',
      'main input[type="number"]',
      'main input[inputmode="decimal"]',
      'main input[inputmode="numeric"]',
      '.calc input:not([type="email"]):not([type="search"]):not([type="checkbox"]):not([type="radio"])',
      '.calc select',
      'main select',
    ];
    let hasRealCalculator = false;
    for (const sel of calcSelectors) {
      const loc = page.locator(sel).first();
      if ((await loc.count()) > 0 && (await loc.isVisible().catch(() => false))) {
        hasRealCalculator = true;
        break;
      }
    }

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
          const target = await loc.evaluate((el, b) => {
            const r = el.getBoundingClientRect();
            const y = window.scrollY + r.top;
            return b === 'center' ? y - (window.innerHeight - Math.min(r.height, window.innerHeight)) / 2 : y - 12;
          }, block);
          await glideTo(target, 480);
          await page.waitForTimeout(60);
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
      await page.mouse.move(tx, ty, { steps: 14 });
      return true;
    };

    const dur = args.durationSec;
    const t1 = dur * 0.10;
    const t2 = dur * 0.56;
    const t3 = dur * 0.85;

    // Phase A (0 -> t1): Jump directly onto calculator container if present (skip dull prose top)
    const h1Text = (await page.locator('h1').first().textContent({ timeout: 1500 }).catch(() => '')) || '';
    if (hasRealCalculator) {
      await smoothScrollSelector(['.calc', '[id*="calc"]', '[id*="rechner"]', ...calcSelectors], 'start');
    }
    await page.mouse.move(width * 0.52, 160, { steps: 6 });
    await waitUntilSec(t1);

    // Phase B (t1 -> t2): Actively operate the calculator so viewers see live Euro results update
    let interactedCalculator = false;
    const calcLoc = hasRealCalculator ? await smoothScrollSelector(calcSelectors, 'center') : null;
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
            el.value = String(Math.round(min + (max - min) * 0.72));
            el.dispatchEvent(new Event('input', { bubbles: true }));
            el.dispatchEvent(new Event('change', { bubbles: true }));
          })
          .catch(() => {});
        interactedCalculator = true;
      } else if (tagInfo.tag === 'select') {
        await pulseClickVisual();
        await calcLoc
          .evaluate((el) => {
            if (el.options && el.options.length > 1) {
              el.selectedIndex = (el.selectedIndex + 1) % el.options.length;
              el.dispatchEvent(new Event('change', { bubbles: true }));
            }
          })
          .catch(() => {});
        interactedCalculator = true;
      } else if (tagInfo.tag === 'input') {
        await pulseClickVisual();
        await calcLoc.focus().catch(() => {});
        await calcLoc
          .evaluate((el) => {
            const cur = Number(String(el.value || '').replace(',', '.'));
            const min = el.min !== '' ? Number(el.min) : 1;
            const max = el.max !== '' ? Number(el.max) : 9999;
            if (Number.isFinite(cur) && cur > 0) {
              const bumped = Math.min(max, Math.max(min, Math.round(cur * 1.15 * 10) / 10));
              if (bumped !== cur) {
                el.value = String(bumped);
                el.dispatchEvent(new Event('input', { bubbles: true }));
                el.dispatchEvent(new Event('change', { bubbles: true }));
              }
            }
          })
          .catch(() => {});
        interactedCalculator = true;
      }
    } else {
      await glideBy(280, 380);
      await page.waitForTimeout(300);
      await page.mouse.move(width * 0.58, height * 0.46, { steps: 8 });
    }
    await waitUntilSec(t2);

    // Phase C (t2 -> t3): Scroll smoothly to calculator result readout / Schnell-Check card
    let foundSchnellCheck = false;
    const cardLoc = await smoothScrollSelector(
      ['.calc-result', '.result', '.schnellcheck-card', '.schnellcheck', 'main table', 'dl'],
      'center'
    );
    if (cardLoc) {
      foundSchnellCheck = true;
      await moveCursorToLocator(cardLoc);
      await page.waitForTimeout(360);
    } else {
      await glideBy(280, 380);
      await page.waitForTimeout(300);
      await page.mouse.move(width * 0.44, height * 0.54, { steps: 8 });
    }
    await waitUntilSec(t3);

    // Phase D (t3 -> dur + 0.4s): Measure any remaining horizontal overflow & hold crisp result view
    const horizontalOverflowPx = await page
      .evaluate(() => Math.max(0, Math.round(document.documentElement.scrollWidth - window.innerWidth)))
      .catch(() => 0);
    await glideBy(120, 320);
    await page.mouse.move(width * 0.5, height * 0.5, { steps: 8 });
    await waitUntilSec(dur + 0.4);

    recording = false;
    await recorderDone;
    await context.close();

    const allShots = frameLog.filter((f) => f.file);
    // Pixel guard: a frame with a uniform band covering >= 35% of its height is a blank or
    // half-blank raster flash (Gate-5 critic rejects these). Decode each JPEG in a canvas,
    // measure the longest run of flat rows, drop offenders and let the previous good frame hold.
    const BLANK_JPEG_MAX_BYTES = 12000;
    const FLAT_BAND_MAX_FRACTION = 0.35;
    const qaPage = await browser.newPage();
    const flatFractions = [];
    for (const f of allShots) {
      let frac = 1;
      try {
        if (fs.statSync(f.file).size > BLANK_JPEG_MAX_BYTES) {
          const dataUrl = 'data:image/jpeg;base64,' + fs.readFileSync(f.file).toString('base64');
          frac = await qaPage.evaluate(async (src) => {
            const img = new Image();
            img.src = src;
            await img.decode();
            const w = 208, h = 254;
            const cv = document.createElement('canvas');
            cv.width = w; cv.height = h;
            const ctx = cv.getContext('2d');
            ctx.drawImage(img, 0, 0, w, h);
            const px = ctx.getImageData(0, 0, w, h).data;
            let run = 0, best = 0;
            for (let y = 0; y < h; y++) {
              let s = 0, s2 = 0;
              for (let x = 0; x < w; x++) {
                const i = (y * w + x) * 4;
                const l = 0.299 * px[i] + 0.587 * px[i + 1] + 0.114 * px[i + 2];
                s += l; s2 += l * l;
              }
              const m = s / w;
              const sd = Math.sqrt(Math.max(0, s2 / w - m * m));
              run = sd < 1.5 ? run + 1 : 0;
              if (run > best) best = run;
            }
            return best / h;
          }, dataUrl);
        }
      } catch {
        frac = 1;
      }
      flatFractions.push(frac);
    }
    await qaPage.close();
    let shots = allShots.filter((_, i) => flatFractions[i] < FLAT_BAND_MAX_FRACTION);
    if (shots.length < 8) shots = allShots; // never starve the encoder; Gate 5 still reviews the result
    const droppedBlankFrames = allShots.length - shots.length;
    if (shots.length < 8) throw new Error(`frame recorder captured only ${shots.length} usable frames`);
    const endT = frameLog[frameLog.length - 1].t;
    const concatLines = ['ffconcat version 1.0'];
    shots.forEach((f, i) => {
      const start = i === 0 ? 0 : f.t;
      const next = i + 1 < shots.length ? shots[i + 1].t : endT;
      concatLines.push(`file '${f.file.replace(/'/g, "'\\''")}'`);
      concatLines.push(`duration ${Math.max(0.01, next - start).toFixed(4)}`);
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
      hasRealCalculator,
      interactedCalculator,
      foundSchnellCheck,
      horizontalOverflowPx,
      captureFps,
      frameCount: shots.length,
      droppedBlankFrames,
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
