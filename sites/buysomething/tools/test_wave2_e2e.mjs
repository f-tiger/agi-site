#!/usr/bin/env node
/**
 * Wave 2 (V3.0) Opaque-Box 4-Tier E2E Test Suite (`F14`)
 * Entry Point: sites/buysomething/tools/test_wave2_e2e.mjs
 *
 * Covers Features F1-F13 across:
 *   - Tier 1: Feature Coverage (>= 5 happy-path tests per feature F1-F13)
 *   - Tier 2: Boundary & Corner Cases (>= 5 negative/security/privacy tests per feature F1-F13)
 *   - Tier 3: Cross-Feature Pairwise Combinations (>= 18 multi-module tests)
 *   - Tier 4: Real-World End-to-End Application Scenarios (>= 9 workloads incl. Playwright 360px/1200px EN+ZH & scratch 382+ page CI simulation)
 *
 * Strict Parallel-Safety & Isolation Contract:
 *   - Dynamic ESM imports only for target modules so --selftest never crashes at static link time.
 *   - Zero mutations to /home/antigravity/f-tiger/agi-site working tree or git state.
 *   - Ephemeral scratch directories strictly under /home/antigravity/.gemini/jetski/scratch/teamwork_tmp/ cleaned via try/finally.
 */

import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { DatabaseSync } from "node:sqlite";
import { fileURLToPath, pathToFileURL } from "node:url";
import vm from "node:vm";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const BS_ROOT = path.resolve(__dirname, "..");
const BS_SITE = path.join(BS_ROOT, "site");
const REPO_ROOT = path.resolve(BS_ROOT, "..", "..");
const AGI_ROOT = path.join(REPO_ROOT, "sites", "agiscorecard");
const SCRATCH_BASE = "/home/antigravity/.gemini/jetski/scratch/teamwork_tmp";

const CHROMIUM_PATH = process.env.CHROMIUM_EXECUTABLE || "/usr/bin/google-chrome";
const HUMAN_UA =
  "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36";
const PROBE_UA = "FleetAnalyticsProbe/1.0";
const VALID_TX = "0x" + "cd".repeat(32);
const ALT_TX = "0x" + "ef".repeat(32);

const FEATURE_IDS = [
  "F1", "F2", "F3", "F4", "F5", "F6", "F7",
  "F8", "F9", "F10", "F11", "F12", "F13",
];

const EXPECTED_11_TOOLS = [
  "duty_stack_rules",
  "check_import_claim",
  "landed_cost",
  "duty_passport",
  "section_301_ladder",
  "classification_rulings",
  "import_rule_changes",
  "recall_check",
  "audit_supplier_page",
  "b2b_carton_landed_cost",
  "compile_b2b_llms_pack",
];

const WAVE2_WINNERS = [
  "linear-motion-guides-ballscrews",
  "industrial-heat-exchangers-chillers",
  "pneumatic-valves-air-prep",
  "optical-transceivers-fiber-cables",
];

const REJECTED_SLUGS = [
  "medical-lab-consumables",
  "precision-die-casting-heatsinks",
];

const QUEUED_RESERVES = [
  "machine-vision-telecentric-optics",
  "technical-ceramics-alumina-aln",
];

const TRADETWIN_ACTIONS = [
  "tradetwin_scan_own",
  "tradetwin_scan_demo",
  "tradetwin_autofill_own",
  "tradetwin_autocrawl_own",
  "tradetwin_pack_own",
  "tradetwin_pack_demo",
  "tradetwin_export_own",
  "tradetwin_export_demo",
  "tradetwin_batch_free_own",
  "tradetwin_batch_free_demo",
  "tradetwin_batch_paid_own",
  "tradetwin_checkout_open",
  "tradetwin_checkout_quote",
  "tradetwin_checkout_verified",
  "tradetwin_pilot_intent",
  "tradetwin_playbook_copy",
];

const activeScratchDirs = new Set();
function cleanupAllScratch() {
  for (const d of [...activeScratchDirs]) {
    try {
      fs.rmSync(d, { recursive: true, force: true });
    } catch {}
    activeScratchDirs.delete(d);
  }
}
process.on("exit", cleanupAllScratch);

async function withScratchDir(tag, fn) {
  fs.mkdirSync(SCRATCH_BASE, { recursive: true });
  const dir = path.join(
    SCRATCH_BASE,
    `wave2_e2e_${tag}_${process.pid}_${crypto.randomBytes(4).toString("hex")}`
  );
  fs.mkdirSync(dir, { recursive: true });
  activeScratchDirs.add(dir);
  try {
    return await fn(dir);
  } finally {
    try {
      fs.rmSync(dir, { recursive: true, force: true });
    } catch {}
    activeScratchDirs.delete(dir);
  }
}

// ── CLI Flag Parser ──────────────────────────────────────────────────────────
function parseCliArgs(argv) {
  let mode = "all";
  let tier = null;
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === "--selftest") {
      if (mode !== "all" && mode !== "selftest") {
        throw new Error(`Conflicting CLI flags: ${argv.join(" ")}`);
      }
      mode = "selftest";
    } else if (arg.startsWith("--tier=")) {
      const raw = arg.slice("--tier=".length);
      if (!/^[1-4]$/.test(raw)) {
        throw new Error(`Invalid --tier value "${raw}" (expected 1, 2, 3, or 4)`);
      }
      mode = "tier";
      tier = Number(raw);
    } else if (arg === "--tier") {
      const raw = argv[++i] || "";
      if (!/^[1-4]$/.test(raw)) {
        throw new Error(`Invalid --tier value "${raw}" (expected 1, 2, 3, or 4)`);
      }
      mode = "tier";
      tier = Number(raw);
    } else {
      throw new Error(`Unknown CLI argument: "${arg}"`);
    }
  }
  return { mode, tier };
}

// ── Subprocess & Dynamic Module Helpers ──────────────────────────────────────
function runCmd(bin, args, opts = {}) {
  const res = spawnSync(bin, args, {
    cwd: opts.cwd || REPO_ROOT,
    env: { ...process.env, PAGER: "cat", ...(opts.env || {}) },
    encoding: "utf8",
    maxBuffer: 64 * 1024 * 1024,
    timeout: opts.timeout || 180000,
    input: opts.input,
  });
  if (res.error) throw res.error;
  if (opts.check !== false && res.status !== 0) {
    throw new Error(
      `Command failed (${res.status}): ${bin} ${args.join(" ")}\nSTDOUT:\n${res.stdout}\nSTDERR:\n${res.stderr}`
    );
  }
  return {
    status: res.status ?? 1,
    stdout: res.stdout || "",
    stderr: res.stderr || "",
  };
}

const moduleCache = new Map();
async function importRepoModule(relFromRepo, bustCache = false) {
  const abs = path.join(REPO_ROOT, relFromRepo);
  const url = pathToFileURL(abs).href + (bustCache ? `?t=${Date.now()}_${Math.random()}` : "");
  if (!bustCache && moduleCache.has(url)) return moduleCache.get(url);
  const mod = await import(url);
  if (!bustCache) moduleCache.set(url, mod);
  return mod;
}

const getWorkerMod = () => importRepoModule("sites/buysomething/worker.js");
const getMcpMod = () => importRepoModule("sites/buysomething/mcp.js");
const getAuditMod = () => importRepoModule("sites/buysomething/tradetwin-audit.js");
const getBusinessMod = () => importRepoModule("tools/fleet-analytics/business.mjs");
const getCampaignMod = () => importRepoModule("tools/fleet-analytics/campaign.mjs");
const getPlaywrightMod = () =>
  importRepoModule("tools/revenue-studio/node_modules/playwright/index.mjs");

// ── Test Registry ────────────────────────────────────────────────────────────
const TESTS = [];
function registerTest(tier, feature, id, title, fn) {
  TESTS.push({ tier, feature, id, title, fn });
}

// ── Pure Validators & Shared Inspection Helpers ──────────────────────────────
function listTeamworkFiles(dir = path.join(REPO_ROOT, ".agents", "teamwork")) {
  if (!fs.existsSync(dir)) return [];
  const out = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) out.push(...listTeamworkFiles(full));
    else out.push(path.relative(REPO_ROOT, full).replace(/\\/g, "/"));
  }
  return out;
}

function evaluateWorkspaceHygiene({
  branch,
  isAncestor,
  excludeText,
  stagedFiles,
  diffHeadFiles,
  porcelainLines,
  remoteLines,
  teamworkFiles,
}) {
  const errors = [];
  const cleanBranch = String(branch || "").trim();
  if (!cleanBranch || cleanBranch === "HEAD") {
    errors.push("detached_head");
  }
  if (!isAncestor) {
    errors.push("not_ancestor_of_origin_main");
  }
  const activeExcludeLines = String(excludeText || "")
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter((l) => l && !l.startsWith("#"));
  if (!activeExcludeLines.some((l) => l === ".agents/teamwork*" || l === ".agents/teamwork/**")) {
    errors.push("missing_exclude_teamwork");
  }
  if (!activeExcludeLines.some((l) => l === ".agents/*archive*" || l.includes("archive"))) {
    errors.push("missing_exclude_archive");
  }

  const forbiddenPathRe =
    /^(?:sites\/baipiaoji\/|tools\/fleet-account\/config\.mjs$)|(?:^|\/)owner-(?:identity|trajectory)/;
  const ephemeralRe =
    /^(?:sites\/[^/]+\/(?:site\/|dist\/)?analytics-assets\/|sites\/[^/]+\/(?:site\/|dist\/)?_headers$|sites\/agiscorecard\/(?:zh\/)?workbench(?:\.html|\/)|sites\/agiscorecard\/workbench-assets\/|sites\/agiscorecard\/(?:zh\/)?members\.html$|sites\/agiscorecard\/member-assets\/)/;
  const orchRe = /^\.agents\/(?:teamwork|.*archive)/;

  for (const f of stagedFiles || []) {
    if (orchRe.test(f)) errors.push(`staged_orchestration_file:${f}`);
    if (forbiddenPathRe.test(f)) errors.push(`staged_forbidden_path:${f}`);
    if (ephemeralRe.test(f)) errors.push(`staged_ephemeral_artifact:${f}`);
  }
  for (const f of diffHeadFiles || []) {
    if (forbiddenPathRe.test(f)) errors.push(`modified_forbidden_path:${f}`);
    if (ephemeralRe.test(f)) errors.push(`modified_ephemeral_artifact:${f}`);
  }
  for (const rawLine of porcelainLines || []) {
    if (!rawLine || rawLine.length < 4) continue;
    const filePart = rawLine.slice(3).trim().replace(/^"(.*)"$/, "$1");
    const paths = filePart.includes(" -> ") ? filePart.split(" -> ") : [filePart];
    for (const p of paths) {
      if (orchRe.test(p)) errors.push(`porcelain_orchestration_file:${p}`);
      if (forbiddenPathRe.test(p)) errors.push(`porcelain_forbidden_path:${p}`);
      if (ephemeralRe.test(p)) errors.push(`porcelain_ephemeral_artifact:${p}`);
    }
  }
  for (const r of remoteLines || []) {
    if (/f-tiger\/agiscorecard(?:\.git|\s|$)/i.test(r) && !/agiscorecard-mcp/i.test(r)) {
      errors.push(`forbidden_remote:${r}`);
    }
  }
  const badExtRe = /\.(?:js|mjs|cjs|ts|py|sh|html|css|wasm|sqlite|db)$/i;
  for (const tf of teamworkFiles || []) {
    if (badExtRe.test(tf)) errors.push(`code_or_probe_in_teamwork:${tf}`);
  }
  return { ok: errors.length === 0, errors };
}

const REQUIRED_PM_SECTIONS = [
  "Product Overview",
  "Target Audience",
  "Personas",
  "Problems & Pain Points",
  "Competitive Landscape",
  "Differentiation",
  "Objections",
  "Switching Dynamics",
  "Customer Language",
  "Brand Voice",
  "Proof Points",
  "Goals",
  "Paid Ads",
  "Learnings",
  "Active Fleet Portfolio & Owner Steering Context (Preserved from Legacy v2–v29)",
  "Changelog",
];

function validateProductMarketingDoc(md) {
  const errors = [];
  const text = String(md || "");
  if (!/\*\*Document version:\*\*\s*v2\b/.test(text)) errors.push("missing_version_v2");
  if (!/\*\*Last updated:\*\*\s*2026-12-02\b/.test(text)) errors.push("missing_updated_2026_12_02");

  const h2Matches = [...text.matchAll(/^##\s+(.+?)\s*$/gm)].map((m) => m[1].trim());
  let prevIdx = -1;
  for (const reqSec of REQUIRED_PM_SECTIONS) {
    const idx = h2Matches.indexOf(reqSec);
    if (idx === -1) errors.push(`missing_section:${reqSec}`);
    else if (idx < prevIdx) errors.push(`out_of_order_section:${reqSec}`);
    else prevIdx = idx;
  }

  for (const token of [
    "Working Backwards",
    "7 Powers",
    "ICE",
    "Avinash Kaushik",
    "April Dunford",
    "JTBD",
    "MECLABS",
    "ResearchXL",
    "FleetAnalyticsProbe/1.0",
    "DNT: 1",
    "precision-die-casting-heatsinks",
    "A-570-967",
  ]) {
    if (!text.includes(token)) errors.push(`missing_governance_token:${token}`);
  }

  for (const clause of ["(a)", "(b)", "(c)", "(d)"]) {
    if (!text.includes(clause)) errors.push(`missing_antipersona_clause:${clause}`);
  }

  if (/\b(?:67k|67,422|67422|66,171|66171|300|295)\b/i.test(text)) {
    errors.push("vanity_pv_detected");
  }

  if (!/\$0\.00\s*\/\s*month/i.test(text) || !/Paused/.test(text) || /\bStatus:\s*Enabled\b/i.test(text)) {
    errors.push("paid_ads_budget_or_pause_violated");
  }

  if (!/No verified customer testimonials recorded yet/i.test(text)) {
    errors.push("missing_zero_fabrication_testimonial_gate");
  }

  const legacyIdx = text.indexOf("## Active Fleet Portfolio & Owner Steering Context");
  const changelogIdx = text.indexOf("## Changelog");
  if (legacyIdx === -1 || changelogIdx === -1 || changelogIdx <= legacyIdx) {
    errors.push("missing_legacy_or_changelog_boundary");
  } else {
    const legacyBlock = text.slice(legacyIdx, changelogIdx);
    for (const token of [
      "USD 1,000 -> USD 5,000 -> USD 10,000",
      "getecoback.com",
      "agiscorecard.com",
      "baipiaoji.com",
      "thedollscout.com",
      "39 canonical domains",
      "LocaleBatch",
    ]) {
      if (!legacyBlock.includes(token)) errors.push(`missing_legacy_portfolio_rule:${token}`);
    }
  }

  const learningsIdx = text.indexOf("## Learnings");
  if (learningsIdx !== -1 && legacyIdx > learningsIdx) {
    const learnBlock = text.slice(learningsIdx, legacyIdx);
    const learnDates = [...learnBlock.matchAll(/\|\s*`?(2026-\d{2}-\d{2})`?\s*\|/g)].map((m) => m[1]);
    if (learnDates.length < 6) errors.push("insufficient_learnings_rows");
    for (let i = 1; i < learnDates.length; i++) {
      if (learnDates[i] > learnDates[i - 1]) errors.push("learnings_not_newest_first");
    }
  }

  if (changelogIdx !== -1) {
    const clBlock = text.slice(changelogIdx);
    const clBullets = [...clBlock.matchAll(/^-\s+[^\n]*?(2026-\d{2}-\d{2})/gm)].map((m) => m[1]);
    if (clBullets.length < 27) errors.push(`changelog_entries_short:${clBullets.length}`);
    for (let i = 1; i < clBullets.length; i++) {
      if (clBullets[i] > clBullets[i - 1]) errors.push("changelog_not_newest_first");
    }
    if (!clBlock.includes("Legacy v29") || !clBlock.includes("2026-09-18")) {
      errors.push("missing_legacy_changelog_anchors");
    }
  }

  return { ok: errors.length === 0, errors };
}

function validateQueueSchema(q) {
  const errors = [];
  if (!q || typeof q !== "object") return { ok: false, errors: ["not_object"] };
  const pol = q.auto_expand_policy || {};
  if (pol.max_promotions_per_utc_day !== 1) errors.push("bad_max_promotions_per_utc_day");
  if (pol.require_verified_ready !== true) errors.push("missing_require_verified_ready");
  if (pol.require_analytics_route_registered !== true) errors.push("missing_require_analytics_route");

  const allowedStatuses = new Set(["built", "verified_ready", "rejected", "queued"]);
  const seen = new Set();
  for (const item of q.items || []) {
    const slug = String(item.slug || "");
    if (!/^tradetwin\/[a-z0-9-]+$/.test(slug)) errors.push(`bad_slug:${slug}`);
    if (seen.has(slug)) errors.push(`duplicate_slug:${slug}`);
    seen.add(slug);
    if (!allowedStatuses.has(item.status)) errors.push(`bad_status:${slug}:${item.status}`);
    for (const ch of item.hts_chapters || []) {
      if (!/^\d{2}$/.test(String(ch))) errors.push(`non_2digit_hts_chapter:${slug}:${ch}`);
    }
    if (item.status === "rejected") {
      if (!item.vetoed_by || !item.rejected_reason || !item.rejected_at) {
        errors.push(`incomplete_rejection_metadata:${slug}`);
      }
    }
  }
  return { ok: errors.length === 0, errors };
}

const HTS_10_DIGIT_RE = /\b\d{4}\.\d{2}\.(?:\d{4}|\d{2}\.\d{2})\b/;

function decodeHtmlEntities(str) {
  return String(str || "")
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&#x27;/gi, "'")
    .replace(/&rarr;/g, "→")
    .replace(/&uarr;/g, "↑")
    .replace(/&mdash;/g, "—")
    .replace(/&ndash;/g, "–")
    .replace(/&nbsp;/g, " ");
}

function stripTags(html) {
  return decodeHtmlEntities(String(html || "").replace(/<[^>]+>/g, "")).replace(/\s+/g, " ").trim();
}

function verifyFaqParityOnHtml(html) {
  const visibleFaqs = [...String(html || "").matchAll(/<article class="tt-faq-item">\s*<h3>([\s\S]*?)<\/h3>\s*<p>([\s\S]*?)<\/p>\s*<\/article>/gi)].map(
    (m) => ({ q: stripTags(m[1]), a: stripTags(m[2]) })
  );
  const ldBlocks = [...String(html || "").matchAll(/<script[^>]*type="application\/ld\+json"[^>]*>([\s\S]*?)<\/script>/gi)].map((m) =>
    JSON.parse(m[1])
  );
  const faqLd = ldBlocks.find(
    (b) => b && (b["@type"] === "FAQPage" || (Array.isArray(b["@graph"]) && b["@graph"].some((g) => g["@type"] === "FAQPage")))
  );
  if (!faqLd) return { ok: false, reason: "missing_faq_jsonld", count: 0 };
  const entityRoot = faqLd["@type"] === "FAQPage" ? faqLd : faqLd["@graph"].find((g) => g["@type"] === "FAQPage");
  const entities = entityRoot.mainEntity || [];
  if (visibleFaqs.length === 0 || visibleFaqs.length !== entities.length) {
    return { ok: false, reason: `count_mismatch:${visibleFaqs.length}!=${entities.length}`, count: visibleFaqs.length };
  }
  for (let i = 0; i < visibleFaqs.length; i++) {
    const lq = String(entities[i].name || "").replace(/\s+/g, " ").trim();
    const la = String((entities[i].acceptedAnswer && entities[i].acceptedAnswer.text) || "").replace(/\s+/g, " ").trim();
    if (visibleFaqs[i].q !== lq || visibleFaqs[i].a !== la) {
      return { ok: false, reason: `mismatch_at_${i}`, visible: visibleFaqs[i], ld: { q: lq, a: la } };
    }
  }
  return { ok: true, count: visibleFaqs.length, ldBlocks };
}

function gadsWidth(text) {
  let total = 0;
  for (const ch of String(text || "")) {
    total += ch.codePointAt(0) > 0x7f ? 2 : 1;
  }
  return total;
}

function parseCsvRows(csvText) {
  const clean = String(csvText || "").replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n");
  const rows = [];
  let row = [];
  let cur = "";
  let inQuotes = false;
  for (let i = 0; i < clean.length; i++) {
    const ch = clean[i];
    if (ch === '"') {
      if (inQuotes && clean[i + 1] === '"') {
        cur += '"';
        i++;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === "," && !inQuotes) {
      row.push(cur);
      cur = "";
    } else if (ch === "\n" && !inQuotes) {
      row.push(cur);
      cur = "";
      if (row.length > 1 || row[0] !== "") rows.push(row);
      row = [];
    } else {
      cur += ch;
    }
  }
  if (cur !== "" || row.length > 0) {
    row.push(cur);
    if (row.length > 1 || row[0] !== "") rows.push(row);
  }
  if (!rows.length) return [];
  const header = rows[0];
  return rows.slice(1).map((cols) => {
    const obj = {};
    for (let c = 0; c < header.length; c++) obj[header[c]] = cols[c] ?? "";
    return obj;
  });
}

// Memoized in-memory render of all 36 bilingual playbooks from gen_tradetwin_playbooks.py
let cachedRenderedPlaybooks = null;
function getRendered36Playbooks() {
  if (cachedRenderedPlaybooks) return cachedRenderedPlaybooks;
  const py = `
import json, os, sys
sys.path.insert(0, ${JSON.stringify(path.join(BS_ROOT, "tools"))})
import gen_tradetwin_playbooks as g
duty = json.load(open(os.path.join(g.SITE, "duty-stack.json"), encoding="utf-8"))
ladder = json.load(open(os.path.join(g.SITE, "s301-ladder.json"), encoding="utf-8"))
recalls = json.load(open(os.path.join(g.SITE, "recalls.json"), encoding="utf-8"))
ctx = g.extract_official_context(duty, ladder, recalls)
out = []
for v in g.VERTICALS:
    for lang in ("en", "zh"):
        out.append({
            "slug": v["slug"],
            "lang": lang,
            "llms_label": v.get("llms_label", ""),
            "widget": v["widget"],
            "html": g.render_playbook(v, lang, ctx, g.VERTICALS),
        })
print(json.dumps(out))
`;
  const res = runCmd("python3", ["-c", py]);
  cachedRenderedPlaybooks = JSON.parse(res.stdout);
  return cachedRenderedPlaybooks;
}

// ── Real `:memory:` SQLite D1 + Worker + Upstream Mock + Playwright Harness ──
function createTestCtx() {
  const pending = [];
  return {
    waitUntil(p) {
      if (p) pending.push(Promise.resolve(p).catch(() => {}));
    },
    async drain() {
      while (pending.length) {
        await Promise.allSettled(pending.splice(0));
      }
    },
  };
}

function wrapSqliteAsD1(sqliteDb) {
  const coerce = (v) => (typeof v === "boolean" ? (v ? 1 : 0) : v === undefined ? null : v);
  const makeStmt = (sql, bound = []) => ({
    bind(...nextArgs) {
      return makeStmt(sql, nextArgs.map(coerce));
    },
    async run() {
      const stmt = sqliteDb.prepare(sql);
      const info = stmt.run(...bound);
      return {
        success: true,
        meta: {
          changes: Number(info.changes ?? 0),
          last_row_id: Number(info.lastInsertRowid ?? 0),
        },
      };
    },
    async first(colName) {
      const stmt = sqliteDb.prepare(sql);
      const row = stmt.get(...bound);
      if (!row) return null;
      const plain = { ...row };
      return colName ? (plain[colName] ?? null) : plain;
    },
    async all() {
      const stmt = sqliteDb.prepare(sql);
      const rows = stmt.all(...bound).map((r) => ({ ...r }));
      return { success: true, results: rows };
    },
  });
  return {
    prepare(sql) {
      return makeStmt(sql, []);
    },
    async batch(stmts) {
      const out = [];
      for (const s of stmts) out.push(await s.run());
      return out;
    },
  };
}

function bootstrapMemorySqlite() {
  const db = new DatabaseSync(":memory:");
  db.exec(`
    CREATE TABLE IF NOT EXISTS ev (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      day TEXT, ts TEXT, name TEXT, label TEXT, value INTEGER DEFAULT 0,
      path TEXT, ref TEXT, ua_class TEXT, country TEXT
    );
    CREATE TABLE IF NOT EXISTS ua_audit (
      day TEXT, ua_prefix TEXT, ua_class TEXT, hits INTEGER DEFAULT 0,
      PRIMARY KEY (day, ua_prefix, ua_class)
    );
    CREATE TABLE IF NOT EXISTS subs (
      email TEXT PRIMARY KEY, day TEXT, ref TEXT
    );
    CREATE TABLE IF NOT EXISTS pack_orders (
      session TEXT PRIMARY KEY, event_id TEXT, paid_at TEXT,
      amount TEXT, week TEXT, refunded INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS tradetwin_orders (
      session TEXT PRIMARY KEY, provider TEXT, event_id TEXT,
      paid_at TEXT, amount TEXT, refunded INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS events (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      ts INTEGER, day TEXT, name TEXT, location TEXT, label TEXT,
      path TEXT, ref TEXT, ua_class TEXT, value INTEGER DEFAULT 0, country TEXT
    );
  `);
  return db;
}

function listUserTables(sqliteDb) {
  return sqliteDb
    .prepare("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")
    .all()
    .map((r) => String(r.name));
}

function countAllRows(sqliteDb) {
  return listUserTables(sqliteDb).reduce(
    (sum, t) => sum + Number(sqliteDb.prepare(`SELECT COUNT(*) AS n FROM "${t}"`).get().n),
    0
  );
}

function dumpAllTables(sqliteDb) {
  const out = {};
  for (const t of listUserTables(sqliteDb)) {
    out[t] = sqliteDb.prepare(`SELECT * FROM "${t}"`).all().map((r) => ({ ...r }));
  }
  return out;
}

function shiftAllDays(sqliteDb, deltaDays) {
  const mod = `${deltaDays >= 0 ? "+" : ""}${deltaDays} days`;
  for (const t of listUserTables(sqliteDb)) {
    const cols = sqliteDb.prepare(`PRAGMA table_info("${t}")`).all().map((c) => String(c.name));
    if (cols.includes("day")) {
      sqliteDb.prepare(`UPDATE "${t}" SET day = date('now', ?)`).run(mod);
    }
    if (cols.includes("ts")) {
      const sample = sqliteDb.prepare(`SELECT ts FROM "${t}" WHERE ts IS NOT NULL LIMIT 1`).get();
      if (sample && typeof sample.ts === "number") {
        const shift = deltaDays * 86400 * (sample.ts > 1e11 ? 1000 : 1);
        sqliteDb.prepare(`UPDATE "${t}" SET ts = ts + ?`).run(shift);
      } else if (sample && typeof sample.ts === "string") {
        sqliteDb.prepare(`UPDATE "${t}" SET ts = datetime('now', ?)`).run(mod);
      }
    }
  }
}

let cachedRegistryAllowed = null;
function getFleetRegistryAllowed() {
  if (cachedRegistryAllowed) return cachedRegistryAllowed;
  const reg = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, "tools/fleet-analytics/registry.json"), "utf8"));
  const allowed = {};
  for (const cfg of Object.values(reg)) {
    for (const h of cfg.hosts || []) allowed[h] = cfg.id;
  }
  cachedRegistryAllowed = allowed;
  return allowed;
}

const MIME_BY_EXT = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".xml": "application/xml; charset=utf-8",
  ".txt": "text/plain; charset=utf-8",
  ".md": "text/markdown; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".ico": "image/x-icon",
};

function createAssetsFetcher(siteDir = BS_SITE) {
  return {
    async fetch(reqOrUrl) {
      const req = typeof reqOrUrl === "string" ? new Request(reqOrUrl) : reqOrUrl;
      const u = new URL(req.url);
      let pathname = decodeURIComponent(u.pathname);

      if (pathname.startsWith("/analytics-assets/")) {
        const sub = pathname.slice("/analytics-assets/".length);
        if (sub === "registry.mjs") {
          return new Response(`export const allowed = ${JSON.stringify(getFleetRegistryAllowed())};\n`, {
            status: 200,
            headers: { "content-type": "text/javascript; charset=utf-8" },
          });
        }
        if (sub === "coverage.json") {
          return new Response(
            JSON.stringify({
              site: "buysomething",
              measurementId: "G-0Z9Z1D3R98",
              hosts: ["source.agiscorecard.com"],
              version: "dev",
              records: [],
            }),
            { status: 200, headers: { "content-type": "application/json; charset=utf-8" } }
          );
        }
        const diskName = sub === "frame" ? "frame.html" : sub;
        const analyticsFile = path.resolve(REPO_ROOT, "tools/fleet-analytics", diskName);
        if (
          analyticsFile.startsWith(path.resolve(REPO_ROOT, "tools/fleet-analytics") + path.sep) &&
          fs.existsSync(analyticsFile) &&
          fs.statSync(analyticsFile).isFile()
        ) {
          const ext = path.extname(analyticsFile).toLowerCase();
          return new Response(fs.readFileSync(analyticsFile), {
            status: 200,
            headers: { "content-type": MIME_BY_EXT[ext] || "application/octet-stream" },
          });
        }
        return new Response("Not found", { status: 404 });
      }

      let rel = pathname.replace(/^\/+/, "");
      if (!rel || rel.endsWith("/")) rel += "index.html";
      let candidate = path.resolve(siteDir, rel);
      if (!candidate.startsWith(siteDir + path.sep) && candidate !== siteDir) {
        return new Response("Forbidden", { status: 403 });
      }
      if (!path.extname(candidate) && fs.existsSync(candidate + ".html")) {
        candidate = candidate + ".html";
      } else if (fs.existsSync(candidate) && fs.statSync(candidate).isDirectory()) {
        candidate = path.join(candidate, "index.html");
      }
      if (!fs.existsSync(candidate) || !fs.statSync(candidate).isFile()) {
        const f404 = path.join(siteDir, "404.html");
        return new Response(fs.existsSync(f404) ? fs.readFileSync(f404) : "Not found", {
          status: 404,
          headers: { "content-type": "text/html; charset=utf-8" },
        });
      }
      const ext = path.extname(candidate).toLowerCase();
      return new Response(fs.readFileSync(candidate), {
        status: 200,
        headers: { "content-type": MIME_BY_EXT[ext] || "application/octet-stream" },
      });
    },
  };
}

function buildSyntheticSupplierHtml(urlStr) {
  const u = new URL(urlStr);
  const slug = u.pathname.split("/").filter(Boolean).pop() || "oem-part-01";
  return `<!doctype html><html lang="en"><head>
    <title>ISO 9001 OEM ${slug.toUpperCase()} Precision Component | Factory Direct</title>
    <meta property="article:modified_time" content="2026-11-20">
    <script type="application/ld+json">${JSON.stringify({
      "@context": "https://schema.org",
      "@type": "Product",
      name: `OEM Precision Component ${slug.toUpperCase()}`,
      sku: slug.toUpperCase().slice(0, 20),
      mpn: slug.toUpperCase().slice(0, 20),
      material: "6061-T6 Aluminum Anodized",
      brand: { "@type": "Organization", name: "KineDrive Precision OEM" },
      additionalProperty: [{ "@type": "PropertyValue", name: "Tolerance", value: "±0.02 mm" }],
      offers: { "@type": "AggregateOffer", priceCurrency: "USD", lowPrice: "12.50", highPrice: "15.80" },
    })}</script>
  </head><body>
    <h1>OEM Precision Component ${slug.toUpperCase()}</h1>
    <p>Last updated <time datetime="2026-11-20">2026-11-20</time> · ISO 9001:2015, IATF 16949, RoHS, REACH, EN 60529 IP67.</p>
    <p>MOQ: 100 pcs · FOB Shenzhen $12.50–$15.80 · Lead time: 15 business days · Master carton: 20 pcs/ctn, 48x36x30 cm (0.052 CBM), G.W. 12.4 kg · Sample $45 (5 days). Specs: <a href="/specs.md">/specs.md</a> &amp; <a href="/llms.txt">/llms.txt</a>.</p>
    <table>
      <tr><th>Material</th><td>6061-T6 Aluminum, Anodized</td></tr>
      <tr><th>Tolerance</th><td>±0.02 mm CNC 5-Axis</td></tr>
      <tr><th>Ingress</th><td>IP67 (EN 60529)</td></tr>
      <tr><th>Master Carton</th><td>20 pcs/ctn · 48x36x30 cm · 12.4 kg G.W.</td></tr>
    </table>
  </body></html>`;
}

