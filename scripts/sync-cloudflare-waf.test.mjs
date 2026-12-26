import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {
  DEFAULT_DOMAINS, PERMISSION_HINT, PHASE, RULE_SPECS, buildRules, evaluate, expressionFor,
  mergeRules, parseArgs, planLimit, run, sameRules
} from './sync-cloudflare-waf.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));
const MAC = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36';
const LINUX_116 = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36';
const LINUX_143 = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36';
const ANDROID_116 = 'Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Mobile Safari/537.36';

test('three owned rules are generated in order with free-plan syntax', () => {
  const rules = buildRules();
  assert.deepEqual(rules.map(r => r.description), ['01-Allow-AI-Search-And-Probes', '02-Block-EmptyUA-And-Scanners', '03-Challenge-Chrome116-And-CloudASN']);
  assert.deepEqual(rules.map(r => r.action), ['skip', 'block', 'managed_challenge']);
  assert.deepEqual(rules[0].action_parameters, {ruleset: 'current'});
  for (const r of rules) {
    assert.ok(r.expression.length < 4096, r.description);
    assert.doesNotMatch(r.expression, /\bmatches\b|~/, 'regex operators need Business/WAF Advanced');
    let depth = 0;
    for (const c of r.expression) { depth += c === '(' ? 1 : c === ')' ? -1 : 0; assert.ok(depth >= 0); }
    assert.equal(depth, 0, r.description);
  }
  assert.match(rules[0].expression, /^\(cf\.client\.bot\) or \(http\.user_agent contains "GPTBot"\)/);
  for (const t of ['OAI-SearchBot', 'ChatGPT-User', 'ClaudeBot', 'PerplexityBot', 'Google-Extended', 'FleetAnalyticsProbe', '"__probe=1"', '"/api/webhooks/"', '"/.well-known/"', '"/llms.txt"', '"/llms-full.txt"', '"/robots.txt"', '"/sitemap.xml"', '"/api/mcp"', '"/mcp"']) assert.ok(rules[0].expression.includes(t), t);
  assert.match(rules[1].expression, /^\(http\.user_agent eq ""\)/);
  for (const t of ['HeadlessChrome', 'Playwright', 'Puppeteer', 'PhantomJS', 'Selenium', 'python-requests', 'Go-http-client', 'Scrapy', 'Bytespider', 'PetalBot', '"/wp-"', '".php"', '"/.env"', '"/.git"']) assert.ok(rules[1].expression.includes(t), t);
  assert.ok(rules[2].expression.includes('(http.user_agent contains "Chrome/116.")'));
  assert.ok(rules[2].expression.includes('(http.user_agent contains "Linux x86_64" and http.user_agent contains "Chrome/11")'));
  assert.ok(rules[2].expression.endsWith('(ip.src.asnum in {15169 396982 16509 14618 14061 24940 16276 20473 63949 45102 132203})'));
});

test('evaluation order: verified bots and probes skip, scanners block, legacy/cloud challenge', () => {
  // Verified Googlebot from Google's own ASN must never be challenged.
  assert.equal(evaluate({ua: 'Mozilla/5.0 (compatible; Googlebot/2.1)', asn: 15169, verifiedBot: true}), 'skip');
  assert.equal(evaluate({ua: 'Mozilla/5.0 FleetAnalyticsProbe/1.0 (release verification)', asn: 396982}), 'skip');
  assert.equal(evaluate({ua: MAC, query: 'x=1&__probe=1', asn: 16509}), 'skip');
  assert.equal(evaluate({ua: 'GPTBot/1.2', path: '/wp-login.php'}), 'skip', 'first match wins (documented spoofing limit)');
  for (const path of [
    '/mcp', '/mcp/v1', '/api/mcp', '/api/skillshield/mcp', '/api/tradetwin/webhook', '/api/pack/webhook',
    '/api/webhook', '/api/webhooks/creem', '/.well-known/mcp.json', '/llms.txt',
    '/sitemap-eu-scorecards.xml', '/feed.xml', '/atom.xml', '/api/badge',
    '/api/scorecard/badge/shengmilo-bikes.com.svg', '/api/public/fleet-promo-feed',
    '/01/04012345678903/21/SN01', '/p/brand/sku', '/api/internal/gtm-telemetry'
  ]) {
    assert.equal(evaluate({ua: '', path, asn: 16509}), 'skip', path);
  }
  for (const ua of ['github-camo (a1b2c3d4)', 'Twitterbot/1.0', 'LinkedInBot/1.0', 'Slackbot-LinkExpanding 1.0', 'Discordbot/2.0', 'TelegramBot (like TwitterBot)', 'facebookexternalhit/1.1']) {
    assert.equal(evaluate({ua, path: '/vs/profound', asn: 16509}), 'skip', ua);
  }
  for (const ua of ['', 'Mozilla/5.0 HeadlessChrome/131.0', 'python-requests/2.32', 'Go-http-client/1.1', 'Scrapy/2.11', 'Mozilla/5.0 (compatible; Bytespider)', 'PetalBot']) assert.equal(evaluate({ua}), 'block', ua);
  for (const path of ['/wp-admin/', '/index.php', '/.env', '/.git/config']) assert.equal(evaluate({ua: MAC, path}), 'block', path);
  assert.equal(evaluate({ua: LINUX_116}), 'managed_challenge');
  assert.equal(evaluate({ua: ANDROID_116}), 'managed_challenge', 'Chrome/116. is challenged on every platform as specified');
  assert.equal(evaluate({ua: 'Mozilla/5.0 (X11; Linux x86_64) Chrome/119.0.0.0'}), 'managed_challenge');
  assert.equal(evaluate({ua: MAC, asn: 14061}), 'managed_challenge');
  assert.equal(evaluate({ua: MAC, asn: 4134}), 'none');
  assert.equal(evaluate({ua: LINUX_143, asn: 7922}), 'none');
  assert.equal(evaluate({ua: MAC, path: '/skillshield'}), 'none');
});

