// RSI V33.2 Round 2 monetization & 2026 search regression gate (ship with [deploy] for immediate Pages release).
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';
import { searchResults } from '../lib/search-results.mjs';

const bpjRoot = join(dirname(fileURLToPath(import.meta.url)), '..');
const buildMjsSource = readFileSync(join(bpjRoot, 'scripts/build.mjs'), 'utf8');
const reachData = JSON.parse(readFileSync(join(bpjRoot, 'data/reach.json'), 'utf8'));
const toolsData = JSON.parse(readFileSync(join(bpjRoot, 'data/tools.json'), 'utf8'));

function buildFallbackSearchCorpus(locale = 'zh') {
  const prefix = locale === 'en' ? '/en' : '';
  const rows = toolsData.map((t) => ({
    n: t.name,
    u: `https://baipiaoji.com${prefix}/tools/${t.slug}`,
    q: `${t.tagline || ''} ${t.category || ''} ${(t.tags || []).join(' ')}`,
    k: t.category || '',
  }));
  rows.push(
    {
      n: locale === 'en' ? 'AI Coding Free Quota Board' : 'AI 编程免费额度对照表',
      u: `https://baipiaoji.com${prefix}/coding-quota-board`,
      q: 'coding quota free allowance cursor copilot windsurf cline v0 bolt lovable',
      k: 'coding',
    },
    {
      n: locale === 'en' ? 'Agents & MCP Registry Directory' : 'Agent 与 MCP 目录',
      u: `https://baipiaoji.com${prefix}/agents/`,
      q: 'mcp server model context protocol agents claude cursor',
      k: 'agent',
    },
    {
      n: locale === 'en' ? 'Open-Source GitHub AI & MCP Tools' : '开源 GitHub AI 与 MCP 工具榜',
      u: `https://baipiaoji.com${prefix}/github-tools/`,
      q: 'github-tools open source mcp agent workflow dify n8n',
      k: 'coding',
    }
  );
  return rows;
}

