import assert from 'node:assert/strict';
import fs from 'node:fs';
import {fileURLToPath} from 'node:url';

const origin='https://getecoback.com',route='/en/filter-finder.html';
const catalog=JSON.parse(fs.readFileSync(fileURLToPath(new URL('../data/filter-finder.json',import.meta.url)),'utf8'));
async function get(path) {
  const response=await fetch(origin+path,{headers:{'User-Agent':'FleetAnalyticsProbe/1.0'},signal:AbortSignal.timeout(25000)});
  assert.equal(response.status,200,path);
  return response.text();
}
const html=await get(route+'?__probe=1');
assert(html.includes(`rel="canonical" href="${origin+route}"`));
assert(html.includes('data-ga4-id="G-E2V0Q9SJ9V"'));
// The shared account header deliberately excludes noindex pages.
assert(!html.includes('data-fleet-header='),'Archived filter finder received a public acquisition header');
const embedded=html.match(/<script id="filter-finder-data" type="application\/json">(.*?)<\/script>/s);
assert(embedded,'Missing filter source data');
const data=JSON.parse(embedded[1]);
assert.equal(data.market,'US');
assert.deepEqual(data.items.map(item=>[item.id,item.models]),catalog.items.map(item=>[item.id,item.models]));
assert(!/<a\b[^>]*href="https:\/\/(?:www\.)?amazon\./i.test(html),'Purchase searches must follow exact selection');
const asset=html.match(/src="(\/assets\/filter-finder\.mjs\?v=[a-f0-9]+)"/);
assert(asset,'Missing versioned interactive finder');
const script=await get(asset[1]);
assert(script.includes('legacy:tool_complete'));
const core=await get('/assets/filter-finder-core.mjs'+asset[1].slice(asset[1].indexOf('?')));
assert(core.includes('ecoback0d-20')&&core.includes('sourceState'));
assert(html.includes('<meta name="robots" content="noindex, nofollow">'));
// The archived route and its Markdown mirror remain directly accessible, but
// neither belongs in outbound search-engine or centralized AI discovery.
for(const path of ['/sitemap.xml','/llms.txt','/llms-full.txt']) {
  const index=await get(path);
  assert(!index.includes(origin+route)&&!index.includes(origin+'/en/filter-finder.md'),`Archived finder advertised: ${path}`);
}
for(const path of ['/search-index.json','/tools.html','/en/','/guide/luftreiniger-ratgeber.html']) {
  assert((await get(path)).includes(route),`Missing finder discovery: ${path}`);
}
const markdown=await get('/en/filter-finder.md');
assert(markdown.includes('LV-PUR131S'));
assert(!markdown.includes('ecoback0d-20'));
console.log('Live filter finder: source catalog, versioned assets, GA4, direct/internal access, and exclusion from public discovery indexes verified; no customer or purchase events submitted.');
