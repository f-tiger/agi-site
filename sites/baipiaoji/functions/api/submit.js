// 工具提交接口：成熟目录站都有提交入口，而且多数收「加急费」。
// 本站的差异化就写在门脸上：提交免费，但收录不承诺、更不出售——
// 一切以收录标准为准（官方 URL、≥3 项独立数据、limits 只认官方来源）。
//
// 通道走自家 D1 而不是 mailto：站点没有对外邮箱，写一个 mailto 等于给用户一条死胡同，
// 和「随时可退订」却没有退订实现是同一类假话。落进 submissions 表的东西
// 每日循环与人都能直接读，看得见、处理得了，这才算真通道。
import {getAccount, normalizeEmail} from '../../lib/free-account.js';
import {
  BATCH_UNAUTHENTICATED_LIMIT,
  WRAPPER_FARM_PRIOR_DISTINCT_HOSTS_LIMIT,
  classifySubmissionSource,
  ensureSubmissionsSchema,
  hostOfSubmissionUrl,
} from '../../lib/submissions-schema.js';
import {trafficClass} from '../../lib/traffic-controls.mjs';

export const MIN_SUBMIT_DWELL_MS = 2500;
export const UNVERIFIED_ACCOUNT_SUBMIT_LIMIT = 2;
const TURNSTILE_ACTION = 'tool_submit';
const CANONICAL_ORIGIN = 'https://baipiaoji.com';
const TRACKING_QUERY_RE = /^(?:utm_[a-z0-9_]+|fbclid|gclid|mc_cid|mc_eid|igshid|si)$/i;

export function stripTrackingParams(rawUrl) {
  const u = new URL(String(rawUrl || ''));
  for (const key of [...u.searchParams.keys()]) {
    if (TRACKING_QUERY_RE.test(key)) u.searchParams.delete(key);
  }
  return u.href;
}

function safeHttpsCheckoutUrl(raw) {
  const s = String(raw || '').trim();
  if (!s) return '';
  try {
    const u = new URL(s);
    if (u.protocol !== 'https:' || u.username || u.password) return '';
    return u.href;
  } catch {
    return '';
  }
}

async function verifyTurnstileToken({ token, secret, remoteip, hostnames, fetchImpl = fetch }) {
  if (typeof token !== 'string' || token.length === 0 || token.length > 2048 || !secret) {
    return { ok: false, reason: 'missing_token' };
  }
  const expectedHostnames = new Set(
    String(hostnames || 'baipiaoji.com')
      .split(',')
      .map((h) => h.trim().toLowerCase())
      .filter(Boolean)
  );
  if (expectedHostnames.size === 0) return { ok: false, reason: 'missing_hostnames' };

  try {
    const params = new URLSearchParams({ secret, response: token });
    if (remoteip) params.set('remoteip', remoteip);
    const res = await fetchImpl('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      signal: AbortSignal.timeout(10_000),
      body: params,
    });
    if (!res.ok) return { ok: false, reason: `http_${res.status}` };
    const result = await res.json();
    const resHost = String(result?.hostname || '').trim().toLowerCase();
    const actionOk = !result?.action || result.action === TURNSTILE_ACTION;
    if (result?.success === true && actionOk && expectedHostnames.has(resHost)) {
      return { ok: true };
    }
    return { ok: false, reason: 'siteverify_rejected' };
  } catch {
    return { ok: false, reason: 'siteverify_error' };
  }
}

export async function onRequestGet({ env }) {
  const siteKey = String(env?.TURNSTILE_SITE_KEY || env?.CF_TURNSTILE_SITE_KEY || '').trim();
  const fastTrackUrl = safeHttpsCheckoutUrl(
    env?.CREEM_FAST_TRACK_CHECKOUT_URL || env?.CREEM_FAST_TRACK_19_URL || ''
  );
  return new Response(
    JSON.stringify({
      ok: true,
      auth_required_for_free_queue: String(env?.BPJ_ALLOW_ANON_FREE_SUBMIT || '') !== '1',
      turnstile_site_key: siteKey,
      fast_track_checkout_url: fastTrackUrl,
      min_dwell_ms: MIN_SUBMIT_DWELL_MS,
    }),
    {
      status: 200,
      headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' },
    }
  );
}