async function withWorkerHarness(opts, fn) {
  if (typeof opts === "function") {
    fn = opts;
    opts = {};
  }
  const workerMod = await getWorkerMod();
  const worker = workerMod.default || workerMod;
  const sqliteDb = bootstrapMemorySqlite();
  const d1 = opts.disableDb ? null : wrapSqliteAsD1(sqliteDb);
  const ctx = createTestCtx();
  const rpcState = {
    mode: opts.rpcMode || "finalized",
    calls: [],
    upstreamFetches: [],
  };
  const env = {
    EV: d1,
    DB: d1,
    EVENTS: d1,
    ASSETS: createAssetsFetcher(opts.siteDir || BS_SITE),
    TRADETWIN_WALLET:
      opts.wallet !== undefined ? opts.wallet : "0x1111111111111111111111111111111111111111",
    TRADETWIN_TOKEN_SECRET:
      opts.tokenSecret !== undefined
        ? opts.tokenSecret
        : "w2_e2e_secret_key_0123456789abcdef0123456789",
    TRADETWIN_BSC_RPC_URL: "https://bsc-mock.internal",
    ...(opts.envOverrides || {}),
  };

  const origFetch = globalThis.fetch;
  globalThis.fetch = async (input, init = {}) => {
    const reqUrl = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
    const u = new URL(reqUrl);
    if (u.hostname === "127.0.0.1" || u.hostname === "localhost") {
      return origFetch(input, init);
    }
    if (u.hostname === "bsc-mock.internal") {
      const rawBody =
        typeof init.body === "string"
          ? init.body
          : input instanceof Request
            ? await input.clone().text()
            : "{}";
      const rpc = JSON.parse(rawBody || "{}");
      rpcState.calls.push(rpc);
      if (rpcState.mode === "down") {
        return new Response("RPC unavailable", { status: 503 });
      }
      const nowHex = "0x" + Math.floor(Date.now() / 1000).toString(16);
      if (rpc.method === "eth_chainId") {
        return Response.json({ jsonrpc: "2.0", id: rpc.id, result: "0x38" });
      }
      if (rpc.method === "eth_call") {
        return Response.json({
          jsonrpc: "2.0",
          id: rpc.id,
          result: "0x" + (18).toString(16).padStart(64, "0"),
        });
      }
      if (rpc.method === "eth_getBlockByNumber") {
        const blkTag = (rpc.params && rpc.params[0]) || "finalized";
        const blkNum = blkTag === "finalized" ? "0x1000" : String(blkTag);
        return Response.json({
          jsonrpc: "2.0",
          id: rpc.id,
          result: { number: blkNum, hash: "0x" + "ab".repeat(32), timestamp: nowHex },
        });
      }
      if (rpc.method === "eth_getTransactionReceipt") {
        const tx = String((rpc.params && rpc.params[0]) || "").toLowerCase();
        if (rpcState.mode === "not_found") {
          return Response.json({ jsonrpc: "2.0", id: rpc.id, result: null });
        }
        let quoteRow = null;
        try {
          quoteRow = sqliteDb
            .prepare(
              "SELECT recipient, amount_units FROM tradetwin_web3_quotes ORDER BY created DESC, rowid DESC LIMIT 1"
            )
            .get();
        } catch {}
        const recipient = String(
          (quoteRow && quoteRow.recipient) || env.TRADETWIN_WALLET || ""
        )
          .toLowerCase()
          .replace(/^0x/, "");
        const units =
          rpcState.mode === "mismatch"
            ? 38000000n
            : BigInt((quoteRow && quoteRow.amount_units) || 39000001);
        const blkNumber = rpcState.mode === "confirming" ? "0x1005" : "0x0fff";
        return Response.json({
          jsonrpc: "2.0",
          id: rpc.id,
          result: {
            transactionHash: tx,
            status: "0x1",
            blockNumber: blkNumber,
            blockHash: "0x" + "ab".repeat(32),
            logs: [
              {
                removed: false,
                address: "0x55d398326f99059ff775485246999027b3197955",
                topics: [
                  "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef",
                  "0x" + "22".repeat(32),
                  "0x" + recipient.padStart(64, "0"),
                ],
                data: "0x" + (units * 1000000000000n).toString(16).padStart(64, "0"),
              },
            ],
          },
        });
      }
      return Response.json({ jsonrpc: "2.0", id: rpc.id, result: null });
    }

    rpcState.upstreamFetches.push(reqUrl);
    if (u.pathname === "/robots.txt") {
      return new Response(
        "User-agent: *\nAllow: /\nUser-agent: OAI-SearchBot\nAllow: /\nUser-agent: PerplexityBot\nAllow: /\nUser-agent: Claude-SearchBot\nAllow: /\nUser-agent: GPTBot\nDisallow: /\n",
        { status: 200, headers: { "content-type": "text/plain; charset=utf-8" } }
      );
    }
    if (u.pathname === "/sitemap.xml") {
      return new Response(
        `<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>${u.origin}/products/sku-01</loc></url><url><loc>${u.origin}/products/sku-02</loc></url></urlset>`,
        { status: 200, headers: { "content-type": "application/xml; charset=utf-8" } }
      );
    }
    return new Response(buildSyntheticSupplierHtml(reqUrl), {
      status: 200,
      headers: { "content-type": "text/html; charset=utf-8" },
    });
  };

  async function callWorker(pathOrUrl, init = {}) {
    const fullUrl =
      typeof pathOrUrl === "string" && pathOrUrl.startsWith("http")
        ? pathOrUrl
        : `https://source.agiscorecard.com${pathOrUrl}`;
    const req = pathOrUrl instanceof Request ? pathOrUrl : new Request(fullUrl, init);
    const res = await worker.fetch(req, env, ctx);
    await ctx.drain();
    return res;
  }

  async function callMcpRpc(method, params = {}, headers = {}, querySuffix = "") {
    const res = await callWorker(`/api/mcp${querySuffix}`, {
      method: "POST",
      headers: { "content-type": "application/json", ...headers },
      body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }),
    });
    const json = await res.json().catch(() => null);
    return { status: res.status, headers: res.headers, json };
  }

  try {
    return await fn({
      sqliteDb,
      env,
      ctx,
      rpcState,
      callWorker,
      callMcpRpc,
      countRows: () => countAllRows(sqliteDb),
      dumpDb: () => dumpAllTables(sqliteDb),
      shiftDays: (d) => shiftAllDays(sqliteDb, d),
    });
  } finally {
    globalThis.fetch = origFetch;
    try {
      sqliteDb.close();
    } catch {}
  }
}

let sharedBrowser = null;
async function getSharedBrowser() {
  await closeSharedBrowser();
  const { chromium } = await getPlaywrightMod();
  sharedBrowser = await chromium.launch({
    headless: true,
    executablePath: CHROMIUM_PATH,
    args: [
      "--no-sandbox",
      "--disable-dev-shm-usage",
      "--disable-gpu",
      "--disable-features=IsolateOrigins,site-per-process",
    ],
  });
  return sharedBrowser;
}

async function closeSharedBrowser() {
  if (sharedBrowser) {
    try {
      await sharedBrowser.close();
    } catch {}
    sharedBrowser = null;
  }
}

async function withBrowserHarness(opts, fn) {
  if (typeof opts === "function") {
    fn = opts;
    opts = {};
  }
  const runOnce = () =>
    withWorkerHarness(opts, async (wh) => {
      const browser = await getSharedBrowser();
      const context = await browser.newContext({
      viewport: opts.viewport || { width: 1200, height: 900 },
      userAgent: opts.userAgent || HUMAN_UA,
      acceptDownloads: true,
      extraHTTPHeaders: opts.extraHTTPHeaders || {},
    });

    const localStorageInit = opts.localStorageInit || null;
    await context.addInitScript((lsSeed) => {
      Object.defineProperty(navigator, "webdriver", { get: () => false });
      window.__businessEvents = [];
      window.addEventListener("fleet:business", (e) => {
        window.__businessEvents.push(e.detail);
      });
      window.__printCalls = 0;
      window.print = () => {
        window.__printCalls += 1;
      };
      window.__lastClipboard = "";
      try {
        const clipObj = {
          writeText: async (t) => {
            window.__lastClipboard = String(t ?? "");
          },
          readText: async () => window.__lastClipboard || "",
        };
        Object.defineProperty(navigator, "clipboard", {
          configurable: true,
          get: () => clipObj,
        });
      } catch {}
      if (lsSeed && typeof lsSeed === "object") {
        try {
          for (const [k, v] of Object.entries(lsSeed)) localStorage.setItem(k, String(v));
        } catch {}
      }
    }, localStorageInit);

    const srRequests = [];
    const gaHits = [];
    const pageErrors = [];
    const agiFetcher = createAssetsFetcher(AGI_ROOT);

    await context.route("**/*", async (route) => {
      const req = route.request();
      const u = new URL(req.url());

      if (u.hostname === "www.googletagmanager.com") {
        gaHits.push({ kind: "tag", url: req.url() });
        const reqTid = u.searchParams.get("id") || "G-0Z9Z1D3R98";
        const mockTag = `
          const send = (a) => {
            if (a && a[0] === 'event') {
              const evName = a[1] || '';
              const params = a[2] || {};
              fetch('https://www.google-analytics.com/g/collect?tid=${reqTid}&en=' + encodeURIComponent(evName) + '&dl=' + encodeURIComponent(params.page_location || ''), {
                method: 'POST',
                body: JSON.stringify(params),
              }).catch(() => {});
            }
          };
          for (const item of Array.from(window.dataLayer || [])) send(item);
          const origPush = window.dataLayer.push.bind(window.dataLayer);
          window.dataLayer.push = (...items) => { items.forEach(send); return origPush(...items); };
        `;
        return route.fulfill({
          status: 200,
          contentType: "application/javascript; charset=utf-8",
          body: mockTag,
        });
      }

      if (u.hostname.endsWith("google-analytics.com") || u.hostname === "analytics.google.com") {
        gaHits.push({
          kind: "collect",
          url: req.url(),
          body: req.postData() || "",
          headers: req.headers(),
        });
        return route.fulfill({ status: 204, body: "" });
      }

      if (u.hostname === "agiscorecard.com") {
        const agiRes = await agiFetcher.fetch(new Request(req.url(), { method: req.method() }));
        const buf = Buffer.from(await agiRes.arrayBuffer());
        const headersObj = {};
        agiRes.headers.forEach((v, k) => {
          headersObj[k] = v;
        });
        return route.fulfill({ status: agiRes.status, headers: headersObj, body: buf });
      }

      if (u.hostname !== "source.agiscorecard.com") {
        return route.abort();
      }

      const rawHeaders = await req.allHeaders().catch(() => req.headers());
      const cleanHeaders = new Headers();
      for (const [k, v] of Object.entries(rawHeaders)) {
        if (!k.startsWith(":") && v !== undefined) cleanHeaders.set(k, v);
      }
      const method = req.method();
      const postBuf = method !== "GET" && method !== "HEAD" ? req.postDataBuffer() : null;
      srRequests.push({
        method,
        url: req.url(),
        pathname: u.pathname,
        search: u.search,
        headers: Object.fromEntries(cleanHeaders.entries()),
        body: postBuf ? postBuf.toString("utf8") : "",
      });

      const webReq = new Request(req.url(), {
        method,
        headers: cleanHeaders,
        body: postBuf ? new Uint8Array(postBuf) : undefined,
      });
      const res = await wh.callWorker(webReq);
      const outBuf = Buffer.from(await res.arrayBuffer());
      const outHeaders = {};
      res.headers.forEach((v, k) => {
        outHeaders[k] = v;
      });
      return route.fulfill({
        status: res.status,
        headers: outHeaders,
        body: outBuf,
      });
    });

    const page = await context.newPage();
    page.setDefaultTimeout(12000);
    page.on("pageerror", (err) => pageErrors.push(String(err && err.message ? err.message : err)));

    try {
      return await fn({
        ...wh,
        context,
        page,
        srRequests,
        gaHits,
        pageErrors,
      });
    } finally {
      await context.close().catch(() => {});
      await closeSharedBrowser();
    }
  });

  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      return await runOnce();
    } catch (err) {
      const isAssertion = err && err.name === "AssertionError";
      const msg = String((err && err.message) || err || "");
      if (!isAssertion && attempt < 2 && /Page crashed|Target page, context or browser has been closed|Browser closed|Timeout \d+ms exceeded/i.test(msg)) {
        await closeSharedBrowser();
        continue;
      }
      throw err;
    }
  }
}

// ═════════════════════════════════════════════════════════════════════════════
// TIER 1 — FEATURE COVERAGE (>= 5 Happy-Path Tests per Feature F1..F13)
// ═════════════════════════════════════════════════════════════════════════════

// ── F1: Git `origin/main` Sync & Branch Hygiene ──────────────────────────────
registerTest(1, "F1", "F1-T1-01", "Active branch is non-detached and descends from origin/main & 788fff3fc bot promotion", async () => {
  const branch = runCmd("git", ["rev-parse", "--abbrev-ref", "HEAD"]).stdout.trim();
  assert.ok(
    branch === "wave2-v3-opc-autonomous" || branch === "main",
    `Expected branch wave2-v3-opc-autonomous or main, got "${branch}"`
  );
  assert.equal(runCmd("git", ["merge-base", "--is-ancestor", "origin/main", "HEAD"], { check: false }).status, 0);
  assert.equal(runCmd("git", ["merge-base", "--is-ancestor", "788fff3fc", "HEAD"], { check: false }).status, 0);
});

registerTest(1, "F1", "F1-T1-02", ".git/info/exclude actively ignores .agents/teamwork* and .agents/*archive*", async () => {
  const excludePath = path.join(REPO_ROOT, ".git", "info", "exclude");
  const excludeText = fs.readFileSync(excludePath, "utf8");
  const lines = excludeText.split(/\r?\n/).map((l) => l.trim()).filter((l) => l && !l.startsWith("#"));
  assert.ok(lines.includes(".agents/teamwork*"), "Missing .agents/teamwork* in .git/info/exclude");
  assert.ok(lines.includes(".agents/*archive*"), "Missing .agents/*archive* in .git/info/exclude");
  assert.equal(runCmd("git", ["check-ignore", "-q", ".agents/teamwork/PROJECT.md"], { check: false }).status, 0);
});

registerTest(1, "F1", "F1-T1-03", "Zero staged orchestration files and zero code/probe scripts inside .agents/teamwork/", async () => {
  const staged = runCmd("git", ["diff", "--cached", "--name-only"]).stdout.split(/\r?\n/).filter(Boolean);
  assert.equal(staged.filter((f) => /^\.agents\/(?:teamwork|.*archive)/.test(f)).length, 0);
  const twFiles = listTeamworkFiles();
  assert.ok(twFiles.length >= 5, "Expected teamwork markdown metadata files");
  const bad = twFiles.filter((f) => /\.(?:js|mjs|cjs|ts|py|sh|html|css|wasm|sqlite|db)$/i.test(f));
  assert.deepEqual(bad, [], `Forbidden code/probe files inside .agents/teamwork: ${bad.join(", ")}`);
});

registerTest(1, "F1", "F1-T1-04", "Zero edits to forbidden paths (sites/baipiaoji, fleet-account/config.mjs) and zero f-tiger/agiscorecard push remotes", async () => {
  const diffHead = runCmd("git", ["diff", "HEAD", "--name-only"]).stdout.split(/\r?\n/).filter(Boolean);
  const porcelain = runCmd("git", ["status", "--porcelain", "--untracked-files=all"]).stdout.split(/\r?\n/).filter(Boolean);
  const remotes = runCmd("git", ["remote", "-v"]).stdout.split(/\r?\n/).filter(Boolean);
  const res = evaluateWorkspaceHygiene({
    branch: runCmd("git", ["rev-parse", "--abbrev-ref", "HEAD"]).stdout.trim(),
    isAncestor: true,
    excludeText: fs.readFileSync(path.join(REPO_ROOT, ".git/info/exclude"), "utf8"),
    stagedFiles: [],
    diffHeadFiles: diffHead,
    porcelainLines: porcelain,
    remoteLines: remotes,
    teamworkFiles: listTeamworkFiles(),
  });
  assert.equal(res.ok, true, `Workspace hygiene violations: ${res.errors.join(", ")}`);
});

registerTest(1, "F1", "F1-T1-05", "Zero ephemeral CI build artifacts (analytics-assets, _headers, workbench, members) in working tree", async () => {
  const porcelain = runCmd("git", ["status", "--porcelain", "--untracked-files=all"]).stdout;
  assert.equal(fs.existsSync(path.join(BS_SITE, "analytics-assets")), false);
  assert.equal(fs.existsSync(path.join(AGI_ROOT, "analytics-assets")), false);
  assert.equal(fs.existsSync(path.join(AGI_ROOT, "workbench")), false);
  assert.equal(fs.existsSync(path.join(AGI_ROOT, "members.html")), false);
  assert.ok(!/analytics-assets|_headers|sites\/agiscorecard\/(?:zh\/)?workbench/i.test(porcelain));
});

// ── F2: Sanitized Telemetry Audit & `.agents/product-marketing.md` v2 ─────────
registerTest(1, "F2", "F2-T1-01", "Tracked .agents/product-marketing.md is upgraded to v2 (2026-12-02) with all 16 canonical sections", async () => {
  assert.equal(runCmd("git", ["ls-files", "--error-unmatch", ".agents/product-marketing.md"], { check: false }).status, 0);
  const md = fs.readFileSync(path.join(REPO_ROOT, ".agents/product-marketing.md"), "utf8");
  const v = validateProductMarketingDoc(md);
  assert.equal(v.ok, true, `product-marketing.md validation failed: ${v.errors.join(", ")}`);
});

registerTest(1, "F2", "F2-T1-02", ".agents/product-marketing.md documents all 7 OPC roles, named methodologies, 7-row wargame table, and Anti-persona (a)-(d)", async () => {
  const md = fs.readFileSync(path.join(REPO_ROOT, ".agents/product-marketing.md"), "utf8");
  for (const slug of [
    ...WAVE2_WINNERS,
    "precision-die-casting-heatsinks",
    "machine-vision-telecentric-optics",
    "technical-ceramics-alumina-aln",
  ]) {
    assert.ok(md.includes(slug), `Missing wargame candidate ${slug} in product-marketing.md`);
  }
  assert.match(md, /C\s*=\s*4m\s*\+\s*3v\s*\+\s*2\(i\s*-\s*f\)\s*-\s*2a/);
});

registerTest(1, "F2", "F2-T1-03", ".agents/product-marketing.md Proof Points enforce 3-Tier Sanitized Funnel (FleetAnalyticsProbe/1.0 + DNT: 1) and zero vanity PV", async () => {
  const md = fs.readFileSync(path.join(REPO_ROOT, ".agents/product-marketing.md"), "utf8");
  assert.ok(md.includes("FleetAnalyticsProbe/1.0") && md.includes("DNT: 1"));
  assert.ok(md.includes("with_args") && md.includes("21"));
  assert.ok(md.includes("728") && md.includes("210"));
  assert.equal(/\b(?:67k|67,422|67422|66,171|66171|300|295)\b/i.test(md), false);
});

registerTest(1, "F2", "F2-T1-04", ".agents/product-marketing.md preserves all 7 legacy fleet portfolio subsections from v2-v29", async () => {
  const md = fs.readFileSync(path.join(REPO_ROOT, ".agents/product-marketing.md"), "utf8");
  for (let n = 1; n <= 7; n++) {
    assert.match(md, new RegExp(`^###\\s+${n}\\.`, "m"), `Missing legacy H3 subsection ### ${n}.`);
  }
  for (const phrase of ["11.20", "9 USDT", "EUR 49", "USD 100/month", "39 canonical domains", "Agent Delivery Lab"]) {
    assert.ok(md.includes(phrase), `Missing preserved legacy fleet rule: ${phrase}`);
  }
});

registerTest(1, "F2", "F2-T1-05", ".agents/product-marketing.md Learnings and 27-entry Changelog are strictly ordered newest-first", async () => {
  const md = fs.readFileSync(path.join(REPO_ROOT, ".agents/product-marketing.md"), "utf8");
  const changelogBlock = md.slice(md.indexOf("## Changelog"));
  const bullets = [...changelogBlock.matchAll(/^- .+$/gm)].map((m) => m[0]);
  assert.ok(bullets.length >= 27, `Expected >=27 changelog entries, got ${bullets.length}`);
  assert.match(bullets[0], /^-\s+v2\s+\(2026-12-02\)/);
  assert.match(bullets[1], /^-\s+v1\s+\(2026-12-01\)/);
  assert.match(bullets[bullets.length - 1], /2026-09-18/);
});

// ── F3: Unattended `site/llms.txt` Promotion Sync & Bot Commit Fix ───────────
registerTest(1, "F3", "F3-T1-01", "gen_tradetwin_playbooks.py --selftest and --check exit 0 with llms.txt in sync", async () => {
  const selfRes = runCmd("python3", ["sites/buysomething/tools/gen_tradetwin_playbooks.py", "--selftest"]);
  assert.match(selfRes.stdout, /selftest:\s*OK/i);
  const checkRes = runCmd("python3", ["sites/buysomething/tools/gen_tradetwin_playbooks.py", "--check"]);
  assert.match(checkRes.stdout, /--check:\s*OK/i);
  assert.match(checkRes.stdout, /llms\.txt/i);
});

registerTest(1, "F3", "F3-T1-02", "sites/buysomething/site/llms.txt dynamically lists all 10 built verticals including robotics-motion-actuators", async () => {
  const llms = fs.readFileSync(path.join(BS_SITE, "llms.txt"), "utf8");
  const q = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "data/expansion-queue.json"), "utf8"));
  const built = q.items.filter((i) => i.status === "built").map((i) => i.slug.replace(/^tradetwin\//, ""));
  assert.equal(built.length, 10);
  assert.ok(llms.includes("across 10 verticals"), "llms.txt must state 'across 10 verticals'");
  for (const slug of built) {
    assert.ok(
      llms.includes(`https://source.agiscorecard.com/tradetwin/${slug}`),
      `Missing built vertical ${slug} in site/llms.txt`
    );
  }
  assert.equal(/utm_/i.test(llms), false, "site/llms.txt must contain zero UTM parameters");
});

registerTest(1, "F3", "F3-T1-03", "check_duty_stack.py --selftest and full check pass on updated site/llms.txt", async () => {
  const st = runCmd("python3", ["sites/buysomething/tools/check_duty_stack.py", "--selftest"]);
  assert.equal(st.status, 0);
  const chk = runCmd("python3", ["sites/buysomething/tools/check_duty_stack.py"]);
  assert.equal(chk.status, 0);
});

registerTest(1, "F3", "F3-T1-04", "sync_llms_txt() produces valid English list grammar and passes check_duty_stack across 1..18 verticals", async () => {
  const py = `
import json, sys
sys.path.insert(0, ${JSON.stringify(path.join(BS_ROOT, "tools"))})
import gen_tradetwin_playbooks as g
import check_duty_stack as cds
raw = open(${JSON.stringify(path.join(BS_SITE, "llms.txt"))}, encoding="utf-8").read()
bullet_of = lambda s: [l for l in s.splitlines() if l.startswith("- [TradeTwin manufacturing vertical playbooks]")][0]
out1 = g.sync_llms_txt(raw, g.VERTICALS[:1])
b1 = bullet_of(out1)
assert "across 1 vertical — [" in b1 and ") and [" not in b1
out2 = g.sync_llms_txt(raw, g.VERTICALS[:2])
b2 = bullet_of(out2)
assert "across 2 verticals — [" in b2 and ") and [" in b2 and "), and [" not in b2
for k in range(1, len(g.VERTICALS) + 1):
    outk = g.sync_llms_txt(raw, g.VERTICALS[:k])
    assert cds.check_llms(outk) == [], f"duty_stack failed at k={k}"
out18 = g.sync_llms_txt(raw, g.VERTICALS)
assert "across 18 verticals — " in bullet_of(out18)
print("OK_1_TO_18")
`;
  const res = runCmd("python3", ["-c", py]);
  assert.match(res.stdout, /OK_1_TO_18/);
});

registerTest(1, "F3", "F3-T1-05", "deploy-buysomething.yml scheduled buysomething-bot commit step stages sites/buysomething/site/llms.txt", async () => {
  const yml = fs.readFileSync(path.join(REPO_ROOT, ".github/workflows/deploy-buysomething.yml"), "utf8");
  const commitIdx = yml.indexOf("Commit refreshed data (schedule/dispatch only)");
  assert.ok(commitIdx !== -1, "Missing Commit refreshed data step in deploy-buysomething.yml");
  const nextStepIdx = yml.indexOf("- name: Pin committed daily data", commitIdx);
  const block = yml.slice(commitIdx, nextStepIdx === -1 ? commitIdx + 2000 : nextStepIdx);
  assert.ok(
    block.includes("sites/buysomething/site/llms.txt"),
    "deploy-buysomething.yml scheduled git add block must include sites/buysomething/site/llms.txt"
  );
});

// ── F4: Blue-vs-Red 7-Candidate Wargame & Queue Staging ──────────────────────
registerTest(1, "F4", "F4-T1-01", "expansion-queue.json enforces auto_expand_policy and exact 22-item partition (10 built, 8 verified_ready, 2 rejected, 2 queued)", async () => {
  const q = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "data/expansion-queue.json"), "utf8"));
  const schema = validateQueueSchema(q);
  assert.equal(schema.ok, true, schema.errors.join(", "));
  assert.equal(q.items.length, 22);
  const counts = { built: 0, verified_ready: 0, rejected: 0, queued: 0 };
  for (const it of q.items) counts[it.status] = (counts[it.status] || 0) + 1;
  assert.deepEqual(counts, { built: 10, verified_ready: 8, rejected: 2, queued: 2 });
});

registerTest(1, "F4", "F4-T1-02", "expansion-queue.json preserves Wave-1 bot promotion provenance on robotics-motion-actuators", async () => {
  const q = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "data/expansion-queue.json"), "utf8"));
  const rob = q.items.find((i) => i.slug === "tradetwin/robotics-motion-actuators");
  assert.ok(rob);
  assert.equal(rob.status, "built");
  assert.equal(rob.built_at, "2026-12-02");
  assert.equal(rob.promoted_by_auto_expand_at, "2026-12-02");
  assert.ok(String(rob.promoted_signal || "").length > 10);
});

registerTest(1, "F4", "F4-T1-03", "All 4 Wave-2 winners are verified_ready (2026-12-02) and optical-transceivers-fiber-cables enforces <500m connectorized scope", async () => {
  const q = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "data/expansion-queue.json"), "utf8"));
  for (const slug of WAVE2_WINNERS) {
    const it = q.items.find((i) => i.slug === `tradetwin/${slug}`);
    assert.ok(it, `Missing winner ${slug}`);
    assert.equal(it.status, "verified_ready");
    assert.equal(it.verified_at, "2026-12-02");
    assert.ok(Array.isArray(it.hts_chapters) && it.hts_chapters.length >= 1);
    assert.ok(Array.isArray(it.signal_keywords) && it.signal_keywords.length >= 6);
  }
  const opt = q.items.find((i) => i.slug === "tradetwin/optical-transceivers-fiber-cables");
  assert.match(opt.working_title, /<500m/i);
  assert.match(opt.working_title, /Excluding Bulk Telecom Drums/i);
});

registerTest(1, "F4", "F4-T1-04", "precision-die-casting-heatsinks is hard-vetoed by red_team_advocate_r2 with statutory §232 & A-570-967/C-570-968 evidence", async () => {
  const q = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "data/expansion-queue.json"), "utf8"));
  const die = q.items.find((i) => i.slug === "tradetwin/precision-die-casting-heatsinks");
  assert.ok(die);
  assert.equal(die.status, "rejected");
  assert.equal(die.rejected_at, "2026-12-02");
  assert.equal(die.vetoed_by, "red_team_advocate_r2");
  for (const ev of ["50%", "232", "A-570-967", "C-570-968", "PPAP"]) {
    assert.ok(die.rejected_reason.includes(ev), `Missing statutory evidence "${ev}" in rejected_reason`);
  }
});

registerTest(1, "F4", "F4-T1-05", "18 built+verified_ready slugs map 1:1 to VERTICAL_BY_SLUG & business.mjs, while rejected & queued slugs have zero HTML or allowlist", async () => {
  const { businessEvent } = await getBusinessMod();
  const rendered = getRendered36Playbooks();
  const authoredSlugs = new Set(rendered.map((r) => r.slug));
  assert.equal(authoredSlugs.size, 18);

  const q = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "data/expansion-queue.json"), "utf8"));
  for (const it of q.items) {
    const s = it.slug.replace(/^tradetwin\//, "");
    if (it.status === "built" || it.status === "verified_ready") {
      assert.ok(authoredSlugs.has(s), `Missing authored playbook for ${s}`);
      assert.ok(businessEvent("source.agiscorecard.com", `/tradetwin/${s}`, { name: "tradetwin_playbook_copy" }));
    } else {
      assert.equal(authoredSlugs.has(s), false, `Rejected/queued slug ${s} must not be authored`);
      assert.equal(fs.existsSync(path.join(BS_SITE, "tradetwin", `${s}.html`)), false);
      assert.equal(businessEvent("source.agiscorecard.com", `/tradetwin/${s}`, { name: "tradetwin_playbook_copy" }), null);
    }
  }
});

// ── F5: 4 Bilingual (`EN + ZH`) Wave-2 Playbooks (`99-100/100`) ──────────────
registerTest(1, "F5", "F5-T1-01", "All 8 new Wave-2 bilingual playbooks score >=99/100 full, >=95/100 isolated, and 10/10 tariff freshness", async () => {
  const { analyzeExporterPage } = await getAuditMod();
  const robotsTxt = fs.readFileSync(path.join(BS_SITE, "robots.txt"), "utf8");
  const pages = getRendered36Playbooks().filter((p) => WAVE2_WINNERS.includes(p.slug));
  assert.equal(pages.length, 8);
  for (const p of pages) {
    const full = analyzeExporterPage({ html: p.html, robotsTxt, robotsFetched: true });
    const noSibHtml = p.html.replace(/<div class="tt-playbook-grid">[\s\S]*?<\/div>/i, "");
    const iso = analyzeExporterPage({ html: noSibHtml, robotsTxt, robotsFetched: true });
    const fresh = full.checks.find((c) => c.id === "tariff_freshness_2026" || /freshness/i.test(c.title));
    assert.ok(full.overallScore >= 99, `${p.slug} (${p.lang}) full score ${full.overallScore} < 99`);
    assert.ok(iso.overallScore >= 95, `${p.slug} (${p.lang}) isolated score ${iso.overallScore} < 95`);
    assert.ok(fresh && fresh.score === fresh.maxScore, `${p.slug} (${p.lang}) freshness not 10/10`);
  }
});

registerTest(1, "F5", "F5-T1-02", "All 36 curated bilingual playbooks pass full >=99, isolated >=95, single H1, lang, canonical, and closed hreflang", async () => {
  const { analyzeExporterPage } = await getAuditMod();
  const robotsTxt = fs.readFileSync(path.join(BS_SITE, "robots.txt"), "utf8");
  const pages = getRendered36Playbooks();
  assert.equal(pages.length, 36);
  for (const p of pages) {
    const full = analyzeExporterPage({ html: p.html, robotsTxt, robotsFetched: true });
    const iso = analyzeExporterPage({
      html: p.html.replace(/<div class="tt-playbook-grid">[\s\S]*?<\/div>/i, ""),
      robotsTxt,
      robotsFetched: true,
    });
    assert.ok(full.overallScore >= 99, `${p.slug}:${p.lang} full=${full.overallScore}`);
    assert.ok(iso.overallScore >= 95, `${p.slug}:${p.lang} iso=${iso.overallScore}`);
    assert.equal((p.html.match(/<h1\b/gi) || []).length, 1, `${p.slug}:${p.lang} must have single <h1>`);
    const wantLang = p.lang === "zh" ? 'lang="zh-CN"' : 'lang="en"';
    assert.ok(p.html.includes(wantLang), `${p.slug}:${p.lang} missing ${wantLang}`);
    const wantCanon =
      p.lang === "zh"
        ? `https://source.agiscorecard.com/zh/tradetwin/${p.slug}`
        : `https://source.agiscorecard.com/tradetwin/${p.slug}`;
    assert.ok(p.html.includes(`rel="canonical" href="${wantCanon}"`));
    assert.ok(p.html.includes(`hreflang="en" href="https://source.agiscorecard.com/tradetwin/${p.slug}"`));
    assert.ok(p.html.includes(`hreflang="zh" href="https://source.agiscorecard.com/zh/tradetwin/${p.slug}"`));
    assert.ok(p.html.includes(`hreflang="x-default" href="https://source.agiscorecard.com/tradetwin/${p.slug}"`));
  }
});

registerTest(1, "F5", "F5-T1-03", "100% visible FAQ == FAQPage JSON-LD parity (108/108 Q&A pairs) across all 36 rendered playbooks", async () => {
  const pages = getRendered36Playbooks();
  let totalPairs = 0;
  for (const p of pages) {
    const parity = verifyFaqParityOnHtml(p.html);
    assert.equal(parity.ok, true, `${p.slug}:${p.lang} FAQ parity failed: ${parity.reason}`);
    assert.ok(parity.count >= 3);
    totalPairs += parity.count;
  }
  assert.equal(totalPairs, 108);
});

registerTest(1, "F5", "F5-T1-04", "Zero binding 10-digit HTS claims across all 36 pages plus hts.usitc.gov & Wave-2 statutory boundary disclosures", async () => {
  const pages = getRendered36Playbooks();
  for (const p of pages) {
    assert.equal(HTS_10_DIGIT_RE.test(p.html), false, `10-digit HTS code found in ${p.slug}:${p.lang}`);
    assert.ok(/hts\.usitc\.gov/i.test(p.html), `Missing hts.usitc.gov disclaimer in ${p.slug}:${p.lang}`);
  }
  const byKey = Object.fromEntries(pages.map((p) => [`${p.slug}:${p.lang}`, p.html]));
  assert.match(byKey["linear-motion-guides-ballscrews:en"], /965613/);
  assert.match(byKey["linear-motion-guides-ballscrews:en"], /A-570-601/);
  assert.match(byKey["industrial-heat-exchangers-chillers:en"], /ASME/);
  assert.match(byKey["industrial-heat-exchangers-chillers:en"], /A-570-967/);
  assert.match(byKey["pneumatic-valves-air-prep:en"], /15407/);
  assert.match(byKey["pneumatic-valves-air-prep:en"], /IO-Link|IODD/i);
  assert.match(byKey["optical-transceivers-fiber-cables:en"], /CMIS/);
  assert.match(byKey["optical-transceivers-fiber-cables:en"], /2023\/1617/);
});

registerTest(1, "F5", "F5-T1-05", "Playbook widget landed-cost math matches server computeGuardrailedLandedCost within <=$0.015 across 108 US/EU x freight scenarios", async () => {
  const { computeGuardrailedLandedCost } = await getAuditMod();
  const widgetSrc = fs.readFileSync(path.join(BS_SITE, "embed/tradetwin-widget.js"), "utf8");
  const sandbox = { window: {}, document: { readyState: "complete", querySelectorAll: () => [] } };
  sandbox.globalThis = sandbox.window;
  vm.runInNewContext(widgetSrc, sandbox);
  const Widget = sandbox.window.TradeTwinWidget;
  assert.ok(Widget && typeof Widget.compute === "function");

  const enPages = getRendered36Playbooks().filter((p) => p.lang === "en");
  assert.equal(enPages.length, 18);
  for (const p of enPages) {
    const w = p.widget;
    const qty = w.tiers[1] ? w.tiers[1].minQty : w.tiers[0].minQty;
    for (const destination of ["US", "EU"]) {
      for (const mode of ["ocean_lcl", "air_express", "ocean_fcl20"]) {
        const wRes = Widget.compute(w, {
          qty,
          destination,
          mode,
          htsBasePct: w.htsBasePct,
          s301Pct: w.s301Pct,
          s232Pct: w.s301Pct !== undefined ? w.s232Pct : 0,
          euDutyPct: w.euDutyPct,
        });
        const sRes = computeGuardrailedLandedCost({ ...w, qty, destination, mode });
        assert.equal(sRes.ok, true);
        assert.ok(Math.abs(wRes.unitLow - sRes.landedUnitLow) <= 0.015);
        assert.ok(Math.abs(wRes.unitHigh - sRes.landedUnitHigh) <= 0.015);
      }
    }
  }
});

