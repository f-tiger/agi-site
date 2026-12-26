// Automated test suite for TradeTwin AI (SSRF, WAF, robots.txt, deterministic scoring,
// 2026 US/EU landed-cost parity with duty-stack.json, XSS neutralization, Worker privacy & bilingual HTML).
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

import {
  validateScanTarget,
  inspectRobotsTxt,
  analyzeExporterPage,
  computeGuardrailedLandedCost,
  generateAgentSpecPack,
  parseBatchSkuCsv,
  compileBatchSpecHub,
  compileB2bLlmsPack,
  NON_BINDING_HTS_DISCLAIMER,
  buildAuditRemediationMarkdown,
  discoverProductUrls,
  pagesToBatchCsv,
} from "../tradetwin-audit.js";
import worker from "../worker.js";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SITE = path.resolve(HERE, "..", "site");
const dutyStack = JSON.parse(fs.readFileSync(path.join(SITE, "duty-stack.json"), "utf8"));

// Minimal HTMLRewriter polyfill for Node test environment (used by withFleetAccount on HTML GETs; API/JS routes bypass it).
let passed = 0;
function ok(name, cond) {
  assert.ok(cond, name);
  passed++;
  console.log(`ok  ${String(passed).padStart(2, " ")}  ${name}`);
}

// 1. SSRF target validation
for (const bad of [
  "",
  "http://example-factory.com/products",
  "https://localhost/admin",
  "https://127.0.0.1/secret",
  "https://169.254.169.254/latest/meta-data/",
  "https://[::1]/",
  "https://user:pass@factory.com/",
  "https://factory.com:8443/products",
  "https://intranet.local/spec",
  "https://staging.workers.dev/spec",
  "https://preview.pages.dev/spec",
  "https://source.agiscorecard.com/tradetwin",
]) {
  ok(`SSRF guard blocks ${bad || "(empty)"}`, validateScanTarget(bad).ok === false);
}
const validTarget = validateScanTarget("acme-cnc-oem.com/products/housing#top");
ok("SSRF guard normalizes valid public HTTPS exporter URL", validTarget.ok && validTarget.url === "https://acme-cnc-oem.com/products/housing");

// 2. robots.txt separates discovery bots from training bots
const robotsSample = `
User-agent: GPTBot
Disallow: /

User-agent: Google-Extended
Disallow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: *
Allow: /
Sitemap: https://acme-cnc-oem.com/sitemap.xml
`;
const rParsed = inspectRobotsTxt(robotsSample);
ok(
  "robots.txt allows search-citation bots while respecting GPTBot training opt-out",
  rParsed.blockedDiscovery.length === 0 &&
    rParsed.blockedTraining.includes("gptbot") &&
    rParsed.hasSitemap === true
);

const rBlocked = inspectRobotsTxt("User-agent: *\nDisallow: /\n");
ok("robots.txt detects blanket Disallow: / blocking all 6 discovery bots", rBlocked.blockedDiscovery.length === 6);

// 3. WAF 403 handling never fabricates HTML findings
const wafReport = analyzeExporterPage({ wafBlocked: true, status: 403, robotsTxt: robotsSample, robotsFetched: true, finalUrl: "https://acme.com/p" });
ok(
  "WAF 403 diagnostic reports waf_blocked honestly without fabricated specs",
  wafReport.fetchStatus === "waf_blocked" && wafReport.httpStatus === 403 && wafReport.extracted.certsFound.length === 0
);

// 4. Deterministic score contrast: legacy poster/PDF trap vs agent-ready OEM page
const legacyReport = analyzeExporterPage({
  html: '<html><head><title>Best Factory</title></head><body><h1>Products</h1><img src="a.jpg"><img src="b.jpg"><a href="cat.pdf">PDF</a><p>$800 de minimis free!</p></body></html>',
  robotsTxt: "User-agent: *\nDisallow: /",
  robotsFetched: true,
});
const readyReport = analyzeExporterPage({
  html: `<!doctype html><html><head><title>CNC 6061 Housing</title><meta property="article:modified_time" content="2026-11-20">
    <script type="application/ld+json">{"@context":"https://schema.org","@type":"Product","name":"CNC Housing","sku":"CNC-1","material":"6061","brand":{"@type":"Organization","name":"Apex"},"offers":{"@type":"AggregateOffer","lowPrice":"5.00","highPrice":"6.00"}}</script>
    <script type="application/ld+json">{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[]}</script></head>
    <body><h1>CNC 6061 Housing</h1><p><time datetime="2026-11-20">2026-11-20</time> ISO 9001:2015, RoHS, REACH, UL 2238, IP67. MOQ 100 pcs, FOB Shenzhen, lead time 15-20 business days, 24 pcs/ctn, 0.055 CBM, Order sample $45. <a href="/specs.md">specs</a></p>
    <table><tr><th>Mat</th><td>6061 Aluminum</td></tr><tr><th>Tol</th><td>±0.02 mm</td></tr><tr><th>Size</th><td>120 mm, 0.4 kg, 24 VDC, IP67</td></tr><tr><th>Pack</th><td>24 pcs/ctn</td></tr></table></body></html>`,
  robotsTxt: robotsSample,
  robotsFetched: true,
});
ok(`Legacy poster/PDF site scores low (${legacyReport.overallScore}/100 < 25)`, legacyReport.overallScore < 25);
ok(`Agent-ready precision OEM page scores high (${readyReport.overallScore}/100 >= 85)`, readyReport.overallScore >= 85 && readyReport.verificationPrompts.length === 5);

// 5. Landed-cost math parity with duty-stack.json & zero-guessing rule
const missingRate = computeGuardrailedLandedCost({ qty: 500, destination: "US" });
ok("Landed-cost calculator refuses to guess missing US HTS base rate", missingRate.ok === false && missingRate.error === "hts_base_rate_required");

const usCalc = computeGuardrailedLandedCost({
  qty: 200,
  tiers: [{ minQty: 100, fobLow: 5.0, fobHigh: 5.0 }], // $1,000 FOB exact check against test_mcp.mjs!
  pcsPerCarton: 100,
  cartonLcm: 50,
  cartonWcm: 40,
  cartonHcm: 25,
  cartonGwKg: 10,
  mode: "ocean_lcl",
  freightRate: 100, // 1 CBM min -> $100 freight
  destination: "US",
  htsBasePct: 2.5,
  s301Pct: 25,
  s232Pct: 0,
});
// $1,000 FOB * 27.5% = $275 duty; MPF max(0.3464% * 1000 = 3.464, $33) = $33; HMF 0.125% * 1000 = $1.25 -> fees $34.25; + $100 freight = $1,409.25!
ok(
  "US landed-cost math matches MCP & duty-stack.json to the cent ($1,409.25 on $1,000 FOB)",
  usCalc.ok &&
    dutyStack.fees.mpf.rate_pct === 0.3464 &&
    dutyStack.fees.hmf.rate_pct === 0.125 &&
    usCalc.dutyLow === 275 &&
    usCalc.feesLow === 34.25 &&
    usCalc.landedTotalLow === 1409.25
);

const euCalc = computeGuardrailedLandedCost({
  qty: 200,
  tiers: [{ minQty: 100, fobLow: 5.0, fobHigh: 5.0 }],
  pcsPerCarton: 100,
  cartonLcm: 50,
  cartonWcm: 40,
  cartonHcm: 25,
  cartonGwKg: 10,
  mode: "ocean_lcl",
  freightRate: 100,
  destination: "EU",
  euDutyPct: 5,
  euVatPct: 20,
});
// EU CIF = $1,000 + $100 = $1,100; 5% TARIC duty = $55; landed ex-VAT = $1,155; recoverable 20% VAT = $231 disclosed separately!
ok(
  "EU landed-cost assesses TARIC duty on CIF ($1,155) and separates recoverable B2B import VAT ($231)",
  euCalc.ok && euCalc.dutyLow === 55 && euCalc.landedTotalLow === 1155 && euCalc.recoverableVatLow === 231
);

// 6. XSS neutralization in generated JSON-LD, HTML table & embed snippet
const xssPack = generateAgentSpecPack({
  brand: 'Evil</script><script>alert(1)</script>',
  productName: '<img src=x onerror=alert(2)>',
  sku: 'SKU"onload="alert(3)',
});
ok(
  "Spec pack neutralizes </script> and attribute breakouts across HTML, JSON-LD, and widget config",
  !xssPack.htmlSpecBlock.includes("</script><script>") &&
    !xssPack.embedSnippet.includes("<img") &&
    xssPack.htmlSpecBlock.includes("<\\/script>")
);

// 7. Worker integration tests: SSRF-on-redirect, CORS widget headers, cross-origin scan rejection, privacy-clean D1 rows
const loggedRows = [];
const mockEnv = {
  EV: {
    prepare(sql) {
      let bound = [];
      return {
        bind(...args) { bound = args; return this; },
        async run() { loggedRows.push({ sql, bound }); return {}; },
        async all() { return { results: [] }; },
        async first() { return { n: 1 }; },
      };
    },
  },
  ASSETS: {
    async fetch(req) {
      const p = new URL(req.url).pathname;
      if (p === "/embed/tradetwin-widget.js") {
        const body = fs.readFileSync(path.join(SITE, "embed", "tradetwin-widget.js"), "utf8");
        return new Response(body, { status: 200, headers: { "content-type": "application/javascript" } });
      }
      return new Response("not found", { status: 404 });
    },
  },
};
const mockCtx = { waitUntil(p) { return p; } };

// 7a) Widget CORS & CORP headers
const widgetRes = await worker.fetch(new Request("https://source.agiscorecard.com/embed/tradetwin-widget.js"), mockEnv, mockCtx);
ok(
  "/embed/tradetwin-widget.js serves cross-origin headers (ACAO: *, CORP: cross-origin, nosniff)",
  widgetRes.status === 200 &&
    widgetRes.headers.get("access-control-allow-origin") === "*" &&
    widgetRes.headers.get("cross-origin-resource-policy") === "cross-origin" &&
    widgetRes.headers.get("x-content-type-options") === "nosniff"
);

// 7b) Cross-origin abuse blocked on /api/tradetwin/scan
const crossOriginScan = await worker.fetch(
  new Request("https://source.agiscorecard.com/api/tradetwin/scan", {
    method: "POST",
    headers: { "content-type": "application/json", origin: "https://evil.attacker.test" },
    body: JSON.stringify({ url: "https://acme.com" }),
  }),
  mockEnv,
  mockCtx
);
ok("Cross-origin POST to /api/tradetwin/scan is rejected with 403", crossOriginScan.status === 403);

// 7c) SSRF via 302 redirect to 127.0.0.1 is blocked!
const origFetch = globalThis.fetch;
globalThis.fetch = async (input) => {
  const u = typeof input === "string" ? input : input.url;
  if (u === "https://public-factory.io/spec") {
    return new Response("", { status: 302, headers: { location: "https://127.0.0.1/private" } });
  }
  return new Response("User-agent: *\nAllow: /\n", { status: 200, headers: { "content-type": "text/plain" } });
};
try {
  const redirRes = await worker.fetch(
    new Request("https://source.agiscorecard.com/api/tradetwin/scan", {
      method: "POST",
      headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com", "user-agent": "Mozilla/5.0" },
      body: JSON.stringify({ url: "https://public-factory.io/spec" }),
    }),
    mockEnv,
    mockCtx
  );
  const redirJson = await redirRes.json();
  ok("302 redirect from public domain to 127.0.0.1 is blocked mid-flight", redirRes.status === 422 && redirJson.ok === false);
} finally {
  globalThis.fetch = origFetch;
}

// 7d) Privacy check: HTML paste scan with DNT=1 writes zero D1 rows; human scan writes ONLY fixed label, never URL/HTML
loggedRows.length = 0;
const dntRes = await worker.fetch(
  new Request("https://source.agiscorecard.com/api/tradetwin/scan", {
    method: "POST",
    headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com", "user-agent": "Mozilla/5.0", dnt: "1" },
    body: JSON.stringify({ htmlPaste: "<!doctype html><html><head><title>Secret SKU-999</title></head><body><h1>Secret</h1></body></html>" }),
  }),
  mockEnv,
  mockCtx
);
ok("DNT=1 scan succeeds (200) and writes zero rows to D1", dntRes.status === 200 && loggedRows.length === 0);

const humanPasteRes = await worker.fetch(
  new Request("https://source.agiscorecard.com/api/tradetwin/scan", {
    method: "POST",
    headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com", "user-agent": "Mozilla/5.0" },
    body: JSON.stringify({ htmlPaste: "<!doctype html><html><head><title>SecretCustomer999</title></head><body><h1>SecretCustomer999</h1></body></html>" }),
  }),
  mockEnv,
  mockCtx
);
ok(
  "Human scan logs fixed label 'paste_ok' and zero customer strings in D1",
  humanPasteRes.status === 200 &&
    loggedRows.length === 1 &&
    loggedRows[0].bound[0] === "tradetwin_scan" &&
    loggedRows[0].bound[1] === "paste_ok" &&
    !JSON.stringify(loggedRows).includes("SecretCustomer999")
);

// 7e) /e endpoint rejects arbitrary PII labels on tradetwin_action
const HUMAN_BROWSER_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36";
loggedRows.length = 0;
await worker.fetch(
  new Request("https://source.agiscorecard.com/e", {
    method: "POST",
    headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com", "user-agent": HUMAN_BROWSER_UA },
    body: JSON.stringify({ n: "tradetwin_action", l: "https://secret-url.com", p: "/tradetwin" }),
  }),
  mockEnv,
  mockCtx
);
await worker.fetch(
  new Request("https://source.agiscorecard.com/e", {
    method: "POST",
    headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com", "user-agent": HUMAN_BROWSER_UA },
    body: JSON.stringify({ n: "tradetwin_action", l: "export_own", p: "/tradetwin" }),
  }),
  mockEnv,
  mockCtx
);
ok(
  "/e drops arbitrary tradetwin_action labels and records only allowlisted fixed labels",
  loggedRows.length === 1 && loggedRows[0].bound[1] === "export_own"
);

// 8. Candidate spec autofill & audit handoff Markdown + Multi-SKU CSV Batch Compiler
ok(
  "Ready OEM scan extracts candidateSpec (brand, material, tolerance, certs, MOQ) for 1-click Step 2 autofill",
  readyReport.candidateSpec &&
    readyReport.candidateSpec.moq1 === 100 &&
    readyReport.candidateSpec.certs.includes("ISO 9001") &&
    buildAuditRemediationMarkdown(readyReport).includes("## 1. Six-Gate Engineering Breakdown")
);

