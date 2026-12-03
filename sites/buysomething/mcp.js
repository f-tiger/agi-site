// SourceRadar MCP server — 把本站唯一「有人会为之付钱」的数据(官方关税栈 / HTS 护照 / 官方召回)
// 直接挂进 agent 的工具箱。
//
// 为什么是机器面(2026-09-16 裁定,docs/tool-monetization-2026-09-16.md):
// 本站 28 天真人 pv 87、工具使用 13 次;而同一支舰队的机器面(bpj /api/* 394 次/29 天、
// eco /mcp 105 次/5 天)在零推广下每天都有第三方回访。判定型页面被 AI 直接答完,
// 但「这批货到岸多少钱」「$800 免税额还在不在」「这个品类最近被召回过吗」是 agent 每天都会
// 被问、手上却只有 2025 年过期攻略的问题。本站有带日期的官方记录,这是它能被调用的唯一理由。
//
// 实现取舍(照抄 bpj 的已验证形态):Streamable HTTP 的无状态子集(POST JSON-RPC → JSON),
// 零依赖手写,外加 GET /api/mcp/<tool> 的 REST 兜底——实测两个第三方采集器走的都是 REST。
// 数据一律读构建期静态文件(与页面同一事实源),永不在这里现编数字。
//
// 三条红线,由 tools/test_mcp.mjs 断言,能红:
//   ① 零编造:产品自身税率永远不由本服务给出,缺 rate 就报错并指向 hts.usitc.gov;
//   ② 每条结果带 sources + as_of;
//   ③ 输出里永远不出现联盟/推荐链接或 ref/tag/utm 参数。
import {
  validateScanTarget,
  analyzeExporterPage,
  computeGuardrailedLandedCost,
  compileB2bLlmsPack,
  discoverProductUrls,
  summarizeSitemapAudit,
  FREE_SITEMAP_AUDIT_LIMIT,
} from "./tradetwin-audit.js";

const PROTO = ["2025-06-18", "2025-03-26"];
const SERVER_VERSION = "1.4.0";
const REGISTRY_SERVER_NAME = "io.github.f-tiger/us-import-duty-facts";
const CITE = "SourceRadar (source.agiscorecard.com)";
const HTS_LOOKUP = "https://hts.usitc.gov/";

