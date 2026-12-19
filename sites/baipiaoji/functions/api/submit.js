// 工具提交接口：成熟目录站都有提交入口，而且多数收「加急费」。
// 本站的差异化就写在门脸上：提交免费，但收录不承诺、更不出售——
// 一切以收录标准为准（官方 URL、≥3 项独立数据、limits 只认官方来源）。
//
// 通道走自家 D1 而不是 mailto：站点没有对外邮箱，写一个 mailto 等于给用户一条死胡同，
// 和「随时可退订」却没有退订实现是同一类假话。落进 submissions 表的东西
// 每日循环与人都能直接读，看得见、处理得了，这才算真通道。
import {getAccount, normalizeEmail} from '../../lib/free-account.js';
import {BATCH_UNAUTHENTICATED_LIMIT, classifySubmissionSource, ensureSubmissionsSchema} from '../../lib/submissions-schema.js';
import {trafficClass} from '../../lib/traffic-controls.mjs';

export const MIN_SUBMIT_DWELL_MS = 2500;
const TURNSTILE_ACTION = 'tool_submit';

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

export async function onRequestPost({ request, env }) {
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

    // 客户端表单耗时检测：拦截显式传入且 < 2500ms 的瞬时脚本提交（缺省时兼容已登录/历史单测直调）。
    if (
      typeof b._t === 'number' &&
      Number.isFinite(b._t) &&
      b._t >= 0 &&
      b._t < MIN_SUBMIT_DWELL_MS &&
      String(env?.BPJ_ALLOW_ANON_FREE_SUBMIT || '') !== '1'
    ) {
      return json({ ok: false, code: 'bot_blocked', reason: 'too_fast', min_dwell_ms: MIN_SUBMIT_DWELL_MS }, 403);
    }

    const name = String(b.name || '').trim().slice(0, 80);
    let note = String(b.note || '').trim().slice(0, 500);
    let email = String(b.email || '').trim().toLowerCase().slice(0, 254);
    let url = String(b.url || '').trim().slice(0, 300);
    let sourceUrl = String(b.source_url || b.pricing_url || '').trim().slice(0, 300);

    if (!name) return json({ ok: false, code: 'noname' }, 400);
    // URL 必须能解析且是 http(s)——这是收录标准的第一道门（官方 URL），提交时就把好
    try {
      const u = new URL(url);
      if (!/^https?:$/.test(u.protocol)) throw new Error('scheme');
      url = u.href;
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

    // Cloudflare Turnstile 服务端 siteverify（配置 TURNSTILE_SECRET_KEY / TURNSTILE_SECRET 后强制失败关闭）。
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
    const user = await getAccount(request, env).catch(() => null);
    if (user && !email && user.email) {
      email = normalizeEmail(user.email);
    }

    const submitterClass =
      !user && turnstileVerified
        ? 'turnstile_verified_human'
        : classifySubmissionSource(request, email, user);

    // 同一 URL 重复提交不报错也不重复记——若当前已登录且原记录未绑账号（且无邮箱冲突或邮箱已验证一致），顺手认领归档
    const dup = await env.HITS.prepare('SELECT id, email, account_id FROM submissions WHERE url = ?').bind(url).first();
    if (dup) {
      let boundAccount = !!(user && dup.account_id === user.id);
      if (user && !dup.account_id) {
        const dupEmail = String(dup.email || '').trim().toLowerCase();
        const sameVerifiedEmail = !!(user.email && user.email_verified && dupEmail === user.email.toLowerCase());
        if (sameVerifiedEmail) {
          await env.HITS.prepare(
            "UPDATE submissions SET account_id = ? WHERE id = ? AND (account_id IS NULL OR account_id = '')"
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
      });
    }

    // 反垃圾机器刷榜与商业闭环门禁：未登录且未过 Turnstile 的匿名 POST 一律拒绝，防止目录群发机器人写库。
    if (!user && !turnstileVerified && String(env?.BPJ_ALLOW_ANON_FREE_SUBMIT || '') !== '1') {
      return json(
        {
          ok: false,
          code: 'auth_required_for_free_queue',
          tiers: ['fasttrack29', 'homepage79'],
        },
        401
      );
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
      });
    }

    return json({
      ok: true,
      code: 'ok',
      verified: true,
      turnstile_verified: turnstileVerified,
      bound_account: !!user,
      submitter_class: submitterClass,
    });
  } catch (e) {
    return json({ ok: false, code: 'error' }, 500);
  }
}