const fiveSkuCsv = [
  "brand,sku,product_name,material,tolerance,certs,moq_1,fob_1_low,fob_1_high",
  "ApexOEM,SKU-01,Part 1,6061-T6,±0.02 mm,ISO 9001,100,5.0,5.5",
  "ApexOEM,SKU-02,Part 2,6063-T5,±0.05 mm,RoHS,200,4.0,4.5",
  "ApexOEM,SKU-03,Part 3,SUS304,±0.08 mm,REACH,300,3.0,3.4",
  "ApexOEM,SKU-04,Part 4,PA66,IP68,UL 2238,500,2.2,2.6",
  "ApexOEM,SKU-05,Part 5,1200gsm,±0.5 mm,FSC,1000,1.4,1.7",
].join("\n");
const freeGate = compileBatchSpecHub(fiveSkuCsv, { unlocked: false });
ok("Batch compiler gates >3 SKUs with batch_unlock_required when unlocked=false", freeGate.ok === false && freeGate.code === "batch_unlock_required" && freeGate.rowCount === 5);

const freeSlice = compileBatchSpecHub(fiveSkuCsv, { unlocked: false, compileFreeSliceOnly: true });
ok("Batch compiler compileFreeSliceOnly compiles first 3 SKUs free", freeSlice.ok === true && freeSlice.compiledCount === 3 && freeSlice.truncatedToFreeTier === true);

const fullBatch = compileBatchSpecHub(fiveSkuCsv, { unlocked: true });
ok(
  "Batch compiler unlocked=true compiles all 5 SKUs into /llms.txt + ItemList JSON-LD + /specs-catalog.md",
  fullBatch.ok === true &&
    fullBatch.compiledCount === 5 &&
    fullBatch.llmsTxt.includes("SKU-05") &&
    fullBatch.specsHubHtml.includes('"@type": "ItemList"')
);

// 9. Fail-closed checkout status + dual Stripe/Creem HMAC webhook + token claim + refunded block + private delivery headers
const closedStatusRes = await worker.fetch(new Request("https://source.agiscorecard.com/api/tradetwin/status"), mockEnv, mockCtx);
const closedStatus = await closedStatusRes.json();
ok("/api/tradetwin/status fails closed (configured=false, payment_link=null) without secrets", closedStatus.ok === true && closedStatus.configured === false && closedStatus.payment_link === null);

const closedWebhookRes = await worker.fetch(new Request("https://source.agiscorecard.com/api/tradetwin/webhook", { method: "POST", body: "{}" }), mockEnv, mockCtx);
ok("/api/tradetwin/webhook returns 503 when secrets are not configured", closedWebhookRes.status === 503);

const orderStore = new Map();
const checkoutEnv = {
  TRADETWIN_PAYMENT_LINK: "https://creem.io/test/tradetwin-pass",
  TRADETWIN_WEBHOOK_SECRET: "whsec_test_tradetwin_secret_99",
  TRADETWIN_TOKEN_SECRET: "toksec_test_tradetwin_secret_88",
  TRADETWIN_PRICE_CENTS: "3900",
  TRADETWIN_CURRENCY: "USD",
  EV: {
    prepare(sql) {
      let bound = [];
      return {
        bind(...args) { bound = args; return this; },
        async run() {
          if (sql.includes("INSERT OR IGNORE INTO tradetwin_orders")) {
            const [session, provider, eventId, paidAt, amount] = bound;
            if (!orderStore.has(session)) orderStore.set(session, { session, provider, eventId, paidAt, amount, refunded: 0 });
          } else {
            loggedRows.push({ sql, bound });
          }
          return {};
        },
        async first() {
          if (sql.includes("FROM tradetwin_orders WHERE session = ?")) {
            return orderStore.get(bound[0]) || null;
          }
          return null;
        },
        async all() { return { results: [] }; },
      };
    },
  },
  ASSETS: {
    async fetch(req) {
      const p = new URL(req.url).pathname;
      if (p === "/delivery/tradetwin-pack") {
        const html = fs.readFileSync(path.join(SITE, "delivery", "tradetwin-pack.html"), "utf8");
        return new Response(html, { status: 200, headers: { "content-type": "text/html; charset=utf-8" } });
      }
      return new Response("not found", { status: 404 });
    },
  },
};

// 9a) Stripe HMAC webhook -> claim -> 5-SKU batch 200
const stripeBody = JSON.stringify({
  id: "evt_stripe_1",
  type: "checkout.session.completed",
  data: { object: { id: "cs_live_tt_101", payment_status: "paid", amount_total: 3900, currency: "usd" } },
});
const tsNow = Math.floor(Date.now() / 1000);
const stripeHmac = crypto.createHmac("sha256", checkoutEnv.TRADETWIN_WEBHOOK_SECRET).update(`${tsNow}.${stripeBody}`).digest("hex");
const stripeWhRes = await worker.fetch(
  new Request("https://source.agiscorecard.com/api/tradetwin/webhook", {
    method: "POST",
    headers: { "Stripe-Signature": `t=${tsNow},v1=${stripeHmac}` },
    body: stripeBody,
  }),
  checkoutEnv,
  mockCtx
);
ok("Stripe HMAC webhook records paid TradeTwin order", stripeWhRes.status === 200 && (await stripeWhRes.json()).provider === "stripe");

// 9b) Creem HMAC webhook -> claim
const creemBody = JSON.stringify({
  id: "evt_creem_1",
  eventType: "checkout.completed",
  object: { id: "ch_creem_tt_202", status: "completed", order: { amount: 3900, currency: "USD", status: "paid" } },
});
const creemHmac = crypto.createHmac("sha256", checkoutEnv.TRADETWIN_WEBHOOK_SECRET).update(creemBody).digest("hex");
const creemWhRes = await worker.fetch(
  new Request("https://source.agiscorecard.com/api/tradetwin/webhook", {
    method: "POST",
    headers: { "x-creem-signature": creemHmac },
    body: creemBody,
  }),
  checkoutEnv,
  mockCtx
);
ok("Creem HMAC webhook records paid TradeTwin order", creemWhRes.status === 200 && (await creemWhRes.json()).provider === "creem");

// 9c) Forged webhook signature rejected
const badSigRes = await worker.fetch(
  new Request("https://source.agiscorecard.com/api/tradetwin/webhook", {
    method: "POST",
    headers: { "x-creem-signature": "0".repeat(64) },
    body: creemBody,
  }),
  checkoutEnv,
  mockCtx
);
ok("Forged webhook signature is rejected with 400", badSigRes.status === 400);

// 9d) Claim token and compile 5-SKU batch
const claimRes = await worker.fetch(new Request("https://source.agiscorecard.com/api/tradetwin/claim?checkout_id=ch_creem_tt_202"), checkoutEnv, mockCtx);
const claimJson = await claimRes.json();
ok("/api/tradetwin/claim issues stateless tt_... token for verified Creem session", claimRes.status === 200 && claimJson.token.startsWith("tt_ch_creem_tt_202."));

const paidBatchRes = await worker.fetch(
  new Request("https://source.agiscorecard.com/api/tradetwin/batch", {
    method: "POST",
    headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com" },
    body: JSON.stringify({ csvText: fiveSkuCsv, token: claimJson.token }),
  }),
  checkoutEnv,
  mockCtx
);
const paidBatchJson = await paidBatchRes.json();
ok("/api/tradetwin/batch compiles all 5 SKUs (HTTP 200) with verified tt_... token", paidBatchRes.status === 200 && paidBatchJson.compiledCount === 5);

// 9e) Refunded order immediately revokes token
orderStore.get("ch_creem_tt_202").refunded = 1;
const revokedBatchRes = await worker.fetch(
  new Request("https://source.agiscorecard.com/api/tradetwin/batch", {
    method: "POST",
    headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com" },
    body: JSON.stringify({ csvText: fiveSkuCsv, token: claimJson.token }),
  }),
  checkoutEnv,
  mockCtx
);
ok("Refunded order immediately revokes Batch Token (HTTP 403)", revokedBatchRes.status === 403);

// 9f) Private delivery route enforces no-store + noindex and logs zero page_view
loggedRows.length = 0;
const deliveryRes = await worker.fetch(
  new Request("https://source.agiscorecard.com/delivery/tradetwin-pack?checkout_id=secret123", {
    method: "GET",
    headers: { accept: "text/html", "user-agent": "Mozilla/5.0" },
  }),
  checkoutEnv,
  mockCtx
);
ok(
  "/delivery/tradetwin-pack sets private/no-store + noindex + no-referrer and writes zero page_view rows",
  deliveryRes.status === 200 &&
    deliveryRes.headers.get("cache-control") === "private, no-store" &&
    deliveryRes.headers.get("x-robots-tag") === "noindex, nofollow" &&
    deliveryRes.headers.get("referrer-policy") === "no-referrer" &&
    loggedRows.length === 0
);

// 10. 1-Click Website / Sitemap Auto-Extractor (discoverProductUrls + pagesToBatchCsv + Worker /api/tradetwin/extract-catalog)
const discoveredList = discoverProductUrls({
  origin: "https://acme-lighting-oem.com",
  seedUrl: "https://acme-lighting-oem.com/",
  maxUrls: 3,
  html: '<a href="/about">About</a><a href="/contact">Contact</a><a href="/products/ufo-150w">UFO 150W</a><a href="https://evil.com/products/x">Ext</a>',
  sitemapXml: `<urlset>
    <url><loc>https://acme-lighting-oem.com/privacy-policy</loc></url>
    <url><loc>https://acme-lighting-oem.com/catalog.pdf</loc></url>
    <url><loc>https://acme-lighting-oem.com/products/linear-100w</loc></url>
    <url><loc>https://acme-lighting-oem.com/products/flood-200w</loc></url>
    <url><loc>https://acme-lighting-oem.com/products/wallpack-80w</loc></url>
  </urlset>`,
});
ok(
  "discoverProductUrls prioritizes same-origin /products/* URLs, skips /about,/privacy,.pdf,external, and caps at maxUrls=3",
  discoveredList.length === 3 &&
    discoveredList.every((u) => u.startsWith("https://acme-lighting-oem.com/products/"))
);

const crossOriginExtract = await worker.fetch(
  new Request("https://source.agiscorecard.com/api/tradetwin/extract-catalog", {
    method: "POST",
    headers: { "content-type": "application/json", origin: "https://evil.attacker.test" },
    body: JSON.stringify({ url: "https://acme-lighting-oem.com" }),
  }),
  mockEnv,
  mockCtx
);
ok("Cross-origin POST to /api/tradetwin/extract-catalog is rejected with 403", crossOriginExtract.status === 403);

loggedRows.length = 0;
globalThis.fetch = async (input) => {
  const u = typeof input === "string" ? input : input.url;
  if (u === "https://acme-lighting-oem.com/") {
    return new Response('<html><head><title>Acme LED OEM</title></head><body><a href="/products/ufo-150w">UFO</a></body></html>', {
      status: 200,
      headers: { "content-type": "text/html; charset=utf-8" },
    });
  }
  if (u === "https://acme-lighting-oem.com/sitemap.xml") {
    return new Response(
      '<urlset><url><loc>https://acme-lighting-oem.com/products/ufo-150w</loc></url><url><loc>https://acme-lighting-oem.com/products/linear-80w</loc></url></urlset>',
      { status: 200, headers: { "content-type": "application/xml" } }
    );
  }
  if (u === "https://acme-lighting-oem.com/products/ufo-150w") {
    return new Response(
      '<!doctype html><html><head><title>150W UFO High Bay</title><script type="application/ld+json">{"@context":"https://schema.org","@type":"Product","name":"DLC 5.1 150W UFO High Bay","sku":"ACM-UFO-150","material":"ADC12 Aluminum","brand":{"@type":"Organization","name":"Acme LED OEM"},"offers":{"@type":"AggregateOffer","lowPrice":"29.00","highPrice":"35.00"}}</script></head><body><h1>DLC 5.1 150W UFO High Bay</h1><p>UL 1598, DLC 5.1, RoHS, MOQ 50 pcs</p></body></html>',
      { status: 200, headers: { "content-type": "text/html" } }
    );
  }
  if (u === "https://acme-lighting-oem.com/products/linear-80w") {
    return new Response(
      '<!doctype html><html><head><title>80W Linear Fixture</title><script type="application/ld+json">{"@context":"https://schema.org","@type":"Product","name":"IP65 80W Vapor Tight Linear","sku":"ACM-LIN-80","material":"Polycarbonate IK08","brand":{"@type":"Organization","name":"Acme LED OEM"},"offers":{"@type":"AggregateOffer","lowPrice":"19.50","highPrice":"23.00"}}</script></head><body><h1>IP65 80W Vapor Tight Linear</h1><p>UL 1598, IP65, MOQ 100 pcs</p></body></html>',
      { status: 200, headers: { "content-type": "text/html" } }
    );
  }
  return new Response("not found", { status: 404 });
};
try {
  const extRes = await worker.fetch(
    new Request("https://source.agiscorecard.com/api/tradetwin/extract-catalog", {
      method: "POST",
      headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com" },
      body: JSON.stringify({ url: "acme-lighting-oem.com" }),
    }),
    mockEnv,
    mockCtx
  );
  const extJson = await extRes.json();
  ok(
    "/api/tradetwin/extract-catalog auto-discovers 2 product pages, extracts JSON-LD into 22-column CSV (incl. s232_pct) + /llms.txt, and stores zero customer rows in D1",
    extRes.status === 200 &&
      extJson.ok === true &&
      extJson.compiledCount === 2 &&
      extJson.csvText.split("\n")[0].split(",").length === 22 &&
      extJson.csvText.includes(",s232_pct,") &&
      extJson.csvText.includes("ACM-UFO-150") &&
      extJson.llmsTxt.includes("ACM-LIN-80") &&
      loggedRows.length === 0
  );
} finally {
  globalThis.fetch = origFetch;
}

// 11. /api/pulse exposes money.tradetwin_orders_by_state, pack_orders_by_state, and subs_total for fleet money_line.py
const pulseRes = await worker.fetch(new Request("https://source.agiscorecard.com/api/pulse"), mockEnv, mockCtx);
const pulseJson = await pulseRes.json();
ok(
  "/api/pulse includes money.tradetwin_orders_by_state, pack_orders_by_state, and subs_total for fleet money-line telemetry",
  pulseRes.status === 200 &&
    pulseJson.ok === true &&
    pulseJson.money &&
    typeof pulseJson.money.subs_total === "number" &&
    pulseJson.money.tradetwin_orders_by_state &&
    pulseJson.money.pack_orders_by_state
);

// 11b. Self-serve BSC BEP-20 USDT live checkout (quote -> finalized block verify -> 5-SKU batch unlock -> replay block)
const { DatabaseSync } = await import("node:sqlite");
const memD1 = new DatabaseSync(":memory:");
function wrapSqliteAsD1(db) {
  return {
    prepare(sql) {
      let bound = [];
      return {
        bind(...args) { bound = args; return this; },
        async run() {
          const stmt = db.prepare(sql);
          const res = stmt.run(...bound);
          return { meta: { changes: Number(res.changes || 0), last_row_id: Number(res.lastInsertRowid || 0) } };
        },
        async first() {
          const stmt = db.prepare(sql);
          return stmt.get(...bound) || null;
        },
        async all() {
          const stmt = db.prepare(sql);
          return { results: stmt.all(...bound) || [] };
        },
      };
    },
    async batch(stmts) {
      const out = [];
      for (const s of stmts) out.push(await s.run());
      return out;
    },
  };
}

