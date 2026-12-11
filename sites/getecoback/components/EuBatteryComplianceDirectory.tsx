import * as React from "react";

/**
 * EuBatteryComplianceDirectory — German UWG-Compliant Dual-State EU-Batterieverordnung 2027
 * & BFSG Marken-Check Directory + B2B Self-Serve Inbound Audit Bridge for getecoback.com.
 *
 * CONSUMER ROI SORTING NEUTRALITY INVARIANT:
 * Mounted strictly below the payback calculator results section. Zero coupling with
 * consumer electricity tariff, amortisation, or EUR/kWh payback math.
 */

export const SITEREADY_HOST = ["siteready", ".agiscorecard", ".com"].join("");
export const SITEREADY_ORIGIN = `https://${SITEREADY_HOST}`;
export const VERIFIED_BRANDS_ENDPOINT = `${SITEREADY_ORIGIN}/api/public/verified-ecoback-brands`;
export const PROBE_USER_AGENT = "FleetAnalyticsProbe/1.0";
export const FETCH_TIMEOUT_MS = 2500;
export const CACHE_REVALIDATE_SECONDS = 3600;

export const EU_BATTERY_DEADLINE_ISO = "2027-02-18T00:00:00+01:00";
export const EU_BATTERY_DEADLINE_LABEL_DE = "18.02.2027";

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
] as const);

const NEGATIVE_ICP_SET: ReadonlySet<string> = new Set(NEGATIVE_ICP_GIANTS);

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
] as const);

const PROBE_OR_BOT_UA_RE =
  /FleetAnalyticsProbe|fleet-analytics-probe|FleetRegistrationProbe|agi-site-fleet-heartbeat|fleet-heartbeat\/|deploy-selfcheck|deploy-smoke|agi-site-deploy|getecoback-ci|bot|crawler|spider|slurp|lighthouse|pagespeed|PhantomJS|SlimerJS|HtmlUnit|HeadlessChrome|Chrome-Lighthouse|Google-InspectionTool|PTST\/|\bprobe\b/i;

export interface VerifiedEcobackBrand {
  brandName: string;
  domain: string;
  category: string;
  href: string;
}

export interface FetchVerifiedEcobackBrandsOptions {
  endpoint?: string;
  timeoutMs?: number;
  revalidateSeconds?: number;
  fetchFn?: typeof fetch;
}

export interface FetchVerifiedEcobackBrandsResult {
  brands: VerifiedEcobackBrand[];
  fallback: boolean;
}

export interface B2bAuditSubmissionVerdict {
  status: "ok" | "negative_icp" | "invalid";
  domain: string;
  handoffUrl: string | null;
  messageDe: string;
}

export interface EcobackB2bHandoffPayload {
  target_domain: string;
  source_page: string;
}

export interface EuBatteryComplianceDirectoryProps {
  brands?: readonly VerifiedEcobackBrand[];
  sourcePage?: string;
  now?: Date | number | string;
  className?: string;
  onAuditOpen?: (url: string) => void;
  onTrackEvent?: (
    eventName: string,
    params: EcobackB2bHandoffPayload
  ) => void;
}

type NextAwareRequestInit = RequestInit & {
  next?: { revalidate?: number };
};

