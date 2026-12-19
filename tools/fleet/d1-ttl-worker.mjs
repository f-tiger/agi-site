/**
 * Shared Cloudflare Worker/Pages internal D1 TTL daily rollup archival & batched pruner.
 *
 * Mounted on `POST /api/d1-ttl` across the 4 high-read fleet properties (`ecoback-events`,
 * `baipiaoji-hits`, `agiscorecard-events`, `dollscout-events`) so GitHub Actions
 * (`d1-ttl-archive.yml`) can execute automated daily TTL archival via native Worker D1
 * bindings using a scoped bearer secret (`D1_TTL_CRON_SECRET`) with zero external
 * Cloudflare D1-Edit API tokens required.
 */

const ENC = new TextEncoder();

const DB_SPECS = {
  'ecoback-events': [
    {
      table: 'ev',
      dateCol: 'day',
      retentionDays: 60, // affiliate-audit.mjs reads up to -56 days
      archiveTable: 'ev_daily_archive',
      archiveDdl:
        'CREATE TABLE IF NOT EXISTS ev_daily_archive (day TEXT NOT NULL, name TEXT NOT NULL, page TEXT NOT NULL, ua_class TEXT NOT NULL, country TEXT NOT NULL, hits INTEGER NOT NULL, PRIMARY KEY (day, name, page, ua_class, country))',
      rollupSql:
        "INSERT OR REPLACE INTO ev_daily_archive (day, name, page, ua_class, country, hits) SELECT day, COALESCE(name,''), COALESCE(page,''), COALESCE(ua_class,''), COALESCE(country,''), COUNT(*) FROM ev WHERE day = ? GROUP BY day, COALESCE(name,''), COALESCE(page,''), COALESCE(ua_class,''), COALESCE(country,'')",
      deleteMode: 'id',
    },
    {
      table: 'ua_audit',
      dateCol: 'day',
      retentionDays: 30,
      archiveTable: 'ua_audit_daily_archive',
      archiveDdl:
        'CREATE TABLE IF NOT EXISTS ua_audit_daily_archive (day TEXT NOT NULL, ua_class TEXT NOT NULL, hits INTEGER NOT NULL, PRIMARY KEY (day, ua_class))',
      rollupSql:
        "INSERT OR REPLACE INTO ua_audit_daily_archive (day, ua_class, hits) SELECT day, COALESCE(ua_class,''), SUM(hits) FROM ua_audit WHERE day = ? GROUP BY day, COALESCE(ua_class,'')",
      deleteMode: 'rowid',
    },
  ],
  'baipiaoji-hits': [
    {
      table: 'hits',
      dateCol: 'd',
      retentionDays: 45,
      archiveTable: 'hits_daily_archive',
      archiveDdl:
        'CREATE TABLE IF NOT EXISTS hits_daily_archive (d TEXT NOT NULL, path TEXT NOT NULL, lang TEXT NOT NULL, country TEXT NOT NULL, ev TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (d, path, lang, country, ev))',
      rollupSql:
        "INSERT OR REPLACE INTO hits_daily_archive (d, path, lang, country, ev, n) SELECT d, COALESCE(path,''), COALESCE(lang,''), COALESCE(country,''), COALESCE(ev,''), COUNT(*) FROM hits WHERE d = ? GROUP BY d, COALESCE(path,''), COALESCE(lang,''), COALESCE(country,''), COALESCE(ev,'')",
      deleteMode: 'id',
    },
    {
      table: 'bot_daily',
      dateCol: 'd',
      retentionDays: 30,
      archiveTable: 'bot_daily_archive',
      archiveDdl:
        'CREATE TABLE IF NOT EXISTS bot_daily_archive (d TEXT NOT NULL, bot TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (d, bot))',
      rollupSql:
        "INSERT OR REPLACE INTO bot_daily_archive (d, bot, n) SELECT d, COALESCE(bot,''), SUM(n) FROM bot_daily WHERE d = ? GROUP BY d, COALESCE(bot,'')",
      deleteMode: 'day',
    },
  ],
  'agiscorecard-events': [
    {
      table: 'pageviews',
      dateCol: 'day',
      retentionDays: 45,
      archiveTable: 'pageviews_daily_archive',
      archiveDdl:
        'CREATE TABLE IF NOT EXISTS pageviews_daily_archive (day TEXT NOT NULL, path TEXT NOT NULL, ua_class TEXT NOT NULL, hits INTEGER NOT NULL, PRIMARY KEY (day, path, ua_class))',
      rollupSql:
        "INSERT OR REPLACE INTO pageviews_daily_archive (day, path, ua_class, hits) SELECT day, COALESCE(path,''), COALESCE(ua_class,''), SUM(hits) FROM pageviews WHERE day = ? GROUP BY day, COALESCE(path,''), COALESCE(ua_class,'')",
      deleteMode: 'rowid',
    },
    {
      table: 'events',
      dateCol: 'day',
      retentionDays: 60,
      archiveTable: 'events_daily_archive',
      archiveDdl:
        'CREATE TABLE IF NOT EXISTS events_daily_archive (day TEXT NOT NULL, name TEXT NOT NULL, path TEXT NOT NULL, ua_class TEXT NOT NULL, hits INTEGER NOT NULL, PRIMARY KEY (day, name, path, ua_class))',
      rollupSql:
        "INSERT OR REPLACE INTO events_daily_archive (day, name, path, ua_class, hits) SELECT day, COALESCE(name,''), COALESCE(path,''), COALESCE(ua_class,''), COUNT(*) FROM events WHERE day = ? GROUP BY day, COALESCE(name,''), COALESCE(path,''), COALESCE(ua_class,'')",
      deleteMode: 'id',
    },
    {
      table: 'ua_audit',
      dateCol: 'day',
      retentionDays: 30,
      archiveTable: 'ua_audit_daily_archive',
      archiveDdl:
        'CREATE TABLE IF NOT EXISTS ua_audit_daily_archive (day TEXT NOT NULL, ua_class TEXT NOT NULL, hits INTEGER NOT NULL, PRIMARY KEY (day, ua_class))',
      rollupSql:
        "INSERT OR REPLACE INTO ua_audit_daily_archive (day, ua_class, hits) SELECT day, COALESCE(ua_class,''), SUM(hits) FROM ua_audit WHERE day = ? GROUP BY day, COALESCE(ua_class,'')",
      deleteMode: 'rowid',
    },
  ],
  'dollscout-events': [
    {
      table: 'hits',
      dateCol: 'd',
      retentionDays: 45,
      archiveTable: 'hits_daily_archive',
      archiveDdl:
        'CREATE TABLE IF NOT EXISTS hits_daily_archive (d TEXT NOT NULL, path TEXT NOT NULL, lang TEXT NOT NULL, country TEXT NOT NULL, ev TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (d, path, lang, country, ev))',
      rollupSql:
        "INSERT OR REPLACE INTO hits_daily_archive (d, path, lang, country, ev, n) SELECT d, COALESCE(path,''), COALESCE(lang,''), COALESCE(country,''), COALESCE(ev,''), COUNT(*) FROM hits WHERE d = ? GROUP BY d, COALESCE(path,''), COALESCE(lang,''), COALESCE(country,''), COALESCE(ev,'')",
      deleteMode: 'id',
    },
  ],
};

