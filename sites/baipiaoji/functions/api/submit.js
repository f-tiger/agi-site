// 工具提交接口：成熟目录站都有提交入口，而且多数收「加急费」。
// 本站的差异化就写在门脸上：提交免费，但收录不承诺、更不出售——
// 一切以收录标准为准（官方 URL、≥3 项独立数据、limits 只认官方来源）。
//
// 通道走自家 D1 而不是 mailto：站点没有对外邮箱，写一个 mailto 等于给用户一条死胡同，
// 和「随时可退订」却没有退订实现是同一类假话。落进 submissions 表的东西
// 每日循环与人都能直接读，看得见、处理得了，这才算真通道。
import {getAccount, normalizeEmail} from '../../lib/free-account.js';
import {BATCH_UNAUTHENTICATED_LIMIT, classifySubmissionSource, ensureSubmissionsSchema} from '../../lib/submissions-schema.js';

export async function onRequestPost({ request, env }) {
  const json = (obj, status = 200) =>
    new Response(JSON.stringify(obj), {
      status,
      headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' },
    });

  try {
    const b = await request.json().catch(() => ({}));

    // 蜜罐：真人看不见 website 字段。静默返回成功，不给机器人调参的反馈。
    if (String(b.website || '').trim()) return json({ ok: true, code: 'ok' });

    const name = String(b.name || '').trim().slice(0, 80);
    const note = String(b.note || '').trim().slice(0, 500);
    let email = String(b.email || '').trim().toLowerCase().slice(0, 254);
    let url = String(b.url || '').trim().slice(0, 300);

    if (!name) return json({ ok: false, code: 'noname' }, 400);
    // URL 必须能解析且是 http(s)——这是收录标准的第一道门（官方 URL），提交时就把好
    try {
      const u = new URL(url);
      if (!/^https?:$/.test(u.protocol)) throw new Error('scheme');
      url = u.href;
    } catch {
      return json({ ok: false, code: 'badurl' }, 400);
    }
    // 留了邮箱就顺手校验；不留完全可以——提交不该强制留联系方式
    if (email && !/^[^\s@]+@[^\s@.]+(\.[^\s@.]+)+$/.test(email)) {
      return json({ ok: false, code: 'bademail' }, 400);
    }

    await ensureSubmissionsSchema(env.HITS);
    const user = await getAccount(request, env).catch(() => null);
    if (user && !email && user.email) {
      email = normalizeEmail(user.email);
    }

    const submitterClass = classifySubmissionSource(request, email, user);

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
      return json({ ok: true, code: 'already', bound_account: boundAccount });
    }

    // 反垃圾机器刷榜与商业闭环门禁（2026-12-17）：85-90%+ 未登录 /submit 均系目录群发机器人。
    // 免费普通队列（nofollow）须先登录 Fleet Google OAuth / 厂商账户验证真人；未登录或自动化代投可直接走 $29/$79 Creem 零人工极速自动上架（dofollow）。
    if (!user && String(env?.BPJ_ALLOW_ANON_FREE_SUBMIT || '') !== '1') {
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
    if (inserted.meta?.changes === 0) return json({ ok: true, code: 'already', bound_account: !!user });

    return json({ ok: true, code: 'ok', bound_account: !!user, submitter_class: submitterClass });
  } catch (e) {
    return json({ ok: false, code: 'error' }, 500);
  }
}
