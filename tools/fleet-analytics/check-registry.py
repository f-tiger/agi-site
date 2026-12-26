#!/usr/bin/env python3
"""Reject deployment workflows that omit the fleet measurement release contract."""
import hashlib,json,re
from pathlib import Path
root=Path(__file__).resolve().parents[2]
here=root/'tools/fleet-analytics'
cfg=json.loads((here/'registry.json').read_text())
static_cfg={k:c for k,c in cfg.items() if not c.get('external')}
external_cfg={k:c for k,c in cfg.items() if c.get('external')}
files=['consent.mjs','collector.mjs','consent.css','frame.html','frame-loader.mjs','business.mjs','legacy.mjs','campaign.mjs','engagement.mjs']
static_bytes=(json.dumps(static_cfg,indent=2)+'\n').encode()
static_ver=hashlib.sha256(b''.join((here/n).read_bytes() for n in files)+static_bytes).hexdigest()[:12]
assert static_ver=='d783217331d0', f'Static release hash drifted: {static_ver}'
site_keys={Path(c['root']).parts[1]:k for k,c in static_cfg.items()}
seen=set();hosts=set()
for key,c in cfg.items():
 for host in c['hosts']:
  assert host not in hosts, f'Duplicate hostname: {host}'
  hosts.add(host)
 assert re.fullmatch(r'G-[A-Z0-9]+',c['id']),key
 if c.get('external'):
  assert c.get('runtime') and c.get('publicRoutes'), f'Incomplete external SSR entry: {key}'
  assert isinstance(c.get('excludedRoutes'),list), f'Missing excludedRoutes declaration: {key}'
for file in (root/'.github/workflows').glob('deploy-*.yml'):
 text=file.read_text()
 if not re.search(r'wrangler-action|pages deploy',text):continue
 sites=set(re.findall(r'sites/([a-z0-9-]+)(?:/|\n|\s)',text))
 # A workflow can import shared libraries from another site. Its filename
 # identifies its publishing owner; publication must use a registered owner.
 owner=file.stem.removeprefix('deploy-')
 if not sites:continue
 assert owner in site_keys, f'Unregistered deployment: {file.name}'
 key=site_keys[owner];seen.add(key)
 assert f'coverage.py --site {key}' in text, f'Missing final coverage: {owner}'
 assert f'verify-live.mjs {key}' in text, f'Missing live verification: {owner}'
 assert 'tools/fleet-analytics/**' in text, f'Missing shared trigger: {owner}'
 if owner=='baipiaoji':
  # BPJ still pins current main before building, then rejects every protected or
  # unknown input change. Only its audited unrelated-content allowlist differs.
  assert 'bash .github/scripts/deploy-main-guard.sh prepare' in text, 'Missing BPJ source pin'
  assert re.search(r'^\s*run: node sites/baipiaoji/scripts/check-release-inputs\.mjs\s*$',text,re.M), 'Missing BPJ release-input check'
 else:
  assert 'deploy-main-guard.sh check' in text, f'Missing freshness check: {owner}'
 assert 'cancel-in-progress: true' not in text, f'Non-serial production release: {owner}'
assert seen==set(static_cfg),f'Unverified registered releases: {set(static_cfg)-seen}'
print(f'GA4 release contract: {len(seen)} static deployments (+{len(external_cfg)} external SSR), {len(hosts)} explicit hostnames (static hash {static_ver})')
