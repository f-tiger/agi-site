// Authenticated zero-PII S-Tier founder fast-track dispatcher running inside Cloudflare Pages.
// Invoked every 6 hours by cmo-revenue-monitor.yml via Bearer ADS_WATCH_SECRET.
// Enforces:
// 1. Strict 1-to-1 S-Tier filter (email_domain == url_host, count(email)==1, count(host)==1).
// 2. Cross-campaign permanent SHA-256 dedupe across ALL rows in D1 `pilot_outreach_log`
//    (previously emailed founders in `pilot_990_s30` NEVER receive a second email).
// 3. Throttled to <= 5 emails / 6h cycle (<= 15 / UTC day).
// 4. Hard zero-conversion circuit breaker: once `pilot_990_v2_fasttrack` sends >= 30 emails,
//    if D1 `email_s30` conversions (status lookups / badge verifications / checkout & SiteReady clicks) == 0,
//    sending halts automatically so the remaining S-Tier founder pool cannot be burned blindly.
// 5. Runs a 2.5s lightweight preflight on `https://<host>` before sending for concrete 3-track copy.

import { digest, json } from '../../lib/ad-commerce.js';
import { isAutomatedSubmitterSignals } from '../../lib/submissions-schema.js';

export const CAMPAIGN_ID = 'pilot_990_v2_fasttrack';
export const MAX_BATCH_PER_CYCLE = 5;
export const DAILY_OUTREACH_CAP = 15;
export const ZERO_CONVERSION_BREAKER_THRESHOLD = 30;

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

function isSafePublicHost(host) {
  const h = String(host || '').trim().toLowerCase().replace(/\.$/, '');
  if (!h || !h.includes('.') || /^[\d.]+$/.test(h) || h.includes(':')) return false;
  if (h === 'localhost' || h === 'baipiaoji.com' || h.endsWith('.baipiaoji.com')) return false;
  if (/\.(localhost|local|internal|test|invalid|example)$/.test(h)) return false;
  return true;
}