export function normalizeBareHostname(rawInput: unknown): string {
  if (typeof rawInput !== "string") return "";
  let candidate = rawInput.trim().toLowerCase();
  if (!candidate) return "";

  if (/^[a-z][a-z0-9+.-]*:/i.test(candidate) && !/^https?:\/\//i.test(candidate)) {
    const schemePart = candidate.split(":")[0] ?? "";
    if (!schemePart.includes(".")) return "";
  }

  candidate = candidate.replace(/^https?:\/\//i, "").replace(/^\/\//, "");
  candidate = candidate.split(/[/?#\\]/)[0] || "";
  if (candidate.includes("@")) return "";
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

  const tld = labels[labels.length - 1] ?? "";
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

export function isNegativeIcpGiant(
  input:
    | string
    | {
        domain?: string;
        brandName?: string;
        brand?: string;
        url?: string;
      }
): boolean {
  const candidates: string[] = [];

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

    const collapsed = lower.replace(/[^a-z0-9]/g, "");
    for (const compound of NEGATIVE_ICP_COLLAPSED_SUBSTRINGS) {
      if (collapsed.includes(compound)) {
        return true;
      }
    }

    const tokens = lower.split(/[^a-z0-9]+/).filter(Boolean);
    for (const token of tokens) {
      if (NEGATIVE_ICP_SET.has(token)) {
        return true;
      }
    }
  }

  return false;
}

export function buildB2bAuditHandoffUrl(rawDomain: string): string | null {
  const domain = normalizeBareHostname(rawDomain);
  if (!domain || isNegativeIcpGiant(domain)) {
    return null;
  }
  return `${SITEREADY_ORIGIN}/scorecard/eu-audit/${encodeURIComponent(
    domain
  )}?h=ecoback_de&utm_source=getecoback&utm_medium=calc_widget`;
}

export function evaluateB2bAuditSubmission(
  rawInput: string
): B2bAuditSubmissionVerdict {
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

export function normalizeVerifiedBrandRecord(
  raw: unknown
): VerifiedEcobackBrand | null {
  if (!raw || typeof raw !== "object") return null;
  const record = raw as Record<string, unknown>;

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

  if (isNegativeIcpGiant({ domain, brandName, url: safeHref })) {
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

export async function fetchVerifiedEcobackBrands(
  options: FetchVerifiedEcobackBrandsOptions = {}
): Promise<FetchVerifiedEcobackBrandsResult> {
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
    typeof AbortSignal.timeout === "function"
      ? AbortSignal.timeout(timeoutMs)
      : controller.signal;

  let timer: ReturnType<typeof setTimeout> | undefined;
  const timeoutSentinel = Symbol("timeout");

  try {
    const init: NextAwareRequestInit = {
      method: "GET",
      headers: {
        Accept: "application/json",
        "User-Agent": PROBE_USER_AGENT,
      },
      signal: abortSignal,
      next: { revalidate: revalidateSeconds },
    };

    const fetchPromise = fetchImpl(endpoint, init);
    const timeoutPromise = new Promise<symbol>((resolve) => {
      timer = setTimeout(() => {
        controller.abort();
        resolve(timeoutSentinel);
      }, timeoutMs);
    });

    const outcome = await Promise.race([fetchPromise, timeoutPromise]);
    if (typeof outcome === "symbol" || !outcome) {
      return { brands: [], fallback: true };
    }

    if (!outcome.ok) {
      return { brands: [], fallback: true };
    }

    const payload = (await outcome.json()) as Record<string, unknown> | null;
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

    const seenDomains = new Set<string>();
    const brands: VerifiedEcobackBrand[] = [];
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

export function computeDaysUntilEuBatteryMandate(
  nowInput: Date | number | string = new Date()
): number {
  const now = nowInput instanceof Date ? nowInput : new Date(nowInput);
  const nowMs = Number.isFinite(now.getTime()) ? now.getTime() : Date.now();
  const targetMs = Date.parse(EU_BATTERY_DEADLINE_ISO);
  if (nowMs >= targetMs) return 0;
  return Math.ceil((targetMs - nowMs) / 86400000);
}

export function isEcobackGa4Allowed(
  ctx: {
    userAgent?: string;
    webdriver?: boolean;
    doNotTrack?: string | null;
    globalPrivacyControl?: boolean;
    search?: string;
    pathname?: string;
    analyticsChoice?: string | null;
    ga4Exclude?: string | boolean | null;
    exampleMode?: boolean;
  } = {}
): boolean {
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

export function trackEcobackB2bAuditHandoff(
  payload: EcobackB2bHandoffPayload,
  onTrackEvent?: (
    eventName: string,
    params: EcobackB2bHandoffPayload
  ) => void
): boolean {
  const targetDomain = normalizeBareHostname(payload?.target_domain ?? "");
  if (!targetDomain || isNegativeIcpGiant(targetDomain)) {
    return false;
  }
  const sourcePage =
    String(payload?.source_page || "/rechner.html").trim() || "/rechner.html";

  const win = typeof window !== "undefined" ? (window as Window & {
    gtag?: (...args: unknown[]) => void;
    doNotTrack?: string;
    __ecoToolExample?: boolean;
  }) : undefined;
  const doc = typeof document !== "undefined" ? document : undefined;
  const nav = typeof navigator !== "undefined" ? (navigator as Navigator & {
    globalPrivacyControl?: boolean;
  }) : undefined;
  const loc = typeof location !== "undefined" ? location : undefined;

  let analyticsChoice: string | null = null;
  try {
    if (typeof localStorage !== "undefined") {
      analyticsChoice = localStorage.getItem("fleet_ga4_choice_v1");
    }
  } catch {
    // Ignore storage access errors
  }

  const loader = doc?.querySelector(
    "script[data-ga4-id][data-ga4-host]"
  ) as HTMLElement | null;
  const ga4Exclude = loader?.dataset?.ga4Exclude || null;

  const allowed = isEcobackGa4Allowed({
    userAgent: nav?.userAgent || "",
    webdriver: Boolean(nav?.webdriver),
    doNotTrack: nav?.doNotTrack ?? win?.doNotTrack ?? null,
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

  const cleanParams: EcobackB2bHandoffPayload = {
    target_domain: targetDomain,
    source_page: sourcePage,
  };

  let emitted = false;

  if (typeof onTrackEvent === "function") {
    onTrackEvent(GA4_HANDOFF_EVENT, cleanParams);
    emitted = true;
  }

  if (doc) {
    const frame = doc.querySelector(
      'iframe[title="Optional analytics"]'
    ) as HTMLIFrameElement | null;
    const frameWin = frame?.contentWindow as
      | (Window & { dataLayer?: unknown[]; [key: string]: unknown })
      | null;
    if (
      frame?.isConnected &&
      frameWin &&
      Array.isArray(frameWin.dataLayer) &&
      !frameWin[`ga-disable-${ECOBACK_GA4_ID}`]
    ) {
      const dl = frameWin.dataLayer;
      (function pushFrameEvent(..._args: unknown[]) {
        dl.push(arguments);
      })("event", GA4_HANDOFF_EVENT, {
        send_to: ECOBACK_GA4_ID,
        ...cleanParams,
        transport_type: "beacon",
      });
      emitted = true;
    }
  }

  if (win && typeof win.gtag === "function") {
    try {
      win.gtag("event", GA4_HANDOFF_EVENT, cleanParams);
      emitted = true;
    } catch {
      // Never block redirect on telemetry failure
    }
  }

  return emitted;
}

export function EuBatteryComplianceDirectory({
  brands = [],
  sourcePage = "/rechner.html",
  now,
  className,
  onAuditOpen,
  onTrackEvent,
}: EuBatteryComplianceDirectoryProps): React.ReactElement {
  const [domainInput, setDomainInput] = React.useState<string>("");
  const [statusNote, setStatusNote] = React.useState<string>("");

  const validBrands = React.useMemo<VerifiedEcobackBrand[]>(() => {
    const out: VerifiedEcobackBrand[] = [];
    const seen = new Set<string>();
    for (const entry of brands) {
      const normalized = normalizeVerifiedBrandRecord(entry);
      if (!normalized || seen.has(normalized.domain)) continue;
      seen.add(normalized.domain);
      out.push(normalized);
    }
    return out;
  }, [brands]);

  const daysRemaining = React.useMemo(
    () => computeDaysUntilEuBatteryMandate(now ?? new Date()),
    [now]
  );

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const verdict = evaluateB2bAuditSubmission(domainInput);

    if (verdict.status === "negative_icp" || verdict.status === "invalid" || !verdict.handoffUrl) {
      setStatusNote(verdict.messageDe);
      return;
    }

    setStatusNote("");
    setDomainInput(verdict.domain);

    trackEcobackB2bAuditHandoff(
      {
        target_domain: verdict.domain,
        source_page: sourcePage,
      },
      onTrackEvent
    );

    if (typeof onAuditOpen === "function") {
      onAuditOpen(verdict.handoffUrl);
    } else if (typeof window !== "undefined" && typeof window.open === "function") {
      window.open(verdict.handoffUrl, "_blank", "noopener,noreferrer");
    }
  };

  const cls = ["eb-eubat", className].filter(Boolean).join(" ");
  const hasVerifiedBrands = validBrands.length > 0;

  return (
    <section
      id="eu-battery-compliance-directory"
      className={cls}
      aria-labelledby="eb-eubat-heading"
      data-eu-battery-directory="true"
      data-directory-state={hasVerifiedBrands ? "verified" : "cold-start"}
      data-source-page={sourcePage}
      data-sort-neutral="true"
    >
      <div className="eb-eubat-head">
        <span className="eb-eubat-kicker">
          EU-Verordnung (EU) 2023/1542 &amp; BFSG
        </span>
        <h2 id="eb-eubat-heading">{DIRECTORY_TITLE_DE}</h2>
      </div>

      {hasVerifiedBrands ? (
        <div data-eubat-body="true">
          <div className="eb-eubat-cards" data-eubat-brand-list="verified">
            {validBrands.map((brand) => (
              <article
                key={brand.domain}
                className="eb-eubat-card"
                data-verified-domain={brand.domain}
              >
                <div className="eb-eubat-card-top">
                  <div>
                    <strong className="eb-eubat-brand">
                      {brand.brandName}
                    </strong>
                    <span className="eb-eubat-domain">{brand.domain}</span>
                  </div>
                  <span className="eb-eubat-cat">{brand.category}</span>
                </div>
                <div className="eb-eubat-card-bottom">
                  <span
                    className="eb-eubat-badge"
                    data-zero-cookie-badge="true"
                  >
                    <svg
                      width="14"
                      height="14"
                      viewBox="0 0 16 16"
                      fill="none"
                      aria-hidden="true"
                      focusable="false"
                    >
                      <path
                        d="M8 1.25L2.75 3.5V7.6C2.75 10.95 5.01 13.98 8 14.75C10.99 13.98 13.25 10.95 13.25 7.6V3.5L8 1.25Z"
                        stroke="#065F46"
                        strokeWidth="1.5"
                        strokeLinejoin="round"
                      />
                      <path
                        d="M5.6 8.1L7.25 9.75L10.6 6.25"
                        stroke="#065F46"
                        strokeWidth="1.6"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                    </svg>
                    <span>{VERIFIED_BADGE_LABEL}</span>
                  </span>
                  <a
                    className="eb-eubat-link"
                    href={brand.href}
                    target="_blank"
                    rel="ugc noopener"
                  >
                    Nachweis prüfen →
                  </a>
                </div>
              </article>
            ))}
          </div>
          <p className="eb-eubat-uwg" data-uwg-disclosure="true">
            {UWG_DISCLOSURE_DE}
          </p>
        </div>
      ) : (
        <div className="eb-eubat-coldstart" data-eubat-coldstart="true">
          <div className="eb-eubat-countdown-row">
            <span className="eb-eubat-countdown-pill" data-eubat-countdown="true">
              Noch <strong>{daysRemaining}</strong> Tage bis{" "}
              {EU_BATTERY_DEADLINE_LABEL_DE}
            </span>
            <span className="eb-eubat-mandate">
              18. Februar 2027 · EU-Batterieverordnung QR &amp; Digitaler
              Batteriepass Pflicht
            </span>
          </div>
          <p className="eb-eubat-benchmark">{COLD_START_BENCHMARK_DE}</p>
          <p className="eb-eubat-uwg" data-uwg-disclosure="true">
            {UWG_DISCLOSURE_DE}
          </p>
        </div>
      )}

      <div className="eb-eubat-b2b">
        <form className="eb-eubat-form" onSubmit={handleSubmit} noValidate>
          <label className="eb-eubat-label" htmlFor="eb-eubat-domain-input">
            {B2B_AUDIT_PROMPT_DE}
          </label>
          <div className="eb-eubat-controls">
            <input
              id="eb-eubat-domain-input"
              name="domain"
              type="text"
              inputMode="url"
              autoComplete="off"
              spellCheck={false}
              placeholder="ihre-marke.de"
              aria-describedby="eb-eubat-status"
              value={domainInput}
              onChange={(e) => {
                setDomainInput(e.target.value);
                if (statusNote) setStatusNote("");
              }}
            />
            <button type="submit">Vorab-Check starten →</button>
          </div>
          {statusNote ? (
            <p
              id="eb-eubat-status"
              className="eb-eubat-status"
              role="status"
              aria-live="polite"
            >
              {statusNote}
            </p>
          ) : null}
        </form>
      </div>
    </section>
  );
}

export default EuBatteryComplianceDirectory;
