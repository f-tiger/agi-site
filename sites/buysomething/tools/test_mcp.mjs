// SourceRadar MCP 单测:用真 worker + 假 D1 + 磁盘静态资源跑完整协议。
// node sites/buysomething/tools/test_mcp.mjs   (部署闸门里跑;任何断言失败即红)
//
// 断言的是三条红线的形状,不是「有响应就行」:
//   ① 零编造:缺 hts_base_rate_pct 必须报错并指向官方表,绝不给一个默认税率;
//   ② 每条结果带 sources/as_of;
//   ③ 输出里永远没有联盟或跟踪参数(这页的读者是 agent,污染它等于污染引用)。
import { readFile } from "node:fs/promises";
import path from "node:path";
import { DatabaseSync } from "node:sqlite";
import { fileURLToPath } from "node:url";
import worker, { mcpUsageResponse } from "../worker.js";

const SITE = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "site");
const rows = [];
const subsRows = [];
const uaAuditRows = [];
const env = {
  EV: {
    prepare(sql) {
      return {
        sql,
        bind(...a) {
          this.args = a;
          return this;
        },
        async run() {
          if (/INSERT INTO ev\b/i.test(this.sql)) rows.push(this.args);
          else if (/INSERT OR IGNORE INTO subs\b/i.test(this.sql)) subsRows.push(this.args);
          else if (/INSERT INTO ua_audit\b/i.test(this.sql)) uaAuditRows.push(this.args);
          return {};
        },
        async first() {
          return null;
        },
        async all() {
          // /api/pulse 的两条查询:AI 引荐(这里不关心)与机器面分类(这里是被测对象)。
          if (/FROM ev WHERE name='mcp_call'/.test(this.sql)) {
            return {
              results: [
                { ua: "buysomething-deploy-selfcheck-bot (+ci)", n: 45, d: 4, args: 45, shapes: 6 },
                { ua: "curl/8.5.0", n: 13, d: 4, args: 12, shapes: 5 },
                { ua: "rokmcp-collector/0.2 (+https://rokmcp.com/bot)", n: 7, d: 7, args: 0, shapes: 1 },
                { ua: "SaSame-MCP-Audit/0.1", n: 7, d: 7, args: 0, shapes: 1 },
                { ua: "Claude/1.0 (+desktop)", n: 11, d: 6, args: 11, shapes: 8 },
                { ua: "replayer/1.0 (+scheduled)", n: 40, d: 20, args: 40, shapes: 3 },
              ],
            };
          }
          return { results: [] };
        },
      };
    },
  },
  ASSETS: {
    async fetch(req) {
      let p = new URL(req.url).pathname;
      if (p === "/tradetwin") p = "/tradetwin.html";
      if (p === "/zh/tradetwin") p = "/zh/tradetwin.html";
      if (p === "/mcp") p = "/mcp.html";
      const ctype = p.endsWith(".html") ? "text/html; charset=utf-8" : "application/json";
      try {
        return new Response(await readFile(path.join(SITE, p)), { headers: { "content-type": ctype } });
      } catch {
        return new Response("no", { status: 404 });
      }
    },
  },
};
const ctx = {
  waitUntil(p) {
    if (p && p.catch) p.catch(() => {});
  },
};
const call = (p, init = {}) => worker.fetch(new Request("https://source.agiscorecard.com" + p, init), env, ctx);
const rpc = async (method, params, id = 1, extraHeaders = {}) =>
  (
    await call("/api/mcp", {
      method: "POST",
      headers: { "content-type": "application/json", ...extraHeaders },
      body: JSON.stringify({ jsonrpc: "2.0", id, method, params }),
    })
  ).json();

let n = 0;
const ok = (c, m) => {
  n++;
  if (!c) {
    console.error("FAIL " + n + ": " + m);
    process.exit(1);
  }
  console.log("ok   " + n + "  " + m);
};

// 1) descriptor & server.json / mcp.html manifest parity
const serverManifest = JSON.parse(await readFile(new URL("../server.json", import.meta.url), "utf8"));
const registryVersion = serverManifest.version;
ok(
  registryVersion === "1.4.0" && serverManifest.description.length <= 100 && serverManifest.name === "io.github.f-tiger/us-import-duty-facts",
  "server.json:v1.4.0 且 description <= 100 字符(" + serverManifest.description.length + " chars)"
);
const mcpHtml = await readFile(path.join(SITE, "mcp.html"), "utf8");
ok(
  mcpHtml.includes("v1.4.0") &&
    mcpHtml.includes("12 keyless tools") &&
    mcpHtml.includes("The twelve tools") &&
    mcpHtml.includes("compile_b2b_llms_pack") &&
    mcpHtml.includes("audit_supplier_sitemap") &&
    !mcpHtml.includes("MCP server v1.3") &&
    !mcpHtml.includes("The eleven tools") &&
    !/five tools/i.test(mcpHtml),
  "site/mcp.html:已同步 v1.4.0 / 12 个工具 / audit_supplier_sitemap,零陈旧 5/10/11 工具漂移"
);
const d = await (await call("/api/mcp")).json();
ok(
  d.tools.length === 12 &&
    d.version === registryVersion &&
    d.protocol.streamable_http.includes("/api/mcp") &&
    /GET or POST/.test(d.protocol.rest_fallback),
  "GET /api/mcp 描述符:12 个工具 + v1.4.0 + JSON-RPC 与 GET/POST REST 调用方式"
);

// 2) initialize
const init = await rpc("initialize", { protocolVersion: "2025-06-18" });
ok(
  init.result.protocolVersion === "2025-06-18" &&
    /800/.test(init.result.instructions) &&
    init.result.serverInfo.name === "sourceradar" &&
    init.result.serverInfo.version === registryVersion,
  "initialize:协议版本回显 + instructions 点名过期的 $800 口径"
);

// 3) tools/list
const list = await rpc("tools/list", {});
ok(
  list.result.tools.length === 12 &&
    list.result.tools.some((t) => t.name === "compile_b2b_llms_pack") &&
    list.result.tools.some((t) => t.name === "audit_supplier_sitemap") &&
    list.result.tools.every((t) => t.description && t.inputSchema),
  "tools/list:12 个工具(含 compile_b2b_llms_pack 与 audit_supplier_sitemap)都有描述与 schema"
);

