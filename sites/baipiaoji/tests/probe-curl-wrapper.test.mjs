import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const wrapperPath = path.resolve(__dirname, '../scripts/probe-curl-wrapper.py');

function rewrite(args) {
  const py = [
    'import importlib.util, json, sys',
    'spec = importlib.util.spec_from_file_location("probe_curl_wrapper", sys.argv[1])',
    'mod = importlib.util.module_from_spec(spec)',
    'spec.loader.exec_module(mod)',
    'print(json.dumps(mod.rewrite_args(json.loads(sys.argv[2]))))',
  ].join('\n');
  const out = execFileSync('python3', ['-c', py, wrapperPath, JSON.stringify(args)], {
    encoding: 'utf8',
  });
  return JSON.parse(out);
}

const BROWSER_UA =
  'Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';

test('probe-curl-wrapper preserves explicit UA on baipiaoji.com URLs carrying ?__probe=1', () => {
  const args = [
    '-s',
    '-A',
    BROWSER_UA,
    '-X',
    'POST',
    'https://baipiaoji.com/api/submit?__probe=1',
  ];
  assert.deepEqual(rewrite(args), args);

  const headerArgs = [
    '-H',
    `User-Agent: ${BROWSER_UA}`,
    'https://baipiaoji.com/api/submit?foo=1&__probe=1',
  ];
  assert.deepEqual(rewrite(headerArgs), headerArgs);

  const botArgs = [
    '-A',
    'curl/8.0 bpj-ci-selfcheck',
    'https://baipiaoji.com/api/submit?__probe=1',
  ];
  assert.deepEqual(rewrite(botArgs), botArgs);
});

test('probe-curl-wrapper still injects FleetAnalyticsProbe/1.0 when __probe=1 or explicit UA is absent', () => {
  assert.deepEqual(
    rewrite(['-A', BROWSER_UA, 'https://baipiaoji.com/api/limits']),
    ['-A', `${BROWSER_UA} FleetAnalyticsProbe/1.0`, 'https://baipiaoji.com/api/limits'],
  );

  assert.deepEqual(
    rewrite(['https://baipiaoji.com/api/submit?__probe=1']),
    ['-A', 'curl/8.0 bpj-ci-selftest FleetAnalyticsProbe/1.0', 'https://baipiaoji.com/api/submit?__probe=1'],
  );

  const alreadyProbe = [
    '-A',
    'FleetAnalyticsProbe/1.0 (bpj-ci-selfcheck)',
    'https://baipiaoji.com/api/submit?config=1',
  ];
  assert.deepEqual(rewrite(alreadyProbe), alreadyProbe);

  const otherHost = ['-A', BROWSER_UA, 'https://example.com/'];
  assert.deepEqual(rewrite(otherHost), otherHost);
});