test('every registered MCP remote and repo payment webhook is skipped', () => {
  const tracked = execFileSync('git', ['ls-files'], {cwd: root, encoding: 'utf8'}).split('\n');
  const remotes = tracked.filter(f => /(^|\/)server\.json$/.test(f)).flatMap(f => JSON.parse(readFileSync(root + f, 'utf8')).remotes || []);
  assert.ok(remotes.length >= 8, 'found ' + remotes.length);
  for (const {url} of remotes) assert.equal(evaluate({ua: 'mcp-client', path: new URL(url).pathname, asn: 396982}), 'skip', url);
  const sources = ['sites/buysomething/worker.js', 'sites/localebatch/src/worker.mjs'].map(f => readFileSync(root + f, 'utf8')).join('\n');
  const hooks = [...new Set([...sources.matchAll(/["'](\/api\/[\w/-]*webhook)["']/g)].map(m => m[1]))];
  assert.ok(hooks.length >= 3, hooks.join());
  for (const path of hooks) assert.equal(evaluate({ua: 'Creem-Webhook/1.0', path, asn: 16509}), 'skip', path);
});

test('external distribution surfaces, social unfurlers, GitHub camo badges, IndexNow keys, and founder preflight skip cloud-ASN challenge', () => {
  // Every IndexNow key file tracked anywhere in the repo must never be challenged on AWS/GCP/Azure ASNs.
  const tracked = execFileSync('git', ['ls-files', 'sites'], {cwd: root, encoding: 'utf8'}).split('\n').filter(Boolean);
  const keyFiles = [...new Set(
    tracked
      .map(f => f.split('/').at(-1))
      .filter(name => /^[0-9a-f]{32}\.txt$/.test(name))
      .map(name => '/' + name)
  )];
  const bpjKey = '/' + readFileSync(root + 'sites/baipiaoji/data/indexnow-key.txt', 'utf8').trim() + '.txt';
  keyFiles.push(bpjKey);
  assert.ok(keyFiles.length >= 6, keyFiles.join());
  for (const path of keyFiles) {
    assert.equal(evaluate({ua: 'Mozilla/5.0 (compatible; IndexNow/1.0)', path, asn: 16509}), 'skip', path);
    assert.equal(evaluate({ua: 'node', path, asn: 15169}), 'skip', path);
  }

  // Public agent/skill/dataset/RSS/badge/OG/preflight paths must return skip even for bare curl on cloud ASNs.
  for (const path of [
    '/badge/agi-2027.svg', '/badge/scorecard.svg', '/og-image.png',
    '/skill.md', '/SKILL.md', '/for-agents.md', '/use-cases.json', '/use-cases.md',
    '/use-cases-feed.xml', '/feed.xml', '/data.json', '/pricing.md', '/limits.json',
    '/api/audit', '/api/preflight-preview'
  ]) {
    assert.equal(evaluate({ua: 'curl/8.5.0', path, asn: 15169}), 'skip', path);
  }

  // Social unfurlers, GitHub camo proxy, and BaiPiaoJi preflight Worker on AWS/GCP must skip challenge on HTML pages too.
  for (const ua of [
    'Mozilla/5.0 (compatible; Redditbot/1.0; +http://www.reddit.com/feedback)',
    'Twitterbot/1.0',
    'Slackbot-LinkExpanding 1.0 (+https://api.slack.com/robots)',
    'Mozilla/5.0 (compatible; Discordbot/2.0; +https://discordapp.com)',
    'TelegramBot (like TwitterBot)',
    'LinkedInBot/1.0',
    'WhatsApp/2.24.1',
    'facebookexternalhit/1.1',
    'github-camo (a1b2c3d4)',
    'baipiaoji-submit-preflight/1.0 (FleetAnalyticsProbe/1.0)',
    'bpj-ci-selfcheck/1.0'
  ]) {
    assert.equal(evaluate({ua, path: '/tariff-shock-index.html', asn: 16509}), 'skip', ua);
  }
});

test('no shipped public path is blocked by the scanner path patterns', () => {
  const block = RULE_SPECS[1];
  const files = execFileSync('git', ['ls-files', 'sites'], {cwd: root, encoding: 'utf8'}).split('\n').filter(Boolean)
    .filter(f => !/(^|\/)\.(?:git|github|gitignore)(\/|$)/.test(f) && !f.includes('/node_modules/'));
  assert.ok(files.length > 1000);
  for (const f of files) {
    const path = '/' + f.split('/').slice(2).join('/');
    assert.equal(block.pathContains.some(p => path.includes(p)), false, f);
  }
});

test('merge keeps foreign rules after owned ones, replaces owned prefixes and is idempotent', () => {
  const foreign = {id: 'a1', ref: 'a1', version: '3', last_updated: 'x', description: 'Geo block', expression: '(ip.src.country eq "XX")', action: 'block', enabled: true};
  const stale = {id: 'b2', ref: 'b2', description: '02-old scanner rule', expression: '(http.user_agent eq "x")', action: 'block', enabled: true};
  const merged = mergeRules([foreign, stale]);
  assert.deepEqual(merged.map(r => r.description), [...buildRules().map(r => r.description), 'Geo block']);
  assert.deepEqual(merged.at(-1), {ref: 'a1', description: 'Geo block', expression: '(ip.src.country eq "XX")', action: 'block', enabled: true});
  assert.ok(sameRules(mergeRules(merged), merged));
  assert.ok(!sameRules([foreign, stale], merged));
});

test('plan limits and argument parsing', () => {
  assert.equal(planLimit({plan: {legacy_id: 'free'}}), 5);
  assert.equal(planLimit({plan: {legacy_id: 'pro'}}), 20);
  assert.equal(planLimit({plan: {name: 'Business Website'}}), 100);
  assert.equal(planLimit({}), 5);
  assert.deepEqual(parseArgs([]).domains, DEFAULT_DOMAINS);
  assert.deepEqual(DEFAULT_DOMAINS, ['agiscorecard.com', 'baipiaoji.com', 'getecoback.com', 'thedollscout.com']);
  assert.deepEqual(parseArgs(['--dry-run', '--domains=AgiScorecard.com, baipiaoji.com,baipiaoji.com']), {dryRun: true, strict: false, domains: ['agiscorecard.com', 'baipiaoji.com']});
  assert.throws(() => parseArgs(['--domains=']));
  assert.throws(() => parseArgs(['--domains=bad_domain']));
  assert.throws(() => parseArgs(['--force']));
});

function mockApi({entry = null, plan = 'free', status = {}} = {}) {
  const calls = [];
  const fetchImpl = async (url, init = {}) => {
    const path = url.replace('https://api.cloudflare.com/client/v4', '');
    const method = init.method || 'GET';
    calls.push({method, path, body: init.body ? JSON.parse(init.body) : undefined, auth: init.headers.Authorization});
    const forced = Object.entries(status).find(([prefix]) => (method + ' ' + path).startsWith(prefix));
    if (forced) return new Response(JSON.stringify({success: false, errors: [{code: 10000, message: 'Authentication error'}]}), {status: forced[1]});
    let result;
    if (path.startsWith('/zones?name=')) {
      const name = new URL('https://x' + path).searchParams.get('name');
      result = [{id: 'zone-' + name, name, plan: {legacy_id: plan}}];
    } else if (path.endsWith(`/rulesets/phases/${PHASE}/entrypoint`) && method === 'GET') {
      if (!entry) return new Response(JSON.stringify({success: false, errors: [{code: 10003, message: 'not found'}]}), {status: 404});
      result = {id: 'rs', rules: entry};
    } else result = {id: 'rs', rules: init.body ? JSON.parse(init.body).rules : []};
    return new Response(JSON.stringify({success: true, result}), {status: 200});
  };
  return {calls, fetchImpl};
}
const quiet = () => {};
async function runJson(argv, opts) {
  let out = '';
  const code = await run(argv, {log: s => { out += s; }, warn: quiet, ...opts});
  return {code, out: JSON.parse(out)};
}

test('sync creates, updates and then reports unchanged without writing', async () => {
  const api = mockApi();
  const created = await runJson(['--domains=agiscorecard.com'], {env: {CLOUDFLARE_API_TOKEN: 't'}, fetchImpl: api.fetchImpl});
  assert.equal(created.code, 0);
  assert.equal(created.out.results[0].status, 'created');
  const post = api.calls.find(c => c.method === 'POST');
  assert.equal(post.path, '/zones/zone-agiscorecard.com/rulesets');
  assert.equal(post.body.phase, PHASE);
  assert.equal(post.auth, 'Bearer t');

  const foreign = {id: 'f', ref: 'f', description: 'Keep me', expression: '(http.host eq "x")', action: 'block', enabled: true};
  const api2 = mockApi({entry: [foreign]});
  const updated = await runJson(['--domains=baipiaoji.com'], {env: {CLOUDFLARE_API_TOKEN: 't'}, fetchImpl: api2.fetchImpl});
  assert.equal(updated.out.results[0].status, 'updated');
  const put = api2.calls.find(c => c.method === 'PUT');
  assert.deepEqual(put.body.rules.map(r => r.description), ['01-Allow-AI-Search-And-Probes', '02-Block-EmptyUA-And-Scanners', '03-Challenge-Chrome116-And-CloudASN', 'Keep me']);

  const api3 = mockApi({entry: put.body.rules.map((r, i) => ({...r, id: 'id' + i, version: '1'}))});
  const same = await runJson(['--domains=baipiaoji.com'], {env: {CLOUDFLARE_API_TOKEN: 't'}, fetchImpl: api3.fetchImpl});
  assert.equal(same.out.results[0].status, 'unchanged');
  assert.equal(api3.calls.filter(c => c.method !== 'GET').length, 0);
});

test('dry-run never writes; free-plan limit refuses before writing', async () => {
  const api = mockApi({entry: [{description: 'Other', expression: '(1)', action: 'block'}]});
  const dry = await runJson(['--dry-run'], {env: {CLOUDFLARE_API_TOKEN: 't'}, fetchImpl: api.fetchImpl});
  assert.equal(dry.code, 0);
  assert.deepEqual(dry.out.results.map(r => r.domain), DEFAULT_DOMAINS);
  assert.ok(dry.out.results.every(r => r.status === 'would-update'));
  assert.equal(api.calls.filter(c => c.method !== 'GET').length, 0);

  const many = ['a', 'b', 'c'].map(d => ({description: 'Other ' + d, expression: '(1)', action: 'block'}));
  const full = mockApi({entry: many});
  const over = await runJson(['--domains=getecoback.com'], {env: {CLOUDFLARE_API_TOKEN: 't'}, fetchImpl: full.fetchImpl});
  assert.equal(over.code, 1);
  assert.equal(over.out.results[0].status, 'over-limit');
  assert.equal(full.calls.filter(c => c.method !== 'GET').length, 0);
  const pro = mockApi({entry: many, plan: 'pro'});
  assert.equal((await runJson(['--domains=getecoback.com'], {env: {CLOUDFLARE_API_TOKEN: 't'}, fetchImpl: pro.fetchImpl})).out.results[0].status, 'updated');
});

test('missing token or 403 prints the permission hint and does not fail deployments', async () => {
  let warned = '';
  const warn = s => { warned += s; };
  const offline = await runJson(['--dry-run'], {env: {}, fetchImpl: () => { throw Error('no network expected'); }});
  assert.equal(offline.code, 0);
  assert.equal(offline.out.status, 'planned-offline');
  assert.equal(offline.out.rules.length, 3);

  let out = '';
  assert.equal(await run([], {env: {}, log: s => { out += s; }, warn}), 0);
  assert.equal(JSON.parse(out).status, 'blocked');
  assert.ok(warned.includes('Zone WAF > Edit'));
  assert.equal(await run(['--strict'], {env: {}, log: quiet, warn: quiet}), 2);

  const denied = mockApi({status: {'GET /zones/zone-thedollscout.com/rulesets': 403}});
  warned = '';
  out = '';
  const code = await run(['--domains=thedollscout.com'], {env: {CLOUDFLARE_API_TOKEN: 't'}, fetchImpl: denied.fetchImpl, log: s => { out += s; }, warn});
  assert.equal(code, 0);
  assert.equal(JSON.parse(out).results[0].status, 'blocked');
  assert.ok(warned.includes(PERMISSION_HINT));
  assert.equal(denied.calls.filter(c => c.method !== 'GET').length, 0);
  assert.equal(await run(['--domains=thedollscout.com', '--strict'], {env: {CLOUDFLARE_API_TOKEN: 't'}, fetchImpl: denied.fetchImpl, log: quiet, warn: quiet}), 2);

  const broken = mockApi({status: {'GET /zones?': 500}});
  assert.equal(await run(['--domains=thedollscout.com'], {env: {CLOUDFLARE_API_TOKEN: 't'}, fetchImpl: broken.fetchImpl, log: quiet, warn: quiet}), 1);
});

test('expression generator escapes quoted values', () => {
  assert.equal(expressionFor({userAgents: ['a"b']}), '(http.user_agent contains "a\\"b")');
});