// 4) landed_cost 算术逐项可核对
const lc = await rpc("tools/call", {
  name: "landed_cost",
  arguments: { goods_value_usd: 1000, freight_insurance_usd: 100, hts_base_rate_pct: 2.5, section_301_pct: 25, ocean_entry: true },
});
const r = lc.result.structuredContent;
ok(
  r.duties_usd === 275 && r.fees_usd.mpf === 33 && r.fees_usd.hmf === 1.25 && r.landed_total_usd === 1409.25 && r.effective_rate_on_goods_pct === 30.93,
  "landed_cost:275 关税 + MPF 下限 33 + HMF 1.25 → 1409.25,逐项可核对"
);
ok(
  Array.isArray(r.sources) && r.sources.length >= 7 && r.as_of && r.assumptions.some((a) => /de minimis/i.test(a)),
  "landed_cost:带 7 条规则来源、as_of,并写明不适用 de minimis"
);

// 5) 零编造:没有税率就拒绝
const noRate = await rpc("tools/call", { name: "landed_cost", arguments: { goods_value_usd: 1000 } });
ok(
  noRate.result.isError === true &&
    /never guesses/.test(noRate.result.structuredContent.error) &&
    noRate.result.structuredContent.how_to_get_it.join(" ").includes("hts.usitc.gov"),
  "零编造:缺 hts_base_rate_pct 直接报错并指向官方表"
);

// 6) 事实核查
const claim = await rpc("tools/call", { name: "check_import_claim", arguments: { claim: "anything under $800 is duty free, right?" } });
const m = claim.result.structuredContent.matched;
ok(
  m.length >= 1 && /false since 2026-06-24/.test(m[0].verdict) && m[0].sources[0].includes("federalregister.gov"),
  "check_import_claim:$800 口径判 false(2026-06-24)并带联邦公报来源"
);
const unknown = await rpc("tools/call", { name: "check_import_claim", arguments: { claim: "does Mars charge VAT" } });
ok(
  unknown.result.structuredContent.matched.length === 0 && /only fact-checks/.test(unknown.result.structuredContent.verdict),
  "check_import_claim:没有记录的说法如实说没有,不硬答"
);

// 7) 召回只给官方 URL
const rc = await rpc("tools/call", { name: "recall_check", arguments: {} });
const items = rc.result.structuredContent.categories.flatMap((c) => c.items);
ok(
  rc.result.structuredContent.categories.length >= 1 &&
    items.length >= 1 &&
    items.every((i) => {
      try {
        const u = new URL(i.url);
        return u.protocol === "https:" && ["www.cpsc.gov", "cpsc.gov"].includes(u.hostname);
      } catch {
        return false;
      }
    }),
  "recall_check:只回官方 cpsc.gov 记录(" + items.length + " 条)"
);

// 8) HTS 护照
const dp = await rpc("tools/call", { name: "duty_passport", arguments: { pick: "pet-fountain" } });
ok(
  dp.result.structuredContent.passport.candidate_htsno && /classification ruling/.test(dp.result.structuredContent.disclaimer),
  "duty_passport:给候选税号,同时声明这不是归类裁定"
);

// 9) REST 兜底(实测第三方采集器走的是这条) + 字符串带方括号不误触发 JSON 解析
const rest = await (await call("/api/mcp/duty_stack_rules?part=fees")).json();
ok(rest.fees.mpf.rate_pct === 0.3464 && !rest.rules, "REST 兜底:/api/mcp/duty_stack_rules?part=fees 只回费率");
const restBracketClaim = await (await call("/api/mcp/check_import_claim?claim=" + encodeURIComponent("[under $800 is duty free]"))).json();
ok(
  Array.isArray(restBracketClaim.matched) && restBracketClaim.matched.length >= 1,
  "REST GET schema-guided 解析:string 型参数 ?claim=[under $800...] 保持原字符串不抛 JSON 400"
);
const restUnknown = await call("/api/mcp/nope");
ok(restUnknown.status === 404, "REST 兜底:未知工具 GET 404");

// 10) 资源
const res = await rpc("resources/read", { uri: "sourceradar://official-recalls" });
ok(JSON.parse(res.result.contents[0].text).sources.cpsc.includes("saferproducts.gov"), "resources/read:召回资源可读且指明官方 API");

// 11) 未知方法与未知工具
const bad = await rpc("tools/call", { name: "sell_me_something", arguments: {} });
ok(bad.error && bad.error.code === -32602, "未知工具 → JSON-RPC -32602");
const badm = await rpc("tools/frobnicate", {});
ok(badm.error && badm.error.code === -32601, "未知方法 → JSON-RPC -32601");

// 11b) Section 301 阶梯:只给阶梯与定义清单的 note,绝不断言某个税号被覆盖
const lad = await rpc("tools/call", { name: "section_301_ladder", arguments: { rate_pct: 100 } });
const L = lad.result.structuredContent;
ok(
  L.count >= 1 &&
    L.ladder.every((x) => x.additional_rate_pct === 100) &&
    /does not assert membership/.test(L.coverage_disclaimer) &&
    L.ustr_lists.includes("ustr.gov"),
  "section_301_ladder:按税率过滤得到 " + L.count + " 条,且明说不判定清单归属"
);
const lad31 = await rpc("tools/call", { name: "section_301_ladder", arguments: { note: "31" } });
ok(
  lad31.result.structuredContent.ladder.every((x) => /2024/.test(x.programme)) &&
    lad31.result.structuredContent.ladder.some((x) => x.effective_from === "September 27, 2024"),
  "section_301_ladder:note=31 只回 2024-09-27 那批加征"
);
const dpNote = await rpc("tools/call", { name: "duty_passport", arguments: { pick: "pet-fountain" } });
ok(/section_301_ladder/.test(dpNote.result.structuredContent.section_301_note), "duty_passport:基础税率旁边指向 301 阶梯,不再是死胡同");

// 11c) 规则变更雷达:since 过滤 + 范围声明必须随结果一起给出
const rc1 = await rpc("tools/call", { name: "import_rule_changes", arguments: { matched_in: "title_or_abstract", limit: 5 } });
const RC = rc1.result.structuredContent;
ok(
  RC.count >= 1 &&
    RC.changes.every((c) => c.matched_in === "title_or_abstract" && c.url.includes("federalregister.gov")) &&
    /antidumping/i.test(RC.out_of_scope),
  "import_rule_changes:标题/摘要命中 " + RC.count + " 条,全部官方链接,且随结果带「什么不在范围内」"
);
const rc2 = await rpc("tools/call", { name: "import_rule_changes", arguments: { since: "2099-01-01" } });
ok(rc2.result.structuredContent.count === 0, "import_rule_changes:since 在未来 → 0 条,不回退成「给你看点别的」");
ok(
  RC.stable.incremental.includes("since=YYYY-MM-DD") && RC.stable.snapshot.endsWith("/import-rule-changes.json") && /CC BY 4.0/.test(RC.license),
  "import_rule_changes:带稳定路径承诺与许可(被写死进别人代码的前提)"
);

