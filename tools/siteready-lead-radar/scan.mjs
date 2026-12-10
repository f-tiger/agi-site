#!/usr/bin/env node
/**
 * SiteReady Lead Radar — Zero-Plugin, 100% Read-Only Manual Founder CLI
 *
 * Pulls public Reddit `.json` newest posts from target web/ecommerce/a11y subreddits,
 * filters real help threads from the past 24h matching EAA, BFSG, WCAG, accessiBe,
 * ADA, llms.txt, or AI search, optionally inspects shared independent site URLs for
 * 2 concrete verifiable DOM / AI-readiness issues, and outputs a clean Markdown
 * review queue with pure-engineer reply drafts.
 *
 * SAFETY BOUNDARY:
 * - Zero authentication, zero write/comment/vote API calls, zero cron automation.
 * - Read-only GET requests with strict timeout, size cap, and private-IP SSRF guard.
 */

import fs from 'node:fs';
import path from 'node:path';
import { parseArgs } from 'node:util';
import { fileURLToPath } from 'node:url';

export const DEFAULT_SUBREDDITS = Object.freeze([
  'shopify',
  'webflow',
  'wordpress',
  'ecommerce',
  'accessibility',
  'webdev',
]);

export const KEYWORD_RULES = Object.freeze([
  { label: 'EAA', test: (text) => /\bEAA\b/.test(text) || /\beuropean accessibility act\b/i.test(text) },
  { label: 'BFSG', test: (text) => /\bBFSG\b/i.test(text) || /\bbarrierefreiheitsst(?:ä|ae)rkungsgesetz\b/i.test(text) },
  { label: 'WCAG', test: (text) => /\bWCAG(?:\s*2\.[012])?\b/i.test(text) },
  { label: 'accessiBe', test: (text) => /\baccessibe\b/i.test(text) },
  {
    label: 'ADA',
    test: (text) =>
      /\bADA\b/.test(text) ||
      /\bada\s+(?:compliance|compliant|lawsuit|demand|letter|accessibility|audit|title\s*iii)\b/i.test(text),
  },
  { label: 'llms.txt', test: (text) => /\bllms(?:-full)?\.txt\b/i.test(text) },
  { label: 'AI search', test: (text) => /\bai[\s-]+search\b/i.test(text) },
]);

const IGNORED_DOMAINS = new Set([
  'reddit.com',
  'redd.it',
  'i.redd.it',
  'v.redd.it',
  'imgur.com',
  'youtube.com',
  'youtu.be',
  'github.com',
  'gitlab.com',
  'w3.org',
  'webaim.org',
  'deque.com',
  'accessibe.com',
  'userway.org',
  'audioeye.com',
  'equalweb.com',
  'google.com',
  'bing.com',
  'openai.com',
  'chatgpt.com',
  'perplexity.ai',
  'anthropic.com',
  'claude.ai',
  'shopify.com',
  'apps.shopify.com',
  'help.shopify.com',
  'community.shopify.com',
  'webflow.com',
  'wordpress.org',
  'wordpress.com',
  'woocommerce.com',
  'developer.mozilla.org',
  'mozilla.org',
  'wikipedia.org',
  'europa.eu',
  'ada.gov',
  'section508.gov',
  'x.com',
  'twitter.com',
  'linkedin.com',
  'facebook.com',
  'instagram.com',
  'loom.com',
  'figma.com',
  'agiscorecard.com',
  'siteready.agiscorecard.com',
  'baipiaoji.com',
  'getecoback.com',
  'thedollscout.com',
]);

const USER_AGENT = 'siteready-lead-radar/1.0 (read-only founder review CLI; +https://siteready.agiscorecard.com)';
const MAX_HTML_BYTES = 512 * 1024;

export function matchKeywords(text) {
  const hay = String(text || '');
  return KEYWORD_RULES.filter((rule) => rule.test(hay)).map((rule) => rule.label);
}

