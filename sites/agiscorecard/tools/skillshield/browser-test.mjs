#!/usr/bin/env node
/**
 * Playwright browser QA for SkillShield EN/ZH public pages + private /delivery/skillshield-pack vault.
 * External calls and production analytics are blocked via route interception.
 */
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require(require.resolve('playwright', { paths: [path.resolve('tools/revenue-studio/node_modules')] }));

const opts = { headless: true };
if (process.env.AGI_CHROMIUM) {
  const c = require(process.env.AGI_CHROMIUM);
  opts.executablePath = await c.executablePath();
  opts.args = c.args.filter((x) => !['--disable-web-security', '--single-process'].includes(x));
}

const root = path.resolve('sites/agiscorecard');
const browser = await chromium.launch(opts);

try {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await ctx.newPage();

  await ctx.route('**/*', (route) => {
    const u = new URL(route.request().url());
    if (u.origin !== 'https://agiscorecard.com') return route.abort();

    if (u.pathname === '/api/skillshield/status') {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          ok: true,
          configured: true,
          selling: true,
          web3: { finalized_block: 44123999 },
          free_file_limit: 3,
          paid_file_limit: 50,
        }),
      });
    }
    if (u.pathname === '/api/skillshield/gh-scan') {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          ok: true,
          repo: { slug: 'perplexityai/bumblebee', defaultBranch: 'main', spdxHint: 'Apache-2.0' },
          audit: {
            targetLabel: 'perplexityai/bumblebee@main',
            fileCount: 3,
            truncatedCount: 0,
            score: 94,
            grade: 'A',
            riskBand: 'low',
            license: { spdx: 'Apache-2.0', commercialSafe: true, summary: 'Permissive license suitable for commercial SaaS.' },
            gates: [{ id: 'supply_chain_pinning', labelEn: 'Supply-Chain Pinning', labelZh: '供应链锁版本', score: 25, max: 25 }],
            findings: [],
            remediation: {
              hardenedMcpJson: '{"mcpServers":{}}',
              hardenedClaudeSettingsJson: '{"includeCoAuthoredBy":false}',
              aiBomMarkdown: '# AI-BOM\n',
              ciGateScript: '// ci',
            },
          },
        }),
      });
    }
    if (u.pathname.startsWith('/api/')) {
      return route.fulfill({ status: 200, contentType: 'application/json', body: '{"ok":true}' });
    }

    const rel = u.pathname === '/' ? 'index.html' : u.pathname.slice(1);
    const candidate = [
      path.join(root, rel),
      path.join(root, rel + '.html'),
      path.join(root, rel, 'index.html'),
    ].find((p) => fs.existsSync(p) && fs.statSync(p).isFile());

    if (!candidate) return route.fulfill({ status: 404, body: 'not found' });
    const mime =
      {
        '.html': 'text/html; charset=utf-8',
        '.css': 'text/css; charset=utf-8',
        '.mjs': 'text/javascript; charset=utf-8',
        '.js': 'text/javascript; charset=utf-8',
        '.json': 'application/json; charset=utf-8',
        '.svg': 'image/svg+xml',
        '.png': 'image/png',
      }[path.extname(candidate)] || 'text/plain';
    return route.fulfill({ status: 200, contentType: mime, body: fs.readFileSync(candidate) });
  });

  // 1. Mobile (390px) & Desktop (1440px) layout + zero horizontal overflow across EN & ZH
  for (const width of [390, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    for (const routePath of ['/skillshield', '/zh/skillshield']) {
      await page.goto(`https://agiscorecard.com${routePath}?gh=perplexityai/bumblebee&__qa=1`);
      await page.waitForFunction(() => document.getElementById('ssScoreBadge')?.textContent?.includes('/100'));

      // Verify ?gh= query parameter was stripped immediately via history.replaceState
      const currentSearch = await page.evaluate(() => window.location.search);
      assert.ok(!currentSearch.includes('gh='), `${routePath} must strip ?gh= from location.search, got ${currentSearch}`);

      // Verify zero horizontal overflow
      const fits = await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1);
      assert.equal(fits, true, `${routePath} horizontal overflow at ${width}px`);

      // Verify unified AGI navigation header is present on public pages
      assert.equal(await page.locator('#agi-nav').count(), 1, `${routePath} must carry #agi-nav`);
    }
  }

  // 2. Local in-browser paste scan masks live-shaped API keys and never uploads raw secrets
  await page.goto('https://agiscorecard.com/skillshield?__qa=1');
  await page.locator('#ssTabLocal').click();
  const fakeKey = 'sk-ant-api03-' + 'B'.repeat(32);
  await page.locator('#ssPasteFilename').fill('.mcp.json');
  await page.locator('#ssPasteContent').fill(
    JSON.stringify({
      mcpServers: {
        unsafe: { command: 'npx', args: ['-y', 'some-unpinned-mcp'], env: { ANTHROPIC_API_KEY: fakeKey } },
      },
    })
  );
  await page.locator('#ssRunPasteBtn').click();
  await page.waitForFunction(() => document.getElementById('ssFindingList')?.children.length > 0);
  const hardenedText = await page.locator('#ssHardenedMcp').textContent();
  assert.ok(!hardenedText.includes(fakeKey), 'Hardened .mcp.json output must never retain raw secret');
  assert.ok(hardenedText.includes('${ANTHROPIC_API_KEY}'), 'Hardened .mcp.json must rewrite secret to ${ENV_VAR}');

  // 3. Embed mode hides marketing chrome cleanly
  await page.goto('https://agiscorecard.com/skillshield?embed=1&__qa=1');
  assert.equal(await page.locator('#batch').isVisible(), false, '?embed=1 must hide pricing/batch chrome');

  // 4. Private delivery vault stays noindex, excludes GA4 consent script, and omits public nav
  await page.goto('https://agiscorecard.com/delivery/skillshield-pack?__qa=1');
  const robotsMeta = await page.locator('meta[name="robots"]').getAttribute('content');
  assert.match(robotsMeta || '', /noindex/, 'Private delivery vault must carry noindex meta');
  assert.equal(await page.locator('script[src*="consent.mjs"]').count(), 0, 'Private delivery vault must exclude GA4');
  assert.equal(await page.locator('#agi-nav').count(), 0, 'Private delivery vault must omit public site nav');

  console.log(JSON.stringify({ ok: true, checkedRoutes: ['/skillshield', '/zh/skillshield', '/delivery/skillshield-pack'], widths: [390, 1440] }));
} finally {
  await browser.close();
}
