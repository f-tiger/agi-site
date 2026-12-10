#!/usr/bin/env node
/**
 * Atomic Cross-Repo Verified EU Battery DPP Feed Synchronizer for getecoback.com
 *
 * Fetches verified Pro-tier SMB EU Battery Passports (Regulation (EU) 2023/1542) from:
 *   https://siteready.agiscorecard.com/api/public/verified-dpp-feed
 *
 * Guarantees:
 * 1. Hard 6,000ms AbortController timeout & HTTPS-only SSRF-safe URL validation.
 * 2. Strict entry validation: GS1 Modulo-10 14-digit GTIN check digit, positive capacity_kwh,
 *    positive integer cycle_life, non-empty chemistry, HTTPS `/01/` GS1 Digital Link URL,
 *    and HTTPS German storefront UTM URL.
 * 3. Defense-in-depth Tier-1 / listed / unicorn enterprise brand & domain rejection
 *    (EcoFlow, Anker, Sigenergy, Jackery, Bluetti, Zendure, BYD, Huawei, Tesla, etc.).
 * 4. Atomic write via same-directory temporary sibling file + `fs.renameSync`.
 *    On network timeout, HTTP error, or malformed root JSON, retains the last-known-good
 *    `verified-dpp-brands.json` untouched and returns `{ ok: false, retainedLastKnownGood: true, error }`.
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

export const DEFAULT_FEED_URL =
  "https://siteready.agiscorecard.com/api/public/verified-dpp-feed";
export const DEFAULT_OUTPUT_PATH = path.resolve(
  __dirname,
  "../data/verified-dpp-brands.json"
);
export const DEFAULT_TIMEOUT_MS = 6000;

/**
 * Hard enterprise domain & brand denylist (defense-in-depth mirror of SiteReady Negative ICP Mandate
 * + getecoback brand_veto.txt).
 */
export const ENTERPRISE_DENYLIST_DOMAINS = Object.freeze([
  "ecoflow.com",
  "anker.com",
  "ankersolix.com",
  "sigenergy.com",
  "jackery.com",
  "bluettipower.com",
  "bluettipower.eu",
  "zendure.com",
  "byd.com",
  "huawei.com",
  "sungrowpower.com",
  "growatt.com",
  "goodwe.com",
  "deyeinverter.com",
  "catl.com",
  "sonnen.de",
  "senec.com",
  "tesla.com",
  "bosch-ebike.com",
  "shimano.com",
  "giant-bicycles.com",
  "specialized.com",
]);

const ENTERPRISE_SUBSTRING_TOKENS = Object.freeze([
  "ecoflow",
  "ankersolix",
  "anker solix",
  "sigenergy",
  "思格",
  "jackery",
  "bluetti",
  "bluettipower",
  "zendure",
  "huawei",
  "sungrow",
  "growatt",
  "goodwe",
  "deyeinverter",
  "bosch-ebike",
  "bosch ebike",
  "bosch e-bike",
  "shimano",
  "giant-bicycles",
  "specialized",
]);

const ENTERPRISE_WORD_BOUNDARY_RE =
  /\b(?:ecoflow|anker|ankersolix|sigenergy|jackery|bluetti|bluettipower|zendure|byd|huawei|sungrow|sungrowpower|growatt|goodwe|deye|deyeinverter|catl|sonnen|senec|tesla|shimano|specialized)\b/i;

/**
 * Computes official GS1 Modulo-10 check digit for a 13-digit GTIN-14 data prefix.
 * Weights left-to-right on positions 0..12: [3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3].
 *
 * @param {string} data13
 * @returns {number}
 */
export function computeGs1Mod10CheckDigit(data13) {
  if (typeof data13 !== "string" || !/^\d{13}$/.test(data13)) {
    throw new Error("computeGs1Mod10CheckDigit requires exactly 13 ASCII digits.");
  }
  let sum = 0;
  for (let i = 0; i < 13; i += 1) {
    const digit = data13.charCodeAt(i) - 48;
    const weight = i % 2 === 0 ? 3 : 1;
    sum += digit * weight;
  }
  return (10 - (sum % 10)) % 10;
}

/**
 * Validates canonical 14-digit GTIN-14 format, non-zero rule, and GS1 Modulo-10 check digit.
 *
 * @param {unknown} gtin14
 * @returns {boolean}
 */
