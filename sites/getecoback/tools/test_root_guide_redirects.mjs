import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import {fileURLToPath} from 'node:url';

import worker from '../src/worker.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SITE = path.join(__dirname, '..', 'site');
const GONE = fs.readFileSync(path.join(__dirname, 'gone_pages.txt'), 'utf8')
  .split('\n')
  .map((line) => line.split('#')[0].trim())
  .filter(Boolean);

function createMockEnv() {
  return {
    ASSETS: {
      async fetch(request) {
        const url = new URL(request.url);
        const rel = url.pathname.replace(/^\/+/, '');
        const target = path.join(SITE, rel);
        if (fs.existsSync(target) && fs.statSync(target).isFile()) {
          return new Response(fs.readFileSync(target), {
            status: 200,
            headers: {'content-type': 'text/html; charset=utf-8'},
          });
        }
        return new Response('Not Found', {status: 404});
      },
    },
  };
}

const ctx = {waitUntil() {}};

test('root short-path guide leaks 301 in a single hop to /guide/<slug>.html preserving utm query params', async () => {
  const env = createMockEnv();
  const cases = [
    [
      'https://getecoback.com/stromkosten-rechner?utm_source=youtube&utm_campaign=eco-youtube-bio-01',
      'https://getecoback.com/guide/stromkosten-rechner.html?utm_source=youtube&utm_campaign=eco-youtube-bio-01',
    ],
    [
      'https://getecoback.com/stromkosten-rechner.html?utm_source=youtube&utm_medium=organic_video',
      'https://getecoback.com/guide/stromkosten-rechner.html?utm_source=youtube&utm_medium=organic_video',
    ],
    [
      'https://getecoback.com/infrarotheizung-ratgeber.html',
      'https://getecoback.com/guide/infrarotheizung-ratgeber.html',
    ],
    [
      'https://getecoback.com/thermovorhang-ratgeber.html?utm_source=tiktok',
      'https://getecoback.com/guide/thermovorhang-ratgeber.html?utm_source=tiktok',
    ],
  ];

  for (const [input, expected] of cases) {
    const res = await worker.fetch(new Request(input), env, ctx);
    assert.equal(res.status, 301, input);
    assert.equal(res.headers.get('location'), expected, input);
  }
});

test('root static pages serve 200 directly and /go, /go-youtube, /go-tiktok route with clean attribution & probe isolation', async () => {
  const env = createMockEnv();
  for (const rootPage of ['/produkte.html', '/winter-energiesparen.html', '/wohnen.html', '/go.html']) {
    const res = await worker.fetch(new Request(`https://getecoback.com${rootPage}`), env, ctx);
    assert.equal(res.status, 200, rootPage);
  }
  const goShort = await worker.fetch(new Request('https://getecoback.com/go'), env, ctx);
  assert.equal(goShort.status, 301);
  assert.equal(goShort.headers.get('location'), 'https://getecoback.com/go.html');

  const goYt = await worker.fetch(new Request('https://getecoback.com/go-youtube'), env, ctx);
  assert.equal(goYt.status, 302);
  assert.equal(goYt.headers.get('x-robots-tag'), 'noindex');
  assert.equal(
    goYt.headers.get('location'),
    'https://getecoback.com/go.html?utm_source=youtube&utm_medium=organic_video&utm_campaign=eco-youtube-bio-01'
  );

  const goTk = await worker.fetch(new Request('https://getecoback.com/go-tiktok?__probe=1'), env, ctx);
  assert.equal(goTk.status, 302);
  assert.equal(goTk.headers.get('x-robots-tag'), 'noindex');
  assert.equal(
    goTk.headers.get('location'),
    'https://getecoback.com/go.html?utm_source=tiktok&utm_medium=social&utm_campaign=eco-dach-catalog-01&__probe=1'
  );

  const goRd = await worker.fetch(new Request('https://getecoback.com/go-reddit?__ci=1'), env, ctx);
  assert.equal(goRd.status, 302);
  assert.equal(goRd.headers.get('x-robots-tag'), 'noindex');
  assert.equal(
    goRd.headers.get('location'),
    'https://getecoback.com/leaderboard/tco-entfeuchter-2026.html?utm_source=reddit&utm_medium=organic_social&utm_campaign=eco-reddit-tco-w52&__probe=1'
  );

  const tcoYt = await worker.fetch(new Request('https://getecoback.com/tco-youtube'), env, ctx);
  assert.equal(tcoYt.status, 302);
  assert.equal(tcoYt.headers.get('x-robots-tag'), 'noindex');
  assert.equal(
    tcoYt.headers.get('location'),
    'https://getecoback.com/leaderboard/tco-entfeuchter-2026.html?utm_source=youtube&utm_medium=organic_video&utm_campaign=eco-youtube-tco-w52'
  );
});

test('all 14 gone_pages.txt routes return 410 Gone and never redirect from /guide/ or root', async () => {
  const env = createMockEnv();
  assert.equal(GONE.length, 14);
  for (const slug of GONE) {
    for (const candidate of [
      `https://getecoback.com/guide/${slug}.html`,
      `https://getecoback.com/guide/${slug}.md`,
      `https://getecoback.com/guide/${slug}`,
      `https://getecoback.com/${slug}.html`,
      `https://getecoback.com/${slug}`,
    ]) {
      const res = await worker.fetch(new Request(candidate), env, ctx);
      assert.equal(res.status, 410, `${candidate} must return 410 Gone`);
      assert.equal(res.headers.get('x-robots-tag'), 'noindex', candidate);
    }
  }
});

test('quarantined /zh/agents/ and /en/agents/ directory roots return 410 on first hop without 301 loop', async () => {
  const env = createMockEnv();
  for (const retiredDir of ['/zh/agents/', '/zh/agents', '/en/agents/', '/en/agents', '/agents/', '/agents']) {
    const res = await worker.fetch(new Request(`https://getecoback.com${retiredDir}`), env, ctx);
    assert.equal(res.status, 410, retiredDir);
    assert.equal(res.headers.get('x-robots-tag'), 'noindex', retiredDir);
  }
  for (const retiredDoc of ['/en/agents/cbam-supplier-data.html', '/zh/agents/eudr-geolocation-evidence.html', '/agents/compliance.html']) {
    const goneDoc = await worker.fetch(new Request(`https://getecoback.com${retiredDoc}`), env, ctx);
    assert.equal(goneDoc.status, 410, retiredDoc);
    assert.equal(goneDoc.headers.get('x-robots-tag'), 'noindex', retiredDoc);
    assert.equal(goneDoc.headers.get('set-cookie'), null, retiredDoc);
  }
});
