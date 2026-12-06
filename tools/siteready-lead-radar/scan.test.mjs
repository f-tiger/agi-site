import test from 'node:test';
import assert from 'node:assert/strict';
import {
  DEFAULT_SUBREDDITS,
  matchKeywords,
  isSafePublicUrl,
  extractExternalUrls,
  filterPosts,
  analyzeHtmlDom,
  inspectSiteUrl,
  runLeadRadar,
} from './scan.mjs';

test('supports all 6 required subreddits and matches exact compliance/AI-search keywords without false positives', () => {
  assert.deepEqual(DEFAULT_SUBREDDITS, ['shopify', 'webflow', 'wordpress', 'ecommerce', 'accessibility', 'webdev']);
  assert.deepEqual(
    matchKeywords('Preparing our Shopify theme for EAA, BFSG, WCAG 2.2, ADA lawsuit risk, accessiBe removal, llms.txt and AI search'),
    ['EAA', 'BFSG', 'WCAG', 'accessiBe', 'ADA', 'llms.txt', 'AI search']
  );
  // False-positive guard: words like Canada, adapter, headache must not match ADA or EAA
  assert.deepEqual(matchKeywords('Shipping from Canada with a USB power adapter gave me a headache'), []);
});

test('SSRF and platform domain filter rejects private IPs and Reddit/doc links while extracting real merchant sites', () => {
  assert.equal(isSafePublicUrl('https://acme-outdoor-gear.de/products/tent'), true);
  assert.equal(isSafePublicUrl('http://127.0.0.1:8080/admin'), false);
  assert.equal(isSafePublicUrl('http://169.254.169.254/latest/meta-data'), false);
  assert.equal(isSafePublicUrl('https://192.168.1.10/'), false);
  assert.equal(isSafePublicUrl('https://localhost/test'), false);
  assert.equal(isSafePublicUrl('https://user:secret@acme-outdoor-gear.de/'), false);

  const urls = extractExternalUrls({
    is_self: true,
    selftext:
      'We got an EAA / BFSG notice on https://acme-outdoor-gear.de/collections/all). Reference: https://www.w3.org/TR/WCAG22/ and https://www.reddit.com/r/shopify/comments/abc and http://10.0.0.5/internal.',
  });
  assert.deepEqual(urls, ['https://acme-outdoor-gear.de/collections/all']);
});

test('analyzeHtmlDom extracts 2 concrete verifiable DOM / llms.txt issues accurately', () => {
  const brokenHtml = `<!doctype html>
<html>
  <head><title>Acme Store</title></head>
  <body>
    <h1>Winter Jackets</h1>
    <h3>Featured Parka</h3>
    <img src="/assets/hero-parka.webp">
    <button class="cart-toggle"><svg viewBox="0 0 24 24"></svg></button>
  </body>
</html>`;
  const findings = analyzeHtmlDom(brokenHtml, { llmsTxtStatus: 404, keywords: ['EAA', 'WCAG'] });
  assert.equal(findings.length, 2);
  assert.match(findings[0], /`<html>`.*`lang`/);
  assert.match(findings[1], /`<img>`.*`alt`.*hero-parka\.webp/);

  const aiHtml = `<!doctype html><html lang="en"><head><title>Docs</title></head><body><h1>Docs</h1><h2>API</h2></body></html>`;
  const aiFindings = analyzeHtmlDom(aiHtml, { llmsTxtStatus: 404, keywords: ['llms.txt', 'AI search'] });
  assert.equal(aiFindings.length, 2);
  assert.match(aiFindings[0], /`\/llms\.txt`.*HTTP 404/);
  assert.match(aiFindings[1], /`application\/ld\+json`/);
});