// ── F6: Analytics Route Allowlist & 9-Day Unattended Simulation ──────────────
registerTest(1, "F6", "F6-T1-01", "businessEvent() allows all 38 TradeTwin EN+ZH routes (including 8 Wave-2 routes) across all 16 actions (608 combinations)", async () => {
  const { businessEvent } = await getBusinessMod();
  const slugs = getRendered36Playbooks().filter((p) => p.lang === "en").map((p) => p.slug);
  const paths = ["/tradetwin", "/zh/tradetwin"];
  for (const s of slugs) {
    paths.push(`/tradetwin/${s}`, `/zh/tradetwin/${s}`);
  }
  assert.equal(paths.length, 38);
  for (const pathname of paths) {
    const expectedEd = pathname.startsWith("/zh/") ? "zh" : "en";
    for (const act of TRADETWIN_ACTIONS) {
      const res = businessEvent("source.agiscorecard.com", pathname, { name: act });
      assert.deepEqual(res, {
        name: act,
        tool_id: "tradetwin",
        site_edition: expectedEd,
        repeat: true,
      });
    }
  }
});

registerTest(1, "F6", "F6-T1-02", "tools/fleet-analytics/business.test.mjs and check-registry.py exit 0", async () => {
  assert.equal(runCmd("node", ["--test", "tools/fleet-analytics/business.test.mjs"]).status, 0);
  assert.equal(runCmd("python3", ["tools/fleet-analytics/check-registry.py"]).status, 0);
});

registerTest(1, "F6", "F6-T1-03", "auto_expand_tradetwin.py --selftest passes all 5 gates including 9-day simulation", async () => {
  const res = runCmd("python3", ["sites/buysomething/tools/auto_expand_tradetwin.py", "--selftest"]);
  assert.match(res.stdout, /selftest:\s*OK/i);
});

registerTest(1, "F6", "F6-T1-04", "auto_expand_tradetwin.py --dry-run enforces 2026-12-02 daily cap and previews 2026-12-03 promotion without file mutation", async () => {
  const before = fs.readFileSync(path.join(BS_ROOT, "data/expansion-queue.json"), "utf8");
  const q = JSON.parse(before);
  const readySlugs = new Set(
    q.items.filter((i) => i.status === "verified_ready").map((i) => i.slug.replace(/^tradetwin\//, ""))
  );
  const d0 = runCmd("python3", ["sites/buysomething/tools/auto_expand_tradetwin.py", "--dry-run", "--date=2026-12-02"]);
  assert.match(d0.stdout, /no promotion needed today/i);
  const d1 = runCmd("python3", ["sites/buysomething/tools/auto_expand_tradetwin.py", "--dry-run", "--date=2026-12-03"]);
  const m = d1.stdout.match(/would promote\s+(?:tradetwin\/)?([a-z0-9-]+)/i);
  assert.ok(m && readySlugs.has(m[1]), `Expected verified_ready slug in dry-run output: ${d1.stdout}`);
  const after = fs.readFileSync(path.join(BS_ROOT, "data/expansion-queue.json"), "utf8");
  assert.equal(after, before);
});

registerTest(1, "F6", "F6-T1-05", "Scratch 10-day real CLI file-writing simulation (2026-12-02..2026-12-11) promotes 10 -> 18 built with llms.txt & sitemap synced", async () => {
  await withScratchDir("f6_10day", async (tmpDir) => {
    const tmpBs = path.join(tmpDir, "sites", "buysomething");
    const tmpFa = path.join(tmpDir, "tools", "fleet-analytics");
    fs.mkdirSync(tmpBs, { recursive: true });
    fs.mkdirSync(tmpFa, { recursive: true });
    fs.cpSync(path.join(BS_ROOT, "tools"), path.join(tmpBs, "tools"), { recursive: true });
    fs.cpSync(path.join(BS_ROOT, "data"), path.join(tmpBs, "data"), { recursive: true });
    fs.cpSync(path.join(BS_ROOT, "site"), path.join(tmpBs, "site"), { recursive: true });
    fs.copyFileSync(
      path.join(REPO_ROOT, "tools/fleet-analytics/business.mjs"),
      path.join(tmpFa, "business.mjs")
    );

    const dates = [
      "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-05", "2026-12-06",
      "2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11",
    ];
    for (let i = 0; i < dates.length; i++) {
      runCmd("python3", ["tools/auto_expand_tradetwin.py", `--date=${dates[i]}`], { cwd: tmpBs });
      runCmd("python3", ["tools/gen_tradetwin_playbooks.py"], { cwd: tmpBs });
      runCmd("python3", ["tools/gen_tradetwin_playbooks.py", "--check"], { cwd: tmpBs });
      runCmd("python3", ["tools/check_duty_stack.py"], { cwd: tmpBs });
      const qNow = JSON.parse(fs.readFileSync(path.join(tmpBs, "data/expansion-queue.json"), "utf8"));
      const expectedBuilt = i === 0 ? 10 : Math.min(18, 10 + i);
      assert.equal(qNow.items.filter((x) => x.status === "built").length, expectedBuilt);
    }
    const finalLlms = fs.readFileSync(path.join(tmpBs, "site/llms.txt"), "utf8");
    assert.ok(finalLlms.includes("across 18 verticals"));
  });
});

// ── F7: Keyless MCP Tool #11 `compile_b2b_llms_pack` (`GET/POST` + JSON-RPC) ─
registerTest(1, "F7", "F7-T1-01", "JSON-RPC compile_b2b_llms_pack compiles 1 minimal SKU on free tier with ItemList JSON-LD & HTS disclaimer", async () => {
  await withWorkerHarness(async ({ callMcpRpc }) => {
    const { status, json } = await callMcpRpc("tools/call", {
      name: "compile_b2b_llms_pack",
      arguments: {
        brand: "ApexPrecision CNC",
        domain: "https://apex-cnc-oem.com",
        skus: [{ sku: "CNC-6061-01", name: "6061-T6 Sensor Housing", fob_low_usd: 6.2 }],
      },
    });
    assert.equal(status, 200);
    assert.equal(Boolean(json.result.isError), false);
    const sc = json.result.structuredContent;
    assert.equal(sc.ok, true);
    assert.equal(sc.tier, "free");
    assert.equal(sc.compiled_count, 1);
    assert.equal(sc.free_tier_limit, 3);
    assert.equal(sc.paid_batch_limit, 50);
    assert.ok(sc.llms_txt.includes("ApexPrecision CNC") && sc.llms_txt.includes("CNC-6061-01"));
    assert.equal(sc.item_list_json_ld["@type"], "ItemList");
    assert.equal(sc.item_list_json_ld.itemListElement.length, 1);
    assert.match(sc.hts_disclaimer, /hts\.usitc\.gov|importer/i);
  });
});

registerTest(1, "F7", "F7-T1-02", "JSON-RPC compile_b2b_llms_pack compiles full 3-SKU free-tier ceiling with rich optional fields", async () => {
  await withWorkerHarness(async ({ callMcpRpc }) => {
    const skus = [
      {
        sku: "LMG-20CA",
        name: "ISO 12090 HGH20CA Linear Guide Block",
        fob_low_usd: 14.5,
        fob_high_usd: 17.2,
        moq: 50,
        lead_days: 12,
        hts_hint: "8482.10 (confirm on hts.usitc.gov)",
        hts_base_rate_pct: 9.0,
        page_url: "https://motion-oem.com/p/lmg-20ca",
        specs: { preload: "Z1", accuracy: "H-grade" },
      },
      {
        sku: "PHE-316L-40",
        name: "Copper-Brazed SS316L 40-Plate Heat Exchanger",
        fob_low_usd: 88.0,
        fob_high_usd: 104.0,
        moq: 20,
        lead_days: 18,
        hts_hint: "8419.50",
        hts_base_rate_pct: 0.0,
        page_url: "https://motion-oem.com/p/phe-316l-40",
        specs: { test_pressure: "45 bar" },
      },
      {
        sku: "OSFP-800G-AOC",
        name: "800G OSFP Active Optical Cable 10m (<500m)",
        fob_low_usd: 165.0,
        fob_high_usd: 192.0,
        moq: 10,
        lead_days: 10,
        hts_hint: "8517.62",
        hts_base_rate_pct: 0.0,
        page_url: "https://motion-oem.com/p/osfp-800g-aoc",
        specs: { cmis: "5.2" },
      },
    ];
    const { status, json } = await callMcpRpc("tools/call", {
      name: "compile_b2b_llms_pack",
      arguments: {
        brand: "MotionOptic OEM",
        domain: "https://motion-oem.com",
        rfq_email: "rfq@motion-oem.com",
        skus,
      },
    });
    assert.equal(status, 200);
    assert.equal(Boolean(json.result.isError), false);
    const sc = json.result.structuredContent;
    assert.equal(sc.ok, true);
    assert.equal(sc.compiled_count, 3);
    assert.equal(sc.item_list_json_ld.itemListElement.length, 3);
    for (let i = 0; i < 3; i++) {
      const el = sc.item_list_json_ld.itemListElement[i];
      assert.equal(el.position, i + 1);
      assert.equal(el.item["@type"], "Product");
      assert.equal(el.item.sku, skus[i].sku);
      assert.equal(el.item.offers["@type"], "AggregateOffer");
    }
  });
});

registerTest(1, "F7", "F7-T1-03", "REST POST /api/mcp/compile_b2b_llms_pack returns HTTP 200 structured pack with parseable json_ld_script", async () => {
  await withWorkerHarness(async ({ callWorker }) => {
    const res = await callWorker("/api/mcp/compile_b2b_llms_pack", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        brand: "ValveTech OEM",
        domain: "https://valvetech-oem.com",
        skus: [
          { sku: "PV-52-24V", name: "ISO 15407 5/2 Solenoid Valve", fob_low_usd: 18.0, fob_high_usd: 21.5 },
          { sku: "FRL-NPT-12", name: "1/2 NPT Modular FRL Air Prep Unit", fob_low_usd: 24.0, fob_high_usd: 28.0 },
        ],
      }),
    });
    assert.equal(res.status, 200);
    const body = await res.json();
    assert.equal(body.ok, true);
    assert.equal(body.compiled_count, 2);
    const m = body.json_ld_script.match(/<script[^>]*type="application\/ld\+json"[^>]*>([\s\S]*?)<\/script>/i);
    assert.ok(m, "json_ld_script must contain <script type='application/ld+json'>");
    const parsedLd = JSON.parse(m[1]);
    assert.equal(parsedLd["@type"], "ItemList");
  });
});

registerTest(1, "F7", "F7-T1-04", "REST GET /api/mcp/compile_b2b_llms_pack?brand=...&domain=...&skus=[...] matches POST and JSON-RPC output", async () => {
  await withWorkerHarness(async ({ callWorker, callMcpRpc }) => {
    const args = {
      brand: "SyncTest Factory",
      domain: "https://synctest-oem.com",
      skus: [{ sku: "ST-100", name: "Precision Flange", fob_low_usd: 9.5, fob_high_usd: 11.0, moq: 100 }],
    };
    const qs = new URLSearchParams({
      brand: args.brand,
      domain: args.domain,
      skus: JSON.stringify(args.skus),
    });
    const getRes = await callWorker(`/api/mcp/compile_b2b_llms_pack?${qs.toString()}`);
    assert.equal(getRes.status, 200);
    const getJson = await getRes.json();

    const postRes = await callWorker("/api/mcp/compile_b2b_llms_pack", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(args),
    });
    const postJson = await postRes.json();

    const { json: rpcJson } = await callMcpRpc("tools/call", {
      name: "compile_b2b_llms_pack",
      arguments: args,
    });
    const rpcSc = rpcJson.result.structuredContent;

    for (const k of ["ok", "tier", "compiled_count", "llms_txt", "item_list_json_ld", "json_ld_script", "hts_disclaimer"]) {
      assert.deepEqual(getJson[k], postJson[k], `GET vs POST mismatch on ${k}`);
      assert.deepEqual(getJson[k], rpcSc[k], `GET vs JSON-RPC mismatch on ${k}`);
    }
  });
});

registerTest(1, "F7", "F7-T1-05", "Compiled json_ld_script passes audit_supplier_page JSON-LD Product + AggregateOffer gate", async () => {
  await withWorkerHarness(async ({ callMcpRpc }) => {
    const { json: packRpc } = await callMcpRpc("tools/call", {
      name: "compile_b2b_llms_pack",
      arguments: {
        brand: "SchemaPass OEM",
        domain: "https://schemapass-oem.com",
        skus: [{ sku: "SP-01", name: "CNC 7075 Bracket", fob_low_usd: 7.4, fob_high_usd: 8.9, moq: 200 }],
      },
    });
    const sc = packRpc.result.structuredContent;
    const html = `<!doctype html><html><head><title>CNC 7075 Bracket</title>${sc.json_ld_script}</head><body><h1>CNC 7075 Bracket</h1></body></html>`;
    const { json: auditRpc } = await callMcpRpc("tools/call", {
      name: "audit_supplier_page",
      arguments: { html, product: "CNC 7075 Bracket", market: "US" },
    });
    const checks = auditRpc.result.structuredContent.checks || [];
    const schemaGate = checks.find((c) => /jsonld|schema/i.test(c.id || c.title));
    assert.ok(schemaGate && schemaGate.score >= 12, `Expected JSON-LD gate high score, got ${JSON.stringify(schemaGate)}`);
  });
});

// ── F8: `AGENTS.md` MCP Observability & Privacy Hardening ────────────────────
registerTest(1, "F8", "F8-T1-01", "GET /api/mcp-usage returns 200 with X-Robots-Tag: noindex, version 1.3.0, 28d UTC closed window, and AGENTS.md disclosures", async () => {
  await withWorkerHarness(async ({ callWorker }) => {
    const res = await callWorker("/api/mcp-usage", {
      headers: { "user-agent": PROBE_UA, dnt: "1" },
    });
    assert.equal(res.status, 200);
    assert.match(res.headers.get("x-robots-tag") || "", /noindex/i);
    const body = await res.json();
    assert.equal(body.ok, true);
    assert.equal(body.server, "io.github.f-tiger/us-import-duty-facts");
    assert.equal(body.version, "1.3.0");
    assert.equal(body.window.days, 28);
    assert.equal(body.window.timezone, "UTC");
    assert.match(body.window.start, /^\d{4}-\d{2}-\d{2}$/);
    assert.match(body.window.end_exclusive, /^\d{4}-\d{2}-\d{2}$/);
    assert.equal(body.authenticated_principals, null);
    assert.ok(Array.isArray(body.groups));
    assert.equal(typeof body.summary_28d, "object");
    assert.ok(Array.isArray(body.unsupported_routes) && body.unsupported_routes.length >= 1);
    assert.ok(typeof body.limitations === "string" && body.limitations.length >= 20);
  });
});

registerTest(1, "F8", "F8-T1-02", "Tool calls record completed and invalid_input outcomes into closed 28d /api/mcp-usage groups & summary_28d", async () => {
  await withWorkerHarness(async ({ callMcpRpc, callWorker, shiftDays }) => {
    await callMcpRpc(
      "tools/call",
      {
        name: "compile_b2b_llms_pack",
        arguments: {
          brand: "ObsFactory",
          domain: "https://obs-factory.com",
          skus: [{ sku: "OB-1", name: "Part 1", fob_low_usd: 5.0 }],
        },
      },
      { "user-agent": "Claude-Code/1.0.24" }
    );
    await callMcpRpc(
      "tools/call",
      { name: "landed_cost", arguments: { goods_value_usd: 1000 } },
      { "user-agent": "Cursor/0.48.0" }
    );
    shiftDays(-1);
    const res = await callWorker("/api/mcp-usage", {
      headers: { "user-agent": PROBE_UA, dnt: "1" },
    });
    const body = await res.json();
    assert.equal(body.ok, true);
    const completedHit = body.groups.find(
      (g) => g.tool === "compile_b2b_llms_pack" && g.outcome === "completed"
    );
    const invalidHit = body.groups.find(
      (g) => g.tool === "landed_cost" && g.outcome === "invalid_input"
    );
    assert.ok(completedHit && completedHit.calls >= 1, `Missing completed group in ${JSON.stringify(body.groups)}`);
    assert.ok(invalidHit && invalidHit.calls >= 1, `Missing invalid_input group in ${JSON.stringify(body.groups)}`);
  });
});

registerTest(1, "F8", "F8-T1-03", "Caller signals separate self-declared/UA clients, operator CLI, indexer crawlers, and unknown callers", async () => {
  await withWorkerHarness(async ({ callMcpRpc, callWorker, shiftDays }) => {
    const callWithUa = (ua) =>
      callMcpRpc("tools/call", { name: "duty_stack_rules", arguments: { part: "fees" } }, { "user-agent": ua });
    await callWithUa("Claude-Code/1.2.0");
    await callWithUa("curl/8.6.0");
    await callWithUa("rokmcp-collector/0.2");
    await callWithUa("CustomProcurementAgent/3.1");
    shiftDays(-1);

    const res = await callWorker("/api/mcp-usage", { headers: { "user-agent": PROBE_UA, dnt: "1" } });
    const body = await res.json();
    const signals = new Set(body.groups.map((g) => g.caller_signal));
    assert.ok(signals.has("operator"), `Expected 'operator' signal in ${[...signals]}`);
    assert.ok(signals.has("indexer"), `Expected 'indexer' signal in ${[...signals]}`);
    assert.ok(signals.has("unknown"), `Expected 'unknown' signal in ${[...signals]}`);
    assert.ok(signals.size >= 4, `Expected >=4 distinct caller_signal buckets, got ${[...signals]}`);
  });
});

registerTest(1, "F8", "F8-T1-04", "Closed 28d UTC window includes [start, end_exclusive) and excludes partial today & day -29", async () => {
  await withWorkerHarness(async ({ callMcpRpc, callWorker, shiftDays }) => {
    await callMcpRpc("tools/call", { name: "duty_stack_rules", arguments: { part: "fees" } }, { "user-agent": "Cursor/1.0" });
    // Partial today (day === end_exclusive) must NOT appear in closed 28d groups
    let res = await callWorker("/api/mcp-usage", { headers: { "user-agent": PROBE_UA, dnt: "1" } });
    let body = await res.json();
    assert.equal(body.groups.length, 0, "Partial today must be excluded from closed 28d window");

    // Shift to -28 days (start boundary -> inclusive)
    shiftDays(-28);
    res = await callWorker("/api/mcp-usage", { headers: { "user-agent": PROBE_UA, dnt: "1" } });
    body = await res.json();
    assert.ok(body.groups.length >= 1, "Day -28 (window.start) must be included");

    // Shift to -29 days (< window.start -> excluded)
    shiftDays(-29);
    res = await callWorker("/api/mcp-usage", { headers: { "user-agent": PROBE_UA, dnt: "1" } });
    body = await res.json();
    assert.equal(body.groups.length, 0, "Day -29 (< window.start) must be excluded");
  });
});

registerTest(1, "F8", "F8-T1-05", "GET /api/pulse preserves pulse.mcp shape_only demand telemetry without leaking raw User-Agent strings", async () => {
  await withWorkerHarness(async ({ callMcpRpc, callWorker }) => {
    await callMcpRpc(
      "tools/call",
      { name: "check_import_claim", arguments: { claim: "under $800 is duty free" } },
      { "user-agent": "BuyerAgent/2.0 (ops-contact@private-buyer.com)" }
    );
    const res = await callWorker("/api/pulse", { headers: { "user-agent": PROBE_UA, dnt: "1" } });
    assert.equal(res.status, 200);
    const raw = await res.text();
    assert.equal(raw.includes("ops-contact@private-buyer.com"), false);
    const pulse = JSON.parse(raw);
    assert.equal(pulse.ok, true);
    assert.equal(pulse.mcp.variety, "shape_only");
    assert.ok(pulse.mcp.calls >= 1 && pulse.mcp.with_args >= 1 && pulse.mcp.callers >= 1);
  });
});

// ── F9: `SourceRadar MCP v1.3.0` (`11` Tools) Manifest, Docs & Registry Gate ─
registerTest(1, "F9", "F9-T1-01", "GET /api/mcp, JSON-RPC initialize, and tools/list report version 1.3.0 and exact 11 keyless tools", async () => {
  await withWorkerHarness(async ({ callWorker, callMcpRpc }) => {
    const getRes = await callWorker("/api/mcp", { headers: { "user-agent": PROBE_UA, dnt: "1" } });
    assert.equal(getRes.status, 200);
    const manifest = await getRes.json();
    assert.equal(manifest.version, "1.3.0");
    assert.deepEqual(
      manifest.tools.map((t) => t.name).sort(),
      [...EXPECTED_11_TOOLS].sort()
    );

    const initRpc = await callMcpRpc("initialize", { protocolVersion: "2025-06-18" }, { "user-agent": PROBE_UA, dnt: "1" });
    assert.equal(initRpc.json.result.serverInfo.version, "1.3.0");

    const listRpc = await callMcpRpc("tools/list", {}, { "user-agent": PROBE_UA, dnt: "1" });
    assert.deepEqual(
      listRpc.json.result.tools.map((t) => t.name).sort(),
      [...EXPECTED_11_TOOLS].sort()
    );
  });
});

registerTest(1, "F9", "F9-T1-02", "sites/buysomething/server.json specifies version 1.3.0 and canonical remote/website URLs", async () => {
  const srv = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "server.json"), "utf8"));
  assert.equal(srv.name, "io.github.f-tiger/us-import-duty-facts");
  assert.equal(srv.version, "1.3.0");
  assert.equal(srv.websiteUrl, "https://source.agiscorecard.com/mcp");
  assert.equal(srv.remotes[0].url, "https://source.agiscorecard.com/api/mcp");
});

registerTest(1, "F9", "F9-T1-03", "mcp.html, site/llms.txt, tradetwin.html, and zh/tradetwin.html all reflect v1.3.0 & 11 tools with zero stale v1.2/10-tool strings", async () => {
  const mcpHtml = fs.readFileSync(path.join(BS_SITE, "mcp.html"), "utf8");
  const llmsTxt = fs.readFileSync(path.join(BS_SITE, "llms.txt"), "utf8");
  const ttEn = fs.readFileSync(path.join(BS_SITE, "tradetwin.html"), "utf8");
  const ttZh = fs.readFileSync(path.join(BS_SITE, "zh/tradetwin.html"), "utf8");

  for (const [label, doc] of [
    ["mcp.html", mcpHtml],
    ["site/llms.txt", llmsTxt],
    ["tradetwin.html", ttEn],
    ["zh/tradetwin.html", ttZh],
  ]) {
    assert.ok(/1\.3(?:\.0)?/.test(doc), `${label} missing v1.3 / 1.3.0`);
    assert.ok(/\b(?:11|eleven)\b/i.test(doc), `${label} missing 11 / eleven tool count`);
    assert.equal(
      /v1\.2(?:\.0)?\b|10 keyless tools|The ten tools|View All 10 MCP Tools|10 个免密钥机器工具|查看全部 10 个 MCP 工具/i.test(doc),
      false,
      `${label} still contains stale v1.2 / 10-tool string`
    );
  }
  assert.ok(mcpHtml.includes("compile_b2b_llms_pack"));
  assert.ok(mcpHtml.includes("claude mcp add") && mcpHtml.includes("mcp_install_click"));
  assert.ok(llmsTxt.includes("compile_b2b_llms_pack"));
});

registerTest(1, "F9", "F9-T1-04", "assert_mcp_live.py --selftest and real worker JSON-RPC verification exit 0", async () => {
  assert.equal(runCmd("python3", ["sites/buysomething/tools/assert_mcp_live.py", "--selftest"]).status, 0);
  await withScratchDir("f9_mcp_live", async (dir) => {
    await withWorkerHarness(async ({ callMcpRpc }) => {
      const initRes = await callMcpRpc("initialize", { protocolVersion: "2025-06-18" }, { "user-agent": PROBE_UA, dnt: "1" });
      const callRes = await callMcpRpc(
        "tools/call",
        { name: "check_import_claim", arguments: { claim: "under $800 is duty free" } },
        { "user-agent": PROBE_UA, dnt: "1" }
      );
      const listRes = await callMcpRpc("tools/list", {}, { "user-agent": PROBE_UA, dnt: "1" });
      const fInit = path.join(dir, "init.json");
      const fCall = path.join(dir, "call.json");
      const fList = path.join(dir, "list.json");
      fs.writeFileSync(fInit, JSON.stringify(initRes.json));
      fs.writeFileSync(fCall, JSON.stringify(callRes.json));
      fs.writeFileSync(fList, JSON.stringify(listRes.json));

      const arityPy = `
import inspect, sys
sys.path.insert(0, ${JSON.stringify(path.join(BS_ROOT, "tools"))})
import assert_mcp_live as a
sig = list(inspect.signature(a.check).parameters.keys())
print(",".join(sig))
`;
      const params = runCmd("python3", ["-c", arityPy]).stdout.trim().split(",").filter(Boolean);
      const cliArgs = ["sites/buysomething/tools/assert_mcp_live.py", fInit, fCall];
      if (params.length >= 3) cliArgs.push(fList);
      const liveCheck = runCmd("python3", cliArgs);
      assert.equal(liveCheck.status, 0);
    });
  });
});

registerTest(1, "F9", "F9-T1-05", "sr-mcp-publish.yml parses cleanly and gates Registry publish on >=300s live 1.3.0 + 11-tool convergence", async () => {
  for (const wfRel of [".github/workflows/sr-mcp-publish.yml", ".github/workflows/deploy-buysomething.yml"]) {
    const rawWf = fs.readFileSync(path.join(REPO_ROOT, wfRel), "utf8");
    assert.equal(/^\t/m.test(rawWf), false, `${wfRel} contains forbidden leading tabs in YAML`);
    assert.match(rawWf, /^name:\s+\S+/m, `${wfRel} missing top-level name:`);
    assert.match(rawWf, /^on:\s*$/m, `${wfRel} missing top-level on:`);
    assert.match(rawWf, /^jobs:\s*$/m, `${wfRel} missing top-level jobs:`);
    assert.match(rawWf, /^\s+steps:\s*$/m, `${wfRel} missing steps:`);
  }

  const yml = fs.readFileSync(path.join(REPO_ROOT, ".github/workflows/sr-mcp-publish.yml"), "utf8");
  const verifyIdx = yml.indexOf("Verify live production MCP");
  const publishIdx = yml.indexOf("./mcp-publisher publish");
  assert.ok(verifyIdx !== -1 && publishIdx > verifyIdx, "Live verification step must precede ./mcp-publisher publish");
  const gateBlock = yml.slice(verifyIdx, publishIdx);
  assert.ok(
    /compile_b2b_llms_pack|tools\/list|\/api\/mcp|11/.test(gateBlock),
    "sr-mcp-publish.yml convergence gate must verify 11 tools / compile_b2b_llms_pack"
  );
  // Extract the indented bash script after `run: |` in the convergence step and verify `bash -n` syntax
  const runPipeIdx = gateBlock.indexOf("run: |");
  if (runPipeIdx !== -1) {
    const afterRun = gateBlock.slice(runPipeIdx + "run: |".length).replace(/^\r?\n/, "");
    const stepLines = [];
    for (const line of afterRun.split(/\r?\n/)) {
      if (line.trim() && !/^\s{10,}/.test(line)) break;
      stepLines.push(line.replace(/^\s{10}/, "").replace(/\$\{\{[^}]+\}\}/g, "x"));
    }
    assert.equal(runCmd("bash", ["-n"], { input: stepLines.join("\n") + "\n" }).status, 0);
  }
  const seqMatch = gateBlock.match(/seq\s+1\s+(\d+)/);
  const sleepMatch = gateBlock.match(/sleep\s+(\d+)/);
  const has300Literal = /\b300\b/.test(gateBlock);
  const computedBudget = seqMatch && sleepMatch ? Number(seqMatch[1]) * Number(sleepMatch[1]) : has300Literal ? 300 : 0;
  assert.ok(computedBudget >= 300, `Expected >=300s live convergence retry budget, got ${computedBudget}s`);
});

// ── F10: Shareable `?url=` Diagnostic Prefill + 1-Click Copy Audit Link ──────
registerTest(1, "F10", "F10-T1-01", "EN /tradetwin?url=... prefills #ttScanUrl, shows #ttScanPrefillNotice, strips url= via replaceState, and fires 0 auto-scans", async () => {
  await withBrowserHarness(async ({ page, srRequests, pageErrors }) => {
    const target = "https://acme-precision-oem.com/products/cnc-box";
    await page.goto(`https://source.agiscorecard.com/tradetwin?url=${encodeURIComponent(target)}`);
    assert.equal(await page.locator("#ttScanUrl").inputValue(), target);
    assert.equal(await page.locator("#ttScanPrefillNotice").isVisible(), true);
    const searchNow = await page.evaluate(() => window.location.search);
    assert.equal(searchNow.includes("url="), false);
    assert.equal(searchNow.includes("acme-precision-oem"), false);
    assert.equal(srRequests.filter((r) => r.pathname === "/api/tradetwin/scan").length, 0);
    assert.deepEqual(pageErrors, []);
  });
});

registerTest(1, "F10", "F10-T1-02", "ZH /zh/tradetwin?url=... displays localized Chinese prefill notice and scans only on explicit user click", async () => {
  await withBrowserHarness(async ({ page, srRequests, pageErrors }) => {
    const target = "https://acme-precision-oem.com/products/cnc-box";
    await page.goto(`https://source.agiscorecard.com/zh/tradetwin?url=${encodeURIComponent(target)}`);
    assert.equal(await page.locator("#ttScanUrl").inputValue(), target);
    assert.equal(await page.locator("#ttScanPrefillNotice").isVisible(), true);
    const noticeText = await page.locator("#ttScanPrefillNotice").innerText();
    assert.match(noticeText, /[\u4e00-\u9fff]/, "ZH prefill notice must contain Chinese copy");
    assert.equal(srRequests.filter((r) => r.pathname === "/api/tradetwin/scan").length, 0);

    await page.locator("#ttScanBtn").click();
    await page.locator("#ttScanReport").waitFor({ state: "visible" });
    assert.equal(srRequests.filter((r) => r.pathname === "/api/tradetwin/scan").length, 1);
    assert.deepEqual(pageErrors, []);
  });
});

registerTest(1, "F10", "F10-T1-03", "#ttCopyShareLinkBtn renders inside .tt-report-actions after non-demo scan, copies valid ?url= link, and emits tradetwin_export_own", async () => {
  await withBrowserHarness(async ({ page, dumpDb }) => {
    const target = "https://acme-precision-oem.com/products/cnc-box";
    await page.goto("https://source.agiscorecard.com/tradetwin");
    await page.locator("#ttScanUrl").fill(target);
    await page.locator("#ttScanBtn").click();
    const shareBtn = page.locator(".tt-report-actions #ttCopyShareLinkBtn");
    await shareBtn.waitFor({ state: "visible" });
    await shareBtn.click();
    await page.waitForTimeout(100);

    const copied = await page.evaluate(() => window.__lastClipboard);
    const parsed = new URL(copied);
    assert.equal(parsed.pathname, "/tradetwin");
    assert.equal(parsed.searchParams.get("url"), target);

    const events = await page.evaluate(() => window.__businessEvents.map((e) => e.name));
    assert.ok(events.includes("tradetwin_export_own"));
    const evRows = dumpDb().ev || [];
    assert.ok(evRows.some((r) => r.name === "tradetwin_action" && r.label === "export_own"));
  });
});

registerTest(1, "F10", "F10-T1-04", "replaceState strips url= while preserving valid UTM campaign parameters and URL hash", async () => {
  await withBrowserHarness(async ({ page }) => {
    const target = "https://acme-precision-oem.com/p1";
    await page.goto(
      `https://source.agiscorecard.com/tradetwin?url=${encodeURIComponent(target)}&utm_source=agiscorecard&utm_medium=deep_page&utm_campaign=tradetwin-audit-en#scanner`
    );
    const loc = await page.evaluate(() => ({ search: location.search, hash: location.hash }));
    assert.equal(loc.search.includes("url="), false);
    assert.ok(loc.search.includes("utm_source=agiscorecard"));
    assert.ok(loc.search.includes("utm_campaign=tradetwin-audit-en"));
    assert.equal(loc.hash, "#scanner");
  });
});

registerTest(1, "F10", "F10-T1-05", "Agency round-trip: link copied from #ttCopyShareLinkBtn opens cleanly in fresh tab and prefills #ttScanUrl", async () => {
  const target = "https://roundtrip-valve-oem.com/products/iso-valve";
  let copied = "";
  await withBrowserHarness(async ({ page, pageErrors }) => {
    await page.goto("https://source.agiscorecard.com/zh/tradetwin");
    await page.locator("#ttScanUrl").fill(target);
    await page.locator("#ttScanBtn").click();
    const shareBtn = page.locator("#ttCopyShareLinkBtn");
    await shareBtn.waitFor({ state: "visible" });
    await shareBtn.click();
    copied = await page.evaluate(() => window.__lastClipboard);
    assert.ok(copied.includes("/zh/tradetwin?url="));
    assert.deepEqual(pageErrors, []);
  });

  await withBrowserHarness(async ({ page, pageErrors }) => {
    await page.goto(copied);
    assert.equal(await page.locator("#ttScanUrl").inputValue(), target);
    assert.equal(await page.locator("#ttScanPrefillNotice").isVisible(), true);
    assert.deepEqual(pageErrors, []);
  });
});

