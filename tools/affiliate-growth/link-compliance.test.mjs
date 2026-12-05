import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {scanPage, scanSite} from './link-compliance.mjs';

const de = body => `<html lang="de"><body>${body}<p>* Als Amazon-Partner verdiene ich an qualifizierten Verkäufen.</p></body></html>`;
const en = body => `<html lang="en"><body>${body}<p>As an Amazon Associate I earn from qualifying purchases.</p></body></html>`;
const a = (href, rel = 'nofollow sponsored noopener', extra = ' target="_blank"') => `<a href="${href}" rel="${rel}"${extra}>Aktuellen Preis &amp; Verfügbarkeit auf Amazon.de prüfen *</a>`;
const rules = r => r.issues.map(i => i.rule).sort();

test('clean German and English pages pass', () => {
  assert.deepEqual(rules(scanPage('x.html', de(a('https://www.amazon.de/dp/B0D2Q8DF1M?tag=getecoback-21')), {site: 'eco', strictPrice: true})), []);
  assert.deepEqual(rules(scanPage('x.html', en(a('https://www.amazon.com/s?k=Really%20Useful%20Box%204L&amp;tag=ecoback0d-20')), {site: 'tds'})), []);
});

test('mixed, missing and duplicate tags fail', () => {
  assert.deepEqual(rules(scanPage('x.html', de(a('https://www.amazon.com/dp/B000KN4DQ4?tag=getecoback-21')), {site: 'eco'})), ['mixed-tag']);
  assert.deepEqual(rules(scanPage('x.html', de(a('https://www.amazon.de/dp/B0D2Q8DF1M')), {site: 'eco'})), ['untagged']);
  assert.deepEqual(rules(scanPage('x.html', de(a('https://www.amazon.de/dp/B0D2Q8DF1M?tag=getecoback-21&amp;tag=x-21')), {site: 'eco'})), ['duplicate-tag']);
  assert.deepEqual(rules(scanPage('x.html', de(a('https://www.amazon.de/s?k=&amp;tag=getecoback-21')), {site: 'eco'})), ['empty-search']);
  assert.deepEqual(rules(scanPage('x.html', de(a('https://www.amazon.de/dp/b0d2?tag=getecoback-21')), {site: 'eco'})), ['malformed-asin']);
});

test('rel, disclosure and market pairing are enforced', () => {
  assert.deepEqual(rules(scanPage('x.html', de(a('https://www.amazon.de/dp/B0D2Q8DF1M?tag=getecoback-21', 'nofollow'))), {site: 'eco'}), ['rel-noopener', 'rel-sponsored']);
  assert.deepEqual(rules(scanPage('x.html', `<html lang="de"><body>${a('https://www.amazon.de/dp/B0D2Q8DF1M?tag=getecoback-21')}</body></html>`, {site: 'eco'})), ['missing-disclosure']);
  assert.deepEqual(rules(scanPage('x.html', en(a('https://www.amazon.de/s?k=Vitrine&amp;tag=getecoback-21')), {site: 'tds'})), ['market-mismatch']);
  assert.deepEqual(rules(scanPage('x.html', de(a('https://www.amazon.com/s?k=box&amp;tag=ecoback0d-20')), {site: 'tds'})), ['market-mismatch']);
  const enNoStatement = `<html lang="en"><body>${a('https://www.amazon.com/s?k=box&amp;tag=ecoback0d-20')}<p>Amazon Associate links.</p></body></html>`;
  assert.deepEqual(rules(scanPage('x.html', enNoStatement, {site: 'tds'})), ['missing-en-associate-statement']);
});

test('static prices beside CTAs fail on strict pages; running costs and dated live prices do not', () => {
  const priced = de('<p>Comfee MDDF-20DEN7 · ca. 150–200 €</p>' + a('https://www.amazon.de/dp/B07KJX6RDK?tag=getecoback-21'));
  assert.deepEqual(rules(scanPage('x.html', priced, {site: 'eco', strictPrice: true})), ['hardcoded-price']);
  assert.deepEqual(rules(scanPage('x.html', priced, {site: 'eco', strictPrice: false})), []);
  const running = de('<p>Ein 300-Watt-Gerät kostet bei 0,30 €/kWh rund 0,09 € pro Stunde.</p>' + a('https://www.amazon.de/dp/B07KJX6RDK?tag=getecoback-21'));
  assert.deepEqual(rules(scanPage('x.html', running, {site: 'eco', strictPrice: true})), []);
  const live = de('<span data-eb-live="1">199,00 € · Stand 2026-12-04</span>' + a('https://www.amazon.de/dp/B07KJX6RDK?tag=getecoback-21'));
  assert.deepEqual(rules(scanPage('x.html', live, {site: 'eco', strictPrice: true})), []);
});

test('scripts, comments, help pages and foreign stores are handled', () => {
  const html = de('<script>var u="https://www.amazon.de/s?k="+q;</script><!-- <a href="https://www.amazon.com/x"> -->'
    + '<a href="https://www.amazon.de/gp/help/customer/display.html?nodeId=1">Hilfe</a>'
    + '<a href="https://www.amazon.co.uk/dp/B0D2Q8DF1M" rel="sponsored">UK</a>');
  assert.deepEqual(rules(scanPage('x.html', html, {site: 'eco'})), []);
  assert.deepEqual(rules(scanPage('x.html', de('<a href="https://www.amazon.co.uk/dp/B0D2Q8DF1M?tag=getecoback-21" rel="sponsored">UK</a>'), {site: 'eco'})), ['foreign-store-tag']);
});

test('scanSite walks a tree and summarises by rule', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'aff-'));
  fs.mkdirSync(path.join(dir, 'guide'));
  fs.writeFileSync(path.join(dir, 'guide/ok.html'), de(a('https://www.amazon.de/dp/B0D2Q8DF1M?tag=getecoback-21')));
  fs.writeFileSync(path.join(dir, 'bad.html'), de(a('https://www.amazon.de/dp/B0D2Q8DF1M?tag=ecoback0d-20')));
  const r = scanSite(dir, {site: 'eco'});
  assert.equal(r.totals.pages, 2); assert.equal(r.totals.links, 2); assert.deepEqual(r.byRule, {'mixed-tag': 1});
});