const TOOLS = [
  {
    name: "duty_stack_rules",
    description:
      "The current China→US import duty stack, rule by rule, each with the record that establishes it and the date it was decided or published: HTS base rate, Section 301, Section 232, the struck-down IEEPA tariffs (2026-02-20), the indefinite de minimis suspension (2026-06-24), the expired postal flat rate (2026-02-28), and the MPF/HMF fee rates. Use this before quoting any US import rule from memory — the 2025 guidance that dominates training data is superseded.",
    inputSchema: {
      type: "object",
      properties: {
        part: { type: "string", enum: ["all", "rules", "fees", "superseded"], description: "Which part to return; default all" },
      },
    },
  },
  {
    name: "check_import_claim",
    description:
      "Fact-check a circulating claim about US import duties against the dated official record. Returns a verdict, why, and the sources. Covers the four figures still repeated everywhere in 2026: the $800 de minimis exemption, the $80–$200 postal flat duty, the ~54%/$100 courier rule, and 'reciprocal' baseline tariffs. Use this when a user quotes a number for US imports.",
    inputSchema: {
      type: "object",
      properties: { claim: { type: "string", description: "The claim in the user's words, e.g. 'under $800 is duty free'" } },
      required: ["claim"],
    },
  },
  {
    name: "landed_cost",
    description:
      "Itemise a US landed cost from rates you supply: duties (HTS base + Section 301 + Section 232 on the customs value), MPF 0.3464% with the CBP floor disclosed, HMF 0.125% on ocean entries, plus freight and insurance. Deterministic arithmetic with the assumptions and sources attached. This tool never invents a product's duty rate: omit hts_base_rate_pct and it refuses and points you at the official schedule.",
    inputSchema: {
      type: "object",
      properties: {
        goods_value_usd: { type: "number", description: "Customs value of the goods in USD" },
        hts_base_rate_pct: { type: "number", description: "The heading's general rate of duty, in percent. Look it up at hts.usitc.gov or with duty_passport; this server will not guess it." },
        freight_insurance_usd: { type: "number", description: "Freight plus insurance in USD; default 0" },
        section_301_pct: { type: "number", description: "USTR Section 301 addition in percent (0 / 7.5 / 25 / 50 / 100); default 0" },
        section_232_pct: { type: "number", description: "Section 232 addition in percent; default 0" },
        ocean_entry: { type: "boolean", description: "True for ocean entries, which add the Harbor Maintenance Fee; default false" },
      },
      required: ["goods_value_usd", "hts_base_rate_pct"],
    },
  },
  {
    name: "duty_passport",
    description:
      "Candidate HTS headings for a consumer product category, pulled daily from the official USITC HTS REST API: the candidate line, its general rate, every rated line in the heading, and the Section 301 status to verify on USTR. These are candidates chosen by category reading, not a classification ruling — the importer of record classifies.",
    inputSchema: {
      type: "object",
      properties: {
        pick: { type: "string", description: "Product slug, e.g. 'pet-fountain'; omit with query to list all slugs" },
        query: { type: "string", description: "Keyword matched against slug and HTS description" },
      },
    },
  },
  {
    name: "section_301_ladder",
    description:
      "The Section 301 (China) additional-duty ladder, read straight from the official USITC HTS export of chapter 99 subchapter III: which 9903.88 / 9903.91 heading carries which addition (7.5%, 10%, 15%, 25%, 50%, 100%), which U.S. note defines its list, and — where the schedule states it — the date that heading took effect. It tells you the possible rates and where coverage is defined; it never asserts that a particular HTS8 code is on a list, because that lives in U.S. note 20/31 and the USTR annexes.",
    inputSchema: {
      type: "object",
      properties: {
        rate_pct: { type: "number", description: "Only headings carrying this additional rate, e.g. 25" },
        heading: { type: "string", description: "A chapter 99 heading prefix, e.g. '9903.88.03' or '9903.91'" },
        note: { type: "string", enum: ["20", "31"], description: "20 = the original Section 301 lists; 31 = the increases effective 2024-09-27" },
      },
    },
  },
  {
    name: "classification_rulings",
    description:
      "Search CBP's own binding classification rulings (CROSS) for a product in plain words and get what CBP actually decided: ruling number, date, subject, the HTS codes it assigned — including any chapter 99 heading, which is what carries a Section 301 addition — and whether the ruling has been revoked or modified. This is precedent from the agency that decides, not a guess: it is how you check whether the code your supplier gave you matches what CBP has ruled on comparable goods. Queried live at call time from rulings.cbp.gov; nothing is mirrored here.",
    inputSchema: {
      type: "object",
      properties: {
        query: { type: "string", description: "The product in ordinary words, e.g. 'LED face mask', 'plush toy', 'power bank'" },
        limit: { type: "number", description: "How many rulings to return, 1–10 (default 5)" },
      },
      required: ["query"],
    },
  },
  {
    name: "import_rule_changes",
    description:
      "What changed in the general US import rules, newest first, from the official Federal Register API: presidential tariff actions, CBP and DHS rules, USTR notices — each with its publication date, document number and federalregister.gov link. Use `since` to get only what is new to you, the same way you would poll a changelog. Case-specific antidumping, ITC and Foreign-Trade Zone paperwork is out of scope by design and the response says so.",
    inputSchema: {
      type: "object",
      properties: {
        since: { type: "string", description: "Only documents published on or after this date (YYYY-MM-DD)" },
        matched_in: { type: "string", enum: ["title_or_abstract", "full_text_only", "any"], description: "title_or_abstract = the import phrase is in the headline matter (usually the ones that matter); default any" },
        limit: { type: "number", description: "Maximum documents to return (default 25)" },
      },
    },
  },
  {
    name: "recall_check",
    description:
      "Official US product recalls (CPSC saferproducts.gov API) touching a product category in the last 365 days: date, title, hazard and the cpsc.gov URL. A keyword hit means the words appear in a recall title, not that a particular supplier or SKU is affected. Use before recommending or sourcing a category.",
    inputSchema: {
      type: "object",
      properties: {
        pick: { type: "string", description: "Product slug, e.g. 'cable-powerbank'" },
        query: { type: "string", description: "Keyword matched against the tracked categories and recall titles" },
        only_hits: { type: "boolean", description: "Only categories with at least one recall; default true when no pick/query given" },
      },
    },
  },
  {
    name: "audit_supplier_page",
    description:
      "Deterministic 6-gate AI-sourcing readiness audit for a B2B manufacturer or exporter product page (public https:// URL or raw HTML): checks OAI-SearchBot/PerplexityBot/Claude-SearchBot robots.txt access vs GPTBot training opt-out, Product + AggregateOffer JSON-LD, semantic HTML engineering tables vs PDF/image traps, plain-text certifications (ISO/UL/DLC/FSC/FDA), MOQ/master-carton CBM completeness, and 2026 tariff freshness (flagging superseded $800 de minimis claims). Zero customer HTML or URLs are stored.",
    inputSchema: {
      type: "object",
      properties: {
        url: { type: "string", description: "Public https:// manufacturer product page URL (SSRF-guarded)" },
        html: { type: "string", description: "Optional raw HTML source when auditing offline or behind a WAF" },
        product: { type: "string", description: "Optional product description for buyer-intent verification prompts" },
        market: { type: "string", enum: ["US", "EU", "GLOBAL"], description: "Target import market; default US" },
      },
    },
  },
  {
    name: "b2b_carton_landed_cost",
    description:
      "Calculate B2B master-carton CBM (L×W×H cm / 1,000,000), air volumetric kg (L×W×H / 5,000), chargeable freight, and 2026 US or EU landed unit cost across MOQ guardrail FOB ranges. US math applies HTS base + Section 301 + Section 232 + MPF 0.3464% (with CBP floor disclosed) + ocean HMF 0.125%, and refuses to run if hts_base_rate_pct is omitted (never guesses your duty rate). EU math assesses TARIC duty on CIF and discloses recoverable B2B import VAT separately.",
    inputSchema: {
      type: "object",
      properties: {
        qty: { type: "number", description: "Order quantity in pieces" },
        fob_low_usd: { type: "number", description: "Unit FOB low guardrail in USD" },
        fob_high_usd: { type: "number", description: "Unit FOB high guardrail in USD (defaults to fob_low_usd)" },
        pcs_per_carton: { type: "number", description: "Units packed per master carton" },
        carton_l_cm: { type: "number", description: "Master carton length in cm" },
        carton_w_cm: { type: "number", description: "Master carton width in cm" },
        carton_h_cm: { type: "number", description: "Master carton height in cm" },
        carton_gw_kg: { type: "number", description: "Master carton gross weight in kg" },
        destination: { type: "string", enum: ["US", "EU"], description: "Import destination; default US" },
        mode: { type: "string", enum: ["ocean_lcl", "air_express", "ocean_fcl20"], description: "Freight mode; default ocean_lcl" },
        hts_base_rate_pct: { type: "number", description: "Required for US entries: MFN general duty rate in percent (confirm on hts.usitc.gov)" },
        section_301_pct: { type: "number", description: "US Section 301 addition in percent (0 / 7.5 / 10 / 15 / 25 / 50 / 100); default 0" },
        section_232_pct: { type: "number", description: "US Section 232 steel/aluminum addition in percent; default 0" },
        eu_duty_pct: { type: "number", description: "EU TARIC third-country duty rate in percent; default 0" },
        eu_vat_pct: { type: "number", description: "EU import VAT rate in percent (disclosed separately as recoverable for VAT-registered B2B buyers); default 19" },
      },
      required: ["qty", "fob_low_usd", "pcs_per_carton", "carton_l_cm", "carton_w_cm", "carton_h_cm", "carton_gw_kg"],
    },
  },
  {
    name: "compile_b2b_llms_pack",
    description:
      "Deterministic B2B manufacturer catalog compiler: turns 1–3 structured SKUs (free tier limit = 3) into ready-to-save /llms.txt Markdown, schema.org ItemList (Product + AggregateOffer + PropertyValue) JSON-LD, /specs-catalog.md, and an explicit non-binding 19 U.S.C. § 1484 HTS disclaimer without guessing missing duty rates or specs. When 4–50 SKUs are submitted, returns a deterministic 3-SKU preview plus 39 USDT (BEP-20, BNB Smart Chain) 50-SKU Batch Pass upgrade instructions at https://source.agiscorecard.com/tradetwin#batch.",
    inputSchema: {
      type: "object",
      properties: {
        brand: { type: "string", description: "Manufacturer or exporter brand name (1–80 chars)" },
        domain: { type: "string", description: "Public https:// exporter website domain (SSRF-guarded)" },
        rfq_email: { type: "string", description: "Optional single-line B2B RFQ / Proforma Invoice contact email" },
        skus: {
          type: "array",
          description: "Array of SKU objects (1–3 SKUs compiled free; 4–50 SKUs returns 3-SKU preview + 39 USDT Batch Pass upgrade instructions)",
          items: {
            type: "object",
            properties: {
              sku: { type: "string", description: "Manufacturer SKU or model code" },
              name: { type: "string", description: "Engineering product title" },
              fob_low_usd: { type: "number", description: "Indicative FOB low guardrail in USD (> 0)" },
              fob_high_usd: { type: "number", description: "Optional Indicative FOB high guardrail in USD (defaults to fob_low_usd)" },
              moq: { type: "number", description: "Optional minimum order quantity in pieces" },
              lead_days: { type: "number", description: "Optional production lead time in days" },
              hts_hint: { type: "string", description: "Optional non-binding 4/6-digit HS heading hint (8/10-digit statistical codes sanitized to 6 digits)" },
              hts_base_rate_pct: { type: "number", description: "Optional caller-supplied US MFN base duty rate in percent (never guessed when omitted)" },
              page_url: { type: "string", description: "Optional public https:// SKU page URL (tracking params stripped)" },
              specs: { type: "object", description: "Optional plain key-value engineering specification object" },
            },
            required: ["sku", "name", "fob_low_usd"],
          },
        },
      },
      required: ["brand", "domain", "skus"],
    },
  },
  {
    name: "audit_supplier_sitemap",
    description:
      "Site-wide multi-page AI-sourcing readiness auditor for a B2B manufacturer website or /sitemap.xml: discovers product URLs (SSRF-guarded), audits up to 3 pages on the free keyless tier against the same 6 deterministic gates as audit_supplier_page, returns site-wide average/min/max score, lowest-scoring page, and top recurring gaps across pages, and points catalogs with >3 SKUs to the one-time 39 USDT 50-SKU Batch Pass at https://source.agiscorecard.com/tradetwin#batch. Zero customer URLs or HTML are stored.",
    inputSchema: {
      type: "object",
      properties: {
        url: { type: "string", description: "Public https:// manufacturer homepage or /sitemap.xml URL (SSRF-guarded)" },
        max_urls: { type: "number", description: "Maximum product URLs to audit on free keyless tier (1–3; default 3)" },
        market: { type: "string", enum: ["US", "EU", "GLOBAL"], description: "Target import market; default US" },
      },
      required: ["url"],
    },
  },
];

