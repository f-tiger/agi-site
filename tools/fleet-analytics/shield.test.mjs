import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {
  FLEET_BOT_UA, PROBE_HEADERS, SHIELD_HEADER, automatedAgent, datacenterRequest, isProbeRequest,
  isScannerPath, legacyLinuxChrome, probeHeaders, scannerResponse, shieldHtml, shieldReason
} from './shield.mjs';

const root = fileURLToPath(new URL('../../', import.meta.url));
const CHROME_143 = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36';
const LINUX_143 = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36';
const LINUX_116 = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36';
const ANDROID_116 = 'Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Mobile Safari/537.36';
const WINDOWS_116 = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36';
const CROS_116 = 'Mozilla/5.0 (X11; CrOS x86_64 15474.84.0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36';
const IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1';

function req(url, {ua = CHROME_143, headers = {}, cf, method = 'GET'} = {}) {
  const r = new Request(url, {method, headers: {'user-agent': ua, ...headers}});
  if (cf) Object.defineProperty(r, 'cf', {value: cf});
  return r;
}

test('Fleet bot expression is a verbatim copy of tools/fleet/bot_ua.txt', () => {
  assert.equal(FLEET_BOT_UA.source, readFileSync(root + 'tools/fleet/bot_ua.txt', 'utf8').trim());
  assert.equal(FLEET_BOT_UA.flags, 'i');
});

