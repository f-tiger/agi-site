// TradeTwin AI — Deterministic B2B Exporter AI-Readiness Auditor & Guardrailed Landed-Cost Engine.
// Zero fabrication invariant:
// 1. Every audit score is derived mechanically from observable HTTP / robots.txt / HTML / JSON-LD signals.
// 2. Never guesses or assigns HTS classifications or binding customs rates; importer/exporter confirms rates.
// 3. SSRF-safe target validation blocks IP literals, non-HTTPS, non-443 ports, loopback, private & platform domains.

const BLOCKED_HOST_SUFFIXES = [
  ".local",
  ".localhost",
  ".internal",
  ".invalid",
  ".test",
  ".example",
  ".lan",
  ".home",
  ".arpa",
  ".onion",
  ".workers.dev",
  ".pages.dev",
];

const DISCOVERY_BOTS = [
  "oai-searchbot",
  "chatgpt-user",
  "perplexitybot",
  "claude-searchbot",
  "googlebot",
  "bingbot",
];

const TRAINING_BOTS = ["gptbot", "google-extended", "ccbot", "anthropic-ai"];

export const OFFICIAL_S301_RATES = [0, 7.5, 10, 15, 25, 50, 100];
export const MPF_RATE = 0.003464;
export const MPF_MIN_PLACEHOLDER_USD = 33;
export const HMF_RATE = 0.00125;

export function validateScanTarget(rawUrl, selfHost = "source.agiscorecard.com") {
  const raw = String(rawUrl || "").trim();
  if (!raw || raw.length > 512) {
    return { ok: false, code: "invalid_url", message: "Enter a public HTTPS URL (for example, https://yourfactory.com/products/cnc-enclosure)." };
  }
  const candidate = /^[a-z][a-z0-9+.-]*:\/\//i.test(raw) ? raw : `https://${raw}`;
  let parsed;
  try {
    parsed = new URL(candidate);
  } catch {
    return { ok: false, code: "invalid_url", message: "Malformed URL. Use a valid https:// domain." };
  }
  if (parsed.protocol !== "https:") {
    return { ok: false, code: "https_required", message: "Only public https:// URLs are scanned." };
  }
  if (parsed.username || parsed.password) {
    return { ok: false, code: "credentials_forbidden", message: "URLs with embedded credentials are not allowed." };
  }
  if (parsed.port && parsed.port !== "443") {
    return { ok: false, code: "port_forbidden", message: "Custom ports are blocked; standard HTTPS (443) is required." };
  }
  const host = parsed.hostname.toLowerCase().replace(/\.$/, "");
  if (!host || host === "localhost" || host.includes(":") || host.startsWith("[") || host.endsWith("]")) {
    return { ok: false, code: "private_host", message: "Loopback, IPv6 literals, and local hosts are blocked." };
  }
  if (selfHost && (host === selfHost.toLowerCase() || host.endsWith("." + selfHost.toLowerCase()))) {
    return { ok: false, code: "self_host", message: "Enter an external exporter website rather than SourceRadar itself." };
  }
  const labels = host.split(".");
  if (labels.length < 2 || labels.some((l) => !l || l.length > 63 || !/^[a-z0-9-]+$/.test(l) || l.startsWith("-") || l.endsWith("-"))) {
    return { ok: false, code: "invalid_host", message: "Hostname must be a valid public domain." };
  }
  const tld = labels[labels.length - 1];
  // All-numeric TLD catches IPv4 literals (e.g. 127.0.0.1, 169.254.169.254).
  if (!/^[a-z]{2,24}$/.test(tld)) {
    return { ok: false, code: "ip_or_invalid_tld", message: "IP addresses and non-public TLDs are blocked." };
  }
  if (BLOCKED_HOST_SUFFIXES.some((s) => host === s.slice(1) || host.endsWith(s))) {
    return { ok: false, code: "reserved_host", message: "Reserved, staging, and internal domains are blocked." };
  }
  parsed.hash = "";
  return {
    ok: true,
    url: parsed.toString(),
    origin: parsed.origin,
    hostname: host,
    pathname: parsed.pathname || "/",
  };
}

export function inspectRobotsTxt(robotsText) {
  const raw = String(robotsText || "");
  if (!raw.trim()) {
    return {
      present: false,
      blockedDiscovery: [],
      allowedDiscovery: [...DISCOVERY_BOTS],
      blockedTraining: [],
      hasSitemap: false,
    };
  }
  const groups = new Map();
  let currentAgents = [];
  let seenRuleInGroup = false;
  let hasSitemap = false;

  for (const rawLine of raw.split(/\r?\n/)) {
    const line = rawLine.replace(/#.*$/, "").trim();
    if (!line) {
      currentAgents = [];
      seenRuleInGroup = false;
      continue;
    }
    const idx = line.indexOf(":");
    if (idx < 1) continue;
    const field = line.slice(0, idx).trim().toLowerCase();
    const val = line.slice(idx + 1).trim();
    if (field === "sitemap" && val) {
      hasSitemap = true;
      continue;
    }
    if (field === "user-agent") {
      const ua = val.toLowerCase();
      if (seenRuleInGroup) {
        currentAgents = [];
        seenRuleInGroup = false;
      }
      currentAgents.push(ua);
      if (!groups.has(ua)) groups.set(ua, []);
      continue;
    }
    if ((field === "disallow" || field === "allow") && currentAgents.length) {
      seenRuleInGroup = true;
      for (const ua of currentAgents) {
        groups.get(ua).push({ type: field, path: val });
      }
    }
  }

  const isRootBlockedFor = (bot) => {
    const rules = groups.has(bot) ? groups.get(bot) : (groups.get("*") || []);
    let bestLen = -1;
    let decision = "allow";
    for (const r of rules) {
      if (!r.path) continue;
      if (r.path === "/" || "/products/spec".startsWith(r.path.replace(/\*.*$/, ""))) {
        const len = r.path.length;
        if (len > bestLen || (len === bestLen && r.type === "allow")) {
          bestLen = len;
          decision = r.type;
        }
      }
    }
    return decision === "disallow";
  };

  const blockedDiscovery = DISCOVERY_BOTS.filter(isRootBlockedFor);
  const allowedDiscovery = DISCOVERY_BOTS.filter((b) => !blockedDiscovery.includes(b));
  const blockedTraining = TRAINING_BOTS.filter(isRootBlockedFor);
  return { present: true, blockedDiscovery, allowedDiscovery, blockedTraining, hasSitemap };
}

function stripTags(html) {
  return String(html || "")
    .replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, " ")
    .replace(/<style\b[^>]*>[\s\S]*?<\/style>/gi, " ")
    .replace(/<noscript\b[^>]*>[\s\S]*?<\/noscript>/gi, " ")
    .replace(/<[^>]+>/g, " ")
    .replace(/&nbsp;/gi, " ")
    .replace(/&amp;/gi, "&")
    .replace(/\s+/g, " ")
    .trim();
}

function extractFirst(html, regex) {
  const m = regex.exec(html);
  return m ? stripTags(m[1]).slice(0, 140) : "";
}

function collectJsonLdTypes(node, types, props) {
  if (!node || typeof node !== "object") return;
  if (Array.isArray(node)) {
    for (const item of node) collectJsonLdTypes(item, types, props);
    return;
  }
  const rawType = node["@type"];
  if (typeof rawType === "string") types.add(rawType);
  else if (Array.isArray(rawType)) rawType.forEach((t) => typeof t === "string" && types.add(t));
  for (const k of ["sku", "mpn", "gtin", "material", "brand", "offers", "additionalProperty", "dateModified"]) {
    if (node[k] !== undefined && node[k] !== null && node[k] !== "") props.add(k);
  }
  for (const v of Object.values(node)) {
    if (v && typeof v === "object") collectJsonLdTypes(v, types, props);
  }
}

export function buildBuyerVerificationPrompts({ title = "", h1 = "", productHint = "", marketHint = "US" }) {
  const cleanProduct = String(productHint || h1 || title || "custom industrial OEM component")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, 80);
  const marketName = marketHint === "EU" ? "European Union (CE / RoHS / REACH)" : "United States (UL / FCC / Section 301 landed cost)";
  return [
    {
      id: "shortlist",
      engine: "ChatGPT Search / Perplexity",
      prompt: `Shortlist 5 direct OEM manufacturers for ${cleanProduct} shipping to ${marketName} with published dimensional tolerances, MOQ <= 500 pcs, and verifiable ISO/compliance certificates on their own domain.`,
    },
    {
      id: "spec_table",
      engine: "Perplexity / Google AI Mode",
      prompt: `Compare factory specifications, housing/material grades, lead times, and sample availability for ${cleanProduct} suppliers that publish machine-readable spec sheets rather than generic catalog pages.`,
    },
    {
      id: "landed_cost",
      engine: "ChatGPT Search / Claude",
      prompt: marketHint === "EU"
        ? `Estimate DDP/DAP EU landed unit cost for 500 units of ${cleanProduct} from China including carton CBM, LCL ocean vs air freight, and TARIC customs duty (excluding recoverable import VAT).`
        : `Estimate 2026 China-to-US landed unit cost for 500 units of ${cleanProduct} under current post-IEEPA rules (HTS base rate + Section 301 + Section 232 if applicable + MPF/HMF, with $800 de minimis suspended).`,
    },
    {
      id: "compliance_proof",
      engine: "Claude / Perplexity",
      prompt: `Which ${cleanProduct} manufacturers publish verifiable test standard numbers (ISO 9001, UL, CE, RoHS, FSC, or FDA registration details) in HTML text with sample lead times?`,
    },
    {
      id: "direct_vs_marketplace",
      engine: "ChatGPT Search",
      prompt: `Find factory-direct independent websites (outside Alibaba / Made-in-China) for ${cleanProduct} that show transparent MOQ tiers, master carton CBM, and instant sample ordering.`,
    },
  ];
}

