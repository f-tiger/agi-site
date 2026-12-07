// Privacy-safe self-serve submission status lookup for founders (zero PII).
// Never exposes email, note, IP, country, or row IDs.

const json = (obj, status = 200) =>
  new Response(JSON.stringify(obj), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
    },
  });

export function normalizeLookupTarget(rawUrl) {
  let candidate = String(rawUrl || '').trim().slice(0, 300);
  if (!candidate) return null;
  if (!/^https?:\/\//i.test(candidate) && /^[a-z0-9.-]+\.[a-z]{2,}(?:\/.*)?$/i.test(candidate)) {
    candidate = `https://${candidate}`;
  }
  try {
    const u = new URL(candidate);
    if (!/^https?:$/.test(u.protocol) || u.username || u.password || u.port) return null;
    const host = u.hostname.replace(/\.$/, '').toLowerCase();
    if (
      !host ||
      !host.includes('.') ||
      /^[\d.]+$/.test(host) ||
      host.includes(':') ||
      host === 'localhost' ||
      /\.(localhost|local|internal|test|invalid|example)$/.test(host)
    ) {
      return null;
    }
    const bareHost = host.replace(/^www\./, '');
    if (!bareHost.includes('.')) return null;
    return {
      origin: `https://${host}`,
      host,
      bareHost,
    };
  } catch {
    return null;
  }
}

function hostOf(rawUrl) {
  try {
    return new URL(String(rawUrl || '')).hostname.replace(/\.$/, '').toLowerCase().replace(/^www\./, '');
  } catch {
    return '';
  }
}

export async function onRequestGet({ request, env }) {
  const reqUrl = new URL(request.url);
  const target = normalizeLookupTarget(reqUrl.searchParams.get('url') || '');
  if (!target) return json({ ok: false, code: 'badurl' }, 400);

  // 1. Check already-published directory.json first
  try {
    if (env?.ASSETS?.fetch) {
      const dirRes = await env.ASSETS.fetch(new URL('/directory.json', reqUrl.origin));
      if (dirRes.ok) {
        const dirData = await dirRes.json();
        const hit = (dirData.tools || []).find((t) => hostOf(t.official_url) === target.bareHost);
        if (hit && hit.slug) {
          return json({
            ok: true,
            state: 'listed',
            slug: String(hit.slug),
            origin: target.origin,
          });
        }
      }
    }
  } catch {
    // Non-fatal; continue to D1 submission queue lookup.
  }

  if (!env?.HITS) return json({ ok: false, code: 'no_db' }, 503);

  try {
    const tableRow = await env.HITS
      .prepare("SELECT count(*) AS n FROM sqlite_schema WHERE type='table' AND name='submissions'")
      .first();
    if (!tableRow || !Number(tableRow.n)) {
      return json({ ok: true, state: 'not_found', origin: target.origin });
    }

    const p1 = `https://${target.bareHost}%`;
    const p2 = `https://www.${target.bareHost}%`;
    const p3 = `http://${target.bareHost}%`;
    const p4 = `http://www.${target.bareHost}%`;

    const rows = await env.HITS
      .prepare(
        `SELECT url, created FROM submissions
         WHERE name NOT LIKE '__ci%'
           AND (lower(url) LIKE ? OR lower(url) LIKE ? OR lower(url) LIKE ? OR lower(url) LIKE ?)
         ORDER BY id ASC LIMIT 25`
      )
      .bind(p1, p2, p3, p4)
      .all()
      .then((r) => (r && r.results) || []);

    const matched = rows.find((r) => hostOf(r.url) === target.bareHost);
    if (!matched) {
      return json({ ok: true, state: 'not_found', origin: target.origin });
    }

    const createdMonth = /^\d{4}-\d{2}/.test(String(matched.created || ''))
      ? String(matched.created).slice(0, 7)
      : null;

    return json({
      ok: true,
      state: 'queued',
      created_month: createdMonth,
      origin: target.origin,
    });
  } catch {
    return json({ ok: false, code: 'error' }, 500);
  }
}
