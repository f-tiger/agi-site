// 退订接口。
//
// 存在的理由很直接：站上两处文案都写着「随时可退订」/「unsubscribe any time」，
// 而在这个文件出现之前，退订**根本没有实现**——那两句话是假的。
// 收集邮箱却不给退订路径，既不合规，也不是本站对读者该有的态度。
//
// 两条路径都支持：
//   1. token —— 日后邮件里的一键退订链接带的就是它，订阅时已预先生成；
//   2. email —— 现在还没有发信通道，用户手上不可能有 token，所以必须允许用邮箱退订。
//
// 用邮箱退订意味着别人也能替你退订。这个风险是有意接受的：
// 代价上限是「本该收到的提醒没收到」，而反过来——想退退不掉——才是真正不可接受的那一侧。
export async function onRequestGet({ request }) {
  const url = new URL(request.url);
  const token = String(url.searchParams.get('t') || url.searchParams.get('token') || '')
    .replace(/[^a-z0-9]/gi, '')
    .slice(0, 40);
  const dest = token
    ? `${url.origin}/unsubscribe?t=${encodeURIComponent(token)}`
    : `${url.origin}/unsubscribe`;
  return new Response(null, {
    status: 302,
    headers: {
      Location: dest,
      'Cache-Control': 'no-store',
    },
  });
}

export async function onRequestPost({ request, env }) {
  const json = (obj, status = 200) =>
    new Response(JSON.stringify(obj), {
      status,
      headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' },
    });

  try {
    const reqUrl = new URL(request.url);
    const queryToken = reqUrl.searchParams.get('t') || reqUrl.searchParams.get('token') || '';
    const contentType = String(request.headers.get('Content-Type') || '').toLowerCase();

    let bodyEmail = '';
    let bodyToken = '';
    if (contentType.includes('application/x-www-form-urlencoded')) {
      const form = new URLSearchParams(await request.text().catch(() => ''));
      bodyEmail = form.get('email') || '';
      bodyToken = form.get('token') || form.get('t') || '';
    } else {
      const b = await request.json().catch(() => ({}));
      bodyEmail = b.email || '';
      bodyToken = b.token || b.t || '';
    }

    const email = String(bodyEmail).trim().toLowerCase().slice(0, 254);
    const token = String(bodyToken || queryToken).replace(/[^a-z0-9]/gi, '').slice(0, 40);

    if (!token && !/^[^\s@]+@[^\s@.]+(\.[^\s@.]+)+$/.test(email)) {
      return json({ ok: false, code: 'invalid' }, 400);
    }

    let changed = 0;
    try {
      const res = token
        ? await env.HITS.prepare("UPDATE subs SET status = 'unsub' WHERE token = ?").bind(token).run()
        : await env.HITS.prepare("UPDATE subs SET status = 'unsub' WHERE lower(email) = ?").bind(email).run();
      changed = (res.meta && res.meta.changes) || 0;
    } catch (e) {
      if (!/no such table/i.test(String(e?.message || e))) throw e;
    }

    if (changed === 0 && token) {
      try {
        const rescueRow = await env.HITS.prepare(
          'SELECT order_id, email, lang FROM bpj_ad_rescue WHERE unsub_token = ? LIMIT 1'
        ).bind(token).first();
        if (rescueRow && rescueRow.email) {
          const rEmail = String(rescueRow.email).trim().toLowerCase();
          await env.HITS.prepare(
            'UPDATE bpj_ad_rescue SET rescued_at = -1 WHERE lower(email) = ? AND rescued_at IS NULL'
          ).bind(rEmail).run();
          try {
            const existingSub = await env.HITS.prepare('SELECT id FROM subs WHERE lower(email) = ? LIMIT 1')
              .bind(rEmail)
              .first();
            if (existingSub) {
              await env.HITS.prepare("UPDATE subs SET status = 'unsub' WHERE id = ?").bind(existingSub.id).run();
            } else {
              const created = new Date().toISOString().slice(0, 10);
              await env.HITS.prepare(
                'INSERT INTO subs (email, lang, src, tools, country, created, status, token) VALUES (?,?,?,?,?,?,?,?)'
              ).bind(rEmail, String(rescueRow.lang || 'en').slice(0, 10), '/api/ad-draft', '', '', created, 'unsub', token).run();
            }
          } catch {}
          changed = 1;
        }
      } catch {}
    } else if (email) {
      try {
        await env.HITS.prepare(
          'UPDATE bpj_ad_rescue SET rescued_at = -1 WHERE lower(email) = ? AND rescued_at IS NULL'
        ).bind(email).run();
      } catch {}
    }

    // 查无此人也回统一的 ok + done：否则这个接口就成了「某个邮箱在不在名单里」的查询器，
    // 等于把订阅者名单暴露给任何人枚举。
    void changed;
    return json({ ok: true, code: 'done' });
  } catch (e) {
    return json({ ok: false, code: 'error' }, 500);
  }
}
