import '../assets/manju-search.js';
// Shared by the build and browser. Rank all candidates before limiting results.
export function searchResults(rows, query, limit = 8) {
  const kw = String(query).trim().toLowerCase();
  if (!kw) return [];
  // This catalogue has useful per-project anchors, not separate thin profile pages.
  const projectHash = url => ((url.pathname === '/manju/rankings' && /^#rank-[a-z0-9-]{1,100}$/.test(url.hash)) || (/^\/(?:en\/)?github-tools\/$/.test(url.pathname) && /^#[a-z0-9-]{1,40}$/.test(url.hash)) || (url.pathname === '/manju/' && /^#work-(?:mj-[a-f0-9]{12}|hg-[0-9]{1,24})$/.test(url.hash))) ? url.hash : '';
  const canonical = value => {
    const url = new URL(value, 'https://baipiaoji.com');
    return url.origin + (url.pathname.replace(/\.html$/, '').replace(/\/+$/, '') || '/') + projectHash(url);
  };
  const tokens = kw.split(/[\s,，、/+]+/).filter(Boolean);
  const SYN = {
    pricing: ['upgrade', 'paid', 'price', '价格', '付费', '档位', '会员'],
    price: ['upgrade', 'pricing', 'paid', '价格', '付费', '档位'],
    paid: ['upgrade', 'pricing', '付费', '档位', '会员'],
    cost: ['upgrade', 'pricing', 'calculator', 'quota', '价格', '成本', '单价'],
    tier: ['upgrade', 'pricing', '档位', '付费'],
    upgrade: ['pricing', 'paid', '该买哪档', '付费', '档位'],
    free: ['免费', '0元', '额度', 'quota', 'allowance'],
    quota: ['limit', 'credits', 'allowance', '额度', '对照'],
    limits: ['quota', 'limit', 'allowance', '额度', '对照'],
    limit: ['quota', 'allowance', '额度', '限制'],
    watermark: ['commercial', 'publish-check', '商用', '水印', '能不能发'],
    relay: ['coding-access', 'api', '中转', '订阅'],
    '价格': ['付费', '档位', '会员', '该买哪档', 'upgrade', 'pricing'],
    '多少钱': ['价格', '付费', '档位', '该买哪档', 'upgrade'],
    '付费': ['价格', '档位', '会员', '该买哪档', 'upgrade'],
    '会员': ['付费', '档位', '价格', '该买哪档', 'upgrade', 'members'],
    '买哪档': ['该买哪档', '付费', '档位', 'upgrade'],
    '免费': ['0元', '额度', 'free', 'quota'],
    '额度': ['免费', '对照', 'quota', 'allowance', 'limits'],
    '去水印': ['水印', '商用', '能不能发', 'watermark'],
    '商用': ['版权', '能不能发', 'watermark', 'publish-check'],
    '中转': ['代充', 'api', 'coding-access', '编程'],
    qwen: ['tongyi', '通义'],
    wan: ['tongyi-wanxiang', '万相'],
    veo: ['google-flow', 'video'],
  };
  const ranked = rows.map((row, order) => {
    const name = row.n.toLowerCase();
    const rowUrl = new URL(row.u, 'https://baipiaoji.com');
    const pathname = rowUrl.pathname.toLowerCase();
    const slug = pathname.match(/\/tools\/([^/]+?)(?:\.html)?$/)?.[1];
    const qLower = String(row.q || '').toLowerCase();
    let score = name === kw ? 120 : slug === kw ? 110 : name.includes(kw) ? 60 : qLower.includes(kw) ? 10 : 0;
    if (!score && tokens.length >= 1) {
      const hay = `${name} ${slug || ''} ${qLower} ${String(row.k || '').toLowerCase()}`;
      const allHit = tokens.every(tok => {
        const alts = SYN[tok] ? [tok, ...SYN[tok]] : [tok];
        return alts.some(a => hay.includes(a));
      });
      if (allHit && (tokens.length > 1 || SYN[tokens[0]])) {
        const titleHits = tokens.filter(tok => {
          const alts = SYN[tok] ? [tok, ...SYN[tok]] : [tok];
          return alts.some(a => name.includes(a) || (slug && slug.includes(a)));
        }).length;
        const isDecisionHub = /\/upgrade(?:\/|$)|quota-planner|quota-board|limits-board|llm-api-calculator|\/coding-access(?:\/|$)/.test(pathname);
        score = 8 + Math.min(titleHits * 14, 28) + (isDecisionHub ? 4 : 0);
      }
    }
    if(rowUrl.pathname.startsWith('/manju/')&&globalThis.ManjuSearch){score=globalThis.ManjuSearch.score({title:row.n,genre:row.genre||'',tags:row.tags||[],search:row.q},query);}
    return {row, score, order};
  }).filter(x => x.score).sort((a,b) => b.score-a.score || a.order-b.order);
  const seen = new Set(), hits = [];
  for (const {row} of ranked) {
    const url = canonical(row.u);
    if (seen.has(url)) continue;
    seen.add(url);
    const destination = new URL(row.u, 'https://baipiaoji.com');
    destination.pathname = destination.pathname.replace(/\.html$/, '');
    destination.search = ''; destination.hash = projectHash(destination);
    hits.push({...row, u:destination.href});
    if (hits.length === limit) break;
  }
  return hits;
}
