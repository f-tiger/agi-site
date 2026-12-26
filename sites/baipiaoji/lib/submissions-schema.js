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

export const AUTOMATED_SUBMITTER_DOMAIN_RE =
  /@(?:[a-z0-9-]+\.)*(?:mail\.grokbot\.com|grokbot\.com|agent\.qq\.com|agentmail\.to|546899\.xyz|thereisnomoat\.fyi)$/i;
export const AUTOMATED_SUBMITTER_ALIAS_RE =
  /^(?:listings?|directories|directory)(?:[+._-]|@)|^[^@]*\+[^@]*baipiaoji[^@]*@/i;
export const AUTOMATED_MAKER_HEX_USERNAME_RE = /^maker_[a-z0-9-]+_[a-f0-9]{4}$/i;
export const WRAPPER_FARM_PRIOR_DISTINCT_HOSTS_LIMIT = 2;

export function hostOfSubmissionUrl(rawUrl) {
  try {
    return new URL(String(rawUrl || '')).hostname.toLowerCase().replace(/^www\./, '');
  } catch {
    return '';
  }
}

export function isAutomatedSubmitterSignals({ email = '', user = null, priorDistinctHosts = 0 } = {}) {
  const candidates = [email, user?.email]
    .map((v) => String(v || '').trim().toLowerCase())
    .filter(Boolean);
  for (const em of candidates) {
    if (AUTOMATED_SUBMITTER_DOMAIN_RE.test(em) || AUTOMATED_SUBMITTER_ALIAS_RE.test(em)) {
      return true;
    }
  }
  const uname = String(user?.username || '').trim();
  if (uname && AUTOMATED_MAKER_HEX_USERNAME_RE.test(uname)) {
    return true;
  }
  if (Number(priorDistinctHosts) >= WRAPPER_FARM_PRIOR_DISTINCT_HOSTS_LIMIT) {
    return true;
  }
  return false;
}

export function classifySubmissionSource(request, email, user, opts = {}) {
  const tc = trafficClass(request);
  if (tc === 'declared_automation' || tc === 'verified_bot' || tc === 'ua_anomaly' || tc === 'probe') {
    return 'ai_agent_delegate';
  }
  if (isAutomatedSubmitterSignals({ email, user, priorDistinctHosts: opts?.priorDistinctHosts })) {
    return 'ai_agent_delegate';
  }
  if (user && user.id) {
    return Number(user.email_verified) === 1 ? 'authenticated_founder' : 'unverified_account';
  }
  return 'human_browser';
}