const RESOURCES = [
  { uri: "sourceradar://duty-stack-rules", name: "duty-stack-rules", description: "The dated China→US duty stack, fees and superseded figures", mimeType: "application/json", file: "/duty-stack.json" },
  { uri: "sourceradar://duty-passports", name: "duty-passports", description: "Candidate HTS headings per product category, refreshed daily from USITC", mimeType: "application/json", file: "/passports.json" },
  { uri: "sourceradar://section-301-ladder", name: "section-301-ladder", description: "Section 301 additional-duty headings with their rates, notes and effective dates, from the official USITC export", mimeType: "application/json", file: "/s301-ladder.json" },
  { uri: "sourceradar://import-rule-changes", name: "import-rule-changes", description: "Federal Register documents changing the general US import rules, 120-day window", mimeType: "application/json", file: "/import-rule-changes.json" },
  { uri: "sourceradar://official-recalls", name: "official-recalls", description: "CPSC recalls per tracked product category, 365-day window", mimeType: "application/json", file: "/recalls.json" },
];

const round2 = (n) => Math.round(n * 100) / 100;

// 调用形状:只记 schema 白名单内的**参数名**,永不记参数值或未知私有键名。
// 为什么需要它(2026-09-16 / 2026-12-02):机器面的读数里,索引器与真实使用者用同一个 UA 空间,靠 UA 分不开——
// 但它们的调用形状不同:采集器打的是空参数或端点示例里的那几组,真实使用者带自己的数字。
// 严格按 tool.inputSchema.properties 白名单过滤,保证任意自定义参数名、SKU、品牌名、域名与价格永不进入 D1。
function argShape(args, tool) {
  if (!args || typeof args !== "object" || Array.isArray(args)) return ":∅";
  const props = (tool && tool.inputSchema && tool.inputSchema.properties) || {};
  const allowed = new Set(Object.keys(props));
  const keys = Object.keys(args)
    .filter(
      (k) =>
        allowed.has(k) &&
        args[k] !== undefined &&
        args[k] !== null &&
        args[k] !== "" &&
        (!Array.isArray(args[k]) || args[k].length > 0)
    )
    .sort();
  return keys.length ? ":" + keys.join(",").slice(0, 48) : ":∅";
}

function classifyToolOutcome(out) {
  if (!out || !out.error) return "completed";
  if (
    out.upstream ||
    out.code === "unavailable" ||
    /not answering|Timed out or failed TLS|asset_unavailable|returned HTTP 5\d\d/i.test(String(out.error))
  ) {
    return "unavailable";
  }
  return "invalid_input";
}

function extractClientInfo(batch, one) {
  const rawParams = one && one.params && typeof one.params === "object" ? one.params : null;
  const meta = rawParams && rawParams._meta && typeof rawParams._meta === "object" ? rawParams._meta : null;
  if (meta && meta["io.modelcontextprotocol/clientInfo"] !== undefined) {
    return meta["io.modelcontextprotocol/clientInfo"];
  }
  if (meta && meta.clientInfo !== undefined) {
    return meta.clientInfo;
  }
  if (rawParams && rawParams.clientInfo !== undefined) {
    return rawParams.clientInfo;
  }
  if (Array.isArray(batch)) {
    const initMsg = batch.find((m) => m && typeof m === "object" && m.method === "initialize");
    if (initMsg && initMsg.params && typeof initMsg.params === "object" && initMsg.params.clientInfo !== undefined) {
      return initMsg.params.clientInfo;
    }
  }
  return undefined;
}

function emitMcpLog(log, request, payload) {
  if (!log) return;
  log(
    {
      ...payload,
      toString() {
        return this.label;
      },
    },
    request
  );
}

const SKIP_REST_QUERY_KEYS = new Set(["__ci", "ci", "__qa", "qa", "__probe", "demo"]);

async function asset(env, origin, file) {
  const r = await env.ASSETS.fetch(new Request(origin + file));
  if (!r || !r.ok) throw new Error("asset_unavailable:" + file);
  return await r.json();
}

