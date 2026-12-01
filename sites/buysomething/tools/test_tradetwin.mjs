// Automated test suite for TradeTwin AI (SSRF, WAF, robots.txt, deterministic scoring,
// 2026 US/EU landed-cost parity with duty-stack.json, XSS neutralization, Worker privacy & bilingual HTML).
import assert from "node:assert/strict";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  validateScanTarget,
  inspectRobotsTxt,
  analyzeExporterPage,
  computeGuardrailedLandedCost,
  generateAgentSpecPack,
  compileBatchSpecHub,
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
loggedRows.length = 0;
await worker.fetch(
  new Request("https://source.agiscorecard.com/e", {
    method: "POST",
    headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com" },
    body: JSON.stringify({ n: "tradetwin_action", l: "https://secret-url.com", p: "/tradetwin" }),
  }),
  mockEnv,
  mockCtx
);
await worker.fetch(
  new Request("https://source.agiscorecard.com/e", {
    method: "POST",
    headers: { "content-type": "application/json", origin: "https://source.agiscorecard.com" },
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
    "/api/tradetwin/extract-catalog auto-discovers 2 product pages, extracts JSON-LD into CSV + /llms.txt, and stores zero customer rows in D1",
    extRes.status === 200 &&
      extJson.ok === true &&
      extJson.compiledCount === 2 &&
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

// 12. Bilingual HTML structural & SEO invariants across all 16 public TradeTwin pages (2 workbenches + 14 vertical playbooks)
for (const [rel, expectedCanonical, expectedEn, expectedZh, expectedLang] of [
  ["tradetwin.html", "https://source.agiscorecard.com/tradetwin", "https://source.agiscorecard.com/tradetwin", "https://source.agiscorecard.com/zh/tradetwin", "en"],
  ["zh/tradetwin.html", "https://source.agiscorecard.com/zh/tradetwin", "https://source.agiscorecard.com/tradetwin", "https://source.agiscorecard.com/zh/tradetwin", "zh-CN"],
  ["tradetwin/cnc-enclosures.html", "https://source.agiscorecard.com/tradetwin/cnc-enclosures", "https://source.agiscorecard.com/tradetwin/cnc-enclosures", "https://source.agiscorecard.com/zh/tradetwin/cnc-enclosures", "en"],
  ["zh/tradetwin/cnc-enclosures.html", "https://source.agiscorecard.com/zh/tradetwin/cnc-enclosures", "https://source.agiscorecard.com/tradetwin/cnc-enclosures", "https://source.agiscorecard.com/zh/tradetwin/cnc-enclosures", "zh-CN"],
  ["tradetwin/custom-packaging.html", "https://source.agiscorecard.com/tradetwin/custom-packaging", "https://source.agiscorecard.com/tradetwin/custom-packaging", "https://source.agiscorecard.com/zh/tradetwin/custom-packaging", "en"],
  ["zh/tradetwin/custom-packaging.html", "https://source.agiscorecard.com/zh/tradetwin/custom-packaging", "https://source.agiscorecard.com/tradetwin/custom-packaging", "https://source.agiscorecard.com/zh/tradetwin/custom-packaging", "zh-CN"],
  ["tradetwin/electronics-assemblies.html", "https://source.agiscorecard.com/tradetwin/electronics-assemblies", "https://source.agiscorecard.com/tradetwin/electronics-assemblies", "https://source.agiscorecard.com/zh/tradetwin/electronics-assemblies", "en"],
  ["zh/tradetwin/electronics-assemblies.html", "https://source.agiscorecard.com/zh/tradetwin/electronics-assemblies", "https://source.agiscorecard.com/tradetwin/electronics-assemblies", "https://source.agiscorecard.com/zh/tradetwin/electronics-assemblies", "zh-CN"],
  ["tradetwin/led-industrial-lighting.html", "https://source.agiscorecard.com/tradetwin/led-industrial-lighting", "https://source.agiscorecard.com/tradetwin/led-industrial-lighting", "https://source.agiscorecard.com/zh/tradetwin/led-industrial-lighting", "en"],
  ["zh/tradetwin/led-industrial-lighting.html", "https://source.agiscorecard.com/zh/tradetwin/led-industrial-lighting", "https://source.agiscorecard.com/tradetwin/led-industrial-lighting", "https://source.agiscorecard.com/zh/tradetwin/led-industrial-lighting", "zh-CN"],
  ["tradetwin/injection-molding-silicone.html", "https://source.agiscorecard.com/tradetwin/injection-molding-silicone", "https://source.agiscorecard.com/tradetwin/injection-molding-silicone", "https://source.agiscorecard.com/zh/tradetwin/injection-molding-silicone", "en"],
  ["zh/tradetwin/injection-molding-silicone.html", "https://source.agiscorecard.com/zh/tradetwin/injection-molding-silicone", "https://source.agiscorecard.com/tradetwin/injection-molding-silicone", "https://source.agiscorecard.com/zh/tradetwin/injection-molding-silicone", "zh-CN"],
  ["tradetwin/solar-energy-hardware.html", "https://source.agiscorecard.com/tradetwin/solar-energy-hardware", "https://source.agiscorecard.com/tradetwin/solar-energy-hardware", "https://source.agiscorecard.com/zh/tradetwin/solar-energy-hardware", "en"],
  ["zh/tradetwin/solar-energy-hardware.html", "https://source.agiscorecard.com/zh/tradetwin/solar-energy-hardware", "https://source.agiscorecard.com/tradetwin/solar-energy-hardware", "https://source.agiscorecard.com/zh/tradetwin/solar-energy-hardware", "zh-CN"],
  ["tradetwin/casters-material-handling.html", "https://source.agiscorecard.com/tradetwin/casters-material-handling", "https://source.agiscorecard.com/tradetwin/casters-material-handling", "https://source.agiscorecard.com/zh/tradetwin/casters-material-handling", "en"],
  ["zh/tradetwin/casters-material-handling.html", "https://source.agiscorecard.com/zh/tradetwin/casters-material-handling", "https://source.agiscorecard.com/tradetwin/casters-material-handling", "https://source.agiscorecard.com/zh/tradetwin/casters-material-handling", "zh-CN"],
]) {
  const html = fs.readFileSync(path.join(SITE, rel), "utf8");
  const h1Count = (html.match(/<h1\b/gi) || []).length;
  ok(`${rel} has lang=${expectedLang}, exact canonical, paired hreflang, and single <h1>`,
    html.includes(`<html lang="${expectedLang}">`) &&
      html.includes(`<link rel="canonical" href="${expectedCanonical}">`) &&
      html.includes(`hreflang="en" href="${expectedEn}"`) &&
      html.includes(`hreflang="zh" href="${expectedZh}"`) &&
      h1Count === 1
  );
  const ldMatches = [...html.matchAll(/<script type="application\/ld\+json">\s*([\s\S]*?)\s*<\/script>/g)];
  ok(`${rel} embeds valid parseable JSON-LD blocks (${ldMatches.length})`, ldMatches.length >= 2 && ldMatches.every((m) => !!JSON.parse(m[1])));
}

console.log(`\nall ${passed} TradeTwin assertions pass`);