test('2026 high-intent developer/builder bilingual search synonyms (mcp, lovable, 智能体, 工作流)', () => {
  const zhDistPath = join(bpjRoot, 'dist/search-index.json');
  const enDistPath = join(bpjRoot, 'dist/en/search-index.json');
  const zhRows = existsSync(zhDistPath)
    ? JSON.parse(readFileSync(zhDistPath, 'utf8'))
    : buildFallbackSearchCorpus('zh');
  const enRows = existsSync(enDistPath)
    ? JSON.parse(readFileSync(enDistPath, 'utf8'))
    : buildFallbackSearchCorpus('en');

  // MCP queries (EN + ZH + compound)
  const enMcp = searchResults(enRows, 'mcp');
  assert.ok(enMcp.length > 0, 'EN "mcp" must return hits');
  const enMcpServer = searchResults(enRows, 'mcp server');
  assert.ok(
    enMcpServer.some((r) => /\/mcp|\/agents\/|\/github-tools\/|\/tools\//.test(r.u)),
    'EN "mcp server" must resolve to MCP/agents/github-tools destinations'
  );
  const zhFreeMcp = searchResults(zhRows, '免费mcp');
  assert.ok(zhFreeMcp.length > 0, 'Mixed compound "免费mcp" must decompose and return hits');

  // Lovable / Bolt / v0 vibe-coding queries (exact tool preserved + multi-token board/alternatives)
  const enLovable = searchResults(enRows, 'lovable');
  assert.ok(enLovable.some((r) => r.u.endsWith('/tools/lovable')), 'EN "lovable" must include /tools/lovable');
  const enLovableAlt = searchResults(enRows, 'lovable alternative');
  assert.ok(
    enLovableAlt.some((r) => r.u.includes('coding-quota-board') || r.u.includes('/tools/') || r.u.includes('/vs/')),
    'EN "lovable alternative" must surface coding quota board or vibe-coding alternatives'
  );
  const zhLovableQuota = searchResults(zhRows, 'lovable 免费额度');
  assert.ok(
    zhLovableQuota.some((r) => r.u.includes('coding-quota-board') || r.u.includes('/tools/')),
    'ZH "lovable 免费额度" must hit coding-quota-board or coding tools'
  );
  assert.equal(searchResults(enRows, 'bolt')[0].u.endsWith('/tools/bolt'), true, 'Exact tool /tools/bolt stays #1');
  assert.equal(searchResults(enRows, 'v0')[0].u.endsWith('/tools/v0'), true, 'Exact tool /tools/v0 stays #1');

  // 智能体 / 工作流 / Dify / n8n / Agent queries
  const zhAgent = searchResults(zhRows, '智能体');
  assert.ok(zhAgent.length > 0, 'ZH "智能体" must return agent/MCP hits');
  const zhFreeAgent = searchResults(zhRows, '免费智能体');
  assert.ok(zhFreeAgent.length > 0, 'Continuous CJK compound "免费智能体" must return hits');
  const zhWorkflow = searchResults(zhRows, '工作流');
  assert.ok(
    zhWorkflow.some((r) => /dify|n8n|coze|github-tools/.test(r.u)),
    'ZH "工作流" must surface workflow/agent tools (dify/n8n/coze/github-tools)'
  );
  assert.equal(searchResults(enRows, 'dify')[0].u.endsWith('/tools/dify'), true, 'Exact tool /tools/dify stays #1');
  assert.equal(searchResults(enRows, 'n8n')[0].u.endsWith('/tools/n8n'), true, 'Exact tool /tools/n8n stays #1');

  // 2026 high-frequency consumer & builder EN/ZH task synonyms + multi-token CJK decomposition
  for (const q of [
    '免费抠图',
    'ai 免费抠图',
    '去背景',
    '数字人',
    '论文润色',
    '克隆声音',
    '免费大模型',
    'cursor 免费额度',
    'claude code',
  ]) {
    assert.ok(searchResults(zhRows, q).length > 0, `ZH query "${q}" must return hits`);
  }
  for (const q of [
    'sora',
    'vidu',
    'heygen',
    'elevenlabs',
    'suno',
    'notebooklm',
    'ollama',
    'claude code',
    'free pdf summary',
    'remove background',
  ]) {
    assert.ok(searchResults(enRows, q).length > 0, `EN query "${q}" must return hits`);
  }

  // Zero-hit gibberish guard remains intact
  assert.equal(searchResults(zhRows, 'not-a-real-tool-43867').length, 0);
  assert.equal(searchResults(enRows, 'not-a-real-tool-43867').length, 0);
});

test('#vendorSponsor Track 4 live verified 28d distribution proof strip (data-rsi-bpj-proof="1")', () => {
  assert.ok(
    buildMjsSource.includes('data-rsi-bpj-proof="1"'),
    'build.mjs must render data-rsi-bpj-proof="1" proof strip inside Track 4'
  );
  assert.ok(
    buildMjsSource.includes('REACH?.referred_pageviews_complete_utc?.count') &&
      buildMjsSource.includes('REACH?.events?.go'),
    'Proof strip must hydrate strictly from committed data/reach.json complete-UTC referrals and /go/* clicks'
  );

  // Verify proof strip sits inside #vendorSponsor .jtbd-track-sla right above $29 / $79 CTAs
  const trackSlaIdx = buildMjsSource.indexOf('<div class="jtbd-track jtbd-track-sla">');
  const proofIdx = buildMjsSource.indexOf('<div class="jtbd-proof-strip"', trackSlaIdx);
  const fast29Idx = buildMjsSource.indexOf('tier=fasttrack29#adForm', trackSlaIdx);
  const home79Idx = buildMjsSource.indexOf('tier=homepage79#adForm', trackSlaIdx);
  assert.ok(trackSlaIdx > 0 && proofIdx > trackSlaIdx, 'Proof strip must exist inside .jtbd-track-sla');
  assert.ok(proofIdx < fast29Idx && fast29Idx < home79Idx, 'Proof strip must render directly above $29 / $79 buttons');

  const expectedExtRef = reachData.referred_pageviews_complete_utc.count;
  const expectedGoClicks = reachData.events.go;
  const expectedDays = reachData.referred_pageviews_complete_utc.window.complete_days;

  const zhSubmitHtmlPath = join(bpjRoot, 'dist/submit.html');
  const enSubmitHtmlPath = join(bpjRoot, 'dist/en/submit.html');
  if (existsSync(zhSubmitHtmlPath) && existsSync(enSubmitHtmlPath)) {
    const zhHtml = readFileSync(zhSubmitHtmlPath, 'utf8');
    const enHtml = readFileSync(enSubmitHtmlPath, 'utf8');
    for (const [locale, html] of [['zh', zhHtml], ['en', enHtml]]) {
      assert.ok(html.includes('data-rsi-bpj-proof="1"'), `${locale} submit.html must contain data-rsi-bpj-proof="1"`);
      assert.ok(
        html.includes(`data-window-days="${expectedDays}"`),
        `${locale} submit.html must carry exact reach.json window_days (${expectedDays})`
      );
      assert.ok(
        html.includes(`data-external-referrals="${expectedExtRef}"`),
        `${locale} submit.html must carry exact reach.json external referrals (${expectedExtRef})`
      );
      assert.ok(
        html.includes(`data-go-clicks="${expectedGoClicks}"`),
        `${locale} submit.html must carry exact reach.json /go/* clicks (${expectedGoClicks})`
      );
    }
    const enProofMatch = enHtml.match(/<div class="jtbd-proof-strip"[^>]*>([\s\S]*?)<\/div>/);
    assert.ok(enProofMatch, 'EN submit.html must render .jtbd-proof-strip');
    assert.equal(
      /[\u4e00-\u9fff]/.test(enProofMatch[1]),
      false,
      'EN .jtbd-proof-strip must contain zero leaked Chinese characters'
    );
  }
});

test('rsiPrefillSiteReady dynamically appends sanitized ?url= deep-link to #postSubmitSiteReadyLink', () => {
  assert.ok(
    buildMjsSource.includes('function rsiPrefillSiteReady(rawUrl)') &&
      buildMjsSource.includes('postSubmitSiteReadyLink') &&
      buildMjsSource.includes('encodeURIComponent(') &&
      buildMjsSource.includes('url='),
    'build.mjs must define rsiPrefillSiteReady with encodeURIComponent and url= for #postSubmitSiteReadyLink'
  );

  // Extract the client-side safePublicOrigin + rsiPrefillSiteReady snippet from rendered HTML (if built) or build.mjs
  const zhSubmitHtmlPath = join(bpjRoot, 'dist/submit.html');
  const scriptCarrier = existsSync(zhSubmitHtmlPath)
    ? readFileSync(zhSubmitHtmlPath, 'utf8')
    : buildMjsSource.replaceAll('\\\\', '\\');

  const safeOriginMatch = scriptCarrier.match(/function safePublicOrigin\(rawUrl\)\{[\s\S]*?\n  \}/);
  const prefillMatch = scriptCarrier.match(
    /var SR_BASE_POST=[\s\S]*?function rsiPrefillSiteReady\(rawUrl\)\{[\s\S]*?\n  \}/
  );
  assert.ok(safeOriginMatch && prefillMatch, 'Must locate safePublicOrigin and rsiPrefillSiteReady definitions');

  const postEl = {
    href: 'https://siteready.agiscorecard.com/?utm_source=baipiaoji&utm_medium=tool_submit_post&utm_campaign=maker_funnel',
  };
  const sideEl = {
    href: 'https://siteready.agiscorecard.com/?utm_source=baipiaoji&utm_medium=tool_submit&utm_campaign=maker_funnel',
  };
  const sandbox = {
    URL,
    encodeURIComponent,
    document: {
      getElementById(id) {
        if (id === 'postSubmitSiteReadyLink') return postEl;
        if (id === 'submitPreflightCta') return sideEl;
        return null;
      },
    },
  };
  vm.createContext(sandbox);
  vm.runInContext(`${safeOriginMatch[0]}\n${prefillMatch[0]}`, sandbox);

  // 1. Full HTTPS URL with path/query/hash PII strips down to clean origin and appends encoded &url=
  const clean1 = sandbox.rsiPrefillSiteReady('https://my-agent.ai/app?token=secret123#frag');
  assert.equal(clean1, 'https://my-agent.ai');
  assert.equal(
    postEl.href,
    'https://siteready.agiscorecard.com/?utm_source=baipiaoji&utm_medium=tool_submit_post&utm_campaign=maker_funnel&url=https%3A%2F%2Fmy-agent.ai'
  );
  assert.equal(
    sideEl.href,
    'https://siteready.agiscorecard.com/?utm_source=baipiaoji&utm_medium=tool_submit&utm_campaign=maker_funnel&url=https%3A%2F%2Fmy-agent.ai'
  );

  // 2. Bare domain input normalizes to https:// origin
  const clean2 = sandbox.rsiPrefillSiteReady('video2text.co');
  assert.equal(clean2, 'https://video2text.co');
  assert.ok(postEl.href.endsWith('&url=https%3A%2F%2Fvideo2text.co'));

  // 3. Loopback / SSRF / reserved .test domains are rejected and reset hrefs cleanly without url=
  for (const unsafe of ['http://127.0.0.1:8080/admin', 'https://localhost', 'https://example.test/tool', '']) {
    const res = sandbox.rsiPrefillSiteReady(unsafe);
    assert.equal(res, '');
    assert.equal(
      postEl.href,
      'https://siteready.agiscorecard.com/?utm_source=baipiaoji&utm_medium=tool_submit_post&utm_campaign=maker_funnel'
    );
    assert.equal(
      sideEl.href,
      'https://siteready.agiscorecard.com/?utm_source=baipiaoji&utm_medium=tool_submit&utm_campaign=maker_funnel'
    );
  }
});

test('runLivePreflight surfaces visible bordered secondary #livePreflightInlineCta inside #livePreflightBox above collapsed <details>', () => {
  assert.ok(
    buildMjsSource.includes("inlineLink.id='livePreflightInlineCta'") &&
      buildMjsSource.includes("inlineLink.className='receipt-btn-secondary'") &&
      buildMjsSource.includes("inlineLink.setAttribute('data-siteready-cta','bpj_submit_inline')"),
    'runLivePreflight must render bordered secondary #livePreflightInlineCta inside visible #livePreflightBox'
  );
  // Ensure #livePreflightBox sits outside and above collapsed <details class="post-submit-more-options">
  const liveBoxIdx = buildMjsSource.indexOf('id="livePreflightBox"');
  const detailsIdx = buildMjsSource.indexOf('<details class="post-submit-more-options">');
  assert.ok(liveBoxIdx > 0 && detailsIdx > liveBoxIdx, '#livePreflightBox must sit above collapsed <details>');
});

