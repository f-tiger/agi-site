// Offline release gate. Link reachability polling runs separately on its existing schedule.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const read = path => readFileSync(new URL('../'+path, import.meta.url),'utf8');
const origin = JSON.parse(read('data/site.json')).base_url;
const xml = read('dist/sitemap.xml');
const urls = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m => m[1]);
const inventory = new Set(urls);
assert(urls.length && urls.length === inventory.size, 'Empty sitemap or duplicate locations');
function head(url) {
  const path = new URL(url).pathname;
  const file = 'dist'+path+(path.endsWith('/') ? 'index.html' : '.html');
  return read(file).split('</head>',1)[0];
}
function metaTags(html, tag) {
  return [...html.matchAll(new RegExp('<'+tag+'\\b[^>]*>', 'gi'))].map(([node]) =>
    Object.fromEntries([...node.matchAll(/([\w:-]+)\s*=\s*(["'])(.*?)\2/g)].map(([,k,,v])=>[k.toLowerCase(),v])));
}
for (const url of urls) {
  const u = new URL(url);
  assert.equal(url, origin+u.pathname, 'Noncanonical host, query or fragment: '+url);
  assert(!/\.html\/?$|\/index\/?$|\/\//.test(u.pathname),url);
  const html = head(url), links = metaTags(html,'link');
  assert.deepEqual(links.filter(l=>l.rel==='canonical').map(l=>l.href),[url],url);
  assert(!metaTags(html,'meta').some(m=>/^(robots|googlebot|bingbot)$/i.test(m.name) && /\b(noindex|none)\b/i.test(m.content)), 'Excluded: '+url);
  const cn = origin+u.pathname.replace(/^\/en\//,'/'), en = origin+'/en'+cn.slice(origin.length);
  if (inventory.has(cn) && inventory.has(en)) {
    for (const [lang,href] of [['zh-CN',cn],['en',en]])
      assert(links.some(l=>l.rel==='alternate' && l.hreflang===lang && l.href===href),url+' missing '+lang);
    const fallback=links.filter(l=>l.rel==='alternate' && l.hreflang==='x-default');
    assert(fallback.length===1 && [cn,en].includes(fallback[0].href),url+' invalid x-default');
  }
}
const dirty = /\bnull\b|ð[\u0080-\u00bf]|Ã[\u0080-\u00bf]|â€|\uFFFD|法学硕士|抽认卡套牌/i;
for (const tool of JSON.parse(read('data/tools.json'))) {
  for (const k of ['name','tagline','catalog_description']) {
    if (k==='catalog_description' && tool.catalog_status!=='discovery') continue;
    assert(typeof tool[k]==='string' && tool[k].trim() && !dirty.test(tool[k]),tool.slug+' dirty '+k);
  }
  if (tool.catalog_status==='discovery') for (const prefix of ['', '/en']) {
    const url=origin+prefix+'/tools/'+tool.slug;
    assert(!inventory.has(url) && /<meta name="robots" content="noindex,\s*follow"/i.test(head(url)),url);
  }
}
console.log('PASS: '+urls.length+' self-canonical, indexable sitemap URLs; bilingual pairs and catalogue copy checked.');