export function isValidGtin14(gtin14) {
  if (typeof gtin14 !== "string" || !/^\d{14}$/.test(gtin14)) {
    return false;
  }
  if (gtin14 === "00000000000000") {
    return false;
  }
  const expected = computeGs1Mod10CheckDigit(gtin14.slice(0, 13));
  const actual = gtin14.charCodeAt(13) - 48;
  return expected === actual;
}

/**
 * Blocks localhost and RFC1918/link-local IPv4 literals in public DPP / storefront URLs.
 *
 * @param {string} hostname
 * @returns {boolean}
 */
function isPrivateOrLocalHostname(hostname) {
  const host = String(hostname || "").trim().toLowerCase();
  if (!host || host === "localhost" || host.endsWith(".localhost") || host === "::1" || host === "[::1]") {
    return true;
  }
  const ipv4Match = host.match(/^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/);
  if (!ipv4Match) {
    return false;
  }
  const octets = ipv4Match.slice(1).map((n) => Number(n));
  if (octets.some((n) => n < 0 || n > 255)) {
    return true;
  }
  const [a, b] = octets;
  return (
    a === 127 ||
    a === 10 ||
    (a === 172 && b >= 16 && b <= 31) ||
    (a === 192 && b === 168) ||
    (a === 169 && b === 254) ||
    a === 0
  );
}

/**
 * Checks whether a brand name, model name, or URL belongs to a denylisted Tier-1 enterprise.
 *
 * @param {{ brand?: string; model?: string; dpp_public_url?: string; de_store_utm_url?: string }} item
 * @returns {boolean}
 */
export function isEnterpriseDenylistedEntry(item) {
  const brand = String(item?.brand ?? "").trim();
  const model = String(item?.model ?? "").trim();
  const combinedLower = `${brand} ${model}`.toLowerCase();

  for (const token of ENTERPRISE_SUBSTRING_TOKENS) {
    if (combinedLower.includes(token)) {
      return true;
    }
  }
  if (ENTERPRISE_WORD_BOUNDARY_RE.test(combinedLower)) {
    return true;
  }

  for (const rawUrl of [item?.dpp_public_url, item?.de_store_utm_url]) {
    if (typeof rawUrl !== "string" || !rawUrl.trim()) continue;
    try {
      const host = new URL(rawUrl).hostname.toLowerCase();
      for (const deniedDomain of ENTERPRISE_DENYLIST_DOMAINS) {
        if (host === deniedDomain || host.endsWith(`.${deniedDomain}`)) {
          return true;
        }
      }
      const hostLabels = host.split(".");
      if (hostLabels.some((lbl) => ENTERPRISE_WORD_BOUNDARY_RE.test(lbl))) {
        return true;
      }
    } catch {
      // URL validity is checked separately in validateFeedItem.
    }
  }
  return false;
}

/**
 * Validates and normalizes a single verified DPP feed entry.
 *
 * @param {unknown} raw
 * @returns {{ valid: true; item: Record<string, unknown> } | { valid: false; reason: string }}
 */