test('Explicit probes are recognised by header, UA, query and CI path', () => {
  assert.equal(isProbeRequest(req('https://agiscorecard.com/', {headers: {'X-Agi-Probe': '1'}})), true);
  assert.equal(isProbeRequest(req('https://agiscorecard.com/', {headers: {'X-Probe': '1'}})), true);
  assert.equal(isProbeRequest(req('https://agiscorecard.com/', {headers: {'X-Agi-Probe': '0'}})), false);
  for (const ua of ['FleetAnalyticsProbe/1.0', 'fleet-analytics-probe/1.0', 'FleetRegistrationProbe/1.0 (x)', 'agi-site-deploy-selfcheck/1.0', 'agi-site-fleet-heartbeat', 'fleet-heartbeat/traffic_sources (+https://github.com/f-tiger/agi-site)', 'getecoback-ci/1.0']) assert.equal(isProbeRequest(req('https://agiscorecard.com/', {ua})), true, ua);
  for (const q of ['__probe=1', '__qa=1', '__ci=1', 'qa=1', 'ci=1', 'ci_audit=1', 'utm_source=verify']) assert.equal(isProbeRequest(req('https://agiscorecard.com/x?' + q)), true, q);
  assert.equal(isProbeRequest(req('https://agiscorecard.com/__ci/health')), true);
  assert.equal(isProbeRequest(req('https://agiscorecard.com/?utm_source=agiscorecard&utm_medium=referral')), false);
  assert.equal(isProbeRequest(req('https://agiscorecard.com/quality/')), false);
  const h = probeHeaders('unit test <x>');
  assert.match(h['User-Agent'], /^FleetAnalyticsProbe\/1\.0 \(unit test x;/);
  for (const [k, v] of Object.entries(PROBE_HEADERS)) assert.equal(h[k], v);
});

test('Automation fingerprints are excluded without touching current real browsers', () => {
  for (const ua of ['', '   ', 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/131.0.0.0 Safari/537.36', 'Mozilla/5.0 Playwright/1.49', 'python-requests/2.32', 'Googlebot/2.1', LINUX_116]) assert.equal(automatedAgent(ua), true, ua);
  for (const ua of [CHROME_143, LINUX_143, ANDROID_116, WINDOWS_116, CROS_116, IPHONE, 'Mozilla/5.0 (Linux; Android 13; Cubot KingKong) Chrome/142.0.0.0 Mobile Safari/537.36']) assert.equal(automatedAgent(ua), false, ua);
  assert.equal(legacyLinuxChrome(LINUX_116), true);
  assert.equal(legacyLinuxChrome('Mozilla/5.0 (X11; Linux x86_64) Chrome/120.0.0.0'), true);
  assert.equal(legacyLinuxChrome('Mozilla/5.0 (X11; Linux x86_64) Chrome/121.0.0.0'), false);
});

test('Datacenter ASNs come from request.cf; consumer relays and missing cf stay eligible', () => {
  assert.equal(datacenterRequest(req('https://agiscorecard.com/', {cf: {asn: 16509}})), true);
  assert.equal(datacenterRequest(req('https://agiscorecard.com/', {cf: {asn: 15169}})), true);
  assert.equal(datacenterRequest(req('https://agiscorecard.com/', {cf: {asn: 13335}})), false);
  assert.equal(datacenterRequest(req('https://agiscorecard.com/', {cf: {asn: 4134}})), false);
  assert.equal(datacenterRequest(req('https://agiscorecard.com/')), false);
  assert.equal(shieldReason(req('https://agiscorecard.com/', {cf: {asn: 14061}})), 'datacenter');
  assert.equal(shieldReason(req('https://agiscorecard.com/', {ua: LINUX_116, cf: {asn: 14061}})), 'automation');
  assert.equal(shieldReason(req('https://agiscorecard.com/?__probe=1', {ua: LINUX_116})), 'probe');
  assert.equal(shieldReason(req('https://agiscorecard.com/', {cf: {asn: 7922}})), '');
});

const PAGE = '<!doctype html><html><head><script type="module" src="/analytics-assets/consent.mjs?v=abc" data-ga4-id="G-TEST123" data-ga4-host="agiscorecard.com" data-ga4-version="abc"></script></head><body>x</body></html>';
const html = (body = PAGE, type = 'text/html; charset=utf-8') => new Response(body, {headers: {'content-type': type, 'cache-control': 'public, max-age=60'}});

test('Shielded HTML keeps exactly one loader tag and marks it once', async () => {
  const out = await shieldHtml(req('https://agiscorecard.com/', {headers: PROBE_HEADERS}), html());
  const text = await out.text();
  assert.equal(out.headers.get(SHIELD_HEADER), 'probe');
  assert.equal(out.headers.get('cache-control'), 'public, max-age=60');
  assert.equal(text.split('src="/analytics-assets/consent.mjs?v=').length, 2);
  assert.equal(text.split('data-ga4-exclude="probe"').length, 2);
  assert.match(text, /data-ga4-id="G-TEST123" data-ga4-host="agiscorecard.com"/);
  const again = await (await shieldHtml(req('https://agiscorecard.com/', {headers: PROBE_HEADERS}), html(text))).text();
  assert.equal(again.split('data-ga4-exclude=').length, 2);
});

test('Ordinary readers, non-HTML and HEAD are left alone or only header-marked', async () => {
  const real = html();
  assert.equal(await shieldHtml(req('https://agiscorecard.com/'), real), real);
  const json = html('{"a":1}', 'application/json');
  assert.equal(await shieldHtml(req('https://agiscorecard.com/', {ua: LINUX_116}), json), json);
  const head = await shieldHtml(req('https://agiscorecard.com/', {ua: LINUX_116, method: 'HEAD'}), new Response(null, {headers: {'content-type': 'text/html'}}));
  assert.equal(head.headers.get(SHIELD_HEADER), 'automation');
});

test('Scanner paths short-circuit with a cacheable 404', async () => {
  for (const p of ['/.env', '/.git/config', '/.aws/credentials', '/wp-login.php', '/wp-admin/', '/wp-admin', '/xmlrpc.php', '/phpmyadmin/', '/cgi-bin/luci', '/@fs/etc/passwd', '/a/b.php', '/%2eenv', '/backup.sql', '/config.bak', '/vendor/phpunit/phpunit/src/Util/PHP/eval-stdin.php', '/actuator/health', '/%E0%A4%A']) assert.equal(isScannerPath(p), true, p);
  const r = scannerResponse(req('https://agiscorecard.com/wp-login.php'));
  assert.equal(r.status, 404);
  assert.equal(r.headers.get(SHIELD_HEADER), 'scanner');
  assert.match(r.headers.get('cache-control'), /max-age=86400/);
  assert.equal(scannerResponse(req('https://agiscorecard.com/quality/')), null);
});

test('No shipped public path or live route is treated as a scanner path', () => {
  const sources = [
    ['sites/agiscorecard/', p => !p.startsWith('tools/') && !/^\.[^/]+$/.test(p) && !p.startsWith('.')],
    ['sites/buysomething/site/', () => true],
    ['sites/getecoback/site/', () => true],
    ['sites/web3-studio/public/', () => true],
    ['sites/thedollscout/', p => !p.startsWith('.') && !/^(?:migrations|scripts|functions|lib|docs)\//.test(p)]
  ];
  let checked = 0;
  for (const [dir, keep] of sources) {
    const files = execFileSync('git', ['ls-files', dir], {cwd: root, encoding: 'utf8'}).split('\n').filter(Boolean);
    for (const file of files) {
      const rel = file.slice(dir.length);
      if (!keep(rel)) continue;
      checked++;
      assert.equal(isScannerPath('/' + rel), false, file);
      assert.equal(isScannerPath('/' + encodeURI(rel)), false, file);
    }
  }
  assert.ok(checked > 1000, 'checked ' + checked);
  for (const p of ['/', '/zh/', '/.well-known/mcp.json', '/.well-known/security.txt', '/offline-tools.zip', '/llms.txt', '/llms-full.txt', '/ecp-guide', '/owasp-llm/', '/api/e', '/e', '/mcp', '/submit', '/github-tools/', '/skillshield', '/tradetwin', '/analytics-assets/consent.mjs', '/robots.txt', '/sitemap.xml']) assert.equal(isScannerPath(p), false, p);
});