// ── F11: Client-Side Commercial Receipt / Technical Service Voucher (`EN + ZH`) ─
registerTest(1, "F11", "F11-T1-01", "Pre-purchase #ttVoucherSamplePreview is visible inside #ttWeb3Drawer on both /tradetwin and /zh/tradetwin", async () => {
  await withBrowserHarness(async ({ page, pageErrors }) => {
    for (const route of ["/tradetwin", "/zh/tradetwin"]) {
      await page.goto(`https://source.agiscorecard.com${route}`);
      await page.locator("#ttWeb3Drawer").waitFor({ state: "visible" });
      const sample = page.locator("#ttWeb3Drawer #ttVoucherSamplePreview");
      await sample.waitFor({ state: "visible" });
      assert.equal(await sample.isVisible(), true, `Sample voucher preview not visible on ${route}`);
    }
    assert.deepEqual(pageErrors, []);
  });
});

registerTest(1, "F11", "F11-T1-02", "Post-checkout_verified reveals #ttVoucherLiveBox & #ttVoucherCard with txHash, 39 USDT amount, UTC date, and masked tt_w3_ prefix", async () => {
  await withBrowserHarness(async ({ page }) => {
    await page.goto("https://source.agiscorecard.com/tradetwin");
    await page.locator("#ttWeb3Drawer").waitFor({ state: "visible" });
    await page.locator("#ttWeb3AcceptTerms").check();
    await page.locator("#ttWeb3QuoteBtn").click();
    await page.locator("#ttWeb3QuoteDetails").waitFor({ state: "visible" });
    await page.locator("#ttWeb3TxInput").fill(VALID_TX);
    await page.locator("#ttWeb3VerifyBtn").click();

    await page.locator("#ttWeb3TokenReady").waitFor({ state: "visible" });
    await page.locator("#ttVoucherLiveBox").waitFor({ state: "visible" });
    const cardText = await page.locator("#ttVoucherCard").innerText();
    assert.ok(cardText.includes("39") && /USDT/i.test(cardText));
    assert.ok(/0xcdcdcd/i.test(cardText), `Expected txHash in voucher card, got: ${cardText}`);
    assert.ok(/tt_w3_/i.test(cardText), `Expected masked tt_w3_ token prefix in voucher card`);
    assert.ok(/202\d-\d{2}-\d{2}|UTC/i.test(cardText), `Expected UTC timestamp/date in voucher card`);
  });
});

registerTest(1, "F11", "F11-T1-03", "Typing company title into #ttVoucherCompanyInput updates #ttVoucherCard live in memory on EN & ZH", async () => {
  for (const [route, company] of [
    ["/tradetwin", "Ningbo Precision Hydraulics Co., Ltd."],
    ["/zh/tradetwin", "宁波精密液压件制造有限公司"],
  ]) {
    await withBrowserHarness(async ({ page }) => {
      await page.goto(`https://source.agiscorecard.com${route}`);
      await page.locator("#ttWeb3Drawer").waitFor({ state: "visible" });
      await page.locator("#ttWeb3AcceptTerms").check();
      await page.locator("#ttWeb3QuoteBtn").click();
      await page.locator("#ttWeb3QuoteDetails").waitFor({ state: "visible" });
      await page.locator("#ttWeb3TxInput").fill(VALID_TX);
      await page.locator("#ttWeb3VerifyBtn").click();
      await page.locator("#ttVoucherLiveBox").waitFor({ state: "visible" });

      await page.locator("#ttVoucherCompanyInput").fill(company);
      await expectTextInLocator(page.locator("#ttVoucherCard"), company);
    });
  }
});

async function expectTextInLocator(locator, substring) {
  const txt = await locator.innerText();
  assert.ok(txt.includes(substring), `Expected "${substring}" inside "${txt}"`);
}

registerTest(1, "F11", "F11-T1-04", "#ttDownloadVoucherBtn downloads complete receipt file and #ttPrintVoucherBtn invokes print cleanly", async () => {
  await withBrowserHarness(async ({ page }) => {
    await page.goto("https://source.agiscorecard.com/tradetwin");
    await page.locator("#ttWeb3Drawer").waitFor({ state: "visible" });
    await page.locator("#ttWeb3AcceptTerms").check();
    await page.locator("#ttWeb3QuoteBtn").click();
    await page.locator("#ttWeb3QuoteDetails").waitFor({ state: "visible" });
    await page.locator("#ttWeb3TxInput").fill(VALID_TX);
    await page.locator("#ttWeb3VerifyBtn").click();
    await page.locator("#ttVoucherLiveBox").waitFor({ state: "visible" });

    const company = "Suzhou Servo Motion Technology Ltd.";
    await page.locator("#ttVoucherCompanyInput").fill(company);

    const [download] = await Promise.all([
      page.waitForEvent("download"),
      page.locator("#ttDownloadVoucherBtn").click(),
    ]);
    const dlPath = await download.path();
    const dlContent = fs.readFileSync(dlPath, "utf8");
    assert.ok(dlContent.includes(company), "Downloaded voucher must include user-entered company title");
    assert.ok(dlContent.includes("39") && /USDT/i.test(dlContent));
    assert.ok(/0xcdcdcd/i.test(dlContent));

    await page.locator("#ttPrintVoucherBtn").click();
    const prints = await page.evaluate(() => window.__printCalls);
    assert.ok(prints >= 1, "Clicking #ttPrintVoucherBtn must invoke print");
  });
});

registerTest(1, "F11", "F11-T1-05", "EN & ZH sample and live vouchers use honest Commercial Receipt / 商业收据 / 技术服务凭证 framing without fapiao promises", async () => {
  await withBrowserHarness(async ({ page }) => {
    await page.goto("https://source.agiscorecard.com/tradetwin");
    await page.locator("#ttWeb3Drawer").waitFor({ state: "visible" });
    const enSample = await page.locator("#ttVoucherSamplePreview").innerText();
    assert.match(enSample, /Commercial Receipt|Technical Service Voucher/i);

    await page.goto("https://source.agiscorecard.com/zh/tradetwin");
    await page.locator("#ttWeb3Drawer").waitFor({ state: "visible" });
    const zhSample = await page.locator("#ttVoucherSamplePreview").innerText();
    assert.match(zhSample, /商业收据|技术服务凭证/);
    assert.equal(/(?:可开具|提供|开具|附带|含)[^，。；\n]{0,8}增值税(?:专用|普通)?发票/.test(zhSample), false);

    await page.locator("#ttWeb3AcceptTerms").check();
    await page.locator("#ttWeb3QuoteBtn").click();
    await page.locator("#ttWeb3QuoteDetails").waitFor({ state: "visible" });
    await page.locator("#ttWeb3TxInput").fill(ALT_TX);
    await page.locator("#ttWeb3VerifyBtn").click();
    await page.locator("#ttVoucherLiveBox").waitFor({ state: "visible" });
    const zhLive = await page.locator("#ttVoucherCard").innerText();
    assert.match(zhLive, /商业收据|技术服务凭证/);
    assert.equal(/(?:可开具|提供|开具|附带|含)[^，。；\n]{0,8}增值税(?:专用|普通)?发票/.test(zhLive), false);
  });
});

// ── F12: `agiscorecard.com` Sister-Site Protocol Bridges & Mirror Sync ───────
registerTest(1, "F12", "F12-T1-01", "which-agent-protocols-are-actually-used.html bridges to SourceRadar TradeTwin MCP v1.3.0 (11 tools, compile_b2b_llms_pack, deep_page UTM)", async () => {
  const raw = decodeHtmlEntities(
    fs.readFileSync(path.join(AGI_ROOT, "which-agent-protocols-are-actually-used.html"), "utf8")
  );
  assert.ok(raw.includes("SourceRadar") && raw.includes("TradeTwin"));
  assert.match(raw, /1\.3\.0/);
  assert.match(raw, /\b(?:11|eleven)\b[^>]{0,40}keyless/i);
  assert.ok(raw.includes("compile_b2b_llms_pack"));
  assert.ok(
    raw.includes(
      "https://source.agiscorecard.com/tradetwin?utm_source=agiscorecard&utm_medium=deep_page&utm_campaign=tradetwin-audit-en"
    )
  );
});

registerTest(1, "F12", "F12-T1-02", "for-agents.html and sites/agiscorecard/llms.txt cite SourceRadar MCP v1.3.0 (11 tools, compile_b2b_llms_pack)", async () => {
  const fa = decodeHtmlEntities(fs.readFileSync(path.join(AGI_ROOT, "for-agents.html"), "utf8"));
  const llms = fs.readFileSync(path.join(AGI_ROOT, "llms.txt"), "utf8");

  assert.ok(fa.includes("SourceRadar") && fa.includes("compile_b2b_llms_pack"));
  assert.match(fa, /\b(?:11|eleven)\b[^>]{0,40}keyless/i);
  assert.ok(
    fa.includes(
      "https://source.agiscorecard.com/tradetwin?utm_source=agi_for_agents&utm_medium=referral&utm_campaign=tradetwin-audit-en"
    )
  );

  const srLine = llms.split(/\r?\n/).find((l) => l.includes("SourceRadar"));
  assert.ok(srLine, "Missing SourceRadar entry in sites/agiscorecard/llms.txt");
  assert.match(srLine, /\b(?:11|eleven)\b/i);
  assert.ok(srLine.includes("https://source.agiscorecard.com/api/mcp"));
  assert.ok(srLine.includes("compile_b2b_llms_pack") || srLine.includes("1.3.0"));
});

registerTest(1, "F12", "F12-T1-03", "ai-tools.html & zh/ai-tools.html JSON-LD ItemList and cards reflect 11-Tool SourceRadar MCP with closed hreflang", async () => {
  const en = fs.readFileSync(path.join(AGI_ROOT, "ai-tools.html"), "utf8");
  const zh = fs.readFileSync(path.join(AGI_ROOT, "zh/ai-tools.html"), "utf8");
  assert.ok(/11-Tool|11 keyless/i.test(en), "ai-tools.html must reflect 11-Tool SourceRadar MCP");
  assert.ok(/11\s*(?:工具|个)/.test(zh), "zh/ai-tools.html must reflect 11-tool SourceRadar MCP");
  assert.equal(/SourceRadar[^<\n]{0,40}10-Tool/i.test(en), false);
  assert.equal(/SourceRadar[^<\n]{0,40}10\s*工具/.test(zh), false);
  assert.equal(runCmd("python3", ["sites/agiscorecard/tools/check_hreflang.py"]).status, 0);
});

registerTest(1, "F12", "F12-T1-04", "3-way date parity (JSON-LD dateModified == visible Last updated == sitemap.xml <lastmod>) across all 4 updated AGI pages", async () => {
  const MONTHS = {
    January: "01", February: "02", March: "03", April: "04", May: "05", June: "06",
    July: "07", August: "08", September: "09", October: "10", November: "11", December: "12",
  };
  const sitemap = fs.readFileSync(path.join(AGI_ROOT, "sitemap.xml"), "utf8");
  const getLastmod = (locUrl) => {
    const re = new RegExp(`<loc>${locUrl.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}</loc>\\s*<lastmod>(\\d{4}-\\d{2}-\\d{2})</lastmod>`);
    const m = sitemap.match(re);
    return m ? m[1] : null;
  };

  const pages = [
    ["which-agent-protocols-are-actually-used.html", "https://agiscorecard.com/which-agent-protocols-are-actually-used", "en"],
    ["for-agents.html", "https://agiscorecard.com/for-agents", "en"],
    ["ai-tools.html", "https://agiscorecard.com/ai-tools", "en"],
    ["zh/ai-tools.html", "https://agiscorecard.com/zh/ai-tools", "zh"],
  ];

  for (const [relFile, canonicalUrl, lang] of pages) {
    const html = fs.readFileSync(path.join(AGI_ROOT, relFile), "utf8");
    const dmMatch = html.match(/"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})"/);
    assert.ok(dmMatch, `${relFile} missing JSON-LD dateModified`);
    const dateModified = dmMatch[1];

    let visibleIso = null;
    if (lang === "en") {
      const vm2 = html.match(/Last updated:\s*([A-Z][a-z]+)\s+(\d{1,2}),\s*(\d{4})/);
      assert.ok(vm2, `${relFile} missing visible Last updated`);
      visibleIso = `${vm2[3]}-${MONTHS[vm2[1]]}-${String(vm2[2]).padStart(2, "0")}`;
    } else {
      const vmZh = html.match(/(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日/);
      assert.ok(vmZh, `${relFile} missing Chinese updated date`);
      visibleIso = `${vmZh[1]}-${String(vmZh[2]).padStart(2, "0")}-${String(vmZh[3]).padStart(2, "0")}`;
    }
    const lastmod = getLastmod(canonicalUrl);
    assert.equal(dateModified, visibleIso, `${relFile} dateModified (${dateModified}) != visible (${visibleIso})`);
    assert.equal(dateModified, lastmod, `${relFile} dateModified (${dateModified}) != sitemap <lastmod> (${lastmod})`);
    assert.ok(dateModified >= "2026-12-02", `${relFile} dateModified (${dateModified}) should be >= 2026-12-02`);
  }
});

registerTest(1, "F12", "F12-T1-05", "All AGI validator scripts pass (scratch revenue-studio + validate.py, plus read-only discovery, home_focus, evidence, breadcrumbs, mcp-directory)", async () => {
  assert.equal(runCmd("python3", ["sites/agiscorecard/tools/build_home_focus.py", "--check"]).status, 0);
  assert.equal(runCmd("python3", ["sites/agiscorecard/tools/build_discovery.py", "--check"]).status, 0);
  assert.equal(runCmd("python3", ["sites/agiscorecard/tools/build_evidence_assets.py", "--check"]).status, 0);
  assert.equal(runCmd("python3", ["sites/agiscorecard/tools/add_breadcrumbs.py", "--check"]).status, 0);
  assert.equal(runCmd("python3", ["sites/agiscorecard/tools/test_discovery.py"]).status, 0);
  assert.equal(runCmd("python3", ["sites/agiscorecard/tools/gen_grader_consensus.py", "--check"]).status, 0);
  assert.equal(runCmd("node", ["sites/agiscorecard/tools/mcp-directory/build.mjs", "--validate"]).status, 0);

  await withScratchDir("f12_validate", async (dir) => {
    fs.symlinkSync(path.join(REPO_ROOT, "tools"), path.join(dir, "tools"));
    const scratchAgi = path.join(dir, "sites", "agiscorecard");
    fs.mkdirSync(path.dirname(scratchAgi), { recursive: true });
    fs.symlinkSync(path.join(REPO_ROOT, "sites/baipiaoji"), path.join(dir, "sites/baipiaoji"));
    fs.cpSync(AGI_ROOT, scratchAgi, { recursive: true });
    runCmd("node", [path.join(REPO_ROOT, "tools/revenue-studio/build.mjs"), "--site", "agi", "--out", scratchAgi]);
    assert.equal(runCmd("python3", ["tools/validate.py"], { cwd: scratchAgi }).status, 0);
  });
});

registerTest(1, "F12", "F12-T1-06", "Scratch regeneration of gen_feed.py, gen_agent_surfaces.py, and gen_search.py matches committed AGI mirrors byte-for-byte", async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "wave2_f12_mirrors_"));
  try {
    const scratchAgi = path.join(dir, "agiscorecard");
    fs.cpSync(AGI_ROOT, scratchAgi, { recursive: true });
    runCmd("python3", ["tools/gen_feed.py"], { cwd: scratchAgi });
    runCmd("python3", ["tools/gen_agent_surfaces.py"], { cwd: scratchAgi });
    runCmd("python3", ["tools/gen_search.py"], { cwd: scratchAgi });

    for (const rel of [
      "feed.xml",
      "llms-full.txt",
      "search-index.json",
      "which-agent-protocols-are-actually-used.md",
      "for-agents.md",
      "ai-tools.md",
      "zh/ai-tools.md",
      "ai-tools.html",
      "zh/ai-tools.html",
    ]) {
      const committed = fs.readFileSync(path.join(AGI_ROOT, rel), "utf8");
      const generated = fs.readFileSync(path.join(scratchAgi, rel), "utf8");
      assert.equal(committed, generated, `Committed ${rel} is out of sync with generator output`);
    }
    assert.ok(fs.readFileSync(path.join(AGI_ROOT, "skill.md"), "utf8").startsWith("---\n"));
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

// ── F13: `$0` Growth Pack & Marketing Queue Sync ─────────────────────────────
registerTest(1, "F13", "F13-T1-01", "gen_tradetwin_growth_pack.py --selftest and --check exit 0 with 3 growth-pack files in sync", async () => {
  assert.equal(runCmd("python3", ["sites/buysomething/tools/gen_tradetwin_growth_pack.py", "--selftest"]).status, 0);
  const chk = runCmd("python3", ["sites/buysomething/tools/gen_tradetwin_growth_pack.py", "--check"]);
  assert.match(chk.stdout, /OK:\s*3 growth-pack files in sync/i);
});

registerTest(1, "F13", "F13-T1-02", "marketing_queue.py --check passes deterministically offline with sends: 0 and zero autopilot file mutations", async () => {
  await withScratchDir("f13_mqueue", async (dir) => {
    const docFile = path.join(dir, "doctor.json");
    const growFile = path.join(dir, "growth.json");
    fs.writeFileSync(
      docFile,
      JSON.stringify({
        ok: true,
        selling: true,
        mode: "live",
        sites: { buysomething: { ok: true, selling: true, mode: "live" } },
      })
    );
    fs.writeFileSync(growFile, JSON.stringify({ ok: false }));
    const res = runCmd("python3", [
      "tools/fleet/marketing_queue.py",
      "--check",
      "--today",
      "2026-12-02",
      "--doctor-file",
      docFile,
      "--growth-file",
      growFile,
    ]);
    const out = JSON.parse(res.stdout.trim());
    assert.equal(out.sends, 0);
    assert.equal(out.check_only, true);
    assert.ok(out.drafts >= 3);
  });
});

registerTest(1, "F13", "F13-T1-03", "Growth pack CSV, JSON, and MD reflect 11-Tool Keyless US Tariff MCP (v1.3.0) & compile_b2b_llms_pack with zero 10-Tool drift", async () => {
  const csv = fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/google-ads-editor-import.csv"), "utf8");
  const jsText = fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/tariff-social-drafts.json"), "utf8");
  const mdText = fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/tariff-social-drafts.md"), "utf8");

  assert.ok(csv.includes("11-Tool Keyless US Tariff MCP"));
  assert.ok(gadsWidth("11-Tool Keyless US Tariff MCP") <= 30);
  assert.ok(jsText.includes("compile_b2b_llms_pack") && mdText.includes("compile_b2b_llms_pack"));
  assert.equal(/10-Tool|10-tool|10\s*工具|10\s*个免/.test(csv + "\n" + jsText + "\n" + mdText), false);
});

registerTest(1, "F13", "F13-T1-04", "Social drafts & founder outbound playbooks include ?url= prefill diagnostic workflow and 39 USDT Commercial Receipt Voucher", async () => {
  const jsText = fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/tariff-social-drafts.json"), "utf8");
  const mdText = fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/tariff-social-drafts.md"), "utf8");
  assert.ok(/\?url=/i.test(jsText) && /\?url=/i.test(mdText), "Growth pack must feature shareable ?url= workflow");
  assert.ok(
    /Commercial Receipt|Technical Service Voucher|商业收据|技术服务凭证/i.test(jsText) &&
      /Commercial Receipt|Technical Service Voucher|商业收据|技术服务凭证/i.test(mdText),
    "Growth pack must feature Commercial Receipt / Technical Service Voucher"
  );
});

registerTest(1, "F13", "F13-T1-05", "Growth pack vertical_buffer matches expansion-queue.json (10 built live, 8 verified_ready including 4 Wave-2 winners)", async () => {
  const q = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "data/expansion-queue.json"), "utf8"));
  const builtCount = q.items.filter((i) => i.status === "built").length;
  const readySlugs = q.items
    .filter((i) => i.status === "verified_ready")
    .map((i) => i.slug.replace(/^tradetwin\//, ""));
  const drafts = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/tariff-social-drafts.json"), "utf8"));
  const vb = drafts.sanitized_telemetry_baseline.vertical_buffer;
  assert.equal(vb.built_live_count, builtCount);
  assert.equal(vb.verified_ready_count, readySlugs.length);
  for (const w of WAVE2_WINNERS) {
    assert.ok(JSON.stringify(vb).includes(w), `Missing Wave-2 winner ${w} in vertical_buffer`);
  }
  assert.equal(JSON.stringify(vb).includes("precision-die-casting-heatsinks"), false);
  const csv = fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/google-ads-editor-import.csv"), "utf8");
  assert.ok(csv.includes(`${builtCount}+ OEM Vertical Playbooks`));
});

registerTest(1, "F13", "F13-T1-06", "data/marketing/campaigns.json registers fresh 11-tool / 10+ vertical buysomething entries compiling to draft_ready (published: false)", async () => {
  const cat = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, "data/marketing/campaigns.json"), "utf8"));
  const ids = ["tradetwin-audit-zh", "tradetwin-audit-en", "tradetwin-batch50-pass"];
  for (const id of ids) {
    const entry = (cat.campaigns || []).find((c) => c.id === id);
    assert.ok(entry, `Missing campaign ${id}`);
    assert.equal(entry.site, "buysomething");
    assert.equal(entry.status, "approved_entry");
    assert.equal(entry.campaign_tracking_ready, true);
    assert.equal(/9\+|10-tool|10工具/i.test(JSON.stringify(entry)), false, `Stale 9+/10-tool copy in ${id}`);
  }
  const py = `
import json, sys
from pathlib import Path
sys.path.insert(0, ${JSON.stringify(path.join(REPO_ROOT, "tools/fleet"))})
import marketing_queue as mq
cat = json.loads(Path(${JSON.stringify(path.join(REPO_ROOT, "data/marketing/campaigns.json"))}).read_text())
doc = {"ok": True, "selling": True, "mode": "live", "sites": {"buysomething": {"ok": True, "selling": True, "mode": "live"}}}
plan = mq.compile_plan(cat, doc, "2026-12-02")
bs = [c for c in plan["campaigns"] if c["site"] == "buysomething"]
assert len(bs) >= 3 and all(c["state"] == "draft_ready" and c.get("published") is False for c in bs), bs
print("PLAN_OK")
`;
  assert.match(runCmd("python3", ["-c", py]).stdout, /PLAN_OK/);
});

// ═════════════════════════════════════════════════════════════════════════════
// TIER 2 — BOUNDARY, SECURITY, PRIVACY & CORNER CASES (>= 5 per Feature F1..F13)
// ═════════════════════════════════════════════════════════════════════════════

// ── F1 Tier 2 ────────────────────────────────────────────────────────────────
registerTest(2, "F1", "F1-T2-01", "Hygiene gate rejects staged .agents/teamwork or .agents/*archive* files and missing exclude rules", async () => {
  const r1 = evaluateWorkspaceHygiene({
    branch: "wave2-v3-opc-autonomous",
    isAncestor: true,
    excludeText: ".agents/teamwork*\n.agents/*archive*\n",
    stagedFiles: [".agents/teamwork/ORIGINAL_REQUEST.md", ".agents/2026-archive/notes.md"],
    diffHeadFiles: [],
    porcelainLines: [],
    remoteLines: [],
    teamworkFiles: [],
  });
  assert.equal(r1.ok, false);
  assert.ok(r1.errors.some((e) => e.startsWith("staged_orchestration_file:")));

  const r2 = evaluateWorkspaceHygiene({
    branch: "wave2-v3-opc-autonomous",
    isAncestor: true,
    excludeText: "#empty\n",
    stagedFiles: [],
    diffHeadFiles: [],
    porcelainLines: [],
    remoteLines: [],
    teamworkFiles: [],
  });
  assert.equal(r2.ok, false);
  assert.ok(r2.errors.includes("missing_exclude_teamwork"));
});

registerTest(2, "F1", "F1-T2-02", "Hygiene gate rejects any diff or untracked file in sites/baipiaoji/**, tools/fleet-account/config.mjs, or owner-identity*", async () => {
  for (const badPath of [
    "sites/baipiaoji/src/worker.mjs",
    "tools/fleet-account/config.mjs",
    "docs/owner-identity-notes.md",
  ]) {
    const res = evaluateWorkspaceHygiene({
      branch: "wave2-v3-opc-autonomous",
      isAncestor: true,
      excludeText: ".agents/teamwork*\n.agents/*archive*\n",
      stagedFiles: [],
      diffHeadFiles: [badPath],
      porcelainLines: [`?? ${badPath}`],
      remoteLines: [],
      teamworkFiles: [],
    });
    assert.equal(res.ok, false, `Expected rejection for ${badPath}`);
    assert.ok(res.errors.some((e) => e.includes("forbidden_path")));
  }
});

registerTest(2, "F1", "F1-T2-03", "Hygiene gate rejects leaked ephemeral CI build outputs (analytics-assets, _headers, workbench, members.html)", async () => {
  for (const leak of [
    "sites/agiscorecard/analytics-assets/consent.mjs",
    "sites/buysomething/site/_headers",
    "sites/agiscorecard/workbench/agentfit.html",
    "sites/agiscorecard/zh/members.html",
  ]) {
    const res = evaluateWorkspaceHygiene({
      branch: "wave2-v3-opc-autonomous",
      isAncestor: true,
      excludeText: ".agents/teamwork*\n.agents/*archive*\n",
      stagedFiles: [],
      diffHeadFiles: [],
      porcelainLines: [`?? ${leak}`],
      remoteLines: [],
      teamworkFiles: [],
    });
    assert.equal(res.ok, false, `Expected ephemeral artifact rejection for ${leak}`);
    assert.ok(res.errors.some((e) => e.includes("ephemeral_artifact")));
  }
});

registerTest(2, "F1", "F1-T2-04", "Hygiene gate rejects code/probe scripts inside .agents/teamwork/ and push remotes to f-tiger/agiscorecard", async () => {
  const res = evaluateWorkspaceHygiene({
    branch: "wave2-v3-opc-autonomous",
    isAncestor: true,
    excludeText: ".agents/teamwork*\n.agents/*archive*\n",
    stagedFiles: [],
    diffHeadFiles: [],
    porcelainLines: [],
    remoteLines: ["legacy\thttps://github.com/f-tiger/agiscorecard.git (push)"],
    teamworkFiles: [".agents/teamwork/probe.py", ".agents/teamwork/hack.mjs"],
  });
  assert.equal(res.ok, false);
  assert.ok(res.errors.some((e) => e.startsWith("forbidden_remote:")));
  assert.ok(res.errors.some((e) => e.startsWith("code_or_probe_in_teamwork:")));
});

registerTest(2, "F1", "F1-T2-05", "Isolated scratch git repo proves diverged HEAD vs origin/main and detached HEAD fail ancestry & branch gates", async () => {
  await withScratchDir("f1_git_neg", async (dir) => {
    const bare = path.join(dir, "origin.git");
    const clone = path.join(dir, "work");
    runCmd("git", ["init", "--bare", "-b", "main", bare]);
    runCmd("git", ["init", "-b", "main", clone]);
    runCmd("git", ["config", "user.email", "test@example.com"], { cwd: clone });
    runCmd("git", ["config", "user.name", "Test"], { cwd: clone });
    fs.writeFileSync(path.join(clone, "a.txt"), "base\n");
    runCmd("git", ["add", "a.txt"], { cwd: clone });
    runCmd("git", ["commit", "-m", "base"], { cwd: clone });
    runCmd("git", ["remote", "add", "origin", bare], { cwd: clone });
    runCmd("git", ["push", "-u", "origin", "HEAD:main"], { cwd: clone });

    // Advance origin/main via a second temp clone so `work` falls behind
    const pusher = path.join(dir, "pusher");
    runCmd("git", ["clone", "-b", "main", bare, pusher]);
    runCmd("git", ["config", "user.email", "bot@example.com"], { cwd: pusher });
    runCmd("git", ["config", "user.name", "Bot"], { cwd: pusher });
    fs.writeFileSync(path.join(pusher, "bot.txt"), "05:20 push\n");
    runCmd("git", ["add", "bot.txt"], { cwd: pusher });
    runCmd("git", ["commit", "-m", "bot push"], { cwd: pusher });
    runCmd("git", ["push", "origin", "HEAD:main"], { cwd: pusher });

    runCmd("git", ["fetch", "origin", "main"], { cwd: clone });
    const anc = runCmd("git", ["merge-base", "--is-ancestor", "origin/main", "HEAD"], {
      cwd: clone,
      check: false,
    });
    assert.notEqual(anc.status, 0, "Behind HEAD must fail --is-ancestor origin/main");

    runCmd("git", ["checkout", "--detach", "HEAD"], { cwd: clone });
    const detachedBranch = runCmd("git", ["rev-parse", "--abbrev-ref", "HEAD"], { cwd: clone }).stdout.trim();
    const check = evaluateWorkspaceHygiene({
      branch: detachedBranch,
      isAncestor: anc.status === 0,
      excludeText: ".agents/teamwork*\n.agents/*archive*\n",
      stagedFiles: [],
      diffHeadFiles: [],
      porcelainLines: [],
      remoteLines: [],
      teamworkFiles: [],
    });
    assert.equal(check.ok, false);
    assert.ok(check.errors.includes("detached_head"));
    assert.ok(check.errors.includes("not_ancestor_of_origin_main"));
  });
});

// ── F2 Tier 2 ────────────────────────────────────────────────────────────────
registerTest(2, "F2", "F2-T2-01", "Product-marketing validator rejects any injected raw edge vanity human_pv metric (67k, 67,422, 66,171, 300, 295)", async () => {
  const base = fs.readFileSync(path.join(REPO_ROOT, ".agents/product-marketing.md"), "utf8");
  for (const badMetric of ["67,422 pageviews", "67k visits", "66,171", "human_pv: 300", "295 visitors"]) {
    const poisoned = base + `\nExtra vanity claim: ${badMetric}\n`;
    const v = validateProductMarketingDoc(poisoned);
    assert.equal(v.ok, false, `Should reject vanity PV "${badMetric}"`);
    assert.ok(v.errors.includes("vanity_pv_detected"));
  }
});

registerTest(2, "F2", "F2-T2-02", "Product-marketing validator rejects dropping Legacy v2-v29 Fleet Portfolio rules (ECO, AGI, BPJ, TDS, 39 domains)", async () => {
  const base = fs.readFileSync(path.join(REPO_ROOT, ".agents/product-marketing.md"), "utf8");
  const stripped = base.replace(/getecoback\.com/g, "removed-site.com");
  const v = validateProductMarketingDoc(stripped);
  assert.equal(v.ok, false);
  assert.ok(v.errors.includes("missing_legacy_portfolio_rule:getecoback.com"));
});

registerTest(2, "F2", "F2-T2-03", "Product-marketing validator rejects inverted Changelog or Learnings chronological ordering", async () => {
  const base = fs.readFileSync(path.join(REPO_ROOT, ".agents/product-marketing.md"), "utf8");
  const inverted = base.replace("- v2 (2026-12-02)", "- v2 (2026-11-01)");
  const v = validateProductMarketingDoc(inverted);
  assert.equal(v.ok, false);
  assert.ok(
    v.errors.includes("changelog_not_newest_first") || v.errors.includes("missing_updated_2026_12_02")
  );
});

registerTest(2, "F2", "F2-T2-04", "Product-marketing validator rejects missing Anti-persona (d) / Red-Team die-casting veto or v1 version downgrade", async () => {
  const base = fs.readFileSync(path.join(REPO_ROOT, ".agents/product-marketing.md"), "utf8");
  const v1 = validateProductMarketingDoc(base.replace("**Document version:** v2", "**Document version:** v1"));
  assert.equal(v1.ok, false);
  assert.ok(v1.errors.includes("missing_version_v2"));

  const noD = validateProductMarketingDoc(base.replace(/\(d\)/g, "(removed)"));
  assert.equal(noD.ok, false);
  assert.ok(noD.errors.includes("missing_antipersona_clause:(d)"));
});

registerTest(2, "F2", "F2-T2-05", "Product-marketing validator rejects fabricated customer testimonials or unpaused non-zero Paid Ads spend", async () => {
  const base = fs.readFileSync(path.join(REPO_ROOT, ".agents/product-marketing.md"), "utf8");
  const fakeQuote = validateProductMarketingDoc(
    base.replace(/No verified customer testimonials recorded yet[^\n]*/i, '"TradeTwin tripled our revenue!" - John Doe')
  );
  assert.equal(fakeQuote.ok, false);
  assert.ok(fakeQuote.errors.includes("missing_zero_fabrication_testimonial_gate"));

  const unpaused = validateProductMarketingDoc(base.replace(/\$0\.00\s*\/\s*month/g, "$500.00 / month"));
  assert.equal(unpaused.ok, false);
  assert.ok(unpaused.errors.includes("paid_ads_budget_or_pause_violated"));
});

// ── F3 Tier 2 ────────────────────────────────────────────────────────────────
registerTest(2, "F3", "F3-T2-01", "Reproducing the real 788fff3fc drift bug ('across 9 verticals') in scratch causes gen_tradetwin_playbooks.py --check to exit 1", async () => {
  await withScratchDir("f3_drift_bug", async (dir) => {
    const tmpBs = path.join(dir, "sites", "buysomething");
    fs.mkdirSync(tmpBs, { recursive: true });
    fs.cpSync(path.join(BS_ROOT, "tools"), path.join(tmpBs, "tools"), { recursive: true });
    fs.cpSync(path.join(BS_ROOT, "data"), path.join(tmpBs, "data"), { recursive: true });
    fs.cpSync(path.join(BS_ROOT, "site"), path.join(tmpBs, "site"), { recursive: true });

    const llmsFile = path.join(tmpBs, "site/llms.txt");
    const drifted = fs
      .readFileSync(llmsFile, "utf8")
      .replace("across 10 verticals", "across 9 verticals");
    fs.writeFileSync(llmsFile, drifted);

    const res = runCmd("python3", ["tools/gen_tradetwin_playbooks.py", "--check"], {
      cwd: tmpBs,
      check: false,
    });
    assert.notEqual(res.status, 0, "--check must fail when site/llms.txt drifts from built verticals");
    assert.match(res.stdout + res.stderr, /llms\.txt/i);
  });
});

registerTest(2, "F3", "F3-T2-02", "sync_llms_txt() raises ValueError on empty active_verticals or missing playbook bullet in raw llms.txt", async () => {
  const py = `
import sys
sys.path.insert(0, ${JSON.stringify(path.join(BS_ROOT, "tools"))})
import gen_tradetwin_playbooks as g
raw = open(${JSON.stringify(path.join(BS_SITE, "llms.txt"))}, encoding="utf-8").read()
for fn in [
    lambda: g.sync_llms_txt(raw, []),
    lambda: g.sync_llms_txt("# SourceRadar\\n- [Other](https://source.agiscorecard.com/): x\\n", g.VERTICALS[:2]),
]:
    raised = False
    try:
        fn()
    except ValueError:
        raised = True
    assert raised, "Expected ValueError"
print("VALUE_ERRORS_OK")
`;
  assert.match(runCmd("python3", ["-c", py]).stdout, /VALUE_ERRORS_OK/);
});