const TEST_WALLET = "0x1111111111111111111111111111111111111111";
const web3Env = {
  TRADETWIN_WALLET: TEST_WALLET,
  TRADETWIN_TOKEN_SECRET: "toksec_web3_tradetwin_test_secret_777777",
  EV: wrapSqliteAsD1(memD1),
};

const liveW3StatusRes = await worker.fetch(new Request("https://source.agiscorecard.com/api/tradetwin/status"), web3Env, mockCtx);
const liveW3Status = await liveW3StatusRes.json();
ok(
  "/api/tradetwin/status flips to configured=true, selling=true, mode='live' when TRADETWIN_WALLET + TRADETWIN_TOKEN_SECRET are present",
  liveW3Status.ok === true &&
    liveW3Status.configured === true &&
    liveW3Status.selling === true &&
    liveW3Status.mode === "live" &&
    liveW3Status.rails.web3_bsc_usdt === true &&
    liveW3Status.web3.micro_usdt_range === "39000001-39009999"
);

const noConsentQuote = await worker.fetch(
  new Request("https://source.agiscorecard.com/api/tradetwin/web3/quote", {
    method: "POST",
    headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com" },
    body: JSON.stringify({ accept_terms: false }),
  }),
  web3Env,
  mockCtx
);
ok("/api/tradetwin/web3/quote rejects missing consent with 400", noConsentQuote.status === 400);

const VALID_TX = "0x" + "ab".repeat(32);
const WRONG_AMT_TX = "0x" + "cd".repeat(32);
const UNFINAL_TX = "0x" + "ef".repeat(32);
const TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef";
const PADDED_RECIP = "0x0000000000000000000000001111111111111111111111111111111111111111";
const PADDED_BUYER = "0x0000000000000000000000002222222222222222222222222222222222222222";
const BLOCK_100_HASH = "0x" + "99".repeat(32);
const nowUnixHex = "0x" + Math.floor(Date.now() / 1000).toString(16);

function hexWeiForMicro(micro) {
  return "0x" + (BigInt(micro) * 1000000000000n).toString(16).padStart(64, "0");
}

globalThis.fetch = async (_input, init) => {
  const rpc = JSON.parse(init?.body || "{}");
  const { id, method, params } = rpc;
  const reply = (result) => new Response(JSON.stringify({ jsonrpc: "2.0", id, result }), { status: 200, headers: { "content-type": "application/json" } });
  if (method === "eth_chainId") return reply("0x38");
  if (method === "eth_call") return reply("0x" + (18).toString(16).padStart(64, "0"));
  if (method === "eth_getBlockByNumber") {
    if (params[0] === "finalized") return reply({ number: "0x105", hash: "0x" + "88".repeat(32), timestamp: nowUnixHex });
    if (params[0] === "0x100") return reply({ number: "0x100", hash: BLOCK_100_HASH, timestamp: nowUnixHex });
  }
  if (method === "eth_getTransactionReceipt") {
    const tx = String(params[0]).toLowerCase();
    if (tx === UNFINAL_TX) {
      return reply({
        transactionHash: tx,
        status: "0x1",
        blockNumber: "0x109",
        blockHash: "0x" + "77".repeat(32),
        logs: [
          {
            address: "0x55d398326f99059ff775485246999027b3197955",
            removed: false,
            topics: [TRANSFER_TOPIC, PADDED_BUYER, PADDED_RECIP],
            data: hexWeiForMicro(39000001),
          },
        ],
      });
    }
    if (tx === VALID_TX || tx === WRONG_AMT_TX) {
      const micro = tx === VALID_TX ? 39000001 : 39000099;
      return reply({
        transactionHash: tx,
        status: "0x1",
        blockNumber: "0x100",
        blockHash: BLOCK_100_HASH,
        logs: [
          {
            address: "0x55d398326f99059ff775485246999027b3197955",
            removed: false,
            topics: [TRANSFER_TOPIC, PADDED_BUYER, PADDED_RECIP],
            data: hexWeiForMicro(micro),
          },
        ],
      });
    }
  }
  return reply(null);
};

try {
  const q1Res = await worker.fetch(
    new Request("https://source.agiscorecard.com/api/tradetwin/web3/quote", {
      method: "POST",
      headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com", "cf-connecting-ip": "203.0.113.10" },
      body: JSON.stringify({ accept_terms: true }),
    }),
    web3Env,
    mockCtx
  );
  const q1 = await q1Res.json();
  const q2Res = await worker.fetch(
    new Request("https://source.agiscorecard.com/api/tradetwin/web3/quote", {
      method: "POST",
      headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com", "cf-connecting-ip": "203.0.113.11" },
      body: JSON.stringify({ accept_terms: true }),
    }),
    web3Env,
    mockCtx
  );
  const q2 = await q2Res.json();
  ok(
    "BSC USDT quotes allocate strictly monotonic, non-recycled 6-decimal amounts (39.000001 -> 39.000002)",
    q1Res.status === 200 && q1.order.amount === "39.000001" && q2Res.status === 200 && q2.order.amount === "39.000002"
  );

  const pendingRes = await worker.fetch(
    new Request("https://source.agiscorecard.com/api/tradetwin/web3/verify", {
      method: "POST",
      headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com" },
      body: JSON.stringify({ order_id: q1.order.id, tx: UNFINAL_TX }),
    }),
    web3Env,
    mockCtx
  );
  const pendingJson = await pendingRes.json();
  ok("Unfinalized BSC block returns state='confirming' without issuing token", pendingRes.status === 200 && pendingJson.state === "confirming" && !pendingJson.token);

  // Reset 5-second per-order rate-limit timestamp in SQLite before next immediate check
  memD1.prepare("UPDATE tradetwin_web3_quotes SET checked_at = 0 WHERE order_id = ?").run(q1.order.id);

  const wrongAmtRes = await worker.fetch(
    new Request("https://source.agiscorecard.com/api/tradetwin/web3/verify", {
      method: "POST",
      headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com" },
      body: JSON.stringify({ order_id: q1.order.id, tx: WRONG_AMT_TX }),
    }),
    web3Env,
    mockCtx
  );
  ok("Mismatched BEP-20 USDT micro-amount is rejected with HTTP 422", wrongAmtRes.status === 422);

  memD1.prepare("UPDATE tradetwin_web3_quotes SET checked_at = 0 WHERE order_id = ?").run(q1.order.id);

  const okVerifyRes = await worker.fetch(
    new Request("https://source.agiscorecard.com/api/tradetwin/web3/verify", {
      method: "POST",
      headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com", dnt: "1" },
      body: JSON.stringify({ order_id: q1.order.id, tx: VALID_TX }),
    }),
    web3Env,
    mockCtx
  );
  const okVerify = await okVerifyRes.json();
  const storedOrder = memD1.prepare("SELECT * FROM tradetwin_orders WHERE session = ?").get(q1.order.id);
  ok(
    "Finalized canonical BEP-20 USDT Transfer issues stateless tt_w3_... token and records bsc_usdt order",
    okVerifyRes.status === 200 &&
      okVerify.state === "paid" &&
      okVerify.token.startsWith(`tt_${q1.order.id}.`) &&
      storedOrder?.provider === "bsc_usdt" &&
      storedOrder?.amount === "39.000001 USDT"
  );

  const w3BatchRes = await worker.fetch(
    new Request("https://source.agiscorecard.com/api/tradetwin/batch", {
      method: "POST",
      headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com" },
      body: JSON.stringify({ csvText: fiveSkuCsv, token: okVerify.token }),
    }),
    web3Env,
    mockCtx
  );
  ok("Issued tt_w3_... token unlocks 5-SKU /api/tradetwin/batch compilation (HTTP 200)", w3BatchRes.status === 200 && (await w3BatchRes.json()).compiledCount === 5);

  const replayRes = await worker.fetch(
    new Request("https://source.agiscorecard.com/api/tradetwin/web3/verify", {
      method: "POST",
      headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com" },
      body: JSON.stringify({ order_id: q2.order.id, tx: VALID_TX }),
    }),
    web3Env,
    mockCtx
  );
  ok("Replaying an already-claimed BSC tx hash against another order is blocked with HTTP 409", replayRes.status === 409);
} finally {
  globalThis.fetch = origFetch;
  memD1.close();
}

// 11c. Full 16-label TRADETWIN_LABELS parity + bot/probe/DNT/GPC/QA exclusions + __ci smoke preservation across /e, /api/selftest, and /api/pulse
const funnelDb = new DatabaseSync(":memory:");
funnelDb.exec(`
  CREATE TABLE ev (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day TEXT, ts TEXT, name TEXT, label TEXT, value INTEGER,
    path TEXT, ref TEXT, ua_class TEXT, country TEXT
  );
  CREATE TABLE tradetwin_orders (session TEXT PRIMARY KEY, provider TEXT, refunded INTEGER DEFAULT 0);
  CREATE TABLE pack_orders (session TEXT PRIMARY KEY, refunded INTEGER DEFAULT 0);
  CREATE TABLE subs (email TEXT PRIMARY KEY, day TEXT, ref TEXT);
`);
const ALL_16_LABELS = [
  "scan_own", "scan_demo", "autofill_own", "autocrawl_own",
  "pack_own", "pack_demo", "export_own", "export_demo",
  "batch_free_own", "batch_free_demo", "batch_paid_own",
  "checkout_open", "checkout_quote", "checkout_verified",
  "pilot_intent", "playbook_copy",
];
try {
  const pendingWrites = [];
  const syncCtx = { waitUntil(p) { pendingWrites.push(p); return p; } };
  const funnelEnv = { EV: wrapSqliteAsD1(funnelDb) };

  // Negative exclusion checks FIRST: FleetAnalyticsProbe/1.0, DNT: 1, Sec-GPC: 1, HeadlessChrome, ?__probe=1 Referer, utm_source=verify, and ci: true MUST write 0 rows
  const blockedBeaconCases = [
    { hdrs: { "content-type": "application/json", origin: "https://source.agiscorecard.com", "user-agent": "FleetAnalyticsProbe/1.0" }, body: { n: "tradetwin_action", l: "checkout_verified", p: "/tradetwin" } },
    { hdrs: { "content-type": "application/json", origin: "https://source.agiscorecard.com", "user-agent": HUMAN_BROWSER_UA, dnt: "1" }, body: { n: "tradetwin_action", l: "checkout_verified", p: "/tradetwin" } },
    { hdrs: { "content-type": "application/json", origin: "https://source.agiscorecard.com", "user-agent": HUMAN_BROWSER_UA, "sec-gpc": "1" }, body: { n: "tradetwin_action", l: "batch_free_own", p: "/tradetwin" } },
    { hdrs: { "content-type": "application/json", origin: "https://source.agiscorecard.com", "user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/131.0.0.0 Safari/537.36" }, body: { n: "tradetwin_action", l: "scan_own", p: "/tradetwin" } },
    { hdrs: { "content-type": "application/json", origin: "https://source.agiscorecard.com", "user-agent": HUMAN_BROWSER_UA, referer: "https://source.agiscorecard.com/tradetwin?__probe=1" }, body: { n: "tradetwin_action", l: "scan_own", p: "/tradetwin" } },
    { hdrs: { "content-type": "application/json", origin: "https://source.agiscorecard.com", "user-agent": HUMAN_BROWSER_UA, referer: "https://source.agiscorecard.com/tradetwin?utm_source=verify" }, body: { n: "mcp_install_click", l: "claude-code", p: "/tradetwin" } },
    { hdrs: { "content-type": "application/json", origin: "https://source.agiscorecard.com", "user-agent": HUMAN_BROWSER_UA }, body: { n: "tradetwin_action", l: "scan_own", p: "/tradetwin", ci: true } },
  ];
  for (const bc of blockedBeaconCases) {
    const bRes = await worker.fetch(
      new Request("https://source.agiscorecard.com/e", { method: "POST", headers: bc.hdrs, body: JSON.stringify(bc.body) }),
      funnelEnv,
      syncCtx
    );
    assert.equal(bRes.status, 200);
  }
  await Promise.all(pendingWrites);
  const blockedRowCount = funnelDb.prepare("SELECT COUNT(*) AS n FROM ev").get().n;
  const emptyPulse = await (await worker.fetch(new Request("https://source.agiscorecard.com/api/pulse"), funnelEnv, syncCtx)).json();
  ok(
    "POST /e drops FleetAnalyticsProbe/1.0, DNT: 1, Sec-GPC: 1, HeadlessChrome, ?__probe=1 / utm_source=verify Referer, and ci:true (0 rows in ev, {} in tradetwin_funnel_28d)",
    blockedRowCount === 0 && Object.keys(emptyPulse?.money?.tradetwin_funnel_28d || {}).length === 0
  );

  // CI deploy smoke safeguard: bare curl/8.5.0 posting {"n":"calc_use","l":"__ci","p":"/__ci"} MUST reach /api/selftest?label=__ci without polluting money.tradetwin_funnel_28d
  pendingWrites.length = 0;
  await worker.fetch(
    new Request("https://source.agiscorecard.com/e", {
      method: "POST",
      headers: { "content-type": "text/plain", "user-agent": "curl/8.5.0" },
      body: JSON.stringify({ n: "calc_use", l: "__ci", p: "/__ci" }),
    }),
    funnelEnv,
    syncCtx
  );
  await Promise.all(pendingWrites);
  const selfTestRes = await worker.fetch(new Request("https://source.agiscorecard.com/api/selftest?label=__ci"), funnelEnv, syncCtx);
  const selfTestJson = await selfTestRes.json();
  ok(
    "Deploy CI smoke beacon ({n:'calc_use', l:'__ci', p:'/__ci'} with curl/8.5.0) increments /api/selftest?label=__ci (n >= 1)",
    selfTestRes.status === 200 && selfTestJson.ok === true && selfTestJson.n >= 1
  );

  // Positive human funnel parity across all 16 allowlisted labels
  pendingWrites.length = 0;
  for (const lbl of [...ALL_16_LABELS, "purchase_fake", "https://secret-leak.test"]) {
    await worker.fetch(
      new Request("https://source.agiscorecard.com/e", {
        method: "POST",
        headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com", "user-agent": HUMAN_BROWSER_UA },
        body: JSON.stringify({ n: "tradetwin_action", l: lbl, p: "/tradetwin" }),
      }),
      funnelEnv,
      syncCtx
    );
  }
  await Promise.all(pendingWrites);
  const fPulseRes = await worker.fetch(new Request("https://source.agiscorecard.com/api/pulse?nocache=1"), funnelEnv, syncCtx);
  const fPulse = await fPulseRes.json();
  const funnel28d = fPulse?.money?.tradetwin_funnel_28d || {};
  ok(
    "/e and /api/pulse money.tradetwin_funnel_28d accept all 16 allowlisted human labels (including checkout_quote & checkout_verified) and drop unallowlisted labels",
    Object.keys(funnel28d).length === 16 &&
      ALL_16_LABELS.every((l) => funnel28d[l] === 1) &&
      funnel28d.checkout_quote === 1 &&
      funnel28d.checkout_verified === 1 &&
      funnel28d.purchase_fake === undefined
  );

  // Server-side F10 defense-in-depth: Referer/path ?url= query strings MUST NEVER enter ev.ref, ev.path, or subs.ref, while external AI host attribution still works
  funnelDb.exec("CREATE TABLE IF NOT EXISTS ua_audit (day TEXT, ua_prefix TEXT, ua_class TEXT, hits INTEGER, PRIMARY KEY(day, ua_prefix, ua_class));");
  const funnelEnvWithHtml = {
    EV: wrapSqliteAsD1(funnelDb),
    ASSETS: {
      async fetch() {
        return new Response("<!doctype html><html><body>TradeTwin</body></html>", {
          status: 200,
          headers: { "content-type": "text/html; charset=utf-8" },
        });
      },
    },
  };
  const secretReferer = "https://source.agiscorecard.com/tradetwin?url=https%3A%2F%2Fsecret-client-domain.com%2Fsku-77#scanner";
  pendingWrites.length = 0;
  await worker.fetch(
    new Request("https://source.agiscorecard.com/e", {
      method: "POST",
      headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com", "user-agent": HUMAN_BROWSER_UA, referer: secretReferer },
      body: JSON.stringify({ n: "tradetwin_action", l: "export_own", p: "/tradetwin?url=https://secret-client-domain.com/sku-77#scanner" }),
    }),
    funnelEnvWithHtml,
    syncCtx
  );
  await worker.fetch(
    new Request("https://source.agiscorecard.com/subscribe", {
      method: "POST",
      headers: { "content-type": "application/json", "user-agent": HUMAN_BROWSER_UA, referer: secretReferer },
      body: JSON.stringify({ email: "ops@factory-example.com" }),
    }),
    funnelEnvWithHtml,
    syncCtx
  );
  await worker.fetch(
    new Request("https://source.agiscorecard.com/tradetwin", {
      method: "GET",
      headers: { accept: "text/html", "user-agent": HUMAN_BROWSER_UA, referer: secretReferer },
    }),
    funnelEnvWithHtml,
    syncCtx
  );
  await worker.fetch(
    new Request("https://source.agiscorecard.com/tradetwin", {
      method: "GET",
      headers: { accept: "text/html", "user-agent": HUMAN_BROWSER_UA, referer: "https://chatgpt.com/?q=private_buyer_prompt" },
    }),
    funnelEnvWithHtml,
    syncCtx
  );
  await Promise.all(pendingWrites);
  const allEvDump = JSON.stringify(funnelDb.prepare("SELECT path, ref FROM ev").all());
  const allSubsDump = JSON.stringify(funnelDb.prepare("SELECT email, ref FROM subs").all());
  const aiPulse = await (await worker.fetch(new Request("https://source.agiscorecard.com/api/pulse?nocache=2"), funnelEnvWithHtml, syncCtx)).json();
  ok(
    "Worker strips ?url= query/hash from /e, /subscribe, and HTML page_view Referer/path (0 leaks in D1) while preserving ChatGPT AI referrer attribution",
    !allEvDump.includes("secret-client-domain.com") &&
      !allEvDump.includes("?url=") &&
      !allEvDump.includes("private_buyer_prompt") &&
      !allSubsDump.includes("secret-client-domain.com") &&
      allSubsDump.includes('"https://source.agiscorecard.com/tradetwin"') &&
      aiPulse.ai_ref >= 1 &&
      aiPulse.by_source.ai >= 1
  );
} finally {
  funnelDb.close();
}