export function isSafePublicUrl(rawUrl) {
  let parsed;
  try {
    parsed = new URL(rawUrl);
  } catch {
    return false;
  }
  if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') return false;
  if (parsed.username || parsed.password) return false;
  const host = parsed.hostname.toLowerCase().replace(/\.$/, '');
  if (!host || !host.includes('.')) return false;
  if (
    host === 'localhost' ||
    host.endsWith('.localhost') ||
    host.endsWith('.local') ||
    host.endsWith('.internal') ||
    host.endsWith('.invalid') ||
    host.endsWith('.test') ||
    host.endsWith('.example') ||
    host.startsWith('[')
  ) {
    return false;
  }
  if (/^\d{1,3}(?:\.\d{1,3}){3}$/.test(host)) {
    const octets = host.split('.').map(Number);
    if (octets.some((n) => n < 0 || n > 255)) return false;
    const [a, b] = octets;
    if (
      a === 0 ||
      a === 10 ||
      a === 127 ||
      (a === 169 && b === 254) ||
      (a === 172 && b >= 16 && b <= 31) ||
      (a === 192 && b === 168) ||
      a >= 224
    ) {
      return false;
    }
  }
  return true;
}

function isIgnoredDomain(hostname) {
  const clean = hostname.toLowerCase().replace(/^www\./, '').replace(/\.$/, '');
  if (IGNORED_DOMAINS.has(clean)) return true;
  for (const blocked of IGNORED_DOMAINS) {
    if (clean.endsWith('.' + blocked)) return true;
  }
  if (clean.endsWith('.myshopify.com') && clean === 'admin.myshopify.com') return true;
  return false;
}

