import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {HIBERNATED_HTML_CACHE_CONTROL} from './edge-html-cache.mjs';

const ROOT = resolve(import.meta.dirname, '../..');
const HUMAN_UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';

const D1_FROZEN = [
  {site: 'after35', host: '35.agiscorecard.com', worker: 'sites/after35/worker.js'},
  {site: 'learn', host: 'learn.agiscorecard.com', worker: 'sites/learn/worker.js'},
  {site: 'fanzha', host: 'fanzha.agiscorecard.com', worker: 'sites/fanzha/worker.js'},
  {site: 'firstjob', host: 'firstjob.agiscorecard.com', worker: 'sites/firstjob/worker.js'},
  {site: 'codeword', host: 'codeword.agiscorecard.com', worker: 'sites/codeword/worker.js'},
  {site: 'powerbill', host: 'powerbill.agiscorecard.com', worker: 'sites/powerbill/worker.js'},
  {site: 'goldrush', host: 'goldrush.agiscorecard.com', worker: 'sites/goldrush/worker.js'},
  {site: 'gridlings', host: 'play.agiscorecard.com', worker: 'sites/gridlings/worker.js'},
  {site: 'gamesledger', host: 'games.agiscorecard.com', worker: 'sites/gamesledger/worker.js'},
];

function stripJsonc(text) {
  return text.replace(/("(?:\\.|[^"\\])*")|\/\/[^\n]*|\/\*[\s\S]*?\*\//g, (m, s) => s || '');
}

test('all 9 D1-backed frozen subsites enable HIBERNATE_PV=1 in valid wrangler.jsonc', () => {
  for (const {site} of D1_FROZEN) {
    const raw = readFileSync(resolve(ROOT, 'sites', site, 'wrangler.jsonc'), 'utf8');
    const cfg = JSON.parse(stripJsonc(raw));
    assert.equal(cfg.vars?.HIBERNATE_PV, '1', `${site}/wrangler.jsonc must set vars.HIBERNATE_PV="1"`);
  }
});

test('HIBERNATE_PV=1 stops per-HTML D1 writes and stamps 1h edge HTML cache across D1 frozen Workers', async () => {
  for (const {site, host, worker} of D1_FROZEN) {
    const mod = await import(resolve(ROOT, worker));
    const writes = [];
    const mockDb = {
      prepare(sql) {
        return {
          bind(...args) {
            return {
              async run() { writes.push({sql, args}); return {success: true}; },
              async all() { return {results: []}; },
              async first() { return null; },
            };
          },
          async run() { writes.push({sql, args: []}); return {success: true}; },
          async all() { return {results: []}; },
          async first() { return null; },
        };
      },
    };
    const env = {
      HIBERNATE_PV: '1',
      EV: mockDb,
      EVENTS: mockDb,
      ASSETS: {
        async fetch() {
          return new Response('<!doctype html><html><body><h1>ok</h1></body></html>', {
            status: 200,
            headers: {'content-type': 'text/html; charset=utf-8'},
          });
        },
      },
    };
    const pending = [];
    const ctx = {waitUntil: p => pending.push(p)};
    const req = new Request(`https://${host}/`, {
      method: 'GET',
      headers: {'user-agent': HUMAN_UA, accept: 'text/html'},
    });
    const res = await mod.default.fetch(req, env, ctx);
    await Promise.all(pending);
    assert.equal(res.status, 200, site);
    assert.equal(res.headers.get('cache-control'), HIBERNATED_HTML_CACHE_CONTROL, `${site} missing 1h edge HTML cache`);
    assert.equal(writes.length, 0, `${site} unexpectedly executed ${writes.length} D1 writes under HIBERNATE_PV=1`);
  }
});
