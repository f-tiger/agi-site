// 变更分发：把当日已核实的额度/条款变更推给注册了 watch 的 webhook。
// 由每日 CI 在部署完成后触发（也可以手动 curl）。设计成**幂等且不信任调用方**：
// 载荷不从请求里来——端点自己从同源拉 changes.json（那是已核实数据的构建产物），
// 按每个 watch 的 last_sent 去重。重复触发不重发，谁触发都无所谓。
//
// 通知的每一条都是已核实的变更记录，带官方核实日期与工具页链接——
// 机器不写事实，机器只搬运人核实过的事实。

import { digest } from '../../lib/ad-commerce.js';

const CANONICAL_ORIGIN = 'https://baipiaoji.com';
const RESEND_ENDPOINT = 'https://api.resend.com/emails';
const DEFAULT_MAIL_FROM = 'BaiPiaoJi <verify@baipiaoji.com>';
const MAX_SUBS_EMAILS_PER_RUN = 20;

function timingSafeEqualHex(a, b) {
  const sa = String(a || '');
  const sb = String(b || '');
  if (sa.length !== sb.length || sa.length === 0) return false;
  let diff = 0;
  for (let i = 0; i < sa.length; i++) {
    diff |= sa.charCodeAt(i) ^ sb.charCodeAt(i);
  }
  return diff === 0;
}

const json = (o, status = 200) => new Response(JSON.stringify(o), {
  status,
  headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' },
});

function validEmailAddress(value) {
  return /^[^\s@]+@[^\s@.]+(\.[^\s@.]+)+$/.test(String(value || '').trim().toLowerCase());
}

function resolveMailFrom(env) {
  const from = String(env?.ACCOUNT_MAIL_FROM || DEFAULT_MAIL_FROM).trim();
  if (!from || /[\r\n]/.test(from)) return '';
  const addr = from.match(/<([^<>]+)>\s*$/)?.[1] || from;
  return validEmailAddress(addr) ? from : '';
}

function buildSubChangeEmail({ origin, isEn, items, unsubToken }) {
  const top = items.slice(0, 10);
  const unsubUrl = `${origin}${isEn ? '/en' : ''}/unsubscribe?t=${encodeURIComponent(unsubToken)}`;
  const lines = top.map((c) => {
    const page = c.page || `${origin}${isEn ? '/en' : ''}/tools/${c.slug}.html`;
    const fields = Array.isArray(c.fields_changed) && c.fields_changed.length
      ? ` (${c.fields_changed.join(', ')})`
      : '';
    const quota = c.current_quota ? ` — ${c.current_quota}` : '';
    const checked = c.checked || c.date || '';
    return `- [${checked}] ${c.name || c.slug}${fields}${quota}\n  ${page}`;
  });

  if (isEn) {
    const subject = top.length === 1
      ? `BaiPiaoJi verified quota update: ${top[0].name || top[0].slug}`
      : `BaiPiaoJi verified quota updates (${top.length} changes)`;
    const text = [
      'Here are the latest verified AI free-tier quota/policy changes matching your BaiPiaoJi subscription:',
      '',
      ...lines,
      '',
      `Full changelog: ${origin}/en/changes.html`,
      `Manage or unsubscribe anytime (1-click): ${unsubUrl}`,
      '',
      'You received this opt-in alert because you subscribed on baipiaoji.com.',
    ].join('\n');
    return { subject, text };
  }

  const subject = top.length === 1
    ? `白嫖计已核实额度变动：${top[0].name || top[0].slug}`
    : `白嫖计已核实额度变动（${top.length} 条更新）`;
  const text = [
    '以下是你订阅关注的 AI 工具最新已核实免费额度 / 条款变动：',
    '',
    ...lines,
    '',
    `完整变更记录：${origin}/changes.html`,
    `随时一键退订：${unsubUrl}`,
    '',
    '此邮件仅发送给在 baipiaoji.com 主动订阅额度变动提醒的邮箱。',
  ].join('\n');
  return { subject, text };
}

async function ensureSubsDispatchLog(db) {
  await db.prepare(
    `CREATE TABLE IF NOT EXISTS subs_dispatch_log (
      sub_id INTEGER PRIMARY KEY,
      last_sent TEXT NOT NULL DEFAULT '',
      fails INTEGER NOT NULL DEFAULT 0,
      updated_at TEXT NOT NULL DEFAULT ''
    )`
  ).run();
}

