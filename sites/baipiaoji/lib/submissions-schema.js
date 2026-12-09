import {trafficClass} from './traffic-controls.mjs';

export const BATCH_UNAUTHENTICATED_LIMIT = 5;

let schemaReadyForDb = new WeakSet();

export async function ensureSubmissionsSchema(db) {
  if (!db) throw new Error('database unavailable');
  if (schemaReadyForDb.has(db)) return;

  await db.prepare(
    "CREATE TABLE IF NOT EXISTS submissions (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, url TEXT NOT NULL, note TEXT DEFAULT '', email TEXT DEFAULT '', country TEXT DEFAULT '', created TEXT DEFAULT '', status TEXT DEFAULT 'new', account_id TEXT DEFAULT '', submitter_class TEXT DEFAULT '', badge_verified_at TEXT DEFAULT '', badge_checked_at INTEGER DEFAULT 0)"
  ).run();

  const colsRes = await db.prepare('PRAGMA table_info(submissions)').all();
  const colNames = new Set((colsRes?.results || []).map((c) => c.name));
  if (!colNames.has('account_id')) {
    try { await db.prepare("ALTER TABLE submissions ADD COLUMN account_id TEXT DEFAULT ''").run(); } catch {}
  }
  if (!colNames.has('submitter_class')) {
    try { await db.prepare("ALTER TABLE submissions ADD COLUMN submitter_class TEXT DEFAULT ''").run(); } catch {}
  }
  if (!colNames.has('badge_verified_at')) {
    try { await db.prepare("ALTER TABLE submissions ADD COLUMN badge_verified_at TEXT DEFAULT ''").run(); } catch {}
  }
  if (!colNames.has('badge_checked_at')) {
    try { await db.prepare("ALTER TABLE submissions ADD COLUMN badge_checked_at INTEGER DEFAULT 0").run(); } catch {}
  }

  await db.prepare('CREATE INDEX IF NOT EXISTS submissions_url ON submissions(url)').run();
  await db.prepare('CREATE INDEX IF NOT EXISTS submissions_account_id ON submissions(account_id)').run();
  await db.prepare('CREATE INDEX IF NOT EXISTS submissions_email ON submissions(email)').run();
  schemaReadyForDb.add(db);
}

export function classifySubmissionSource(request, email, user) {
  if (user && user.id) return 'authenticated_founder';
  const em = String(email || '').trim().toLowerCase();
  if (/@(?:mail\.grokbot\.com|agent\.qq\.com)$/i.test(em)) return 'ai_agent_delegate';
  const tc = trafficClass(request);
  if (tc === 'declared_automation' || tc === 'verified_bot' || tc === 'ua_anomaly') return 'ai_agent_delegate';
  return 'human_browser';
}
