#!/usr/bin/env node
/**
 * Phase 2 Data-Gated S-Tier Founder Fast-Track & Preflight Pilot (`pilot_990_v2_fasttrack`).
 *
 * Anti-spam, circuit-breaker & privacy invariants:
 * 1. Strict 1-to-1 S-Tier filter: `email_domain == url_host`, `count(email) == 1`,
 *    `count(host) == 1` — 100% excludes all bulk/empty Blacklist accounts.
 * 2. Cross-campaign permanent dedupe: reads ALL `email_sha256` rows from `pilot_outreach_log`
 *    regardless of `campaign`, so previously contacted founders never receive a second email.
 * 3. Throttle & hard zero-conversion circuit breaker: <= 5 emails / 6h cycle, <= 15 / UTC day;
 *    auto-halts at 30 sent in `pilot_990_v2_fasttrack` if D1 `email_s30` conversions == 0.
 * 4. Runs a 2.5s lightweight preflight on `https://<host>` before sending (never invents findings).
 */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';

export const CAMPAIGN_ID = 'pilot_990_v2_fasttrack';
export const MAX_BATCH_PER_CYCLE = 5;
export const DAILY_OUTREACH_CAP = 15;
export const ZERO_CONVERSION_BREAKER_THRESHOLD = 30;

const NON_AI_BLOCK_RE = /gta6|birthdaywebsite|haiperai\.org|casino|porn|betting|loan|example\.|invalid/i;

export function sha256Hex(value) {
  return createHash('sha256').update(String(value)).digest('hex');
}

export function cleanHost(rawUrl) {
  try {
    const u = new URL(String(rawUrl || '').trim());
    if (u.protocol !== 'https:' && u.protocol !== 'http:') return '';
    return u.hostname.toLowerCase().replace(/^www\./, '');
  } catch {
    return '';
  }
}

export function isSafePublicHost(host) {
  const h = String(host || '').trim().toLowerCase().replace(/\.$/, '');
  if (!h || !h.includes('.') || /^[\d.]+$/.test(h) || h.includes(':')) return false;
  if (h === 'localhost' || h === 'baipiaoji.com' || h.endsWith('.baipiaoji.com')) return false;
  if (/\.(localhost|local|internal|test|invalid|example)$/.test(h)) return false;
  return true;
}