export function extractExternalUrls(post) {
  const candidates = [];
  if (post && typeof post.url === 'string' && !post.is_self) {
    candidates.push(post.url);
  }
  const body = String(post?.selftext || '');
  for (const match of body.matchAll(/https?:\/\/[^\s<>()"'\]]+/gi)) {
    candidates.push(match[0]);
  }
  const seen = new Set();
  const out = [];
  for (const raw of candidates) {
    const trimmed = raw.replace(/[),.!?;:'"]+$/g, '');
    if (!isSafePublicUrl(trimmed)) continue;
    const parsed = new URL(trimmed);
    if (isIgnoredDomain(parsed.hostname)) continue;
    parsed.hash = '';
    const normalized = parsed.href;
    if (!seen.has(normalized)) {
      seen.add(normalized);
      out.push(normalized);
    }
  }
  return out;
}

export function filterPosts(children, { nowSec = Math.floor(Date.now() / 1000), hours = 24 } = {}) {
  const cutoff = nowSec - hours * 3600;
  const matched = [];
  for (const item of children || []) {
    const data = item?.data || item;
    if (!data || data.stickied || data.over_18) continue;
    if (data.removed_by_category || data.selftext === '[removed]' || data.selftext === '[deleted]') continue;
    const createdUtc = Number(data.created_utc || 0);
    if (!Number.isFinite(createdUtc) || createdUtc < cutoff) continue;
    const combinedText = `${data.title || ''}\n${data.selftext || ''}`;
    const keywords = matchKeywords(combinedText);
    if (!keywords.length) continue;
    const externalUrls = extractExternalUrls(data);
    const permalink = data.permalink
      ? `https://www.reddit.com${data.permalink.startsWith('/') ? '' : '/'}${data.permalink}`
      : String(data.url || '');
    matched.push({
      id: String(data.id || permalink),
      subreddit: String(data.subreddit || ''),
      title: String(data.title || '').trim(),
      selftext: String(data.selftext || '').trim(),
      author: String(data.author || 'unknown'),
      createdUtc,
      permalink,
      keywords,
      externalUrls,
    });
  }
  return matched.sort((a, b) => b.createdUtc - a.createdUtc);
}

function stripNonVisibleHtml(html) {
  return String(html || '')
    .replace(/<!--[\s\S]*?-->/g, ' ')
    .replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, ' ')
    .replace(/<style\b[^>]*>[\s\S]*?<\/style>/gi, ' ')
    .replace(/<template\b[^>]*>[\s\S]*?<\/template>/gi, ' ');
}

function getAttr(attrs, name) {
  const re = new RegExp(`\\b${name}\\s*=\\s*(?:"([^"]*)"|'([^']*)'|([^\\s>]+))`, 'i');
  const m = re.exec(attrs || '');
  if (!m) return null;
  return m[1] ?? m[2] ?? m[3] ?? '';
}

export function analyzeHtmlDom(html, { llmsTxtStatus = null, keywords = [] } = {}) {
  const clean = stripNonVisibleHtml(html);
  const a11yFindings = [];
  const aiFindings = [];

  // 1. <html lang="..."> check (WCAG 3.1.1)
  const htmlOpen = /<html\b([^>]*)>/i.exec(clean);
  if (htmlOpen) {
    const lang = getAttr(htmlOpen[1], 'lang');
    if (!lang || !lang.trim()) {
      a11yFindings.push('`<html>` 根节点缺失 `lang` 语言属性（WCAG 3.1.1 Language of Page，屏幕阅读器无法准确切换发音规则）');
    }
  }

  // 2. <img> missing alt attribute (WCAG 1.1.1)
  const imgsMissingAlt = [];
  for (const m of clean.matchAll(/<img\b([^>]*)>/gi)) {
    const attrs = m[1] || '';
    if (getAttr(attrs, 'aria-hidden') === 'true' || getAttr(attrs, 'role') === 'presentation') continue;
    if (!/\balt\s*=/i.test(attrs)) {
      const src = getAttr(attrs, 'src') || '';
      const shortSrc = src ? src.split('?')[0].split('/').pop().slice(0, 36) : 'inline-img';
      imgsMissingAlt.push(shortSrc || 'img');
    }
  }
  if (imgsMissingAlt.length > 0) {
    a11yFindings.push(
      `检出 ${imgsMissingAlt.length} 个 \`<img>\` 标签完全缺失 \`alt\` 属性（例如 \`${imgsMissingAlt[0]}\`，违反 WCAG 1.1.1 非文本内容规范）`
    );
  }

  // 3. Interactive <button> without accessible name / aria-label (WCAG 4.1.2)
  let unlabeledButtons = 0;
  for (const m of clean.matchAll(/<button\b([^>]*)>([\s\S]*?)<\/button>/gi)) {
    const attrs = m[1] || '';
    if (getAttr(attrs, 'aria-hidden') === 'true') continue;
    const ariaLabel = (getAttr(attrs, 'aria-label') || '').trim();
    const ariaLabelledBy = (getAttr(attrs, 'aria-labelledby') || '').trim();
    const titleAttr = (getAttr(attrs, 'title') || '').trim();
    const imgAlt = /\balt\s*=\s*(?:"([^"]+)"|'([^']+)')/i.exec(m[2] || '');
    const innerText = String(m[2] || '').replace(/<[^>]+>/g, '').replace(/&nbsp;/gi, ' ').trim();
    if (!ariaLabel && !ariaLabelledBy && !titleAttr && !(imgAlt && (imgAlt[1] || imgAlt[2] || '').trim()) && !innerText) {
      unlabeledButtons++;
    }
  }
  if (unlabeledButtons > 0) {
    a11yFindings.push(
      `检出 ${unlabeledButtons} 个纯图标/空文本 \`<button>\` 缺失 \`aria-label\` 可访问名称（WCAG 4.1.2 Name, Role, Value 高频阻塞项）`
    );
  }

  // 4. Form <input> missing associated <label for="..."> or aria-label (WCAG 1.3.1 / 3.3.2)
  const labelForIds = new Set(
    [...clean.matchAll(/<label\b([^>]*)>/gi)]
      .map((m) => (getAttr(m[1], 'for') || '').trim())
      .filter(Boolean)
  );
  let unlabeledInputs = 0;
  for (const m of clean.matchAll(/<input\b([^>]*)>/gi)) {
    const attrs = m[1] || '';
    const type = (getAttr(attrs, 'type') || 'text').toLowerCase();
    if (['hidden', 'submit', 'reset', 'button', 'image'].includes(type)) continue;
    if (getAttr(attrs, 'aria-hidden') === 'true') continue;
    const id = (getAttr(attrs, 'id') || '').trim();
    const ariaLabel = (getAttr(attrs, 'aria-label') || '').trim();
    const ariaLabelledBy = (getAttr(attrs, 'aria-labelledby') || '').trim();
    if (!ariaLabel && !ariaLabelledBy && (!id || !labelForIds.has(id))) {
      // Check if wrapped inside <label>...<input>...</label>
      unlabeledInputs++;
    }
  }
  // Exclude wrapped <label>...<input>...</label>
  let wrappedInputs = 0;
  for (const m of clean.matchAll(/<label\b[^>]*>([\s\S]*?)<\/label>/gi)) {
    for (const inp of m[1].matchAll(/<input\b([^>]*)>/gi)) {
      const type = (getAttr(inp[1], 'type') || 'text').toLowerCase();
      if (!['hidden', 'submit', 'reset', 'button', 'image'].includes(type)) wrappedInputs++;
    }
  }
  const netUnlabeledInputs = Math.max(0, unlabeledInputs - wrappedInputs);
  if (netUnlabeledInputs > 0) {
    a11yFindings.push(
      `检出 ${netUnlabeledInputs} 个表单 \`<input>\` 既无关联 \`<label for>\` 也缺失 \`aria-label\`（WCAG 3.3.2 表单可访问性缺陷）`
    );
  }

  // 5. Heading hierarchy check (missing h1 or level jump like h1 -> h3)
  const headings = [...clean.matchAll(/<h([1-6])\b[^>]*>/gi)].map((m) => Number(m[1]));
  if (!headings.includes(1)) {
    a11yFindings.push('首屏与正文未检出语义主标题 `<h1>`（影响读屏器地标导航与搜索引擎主题抽取）');
  } else {
    for (let i = 1; i < headings.length; i++) {
      if (headings[i] - headings[i - 1] > 1) {
        a11yFindings.push(
          `标题层级出现跳级（\`<h${headings[i - 1]}>\` 直接跳至 \`<h${headings[i]}>\`，违反 WCAG 1.3.1 结构层级连续性建议）`
        );
        break;
      }
    }
  }

  // 6. AI search discoverability checks (/llms.txt & JSON-LD)
  if (llmsTxtStatus && llmsTxtStatus !== 200) {
    aiFindings.push(
      `根目录 \`/llms.txt\` 返回 HTTP ${llmsTxtStatus}（缺失面向 ChatGPT / Perplexity / Claude 的结构化站点索引清单）`
    );
  }
  if (!/<script\b[^>]*type\s*=\s*["']application\/ld\+json["']/i.test(String(html || ''))) {
    aiFindings.push('页面缺失 `application/ld+json` 结构化 Schema.org 实体声明（降低 AI 搜索引擎精确引用产品参数的概率）');
  }

  const wantsAiFirst = keywords.some((k) => k === 'llms.txt' || k === 'AI search') &&
    !keywords.some((k) => ['EAA', 'BFSG', 'WCAG', 'ADA', 'accessiBe'].includes(k));

  const ordered = wantsAiFirst ? [...aiFindings, ...a11yFindings] : [...a11yFindings, ...aiFindings];
  return ordered.slice(0, 2);
}

async function readBoundedText(response, maxBytes = MAX_HTML_BYTES) {
  if (!response.body) return '';
  const reader = response.body.getReader();
  const chunks = [];
  let total = 0;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    total += value.byteLength;
    if (total > maxBytes) {
      chunks.push(value.subarray(0, value.byteLength - (total - maxBytes)));
      try { await reader.cancel(); } catch {}
      break;
    }
    chunks.push(value);
  }
  const merged = new Uint8Array(Math.min(total, maxBytes));
  let offset = 0;
  for (const c of chunks) {
    merged.set(c, offset);
    offset += c.byteLength;
  }
  return new TextDecoder('utf-8', { fatal: false }).decode(merged);
}

export async function inspectSiteUrl(
  targetUrl,
  { fetchImpl = globalThis.fetch, keywords = [], useRemoteApi = false, remoteApiOrigin = 'https://siteready.agiscorecard.com', timeoutMs = 8000 } = {}
) {
  if (!isSafePublicUrl(targetUrl)) {
    return { url: targetUrl, ok: false, source: 'skipped', findings: [], reason: 'unsafe_or_private_url' };
  }

  if (useRemoteApi) {
    try {
      const apiUrl = new URL('/api/scan', remoteApiOrigin);
      apiUrl.searchParams.set('url', targetUrl);
      const res = await fetchImpl(apiUrl.href, {
        method: 'GET',
        headers: { Accept: 'application/json', 'User-Agent': USER_AGENT },
        signal: AbortSignal.timeout(timeoutMs),
      });
      if (res.ok && (res.headers.get('content-type') || '').includes('application/json')) {
        const payload = await res.json();
        const remoteIssues = Array.isArray(payload?.issues)
          ? payload.issues
          : Array.isArray(payload?.findings)
            ? payload.findings
            : [];
        const formatted = remoteIssues
          .map((item) => (typeof item === 'string' ? item : item?.summary || item?.title || item?.message || ''))
          .filter(Boolean)
          .slice(0, 2);
        if (formatted.length > 0) {
          return { url: targetUrl, ok: true, source: 'siteready-api', findings: formatted };
        }
      }
    } catch {
      // Fall back cleanly to local read-only HTML + /llms.txt check.
    }
  }

  try {
    const pageRes = await fetchImpl(targetUrl, {
      method: 'GET',
      redirect: 'follow',
      headers: { Accept: 'text/html,application/xhtml+xml', 'User-Agent': USER_AGENT },
      signal: AbortSignal.timeout(timeoutMs),
    });
    if (pageRes.url && !isSafePublicUrl(pageRes.url)) {
      return { url: targetUrl, ok: false, source: 'local-html', findings: [], reason: 'redirected_to_unsafe_url' };
    }
    if (!pageRes.ok) {
      return { url: targetUrl, ok: false, source: 'local-html', findings: [], reason: `http_${pageRes.status}` };
    }
    const html = await readBoundedText(pageRes);
    const origin = new URL(pageRes.url || targetUrl).origin;
    let llmsTxtStatus = null;
    try {
      const llmsRes = await fetchImpl(`${origin}/llms.txt`, {
        method: 'GET',
        redirect: 'manual',
        headers: { Accept: 'text/plain,text/markdown,*/*', 'User-Agent': USER_AGENT },
        signal: AbortSignal.timeout(Math.min(4000, timeoutMs)),
      });
      const ct = (llmsRes.headers.get('content-type') || '').toLowerCase();
      llmsTxtStatus = llmsRes.status === 200 && !ct.includes('text/html') ? 200 : llmsRes.status === 200 ? 404 : llmsRes.status;
    } catch {
      llmsTxtStatus = null;
    }
    const findings = analyzeHtmlDom(html, { llmsTxtStatus, keywords });
    return { url: targetUrl, ok: true, source: 'local-dom', findings };
  } catch (err) {
    return { url: targetUrl, ok: false, source: 'local-html', findings: [], reason: err?.name || 'fetch_failed' };
  }
}

export function buildEngineerDraft(post, inspection) {
  const hasOverlayKeyword = post.keywords.some((k) => k === 'accessiBe');
  const hasAiKeyword = post.keywords.some((k) => k === 'llms.txt' || k === 'AI search');
  const findings = inspection?.findings || [];

  if (findings.length > 0 && inspection?.url) {
    const host = new URL(inspection.url).hostname;
    const bullets = findings
      .map((f, idx) => `${idx + 1}. ${f.replace(/（[^）]*）/g, '').trim()}`)
      .join('\n');
    const overlayNote = hasOverlayKeyword
      ? ' Note that JS overlay widgets mutate client-side state late and rarely fix underlying SSR/template semantics audited under WCAG 2.1 AA / EAA.'
      : '';
    return [
      `Took a quick look at the rendered DOM on \`${host}\` — two concrete things you can verify directly in DevTools right now:`,
      bullets,
      `Fixing those directly in your theme/component templates (plus running keyboard Tab order + axe/Lighthouse checks)${overlayNote} will address real screen-reader and parser blockers cleanly.`,
    ].join('\n\n');
  }

  if (hasAiKeyword) {
    return [
      'From an engineering standpoint, AI search crawlers (OAI-SearchBot, PerplexityBot, ClaudeBot) rely heavily on clean server-rendered HTML, explicit `robots.txt` allow rules, `Schema.org` JSON-LD (`Product` / `FAQPage` / `Organization`), and a concise root `/llms.txt` index mapping your canonical URLs.',
      'If you share a sample page URL (or check `curl -sL <your-url>` without JS execution), verify first that key product specs and headings exist in the initial HTML payload rather than only after client hydration.',
    ].join('\n\n');
  }

  return [
    hasOverlayKeyword
      ? 'One practical engineering heads-up: third-party accessibility overlay scripts do not rewrite broken source templates, and regulators / plaintiff audits under WCAG 2.1 AA, ADA, and EU EAA / BFSG test the actual DOM tree and keyboard navigation.'
      : 'For WCAG 2.1 AA / EAA / BFSG readiness, the highest-leverage engineering pass is fixing template-level DOM semantics before touching edge cases:',
    '1. Ensure every icon `<button>`, drawer toggle, and form `<input>` has a deterministic accessible name (`<label for>` or `aria-label`), and check `<html lang>` + `<h1>`–`<h3>` order without level skips.\n2. Walk the checkout/contact flow using only `Tab`, `Shift+Tab`, `Enter`, and `Escape` to verify visible `:focus-visible` rings and modal focus traps.',
  ].join('\n\n');
}

export function renderMarkdownReport(leads, { generatedAt = new Date().toISOString(), subreddits = DEFAULT_SUBREDDITS, hours = 24 } = {}) {
  const lines = [
    '# SiteReady AI 潜客半自动雷达待审阅清单',
    '',
    `- 生成时间 (UTC): \`${generatedAt}\``,
    `- 扫描窗口: 过去 \`${hours}\` 小时`,
    `- 监控板块: ${subreddits.map((s) => `\`r/${s}\``).join(', ')}`,
    `- 命中求助帖数: **${leads.length}**`,
    '',
    '> **安全合规纪律**：本清单由本地只读 CLI 生成，严禁接入自动群发机器人。请创始人每天花 10 分钟人工挑帖，复核原帖上下文与 DevTools 实测事实后再以纯工程师身份真诚回复。',
    '',
  ];

  if (leads.length === 0) {
    lines.push('_过去时间窗口内暂无命中的相关求助帖。_');
    lines.push('');
    return lines.join('\n');
  }

  leads.forEach((entry, index) => {
    const { post, inspection, draft } = entry;
    const createdIso = new Date(post.createdUtc * 1000).toISOString().replace('.000Z', 'Z');
    lines.push(`## ${index + 1}. [r/${post.subreddit}] ${post.title}`);
    lines.push('');
    lines.push(`- **原帖链接**: ${post.permalink}`);
    lines.push(`- **发帖时间**: \`${createdIso}\` · 作者: \`u/${post.author}\``);
    lines.push(`- **命中痛点词**: ${post.keywords.map((k) => `\`${k}\``).join(', ')}`);
    if (post.externalUrls.length > 0) {
      lines.push(`- **提取到的外部独立站**: ${post.externalUrls.join(', ')}`);
    } else {
      lines.push('- **提取到的外部独立站**: _帖内未附外部独立站 URL（仅提供纯技术排查建议草稿）_');
    }
    lines.push('');
    lines.push('### 可验证技术缺陷事实');
    if (inspection && inspection.ok && inspection.findings.length > 0) {
      inspection.findings.forEach((f) => lines.push(`- ${f}`));
    } else if (inspection && !inspection.ok) {
      lines.push(`- _目标站点只读抓取未返回可解析 HTML（原因: \`${inspection.reason}\`），回帖前请用浏览器手检确认。_`);
    } else if (post.externalUrls.length > 0) {
      lines.push('- _目标站点首屏未检出明显标签缺失，建议在浏览器手检键盘焦点与对比度后再决定是否回复。_');
    } else {
      lines.push('- _原帖未公开独立站链接；切勿臆造对方网站缺陷。_');
    }
    lines.push('');
    lines.push('### 纯工程师口吻回帖草稿（人工审阅修改后手发）');
    lines.push('```text');
    lines.push(draft);
    lines.push('```');
    lines.push('');
  });

  return lines.join('\n');
}

