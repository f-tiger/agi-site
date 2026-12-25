#!/usr/bin/env node
/**
 * 16:9 HD Desktop Live-Calculator Walkthrough Recorder for EcoBack Related-Video Hub.
 *
 * Serves `sites/getecoback/site` locally, strips newsletter/sticky clutter, injects a crisp
 * broadcast tutorial cursor, actively operates real EcoBack calculators so live Euro / dew-point
 * figures visibly recalculate on screen, and encodes a crisp 1664x870 25fps H.264 clip.
 *
 * Usage:
 *   node ecoback_shorts/capture_hub_desktop_demo.cjs --scenario=heizkosten --out=/tmp/hub_s2 --duration=15
 *   node ecoback_shorts/capture_hub_desktop_demo.cjs --scenario=feuchte --out=/tmp/hub_s3 --duration=15
 *   node ecoback_shorts/capture_hub_desktop_demo.cjs --scenario=go_hub --out=/tmp/hub_s4 --duration=13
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

const SCENARIO_ROUTES = {
  heizkosten: '/guide/heizkosten-vergleich-rechner.html',
  feuchte: '/feuchte-entfeuchtung.html',
  thermostat: '/guide/smarte-heizkoerperthermostate-lohnen-sich.html',
  go_hub: '/go.html',
};

function parseArgs(argv) {
  const out = {
    scenario: 'heizkosten',
    route: '',
    outDir: '/tmp/ecoback-hub-demo',
    durationSec: 15.0,
  };
  for (const arg of argv.slice(2)) {
    if (arg.startsWith('--scenario=')) out.scenario = arg.slice('--scenario='.length).trim() || out.scenario;
    else if (arg.startsWith('--route=')) out.route = arg.slice('--route='.length).trim();
    else if (arg.startsWith('--out=')) out.outDir = arg.slice('--out='.length).trim() || out.outDir;
    else if (arg.startsWith('--duration=')) {
      const v = Number(arg.slice('--duration='.length));
      if (Number.isFinite(v) && v >= 5.0 && v <= 40.0) out.durationSec = v;
    }
  }
  if (!out.route) {
    out.route = SCENARIO_ROUTES[out.scenario] || SCENARIO_ROUTES.heizkosten;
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
    // 1110x580 CSS @ 1.5x DPR => 1665x870 (scaled cleanly to 1664x870 desktop browser stage)
    const width = 1110;
    const height = 580;
    const outW = 1664;
    const outH = 870;

    const context = await browser.newContext({
      viewport: { width, height },
      deviceScaleFactor: 1.5,
    });
    const page = await context.newPage();

    const framesDir = path.join(args.outDir, 'frames');
    fs.rmSync(framesDir, { recursive: true, force: true });
    fs.mkdirSync(framesDir, { recursive: true });
    const frameLog = [];
    let recording = false;
    let recorderDone = Promise.resolve();
    let glide = null;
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
            await new Promise((r) => setTimeout(r, 35));
          }
        }
        if (glide) glide.done();
        frameLog.push({ file: null, t: (Date.now() - t0) / 1000 });
      })();
    };

    const glideTo = async (targetY, ms = 680) => {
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

    await page.route('**/*', (route) => {
      const u = route.request().url();
      if (u.startsWith(base) && !u.includes('/api/') && !u.includes('analytics-assets')) {
        return route.continue();
      }
      return route.abort();
    });

    await page.goto(`${base}${args.route}?__probe=1`, { waitUntil: 'domcontentloaded', timeout: 15000 });

    await page.addStyleTag({
      content: `
        html, body { scroll-behavior: auto !important; overflow-x: hidden !important; }
        ::-webkit-scrollbar { width: 0 !important; height: 0 !important; }
        [class*="sticky"], [id*="sticky"], .floating-cta, .amazon-sticky,
        .newsletter, [class*="newsletter"], form:has(input[type="email"]),
        footer { display: none !important; }
        .hub-cursor {
          position: fixed;
          width: 34px;
          height: 34px;
          border: 4px solid #0284c7;
          background: rgba(2, 132, 199, 0.24);
          box-shadow: 0 0 0 8px rgba(2, 132, 199, 0.14);
          border-radius: 50%;
          z-index: 2147483647;
          pointer-events: none;
          left: -60px;
          top: -60px;
          transition: transform 0.14s ease, border-color 0.14s ease, background 0.14s ease;
        }
        .hub-cursor.is-clicking {
          transform: scale(0.76);
          border-color: #059669;
          background: rgba(16, 185, 129, 0.44);
        }
        .hub-focus-ring {
          outline: 4px solid #f59e0b !important;
          outline-offset: 4px !important;
          border-radius: 10px !important;
          transition: outline-color 0.2s ease !important;
        }
      `,
    });

    await page.evaluate(() => {
      const c = document.createElement('div');
      c.className = 'hub-cursor';
      c.id = '__hubCursor';
      document.body.appendChild(c);
      window.addEventListener('mousemove', (e) => {
        c.style.left = `${e.clientX - 17}px`;
        c.style.top = `${e.clientY - 17}px`;
      });
    });

    await page.waitForLoadState('load', { timeout: 4000 }).catch(() => {});
    await page.evaluate(() => (document.fonts ? document.fonts.ready : null)).catch(() => {});

    const pulseClick = async () => {
      await page.evaluate(() => {
        const el = document.getElementById('__hubCursor');
        if (el) {
          el.classList.add('is-clicking');
          setTimeout(() => el.classList.remove('is-clicking'), 280);
        }
      });
    };

    const highlightEl = async (selector) => {
      await page.evaluate((sel) => {
        document.querySelectorAll('.hub-focus-ring').forEach((n) => n.classList.remove('hub-focus-ring'));
        const el = document.querySelector(sel);
        if (el) el.classList.add('hub-focus-ring');
      }, selector).catch(() => {});
    };

    const scrollToSelector = async (selectors, block = 'start', ms = 640) => {
      for (const sel of selectors) {
        const loc = page.locator(sel).first();
        if ((await loc.count()) > 0 && (await loc.isVisible().catch(() => false))) {
          const target = await loc.evaluate((el, b) => {
            const r = el.getBoundingClientRect();
            const y = window.scrollY + r.top;
            return b === 'center' ? y - (window.innerHeight - Math.min(r.height, window.innerHeight)) / 2 : y - 24;
          }, block);
          await glideTo(target, ms);
          await page.waitForTimeout(90);
          return { loc, sel };
        }
      }
      return null;
    };

    const moveToLoc = async (loc) => {
      if (!loc) return false;
      const box = await loc.boundingBox().catch(() => null);
      if (!box) return false;
      const tx = Math.max(40, Math.min(width - 40, box.x + box.width * 0.5));
      const ty = Math.max(40, Math.min(height - 40, box.y + Math.min(36, box.height * 0.5)));
      await page.mouse.move(tx, ty, { steps: 18 });
      return true;
    };

    // Position cleanly at the calculator / hero before frame 0 so there is zero empty-header dead time
    if (args.scenario === 'heizkosten') {
      await scrollToSelector(['#eb-hk-calc', '#hk-price'], 'start', 10);
    } else if (args.scenario === 'feuchte') {
      await scrollToSelector(['#feuchte-workbench-app', '#fw-dew-h', '#fw-room-t'], 'start', 10);
    } else if (args.scenario === 'thermostat') {
      await scrollToSelector(['#valve-model', '.calc', 'main h2'], 'start', 10);
    } else {
      await glideTo(0, 10);
    }

    startFrameRecorder();
    const zeroMs = Date.now();
    const waitUntil = async (sec) => {
      const rem = zeroMs + sec * 1000 - Date.now();
      if (rem > 0) await page.waitForTimeout(rem);
    };

    const dur = args.durationSec;
    let interactions = 0;

    if (args.scenario === 'heizkosten') {
      // Live interactive Heizkosten-Vergleich walkthrough (444 € vs. 148 €)
      await page.mouse.move(width * 0.36, 150, { steps: 10 });
      await waitUntil(dur * 0.10);

      const priceHit = await scrollToSelector(['#hk-price'], 'center', 480);
      if (priceHit) {
        await moveToLoc(priceHit.loc);
        await highlightEl('#hk-price');
        await pulseClick();
        await priceHit.loc.fill('37').catch(() => {});
        await priceHit.loc.dispatchEvent('input').catch(() => {});
        await priceHit.loc.dispatchEvent('change').catch(() => {});
        interactions += 1;
      }
      await waitUntil(dur * 0.30);

      const hHit = await scrollToSelector(['#hk-h'], 'center', 450);
      if (hHit) {
        await moveToLoc(hHit.loc);
        await highlightEl('#hk-h');
        await pulseClick();
        await hHit.loc.evaluate((el) => {
          if (el.tagName === 'SELECT' && el.options && el.options.length > 1) {
            el.selectedIndex = Math.min(el.options.length - 1, Math.max(1, el.selectedIndex));
            el.dispatchEvent(new Event('change', { bubbles: true }));
          } else {
            el.value = '6';
            el.dispatchEvent(new Event('input', { bubbles: true }));
            el.dispatchEvent(new Event('change', { bubbles: true }));
          }
        }).catch(() => {});
        interactions += 1;
      }
      await waitUntil(dur * 0.48);

      // Trigger calculation and showcase live Euro comparison card (#hk-res)
      const goBtn = page.locator('#hk-go').first();
      if ((await goBtn.count()) > 0 && (await goBtn.isEnabled().catch(() => false))) {
        await moveToLoc(goBtn);
        await highlightEl('#hk-go');
        await pulseClick();
        await goBtn.click().catch(() => {});
        interactions += 1;
      }
      await waitUntil(dur * 0.62);
      const resHit = await scrollToSelector(['#hk-res', '#eb-hk-calc table', 'main table'], 'center', 720);
      if (resHit) {
        await highlightEl(resHit.sel);
        await moveToLoc(resHit.loc);
      }
      await waitUntil(dur * 0.84);
      const tblHit = await scrollToSelector(['main table'], 'center', 650);
      if (tblHit) {
        await moveToLoc(tblHit.loc);
      }
      await waitUntil(dur + 0.3);
    } else if (args.scenario === 'feuchte') {
      // Live interactive Taupunkt / Schimmel & 10-°C-Entfeuchter walkthrough
      await page.mouse.move(width * 0.38, 160, { steps: 10 });
      await waitUntil(dur * 0.10);

      const tHit = await scrollToSelector(['#fw-room-t'], 'center', 480);
      if (tHit) {
        await moveToLoc(tHit.loc);
        await highlightEl('#fw-room-t');
        await pulseClick();
        await tHit.loc.fill('18').catch(() => {});
        await tHit.loc.dispatchEvent('input').catch(() => {});
        await tHit.loc.dispatchEvent('change').catch(() => {});
        interactions += 1;
      }
      await waitUntil(dur * 0.28);

      const rhHit = await scrollToSelector(['#fw-room-rh'], 'center', 450);
      if (rhHit) {
        await moveToLoc(rhHit.loc);
        await highlightEl('#fw-room-rh');
        await pulseClick();
        await rhHit.loc.fill('68').catch(() => {});
        await rhHit.loc.dispatchEvent('input').catch(() => {});
        await rhHit.loc.dispatchEvent('change').catch(() => {});
        interactions += 1;
      }
      await waitUntil(dur * 0.48);

      const verdictHit = await scrollToSelector(['#fw-dew-verdict', '#fw-kpi-dp'], 'center', 680);
      if (verdictHit) {
        await moveToLoc(verdictHit.loc);
        await highlightEl(verdictHit.sel);
        interactions += 1;
      }
      await waitUntil(dur * 0.74);

      const tcoHit = await scrollToSelector(['#fw-tco-tbody', '#fw-tco-summary', 'main table'], 'center', 720);
      if (tcoHit) {
        await moveToLoc(tcoHit.loc);
        await highlightEl(tcoHit.sel);
      }
      await waitUntil(dur + 0.3);
    } else {
      // go_hub: Live walkthrough of getecoback.com/go showing #23 & typing "23" into quick-jump bar
      await page.mouse.move(width * 0.45, 160, { steps: 10 });
      await waitUntil(dur * 0.12);

      const codeHit = await scrollToSelector(['#go-code-input'], 'center', 420);
      if (codeHit) {
        await moveToLoc(codeHit.loc);
        await highlightEl('#go-code-input');
        await pulseClick();
        await codeHit.loc.click().catch(() => {});
        await page.keyboard.type('23', { delay: 140 }).catch(() => {});
        interactions += 1;
      }
      await waitUntil(dur * 0.42);

      // Highlight #23 card & smoothly pan across newest numbered Shorts cards
      const cardHit = await scrollToSelector(['#rechner-23', '.go-card-latest', '.go-card'], 'center', 680);
      if (cardHit) {
        await moveToLoc(cardHit.loc);
        await highlightEl(cardHit.sel);
        await pulseClick();
        interactions += 1;
      }
      await waitUntil(dur * 0.72);
      await glideTo(380, 720);
      await page.mouse.move(width * 0.5, height * 0.52, { steps: 14 });
      await waitUntil(dur + 0.3);
    }

    recording = false;
    await recorderDone;
    await context.close();

    const shots = frameLog.filter((f) => f.file && fs.existsSync(f.file) && fs.statSync(f.file).size > 8000);
    if (shots.length < 8) {
      throw new Error(`Desktop hub recorder captured only ${shots.length} frames for ${args.scenario}`);
    }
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

    const videoPath = path.join(args.outDir, `desktop_${args.scenario}.mp4`);
    const enc = spawnSync(
      'ffmpeg',
      [
        '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', concatPath,
        '-vf', `scale=${outW}:${outH}:force_original_aspect_ratio=increase:flags=lanczos,crop=${outW}:${outH}:(iw-ow)/2:0,fps=25,format=yuv420p`,
        '-t', `${dur.toFixed(2)}`,
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-movflags', '+faststart',
        videoPath,
      ],
      { stdio: 'inherit' }
    );
    if (enc.status !== 0) throw new Error(`ffmpeg encode failed (${enc.status})`);

    const meta = {
      ok: true,
      scenario: args.scenario,
      route: args.route,
      videoPath,
      width: outW,
      height: outH,
      durationSec: dur,
      interactions,
      frameCount: shots.length,
    };
    fs.writeFileSync(path.join(args.outDir, 'hub_capture.json'), JSON.stringify(meta, null, 2));
    console.log(JSON.stringify(meta));
  } finally {
    await browser.close();
    server.close();
  }
})().catch((err) => {
  console.error('capture_hub_desktop_demo failed:', err);
  process.exit(1);
});