export function validateFeedItem(raw) {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return { valid: false, reason: "Entry must be a JSON object." };
  }

  const entry = /** @type {Record<string, unknown>} */ (raw);
  const brand = typeof entry.brand === "string" ? entry.brand.trim() : "";
  const model = typeof entry.model === "string" ? entry.model.trim() : "";
  const gtin14 = typeof entry.gtin14 === "string" ? entry.gtin14.trim() : "";
  const chemistry = typeof entry.chemistry === "string" ? entry.chemistry.trim() : "";
  const capacityKwh = entry.capacity_kwh;
  const cycleLife = entry.cycle_life;
  const dppPublicUrl =
    typeof entry.dpp_public_url === "string" ? entry.dpp_public_url.trim() : "";
  const deStoreUtmUrl =
    typeof entry.de_store_utm_url === "string" ? entry.de_store_utm_url.trim() : "";

  if (!brand) {
    return { valid: false, reason: "Missing or empty brand." };
  }
  if (!model) {
    return { valid: false, reason: "Missing or empty model." };
  }
  if (!isValidGtin14(gtin14)) {
    return {
      valid: false,
      reason: `Invalid GTIN-14 or GS1 Modulo-10 check digit: ${gtin14 || "<empty>"}.`,
    };
  }
  if (typeof capacityKwh !== "number" || !Number.isFinite(capacityKwh) || capacityKwh <= 0) {
    return { valid: false, reason: "capacity_kwh must be a finite positive number." };
  }
  if (typeof cycleLife !== "number" || !Number.isInteger(cycleLife) || cycleLife <= 0) {
    return { valid: false, reason: "cycle_life must be a positive integer." };
  }
  if (!chemistry) {
    return { valid: false, reason: "Missing or empty chemistry." };
  }

  let parsedDppUrl;
  try {
    parsedDppUrl = new URL(dppPublicUrl);
  } catch {
    return { valid: false, reason: "dpp_public_url is not a valid URL." };
  }
  if (
    parsedDppUrl.protocol !== "https:" ||
    isPrivateOrLocalHostname(parsedDppUrl.hostname) ||
    !parsedDppUrl.pathname.includes("/01/")
  ) {
    return {
      valid: false,
      reason: "dpp_public_url must be a public https:// GS1 Digital Link containing /01/.",
    };
  }

  let parsedStoreUrl;
  try {
    parsedStoreUrl = new URL(deStoreUtmUrl);
  } catch {
    return { valid: false, reason: "de_store_utm_url is not a valid URL." };
  }
  if (
    parsedStoreUrl.protocol !== "https:" ||
    isPrivateOrLocalHostname(parsedStoreUrl.hostname)
  ) {
    return {
      valid: false,
      reason: "de_store_utm_url must be a public https:// storefront URL.",
    };
  }

  if (
    isEnterpriseDenylistedEntry({
      brand,
      model,
      dpp_public_url: dppPublicUrl,
      de_store_utm_url: deStoreUtmUrl,
    })
  ) {
    return {
      valid: false,
      reason: `Enterprise denylist rejected brand/domain: ${brand}.`,
    };
  }

  return {
    valid: true,
    item: {
      brand,
      model,
      gtin14,
      capacity_kwh: Number(capacityKwh.toFixed(4)),
      cycle_life: cycleLife,
      chemistry,
      dpp_public_url: parsedDppUrl.toString(),
      de_store_utm_url: parsedStoreUrl.toString(),
    },
  };
}

/**
 * Validates root payload returned by `/api/public/verified-dpp-feed` and filters out any
 * invalid or enterprise-denylisted item while deduplicating by `gtin14`.
 *
 * @param {unknown} payload
 */
export function validateVerifiedDppFeedPayload(payload) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw new Error("Malformed feed root: expected JSON object.");
  }
  const root = /** @type {Record<string, unknown>} */ (payload);
  if (root.version !== undefined && root.version !== "1.0") {
    throw new Error(`Unsupported feed schema version: ${String(root.version)}.`);
  }
  if (!Array.isArray(root.items)) {
    throw new Error("Malformed feed root: items must be an array.");
  }

  const validItems = [];
  const rejectedItems = [];
  const seenGtins = new Set();

  root.items.forEach((rawEntry, index) => {
    const check = validateFeedItem(rawEntry);
    if (!check.valid) {
      rejectedItems.push({ index, reason: check.reason });
      return;
    }
    const gtin = /** @type {string} */ (check.item.gtin14);
    if (seenGtins.has(gtin)) {
      rejectedItems.push({ index, reason: `Duplicate GTIN-14 ${gtin}.` });
      return;
    }
    seenGtins.add(gtin);
    validItems.push(check.item);
  });

  return { validItems, rejectedItems };
}

/**
 * Atomically writes JSON content via a temporary sibling file + `fs.renameSync`.
 *
 * @param {string} targetPath
 * @param {Record<string, unknown>} data
 */
export function writeJsonAtomically(targetPath, data) {
  const resolvedTarget = path.resolve(targetPath);
  const dir = path.dirname(resolvedTarget);
  fs.mkdirSync(dir, { recursive: true });

  const tmpPath = path.join(
    dir,
    `.${path.basename(resolvedTarget)}.${process.pid}.${Date.now()}.${Math.random()
      .toString(16)
      .slice(2, 8)}.tmp`
  );
  const serialized = `${JSON.stringify(data, null, 2)}\n`;

  try {
    fs.writeFileSync(tmpPath, serialized, { encoding: "utf8", flag: "wx" });
    fs.renameSync(tmpPath, resolvedTarget);
  } catch (err) {
    try {
      if (fs.existsSync(tmpPath)) {
        fs.unlinkSync(tmpPath);
      }
    } catch {
      // Ignore cleanup errors
    }
    throw err;
  }
}