const RESEND_ENDPOINT = 'https://api.resend.com/emails';
const DEFAULT_MAIL_FROM = 'BaiPiaoJi <verify@baipiaoji.com>';

function resolveReceiptFrom(env) {
  const from = String(env?.ACCOUNT_MAIL_FROM || DEFAULT_MAIL_FROM).trim();
  if (!from || /[\r\n]/.test(from)) return '';
  const addr = from.match(/<([^<>]+)>\s*$/)?.[1] || from;
  return /^[^\s@]+@[^\s@.]+(\.[^\s@.]+)+$/.test(addr.trim().toLowerCase()) ? from : '';
}

function safeOriginForLinks(rawUrl) {
  try {
    const u = new URL(String(rawUrl || ''));
    if (u.protocol !== 'https:' || u.username || u.password || u.port) return '';
    return u.origin;
  } catch {
    return '';
  }
}

async function sendOAuthSubmitReceipt({
  env,
  origin,
  recipient,
  accountId,
  toolName,
  toolUrl,
  referer,
  fetchImpl = fetch,
}) {
  const resendKey = String(env?.RESEND_API_KEY || '').trim();
  const mailFrom = resolveReceiptFrom(env);
  if (!resendKey || !mailFrom || !recipient) return false;

  const isEn = /\/en(?:\/|$)/.test(String(referer || ''));
  const prefix = isEn ? '/en' : '';
  const cleanOrigin = safeOriginForLinks(toolUrl);
  const consoleUrl = `${origin}${prefix}/account#account-maker-panel`;
  const badgeTrackUrl = cleanOrigin
    ? `${origin}${prefix}/submit?check=${encodeURIComponent(cleanOrigin)}#statusCheck`
    : `${origin}${prefix}/submit#statusCheck`;
  const fastTrackUrl = `${origin}${prefix}/advertise?source=submit_receipt&fasttrack=1&tier=fasttrack29#adForm`;
  const siteReadyUrl = cleanOrigin
    ? `https://siteready.agiscorecard.com/?url=${encodeURIComponent(cleanOrigin)}&utm_source=baipiaoji&utm_medium=submit_receipt`
    : 'https://siteready.agiscorecard.com/?utm_source=baipiaoji&utm_medium=submit_receipt';

  const safeTool = String(toolName || '').replace(/[\r\n]+/g, ' ').slice(0, 80);
  const subject = isEn
    ? `BaiPiaoJi receipt: "${safeTool}" is in the review queue`
    : `白嫖计提交回执：「${safeTool}」已进入免费收录核实队列`;
  const text = [
    `[中文] 您登录的白嫖计厂商账户刚刚提交了「${safeTool}」(${toolUrl})，已进入免费人工核实队列（常规排期约 30 天）。`,
    `• 查看进度 / 厂商控制台：${consoleUrl}`,
    `• $0 社区徽章提速（粘贴自托管 SVG 徽章实时核验，进入 7 天优先队列）：${badgeTrackUrl}`,
    `• $29 / $79 Creem 优先核实与标注赞助位（24–48h 核实，未通过安全校验 100% 退款）：${fastTrackUrl}`,
    `• 免费 WCAG 2.2 AA & llms.txt 官网预检：${siteReadyUrl}`,
    '',
    `[EN] Your verified BaiPiaoJi founder account submitted "${safeTool}" (${toolUrl}). It is now in our free editorial review queue (~30d standard queue).`,
    `• Founder Console & status: ${consoleUrl}`,
    `• $0 Self-Hosted SVG Badge Fast-Track (verify live for 7-day priority review): ${badgeTrackUrl}`,
    `• $29 / $79 Creem Priority Review + Labeled Sponsored Slot (24–48h; 100% refund if ineligible): ${fastTrackUrl}`,
    `• Free WCAG 2.2 AA & llms.txt preflight scan: ${siteReadyUrl}`,
    '',
    '这是一封账户提交事务回执，仅发送给已验证登录账户，不会订阅营销推广。',
    'This transactional receipt is sent only to your signed-in verified account and does not subscribe you to marketing.',
  ].join('\n');

  const keyHash = `${accountId}:${safeTool}:${toolUrl}`.replace(/[^a-zA-Z0-9_-]/g, '').slice(0, 80);
  const res = await fetchImpl(RESEND_ENDPOINT, {
    method: 'POST',
    redirect: 'manual',
    signal: AbortSignal.timeout(8000),
    headers: {
      Authorization: `Bearer ${resendKey}`,
      'Content-Type': 'application/json',
      'Idempotency-Key': `bpj-submit-receipt-${keyHash}`,
    },
    body: JSON.stringify({
      from: mailFrom,
      to: [recipient],
      reply_to: 'hello@baipiaoji.com',
      subject,
      text,
    }),
  });
  return Boolean(res && res.ok);
}

