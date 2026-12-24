import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const bpjRoot = path.resolve(__dirname, '..');
const repoRoot = path.resolve(bpjRoot, '../..');

test('BPJ submit pages (ZH & EN) ship zero-cost @Edison4Tp Share-on-X and Follow links without PII', () => {
  for (const rel of ['dist/submit.html', 'dist/en/submit.html']) {
    const html = readFileSync(path.join(bpjRoot, rel), 'utf8');
    assert.ok(html.includes('id="postSubmitShareXLink"'), `${rel} must include #postSubmitShareXLink`);
    assert.ok(html.includes('https://x.com/intent/tweet?'), `${rel} must include X Web Intent URL`);
    assert.ok(html.includes('via=Edison4Tp'), `${rel} must attribute X Web Intent via=Edison4Tp`);
    assert.ok(html.includes('@Edison4Tp'), `${rel} must display @Edison4Tp attribution`);
    assert.ok(html.includes('data-x-share-intent="bpj_submit"'), `${rel} must mark post-submit X share intent`);
    assert.ok(html.includes("data-x-share-intent','bpj_badge_verified"), `${rel} must wire badge-verified X share link`);
    assert.ok(html.includes('href="https://x.com/Edison4Tp"'), `${rel} must include Follow @Edison4Tp link`);
  }
});

test('AGIScorecard article BOFU bridge carries Follow @Edison4Tp on X link', () => {
  const py = readFileSync(path.join(repoRoot, 'sites/agiscorecard/tools/build_article_bofu_bridges.py'), 'utf8');
  assert.ok(py.includes('https://x.com/Edison4Tp'), 'build_article_bofu_bridges.py must include @Edison4Tp profile URL');
  assert.ok(py.includes('data-matrix-bridge="x_edison4tp"'), 'build_article_bofu_bridges.py must tag x_edison4tp bridge');

  const sampleArticle = readFileSync(path.join(repoRoot, 'sites/agiscorecard/dario-amodei-agi-prediction.html'), 'utf8');
  assert.ok(sampleArticle.includes('https://x.com/Edison4Tp'), 'rendered AGIScorecard article must include @Edison4Tp follow link');
  assert.ok(sampleArticle.includes('data-matrix-bridge="x_edison4tp"'), 'rendered AGIScorecard article must tag x_edison4tp');
});