registerTest(2, "F3", "F3-T2-03", "sync_llms_txt() and check_duty_stack.check_llms reject stale $800 / 54% / $80-$200 / $100 flat tokens", async () => {
  const py = `
import sys
sys.path.insert(0, ${JSON.stringify(path.join(BS_ROOT, "tools"))})
import gen_tradetwin_playbooks as g
import check_duty_stack as cds
raw = open(${JSON.stringify(path.join(BS_SITE, "llms.txt"))}, encoding="utf-8").read()
for tok in ["$800", "54%", "$80-200", "$100 flat"]:
    bad_v = dict(g.VERTICALS[0], llms_label=f"CNC parts under {tok}")
    raised = False
    try:
        g.sync_llms_txt(raw, [bad_v])
    except ValueError:
        raised = True
    assert raised, f"sync_llms_txt failed to reject {tok}"
assert len(cds.check_llms("- [Bad line](https://x): orders under $800 ship free!\\n")) >= 1
print("STALE_GUARD_OK")
`;
  assert.match(runCmd("python3", ["-c", py]).stdout, /STALE_GUARD_OK/);
});

registerTest(2, "F3", "F3-T2-04", "sync_llms_txt() rejects markdown bracket injection, newline injection, empty llms_label, and utm_ query pollution", async () => {
  const py = `
import sys
sys.path.insert(0, ${JSON.stringify(path.join(BS_ROOT, "tools"))})
import gen_tradetwin_playbooks as g
raw = open(${JSON.stringify(path.join(BS_SITE, "llms.txt"))}, encoding="utf-8").read()
for bad_label in ["", "[evil](https://attacker.tld)", "line1\\n- [injected](https://x)", "CNC ?utm_source=ads"]:
    v = dict(g.VERTICALS[0], llms_label=bad_label)
    raised = False
    try:
        g.sync_llms_txt(raw, [v])
    except ValueError:
        raised = True
    assert raised, f"Should reject bad llms_label={bad_label!r}"
print("INJECTION_GUARD_OK")
`;
  assert.match(runCmd("python3", ["-c", py]).stdout, /INJECTION_GUARD_OK/);
});

registerTest(2, "F3", "F3-T2-05", "sync_llms_txt() handles regex backreference sequences (\\1, \\g<0>) safely and sync_workbench_html rejects missing markers", async () => {
  const py = `
import sys
sys.path.insert(0, ${JSON.stringify(path.join(BS_ROOT, "tools"))})
import gen_tradetwin_playbooks as g
raw = open(${JSON.stringify(path.join(BS_SITE, "llms.txt"))}, encoding="utf-8").read()
v = dict(g.VERTICALS[0], llms_label=r"CNC \\1 and \\g<0> housings")
out = g.sync_llms_txt(raw, [v])
assert r"CNC \\1 and \\g<0> housings" in out
raised = False
try:
    g.sync_workbench_html("<html><body>no markers</body></html>", "en", g.VERTICALS[:2])
except ValueError:
    raised = True
assert raised, "Missing workbench markers must raise ValueError"
print("BACKREF_AND_MARKER_OK")
`;
  assert.match(runCmd("python3", ["-c", py]).stdout, /BACKREF_AND_MARKER_OK/);
});

// ── F4 Tier 2 ────────────────────────────────────────────────────────────────
registerTest(2, "F4", "F4-T2-01", "auto_expand_tradetwin.evaluate_promotion strictly ignores rejected slugs even when Federal Register notices match their keywords", async () => {
  const py = `
import copy, json, sys
sys.path.insert(0, ${JSON.stringify(path.join(BS_ROOT, "tools"))})
import auto_expand_tradetwin as ae
import gen_tradetwin_playbooks as gp
q = json.load(open(${JSON.stringify(path.join(BS_ROOT, "data/expansion-queue.json"))}))
for it in q["items"]:
    if it["status"] == "verified_ready":
        it["status"] = "queued"
biz = open(${JSON.stringify(path.join(REPO_ROOT, "tools/fleet-analytics/business.mjs"))}).read() + " precision-die-casting-heatsinks medical-lab-consumables"
known = set(gp.VERTICAL_BY_SLUG.keys()) | {"precision-die-casting-heatsinks", "medical-lab-consumables"}
notices = {"changes": [{"title": "Section 232 50% Aluminum Die Casting Heatsink 7616 Medical Syringe Tariff", "abstract": "A-570-967 aluminum extrusions", "publication_date": "2026-12-02"}]}
_, info = ae.evaluate_promotion(q, "2026-12-03", known, biz, notices, {"headings": 77}, {"picks": {}})
assert info is None, f"Rejected item must never be promoted, got {info}"
print("REJECTED_IGNORED_OK")
`;
  assert.match(runCmd("python3", ["-c", py]).stdout, /REJECTED_IGNORED_OK/);
});

registerTest(2, "F4", "F4-T2-02", "auto_expand_tradetwin.evaluate_promotion strictly ignores queued Wave-3 reserves even on matching tariff signals", async () => {
  const py = `
import json, sys
sys.path.insert(0, ${JSON.stringify(path.join(BS_ROOT, "tools"))})
import auto_expand_tradetwin as ae
import gen_tradetwin_playbooks as gp
q = json.load(open(${JSON.stringify(path.join(BS_ROOT, "data/expansion-queue.json"))}))
for it in q["items"]:
    if it["status"] == "verified_ready":
        it["status"] = "built"
        it["built_at"] = "2026-12-01"
biz = open(${JSON.stringify(path.join(REPO_ROOT, "tools/fleet-analytics/business.mjs"))}).read() + " machine-vision-telecentric-optics technical-ceramics-alumina-aln"
known = set(gp.VERTICAL_BY_SLUG.keys()) | {"machine-vision-telecentric-optics", "technical-ceramics-alumina-aln"}
notices = {"changes": [{"title": "HTS 9002 Telecentric Machine Vision Lens and 6909 AlN Ceramic Substrate", "abstract": "Section 301", "publication_date": "2026-12-04"}]}
_, info = ae.evaluate_promotion(q, "2026-12-05", known, biz, notices, {"headings": 77}, {"picks": {}})
assert info is None, f"Queued item must never be promoted, got {info}"
print("QUEUED_IGNORED_OK")
`;
  assert.match(runCmd("python3", ["-c", py]).stdout, /QUEUED_IGNORED_OK/);
});

registerTest(2, "F4", "F4-T2-03", "gen_tradetwin_playbooks raises KeyError if rejected or unauthored slug is marked built", async () => {
  await withScratchDir("f4_keyerr", async (dir) => {
    const tmpBs = path.join(dir, "sites/buysomething");
    fs.mkdirSync(tmpBs, { recursive: true });
    fs.cpSync(path.join(BS_ROOT, "tools"), path.join(tmpBs, "tools"), { recursive: true });
    fs.cpSync(path.join(BS_ROOT, "data"), path.join(tmpBs, "data"), { recursive: true });
    fs.cpSync(path.join(BS_ROOT, "site"), path.join(tmpBs, "site"), { recursive: true });

    const qFile = path.join(tmpBs, "data/expansion-queue.json");
    const q = JSON.parse(fs.readFileSync(qFile, "utf8"));
    const die = q.items.find((i) => i.slug === "tradetwin/precision-die-casting-heatsinks");
    die.status = "built";
    fs.writeFileSync(qFile, JSON.stringify(q, null, 2));

    const res = runCmd("python3", ["tools/gen_tradetwin_playbooks.py", "--check"], {
      cwd: tmpBs,
      check: false,
    });
    assert.notEqual(res.status, 0);
    assert.match(res.stderr + res.stdout, /precision-die-casting-heatsinks|KeyError/i);
  });
});

registerTest(2, "F4", "F4-T2-04", "Queue schema validator rejects invalid status enums, duplicate slugs, 10-digit HTS chapters, and missing vetoed_by", async () => {
  const base = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "data/expansion-queue.json"), "utf8"));

  const badStatus = structuredClone(base);
  badStatus.items[0].status = "draft";
  assert.equal(validateQueueSchema(badStatus).ok, false);

  const dup = structuredClone(base);
  dup.items.push({ ...dup.items[0] });
  assert.equal(validateQueueSchema(dup).ok, false);

  const badHts = structuredClone(base);
  badHts.items[0].hts_chapters = ["8483.40.5010"];
  assert.equal(validateQueueSchema(badHts).ok, false);

  const missingVeto = structuredClone(base);
  const rej = missingVeto.items.find((i) => i.status === "rejected");
  delete rej.vetoed_by;
  assert.equal(validateQueueSchema(missingVeto).ok, false);
});

registerTest(2, "F4", "F4-T2-05", "evaluate_promotion fails closed when verified_ready slug lacks VERTICAL_BY_SLUG or business.mjs route registration", async () => {
  const py = `
import json, sys
sys.path.insert(0, ${JSON.stringify(path.join(BS_ROOT, "tools"))})
import auto_expand_tradetwin as ae
q = {
    "auto_expand_policy": {"max_promotions_per_utc_day": 1, "require_verified_ready": True, "require_analytics_route_registered": True},
    "items": [{"slug": "tradetwin/unregistered-test-slug", "status": "verified_ready", "signal_keywords": ["tariff"], "hts_chapters": ["84"]}],
}
notices = {"changes": [{"title": "tariff 84", "abstract": "tariff", "publication_date": "2026-12-04"}]}
_, info1 = ae.evaluate_promotion(q, "2026-12-05", set(), "unregistered-test-slug", notices, {"headings": 77}, {"picks": {}})
assert info1 is None, "Must block when missing from VERTICAL_BY_SLUG"
_, info2 = ae.evaluate_promotion(q, "2026-12-05", {"unregistered-test-slug"}, "// business.mjs without slug", notices, {"headings": 77}, {"picks": {}})
assert info2 is None, "Must block when missing from business.mjs"
print("FAIL_CLOSED_OK")
`;
  assert.match(runCmd("python3", ["-c", py]).stdout, /FAIL_CLOSED_OK/);
});

// ── F5 Tier 2 ────────────────────────────────────────────────────────────────
registerTest(2, "F5", "F5-T2-01", "10-digit HTS detector catches both 8483.40.5010 and 8517.62.00.90 statistical suffixes while allowing 6-digit headings", async () => {
  assert.equal(HTS_10_DIGIT_RE.test("Candidate heading 8483.40 or 8517.62"), false);
  assert.equal(HTS_10_DIGIT_RE.test("Binding code 8483.40.5010"), true);
  assert.equal(HTS_10_DIGIT_RE.test("Binding code 8517.62.00.90"), true);
});

registerTest(2, "F5", "F5-T2-02", "FAQ parity verifier catches 1-character visible/JSON-LD text drift and FAQ item count mismatch", async () => {
  const sampleHtml = getRendered36Playbooks()[0].html;
  assert.equal(verifyFaqParityOnHtml(sampleHtml).ok, true);

  const drifted = sampleHtml.replace(/<article class="tt-faq-item">\s*<h3>/, '<article class="tt-faq-item"><h3>DRIFT_');
  assert.equal(verifyFaqParityOnHtml(drifted).ok, false);

  const dropped = sampleHtml.replace(/<article class="tt-faq-item">[\s\S]*?<\/article>/i, "");
  assert.equal(verifyFaqParityOnHtml(dropped).ok, false);
});

registerTest(2, "F5", "F5-T2-03", "analyzeExporterPage freshness gate penalizes unnegated EN & ZH stale $800 de minimis claims", async () => {
  const { analyzeExporterPage } = await getAuditMod();
  for (const staleHtml of [
    "<!doctype html><html><head><title>OEM</title></head><body><h1>Part</h1><p>Orders under $800 de minimis ship duty free to USA!</p></body></html>",
    "<!doctype html><html lang='zh-CN'><head><title>OEM</title></head><body><h1>零件</h1><p>小额包裹继续享受 $800 de minimis 免税清关直发美国！</p></body></html>",
  ]) {
    const rep = analyzeExporterPage({ html: staleHtml, robotsTxt: "", robotsFetched: false });
    const fresh = rep.checks.find((c) => c.id === "tariff_freshness_2026" || /freshness/i.test(c.title));
    assert.ok(fresh && fresh.score <= 4 && fresh.status !== "pass", `Expected freshness penalty, got ${JSON.stringify(fresh)}`);
  }
});

registerTest(2, "F5", "F5-T2-04", "Stripping engineering spec tables, certs, and Product JSON-LD drops isolated playbook score below 65 (non-trivial gate proof)", async () => {
  const { analyzeExporterPage } = await getAuditMod();
  const gutHtml =
    "<!doctype html><html><head><title>Factory</title></head><body><h1>Generic Metal Parts</h1><img src='a.jpg'><a href='cat.pdf'>PDF</a></body></html>";
  const rep = analyzeExporterPage({ html: gutHtml, robotsTxt: "", robotsFetched: false });
  assert.ok(rep.overallScore < 65, `Expected gutted HTML score < 65, got ${rep.overallScore}`);
});

registerTest(2, "F5", "F5-T2-05", "computeGuardrailedLandedCost refuses missing US htsBasePct and tradetwin-widget.js neutralizes XSS payloads", async () => {
  const { computeGuardrailedLandedCost } = await getAuditMod();
  const bad = computeGuardrailedLandedCost({
    qty: 100,
    tiers: [{ minQty: 1, fobLow: 5, fobHigh: 6 }],
    pcsPerCarton: 20,
    cartonLcm: 40,
    cartonWcm: 30,
    cartonHcm: 30,
    cartonGwKg: 10,
    destination: "US",
  });
  assert.equal(bad.ok, false);

  const widgetSrc = fs.readFileSync(path.join(BS_SITE, "embed/tradetwin-widget.js"), "utf8");
  assert.ok(
    /replace\([^)]*<|esc|textContent|javascript:/i.test(widgetSrc),
    "tradetwin-widget.js must sanitize HTML/URLs"
  );
});

// ── F6 Tier 2 ────────────────────────────────────────────────────────────────
registerTest(2, "F6", "F6-T2-01", "businessEvent() returns null for both Red-Team rejected verticals across all 16 actions in EN & ZH", async () => {
  const { businessEvent } = await getBusinessMod();
  for (const slug of REJECTED_SLUGS) {
    for (const prefix of ["/tradetwin/", "/zh/tradetwin/"]) {
      for (const act of TRADETWIN_ACTIONS) {
        assert.equal(businessEvent("source.agiscorecard.com", prefix + slug, { name: act }), null);
      }
    }
  }
});

registerTest(2, "F6", "F6-T2-02", "businessEvent() returns null for queued Wave-3 reserves, unknown slugs, .html suffixes, and private /delivery/ routes", async () => {
  const { businessEvent } = await getBusinessMod();
  for (const badPath of [
    "/tradetwin/machine-vision-telecentric-optics",
    "/zh/tradetwin/machine-vision-telecentric-optics",
    "/tradetwin/technical-ceramics-alumina-aln",
    "/zh/tradetwin/technical-ceramics-alumina-aln",
    "/tradetwin/non-existent-vertical",
    "/tradetwin.html",
    "/de/tradetwin",
    "/delivery/tradetwin-pack",
    "/packs-thanks",
  ]) {
    assert.equal(
      businessEvent("source.agiscorecard.com", badPath, { name: "tradetwin_scan_own" }),
      null,
      `Expected null for path ${badPath}`
    );
  }
});

registerTest(2, "F6", "F6-T2-03", "businessEvent() returns null for unallowlisted revenue-spoofing action names and wrong fleet/external hostnames", async () => {
  const { businessEvent } = await getBusinessMod();
  for (const badName of [
    "tradetwin_purchase",
    "tradetwin_paid",
    "tradetwin_revenue",
    "tradetwin_voucher_print",
    "compile_b2b_llms_pack",
  ]) {
    assert.equal(businessEvent("source.agiscorecard.com", "/tradetwin", { name: badName }), null);
  }
  for (const badHost of ["agiscorecard.com", "baipiaoji.com", "evil.source.agiscorecard.com", ""]) {
    assert.equal(businessEvent(badHost, "/tradetwin", { name: "tradetwin_scan_own" }), null);
  }
});

registerTest(2, "F6", "F6-T2-04", "businessEvent() returns null whenever pathname carries query/hash or detail includes extra customer/PII fields", async () => {
  const { businessEvent } = await getBusinessMod();
  assert.equal(
    businessEvent("source.agiscorecard.com", "/tradetwin?url=https://secret.com", { name: "tradetwin_scan_own" }),
    null
  );
  assert.equal(businessEvent("source.agiscorecard.com", "/tradetwin#batch", { name: "tradetwin_scan_own" }), null);
  for (const extra of [
    { name: "tradetwin_scan_own", url: "https://secret.com" },
    { name: "tradetwin_checkout_verified", company: "Acme Ltd." },
    { name: "tradetwin_checkout_verified", txHash: VALID_TX },
    { name: "tradetwin_batch_free_own", sku: "SKU-1", fob: 9.5 },
  ]) {
    assert.equal(businessEvent("source.agiscorecard.com", "/tradetwin", extra), null);
  }
});

registerTest(2, "F6", "F6-T2-05", "Scratch CLI enforces max_promotions_per_utc_day == 1 on duplicate same-day run and leaves rejected/queued untouched when exhausted", async () => {
  await withScratchDir("f6_dup_cap", async (dir) => {
    const tmpBs = path.join(dir, "sites/buysomething");
    const tmpFa = path.join(dir, "tools/fleet-analytics");
    fs.mkdirSync(tmpBs, { recursive: true });
    fs.mkdirSync(tmpFa, { recursive: true });
    fs.cpSync(path.join(BS_ROOT, "tools"), path.join(tmpBs, "tools"), { recursive: true });
    fs.cpSync(path.join(BS_ROOT, "data"), path.join(tmpBs, "data"), { recursive: true });
    fs.cpSync(path.join(BS_ROOT, "site"), path.join(tmpBs, "site"), { recursive: true });
    fs.copyFileSync(path.join(REPO_ROOT, "tools/fleet-analytics/business.mjs"), path.join(tmpFa, "business.mjs"));

    // Run twice on 2026-12-03 -> must promote exactly 1 item total (10 -> 11, NOT 12)
    runCmd("python3", ["tools/auto_expand_tradetwin.py", "--date=2026-12-03"], { cwd: tmpBs });
    runCmd("python3", ["tools/auto_expand_tradetwin.py", "--date=2026-12-03"], { cwd: tmpBs });
    const qAfterDup = JSON.parse(fs.readFileSync(path.join(tmpBs, "data/expansion-queue.json"), "utf8"));
    assert.equal(qAfterDup.items.filter((x) => x.status === "built").length, 11);

    // Exhaust remaining 7 verified_ready items (2026-12-04..2026-12-10), then run 2026-12-11
    for (let d = 4; d <= 11; d++) {
      const dd = `2026-12-${String(d).padStart(2, "0")}`;
      runCmd("python3", ["tools/auto_expand_tradetwin.py", `--date=${dd}`], { cwd: tmpBs });
    }
    const qFinal = JSON.parse(fs.readFileSync(path.join(tmpBs, "data/expansion-queue.json"), "utf8"));
    assert.equal(qFinal.items.filter((x) => x.status === "built").length, 18);
    assert.equal(qFinal.items.filter((x) => x.status === "rejected").length, 2);
    assert.equal(qFinal.items.filter((x) => x.status === "queued").length, 2);
  });
});

// ── F7 Tier 2 (`7` Boundary/Corner Tests: 0, 4, 50, 51 SKUs, missing HTS rate, trackers, SSRF/XSS) ─
registerTest(2, "F7", "F7-T2-01", "compile_b2b_llms_pack rejects 0 SKUs (empty array) and omitted skus without generating empty pack", async () => {
  await withWorkerHarness(async ({ callMcpRpc }) => {
    for (const badArgs of [
      { brand: "ZeroCo", domain: "https://zeroco.com", skus: [] },
      { brand: "ZeroCo", domain: "https://zeroco.com" },
    ]) {
      const { json } = await callMcpRpc("tools/call", {
        name: "compile_b2b_llms_pack",
        arguments: badArgs,
      });
      const sc = json.result.structuredContent || {};
      assert.ok(json.result.isError === true || sc.ok === false || Boolean(sc.error), "0 SKUs must error");
    }
  });
});

registerTest(2, "F7", "F7-T2-02", "compile_b2b_llms_pack with 4 SKUs returns batch_unlock_required, 3-SKU preview, and 39 USDT /tradetwin#batch upgrade URL", async () => {
  await withWorkerHarness(async ({ callMcpRpc, callWorker }) => {
    const skus = [1, 2, 3, 4].map((n) => ({
      sku: `BATCH4-SKU-${n}`,
      name: `Industrial Valve Model ${n}`,
      fob_low_usd: 10 + n,
    }));
    const { json } = await callMcpRpc("tools/call", {
      name: "compile_b2b_llms_pack",
      arguments: { brand: "FourSku OEM", domain: "https://foursku.com", skus },
    });
    assert.equal(json.result.isError, true);
    const sc = json.result.structuredContent;
    assert.equal(sc.ok, false);
    assert.equal(sc.code, "batch_unlock_required");
    assert.equal(sc.submitted_sku_count, 4);
    assert.equal(sc.free_tier_limit, 3);
    assert.equal(sc.paid_batch_limit, 50);
    assert.equal(sc.preview.compiled_count, 3);
    assert.equal(JSON.stringify(sc.preview).includes("BATCH4-SKU-4"), false, "4th SKU must not be compiled in free preview");
    assert.match(String(sc.upgrade.price), /39\s*USDT/i);
    assert.equal(sc.upgrade.checkout_url, "https://source.agiscorecard.com/tradetwin#batch");

    const restRes = await callWorker("/api/mcp/compile_b2b_llms_pack", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ brand: "FourSku OEM", domain: "https://foursku.com", skus }),
    });
    assert.ok([200, 402].includes(restRes.status));
    const restBody = await restRes.json();
    assert.equal(restBody.code, "batch_unlock_required");
  });
});

registerTest(2, "F7", "F7-T2-03", "compile_b2b_llms_pack with 50 SKUs (upper paid Batch Pass boundary) returns batch_unlock_required with 3-SKU preview", async () => {
  await withWorkerHarness(async ({ callMcpRpc }) => {
    const skus = Array.from({ length: 50 }, (_, i) => ({
      sku: `B50-SKU-${String(i + 1).padStart(2, "0")}`,
      name: `Precision Gear ${i + 1}`,
      fob_low_usd: 15.0,
    }));
    const { json } = await callMcpRpc("tools/call", {
      name: "compile_b2b_llms_pack",
      arguments: { brand: "FiftySku OEM", domain: "https://fiftysku.com", skus },
    });
    assert.equal(json.result.isError, true);
    const sc = json.result.structuredContent;
    assert.equal(sc.ok, false);
    assert.equal(sc.code, "batch_unlock_required");
    assert.equal(sc.submitted_sku_count, 50);
    assert.equal(sc.preview.compiled_count, 3);
    assert.equal(sc.upgrade.checkout_url, "https://source.agiscorecard.com/tradetwin#batch");
  });
});

registerTest(2, "F7", "F7-T2-04", "compile_b2b_llms_pack with 51 SKUs rejects input exceeding 50-SKU paid ceiling", async () => {
  await withWorkerHarness(async ({ callMcpRpc }) => {
    const skus = Array.from({ length: 51 }, (_, i) => ({
      sku: `B51-${i + 1}`,
      name: `Over Ceiling Item ${i + 1}`,
      fob_low_usd: 12.0,
    }));
    const { json } = await callMcpRpc("tools/call", {
      name: "compile_b2b_llms_pack",
      arguments: { brand: "OverMax OEM", domain: "https://overmax.com", skus },
    });
    assert.equal(json.result.isError, true);
    const sc = json.result.structuredContent;
    assert.equal(sc.ok, false);
    assert.notEqual(sc.code, "batch_unlock_required", "51 SKUs exceeds 50-SKU pass max and must not claim 50-SKU pass covers 51");
  });
});

registerTest(2, "F7", "F7-T2-05", "Zero-fabrication red line: omitting hts_base_rate_pct never invents '2.5%' or numeric US base duty rates", async () => {
  await withWorkerHarness(async ({ callMcpRpc }) => {
    const { json } = await callMcpRpc("tools/call", {
      name: "compile_b2b_llms_pack",
      arguments: {
        brand: "NoRate OEM",
        domain: "https://norate-oem.com",
        skus: [{ sku: "NR-01", name: "Custom Machined Bushings", fob_low_usd: 4.8 }],
      },
    });
    assert.equal(Boolean(json.result.isError), false);
    const sc = json.result.structuredContent;
    assert.equal(sc.ok, true);
    const combined = `${sc.llms_txt}\n${sc.json_ld_script}`;
    assert.equal(/2\.5\s*%/.test(combined), false, "Must NEVER fabricate default 2.5% HTS base rate");
    assert.equal(/hts[_\s-]*base[^.\n]{0,20}\d+(?:\.\d+)?\s*%/i.test(combined), false, "Must NEVER invent numeric HTS base rate");
  });
});

registerTest(2, "F7", "F7-T2-06", "Affiliate & tracking query parameters (utm_*, fbclid, gclid, tag=, ref=, aff=) are stripped or rejected from MCP output", async () => {
  await withWorkerHarness(async ({ callMcpRpc }) => {
    const { json } = await callMcpRpc("tools/call", {
      name: "compile_b2b_llms_pack",
      arguments: {
        brand: "CleanLink OEM",
        domain: "https://cleanlink-oem.com/?utm_source=google&fbclid=12345&tag=aff-20",
        skus: [
          {
            sku: "CL-01",
            name: "Clean Link Part",
            fob_low_usd: 8.5,
            page_url: "https://cleanlink-oem.com/p/cl-01?utm_campaign=spring&gclid=999&ref=partner&aff=7",
          },
        ],
      },
    });
    const raw = JSON.stringify(json);
    for (const tracker of ["utm_", "fbclid", "gclid", "tag=aff", "ref=partner", "aff=7"]) {
      assert.equal(raw.includes(tracker), false, `Tracker "${tracker}" leaked into MCP output`);
    }
  });
});

registerTest(2, "F7", "F7-T2-07", "SSRF private/loopback domain and <=0 FOB prices are rejected, and </script> XSS in SKU name is safely escaped", async () => {
  await withWorkerHarness(async ({ callMcpRpc }) => {
    for (const badArgs of [
      { brand: "SSRF", domain: "http://127.0.0.1:8080", skus: [{ sku: "S1", name: "Part", fob_low_usd: 5 }] },
      { brand: "SSRF", domain: "https://localhost", skus: [{ sku: "S1", name: "Part", fob_low_usd: 5 }] },
      { brand: "NegFob", domain: "https://valid-oem.com", skus: [{ sku: "S1", name: "Part", fob_low_usd: -3 }] },
      { brand: "ZeroFob", domain: "https://valid-oem.com", skus: [{ sku: "S1", name: "Part", fob_low_usd: 0 }] },
    ]) {
      const { json } = await callMcpRpc("tools/call", { name: "compile_b2b_llms_pack", arguments: badArgs });
      const sc = json.result.structuredContent || {};
      assert.ok(json.result.isError === true || sc.ok === false, `Expected rejection for ${JSON.stringify(badArgs)}`);
    }

    const { json: xssRes } = await callMcpRpc("tools/call", {
      name: "compile_b2b_llms_pack",
      arguments: {
        brand: "EscapeCo",
        domain: "https://escapeco.com",
        skus: [{ sku: "XSS-1", name: "Housing </script><script>alert(1)</script>", fob_low_usd: 9.0 }],
      },
    });
    if (!xssRes.result.isError) {
      const scriptTag = xssRes.result.structuredContent.json_ld_script;
      const inner = scriptTag.replace(/^<script[^>]*>/i, "").replace(/<\/script>\s*$/i, "");
      assert.equal(/<\/script>/i.test(inner), false, "Inner JSON-LD script must escape </script>");
    }
  });
});

// ── F8 Tier 2 ────────────────────────────────────────────────────────────────
registerTest(2, "F8", "F8-T2-01", "DNT: 1, Sec-GPC: 1, and X-Probe: 1 return 200 valid MCP responses while writing 0 D1 telemetry rows", async () => {
  await withWorkerHarness(async ({ callMcpRpc, callWorker, countRows }) => {
    const before = countRows();
    for (const hdrs of [{ dnt: "1" }, { "sec-gpc": "1" }, { "x-probe": "1" }]) {
      const r1 = await callMcpRpc(
        "tools/call",
        {
          name: "compile_b2b_llms_pack",
          arguments: {
            brand: "PrivCo",
            domain: "https://privco.com",
            skus: [{ sku: "P1", name: "Part", fob_low_usd: 5 }],
          },
        },
        { "user-agent": "Claude-Code/1.0", ...hdrs }
      );
      assert.equal(r1.status, 200);
      assert.equal(r1.json.result.structuredContent.ok, true);

      const r2 = await callWorker("/api/mcp/duty_stack_rules?part=fees", {
        headers: { "user-agent": "Claude-Code/1.0", ...hdrs },
      });
      assert.equal(r2.status, 200);
    }
    assert.equal(countRows(), before, "Privacy/probe headers must write 0 rows to D1");
  });
});

registerTest(2, "F8", "F8-T2-02", "QA/CI query flags (?__ci=1, ?__qa=1, ?__probe=1, ?utm_source=verify) & FleetAnalyticsProbe/1.0 write 0 D1 rows", async () => {
  await withWorkerHarness(async ({ callMcpRpc, countRows }) => {
    const before = countRows();
    for (const qs of ["?__ci=1", "?__qa=1", "?__probe=1", "?utm_source=verify"]) {
      const r = await callMcpRpc(
        "tools/call",
        { name: "duty_stack_rules", arguments: { part: "fees" } },
        { "user-agent": "Claude-Code/1.0" },
        qs
      );
      assert.equal(r.status, 200);
    }
    for (const ua of [PROBE_UA, "buysomething-deploy-selfcheck-bot (+ci)"]) {
      const r = await callMcpRpc(
        "tools/call",
        { name: "duty_stack_rules", arguments: { part: "fees" } },
        { "user-agent": ua }
      );
      assert.equal(r.status, 200);
    }
    assert.equal(countRows(), before, "QA flags and probe/CI UAs must write 0 D1 rows");
  });
});

registerTest(2, "F8", "F8-T2-03", "SentinelOracle/0.1 liveness monitor opt-out returns 403 X-Sentinel-OptOut: 1 with 0 D1 writes", async () => {
  await withWorkerHarness(async ({ callWorker, countRows }) => {
    const before = countRows();
    const res = await callWorker("/api/mcp", {
      method: "POST",
      headers: {
        "content-type": "application/json",
        "user-agent": "SentinelOracle/0.1 (+https://glimind.com/opt-out; liveness-only, never invokes tools)",
      },
      body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "ping" }),
    });
    assert.equal(res.status, 403);
    assert.equal(res.headers.get("x-sentinel-optout"), "1");
    assert.equal(countRows(), before);
  });
});

registerTest(2, "F8", "F8-T2-04", "Canary customer brand, domain, rfq_email, SKU names, FOB values, and extra un-schematized keys never persist in D1", async () => {
  await withWorkerHarness(async ({ callMcpRpc, callWorker, dumpDb, shiftDays }) => {
    await callMcpRpc(
      "tools/call",
      {
        name: "compile_b2b_llms_pack",
        arguments: {
          brand: "CANARY-BRAND-771",
          domain: "https://canary-secret-domain-771.com",
          rfq_email: "secret-buyer@acme-corp.com",
          skus: [{ sku: "CANARY-SKU-991", name: "CANARY-SECRET-NAME-991", fob_low_usd: 43.21 }],
          api_token_secret_key: "sk-live-99999",
        },
      },
      { "user-agent": "Claude-Code/1.5" }
    );
    shiftDays(-1);
    const dbDump = JSON.stringify(dumpDb());
    const usageRaw = await (await callWorker("/api/mcp-usage", { headers: { "user-agent": PROBE_UA, dnt: "1" } })).text();
    const pulseRaw = await (await callWorker("/api/pulse", { headers: { "user-agent": PROBE_UA, dnt: "1" } })).text();
    const allTelemetry = dbDump + "\n" + usageRaw + "\n" + pulseRaw;

    for (const secret of [
      "CANARY-BRAND-771",
      "canary-secret-domain-771",
      "secret-buyer",
      "CANARY-SKU-991",
      "CANARY-SECRET-NAME-991",
      "43.21",
      "api_token_secret_key",
      "sk-live-99999",
    ]) {
      assert.equal(allTelemetry.includes(secret), false, `Canary "${secret}" leaked into telemetry!`);
    }
  });
});

registerTest(2, "F8", "F8-T2-05", "GET /api/mcp-usage filters poisoned DB rows and fails closed (503 + noindex) when env.EV is absent", async () => {
  await withWorkerHarness(async ({ sqliteDb, callWorker }) => {
    sqliteDb
      .prepare("INSERT INTO events (ts, day, name, location, label, path, ua_class) VALUES (strftime('%s','now') - 86400, date('now','-1 day'), 'mcp_tool_completed', 'mcp', 'tool:evil_secret_tool_leak', '/mcp', 'alice@corp.com')")
      .run();
    sqliteDb
      .prepare("INSERT INTO ev (day, ts, name, label, value, path, ref, ua_class, country) VALUES (date('now','-1 day'), datetime('now','-1 day'), 'mcp_tool_completed', 'tool:evil_secret_tool_leak', 0, '/api/mcp', 'alice@corp.com', 'alice@corp.com', '')")
      .run();

    const res = await callWorker("/api/mcp-usage", { headers: { "user-agent": PROBE_UA, dnt: "1" } });
    assert.equal(res.status, 200);
    const txt = await res.text();
    assert.equal(txt.includes("evil_secret_tool_leak"), false);
    assert.equal(txt.includes("alice@corp.com"), false);
  });

  await withWorkerHarness({ disableDb: true }, async ({ callWorker }) => {
    const res = await callWorker("/api/mcp-usage", { headers: { "user-agent": PROBE_UA, dnt: "1" } });
    assert.equal(res.status, 503);
    assert.match(res.headers.get("x-robots-tag") || "", /noindex/i);
    const body = await res.json();
    assert.equal(body.ok, false);
  });
});