// 11d) CBP 裁定检索:用桩 fetch 跑,断言合成逻辑与失败路径(单测永不打网络)
const realFetch = globalThis.fetch;
globalThis.fetch = async () =>
  new Response(
    JSON.stringify({
      totalHits: 2,
      rulings: [
        {
          rulingNumber: "N313929",
          rulingDate: "2020-09-10T00:00:00",
          subject: "The tariff classification of an LED face mask cover from China",
          categories: "Classification",
          tariffs: "8543.70.9960, 9903.88.02",
          operationallyRevoked: false,
          revokedBy: [],
          modifiedBy: [],
        },
        {
          rulingNumber: "OLD123",
          rulingDate: "1999-01-01T00:00:00",
          subject: "revoked example",
          categories: "Classification",
          tariffs: "6307.90.9870",
          operationallyRevoked: true,
          revokedBy: ["X1"],
          modifiedBy: [],
        },
      ],
    }),
    { headers: { "content-type": "application/json" } }
  );
const cr = await rpc("tools/call", { name: "classification_rulings", arguments: { query: "LED face mask", limit: 2 } });
const CR = cr.result.structuredContent;
const first = CR.rulings[0];
ok(
  first.ruling === "N313929" &&
    first.url === "https://rulings.cbp.gov/ruling/N313929" &&
    first.hts_codes_assigned.length === 2 &&
    first.chapter_99_headings[0].heading === "9903.88.02" &&
    first.chapter_99_headings[0].additional_rate_pct === 25,
  "classification_rulings:裁定里的 9903 号自动接上 301 阶梯(" + first.chapter_99_headings[0].rate_text + ")"
);
ok(CR.rulings[1].revoked === true && /not a ruling on your product/i.test(CR.disclaimer), "classification_rulings:被撤销的裁定标出来,并声明这不是对你货物的裁定");
globalThis.fetch = async () => {
  throw new Error("network down");
};
const crFail = await rpc("tools/call", { name: "classification_rulings", arguments: { query: "plush toy" } });
ok(
  /not answering/.test(crFail.result.structuredContent.error) && crFail.result.structuredContent.upstream.includes("rulings.cbp.gov"),
  "classification_rulings:上游挂了就说挂了,并给官方检索入口,绝不编裁定"
);
globalThis.fetch = realFetch;

// 11e) TradeTwin B2B 供应商审计与外箱到岸核价工具:SSRF 防护 + 缺税率拒算 + sources/as_of 齐备
const supSsrf = await rpc("tools/call", { name: "audit_supplier_page", arguments: { url: "https://127.0.0.1/admin" } });
ok(supSsrf.result.isError === true && supSsrf.result.structuredContent.as_of, "audit_supplier_page:SSRF 私网地址直接拦截并带 as_of");
const supHtml = await rpc("tools/call", {
  name: "audit_supplier_page",
  arguments: {
    html: '<!doctype html><html><head><title>CNC 6061 Housing</title><script type="application/ld+json">{"@context":"https://schema.org","@type":"Product","name":"CNC Housing","sku":"CNC-1","offers":{"@type":"AggregateOffer","lowPrice":"5.0","highPrice":"6.0"}}</script></head><body><h1>CNC Housing</h1><p>ISO 9001:2015, MOQ 100 pcs, 24 pcs/ctn, 0.055 CBM</p><table><tr><th>Tol</th><td>±0.02 mm</td></tr></table></body></html>',
    product: "CNC 6061 Housing",
    market: "US",
  },
});
const SUP = supHtml.result.structuredContent;
ok(
  typeof SUP.overallScore === "number" && Array.isArray(SUP.checks) && SUP.checks.length === 6 && Array.isArray(SUP.sources) && SUP.sources.length >= 5,
  "audit_supplier_page:返回 6 维确定性评分 + 官方规则来源"
);

const b2bNoRate = await rpc("tools/call", {
  name: "b2b_carton_landed_cost",
  arguments: { qty: 200, fob_low_usd: 5, pcs_per_carton: 100, carton_l_cm: 50, carton_w_cm: 40, carton_h_cm: 25, carton_gw_kg: 10, destination: "US" },
});
ok(b2bNoRate.result.isError === true && /never guesses/.test(b2bNoRate.result.structuredContent.error), "b2b_carton_landed_cost:缺美国 HTS 基础税率立即拒算,不猜税率");
const b2bOk = await rpc("tools/call", {
  name: "b2b_carton_landed_cost",
  arguments: {
    qty: 200,
    fob_low_usd: 5,
    pcs_per_carton: 100,
    carton_l_cm: 50,
    carton_w_cm: 40,
    carton_h_cm: 25,
    carton_gw_kg: 10,
    destination: "US",
    mode: "ocean_lcl",
    hts_base_rate_pct: 2.5,
    section_301_pct: 25,
  },
});
const B2B = b2bOk.result.structuredContent;
ok(
  B2B.ok === true && B2B.dutyLow === 275 && B2B.feesLow === 34.25 && Array.isArray(B2B.sources) && B2B.as_of,
  "b2b_carton_landed_cost:外箱 CBM 与 2026 关税栈精确可核对并带 sources/as_of"
);