function inspectLightweightHomepageHtml(rawHtml) {
  const html = String(rawHtml || '').slice(0, 65536);
  let gaps = 0;
  if (!/<html\b[^>]*\blang\s*=\s*["']?[a-z]{2}/i.test(html)) gaps += 1;
  if (!/<meta\b[^>]*\bname\s*=\s*["']description["']/i.test(html)) gaps += 1;
  if (!/<main\b/i.test(html) && !/\brole\s*=\s*["']main["']/i.test(html)) gaps += 1;
  let missingImgAlt = false;
  for (const m of html.matchAll(/<img\b[^>]*>/gi)) {
    if (!/\balt\s*=/i.test(m[0])) {
      missingImgAlt = true;
      break;
    }
  }
  if (missingImgAlt) gaps += 1;
  if (!/application\/ld\+json/i.test(html)) gaps += 1;
  return gaps;
}

export async function probeFounderSiteLightweightEdge(host, fetchImpl = fetch) {
  if (!isSafePublicHost(host)) {
    return { reachable: false, missingLlmsTxt: null, metaA11yGaps: 0, totalFindings: 0 };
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
      };
    }

    const homeHtml = (await homeRes.text().catch(() => '')).slice(0, 65536);
    const metaA11yGaps = inspectLightweightHomepageHtml(homeHtml);
    const missingLlmsTxt = !hasLlmsTxt;
    return {
      reachable: true,
      missingLlmsTxt,
      metaA11yGaps,
      totalFindings: (missingLlmsTxt ? 1 : 0) + metaA11yGaps,
    };
  } catch {
    return { reachable: false, missingLlmsTxt: null, metaA11yGaps: 0, totalFindings: 0 };
  }
}

async function sha256HexWeb(value) {
  const bytes = new TextEncoder().encode(String(value));
  const buf = await crypto.subtle.digest('SHA-256', bytes);
  return Array.from(new Uint8Array(buf), (b) => b.toString(16).padStart(2, '0')).join('');
}

export async function selectStrictSTierEdge(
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
    if ('submitter_class' in r) {
      if (r.submitter_class !== 'authenticated_founder') continue;
    } else if ('account_id' in r && !String(r.account_id || '').trim()) {
      continue;
    }
    const em = String(r.email || '').trim().toLowerCase();
    if (!em || !em.includes('@') || unsubscribed.has(em)) continue;
    if (isAutomatedSubmitterSignals({ email: em })) continue;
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

export function buildFounderReceiptMessage(candidate, preflight = null) {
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

export async function countEmailS30ConversionsEdge(db) {
  let total = 0;
  try {
    const webRows = await db
      .prepare(
        "SELECT COALESCE(SUM(calls), 0) AS n FROM sr_web_telemetry WHERE day >= '2026-12-12' AND utm_bucket = 'email_s30' AND traffic_class != 'ci_probe'"
      )
      .all()
      .then((r) => (r && r.results) || []);
    total += Number(webRows[0]?.n) || 0;
  } catch {
    // sr_web_telemetry table optional
  }
  try {
    const hitRows = await db
      .prepare(
        "SELECT COUNT(*) AS n FROM hits WHERE d >= '2026-12-08' AND ev != '' AND ev = 'biz' AND COALESCE(lang, '') != 'ci' AND path IN ('/biz/email_s30/click', '/biz/badge/verified')"
      )
      .all()
      .then((r) => (r && r.results) || []);
    total += Number(hitRows[0]?.n) || 0;
  } catch {
    // hits table optional
  }
  return total;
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
  // Strictly clamp per-cycle batch to <= 5 emails/6h cycle
  const requestedBatch = Number(body?.maxBatch) || MAX_BATCH_PER_CYCLE;
  const maxBatch = Math.max(1, Math.min(MAX_BATCH_PER_CYCLE, requestedBatch));

  await env.HITS.prepare(CREATE_LOG_TABLE_SQL).run();

  // Cross-campaign permanent dedupe: read ALL rows across every campaign!
  const logRows = await env.HITS
    .prepare('SELECT email_sha256, campaign, status, sent_at FROM pilot_outreach_log')
    .all()
    .then((r) => (r && r.results) || []);

  const alreadySentHashes = new Set();
  let campaignSentBefore = 0;
  let campaignFailedBefore = 0;
  let sentTodayUtc = 0;
  const todayUtc = new Date().toISOString().slice(0, 10);

  for (const row of logRows) {
    alreadySentHashes.add(String(row.email_sha256));
    const isCurrentCampaign = !row.campaign || String(row.campaign) === CAMPAIGN_ID;
    if (isCurrentCampaign) {
      if (String(row.status) === 'sent') campaignSentBefore += 1;
      else campaignFailedBefore += 1;
    }
    if (String(row.sent_at || '').startsWith(todayUtc) && String(row.status) === 'sent') {
      sentTodayUtc += 1;
    }
  }

  const totalSentAllCampaigns = alreadySentHashes.size;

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
      "SELECT id, name, url, email, note, created, account_id, submitter_class FROM submissions WHERE name NOT LIKE '__ci%' AND email IS NOT NULL AND email != '' AND submitter_class = 'authenticated_founder' ORDER BY id DESC LIMIT 800"
    )
    .all()
    .then((r) => (r && r.results) || []);

  const allRemaining = await selectStrictSTierEdge(rawSubs, {
    unsubscribed: unsubSet,
    alreadySentHashes,
    limit: 500,
  });

  const emailS30Conversions = await countEmailS30ConversionsEdge(env.HITS);

  // Hard zero-conversion circuit breaker at >= 30 sent in pilot_990_v2_fasttrack
  if (campaignSentBefore >= ZERO_CONVERSION_BREAKER_THRESHOLD && emailS30Conversions === 0) {
    return json({
      ok: true,
      mode: 'circuit_breaker_tripped_v2_30_zero_conversion',
      circuitBreakerTripped: true,
      campaign: CAMPAIGN_ID,
      sent: 0,
      campaignSent: campaignSentBefore,
      emailS30Conversions: 0,
      alreadySentTotal: totalSentAllCampaigns,
      remainingSTier: allRemaining.length,
    });
  }

  const campaignAttempts = campaignSentBefore + campaignFailedBefore;
  const failureRate = campaignAttempts > 0 ? campaignFailedBefore / campaignAttempts : 0;
  if (campaignAttempts >= 5 && failureRate > 0.05) {
    return json({
      ok: true,
      mode: 'circuit_breaker_tripped_gt_5pct',
      circuitBreakerTripped: true,
      campaign: CAMPAIGN_ID,
      sent: 0,
      campaignSent: campaignSentBefore,
      alreadySentTotal: totalSentAllCampaigns,
      remainingSTier: allRemaining.length,
    });
  }

  // Enforce strict daily budget <= 15/day
  const dailyBudgetLeft = Math.max(0, DAILY_OUTREACH_CAP - sentTodayUtc);
  if (dailyBudgetLeft === 0) {
    return json({
      ok: true,
      mode: 'daily_cap_15_reached',
      campaign: CAMPAIGN_ID,
      sent: 0,
      sentTodayUtc,
      campaignSent: campaignSentBefore,
      alreadySentTotal: totalSentAllCampaigns,
      remainingSTier: allRemaining.length,
    });
  }

  const resendKey = String(env?.RESEND_API_KEY || '').trim();
  if (!resendKey || !resendKey.startsWith('re_')) {
    return json({
      ok: true,
      mode: 'standby_missing_resend_key',
      campaign: CAMPAIGN_ID,
      sent: 0,
      campaignSent: campaignSentBefore,
      alreadySentTotal: totalSentAllCampaigns,
      remainingSTier: allRemaining.length,
    });
  }

  // Never overshoot the 30-email conversion gate while conversions == 0
  const gateHeadroom =
    emailS30Conversions === 0
      ? Math.max(0, ZERO_CONVERSION_BREAKER_THRESHOLD - campaignSentBefore)
      : maxBatch;
  const batchLimit = Math.min(maxBatch, dailyBudgetLeft, gateHeadroom);
  const batch = allRemaining.slice(0, batchLimit);

  if (dryRun || batch.length === 0) {
    return json({
      ok: true,
      mode: dryRun ? 'dry_run_ready' : 'completed_all_s_tier',
      campaign: CAMPAIGN_ID,
      attempted: batch.length,
      sent: 0,
      campaignSent: campaignSentBefore,
      emailS30Conversions,
      alreadySentTotal: totalSentAllCampaigns,
      remainingSTier: allRemaining.length,
      sampleHosts: batch.slice(0, 5).map((c) => c.host),
    });
  }

  let sentNow = 0;
  let failedNow = 0;
  const domainsDispatched = [];

  for (let idx = 0; idx < batch.length; idx++) {
    const cand = batch[idx];
    const preflight = await probeFounderSiteLightweightEdge(cand.host, fetchImpl);
    const msg = buildFounderReceiptMessage(cand, preflight);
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
    campaign: CAMPAIGN_ID,
    attempted: batch.length,
    sent: sentNow,
    failed: failedNow,
    sentTodayUtc: sentTodayUtc + sentNow,
    campaignSent: campaignSentBefore + sentNow,
    emailS30Conversions,
    alreadySentTotal: totalSentAllCampaigns + sentNow,
    remainingSTier: Math.max(0, allRemaining.length - batch.length),
    domainsDispatched,
  });
}

export async function onRequestPost(ctx) {
  return handleOutreachDispatch(ctx);
}
