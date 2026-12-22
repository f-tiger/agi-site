#!/usr/bin/env node
// Active subdomain sitemap → IndexNow (source.agiscorecard.com / Engine E4 only).
// Frozen subsites were removed per MOSS constitution (0 compute on 25 frozen subsites).
// Runs on GitHub Actions schedule only.
import { probeHeaders } from './fleet-analytics/shield.mjs';
const KEY = '16507d8e1997c4be371f5fbaf7ac1985';
const HEADERS = probeHeaders('fleet subdomains indexnow verification');
const HOSTS = ['source.agiscorecard.com'];

let failures = 0;
for (const HOST of HOSTS) {
  try {
    const xml = await (await fetch(`https://${HOST}/sitemap.xml`, { headers: HEADERS, signal: AbortSignal.timeout(20000) })).text();
    const urls = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
    if (!urls.length) { console.log(`❌ ${HOST}: sitemap 空,跳过`); failures++; continue; }
    const r = await fetch('https://api.indexnow.org/IndexNow', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json; charset=utf-8' },
      body: JSON.stringify({ host: HOST, key: KEY, keyLocation: `https://${HOST}/${KEY}.txt`, urlList: urls }),
      signal: AbortSignal.timeout(25000),
    });
    console.log(`${r.ok ? '✅' : '❌'} ${HOST}: ${urls.length} 条 → HTTP ${r.status}`);
    if (!r.ok) failures++;
  } catch (e) {
    console.log(`❌ ${HOST}: ${e.message}`);
    failures++;
  }
}
process.exit(failures === HOSTS.length ? 1 : 0);