// 11f) Tool #11 compile_b2b_llms_pack:1–3 款免费编译(零编造税率/公差、XSS 转义、10 位 HTS 降级为 6 位、剥离跟踪参数)、4–50 款返回 3 款预览 + 39 USDT 升级引导、GET/POST 完全一致
const freePackArgs = {
  brand: "Apex Motion OEM",
  domain: "https://acme-motion-oem.org/catalog?utm_source=leak#top",
  skus: [
    {
      sku: "BS-1605-C5",
      name: "ISO 3408 C5 Ground Ball Screw </script> <!-- Assembly",
      fob_low_usd: 28.5,
      fob_high_usd: 32.0,
      moq: 50,
      lead_days: 18,
      hts_base_rate_pct: 3.8,
      hts_hint: "Binding ruling 8483.40.5010",
      page_url: "https://acme-motion-oem.org/products/bs-1605?utm_source=google&tag=aff20&ref=x&keep=1#spec",
      specs: { Accuracy: "ISO 3408 C5 (±18 um/300mm)", Material: "SCM415 Carburized" },
    },
    {
      sku: "dp",
      name: "Minimal Unrated Linear Rail Block",
      fob_low_usd: 14.0,
    },
  ],
};
const freePackRpc = await rpc("tools/call", { name: "compile_b2b_llms_pack", arguments: freePackArgs });
const FP = freePackRpc.result.structuredContent;
ok(
  freePackRpc.result.isError === false &&
    FP.ok === true &&
    FP.tier === "free" &&
    FP.compiled_count === 2 &&
    FP.domain === "https://acme-motion-oem.org" &&
    FP.rfq_email === undefined &&
    FP.item_list_json_ld["@type"] === "ItemList" &&
    FP.item_list_json_ld.numberOfItems === 2 &&
    FP.json_ld_script.includes("<\\/script>") &&
    FP.json_ld_script.includes("\\u003c!--") &&
    !FP.json_ld_script.includes("<!--") &&
    JSON.parse(FP.json_ld_script.replace(/^<script[^>]*>\n/, "").replace(/\n<\/script>$/, ""))["@type"] === "ItemList" &&
    !FP.json_ld_script.slice(35, -10).includes("</script>") &&
    /19 U\.S\.C\./.test(FP.hts_disclaimer) &&
    FP.hts_disclaimer.includes("https://hts.usitc.gov/") &&
    Array.isArray(FP.sources) &&
    FP.sources.length >= 5 &&
    Boolean(FP.as_of),
  "compile_b2b_llms_pack(1–3 SKU):返回免费层 /llms.txt + ItemList JSON-LD + RFC 8259 合规 XSS 转义 + 官方免责声明"
);
const item1 = FP.item_list_json_ld.itemListElement[0].item;
const item2 = FP.item_list_json_ld.itemListElement[1].item;
ok(
  item1.url === "https://acme-motion-oem.org/products/bs-1605?keep=1" &&
    item2.url === "https://acme-motion-oem.org/products/sku-dp" &&
    item2.offers.lowPrice === "14.00" &&
    item2.offers.highPrice === "14.00" &&
    !JSON.stringify(item2).includes("2.5%") &&
    !JSON.stringify(FP).includes("6061-T6") &&
    !JSON.stringify(FP).includes("sales@example-exporter.com") &&
    !JSON.stringify(FP).includes("8483.40.5010") &&
    JSON.stringify(item1).includes("8483.40"),
  "compile_b2b_llms_pack:零虚构默认税率/材质/邮箱/12%溢价,剥离跟踪参数,守护 'dp' slug,并将 10 位统计税号降级为 6 位参考"
);

const fourSkuArgs = {
  brand: "Apex Motion OEM",
  domain: "https://acme-motion-oem.org",
  skus: [1, 2, 3, 4].map((i) => ({ sku: `SKU-0${i}`, name: `Linear Guide Block ${i}`, fob_low_usd: 10 + i })),
};
const unlockReqRpc = await rpc("tools/call", { name: "compile_b2b_llms_pack", arguments: fourSkuArgs });
const UR = unlockReqRpc.result.structuredContent;
ok(
  unlockReqRpc.result.isError === true &&
    UR.ok === false &&
    UR.code === "batch_unlock_required" &&
    UR.submitted_sku_count === 4 &&
    UR.free_tier_limit === 3 &&
    UR.paid_batch_limit === 50 &&
    UR.preview.compiled_count === 3 &&
    UR.preview.truncated_count === 1 &&
    UR.preview.item_list_json_ld.numberOfItems === 3 &&
    UR.upgrade.price === "39 USDT" &&
    UR.upgrade.checkout_url === "https://source.agiscorecard.com/tradetwin#batch",
  "compile_b2b_llms_pack(4–50 SKU):isError=true 返回确定性前 3 款预览 + 39 USDT /tradetwin#batch 升级指引"
);

const emptySkusRpc = await rpc("tools/call", {
  name: "compile_b2b_llms_pack",
  arguments: { brand: "Apex", domain: "https://acme-motion-oem.org", skus: [] },
});
const over50SkusRpc = await rpc("tools/call", {
  name: "compile_b2b_llms_pack",
  arguments: {
    brand: "Apex",
    domain: "https://acme-motion-oem.org",
    skus: Array.from({ length: 51 }, (_, i) => ({ sku: `S-${i + 1}`, name: `Part ${i + 1}`, fob_low_usd: 5 })),
  },
});
const ssrfDomainRpc = await rpc("tools/call", {
  name: "compile_b2b_llms_pack",
  arguments: { brand: "Apex", domain: "https://127.0.0.1", skus: [{ sku: "S1", name: "Part", fob_low_usd: 5 }] },
});
const amznUrlRpc = await rpc("tools/call", {
  name: "compile_b2b_llms_pack",
  arguments: {
    brand: "Apex",
    domain: "https://acme-motion-oem.org",
    skus: [{ sku: "S1", name: "Part", fob_low_usd: 5, page_url: "https://amzn.to/3xyz" }],
  },
});
ok(
  emptySkusRpc.result.isError === true &&
    emptySkusRpc.result.structuredContent.code === "invalid_input" &&
    over50SkusRpc.result.isError === true &&
    over50SkusRpc.result.structuredContent.code === "max_batch_exceeded" &&
    over50SkusRpc.result.structuredContent.submitted_sku_count === 51 &&
    ssrfDomainRpc.result.isError === true &&
    ssrfDomainRpc.result.structuredContent.code === "invalid_input" &&
    amznUrlRpc.result.isError === true &&
    amznUrlRpc.result.structuredContent.code === "invalid_input",
  "compile_b2b_llms_pack 边界校验:0 款 / 51 款 / SSRF 私网域名 / 亚马逊联盟短链全部确定性拦截"
);

const parityPayload = {
  brand: "1688",
  domain: "https://precision-oem.org",
  skus: [{ sku: "P-100", name: "SS316L Brazed Plate Exchanger", fob_low_usd: 42.5, moq: 20 }],
};
const postPackRes = await call("/api/mcp/compile_b2b_llms_pack", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify(parityPayload),
});
const postPackRest = await postPackRes.json();
const getPackRes = await call(
  "/api/mcp/compile_b2b_llms_pack?brand=" +
    encodeURIComponent(parityPayload.brand) +
    "&domain=" +
    encodeURIComponent(parityPayload.domain) +
    "&skus=" +
    encodeURIComponent(JSON.stringify(parityPayload.skus))
);
const getPackRest = await getPackRes.json();
ok(
  postPackRes.status === 200 &&
    getPackRes.status === 200 &&
    postPackRest.ok === true &&
    postPackRest.brand === "1688" &&
    getPackRest.brand === "1688" &&
    postPackRest.llms_txt === getPackRest.llms_txt &&
    JSON.stringify(postPackRest.item_list_json_ld) === JSON.stringify(getPackRest.item_list_json_ld),
  "REST GET 与 POST /api/mcp/compile_b2b_llms_pack 完全一致(且纯数字字符串 brand=1688 不被误转 Number)"
);

