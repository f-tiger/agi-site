/**
 * Cross-Fleet EU-Batterieverordnung 2027 & BFSG Compliance Directory + B2B Audit Bridge
 * for getecoback.com (EcoBack DE).
 *
 * Guarantees:
 * 1. Non-blocking resilience: 2500ms timeout, 3600s cache revalidation, and silent
 *    degradation to `{ brands: [], fallback: true }` on any network/HTTP/JSON failure.
 * 2. Probe hygiene: Server/edge fetches send `User-Agent: FleetAnalyticsProbe/1.0` so
 *    automated requests never pollute SiteReady human telemetry.
 * 3. Defense-in-depth Negative ICP filter: Strips enterprise giants both server-side
 *    and client-side with zero conversion events fired.
 * 4. German UWG § 5a neutrality: Zero fake brands during cold-start (`brands.length === 0`),
 *    explicit `rel="ugc noopener"` on verified SMB cards, and strict independence from
 *    consumer payback / amortization math.
 */

export const SITEREADY_HOST = ["siteready", ".agiscorecard", ".com"].join("");
export const SITEREADY_ORIGIN = `https://${SITEREADY_HOST}`;
export const VERIFIED_BRANDS_PATH = "/api/public/verified-ecoback-brands";
export const VERIFIED_BRANDS_ENDPOINT = `${SITEREADY_ORIGIN}${VERIFIED_BRANDS_PATH}`;
export const PROBE_USER_AGENT = "FleetAnalyticsProbe/1.0";
export const FETCH_TIMEOUT_MS = 2500;
export const CACHE_REVALIDATE_SECONDS = 3600;

export const EU_BATTERY_DEADLINE_ISO = "2027-02-18T00:00:00+01:00";
export const EU_BATTERY_DEADLINE_LABEL_DE = "18.02.2027";
export const EARLY_BIRD_CAP = 15;

export const DIRECTORY_TITLE_DE =
  "EU-Batterieverordnung 2027 & BFSG Marken-Check";
export const VERIFIED_BADGE_LABEL = "EU Battery Art. 13/77 & BFSG Verified";
export const UWG_DISCLOSURE_DE =
  "Technischer Vorab-Check zur EU-Batterieverordnung (ab 18.02.2027) & BFSG — Keine Rechtsberatung; unabhängig von der Amortisationsberechnung.";
export const COLD_START_BENCHMARK_DE =
  "Q1/2027 Verzeichnis für geprüfte Balkonkraftwerk- & E-Mobility-Marken (0 / 15 Early-Bird-Plätze vergeben)";
export const B2B_AUDIT_PROMPT_DE =
  "Hersteller oder Shop-Betreiber? Kostenloser 10-Sekunden BFSG & Batterie-QR Vorab-Check:";
export const NEGATIVE_ICP_NOTE_DE =
  "Enterprise-Hersteller sind vom KMU-Schnellcheck ausgenommen.";
export const INVALID_DOMAIN_NOTE_DE =
  "Bitte geben Sie eine gültige Marken- oder Shop-Domain ein (z. B. ihre-marke.de).";

export const GA4_HANDOFF_EVENT = "ecoback_b2b_audit_handoff";
export const ECOBACK_GA4_ID = "G-E2V0Q9SJ9V";

/**
 * Canonical Negative ICP enterprise tokens (stripped server-side & blocked client-side).
 */
export const NEGATIVE_ICP_GIANTS = Object.freeze([
  "ecoflow",
  "anker",
  "ankersolix",
  "sigenergy",
  "jackery",
  "bluetti",
  "bluettipower",
  "zendure",
  "sonnen",
  "sonnenbatterie",
  "bosch",
  "ugreen",
  "baseus",
  "dji",
]);

const NEGATIVE_ICP_SET = new Set(NEGATIVE_ICP_GIANTS);

const NEGATIVE_ICP_COLLAPSED_SUBSTRINGS = Object.freeze([
  "ecoflow",
  "ankersolix",
  "sigenergy",
  "jackery",
  "bluettipower",
  "zendure",
  "sonnenbatterie",
  "ugreen",
  "baseus",
]);