function jsonPrivate(obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: {
      'content-type': 'application/json; charset=utf-8',
      'cache-control': 'no-store',
      'x-robots-tag': 'noindex, nofollow',
    },
  });
}

async function sha256Hex(s) {
  const buf = await crypto.subtle.digest('SHA-256', ENC.encode(String(s || '')));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

function equalHex(a, b) {
  if (!a || !b || a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}

function cutoffIso(retentionDays, nowMs = Date.now()) {
  const d = new Date(nowMs - retentionDays * 86_400_000);
  return d.toISOString().slice(0, 10);
}

export async function runD1TtlForDb(db, dbName, opts = {}) {
  const specs = DB_SPECS[dbName];
  if (!specs) throw new Error(`Unsupported dbName: ${dbName}`);
  const apply = Boolean(opts.apply);
  const includeCounts = Boolean(opts.includeCounts);
  const batchSize = Math.max(200, Math.min(Number(opts.batchSize) || 3000, 5000));
  const maxDays = Math.max(1, Math.min(Number(opts.maxDays) || 7, 60));
  const nowMs = Number.isFinite(opts.nowMs) ? Number(opts.nowMs) : Date.now();

  const results = [];
  for (const spec of specs) {
    const cutoff = cutoffIso(spec.retentionDays, nowMs);
    let beforeRows = null;
    let expiredBefore = null;
    if (includeCounts) {
      const beforeRow = await db.prepare(`SELECT COUNT(*) AS n FROM ${spec.table}`).first();
      beforeRows = Number(beforeRow?.n || 0);
      const expRow = await db
        .prepare(`SELECT COUNT(*) AS n FROM ${spec.table} WHERE ${spec.dateCol} < ?`)
        .bind(cutoff)
        .first();
      expiredBefore = Number(expRow?.n || 0);
    }
    const daysQ = await db
      .prepare(`SELECT DISTINCT ${spec.dateCol} AS day FROM ${spec.table} WHERE ${spec.dateCol} < ? ORDER BY ${spec.dateCol} ASC LIMIT ?`)
      .bind(cutoff, maxDays)
      .all();
    const expiredDays = (daysQ?.results || []).map((r) => String(r.day)).filter(Boolean);

    const rec = {
      db: dbName,
      table: spec.table,
      retention_days: spec.retentionDays,
      cutoff,
      before_rows: beforeRows,
      expired_rows_before: expiredBefore,
      days_selected: expiredDays.length,
      days_processed: 0,
      rows_deleted: 0,
      after_rows: beforeRows,
      mode: apply ? 'apply' : 'dry_run',
    };

    if (apply && expiredDays.length > 0) {
      await db.prepare(spec.archiveDdl).run();
      let deleted = 0;
      let doneDays = 0;
      for (const dayVal of expiredDays) {
        const archChk = await db
          .prepare(`SELECT COUNT(*) AS n FROM ${spec.archiveTable} WHERE ${spec.dateCol} = ?`)
          .bind(dayVal)
          .first();
        if (!Number(archChk?.n || 0)) {
          await db.prepare(spec.rollupSql).bind(dayVal).run();
        }
        if (spec.deleteMode === 'day') {
          const del = await db
            .prepare(`DELETE FROM ${spec.table} WHERE ${spec.dateCol} = ?`)
            .bind(dayVal)
            .run();
          deleted += Number(del?.meta?.changes || 0);
        } else {
          const keyCol = spec.deleteMode === 'id' ? 'id' : 'rowid';
          for (let round = 0; round < 30; round++) {
            const del = await db
              .prepare(`DELETE FROM ${spec.table} WHERE ${keyCol} IN (SELECT ${keyCol} FROM ${spec.table} WHERE ${spec.dateCol} = ? LIMIT ?)`)
              .bind(dayVal, batchSize)
              .run();
            const chg = Number(del?.meta?.changes || 0);
            deleted += chg;
            if (chg < batchSize) break;
          }
        }
        doneDays++;
      }
      rec.days_processed = doneDays;
      rec.rows_deleted = deleted;
      if (includeCounts) {
        const afterRow = await db.prepare(`SELECT COUNT(*) AS n FROM ${spec.table}`).first();
        rec.after_rows = Number(afterRow?.n || 0);
      }
    }
    results.push(rec);
  }
  return results;
}

export async function handleD1TtlRequest(request, env, dbName, dbBinding) {
  if (request.method !== 'POST') return jsonPrivate({ ok: false, code: 'method_not_allowed' }, 405);
  const secret = String(env?.D1_TTL_CRON_SECRET || '').trim();
  if (!dbBinding || secret.length < 24) return jsonPrivate({ ok: false, code: 'not_configured' }, 503);

  const auth = String(request.headers.get('Authorization') || '');
  const token = auth.startsWith('Bearer ') ? auth.slice(7).trim() : '';
  if (!token || token.length > 512) return jsonPrivate({ ok: false, code: 'unauthorized' }, 401);
  const [got, want] = await Promise.all([sha256Hex(token), sha256Hex(secret)]);
  if (!equalHex(got, want)) return jsonPrivate({ ok: false, code: 'unauthorized' }, 401);

  let body = {};
  try {
    const raw = await request.text();
    if (raw.trim()) body = JSON.parse(raw);
  } catch {
    return jsonPrivate({ ok: false, code: 'bad_json' }, 400);
  }

  try {
    const results = await runD1TtlForDb(dbBinding, dbName, {
      apply: Boolean(body?.apply && !body?.dry_run),
      includeCounts: Boolean(body?.include_counts),
      batchSize: body?.batch_size,
      maxDays: body?.max_days,
    });
    return jsonPrivate({ ok: true, db: dbName, results }, 200);
  } catch (err) {
    return jsonPrivate({ ok: false, code: 'ttl_failed', error: String(err?.message || err).slice(0, 200) }, 500);
  }
}