const badGetJsonRes = await call("/api/mcp/compile_b2b_llms_pack?brand=Apex&domain=https://acme.org&skus=not-json");
const badPostJsonRes = await call("/api/mcp/compile_b2b_llms_pack", { method: "POST", body: "{broken" });
const badPostArrayRes = await call("/api/mcp/compile_b2b_llms_pack", { method: "POST", body: "[1,2,3]" });
const unknownPostToolRes = await call("/api/mcp/nope", { method: "POST", body: "{}" });
ok(
  badGetJsonRes.status === 400 &&
    badPostJsonRes.status === 400 &&
    badPostArrayRes.status === 400 &&
    unknownPostToolRes.status === 404,
  "REST 容错:非法 ?skus JSON / 非法 POST JSON / 数组 POST 体 → 400,未知 POST 工具 → 404"
);

// 12) 输出里永远没有联盟/跟踪参数
const all = JSON.stringify([d, init, list, lc, claim, rc, dp, rest, res, lad, lad31, rc1, cr, supHtml, b2bOk, freePackRpc, unlockReqRpc, postPackRest, getPackRest]);
const dirty = [/[?&]tag=/, /[?&]ref=/, /[?&]utm_/, /amzn\.to/, /amazon\.[a-z.]+\/(dp|s\?)/, /\/dp(?:\/|$|\?)/].filter((re) => re.test(all));
ok(dirty.length === 0, "全部 11 个工具输出零联盟/跟踪参数(命中:" + dirty.length + ")");

// 13) 每次调用都落一行 mcp_call + 工具调用落一行 mcp_tool_*
ok(rows.length >= 10, "每次工具/资源调用都记录了遥测(" + rows.length + " 行)");
const mcpCallLabels = rows.filter((r) => r[0] === "mcp_call").map((r) => String(r[1] || ""));
ok(
  mcpCallLabels.includes("landed_cost:goods_value_usd") || mcpCallLabels.some((l) => l.startsWith("landed_cost:goods_value_usd")),
  "调用形状只记参数名:" + mcpCallLabels.filter((l) => l.startsWith("landed_cost")).join(" | ")
);
ok(mcpCallLabels.some((l) => l.endsWith(":∅")), "空参数调用记成 ∅(采集器的形状)");
ok(!mcpCallLabels.some((l) => /1000|2\.5|\btrue\b/.test(l)), "参数值永不落库(标签里没有 1000 / 2.5 / true)");

// 13b) argShape 严格按 inputSchema.properties 白名单过滤,未知私有键名与客户 SKU/品牌/域名/价格 0 泄漏
const beforePriv = rows.length;
await rpc("tools/call", {
  name: "compile_b2b_llms_pack",
  arguments: {
    brand: "PrivateBrandXYZ",
    domain: "https://private-oem-domain.org",
    skus: [{ sku: "PRIV-SKU-777", name: "Confidential Part", fob_low_usd: 19.87 }],
    secret_api_key: "sk-live-999",
    internal_customer_id: "cust_42",
  },
});
const privAdded = rows.slice(beforePriv);
const privDump = JSON.stringify(privAdded);
ok(
  privAdded.length === 2 &&
    privAdded[0][0] === "mcp_call" &&
    privAdded[0][1] === "compile_b2b_llms_pack:brand,domain,skus" &&
    privAdded[1][0] === "mcp_tool_completed" &&
    privAdded[1][1] === "tool:compile_b2b_llms_pack" &&
    !privDump.includes("PrivateBrandXYZ") &&
    !privDump.includes("private-oem-domain") &&
    !privDump.includes("PRIV-SKU-777") &&
    !privDump.includes("19.87") &&
    !privDump.includes("secret_api_key") &&
    !privDump.includes("sk-live-999"),
  "argShape 白名单隔离:未知私有字段名与客户品牌/域名/SKU/价格 0 落库"
);

// 14) 机器面分类:自检与裸 curl 都不算需求,只有 other 档带参数的才算
const pulse = await (await call("/api/pulse")).json();
const M = pulse.mcp;
ok(
  M.calls === 123 && M.ci === 45 && M.operator === 13 && M.indexer === 14 && M.other === 51,
  "pulse.mcp 分类:ci 45 / operator(裸 curl)13 / indexer 14 / other 51"
);
ok(M.with_args === 51 && M.callers === 2, "pulse.mcp:with_args 只数 other 档,采集器的空参数与自检都不计入");
ok(M.demand_callers === 1, "需求调用方只认参数形状够多样的那个(重放者 40 次/20 天但只有 3 种形状,不算)");
ok(!JSON.stringify(pulse).includes("rokmcp") && !JSON.stringify(pulse).includes("SaSame"), "pulse 永不回 UA 字符串(采集器 UA 里出现过联系邮箱)");

// 15) 部署自检自己的调用不落库;真实客户端双写 mcp_call + mcp_tool_completed
const before = rows.length;
await worker.fetch(
  new Request("https://source.agiscorecard.com/api/mcp/duty_stack_rules", {
    headers: { "user-agent": "buysomething-deploy-selfcheck-bot (+ci; classified as bot by design)" },
  }),
  env,
  ctx
);
ok(rows.length === before, "部署自检的 MCP 调用 0 落库(不污染 mcp_call 与 mcp_tool_*)");

const before2 = rows.length;
await worker.fetch(
  new Request("https://source.agiscorecard.com/api/mcp/duty_stack_rules", { headers: { "user-agent": "Claude/1.0" } }),
  env,
  ctx
);
const claudeAdded = rows.slice(before2);
ok(
  claudeAdded.length === 2 &&
    claudeAdded[0][0] === "mcp_call" &&
    claudeAdded[0][1] === "duty_stack_rules:∅" &&
    claudeAdded[1][0] === "mcp_tool_completed" &&
    claudeAdded[1][1] === "tool:duty_stack_rules" &&
    claudeAdded[1][4] === "" &&
    claudeAdded[1][5] === "user_agent:claude" &&
    claudeAdded[1][6] === "",
  "真实客户端调用双写兼容:mcp_call 保持旧口径 + mcp_tool_completed 记录 user_agent:claude(零原始 UA/国家)"
);