test('end-to-end runLeadRadar filters 24h posts, runs read-only inspection or remote API fallback, and renders engineer Markdown', async () => {
  const nowSec = 1_800_000_000;
  const redditPayload = {
    data: {
      children: [
        {
          data: {
            id: 'fresh_eaa_post',
            subreddit: 'shopify',
            author: 'berlin_merchant',
            created_utc: nowSec - 3600,
            permalink: '/r/shopify/comments/fresh_eaa_post/bfsg_eaa_check/',
            is_self: true,
            title: 'Need honest BFSG / EAA and WCAG feedback on our German store (ditching accessiBe)',
            selftext: 'Can someone check https://nordic-brew-shop.de/ before June enforcement? Also curious about llms.txt.',
          },
        },
        {
          data: {
            id: 'stale_post',
            subreddit: 'shopify',
            author: 'old_poster',
            created_utc: nowSec - 40 * 3600,
            permalink: '/r/shopify/comments/stale_post/old_wcag/',
            is_self: true,
            title: 'Old WCAG question',
            selftext: 'https://old-example-store.de/',
          },
        },
        {
          data: {
            id: 'stickied_mod',
            subreddit: 'shopify',
            stickied: true,
            created_utc: nowSec - 600,
            title: 'Weekly WCAG megathread',
            selftext: '',
          },
        },
      ],
    },
  };

  const calls = [];
  const mockFetch = async (url, init = {}) => {
    calls.push({ url: String(url), method: init.method || 'GET' });
    if (String(url).includes('reddit.com/r/shopify/new.json')) {
      return new Response(JSON.stringify(redditPayload), {
        status: 200,
        headers: { 'content-type': 'application/json' },
      });
    }
    if (String(url).startsWith('https://siteready.agiscorecard.com/api/scan')) {
      return new Response('Not Found', { status: 404, headers: { 'content-type': 'text/plain' } });
    }
    if (String(url) === 'https://nordic-brew-shop.de/') {
      const html = `<!doctype html><html lang="de"><head><title>Nordic Brew</title></head><body><h1>Kaffee</h1><h3>Filter</h3><button><svg></svg></button></body></html>`;
      return new Response(html, { status: 200, headers: { 'content-type': 'text/html; charset=utf-8' } });
    }
    if (String(url) === 'https://nordic-brew-shop.de/llms.txt') {
      return new Response('Not Found', { status: 404, headers: { 'content-type': 'text/plain' } });
    }
    return new Response(JSON.stringify({ data: { children: [] } }), {
      status: 200,
      headers: { 'content-type': 'application/json' },
    });
  };

  const result = await runLeadRadar({
    subreddits: ['shopify', 'webdev'],
    hours: 24,
    useRemoteApi: true,
    fetchImpl: mockFetch,
    nowSec,
  });

  assert.equal(calls.every((c) => c.method === 'GET'), true, '100% read-only GET requests');
  assert.equal(result.errors.length, 0);
  assert.equal(result.leads.length, 1);
  assert.equal(result.leads[0].post.id, 'fresh_eaa_post');
  assert.equal(result.leads[0].inspection.findings.length, 2);
  assert.match(result.leads[0].inspection.findings[0], /`<button>`.*`aria-label`/);
  assert.match(result.leads[0].inspection.findings[1], /`<h1>`.*`<h3>`/);
  assert.match(result.markdown, /https:\/\/www\.reddit\.com\/r\/shopify\/comments\/fresh_eaa_post\/bfsg_eaa_check\//);
  assert.match(result.markdown, /nordic-brew-shop\.de/);
  assert.match(result.markdown, /严禁接入自动群发机器人/);

  // Verify remote API path when structured findings are returned
  const apiInspection = await inspectSiteUrl('https://nordic-brew-shop.de/', {
    useRemoteApi: true,
    fetchImpl: async () =>
      new Response(
        JSON.stringify({
          findings: ['Missing aria-label on 3 header icon buttons', 'Root /llms.txt returned HTTP 404'],
        }),
        { status: 200, headers: { 'content-type': 'application/json' } }
      ),
  });
  assert.equal(apiInspection.source, 'siteready-api');
  assert.deepEqual(apiInspection.findings, [
    'Missing aria-label on 3 header icon buttons',
    'Root /llms.txt returned HTTP 404',
  ]);
});
