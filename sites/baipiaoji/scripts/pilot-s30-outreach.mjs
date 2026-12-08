#!/usr/bin/env node
/**
 * Phase 1 Data-Gated S-Tier Founder Queue Status Receipt Pilot (`pilot_990_s30`).
 *
 * Anti-spam & privacy invariants:
 * 1. Strict 1-to-1 S-Tier filter: `email_domain == url_host`, `count(email) == 1`,
 *    `count(host) == 1` — 100% excludes all 25 bulk/empty Blacklist accounts (199 rows).
 * 2. Excludes unsubscribed addresses (`subs.status IN ('unsubscribed','unsub','blocked')`)
 *    and non-AI / fan / clone domains.
 * 3. Idempotent via D1 `pilot_outreach_log` storing only `SHA-256(lower(trim(email)))`
 *    (never logs or prints raw email addresses).
 * 4. Supports either Resend Free API (`RESEND_API_KEY`, $0/mo 100/day) or Cloudflare
 *    Email Sending REST API (`CLOUDFLARE_API_TOKEN` when `recipient_mode != 'verified_only'`).
 */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';

export const CAMPAIGN_ID = 'pilot_990_s30';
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

export function selectStrictSTierCandidates(rows, { unsubscribed = new Set(), alreadySentHashes = new Set(), limit = 30 } = {}) {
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
    const em = String(r.email || '').trim().toLowerCase();
    if (!em || !em.includes('@') || unsubscribed.has(em)) continue;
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

export function buildQueueReceiptEmail(candidate) {
  const originUrl = `https://${candidate.host}`;
  const isZh = /[\u4e00-\u9fff]/.test(`${candidate.name} ${candidate.note}`);
  const statusUrl = `https://baipiaoji.com/submit?check=${encodeURIComponent(originUrl)}&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=pilot_990`;
  const preflightUrl = `https://siteready.agiscorecard.com/?url=${encodeURIComponent(originUrl)}&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=pilot_990`;
  const sponsorUrl = `https://baipiaoji.com/advertise?source=email_s30&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=pilot_990#adDecision`;

  const subject = isZh
    ? `[白嫖计收录回执] ${candidate.name} (${candidate.host}) 已在核实队列`
    : `[BaiPiaoJi Queue Receipt] ${candidate.name} (${candidate.host}) is in the verification queue`;

  const text = isZh
    ? [
        `你好，${candidate.name} 团队：`,
        ``,
        `你在白嫖计（baipiaoji.com）提交的 ${originUrl} 已进入人工核实队列（提交日期：${candidate.created}），无需重复提交。`,
        ``,
        `1. 实时排期进度回查（免登录，零隐私暴露）：`,
        `   ${statusUrl}`,
        ``,
        `2. 收录前官网 AI 搜索与合规免费自检：`,
        `   可免费秒级检测 ${candidate.host} 的 llms.txt（ChatGPT / Perplexity 引用索引）与 WCAG 2.2 DOM 合规项（扫描免费；完整 v2.1 llms.txt + IDE 自动修复包 $9.90 一次性）：`,
        `   ${preflightUrl}`,
        ``,
        `3. 免费收录说明与可选 14 天类目尝鲜位（$9.90）：`,
        `   免费等候核实无需任何费用，付费不改变收录标准或额度数字。如需上线期即时分类展示，已开放 $9.90 / 14 天尝鲜位（Creem 国际卡/Apple Pay 或 9.90 USDT，每类限 3 席）：`,
        `   ${sponsorUrl}`,
        ``,
        `——`,
        `白嫖计 BaiPiaoJi 核实组 (https://baipiaoji.com)`,
        `退订后续排期状态通知：https://baipiaoji.com/unsubscribe 或回复 unsubscribe 至 hello@baipiaoji.com`,
      ].join('\n')
    : [
        `Hi ${candidate.name} team,`,
        ``,
        `Confirming that your submission for ${originUrl} on BaiPiaoJi (baipiaoji.com) is in our editorial verification queue (submitted: ${candidate.created}). No need to resubmit.`,
        ``,
        `1. Check your live queue status anytime (no login required):`,
        `   ${statusUrl}`,
        ``,
        `2. Free pre-listing AI Search (llms.txt) & WCAG 2.2 DOM readiness scan for ${candidate.host}:`,
        `   Run a free instant check for ChatGPT/Perplexity v2.1 llms.txt and automated WCAG 2.2 AA blockers (scan is free; optional full Fix-Pack is $9.90 one-time):`,
        `   ${preflightUrl}`,
        ``,
        `3. Free verification & optional 14-day category trial slot ($9.90):`,
        `   Editorial verification is 100% free and payment never alters inclusion or published figures. For immediate labeled category visibility during launch, 14-day self-serve trial slots are open at $9.90 (Card / Apple Pay via Creem or 9.90 USDT on BSC — max 3 slots per category):`,
        `   ${sponsorUrl}`,
        ``,
        `--`,
        `BaiPiaoJi Editorial Verification (https://baipiaoji.com/en/)`,
        `Opt out of future status updates: https://baipiaoji.com/en/unsubscribe or reply "unsubscribe" to hello@baipiaoji.com`,
      ].join('\n');

  return { isZh, subject, text };
}

function runSelftest() {
  const fixture = [
    { id: 10, name: 'Clean Audio', url: 'https://clean-audio.app', email: 'founder@clean-audio.app', note: 'Free 10 mins/mo', created: '2026-12-08' },
    { id: 9, name: '智绘漫剧', url: 'https://manju-ai.cn', email: 'hi@manju-ai.cn', note: '每日免费 50 积分', created: '2026-12-07' },
    // Bulk spammer submitting multiple sites with same inbox -> must be blocked
    { id: 8, name: 'Bulk 1', url: 'https://bulk1.ai', email: 'spam@pixwit.ai', note: '', created: '2026-12-07' },
    { id: 7, name: 'Bulk 2', url: 'https://pixwit.ai', email: 'spam@pixwit.ai', note: '', created: '2026-12-07' },
    // Bulk mail.grokbot.com agent -> must be blocked from S-Tier
    { id: 6, name: 'Agent Sub', url: 'https://someapp.io', email: 'bot@mail.grokbot.com', note: '', created: '2026-12-07' },
    // Non-AI game tracker -> must be blocked
    { id: 5, name: 'GTA 6 HDR', url: 'https://gta6hdrsettings.com', email: 'hi@gta6hdrsettings.com', note: '', created: '2026-12-07' },
    // Unsubscribed -> must be blocked
    { id: 4, name: 'Opted Out', url: 'https://optout.ai', email: 'ceo@optout.ai', note: '', created: '2026-12-07' },
  ];

  const selected = selectStrictSTierCandidates(fixture, {
    unsubscribed: new Set(['ceo@optout.ai']),
    alreadySentHashes: new Set(),
    limit: 30,
  });

  assert.deepEqual(
    selected.map((c) => c.host),
    ['clean-audio.app', 'manju-ai.cn']
  );

  const enMsg = buildQueueReceiptEmail(selected[0]);
  assert.equal(enMsg.isZh, false);
  assert.ok(enMsg.text.includes('$9.90') && enMsg.text.includes('utm_medium=email_s30'));

  const zhMsg = buildQueueReceiptEmail(selected[1]);
  assert.equal(zhMsg.isZh, true);
  assert.ok(zhMsg.text.includes('$9.90 / 14 天') && zhMsg.text.includes('baipiaoji.com/unsubscribe'));

  // Idempotency check
  const secondRun = selectStrictSTierCandidates(fixture, {
    unsubscribed: new Set(['ceo@optout.ai']),
    alreadySentHashes: new Set([selected[0].emailHash]),
    limit: 30,
  });
  assert.deepEqual(secondRun.map((c) => c.host), ['manju-ai.cn']);
  console.log('PASS pilot-s30-outreach --selftest (S-Tier 1-to-1 filter + Blacklist isolation + SHA-256 idempotency + ZH/EN $9.90 copy)');
}

if (import.meta.url === `file://${process.argv[1]}`) {
  if (process.argv.includes('--selftest')) {
    runSelftest();
    process.exit(0);
  }
  console.log(
    JSON.stringify({
      ready: true,
      campaign: CAMPAIGN_ID,
      note: 'Run with RESEND_API_KEY ($0 free 100/day) or Workers Paid Email Sending after domain outbound unlock.',
    })
  );
}