// 15b) 完整隐私/QA/探针豁免矩阵(0 行写入) + SentinelOracle 403 opt-out
const beforeExcl = rows.length;
const exclusionRequests = [
  ["/api/mcp/duty_stack_rules", { headers: { "user-agent": "Claude/1.0", dnt: "1" } }],
  ["/api/mcp/duty_stack_rules", { headers: { "user-agent": "Claude/1.0", "sec-gpc": "1" } }],
  ["/api/mcp/duty_stack_rules", { headers: { "user-agent": "Claude/1.0", "x-probe": "1" } }],
  ["/api/mcp/duty_stack_rules", { headers: { "user-agent": "Claude/1.0", "x-probe": "fleet-mcp-registration" } }],
  ["/api/mcp/duty_stack_rules", { headers: { "user-agent": "FleetAnalyticsProbe/1.0" } }],
  ["/api/mcp/duty_stack_rules", { headers: { "user-agent": "fleet-analytics-probe/1.0" } }],
  ["/api/mcp/duty_stack_rules", { headers: { "user-agent": "deploy-smoke-bot/1.0" } }],
  ["/api/mcp/duty_stack_rules", { headers: { "user-agent": "agi-site-deploy-selfcheck" } }],
  ["/api/mcp/duty_stack_rules", { headers: { "user-agent": "fleet-qa-mcp-audit/1.0" } }],
  ["/api/mcp/duty_stack_rules?__ci=1", { headers: { "user-agent": "Claude/1.0" } }],
  ["/api/mcp/duty_stack_rules?ci=1", { headers: { "user-agent": "Claude/1.0" } }],
  ["/api/mcp/duty_stack_rules?__qa=1", { headers: { "user-agent": "Claude/1.0" } }],
  ["/api/mcp/duty_stack_rules?qa=1", { headers: { "user-agent": "Claude/1.0" } }],
  ["/api/mcp/duty_stack_rules?__probe=1", { headers: { "user-agent": "Claude/1.0" } }],
  ["/api/mcp/duty_stack_rules?utm_source=verify", { headers: { "user-agent": "Claude/1.0" } }],
  ["/api/mcp/duty_stack_rules", { headers: { "user-agent": "Claude/1.0", referer: "https://source.agiscorecard.com/mcp?__qa=1" } }],
];
for (const [ep, reqInit] of exclusionRequests) {
  const exRes = await call(ep, reqInit);
  if (exRes.status !== 200) throw new Error("Excluded MCP request failed HTTP 200: " + ep);
}
await rpc("tools/call", {
  name: "duty_stack_rules",
  arguments: {},
  clientInfo: { name: "FleetAnalyticsProbe/1.0", version: "1.0" },
});
ok(rows.length === beforeExcl, "DNT / Sec-GPC / X-Probe / FleetAnalyticsProbe / QA 参数与 clientInfo 探针全部 0 落库");

const sentinelBefore = rows.length;
const sentinelRes = await call("/api/mcp", {
  method: "POST",
  headers: {
    "content-type": "application/json",
    "user-agent": "SentinelOracle/0.1 (+https://glimind.com/opt-out; liveness-only, never invokes tools)",
  },
  body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "duty_stack_rules", arguments: {} } }),
});
ok(
  sentinelRes.status === 403 && sentinelRes.headers.get("x-sentinel-optout") === "1" && rows.length === sentinelBefore,
  "SentinelOracle 探针保持 403 + X-Sentinel-OptOut: 1 + 0 落库"
);

// 15c) 调用方信号分离(client_info:* / user_agent:* / indexer / demo_or_probe / operator / unknown)与三态结果矩阵
const latestToolRow = () => [...rows].reverse().find((x) => String(x[0]).startsWith("mcp_tool_"));
await rpc(
  "tools/call",
  {
    name: "duty_stack_rules",
    arguments: {},
    _meta: { "io.modelcontextprotocol/clientInfo": { name: "claude-code", version: "1.0.2" } },
  },
  1,
  { "user-agent": "node" }
);
ok(latestToolRow()[5] === "client_info:claude", "JSON-RPC _meta clientInfo 识别为 client_info:claude");

await rpc("tools/call", { name: "duty_stack_rules", arguments: {}, clientInfo: { name: "Cursor", version: "0.48.0" } }, 1, { "user-agent": "undici" });
ok(latestToolRow()[5] === "client_info:cursor", "JSON-RPC params.clientInfo 识别为 client_info:cursor");

await rpc("tools/call", { name: "duty_stack_rules", arguments: {}, clientInfo: { name: "Cursor", version: "" } }, 1, { "user-agent": "Cursor/1.0" });
ok(latestToolRow()[5] === "unknown", "显式提供非法空版本 clientInfo 归为 unknown(不退回 UA 伪装)");

await call("/api/mcp/duty_stack_rules", { headers: { "user-agent": "Cursor/0.48.1" } });
ok(latestToolRow()[5] === "user_agent:cursor", "无 clientInfo 时按前置产品 UA 识别为 user_agent:cursor");

await call("/api/mcp/duty_stack_rules", { headers: { "user-agent": "SaSame-MCP-Audit/0.1" } });
ok(latestToolRow()[5] === "indexer", "MCP 目录审计器识别为 indexer");

await call("/api/mcp/duty_stack_rules?demo=1", { headers: { "user-agent": "Mozilla/5.0" } });
ok(latestToolRow()[5] === "demo_or_probe", "?demo=1 调用识别为 demo_or_probe");

await call("/api/mcp/duty_stack_rules", { headers: { "user-agent": "curl/8.5.0" } });
ok(latestToolRow()[5] === "operator", "裸命令行 curl 识别为 operator");

await call("/api/mcp/duty_stack_rules", { headers: { "user-agent": "CustomProcurementBot/2.1" } });
ok(latestToolRow()[5] === "unknown", "未知第三方 agent 归为 unknown");

await rpc("tools/call", { name: "duty_stack_rules", arguments: "not-an-object" }, 1, { "user-agent": "Claude/1.0" });
ok(latestToolRow()[0] === "mcp_tool_invalid_input", "非对象 arguments 返回 -32602 并记为 mcp_tool_invalid_input");

globalThis.fetch = async () => {
  throw new Error("timeout");
};
await rpc("tools/call", { name: "classification_rulings", arguments: { query: "valve" } }, 1, { "user-agent": "Claude/1.0" });
globalThis.fetch = realFetch;
ok(latestToolRow()[0] === "mcp_tool_unavailable", "上游 CBP CROSS 不可用记为 mcp_tool_unavailable");

const beforeNoLog = rows.length;
await call("/api/mcp", { headers: { "user-agent": "Claude/1.0" } });
await rpc("initialize", { protocolVersion: "2025-06-18" }, 1, { "user-agent": "Claude/1.0" });
await rpc("tools/list", {}, 1, { "user-agent": "Claude/1.0" });
await rpc("tools/call", { name: "unknown_tool_xyz", arguments: {} }, 1, { "user-agent": "Claude/1.0" });
await call("/api/mcp/unknown_tool_xyz", { headers: { "user-agent": "Claude/1.0" } });
ok(rows.length === beforeNoLog, "协议握手、列表发现与未知工具均 0 落库(杜绝任意字符串注入 D1)");

