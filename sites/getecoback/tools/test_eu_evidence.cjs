const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {test} = require('node:test');

const site = path.join(__dirname, '../site');
const retiredFiles = [
  'agents/compliance.html',
  'en/agents/compliance.html',
  'en/agents/cbam-supplier-data.html',
  'en/agents/cbam-supplier-data.md',
  'en/agents/eudr-geolocation-evidence.html',
  'en/agents/eudr-geolocation-evidence.md',
  'zh/agents/cbam-supplier-data.html',
  'zh/agents/cbam-supplier-data.md',
  'zh/agents/eudr-geolocation-evidence.html',
  'zh/agents/eudr-geolocation-evidence.md',
  'downloads/cbam-supplier-request-en.txt',
  'downloads/cbam-supplier-request-zh.txt',
  'css/eu-evidence.css',
  'js/eu-evidence.js',
];

test('Retired self-hosted CBAM, EUDR and Chinese compliance files stay physically absent', () => {
  for (const rel of retiredFiles) {
    assert.equal(fs.existsSync(path.join(site, rel)), false, `Retired file resurfaced: ${rel}`);
  }
  assert.equal(fs.existsSync(path.join(site, 'zh')), false, 'site/zh directory must not exist');
  for (const page of ['index.html', 'en/index.html', 'tools.html', 'sitemap.xml']) {
    const p = path.join(site, page);
    if (!fs.existsSync(p)) continue;
    const txt = fs.readFileSync(p, 'utf8');
    assert.ok(!/cbam-supplier-data|eudr-geolocation-evidence|\/agents\/compliance\.html|\/zh\/agents\//i.test(txt), `${page} still references retired CBAM/EUDR/compliance paths`);
  }
});

test('Worker returns 410 Gone with X-Robots-Tag: noindex and zero Set-Cookie for retired CBAM/EUDR paths', async () => {
  const {default: worker} = await import(path.join(__dirname, '../src/worker.js'));
  const env = {
    ASSETS: {
      async fetch() {
        return new Response('not found', {status: 404});
      },
    },
  };
  const ctx = {waitUntil() {}, passThroughOnException() {}};
  const gonePaths = [
    '/en/agents/cbam-supplier-data.html',
    '/en/agents/cbam-supplier-data',
    '/en/agents/eudr-geolocation-evidence.html',
    '/zh/agents/cbam-supplier-data.html',
    '/zh/agents/eudr-geolocation-evidence.html',
    '/en/agents/compliance.html',
    '/agents/compliance.html',
    '/downloads/cbam-supplier-request-en.txt',
    '/downloads/cbam-supplier-request-zh.txt',
  ];
  for (const p of gonePaths) {
    const res = await worker.fetch(new Request(`https://getecoback.com${p}`), env, ctx);
    assert.equal(res.status, 410, `${p} must return 410 Gone`);
    assert.match(res.headers.get('x-robots-tag') || '', /noindex/i, `${p} must include X-Robots-Tag: noindex`);
    assert.equal(res.headers.get('set-cookie'), null, `${p} must never emit Set-Cookie`);
  }
});