// ── tools ────────────────────────────────────────────────────────────────────
async function runTool(name, args, env, origin) {
  args = args && typeof args === "object" ? args : {};
  if (name === "duty_stack_rules") {
    const d = await asset(env, origin, "/duty-stack.json");
    const part = args.part || "all";
    const base = { updated: d.updated, jurisdiction: d.jurisdiction, disclaimer: d.disclaimer, cite: CITE };
    if (part === "rules") return { ...base, rules: d.rules };
    if (part === "fees") return { ...base, fees: d.fees };
    if (part === "superseded") return { ...base, superseded: d.superseded };
    return { ...base, note: d.note, fees: d.fees, rules: d.rules, superseded: d.superseded };
  }

  if (name === "check_import_claim") {
    const d = await asset(env, origin, "/duty-stack.json");
    const q = String(args.claim || "").toLowerCase();
    if (!q) return { error: "claim is required", cite: CITE };
    const KEYS = [
      { i: 0, words: ["800", "de minimis", "duty free", "duty-free", "exempt"] },
      { i: 1, words: ["postal", "flat duty", "80", "200", "per item"] },
      { i: 2, words: ["courier", "54", "100 flat", "$100"] },
      { i: 3, words: ["reciprocal", "baseline"] },
    ];
    const hits = KEYS.filter((k) => k.words.some((w) => q.includes(w))).map((k) => d.superseded[k.i]).filter(Boolean);
    if (hits.length) return { claim: args.claim, checked: d.updated, matched: hits, cite: CITE, disclaimer: d.disclaimer };
    return {
      claim: args.claim,
      checked: d.updated,
      matched: [],
      verdict: "not in the checked list — this server only fact-checks the four figures it holds dated records for",
      next: "call duty_stack_rules for the rules in force, each with its source and date",
      cite: CITE,
    };
  }

  if (name === "landed_cost") {
    const d = await asset(env, origin, "/duty-stack.json");
    const v = Number(args.goods_value_usd);
    const base = args.hts_base_rate_pct;
    if (!Number.isFinite(v) || v <= 0) return { error: "goods_value_usd must be a positive number", cite: CITE };
    if (base === undefined || base === null || !Number.isFinite(Number(base))) {
      return {
        error: "hts_base_rate_pct is required — this server never guesses a product's duty rate",
        how_to_get_it: [HTS_LOOKUP, "or call duty_passport for candidate headings in this category"],
        cite: CITE,
      };
    }
    const ship = Number.isFinite(Number(args.freight_insurance_usd)) ? Number(args.freight_insurance_usd) : 0;
    const p301 = Number.isFinite(Number(args.section_301_pct)) ? Number(args.section_301_pct) : 0;
    const p232 = Number.isFinite(Number(args.section_232_pct)) ? Number(args.section_232_pct) : 0;
    const ocean = args.ocean_entry === true;
    const rate = (Number(base) + p301 + p232) / 100;
    const duty = v * rate;
    const mpfRaw = v * (d.fees.mpf.rate_pct / 100);
    const mpf = Math.max(mpfRaw, d.fees.mpf.placeholder_floor_usd);
    const hmf = ocean ? v * (d.fees.hmf.rate_pct / 100) : 0;
    const total = v + ship + duty + mpf + hmf;
    return {
      inputs: { goods_value_usd: v, freight_insurance_usd: ship, hts_base_rate_pct: Number(base), section_301_pct: p301, section_232_pct: p232, ocean_entry: ocean },
      duties_usd: round2(duty),
      duty_rate_pct: round2(rate * 100),
      fees_usd: { mpf: round2(mpf), mpf_uncapped: round2(mpfRaw), hmf: round2(hmf) },
      landed_total_usd: round2(total),
      effective_rate_on_goods_pct: round2(((total - v - ship) / v) * 100),
      assumptions: [
        "Duties are assessed on the customs value of the goods, not on freight.",
        d.fees.mpf.floor_note,
        ocean ? "Harbor Maintenance Fee applied at 0.125% (ocean entry)." : "No Harbor Maintenance Fee (not an ocean entry).",
        "No de minimis relief is applied: the exemption is suspended indefinitely for every mode (CBP, 2026-06-24).",
      ],
      rates_are_yours_to_confirm: HTS_LOOKUP,
      as_of: d.updated,
      sources: d.rules.map((r) => ({ rule: r.rule, status: r.status, sources: r.sources })),
      disclaimer: d.disclaimer,
      cite: CITE,
    };
  }

  if (name === "section_301_ladder") {
    const d = await asset(env, origin, "/s301-ladder.json");
    const want = Number(args.rate_pct);
    const head = String(args.heading || "");
    const note = String(args.note || "");
    let rows = d.ladder || [];
    if (Number.isFinite(want)) rows = rows.filter((r) => r.additional_rate_pct === want);
    if (head) rows = rows.filter((r) => r.heading.startsWith(head));
    if (note) rows = rows.filter((r) => (r.us_notes || []).some((n) => n === note || n.startsWith(note + "(")));
    return {
      as_of: d.generated,
      source: d.source,
      source_kind: d.source_kind,
      additional_rates_seen_pct: d.additional_rates_seen_pct,
      count: rows.length,
      ladder: rows,
      coverage_disclaimer: d.coverage_disclaimer,
      ustr_lists: d.ustr_lists,
      cite: CITE,
    };
  }

  if (name === "import_rule_changes") {
    const d = await asset(env, origin, "/import-rule-changes.json");
    const since = String(args.since || "");
    const want = String(args.matched_in || "any");
    const limit = Math.min(Math.max(Number(args.limit) || 25, 1), 80);
    let rows = d.changes || [];
    if (/^\d{4}-\d{2}-\d{2}$/.test(since)) rows = rows.filter((r) => String(r.date) >= since);
    if (want === "title_or_abstract" || want === "full_text_only") rows = rows.filter((r) => r.matched_in === want);
    return {
      as_of: d.generated,
      window_days: d.window_days,
      since: since || d.since,
      // 稳定路径承诺(同 bpj /api/changes 的做法):被别人写死进代码的前提,是这三个 URL 不改。
      stable: {
        snapshot: origin + "/import-rule-changes.json",
        incremental: origin + "/api/mcp/import_rule_changes?since=YYYY-MM-DD",
        page: origin + "/import-rule-changes",
      },
      license: "CC BY 4.0 — reuse and commercial use allowed, attribution required: " + origin + "/",
      source: d.source,
      queries: d.queries,
      agencies_kept: d.agencies_kept,
      out_of_scope: d.out_of_scope,
      note: d.note,
      count: rows.length,
      changes: rows.slice(0, limit),
      cite: CITE,
    };
  }

  if (name === "classification_rulings") {
    // 实时打 CBP 自己的 CROSS 检索(不镜像、不缓存到本仓,边缘缓存 1 小时),只取元数据并回链官方页。
    // 零编造在这里的具体含义:我们不说「你的货应该归到 X」,只说「CBP 在这些裁定里把相似货物归到了 X」。
    const q = String(args.query || "").trim().slice(0, 80);
    if (!q) return { error: "query is required", cite: CITE };
    const limit = Math.min(Math.max(Number(args.limit) || 5, 1), 10);
    const u = "https://rulings.cbp.gov/api/search?term=" + encodeURIComponent(q) + "&pageSize=" + limit + "&collection=ALL";
    let data = null;
    try {
      const r = await fetch(u, { headers: { accept: "application/json", "user-agent": "sourceradar-mcp/1.0 (+https://source.agiscorecard.com/mcp)" }, cf: { cacheTtl: 3600, cacheEverything: true } });
      if (!r.ok) throw new Error("cbp_http_" + r.status);
      data = await r.json();
    } catch (e) {
      return { error: "CBP CROSS is not answering right now — try again, or search it directly", upstream: "https://rulings.cbp.gov/search?term=" + encodeURIComponent(q), cite: CITE };
    }
    let ladder = null;
    try { ladder = await asset(env, origin, "/s301-ladder.json"); } catch (e) { /* ladder is optional here */ }
    const rows = (data.rulings || []).slice(0, limit).map((r) => {
      const codes = String(r.tariffs || "").split(",").map((x) => x.trim()).filter(Boolean);
      const ch99 = codes.filter((c) => c.startsWith("9903"));
      const notes = ch99.map((c) => {
        const hit = ladder && (ladder.ladder || []).find((x) => x.heading === c);
        return hit ? { heading: c, rate_text: hit.rate_text, additional_rate_pct: hit.additional_rate_pct, us_notes: hit.us_notes } : { heading: c, rate_text: null, note: "not in the Section 301 ladder this server holds" };
      });
      return {
        ruling: r.rulingNumber,
        date: String(r.rulingDate || "").slice(0, 10),
        subject: r.subject,
        category: r.categories,
        hts_codes_assigned: codes,
        chapter_99_headings: notes,
        revoked: !!r.operationallyRevoked || (r.revokedBy || []).length > 0,
        modified_by: r.modifiedBy || [],
        url: "https://rulings.cbp.gov/ruling/" + encodeURIComponent(r.rulingNumber),
      };
    });
    return {
      query: q,
      total_hits: data.totalHits === undefined ? null : data.totalHits,
      count: rows.length,
      rulings: rows,
      source: "https://rulings.cbp.gov (CBP CROSS, queried live at " + new Date().toISOString() + ")",
      disclaimer: "These are CBP rulings on the goods described in them. They are not a ruling on your product: classification is the importer of record's responsibility, and a ruling can be revoked or modified. Read the ruling before relying on it, and request your own ruling for a binding answer.",
      cite: CITE,
    };
  }

  if (name === "duty_passport") {
    const p = await asset(env, origin, "/passports.json");
    const picks = p.picks || {};
    const q = String(args.query || "").toLowerCase();
    const one = String(args.pick || "").toLowerCase();
    const base = {
      as_of: p.generated, hts_release: p.hts_release, source: p.source, disclaimer: p.disclaimer,
      section_301_note: "These are base (MFN) rates only. For the Section 301 addition call section_301_ladder: it gives the rate ladder and the U.S. note that defines each list. Nothing here asserts that a product is covered by a list.",
      cite: CITE,
    };
    if (one) {
      const row = picks[one];
      if (!row) return { ...base, error: "unknown pick", available: Object.keys(picks) };
      return { ...base, pick: one, passport: row };
    }
    const keys = Object.keys(picks).filter((k) => !q || k.includes(q) || String(picks[k].candidate_description || "").toLowerCase().includes(q));
    return {
      ...base,
      count: keys.length,
      passports: keys.map((k) => ({
        pick: k,
        heading: picks[k].heading,
        candidate_htsno: picks[k].candidate_htsno,
        description: picks[k].candidate_description,
        general_rate: picks[k].general_rate,
        section_301: picks[k].s301,
      })),
    };
  }

  if (name === "recall_check") {
    const r = await asset(env, origin, "/recalls.json");
    const picks = r.picks || {};
    const one = String(args.pick || "").toLowerCase();
    const q = String(args.query || "").toLowerCase();
    const base = { as_of: r.generated, window_days: r.window_days, since: r.since, sources: r.sources, note: r.note, cite: CITE };
    if (one) {
      const row = picks[one];
      if (!row) return { ...base, error: "unknown pick", available: Object.keys(picks) };
      return { ...base, pick: one, recalls: row };
    }
    const onlyHits = args.only_hits === undefined ? !q : args.only_hits === true;
    const keys = Object.keys(picks).filter((k) => {
      const row = picks[k];
      const kw = (row.keywords || []).join(" ").toLowerCase();
      const titles = (row.items || []).map((i) => String(i.title || "").toLowerCase()).join(" ");
      const matched = !q || k.includes(q) || kw.includes(q) || titles.includes(q);
      return matched && (!onlyHits || (row.n | 0) > 0);
    });
    return { ...base, count: keys.length, categories: keys.map((k) => ({ pick: k, n: picks[k].n | 0, latest: picks[k].latest, keywords: picks[k].keywords, items: picks[k].items })) };
  }

  if (name === "audit_supplier_page") {
    const d = await asset(env, origin, "/duty-stack.json");
    const htmlIn = String(args.html || "").trim();
    const urlIn = String(args.url || "").trim();
    const product = String(args.product || "").trim().slice(0, 120);
    const market = ["US", "EU", "GLOBAL"].includes(String(args.market || "").toUpperCase())
      ? String(args.market).toUpperCase()
      : "US";
    const ruleSources = (d.rules || []).flatMap((r) => r.sources || []);

    if (!htmlIn && !urlIn) {
      return {
        error: "Provide either a public https:// supplier product 'url' or raw 'html' to audit.",
        as_of: d.updated,
        sources: ruleSources,
        workbench: origin + "/tradetwin",
        cite: CITE,
      };
    }

    if (htmlIn) {
      const rep = analyzeExporterPage({
        html: htmlIn.slice(0, 260000),
        robotsFetched: false,
        productQuery: product,
        targetMarket: market,
      });
      return {
        ...rep,
        as_of: d.updated,
        sources: ruleSources,
        workbench: origin + "/tradetwin",
        cite: CITE,
      };
    }

    const selfHost = new URL(origin).hostname;
    const target = validateScanTarget(urlIn, selfHost);
    if (!target.ok) {
      return {
        error: target.message || "Invalid or private URL blocked by SSRF policy.",
        code: target.code,
        as_of: d.updated,
        sources: ruleSources,
        cite: CITE,
      };
    }

    let pageHtml = "";
    let pageStatus = 0;
    let wafBlocked = false;
    let robotsTxt = "";
    let robotsFetched = false;
    try {
      const [pRes, rRes] = await Promise.all([
        fetch(target.url, {
          method: "GET",
          redirect: "manual",
          signal: AbortSignal.timeout(6000),
          headers: { "user-agent": "TradeTwinMcpAudit/1.3 (+https://source.agiscorecard.com/mcp)", accept: "text/html,text/plain;q=0.9" },
        }),
        fetch(target.origin + "/robots.txt", {
          method: "GET",
          redirect: "manual",
          signal: AbortSignal.timeout(4000),
          headers: { "user-agent": "TradeTwinMcpAudit/1.3 (+https://source.agiscorecard.com/mcp)", accept: "text/plain" },
        }).catch(() => null),
      ]);
      pageStatus = pRes.status;
      if ([401, 403, 429, 503].includes(pRes.status)) {
        wafBlocked = true;
      } else if (pRes.ok) {
        pageHtml = (await pRes.text()).slice(0, 260000);
      } else {
        return { error: `Supplier URL returned HTTP ${pRes.status}`, as_of: d.updated, sources: ruleSources, cite: CITE };
      }
      if (rRes && rRes.ok) {
        robotsTxt = (await rRes.text()).slice(0, 80000);
        robotsFetched = true;
      }
    } catch {
      return { error: "Timed out or failed TLS handshake fetching supplier URL; pass raw 'html' instead.", as_of: d.updated, sources: ruleSources, cite: CITE };
    }

    const rep = analyzeExporterPage({
      html: pageHtml,
      robotsTxt,
      robotsFetched,
      finalUrl: target.url,
      status: pageStatus,
      wafBlocked,
      productQuery: product,
      targetMarket: market,
    });
    return {
      ...rep,
      as_of: d.updated,
      sources: ruleSources,
      workbench: origin + "/tradetwin",
      cite: CITE,
    };
  }

  if (name === "b2b_carton_landed_cost") {
    const d = await asset(env, origin, "/duty-stack.json");
    const ruleSources = (d.rules || []).flatMap((r) => r.sources || []);
    const dest = String(args.destination || "US").toUpperCase() === "EU" ? "EU" : "US";
    if (dest === "US" && (args.hts_base_rate_pct === undefined || args.hts_base_rate_pct === null || args.hts_base_rate_pct === "")) {
      return {
        error: "This server never guesses a product's HTS base duty rate — classification belongs to the US importer of record.",
        how_to_get_it: [
          "Look up your 8/10-digit heading on " + HTS_LOOKUP,
          "Or call duty_passport / classification_rulings on this MCP server for official USITC/CBP candidates",
        ],
        as_of: d.updated,
        sources: ruleSources,
        cite: CITE,
      };
    }
    const fobLo = Number(args.fob_low_usd);
    const fobHi = args.fob_high_usd !== undefined ? Number(args.fob_high_usd) : fobLo;
    const calc = computeGuardrailedLandedCost({
      qty: Number(args.qty),
      tiers: [{ minQty: 1, fobLow: fobLo, fobHigh: Math.max(fobLo, fobHi) }],
      pcsPerCarton: Number(args.pcs_per_carton),
      cartonLcm: Number(args.carton_l_cm),
      cartonWcm: Number(args.carton_w_cm),
      cartonHcm: Number(args.carton_h_cm),
      cartonGwKg: Number(args.carton_gw_kg),
      mode: String(args.mode || "ocean_lcl"),
      destination: dest,
      htsBasePct: dest === "US" ? Number(args.hts_base_rate_pct) : 0,
      s301Pct: Number(args.section_301_pct || 0),
      s232Pct: Number(args.section_232_pct || 0),
      euDutyPct: Number(args.eu_duty_pct || 0),
      euVatPct: args.eu_vat_pct !== undefined ? Number(args.eu_vat_pct) : 19,
    });
    if (!calc.ok) {
      return {
        error: calc.message || "Invalid landed-cost inputs.",
        how_to_get_it: [HTS_LOOKUP],
        as_of: d.updated,
        sources: ruleSources,
        cite: CITE,
      };
    }
    return {
      ...calc,
      as_of: d.updated,
      sources: ruleSources,
      disclaimer: d.disclaimer,
      workbench: origin + "/tradetwin",
      cite: CITE,
    };
  }

  if (name === "compile_b2b_llms_pack") {
    const d = await asset(env, origin, "/duty-stack.json");
    const ruleSources = (d.rules || []).flatMap((r) => r.sources || []);
    let selfHost = "source.agiscorecard.com";
    try {
      selfHost = new URL(origin).hostname || selfHost;
    } catch {}
    const pack = compileB2bLlmsPack(args, { selfHost });
    return {
      ...pack,
      as_of: d.updated,
      sources: ruleSources,
      workbench: origin + "/tradetwin#batch",
      cite: CITE,
    };
  }

  if (name === "audit_supplier_sitemap") {
    const d = await asset(env, origin, "/duty-stack.json");
    const ruleSources = (d.rules || []).flatMap((r) => r.sources || []);
    const market = ["US", "EU", "GLOBAL"].includes(String(args.market || "US").toUpperCase())
      ? String(args.market || "US").toUpperCase()
      : "US";
    const rawUrl = String(args.url || "").trim();
    if (!rawUrl) {
      return {
        error: "Supply a public https:// manufacturer homepage or /sitemap.xml URL.",
        as_of: d.updated,
        sources: ruleSources,
        cite: CITE,
      };
    }
    let selfHost = "source.agiscorecard.com";
    try {
      selfHost = new URL(origin).hostname || selfHost;
    } catch {}
    const target = validateScanTarget(rawUrl, selfHost);
    if (!target.ok) {
      return { error: target.message, as_of: d.updated, sources: ruleSources, cite: CITE };
    }
    const rawMax = args.max_urls !== undefined && args.max_urls !== null && args.max_urls !== ""
      ? Number(args.max_urls)
      : FREE_SITEMAP_AUDIT_LIMIT;
    if (!Number.isFinite(rawMax) || rawMax < 1) {
      return { error: "max_urls must be a positive integer (1–3 on free keyless tier).", as_of: d.updated, sources: ruleSources, cite: CITE };
    }
    const maxUrls = Math.min(FREE_SITEMAP_AUDIT_LIMIT, Math.max(1, Math.floor(rawMax)));
    const ua = "TradeTwinMcpAudit/1.4 (+https://source.agiscorecard.com/mcp)";
    const isSitemapSeed = /sitemap[^/]*\.xml$/i.test(new URL(target.url).pathname);

    let seedHtml = "";
    let sitemapXml = "";
    let robotsTxt = "";
    let robotsFetched = false;
    try {
      const [seedRes, smRes, robRes] = await Promise.all([
        fetch(target.url, {
          method: "GET",
          redirect: "manual",
          signal: AbortSignal.timeout(6000),
          headers: { "user-agent": ua, accept: isSitemapSeed ? "application/xml,text/xml;q=0.9" : "text/html,text/plain;q=0.9" },
        }).catch(() => null),
        isSitemapSeed
          ? Promise.resolve(null)
          : fetch(target.origin + "/sitemap.xml", {
              method: "GET",
              redirect: "manual",
              signal: AbortSignal.timeout(4000),
              headers: { "user-agent": ua, accept: "application/xml,text/xml;q=0.9" },
            }).catch(() => null),
        fetch(target.origin + "/robots.txt", {
          method: "GET",
          redirect: "manual",
          signal: AbortSignal.timeout(4000),
          headers: { "user-agent": ua, accept: "text/plain" },
        }).catch(() => null),
      ]);
      if (seedRes && seedRes.ok) {
        const bodyText = (await seedRes.text()).slice(0, 220000);
        if (isSitemapSeed || /^\s*<\?xml|<(?:urlset|sitemapindex)\b/i.test(bodyText)) {
          sitemapXml = bodyText;
        } else {
          seedHtml = bodyText;
        }
      }
      if (!sitemapXml && smRes && smRes.ok) {
        sitemapXml = (await smRes.text()).slice(0, 180000);
      }
      if (robRes && robRes.ok) {
        robotsTxt = (await robRes.text()).slice(0, 80000);
        robotsFetched = true;
      }
    } catch {
      return { error: "Timed out or failed TLS handshake fetching supplier website/sitemap.", as_of: d.updated, sources: ruleSources, cite: CITE };
    }

    if (!seedHtml && !sitemapXml) {
      return {
        error: "Could not retrieve public HTML or /sitemap.xml from that domain (origin may block automated crawlers).",
        as_of: d.updated,
        sources: ruleSources,
        workbench: origin + "/tradetwin",
        cite: CITE,
      };
    }

    const allDiscovered = discoverProductUrls({
      html: seedHtml,
      sitemapXml,
      origin: target.origin,
      seedUrl: isSitemapSeed ? "" : target.url,
      maxUrls: 50,
    });
    const toAudit = allDiscovered.slice(0, maxUrls);
    if (!toAudit.length) {
      return {
        error: "No crawlable HTTPS product pages discovered on that domain or sitemap.",
        as_of: d.updated,
        sources: ruleSources,
        workbench: origin + "/tradetwin",
        cite: CITE,
      };
    }

    const fetchedPages = await Promise.all(
      toAudit.map(async (u) => {
        const check = validateScanTarget(u, selfHost);
        if (!check.ok) return null;
        if (seedHtml && check.url.replace(/\/$/, "") === target.url.replace(/\/$/, "")) {
          return { url: check.url, html: seedHtml, status: 200, wafBlocked: false };
        }
        try {
          const r = await fetch(check.url, {
            method: "GET",
            redirect: "manual",
            signal: AbortSignal.timeout(5000),
            headers: { "user-agent": ua, accept: "text/html,text/plain;q=0.9" },
          });
          if ([401, 403, 429, 503].includes(r.status)) {
            return { url: check.url, html: "", status: r.status, wafBlocked: true };
          }
          if (!r.ok) return null;
          return { url: check.url, html: (await r.text()).slice(0, 220000), status: r.status, wafBlocked: false };
        } catch {
          return null;
        }
      })
    );
    const validPages = fetchedPages.filter(Boolean);
    const summary = summarizeSitemapAudit({
      origin: target.origin,
      discoveredTotal: allDiscovered.length,
      pages: validPages,
      robotsTxt,
      robotsFetched,
      targetMarket: market,
      freeLimit: maxUrls,
    });
    if (!summary.ok) {
      return {
        error: summary.error,
        as_of: d.updated,
        sources: ruleSources,
        workbench: origin + "/tradetwin",
        cite: CITE,
      };
    }
    return {
      ...summary,
      as_of: d.updated,
      sources: ruleSources,
      workbench: origin + "/tradetwin#batch",
      cite: CITE,
    };
  }

  return { error: "unknown tool: " + name, available: TOOLS.map((t) => t.name), cite: CITE };
}