export async function onRequestPost(ctx) {
  const { request, env } = ctx;
  const json = (obj, status = 200) =>
    new Response(JSON.stringify(obj), {
      status,
      headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' },
    });

  try {
    // 前置反爬阻断：已知爬虫 / 自动化脚本 / 异常伪造 UA 直接拒绝，不消耗 D1 读写。
    const tc = trafficClass(request);
    if (tc !== 'unclassified') return json({ ok: false, code: 'bot_blocked' }, 403);

    const b = await request.json().catch(() => ({}));

    // 蜜罐：真人看不见 website 字段。静默返回成功但不标记 verified，前端绝不上报转化事件。
    if (String(b.website || '').trim()) return json({ ok: true, code: 'ok', verified: false });

    const allowAnon = String(env?.BPJ_ALLOW_ANON_FREE_SUBMIT || '') === '1';

    // 客户端表单耗时检测：拦截显式传入且 < 2500ms 的瞬时脚本提交（缺省时兼容已登录/历史单测直调）。
    if (
      typeof b._t === 'number' &&
      Number.isFinite(b._t) &&
      b._t >= 0 &&
      b._t < MIN_SUBMIT_DWELL_MS &&
      !allowAnon
    ) {
      return json({ ok: false, code: 'bot_blocked', reason: 'too_fast', min_dwell_ms: MIN_SUBMIT_DWELL_MS }, 403);
    }

    const name = String(b.name || '').trim().slice(0, 80);
    let note = String(b.note || '').trim().slice(0, 500);
    let email = String(b.email || '').trim().toLowerCase().slice(0, 254);
    let url = String(b.url || '').trim().slice(0, 300);
    let sourceUrl = String(b.source_url || b.pricing_url || '').trim().slice(0, 300);

    if (!name) return json({ ok: false, code: 'noname' }, 400);
    // URL 必须能解析且是 http(s)——这是收录标准的第一道门（官方 URL），同时剥离 utm_* 等追踪参数防止去重绕过
    try {
      const u = new URL(url);
      if (!/^https?:$/.test(u.protocol)) throw new Error('scheme');
      url = stripTrackingParams(u.href);
    } catch {
      return json({ ok: false, code: 'badurl' }, 400);
    }
    if (sourceUrl) {
      try {
        const su = new URL(sourceUrl);
        if (!/^https?:$/.test(su.protocol)) throw new Error('scheme');
        sourceUrl = su.href;
      } catch {
        return json({ ok: false, code: 'badsourceurl' }, 400);
      }
      if (!note.includes(sourceUrl)) {
        const prefix = `[Official source: ${sourceUrl}]`;
        note = (note ? `${prefix} ${note}` : prefix).slice(0, 500);
      }
    }
    // 留了邮箱就顺手校验；不留完全可以——提交不该强制留联系方式
    if (email && !/^[^\s@]+@[^\s@.]+(\.[^\s@.]+)+$/.test(email)) {
      return json({ ok: false, code: 'bademail' }, 400);
    }

    // 反垃圾机器刷榜与商业闭环门禁：免费队列一律强制要求已登录账户（置于 Turnstile 与查重之前，
    // 防止未登录脚本借 Turnstile 绕过注册、或借重复 URL 探测 D1 与虚报 GA4 转化）。
    const user = await getAccount(request, env).catch(() => null);
    if (!user && !allowAnon) {
      return json(
        {
          ok: false,
          code: 'auth_required_for_free_queue',
          tiers: ['fasttrack29', 'homepage79'],
        },
        401
      );
    }

    // Cloudflare Turnstile 服务端 siteverify（配置 TURNSTILE_SECRET_KEY / TURNSTILE_SECRET 后作为登录后附加防刷校验，强制失败关闭）。
    const turnstileSecret = String(env?.TURNSTILE_SECRET_KEY || env?.TURNSTILE_SECRET || '').trim();
    let turnstileVerified = false;
    if (turnstileSecret) {
      const token = String(b.cf_turnstile_response || b['cf-turnstile-response'] || '').trim();
      const remoteip = request.headers.get('CF-Connecting-IP') || '';
      const check = await verifyTurnstileToken({
        token,
        secret: turnstileSecret,
        remoteip,
        hostnames: env?.TURNSTILE_HOSTNAMES || 'baipiaoji.com',
        fetchImpl: env?.__TURNSTILE_FETCH || fetch,
      });
      if (!check.ok) {
        return json({ ok: false, code: 'turnstile_failed', reason: check.reason }, 403);
      }
      turnstileVerified = true;
    }

    await ensureSubmissionsSchema(env.HITS);
    if (user && !email && user.email) {
      email = normalizeEmail(user.email);
    }

    let priorDistinctHosts = 0;
    const newHost = hostOfSubmissionUrl(url);
    if (user && user.id) {
      const priorRowsRes = await env.HITS
        .prepare('SELECT url FROM submissions WHERE account_id = ? LIMIT 15')
        .bind(user.id)
        .all()
        .catch(() => ({ results: [] }));
      const hostSet = new Set();
      for (const pr of priorRowsRes?.results || []) {
        const ph = hostOfSubmissionUrl(pr?.url);
        if (ph && ph !== newHost) hostSet.add(ph);
      }
      priorDistinctHosts = hostSet.size;
    }

    const submitterClass = classifySubmissionSource(request, email, user, { priorDistinctHosts });

    if (user && user.id && priorDistinctHosts >= WRAPPER_FARM_PRIOR_DISTINCT_HOSTS_LIMIT) {
      await env.HITS
        .prepare(
          "UPDATE submissions SET submitter_class = 'ai_agent_delegate' WHERE account_id = ? AND submitter_class IN ('authenticated_founder', 'unverified_account')"
        )
        .bind(user.id)
        .run()
        .catch(() => {});
    }

    // 同一 URL 重复提交不报错也不重复记——若当前已登录且原记录未绑账号（且邮箱已验证一致且非自动化脚本），顺手认领归档
    const dup = await env.HITS.prepare('SELECT id, email, account_id, submitter_class FROM submissions WHERE url = ?').bind(url).first();
    if (dup) {
      let boundAccount = !!(user && dup.account_id === user.id);
      if (user && !dup.account_id && submitterClass === 'authenticated_founder') {
        const dupEmail = String(dup.email || '').trim().toLowerCase();
        const sameVerifiedEmail = !!(user.email && user.email_verified && dupEmail === user.email.toLowerCase());
        if (sameVerifiedEmail) {
          await env.HITS.prepare(
            "UPDATE submissions SET account_id = ?, submitter_class = 'authenticated_founder' WHERE id = ? AND (account_id IS NULL OR account_id = '')"
          ).bind(user.id, dup.id).run();
          boundAccount = true;
        }
      }
      return json({
        ok: true,
        code: 'already',
        verified: true,
        turnstile_verified: turnstileVerified,
        bound_account: boundAccount,
        submitter_class: dup.submitter_class || submitterClass,
        receipt_queued: false,
      });
    }

    // 未验证邮箱的密码账户限额（≤2 条），防止批量脚本注册未验证小号灌水；Google OAuth 与已验证邮箱无此限制。
    if (user && Number(user.email_verified) !== 1) {
      const priorAcc = await env.HITS.prepare('SELECT COUNT(*) AS n FROM submissions WHERE account_id = ?')
        .bind(user.id)
        .first();
      if (Number(priorAcc?.n || 0) >= UNVERIFIED_ACCOUNT_SUBMIT_LIMIT) {
        return json(
          {
            ok: false,
            code: 'email_verification_required',
            limit: UNVERIFIED_ACCOUNT_SUBMIT_LIMIT,
            tiers: ['fasttrack29', 'homepage79'],
          },
          403
        );
      }
    }

    // 兼容历史匿名测试模式下的同邮箱批量限流（≥5 条需绑账号）
    if (!user && email) {
      const prior = await env.HITS.prepare('SELECT COUNT(*) AS n FROM submissions WHERE LOWER(email) = ?').bind(email).first();
      if (Number(prior?.n || 0) >= BATCH_UNAUTHENTICATED_LIMIT) {
        return json({ ok: false, code: 'batch_requires_account', limit: BATCH_UNAUTHENTICATED_LIMIT }, 429);
      }
    }

    const country = (request.cf && request.cf.country) || '';
    const created = new Date().toISOString().slice(0, 10);
    const accountId = user?.id || '';
    const inserted = await env.HITS.prepare(
      'INSERT INTO submissions (name, url, note, email, country, created, status, account_id, submitter_class) SELECT ?,?,?,?,?,?,?,?,? WHERE NOT EXISTS (SELECT 1 FROM submissions WHERE url=?)'
    ).bind(name, url, note, email, country, created, 'new', accountId, submitterClass, url).run();
    if (inserted.meta?.changes === 0) {
      return json({
        ok: true,
        code: 'already',
        verified: true,
        turnstile_verified: turnstileVerified,
        bound_account: !!user,
        submitter_class: submitterClass,
        receipt_queued: false,
      });
    }

    // 0-second transactional receipt: strictly gated on non-automated authenticated_founder & email-verified user.
    // NEVER emails unauthenticated rows, unverified password accounts, or AI Browser Agents / wrapper-farm submitters.
    const resendKey = String(env?.RESEND_API_KEY || '').trim();
    const reqUrl = new URL(request.url);
    const isQaReq = ['qa', '__qa', 'ci', '__ci', '__probe', 'ci_audit'].some((k) => reqUrl.searchParams.has(k));
    const verifiedAccountEmail =
      submitterClass === 'authenticated_founder' &&
      user &&
      user.email &&
      user.id &&
      Number(user.email_verified) === 1 &&
      !user.qa &&
      !isQaReq
        ? normalizeEmail(user.email)
        : '';
    let receiptQueued = false;
    if (verifiedAccountEmail && resendKey) {
      const task = sendOAuthSubmitReceipt({
        env,
        origin: CANONICAL_ORIGIN,
        recipient: verifiedAccountEmail,
        accountId: user.id,
        toolName: name,
        toolUrl: url,
        referer: request.headers.get('Referer') || '',
        fetchImpl: env?.__SUBMIT_RECEIPT_FETCH || fetch,
      }).catch(() => false);
      if (typeof ctx.waitUntil === 'function') {
        ctx.waitUntil(task);
        receiptQueued = true;
      } else if (String(env?.__SUBMIT_RECEIPT_SYNC || '') === '1') {
        receiptQueued = await task;
      }
    }

    return json({
      ok: true,
      code: 'ok',
      verified: true,
      turnstile_verified: turnstileVerified,
      bound_account: !!user,
      submitter_class: submitterClass,
      receipt_queued: receiptQueued,
    });
  } catch (e) {
    return json({ ok: false, code: 'error' }, 500);
  }
}