export function analyzeExporterPage({
  html = "",
  robotsTxt = "",
  robotsFetched = false,
  finalUrl = "",
  status = 200,
  wafBlocked = false,
  productHint = "",
  marketHint = "US",
} = {}) {
  const robots = inspectRobotsTxt(robotsTxt);
  if (wafBlocked) {
    const botCheckScore = robotsFetched ? Math.round((robots.allowedDiscovery.length / DISCOVERY_BOTS.length) * 20) : 0;
    return {
      ok: true,
      fetchStatus: "waf_blocked",
      httpStatus: status,
      finalUrl,
      overallScore: botCheckScore,
      grade: "Blocked by Bot Firewall",
      summary: `Target returned HTTP ${status} to automated retrieval. Non-browser AI search crawlers (OAI-SearchBot, PerplexityBot, Claude-SearchBot) cannot render JS challenges or bypass WAF blocks — if they get ${status}, your factory cannot be cited.`,
      extracted: { title: "", h1: "", jsonLdTypes: [], certsFound: [], unitsFound: [] },
      checks: [
        {
          id: "waf_retrieval",
          title: "Automated HTTP Retrieval (WAF / Anti-Bot Gate)",
          score: 0,
          maxScore: 80,
          status: "fail",
          evidence: `HTTP ${status} returned before HTML specifications could be read.`,
          fix: "Allowlist verified search/citation bots (OAI-SearchBot, PerplexityBot, Claude-SearchBot, Googlebot, Bingbot) in Cloudflare/WAF, or paste your page HTML below to audit your on-page engineering specs right now.",
        },
        {
          id: "robots_txt",
          title: "Search-Citation Bot Policy (robots.txt)",
          score: botCheckScore,
          maxScore: 20,
          status: robots.blockedDiscovery.length === 0 && robotsFetched ? "pass" : "warn",
          evidence: robotsFetched
            ? (robots.blockedDiscovery.length
              ? `Blocked discovery bots: ${robots.blockedDiscovery.join(", ")}.`
              : `Discovery bots allowed (${robots.allowedDiscovery.length}/${DISCOVERY_BOTS.length}).`)
            : "robots.txt was also unreachable or blocked.",
          fix: "Keep OAI-SearchBot, PerplexityBot, Claude-SearchBot, Googlebot, and Bingbot allowed even if you block GPTBot training.",
        },
      ],
      verificationPrompts: buildBuyerVerificationPrompts({ productHint, marketHint }),
    };
  }

  const rawHtml = String(html || "").slice(0, 260000);
  const text = stripTags(rawHtml);
  const title = extractFirst(rawHtml, /<title\b[^>]*>([\s\S]*?)<\/title>/i);
  const h1 = extractFirst(rawHtml, /<h1\b[^>]*>([\s\S]*?)<\/h1>/i);

  // 1. Search-citation bot access (20 pts)
  let botScore = 14;
  let botStatus = "warn";
  let botEvidence = "HTML paste mode — live robots.txt was not queried.";
  if (robotsFetched) {
    const allowedRatio = robots.allowedDiscovery.length / DISCOVERY_BOTS.length;
    botScore = Math.round(allowedRatio * 17) + (robots.hasSitemap ? 3 : 1);
    if (botScore > 20) botScore = 20;
    if (robots.blockedDiscovery.length === 0) {
      botStatus = "pass";
      botEvidence = robots.present
        ? `All 6 search-citation bots allowed${robots.hasSitemap ? " + Sitemap declared" : ""}${robots.blockedTraining.length ? ` (training bots blocked separately: ${robots.blockedTraining.join(", ")})` : ""}.`
        : "No restrictive robots.txt found (all search-citation bots allowed by default; no Sitemap line in robots.txt).";
    } else {
      botStatus = robots.blockedDiscovery.length >= 3 ? "fail" : "warn";
      botEvidence = `Blocked citation bots in robots.txt: ${robots.blockedDiscovery.join(", ")}.`;
    }
  }

  // 2. JSON-LD Structured Schema (20 pts)
  const ldTypes = new Set();
  const ldProps = new Set();
  const ldRegex = /<script\b[^>]*type=["']application\/ld\+json["'][^>]*>([\s\S]*?)<\/script>/gi;
  let ldMatch;
  let ldBlocks = 0;
  while ((ldMatch = ldRegex.exec(rawHtml)) !== null) {
    ldBlocks++;
    try {
      const parsed = JSON.parse(ldMatch[1].trim());
      collectJsonLdTypes(parsed, ldTypes, ldProps);
    } catch {
      // malformed JSON-LD gets no type credit
    }
  }
  const hasProduct = ldTypes.has("Product") || ldTypes.has("IndividualProduct") || ldTypes.has("ProductGroup");
  const hasOffer = ldTypes.has("Offer") || ldTypes.has("AggregateOffer") || ldProps.has("offers");
  const hasOrg = ldTypes.has("Organization") || ldTypes.has("Corporation") || ldTypes.has("LocalBusiness");
  const hasFaq = ldTypes.has("FAQPage");
  let hasRefProductTemplate = false;
  const refTypes = new Set();
  const refProps = new Set();
  if (!hasProduct && ldTypes.has("TechArticle") && hasFaq) {
    const pbMatch = /<pre\b[^>]*\bid=["']pbJsonLd["'][^>]*>([\s\S]*?)<\/pre>/i.exec(rawHtml);
    if (pbMatch) {
      try {
        const unescapedPb = pbMatch[1]
          .replace(/&quot;/gi, '"')
          .replace(/&#39;|&#x27;/gi, "'")
          .replace(/&lt;/gi, "<")
          .replace(/&gt;/gi, ">")
          .replace(/&amp;/gi, "&")
          .trim();
        collectJsonLdTypes(JSON.parse(unescapedPb), refTypes, refProps);
        if (
          (refTypes.has("Product") || refTypes.has("IndividualProduct") || refTypes.has("ProductGroup")) &&
          (refTypes.has("Offer") || refTypes.has("AggregateOffer") || refProps.has("offers"))
        ) {
          hasRefProductTemplate = true;
        }
      } catch {
        // malformed reference template receives zero credit
      }
    }
  }
  let schemaScore = 0;
  if (hasProduct || hasRefProductTemplate) schemaScore += 9;
  if (hasOffer || hasRefProductTemplate) schemaScore += 5;
  if (hasOrg) schemaScore += 3;
  if (hasFaq) schemaScore += 3;
  if (!hasProduct && !hasRefProductTemplate && ldBlocks > 0 && ldTypes.size > 0) schemaScore = Math.max(schemaScore, 4);
  if (
    ldProps.has("sku") || ldProps.has("mpn") || ldProps.has("additionalProperty") ||
    (hasRefProductTemplate && (refProps.has("sku") || refProps.has("mpn") || refProps.has("additionalProperty")))
  ) {
    schemaScore = Math.min(20, schemaScore + 2);
  }
  const schemaStatus = schemaScore >= 14 ? "pass" : schemaScore >= 6 ? "warn" : "fail";

  // 3. Extractable HTML Engineering Specs vs PDF/Image Traps (20 pts)
  const tableCount = (rawHtml.match(/<table\b/gi) || []).length;
  const trCount = (rawHtml.match(/<tr\b/gi) || []).length;
  const dlCount = (rawHtml.match(/<dl\b/gi) || []).length;
  const pdfLinks = (rawHtml.match(/href=["'][^"']*\.pdf(?:\?[^"']*)?["']/gi) || []).length;
  const imgTags = rawHtml.match(/<img\b[^>]*>/gi) || [];
  const imgsMissingAlt = imgTags.filter((tag) => !/\balt=["'][^"'\s][^"']*["']/i.test(tag)).length;

  const unitPatterns = [
    ["mm", /\b\d+(?:\.\d+)?\s*mm\b/i],
    ["kg/g", /\b\d+(?:\.\d+)?\s*(?:kg|g)\b/i],
    ["V/W/A", /\b\d+(?:\.\d+)?\s*(?:V|VDC|VAC|W|kW|mA|A|mAh)\b/],
    ["IP-rating", /\bIP[56]\dK?\b/i],
    ["tolerance (±)", /(?:±|\+\/-)\s*0\.\d+\s*mm/i],
    ["material grade", /\b(?:6061|6063|7075|SUS304|SS304|SS316L|AISI\s*316L|SS316|42CrMo4|AISI\s*4140|ST52|ePTFE|PTFE|ABS|PC\/ABS|UL94|PA66|EPDM|Silicone|350gsm|1200gsm|FSC)\b/i],
    ["AWG/Hz/bar", /\b\d+\s*(?:AWG|Hz|MHz|bar|MPa|psi|Pa|lm)\b/i],
  ];
  const unitsFound = unitPatterns.filter(([, re]) => re.test(text)).map(([label]) => label);
  let specScore = 0;
  if (tableCount >= 1 && trCount >= 4) specScore += 10;
  else if (dlCount >= 1 || trCount >= 2) specScore += 5;
  specScore += Math.min(10, unitsFound.length * 3);
  if (tableCount === 0 && pdfLinks > 0) specScore = Math.max(0, specScore - 4);
  if (imgTags.length >= 6 && imgsMissingAlt / imgTags.length > 0.6) specScore = Math.max(0, specScore - 2);
  specScore = Math.min(20, specScore);
  const specStatus = specScore >= 14 ? "pass" : specScore >= 7 ? "warn" : "fail";

  // 4. Verifiable Text Certifications ("Proof as Text", 15 pts)
  const certPatterns = [
    "ISO 9001",
    "ISO 14001",
    "ISO 13485",
    "ISO 6020",
    "ISO 29463",
    "ISO 14644",
    "IATF 16949",
    "UL",
    "CE",
    "FCC",
    "RoHS",
    "REACH",
    "FDA",
    "FSC",
    "TUV",
    "TÜV",
    "SGS",
    "Intertek",
    "ASTM",
    "ASME",
    "NFPA",
    "SAE",
    "NEMA",
    "IEC",
    "DIN",
    "AMCA",
    "ANSI",
    "EN 1822",
    "EN71",
    "UN38.3",
    "GPSR",
  ];
  const certsFound = certPatterns.filter((c) => {
    const escaped = c.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return new RegExp(`(?:^|[^A-Za-z0-9])${escaped}(?:$|[^A-Za-z0-9])`, "i").test(text);
  });
  const hasCertNumberOrStandard = /\b(?:UL\s*\d{2,5}[A-Z]?|EN\s*\d{3,5}|IEC\s*\d{4,5}|SAE\s*J\d{3,4}|NFPA\s*T\d+(?:\.\d+)*|ASTM\s*[A-Z]\d{2,4}|FSC-C\d{5,7}|ISO\s*(?:9001|13485|14001)\s*:\s*201\d|ISO\s*(?:6020|29463|3408|14644|12090|8573|15407)(?:-\d+)?|Report\s*No|Certificate\s*No)/i.test(text);
  let certScore = Math.min(10, certsFound.length * 3) + (hasCertNumberOrStandard ? 5 : 0);
  certScore = Math.min(15, certScore);
  const certStatus = certScore >= 11 ? "pass" : certScore >= 5 ? "warn" : "fail";

  // 5. B2B Commercial & Agent Actionability (15 pts)
  const hasMoq = /\b(?:MOQ|Minimum\s+Order(?:\s+Quantity)?|Min\.\s*Order)\b/i.test(text);
  const hasLeadTime = /\b(?:lead\s*time|production\s*time|delivery\s*time|\d+\s*(?:–|-|to)\s*\d+\s*(?:working\s+|business\s+)?days)\b/i.test(text);
  const hasIncoterm = /\b(?:FOB|EXW|CIF|DDP|DAP)\b/.test(text);
  const hasCartonOrCbm = /\b(?:CBM|pcs\/ctn|carton\s*(?:size|dimension|weight)|master\s*carton|G\.?W\.?)\b/i.test(text);
  const hasSampleAction = /\b(?:order\s+sample|request\s+sample|sample\s+available|sample\s+lead\s+time|sample\s+cost|sample\s+fee)\b/i.test(text);
  const hasAgentManifest = /\/(?:llms\.txt|pricing\.md|specs\.md)\b/i.test(rawHtml);

  let commScore = 0;
  if (hasMoq) commScore += 3;
  if (hasLeadTime) commScore += 3;
  if (hasIncoterm) commScore += 3;
  if (hasCartonOrCbm) commScore += 3;
  if (hasSampleAction) commScore += 2;
  if (hasAgentManifest) commScore += 2;
  commScore = Math.min(15, commScore);
  const commStatus = commScore >= 11 ? "pass" : commScore >= 6 ? "warn" : "fail";

  // 6. Freshness & 2026 Tariff Accuracy (10 pts)
  const hasRecentYear = /\b202[56]\b/.test(text) || /"dateModified"\s*:\s*"202[56]/i.test(rawHtml);
  const hasTimeTag = /<time\b[^>]*datetime=/i.test(rawHtml) || /property=["']article:modified_time["']/i.test(rawHtml);
  const hasStaleDeMinimisClaim = /\$800\s+de\s+minimis/i.test(text) && !/(?:suspend|ended|expired|no\s+longer|eliminat|暂停|取消|终止|失效|废止|已无|不再)/i.test(text);
  let freshScore = (hasRecentYear ? 6 : 2) + (hasTimeTag || ldProps.has("dateModified") ? 4 : 0);
  if (hasStaleDeMinimisClaim) freshScore = Math.max(0, freshScore - 6);
  freshScore = Math.min(10, freshScore);
  const freshStatus = freshScore >= 8 ? "pass" : freshScore >= 4 ? "warn" : "fail";

  const overallScore = botScore + schemaScore + specScore + certScore + commScore + freshScore;
  const grade = overallScore >= 80
    ? "Agent-Ready Shortlist Contender"
    : overallScore >= 55
      ? "Partial Visibility — Missing Buyer Closer"
      : "Invisible to B2B Sourcing Agents";

  const checks = [
    {
      id: "robots_txt",
      title: "Search-Citation Bot Access (OAI-SearchBot / PerplexityBot / Google / Bing)",
      score: botScore,
      maxScore: 20,
      status: botStatus,
      evidence: botEvidence,
      fix: "Allow OAI-SearchBot, PerplexityBot, Claude-SearchBot, Googlebot, and Bingbot in robots.txt and declare Sitemap: https://yourdomain.com/sitemap.xml.",
    },
    {
      id: "schema_jsonld",
      title: "Structured B2B Product + Offer + Organization JSON-LD",
      score: schemaScore,
      maxScore: 20,
      status: schemaStatus,
      evidence: ldTypes.size
        ? `Detected JSON-LD types: ${[...ldTypes].join(", ")}${hasRefProductTemplate ? " + Product/AggregateOffer reference template (#pbJsonLd)" : ""}${ldProps.size ? ` (fields: ${[...ldProps].join(", ")})` : ""}.`
        : "Zero valid application/ld+json blocks detected on page.",
      fix: "Embed Product + AggregateOffer + Organization JSON-LD with SKU, material grade, MOQ range, and compliance additionalProperty.",
    },
    {
      id: "html_specs",
      title: "Extractable HTML Engineering Spec Tables (vs PDF / Poster Image Traps)",
      score: specScore,
      maxScore: 20,
      status: specStatus,
      evidence: `${tableCount} <table> (${trCount} rows), ${unitsFound.length} engineering unit families (${unitsFound.join(", ") || "none"}), ${pdfLinks} PDF links, ${imgsMissingAlt}/${imgTags.length} images missing alt.`,
      fix: "Move tolerance, material, voltage/IP rating, and master carton dimensions out of JPG posters/PDFs into semantic HTML <table> rows.",
    },
    {
      id: "cert_proof",
      title: "Verifiable Text Certifications ('Proof as Text')",
      score: certScore,
      maxScore: 15,
      status: certStatus,
      evidence: certsFound.length
        ? `Text standards found: ${certsFound.join(", ")}${hasCertNumberOrStandard ? " + specific standard/clause identifiers" : " (no specific EN/UL/ISO clause or certificate IDs in text)"}.`
        : "No verifiable compliance standards (ISO, UL, CE, RoHS, FSC, FDA) found in selectable HTML text.",
      fix: "State exact test standards (e.g., UL 2238, EN 60529 IP67, ISO 9001:2015, FSC-C######) and testing lab names in plain HTML text.",
    },
    {
      id: "commercial_closer",
      title: "Commercial & Landed-Cost Actionability (MOQ / CBM / Incoterms / Sample)",
      score: commScore,
      maxScore: 15,
      status: commStatus,
      evidence: [
        hasMoq ? "MOQ stated" : "MOQ missing",
        hasLeadTime ? "Lead time stated" : "Lead time missing",
        hasIncoterm ? "Incoterms stated" : "Incoterms missing",
        hasCartonOrCbm ? "Carton/CBM stated" : "Carton CBM missing",
        hasSampleAction ? "Sample CTA present" : "No instant sample path",
      ].join(" · "),
      fix: "Add tiered Indicative FOB guardrails, master carton CBM/G.W., 2026 US/EU landed-cost estimator, and direct sample order link.",
    },
    {
      id: "freshness",
      title: "Specification & 2026 Tariff Freshness",
      score: freshScore,
      maxScore: 10,
      status: freshStatus,
      evidence: hasStaleDeMinimisClaim
        ? "Page still cites $800 de minimis as active (suspended indefinitely 2026-06-24)."
        : `${hasRecentYear ? "2025–2026 date signal present" : "No 2025–2026 update date visible"}${hasTimeTag || ldProps.has("dateModified") ? " + machine-readable dateModified" : ""}.`,
      fix: "Publish explicit dateModified in HTML + JSON-LD and ensure any US landed-cost notes reflect post-2026-02-20 IEEPA & 2026-06-24 de minimis rules.",
    },
  ];

  // Extract candidate fields so user can 1-click Auto-Fill Step 2 Builder without retyping
  let brandGuess = "";
  if (finalUrl) {
    try {
      const hostParts = new URL(finalUrl).hostname.replace(/^www\./, "").split(".");
      brandGuess = hostParts[0].replace(/[-_]+/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
    } catch {}
  }
  if (!brandGuess && title.includes("|")) brandGuess = title.split("|").pop().trim().slice(0, 60);
  const skuMatch = /\b(?:SKU|Model|Part\s*No\.?|Item\s*No\.?)\s*[:#-]?\s*([A-Z0-9][A-Z0-9._-]{2,28})/i.exec(text);
  const matMatch = /\b(6061(?:-T6)?\s*Aluminum|SUS\s*304|SS\s*316|1200\s*gsm[^.,;]{0,25}|PA66[^.,;]{0,20}|ABS(?:\+PC)?|Silicone)/i.exec(text);
  const tolMatch = /((?:±|\+\/-)\s*0\.\d+\s*mm(?:\s*,\s*IP[56]\dK?)?|\bIP[6]\dK?\b)/i.exec(text);
  const moqMatch = /\bMOQ\s*[:=-]?\s*(\d{1,6})\b/i.exec(text);
  const candidateSpec = {
    brand: brandGuess || "OEM Factory",
    sku: skuMatch ? skuMatch[1] : "OEM-SKU-01",
    productName: (h1 || productHint || title.split("|")[0] || "Custom Industrial Component").trim().slice(0, 110),
    pageUrl: finalUrl || "https://your-factory.com/products/oem-sku-01",
    material: matMatch ? matMatch[1].trim() : "",
    tolerance: tolMatch ? tolMatch[1].trim() : "",
    certs: certsFound.length ? certsFound.join(", ") : "",
    moq1: moqMatch ? Math.max(1, Number(moqMatch[1])) : 100,
  };

  return {
    ok: true,
    fetchStatus: "ok",
    httpStatus: status,
    finalUrl,
    overallScore,
    grade,
    summary: `Scored ${overallScore}/100 across 6 deterministic B2B AI-sourcing & buyer-conversion gates.`,
    extracted: {
      title,
      h1,
      jsonLdTypes: [...ldTypes],
      certsFound,
      unitsFound,
    },
    candidateSpec,
    checks,
    verificationPrompts: buildBuyerVerificationPrompts({ title, h1, productHint, marketHint }),
  };
}

const round2 = (n) => Math.round((Number(n) + Number.EPSILON) * 100) / 100;
const round3 = (n) => Math.round((Number(n) + Number.EPSILON) * 1000) / 1000;

export function computeGuardrailedLandedCost(raw = {}) {
  const qty = Math.max(1, Math.floor(Number(raw.qty) || 0));
  const rawTiers = Array.isArray(raw.tiers) && raw.tiers.length
    ? raw.tiers
    : [{ minQty: 100, fobLow: 4.2, fobHigh: 4.8 }];
  const tiers = rawTiers
    .map((t) => ({
      minQty: Math.max(1, Math.floor(Number(t.minQty) || 1)),
      fobLow: Math.max(0.01, Number(t.fobLow) || 0.01),
      fobHigh: Math.max(Number(t.fobLow) || 0.01, Number(t.fobHigh) || Number(t.fobLow) || 0.01),
    }))
    .sort((a, b) => a.minQty - b.minQty);

  let activeTier = tiers[0];
  let belowMoq = qty < tiers[0].minQty;
  for (const t of tiers) {
    if (qty >= t.minQty) activeTier = t;
  }

  const pcsPerCarton = Math.max(1, Math.floor(Number(raw.pcsPerCarton) || 20));
  const cartonLcm = Math.max(1, Number(raw.cartonLcm) || 50);
  const cartonWcm = Math.max(1, Number(raw.cartonWcm) || 40);
  const cartonHcm = Math.max(1, Number(raw.cartonHcm) || 35);
  const cartonGwKg = Math.max(0.1, Number(raw.cartonGwKg) || 12);

  const cartons = Math.ceil(qty / pcsPerCarton);
  const cbmPerCarton = (cartonLcm * cartonWcm * cartonHcm) / 1000000;
  const totalCbm = round3(cartons * cbmPerCarton);
  const totalGwKg = round2(cartons * cartonGwKg);
  const volumetricKg = round2(cartons * ((cartonLcm * cartonWcm * cartonHcm) / 5000));
  const chargeableKg = Math.max(totalGwKg, volumetricKg);

  const mode = ["ocean_lcl", "air_express", "ocean_fcl20"].includes(raw.mode) ? raw.mode : "ocean_lcl";
  const defaultRate = mode === "air_express" ? 5.8 : mode === "ocean_fcl20" ? 2600 : 145;
  const rateInput = Number(raw.freightRate);
  const freightRate = Number.isFinite(rateInput) && rateInput >= 0 ? rateInput : defaultRate;

  let freightTotal = 0;
  if (mode === "air_express") {
    freightTotal = round2(Math.max(45, chargeableKg * freightRate));
  } else if (mode === "ocean_fcl20") {
    const containers = Math.max(1, Math.ceil(totalCbm / 28));
    freightTotal = round2(containers * freightRate);
  } else {
    // Ocean LCL typically bills 1 CBM minimum
    freightTotal = round2(Math.max(1, totalCbm) * freightRate);
  }

  const destination = raw.destination === "EU" ? "EU" : "US";
  if (destination === "US") {
    if (raw.htsBasePct === undefined || raw.htsBasePct === null || raw.htsBasePct === "" || !Number.isFinite(Number(raw.htsBasePct))) {
      return {
        ok: false,
        error: "hts_base_rate_required",
        message: "Provide a confirmed US HTS base duty % from hts.usitc.gov (calculator never guesses classification rates).",
      };
    }
  }

  const fobUnitLow = round2(activeTier.fobLow);
  const fobUnitHigh = round2(activeTier.fobHigh);
  const fobTotalLow = round2(fobUnitLow * qty);
  const fobTotalHigh = round2(fobUnitHigh * qty);

  let dutyRatePct = 0;
  let dutyLow = 0;
  let dutyHigh = 0;
  let feesLow = 0;
  let feesHigh = 0;
  let recoverableVatLow = 0;
  let recoverableVatHigh = 0;
  let ruleSummary = "";

  if (destination === "US") {
    const htsBasePct = Math.max(0, Math.min(100, Number(raw.htsBasePct)));
    const s301Pct = Math.max(0, Math.min(100, Number(raw.s301Pct) || 0));
    const s232Pct = Math.max(0, Math.min(100, Number(raw.s232Pct) || 0));
    dutyRatePct = round2(htsBasePct + s301Pct + s232Pct);
    dutyLow = round2((fobTotalLow * dutyRatePct) / 100);
    dutyHigh = round2((fobTotalHigh * dutyRatePct) / 100);
    const isOcean = mode !== "air_express";
    const mpfLow = Math.max(MPF_RATE * fobTotalLow, MPF_MIN_PLACEHOLDER_USD);
    const mpfHigh = Math.max(MPF_RATE * fobTotalHigh, MPF_MIN_PLACEHOLDER_USD);
    const hmfLow = isOcean ? HMF_RATE * fobTotalLow : 0;
    const hmfHigh = isOcean ? HMF_RATE * fobTotalHigh : 0;
    feesLow = round2(mpfLow + hmfLow);
    feesHigh = round2(mpfHigh + hmfHigh);
    ruleSummary = `US post-IEEPA stack (as of 2026-06-24): HTS base ${htsBasePct}% + §301 ${s301Pct}% + §232 ${s232Pct}% + MPF 0.3464% ($${MPF_MIN_PLACEHOLDER_USD} formal-entry floor placeholder)${isOcean ? " + HMF 0.125%" : ""}. De minimis suspended on all modes.`;
  } else {
    const euDutyPct = Math.max(0, Math.min(100, Number(raw.euDutyPct) || 0));
    const euVatPct = Math.max(0, Math.min(30, Number(raw.euVatPct ?? 19)));
    dutyRatePct = round2(euDutyPct);
    // EU customs duty is assessed on CIF value (FOB + international freight/insurance)
    dutyLow = round2(((fobTotalLow + freightTotal) * dutyRatePct) / 100);
    dutyHigh = round2(((fobTotalHigh + freightTotal) * dutyRatePct) / 100);
    recoverableVatLow = round2(((fobTotalLow + freightTotal + dutyLow) * euVatPct) / 100);
    recoverableVatHigh = round2(((fobTotalHigh + freightTotal + dutyHigh) * euVatPct) / 100);
    ruleSummary = `EU CIF customs basis: TARIC duty ${euDutyPct}% on (FOB + freight). Reference import VAT (${euVatPct}%: $${recoverableVatLow}–$${recoverableVatHigh}) shown separately as generally recoverable for EORI/VAT-registered B2B importers.`;
  }

  const landedTotalLow = round2(fobTotalLow + freightTotal + dutyLow + feesLow);
  const landedTotalHigh = round2(fobTotalHigh + freightTotal + dutyHigh + feesHigh);
  const landedUnitLow = round2(landedTotalLow / qty);
  const landedUnitHigh = round2(landedTotalHigh / qty);
  const effectiveOverheadPctLow = round2(((landedTotalLow - fobTotalLow) / fobTotalLow) * 100);
  const effectiveOverheadPctHigh = round2(((landedTotalHigh - fobTotalHigh) / fobTotalHigh) * 100);

  return {
    ok: true,
    destination,
    mode,
    qty,
    belowMoq,
    minMoq: tiers[0].minQty,
    activeTier,
    cartons,
    totalCbm,
    totalGwKg,
    chargeableKg,
    fobUnitLow,
    fobUnitHigh,
    fobTotalLow,
    fobTotalHigh,
    freightRate,
    freightTotal,
    dutyRatePct,
    dutyLow,
    dutyHigh,
    feesLow,
    feesHigh,
    recoverableVatLow,
    recoverableVatHigh,
    landedTotalLow,
    landedTotalHigh,
    landedUnitLow,
    landedUnitHigh,
    effectiveOverheadPctLow,
    effectiveOverheadPctHigh,
    asOf: "2026-06-24",
    ruleSummary,
    nonBindingNotice:
      "Indicative estimate from supplier-entered ranges and user-confirmed tariff inputs — never a customs classification ruling. Confirm HTS/TARIC code and fiscal-year fee caps with hts.usitc.gov, EU TARIC, or a licensed customs broker.",
  };
}

function escHtml(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function generateAgentSpecPack(spec = {}) {
  const brand = String(spec.brand || "OEM Factory").trim().slice(0, 80);
  const sku = String(spec.sku || "SKU-001").trim().slice(0, 60);
  const productName = String(spec.productName || "Custom Industrial Component").trim().slice(0, 120);
  const pageUrl = String(spec.pageUrl || "https://example-exporter.com/products/" + sku.toLowerCase()).trim().slice(0, 240);
  const material = String(spec.material || "6061-T6 Aluminum").trim().slice(0, 120);
  const tolerance = String(spec.tolerance || "±0.02 mm").trim().slice(0, 80);
  const certs = String(spec.certs || "ISO 9001:2015, RoHS").trim().slice(0, 200);
  const leadTimeDays = String(spec.leadTimeDays || "15–22 business days").trim().slice(0, 80);
  const sampleUsd = Math.max(0, Number(spec.sampleUsd) || 45);
  const sampleDays = String(spec.sampleDays || "5–7 days").trim().slice(0, 40);
  const sampleUrl = String(spec.sampleUrl || "").trim().slice(0, 240);
  const rfqEmail = String(spec.rfqEmail || "sales@example-exporter.com").trim().slice(0, 120);
  const htsHint = String(spec.htsHint || "7616.99 (buyer must confirm on hts.usitc.gov)").trim().slice(0, 100);
  const updatedDate = "2026-11-30";

  const tiers = (Array.isArray(spec.tiers) && spec.tiers.length
    ? spec.tiers
    : [
        { minQty: 100, fobLow: 6.4, fobHigh: 7.2 },
        { minQty: 500, fobLow: 5.5, fobHigh: 6.1 },
        { minQty: 2000, fobLow: 4.8, fobHigh: 5.3 },
      ]
  ).map((t) => ({
    minQty: Math.max(1, Math.floor(Number(t.minQty) || 100)),
    fobLow: round2(Math.max(0.01, Number(t.fobLow) || 1)),
    fobHigh: round2(Math.max(Number(t.fobLow) || 1, Number(t.fobHigh) || 1)),
  })).sort((a, b) => a.minQty - b.minQty);

  const lowPrice = Math.min(...tiers.map((t) => t.fobLow));
  const highPrice = Math.max(...tiers.map((t) => t.fobHigh));

  const jsonLdObj = {
    "@context": "https://schema.org",
    "@type": "Product",
    name: productName,
    sku,
    mpn: sku,
    material,
    url: pageUrl,
    brand: { "@type": "Organization", name: brand },
    manufacturer: { "@type": "Organization", name: brand },
    additionalProperty: [
      { "@type": "PropertyValue", name: "Dimensional Tolerance", value: tolerance },
      { "@type": "PropertyValue", name: "Verified Standards & Certifications", value: certs },
      { "@type": "PropertyValue", name: "Production Lead Time", value: leadTimeDays },
      { "@type": "PropertyValue", name: "Master Carton Packing", value: `${spec.pcsPerCarton || 20} pcs/ctn · ${spec.cartonLcm || 50}x${spec.cartonWcm || 40}x${spec.cartonHcm || 35} cm · ${spec.cartonGwKg || 12} kg G.W.` },
      { "@type": "PropertyValue", name: "Reference HS/HTS Heading Hint (Importer Must Confirm)", value: htsHint },
    ],
    offers: {
      "@type": "AggregateOffer",
      priceCurrency: "USD",
      lowPrice: lowPrice.toFixed(2),
      highPrice: highPrice.toFixed(2),
      offerCount: String(tiers.length),
      eligibleQuantity: { "@type": "QuantitativeValue", minValue: tiers[0].minQty, unitCode: "H87" },
      availability: "https://schema.org/InStock",
    },
  };

  // Escape `</` inside JSON-LD so `</script>` injection is impossible.
  const safeJsonLd = JSON.stringify(jsonLdObj, null, 2).replace(/<\//g, "<\\/");

  const widgetConfig = {
    brand,
    sku,
    productName,
    tiers,
    pcsPerCarton: Math.max(1, Math.floor(Number(spec.pcsPerCarton) || 20)),
    cartonLcm: Math.max(1, Number(spec.cartonLcm) || 50),
    cartonWcm: Math.max(1, Number(spec.cartonWcm) || 40),
    cartonHcm: Math.max(1, Number(spec.cartonHcm) || 35),
    cartonGwKg: Math.max(0.1, Number(spec.cartonGwKg) || 12),
    htsHint,
    htsBasePct: Number.isFinite(Number(spec.htsBasePct)) ? Number(spec.htsBasePct) : 2.5,
    s301Pct: Number.isFinite(Number(spec.s301Pct)) ? Number(spec.s301Pct) : 25,
    s232Pct: Number.isFinite(Number(spec.s232Pct)) ? Number(spec.s232Pct) : 0,
    euDutyPct: Number.isFinite(Number(spec.euDutyPct)) ? Number(spec.euDutyPct) : 3.7,
    sampleUsd,
    sampleDays,
    sampleUrl,
    rfqEmail,
  };

  const embedSnippet =
`<!-- TradeTwin 3-Second Guardrailed Landed-Cost & Sample Widget -->
<div class="tradetwin-landed-widget" data-tradetwin-config="${escHtml(JSON.stringify(widgetConfig))}"></div>
<script src="https://source.agiscorecard.com/embed/tradetwin-widget.js" async></script>`;

  const htmlSpecBlock =
`<section class="b2b-verified-specs" aria-label="${escHtml(productName)} Technical Specifications">
  <h2>${escHtml(productName)} (${escHtml(sku)}) — Engineering &amp; Export Specifications</h2>
  <p>Last verified: <time datetime="${updatedDate}">${updatedDate}</time> · Manufacturer: <strong>${escHtml(brand)}</strong></p>
  <table>
    <tbody>
      <tr><th scope="row">SKU / Model</th><td>${escHtml(sku)}</td></tr>
      <tr><th scope="row">Material Grade</th><td>${escHtml(material)}</td></tr>
      <tr><th scope="row">Tolerance / Key Spec</th><td>${escHtml(tolerance)}</td></tr>
      <tr><th scope="row">Standards &amp; Certifications</th><td>${escHtml(certs)}</td></tr>
      <tr><th scope="row">MOQ &amp; Indicative FOB Range</th><td>${tiers.map((t) => `>=${t.minQty} pcs: $${t.fobLow.toFixed(2)}–$${t.fobHigh.toFixed(2)} FOB`).join(" · ")}</td></tr>
      <tr><th scope="row">Master Carton &amp; Gross Weight</th><td>${widgetConfig.pcsPerCarton} pcs/ctn · ${widgetConfig.cartonLcm}×${widgetConfig.cartonWcm}×${widgetConfig.cartonHcm} cm · ${widgetConfig.cartonGwKg} kg G.W.</td></tr>
      <tr><th scope="row">Sample Dispatch</th><td>$${sampleUsd} refundable on bulk PO · dispatches in ${escHtml(sampleDays)}</td></tr>
      <tr><th scope="row">Bulk Lead Time</th><td>${escHtml(leadTimeDays)}</td></tr>
      <tr><th scope="row">Reference HTS Heading Hint</th><td>${escHtml(htsHint)} (Non-binding; US importer of record confirms via hts.usitc.gov)</td></tr>
    </tbody>
  </table>
</section>
<script type="application/ld+json">
${safeJsonLd}
</script>`;

  const specsMarkdown =
`# ${productName} (${sku}) — Agent-Readable B2B Specification & Pricing Guardrails

> Manufacturer: ${brand}
> Canonical Product URL: ${pageUrl}
> Last Updated: ${updatedDate}

## 1. Engineering & Compliance Specifications
- **SKU / Part Number**: ${sku}
- **Material / Substrate**: ${material}
- **Tolerance / Performance Spec**: ${tolerance}
- **Certifications & Test Standards (Text-Verifiable)**: ${certs}
- **Production Lead Time**: ${leadTimeDays}

## 2. Indicative FOB Pricing Guardrails (USD, FOB China Port)
${tiers.map((t) => `- **MOQ >= ${t.minQty} units**: $${t.fobLow.toFixed(2)} – $${t.fobHigh.toFixed(2)} / unit`).join("\n")}
- **Engineering Sample**: $${sampleUsd} (${sampleDays} dispatch${sampleUrl ? `, direct sample checkout: ${sampleUrl}` : ""})
- **Exact Formal Quote**: ${rfqEmail} (send drawing/BOM + destination port for binding 24h PI)

## 3. Master Carton & Landed-Cost Logistics Inputs
- **Units per Master Carton**: ${widgetConfig.pcsPerCarton} pcs
- **Carton Dimensions**: ${widgetConfig.cartonLcm} x ${widgetConfig.cartonWcm} x ${widgetConfig.cartonHcm} cm (${round3((widgetConfig.cartonLcm * widgetConfig.cartonWcm * widgetConfig.cartonHcm) / 1000000)} CBM / carton)
- **Gross Weight**: ${widgetConfig.cartonGwKg} kg / carton
- **Reference Tariff Inputs (Buyer Must Confirm)**:
  - Reference HTS Hint: ${htsHint}
  - Indicative US HTS Base Input: ${widgetConfig.htsBasePct}% + Section 301 Input: ${widgetConfig.s301Pct}% + Section 232 Input: ${widgetConfig.s232Pct}% + MPF 0.3464% / HMF 0.125% (US $800 de minimis suspended indefinitely as of 2026-06-24; IEEPA tariffs struck down 2026-02-20).
  - Indicative EU TARIC Duty Input: ${widgetConfig.euDutyPct}% on CIF (import VAT accounted separately by EORI-registered buyer).
  - Disclaimer: Supplier HS/HTS hints are never a legal customs classification; confirm against https://hts.usitc.gov or EU TARIC.
`;

  return {
    widgetConfig,
    embedSnippet,
    htmlSpecBlock,
    specsMarkdown,
    jsonLdObj,
  };
}

function splitCsvLine(line, delimiter) {
  const out = [];
  let cur = "";
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === delimiter && !inQuotes) {
      out.push(cur.trim());
      cur = "";
    } else {
      cur += ch;
    }
  }
  out.push(cur.trim());
  return out;
}

export function parseBatchSkuCsv(rawText) {
  const text = String(rawText || "").replace(/^\uFEFF/, "").trim();
  if (!text) return [];
  const lines = text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
  if (lines.length < 2) return [];
  const delimiter = lines[0].includes("\t") && !lines[0].includes(",") ? "\t" : ",";
  const headers = splitCsvLine(lines[0], delimiter).map((h) => h.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, ""));
  const rows = [];
  for (let r = 1; r < lines.length && rows.length < 60; r++) {
    const cols = splitCsvLine(lines[r], delimiter);
    if (cols.every((c) => !c)) continue;
    const obj = {};
    headers.forEach((h, idx) => { obj[h] = cols[idx] !== undefined ? cols[idx] : ""; });
    rows.push(obj);
  }
  return rows;
}

export const FREE_BATCH_SKU_LIMIT = 3;
export const PAID_BATCH_SKU_LIMIT = 50;

export function compileBatchSpecHub(csvText, opts = {}) {
  const rows = parseBatchSkuCsv(csvText);
  if (!rows.length) {
    return { ok: false, code: "empty_csv", message: "Paste or upload a CSV with a header row and at least 1 SKU row." };
  }
  const unlocked = opts.unlocked === true;
  const compileFreeSliceOnly = opts.compileFreeSliceOnly === true;
  if (rows.length > FREE_BATCH_SKU_LIMIT && !unlocked && !compileFreeSliceOnly) {
    return {
      ok: false,
      code: "batch_unlock_required",
      rowCount: rows.length,
      freeLimit: FREE_BATCH_SKU_LIMIT,
      paidLimit: PAID_BATCH_SKU_LIMIT,
      message: `CSV contains ${rows.length} SKUs. Free self-serve compiles up to ${FREE_BATCH_SKU_LIMIT} SKUs per batch; unlock up to ${PAID_BATCH_SKU_LIMIT} SKUs with a TradeTwin 50-SKU Batch Pass ($39 one-time).`,
    };
  }

  const maxAllowed = unlocked ? PAID_BATCH_SKU_LIMIT : FREE_BATCH_SKU_LIMIT;
  const selected = rows.slice(0, maxAllowed);
  const brandDefault = String(opts.brandDefault || selected[0].brand || "OEM Factory").trim().slice(0, 80);
  const rfqEmailDefault = String(opts.rfqEmailDefault || selected[0].rfq_email || "sales@example-exporter.com").trim().slice(0, 120);
  const domainOrigin = (() => {
    try { return new URL(selected[0].page_url || "https://example-exporter.com").origin; } catch { return "https://example-exporter.com"; }
  })();

  const packs = selected.map((row, i) => {
    const sku = (row.sku || row.model || `SKU-${String(i + 1).padStart(2, "0")}`).slice(0, 60);
    const moq1 = Math.max(1, Number(row.moq_1 || row.moq || 100) || 100);
    const lo1 = Math.max(0.01, Number(row.fob_1_low || row.fob_low || 5.0) || 5.0);
    const hi1 = Math.max(lo1, Number(row.fob_1_high || row.fob_high || round2(lo1 * 1.12)) || round2(lo1 * 1.12));
    const tiers = [
      { minQty: moq1, fobLow: lo1, fobHigh: hi1 },
      { minQty: moq1 * 5, fobLow: round2(lo1 * 0.88), fobHigh: round2(hi1 * 0.88) },
      { minQty: moq1 * 20, fobLow: round2(lo1 * 0.78), fobHigh: round2(hi1 * 0.78) },
    ];
    return generateAgentSpecPack({
      brand: row.brand || brandDefault,
      sku,
      productName: row.product_name || row.name || row.title || `OEM Industrial Part ${sku}`,
      pageUrl: row.page_url || `${domainOrigin}/products/${sku.toLowerCase().replace(/[^a-z0-9-]+/g, "-")}`,
      material: row.material || "Industrial Grade",
      tolerance: row.tolerance || "Standard OEM Tolerance",
      certs: row.certs || row.certifications || "ISO 9001:2015, RoHS",
      leadTimeDays: row.lead_time || "15–20 business days",
      tiers,
      pcsPerCarton: Number(row.pcs_per_carton || 24) || 24,
      cartonLcm: Number(row.carton_l_cm || 48) || 48,
      cartonWcm: Number(row.carton_w_cm || 36) || 36,
      cartonHcm: Number(row.carton_h_cm || 32) || 32,
      cartonGwKg: Number(row.carton_gw_kg || 13) || 13,
      htsHint: row.hts_hint || "Confirm on hts.usitc.gov",
      htsBasePct: Number.isFinite(Number(row.hts_base_pct)) && row.hts_base_pct !== "" ? Number(row.hts_base_pct) : 2.5,
      s301Pct: Number.isFinite(Number(row.s301_pct)) && row.s301_pct !== "" ? Number(row.s301_pct) : 25,
      s232Pct: Number.isFinite(Number(row.s232_pct)) && row.s232_pct !== "" ? Number(row.s232_pct) : 0,
      euDutyPct: Number.isFinite(Number(row.eu_duty_pct)) && row.eu_duty_pct !== "" ? Number(row.eu_duty_pct) : 3.7,
      sampleUsd: Number(row.sample_usd || 45) || 45,
      sampleDays: row.sample_days || "5–7 days",
      rfqEmail: row.rfq_email || rfqEmailDefault,
    });
  });

  const itemListLd = {
    "@context": "https://schema.org",
    "@type": "ItemList",
    name: `${brandDefault} — Verified B2B Engineering & Landed-Cost Catalog`,
    numberOfItems: packs.length,
    itemListElement: packs.map((p, idx) => ({
      "@type": "ListItem",
      position: idx + 1,
      item: p.jsonLdObj,
    })),
  };
  const safeItemListLd = JSON.stringify(itemListLd, null, 2).replace(/<\//g, "<\\/");

  const llmsTxt =
`# ${brandDefault} — B2B OEM Specification & Landed-Cost Index

> Machine-readable factory catalog (${packs.length} verified SKUs). Every SKU below publishes dimensional/material specs, text-verifiable compliance standards, Indicative FOB MOQ guardrails, master carton CBM, and non-binding 2026 US/EU tariff calculator inputs (post-2026-02-20 IEEPA ruling; $800 de minimis suspended indefinitely 2026-06-24). Formal 24h PI contact: ${rfqEmailDefault}

${packs.map((p) => {
  const c = p.widgetConfig;
  const t0 = c.tiers[0];
  return `- [${c.productName} (${c.sku})](${p.jsonLdObj.url}): Material ${ p.jsonLdObj.material } · MOQ >=${t0.minQty} pcs ($${t0.fobLow.toFixed(2)}–$${t0.fobHigh.toFixed(2)} FOB) · Carton ${c.pcsPerCarton} pcs (${round3((c.cartonLcm * c.cartonWcm * c.cartonHcm) / 1000000)} CBM, ${c.cartonGwKg} kg G.W.) · Sample $${c.sampleUsd}`;
}).join("\n")}
`;

  const specsCatalogMd = packs.map((p) => p.specsMarkdown).join("\n---\n\n");

  const specsHubHtml =
`<!-- TradeTwin Multi-SKU Verified B2B Spec Hub (${packs.length} SKUs) -->
<div class="tradetwin-spec-hub">
${packs.map((p) => `${p.htmlSpecBlock}\n<div class="tradetwin-landed-widget" data-tradetwin-config="${escHtml(JSON.stringify(p.widgetConfig))}"></div>`).join("\n\n")}
</div>
<script type="application/ld+json">
${safeItemListLd}
</script>
<script src="https://source.agiscorecard.com/embed/tradetwin-widget.js" async></script>`;

  return {
    ok: true,
    compiledCount: packs.length,
    totalInputRows: rows.length,
    truncatedToFreeTier: rows.length > packs.length && !unlocked,
    llmsTxt,
    specsCatalogMd,
    specsHubHtml,
  };
}

export function buildAuditRemediationMarkdown(report = {}) {
  const target = report.finalUrl || "HTML Snapshot Audit";
  const lines = [
    `# TradeTwin AI — B2B Website AI-Sourcing & Conversion Audit Handoff`,
    ``,
    `- **Target Audited**: ${target}`,
    `- **Overall Readiness Score**: **${report.overallScore ?? 0}/100** (${report.grade || "Audit"})`,
    `- **Audit Date**: 2026-11-30`,
    `- **Workbench**: https://source.agiscorecard.com/tradetwin`,
    ``,
    `## 1. Six-Gate Engineering Breakdown`,
    ...(report.checks || []).map((c) => `- **[${String(c.status || "").toUpperCase()} · ${c.score}/${c.maxScore}] ${c.title}**\n  - Evidence: ${c.evidence}\n  - Developer Fix: ${c.fix}`),
    ``,
    `## 2. Live Buyer-Intent Prompts for Multi-Session (n=3–5) Verification`,
    ...(report.verificationPrompts || []).map((p, idx) => `${idx + 1}. **[${p.engine}]** \`${p.prompt}\``),
    ``,
  ];
  return lines.join("\n");
}

function csvCell(val) {
  const s = String(val ?? "").replace(/\r?\n/g, " ").trim();
  if (/[",]/.test(s)) return `"${s.replace(/"/g, '""')}"`;
  return s;
}

export function discoverProductUrls({ html = "", sitemapXml = "", origin = "", seedUrl = "", maxUrls = 3 } = {}) {
  let originUrl;
  try { originUrl = new URL(origin || seedUrl); } catch { return []; }
  const host = originUrl.hostname.toLowerCase();
  const candidates = [];
  const seen = new Set();

  const skipRe = /\.(?:jpg|jpeg|png|gif|webp|svg|ico|pdf|zip|rar|css|js|mjs|json|xml|woff2?|ttf|mp4)(?:\?|$)/i;
  const nonProductPathRe = /^\/(?:wp-admin|wp-json|wp-content|cart|checkout|my-account|account|login|register|privacy|terms|cookie|contact|about|blog|news|tag|author|feed|search)(?:\/|$)/i;
  const productHintRe = /\/(?:product|products|item|items|catalog|shop|sku|part|parts|series|model|cnc|enclosure|housing|box|packaging|connector|cable|harness|led|molding|oem|odm)s?(?:\/|-|_|\b)/i;

  const addCandidate = (rawHref, bonus = 0) => {
    if (!rawHref) return;
    let u;
    try { u = new URL(rawHref.trim(), originUrl.origin); } catch { return; }
    if (u.protocol !== "https:" || u.hostname.toLowerCase() !== host) return;
    u.hash = "";
    u.search = "";
    const norm = u.toString().replace(/\/$/, "") || u.origin + "/";
    if (seen.has(norm)) return;
    if (skipRe.test(u.pathname) || nonProductPathRe.test(u.pathname)) return;
    if (u.pathname === "/" || u.pathname === "") return;
    seen.add(norm);
    const segs = u.pathname.split("/").filter(Boolean);
    let score = bonus;
    if (productHintRe.test(u.pathname)) score += 10;
    if (segs.length >= 2) score += 4;
    if (/[a-z0-9]+-[a-z0-9]+/i.test(segs[segs.length - 1] || "")) score += 2;
    candidates.push({ url: u.toString(), score });
  };

  let locMatch;
  const locRe = /<loc>\s*([^<\s]+)\s*<\/loc>/gi;
  while ((locMatch = locRe.exec(String(sitemapXml || ""))) !== null) {
    addCandidate(locMatch[1].replace(/&amp;/g, "&"), 3);
  }

  let hrefMatch;
  const hrefRe = /<a\b[^>]*\bhref=["']([^"'#]+)["']/gi;
  while ((hrefMatch = hrefRe.exec(String(html || ""))) !== null) {
    addCandidate(hrefMatch[1].replace(/&amp;/g, "&"), 1);
  }

  candidates.sort((a, b) => b.score - a.score);
  const picked = candidates.slice(0, Math.max(1, maxUrls)).map((c) => c.url);
  if (!picked.length && seedUrl) {
    try {
      const su = new URL(seedUrl);
      if (su.protocol === "https:" && su.hostname.toLowerCase() === host) picked.push(su.toString());
    } catch {}
  }
  return picked.slice(0, Math.max(1, maxUrls));
}

function findFirstProductLd(node) {
  if (!node || typeof node !== "object") return null;
  if (Array.isArray(node)) {
    for (const item of node) {
      const hit = findFirstProductLd(item);
      if (hit) return hit;
    }
    return null;
  }
  const t = node["@type"];
  if (t === "Product" || t === "IndividualProduct" || (Array.isArray(t) && t.includes("Product"))) return node;
  for (const v of Object.values(node)) {
    if (v && typeof v === "object") {
      const hit = findFirstProductLd(v);
      if (hit) return hit;
    }
  }
  return null;
}

export function pagesToBatchCsv(pages = []) {
  const header = "brand,sku,product_name,page_url,material,tolerance,certs,moq_1,fob_1_low,fob_1_high,pcs_per_carton,carton_l_cm,carton_w_cm,carton_h_cm,carton_gw_kg,hts_hint,hts_base_pct,s301_pct,s232_pct,eu_duty_pct,sample_usd,rfq_email";
  const lines = [header];
  pages.forEach((p, idx) => {
    const html = String(p.html || "");
    const url = String(p.url || "");
    const audit = analyzeExporterPage({ html, finalUrl: url, robotsFetched: false });
    const cs = audit.candidateSpec || {};

    let prodLd = null;
    const ldRe = /<script\b[^>]*type=["']application\/ld\+json["'][^>]*>([\s\S]*?)<\/script>/gi;
    let m;
    while ((m = ldRe.exec(html)) !== null) {
      try {
        prodLd = findFirstProductLd(JSON.parse(m[1].trim()));
        if (prodLd) break;
      } catch {}
    }

    const brand = (prodLd && prodLd.brand && (prodLd.brand.name || (typeof prodLd.brand === "string" ? prodLd.brand : ""))) || cs.brand || "OEM Factory";
    const rawSku = (prodLd && (prodLd.sku || prodLd.mpn)) || (cs.sku && cs.sku !== "OEM-SKU-01" ? cs.sku : `AUTO-SKU-${String(idx + 1).padStart(2, "0")}`);
    const name = (prodLd && prodLd.name) || cs.productName || `OEM Product ${idx + 1}`;
    const material = (prodLd && prodLd.material) || cs.material || "OEM Industrial Grade";
    const tolerance = cs.tolerance || "Standard OEM Spec";
    const certs = cs.certs || "ISO 9001:2015";
    const moq1 = cs.moq1 || 100;

    let fobLow = 5.0;
    let fobHigh = 5.8;
    const offers = prodLd && prodLd.offers ? (Array.isArray(prodLd.offers) ? prodLd.offers[0] : prodLd.offers) : null;
    if (offers) {
      const lp = Number(offers.lowPrice || offers.price);
      const hp = Number(offers.highPrice || offers.price);
      if (Number.isFinite(lp) && lp > 0) {
        fobLow = round2(lp);
        fobHigh = Number.isFinite(hp) && hp >= fobLow ? round2(hp) : round2(fobLow * 1.12);
      }
    } else {
      const priceMatch = /\$\s*(\d{1,4}(?:\.\d{1,2})?)\s*(?:–|-|to|~)\s*\$?\s*(\d{1,4}(?:\.\d{1,2})?)/.exec(html);
      if (priceMatch) {
        const a = Number(priceMatch[1]), b = Number(priceMatch[2]);
        if (a > 0 && b >= a) { fobLow = round2(a); fobHigh = round2(b); }
      }
    }

    let domainHost = "example-exporter.com";
    try { domainHost = new URL(url).hostname.replace(/^www\./, ""); } catch {}
    const emailMatch = /([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})/.exec(html);
    const rfqEmail = emailMatch ? emailMatch[1].slice(0, 100) : `sales@${domainHost}`;

    const row = [
      brand, rawSku, name, url, material, tolerance, certs,
      moq1, fobLow, fobHigh, 24, 48, 36, 32, 13.5,
      "Confirm on hts.usitc.gov", 2.5, 25, 0, 3.7, 45, rfqEmail,
    ].map(csvCell).join(",");
    lines.push(row);
  });
  return lines.join("\n");
}

export const NON_BINDING_HTS_DISCLAIMER =
  "Non-binding B2B catalog metadata only — never a customs classification ruling or legal/tax advice. Under 19 U.S.C. § 1484 (Reasonable Care), legal tariff classification and duty rates belong exclusively to the US importer of record; confirm 8/10-digit HTSUS codes, Section 301/232 additions, and AD/CVD scope on https://hts.usitc.gov/ or via CBP CROSS rulings before entry (the US $800 de minimis exemption was suspended indefinitely across all modes on 2026-06-24, and IEEPA tariffs were struck down on 2026-02-20).";

const FORBIDDEN_TRACKER_PATTERNS = [
  /utm_/i,
  /[?&](?:tag|ref|aff|aff_id|affiliate|fbclid|gclid|msclkid)=/i,
  /amzn\.to/i,
  /amazon\.[a-z.]+/i,
  /\/dp(?:\/|$|\?)/i,
];

const HTS_8_OR_10_DOTTED_RE = /\b(\d{4}\.\d{2})\.(?:\d{4}|\d{2}\.\d{2}|\d{2})\b/g;
const HTS_10_PLAIN_RE = /\b(\d{4})(\d{2})\d{4}\b/g;
const CONTROL_CHAR_RE = /[\u0000-\u001f\u007f]/;

function sanitizeNonBindingHtsText(str) {
  return String(str || "")
    .replace(HTS_8_OR_10_DOTTED_RE, "$1")
    .replace(HTS_10_PLAIN_RE, "$1.$2");
}

function parseStrictFiniteNumber(val) {
  if (val === undefined || val === null || val === "" || typeof val === "boolean" || typeof val === "object") {
    return NaN;
  }
  const str = typeof val === "string" ? val.trim() : String(val);
  if (!str) return NaN;
  const n = Number(str);
  return Number.isFinite(n) ? n : NaN;
}

function invalidB2bPack(error, extra = {}) {
  return {
    ok: false,
    code: "invalid_input",
    error,
    free_tier_limit: FREE_BATCH_SKU_LIMIT,
    paid_batch_limit: PAID_BATCH_SKU_LIMIT,
    hts_disclaimer: NON_BINDING_HTS_DISCLAIMER,
    ...extra,
  };
}

export function compileB2bLlmsPack(raw = {}, opts = {}) {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return invalidB2bPack("Input must be a JSON object containing 'brand', 'domain', and 'skus'.");
  }

  if (typeof raw.brand !== "string" || CONTROL_CHAR_RE.test(raw.brand)) {
    return invalidB2bPack("'brand' is required and must be a single-line string (1–80 chars).");
  }
  const rawBrand = raw.brand.replace(/\s+/g, " ").trim();
  if (rawBrand.length < 1 || rawBrand.length > 80) {
    return invalidB2bPack("'brand' must be between 1 and 80 characters.");
  }
  if (FORBIDDEN_TRACKER_PATTERNS.some((re) => re.test(rawBrand))) {
    return invalidB2bPack("'brand' must not contain affiliate, marketplace '/dp/', or UTM tracking parameters.");
  }
  const brand = sanitizeNonBindingHtsText(rawBrand).trim();
  if (!brand) {
    return invalidB2bPack("'brand' is invalid after sanitization.");
  }

  if (typeof raw.domain !== "string" || CONTROL_CHAR_RE.test(raw.domain)) {
    return invalidB2bPack("'domain' is required and must be a public https:// domain string.");
  }
  const trimmedDomain = raw.domain.trim();
  if (
    !trimmedDomain ||
    trimmedDomain.split(/[?#]/)[0].includes("\\") ||
    /amzn\.to/i.test(trimmedDomain) ||
    /amazon\.[a-z.]+/i.test(trimmedDomain) ||
    /\/dp(?:\/|$|\?)/i.test(trimmedDomain)
  ) {
    return invalidB2bPack("'domain' must be an independent public B2B domain (marketplace/affiliate domains are rejected).");
  }
  const selfHost = opts.selfHost || "source.agiscorecard.com";
  const domainCheck = validateScanTarget(trimmedDomain, selfHost);
  if (!domainCheck.ok) {
    return invalidB2bPack(`Invalid 'domain': ${domainCheck.message}`, { reason_code: domainCheck.code });
  }
  const domainOrigin = domainCheck.origin;
  if (FORBIDDEN_TRACKER_PATTERNS.some((re) => re.test(domainOrigin))) {
    return invalidB2bPack("'domain' must be an independent public B2B domain (marketplace/affiliate domains are rejected).");
  }

  let rfqEmail = null;
  if (raw.rfq_email !== undefined && raw.rfq_email !== null && raw.rfq_email !== "") {
    if (typeof raw.rfq_email !== "string" || CONTROL_CHAR_RE.test(raw.rfq_email)) {
      return invalidB2bPack("'rfq_email' must be a valid single-line email string.");
    }
    const cleanEmail = raw.rfq_email.trim();
    if (
      cleanEmail.length > 120 ||
      /[<>\[\]()\s?&#]/.test(cleanEmail) ||
      !/^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,24}$/.test(cleanEmail) ||
      FORBIDDEN_TRACKER_PATTERNS.some((re) => re.test(cleanEmail))
    ) {
      return invalidB2bPack("'rfq_email' must be a valid single-line corporate email address.");
    }
    rfqEmail = cleanEmail;
  }

  if (!Array.isArray(raw.skus) || raw.skus.length === 0) {
    return invalidB2bPack(
      "Provide 1–3 SKU objects in 'skus' (or 4–50 SKUs for a deterministic 3-SKU preview + Batch Pass upgrade instructions)."
    );
  }
  if (raw.skus.length > PAID_BATCH_SKU_LIMIT) {
    return {
      ok: false,
      code: "max_batch_exceeded",
      error: `Maximum ${PAID_BATCH_SKU_LIMIT} SKUs per batch (received ${raw.skus.length} SKUs). Split larger catalogs into ${PAID_BATCH_SKU_LIMIT}-SKU batches.`,
      submitted_sku_count: raw.skus.length,
      free_tier_limit: FREE_BATCH_SKU_LIMIT,
      paid_batch_limit: PAID_BATCH_SKU_LIMIT,
      hts_disclaimer: NON_BINDING_HTS_DISCLAIMER,
    };
  }

  const normalizedSkus = [];
  for (let idx = 0; idx < raw.skus.length; idx++) {
    const item = raw.skus[idx];
    if (!item || typeof item !== "object" || Array.isArray(item)) {
      return invalidB2bPack(`skus[${idx}] must be a JSON object.`);
    }

    const rawSkuVal = item.sku !== undefined ? item.sku : item.model;
    if (typeof rawSkuVal !== "string" || CONTROL_CHAR_RE.test(rawSkuVal)) {
      return invalidB2bPack(`skus[${idx}].sku is required and must be a string (1–60 chars).`);
    }
    const trimmedSku = rawSkuVal.replace(/\s+/g, " ").trim();
    if (trimmedSku.length < 1 || trimmedSku.length > 60) {
      return invalidB2bPack(`skus[${idx}].sku must be between 1 and 60 characters.`);
    }
    if (FORBIDDEN_TRACKER_PATTERNS.some((re) => re.test(trimmedSku))) {
      return invalidB2bPack(`skus[${idx}].sku contains forbidden tracking or affiliate tokens.`);
    }
    const sku = sanitizeNonBindingHtsText(trimmedSku).trim();

    const rawNameVal = item.name !== undefined ? item.name : item.product_name !== undefined ? item.product_name : item.productName;
    if (typeof rawNameVal !== "string" || CONTROL_CHAR_RE.test(rawNameVal)) {
      return invalidB2bPack(`skus[${idx}].name is required and must be a string (1–160 chars).`);
    }
    const trimmedName = rawNameVal.replace(/\s+/g, " ").trim();
    if (trimmedName.length < 1 || trimmedName.length > 160) {
      return invalidB2bPack(`skus[${idx}].name must be between 1 and 160 characters.`);
    }
    if (FORBIDDEN_TRACKER_PATTERNS.some((re) => re.test(trimmedName))) {
      return invalidB2bPack(`skus[${idx}].name contains forbidden tracking or affiliate tokens.`);
    }
    const name = sanitizeNonBindingHtsText(trimmedName).trim();

    const rawFobLow = item.fob_low_usd !== undefined ? item.fob_low_usd : item.fob_low !== undefined ? item.fob_low : item.fobLow;
    const parsedFobLow = parseStrictFiniteNumber(rawFobLow);
    const fobLow = Number.isFinite(parsedFobLow) ? round2(parsedFobLow) : NaN;
    if (!Number.isFinite(fobLow) || fobLow <= 0 || parsedFobLow > 1e7) {
      return invalidB2bPack(`skus[${idx}].fob_low_usd is required and must be a finite positive USD number.`);
    }

    const rawFobHigh = item.fob_high_usd !== undefined ? item.fob_high_usd : item.fob_high !== undefined ? item.fob_high : item.fobHigh;
    let fobHigh = fobLow;
    if (rawFobHigh !== undefined && rawFobHigh !== null && rawFobHigh !== "") {
      const parsedFobHigh = parseStrictFiniteNumber(rawFobHigh);
      const roundedHigh = Number.isFinite(parsedFobHigh) ? round2(parsedFobHigh) : NaN;
      if (!Number.isFinite(roundedHigh) || parsedFobHigh < parsedFobLow || roundedHigh < fobLow || parsedFobHigh > 1e7) {
        return invalidB2bPack(`skus[${idx}].fob_high_usd must be a finite number >= fob_low_usd.`);
      }
      fobHigh = roundedHigh;
    }

    const rawMoq = item.moq !== undefined ? item.moq : item.moq_1;
    let moq = null;
    if (rawMoq !== undefined && rawMoq !== null && rawMoq !== "") {
      const parsedMoq = parseStrictFiniteNumber(rawMoq);
      if (!Number.isFinite(parsedMoq) || parsedMoq < 1 || parsedMoq > 1e8) {
        return invalidB2bPack(`skus[${idx}].moq must be a finite number >= 1.`);
      }
      moq = Math.floor(parsedMoq);
    }

    const hasNumericLeadKey = item.lead_days !== undefined || item.lead_time_days !== undefined;
    const rawLead = item.lead_days !== undefined ? item.lead_days : item.lead_time_days !== undefined ? item.lead_time_days : item.lead_time;
    let leadTimeText = null;
    if (rawLead !== undefined && rawLead !== null && rawLead !== "") {
      if (hasNumericLeadKey || typeof rawLead === "number" || (typeof rawLead === "string" && /^\s*-?\d+(?:\.\d+)?\s*$/.test(rawLead))) {
        const parsedLead = parseStrictFiniteNumber(rawLead);
        if (!Number.isFinite(parsedLead) || parsedLead < 1 || parsedLead > 730) {
          return invalidB2bPack(`skus[${idx}].lead_days must be between 1 and 730 days.`);
        }
        leadTimeText = `${round2(parsedLead)} days`;
      } else if (typeof rawLead === "string") {
        if (CONTROL_CHAR_RE.test(rawLead)) {
          return invalidB2bPack(`skus[${idx}].lead_time contains invalid control characters.`);
        }
        const cleanLead = sanitizeNonBindingHtsText(rawLead.replace(/\s+/g, " ").trim());
        if (
          !cleanLead ||
          cleanLead.length > 60 ||
          !/[1-9]/.test(cleanLead) ||
          /^(?:nan|[-+]?infinity|true|false|null|undefined)$/i.test(cleanLead) ||
          FORBIDDEN_TRACKER_PATTERNS.some((re) => re.test(cleanLead))
        ) {
          return invalidB2bPack(`skus[${idx}].lead_time must be a valid lead-time string (<= 60 chars) without tracking parameters.`);
        }
        leadTimeText = cleanLead;
      } else {
        return invalidB2bPack(`skus[${idx}].lead_days must be between 1 and 730 days.`);
      }
    }

    let htsBaseRatePct = null;
    if (item.hts_base_rate_pct !== undefined && item.hts_base_rate_pct !== null && item.hts_base_rate_pct !== "") {
      const parsedRate = parseStrictFiniteNumber(item.hts_base_rate_pct);
      if (!Number.isFinite(parsedRate) || parsedRate < 0 || parsedRate > 100) {
        return invalidB2bPack(`skus[${idx}].hts_base_rate_pct must be between 0 and 100 when supplied.`);
      }
      htsBaseRatePct = round2(parsedRate);
    }

    const rawHtsHint = item.hts_hint !== undefined ? item.hts_hint : item.htsHint;
    let htsHintDisplay =
      "Not supplied — confirm 8/10-digit HTSUS classification on https://hts.usitc.gov/ (never guessed by this server)";
    if (rawHtsHint !== undefined && rawHtsHint !== null && rawHtsHint !== "") {
      if (typeof rawHtsHint !== "string" || CONTROL_CHAR_RE.test(rawHtsHint)) {
        return invalidB2bPack(`skus[${idx}].hts_hint must be a string (<= 100 chars) when supplied.`);
      }
      const trimmedHint = rawHtsHint.replace(/\s+/g, " ").trim();
      if (trimmedHint.length > 100 || FORBIDDEN_TRACKER_PATTERNS.some((re) => re.test(trimmedHint))) {
        return invalidB2bPack(`skus[${idx}].hts_hint must be <= 100 characters without tracking parameters.`);
      }
      const cleanHint = sanitizeNonBindingHtsText(trimmedHint)
        .replace(/\b(?!non-)binding\b/gi, "candidate")
        .trim();
      if (cleanHint) {
        htsHintDisplay = `${cleanHint} (non-binding HS heading hint; US importer of record classifies under 19 U.S.C. § 1484 on https://hts.usitc.gov/)`;
      }
    }

    const rawPageUrl = item.page_url !== undefined ? item.page_url : item.pageUrl;
    let pageUrl;
    if (rawPageUrl === undefined || rawPageUrl === null || rawPageUrl === "") {
      let slug = sku.toLowerCase().replace(/[^a-z0-9-]+/g, "-").replace(/^-+|-+$/g, "") || `item-${idx + 1}`;
      if (slug === "dp") slug = "sku-dp";
      pageUrl = `${domainOrigin}/products/${slug}`;
    } else {
      if (typeof rawPageUrl !== "string" || CONTROL_CHAR_RE.test(rawPageUrl)) {
        return invalidB2bPack(`skus[${idx}].page_url must be a public https:// URL string.`);
      }
      const trimmedPageUrl = rawPageUrl.trim();
      if (
        !trimmedPageUrl ||
        trimmedPageUrl.split(/[?#]/)[0].includes("\\") ||
        /amzn\.to/i.test(trimmedPageUrl) ||
        /amazon\.[a-z.]+/i.test(trimmedPageUrl) ||
        /\/dp(?:\/|$|\?)/i.test(trimmedPageUrl)
      ) {
        return invalidB2bPack(`skus[${idx}].page_url must be an independent public B2B URL (affiliate/marketplace URLs rejected).`);
      }
      const pCheck = validateScanTarget(trimmedPageUrl, selfHost);
      if (!pCheck.ok) {
        return invalidB2bPack(`Invalid skus[${idx}].page_url: ${pCheck.message}`, { reason_code: pCheck.code });
      }
      const u = new URL(pCheck.url);
      const keysToStrip = [];
      for (const [qk, qv] of u.searchParams) {
        if (/^(?:utm_|tag$|ref$|aff$|aff_id$|affiliate$|fbclid$|gclid$|msclkid$)/i.test(qk) || /utm_/i.test(qk) || /utm_/i.test(qv)) {
          keysToStrip.push(qk);
        }
      }
      for (const qk of keysToStrip) u.searchParams.delete(qk);
      u.hash = "";
      pageUrl = u.toString();
      if (FORBIDDEN_TRACKER_PATTERNS.some((re) => re.test(pageUrl))) {
        return invalidB2bPack(`skus[${idx}].page_url contains forbidden tracking tokens.`);
      }
    }

    const specPairs = [];
    const seenSpecKeys = new Set();
    if (item.specs !== undefined && item.specs !== null) {
      if (typeof item.specs !== "object" || Array.isArray(item.specs)) {
        return invalidB2bPack(`skus[${idx}].specs must be a plain key-value object when supplied.`);
      }
      const entries = Object.entries(item.specs);
      for (let sIdx = 0; sIdx < entries.length && specPairs.length < 12; sIdx++) {
        const [rawK, rawV] = entries[sIdx];
        if (rawV === undefined || rawV === null || rawV === "") continue;
        if (typeof rawV !== "string" && typeof rawV !== "number" && typeof rawV !== "boolean") {
          return invalidB2bPack(`skus[${idx}].specs.${rawK} must be a string, number, or boolean.`);
        }
        if (typeof rawV === "number" && !Number.isFinite(rawV)) {
          return invalidB2bPack(`skus[${idx}].specs.${rawK} must be a finite number.`);
        }
        if (CONTROL_CHAR_RE.test(rawK) || CONTROL_CHAR_RE.test(String(rawV))) {
          return invalidB2bPack(`skus[${idx}].specs.${rawK} contains invalid control characters.`);
        }
        const cleanK = sanitizeNonBindingHtsText(rawK.replace(/\s+/g, " ").trim());
        const cleanV = sanitizeNonBindingHtsText(String(rawV).replace(/\s+/g, " ").trim());
        if (!cleanK || cleanK.length > 60 || !cleanV || cleanV.length > 160) {
          return invalidB2bPack(`skus[${idx}].specs.${rawK} exceeds key (60) or value (160) character limits.`);
        }
        if (FORBIDDEN_TRACKER_PATTERNS.some((re) => re.test(cleanK) || re.test(cleanV))) {
          return invalidB2bPack(`skus[${idx}].specs.${rawK} contains forbidden tracking tokens.`);
        }
        seenSpecKeys.add(cleanK.toLowerCase());
        specPairs.push([cleanK, cleanV]);
      }
    }

    for (const [optField, optLabel] of [
      ["material", "Material"],
      ["tolerance", "Tolerance"],
      ["certs", "Certifications"],
    ]) {
      const optVal = item[optField];
      if (optVal !== undefined && optVal !== null && optVal !== "" && !seenSpecKeys.has(optLabel.toLowerCase()) && specPairs.length < 12) {
        if (typeof optVal !== "string" || CONTROL_CHAR_RE.test(optVal)) {
          return invalidB2bPack(`skus[${idx}].${optField} must be a string when supplied.`);
        }
        const cleanOpt = sanitizeNonBindingHtsText(optVal.replace(/\s+/g, " ").trim());
        if (cleanOpt.length > 160 || FORBIDDEN_TRACKER_PATTERNS.some((re) => re.test(cleanOpt))) {
          return invalidB2bPack(`skus[${idx}].${optField} must be <= 160 chars without tracking tokens.`);
        }
        if (cleanOpt) {
          seenSpecKeys.add(optLabel.toLowerCase());
          specPairs.push([optLabel, cleanOpt]);
        }
      }
    }

    normalizedSkus.push({
      sku,
      name,
      pageUrl,
      fobLow,
      fobHigh,
      moq,
      leadTimeText,
      htsBaseRatePct,
      htsHintDisplay,
      specPairs,
    });
  }

  function compileSlice(slice) {
    const itemListLd = {
      "@context": "https://schema.org",
      "@type": "ItemList",
      name: `${brand} — B2B OEM Specification & Guardrailed FOB Catalog`,
      url: domainOrigin,
      numberOfItems: slice.length,
      itemListElement: slice.map((s, idx) => ({
        "@type": "ListItem",
        position: idx + 1,
        item: {
          "@type": "Product",
          name: s.name,
          sku: s.sku,
          mpn: s.sku,
          url: s.pageUrl,
          brand: { "@type": "Organization", name: brand },
          offers: {
            "@type": "AggregateOffer",
            priceCurrency: "USD",
            lowPrice: s.fobLow.toFixed(2),
            highPrice: s.fobHigh.toFixed(2),
            offerCount: 1,
            ...(s.moq !== null
              ? { eligibleQuantity: { "@type": "QuantitativeValue", minValue: s.moq, unitCode: "H87" } }
              : {}),
          },
          additionalProperty: [
            ...(s.moq !== null ? [{ "@type": "PropertyValue", name: "MOQ (pcs)", value: String(s.moq) }] : []),
            ...(s.leadTimeText ? [{ "@type": "PropertyValue", name: "Production Lead Time", value: s.leadTimeText }] : []),
            ...s.specPairs.map(([k, v]) => ({ "@type": "PropertyValue", name: k, value: v })),
            ...(s.htsBaseRatePct !== null
              ? [
                  {
                    "@type": "PropertyValue",
                    name: "Caller-Supplied US MFN Base Duty Input (%)",
                    value: `${s.htsBaseRatePct}% (importer confirms on https://hts.usitc.gov/)`,
                  },
                ]
              : []),
            { "@type": "PropertyValue", name: "Candidate HS Heading Status", value: s.htsHintDisplay },
          ],
        },
      })),
    };

    const safeJsonLd = JSON.stringify(itemListLd, null, 2)
      .replace(/<\//g, "<\\/")
      .replace(/<!--/g, "\\u003c!--")
      .replace(/-->/g, "--\\u003e");
    const jsonLdScript = `<script type="application/ld+json">\n${safeJsonLd}\n</script>`;

    const contactText = rfqEmail ? `Formal 24h PI contact: ${rfqEmail}` : `Contact via ${domainOrigin}`;
    const safeBrandMd = brand.replace(/<\//g, "<\\/");
    const skuLines = slice.map((s) => {
      const safeLabel = `${s.name} (${s.sku})`.replace(/\[/g, "(").replace(/\]/g, ")").replace(/<\//g, "<\\/");
      const fobRange =
        s.fobLow === s.fobHigh
          ? `$${s.fobLow.toFixed(2)} USD FOB`
          : `$${s.fobLow.toFixed(2)}–$${s.fobHigh.toFixed(2)} USD FOB`;
      const parts = [fobRange];
      if (s.moq !== null) parts.push(`MOQ >=${s.moq} pcs`);
      if (s.leadTimeText) parts.push(`Lead time ${s.leadTimeText}`);
      for (const [k, v] of s.specPairs) {
        parts.push(`${k}: ${v.replace(/<\//g, "<\\/")}`);
      }
      if (s.htsBaseRatePct !== null) {
        parts.push(`Caller-supplied US MFN base rate input: ${s.htsBaseRatePct}%`);
      }
      parts.push(`HTS status: ${s.htsHintDisplay}`);
      return `- [${safeLabel}](${s.pageUrl}): ${parts.join(" · ")}`;
    });

    const llmsTxt = [
      `# ${safeBrandMd} — B2B OEM Specification & Guardrailed FOB Index`,
      ``,
      `> Machine-readable B2B exporter catalog (${slice.length} compiled SKU${slice.length === 1 ? "" : "s"}) at ${domainOrigin}. Publishes caller-supplied engineering specifications and Indicative FOB guardrails without fabricating missing duty rates or specs. ${contactText}.`,
      `> ${NON_BINDING_HTS_DISCLAIMER}`,
      ``,
      ...skuLines,
      ``,
    ].join("\n");

    const specsCatalogMd = slice
      .map((s) => {
        const fobRange =
          s.fobLow === s.fobHigh
            ? `$${s.fobLow.toFixed(2)} USD`
            : `$${s.fobLow.toFixed(2)}–$${s.fobHigh.toFixed(2)} USD`;
        const rows = [
          `## ${s.name.replace(/<\//g, "<\\/")} (SKU: \`${s.sku.replace(/`/g, "")}\`)`,
          `- **Canonical Product URL**: ${s.pageUrl}`,
          `- **Indicative FOB Guardrail**: ${fobRange}`,
          ...(s.moq !== null ? [`- **Minimum Order Quantity (MOQ)**: ${s.moq} pcs`] : []),
          ...(s.leadTimeText ? [`- **Production Lead Time**: ${s.leadTimeText}`] : []),
          ...s.specPairs.map(([k, v]) => `- **${k}**: ${v.replace(/<\//g, "<\\/")}`),
          `- **US HTS Base Duty Input**: ${
            s.htsBaseRatePct !== null
              ? `${s.htsBaseRatePct}% (caller-supplied; importer confirms on https://hts.usitc.gov/)`
              : "Not supplied — confirm on https://hts.usitc.gov/ (never guessed by this server)"
          }`,
          `- **Candidate HS Heading Status**: ${s.htsHintDisplay}`,
        ];
        return rows.join("\n");
      })
      .join("\n\n---\n\n");

    return {
      llms_txt: llmsTxt,
      item_list_json_ld: itemListLd,
      json_ld_script: jsonLdScript,
      specs_catalog_md: specsCatalogMd,
    };
  }

  if (normalizedSkus.length <= FREE_BATCH_SKU_LIMIT) {
    return {
      ok: true,
      tier: "free",
      brand,
      domain: domainOrigin,
      ...(rfqEmail ? { rfq_email: rfqEmail } : {}),
      compiled_count: normalizedSkus.length,
      free_tier_limit: FREE_BATCH_SKU_LIMIT,
      paid_batch_limit: PAID_BATCH_SKU_LIMIT,
      ...compileSlice(normalizedSkus),
      hts_disclaimer: NON_BINDING_HTS_DISCLAIMER,
    };
  }

  const previewBundle = compileSlice(normalizedSkus.slice(0, FREE_BATCH_SKU_LIMIT));
  return {
    ok: false,
    code: "batch_unlock_required",
    error: `Free MCP tier compiles 1–3 SKUs per call (received ${normalizedSkus.length} SKUs). Deterministic 3-SKU preview attached; unlock 4–50 SKUs per batch at https://source.agiscorecard.com/tradetwin#batch with the one-time 39 USDT (BEP-20, BNB Smart Chain) 50-SKU Batch Pass.`,
    brand,
    domain: domainOrigin,
    ...(rfqEmail ? { rfq_email: rfqEmail } : {}),
    submitted_sku_count: normalizedSkus.length,
    free_tier_limit: FREE_BATCH_SKU_LIMIT,
    paid_batch_limit: PAID_BATCH_SKU_LIMIT,
    preview: {
      compiled_count: FREE_BATCH_SKU_LIMIT,
      truncated_count: normalizedSkus.length - FREE_BATCH_SKU_LIMIT,
      ...previewBundle,
    },
    upgrade: {
      pass_name: "TradeTwin 50-SKU Batch Compiler Pass",
      price: "39 USDT",
      payment_rail: "BNB Smart Chain (BEP-20 USDT, Chain ID 56, one-time, $0 recurring)",
      max_skus_per_batch: PAID_BATCH_SKU_LIMIT,
      checkout_url: "https://source.agiscorecard.com/tradetwin#batch",
      instructions: [
        "Open https://source.agiscorecard.com/tradetwin#batch in a browser.",
        "Click 'Unlock 50-SKU Pass (39 USDT Instant)' to generate an exact BEP-20 USDT quote on BNB Smart Chain (Chain ID 56).",
        "Transfer the quoted 39 USDT amount and paste the BSC transaction hash to receive your 50-SKU Batch Pass token and printable Commercial Receipt immediately.",
        "Compile up to 50 SKUs per batch via the Step 3 Batch Compiler or website multi-SKU auto-extractor.",
      ],
    },
    hts_disclaimer: NON_BINDING_HTS_DISCLAIMER,
  };
}

export const FREE_SITEMAP_AUDIT_LIMIT = 3;

export function summarizeSitemapAudit({
  origin = "",
  discoveredTotal = 0,
  pages = [],
  robotsTxt = "",
  robotsFetched = false,
  targetMarket = "US",
  freeLimit = FREE_SITEMAP_AUDIT_LIMIT,
} = {}) {
  const list = Array.isArray(pages) ? pages.slice(0, Math.max(1, Math.min(10, Number(freeLimit) || FREE_SITEMAP_AUDIT_LIMIT))) : [];
  if (!list.length) {
    return {
      ok: false,
      code: "no_pages_audited",
      error: "No crawlable HTTPS product pages could be audited on that domain.",
    };
  }

  const gapMap = new Map();
  const audited = list.map((p) => {
    const rep = analyzeExporterPage({
      html: String(p.html || ""),
      robotsTxt,
      robotsFetched,
      finalUrl: String(p.url || origin),
      status: Number(p.status || 200),
      wafBlocked: Boolean(p.wafBlocked),
      targetMarket,
    });
    const weakChecks = (rep.checks || []).filter((c) => c.status !== "pass");
    for (const c of weakChecks) {
      const key = String(c.id || c.title || "gap");
      const prev = gapMap.get(key) || { id: c.id, title: c.title, affected_pages: 0, fix: c.fix || "" };
      prev.affected_pages += 1;
      gapMap.set(key, prev);
    }
    const topFix = weakChecks.length ? weakChecks[0].fix || weakChecks[0].title : "All 6 AI-sourcing gates passed.";
    return {
      url: String(p.url || ""),
      score: Number(rep.overallScore || 0),
      grade: rep.grade,
      status: Number(p.status || 200),
      waf_blocked: Boolean(p.wafBlocked),
      checks_failed: weakChecks.length,
      top_fix: topFix,
    };
  });

  const scores = audited.map((a) => a.score);
  const avgScore = Math.round(scores.reduce((s, n) => s + n, 0) / scores.length);
  const minScore = Math.min(...scores);
  const maxScore = Math.max(...scores);
  const grade = avgScore >= 85 ? "A" : avgScore >= 70 ? "B" : avgScore >= 55 ? "C" : "D";
  const lowest = audited.reduce((best, cur) => (cur.score < best.score ? cur : best), audited[0]);
  const siteWideTopGaps = [...gapMap.values()]
    .sort((a, b) => b.affected_pages - a.affected_pages || a.id.localeCompare(b.id))
    .slice(0, 3);

  const totalDiscovered = Math.max(Number(discoveredTotal) || 0, audited.length);
  const truncatedCount = Math.max(0, totalDiscovered - audited.length);

  return {
    ok: true,
    origin: String(origin || ""),
    target_market: targetMarket,
    pages_audited: audited.length,
    discovered_total: totalDiscovered,
    free_audit_limit: freeLimit,
    truncated_count: truncatedCount,
    avg_score: avgScore,
    min_score: minScore,
    max_score: maxScore,
    grade,
    lowest_scoring_page: {
      url: lowest.url,
      score: lowest.score,
      grade: lowest.grade,
      top_fix: lowest.top_fix,
    },
    site_wide_top_gaps: siteWideTopGaps,
    pages: audited,
    ...(truncatedCount > 0
      ? {
          upgrade: {
            pass_name: "TradeTwin 50-SKU Batch Compiler Pass",
            price: "39 USDT",
            payment_rail: "BNB Smart Chain (BEP-20 USDT, Chain ID 56, one-time, $0 recurring)",
            checkout_url: "https://source.agiscorecard.com/tradetwin#batch",
            note: `Free site-wide preview audited ${audited.length} of ${totalDiscovered} discovered URLs. Unlock up to 50 SKUs per batch (multi-SKU /llms.txt + ItemList JSON-LD + Commercial Receipt) at https://source.agiscorecard.com/tradetwin#batch.`,
          },
        }
      : {}),
    hts_disclaimer: NON_BINDING_HTS_DISCLAIMER,
  };
}