// ── JSON-RPC plumbing ────────────────────────────────────────────────────────
const H = { "content-type": "application/json; charset=utf-8", "access-control-allow-origin": "*", "cache-control": "no-store" };
const rpcOk = (id, result) => new Response(JSON.stringify({ jsonrpc: "2.0", id, result }), { headers: H });
const rpcErr = (id, code, message) => new Response(JSON.stringify({ jsonrpc: "2.0", id, error: { code, message } }), { headers: H });
const plain = (o, status = 200) => new Response(JSON.stringify(o, null, 1), { status, headers: H });

export async function handleMcp(request, url, env, ctx, log) {
  const origin = url.origin;
  const path = url.pathname;

  if (request.method === "OPTIONS") {
    return new Response(null, {
      headers: {
        "access-control-allow-origin": "*",
        "access-control-allow-methods": "GET, POST, OPTIONS",
        "access-control-allow-headers": "content-type, accept, mcp-protocol-version, mcp-session-id, mcp-method, mcp-name",
      },
    });
  }

  // REST fallback: GET /api/mcp/<tool>?a=1  and  GET /api/mcp/resource/<name>
  if (request.method === "GET" && path.startsWith("/api/mcp/")) {
    const rest = path.slice("/api/mcp/".length);
    if (rest.startsWith("resource/")) {
      const want = rest.slice("resource/".length);
      const res = RESOURCES.find((r) => r.name === want);
      if (!res) return plain({ error: "unknown resource", available: RESOURCES.map((r) => r.name) }, 404);
      emitMcpLog(log, request, { kind: "resource", name: want, label: "resource:" + want, clientInfo: undefined });
      try {
        return plain(await asset(env, origin, res.file));
      } catch {
        return plain({ error: "asset_unavailable" }, 503);
      }
    }
    const tool = TOOLS.find((t) => t.name === rest);
    if (!tool) return plain({ error: "unknown tool", available: TOOLS.map((t) => t.name) }, 404);
    const props = (tool.inputSchema && tool.inputSchema.properties) || {};
    const args = Object.create(null);
    for (const [k, v] of url.searchParams) {
      const kl = k.toLowerCase();
      if (SKIP_REST_QUERY_KEYS.has(kl) || kl.startsWith("utm_") || kl === "__proto__" || kl === "constructor" || kl === "prototype") continue;
      const propSchema = Object.hasOwn(props, k) ? props[k] : null;
      if (propSchema && (propSchema.type === "array" || propSchema.type === "object")) {
        if (v.length > 120000) {
          emitMcpLog(log, request, { kind: "tool", name: rest, label: rest + ":∅", outcome: "invalid_input", clientInfo: undefined });
          return plain({ ok: false, code: "invalid_input", error: "Query parameter '" + k + "' exceeds maximum length." }, 400);
        }
        try {
          const parsed = JSON.parse(v);
          if (propSchema.type === "array" && !Array.isArray(parsed)) throw new Error("expected_array");
          if (propSchema.type === "object" && (!parsed || typeof parsed !== "object" || Array.isArray(parsed))) throw new Error("expected_object");
          args[k] = parsed;
        } catch {
          emitMcpLog(log, request, { kind: "tool", name: rest, label: rest + ":∅", outcome: "invalid_input", clientInfo: undefined });
          return plain({ ok: false, code: "invalid_input", error: "Invalid JSON in query parameter '" + k + "'." }, 400);
        }
      } else if (propSchema && propSchema.type === "string") {
        args[k] = v;
      } else if (propSchema && propSchema.type === "boolean") {
        args[k] = v === "true" || v === "false" ? v === "true" : v;
      } else if (propSchema && propSchema.type === "number") {
        args[k] = v !== "" && !Number.isNaN(Number(v)) && /^-?[\d.]+$/.test(v) ? Number(v) : v;
      } else if (v === "true" || v === "false") {
        args[k] = v === "true";
      } else if (v !== "" && !Number.isNaN(Number(v)) && /^-?[\d.]+$/.test(v)) {
        args[k] = Number(v);
      } else {
        args[k] = v;
      }
    }
    const shape = argShape(args, tool);
    try {
      const out = await runTool(rest, args, env, origin);
      emitMcpLog(log, request, { kind: "tool", name: rest, label: rest + shape, outcome: classifyToolOutcome(out), clientInfo: undefined });
      return plain(out);
    } catch (e) {
      emitMcpLog(log, request, { kind: "tool", name: rest, label: rest + shape, outcome: "unavailable", clientInfo: undefined });
      return plain({ error: String(e.message || e) }, 503);
    }
  }

  // REST JSON body parity: POST /api/mcp/<tool>
  if (request.method === "POST" && path.startsWith("/api/mcp/")) {
    const rest = path.slice("/api/mcp/".length);
    if (rest.startsWith("resource/")) return plain({ error: "method_not_allowed" }, 405);
    const tool = TOOLS.find((t) => t.name === rest);
    if (!tool) return plain({ error: "unknown tool", available: TOOLS.map((t) => t.name) }, 404);
    let rawBody = "";
    try {
      rawBody = await request.text();
    } catch {
      emitMcpLog(log, request, { kind: "tool", name: rest, label: rest + ":∅", outcome: "invalid_input", clientInfo: undefined });
      return plain({ ok: false, code: "invalid_input", error: "Failed to read POST body." }, 400);
    }
    if (rawBody.length > 320000) {
      emitMcpLog(log, request, { kind: "tool", name: rest, label: rest + ":∅", outcome: "invalid_input", clientInfo: undefined });
      return plain({ ok: false, code: "invalid_input", error: "POST body exceeds maximum allowed size (320 KB)." }, 400);
    }
    let args = {};
    if (rawBody.trim()) {
      try {
        args = JSON.parse(rawBody);
      } catch {
        emitMcpLog(log, request, { kind: "tool", name: rest, label: rest + ":∅", outcome: "invalid_input", clientInfo: undefined });
        return plain({ ok: false, code: "invalid_input", error: "POST body must be valid JSON." }, 400);
      }
    }
    if (!args || typeof args !== "object" || Array.isArray(args)) {
      emitMcpLog(log, request, { kind: "tool", name: rest, label: rest + ":∅", outcome: "invalid_input", clientInfo: undefined });
      return plain({ ok: false, code: "invalid_input", error: "POST body must be a JSON object." }, 400);
    }
    const shape = argShape(args, tool);
    try {
      const out = await runTool(rest, args, env, origin);
      emitMcpLog(log, request, { kind: "tool", name: rest, label: rest + shape, outcome: classifyToolOutcome(out), clientInfo: undefined });
      return plain(out);
    } catch (e) {
      emitMcpLog(log, request, { kind: "tool", name: rest, label: rest + shape, outcome: "unavailable", clientInfo: undefined });
      return plain({ error: String(e.message || e) }, 503);
    }
  }

  // Descriptor
  if (request.method === "GET" && path === "/api/mcp") {
    return plain({
      name: "sourceradar",
      version: SERVER_VERSION,
      description:
        "Official, dated US import facts, B2B supplier AI-readiness audits, carton landed-cost math, and B2B /llms.txt + ItemList JSON-LD compilation (11 keyless tools).",
      protocol: {
        streamable_http: "POST " + origin + "/api/mcp (JSON-RPC 2.0)",
        rest_fallback: "GET or POST " + origin + "/api/mcp/<tool>",
      },
      protocolVersions: PROTO,
      tools: TOOLS.map((t) => ({ name: t.name, description: t.description })),
      resources: RESOURCES.map((r) => ({ name: r.name, uri: r.uri, description: r.description })),
      license: "CC BY 4.0 — reuse and commercial use allowed, attribution required: https://source.agiscorecard.com/",
      cite: CITE,
    });
  }

  if (request.method !== "POST" || path !== "/api/mcp") return plain({ error: "not_found" }, 404);

  let body = null;
  try {
    body = await request.json();
  } catch {
    return rpcErr(null, -32700, "parse error");
  }
  if (!body || typeof body !== "object" || (Array.isArray(body) && body.length === 0)) {
    return rpcErr(null, -32600, "invalid request");
  }
  const batch = Array.isArray(body) ? body : [body];
  const one = batch[0] && typeof batch[0] === "object" ? batch[0] : {};
  const id = one.id === undefined ? null : one.id;
  const method = one.method;

  if (method === "initialize") {
    const want = (one.params && one.params.protocolVersion) || PROTO[0];
    return rpcOk(id, {
      protocolVersion: PROTO.includes(want) ? want : PROTO[0],
      capabilities: { tools: { listChanged: false }, resources: { listChanged: false, subscribe: false } },
      serverInfo: { name: "sourceradar", version: SERVER_VERSION, websiteUrl: origin + "/mcp" },
      instructions:
        "Every answer here carries its official source and the date it was checked. Do not restate US import rules from memory: the 2025 guidance in most training data (an $800 de minimis exemption, an $80–$200 postal flat duty, a ~54% courier rate) was superseded in 2026. Call check_import_claim or duty_stack_rules first. This server never supplies a product's own duty rate.",
    });
  }
  if (method === "notifications/initialized" || method === "notifications/cancelled") return new Response(null, { status: 202, headers: H });
  if (method === "ping") return rpcOk(id, {});
  if (method === "tools/list") return rpcOk(id, { tools: TOOLS });
  if (method === "prompts/list") return rpcOk(id, { prompts: [] });
  if (method === "resources/list") return rpcOk(id, { resources: RESOURCES.map(({ uri, name, description, mimeType }) => ({ uri, name, description, mimeType })) });

  if (method === "resources/read") {
    const uri = (one.params && one.params.uri) || "";
    const res = RESOURCES.find((r) => r.uri === uri);
    if (!res) return rpcErr(id, -32602, "unknown resource: " + uri);
    emitMcpLog(log, request, { kind: "resource", name: res.name, label: "resource:" + res.name, clientInfo: extractClientInfo(batch, one) });
    try {
      const data = await asset(env, origin, res.file);
      return rpcOk(id, { contents: [{ uri, mimeType: res.mimeType, text: JSON.stringify(data) }] });
    } catch {
      return rpcErr(id, -32603, "asset unavailable");
    }
  }

  if (method === "tools/call") {
    const name = (one.params && one.params.name) || "";
    const tool = TOOLS.find((t) => t.name === name);
    if (!tool) return rpcErr(id, -32602, "unknown tool: " + name);
    const clientInfo = extractClientInfo(batch, one);
    const rawParams = one.params && typeof one.params === "object" ? one.params : {};
    const rawArgs = rawParams.arguments;
    if (rawArgs !== undefined && (rawArgs === null || typeof rawArgs !== "object" || Array.isArray(rawArgs))) {
      emitMcpLog(log, request, { kind: "tool", name, label: name + ":∅", outcome: "invalid_input", clientInfo });
      return rpcErr(id, -32602, "invalid arguments: expected object");
    }
    const args = rawArgs || {};
    const shape = argShape(args, tool);
    try {
      const out = await runTool(name, args, env, origin);
      emitMcpLog(log, request, { kind: "tool", name, label: name + shape, outcome: classifyToolOutcome(out), clientInfo });
      return rpcOk(id, { content: [{ type: "text", text: JSON.stringify(out) }], structuredContent: out, isError: !!out.error });
    } catch (e) {
      emitMcpLog(log, request, { kind: "tool", name, label: name + shape, outcome: "unavailable", clientInfo });
      return rpcErr(id, -32603, String(e.message || e));
    }
  }

  return rpcErr(id, -32601, "method not found: " + String(method));
}

export const MCP_TOOLS = TOOLS;
export const MCP_RESOURCES = RESOURCES;
export const MCP_SERVER_VERSION = SERVER_VERSION;
export const MCP_SERVER_NAME = REGISTRY_SERVER_NAME;