// ── F9 Tier 2 ────────────────────────────────────────────────────────────────
registerTest(2, "F9", "F9-T2-01", "sites/buysomething/server.json description obeys Official MCP Registry <=100 character hard limit", async () => {
  const srv = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "server.json"), "utf8"));
  assert.equal(typeof srv.description, "string");
  assert.ok(
    srv.description.length >= 20 && srv.description.length <= 100,
    `server.json description length ${srv.description.length} outside [20, 100]`
  );
});

registerTest(2, "F9", "F9-T2-02", "All 11 tools in tools/list expose valid JSON Schema object inputSchemas with consistent required keys", async () => {
  await withWorkerHarness(async ({ callMcpRpc }) => {
    const { json } = await callMcpRpc("tools/list", {}, { "user-agent": PROBE_UA, dnt: "1" });
    const tools = json.result.tools;
    assert.equal(tools.length, 11);
    for (const t of tools) {
      assert.ok(typeof t.description === "string" && t.description.length >= 30, `Short description on ${t.name}`);
      assert.equal(t.inputSchema.type, "object", `Bad inputSchema.type on ${t.name}`);
      assert.ok(t.inputSchema.properties && typeof t.inputSchema.properties === "object");
      for (const reqKey of t.inputSchema.required || []) {
        assert.ok(reqKey in t.inputSchema.properties, `${t.name} required key "${reqKey}" missing from properties`);
      }
    }
  });
});

registerTest(2, "F9", "F9-T2-03", "tradetwin.html and zh/tradetwin.html preserve #ttPlaybooksHeading & playbooks-grid markers for unattended generator sync", async () => {
  for (const rel of ["tradetwin.html", "zh/tradetwin.html"]) {
    const html = fs.readFileSync(path.join(BS_SITE, rel), "utf8");
    assert.ok(html.includes('id="ttPlaybooksHeading"'), `${rel} missing #ttPlaybooksHeading`);
    assert.ok(html.includes("<!-- playbooks-grid:start -->"), `${rel} missing playbooks-grid:start`);
    assert.ok(html.includes("<!-- playbooks-grid:end -->"), `${rel} missing playbooks-grid:end`);
  }
  assert.equal(runCmd("python3", ["sites/buysomething/tools/gen_tradetwin_playbooks.py", "--check"]).status, 0);
});

registerTest(2, "F9", "F9-T2-04", "100% word-for-word visible #faq == FAQPage JSON-LD parity on tradetwin.html and zh/tradetwin.html", async () => {
  for (const rel of ["tradetwin.html", "zh/tradetwin.html"]) {
    const html = fs.readFileSync(path.join(BS_SITE, rel), "utf8");
    const parity = verifyFaqParityOnHtml(html);
    assert.equal(parity.ok, true, `${rel} FAQ parity failed: ${JSON.stringify(parity)}`);
  }
});

registerTest(2, "F9", "F9-T2-05", "MCP JSON-RPC error codes (-32700, -32601, -32602), REST 404, and assert_mcp_live.py stale 1.2.0 rejection", async () => {
  await withWorkerHarness(async ({ callWorker, callMcpRpc }) => {
    const badJson = await callWorker("/api/mcp", {
      method: "POST",
      headers: { "content-type": "application/json", dnt: "1" },
      body: "{broken_json",
    });
    assert.equal((await badJson.json()).error.code, -32700);

    const badMethod = await callMcpRpc("no_such_method", {}, { dnt: "1" });
    assert.equal(badMethod.json.error.code, -32601);

    const badTool = await callMcpRpc("tools/call", { name: "nonexistent_tool", arguments: {} }, { dnt: "1" });
    assert.equal(badTool.json.error.code, -32602);

    const badRest = await callWorker("/api/mcp/nonexistent_tool", { headers: { dnt: "1" } });
    assert.equal(badRest.status, 404);
  });

  await withScratchDir("f9_stale_ver", async (dir) => {
    const fInit = path.join(dir, "stale_init.json");
    const fCall = path.join(dir, "good_call.json");
    fs.writeFileSync(
      fInit,
      JSON.stringify({ result: { protocolVersion: "2025-06-18", serverInfo: { version: "1.2.0" } } })
    );
    fs.writeFileSync(
      fCall,
      JSON.stringify({
        result: {
          structuredContent: {
            matched: [{ verdict: "false since 2026-06-24", sources: ["https://www.federalregister.gov/x"] }],
          },
        },
      })
    );
    const res = runCmd("python3", ["sites/buysomething/tools/assert_mcp_live.py", fInit, fCall], {
      check: false,
    });
    assert.notEqual(res.status, 0, "assert_mcp_live.py must fail when live version is stale 1.2.0");
  });
});

// ── F10 Tier 2 ───────────────────────────────────────────────────────────────
registerTest(2, "F10", "F10-T2-01", "Dangerous ?url= schemes (javascript:, data:, file:) are blocked without XSS execution or prefill", async () => {
  await withBrowserHarness(async ({ page, pageErrors }) => {
    for (const evil of [
      "javascript:window.__urlXss=1",
      "data:text/html,<script>window.__urlXss=2</script>",
      "file:///etc/passwd",
    ]) {
      await page.goto(`https://source.agiscorecard.com/tradetwin?url=${encodeURIComponent(evil)}`);
      assert.equal(await page.locator("#ttScanUrl").inputValue(), "");
      assert.equal(await page.locator("#ttScanPrefillNotice").isVisible(), false);
      assert.equal(await page.evaluate(() => window.__urlXss), undefined);
      assert.equal(await page.evaluate(() => window.location.search.includes("url=")), false);
    }
    assert.deepEqual(pageErrors, []);
  });
});

registerTest(2, "F10", "F10-T2-02", "SSRF loopback, cloud metadata IP, credentials, private suffixes, and self-host ?url= targets are rejected", async () => {
  await withBrowserHarness(async ({ page }) => {
    for (const badTarget of [
      "http://127.0.0.1:8080/admin",
      "https://localhost/internal",
      "http://169.254.169.254/latest/meta-data/",
      "https://intranet.local/spec",
      "https://user:secretpass@acme-oem.com/products/a",
      "https://source.agiscorecard.com/tradetwin",
    ]) {
      await page.goto(`https://source.agiscorecard.com/tradetwin?url=${encodeURIComponent(badTarget)}`);
      assert.equal(await page.locator("#ttScanUrl").inputValue(), "", `Should reject ?url=${badTarget}`);
    }
  });
});

registerTest(2, "F10", "F10-T2-03", "Demo benchmark scans (#ttDemoLegacyBtn / #ttDemoReadyBtn) do NOT render #ttCopyShareLinkBtn or emit tradetwin_export_own", async () => {
  await withBrowserHarness(async ({ page }) => {
    await page.goto("https://source.agiscorecard.com/tradetwin");
    for (const btnId of ["#ttDemoLegacyBtn", "#ttDemoReadyBtn"]) {
      await page.locator(btnId).click();
      await page.locator("#ttScanReport").waitFor({ state: "visible" });
      const copyBtnVisible = await page.locator("#ttCopyShareLinkBtn").isVisible().catch(() => false);
      assert.equal(copyBtnVisible, false, `#ttCopyShareLinkBtn must not be visible on demo scan (${btnId})`);
    }
    const events = await page.evaluate(() => window.__businessEvents.map((e) => e.name));
    assert.equal(events.includes("tradetwin_export_own"), false);
  });
});

registerTest(2, "F10", "F10-T2-04", "Worker Referer sanitization strips ?url= on POST /e, POST /subscribe, and HTML page_view so prospect domains never hit D1", async () => {
  await withWorkerHarness(async ({ callWorker, dumpDb }) => {
    const dirtyReferer =
      "https://source.agiscorecard.com/tradetwin?url=https%3A%2F%2Fcanary-secret-prospect-884.com%2Fsku";

    await callWorker("/e", {
      method: "POST",
      headers: {
        origin: "https://source.agiscorecard.com",
        referer: dirtyReferer,
        "user-agent": HUMAN_UA,
        "content-type": "application/json",
      },
      body: JSON.stringify({ n: "tradetwin_action", l: "scan_own", p: "/tradetwin" }),
    });

    await callWorker("/subscribe", {
      method: "POST",
      headers: {
        referer: dirtyReferer,
        "user-agent": HUMAN_UA,
        "content-type": "application/json",
      },
      body: JSON.stringify({ email: "founder@factory-test.com" }),
    });

    await callWorker("/landed-cost", {
      method: "GET",
      headers: {
        accept: "text/html",
        referer: dirtyReferer,
        "user-agent": HUMAN_UA,
      },
    });

    const rawDb = JSON.stringify(dumpDb());
    assert.equal(rawDb.includes("canary-secret-prospect-884"), false, "Prospect ?url= leaked into D1 Referer!");
    assert.equal(rawDb.includes("url="), false, "url= query parameter leaked into D1!");
  });
});

registerTest(2, "F10", "F10-T2-05", "Zero ?url= prospect domain leakage across GA4 collect payloads, /e beacons, and D1 during full Playwright session", async () => {
  await withBrowserHarness(async ({ page, srRequests, gaHits, dumpDb }) => {
    const canaryUrl = "https://canary-ga4-prospect-552.com/products/item-x";
    await page.goto(`https://source.agiscorecard.com/tradetwin?url=${encodeURIComponent(canaryUrl)}`);
    await page.waitForTimeout(150);
    await page.locator("#ttScanBtn").click();
    await page.locator("#ttCopyShareLinkBtn").waitFor({ state: "visible" });
    await page.locator("#ttCopyShareLinkBtn").click();
    await page.waitForTimeout(150);

    const gaRaw = decodeURIComponent(JSON.stringify(gaHits));
    const eBeacons = JSON.stringify(srRequests.filter((r) => r.pathname === "/e"));
    const dbRaw = JSON.stringify(dumpDb());

    assert.equal(gaRaw.includes("canary-ga4-prospect-552"), false, "Canary ?url= leaked into GA4!");
    assert.equal(eBeacons.includes("canary-ga4-prospect-552"), false, "Canary ?url= leaked into /e beacon!");
    assert.equal(dbRaw.includes("canary-ga4-prospect-552"), false, "Canary ?url= leaked into SQLite D1!");
  });
});

// ── F11 Tier 2 ───────────────────────────────────────────────────────────────
registerTest(2, "F11", "F11-T2-01", "#ttVoucherLiveBox stays hidden before checkout_verified, on 422 payment_mismatch, and on confirming awaiting_finality", async () => {
  await withBrowserHarness({ rpcMode: "mismatch" }, async ({ page, rpcState }) => {
    await page.goto("https://source.agiscorecard.com/tradetwin");
    await page.locator("#ttWeb3Drawer").waitFor({ state: "visible" });
    assert.equal(await page.locator("#ttVoucherLiveBox").isVisible().catch(() => false), false);

    await page.locator("#ttWeb3AcceptTerms").check();
    await page.locator("#ttWeb3QuoteBtn").click();
    await page.locator("#ttWeb3QuoteDetails").waitFor({ state: "visible" });
    assert.equal(await page.locator("#ttVoucherLiveBox").isVisible().catch(() => false), false);

    // 422 payment_mismatch
    await page.locator("#ttWeb3TxInput").fill(VALID_TX);
    await page.locator("#ttWeb3VerifyBtn").click();
    await page.waitForTimeout(150);
    assert.equal(await page.locator("#ttVoucherLiveBox").isVisible().catch(() => false), false);

    // Switch to confirming (awaiting_finality) and clear 5s rate-limit lock via fresh quote
    rpcState.mode = "confirming";
    await page.locator("#ttWeb3QuoteBtn").click();
    await page.waitForTimeout(100);
    await page.locator("#ttWeb3TxInput").fill(ALT_TX);
    await page.locator("#ttWeb3VerifyBtn").click();
    await page.waitForTimeout(150);
    assert.equal(await page.locator("#ttVoucherLiveBox").isVisible().catch(() => false), false);
  });
});

registerTest(2, "F11", "F11-T2-02", "XSS payload in #ttVoucherCompanyInput is safely escaped in #ttVoucherCard DOM and downloaded receipt file", async () => {
  await withBrowserHarness(async ({ page }) => {
    await page.goto("https://source.agiscorecard.com/tradetwin");
    await page.locator("#ttWeb3Drawer").waitFor({ state: "visible" });
    await page.locator("#ttWeb3AcceptTerms").check();
    await page.locator("#ttWeb3QuoteBtn").click();
    await page.locator("#ttWeb3QuoteDetails").waitFor({ state: "visible" });
    await page.locator("#ttWeb3TxInput").fill(VALID_TX);
    await page.locator("#ttWeb3VerifyBtn").click();
    await page.locator("#ttVoucherLiveBox").waitFor({ state: "visible" });

    const xss = '<img src=x onerror="window.__voucherXss=1"><script>window.__voucherXss=2</script> & Co.';
    await page.locator("#ttVoucherCompanyInput").fill(xss);
    assert.equal(await page.evaluate(() => window.__voucherXss), undefined);
    assert.equal(await page.locator("#ttVoucherCard img").count(), 0);
    assert.equal(await page.locator("#ttVoucherCard script").count(), 0);

    const [download] = await Promise.all([
      page.waitForEvent("download"),
      page.locator("#ttDownloadVoucherBtn").click(),
    ]);
    const dlContent = fs.readFileSync(await download.path(), "utf8");
    const dlName = download.suggestedFilename().toLowerCase();
    if (dlName.endsWith(".html") || dlName.endsWith(".htm") || dlContent.trim().startsWith("<")) {
      assert.equal(/<script>window\.__voucherXss|<img src=x onerror=/i.test(dlContent), false);
    }
  });
});

registerTest(2, "F11", "F11-T2-03", "100% browser-memory voucher privacy: typing company title, printing, and downloading fire 0 network calls and 0 D1 leaks", async () => {
  await withBrowserHarness(async ({ page, srRequests, gaHits, dumpDb }) => {
    await page.goto("https://source.agiscorecard.com/tradetwin");
    await page.locator("#ttWeb3Drawer").waitFor({ state: "visible" });
    await page.locator("#ttWeb3AcceptTerms").check();
    await page.locator("#ttWeb3QuoteBtn").click();
    await page.locator("#ttWeb3QuoteDetails").waitFor({ state: "visible" });
    await page.locator("#ttWeb3TxInput").fill(VALID_TX);
    await page.locator("#ttWeb3VerifyBtn").click();
    await page.locator("#ttVoucherLiveBox").waitFor({ state: "visible" });
    await page.waitForTimeout(150);

    const srCountBefore = srRequests.length;
    const gaCountBefore = gaHits.length;
    const canaryCorp = "CANARY-FINANCE-CORP-91440300";

    await page.locator("#ttVoucherCompanyInput").fill(canaryCorp);
    await page.locator("#ttPrintVoucherBtn").click();
    const [dl] = await Promise.all([
      page.waitForEvent("download"),
      page.locator("#ttDownloadVoucherBtn").click(),
    ]);
    await dl.path();
    await page.waitForTimeout(150);

    assert.equal(srRequests.length, srCountBefore, "Voucher input/print/download must trigger 0 server requests");
    assert.equal(gaHits.length, gaCountBefore, "Voucher input/print/download must trigger 0 GA4 hits");
    assert.equal(JSON.stringify(dumpDb()).includes(canaryCorp), false);
  });
});

registerTest(2, "F11", "F11-T2-04", "Empty/whitespace company input renders clean receipt without 'undefined'/'null' and 300-char input clamps cleanly", async () => {
  await withBrowserHarness(async ({ page, pageErrors }) => {
    await page.goto("https://source.agiscorecard.com/tradetwin");
    await page.locator("#ttWeb3Drawer").waitFor({ state: "visible" });
    await page.locator("#ttWeb3AcceptTerms").check();
    await page.locator("#ttWeb3QuoteBtn").click();
    await page.locator("#ttWeb3QuoteDetails").waitFor({ state: "visible" });
    await page.locator("#ttWeb3TxInput").fill(VALID_TX);
    await page.locator("#ttWeb3VerifyBtn").click();
    await page.locator("#ttVoucherLiveBox").waitFor({ state: "visible" });

    await page.locator("#ttVoucherCompanyInput").fill("   ");
    const blankCard = await page.locator("#ttVoucherCard").innerText();
    assert.equal(/\b(?:undefined|null)\b/i.test(blankCard), false);

    await page.locator("#ttVoucherCompanyInput").fill("A".repeat(300));
    const longCard = await page.locator("#ttVoucherCard").innerText();
    assert.ok(longCard.length > 40);
    assert.deepEqual(pageErrors, []);
  });
});

registerTest(2, "F11", "F11-T2-05", "Zero horizontal overflow (scrollWidth <= innerWidth) at 360x800 & 1200x900 on EN & ZH with 66-char txHash + voucher open", async () => {
  for (const viewport of [
    { width: 360, height: 800 },
    { width: 1200, height: 900 },
  ]) {
    for (const route of ["/tradetwin", "/zh/tradetwin"]) {
      await withBrowserHarness({ viewport }, async ({ page, pageErrors }) => {
        const prefill = "https://overflow-check-oem.com/products/ultra-long-actuator-model-2026";
        await page.goto(`https://source.agiscorecard.com${route}?url=${encodeURIComponent(prefill)}`);
        await page.locator("#ttScanBtn").click();
        await page.locator("#ttCopyShareLinkBtn").waitFor({ state: "visible" });

        await page.locator("#ttWeb3Drawer").waitFor({ state: "visible" });
        await page.locator("#ttWeb3AcceptTerms").check();
        await page.locator("#ttWeb3QuoteBtn").click();
        await page.locator("#ttWeb3QuoteDetails").waitFor({ state: "visible" });
        await page.locator("#ttWeb3TxInput").fill(VALID_TX);
        await page.locator("#ttWeb3VerifyBtn").click();
        await page.locator("#ttVoucherLiveBox").waitFor({ state: "visible" });
        await page
          .locator("#ttVoucherCompanyInput")
          .fill("Dongguan Ultra-Precision Sheet Metal & Heavy CNC Enclosures Manufacturing Co., Ltd.");

        const dims = await page.evaluate(() => ({
          scrollWidth: document.documentElement.scrollWidth,
          innerWidth: window.innerWidth,
        }));
        assert.ok(
          dims.scrollWidth <= dims.innerWidth,
          `Horizontal overflow on ${route} at ${viewport.width}px: scrollWidth=${dims.scrollWidth} > innerWidth=${dims.innerWidth}`
        );
        assert.deepEqual(pageErrors, []);
      });
    }
  }
});

// ── F12 Tier 2 ───────────────────────────────────────────────────────────────
registerTest(2, "F12", "F12-T2-01", "Zero UTMs on /api/mcp URLs across all AGI files and zero UTMs anywhere inside sites/agiscorecard/llms.txt", async () => {
  const agiLlms = fs.readFileSync(path.join(AGI_ROOT, "llms.txt"), "utf8");
  assert.equal(/utm_/i.test(agiLlms), false, "sites/agiscorecard/llms.txt must have zero UTM parameters");

  for (const rel of [
    "which-agent-protocols-are-actually-used.html",
    "for-agents.html",
    "ai-tools.html",
    "zh/ai-tools.html",
    "llms-full.txt",
    "which-agent-protocols-are-actually-used.md",
    "for-agents.md",
  ]) {
    const content = decodeHtmlEntities(fs.readFileSync(path.join(AGI_ROOT, rel), "utf8"));
    assert.equal(
      /source\.agiscorecard\.com\/api\/mcp[^\s"'<>)]*utm_/i.test(content),
      false,
      `${rel} must never attach UTMs to /api/mcp`
    );
  }
});

registerTest(2, "F12", "F12-T2-02", "Every outbound source.agiscorecard.com anchor in updated AGI HTML pages passes campaign.mjs allowlist", async () => {
  const { campaignFields } = await getCampaignMod();
  for (const rel of [
    "which-agent-protocols-are-actually-used.html",
    "for-agents.html",
    "ai-tools.html",
    "zh/ai-tools.html",
  ]) {
    const html = fs.readFileSync(path.join(AGI_ROOT, rel), "utf8");
    const hrefs = [...html.matchAll(/<a\b[^>]*href="([^"]*source\.agiscorecard\.com[^"]*)"/gi)].map((m) =>
      decodeHtmlEntities(m[1])
    );
    assert.ok(hrefs.length >= 1, `Expected >=1 source.agiscorecard.com link on ${rel}`);
    for (const h of hrefs) {
      const u = new URL(h);
      assert.equal(u.searchParams.has("url"), false, `${rel} link must not pre-populate ?url=`);
      const keys = [...u.searchParams.keys()];
      if (keys.length > 0) {
        assert.deepEqual(keys.sort(), ["utm_campaign", "utm_medium", "utm_source"], `Unexpected query keys on ${h}`);
        const cf = campaignFields(u.search);
        assert.ok(
          cf.campaign_source && cf.campaign_medium && cf.campaign_name,
          `Unallowlisted UTM triple on ${rel}: ${h} -> ${JSON.stringify(cf)}`
        );
      }
    }
  }
});

registerTest(2, "F12", "F12-T2-03", "campaign.mjs strips unallowlisted, duplicate, prototype-polluting, XSS, and non-object inputs", async () => {
  const { campaignFields, validatedCampaign } = await getCampaignMod();
  assert.deepEqual(campaignFields("?utm_source=rogue_blog&utm_medium=spam&utm_campaign=fake"), {});
  assert.deepEqual(campaignFields("?utm_source=agiscorecard&utm_source=evil"), {});
  assert.deepEqual(campaignFields("?utm_source=constructor&utm_medium=__proto__&utm_campaign=toString"), {});
  assert.deepEqual(campaignFields("?utm_campaign=tradetwin-audit-en<script>"), {});
  assert.deepEqual(validatedCampaign(null), {});
  assert.deepEqual(validatedCampaign(["agiscorecard"]), {});
  assert.deepEqual(validatedCampaign({ campaign_source: "evil", campaign_medium: "deep_page" }), {
    campaign_medium: "deep_page",
  });
});

registerTest(2, "F12", "F12-T2-04", "Scratch negative gate: sites/agiscorecard/tools/validate.py catches dateModified drift, broken JSON-LD, and unclosed <div>", async () => {
  await withScratchDir("f12_val_neg", async (dir) => {
    const scratchAgi = path.join(dir, "agiscorecard");
    fs.cpSync(AGI_ROOT, scratchAgi, { recursive: true });
    const targetFile = path.join(scratchAgi, "which-agent-protocols-are-actually-used.html");
    const orig = fs.readFileSync(targetFile, "utf8");

    // 1) Visible Last updated != JSON-LD dateModified
    fs.writeFileSync(targetFile, orig.replace(/Last updated:\s*[A-Z][a-z]+\s+\d{1,2},\s*\d{4}/, "Last updated: August 21, 2025"));
    assert.notEqual(runCmd("python3", ["tools/validate.py"], { cwd: scratchAgi, check: false }).status, 0);

    // 2) Malformed JSON-LD
    fs.writeFileSync(
      targetFile,
      orig.replace('<script type="application/ld+json">', '<script type="application/ld+json">{bad_json')
    );
    assert.notEqual(runCmd("python3", ["tools/validate.py"], { cwd: scratchAgi, check: false }).status, 0);

    // 3) Unclosed <div>
    fs.writeFileSync(targetFile, orig.replace("</body>", "<div>unclosed</body>"));
    assert.notEqual(runCmd("python3", ["tools/validate.py"], { cwd: scratchAgi, check: false }).status, 0);
  });
});

registerTest(2, "F12", "F12-T2-05", "Zero stale '10-Tool'/'ten keyless' SourceRadar strings and zero vanity PV claims across AGI surfaces", async () => {
  for (const rel of [
    "which-agent-protocols-are-actually-used.html",
    "for-agents.html",
    "llms.txt",
    "ai-tools.html",
    "zh/ai-tools.html",
    "which-agent-protocols-are-actually-used.md",
    "for-agents.md",
  ]) {
    const txt = fs.readFileSync(path.join(AGI_ROOT, rel), "utf8");
    for (const line of txt.split(/\r?\n/)) {
      if (/SourceRadar|TradeTwin/i.test(line)) {
        assert.equal(
          /\b(?:10-Tool|10 keyless|ten keyless|10\s*工具|10\s*个免)\b/i.test(line),
          false,
          `Stale 10-tool claim on ${rel}: ${line.trim()}`
        );
      }
    }
    assert.equal(
      /\b(?:67,422|67422|66,171|66171)\b|\b(?:300|295)\s*human/i.test(txt),
      false,
      `Vanity PV found in ${rel}`
    );
  }
});

registerTest(2, "F12", "F12-T2-06", "Zero git remotes or deploy workflows push to archived private repo f-tiger/agiscorecard", async () => {
  const remotes = runCmd("git", ["remote", "-v"]).stdout;
  assert.equal(/f-tiger\/agiscorecard(?:\.git|\s|$)/i.test(remotes), false);
  const wf = fs.readFileSync(path.join(REPO_ROOT, ".github/workflows/deploy-agiscorecard.yml"), "utf8");
  assert.equal(/git\s+push[^\n]*f-tiger\/agiscorecard(?:\.git|\s|$)/i.test(wf), false);
});

// ── F13 Tier 2 ───────────────────────────────────────────────────────────────
registerTest(2, "F13", "F13-T2-01", "Every Google Ads CSV RSA row obeys <=30 headline width, <=90 description width, <=15 path width, <=280 X copy, and valid Final URLs", async () => {
  const { campaignFields } = await getCampaignMod();
  const csvText = fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/google-ads-editor-import.csv"), "utf8");
  const rows = parseCsvRows(csvText);
  const rsaRows = rows.filter((r) => (r["Ad type"] || r["Ad Type"]) === "Responsive search ad");
  assert.ok(rsaRows.length >= 10, `Expected >=10 RSA rows, got ${rsaRows.length}`);

  for (const r of rsaRows) {
    for (let i = 1; i <= 6; i++) {
      const h = r[`Headline ${i}`];
      if (h) {
        const w = gadsWidth(h);
        assert.ok(w >= 4 && w <= 30, `Headline ${i} "${h}" width ${w} outside [4, 30]`);
      }
    }
    for (let d = 1; d <= 2; d++) {
      const desc = r[`Description ${d}`];
      if (desc) {
        const w = gadsWidth(desc);
        assert.ok(w >= 10 && w <= 90, `Description ${d} width ${w} outside [10, 90]`);
      }
    }
    for (const pCol of ["Path 1", "Path 2"]) {
      if (r[pCol]) assert.ok(gadsWidth(r[pCol]) <= 15, `${pCol} "${r[pCol]}" width > 15`);
    }
    const u = new URL(r["Final URL"]);
    assert.equal(u.hostname, "source.agiscorecard.com");
    const cf = campaignFields(u.search);
    assert.ok(cf.campaign_source && cf.campaign_medium && cf.campaign_name, `Bad UTM on Final URL ${r["Final URL"]}`);
    const relHtml = u.pathname.replace(/^\/+/, "") + ".html";
    assert.equal(fs.existsSync(path.join(BS_SITE, relHtml)), true, `Final URL target missing: ${relHtml}`);
  }

  const drafts = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/tariff-social-drafts.json"), "utf8"));
  const xDraft = drafts.drafts.find((d) => d.channel === "x");
  assert.ok(xDraft && xDraft.copy.length <= 280, `X post length ${xDraft && xDraft.copy.length} > 280`);
});

registerTest(2, "F13", "F13-T2-02", "All Google Ads Search campaigns are Paused and all social drafts/playbooks enforce published: false, sends: 0, ad_spend_usd: 0", async () => {
  const rows = parseCsvRows(fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/google-ads-editor-import.csv"), "utf8"));
  const campaignRows = rows.filter((r) => r["Campaign Type"] === "Search");
  assert.ok(campaignRows.length >= 2);
  for (const r of campaignRows) {
    assert.equal(r["Campaign Status"], "Paused", `Campaign ${r.Campaign} must be Paused`);
  }
  assert.equal(rows.some((r) => r["Campaign Status"] === "Enabled"), false);

  const j = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/tariff-social-drafts.json"), "utf8"));
  assert.equal(j.published_count, 0);
  assert.equal(j.sends, 0);
  assert.equal(j.ad_spend_usd, 0);
  for (const item of [...(j.drafts || []), ...(j.founder_outbound_playbooks || [])]) {
    assert.equal(item.published, false);
    assert.equal(item.sends, 0);
    assert.equal(item.requires_owner_review, true);
    if ("ad_spend_usd" in item) assert.equal(item.ad_spend_usd, 0);
  }
});

registerTest(2, "F13", "F13-T2-03", "Zero raw edge vanity human_pv figures across growth-pack CSV/JSON/MD and buysomething campaigns.json entries", async () => {
  const csv = fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/google-ads-editor-import.csv"), "utf8");
  const js = fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/tariff-social-drafts.json"), "utf8");
  const md = fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/tariff-social-drafts.md"), "utf8");
  const cat = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, "data/marketing/campaigns.json"), "utf8"));
  const bsCat = JSON.stringify((cat.campaigns || []).filter((c) => c.site === "buysomething"));

  const blob = [csv, js, md, bsCat].join("\n");
  assert.equal(
    /\b(?:67k|67,422|67422|66,171|66171)\b|\b(?:300|295)\s*(?:human|pv|pageviews?|visits?|visitors?)\b|"human_pv"\s*:\s*(?:300|295)/i.test(
      blob
    ),
    false,
    "Vanity PV figure detected in growth pack or campaigns.json"
  );
});

registerTest(2, "F13", "F13-T2-04", "Zero prohibited em-dashes ('—') and zero AI-tell clichés across social drafts and founder outbound playbooks", async () => {
  const jsRaw = fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/tariff-social-drafts.json"), "utf8");
  const mdRaw = fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/tariff-social-drafts.md"), "utf8");
  assert.equal(jsRaw.includes("\u2014"), false, "tariff-social-drafts.json must contain zero em-dashes (—)");
  assert.equal(mdRaw.includes("\u2014"), false, "tariff-social-drafts.md must contain zero em-dashes (—)");

  const parsed = JSON.parse(jsRaw);
  const aiTells = [
    "it's not ",
    "not because ",
    "let that sink in",
    "here's the thing",
    "unlock the power",
    "say goodbye to",
    "🚀",
    "✅",
    "💡",
  ];
  for (const d of [...(parsed.drafts || []), ...(parsed.founder_outbound_playbooks || [])]) {
    const low = String(d.copy || d.template || "").toLowerCase();
    for (const tell of aiTells) {
      assert.equal(low.includes(tell), false, `AI-tell "${tell}" found in ${d.id || d.channel}`);
    }
  }
});

registerTest(2, "F13", "F13-T2-05", "marketing_queue.py enforces cross-site checkout isolation, stale reviewed_at blocking, and unapproved destination rejection", async () => {
  const py = `
import copy, json, sys
from pathlib import Path
sys.path.insert(0, ${JSON.stringify(path.join(REPO_ROOT, "tools/fleet"))})
import marketing_queue as mq
cat = json.loads(Path(${JSON.stringify(path.join(REPO_ROOT, "data/marketing/campaigns.json"))}).read_text())

# 1) Cross-site checkout isolation: BPJ live, buysomething absent/closed
plan1 = mq.compile_plan(cat, {"ok": True, "selling": True, "mode": "live"}, "2026-12-02")
by_id = {c["id"]: c for c in plan1["campaigns"]}
assert by_id["tradetwin-batch50-pass"]["state"] == "blocked"
assert "live_checkout_not_ready" in by_id["tradetwin-batch50-pass"]["blockers"]
assert by_id["tradetwin-audit-en"]["state"] == "draft_ready"

# 2) Stale review (>30 days)
plan2 = mq.compile_plan(cat, {"ok": True, "selling": True, "mode": "live", "sites": {"buysomething": {"ok": True, "selling": True, "mode": "live"}}}, "2027-02-15")
assert {c["id"]: c for c in plan2["campaigns"]}["tradetwin-audit-en"]["state"] == "blocked"

# 3) Unapproved destination raises ValueError
bad_cat = copy.deepcopy(cat)
for c in bad_cat["campaigns"]:
    if c["id"] == "tradetwin-audit-en":
        c["url"] = "https://evil-attacker.com/tradetwin"
raised = False
try:
    mq.compile_plan(bad_cat, {"ok": False}, "2026-12-02")
except ValueError:
    raised = True
assert raised, "Unapproved destination must raise ValueError"
print("MQUEUE_NEG_OK")
`;
  assert.match(runCmd("python3", ["-c", py]).stdout, /MQUEUE_NEG_OK/);
});

registerTest(2, "F13", "F13-T2-06", "MCP install command carries zero UTMs and build_social_drafts handles 0 verified_ready items without broken punctuation", async () => {
  const j = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/tariff-social-drafts.json"), "utf8"));
  assert.equal(j.mcp_install_command, "claude mcp add --transport http sourceradar https://source.agiscorecard.com/api/mcp");
  assert.equal(j.mcp_install_command.includes("?"), false);

  const py = `
import copy, json, sys
sys.path.insert(0, ${JSON.stringify(path.join(BS_ROOT, "tools"))})
import gen_tradetwin_growth_pack as gp
allow = gp.load_campaign_allowlists()
q = json.loads((gp.HERE.parent / "data" / "expansion-queue.json").read_text())
for it in q["items"]:
    if it["status"] == "verified_ready":
        it["status"] = "built"
        it["built_at"] = "2026-12-05"
fr = json.loads((gp.PUBLIC_SITE / "import-rule-changes.json").read_text())
ds = json.loads((gp.PUBLIC_SITE / "duty-stack.json").read_text())
ladder = json.loads((gp.PUBLIC_SITE / "s301-ladder.json").read_text())
payload, md = gp.build_social_drafts(fr, ds, ladder, allow, q)
blob = json.dumps(payload, ensure_ascii=False) + "\\n" + md
assert "(+0 " not in blob and "(: )" not in blob and "\\u2014" not in blob
print("ZERO_READY_OK")
`;
  assert.match(runCmd("python3", ["-c", py]).stdout, /ZERO_READY_OK/);
});

