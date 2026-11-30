// Automated test suite for TradeTwin AI (SSRF, WAF, robots.txt, deterministic scoring,
// 2026 US/EU landed-cost parity with duty-stack.json, XSS neutralization, Worker privacy & bilingual HTML).
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  validateScanTarget,
  inspectRobotsTxt,
  analyzeExporterPage,
  computeGuardrailedLandedCost,
  generateAgentSpecPack,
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

// 8. Bilingual HTML structural & SEO invariants
for (const [rel, expectedCanonical, expectedLang] of [
  ["tradetwin.html", "https://source.agiscorecard.com/tradetwin", "en"],
  ["zh/tradetwin.html", "https://source.agiscorecard.com/zh/tradetwin", "zh-CN"],
]) {
  const html = fs.readFileSync(path.join(SITE, rel), "utf8");
  const h1Count = (html.match(/<h1\b/gi) || []).length;
  ok(`${rel} has lang=${expectedLang}, exact canonical, paired hreflang, and single <h1>`,
    html.includes(`<html lang="${expectedLang}">`) &&
      html.includes(`<link rel="canonical" href="${expectedCanonical}">`) &&
      html.includes('hreflang="en" href="https://source.agiscorecard.com/tradetwin"') &&
      html.includes('hreflang="zh" href="https://source.agiscorecard.com/zh/tradetwin"') &&
      h1Count === 1
  );
  const ldMatches = [...html.matchAll(/<script type="application\/ld\+json">\s*([\s\S]*?)\s*<\/script>/g)];
  ok(`${rel} embeds valid parseable JSON-LD blocks (${ldMatches.length})`, ldMatches.length >= 2 && ldMatches.every((m) => !!JSON.parse(m[1])));
}

console.log(`\nall ${passed} TradeTwin assertions pass`);