const PROBE_OR_BOT_UA_RE =
  /FleetAnalyticsProbe|fleet-analytics-probe|FleetRegistrationProbe|agi-site-fleet-heartbeat|fleet-heartbeat\/|deploy-selfcheck|deploy-smoke|agi-site-deploy|getecoback-ci|bot|crawler|spider|slurp|lighthouse|pagespeed|PhantomJS|SlimerJS|HtmlUnit|HeadlessChrome|Chrome-Lighthouse|Google-InspectionTool|PTST\/|\bprobe\b/i;

/**
 * Escapes HTML special characters for safe static/SSR and client rendering.
 * @param {unknown} raw
 * @returns {string}
 */
export function escapeHtml(raw) {
  return String(raw ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

/**
 * Strips protocol, credentials, port, path, query, fragment, and leading `www.`
 * to produce a normalized bare hostname, or `""` if invalid.
 *
 * @param {unknown} rawInput
 * @returns {string}
 */
export function normalizeBareHostname(rawInput) {
  if (typeof rawInput !== "string") return "";
  let candidate = rawInput.trim().toLowerCase();
  if (!candidate) return "";

  if (/^[a-z][a-z0-9+.-]*:/i.test(candidate) && !/^https?:\/\//i.test(candidate)) {
    // Allow `domain.de:443` while rejecting `javascript:`, `mailto:`, `data:`, etc.
    const schemePart = candidate.split(":")[0];
    if (!schemePart.includes(".")) return "";
  }

  candidate = candidate.replace(/^https?:\/\//i, "").replace(/^\/\//, "");
  candidate = candidate.split(/[/?#\\]/)[0] || "";
  if (candidate.includes("@")) {
    return "";
  }
  candidate = candidate.split(":")[0] || "";
  candidate = candidate.replace(/^\.+|\.+$/g, "");
  while (candidate.startsWith("www.")) {
    candidate = candidate.slice(4);
  }

  if (!candidate || candidate.length > 253 || !candidate.includes(".")) {
    return "";
  }

  const labels = candidate.split(".");
  if (labels.length < 2) return "";

  for (const label of labels) {
    if (
      !label ||
      label.length > 63 ||
      !/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(label)
    ) {
      return "";
    }
  }

  const tld = labels[labels.length - 1];
  if (!/^(?:[a-z]{2,24}|xn--[a-z0-9]{2,59})$/.test(tld)) {
    return "";
  }
  if (
    tld === "localhost" ||
    tld === "local" ||
    tld === "internal" ||
    tld === "invalid"
  ) {
    return "";
  }

  return candidate;
}

/**
 * Checks whether a domain, brand name, or raw user string matches any Negative ICP giant.
 *
 * @param {string | { domain?: string; brandName?: string; brand?: string; url?: string }} input
 * @returns {boolean}
 */
export function isNegativeIcpGiant(input) {
  /** @type {string[]} */
  const candidates = [];

  if (typeof input === "string") {
    candidates.push(input);
    const normalized = normalizeBareHostname(input);
    if (normalized) candidates.push(normalized);
  } else if (input && typeof input === "object") {
    if (typeof input.domain === "string") candidates.push(input.domain);
    if (typeof input.brandName === "string") candidates.push(input.brandName);
    if (typeof input.brand === "string") candidates.push(input.brand);
    if (typeof input.url === "string") {
      candidates.push(input.url);
      const fromUrl = normalizeBareHostname(input.url);
      if (fromUrl) candidates.push(fromUrl);
    }
  }

  for (const raw of candidates) {
    const lower = String(raw || "").trim().toLowerCase();
    if (!lower) continue;

    // 1. Check collapsed alphanumeric form for unambiguous multi-part brand compounds
    const collapsed = lower.replace(/[^a-z0-9]/g, "");
    for (const compound of NEGATIVE_ICP_COLLAPSED_SUBSTRINGS) {
      if (collapsed.includes(compound)) {
        return true;
      }
    }

    // 2. Check DNS labels and word/hyphen tokens for exact Negative ICP matches
    const tokens = lower.split(/[^a-z0-9]+/).filter(Boolean);
    for (const token of tokens) {
      if (NEGATIVE_ICP_SET.has(token)) {
        return true;
      }
    }
  }

  return false;
}

/**
 * Builds the canonical SiteReady EU audit handoff URL for a validated SMB domain.
 * Returns `null` if the domain is malformed or matches any Negative ICP giant.
 *
 * @param {string} rawDomain
 * @returns {string | null}
 */
export function buildB2bAuditHandoffUrl(rawDomain) {
  const domain = normalizeBareHostname(rawDomain);
  if (!domain || isNegativeIcpGiant(domain)) {
    return null;
  }
  return `${SITEREADY_ORIGIN}/scorecard/eu-audit/${encodeURIComponent(
    domain
  )}?h=ecoback_de&utm_source=getecoback&utm_medium=calc_widget`;
}

/**
 * Evaluates a B2B domain check form submission purely and deterministically.
 *
 * @param {string} rawInput
 * @returns {{
 *   status: "ok" | "negative_icp" | "invalid";
 *   domain: string;
 *   handoffUrl: string | null;
 *   messageDe: string;
 * }}
 */
export function evaluateB2bAuditSubmission(rawInput) {
  const trimmed = typeof rawInput === "string" ? rawInput.trim() : "";
  if (!trimmed) {
    return {
      status: "invalid",
      domain: "",
      handoffUrl: null,
      messageDe: INVALID_DOMAIN_NOTE_DE,
    };
  }

  const domain = normalizeBareHostname(trimmed);
  if (isNegativeIcpGiant(domain || trimmed)) {
    return {
      status: "negative_icp",
      domain,
      handoffUrl: null,
      messageDe: NEGATIVE_ICP_NOTE_DE,
    };
  }

  if (!domain) {
    return {
      status: "invalid",
      domain: "",
      handoffUrl: null,
      messageDe: INVALID_DOMAIN_NOTE_DE,
    };
  }

  const handoffUrl = buildB2bAuditHandoffUrl(domain);
  if (!handoffUrl) {
    return {
      status: "negative_icp",
      domain,
      handoffUrl: null,
      messageDe: NEGATIVE_ICP_NOTE_DE,
    };
  }

  return {
    status: "ok",
    domain,
    handoffUrl,
    messageDe: "",
  };
}

/**
 * Normalizes and validates a single upstream brand record, stripping invalid or
 * Negative ICP entries.
 *
 * @param {unknown} raw
 * @returns {{
 *   brandName: string;
 *   domain: string;
 *   category: string;
 *   href: string;
 * } | null}
 */
export function normalizeVerifiedBrandRecord(raw) {
  if (!raw || typeof raw !== "object") return null;
  const record = /** @type {Record<string, unknown>} */ (raw);

  const brandName = String(
    record.brandName ?? record.brand_name ?? record.brand ?? record.name ?? ""
  ).trim();
  const rawDomain = String(
    record.domain ?? record.hostname ?? record.website ?? record.url ?? ""
  ).trim();
  const domain = normalizeBareHostname(rawDomain);

  if (!brandName || !domain) {
    return null;
  }

  const rawHref = String(
    record.href ??
      record.auditUrl ??
      record.audit_url ??
      record.dppPublicUrl ??
      record.dpp_public_url ??
      record.de_store_utm_url ??
      record.url ??
      `https://${domain}`
  ).trim();

  let safeHref = `https://${domain}`;
  try {
    const parsed = new URL(rawHref);
    const parsedHost = normalizeBareHostname(parsed.hostname);
    if (
      parsed.protocol === "https:" &&
      !parsed.username &&
      !parsed.password &&
      parsedHost
    ) {
      if (isNegativeIcpGiant(parsedHost)) {
        return null;
      }
      safeHref = parsed.toString();
    } else {
      return null;
    }
  } catch {
    return null;
  }

  if (
    isNegativeIcpGiant({
      domain,
      brandName,
      url: safeHref,
    })
  ) {
    return null;
  }

  const category =
    String(
      record.category ??
        record.categoryTag ??
        record.category_de ??
        "Balkonkraftwerk & Speicher"
    ).trim() || "Balkonkraftwerk & Speicher";

  return {
    brandName,
    domain,
    category,
    href: safeHref,
  };
}

/**
 * Resiliently fetches verified SMB brands from SiteReady production:
 * - Sends `User-Agent: FleetAnalyticsProbe/1.0` so server/build fetches never pollute human telemetry.
 * - Enforces a strict 2500ms timeout (`AbortSignal.timeout(2500)`) and 1-hour cache (`revalidate: 3600`).
 * - Degrades silently to `{ brands: [], fallback: true }` on any network, timeout, or HTTP error.
 * - Applies defense-in-depth Negative ICP stripping on all returned records.
 *
 * @param {{
 *   endpoint?: string;
 *   timeoutMs?: number;
 *   revalidateSeconds?: number;
 *   fetchFn?: typeof fetch;
 * }} [options]
 * @returns {Promise<{
 *   brands: Array<{ brandName: string; domain: string; category: string; href: string }>;
 *   fallback: boolean;
 * }>}
 */
export async function fetchVerifiedEcobackBrands(options = {}) {
  const endpoint = options.endpoint || VERIFIED_BRANDS_ENDPOINT;
  const timeoutMs =
    typeof options.timeoutMs === "number" && options.timeoutMs > 0
      ? options.timeoutMs
      : FETCH_TIMEOUT_MS;
  const revalidateSeconds =
    typeof options.revalidateSeconds === "number" &&
    options.revalidateSeconds >= 0
      ? options.revalidateSeconds
      : CACHE_REVALIDATE_SECONDS;
  const fetchImpl = options.fetchFn || globalThis.fetch;

  if (typeof fetchImpl !== "function") {
    return { brands: [], fallback: true };
  }

  const controller = new AbortController();
  const abortSignal =
    typeof AbortSignal !== "undefined" &&
    typeof AbortSignal.timeout === "function" &&
    typeof AbortSignal.any === "function"
      ? AbortSignal.any([controller.signal, AbortSignal.timeout(timeoutMs)])
      : typeof AbortSignal !== "undefined" &&
          typeof AbortSignal.timeout === "function"
        ? AbortSignal.timeout(timeoutMs)
        : controller.signal;

  /** @type {ReturnType<typeof setTimeout> | undefined} */
  let timer;
  const timeoutSentinel = Symbol("timeout");

  try {
    const fetchPromise = fetchImpl(endpoint, {
      method: "GET",
      headers: {
        Accept: "application/json",
        "User-Agent": PROBE_USER_AGENT,
      },
      signal: abortSignal,
      // Next.js / ISR cache contract (1 hour)
      next: { revalidate: revalidateSeconds },
    });

    const timeoutPromise = new Promise((resolve) => {
      timer = setTimeout(() => {
        controller.abort();
        resolve(timeoutSentinel);
      }, timeoutMs);
    });

    const outcome = await Promise.race([fetchPromise, timeoutPromise]);
    if (outcome === timeoutSentinel || !outcome || typeof outcome !== "object") {
      return { brands: [], fallback: true };
    }

    const response = /** @type {Response} */ (outcome);
    if (!response.ok) {
      return { brands: [], fallback: true };
    }

    const payload = await response.json();
    if (!payload || typeof payload !== "object") {
      return { brands: [], fallback: true };
    }

    const rawList = Array.isArray(payload.brands)
      ? payload.brands
      : Array.isArray(payload.items)
        ? payload.items
        : null;

    if (!rawList) {
      return { brands: [], fallback: true };
    }

    const seenDomains = new Set();
    const brands = [];
    for (const entry of rawList) {
      const normalized = normalizeVerifiedBrandRecord(entry);
      if (!normalized || seenDomains.has(normalized.domain)) continue;
      seenDomains.add(normalized.domain);
      brands.push(normalized);
    }

    return { brands, fallback: false };
  } catch {
    return { brands: [], fallback: true };
  } finally {
    if (timer !== undefined) {
      clearTimeout(timer);
    }
  }
}

/**
 * Computes whole days remaining until 18.02.2027 (EU Battery Regulation QR & DPP mandate).
 * Clamps at 0 on or after 18.02.2027.
 *
 * @param {Date | number | string} [nowInput]
 * @returns {number}
 */
export function computeDaysUntilEuBatteryMandate(nowInput = new Date()) {
  const now =
    nowInput instanceof Date ? nowInput : new Date(nowInput);
  const nowMs = Number.isFinite(now.getTime()) ? now.getTime() : Date.now();
  const targetMs = Date.parse(EU_BATTERY_DEADLINE_ISO);
  if (nowMs >= targetMs) return 0;
  return Math.ceil((targetMs - nowMs) / 86400000);
}

/**
 * Evaluates whether GA4 event emission is permitted under fleet bot, probe, QA,
 * DNT/GPC, and stored user opt-out rules.
 *
 * @param {{
 *   userAgent?: string;
 *   webdriver?: boolean;
 *   doNotTrack?: string | null;
 *   globalPrivacyControl?: boolean;
 *   search?: string;
 *   pathname?: string;
 *   analyticsChoice?: string | null;
 *   ga4Exclude?: string | boolean | null;
 *   exampleMode?: boolean;
 * }} [ctx]
 * @returns {boolean}
 */
export function isEcobackGa4Allowed(ctx = {}) {
  const cleanUa = String(ctx.userAgent ?? "").replace(/\bCubot\b/gi, "");
  if (PROBE_OR_BOT_UA_RE.test(cleanUa)) return false;
  if (ctx.webdriver) return false;
  if (ctx.globalPrivacyControl === true) return false;
  if (["1", "yes"].includes(String(ctx.doNotTrack ?? "").toLowerCase())) {
    return false;
  }
  if (ctx.exampleMode) return false;
  if (ctx.analyticsChoice === "denied") return false;
  if (ctx.ga4Exclude) return false;

  const pathname = String(ctx.pathname ?? "");
  if (pathname.startsWith("/__ci") || pathname.startsWith("/__probe")) {
    return false;
  }

  const query = new URLSearchParams(String(ctx.search ?? ""));
  if (["ci", "__ci", "__probe", "qa", "__qa"].some((k) => query.has(k))) {
    return false;
  }
  if (query.get("utm_source") === "verify") {
    return false;
  }

  return true;
}

/**
 * Fires `ecoback_b2b_audit_handoff` (`{ target_domain, source_page }`) when permitted
 * by EcoBack DE's GA4 & bot-exclusion rules.
 *
 * @param {{ target_domain: string; source_page: string }} payload
 * @param {{
 *   win?: Window & typeof globalThis & { gtag?: (...args: unknown[]) => void; __ecoToolExample?: boolean };
 *   doc?: Document;
 *   nav?: Partial<Navigator> & { globalPrivacyControl?: boolean };
 *   loc?: Partial<Location>;
 *   storage?: Pick<Storage, "getItem"> | null;
 *   trackFn?: (eventName: string, params: { target_domain: string; source_page: string }) => void;
 * }} [env]
 * @returns {boolean} `true` if event was emitted, `false` if suppressed.
 */
export function trackEcobackB2bAuditHandoff(payload, env = {}) {
  const targetDomain = normalizeBareHostname(payload?.target_domain ?? "");
  if (!targetDomain || isNegativeIcpGiant(targetDomain)) {
    return false;
  }
  const sourcePage =
    String(payload?.source_page || "/rechner.html").trim() || "/rechner.html";

  const win =
    env.win || (typeof window !== "undefined" ? window : undefined);
  const doc =
    env.doc || (typeof document !== "undefined" ? document : undefined);
  const nav =
    env.nav || (typeof navigator !== "undefined" ? navigator : undefined);
  const loc =
    env.loc || (typeof location !== "undefined" ? location : undefined);

  let analyticsChoice = null;
  try {
    const store =
      env.storage !== undefined
        ? env.storage
        : typeof localStorage !== "undefined"
          ? localStorage
          : null;
    if (store && typeof store.getItem === "function") {
      analyticsChoice = store.getItem("fleet_ga4_choice_v1");
    }
  } catch {
    // Ignore restricted storage environments
  }

  const loader =
    doc && typeof doc.querySelector === "function"
      ? doc.querySelector("script[data-ga4-id][data-ga4-host]")
      : null;
  const ga4Exclude = loader?.dataset?.ga4Exclude || null;

  const allowed = isEcobackGa4Allowed({
    userAgent: nav?.userAgent || "",
    webdriver: Boolean(nav?.webdriver),
    doNotTrack:
      nav?.doNotTrack ??
      /** @type {{ doNotTrack?: string }} */ (win)?.doNotTrack ??
      null,
    globalPrivacyControl: Boolean(nav?.globalPrivacyControl),
    search: loc?.search || "",
    pathname: loc?.pathname || sourcePage,
    analyticsChoice,
    ga4Exclude,
    exampleMode: Boolean(win?.__ecoToolExample),
  });

  if (!allowed) {
    return false;
  }

  const cleanParams = {
    target_domain: targetDomain,
    source_page: sourcePage,
  };

  let emitted = false;

  if (typeof env.trackFn === "function") {
    env.trackFn(GA4_HANDOFF_EVENT, cleanParams);
    emitted = true;
  }

  // Push directly to EcoBack's isolated same-origin GA4 frame when connected
  if (doc && typeof doc.querySelector === "function") {
    const frame = /** @type {HTMLIFrameElement | null} */ (
      doc.querySelector('iframe[title="Optional analytics"]')
    );
    const frameWin = /** @type {(Window & { dataLayer?: unknown[]; [key: string]: unknown }) | null} */ (
      frame?.contentWindow || null
    );
    if (
      frame?.isConnected &&
      frameWin &&
      Array.isArray(frameWin.dataLayer) &&
      !frameWin[`ga-disable-${ECOBACK_GA4_ID}`]
    ) {
      (function pushToFrame() {
        frameWin.dataLayer.push(arguments);
      })("event", GA4_HANDOFF_EVENT, {
        send_to: ECOBACK_GA4_ID,
        ...cleanParams,
        transport_type: "beacon",
      });
      emitted = true;
    }
  }

  // Mirror to page-level gtag (first-party `/api/ev` + unit/component test spies)
  if (win && typeof win.gtag === "function") {
    try {
      win.gtag("event", GA4_HANDOFF_EVENT, cleanParams);
      emitted = true;
    } catch {
      // Telemetry must never block navigation
    }
  }

  return emitted;
}

/**
 * Renders zero-cookie inline SVG compliance badge markup (`EU Battery Art. 13/77 & BFSG Verified`).
 * @returns {string}
 */
export function renderVerifiedComplianceSvgBadgeHtml() {
  return (
    `<span class="eb-eubat-badge" data-zero-cookie-badge="true">` +
    `<svg width="14" height="14" viewBox="0 0 16 16" fill="none" aria-hidden="true" focusable="false">` +
    `<path d="M8 1.25L2.75 3.5V7.6C2.75 10.95 5.01 13.98 8 14.75C10.99 13.98 13.25 10.95 13.25 7.6V3.5L8 1.25Z" stroke="#065F46" stroke-width="1.5" stroke-linejoin="round"/>` +
    `<path d="M5.6 8.1L7.25 9.75L10.6 6.25" stroke="#065F46" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>` +
    `</svg>` +
    `<span>${escapeHtml(VERIFIED_BADGE_LABEL)}</span>` +
    `</span>`
  );
}

/**
 * Pure German UWG-compliant HTML renderer for `EuBatteryComplianceDirectory`.
 * Used both at build time (zero-LCP-blocking static markup) and for live feed updates.
 *
 * @param {{
 *   brands?: ReadonlyArray<{ brandName: string; domain: string; category?: string; href?: string }>;
 *   now?: Date | number | string;
 *   sourcePage?: string;
 * }} [props]
 * @returns {string}
 */
export function renderEuBatteryComplianceDirectoryHtml(props = {}) {
  const rawBrands = Array.isArray(props.brands) ? props.brands : [];
  const validBrands = [];
  const seen = new Set();
  for (const item of rawBrands) {
    const normalized = normalizeVerifiedBrandRecord(item);
    if (!normalized || seen.has(normalized.domain)) continue;
    seen.add(normalized.domain);
    validBrands.push(normalized);
  }

  const daysRemaining = computeDaysUntilEuBatteryMandate(props.now);
  const sourcePage =
    String(props.sourcePage || "/rechner.html").trim() || "/rechner.html";
  const hasVerifiedBrands = validBrands.length > 0;

  const stateBodyHtml = hasVerifiedBrands
    ? `<div class="eb-eubat-cards" data-eubat-brand-list="verified">` +
      validBrands
        .map(
          (b) =>
            `<article class="eb-eubat-card" data-verified-domain="${escapeHtml(
              b.domain
            )}">` +
            `<div class="eb-eubat-card-top">` +
            `<div>` +
            `<strong class="eb-eubat-brand">${escapeHtml(b.brandName)}</strong>` +
            `<span class="eb-eubat-domain">${escapeHtml(b.domain)}</span>` +
            `</div>` +
            `<span class="eb-eubat-cat">${escapeHtml(b.category)}</span>` +
            `</div>` +
            `<div class="eb-eubat-card-bottom">` +
            renderVerifiedComplianceSvgBadgeHtml() +
            `<a class="eb-eubat-link" href="${escapeHtml(
              b.href
            )}" target="_blank" rel="ugc noopener">` +
            `Nachweis prüfen →` +
            `</a>` +
            `</div>` +
            `</article>`
        )
        .join("") +
      `</div>` +
      `<p class="eb-eubat-uwg" data-uwg-disclosure="true">${escapeHtml(
        UWG_DISCLOSURE_DE
      )}</p>`
    : `<div class="eb-eubat-coldstart" data-eubat-coldstart="true">` +
      `<div class="eb-eubat-countdown-row">` +
      `<span class="eb-eubat-countdown-pill" data-eubat-countdown>` +
      `Noch <strong>${daysRemaining}</strong> Tage bis ${EU_BATTERY_DEADLINE_LABEL_DE}` +
      `</span>` +
      `<span class="eb-eubat-mandate">` +
      `18. Februar 2027 · EU-Batterieverordnung QR &amp; Digitaler Batteriepass Pflicht` +
      `</span>` +
      `</div>` +
      `<p class="eb-eubat-benchmark">${escapeHtml(COLD_START_BENCHMARK_DE)}</p>` +
      `<p class="eb-eubat-uwg" data-uwg-disclosure="true">${escapeHtml(
        UWG_DISCLOSURE_DE
      )}</p>` +
      `</div>`;

  return (
    `<section id="eu-battery-compliance-directory" class="eb-eubat" ` +
    `aria-labelledby="eb-eubat-heading" ` +
    `data-eu-battery-directory ` +
    `data-directory-state="${hasVerifiedBrands ? "verified" : "cold-start"}" ` +
    `data-source-page="${escapeHtml(sourcePage)}" ` +
    `data-sort-neutral="true">` +
    `<div class="eb-eubat-head">` +
    `<span class="eb-eubat-kicker">EU-Verordnung (EU) 2023/1542 &amp; BFSG</span>` +
    `<h2 id="eb-eubat-heading">${escapeHtml(DIRECTORY_TITLE_DE)}</h2>` +
    `</div>` +
    `<div data-eubat-body>${stateBodyHtml}</div>` +
    `<div class="eb-eubat-b2b">` +
    `<form class="eb-eubat-form" data-eubat-form novalidate>` +
    `<label class="eb-eubat-label" for="eb-eubat-domain-input">${escapeHtml(
      B2B_AUDIT_PROMPT_DE
    )}</label>` +
    `<div class="eb-eubat-controls">` +
    `<input id="eb-eubat-domain-input" name="domain" type="text" ` +
    `inputmode="url" autocomplete="off" spellcheck="false" ` +
    `placeholder="ihre-marke.de" aria-describedby="eb-eubat-status">` +
    `<button type="submit">Vorab-Check starten →</button>` +
    `</div>` +
    `<p id="eb-eubat-status" class="eb-eubat-status" data-eubat-status role="status" aria-live="polite" hidden></p>` +
    `</form>` +
    `</div>` +
    `</section>`
  );
}

/**
 * Enhances a mounted `#eu-battery-compliance-directory` DOM node with:
 * 1. Live client-side day-countdown to 18.02.2027.
 * 2. B2B domain form guard (Negative ICP zero-event block + SMB GA4 handoff).
 * 3. Non-blocking background refresh via `/api/verified-ecoback-brands` (skipped on probes).
 *
 * @param {HTMLElement} root
 * @param {{
 *   now?: Date | number | string;
 *   openUrl?: (url: string) => void;
 *   trackFn?: (eventName: string, params: { target_domain: string; source_page: string }) => void;
 *   enableLiveRefresh?: boolean;
 *   fetchFn?: typeof fetch;
 *   win?: Window & typeof globalThis;
 *   doc?: Document;
 *   nav?: Navigator;
 *   loc?: Location;
 *   storage?: Pick<Storage, "getItem"> | null;
 * }} [options]
 */
export function mountEuBatteryComplianceDirectory(root, options = {}) {
  if (!root || root.dataset.eubatReady === "true") return;
  root.dataset.eubatReady = "true";

  const win =
    options.win || (typeof window !== "undefined" ? window : undefined);
  const doc =
    options.doc || (typeof document !== "undefined" ? document : undefined);
  const nav =
    options.nav || (typeof navigator !== "undefined" ? navigator : undefined);
  const loc =
    options.loc || (typeof location !== "undefined" ? location : undefined);

  const sourcePage =
    root.dataset.sourcePage || loc?.pathname || "/rechner.html";

  const updateCountdown = () => {
    const pill = root.querySelector("[data-eubat-countdown]");
    if (!pill) return;
    const days = computeDaysUntilEuBatteryMandate(options.now || new Date());
    pill.innerHTML = `Noch <strong>${days}</strong> Tage bis ${EU_BATTERY_DEADLINE_LABEL_DE}`;
  };
  updateCountdown();

  const form = /** @type {HTMLFormElement | null} */ (
    root.querySelector("[data-eubat-form]")
  );
  const input = /** @type {HTMLInputElement | null} */ (
    root.querySelector('input[name="domain"]')
  );
  const statusEl = /** @type {HTMLElement | null} */ (
    root.querySelector("[data-eubat-status]")
  );

  const setStatus = (message, kind) => {
    if (!statusEl) return;
    if (!message) {
      statusEl.textContent = "";
      statusEl.hidden = true;
      delete statusEl.dataset.statusKind;
      return;
    }
    statusEl.textContent = message;
    statusEl.dataset.statusKind = kind;
    statusEl.hidden = false;
  };

  if (input) {
    input.addEventListener("input", () => {
      if (statusEl && !statusEl.hidden) {
        setStatus("", "");
      }
    });
  }

  if (form && input) {
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      const verdict = evaluateB2bAuditSubmission(input.value);

      if (verdict.status === "negative_icp") {
        setStatus(verdict.messageDe, "negative-icp");
        return;
      }
      if (verdict.status === "invalid" || !verdict.handoffUrl) {
        setStatus(verdict.messageDe, "invalid");
        return;
      }

      setStatus("", "");
      input.value = verdict.domain;

      trackEcobackB2bAuditHandoff(
        {
          target_domain: verdict.domain,
          source_page: sourcePage,
        },
        {
          win,
          doc,
          nav,
          loc,
          storage: options.storage,
          trackFn: options.trackFn,
        }
      );

      if (typeof options.openUrl === "function") {
        options.openUrl(verdict.handoffUrl);
      } else if (win && typeof win.open === "function") {
        win.open(verdict.handoffUrl, "_blank", "noopener,noreferrer");
      } else if (loc && typeof loc.assign === "function") {
        loc.assign(verdict.handoffUrl);
      }
    });
  }

  const query = new URLSearchParams(loc?.search || "");
  const isProbeQuery = ["ci", "__ci", "__probe", "qa", "__qa"].some((k) =>
    query.has(k)
  );
  const shouldRefresh =
    options.enableLiveRefresh ?? (!isProbeQuery && !nav?.webdriver);

  const fetchImpl = options.fetchFn || (win && win.fetch);
  if (shouldRefresh && typeof fetchImpl === "function") {
    Promise.resolve()
      .then(() =>
        fetchImpl("/api/verified-ecoback-brands", {
          method: "GET",
          headers: { Accept: "application/json" },
        })
      )
      .then((res) => (res && res.ok ? res.json() : null))
      .then((data) => {
        if (!data || !Array.isArray(data.brands) || data.brands.length === 0) {
          return;
        }
        const temp = doc ? doc.createElement("div") : null;
        if (!temp) return;
        temp.innerHTML = renderEuBatteryComplianceDirectoryHtml({
          brands: data.brands,
          now: options.now || new Date(),
          sourcePage,
        });
        const nextBody = temp.querySelector("[data-eubat-body]");
        const nextState = temp
          .querySelector("[data-eu-battery-directory]")
          ?.getAttribute("data-directory-state");
        const currentBody = root.querySelector("[data-eubat-body]");
        if (nextBody && currentBody && nextState === "verified") {
          currentBody.innerHTML = nextBody.innerHTML;
          root.dataset.directoryState = "verified";
        }
      })
      .catch(() => {
        // Silent fallback: keep pre-rendered card untouched
      });
  }
}

if (typeof document !== "undefined") {
  const initAll = () => {
    for (const el of document.querySelectorAll("[data-eu-battery-directory]")) {
      mountEuBatteryComplianceDirectory(/** @type {HTMLElement} */ (el));
    }
  };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initAll, { once: true });
  } else {
    initAll();
  }
}