export async function fetchSubredditPosts(subreddit, { fetchImpl = globalThis.fetch, limit = 25, timeoutMs = 8000 } = {}) {
  const cleanSub = String(subreddit || '').replace(/^r\//i, '').trim();
  if (!/^[a-z0-9_]{2,32}$/i.test(cleanSub)) throw new Error(`Invalid subreddit: ${subreddit}`);
  const url = `https://www.reddit.com/r/${cleanSub}/new.json?limit=${Math.min(100, Math.max(1, Number(limit) || 25))}&raw_json=1`;
  const res = await fetchImpl(url, {
    method: 'GET',
    headers: { Accept: 'application/json', 'User-Agent': USER_AGENT },
    signal: AbortSignal.timeout(timeoutMs),
  });
  if (!res.ok) {
    throw new Error(`r/${cleanSub} HTTP ${res.status}`);
  }
  const json = await res.json();
  return Array.isArray(json?.data?.children) ? json.data.children : [];
}

export async function runLeadRadar({
  subreddits = DEFAULT_SUBREDDITS,
  hours = 24,
  limit = 25,
  auditSites = true,
  useRemoteApi = false,
  fetchImpl = globalThis.fetch,
  nowSec = Math.floor(Date.now() / 1000),
} = {}) {
  const allChildren = [];
  const errors = [];
  for (const sub of subreddits) {
    try {
      const children = await fetchSubredditPosts(sub, { fetchImpl, limit });
      allChildren.push(...children);
    } catch (err) {
      errors.push({ subreddit: sub, error: err?.message || String(err) });
    }
  }
  const matched = filterPosts(allChildren, { nowSec, hours });
  const deduped = [];
  const seenIds = new Set();
  for (const post of matched) {
    if (seenIds.has(post.id)) continue;
    seenIds.add(post.id);
    deduped.push(post);
  }

  const leads = [];
  for (const post of deduped) {
    let inspection = null;
    if (auditSites && post.externalUrls.length > 0) {
      inspection = await inspectSiteUrl(post.externalUrls[0], {
        fetchImpl,
        keywords: post.keywords,
        useRemoteApi,
      });
    }
    const draft = buildEngineerDraft(post, inspection);
    leads.push({ post, inspection, draft });
  }

  const markdown = renderMarkdownReport(leads, {
    generatedAt: new Date(nowSec * 1000).toISOString(),
    subreddits,
    hours,
  });
  return { leads, errors, markdown };
}

async function main() {
  const { values } = parseArgs({
    options: {
      mode: { type: 'string', default: 'reddit' },
      domain: { type: 'string', default: '' },
      'fixture-smb': { type: 'boolean', default: false },
      csv: { type: 'string', default: '' },
      'dry-run': { type: 'boolean', default: false },
      subreddits: { type: 'string', default: DEFAULT_SUBREDDITS.join(',') },
      hours: { type: 'string', default: '24' },
      limit: { type: 'string', default: '25' },
      out: { type: 'string', default: '' },
      'no-audit': { type: 'boolean', default: false },
      'remote-api': { type: 'boolean', default: false },
      help: { type: 'boolean', short: 'h', default: false },
    },
  });

  if (values.mode === 'eu-energy') {
    const runnerUrl = new URL(
      '../../../siteready-ai/tools/siteready-lead-radar/eu-energy-runner.mjs',
      import.meta.url
    );
    const { runEuEnergyRadar } = await import(runnerUrl.href);
    const report = await runEuEnergyRadar({
      mode: 'eu-energy',
      domain: values.domain || undefined,
      fixtureSmb: Boolean(values['fixture-smb']),
      csvPath: values.csv || undefined,
      dryRun: Boolean(values['dry-run']),
    });
    const serialized = `${JSON.stringify(report, null, 2)}\n`;
    if (values.out) {
      const target = path.resolve(values.out);
      fs.mkdirSync(path.dirname(target), { recursive: true });
      fs.writeFileSync(target, serialized, 'utf8');
    } else {
      process.stdout.write(serialized);
    }
    return report;
  }

  if (values.help) {
    process.stdout.write(
      [
        'Usage: node tools/siteready-lead-radar/scan.mjs [options]',
        '',
        'Options:',
        '  --mode <mode>        Radar mode: reddit (default) | eu-energy',
        '  --subreddits <csv>   Subreddits to read (default: shopify,webflow,wordpress,ecommerce,accessibility,webdev)',
        '  --hours <n>          Lookback window in hours (default: 24)',
        '  --limit <n>          Posts fetched per subreddit (default: 25)',
        '  --out <file.md>      Write Markdown review queue to path instead of stdout',
        '  --no-audit           Skip external website HTML / llms.txt checks',
        '  --remote-api         Try https://siteready.agiscorecard.com/api/scan before local DOM check',
        '  -h, --help           Show this help text',
        '',
      ].join('\n')
    );
    return;
  }

  const subreddits = values.subreddits.split(',').map((s) => s.trim()).filter(Boolean);
  const hours = Math.max(1, Number(values.hours) || 24);
  const limit = Math.max(1, Math.min(100, Number(values.limit) || 25));

  const result = await runLeadRadar({
    subreddits,
    hours,
    limit,
    auditSites: !values['no-audit'],
    useRemoteApi: Boolean(values['remote-api']),
  });

  if (result.errors.length > 0) {
    for (const e of result.errors) {
      process.stderr.write(`[warn] skipped r/${e.subreddit}: ${e.error}\n`);
    }
  }

  if (values.out) {
    const target = path.resolve(values.out);
    fs.mkdirSync(path.dirname(target), { recursive: true });
    fs.writeFileSync(target, result.markdown, 'utf8');
    process.stderr.write(`Wrote ${result.leads.length} lead(s) to ${target}\n`);
  } else {
    process.stdout.write(result.markdown);
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((err) => {
    process.stderr.write(`Error: ${err?.message || err}\n`);
    process.exit(1);
  });
}
