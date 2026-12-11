import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  B2B_AUDIT_PROMPT_DE,
  CACHE_REVALIDATE_SECONDS,
  COLD_START_BENCHMARK_DE,
  EU_BATTERY_DEADLINE_LABEL_DE,
  FETCH_TIMEOUT_MS,
  GA4_HANDOFF_EVENT,
  NEGATIVE_ICP_NOTE_DE,
  PROBE_USER_AGENT,
  UWG_DISCLOSURE_DE,
  VERIFIED_BADGE_LABEL,
  VERIFIED_BRANDS_ENDPOINT,
  buildB2bAuditHandoffUrl,
  computeDaysUntilEuBatteryMandate,
  escapeHtml,
  evaluateB2bAuditSubmission,
  fetchVerifiedEcobackBrands,
  isEcobackGa4Allowed,
  isNegativeIcpGiant,
  mountEuBatteryComplianceDirectory,
  normalizeBareHostname,
  renderEuBatteryComplianceDirectoryHtml,
  trackEcobackB2bAuditHandoff,
} from "../site/assets/eu-battery-compliance.mjs";
import {
  buildEuBatteryCompliance,
  injectEuBatteryComplianceBlock,
} from "./build_eu_battery_compliance.mjs";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const SITE_DIR = path.resolve(__dirname, "../site");

/**
 * Minimal deterministic DOM stub for exercising `mountEuBatteryComplianceDirectory`
 * form submission, status messaging,GA4 tracking, and `window.open` handoff in Node.
 */
function createMountedWidgetDom({
  brands = [],
  now = "2026-12-11T12:00:00Z",
  sourcePage = "/rechner.html",
  userAgent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
  webdriver = false,
  doNotTrack = null,
  globalPrivacyControl = false,
  search = "",
  analyticsChoice = null,
} = {}) {
  const html = renderEuBatteryComplianceDirectoryHtml({
    brands,
    now,
    sourcePage,
  });

  const countdownEl = {
    innerHTML: "",
  };
  const inputListeners = {};
  const inputEl = {
    value: "",
    addEventListener(type, fn) {
      inputListeners[type] = fn;
    },
    triggerInput(val) {
      this.value = val;
      if (inputListeners.input) inputListeners.input();
    },
  };
  const statusEl = {
    textContent: "",
    hidden: true,
    dataset: {},
  };
  const formListeners = {};
  const formEl = {
    addEventListener(type, fn) {
      formListeners[type] = fn;
    },
    submit() {
      let prevented = false;
      if (formListeners.submit) {
        formListeners.submit({
          preventDefault() {
            prevented = true;
          },
        });
      }
      return prevented;
    },
  };
  const bodyEl = {
    innerHTML: "",
  };

  const root = {
    dataset: {
      sourcePage,
      directoryState: brands.length > 0 ? "verified" : "cold-start",
    },
    querySelector(selector) {
      if (selector === "[data-eubat-countdown]") return countdownEl;
      if (selector === "[data-eubat-form]") return formEl;
      if (selector === 'input[name="domain"]') return inputEl;
      if (selector === "[data-eubat-status]") return statusEl;
      if (selector === "[data-eubat-body]") return bodyEl;
      return null;
    },
  };

  const openedUrls = [];
  const gtagEvents = [];
  const frameDataLayer = [];

  const analyticsFrame = {
    isConnected: true,
    contentWindow: {
      dataLayer: frameDataLayer,
    },
  };

  const doc = {
    querySelector(selector) {
      if (selector === 'iframe[title="Optional analytics"]') {
        return analyticsFrame;
      }
      if (selector === "script[data-ga4-id][data-ga4-host]") {
        return { dataset: {} };
      }
      return null;
    },
    createElement() {
      return {
        innerHTML: "",
        querySelector() {
          return null;
        },
      };
    },
  };

  const win = {
    open(url) {
      openedUrls.push(url);
    },
    gtag(...args) {
      gtagEvents.push(args);
    },
  };

  const nav = {
    userAgent,
    webdriver,
    doNotTrack,
    globalPrivacyControl,
  };

  const loc = {
    pathname: sourcePage,
    search,
  };

  const storage = {
    getItem(key) {
      return key === "fleet_ga4_choice_v1" ? analyticsChoice : null;
    },
  };

  mountEuBatteryComplianceDirectory(/** @type {any} */ (root), {
    now,
    enableLiveRefresh: false,
    win: /** @type {any} */ (win),
    doc: /** @type {any} */ (doc),
    nav: /** @type {any} */ (nav),
    loc: /** @type {any} */ (loc),
    storage,
  });

  return {
    html,
    root,
    inputEl,
    statusEl,
    formEl,
    countdownEl,
    openedUrls,
    gtagEvents,
    frameDataLayer,
  };
}