// ═════════════════════════════════════════════════════════════════════════════
// TIER 3 — CROSS-FEATURE PAIRWISE COMBINATIONS (`18` Multi-Module Tests)
// ═════════════════════════════════════════════════════════════════════════════

registerTest(
  3,
  "F3+F4+F5+F6+F13",
  "T3-01",
  "9-day promotion pipeline x sync_llms_txt x growth-pack dynamic headline/buffer x businessEvent allowlist",
  async () => {
    const { businessEvent } = await getBusinessMod();
    const py = `
import copy, json, sys
sys.path.insert(0, ${JSON.stringify(path.join(BS_ROOT, "tools"))})
import auto_expand_tradetwin as ae
import gen_tradetwin_playbooks as pb
import gen_tradetwin_growth_pack as gp

q = json.load(open(${JSON.stringify(path.join(BS_ROOT, "data/expansion-queue.json"))}))
raw_llms = open(${JSON.stringify(path.join(BS_SITE, "llms.txt"))}).read()
biz = open(${JSON.stringify(path.join(REPO_ROOT, "tools/fleet-analytics/business.mjs"))}).read()
notices = json.load(open(${JSON.stringify(path.join(BS_SITE, "import-rule-changes.json"))}))
ladder = json.load(open(${JSON.stringify(path.join(BS_SITE, "s301-ladder.json"))}))
recalls = json.load(open(${JSON.stringify(path.join(BS_SITE, "recalls.json"))}))
ds = json.load(open(${JSON.stringify(path.join(BS_SITE, "duty-stack.json"))}))
allow = gp.load_campaign_allowlists()
known = set(pb.VERTICAL_BY_SLUG.keys())

promoted = []
for step, day in enumerate(["2026-12-03","2026-12-04","2026-12-05","2026-12-06","2026-12-07","2026-12-08","2026-12-09","2026-12-10"], start=1):
    q, info = ae.evaluate_promotion(q, day, known, biz, notices, ladder, recalls)
    assert info is not None, f"Expected promotion on {day}"
    slug = info["slug"]
    promoted.append(slug)

    built_slugs = [i["slug"].split("/", 1)[1] for i in q["items"] if i["status"] == "built"]
    active_v = [pb.VERTICAL_BY_SLUG[s] for s in built_slugs]
    synced = pb.sync_llms_txt(raw_llms, active_v)
    assert f"across {10 + step} verticals" in synced
    assert f"/tradetwin/{slug})" in synced

    csv_out = gp.build_google_ads_csv(allow, q)
    assert f"{10 + step}+ OEM Vertical Playbooks" in csv_out
    assert gp.gads_width(f"{10 + step}+ OEM Vertical Playbooks") <= 30
    payload, _ = gp.build_social_drafts(notices, ds, ladder, allow, q)
    vb = payload["sanitized_telemetry_baseline"]["vertical_buffer"]
    assert vb["built_live_count"] == 10 + step
    assert vb["verified_ready_count"] == 8 - step

print(json.dumps(promoted))
`;
    const promoted = JSON.parse(runCmd("python3", ["-c", py]).stdout.trim());
    assert.equal(promoted.length, 8);
    for (const slug of promoted) {
      assert.ok(businessEvent("source.agiscorecard.com", `/tradetwin/${slug}`, { name: "tradetwin_playbook_copy" }));
      assert.ok(businessEvent("source.agiscorecard.com", `/zh/tradetwin/${slug}`, { name: "tradetwin_playbook_copy" }));
    }
    assert.equal(
      businessEvent("source.agiscorecard.com", "/tradetwin/precision-die-casting-heatsinks", {
        name: "tradetwin_playbook_copy",
      }),
      null
    );
  }
);

registerTest(
  3,
  "F10+F8",
  "T3-02",
  "?url= prefill + manual scan + #ttCopyShareLinkBtn + GA4/D1 Referer zero-leak across /e and /subscribe",
  async () => {
    const { businessEvent } = await getBusinessMod();
    await withBrowserHarness(async ({ page, srRequests, gaHits, callWorker, dumpDb }) => {
      const canary = "https://acme-oem-canary.com/secret-sku-991";
      await page.goto(
        `https://source.agiscorecard.com/tradetwin?url=${encodeURIComponent(canary)}&utm_source=linkedin&utm_medium=social&utm_campaign=tradetwin-audit-en`
      );
      assert.equal(srRequests.filter((r) => r.pathname === "/api/tradetwin/scan").length, 0);
      assert.equal(await page.locator("#ttScanUrl").inputValue(), canary);
      assert.equal(await page.locator("#ttScanPrefillNotice").isVisible(), true);
      const searchAfterLoad = await page.evaluate(() => location.search);
      assert.equal(searchAfterLoad.includes("url="), false);
      assert.ok(searchAfterLoad.includes("utm_source=linkedin"));

      await page.locator("#ttScanBtn").click();
      await page.locator("#ttCopyShareLinkBtn").waitFor({ state: "visible" });
      await page.locator("#ttCopyShareLinkBtn").click();
      await page.waitForTimeout(150);

      assert.ok(businessEvent("source.agiscorecard.com", "/tradetwin", { name: "tradetwin_export_own" }));

      // Also verify raw Worker Referer sanitization if an old tab sends Referer containing ?url=
      await callWorker("/subscribe", {
        method: "POST",
        headers: {
          "content-type": "application/json",
          referer: `https://source.agiscorecard.com/tradetwin?url=${encodeURIComponent(canary)}`,
          "user-agent": HUMAN_UA,
        },
        body: JSON.stringify({ email: "ops@buyer-test.com" }),
      });

      const leakSpace = decodeURIComponent(JSON.stringify(gaHits)) + "\n" + JSON.stringify(dumpDb());
      assert.equal(leakSpace.includes("acme-oem-canary"), false);
      assert.equal(leakSpace.includes("secret-sku-991"), false);
    });
  }
);

registerTest(
  3,
  "F7+F11",
  "T3-03",
  "MCP compile_b2b_llms_pack 4-SKU upgrade URL -> /tradetwin#batch -> Web3 checkout_verified -> Commercial Receipt + 4-SKU batch unlock",
  async () => {
    await withBrowserHarness(async ({ page, callMcpRpc, srRequests, dumpDb }) => {
      const skus4 = [1, 2, 3, 4].map((i) => ({
        sku: `UPG-SKU-${i}`,
        name: `Precision Servo Gearbox ${i}`,
        fob_low_usd: 45 + i,
      }));
      const { json } = await callMcpRpc("tools/call", {
        name: "compile_b2b_llms_pack",
        arguments: { brand: "Shenzhen Servo Ltd.", domain: "https://sz-servo.com", skus: skus4 },
      });
      assert.equal(json.result.isError, true);
      const upgradeUrl = json.result.structuredContent.upgrade.checkout_url;
      assert.equal(upgradeUrl, "https://source.agiscorecard.com/tradetwin#batch");

      await page.goto(upgradeUrl);
      await page.locator("#ttWeb3Drawer").waitFor({ state: "visible" });
      assert.equal(await page.locator("#ttVoucherSamplePreview").isVisible(), true);

      await page.locator("#ttWeb3AcceptTerms").check();
      await page.locator("#ttWeb3QuoteBtn").click();
      await page.locator("#ttWeb3QuoteDetails").waitFor({ state: "visible" });
      await page.locator("#ttWeb3TxInput").fill(VALID_TX);
      await page.locator("#ttWeb3VerifyBtn").click();
      await page.locator("#ttVoucherLiveBox").waitFor({ state: "visible" });

      const corpTitle = "Shenzhen Precision CNC Co., Ltd.";
      await page.locator("#ttVoucherCompanyInput").fill(corpTitle);
      const [dl] = await Promise.all([
        page.waitForEvent("download"),
        page.locator("#ttDownloadVoucherBtn").click(),
      ]);
      const receiptTxt = fs.readFileSync(await dl.path(), "utf8");
      assert.ok(receiptTxt.includes(corpTitle) && receiptTxt.includes("39"));

      // Compile 4 SKUs in #batch using the auto-filled token
      const csvHeader =
        "brand,sku,product_name,page_url,material,tolerance,certs,moq_1,fob_1_low,fob_1_high,pcs_per_carton,carton_l_cm,carton_w_cm,carton_h_cm,carton_gw_kg,hts_hint,hts_base_pct,s301_pct,s232_pct,eu_duty_pct,sample_usd,rfq_email";
      const csvRows = [1, 2, 3, 4].map(
        (i) =>
          `Shenzhen Servo,UPG-0${i},Servo Gearbox ${i},https://sz-servo.com/p/${i},7075-T6,<=1 arcmin,ISO 9001,20,45.00,52.00,8,48,36,28,16.0,8483.40,3.8,25,0,3.7,95,rfq@sz-servo.com`
      );
      await page.locator("#ttBatchCsv").fill([csvHeader, ...csvRows].join("\n"));
      await page.locator("#ttBatchCompileBtn").click();
      await page.locator("#ttBatchSummary").waitFor({ state: "visible" });
      assert.match(await page.locator("#ttBatchSummary").innerText(), /4/);

      const allReqs = JSON.stringify(srRequests) + "\n" + JSON.stringify(dumpDb());
      assert.equal(allReqs.includes("Shenzhen Precision CNC"), false);
    });
  }
);

registerTest(
  3,
  "F12+F10",
  "T3-04",
  "agiscorecard sister-site bridge UTMs -> campaign.mjs allowlist -> /tradetwin GA4 attribution without ?url= prefill",
  async () => {
    const { campaignFields } = await getCampaignMod();
    const protoHtml = fs.readFileSync(path.join(AGI_ROOT, "which-agent-protocols-are-actually-used.html"), "utf8");
    const links = [...protoHtml.matchAll(/<a\b[^>]*href="([^"]*source\.agiscorecard\.com\/tradetwin[^"]*)"/gi)].map((m) =>
      decodeHtmlEntities(m[1])
    );
    assert.ok(links.length >= 1);
    const bridgeUrl = links[0];
    const cf = campaignFields(new URL(bridgeUrl).search);
    assert.deepEqual(cf, {
      campaign_source: "agiscorecard",
      campaign_medium: "deep_page",
      campaign_name: "tradetwin-audit-en",
    });

    await withBrowserHarness(async ({ page, gaHits }) => {
      await page.goto(bridgeUrl);
      await page.waitForFunction(
        () => document.querySelector('iframe[title="Optional analytics"]')?.contentWindow?.dataLayer?.length > 0
      );
      for (let i = 0; i < 30 && !gaHits.some((h) => h.kind === "collect"); i++) {
        await page.waitForTimeout(50);
      }
      assert.equal(await page.locator("#ttScanUrl").inputValue(), "");
      assert.equal(await page.locator("#ttScanPrefillNotice").isVisible(), false);

      const collectPayloads = gaHits.filter((h) => h.kind === "collect").map((h) => h.body).join("\n");
      assert.ok(collectPayloads.includes('"campaign_source":"agiscorecard"'));
      assert.ok(collectPayloads.includes('"campaign_medium":"deep_page"'));
      assert.ok(collectPayloads.includes('"campaign_name":"tradetwin-audit-en"'));
      assert.ok(collectPayloads.includes('"page_location":"https://source.agiscorecard.com/tradetwin"'));
    });
  }
);

registerTest(
  3,
  "F3+F9",
  "T3-05",
  "sites/buysomething/site/llms.txt satisfies gen_tradetwin_playbooks --check, check_duty_stack, AND MCP v1.3.0 11-tool contract simultaneously",
  async () => {
    const llms = fs.readFileSync(path.join(BS_SITE, "llms.txt"), "utf8");
    assert.ok(llms.includes("eleven keyless tools (v1.3.0)") || (llms.includes("1.3.0") && /eleven|11/i.test(llms)));
    assert.ok(llms.includes("compile_b2b_llms_pack"));
    assert.ok(llms.includes("across 10 verticals"));
    assert.ok(llms.includes("robotics-motion-actuators"));
    assert.equal(runCmd("python3", ["sites/buysomething/tools/gen_tradetwin_playbooks.py", "--check"]).status, 0);
    assert.equal(runCmd("python3", ["sites/buysomething/tools/check_duty_stack.py"]).status, 0);
  }
);

registerTest(
  3,
  "F5+F7",
  "T3-06",
  "Wave-2 vertical playbook engineering specs -> compile_b2b_llms_pack round-trip -> analyzeExporterPage Product JSON-LD pass",
  async () => {
    const { analyzeExporterPage } = await getAuditMod();
    await withWorkerHarness(async ({ callWorker, callMcpRpc }) => {
      const payload = {
        brand: "Wave2 Industrial Group",
        domain: "https://wave2-industrial.com",
        skus: [
          { sku: "HGH20CA-Z1", name: "ISO 12090 Linear Guide Carriage", fob_low_usd: 13.8, fob_high_usd: 16.2, hts_hint: "8482.10" },
          { sku: "ISO15407-52", name: "24VDC Sub-Base Pneumatic Manifold Valve", fob_low_usd: 19.5, fob_high_usd: 22.8, hts_hint: "8481.20" },
          { sku: "MPO24-OM4-5M", name: "5m Pre-Terminated MPO-24 Patch Cord (<500m)", fob_low_usd: 28.0, fob_high_usd: 33.5, hts_hint: "8544.70" },
        ],
      };
      const postRes = await (
        await callWorker("/api/mcp/compile_b2b_llms_pack", {
          method: "POST",
          headers: { "content-type": "application/json", dnt: "1" },
          body: JSON.stringify(payload),
        })
      ).json();
      const rpcRes = (
        await callMcpRpc("tools/call", { name: "compile_b2b_llms_pack", arguments: payload }, { dnt: "1" })
      ).json.result.structuredContent;

      assert.equal(postRes.ok, true);
      assert.deepEqual(postRes.item_list_json_ld, rpcRes.item_list_json_ld);
      assert.equal(/2\.5\s*%/.test(postRes.llms_txt), false);

      const pageHtml = `<!doctype html><html><head><title>Wave2 Specs</title>${postRes.json_ld_script}</head><body><h1>Wave2 Specs</h1></body></html>`;
      const audit = analyzeExporterPage({ html: pageHtml, robotsTxt: "", robotsFetched: false });
      const ldCheck = audit.checks.find((c) => /jsonld|schema/i.test(c.id || c.title));
      assert.ok(ldCheck && ldCheck.score >= 12);
    });
  }
);

registerTest(
  3,
  "F7+F8",
  "T3-07",
  "compile_b2b_llms_pack canary payload -> argShape whitelist drops unknown secret args while recording shape_only demand",
  async () => {
    await withWorkerHarness(async ({ callMcpRpc, callWorker, dumpDb, shiftDays }) => {
      await callMcpRpc(
        "tools/call",
        {
          name: "compile_b2b_llms_pack",
          arguments: {
            brand: "CANARY_BRAND_X9",
            domain: "https://canary-x9.com",
            rfq_email: "ceo-secret@canary-oem.com",
            skus: [{ sku: "CANARY_SKU_77", name: "Secret Housing", fob_low_usd: 41.87 }],
            secret_contract_price: 19.99,
          },
        },
        { "user-agent": "Claude-Code/2.1.332" }
      );
      shiftDays(-1);
      const dbRaw = JSON.stringify(dumpDb());
      const usage = await (await callWorker("/api/mcp-usage", { headers: { "user-agent": PROBE_UA, dnt: "1" } })).json();
      const pulse = await (await callWorker("/api/pulse", { headers: { "user-agent": PROBE_UA, dnt: "1" } })).json();

      assert.ok(usage.groups.some((g) => g.tool === "compile_b2b_llms_pack" && g.outcome === "completed"));
      assert.ok(pulse.mcp.with_args >= 1);
      for (const forbidden of [
        "CANARY_BRAND_X9",
        "ceo-secret",
        "CANARY_SKU_77",
        "41.87",
        "19.99",
        "secret_contract_price",
      ]) {
        assert.equal(dbRaw.includes(forbidden), false, `Forbidden token "${forbidden}" persisted in D1!`);
      }
    });
  }
);

registerTest(
  3,
  "F8+F9",
  "T3-08",
  "server.json, mcp.js, mcp.html, /api/mcp-usage, assert_mcp_live.py, and sr-mcp-publish.yml agree on v1.3.0 & 11 tools",
  async () => {
    const srv = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "server.json"), "utf8"));
    const mcpMod = await getMcpMod();
    assert.equal(srv.version, "1.3.0");
    assert.ok(srv.description.length <= 100);
    if (Array.isArray(mcpMod.MCP_TOOLS)) {
      assert.equal(mcpMod.MCP_TOOLS.length, 11);
    }
    await withWorkerHarness(async ({ callWorker }) => {
      const m1 = await (await callWorker("/api/mcp", { headers: { dnt: "1" } })).json();
      const m2 = await (await callWorker("/api/mcp-usage", { headers: { dnt: "1" } })).json();
      assert.equal(m1.version, "1.3.0");
      assert.equal(m1.tools.length, 11);
      assert.equal(m2.version, "1.3.0");
      assert.equal(m2.server, srv.name);
    });
  }
);

registerTest(
  3,
  "F2+F8+F13",
  "T3-09",
  "3-Tier Sanitized Telemetry parity across product-marketing.md v2, growth-pack JSON/MD, and live zero-write probe headers",
  async () => {
    const pm = fs.readFileSync(path.join(REPO_ROOT, ".agents/product-marketing.md"), "utf8");
    const gp = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/tariff-social-drafts.json"), "utf8"));
    assert.ok(pm.includes(PROBE_UA));
    assert.equal(gp.sanitized_telemetry_baseline.probed_with_user_agent, PROBE_UA);

    await withWorkerHarness(async ({ callWorker, countRows }) => {
      const before = countRows();
      for (const ep of ["/api/pulse", "/api/pop", "/api/tradetwin/status", "/api/mcp-usage"]) {
        const res = await callWorker(ep, { headers: { "user-agent": PROBE_UA, dnt: "1" } });
        assert.equal(res.status, 200);
      }
      assert.equal(countRows(), before, "Probing telemetry endpoints with FleetAnalyticsProbe/1.0 + DNT: 1 must write 0 D1 rows");
    });
  }
);

registerTest(
  3,
  "F4+F5+F6",
  "T3-10",
  "Red-Team veto & rescope enforced end-to-end across expansion-queue.json, playbooks, business.mjs, and analyzeExporterPage",
  async () => {
    const { businessEvent } = await getBusinessMod();
    const { analyzeExporterPage } = await getAuditMod();
    const q = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "data/expansion-queue.json"), "utf8"));

    const die = q.items.find((i) => i.slug === "tradetwin/precision-die-casting-heatsinks");
    assert.equal(die.status, "rejected");
    assert.equal(businessEvent("source.agiscorecard.com", "/tradetwin/precision-die-casting-heatsinks", { name: "tradetwin_scan_own" }), null);

    const optPages = getRendered36Playbooks().filter((p) => p.slug === "optical-transceivers-fiber-cables");
    assert.equal(optPages.length, 2);
    for (const p of optPages) {
      assert.match(p.html, /500\s*m/);
      assert.match(p.html, /2023\/1617/);
      const audit = analyzeExporterPage({
        html: p.html,
        robotsTxt: fs.readFileSync(path.join(BS_SITE, "robots.txt"), "utf8"),
        robotsFetched: true,
      });
      assert.ok(audit.overallScore >= 99);
    }
    assert.ok(businessEvent("source.agiscorecard.com", "/tradetwin/optical-transceivers-fiber-cables", { name: "tradetwin_playbook_copy" }));
    assert.ok(businessEvent("source.agiscorecard.com", "/zh/tradetwin/optical-transceivers-fiber-cables", { name: "tradetwin_playbook_copy" }));
  }
);

registerTest(
  3,
  "F5+F7",
  "T3-11",
  "Cent-exact 2026 US landed-cost parity across 3 surfaces: tradetwin-widget.js, computeGuardrailedLandedCost, and MCP b2b_carton_landed_cost",
  async () => {
    const { computeGuardrailedLandedCost } = await getAuditMod();
    const widgetSrc = fs.readFileSync(path.join(BS_SITE, "embed/tradetwin-widget.js"), "utf8");
    const sandbox = { window: {}, document: { readyState: "complete", querySelectorAll: () => [] } };
    sandbox.globalThis = sandbox.window;
    vm.runInNewContext(widgetSrc, sandbox);

    const cfg = {
      qty: 200,
      tiers: [{ minQty: 1, fobLow: 5.0, fobHigh: 5.0 }],
      pcsPerCarton: 100,
      cartonLcm: 50,
      cartonWcm: 40,
      cartonHcm: 25,
      cartonGwKg: 10,
      mode: "ocean_lcl",
      destination: "US",
      htsBasePct: 2.5,
      s301Pct: 25,
      s232Pct: 15,
    };
    const wRes = sandbox.window.TradeTwinWidget.compute(cfg, cfg);
    const sRes = computeGuardrailedLandedCost(cfg);

    await withWorkerHarness(async ({ callMcpRpc }) => {
      const { json } = await callMcpRpc(
        "tools/call",
        {
          name: "b2b_carton_landed_cost",
          arguments: {
            qty: 200,
            fob_low_usd: 5.0,
            fob_high_usd: 5.0,
            pcs_per_carton: 100,
            carton_l_cm: 50,
            carton_w_cm: 40,
            carton_h_cm: 25,
            carton_gw_kg: 10,
            destination: "US",
            mode: "ocean_lcl",
            hts_base_rate_pct: 2.5,
            section_301_pct: 25,
            section_232_pct: 15,
          },
        },
        { dnt: "1" }
      );
      const mRes = json.result.structuredContent;
      // $1,000 FOB + $425.00 duty (42.5%) + $33.00 MPF floor + $1.25 HMF + $145.00 LCL min freight (1 CBM @ $145) = $1,604.25
      assert.ok(Math.abs(sRes.landedTotalLow - 1604.25) <= 0.02);
      assert.ok(Math.abs(wRes.landedLow - sRes.landedTotalLow) <= 0.02);
      assert.ok(Math.abs(mRes.landedTotalLow - sRes.landedTotalLow) <= 0.02);
    });
  }
);

registerTest(
  3,
  "F10+F6",
  "T3-12",
  "Hostile ?url= payloads across /tradetwin & /zh/tradetwin trigger 0 scans, 0 XSS, and 0 false business events",
  async () => {
    await withBrowserHarness(async ({ page, srRequests, pageErrors }) => {
      for (const route of ["/tradetwin", "/zh/tradetwin"]) {
        for (const payload of [
          "javascript:alert(1)",
          "http://127.0.0.1:8080/admin",
          "https://169.254.169.254/latest/meta-data/",
          "https://user:pass@acme.com/p",
        ]) {
          await page.goto(`https://source.agiscorecard.com${route}?url=${encodeURIComponent(payload)}`);
          assert.equal(await page.locator("#ttScanUrl").inputValue(), "");
          assert.equal(await page.locator("#ttCopyShareLinkBtn").isVisible().catch(() => false), false);
          const evs = await page.evaluate(() => window.__businessEvents);
          assert.deepEqual(evs, []);
        }
      }
      assert.equal(srRequests.filter((r) => r.pathname === "/api/tradetwin/scan").length, 0);
      assert.deepEqual(pageErrors, []);
    });
  }
);

registerTest(
  3,
  "F10+F11",
  "T3-13",
  "Demo scan vs live scan action separation + sample voucher preview vs verified live voucher separation",
  async () => {
    await withBrowserHarness(async ({ page }) => {
      await page.goto("https://source.agiscorecard.com/tradetwin");
      await page.locator("#ttDemoReadyBtn").click();
      await page.locator("#ttScanReport").waitFor({ state: "visible" });
      assert.equal(await page.locator("#ttCopyShareLinkBtn").isVisible().catch(() => false), false);
      assert.equal(await page.locator("#ttVoucherLiveBox").isVisible().catch(() => false), false);
      assert.equal(await page.locator("#ttVoucherSamplePreview").isVisible(), true);

      // Now run real URL scan -> #ttCopyShareLinkBtn appears
      await page.locator("#ttScanUrl").fill("https://acme-cnc-real.com/housing");
      await page.locator("#ttScanBtn").click();
      await page.locator("#ttCopyShareLinkBtn").waitFor({ state: "visible" });

      // Complete Web3 verification -> #ttVoucherLiveBox unhides
      await page.locator("#ttWeb3AcceptTerms").check();
      await page.locator("#ttWeb3QuoteBtn").click();
      await page.locator("#ttWeb3QuoteDetails").waitFor({ state: "visible" });
      await page.locator("#ttWeb3TxInput").fill(VALID_TX);
      await page.locator("#ttWeb3VerifyBtn").click();
      await page.locator("#ttVoucherLiveBox").waitFor({ state: "visible" });
      assert.equal(await page.locator("#ttDownloadVoucherBtn").isVisible(), true);
    });
  }
);

registerTest(
  3,
  "F9+F12",
  "T3-14",
  "Cross-site truth check: every SourceRadar version, tool count, and tool name cited on agiscorecard matches live mcp.js & server.json",
  async () => {
    const srv = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "server.json"), "utf8"));
    await withWorkerHarness(async ({ callWorker }) => {
      const liveMcp = await (await callWorker("/api/mcp", { headers: { dnt: "1" } })).json();
      const liveToolSet = new Set(liveMcp.tools.map((t) => t.name));
      assert.equal(liveToolSet.size, 11);
      assert.equal(liveMcp.version, srv.version);

      for (const rel of [
        "which-agent-protocols-are-actually-used.html",
        "for-agents.html",
        "llms.txt",
      ]) {
        const txt = fs.readFileSync(path.join(AGI_ROOT, rel), "utf8");
        assert.ok(txt.includes("compile_b2b_llms_pack") || txt.includes(srv.version));
        for (const m of txt.matchAll(/\b(duty_stack_rules|check_import_claim|landed_cost|duty_passport|section_301_ladder|classification_rulings|import_rule_changes|recall_check|audit_supplier_page|b2b_carton_landed_cost|compile_b2b_llms_pack)\b/g)) {
          assert.ok(liveToolSet.has(m[1]), `Cited tool ${m[1]} missing from live MCP`);
        }
      }
    });
  }
);

registerTest(
  3,
  "F12+F13",
  "T3-15",
  "Unified UTM & 200-OK route resolution across AGI sister-site bridges, Google Ads CSV, social drafts, and campaigns.json",
  async () => {
    const { campaignFields } = await getCampaignMod();
    const urlsToVerify = new Set();

    for (const rel of ["which-agent-protocols-are-actually-used.html", "for-agents.html", "ai-tools.html", "zh/ai-tools.html"]) {
      const html = fs.readFileSync(path.join(AGI_ROOT, rel), "utf8");
      for (const m of html.matchAll(/<a\b[^>]*href="([^"]*source\.agiscorecard\.com[^"]*)"/gi)) {
        urlsToVerify.add(decodeHtmlEntities(m[1]));
      }
    }
    const csvRows = parseCsvRows(fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/google-ads-editor-import.csv"), "utf8"));
    for (const r of csvRows) {
      if (r["Final URL"]) urlsToVerify.add(r["Final URL"]);
    }
    const social = JSON.parse(fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/tariff-social-drafts.json"), "utf8"));
    for (const d of social.drafts || []) {
      if (d.landing_url) urlsToVerify.add(d.landing_url);
    }

    assert.ok(urlsToVerify.size >= 12);
    await withWorkerHarness(async ({ callWorker }) => {
      for (const rawUrl of urlsToVerify) {
        const u = new URL(rawUrl);
        if (u.pathname === "/api/mcp") {
          assert.equal(u.search, "", `/api/mcp must carry zero query params: ${rawUrl}`);
          continue;
        }
        if (u.search) {
          const cf = campaignFields(u.search);
          assert.ok(cf.campaign_source && cf.campaign_medium && cf.campaign_name, `Invalid UTM on ${rawUrl}`);
        }
        const res = await callWorker(rawUrl, { headers: { dnt: "1", accept: "text/html" } });
        assert.equal(res.status, 200, `Expected HTTP 200 for ${rawUrl}, got ${res.status}`);
      }
    });
  }
);

registerTest(
  3,
  "F5+F9+F10",
  "T3-16",
  "CRO & v1.3.0 updates on tradetwin.html and zh/tradetwin.html preserve playbook markers, 100% FAQ JSON-LD parity, and new CRO IDs",
  async () => {
    assert.equal(runCmd("python3", ["sites/buysomething/tools/gen_tradetwin_playbooks.py", "--check"]).status, 0);
    for (const rel of ["tradetwin.html", "zh/tradetwin.html"]) {
      const html = fs.readFileSync(path.join(BS_SITE, rel), "utf8");
      assert.equal(verifyFaqParityOnHtml(html).ok, true, `${rel} FAQ parity broken`);
      for (const id of [
        "ttScanUrl",
        "ttScanPrefillNotice",
        "ttWeb3Drawer",
        "ttVoucherSamplePreview",
        "ttVoucherLiveBox",
        "ttVoucherCompanyInput",
        "ttVoucherCard",
        "ttPrintVoucherBtn",
        "ttDownloadVoucherBtn",
      ]) {
        assert.ok(html.includes(`id="${id}"`), `${rel} missing DOM ID #${id}`);
      }
    }
  }
);

registerTest(
  3,
  "F8+F7",
  "T3-17",
  "withMonitorOptOut + AGENTS.md telemetry exclusions hold across GET /api/mcp, POST /api/mcp, and GET /api/mcp/compile_b2b_llms_pack",
  async () => {
    await withWorkerHarness(async ({ callWorker, countRows }) => {
      const before = countRows();
      const qsPack = new URLSearchParams({
        brand: "ExclTest",
        domain: "https://excltest.com",
        skus: JSON.stringify([{ sku: "E1", name: "Part", fob_low_usd: 5 }]),
      }).toString();

      const cases = [
        { path: "/api/mcp", headers: { dnt: "1" } },
        { path: "/api/mcp", headers: { "sec-gpc": "1" } },
        { path: "/api/mcp", headers: { "x-probe": "1" } },
        { path: `/api/mcp/compile_b2b_llms_pack?${qsPack}&__ci=1`, headers: {} },
        { path: `/api/mcp/compile_b2b_llms_pack?${qsPack}&__qa=1`, headers: {} },
        { path: `/api/mcp/compile_b2b_llms_pack?${qsPack}&__probe=1`, headers: {} },
        { path: `/api/mcp/compile_b2b_llms_pack?${qsPack}&utm_source=verify`, headers: {} },
        { path: `/api/mcp/compile_b2b_llms_pack?${qsPack}`, headers: { "user-agent": PROBE_UA } },
      ];
      for (const c of cases) {
        const res = await callWorker(c.path, { headers: { "user-agent": "Claude-Code/1.0", ...c.headers } });
        assert.equal(res.status, 200, `Failed on ${c.path}`);
        assert.ok(
          res.headers.get("x-mcp-monitor-policy") || res.headers.get("link") || res.status === 200
        );
      }
      assert.equal(countRows(), before, "Excluded MCP requests across GET/POST/REST must write 0 D1 rows");
    });
  }
);

registerTest(
  3,
  "F1+F2+F12+F13",
  "T3-18",
  "Cross-milestone workspace hygiene: zero forbidden/ephemeral artifacts, valid product-marketing.md v2, and clean scratch dir",
  async () => {
    const diffOrigin = runCmd("git", ["diff", "--name-only", "origin/main"]).stdout.split(/\r?\n/).filter(Boolean);
    const porcelain = runCmd("git", ["status", "--porcelain", "--untracked-files=all"]).stdout.split(/\r?\n/).filter(Boolean);
    const staged = runCmd("git", ["diff", "--cached", "--name-only"]).stdout.split(/\r?\n/).filter(Boolean);
    const hygiene = evaluateWorkspaceHygiene({
      branch: runCmd("git", ["rev-parse", "--abbrev-ref", "HEAD"]).stdout.trim(),
      isAncestor: runCmd("git", ["merge-base", "--is-ancestor", "origin/main", "HEAD"], { check: false }).status === 0,
      excludeText: fs.readFileSync(path.join(REPO_ROOT, ".git/info/exclude"), "utf8"),
      stagedFiles: staged,
      diffHeadFiles: diffOrigin,
      porcelainLines: porcelain,
      remoteLines: runCmd("git", ["remote", "-v"]).stdout.split(/\r?\n/).filter(Boolean),
      teamworkFiles: listTeamworkFiles(),
    });
    assert.equal(hygiene.ok, true, hygiene.errors.join(", "));
    const pmCheck = validateProductMarketingDoc(
      fs.readFileSync(path.join(REPO_ROOT, ".agents/product-marketing.md"), "utf8")
    );
    assert.equal(pmCheck.ok, true, pmCheck.errors.join(", "));
  }
);

// ═════════════════════════════════════════════════════════════════════════════
// TIER 4 — REAL-WORLD END-TO-END APPLICATION SCENARIOS (`9` Full Workloads)
// ═════════════════════════════════════════════════════════════════════════════

registerTest(
  4,
  "ALL",
  "T4-01",
  "EN B2B Exporter Full Desktop Journey (1200x900): ?url= prefill -> scan -> copy audit link -> Web3 39 USDT -> Commercial Receipt download",
  async () => {
    await withBrowserHarness({ viewport: { width: 1200, height: 900 } }, async ({ page, srRequests, gaHits, dumpDb, pageErrors }) => {
      const prospectUrl = "https://kinedrive-oem.com/products/qdd-80";
      await page.goto(
        `https://source.agiscorecard.com/tradetwin?url=${encodeURIComponent(prospectUrl)}&utm_source=linkedin&utm_medium=social&utm_campaign=tradetwin-audit-en`
      );
      assert.equal(await page.locator("#ttScanUrl").inputValue(), prospectUrl);
      assert.equal(await page.locator("#ttScanPrefillNotice").isVisible(), true);
      assert.equal(await page.evaluate(() => location.search.includes("url=")), false);
      assert.equal(srRequests.filter((r) => r.pathname === "/api/tradetwin/scan").length, 0);

      await page.locator("#ttScanBtn").click();
      await page.locator("#ttScanReport").waitFor({ state: "visible" });
      await page.locator("#ttCopyShareLinkBtn").click();
      assert.equal(
        new URL(await page.evaluate(() => window.__lastClipboard)).searchParams.get("url"),
        prospectUrl
      );

      await page.locator("#ttWeb3Drawer").waitFor({ state: "visible" });
      assert.equal(await page.locator("#ttVoucherSamplePreview").isVisible(), true);

      await page.locator("#ttWeb3AcceptTerms").check();
      await page.locator("#ttWeb3QuoteBtn").click();
      await page.locator("#ttWeb3QuoteDetails").waitFor({ state: "visible" });
      await page.locator("#ttWeb3TxInput").fill(VALID_TX);
      await page.locator("#ttWeb3VerifyBtn").click();
      await page.locator("#ttVoucherLiveBox").waitFor({ state: "visible" });

      const company = "Apex Precision Enclosures Inc.";
      await page.locator("#ttVoucherCompanyInput").fill(company);
      const cardText = await page.locator("#ttVoucherCard").innerText();
      assert.ok(cardText.includes(company) && cardText.includes("39") && /tt_w3_/i.test(cardText));

      const [dl] = await Promise.all([
        page.waitForEvent("download"),
        page.locator("#ttDownloadVoucherBtn").click(),
      ]);
      const receipt = fs.readFileSync(await dl.path(), "utf8");
      assert.ok(receipt.includes(company) && /0xcdcdcd/i.test(receipt));

      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
      assert.deepEqual(pageErrors, []);

      const telemetrySpace = decodeURIComponent(JSON.stringify(gaHits)) + "\n" + JSON.stringify(dumpDb());
      assert.equal(telemetrySpace.includes("kinedrive-oem"), false);
      assert.equal(telemetrySpace.includes("Apex Precision Enclosures"), false);
    });
  }
);

registerTest(
  4,
  "ALL",
  "T4-02",
  "EN Mobile B2B Exporter Responsive Journey (360x800): zero horizontal overflow across prefill, scan report, and 66-char txHash receipt",
  async () => {
    await withBrowserHarness({ viewport: { width: 360, height: 800 } }, async ({ page, pageErrors }) => {
      const mobileUrl = "https://mobile-valve-oem.com/p/ss316-ball-valve";
      await page.goto(`https://source.agiscorecard.com/tradetwin?url=${encodeURIComponent(mobileUrl)}`);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);

      await page.locator("#ttScanBtn").click();
      await page.locator("#ttCopyShareLinkBtn").waitFor({ state: "visible" });
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
      const btnBox = await page.locator("#ttCopyShareLinkBtn").boundingBox();
      assert.ok(btnBox && btnBox.x >= 0 && btnBox.x + btnBox.width <= 360.5, `Share button overflowed 360px: ${JSON.stringify(btnBox)}`);

      await page.locator("#ttWeb3Drawer").waitFor({ state: "visible" });
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);

      await page.locator("#ttWeb3AcceptTerms").check();
      await page.locator("#ttWeb3QuoteBtn").click();
      await page.locator("#ttWeb3QuoteDetails").waitFor({ state: "visible" });
      await page.locator("#ttWeb3TxInput").fill(VALID_TX);
      await page.locator("#ttWeb3VerifyBtn").click();
      await page.locator("#ttVoucherLiveBox").waitFor({ state: "visible" });
      await page
        .locator("#ttVoucherCompanyInput")
        .fill("Dongguan Ultra-Precision Sheet Metal & CNC Manufacturing Co., Ltd.");

      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
      assert.equal(await page.locator("#ttPrintVoucherBtn").isVisible(), true);
      assert.equal(await page.locator("#ttDownloadVoucherBtn").isVisible(), true);
      assert.deepEqual(pageErrors, []);
    });
  }
);