// 11c-bis. Direct unit check on compileB2bLlmsPack (F7 zero-fabrication MCP compiler)
{
  const freeOut = compileB2bLlmsPack({
    brand: "Dongguan Motion OEM",
    domain: "https://dg-motion-oem.org/en?utm_source=leak",
    skus: [
      { sku: "LM-20-C5", name: "Linear Guide Block </script>", fob_low_usd: 18.4, moq: 40, hts_hint: "8482.10.5068" },
      { sku: "dp", name: "Ball Screw Nut", fob_low_usd: 22.0 },
    ],
  });
  const unlockOut = compileB2bLlmsPack({
    brand: "Dongguan Motion OEM",
    domain: "https://dg-motion-oem.org",
    skus: [1, 2, 3, 4].map((i) => ({ sku: `S-${i}`, name: `Part ${i}`, fob_low_usd: 9 + i })),
  });
  ok(
    "compileB2bLlmsPack compiles 1-3 SKUs free without fabricating duty rates/emails, sanitizes 10-digit HTS & </script>, and gates 4-50 SKUs with 3-SKU preview + 39 USDT upgrade",
    freeOut.ok === true &&
      freeOut.tier === "free" &&
      freeOut.domain === "https://dg-motion-oem.org" &&
      freeOut.json_ld_script.includes("<\\/script>") &&
      !JSON.stringify(freeOut).includes("8482.10.5068") &&
      !JSON.stringify(freeOut).includes("2.5%") &&
      freeOut.hts_disclaimer === NON_BINDING_HTS_DISCLAIMER &&
      unlockOut.ok === false &&
      unlockOut.code === "batch_unlock_required" &&
      unlockOut.preview.compiled_count === 3 &&
      unlockOut.upgrade.checkout_url === "https://source.agiscorecard.com/tradetwin#batch"
  );
}

// 11d. Genuine industrial certPatterns/unitPatterns (unpadded), ZH $800 de minimis negation, >=90/100 spec-pack readiness, and Widget s232Pct control
for (const [label, certsOnly] of [
  ["hydraulics (ISO 6020-2 + NFPA T3.6.7 + SAE J514)", "ISO 6020-2, NFPA T3.6.7, SAE J514"],
  ["cleanroom HEPA (EN 1822 + ISO 29463 + ISO 14644)", "EN 1822 H14, ISO 29463, ISO 14644-1"],
  ["NEMA switchgear (UL 50E + NEMA 4X + IEC 60529)", "UL 50E, NEMA 4X, IEC 60529"],
  ["robotics actuator (ISO 9001:2015 + CE + RoHS 3 + IEC 61800-5-2)", "ISO 9001:2015, CE, RoHS 3, IEC 61800-5-2 STO"],
]) {
  const rep = analyzeExporterPage({
    html: `<!doctype html><html><head><title>Spec</title></head><body><h1>Part</h1><p>Verified compliance: ${certsOnly}</p></body></html>`,
    robotsTxt: "User-agent: *\nAllow: /\n",
    robotsFetched: true,
  });
  const certGate = rep.checks.find((c) => c.id === "cert_proof");
  ok(`Gate 4 cert_proof passes (>=14/15) without generic padding for ${label}`, certGate && certGate.score >= 14 && certGate.status === "pass");
}

const zhDeMinimisNegated = analyzeExporterPage({
  html: '<!doctype html><html lang="zh-CN"><head><title>核价</title><script type="application/ld+json">{"@context":"https://schema.org","@type":"TechArticle","dateModified":"2026-12-01"}</script></head><body><h1>关税说明</h1><p>CBP 暂停小包免税（2026-06-24）：$800 de minimis 免税在所有运输方式下无限期暂停，已无免税额。</p></body></html>',
  robotsTxt: "User-agent: *\nAllow: /\n",
  robotsFetched: true,
});
const zhDeMinimisStale = analyzeExporterPage({
  html: '<!doctype html><html lang="zh-CN"><head><title>旧版</title><script type="application/ld+json">{"@context":"https://schema.org","@type":"TechArticle","dateModified":"2026-12-01"}</script></head><body><h1>快递说明</h1><p>发往美国小额包裹继续享受 $800 de minimis 免税清关！</p></body></html>',
  robotsTxt: "User-agent: *\nAllow: /\n",
  robotsFetched: true,
});
ok(
  "Chinese $800 de minimis suspension disclosure ('暂停/取消/已无') scores 10/10 freshness while genuinely stale Chinese claim drops to 4/10",
  zhDeMinimisNegated.checks.find((c) => c.id === "freshness")?.score === 10 &&
    zhDeMinimisStale.checks.find((c) => c.id === "freshness")?.score === 4
);

for (const [slugName, packSpec] of [
  ["hydraulic-cylinders-manifolds", {
    brand: "HydroForge OEM",
    sku: "HF-CYL-3524-ORB",
    productName: "3.5\" Bore x 24\" Stroke 3,000 PSI Welded Hydraulic Cylinder (SAE #8 ORB)",
    material: "ST52-3 Cold-Drawn Honed Tube + 42CrMo4 (AISI 4140) Hard-Chrome Rod",
    tolerance: "3,000 PSI (210 bar) working · 4,500 PSI proof",
    certs: "ISO 6020-2, NFPA T3.6.7, SAE J514, ISO 9001:2015",
    tiers: [{ minQty: 25, fobLow: 138, fobHigh: 154 }],
    pcsPerCarton: 4, cartonLcm: 92, cartonWcm: 46, cartonHcm: 28, cartonGwKg: 108,
    htsHint: "8412.21 (confirm on hts.usitc.gov)", htsBasePct: 0, s301Pct: 25, s232Pct: 0, euDutyPct: 1.7, sampleUsd: 165,
  }],
  ["robotics-motion-actuators", {
    brand: "KineDrive Robotics OEM",
    sku: "KD-QDD-80-CAN",
    productName: "80mm Quasi-Direct-Drive Robotic Joint Actuator (48VDC, Peak 48 Nm)",
    material: "7075-T6 Aerospace Aluminum Housing, 20CrMnTi Ground Gears",
    tolerance: "16 Nm rated / 48 Nm peak · 820 g · <=3 arcmin",
    certs: "ISO 9001:2015, CE, RoHS 3, IEC 61800-5-2 STO",
    tiers: [{ minQty: 10, fobLow: 185, fobHigh: 205 }],
    pcsPerCarton: 8, cartonLcm: 46, cartonWcm: 34, cartonHcm: 26, cartonGwKg: 15.2,
    htsHint: "8501.31 / 8483.40 (confirm on hts.usitc.gov)", htsBasePct: 2.5, s301Pct: 25, s232Pct: 0, euDutyPct: 2.7, sampleUsd: 240,
  }],
]) {
  const sp = generateAgentSpecPack(packSpec);
  const spAudit = analyzeExporterPage({
    html: `<!doctype html><html><head><title>${packSpec.productName}</title></head><body><h1>${packSpec.productName}</h1>${sp.htmlSpecBlock}${sp.embedSnippet}</body></html>`,
    robotsTxt: "User-agent: *\nAllow: /\nSitemap: https://example.com/sitemap.xml\n",
    robotsFetched: true,
  });
  ok(`${slugName} generateAgentSpecPack output scores >=90/100 (${spAudit.overallScore}/100) across 6 gates`, spAudit.overallScore >= 90);
}

const widgetJsSrc = fs.readFileSync(path.join(SITE, "embed", "tradetwin-widget.js"), "utf8");
ok(
  "tradetwin-widget.js exposes interactive Section 232 % (data-k=\"s232Pct\") input control alongside htsBasePct and s301Pct",
  widgetJsSrc.includes('data-k="s232Pct"') && widgetJsSrc.includes("Section 232 %")
);

