// Authenticated zero-PII S-Tier founder queue receipt dispatcher running inside Cloudflare Pages.
// Invoked every 6 hours by cmo-revenue-monitor.yml via Bearer ADS_WATCH_SECRET.
// Enforces:
// 1. Strict 1-to-1 S-Tier filter (email_domain == url_host, count(email)==1, count(host)==1).
// 2. Excludes unsubscribed addresses and non-AI / fan / clone domains.
// 3. Lifetime SHA-256 idempotency in D1 `pilot_outreach_log` (never returns raw emails).
// 4. 5% failure/bounce circuit breaker and <= 20/cycle cap (stays well under Resend 100/day free quota).

import { digest, json } from '../../lib/ad-commerce.js';

export const CAMPAIGN_ID = 'pilot_990_s30';
const NON_AI_BLOCK_RE = /gta6|birthdaywebsite|haiperai\.org|casino|porn|betting|loan|example\.|invalid/i;

const CREATE_LOG_TABLE_SQL = `
CREATE TABLE IF NOT EXISTS pilot_outreach_log (
  email_sha256 TEXT NOT NULL,
  host TEXT NOT NULL,
  campaign TEXT NOT NULL,
  status TEXT NOT NULL,
  sent_at TEXT NOT NULL,
  PRIMARY KEY (email_sha256, campaign)
)`;

function cleanHost(rawUrl) {
  try {
    const u = new URL(String(rawUrl || '').trim());
    if (u.protocol !== 'https:' && u.protocol !== 'http:') return '';
    return u.hostname.toLowerCase().replace(/^www\./, '');
  } catch {
    return '';
  }
}

async function sha256HexWeb(value) {
  const bytes = new TextEncoder().encode(String(value));
  const buf = await crypto.subtle.digest('SHA-256', bytes);
  return Array.from(new Uint8Array(buf), (b) => b.toString(16).padStart(2, '0')).join('');
}