/**
 * Fetches, validates, and atomically writes `verified-dpp-brands.json`.
 * On network timeout, HTTP error, or malformed JSON, leaves any existing `outputPath`
 * completely untouched and returns `{ ok: false, retainedLastKnownGood: true, error }`.
 *
 * @param {{
 *   feedUrl?: string;
 *   outputPath?: string;
 *   timeoutMs?: number;
 *   fetchFn?: typeof fetch;
 *   nowIso?: string;
 * }} [options]
 */
export async function syncVerifiedDppFeed(options = {}) {
  const feedUrl =
    options.feedUrl || process.env.FEED_URL || DEFAULT_FEED_URL;
  const outputPath = path.resolve(
    options.outputPath || process.env.OUTPUT_PATH || DEFAULT_OUTPUT_PATH
  );
  const timeoutMs =
    typeof options.timeoutMs === "number" && options.timeoutMs > 0
      ? options.timeoutMs
      : Number(process.env.FEED_TIMEOUT_MS || DEFAULT_TIMEOUT_MS);
  const fetchImpl = options.fetchFn || globalThis.fetch;
  const syncedAt = options.nowIso || new Date().toISOString();

  if (typeof fetchImpl !== "function") {
    return {
      ok: false,
      retainedLastKnownGood: true,
      error: "Global fetch is unavailable and no options.fetchFn was provided.",
    };
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetchImpl(feedUrl, {
      method: "GET",
      headers: {
        Accept: "application/json",
        "User-Agent": "FleetAnalyticsProbe/1.0 (EcoBack-DPP-FeedSync/1.0; +https://getecoback.com)",
      },
      signal: controller.signal,
    });

    if (!response || !response.ok) {
      const status = response ? response.status : "NO_RESPONSE";
      return {
        ok: false,
        retainedLastKnownGood: true,
        error: `Upstream feed HTTP error: ${status}`,
      };
    }

    const rawText = await response.text();
    let parsedJson;
    try {
      parsedJson = JSON.parse(rawText);
    } catch (parseErr) {
      return {
        ok: false,
        retainedLastKnownGood: true,
        error: `Malformed JSON from upstream feed: ${
          parseErr instanceof Error ? parseErr.message : String(parseErr)
        }`,
      };
    }

    const { validItems, rejectedItems } = validateVerifiedDppFeedPayload(parsedJson);
    const nextDocument = {
      version: "1.0",
      synced_at: syncedAt,
      items: validItems,
    };

    writeJsonAtomically(outputPath, nextDocument);

    return {
      ok: true,
      retainedLastKnownGood: false,
      outputPath,
      syncedAt,
      itemCount: validItems.length,
      rejectedCount: rejectedItems.length,
      rejectedItems,
    };
  } catch (err) {
    const isAbort =
      err &&
      typeof err === "object" &&
      ("name" in err && (err.name === "AbortError" || err.name === "TimeoutError"));
    const message = isAbort
      ? `Feed request timed out after ${timeoutMs}ms`
      : err instanceof Error
        ? err.message
        : String(err);

    return {
      ok: false,
      retainedLastKnownGood: true,
      error: message,
    };
  } finally {
    clearTimeout(timer);
  }
}

function parseCliArgs(argv) {
  /** @type {{ feedUrl?: string; outputPath?: string; timeoutMs?: number }} */
  const opts = {};
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--feed-url" && argv[i + 1]) {
      opts.feedUrl = argv[i + 1];
      i += 1;
    } else if (arg === "--output" && argv[i + 1]) {
      opts.outputPath = argv[i + 1];
      i += 1;
    } else if (arg === "--timeout-ms" && argv[i + 1]) {
      opts.timeoutMs = Number(argv[i + 1]);
      i += 1;
    }
  }
  return opts;
}

const invokedAsMain =
  Boolean(process.argv[1]) &&
  import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href;

if (invokedAsMain) {
  const cliOptions = parseCliArgs(process.argv.slice(2));
  syncVerifiedDppFeed(cliOptions).then((result) => {
    process.stdout.write(`${JSON.stringify(result)}\n`);
    if (!result.ok) {
      process.exitCode = 1;
    }
  });
}