// 15d) GET /api/mcp-usage:真实内存 SQLite 验证 28 个完整 UTC 自然日闭区间、汇总对账、noindex 头与 503 降级
{
  const sqliteDb = new DatabaseSync(":memory:");
  sqliteDb.exec(`
    CREATE TABLE ev (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      day TEXT, ts TEXT, name TEXT, label TEXT, value INTEGER,
      path TEXT, ref TEXT, ua_class TEXT, country TEXT
    );
  `);
  const ins = sqliteDb.prepare("INSERT INTO ev (day, ts, name, label, value, path, ref, ua_class, country) VALUES (?, '', ?, ?, 0, '/api/mcp', '', ?, '')");
  // Window for 2026-12-02T12:00:00Z -> start = 2026-11-04, end_exclusive = 2026-12-02
  ins.run("2026-11-03", "mcp_tool_completed", "tool:duty_stack_rules", "client_info:claude"); // too old -> excluded
  ins.run("2026-11-04", "mcp_tool_completed", "tool:compile_b2b_llms_pack", "client_info:claude"); // included
  ins.run("2026-11-04", "mcp_tool_completed", "tool:compile_b2b_llms_pack", "client_info:claude"); // included (grouped calls=2)
  ins.run("2026-11-20", "mcp_tool_invalid_input", "tool:compile_b2b_llms_pack", "user_agent:cursor"); // included
  ins.run("2026-12-01", "mcp_tool_unavailable", "tool:classification_rulings", "indexer"); // included
  ins.run("2026-12-01", "mcp_call", "duty_stack_rules:∅", "bot"); // legacy row -> excluded
  ins.run("2026-12-01", "mcp_tool_completed", "tool:evil_injected_tool", "unknown"); // unallowlisted tool -> excluded
  ins.run("2026-12-01", "mcp_tool_completed", "tool:duty_stack_rules", "raw_ua_leak"); // unallowlisted signal -> excluded
  ins.run("2026-12-02", "mcp_tool_completed", "tool:duty_stack_rules", "unknown"); // partial current UTC day -> excluded

  const d1Adapter = {
    prepare(sql) {
      return {
        bind(...args) {
          return {
            async all() {
              return { results: sqliteDb.prepare(sql).all(...args) };
            },
          };
        },
      };
    },
  };
  const usageRes = await mcpUsageResponse(d1Adapter, new Date("2026-12-02T12:00:00Z"));
  const usageJson = await usageRes.json();
  ok(
    usageRes.status === 200 &&
      usageRes.headers.get("x-robots-tag") === "noindex" &&
      usageJson.ok === true &&
      usageJson.server === "io.github.f-tiger/us-import-duty-facts" &&
      usageJson.version === "1.4.0" &&
      usageJson.authenticated_principals === null &&
      usageJson.window.start === "2026-11-04" &&
      usageJson.window.end_exclusive === "2026-12-02" &&
      usageJson.window.days === 28 &&
      usageJson.first_observed_day === "2026-11-04" &&
      usageJson.groups.length === 3 &&
      usageJson.summary_28d.total_calls === 4 &&
      usageJson.summary_28d.by_outcome.completed === 2 &&
      usageJson.summary_28d.by_outcome.invalid_input === 1 &&
      usageJson.summary_28d.by_outcome.unavailable === 1 &&
      usageJson.summary_28d.by_tool.compile_b2b_llms_pack === 3 &&
      usageJson.summary_28d.by_caller_signal["client_info:claude"] === 2 &&
      Array.isArray(usageJson.unsupported_routes) &&
      usageJson.unsupported_routes.length >= 3 &&
      typeof usageJson.limitations === "string",
    "GET /api/mcp-usage(SQLite):严格闭区间 [2026-11-04, 2026-12-02) 排除首尾界外日/旧 mcp_call/非法工具与信号,汇总精确对齐"
  );

  // 15b) audit_supplier_sitemap (12th tool): SSRF block + multi-page sitemap audit + 3-page free ceiling
  const smSsrf = await rpc("tools/call", {
    name: "audit_supplier_sitemap",
    arguments: { url: "http://127.0.0.1/sitemap.xml" },
  });
  ok(
    smSsrf.result && smSsrf.result.isError === true,
    "audit_supplier_sitemap:拦截内网/loopback SSRF 目标"
  );
  const origFetchSm = globalThis.fetch;
  globalThis.fetch = async (u) => {
    const s = String(u);
    if (s.endsWith("/robots.txt")) return new Response("User-agent: *\nAllow: /\n", { status: 200 });
    if (s.endsWith("/sitemap.xml")) {
      return new Response(
        '<?xml version="1.0"?><urlset>' +
          "<url><loc>https://optics-oem.com/products/lens-05x</loc></url>" +
          "<url><loc>https://optics-oem.com/products/lens-10x</loc></url>" +
          "<url><loc>https://optics-oem.com/products/lens-20x</loc></url>" +
          "<url><loc>https://optics-oem.com/products/lens-40x</loc></url>" +
          "</urlset>",
        { status: 200 }
      );
    }
    return new Response(
      '<!doctype html><html><head><title>OEM Bi-Telecentric Lens</title></head><body><h1>0.5x Lens</h1><table><tr><th>MOQ</th><td>10 pcs</td></tr></table></body></html>',
      { status: 200 }
    );
  };
  try {
    const smOk = await rpc("tools/call", {
      name: "audit_supplier_sitemap",
      arguments: { url: "https://optics-oem.com/sitemap.xml", max_urls: 5, market: "US" },
    });
    const sc = smOk.result && smOk.result.structuredContent;
    ok(
      smOk.result.isError === false &&
        sc.ok === true &&
        sc.pages_audited === 3 &&
        sc.discovered_total === 4 &&
        sc.truncated_count === 1 &&
        typeof sc.avg_score === "number" &&
        sc.upgrade &&
        sc.upgrade.price === "39 USDT" &&
        sc.sources &&
        sc.as_of,
      "audit_supplier_sitemap:4 页 sitemap 免费审计 3 页 + 返回 truncated_count=1 与 39 USDT 升级指引"
    );
  } finally {
    globalThis.fetch = origFetchSm;
  }

  const workerUsageRes = await worker.fetch(new Request("https://source.agiscorecard.com/api/mcp-usage"), { EV: d1Adapter, ASSETS: env.ASSETS }, ctx);
  const workerUsageMethodRes = await worker.fetch(
    new Request("https://source.agiscorecard.com/api/mcp-usage", { method: "POST" }),
    { EV: d1Adapter, ASSETS: env.ASSETS },
    ctx
  );
  const missingDbRes = await mcpUsageResponse(null, new Date("2026-12-02T12:00:00Z"));
  ok(
    workerUsageRes.status === 200 &&
      workerUsageRes.headers.get("x-robots-tag") === "noindex" &&
      workerUsageMethodRes.status === 405 &&
      missingDbRes.status === 503 &&
      missingDbRes.headers.get("cache-control") === "no-store",
    "/api/mcp-usage 路由:GET 200 noindex、POST 405、缺库 503 no-store"
  );
  sqliteDb.close();
}