test("fetchVerifiedEcobackBrands sends FleetAnalyticsProbe/1.0 UA, 3600s cache, and degrades gracefully on timeout/offline/HTTP 500", async () => {
  let capturedUrl = "";
  /** @type {any} */
  let capturedInit = null;

  const okRes = await fetchVerifiedEcobackBrands({
    fetchFn: async (url, init) => {
      capturedUrl = String(url);
      capturedInit = init;
      return /** @type {any} */ ({
        ok: true,
        status: 200,
        async json() {
          return {
            brands: [
              {
                brandName: "Solakon GmbH",
                domain: "https://www.solakon.de/balkonkraftwerk",
                category: "Balkonkraftwerk & Speicher",
              },
            ],
          };
        },
      });
    },
  });

  assert.equal(
    capturedUrl,
    "https://siteready.agiscorecard.com/api/public/verified-ecoback-brands"
  );
  assert.equal(capturedUrl, VERIFIED_BRANDS_ENDPOINT);
  assert.equal(capturedInit.headers["User-Agent"], PROBE_USER_AGENT);
  assert.equal(capturedInit.headers["User-Agent"], "FleetAnalyticsProbe/1.0");
  assert.deepEqual(capturedInit.next, { revalidate: CACHE_REVALIDATE_SECONDS });
  assert.equal(CACHE_REVALIDATE_SECONDS, 3600);
  assert.equal(FETCH_TIMEOUT_MS, 2500);
  assert.equal(okRes.fallback, false);
  assert.equal(okRes.brands.length, 1);
  assert.equal(okRes.brands[0].domain, "solakon.de");

  // 1. Hung upstream -> aborts cleanly within timeoutMs and returns fallback
  const timeoutRes = await fetchVerifiedEcobackBrands({
    timeoutMs: 40,
    fetchFn: () => new Promise(() => {}),
  });
  assert.deepEqual(timeoutRes, { brands: [], fallback: true });

  // 2. Network offline rejection -> graceful fallback
  const offlineRes = await fetchVerifiedEcobackBrands({
    fetchFn: async () => {
      throw new Error("ECONNREFUSED");
    },
  });
  assert.deepEqual(offlineRes, { brands: [], fallback: true });

  // 3. HTTP 503 error -> graceful fallback
  const httpErrRes = await fetchVerifiedEcobackBrands({
    fetchFn: async () =>
      /** @type {any} */ ({
        ok: false,
        status: 503,
        async json() {
          return { error: "unavailable" };
        },
      }),
  });
  assert.deepEqual(httpErrRes, { brands: [], fallback: true });

  // 4. Malformed JSON -> graceful fallback
  const badJsonRes = await fetchVerifiedEcobackBrands({
    fetchFn: async () =>
      /** @type {any} */ ({
        ok: true,
        status: 200,
        async json() {
          throw new SyntaxError("Unexpected token <");
        },
      }),
  });
  assert.deepEqual(badJsonRes, { brands: [], fallback: true });

  // 5. Build injector succeeds without crashing calculator page when upstream times out
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "ecoback-eubat-test-"));
  try {
    fs.mkdirSync(path.join(tmpDir, "assets"), { recursive: true });
    for (const asset of [
      "eu-battery-compliance.mjs",
      "eu-battery-compliance.css",
    ]) {
      fs.copyFileSync(
        path.join(SITE_DIR, "assets", asset),
        path.join(tmpDir, "assets", asset)
      );
    }
    fs.copyFileSync(
      path.join(SITE_DIR, "rechner.html"),
      path.join(tmpDir, "rechner.html")
    );

    const buildSummary = await buildEuBatteryCompliance({
      siteDir: tmpDir,
      timeoutMs: 30,
      fetchFn: () => new Promise(() => {}),
    });
    assert.equal(buildSummary.fallback, true);
    assert.equal(buildSummary.brandCount, 0);
    const builtHtml = fs.readFileSync(path.join(tmpDir, "rechner.html"), "utf8");
    assert.ok(builtHtml.includes('id="country-form"'));
    assert.ok(builtHtml.includes('id="result-heading"'));
    assert.ok(builtHtml.includes('id="eu-battery-compliance-directory"'));
    assert.ok(builtHtml.includes('data-directory-state="cold-start"'));
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test("Dual-state rendering: cold-start ([]) renders 18.02.2027 countdown + self-check with zero fake brands; verified feed renders rel='ugc noopener' cards + UWG § 5a disclosure", () => {
  // Cold-start state (`brands = []`)
  const coldHtml = renderEuBatteryComplianceDirectoryHtml({
    brands: [],
    now: "2026-12-11T00:00:00+01:00",
    sourcePage: "/rechner.html",
  });

  assert.ok(coldHtml.includes('data-directory-state="cold-start"'));
  assert.ok(coldHtml.includes(EU_BATTERY_DEADLINE_LABEL_DE));
  assert.ok(coldHtml.includes("18. Februar 2027"));
  assert.ok(coldHtml.includes("Noch <strong>69</strong> Tage bis 18.02.2027"));
  assert.ok(coldHtml.includes(escapeHtml(COLD_START_BENCHMARK_DE)));
  assert.ok(coldHtml.includes(escapeHtml(B2B_AUDIT_PROMPT_DE)));
  assert.ok(coldHtml.includes('placeholder="ihre-marke.de"'));
  assert.ok(!coldHtml.includes("data-verified-domain="));
  assert.ok(!coldHtml.includes('data-eubat-brand-list="verified"'));

  // Countdown clamps at 0 after 18.02.2027
  assert.equal(
    computeDaysUntilEuBatteryMandate("2027-03-01T00:00:00+01:00"),
    0
  );

  // Non-empty verified state (`brands.length > 0`)
  const verifiedHtml = renderEuBatteryComplianceDirectoryHtml({
    brands: [
      {
        brandName: "Solakon",
        domain: "solakon.de",
        category: "Balkonkraftwerk & Speicher",
        href: "https://siteready.agiscorecard.com/scorecard/eu-audit/solakon.de",
      },
      {
        brandName: "Priwatt",
        domain: "priwatt.de",
        category: "Steckersolar",
        href: "https://priwatt.de",
      },
    ],
    now: "2026-12-11T00:00:00+01:00",
    sourcePage: "/rechner.html",
  });

  assert.ok(verifiedHtml.includes('data-directory-state="verified"'));
  assert.ok(verifiedHtml.includes('data-verified-domain="solakon.de"'));
  assert.ok(verifiedHtml.includes('data-verified-domain="priwatt.de"'));
  assert.ok(verifiedHtml.includes(escapeHtml(VERIFIED_BADGE_LABEL)));
  assert.ok(verifiedHtml.includes('data-zero-cookie-badge="true"'));
  assert.ok(verifiedHtml.includes("<svg"));
  assert.ok(verifiedHtml.includes('rel="ugc noopener"'));
  assert.ok(verifiedHtml.includes(escapeHtml(UWG_DISCLOSURE_DE)));
  assert.ok(!verifiedHtml.includes('data-eubat-coldstart="true"'));
});

test("Defense-in-depth Negative ICP guard blocks enterprise giants both server-side and client-side with 0 ecoback_b2b_audit_handoff events", async () => {
  const blockedDomains = [
    "de.ecoflow.com",
    "ecoflow.com",
    "ankersolix.com",
    "anker.com",
    "sigenergy.com",
    "jackery.de",
    "bluetti.de",
    "bluettipower.eu",
    "zendure.de",
    "sonnen.de",
    "bosch-ebike.com",
    "ugreen.com",
    "baseus.com",
    "dji.com",
  ];

  for (const giantDomain of blockedDomains) {
    assert.equal(isNegativeIcpGiant(giantDomain), true, giantDomain);
    assert.equal(buildB2bAuditHandoffUrl(giantDomain), null, giantDomain);
  }

  // Server-side feed filter strips all Negative ICP records while keeping genuine SMBs
  const serverFiltered = await fetchVerifiedEcobackBrands({
    fetchFn: async () =>
      /** @type {any} */ ({
        ok: true,
        status: 200,
        async json() {
          return {
            brands: [
              { brandName: "EcoFlow DE", domain: "de.ecoflow.com" },
              { brandName: "Anker SOLIX", domain: "ankersolix.com" },
              { brandName: "Sigenergy", domain: "sigenergy.com" },
              { brandName: "Bosch eBike", domain: "bosch-ebike.com" },
              { brandName: "Jackery", domain: "jackery.com" },
              { brandName: "Bluetti", domain: "bluettipower.com" },
              { brandName: "Zendure", domain: "zendure.com" },
              { brandName: "Sonnen", domain: "sonnen.de" },
              { brandName: "Ugreen", domain: "ugreen.com" },
              { brandName: "Baseus", domain: "baseus.com" },
              { brandName: "DJI Power", domain: "dji.com" },
              {
                brandName: "Solakon",
                domain: "solakon.de",
                category: "Balkonkraftwerk",
              },
            ],
          };
        },
      }),
  });

  assert.equal(serverFiltered.fallback, false);
  assert.deepEqual(
    serverFiltered.brands.map((b) => b.domain),
    ["solakon.de"]
  );

  // Client-side form submission on de.ecoflow.com, ankersolix.com, sigenergy.com
  const widget = createMountedWidgetDom({ sourcePage: "/rechner.html" });
  for (const input of [
    "de.ecoflow.com",
    "https://www.ankersolix.com/de",
    "sigenergy.com",
  ]) {
    widget.inputEl.triggerInput(input);
    const prevented = widget.formEl.submit();
    assert.equal(prevented, true);
    assert.equal(widget.statusEl.hidden, false);
    assert.equal(widget.statusEl.textContent, NEGATIVE_ICP_NOTE_DE);
  }
  assert.equal(widget.openedUrls.length, 0);
  assert.equal(widget.gtagEvents.length, 0);
  assert.equal(widget.frameDataLayer.length, 0);
});

test("Valid SMB domain (solakon.de) builds exact SiteReady EU audit URL, fires ecoback_b2b_audit_handoff, and respects bot/probe exclusions", () => {
  assert.equal(
    normalizeBareHostname("https://www.Solakon.de/shop?utm=1#top"),
    "solakon.de"
  );

  const exactExpectedUrl =
    "https://siteready.agiscorecard.com/scorecard/eu-audit/solakon.de?h=ecoback_de&utm_source=getecoback&utm_medium=calc_widget";

  assert.equal(buildB2bAuditHandoffUrl("solakon.de"), exactExpectedUrl);
  assert.equal(
    buildB2bAuditHandoffUrl("https://www.solakon.de/speicher"),
    exactExpectedUrl
  );

  const verdict = evaluateB2bAuditSubmission("https://www.solakon.de/");
  assert.equal(verdict.status, "ok");
  assert.equal(verdict.domain, "solakon.de");
  assert.equal(verdict.handoffUrl, exactExpectedUrl);

  // Human browser -> fires 1 GA4 event + opens exact handoff URL
  const humanWidget = createMountedWidgetDom({ sourcePage: "/rechner.html" });
  humanWidget.inputEl.triggerInput("https://www.solakon.de/balkonkraftwerk");
  humanWidget.formEl.submit();

  assert.deepEqual(humanWidget.openedUrls, [exactExpectedUrl]);
  assert.equal(humanWidget.gtagEvents.length, 1);
  assert.deepEqual(humanWidget.gtagEvents[0], [
    "event",
    GA4_HANDOFF_EVENT,
    {
      target_domain: "solakon.de",
      source_page: "/rechner.html",
    },
  ]);
  assert.equal(humanWidget.frameDataLayer.length, 1);
  assert.equal(humanWidget.frameDataLayer[0][0], "event");
  assert.equal(humanWidget.frameDataLayer[0][1], "ecoback_b2b_audit_handoff");
  assert.equal(humanWidget.frameDataLayer[0][2].target_domain, "solakon.de");
  assert.equal(humanWidget.frameDataLayer[0][2].source_page, "/rechner.html");

  // Bot / probe / DNT / GPC / opt-out exclusions -> opens URL for user, fires 0 GA4 events
  const suppressedContexts = [
    { userAgent: "FleetAnalyticsProbe/1.0" },
    { userAgent: "Mozilla/5.0 (compatible; Googlebot/2.1)" },
    { webdriver: true },
    { doNotTrack: "1" },
    { globalPrivacyControl: true },
    { search: "?__probe=1" },
    { analyticsChoice: "denied" },
  ];

  for (const ctx of suppressedContexts) {
    assert.equal(isEcobackGa4Allowed(ctx), false);
    const botWidget = createMountedWidgetDom({
      sourcePage: "/rechner.html",
      ...ctx,
    });
    botWidget.inputEl.triggerInput("solakon.de");
    botWidget.formEl.submit();
    assert.deepEqual(botWidget.openedUrls, [exactExpectedUrl]);
    assert.equal(botWidget.gtagEvents.length, 0);
    assert.equal(botWidget.frameDataLayer.length, 0);
  }

  // Direct trackEcobackB2bAuditHandoff guard refuses Negative ICP even if called directly
  let directTracked = 0;
  assert.equal(
    trackEcobackB2bAuditHandoff(
      { target_domain: "de.ecoflow.com", source_page: "/rechner.html" },
      { trackFn: () => directTracked++ }
    ),
    false
  );
  assert.equal(directTracked, 0);
});

test("Shipped /rechner.html mounts EuBatteryComplianceDirectory cleanly below calculator results without interfering with ROI workspace", () => {
  const rechnerHtml = fs.readFileSync(
    path.join(SITE_DIR, "rechner.html"),
    "utf8"
  );
  const resultsIdx = rechnerHtml.indexOf('id="result-heading"');
  const directoryIdx = rechnerHtml.indexOf(
    'id="eu-battery-compliance-directory"'
  );
  const articleIdx = rechnerHtml.indexOf("<article>");

  assert.ok(resultsIdx > 0, "Calculator results section present");
  assert.ok(
    directoryIdx > resultsIdx,
    "EU Battery compliance directory mounted strictly below calculator results"
  );
  assert.ok(
    directoryIdx < articleIdx,
    "EU Battery compliance directory mounted right above editorial article"
  );
  assert.ok(rechnerHtml.includes('data-sort-neutral="true"'));

  // Idempotency check on injector
  const once = injectEuBatteryComplianceBlock(rechnerHtml, {
    brands: [],
    now: "2026-12-11T00:00:00+01:00",
    version: "testversion1",
  });
  const twice = injectEuBatteryComplianceBlock(once, {
    brands: [],
    now: "2026-12-11T00:00:00+01:00",
    version: "testversion1",
  });
  assert.equal(once, twice);
});