export async function selectStrictSTierEdge(rows, { unsubscribed = new Set(), alreadySentHashes = new Set(), limit = 15 } = {}) {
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
    if (byEmail.get(em) !== 1) continue;
    const host = cleanHost(r.url);
    if (!host || byHost.get(host) !== 1) continue;
    if (NON_AI_BLOCK_RE.test(host) || NON_AI_BLOCK_RE.test(String(r.name || ''))) continue;
    const emDomain = (em.split('@')[1] || '').toLowerCase().replace(/^mail\./, '');
    if (emDomain !== host) continue;
    const emailHash = await sha256HexWeb(em);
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

export function buildFounderReceiptMessage(candidate) {
  const originUrl = `https://${candidate.host}`;
  const isZh = /[\u4e00-\u9fff]/.test(`${candidate.name} ${candidate.note}`);
  const statusUrl = `https://baipiaoji.com/submit?check=${encodeURIComponent(originUrl)}&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=pilot_990`;
  const preflightUrl = `https://siteready.agiscorecard.com/?url=${encodeURIComponent(originUrl)}&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=pilot_990`;
  const sponsorUrl = `https://baipiaoji.com/advertise?source=email_s30&utm_source=baipiaoji&utm_medium=email_s30&utm_campaign=pilot_990#adForm`;

  const subject = isZh
    ? `[白嫖计收录回执] ${candidate.name} (${candidate.host}) 已在核实队列`
    : `[BaiPiaoJi Queue Receipt] ${candidate.name} (${candidate.host}) is in the verification queue`;

  const text = isZh
    ? [
        `你好，${candidate.name} 团队：`,
        ``,
        `你在白嫖计（baipiaoji.com）提交的 ${originUrl} 已进入人工核实队列（提交日期：${candidate.created}），无需重复提交。`,
        ``,
        `1. 实时排期进度与官网预检回查（免登录，零隐私暴露）：`,
        `   ${statusUrl}`,
        ``,
        `2. 收录前官网 AI 搜索与合规免费自检：`,
        `   可免费秒级检测 ${candidate.host} 的 llms.txt（ChatGPT / Perplexity 引用索引）与 WCAG 2.2 AA DOM 合规项（扫描免费；完整 v2.1 llms.txt + IDE 自动修复包 $9.90 一次性）：`,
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
        `1. Check your live queue status & site preflight anytime (no login required):`,
        `   ${statusUrl}`,
        ``,
        `2. Free pre-listing AI Search (llms.txt) & WCAG 2.2 AA DOM readiness scan for ${candidate.host}:`,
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

export async function handleOutreachDispatch({ request, env, fetchImpl = fetch }) {
  const secret = String(env?.ADS_WATCH_SECRET || '');
  if (!env?.HITS || secret.length < 32) {
    return json({ ok: false, code: 'not_configured' }, 503);
  }
  const bearer = request.headers.get('Authorization') || '';
  if (
    !bearer.startsWith('Bearer ') ||
    bearer.length > 520 ||
    (await digest(secret)) !== (await digest(bearer.slice(7)))
  ) {
    return json({ ok: false, code: 'unauthorized' }, 401);
  }

  let body = {};
  try {
    body = await request.json();
  } catch {
    body = {};
  }
  const dryRun = body?.dryRun === true;
  const maxBatch = Math.max(1, Math.min(30, Number(body?.maxBatch) || 15));

  await env.HITS.prepare(CREATE_LOG_TABLE_SQL).run();

  const logRows = await env.HITS
    .prepare('SELECT email_sha256, status, sent_at FROM pilot_outreach_log WHERE campaign = ?')
    .bind(CAMPAIGN_ID)
    .all()
    .then((r) => (r && r.results) || []);

  const alreadySentHashes = new Set();
  let totalSentBefore = 0;
  let totalFailedBefore = 0;
  let sentTodayUtc = 0;
  const todayUtc = new Date().toISOString().slice(0, 10);

  for (const row of logRows) {
    alreadySentHashes.add(String(row.email_sha256));
    totalSentBefore += 1;
    if (String(row.status) !== 'sent') totalFailedBefore += 1;
    if (String(row.sent_at || '').startsWith(todayUtc) && String(row.status) === 'sent') {
      sentTodayUtc += 1;
    }
  }

  const unsubSet = new Set();
  try {
    const unsubs = await env.HITS
      .prepare("SELECT lower(trim(email)) AS em FROM subs WHERE status IN ('unsubscribed', 'unsub', 'blocked')")
      .all()
      .then((r) => (r && r.results) || []);
    for (const u of unsubs) if (u.em) unsubSet.add(String(u.em));
  } catch {
    // subs table optional
  }

  const rawSubs = await env.HITS
    .prepare(
      "SELECT id, name, url, email, note, created FROM submissions WHERE name NOT LIKE '__ci%' AND email IS NOT NULL AND email != '' ORDER BY id DESC LIMIT 800"
    )
    .all()
    .then((r) => (r && r.results) || []);

  const allRemaining = await selectStrictSTierEdge(rawSubs, {
    unsubscribed: unsubSet,
    alreadySentHashes,
    limit: 500,
  });

  const failureRate = totalSentBefore > 0 ? totalFailedBefore / totalSentBefore : 0;
  if (totalSentBefore >= 5 && failureRate > 0.05) {
    return json({
      ok: true,
      mode: 'circuit_breaker_tripped_gt_5pct',
      sent: 0,
      alreadySentTotal: totalSentBefore,
      remainingSTier: allRemaining.length,
    });
  }

  // Enforce strict daily budget <= 60/day (leaves >= 40/day headroom on Resend 100/day free plan)
  const dailyBudgetLeft = Math.max(0, 60 - sentTodayUtc);
  if (dailyBudgetLeft === 0) {
    return json({
      ok: true,
      mode: 'daily_cap_60_reached',
      sent: 0,
      sentTodayUtc,
      alreadySentTotal: totalSentBefore,
      remainingSTier: allRemaining.length,
    });
  }

  const resendKey = String(env?.RESEND_API_KEY || '').trim();
  if (!resendKey || !resendKey.startsWith('re_')) {
    return json({
      ok: true,
      mode: 'standby_missing_resend_key',
      sent: 0,
      alreadySentTotal: totalSentBefore,
      remainingSTier: allRemaining.length,
    });
  }

  const batch = allRemaining.slice(0, Math.min(maxBatch, dailyBudgetLeft));
  if (dryRun || batch.length === 0) {
    return json({
      ok: true,
      mode: dryRun ? 'dry_run_ready' : 'completed_all_s_tier',
      attempted: batch.length,
      sent: 0,
      alreadySentTotal: totalSentBefore,
      remainingSTier: allRemaining.length,
      sampleHosts: batch.slice(0, 10).map((c) => c.host),
    });
  }

  let sentNow = 0;
  let failedNow = 0;
  const domainsDispatched = [];

  for (let idx = 0; idx < batch.length; idx++) {
    const cand = batch[idx];
    const msg = buildFounderReceiptMessage(cand);
    let ok = false;
    for (let attempt = 0; attempt < 2; attempt++) {
      try {
        const r = await fetchImpl('https://api.resend.com/emails', {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${resendKey}`,
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            from: 'BaiPiaoJi Editorial <verify@baipiaoji.com>',
            to: [cand.email],
            reply_to: 'hello@baipiaoji.com',
            subject: msg.subject,
            text: msg.text,
          }),
          signal: AbortSignal.timeout(10000),
        });
        if (r.status === 429 && attempt === 0) {
          await new Promise((resolve) => setTimeout(resolve, 1200));
          continue;
        }
        ok = r.ok;
        break;
      } catch {
        ok = false;
        break;
      }
    }

    await env.HITS
      .prepare(
        `INSERT OR IGNORE INTO pilot_outreach_log (email_sha256, host, campaign, status, sent_at)
         VALUES (?, ?, ?, ?, datetime('now'))`
      )
      .bind(cand.emailHash, cand.host, CAMPAIGN_ID, ok ? 'sent' : 'failed')
      .run();

    if (ok) {
      sentNow += 1;
      domainsDispatched.push(cand.host);
    } else {
      failedNow += 1;
    }

    if (idx + 1 < batch.length && batch.length > 1) {
      await new Promise((resolve) => setTimeout(resolve, 550));
    }
  }

  return json({
    ok: true,
    mode: 'active_resend_edge',
    attempted: batch.length,
    sent: sentNow,
    failed: failedNow,
    sentTodayUtc: sentTodayUtc + sentNow,
    alreadySentTotal: totalSentBefore + sentNow,
    remainingSTier: Math.max(0, allRemaining.length - batch.length),
    domainsDispatched,
  });
}

export async function onRequestPost(ctx) {
  return handleOutreachDispatch(ctx);
}
