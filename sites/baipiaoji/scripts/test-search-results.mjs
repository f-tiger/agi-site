import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {searchResults} from '../lib/search-results.mjs';
for(const locale of ['', 'en/']){
 const index=JSON.parse(readFileSync(new URL('../dist/'+locale+'search-index.json',import.meta.url)));
 for(const query of ['PDF','Codex','Kimi','Grok']){
  const hits=searchResults(index,query);assert(hits.length);assert.equal(new Set(hits.map(x=>x.u)).size,hits.length);
  if(query!=='PDF')assert(hits[0].u.endsWith('/tools/'+query.toLowerCase()),query+' exact tool first');
 }
 assert.equal(searchResults(index,'not-a-real-tool-43867').length,0);
}
const rows=Array.from({length:40},(_,i)=>({n:'Mention '+i,q:'codex',u:'/plans/'+i}));
rows.push({n:'OpenAI Codex',q:'codex',u:'/tools/codex.html'});
assert.equal(searchResults(rows,'codex')[0].n,'OpenAI Codex');
assert.equal(searchResults([{n:'PDF',q:'pdf',u:'/studio/pdf-tools.html'},{n:'PDF tool',q:'pdf',u:'/studio/pdf-tools/?from=nav#x'}],'pdf').length,1);
console.log('PASS search: bilingual real index, canonical deduplication, exact tool after >30 body matches, empty results.');

const manjuRows=[{u:'https://baipiaoji.com/manju/#work-mj-012345abcdef',n:'样本甲',q:'选片',k:'漫剧'},{u:'https://baipiaoji.com/manju/#work-mj-abcdef012345',n:'样本乙',q:'选片',k:'漫剧'}];
assert.deepEqual(searchResults(manjuRows,'选片').map(x=>x.u),manjuRows.map(x=>x.u));
assert.equal(searchResults(manjuRows,'样本乙')[0].u,manjuRows[1].u);

const ix=JSON.parse(readFileSync(new URL('../dist/search-index.json',import.meta.url)));const rankEntries=ix.filter(r=>r.u.includes('/manju/rankings#rank-'));assert.ok(rankEntries.length>0);for(const row of rankEntries.slice(0,20)){assert.ok(searchResults(ix,row.n,20).some(r=>r.u===row.u),'Official rank anchors must survive search canonicalization');}
const enIx=JSON.parse(readFileSync(new URL('../dist/en/search-index.json',import.meta.url)));
assert.ok(searchResults(enIx,'free video').some(r=>r.u.includes('video-quota-planner')||r.u.includes('free-video-gen')),'Multi-token EN query hits video quota/plan pages');
assert.ok(searchResults(enIx,'coding quota').some(r=>r.u.includes('coding-quota-board')),'Multi-token EN coding quota query hits coding-quota-board');
assert.ok(searchResults(ix,'视频 额度').some(r=>r.u.includes('video-quota-planner')),'Multi-token ZH query hits video-quota-planner');
assert.ok(searchResults(ix,'多少钱').some(r=>r.u.includes('/upgrade')),'Commercial ZH synonym query hits /upgrade decision pages');