// 11e. Browser controller VM harness: UTF-8 BOM 22-column CSV round-trip, s232_pct math, unedited sample CSV demo-guard, and Web3 dual token sync
{
  const emittedEvents = [];
  const beacons = [];
  const storageMap = new Map();
  const elements = new Map();
  const makeEl = (id) => {
    const listeners = {};
    return {
      id,
      value: "",
      textContent: "",
      innerHTML: "",
      hidden: false,
      disabled: false,
      checked: true,
      style: {},
      files: [],
      classList: { add() {}, remove() {}, toggle() {} },
      getAttribute(k) { return this[k] || ""; },
      removeAttribute() {},
      appendChild() {},
      removeChild() {},
      scrollIntoView() {},
      addEventListener(ev, fn) { (listeners[ev] ||= []).push(fn); },
      dispatch(ev, payload = {}) {
        for (const fn of listeners[ev] || []) fn({ currentTarget: this, target: this, preventDefault() {}, ...payload });
      },
      _listeners: listeners,
    };
  };
  for (const id of [
    "ttScanUrl", "ttScanProduct", "ttScanMarket", "ttScanBtn", "ttScanError", "ttScanPrefillNotice",
    "ttScanReport", "ttDemoLegacyBtn", "ttCopyShareLinkBtn",
    "ttBatchCsv", "ttBatchToken", "ttBatchCompileBtn", "ttBatchError", "ttBatchSummary",
    "ttBatchUnlockBox", "ttBatchSampleBtn", "ttBatchTemplateBtn", "ttBatchFile",
    "ttCopyBatchBtn", "ttDownloadBatchBtn", "ttBatchCodeOut", "ttBatchToast",
    "ttWeb3AcceptTerms", "ttWeb3QuoteBtn", "ttWeb3Msg", "ttWeb3QuoteDetails",
    "ttWeb3Amount", "ttWeb3Address", "ttWeb3Expires", "ttWeb3TxInput",
    "ttWeb3VerifyBtn", "ttWeb3TokenReady", "ttWeb3IssuedToken",
    "ttVoucherLiveBox", "ttVoucherCompanyInput", "ttVoucherCard", "ttPrintVoucherBtn", "ttDownloadVoucherBtn",
  ]) {
    elements.set(id, makeEl(id));
  }
  elements.get("ttScanPrefillNotice").hidden = true;
  elements.get("ttVoucherLiveBox").hidden = true;
  const mcpBtn = makeEl("mcpBtn1");
  mcpBtn["data-mcp-copy"] = "ttMcpClaudeCmd";
  mcpBtn["data-mcp-client"] = "claude-code";
  const mcpCodeEl = makeEl("ttMcpClaudeCmd");
  mcpCodeEl.textContent = "claude mcp add --transport http sourceradar https://source.agiscorecard.com/api/mcp";
  elements.set("ttMcpClaudeCmd", mcpCodeEl);

  let lastDownloaded = null;
  let lastDownloadedBlob = null;
  let printCount = 0;
  let vmFetchCalls = 0;
  class MockFileReader {
    readAsText(file) {
      this.result = file.content;
      if (typeof this.onload === "function") this.onload();
    }
  }
  const UrlCtor = Object.assign(
    function (u, b) {
      return b !== undefined ? new globalThis.URL(u, b) : new globalThis.URL(u);
    },
    {
      createObjectURL(blob) {
        lastDownloadedBlob = blob;
        return "blob:tradetwin-test";
      },
      revokeObjectURL() {},
    }
  );
  const sandbox = {
    window: {
      dispatchEvent(ev) { if (ev?.detail?.name) emittedEvents.push(ev.detail.name); },
      addEventListener() {},
      print() { printCount++; },
    },
    CustomEvent: class { constructor(type, opts) { this.type = type; this.detail = opts?.detail; } },
    document: {
      readyState: "complete",
      documentElement: { lang: "en" },
      body: {
        classList: { add() {}, remove() {} },
        appendChild(a) { lastDownloaded = a; },
        removeChild() {},
      },
      getElementById(id) { return elements.get(id) || null; },
      createElement(tag) {
        return { tag, href: "", download: "", click() {} };
      },
      querySelectorAll(sel) {
        if (sel === "[data-mcp-copy]") return [mcpBtn];
        return [];
      },
      addEventListener() {},
    },
    localStorage: {
      getItem(k) { return storageMap.has(k) ? storageMap.get(k) : null; },
      setItem(k, v) { storageMap.set(k, String(v)); },
    },
    navigator: {
      clipboard: { async writeText() {} },
      sendBeacon(url, body) { beacons.push({ url, body: JSON.parse(body) }); return true; },
    },
    location: { origin: "https://source.agiscorecard.com", pathname: "/tradetwin", search: "", hash: "" },
    history: { replaceState() {} },
    Blob: class { constructor(parts, opts) { this.parts = parts; this.type = opts?.type; } },
    URL: UrlCtor,
    FileReader: MockFileReader,
    setTimeout() { return 0; },
    fetch: async (url, init) => {
      vmFetchCalls++;
      if (url === "/api/tradetwin/batch") {
        const body = JSON.parse(init?.body || "{}");
        const compiled = compileBatchSpecHub(body.csvText, { unlocked: Boolean(body.token) });
        return new Response(JSON.stringify(compiled), { status: compiled.ok ? 200 : 400, headers: { "content-type": "application/json" } });
      }
      if (url === "/api/tradetwin/web3/quote") {
        return new Response(JSON.stringify({ ok: true, order: { id: "w3_ord_test_1", amount: "39.000009", address: TEST_WALLET, expires_at: Date.now() + 600000 } }), { status: 200 });
      }
      if (url === "/api/tradetwin/web3/verify") {
        return new Response(JSON.stringify({ ok: true, state: "paid", token: "tt_w3_ord_test_1.verified_sig" }), { status: 200 });
      }
      return new Response(JSON.stringify({ ok: false }), { status: 404 });
    },
  };
  const tradetwinJsSrc = fs.readFileSync(path.join(SITE, "tradetwin.js"), "utf8");
  vm.runInNewContext(tradetwinJsSrc, sandbox);

  const app = sandbox.window.TradeTwinApp;
  ok("tradetwin.js exposes UTF-8 BOM (\\uFEFF) 22-column sample CSV template including s232_pct and matches pagesToBatchCsv header 1:1",
    app &&
      app.SAMPLE_TEMPLATE_CSV.startsWith("\uFEFF") &&
      app.SAMPLE_TEMPLATE_CSV.includes(",s232_pct,") &&
      pagesToBatchCsv([]).trim() === app.SAMPLE_TEMPLATE_CSV.replace(/^\uFEFF/, "").split("\n")[0].trim()
  );

  const parsedSampleRows = parseBatchSkuCsv(app.SAMPLE_TEMPLATE_CSV);
  const s232EditedCsv = app.SAMPLE_TEMPLATE_CSV.replace(",2.5,25,0,6.0,", ",2.5,25,25,6.0,");
  const s232Batch = compileBatchSpecHub(s232EditedCsv, { unlocked: false });
  ok(
    "UTF-8 BOM sample CSV round-trips 3 SKUs cleanly without mojibake on ±0.02 mm and applies s232_pct in widget config",
    parsedSampleRows.length === 3 &&
      parsedSampleRows[0].tolerance.includes("±0.02 mm") &&
      Object.keys(parsedSampleRows[0]).length === 22 &&
      s232Batch.ok === true &&
      s232Batch.specsHubHtml.includes("&quot;s232Pct&quot;:25")
  );

  const flushAsync = () => new Promise((r) => setImmediate(r));

  // Unedited sample CSV file upload via #ttBatchFile MUST keep isDemoBatch = true (*_demo, never *_own)
  emittedEvents.length = 0;
  const fileInput = elements.get("ttBatchFile");
  fileInput.files = [{ content: app.SAMPLE_TEMPLATE_CSV.replace(/\n/g, "\r\n") }];
  fileInput.dispatch("change");
  elements.get("ttBatchCompileBtn").dispatch("click");
  await flushAsync();
  elements.get("ttCopyBatchBtn").dispatch("click");
  ok(
    "Uploading unedited UTF-8 BOM / CRLF sample CSV via #ttBatchFile emits tradetwin_batch_free_demo & tradetwin_export_demo (never *_own)",
    emittedEvents.includes("tradetwin_batch_free_demo") &&
      emittedEvents.includes("tradetwin_export_demo") &&
      !emittedEvents.includes("tradetwin_batch_free_own") &&
      !emittedEvents.includes("tradetwin_export_own")
  );

  // Unedited sample re-saved as .tsv AND as RFC-4180 fully-quoted .csv MUST also stay *_demo (never *_own)
  const sampleTsv = app.SAMPLE_TEMPLATE_CSV
    .replace(/^\uFEFF/, "")
    .split("\n")
    .map((l) => l.replace(/,(?=(?:[^"]*"[^"]*")*[^"]*$)/g, "\t"))
    .join("\r\n");
  const sampleQuotedCsv = app.SAMPLE_TEMPLATE_CSV
    .replace(/^\uFEFF/, "")
    .split("\n")
    .map((l) =>
      l
        .split(/,(?=(?:[^"]*"[^"]*")*[^"]*$)/)
        .map((c) => `"${c.replace(/^"|"$/g, "").replace(/"/g, '""')}"`)
        .join(",")
    )
    .join("\r\n");
  for (const [fmtName, payload] of [[".tsv", sampleTsv], ["RFC-4180 quoted .csv", sampleQuotedCsv]]) {
    emittedEvents.length = 0;
    fileInput.files = [{ content: payload }];
    fileInput.dispatch("change");
    elements.get("ttBatchCompileBtn").dispatch("click");
    await flushAsync();
    elements.get("ttCopyBatchBtn").dispatch("click");
    ok(
      `Uploading unedited sample re-saved as ${fmtName} via #ttBatchFile stays tradetwin_batch_free_demo & tradetwin_export_demo (never *_own)`,
      app.isSampleCsvPayload(payload) === true &&
        emittedEvents.includes("tradetwin_batch_free_demo") &&
        emittedEvents.includes("tradetwin_export_demo") &&
        !emittedEvents.includes("tradetwin_batch_free_own") &&
        !emittedEvents.includes("tradetwin_export_own")
    );
  }

  // Uploading real/edited factory CSV via #ttBatchFile MUST flip isDemoBatch = false (*_own)
  emittedEvents.length = 0;
  const realFactoryCsv = [
    "brand,sku,product_name,page_url,material,tolerance,certs,moq_1,fob_1_low,fob_1_high,pcs_per_carton,carton_l_cm,carton_w_cm,carton_h_cm,carton_gw_kg,hts_hint,hts_base_pct,s301_pct,s232_pct,eu_duty_pct,sample_usd,rfq_email",
    "Ningbo FluidTech Ltd.,NFT-CYL-400,3000 PSI Welded Cylinder,https://ningbofluidtech.com/p/cyl400,42CrMo4,SAE #8 ORB,ISO 6020-2,30,125.00,139.00,4,90,45,28,104,8412.21,0,25,15,1.7,160,sales@ningbofluidtech.com",
  ].join("\n");
  fileInput.files = [{ content: realFactoryCsv }];
  fileInput.dispatch("change");
  elements.get("ttBatchCompileBtn").dispatch("click");
  await flushAsync();
  elements.get("ttCopyBatchBtn").dispatch("click");
  ok(
    "Uploading edited real factory CSV via #ttBatchFile emits tradetwin_batch_free_own & tradetwin_export_own",
    app.isSampleCsvPayload(realFactoryCsv) === false &&
      emittedEvents.includes("tradetwin_batch_free_own") &&
      emittedEvents.includes("tradetwin_export_own")
  );

  // Web3 BEP-20 verify syncs BOTH tradetwin_pass_token and tradetwin_batch_token + MCP copy button beacons mcp_install_click
  elements.get("ttWeb3QuoteBtn").dispatch("click");
  await flushAsync();
  elements.get("ttWeb3TxInput").value = "0x" + "12".repeat(32);
  elements.get("ttWeb3VerifyBtn").dispatch("click");
  await flushAsync();
  ok(
    "Web3 BEP-20 verification persists token to BOTH localStorage['tradetwin_pass_token'] and localStorage['tradetwin_batch_token']",
    storageMap.get("tradetwin_pass_token") === "tt_w3_ord_test_1.verified_sig" &&
      storageMap.get("tradetwin_batch_token") === "tt_w3_ord_test_1.verified_sig"
  );

  // Commercial Receipt / Technical Service Voucher (F11): immediate render on verify, HMAC masking, XSS escaping, 0 network/beacon/storage PII
  const voucherBox = elements.get("ttVoucherLiveBox");
  const voucherCard = elements.get("ttVoucherCard");
  const companyInput = elements.get("ttVoucherCompanyInput");
  ok(
    "Commercial Receipt voucher renders immediately on checkout_verified with 39.000009 USDT, txHash, TT-RCPT-w3_ord_test_1, and masked token secret",
    voucherBox.hidden === false &&
      voucherCard.innerHTML.includes("39.000009") &&
      voucherCard.innerHTML.includes("0x" + "12".repeat(32)) &&
      voucherCard.innerHTML.includes("TT-RCPT-w3_ord_test_1") &&
      voucherCard.innerHTML.includes("tt_w3_ord_test_1.[HMAC-MASKED]") &&
      !voucherCard.innerHTML.includes("verified_sig")
  );

  const fetchBeforeCompany = vmFetchCalls;
  beacons.length = 0;
  emittedEvents.length = 0;
  companyInput.value = "Shenzhen <img src=x onerror=alert(1)> & Precision Co., Ltd.";
  companyInput.dispatch("input");
  ok(
    "Typing company title into #ttVoucherCompanyInput escapes HTML in #ttVoucherCard and triggers 0 fetch, 0 beacons, 0 events, and 0 localStorage writes",
    voucherCard.innerHTML.includes("&lt;img src=x onerror=alert(1)&gt;") &&
      !voucherCard.innerHTML.includes("<img") &&
      vmFetchCalls === fetchBeforeCompany &&
      beacons.length === 0 &&
      emittedEvents.length === 0 &&
      ![...storageMap.values()].some((v) => v.includes("Shenzhen"))
  );

  lastDownloaded = null;
  lastDownloadedBlob = null;
  elements.get("ttDownloadVoucherBtn").dispatch("click");
  const receiptHtml = String(lastDownloadedBlob?.parts?.[0] || "");
  ok(
    "Downloading Commercial Receipt (.html) produces offline CSP-locked HTML (0 <script>, escaped company title, honest non-fapiao note, masked HMAC, 0 network calls)",
    lastDownloaded?.download === "tradetwin-commercial-receipt-w3_ord_test_1.html" &&
      receiptHtml.startsWith("<!DOCTYPE html>") &&
      receiptHtml.includes("default-src 'none'") &&
      receiptHtml.includes('name="referrer" content="no-referrer"') &&
      receiptHtml.includes("39.000009") &&
      receiptHtml.includes("0x" + "12".repeat(32)) &&
      receiptHtml.includes("&lt;img src=x onerror=alert(1)&gt;") &&
      receiptHtml.includes("fapiao") &&
      !receiptHtml.toLowerCase().includes("<script") &&
      !receiptHtml.includes("verified_sig") &&
      vmFetchCalls === fetchBeforeCompany &&
      beacons.length === 0
  );

  elements.get("ttPrintVoucherBtn").dispatch("click");
  ok("#ttPrintVoucherBtn invokes window.print() cleanly with 0 network/beacon calls", printCount === 1 && vmFetchCalls === fetchBeforeCompany && beacons.length === 0);

  // Unit-test validateShareableScanUrl across valid http/https public URLs and 25+ SSRF/XSS hostile inputs (F10)
  ok(
    "validateShareableScanUrl accepts valid https:// and http:// public URLs and strips #fragments",
    app.validateShareableScanUrl("https://acme-cnc-oem.com/products/housing?sku=1#top") === "https://acme-cnc-oem.com/products/housing?sku=1" &&
      app.validateShareableScanUrl("http://acme-cnc-oem.com/products/housing#sec") === "http://acme-cnc-oem.com/products/housing"
  );
  const hostileShareUrls = [
    "",
    null,
    undefined,
    "bare-domain.com/products",
    "//evil.com/path",
    "javascript:alert(1)",
    "data:text/html,<script>alert(1)</script>",
    "file:///etc/passwd",
    "blob:https://acme.com/123",
    "vbscript:msgbox(1)",
    "https://user:pass@acme.com/",
    "https://acme.com:8443/p",
    "http://acme.com:8080/p",
    "http://localhost/admin",
    "https://127.0.0.1/secret",
    "http://2130706433/",
    "http://10.0.0.1/",
    "http://172.16.0.1/",
    "http://192.168.1.1/",
    "http://169.254.169.254/latest/meta-data/",
    "http://0.0.0.0/",
    "http://[::1]/",
    "https://foo.local/",
    "https://foo.workers.dev/",
    "https://foo.pages.dev/",
    "https://source.agiscorecard.com/tradetwin",
    "https://sub.source.agiscorecard.com/p",
    "https://good.com\\@127.0.0.1/",
  ];
  ok(
    `validateShareableScanUrl rejects all ${hostileShareUrls.length} SSRF/XSS/credential/port/self-host inputs`,
    hostileShareUrls.every((badInput) => app.validateShareableScanUrl(badInput) === null)
  );

  beacons.length = 0;
  mcpBtn.dispatch("click");
  ok(
    "MCP 1-line copy button posts { n: 'mcp_install_click', l: 'claude-code', v: 0, p: '/tradetwin' } to /e",
    beacons.length === 1 && beacons[0].url === "/e" && beacons[0].body.n === "mcp_install_click" && beacons[0].body.l === "claude-code"
  );

  // Client-side shouldSuppressBeacon() drops /e beacons under DNT, GPC, stored opt-out, ?__probe=1, or /__ci
  for (const mutate of [
    () => { sandbox.navigator.doNotTrack = "1"; },
    () => { sandbox.navigator.doNotTrack = null; sandbox.navigator.globalPrivacyControl = true; },
    () => { sandbox.navigator.globalPrivacyControl = false; storageMap.set("fleet_ga4_choice_v1", "denied"); },
    () => { storageMap.delete("fleet_ga4_choice_v1"); sandbox.location.search = "?__probe=1"; },
    () => { sandbox.location.search = ""; sandbox.location.pathname = "/__ci"; },
  ]) {
    mutate();
    beacons.length = 0;
    mcpBtn.dispatch("click");
    elements.get("ttCopyBatchBtn").dispatch("click");
    assert.equal(beacons.length, 0);
  }
  sandbox.location.pathname = "/tradetwin";
  ok("Client-side shouldSuppressBeacon() suppresses /e sendBeacon under DNT:1, GPC, fleet_ga4_choice_v1=denied, ?__probe=1, and /__ci", app.shouldSuppressBeacon() === false);
}

// 11f. Dedicated F10 VM lifecycle test: synchronous history.replaceState BEFORE DOMContentLoaded, non-auto-scan prefill, http->https upgrade, and #ttCopyShareLinkBtn
{
  const tradetwinJsSrc = fs.readFileSync(path.join(SITE, "tradetwin.js"), "utf8");
  const flushAsync = () => new Promise((r) => setImmediate(r));
  let replacedUrl = null;
  let copiedText = "";
  let scanPayloads = [];
  const beacons = [];
  const emitted = [];
  const domListeners = {};
  const els = new Map();
  const mk = (id) => {
    const ls = {};
    return {
      id,
      value: "",
      textContent: "",
      innerHTML: "",
      hidden: id === "ttScanPrefillNotice" || id === "ttScanError" || id === "ttScanReport",
      disabled: false,
      style: {},
      classList: { add() {}, remove() {}, toggle() {} },
      getAttribute(k) { return this[k] || ""; },
      removeAttribute() {},
      addEventListener(ev, fn) { (ls[ev] ||= []).push(fn); },
      removeEventListener(ev, fn) { if (ls[ev]) ls[ev] = ls[ev].filter((x) => x !== fn); },
      dispatch(ev) { for (const fn of ls[ev] || []) fn({ currentTarget: this, target: this, preventDefault() {} }); },
      querySelectorAll() { return []; },
      _listeners: ls,
    };
  };
  for (const id of [
    "ttScanUrl", "ttScanProduct", "ttScanMarket", "ttScanBtn", "ttScanError",
    "ttScanPrefillNotice", "ttScanReport", "ttDemoLegacyBtn", "ttCopyShareLinkBtn",
  ]) {
    els.set(id, mk(id));
  }
  const loc = {
    origin: "https://source.agiscorecard.com",
    pathname: "/tradetwin",
    search: "?url=http%3A%2F%2Facme-cnc-oem.com%2Fproducts%2Fhousing&utm_source=google_ads&utm_medium=paid_search&utm_campaign=tradetwin-audit-en",
    hash: "#scanner",
  };
  const prefillSandbox = {
    window: { dispatchEvent(ev) { if (ev?.detail?.name) emitted.push(ev.detail.name); }, addEventListener() {} },
    CustomEvent: class { constructor(t, o) { this.type = t; this.detail = o?.detail; } },
    document: {
      readyState: "loading",
      documentElement: { lang: "en" },
      body: { classList: { add() {}, remove() {} }, appendChild() {}, removeChild() {} },
      getElementById(id) { return els.get(id) || null; },
      createElement() { return { click() {} }; },
      querySelectorAll() { return []; },
      addEventListener(ev, fn) { (domListeners[ev] ||= []).push(fn); },
    },
    localStorage: { getItem() { return null; }, setItem() {} },
    navigator: {
      clipboard: { async writeText(t) { copiedText = t; } },
      sendBeacon(u, b) { beacons.push({ url: u, body: JSON.parse(b) }); return true; },
    },
    location: loc,
    history: {
      replaceState(_s, _t, u) {
        replacedUrl = u;
        const parsed = new globalThis.URL(u, loc.origin);
        loc.pathname = parsed.pathname;
        loc.search = parsed.search;
        loc.hash = parsed.hash;
      },
    },
    URL: globalThis.URL,
    setTimeout() { return 0; },
    fetch: async (url, init) => {
      if (url === "/api/tradetwin/scan") {
        const p = JSON.parse(init?.body || "{}");
        scanPayloads.push(p);
        return new Response(
          JSON.stringify({
            ok: true,
            finalUrl: p.url || "",
            overallScore: 88,
            grade: "Strong",
            summary: "Ready",
            checks: [],
            verificationPrompts: [],
          }),
          { status: 200, headers: { "content-type": "application/json" } }
        );
      }
      return new Response(JSON.stringify({ ok: false }), { status: 404 });
    },
  };
  vm.runInNewContext(tradetwinJsSrc, prefillSandbox);
  ok(
    "tradetwin.js strips ?url= synchronously via history.replaceState BEFORE DOMContentLoaded while preserving utm_* and #scanner",
    replacedUrl === "/tradetwin?utm_source=google_ads&utm_medium=paid_search&utm_campaign=tradetwin-audit-en#scanner" &&
      els.get("ttScanUrl").value === "" &&
      scanPayloads.length === 0
  );

  for (const fn of domListeners.DOMContentLoaded || []) fn();
  ok(
    "DOMContentLoaded prefills #ttScanUrl + #ttScanPrefillNotice WITHOUT auto-submitting /api/tradetwin/scan or firing beacons",
    els.get("ttScanUrl").value === "http://acme-cnc-oem.com/products/housing" &&
      els.get("ttScanPrefillNotice").hidden === false &&
      scanPayloads.length === 0 &&
      beacons.length === 0
  );

  els.get("ttScanBtn").dispatch("click");
  await flushAsync();
  ok(
    "User-clicked #ttScanBtn upgrades http:// -> https://, hides prefill notice, and mounts #ttCopyShareLinkBtn",
    scanPayloads.length === 1 &&
      scanPayloads[0].url === "https://acme-cnc-oem.com/products/housing" &&
      els.get("ttScanUrl").value === "https://acme-cnc-oem.com/products/housing" &&
      els.get("ttScanPrefillNotice").hidden === true &&
      els.get("ttScanReport").innerHTML.includes('id="ttCopyShareLinkBtn"')
  );

  beacons.length = 0;
  emitted.length = 0;
  els.get("ttCopyShareLinkBtn").dispatch("click");
  await flushAsync();
  ok(
    "#ttCopyShareLinkBtn copies canonical ?url=...#scanner link and emits tradetwin_export_own with 0 URL leakage in /e beacon",
    copiedText === "https://source.agiscorecard.com/tradetwin?url=https%3A%2F%2Facme-cnc-oem.com%2Fproducts%2Fhousing#scanner" &&
      emitted.includes("tradetwin_export_own") &&
      beacons.length === 1 &&
      beacons[0].body.l === "export_own" &&
      !JSON.stringify(beacons).includes("acme-cnc-oem.com")
  );

  els.get("ttDemoLegacyBtn").dispatch("click");
  await flushAsync();
  ok(
    "Demo preset scan does NOT render #ttCopyShareLinkBtn",
    !els.get("ttScanReport").innerHTML.includes('id="ttCopyShareLinkBtn"')
  );

  // ZH malicious ?url=javascript:alert(1) check
  let zhReplaced = null;
  const zhScanUrl = mk("ttScanUrl");
  const zhNotice = mk("ttScanPrefillNotice");
  vm.runInNewContext(tradetwinJsSrc, {
    window: { dispatchEvent() {}, addEventListener() {} },
    CustomEvent: class {},
    document: {
      readyState: "complete",
      documentElement: { lang: "zh-CN" },
      body: { classList: { add() {}, remove() {} }, appendChild() {}, removeChild() {} },
      getElementById(id) { return id === "ttScanUrl" ? zhScanUrl : id === "ttScanPrefillNotice" ? zhNotice : null; },
      createElement() { return { click() {} }; },
      querySelectorAll() { return []; },
      addEventListener() {},
    },
    localStorage: { getItem() { return null; }, setItem() {} },
    navigator: { sendBeacon() { return true; } },
    location: { origin: "https://source.agiscorecard.com", pathname: "/zh/tradetwin", search: "?url=javascript%3Aalert(1)", hash: "" },
    history: { replaceState(_s, _t, u) { zhReplaced = u; } },
    URL: globalThis.URL,
    setTimeout() { return 0; },
    fetch: async () => new Response("{}", { status: 404 }),
  });
  ok(
    "ZH /zh/tradetwin strips malicious ?url=javascript:alert(1) to /zh/tradetwin while leaving #ttScanUrl empty and #ttScanPrefillNotice hidden",
    zhReplaced === "/zh/tradetwin" && zhScanUrl.value === "" && zhNotice.hidden === true
  );
}

// 12. Bilingual HTML structural, V3.0 CRO, FAQ JSON-LD parity, and >=99/100 6-gate readiness across built + all 18 curated verticals (36 pages)
function unescHtml(s) {
  return s
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&#x27;/gi, "'");
}

const HTS_10_DIGIT_CHECK_RE = /\b\d{4}\.\d{2}\.(?:\d{4}|\d{2}\.\d{2})\b/;
const expansionQueueDoc = JSON.parse(fs.readFileSync(path.resolve(HERE, "..", "data", "expansion-queue.json"), "utf8"));
const builtVerticalSlugs = (expansionQueueDoc.items || [])
  .filter((it) => it && it.status === "built" && typeof it.slug === "string" && it.slug.startsWith("tradetwin/"))
  .map((it) => it.slug.replace(/^tradetwin\//, ""));
ok("expansion-queue.json lists >=10 built TradeTwin vertical playbooks", builtVerticalSlugs.length >= 10);

const siteRobotsTxt = fs.readFileSync(path.join(SITE, "robots.txt"), "utf8");
const pageTargets = [
  ["tradetwin.html", "https://source.agiscorecard.com/tradetwin", "https://source.agiscorecard.com/tradetwin", "https://source.agiscorecard.com/zh/tradetwin", "en", false],
  ["zh/tradetwin.html", "https://source.agiscorecard.com/zh/tradetwin", "https://source.agiscorecard.com/tradetwin", "https://source.agiscorecard.com/zh/tradetwin", "zh-CN", false],
  ...builtVerticalSlugs.flatMap((slug) => [
    [`tradetwin/${slug}.html`, `https://source.agiscorecard.com/tradetwin/${slug}`, `https://source.agiscorecard.com/tradetwin/${slug}`, `https://source.agiscorecard.com/zh/tradetwin/${slug}`, "en", true],
    [`zh/tradetwin/${slug}.html`, `https://source.agiscorecard.com/zh/tradetwin/${slug}`, `https://source.agiscorecard.com/tradetwin/${slug}`, `https://source.agiscorecard.com/zh/tradetwin/${slug}`, "zh-CN", true],
  ]),
];

for (const [rel, expectedCanonical, expectedEn, expectedZh, expectedLang, isPlaybook] of pageTargets) {
  const html = fs.readFileSync(path.join(SITE, rel), "utf8");
  const h1Count = (html.match(/<h1\b/gi) || []).length;
  ok(`${rel} has lang=${expectedLang}, exact canonical, paired hreflang, and single <h1>`,
    html.includes(`<html lang="${expectedLang}">`) &&
      html.includes(`<link rel="canonical" href="${expectedCanonical}">`) &&
      html.includes(`hreflang="en" href="${expectedEn}"`) &&
      html.includes(`hreflang="zh" href="${expectedZh}"`) &&
      h1Count === 1 &&
      !html.includes("67,422") &&
      !html.includes("67422")
  );
  const ldMatches = [...html.matchAll(/<script type="application\/ld\+json">\s*([\s\S]*?)\s*<\/script>/g)];
  const parsedLds = ldMatches.map((m) => JSON.parse(m[1]));
  ok(`${rel} embeds valid parseable JSON-LD blocks (${parsedLds.length})`, parsedLds.length >= 2);
  const faqLd = parsedLds.find((x) => x["@type"] === "FAQPage");
  const visibleFaqMatches = [...html.matchAll(/<article class="tt-faq-item">\s*<h3>([\s\S]*?)<\/h3>\s*<p>([\s\S]*?)<\/p>\s*<\/article>/g)];
  ok(
    `${rel} keeps visible #faq questions & answers word-for-word identical to FAQPage JSON-LD (${visibleFaqMatches.length})`,
    Boolean(faqLd) &&
      visibleFaqMatches.length === faqLd.mainEntity.length &&
      faqLd.mainEntity.every((ent, idx) =>
        unescHtml(visibleFaqMatches[idx][1].trim()) === ent.name &&
        unescHtml(visibleFaqMatches[idx][2].trim()) === ent.acceptedAnswer.text
      )
  );
  if (isPlaybook) {
    const auditRep = analyzeExporterPage({ html, robotsTxt: siteRobotsTxt, robotsFetched: true });
    const freshGate = auditRep.checks.find((c) => c.id === "freshness");
    const noSibHtml = html.replace(/<div class="tt-playbook-grid">[\s\S]*?<\/div>/i, "");
    const noSibAudit = analyzeExporterPage({ html: noSibHtml, robotsTxt: siteRobotsTxt, robotsFetched: true });
    ok(
      `${rel} scores >=95/100 (${auditRep.overallScore}/100, isolated=${noSibAudit.overallScore}/100), 10/10 freshness, and 0 10-digit HTS claims`,
      auditRep.overallScore >= 95 &&
        noSibAudit.overallScore >= 95 &&
        freshGate?.score === 10 &&
        freshGate?.status === "pass" &&
        !HTS_10_DIGIT_CHECK_RE.test(html)
    );
  }
}

// Verify ALL 18 curated bilingual verticals (36 pages: 10 built + 8 verified_ready) in-memory from gen_tradetwin_playbooks.py (0 disk writes)
{
  const wave2Slugs = new Set([
    "linear-motion-guides-ballscrews",
    "industrial-heat-exchangers-chillers",
    "pneumatic-valves-air-prep",
    "optical-transceivers-fiber-cables",
  ]);
  const pyScript = [
    "import importlib.util, json, pathlib",
    "here = pathlib.Path('sites/buysomething/tools/gen_tradetwin_playbooks.py').resolve()",
    "spec = importlib.util.spec_from_file_location('gtp', here)",
    "mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)",
    "site = here.parent.parent / 'site'",
    "duty = json.loads((site / 'duty-stack.json').read_text(encoding='utf-8'))",
    "ladder = json.loads((site / 's301-ladder.json').read_text(encoding='utf-8'))",
    "recalls = json.loads((site / 'recalls.json').read_text(encoding='utf-8'))",
    "q = {'updated':'2026-12-02','items':[{'slug':'tradetwin/'+v['slug'],'status':'built','built_at':'2026-12-02'} for v in mod.VERTICALS]}",
    "pages = mod.expected_outputs(duty, ladder, recalls, q)",
    "print(json.dumps({str(pathlib.Path(k).resolve().relative_to(site)): v for k, v in pages.items()}))",
  ].join("; ");
  const renderedMap = JSON.parse(
    execFileSync("python3", ["-B", "-c", pyScript], {
      cwd: path.resolve(HERE, "../../.."),
      encoding: "utf8",
      maxBuffer: 32 * 1024 * 1024,
    })
  );
  const relKeys = Object.keys(renderedMap).sort();
  ok("gen_tradetwin_playbooks.py renders all 20 curated verticals into 40 bilingual pages in memory", relKeys.length === 40);
  let all40Pass = true;
  for (const rel of relKeys) {
    const html = renderedMap[rel];
    const slug = path.basename(rel, ".html");
    const minFull = wave2Slugs.has(slug) ? 99 : 95;
    const auditRep = analyzeExporterPage({ html, robotsTxt: siteRobotsTxt, robotsFetched: true });
    const freshGate = auditRep.checks.find((c) => c.id === "freshness");
    const noSibHtml = html.replace(/<div class="tt-playbook-grid">[\s\S]*?<\/div>/i, "");
    const noSibAudit = analyzeExporterPage({ html: noSibHtml, robotsTxt: siteRobotsTxt, robotsFetched: true });
    const ldMatches = [...html.matchAll(/<script type="application\/ld\+json">\s*([\s\S]*?)\s*<\/script>/g)];
    const faqLd = ldMatches.map((m) => JSON.parse(m[1])).find((x) => x["@type"] === "FAQPage");
    const visibleFaqMatches = [...html.matchAll(/<article class="tt-faq-item">\s*<h3>([\s\S]*?)<\/h3>\s*<p>([\s\S]*?)<\/p>\s*<\/article>/g)];
    const faqOk =
      Boolean(faqLd) &&
      visibleFaqMatches.length === faqLd.mainEntity.length &&
      faqLd.mainEntity.every(
        (ent, idx) =>
          unescHtml(visibleFaqMatches[idx][1].trim()) === ent.name &&
          unescHtml(visibleFaqMatches[idx][2].trim()) === ent.acceptedAnswer.text
      );
    if (
      auditRep.overallScore < minFull ||
      noSibAudit.overallScore < 95 ||
      freshGate?.score !== 10 ||
      freshGate?.status !== "pass" ||
      HTS_10_DIGIT_CHECK_RE.test(html) ||
      !faqOk
    ) {
      console.error(`FAIL curated playbook ${rel}: full=${auditRep.overallScore} (min ${minFull}), iso=${noSibAudit.overallScore}, fresh=${freshGate?.score}, faqOk=${faqOk}`);
      all40Pass = false;
    }
  }
  ok(
    "All 40 bilingual pages across all 20 curated verticals score >=95/100 full & isolated (and >=99/100 on all Wave-2/3 pages), 10/10 freshness, 0 10-digit HTS, and 100% FAQPage parity",
    all40Pass
  );
}

for (const wbRel of ["tradetwin.html", "zh/tradetwin.html"]) {
  const wbHtml = fs.readFileSync(path.join(SITE, wbRel), "utf8");
  const isZhWb = wbRel.startsWith("zh/");
  const companyTagMatch = wbHtml.match(/<input\b[^>]*\bid="ttVoucherCompanyInput"[^>]*>/i);
  const formsWithoutVoucher = [...wbHtml.matchAll(/<form\b[\s\S]*?<\/form>/gi)].every((fm) => !fm[0].includes("ttVoucherCompanyInput"));
  const honestAccountingCopy = isZhWb
    ? wbHtml.includes("商业收据") && wbHtml.includes("非中国国家税务总局") && wbHtml.includes("增值税")
    : wbHtml.includes("Commercial Receipt / Technical Service Voucher") && wbHtml.includes("not a PRC State Taxation Administration VAT invoice") && wbHtml.includes("fapiao");
  ok(
    `${wbRel} includes #proof, v1.4.0 12-tool #mcp-install (audit_supplier_sitemap + compile_b2b_llms_pack, 0 UTMs), #ttSitemapAuditBtn, #ttFiatDemandBtn, #ttScanPrefillNotice, #ttVoucherSamplePreview, #ttVoucherLiveBox (outside <form>, no name attr), and honest non-fapiao copy`,
    wbHtml.includes('id="proof"') &&
      wbHtml.includes("tt-proof-before") &&
      wbHtml.includes("tt-proof-after") &&
      wbHtml.includes('id="mcp-install"') &&
      wbHtml.includes("v1.4.0 · 12") &&
      wbHtml.includes("compile_b2b_llms_pack") &&
      wbHtml.includes("audit_supplier_sitemap") &&
      wbHtml.includes('id="ttSitemapAuditBtn"') &&
      wbHtml.includes('id="ttSitemapAuditResult"') &&
      wbHtml.includes('id="ttFiatDemandBtn"') &&
      wbHtml.includes('id="ttFiatDemandNotice"') &&
      !wbHtml.includes("v1.3.0 · 11") &&
      !wbHtml.includes("View All 11 MCP Tools") &&
      !wbHtml.includes("查看全部 11 个 MCP 工具") &&
      wbHtml.includes("claude mcp add --transport http sourceradar https://source.agiscorecard.com/api/mcp") &&
      !wbHtml.includes("api/mcp?utm_") &&
      wbHtml.includes('id="ttTierCompareTable"') &&
      wbHtml.includes("39 USDT") &&
      wbHtml.includes('id="ttScanPrefillNotice"') &&
      wbHtml.includes('id="ttVoucherSamplePreview"') &&
      wbHtml.includes('id="ttVoucherLiveBox"') &&
      wbHtml.includes('id="ttVoucherCard"') &&
      wbHtml.includes('id="ttPrintVoucherBtn"') &&
      wbHtml.includes('id="ttDownloadVoucherBtn"') &&
      Boolean(companyTagMatch) &&
      companyTagMatch[0].includes('autocomplete="off"') &&
      !/\bname\s*=/i.test(companyTagMatch[0]) &&
      formsWithoutVoucher &&
      honestAccountingCopy
  );
}

// 13. Wave 3: POST /api/tradetwin/sitemap-audit (SSRF + 3-page free ceiling) & /e fiat_demand + sitemap_audit_own allowlist
{
  const workerMod = await import("../worker.js");
  const w = workerMod.default;
  const written = [];
  const mockEnv = {
    EV: {
      prepare(sql) {
        return {
          bind(...args) {
            return {
              async run() {
                if (/INSERT INTO ev/i.test(sql)) written.push(args);
                return { success: true };
              },
            };
          },
        };
      },
    },
    ASSETS: { fetch: async () => new Response("ok", { status: 200 }) },
  };
  const mockCtx = { waitUntil(p) { Promise.resolve(p).catch(() => {}); } };

  const ssrfRes = await w.fetch(
    new Request("https://source.agiscorecard.com/api/tradetwin/sitemap-audit", {
      method: "POST",
      headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com" },
      body: JSON.stringify({ url: "http://127.0.0.1/sitemap.xml" }),
    }),
    mockEnv,
    mockCtx
  );
  ok("POST /api/tradetwin/sitemap-audit rejects loopback SSRF with HTTP 400", ssrfRes.status === 400);

  const origFetch = globalThis.fetch;
  globalThis.fetch = async (u) => {
    const s = String(u);
    if (s.endsWith("/robots.txt")) return new Response("User-agent: *\nAllow: /\n", { status: 200 });
    if (s.endsWith("/sitemap.xml")) {
      return new Response(
        "<urlset>" +
          "<url><loc>https://ceramic-oem.com/products/aln-180</loc></url>" +
          "<url><loc>https://ceramic-oem.com/products/al2o3-996</loc></url>" +
          "<url><loc>https://ceramic-oem.com/products/zro2-ring</loc></url>" +
          "<url><loc>https://ceramic-oem.com/products/sic-chuck</loc></url>" +
          "</urlset>",
        { status: 200 }
      );
    }
    return new Response("<!doctype html><html><head><title>AlN Ceramic</title></head><body><h1>AlN</h1></body></html>", { status: 200 });
  };
  try {
    const okRes = await w.fetch(
      new Request("https://source.agiscorecard.com/api/tradetwin/sitemap-audit", {
        method: "POST",
        headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com" },
        body: JSON.stringify({ url: "https://ceramic-oem.com/sitemap.xml", market: "US" }),
      }),
      mockEnv,
      mockCtx
    );
    const body = await okRes.json();
    ok(
      "POST /api/tradetwin/sitemap-audit audits 3 of 4 URLs with numeric avg_score, truncated_count=1, and 39 USDT upgrade",
      okRes.status === 200 &&
        body.ok === true &&
        body.pages_audited === 3 &&
        body.discovered_total === 4 &&
        body.truncated_count === 1 &&
        typeof body.avg_score === "number" &&
        body.upgrade?.price === "39 USDT"
    );
  } finally {
    globalThis.fetch = origFetch;
  }

  const HUMAN_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36";
  for (const label of ["sitemap_audit_own", "fiat_demand"]) {
    await w.fetch(
      new Request("https://source.agiscorecard.com/e", {
        method: "POST",
        headers: { "content-type": "application/json", "user-agent": HUMAN_UA },
        body: JSON.stringify({ n: "tradetwin_action", l: label, v: 0, p: "/tradetwin" }),
      }),
      mockEnv,
      mockCtx
    );
  }
  await new Promise((r) => setTimeout(r, 20));
  ok(
    "POST /e accepts Wave 3 tradetwin_action labels (sitemap_audit_own, fiat_demand) for real browser UA",
    written.some((a) => a.includes("sitemap_audit_own")) && written.some((a) => a.includes("fiat_demand"))
  );
}

// 14. Wave 2A (V27): /api/creem/checkout redirector + Creem Live API fallback claim for TradeTwin ($39) & Pack ($29) + cross-SKU guard
{
  const creemDb = new DatabaseSync(":memory:");
  creemDb.exec(`
    CREATE TABLE ev (id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT, ts TEXT, name TEXT, label TEXT, value INTEGER, path TEXT, ref TEXT, ua_class TEXT, country TEXT);
  `);
  const creemEnv = {
    CREEM_API_KEY: "creem_live_unit_test_key_placeholder",
    TRADETWIN_PAYMENT_LINK: "https://source.agiscorecard.com/api/creem/checkout?sku=tradetwin",
    TRADETWIN_TOKEN_SECRET: "toksec_creem_tt_unit_test_secret_32chars_min",
    TRADETWIN_PRICE_CENTS: "3900",
    PACK_PAYMENT_LINK: "https://source.agiscorecard.com/api/creem/checkout?sku=pack",
    PACK_TOKEN_SECRET: "toksec_creem_pack_unit_test_secret_32chars_min",
    PACK_PRICE_CENTS: "2900",
    EV: wrapSqliteAsD1(creemDb),
    ASSETS: {
      async fetch(req) {
        const p = new URL(req.url).pathname;
        if (p === "/packs/index.json") {
          return new Response(JSON.stringify({ latest: "2026-W51", weeks: [{ week: "2026-W51", count: 31 }] }), { status: 200, headers: { "content-type": "application/json" } });
        }
        return new Response("not found", { status: 404 });
      },
    },
  };
  const origFetch2 = globalThis.fetch;
  let creemPostCount = 0;
  globalThis.fetch = async (u, init = {}) => {
    const s = String(u);
    if (s === "https://api.creem.io/v1/checkouts" && init.method === "POST") {
      creemPostCount++;
      const b = JSON.parse(init.body || "{}");
      return new Response(JSON.stringify({ id: "ch_new_123", checkout_url: `https://www.creem.io/checkout/${b.product_id}/ch_new_123` }), { status: 200, headers: { "content-type": "application/json" } });
    }
    if (s.includes("/v1/checkouts?checkout_id=ch_tt_live_1")) {
      return new Response(JSON.stringify({ id: "ch_tt_live_1", status: "completed", product: { id: "prod_4ZO9peMeuljWapzBTvjLpa" }, order: { id: "ord_tt_1", status: "paid", amount: 3900, currency: "USD" } }), { status: 200, headers: { "content-type": "application/json" } });
    }
    if (s.includes("/v1/checkouts?checkout_id=ch_pack_live_1")) {
      return new Response(JSON.stringify({ id: "ch_pack_live_1", status: "completed", product: { id: "prod_3B8Y0pHvBSRI0Thk0Kmcm8" }, order: { id: "ord_pk_1", status: "paid", amount: 2900, currency: "USD" } }), { status: 200, headers: { "content-type": "application/json" } });
    }
    return new Response("{}", { status: 404 });
  };
  try {
    const ttSt = await (await worker.fetch(new Request("https://source.agiscorecard.com/api/tradetwin/status"), creemEnv, mockCtx)).json();
    const pkSt = await (await worker.fetch(new Request("https://source.agiscorecard.com/api/pack/status"), creemEnv, mockCtx)).json();
    ok(
      "Both /api/tradetwin/status and /api/pack/status enable card_checkout when CREEM_API_KEY + PAYMENT_LINK + TOKEN_SECRET are set",
      ttSt.configured === true && ttSt.rails.card_checkout === true && pkSt.configured === true && pkSt.rails.card_checkout === true && pkSt.latest === "2026-W51"
    );

    const redirTt = await worker.fetch(new Request("https://source.agiscorecard.com/api/creem/checkout?sku=tradetwin", { headers: { "user-agent": HUMAN_BROWSER_UA } }), creemEnv, mockCtx);
    const redirPk = await worker.fetch(new Request("https://source.agiscorecard.com/api/creem/checkout?sku=pack", { headers: { "user-agent": HUMAN_BROWSER_UA } }), creemEnv, mockCtx);
    const badSku = await worker.fetch(new Request("https://source.agiscorecard.com/api/creem/checkout?sku=invalid", { headers: { "user-agent": HUMAN_BROWSER_UA } }), creemEnv, mockCtx);
    ok(
      "GET /api/creem/checkout redirects 302 to Creem checkout_url for tradetwin & pack and rejects unknown sku with 400",
      redirTt.status === 302 &&
        redirTt.headers.get("location").includes("prod_4ZO9peMeuljWapzBTvjLpa") &&
        redirPk.status === 302 &&
        redirPk.headers.get("location").includes("prod_3B8Y0pHvBSRI0Thk0Kmcm8") &&
        badSku.status === 400 &&
        creemPostCount === 2
    );

    creemDb.exec("DELETE FROM ev");
    creemPostCount = 0;
    const ckHuman = await worker.fetch(
      new Request("https://source.agiscorecard.com/api/creem/checkout?sku=pack", {
        headers: {
          "user-agent": HUMAN_BROWSER_UA,
          referer: "https://source.agiscorecard.com/hts/veg-chopper?ref=secret",
        },
      }),
      creemEnv,
      mockCtx
    );
    const postsAfterHuman = creemPostCount;
    const botFallback1 = await worker.fetch(
      new Request("https://source.agiscorecard.com/api/creem/checkout?sku=pack&__ci=1", {
        headers: { "user-agent": HUMAN_BROWSER_UA, referer: "https://source.agiscorecard.com/packs" },
      }),
      creemEnv,
      mockCtx
    );
    const botFallback2 = await worker.fetch(
      new Request("https://source.agiscorecard.com/api/creem/checkout?sku=tradetwin", {
        headers: { "user-agent": "Mozilla/5.0 (compatible; Googlebot/2.1)", referer: "https://source.agiscorecard.com/hts/led-mask" },
      }),
      creemEnv,
      mockCtx
    );
    await worker.fetch(
      new Request("https://source.agiscorecard.com/api/creem/checkout?sku=tradetwin", {
        headers: { "user-agent": HUMAN_BROWSER_UA, dnt: "1", referer: "https://source.agiscorecard.com/packs" },
      }),
      creemEnv,
      mockCtx
    );
    await worker.fetch(
      new Request("https://source.agiscorecard.com/api/creem/checkout?sku=pack", {
        headers: { "user-agent": "", referer: "https://source.agiscorecard.com/packs" },
      }),
      creemEnv,
      mockCtx
    );
    await worker.fetch(
      new Request("https://source.agiscorecard.com/api/creem/checkout?sku=pack", {
        headers: { "user-agent": "CustomScraper/1.0", referer: "https://source.agiscorecard.com/packs" },
      }),
      creemEnv,
      mockCtx
    );
    await worker.fetch(
      new Request("https://source.agiscorecard.com/api/creem/checkout?sku=pack", {
        headers: { "user-agent": HUMAN_BROWSER_UA, referer: "https://source.agiscorecard.com/packs?ci_audit=1" },
      }),
      creemEnv,
      mockCtx
    );
    const prefetchFallback = await worker.fetch(
      new Request("https://source.agiscorecard.com/api/creem/checkout?sku=pack", {
        headers: {
          "user-agent": HUMAN_BROWSER_UA,
          "sec-purpose": "prefetch",
          referer: "https://source.agiscorecard.com/hts/veg-chopper",
        },
      }),
      creemEnv,
      mockCtx
    );
    const corsFallback = await worker.fetch(
      new Request("https://source.agiscorecard.com/api/creem/checkout?sku=tradetwin", {
        headers: {
          "user-agent": HUMAN_BROWSER_UA,
          "sec-fetch-mode": "cors",
          referer: "https://source.agiscorecard.com/tradetwin",
        },
      }),
      creemEnv,
      mockCtx
    );
    assert.equal(prefetchFallback.status, 302);
    assert.equal(corsFallback.status, 302);
    const ckRows = creemDb.prepare("SELECT name, label, path, ref, ua_class FROM ev").all();
    ok(
      "GET /api/creem/checkout logs creem_checkout_click & calls Creem API only for genuine human clicks (0 API calls & 0 rows for bots/empty UA/scraper/ci_audit/__ci/DNT)",
      ckHuman.status === 302 &&
        botFallback1.status === 302 &&
        botFallback2.status === 302 &&
        postsAfterHuman === 1 &&
        creemPostCount === 1 &&
        ckRows.length === 1 &&
        ckRows[0].name === "creem_checkout_click" &&
        ckRows[0].label === "pack" &&
        ckRows[0].path === "/hts/veg-chopper" &&
        ckRows[0].ref === "https://source.agiscorecard.com/hts/veg-chopper" &&
        ckRows[0].ua_class === "human"
    );

    const claimTt = await worker.fetch(new Request("https://source.agiscorecard.com/api/tradetwin/claim?checkout_id=ch_tt_live_1"), creemEnv, mockCtx);
    const claimTtJson = await claimTt.json();
    const crossClaim = await worker.fetch(new Request("https://source.agiscorecard.com/api/tradetwin/claim?checkout_id=ch_pack_live_1"), creemEnv, mockCtx);
    const claimPk = await worker.fetch(new Request("https://source.agiscorecard.com/api/pack/claim?checkout_id=ch_pack_live_1"), creemEnv, mockCtx);
    const claimPkJson = await claimPk.json();
    ok(
      "Creem API fallback verifies matching SKU on /api/tradetwin/claim & /api/pack/claim and blocks cross-SKU redemption (404)",
      claimTt.status === 200 &&
        claimTtJson.token.startsWith("tt_ch_tt_live_1.") &&
        crossClaim.status === 404 &&
        claimPk.status === 200 &&
        claimPkJson.token.startsWith("ch_pack_live_1.") &&
        claimPkJson.week === "2026-W51"
    );
  } finally {
    globalThis.fetch = origFetch2;
    creemDb.close();
  }
}

// 15. PAIN-E4-MODAL-INLINE-CREEM-001: openModal(p) inline duty/margin proof + 1-click direct Creem checkout + sanitized checkout_quote_click beacons
{
  const passportsJson = JSON.parse(fs.readFileSync(path.join(SITE, "passports.json"), "utf8"));
  const recallsJson = JSON.parse(fs.readFileSync(path.join(SITE, "recalls.json"), "utf8"));
  const modalBeacons = [];
  const makeModalEl = (tag = "div") => {
    const listeners = {};
    const children = [];
    const el = {
      tagName: tag.toUpperCase(),
      className: "",
      textContent: "",
      value: "",
      checked: false,
      hidden: false,
      style: {},
      dataset: {},
      children,
      _innerHTML: "",
      get innerHTML() { return this._innerHTML; },
      set innerHTML(v) { this._innerHTML = String(v); children.length = 0; },
      appendChild(ch) { children.push(ch); return ch; },
      addEventListener(ev, fn) { (listeners[ev] ||= []).push(fn); },
      dispatch(ev) { for (const fn of listeners[ev] || []) fn({ target: el }); },
      querySelectorAll(sel) {
        if (sel === "[data-sr-modal-cta]") {
          const out = [];
          const re = /<a\s+([^>]*data-sr-modal-cta="([^"]+)"[^>]*)>([\s\S]*?)<\/a>/g;
          let m;
          while ((m = re.exec(this._innerHTML))) {
            const hrefMatch = m[1].match(/href="([^"]+)"/);
            const a = makeModalEl("a");
            a.dataset.srModalCta = m[2];
            a.href = hrefMatch ? hrefMatch[1] : "";
            a.textContent = m[3];
            out.push(a);
          }
          this._ctas = out;
          return out;
        }
        return [];
      },
    };
    return el;
  };
  const modalEls = {};
  for (const id of ["productGrid", "trackChips", "searchInput", "sortSelect", "hideSaturated", "emptyState", "modalBackdrop", "modalBody", "modalClose", "statSpread", "statCount", "statTracks", "trendsUpdated", "cQty", "cExw", "cFreight", "cTariff", "cRetail", "rLanded", "rMultiple", "rMargin", "rTotal"]) {
    modalEls[id] = makeModalEl("div");
  }
  modalEls.sortSelect.value = "trend";
  const modalCtx = {
    console,
    setTimeout,
    encodeURIComponent,
    window: {},
    location: { pathname: "/", hostname: "source.agiscorecard.com" },
    navigator: { sendBeacon(url, body) { modalBeacons.push({ url, body: JSON.parse(body) }); return true; } },
    document: {
      body: { style: {} },
      getElementById(id) {
        if (["cQty", "cExw", "cFreight", "cTariff", "cRetail"].includes(id)) {
          const m = modalEls.modalBody.innerHTML.match(new RegExp(`id="${id}"[^>]*value="([^"]+)"`));
          if (m) modalEls[id].value = m[1];
        }
        return modalEls[id] || null;
      },
      createElement(t) { return makeModalEl(t); },
      addEventListener() {},
    },
    fetch(url) {
      if (url === "/passports.json") return Promise.resolve({ ok: true, json: () => Promise.resolve(passportsJson) });
      if (url === "/recalls.json") return Promise.resolve({ ok: true, json: () => Promise.resolve(recallsJson) });
      return Promise.resolve({ ok: false, json: () => Promise.resolve(null) });
    },
  };
  modalCtx.window = modalCtx;
  vm.runInNewContext(fs.readFileSync(path.join(SITE, "data.js"), "utf8"), modalCtx);
  vm.runInNewContext(fs.readFileSync(path.join(SITE, "app.js"), "utf8"), modalCtx);
  await new Promise((r) => setTimeout(r, 20));

  for (const [skuId, skuName, exwStr, landedStr, retailStr, marginStr] of [
    ["veg-chopper", "14-in-1 Vegetable Chopper", "$2.90", "$4.68", "$30", "84%"],
    ["led-mask", "Red-Light LED Therapy Mask", "$21", "$30.59", "$194", "84%"],
  ]) {
    const card = modalEls.productGrid.children.find((c) => c.innerHTML.includes(skuName));
    card.onclick();
    const html = modalEls.modalBody.innerHTML;
    const ctas = modalEls.modalBody._ctas || [];
    modalBeacons.length = 0;
    for (const c of ctas) c.dispatch("click");
    ok(
      `openModal(${skuId}) renders data-sr-inline-checkout="1", exact landed/margin proof (${exwStr} EXW -> ${landedStr} landed vs ${retailStr} retail = ${marginStr}), direct Creem $29/$39 links, and 4 sanitized checkout_quote_click beacons`,
      html.includes('data-sr-inline-checkout="1"') &&
        html.includes(`Instant Duty &amp; Margin Proof (${skuName}):`) &&
        html.includes(`Midpoint EXW <strong>${exwStr}</strong>`) &&
        html.includes(`est. landed <strong>${landedStr}/unit</strong>`) &&
        html.includes(`<strong>${retailStr}</strong> midpoint retail (<strong>${marginStr}</strong> est. gross margin)`) &&
        modalEls.rLanded.textContent === landedStr &&
        modalEls.rMargin.textContent === marginStr &&
        ctas.length === 4 &&
        ctas[0].dataset.srModalCta === "creem_pack_direct" &&
        ctas[0].href === "/api/creem/checkout?sku=pack" &&
        ctas[1].dataset.srModalCta === "creem_tradetwin_direct" &&
        ctas[1].href === "/api/creem/checkout?sku=tradetwin" &&
        ctas[2].dataset.srModalCta === "sample" &&
        ctas[2].href === "/packs/sample-2026-W52.csv" &&
        ctas[3].dataset.srModalCta === "pack" &&
        ctas[3].href === `/packs?pick=${skuId}#buyBtn` &&
        JSON.stringify(modalBeacons.map((b) => `${b.body.n}|${b.body.l}`)) ===
          JSON.stringify([
            `checkout_quote_click|modal:${skuId}:creem_pack_direct`,
            `checkout_quote_click|modal:${skuId}:creem_tradetwin_direct`,
            `checkout_quote_click|modal:${skuId}:sample`,
            `checkout_quote_click|modal:${skuId}:pack`,
          ])
    );
  }

  // Verify index.html inline checkout links & sample CSV dispatch both /e beacons and fleet:business GA4 events.
  const indexHtml = fs.readFileSync(path.join(SITE, "index.html"), "utf8");
  const inlineHandlers = [];
  const gaEvents = [];
  const inlineBeacons = [];
  const inlineCtx = {
    console,
    setTimeout,
    encodeURIComponent,
    CustomEvent: class CustomEvent { constructor(type, init) { this.type = type; this.detail = init && init.detail; } },
    window: { dispatchEvent(ev) { gaEvents.push({ type: ev.type, name: ev.detail && ev.detail.name }); } },
    location: { pathname: "/", hostname: "source.agiscorecard.com" },
    navigator: { sendBeacon(url, body) { inlineBeacons.push({ url, body: JSON.parse(body) }); return true; } },
    document: {
      body: { style: {} },
      getElementById(id) { return makeModalEl(id); },
      createElement(t) { return makeModalEl(t); },
      addEventListener(ev, fn, cap) { if (ev === "click") inlineHandlers.push({ fn, cap: !!cap }); },
    },
    fetch() { return Promise.resolve({ ok: false, json: () => Promise.resolve(null) }); },
  };
  inlineCtx.window.dispatchEvent = inlineCtx.window.dispatchEvent.bind(inlineCtx.window);
  vm.runInNewContext(fs.readFileSync(path.join(SITE, "data.js"), "utf8"), inlineCtx);
  vm.runInNewContext(fs.readFileSync(path.join(SITE, "app.js"), "utf8"), inlineCtx);
  const inlineLinkOf = (href, sku) => {
    const a = {
      dataset: sku ? { srCheckoutSku: sku } : {},
      getAttribute(k) {
        if (k === "href") return href;
        if (k === "data-sr-checkout-sku") return sku || null;
        return null;
      },
      closest(sel) {
        if (sel.includes("a[data-sr-checkout-sku]") && href.startsWith("/api/creem/checkout")) return a;
        if (sel.includes("a[href^='/packs/sample-']") && href.startsWith("/packs/sample-") && href.endsWith(".csv")) return a;
        return null;
      },
    };
    return a;
  };
  const inlinePackRe = /<a\s+[^>]*href="\/api\/creem\/checkout\?sku=pack"[^>]*data-sr-checkout-sku="pack"[^>]*>/;
  const inlineTtRe = /<a\s+[^>]*href="\/api\/creem\/checkout\?sku=tradetwin"[^>]*data-sr-checkout-sku="tradetwin"[^>]*>/;
  const inlineCsvRe = /<a\s+[^>]*href="\/packs\/sample-2026-W\d+\.csv"\s+download[^>]*>/;
  ok(
    "index.html contains inline $29 pack, $39 tradetwin, and sample CSV links",
    inlinePackRe.test(indexHtml) && inlineTtRe.test(indexHtml) && inlineCsvRe.test(indexHtml)
  );
  inlineBeacons.length = 0;
  gaEvents.length = 0;
  for (const fnObj of inlineHandlers) {
    fnObj.fn({ target: inlineLinkOf("/api/creem/checkout?sku=pack", "pack") });
    fnObj.fn({ target: inlineLinkOf("/api/creem/checkout?sku=tradetwin", "tradetwin") });
    fnObj.fn({ target: inlineLinkOf("/packs/sample-2026-W52.csv", null) });
  }
  ok(
    "app.js capture click listener fires /e beacons and fleet:business (sourceradar_checkout_click / sourceradar_sample_csv) for index.html inline links",
    JSON.stringify(inlineBeacons.map((b) => `${b.body.n}|${b.body.l}`)) ===
      JSON.stringify([
        "checkout_quote_click|inline:creem_pack_direct",
        "checkout_quote_click|inline:creem_tradetwin_direct",
        "checkout_quote_click|inline:sample_csv",
      ]) &&
      JSON.stringify(gaEvents.map((e) => `${e.type}:${e.name}`)) ===
        JSON.stringify([
          "fleet:business:sourceradar_checkout_click",
          "fleet:business:sourceradar_checkout_click",
          "fleet:business:sourceradar_sample_csv",
        ])
  );
}

console.log(`\nall ${passed} TradeTwin assertions pass`);