export async function handleDispatchChanges({ request, env, fetchImpl = fetch }) {
  if (request.method !== 'POST') return json({ ok: false, reason: 'method' }, 405);
  if (!env?.HITS) return json({ ok: false, reason: 'no_db' }, 500);

  const secret = String(env?.DISPATCH_SECRET || env?.ADS_WATCH_SECRET || '').trim();
  if (secret.length < 16) {
    return json({ ok: false, reason: 'not_configured' }, 503);
  }
  const auth = String(request.headers.get('Authorization') || '');
  const bearer = auth.startsWith('Bearer ') ? auth.slice(7).trim() : '';
  if (!bearer || !timingSafeEqualHex(await digest(secret), await digest(bearer))) {
    return json({ ok: false, reason: 'unauthorized' }, 401);
  }

  const assetOrigin = new URL(request.url).origin;
  const origin = CANONICAL_ORIGIN;
  const changesRes = await env.ASSETS.fetch(new URL('/changes.json', assetOrigin));
  const changes = (await changesRes.json().catch(() => ({}))).changes || [];
  if (!changes.length) {
    return json({
      ok: true,
      watches: 0,
      sent: 0,
      failed: 0,
      subs_checked: 0,
      subs_sent: 0,
      subs_failed: 0,
      subs_mode: 'no_changes',
      note: 'no changes at all',
    });
  }

  let watches = [];
  try {
    const res = await env.HITS.prepare('SELECT * FROM watches WHERE fails < 10').all();
    watches = res?.results || [];
  } catch (e) {
    if (!/no such table/i.test(String(e?.message || e))) throw e;
  }

  let sent = 0;
  let dropped = 0;
  for (const w of watches) {
    const mine = w.slugs === '*' ? changes : changes.filter((c) => w.slugs.split(',').includes(c.slug));
    // last_sent 存「已送达的最大变更日期」；只发比它新的
    const fresh = mine.filter((c) => c.date > (w.last_sent || ''));
    if (!fresh.length) continue;
    const maxDate = fresh.map((c) => c.date).sort().pop();
    const payload = {
      source: 'baipiaoji.com verified free-tier watch',
      docs: `${origin}/watch.html`,
      changes: fresh.map((c) => ({
        date: c.date, slug: c.slug, name: c.name, kind: c.kind,
        fields_changed: c.fields_changed || [],
        current_quota: c.current_quota || '',
        checked: c.checked || '',
        page: c.page || `${origin}/tools/${c.slug}.html`,
      })),
    };
    try {
      const res = await fetchImpl(w.hook, {
        method: 'POST',
        redirect: 'manual',
        headers: { 'content-type': 'application/json', 'user-agent': 'baipiaoji-watch/1.0' },
        body: JSON.stringify(payload),
        signal: AbortSignal.timeout(6000),
      });
      if (res.ok || res.status === 202) {
        await env.HITS.prepare('UPDATE watches SET last_sent=?, fails=0 WHERE id=?').bind(maxDate, w.id).run();
        sent++;
      } else {
        // 4xx/5xx 记一次失败；连续 10 次失败的 watch 停发（上面 WHERE fails<10），
        // 不删——对方修好后可以自己重注册或等我们放宽。静默永久重试只会喂死队列。
        await env.HITS.prepare('UPDATE watches SET fails=fails+1 WHERE id=?').bind(w.id).run();
        dropped++;
      }
    } catch {
      await env.HITS.prepare('UPDATE watches SET fails=fails+1 WHERE id=?').bind(w.id).run();
      dropped++;
    }
  }

  // Opt-in D1 `subs` quota-drift email dispatch via Resend (strictly opt-in, RFC 8058 One-Click unsubscribe).
  const resendKey = String(env?.RESEND_API_KEY || '').trim();
  const mailFrom = resolveMailFrom(env);
  let subsChecked = 0;
  let subsSent = 0;
  let subsFailed = 0;
  let subsMode = 'active_resend';

  if (!resendKey || !mailFrom) {
    subsMode = 'standby_missing_resend_key';
  } else {
    try {
      await ensureSubsDispatchLog(env.HITS);
      const subRowsRes = await env.HITS.prepare(
        `SELECT s.id, s.email, s.lang, s.src, s.tools, s.created, s.status, s.token,
                COALESCE(l.last_sent, '') AS last_sent, COALESCE(l.fails, 0) AS fails
         FROM subs s
         LEFT JOIN subs_dispatch_log l ON l.sub_id = s.id
         WHERE s.status != 'unsub'
           AND s.status NOT IN ('unsubscribed', 'blocked')
           AND COALESCE(s.lang, '') != 'ci'
           AND COALESCE(s.src, '') NOT LIKE '/__ci%'
           AND lower(trim(s.email)) != 'ci-selftest@baipiaoji.com'
           AND COALESCE(l.fails, 0) < 5
         ORDER BY s.id ASC
         LIMIT 50`
      ).all();
      const subs = subRowsRes?.results || [];
      let enChanges = null;
      let attempted = 0;
      const nowIso = new Date().toISOString();

      for (const sub of subs) {
        if (attempted >= MAX_SUBS_EMAILS_PER_RUN) break;
        subsChecked++;
        const email = String(sub.email || '').trim().toLowerCase();
        if (!validEmailAddress(email)) continue;

        const isEn = String(sub.lang || '').toLowerCase() === 'en';
        let feed = changes;
        if (isEn) {
          if (enChanges === null) {
            try {
              const enRes = await env.ASSETS.fetch(new URL('/en/changes.json', assetOrigin));
              if (enRes && enRes.ok) {
                const parsed = await enRes.json().catch(() => ({}));
                enChanges = Array.isArray(parsed.changes) && parsed.changes.length ? parsed.changes : changes;
              } else {
                enChanges = changes;
              }
            } catch {
              enChanges = changes;
            }
          }
          feed = enChanges;
        }

        const followed = String(sub.tools || '')
          .split(',')
          .map((x) => x.trim().toLowerCase())
          .filter(Boolean);
        const mine = followed.length
          ? feed.filter((c) => followed.includes(String(c.slug || '').toLowerCase()))
          : feed;

        const lastSent = String(sub.last_sent || '');
        const created = String(sub.created || '');
        const fresh = lastSent
          ? mine.filter((c) => String(c.date || '') > lastSent)
          : mine.filter((c) => !created || String(c.date || '') >= created);
        if (!fresh.length) continue;

        fresh.sort((a, b) => String(b.date || '').localeCompare(String(a.date || '')));
        const maxDate = fresh.map((c) => String(c.date || '')).sort().pop();
        let unsubToken = String(sub.token || '').replace(/[^a-z0-9]/gi, '').slice(0, 40);
        if (!unsubToken) {
          unsubToken = crypto.randomUUID().replace(/-/g, '').slice(0, 24);
          await env.HITS.prepare("UPDATE subs SET token = ? WHERE id = ? AND (token IS NULL OR token = '')")
            .bind(unsubToken, sub.id)
            .run()
            .catch(() => {});
        }

        const { subject, text } = buildSubChangeEmail({ origin, isEn, items: fresh, unsubToken });
        const unsubEndpoint = `${origin}/api/unsubscribe?t=${encodeURIComponent(unsubToken)}`;
        attempted++;
        try {
          const mailRes = await fetchImpl(RESEND_ENDPOINT, {
            method: 'POST',
            redirect: 'manual',
            signal: AbortSignal.timeout(10000),
            headers: {
              Authorization: `Bearer ${resendKey}`,
              'Content-Type': 'application/json',
              'Idempotency-Key': `bpj-sub-change-${sub.id}-${maxDate}`,
            },
            body: JSON.stringify({
              from: mailFrom,
              to: [email],
              reply_to: 'hello@baipiaoji.com',
              subject,
              text,
              headers: {
                'List-Unsubscribe': `<${unsubEndpoint}>`,
                'List-Unsubscribe-Post': 'List-Unsubscribe=One-Click',
              },
            }),
          });
          if (mailRes.ok) {
            await env.HITS.prepare(
              `INSERT INTO subs_dispatch_log (sub_id, last_sent, fails, updated_at)
               VALUES (?, ?, 0, ?)
               ON CONFLICT(sub_id) DO UPDATE SET last_sent = excluded.last_sent, fails = 0, updated_at = excluded.updated_at`
            ).bind(sub.id, maxDate, nowIso).run();
            subsSent++;
          } else {
            await env.HITS.prepare(
              `INSERT INTO subs_dispatch_log (sub_id, last_sent, fails, updated_at)
               VALUES (?, ?, 1, ?)
               ON CONFLICT(sub_id) DO UPDATE SET fails = subs_dispatch_log.fails + 1, updated_at = excluded.updated_at`
            ).bind(sub.id, lastSent, nowIso).run();
            subsFailed++;
          }
        } catch {
          await env.HITS.prepare(
            `INSERT INTO subs_dispatch_log (sub_id, last_sent, fails, updated_at)
             VALUES (?, ?, 1, ?)
             ON CONFLICT(sub_id) DO UPDATE SET fails = subs_dispatch_log.fails + 1, updated_at = excluded.updated_at`
          ).bind(sub.id, lastSent, nowIso).run();
          subsFailed++;
        }
      }
    } catch (e) {
      if (/no such table/i.test(String(e?.message || e))) {
        subsMode = 'standby_no_subs_table';
      } else {
        subsMode = 'subs_dispatch_error';
      }
    }
  }

  return json({
    ok: true,
    watches: watches.length,
    sent,
    failed: dropped,
    subs_checked: subsChecked,
    subs_sent: subsSent,
    subs_failed: subsFailed,
    subs_mode: subsMode,
  });
}

export async function onRequest(ctx) {
  return handleDispatchChanges(ctx);
}