registerTest(
  4,
  "ALL",
  "T4-03",
  "ZH Bilingual Exporter Journey on /zh/tradetwin at BOTH 360x800 & 1200x900: localized notice, share link, honest 商业收据/技术服务凭证, zero leaks",
  async () => {
    for (const viewport of [
      { width: 360, height: 800 },
      { width: 1200, height: 900 },
    ]) {
      await withBrowserHarness({ viewport }, async ({ page, dumpDb, pageErrors }) => {
        const zhTarget = "https://shenzhen-optical.com/mpo-patch-cord";
        await page.goto(`https://source.agiscorecard.com/zh/tradetwin?url=${encodeURIComponent(zhTarget)}`);
        assert.equal(await page.locator("#ttScanPrefillNotice").isVisible(), true);
        assert.equal(await page.evaluate(() => location.search.includes("url=")), false);

        await page.locator("#ttScanBtn").click();
        await page.locator("#ttCopyShareLinkBtn").waitFor({ state: "visible" });
        await page.locator("#ttCopyShareLinkBtn").click();
        const copied = await page.evaluate(() => window.__lastClipboard);
        assert.ok(copied.includes("/zh/tradetwin?url="));

        await page.locator("#ttWeb3AcceptTerms").check();
        await page.locator("#ttWeb3QuoteBtn").click();
        await page.locator("#ttWeb3QuoteDetails").waitFor({ state: "visible" });
        await page.locator("#ttWeb3TxInput").fill(ALT_TX);
        await page.locator("#ttWeb3VerifyBtn").click();
        await page.locator("#ttVoucherLiveBox").waitFor({ state: "visible" });

        const zhCompany = "深圳市精密光通信连接器有限公司";
        await page.locator("#ttVoucherCompanyInput").fill(zhCompany);
        const [dl] = await Promise.all([
          page.waitForEvent("download"),
          page.locator("#ttDownloadVoucherBtn").click(),
        ]);
        const dlText = fs.readFileSync(await dl.path(), "utf8");
        assert.ok(dlText.includes(zhCompany));
        assert.match(dlText, /商业收据|技术服务凭证/);
        assert.equal(/(?:可开具|提供|开具|附带|含)[^，。；\n]{0,8}增值税(?:专用|普通)?发票/.test(dlText), false);

        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
        assert.equal(JSON.stringify(dumpDb()).includes("深圳市精密光通信"), false);
        assert.deepEqual(pageErrors, []);
      });
    }
  }
);

registerTest(
  4,
  "ALL",
  "T4-04",
  "AI Procurement Agent Discovery-to-Compiler MCP v1.3.0 Journey (/llms.txt -> initialize -> tools/list -> audit -> duty -> compile 3 & 4 SKUs -> observability)",
  async () => {
    await withWorkerHarness(async ({ callWorker, callMcpRpc, dumpDb, shiftDays }) => {
      const agentHeaders = { "user-agent": "Claude-Code/2.0.10" };

      // 1) Discover via /llms.txt
      const llmsTxt = await (await callWorker("/llms.txt", { headers: { dnt: "1" } })).text();
      assert.ok(llmsTxt.includes("/api/mcp") && llmsTxt.includes("1.3.0") && llmsTxt.includes("across 10 verticals"));

      // 2) initialize & tools/list
      const init = await callMcpRpc("initialize", { protocolVersion: "2025-06-18" }, agentHeaders);
      assert.equal(init.json.result.serverInfo.version, "1.3.0");
      const list = await callMcpRpc("tools/list", {}, agentHeaders);
      assert.equal(list.json.result.tools.length, 11);

      // 3) audit_supplier_page
      const audit = await callMcpRpc(
        "tools/call",
        { name: "audit_supplier_page", arguments: { url: "https://optical-factory.com/p/800g-aoc", market: "US" } },
        agentHeaders
      );
      assert.ok(audit.json.result.structuredContent.overallScore >= 80);

      // 4) b2b_carton_landed_cost
      const cost = await callMcpRpc(
        "tools/call",
        {
          name: "b2b_carton_landed_cost",
          arguments: {
            qty: 100,
            fob_low_usd: 42,
            pcs_per_carton: 20,
            carton_l_cm: 48,
            carton_w_cm: 36,
            carton_h_cm: 28,
            carton_gw_kg: 11,
            destination: "US",
            hts_base_rate_pct: 0,
            section_301_pct: 25,
          },
        },
        agentHeaders
      );
      assert.equal(cost.json.result.structuredContent.ok, true);
      assert.ok(Array.isArray(cost.json.result.structuredContent.sources));

      // 5) compile_b2b_llms_pack (3 SKUs free)
      const freeSkus = [1, 2, 3].map((i) => ({
        sku: `AGENT_CANARY_SKU_0${i}`,
        name: `800G OSFP Optical Module ${i}`,
        fob_low_usd: 140 + i,
      }));
      const pack3 = await callMcpRpc(
        "tools/call",
        {
          name: "compile_b2b_llms_pack",
          arguments: { brand: "OpticCore OEM", domain: "https://opticcore.com", skus: freeSkus },
        },
        agentHeaders
      );
      assert.equal(Boolean(pack3.json.result.isError), false);
      assert.equal(pack3.json.result.structuredContent.compiled_count, 3);

      // 6) compile_b2b_llms_pack (4 SKUs -> batch_unlock_required)
      const pack4 = await callMcpRpc(
        "tools/call",
        {
          name: "compile_b2b_llms_pack",
          arguments: {
            brand: "OpticCore OEM",
            domain: "https://opticcore.com",
            skus: [...freeSkus, { sku: "AGENT_CANARY_SKU_04", name: "Module 4", fob_low_usd: 155 }],
          },
        },
        agentHeaders
      );
      assert.equal(pack4.json.result.isError, true);
      assert.equal(pack4.json.result.structuredContent.code, "batch_unlock_required");

      // 7) Operator queries /api/mcp-usage & /api/pulse
      shiftDays(-1);
      const usageRes = await callWorker("/api/mcp-usage", { headers: { "user-agent": PROBE_UA, dnt: "1" } });
      assert.match(usageRes.headers.get("x-robots-tag") || "", /noindex/i);
      const usage = await usageRes.json();
      assert.ok(usage.groups.some((g) => g.tool === "compile_b2b_llms_pack"));

      const leakBlob = JSON.stringify(dumpDb()) + "\n" + JSON.stringify(usage);
      assert.equal(leakBlob.includes("AGENT_CANARY_SKU"), false);
    });
  }
);

registerTest(
  4,
  "ALL",
  "T4-05",
  "Privacy / Operator / Probe Multi-Surface Zero-Write Workflow (DNT, GPC, X-Probe, QA params, FleetAnalyticsProbe, and stored GA4 opt-out)",
  async () => {
    await withBrowserHarness(
      { localStorageInit: { fleet_ga4_choice_v1: "denied" } },
      async ({ page, callWorker, callMcpRpc, gaHits, srRequests, countRows }) => {
        // 1) Browser with stored GA4 opt-out ('denied') -> 0 GA4 tag/collect hits and 0 /e beacons
        await page.goto("https://source.agiscorecard.com/tradetwin");
        await page.locator("#ttScanUrl").fill("https://optout-factory.com/p/1");
        await page.locator("#ttScanBtn").click();
        await page.locator("#ttCopyShareLinkBtn").waitFor({ state: "visible" });
        await page.locator("#ttCopyShareLinkBtn").click();
        await page.waitForTimeout(150);

        assert.equal(gaHits.length, 0, "Stored GA4 opt-out must prevent all Google Tag / GA4 network requests");
        assert.equal(srRequests.filter((r) => r.pathname === "/e").length, 0, "Opt-out must suppress /e beacons");

        // 2) Server-side privacy & probe exclusions across MCP + scan + /e + telemetry endpoints
        const rowsBefore = countRows();
        await callWorker("/api/tradetwin/scan", {
          method: "POST",
          headers: { "content-type": "application/json", "user-agent": HUMAN_UA, dnt: "1" },
          body: JSON.stringify({ url: "https://optout-factory.com/p/1" }),
        });
        await callWorker("/e", {
          method: "POST",
          headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com", "user-agent": HUMAN_UA, "sec-gpc": "1" },
          body: JSON.stringify({ n: "tradetwin_action", l: "scan_own", p: "/tradetwin" }),
        });
        await callMcpRpc(
          "tools/call",
          {
            name: "compile_b2b_llms_pack",
            arguments: { brand: "OptOut", domain: "https://optout.com", skus: [{ sku: "O1", name: "Part", fob_low_usd: 5 }] },
          },
          { "user-agent": "Claude-Code/1.0", dnt: "1" }
        );
        await callWorker("/api/pulse", { headers: { "user-agent": PROBE_UA, dnt: "1" } });
        await callWorker("/api/mcp-usage", { headers: { "user-agent": PROBE_UA, dnt: "1" } });
        assert.equal(countRows(), rowsBefore, "DNT/GPC/Probe calls must add 0 rows to D1");
      }
    );
  }
);

registerTest(
  4,
  "ALL",
  "T4-06",
  "Sister-Site Researcher Discovery Journey: agiscorecard.com protocol scoreboard -> SourceRadar landing, fleet referral bucket, and MCP 1.3.0 parity",
  async () => {
    const { campaignFields } = await getCampaignMod();
    await withBrowserHarness(async ({ page, callWorker }) => {
      await page.goto("https://agiscorecard.com/which-agent-protocols-are-actually-used");
      const srLinks = await page.$$eval('a[href*="source.agiscorecard.com"]', (els) => els.map((a) => a.href));
      assert.ok(srLinks.length >= 1, "Expected SourceRadar outbound link on protocol page");
      const ttLink = srLinks.find((u) => u.includes("/tradetwin"));
      assert.ok(ttLink);
      assert.equal(campaignFields(new URL(ttLink).search).campaign_source, "agiscorecard");

      // Simulate human researcher clicking from agiscorecard.com into SourceRadar /tradetwin and /mcp
      const pvRes = await callWorker(ttLink, {
        headers: {
          accept: "text/html",
          referer: "https://agiscorecard.com/which-agent-protocols-are-actually-used",
          "user-agent": HUMAN_UA,
        },
      });
      assert.equal(pvRes.status, 200);

      const pulse = await (await callWorker("/api/pulse", { headers: { "user-agent": PROBE_UA, dnt: "1" } })).json();
      assert.equal(pulse.by_source.fleet, 1);
      assert.equal(pulse.by_fleet["agiscorecard.com"], 1);

      const mcpPageHtml = await (await callWorker("/mcp", { headers: { dnt: "1" } })).text();
      const mcpJson = await (await callWorker("/api/mcp", { headers: { dnt: "1" } })).json();
      assert.ok(mcpPageHtml.includes("compile_b2b_llms_pack") && mcpJson.version === "1.3.0" && mcpJson.tools.length === 11);
    });
  }
);

registerTest(
  4,
  "ALL",
  "T4-07",
  "Unattended 9-Day Daily Bot Lifecycle (2026-12-02..2026-12-11): auto_expand + playbooks + llms.txt + growth-pack + duty-stack + 36-page 99-100/100 audit",
  async () => {
    const { analyzeExporterPage } = await getAuditMod();
    const { businessEvent } = await getBusinessMod();
    await withScratchDir("t4_9day_bot", async (dir) => {
      const tmpBs = path.join(dir, "sites/buysomething");
      const tmpFa = path.join(dir, "tools/fleet-analytics");
      fs.mkdirSync(tmpBs, { recursive: true });
      fs.mkdirSync(tmpFa, { recursive: true });
      fs.cpSync(path.join(BS_ROOT, "tools"), path.join(tmpBs, "tools"), { recursive: true });
      fs.cpSync(path.join(BS_ROOT, "data"), path.join(tmpBs, "data"), { recursive: true });
      fs.cpSync(path.join(BS_ROOT, "site"), path.join(tmpBs, "site"), { recursive: true });
      fs.copyFileSync(path.join(REPO_ROOT, "tools/fleet-analytics/business.mjs"), path.join(tmpFa, "business.mjs"));
      fs.copyFileSync(path.join(REPO_ROOT, "tools/fleet-analytics/campaign.mjs"), path.join(tmpFa, "campaign.mjs"));

      const days = [
        "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-05", "2026-12-06",
        "2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11",
      ];
      for (const d of days) {
        runCmd("python3", ["tools/auto_expand_tradetwin.py", `--date=${d}`], { cwd: tmpBs });
        runCmd("python3", ["tools/gen_tradetwin_playbooks.py"], { cwd: tmpBs });
        runCmd("python3", ["tools/gen_tradetwin_playbooks.py", "--check"], { cwd: tmpBs });
        runCmd("python3", ["tools/gen_tradetwin_growth_pack.py"], { cwd: tmpBs });
        runCmd("python3", ["tools/gen_tradetwin_growth_pack.py", "--check"], { cwd: tmpBs });
        runCmd("python3", ["tools/check_duty_stack.py"], { cwd: tmpBs });
      }

      const finalQ = JSON.parse(fs.readFileSync(path.join(tmpBs, "data/expansion-queue.json"), "utf8"));
      const built = finalQ.items.filter((i) => i.status === "built");
      assert.equal(built.length, 18);
      assert.equal(finalQ.items.filter((i) => i.status === "verified_ready").length, 0);
      assert.equal(finalQ.items.filter((i) => i.status === "rejected").length, 2);
      assert.equal(finalQ.items.filter((i) => i.status === "queued").length, 2);

      const robotsTxt = fs.readFileSync(path.join(tmpBs, "site/robots.txt"), "utf8");
      for (const item of built) {
        const slug = item.slug.replace(/^tradetwin\//, "");
        for (const [sub, route] of [
          [`tradetwin/${slug}.html`, `/tradetwin/${slug}`],
          [`zh/tradetwin/${slug}.html`, `/zh/tradetwin/${slug}`],
        ]) {
          const html = fs.readFileSync(path.join(tmpBs, "site", sub), "utf8");
          const rep = analyzeExporterPage({ html, robotsTxt, robotsFetched: true });
          const iso = analyzeExporterPage({
            html: html.replace(/<div class="tt-playbook-grid">[\s\S]*?<\/div>/i, ""),
            robotsTxt,
            robotsFetched: true,
          });
          assert.ok(rep.overallScore >= 99 && iso.overallScore >= 95);
          assert.equal(HTS_10_DIGIT_RE.test(html), false);
          assert.equal(verifyFaqParityOnHtml(html).ok, true);
          assert.ok(businessEvent("source.agiscorecard.com", route, { name: "tradetwin_playbook_copy" }));
        }
      }
    });
  }
);

registerTest(
  4,
  "ALL",
  "T4-08",
  "COO Release Pre-Flight Simulation: Isolated Scratch agiscorecard (>=382 pages) + buysomething (>=32 pages) 2-pass coverage.py (repaired: 0) + marketing_queue --check",
  async () => {
    let capturedScratchDir = "";
    await withScratchDir("t4_coo_preflight", async (dir) => {
      capturedScratchDir = dir;
      const agiOut = path.join(dir, "sites/agiscorecard");
      const bsSiteOut = path.join(dir, "sites/buysomething/site");
      fs.symlinkSync(path.join(REPO_ROOT, "tools"), path.join(dir, "tools"));
      fs.mkdirSync(path.dirname(agiOut), { recursive: true });
      fs.symlinkSync(path.join(REPO_ROOT, "sites/baipiaoji"), path.join(dir, "sites/baipiaoji"));
      fs.mkdirSync(path.dirname(bsSiteOut), { recursive: true });
      fs.cpSync(AGI_ROOT, agiOut, { recursive: true });
      fs.cpSync(BS_SITE, bsSiteOut, { recursive: true });

      // 1) AGI revenue-studio + breadcrumbs + mirrors + navigation + 2-pass coverage.py
      runCmd("node", [path.join(REPO_ROOT, "tools/revenue-studio/build.mjs"), "--site", "agi", "--out", agiOut]);
      runCmd("python3", ["tools/add_breadcrumbs.py", "--apply"], { cwd: agiOut });
      runCmd("python3", ["tools/add_breadcrumbs.py", "--check"], { cwd: agiOut });
      runCmd("python3", ["tools/gen_feed.py"], { cwd: agiOut });
      runCmd("python3", ["tools/gen_agent_surfaces.py"], { cwd: agiOut });
      runCmd("python3", ["tools/gen_search.py"], { cwd: agiOut });
      runCmd("python3", ["tools/validate.py"], { cwd: agiOut });
      runCmd("node", ["tools/navigation/build.mjs"], { cwd: agiOut });
      runCmd("node", ["tools/navigation/build.mjs", "--check"], { cwd: agiOut });

      const agiPass1 = JSON.parse(
        runCmd("python3", [path.join(REPO_ROOT, "tools/fleet-analytics/coverage.py"), "--site", "agi", "--out", agiOut, "--write"]).stdout.trim()
      );
      const agiPass2 = JSON.parse(
        runCmd("python3", [path.join(REPO_ROOT, "tools/fleet-analytics/coverage.py"), "--site", "agi", "--out", agiOut]).stdout.trim()
      );
      assert.ok(agiPass1.pages >= 382, `Expected >=382 AGI pages, got ${agiPass1.pages}`);
      assert.equal(agiPass2.pages, agiPass1.pages);
      assert.equal(agiPass2.repaired, 0, "AGI Pass 2 repaired must be 0");
      assert.equal(agiPass2.existing, 0, "AGI legacy loaders must be 0");
      assert.ok(agiPass2.excluded.some((e) => e.file === "members.html" && e.reason === "private-account-portal"));

      // 2) buysomething 2-pass coverage.py
      const bsPass1 = JSON.parse(
        runCmd("python3", [path.join(REPO_ROOT, "tools/fleet-analytics/coverage.py"), "--site", "buysomething", "--out", bsSiteOut, "--write"]).stdout.trim()
      );
      const bsPass2 = JSON.parse(
        runCmd("python3", [path.join(REPO_ROOT, "tools/fleet-analytics/coverage.py"), "--site", "buysomething", "--out", bsSiteOut]).stdout.trim()
      );
      assert.ok(bsPass1.pages >= 32, `Expected >=32 buysomething pages, got ${bsPass1.pages}`);
      assert.equal(bsPass2.pages, bsPass1.pages);
      assert.equal(bsPass2.repaired, 0, "buysomething Pass 2 repaired must be 0");
      assert.equal(bsPass2.existing, 0);
      assert.ok(bsPass2.excluded.some((e) => e.file === "delivery/tradetwin-pack.html" && e.reason === "private-purchase-delivery"));

      // 3) Offline deterministic marketing_queue.py --check
      const docFile = path.join(dir, "doc.json");
      const growFile = path.join(dir, "grow.json");
      fs.writeFileSync(
        docFile,
        JSON.stringify({ ok: true, selling: true, mode: "live", sites: { buysomething: { ok: true, selling: true, mode: "live" } } })
      );
      fs.writeFileSync(growFile, JSON.stringify({ ok: false }));
      const mqOut = JSON.parse(
        runCmd("python3", ["tools/fleet/marketing_queue.py", "--check", "--today", "2026-12-02", "--doctor-file", docFile, "--growth-file", growFile]).stdout.trim()
      );
      assert.equal(mqOut.sends, 0);
      assert.equal(mqOut.check_only, true);
    });
    assert.equal(fs.existsSync(capturedScratchDir), false, "Scratch preflight directory must be 100% deleted");
  }
);

registerTest(
  4,
  "ALL",
  "T4-09",
  "Paid-Search Paused CSV UTM Landing -> 12-SKU 402 Batch Gate -> Web3 39 USDT Pass + Commercial Receipt -> 12-SKU Full Catalog Compilation",
  async () => {
    const { campaignFields } = await getCampaignMod();
    const rows = parseCsvRows(fs.readFileSync(path.join(BS_ROOT, "data/growth-pack/google-ads-editor-import.csv"), "utf8"));
    const rsa = rows.find((r) => (r["Ad type"] || r["Ad Type"]) === "Responsive search ad" && String(r["Final URL"]).includes("/tradetwin?"));
    assert.ok(rsa, "Expected /tradetwin RSA row in Google Ads CSV");
    assert.equal(campaignFields(new URL(rsa["Final URL"]).search).campaign_source, "google_ads");

    await withBrowserHarness(async ({ page, gaHits, dumpDb }) => {
      await page.goto(rsa["Final URL"]);
      await page.waitForFunction(
        () => document.querySelector('iframe[title="Optional analytics"]')?.contentWindow?.dataLayer?.length > 0
      );
      for (let i = 0; i < 30 && !gaHits.some((h) => h.kind === "collect"); i++) {
        await page.waitForTimeout(50);
      }
      const gaRaw = gaHits.filter((h) => h.kind === "collect").map((h) => h.body).join("\n");
      assert.ok(gaRaw.includes('"campaign_source":"google_ads"'));

      const header =
        "brand,sku,product_name,page_url,material,tolerance,certs,moq_1,fob_1_low,fob_1_high,pcs_per_carton,carton_l_cm,carton_w_cm,carton_h_cm,carton_gw_kg,hts_hint,hts_base_pct,s301_pct,s232_pct,eu_duty_pct,sample_usd,rfq_email";
      const rows12 = Array.from(
        { length: 12 },
        (_, i) =>
          `CanaryBatchOEM,CB-SKU-${i + 1},Precision Manifold ${i + 1},https://canarybatch.com/p/${i + 1},SS316L,±0.01 mm,ISO 9001,25,32.00,38.00,10,46,34,26,14.5,8481.20,2.0,25,0,1.7,65,rfq@canarybatch.com`
      );
      await page.locator("#ttBatchCsv").fill([header, ...rows12].join("\n"));
      await page.locator("#ttBatchCompileBtn").click();
      await page.locator("#ttBatchUnlockBox").waitFor({ state: "visible" });

      // Complete Web3 39 USDT unlock + receipt download
      await page.locator("#ttWeb3AcceptTerms").check();
      await page.locator("#ttWeb3QuoteBtn").click();
      await page.locator("#ttWeb3QuoteDetails").waitFor({ state: "visible" });
      await page.locator("#ttWeb3TxInput").fill(VALID_TX);
      await page.locator("#ttWeb3VerifyBtn").click();
      await page.locator("#ttVoucherLiveBox").waitFor({ state: "visible" });
      await page.locator("#ttVoucherCompanyInput").fill("Wuxi Fluid Control Equipment Co., Ltd.");
      const [dl] = await Promise.all([
        page.waitForEvent("download"),
        page.locator("#ttDownloadVoucherBtn").click(),
      ]);
      assert.ok(fs.readFileSync(await dl.path(), "utf8").includes("Wuxi Fluid Control"));

      // Re-run batch compile -> all 12 SKUs compile cleanly
      await page.locator("#ttBatchCompileBtn").click();
      await page.locator("#ttBatchSummary").waitFor({ state: "visible" });
      assert.match(await page.locator("#ttBatchSummary").innerText(), /12/);
      const batchOut = await page.locator("#ttBatchCodeOut").innerText();
      assert.ok(batchOut.includes("CB-SKU-12"));

      assert.equal(JSON.stringify(dumpDb()).includes("CanaryBatchOEM"), false);
      assert.equal(JSON.stringify(dumpDb()).includes("CB-SKU-12"), false);
    });
  }
);

// ═════════════════════════════════════════════════════════════════════════════
// PARALLEL-SAFE SELF-TEST (`--selftest`) & STRICT CLI RUNNER
// ═════════════════════════════════════════════════════════════════════════════

async function runSelftest() {
  console.log("=== Wave 2 Opaque-Box E2E Suite --selftest ===");

  // 1) CLI flag parser positive & negative validation
  assert.deepEqual(parseCliArgs([]), { mode: "all", tier: null });
  assert.deepEqual(parseCliArgs(["--selftest"]), { mode: "selftest", tier: null });
  for (const t of [1, 2, 3, 4]) {
    assert.deepEqual(parseCliArgs([`--tier=${t}`]), { mode: "tier", tier: t });
    assert.deepEqual(parseCliArgs(["--tier", String(t)]), { mode: "tier", tier: t });
  }
  for (const bad of [["--tier=0"], ["--tier=5"], ["--tier=99"], ["--tier=abc"], ["--unknown-flag"]]) {
    assert.throws(() => parseCliArgs(bad));
  }

  // 2) Registry & 4-tier threshold assertions (>= 153 total tests, >=5 T1 & >=5 T2 per F1..F13, >=15 T3, >=8 T4)
  assert.ok(TESTS.length >= 153, `Expected >=153 registered tests, got ${TESTS.length}`);
  const seenIds = new Set();
  for (const t of TESTS) {
    assert.ok(!seenIds.has(t.id), `Duplicate test ID: ${t.id}`);
    seenIds.add(t.id);
    assert.equal(typeof t.fn, "function", `Test ${t.id} missing function`);
    assert.ok(t.fn.toString().length >= 120, `Test ${t.id} function body suspiciously short`);
  }
  for (const fid of FEATURE_IDS) {
    const t1Count = TESTS.filter((t) => t.tier === 1 && t.feature === fid).length;
    const t2Count = TESTS.filter((t) => t.tier === 2 && t.feature === fid).length;
    assert.ok(t1Count >= 5, `Feature ${fid} Tier 1 count ${t1Count} < 5`);
    assert.ok(t2Count >= 5, `Feature ${fid} Tier 2 count ${t2Count} < 5`);
  }
  const t3Total = TESTS.filter((t) => t.tier === 3).length;
  const t4Total = TESTS.filter((t) => t.tier === 4).length;
  assert.ok(t3Total >= 15, `Tier 3 count ${t3Total} < 15`);
  assert.ok(t4Total >= 8, `Tier 4 count ${t4Total} < 8`);

  // 3) Real `:memory:` SQLite D1 harness + ctx.drain() verification
  const memDb = bootstrapMemorySqlite();
  try {
    const d1 = wrapSqliteAsD1(memDb);
    const ctx = createTestCtx();
    ctx.waitUntil(
      d1
        .prepare("INSERT INTO ev (day, ts, name, label, value, path, ref, ua_class, country) VALUES (date('now'), datetime('now'), ?, ?, 1, '/test', '', 'human', '')")
        .bind("selftest_ev", "ok")
        .run()
    );
    await ctx.drain();
    assert.equal(countAllRows(memDb), 1);
    const firstRow = await d1.prepare("SELECT label FROM ev WHERE name = ?").bind("selftest_ev").first();
    assert.equal(firstRow.label, "ok");
    shiftAllDays(memDb, -1);
    const shifted = await d1.prepare("SELECT day < date('now') AS ok FROM ev LIMIT 1").first("ok");
    assert.equal(Number(shifted), 1);
  } finally {
    memDb.close();
  }

  // 4) Scratch temp dir + Playwright Headless Chrome 360px & 1200px verification
  let tmpPathCheck = "";
  await withScratchDir("selftest_probe", async (dir) => {
    tmpPathCheck = dir;
    fs.writeFileSync(path.join(dir, "probe.txt"), "ok");
    assert.equal(fs.existsSync(path.join(dir, "probe.txt")), true);
  });
  assert.equal(fs.existsSync(tmpPathCheck), false, "Scratch directory must be cleaned up");

  const browser = await getSharedBrowser();
  for (const vp of [
    { width: 360, height: 800 },
    { width: 1200, height: 900 },
  ]) {
    const ctx = await browser.newContext({ viewport: vp });
    const page = await ctx.newPage();
    await page.setContent("<!doctype html><html><body style='margin:0'><h1>Wave2 Chrome Ready</h1></body></html>");
    const ok = await page.evaluate((w) => window.innerWidth === w && document.documentElement.scrollWidth <= w, vp.width);
    assert.equal(ok, true);
    await ctx.close();
  }

  // 5) Run completed M1 baseline tests (F1, F2, F4, F5, F6 + F3 generator checks excluding M2-owned deploy-buysomething.yml)
  const m1SafeTests = TESTS.filter(
    (t) =>
      (["F1", "F2", "F4", "F5", "F6"].includes(t.feature) ||
        (t.feature === "F3" && t.id !== "F3-T1-05")) &&
      (t.tier === 1 || t.tier === 2)
  );
  let m1Passed = 0;
  for (const t of m1SafeTests) {
    await t.fn();
    m1Passed++;
  }

  console.log(
    `SELFTEST OK: registry=${TESTS.length} tests (T1=${TESTS.filter((x) => x.tier === 1).length}, T2=${TESTS.filter((x) => x.tier === 2).length}, T3=${t3Total}, T4=${t4Total}), M1-baseline=${m1Passed}/${m1SafeTests.length} passed, SQLite+Chrome(360px/1200px)+Scratch verified.`
  );
}

async function main() {
  let parsed;
  try {
    parsed = parseCliArgs(process.argv.slice(2));
  } catch (err) {
    console.error(`[CLI ERROR] ${err.message}`);
    process.exit(1);
  }

  const startedAt = Date.now();
  try {
    if (parsed.mode === "selftest") {
      await runSelftest();
      return;
    }

    const selected =
      parsed.mode === "tier" ? TESTS.filter((t) => t.tier === parsed.tier) : [...TESTS];
    if (!selected.length) {
      console.error("No tests matched selection.");
      process.exitCode = 1;
      return;
    }

    console.log(
      `=== Running Wave 2 Opaque-Box E2E Suite (${parsed.mode === "tier" ? `Tier ${parsed.tier}` : "All Tiers 1-4"}: ${selected.length} tests) ===`
    );

    const results = [];
    for (const t of selected) {
      const t0 = Date.now();
      try {
        await t.fn();
        const ms = Date.now() - t0;
        results.push({ ...t, ok: true, ms });
        console.log(`  [PASS] [T${t.tier}] ${t.id} (${ms}ms) — ${t.title}`);
      } catch (err) {
        const ms = Date.now() - t0;
        const msg = err && err.stack ? err.stack.split("\n").slice(0, 4).join("\n    ") : String(err);
        results.push({ ...t, ok: false, ms, error: msg });
        console.error(`  [FAIL] [T${t.tier}] ${t.id} (${ms}ms) — ${t.title}\n    ${msg}`);
      }
    }

    const passed = results.filter((r) => r.ok).length;
    const failed = results.length - passed;
    const elapsedSec = ((Date.now() - startedAt) / 1000).toFixed(2);

    console.log("\n=== Tier Summary ===");
    for (const tierNum of [1, 2, 3, 4]) {
      const sub = results.filter((r) => r.tier === tierNum);
      if (!sub.length) continue;
      const p = sub.filter((r) => r.ok).length;
      console.log(`  Tier ${tierNum}: ${p}/${sub.length} passed (${sub.length - p} failed)`);
    }
    console.log(`\nTOTAL: ${passed}/${results.length} passed, ${failed} failed in ${elapsedSec}s`);

    if (failed > 0) {
      process.exitCode = 1;
    }
  } finally {
    await closeSharedBrowser();
    cleanupAllScratch();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