// 16) 安装意向事件:白名单放行真人浏览器的 mcp_install_click,探针/DNT 与白名单外一律丢弃
const HUMAN_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36";
const beforeI = rows.length;
await worker.fetch(
  new Request("https://source.agiscorecard.com/e", {
    method: "POST",
    headers: { "content-type": "application/json", "user-agent": HUMAN_UA },
    body: JSON.stringify({ n: "mcp_install_click", l: "claude-code", v: 0, p: "/mcp" }),
  }),
  env,
  ctx
);
ok(
  rows.length === beforeI + 1 && rows[rows.length - 1][0] === "mcp_install_click" && rows[rows.length - 1][1] === "claude-code",
  "/e 放行真人 mcp_install_click(只记客户端名)"
);
const beforeJ = rows.length;
await worker.fetch(
  new Request("https://source.agiscorecard.com/e", {
    method: "POST",
    headers: { "content-type": "application/json", "user-agent": HUMAN_UA },
    body: JSON.stringify({ n: "install_everything", l: "x" }),
  }),
  env,
  ctx
);
await worker.fetch(
  new Request("https://source.agiscorecard.com/e", {
    method: "POST",
    headers: { "content-type": "application/json", "user-agent": "FleetAnalyticsProbe/1.0" },
    body: JSON.stringify({ n: "mcp_install_click", l: "claude-code", v: 0, p: "/mcp" }),
  }),
  env,
  ctx
);
await worker.fetch(
  new Request("https://source.agiscorecard.com/e", {
    method: "POST",
    headers: { "content-type": "application/json", "user-agent": HUMAN_UA, dnt: "1" },
    body: JSON.stringify({ n: "mcp_install_click", l: "claude-code", v: 0, p: "/mcp" }),
  }),
  env,
  ctx
);
ok(rows.length === beforeJ, "/e 丢弃白名单外事件以及 FleetAnalyticsProbe/1.0 / DNT: 1 请求");

// 16b) F10 纵深隐私防护:/e、/subscribe 与 HTML page_view 剥离 Referer/path 里的 ?url= 查询串,同时保留 __qa 豁免先判
const beforeRefSan = rows.length;
await worker.fetch(
  new Request("https://source.agiscorecard.com/e", {
    method: "POST",
    headers: {
      "content-type": "application/json",
      origin: "https://source.agiscorecard.com",
      "user-agent": HUMAN_UA,
      referer: "https://source.agiscorecard.com/tradetwin?url=https%3A%2F%2Fsecret-oem.example%2Fpart#scanner",
    },
    body: JSON.stringify({ n: "tradetwin_action", l: "export_own", p: "/tradetwin?url=https://secret-oem.example/part#scanner" }),
  }),
  env,
  ctx
);
const eRow = rows[rows.length - 1];
ok(
  rows.length === beforeRefSan + 1 &&
    eRow[3] === "/tradetwin" &&
    eRow[4] === "https://source.agiscorecard.com/tradetwin" &&
    !JSON.stringify(eRow).includes("secret-oem.example"),
  "/e 剥离 path 与 Referer 查询串/hash,?url= 客户域名永不入库"
);

const beforeQaRef = rows.length;
await worker.fetch(
  new Request("https://source.agiscorecard.com/e", {
    method: "POST",
    headers: {
      "content-type": "application/json",
      origin: "https://source.agiscorecard.com",
      "user-agent": HUMAN_UA,
      referer: "https://source.agiscorecard.com/tradetwin?url=https%3A%2F%2Fsecret-oem.example&__qa=1",
    },
    body: JSON.stringify({ n: "tradetwin_action", l: "export_own", p: "/tradetwin" }),
  }),
  env,
  ctx
);
ok(rows.length === beforeQaRef, "/e 在剥离 Referer 查询串前先执行 hasQaFlag(?__qa=1 → 0 行)");

subsRows.length = 0;
await worker.fetch(
  new Request("https://source.agiscorecard.com/subscribe", {
    method: "POST",
    headers: {
      "content-type": "application/json",
      "user-agent": HUMAN_UA,
      referer: "https://source.agiscorecard.com/zh/tradetwin?url=https%3A%2F%2Fsecret-oem.example%2Fsku#top",
    },
    body: JSON.stringify({ email: "ops@factory.example" }),
  }),
  env,
  ctx
);
ok(
  subsRows.length === 1 && subsRows[0][1] === "https://source.agiscorecard.com/zh/tradetwin" && !JSON.stringify(subsRows).includes("secret-oem.example"),
  "/subscribe 写入 subs.ref 前剥离 ?url= 与 hash"
);

const beforeHtmlProbe = rows.length;
const beforeUaProbe = uaAuditRows.length;
for (const hdrs of [
  { accept: "text/html", "user-agent": HUMAN_UA, dnt: "1" },
  { accept: "text/html", "user-agent": HUMAN_UA, "x-probe": "1" },
  { accept: "text/html", "user-agent": "FleetAnalyticsProbe/1.0" },
]) {
  const hr = await call("/tradetwin", { headers: hdrs });
  if (hr.status !== 200) throw new Error("HTML GET failed");
}
await call("/tradetwin?__probe=1", { headers: { accept: "text/html", "user-agent": HUMAN_UA } });
ok(
  rows.length === beforeHtmlProbe && uaAuditRows.length === beforeUaProbe,
  "HTML GET 在 DNT:1 / X-Probe / ?__probe=1 / FleetAnalyticsProbe/1.0 下零写入 page_view 与 ua_audit"
);

const beforeHtmlHuman = rows.length;
await call("/tradetwin", {
  headers: {
    accept: "text/html",
    "user-agent": HUMAN_UA,
    referer: "https://agency.example/audit?url=https://secret-oem.example#top",
  },
});
const pvRow = rows[rows.length - 1];
ok(
  rows.length === beforeHtmlHuman + 1 && pvRow[0] === "page_view" && pvRow[4] === "https://agency.example/audit",
  "真人 HTML page_view 剥离 Referer 查询串保留干净域名+路径"
);

console.log("\nall " + n + " assertions pass");