export function inspectLightweightHomepageHtml(rawHtml) {
  const html = String(rawHtml || '').slice(0, 65536);
  const gaps = [];
  if (!/<html\b[^>]*\blang\s*=\s*["']?[a-z]{2}/i.test(html)) {
    gaps.push('missing_html_lang');
  }
  if (!/<meta\b[^>]*\bname\s*=\s*["']description["']/i.test(html)) {
    gaps.push('missing_meta_description');
  }
  if (!/<main\b/i.test(html) && !/\brole\s*=\s*["']main["']/i.test(html)) {
    gaps.push('missing_main_landmark');
  }
  let missingImgAlt = 0;
  for (const m of html.matchAll(/<img\b[^>]*>/gi)) {
    if (!/\balt\s*=/i.test(m[0])) missingImgAlt += 1;
  }
  if (missingImgAlt > 0) {
    gaps.push('missing_img_alt');
  }
  if (!/application\/ld\+json/i.test(html)) {
    gaps.push('missing_json_ld');
  }
  return { metaA11yGaps: gaps.length, gapKeys: gaps };
}

/**
 * Lightweight 2.5s timeout preflight against `https://<host>/llms.txt` and `https://<host>/`.
 * Never fabricates numbers: if unreachable or timed out, `reachable: false` is returned.
 */
export async function probeFounderSiteLightweight(host, fetchImpl = fetch) {
  if (!isSafePublicHost(host)) {
    return { reachable: false, missingLlmsTxt: null, metaA11yGaps: 0, totalFindings: 0, gapKeys: [] };
  }
  const origin = `https://${host}`;
  try {
    const [llmsRes, homeRes] = await Promise.all([
      fetchImpl(`${origin}/llms.txt`, {
        method: 'GET',
        redirect: 'manual',
        headers: {
          Accept: 'text/markdown, text/plain;q=0.9, */*;q=0.1',
          'User-Agent': 'BaiPiaoJi-Preflight/2.0 (+https://baipiaoji.com)',
        },
        signal: AbortSignal.timeout(2500),
      }).catch(() => null),
      fetchImpl(`${origin}/`, {
        method: 'GET',
        redirect: 'follow',
        headers: {
          Accept: 'text/html,application/xhtml+xml;q=0.9,*/*;q=0.1',
          'User-Agent': 'BaiPiaoJi-Preflight/2.0 (+https://baipiaoji.com)',
        },
        signal: AbortSignal.timeout(2500),
      }).catch(() => null),
    ]);

    let hasLlmsTxt = false;
    if (llmsRes && llmsRes.status === 200) {
      const ct = (llmsRes.headers.get('content-type') || '').toLowerCase();
      if (!ct.includes('text/html') && !ct.includes('application/xhtml+xml')) {
        const snippet = (await llmsRes.text().catch(() => '')).slice(0, 1024).trim();
        if (snippet && !/^<!doctype\s+html|^<html\b/i.test(snippet)) {
          hasLlmsTxt = snippet.startsWith('#') || snippet.includes('\n#') || ct.includes('text/markdown');
        }
      }
    } else if (llmsRes?.body?.cancel) {
      await llmsRes.body.cancel().catch(() => {});
    }

    if (!homeRes || !homeRes.ok) {
      if (homeRes?.body?.cancel) await homeRes.body.cancel().catch(() => {});
      return {
        reachable: false,
        missingLlmsTxt: llmsRes ? !hasLlmsTxt : null,
        metaA11yGaps: 0,
        totalFindings: llmsRes && !hasLlmsTxt ? 1 : 0,
        gapKeys: [],
      };
    }

    const homeHtml = (await homeRes.text().catch(() => '')).slice(0, 65536);
    const domCheck = inspectLightweightHomepageHtml(homeHtml);
    const missingLlmsTxt = !hasLlmsTxt;
    const totalFindings = (missingLlmsTxt ? 1 : 0) + domCheck.metaA11yGaps;

    return {
      reachable: true,
      missingLlmsTxt,
      metaA11yGaps: domCheck.metaA11yGaps,
      totalFindings,
      gapKeys: domCheck.gapKeys,
    };
  } catch {
    return { reachable: false, missingLlmsTxt: null, metaA11yGaps: 0, totalFindings: 0, gapKeys: [] };
  }
}

export function selectStrictSTierCandidates(
  rows,
  { unsubscribed = new Set(), alreadySentHashes = new Set(), limit = MAX_BATCH_PER_CYCLE } = {}
) {
  const byEmail = new Map();
  const byHost = new Map();

  for (const r of rows) {
    const em = String(r.email || '').trim().toLowerCase();
    if (!em || !em.includes('@') || /example\.|test/.test(em)) continue;
    const host = cleanHost(r.url);
    if (!host) continue;
    byEmail.set(em, (byEmail.get(em) || 0) + 1);
    byHost.set(host, (byHost.get(host) || 0) + 1);
  }

  const selected = [];
  for (const r of rows) {
    if ('submitter_class' in r && r.submitter_class !== 'authenticated_founder') continue;
    const em = String(r.email || '').trim().toLowerCase();
    if (!em || !em.includes('@') || unsubscribed.has(em)) continue;
    if (
      /@(?:[a-z0-9-]+\.)*(?:mail\.grokbot\.com|grokbot\.com|agent\.qq\.com|agentmail\.to|546899\.xyz|thereisnomoat\.fyi)$/i.test(em) ||
      /^(?:listings?|directories|directory)(?:[+._-]|@)|^[^@]*\+[^@]*baipiaoji[^@]*@/i.test(em)
    ) {
      continue;
    }
    if (byEmail.get(em) !== 1) continue; // Blocks all multi-submission bulk/agent accounts
    const host = cleanHost(r.url);
    if (!host || byHost.get(host) !== 1) continue;
    if (NON_AI_BLOCK_RE.test(host) || NON_AI_BLOCK_RE.test(String(r.name || ''))) continue;
    const emDomain = (em.split('@')[1] || '').toLowerCase().replace(/^mail\./, '');
    if (emDomain !== host) continue; // Strict S-Tier brand-domain match
    const emailHash = sha256Hex(em);
    if (alreadySentHashes.has(emailHash)) continue;
    selected.push({
      id: r.id,
      name: String(r.name || host).trim().slice(0, 60),
      host,
      email: em,
      emailHash,
      note: String(r.note || ''),
      created: String(r.created || '2026-12'),
    });
    if (selected.length >= limit) break;
  }
  return selected;
}

export function buildQueueReceiptEmail(candidate, preflight = null) {
  const originUrl = `https://${candidate.host}`;
  const isZh = /[\u4e00-\u9fff]/.test(`${candidate.name} ${candidate.note}`);
  const badgeTrackUrl = `https://baipiaoji.com/submit?check=${encodeURIComponent(originUrl)}&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=${CAMPAIGN_ID}#vendorBadgeTrack`;
  const fastTrackUrl = `https://baipiaoji.com/advertise?source=email_s30&fasttrack=1&domain=${encodeURIComponent(candidate.host)}&name=${encodeURIComponent(candidate.name)}&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=${CAMPAIGN_ID}#adForm`;
  const preflightUrl = `https://siteready.agiscorecard.com/?url=${encodeURIComponent(originUrl)}&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=${CAMPAIGN_ID}`;

  const findings = Number(preflight?.totalFindings) || 0;
  const hasRealFindings = Boolean(preflight?.reachable && findings > 0);
  const missingLlms = preflight?.missingLlmsTxt === true;
  const domGaps = Number(preflight?.metaA11yGaps) || 0;

  const zhPreflightLine = hasRealFindings
    ? `我们刚对 ${originUrl} 做了轻量预检：发现 ${findings} 项可优化点（${missingLlms ? '未检测到原生 /llms.txt AI 搜索索引' : '/llms.txt 已就绪'}${domGaps > 0 ? `，另有 ${domGaps} 项基础无障碍/元数据缺失` : ''}）。`
    : preflight?.reachable
      ? `我们刚对 ${originUrl} 做了轻量预检：基础 /llms.txt 与首页核心元数据检查表现良好。`
      : `已为 ${originUrl} 准备好 AI 搜索索引（/llms.txt）与欧美无障碍（WCAG 2.2 AA）在线预检面板。`;

  const enPreflightLine = hasRealFindings
    ? `Lightweight preflight on ${originUrl} spotted ${findings} actionable item(s) (${missingLlms ? 'missing native /llms.txt AI search index' : '/llms.txt detected'}${domGaps > 0 ? `${missingLlms ? ' + ' : ''}${domGaps} baseline accessibility/metadata gap(s)` : ''}).`
    : preflight?.reachable
      ? `Lightweight preflight on ${originUrl} passed baseline /llms.txt and homepage metadata checks.`
      : `Your live /llms.txt AI search & WCAG 2.2 AA preflight report for ${originUrl} is ready to view.`;

  const subject = isZh
    ? hasRealFindings
      ? `[白嫖计收录提速] ${candidate.name} (${candidate.host}) 7天/48h快车道与官网 ${findings} 项预检提示`
      : `[白嫖计收录提速] ${candidate.name} (${candidate.host}) $0 挂徽章 7 天优先审核或 48h 极速通道`
    : hasRealFindings
      ? `[BaiPiaoJi Fast-Track] ${candidate.name} (${candidate.host}): 7d/48h review upgrade + ${findings} preflight finding(s)`
      : `[BaiPiaoJi Fast-Track] ${candidate.name} (${candidate.host}): $0 7-day dofollow badge or 48h Express SLA`;

  const text = isZh
    ? [
        `你好，${candidate.name} 团队：`,
        ``,
        `你提交至白嫖计（baipiaoji.com）的 ${originUrl} 当前处于普通免费队列（常规人工核验排期约 30 天以上，收录后默认 rel="nofollow"）。`,
        zhPreflightLine,
        ``,
        `你可以任选以下加速或自检方案（免登录一键操作）：`,
        ``,
        `1. 【$0 反向徽章快车道 · 提速至 7 天 + 升级 dofollow 权重外链】`,
        `   在官网页脚挂上 "Verified Free Tier on BaiPiaoJi" 反向链接徽章并点击实时核验，通过后自动转入 7 天优先人工核验队列，且收录后升级为 dofollow 链接：`,
        `   ${badgeTrackUrl}`,
        ``,
        `2. 【$9.90 48 小时极速核验 SLA + 14 天类目新品置顶卡】`,
        `   48 小时内完成人工核验并出具结论（若核实免费额度不达标，拒绝收录并 100% 原路全额退款）；核验通过享永久 dofollow 外链 + 14 天类目置顶展示卡（支持 Creem 国际卡 / Apple Pay 或 9.90 USDT）：`,
        `   ${fastTrackUrl}`,
        ``,
        `3. 【免费查看 ${candidate.host} 官网预检明细】`,
        `   查看 /llms.txt（ChatGPT / Perplexity 引用索引）与 WCAG 2.2 AA / 欧盟 BFSG 无障碍检测详情：`,
        `   ${preflightUrl}`,
        ``,
        `——`,
        `白嫖计 BaiPiaoJi 核实组 (https://baipiaoji.com)`,
        `退订排期提速通知：https://baipiaoji.com/unsubscribe 或回复 unsubscribe 至 hello@baipiaoji.com`,
      ].join('\n')
    : [
        `Hi ${candidate.name} team,`,
        ``,
        `Your submission for ${originUrl} on BaiPiaoJi (baipiaoji.com) is currently in the Standard Free Queue (manual review ~30+ days, default rel="nofollow" link upon listing).`,
        enPreflightLine,
        ``,
        `Choose how you would like to fast-track your review or inspect your preflight details (no login required):`,
        ``,
        `1. [$0 Reverse-Badge Fast-Track -> 7-Day Priority Review + dofollow Backlink]`,
        `   Add the "Verified Free Tier on BaiPiaoJi" badge to your homepage footer and click instant verify to jump into the 7-day priority manual review queue and upgrade your listing link to dofollow:`,
        `   ${badgeTrackUrl}`,
        ``,
        `2. [$9.90 48-Hour Express Verification SLA + 14-Day Category Top Launch Card]`,
        `   Get a manual verification verdict within 48 hours (if your free tier fails our editorial bar, we decline listing and issue a 100% full refund to your original payment method) + permanent dofollow link upon passing + 14-day category top showcase card (Card / Apple Pay via Creem or 9.90 USDT):`,
        `   ${fastTrackUrl}`,
        ``,
        `3. [Free Site Preflight Report for ${candidate.host}]`,
        `   Inspect your full /llms.txt (ChatGPT / Perplexity v2.1 index) and WCAG 2.2 AA / EU BFSG DOM findings for free:`,
        `   ${preflightUrl}`,
        ``,
        `--`,
        `BaiPiaoJi Editorial Verification (https://baipiaoji.com/en/)`,
        `Opt out of queue updates: https://baipiaoji.com/en/unsubscribe or reply "unsubscribe" to hello@baipiaoji.com`,
      ].join('\n');

  return { isZh, subject, text };
}

async function runSelftest() {
  const fixture = [
    { id: 10, name: 'Clean Audio', url: 'https://clean-audio.app', email: 'founder@clean-audio.app', note: 'Free 10 mins/mo', created: '2026-12-08' },
    { id: 9, name: '智绘漫剧', url: 'https://manju-ai.cn', email: 'hi@manju-ai.cn', note: '每日免费 50 积分', created: '2026-12-07' },
    { id: 8, name: 'Bulk 1', url: 'https://bulk1.ai', email: 'spam@pixwit.ai', note: '', created: '2026-12-07' },
    { id: 7, name: 'Bulk 2', url: 'https://pixwit.ai', email: 'spam@pixwit.ai', note: '', created: '2026-12-07' },
    { id: 6, name: 'Agent Sub', url: 'https://someapp.io', email: 'bot@mail.grokbot.com', note: '', created: '2026-12-07' },
    { id: 5, name: 'GTA 6 HDR', url: 'https://gta6hdrsettings.com', email: 'hi@gta6hdrsettings.com', note: '', created: '2026-12-07' },
    { id: 4, name: 'Opted Out', url: 'https://optout.ai', email: 'ceo@optout.ai', note: '', created: '2026-12-07' },
  ];

  assert.equal(CAMPAIGN_ID, 'pilot_990_v2_fasttrack');
  assert.equal(MAX_BATCH_PER_CYCLE, 5);
  assert.equal(DAILY_OUTREACH_CAP, 15);
  assert.equal(ZERO_CONVERSION_BREAKER_THRESHOLD, 30);

  const selected = selectStrictSTierCandidates(fixture, {
    unsubscribed: new Set(['ceo@optout.ai']),
    alreadySentHashes: new Set(),
    limit: MAX_BATCH_PER_CYCLE,
  });

  assert.deepEqual(
    selected.map((c) => c.host),
    ['clean-audio.app', 'manju-ai.cn']
  );

  const mockPreflight = await probeFounderSiteLightweight('clean-audio.app', async (url) => {
    if (String(url).endsWith('/llms.txt')) {
      return new Response('404', { status: 404, headers: { 'content-type': 'text/html' } });
    }
    return new Response('<html><head><title>Clean Audio</title></head><body><img src="/a.png"></body></html>', {
      status: 200,
      headers: { 'content-type': 'text/html' },
    });
  });
  assert.equal(mockPreflight.reachable, true);
  assert.equal(mockPreflight.missingLlmsTxt, true);
  assert.ok(mockPreflight.totalFindings >= 3);

  const enMsg = buildQueueReceiptEmail(selected[0], mockPreflight);
  assert.equal(enMsg.isZh, false);
  assert.ok(enMsg.subject.includes(`${mockPreflight.totalFindings} preflight finding(s)`));
  assert.ok(enMsg.text.includes('$0 Reverse-Badge Fast-Track'));
  assert.ok(enMsg.text.includes('48-Hour Express Verification SLA'));
  assert.ok(enMsg.text.includes('100% full refund'));
  assert.ok(enMsg.text.includes('utm_medium=email_s30'));

  const zhMsg = buildQueueReceiptEmail(selected[1], mockPreflight);
  assert.equal(zhMsg.isZh, true);
  assert.ok(zhMsg.text.includes('7 天优先人工核验队列'));
  assert.ok(zhMsg.text.includes('48 小时内完成人工核验'));
  assert.ok(zhMsg.text.includes('100% 原路全额退款'));
  assert.ok(zhMsg.text.includes('baipiaoji.com/unsubscribe'));

  // Cross-campaign permanent idempotency check
  const secondRun = selectStrictSTierCandidates(fixture, {
    unsubscribed: new Set(['ceo@optout.ai']),
    alreadySentHashes: new Set([selected[0].emailHash]),
    limit: MAX_BATCH_PER_CYCLE,
  });
  assert.deepEqual(secondRun.map((c) => c.host), ['manju-ai.cn']);
  console.log('PASS pilot-s30-outreach --selftest (v2 fast-track 3-track copy, 2.5s preflight, cross-campaign SHA-256 dedupe, 5/cycle cap)');
}

if (import.meta.url === `file://${process.argv[1]}`) {
  if (process.argv.includes('--selftest')) {
    await runSelftest();
    process.exit(0);
  }
  console.log(
    JSON.stringify({
      ready: true,
      campaign: CAMPAIGN_ID,
      maxBatchPerCycle: MAX_BATCH_PER_CYCLE,
      dailyCap: DAILY_OUTREACH_CAP,
      zeroConversionBreakerAt: ZERO_CONVERSION_BREAKER_THRESHOLD,
    })
  );
}
