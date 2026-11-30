/* TradeTwin AI — Interactive Bilingual Controller (EN /tradetwin & ZH /zh/tradetwin)
 * Privacy invariant: GA4 & D1 events carry ONLY fixed action names — never URLs, SKUs, prices, or emails.
 */
(function () {
  "use strict";

  var isZh = (document.documentElement.lang || "").toLowerCase().indexOf("zh") === 0;

  var I18N = {
    en: {
      scanning: "Scanning live HTTP + robots.txt + JSON-LD...",
      scanBtn: "Run Live Audit",
      copied: "Copied to clipboard",
      downloaded: "Downloaded file",
      enterUrlErr: "Enter a public https:// product URL, or switch to Paste HTML mode.",
      wafHint: "Tip: Open your product page -> View Page Source -> paste HTML below to audit on-page specs immediately.",
      copyPrompt: "Copy prompt",
      pilotStored: "Recorded in pilot queue (zero charge — payment rails not yet enabled). We notify only when Pro Cloud multi-SKU hosting opens.",
      pilotErr: "Enter a valid corporate email address.",
    },
    zh: {
      scanning: "正在实时抓取 HTTP / robots.txt / JSON-LD 结构化规格...",
      scanBtn: "立即实测诊断",
      copied: "已复制到剪贴板",
      downloaded: "文件已下载",
      enterUrlErr: "请输入公开 https:// 独立站产品页网址，或切换至「粘贴网页 HTML 源码」模式。",
      wafHint: "提示：若独立站防火墙拦截海外爬虫，可在浏览器右键「查看网页源代码」粘贴至下方直接体检。",
      copyPrompt: "复制测试词",
      pilotStored: "已登记至 Pro 云托管内测队列（当前 0 扣费，收款通道尚未开启）。仅在多 SKU 托管上线时发送一封通知。",
      pilotErr: "请输入有效的企业或工作邮箱。",
    },
  }[isZh ? "zh" : "en"];

  function $(id) { return document.getElementById(id); }

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function r2(n) { return Math.round((Number(n) + 1e-9) * 100) / 100; }
  function r3(n) { return Math.round((Number(n) + 1e-9) * 1000) / 1000; }

  function emitBusiness(name) {
    try {
      window.dispatchEvent(new CustomEvent("fleet:business", { detail: { name: name } }));
    } catch (e) {}
    try {
      var shortLabel = name.replace(/^tradetwin_/, "");
      navigator.sendBeacon("/e", JSON.stringify({ n: "tradetwin_action", l: shortLabel, p: location.pathname }));
    } catch (e) {}
  }

  var SCAN_DEMOS = {
    legacy: {
      product: "CNC 6061 Aluminum Extrusion Enclosure",
      market: "US",
      html:
        '<!doctype html><html><head><title>Welcome to Shenzhen Best Metal Co., Ltd - Home</title></head>' +
        '<body><h1>High Quality Custom Metal Parts Best Price</h1>' +
        '<p>We are professional factory established in 2012. Contact us on WhatsApp for price and catalog!</p>' +
        '<img src="/poster1.jpg"><img src="/poster2.jpg"><img src="/cert-wall.jpg"><img src="/factory4.jpg"><img src="/ banner5.jpg"><img src="/p6.jpg"><img src="/p7.jpg">' +
        '<a href="/uploads/2021-catalog-scan.pdf">Download Full PDF Catalog</a>' +
        '<p>Small orders under $800 de minimis ship duty free to USA!</p></body></html>',
    },
    ready: {
      product: "IP67 CNC 6061-T6 Industrial Sensor Housing",
      market: "US",
      html:
        '<!doctype html><html><head><title>IP67 CNC 6061-T6 Aluminum Sensor Enclosure (±0.02mm) | ApexPrecision OEM</title>' +
        '<meta property="article:modified_time" content="2026-11-15">' +
        '<script type="application/ld+json">{"@context":"https://schema.org","@type":"Product","name":"IP67 CNC 6061-T6 Aluminum Sensor Enclosure","sku":"APX-6061-IP67","mpn":"APX-6061-IP67","material":"6061-T6 Aluminum","brand":{"@type":"Organization","name":"ApexPrecision OEM"},"additionalProperty":[{"@type":"PropertyValue","name":"Tolerance","value":"±0.02 mm"}],"offers":{"@type":"AggregateOffer","priceCurrency":"USD","lowPrice":"5.40","highPrice":"6.80"}}</script>' +
        '<script type="application/ld+json">{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[]}</script>' +
        '</head><body><h1>IP67 CNC 6061-T6 Aluminum Sensor Enclosure (SKU: APX-6061-IP67)</h1>' +
        '<p>Last updated <time datetime="2026-11-15">2026-11-15</time> · Verified ISO 9001:2015, IATF 16949, RoHS, REACH, EN 60529 IP67 test report.</p>' +
        '<p>MOQ: 100 pcs · FOB Shenzhen $5.40–$6.80 · Production lead time: 15–20 business days · Master carton: 24 pcs/ctn, 48x36x32 cm (0.055 CBM), G.W. 13.8 kg · Order sample ($45, 5 days). Machine specs: <a href="/specs.md">/specs.md</a> &amp; <a href="/llms.txt">/llms.txt</a>.</p>' +
        '<table><tr><th>Material</th><td>6061-T6 Aluminum, Type II Anodized</td></tr>' +
        '<tr><th>Tolerance</th><td>±0.02 mm CNC 5-axis</td></tr>' +
        '<tr><th>Ingress Rating</th><td>IP67 (1m, 30 min, EN 60529)</td></tr>' +
        '<tr><th>Operating Voltage / Thermal</th><td>24 VDC housing ground, 185 g net weight, 140 mm x 85 mm x 42 mm</td></tr>' +
        '<tr><th>Carton Packing</th><td>24 pcs/ctn · 0.055 CBM · 13.8 kg G.W.</td></tr></table></body></html>',
    },
  };

  var SPEC_PRESETS = {
    cnc: {
      brand: "ApexPrecision CNC Ltd.",
      sku: "APX-ENC-6061",
      productName: "IP67 Anodized 6061-T6 Aluminum Sensor Enclosure",
      pageUrl: "https://example-cnc-factory.com/products/apx-enc-6061",
      material: "6061-T6 Aluminum, Black Type-II Anodized (18 um)",
      tolerance: "±0.02 mm (ISO 2768-f), IP67 EPDM gasket",
      certs: "ISO 9001:2015, IATF 16949, RoHS 3, REACH, EN 60529 IP67",
      leadTimeDays: "15–20 business days",
      t1Qty: 100, t1Low: 6.20, t1High: 6.90,
      t2Qty: 500, t2Low: 5.35, t2High: 5.85,
      t3Qty: 2000, t3Low: 4.65, t3High: 5.10,
      pcsPerCarton: 24, cartonLcm: 48, cartonWcm: 36, cartonHcm: 32, cartonGwKg: 13.6,
      htsHint: "7616.99.51 (buyer confirms on hts.usitc.gov)",
      htsBasePct: 2.5, s301Pct: 25, s232Pct: 0, euDutyPct: 6.0,
      sampleUsd: 45, sampleDays: "5–7 days",
      sampleUrl: "",
      rfqEmail: "rfq@example-cnc-factory.com",
    },
    packaging: {
      brand: "GreenFold Rigid Pack Co.",
      sku: "GFP-MAG-1200",
      productName: "FSC-Certified Collapsible Magnetic Luxury Gift Box",
      pageUrl: "https://example-pack-factory.com/products/fsc-magnetic-box",
      material: "1200gsm FSC Mix Greyboard + 157gsm C2S Art Paper, Soy Ink",
      tolerance: "±0.5 mm die-cut, 4x N38 neodymium concealed magnets",
      certs: "FSC-C168420 Chain-of-Custody, ISO 9001:2015, REACH, Prop 65",
      leadTimeDays: "12–16 business days",
      t1Qty: 500, t1Low: 1.85, t1High: 2.15,
      t2Qty: 2000, t2Low: 1.42, t2High: 1.65,
      t3Qty: 5000, t3Low: 1.15, t3High: 1.32,
      pcsPerCarton: 40, cartonLcm: 54, cartonWcm: 42, cartonHcm: 30, cartonGwKg: 14.2,
      htsHint: "4819.20.00 (buyer confirms on hts.usitc.gov)",
      htsBasePct: 0, s301Pct: 25, s232Pct: 0, euDutyPct: 0,
      sampleUsd: 35, sampleDays: "4–6 days",
      sampleUrl: "",
      rfqEmail: "quotes@example-pack-factory.com",
    },
    connector: {
      brand: "VoltLink Industrial Interconnect",
      sku: "VL-M12-8P-IP68",
      productName: "UL 2238 M12 A-Coded 8-Pin IP68 Overmolded Cable Assembly",
      pageUrl: "https://example-connector-oem.com/products/m12-8pin-ip68",
      material: "PA66 UL94 V-0 Insert, Gold-Plated Brass Contacts, PUR Jacket",
      tolerance: "Contact resistance <= 5 mOhm, 2A / 30V AC/DC, IP68 (2m/24h)",
      certs: "UL 2238 (File E51xxxx), CE, RoHS, REACH, IEC 61076-2-101",
      leadTimeDays: "10–14 business days",
      t1Qty: 200, t1Low: 3.10, t1High: 3.55,
      t2Qty: 1000, t2Low: 2.55, t2High: 2.85,
      t3Qty: 5000, t3Low: 2.10, t3High: 2.35,
      pcsPerCarton: 100, cartonLcm: 44, cartonWcm: 34, cartonHcm: 28, cartonGwKg: 11.5,
      htsHint: "8544.42.90 (buyer confirms on hts.usitc.gov)",
      htsBasePct: 2.6, s301Pct: 25, s232Pct: 0, euDutyPct: 3.7,
      sampleUsd: 29, sampleDays: "3–5 days",
      sampleUrl: "",
      rfqEmail: "engineering@example-connector-oem.com",
    },
  };

  // --- Section 1: Scanner Logic ---
  var pasteMode = false;

  function renderScanReport(data) {
    var box = $("ttScanReport");
    if (!box) return;
    box.hidden = false;
    var score = Number(data.overallScore) || 0;
    var cls = score >= 80 ? "high" : score >= 55 ? "mid" : "low";

    var checksHtml = (data.checks || []).map(function (c) {
      return (
        '<div class="tt-check-item">' +
          '<div class="tt-check-top">' +
            '<span class="tt-check-title">' + esc(c.title) + "</span>" +
            '<span class="tt-status-pill ' + esc(c.status) + '">' + esc(c.score) + "/" + esc(c.maxScore) + "</span>" +
          "</div>" +
          '<p class="tt-check-ev">' + esc(c.evidence) + "</p>" +
          '<p class="tt-check-fix"><strong>Fix:</strong> ' + esc(c.fix) + "</p>" +
        "</div>"
      );
    }).join("");

    var promptsHtml = (data.verificationPrompts || []).map(function (p) {
      return (
        '<div class="tt-prompt-row">' +
          '<div><span class="tt-prompt-engine">' + esc(p.engine) + "</span>" + esc(p.prompt) + "</div>" +
          '<button type="button" class="tt-btn tt-btn-secondary tt-btn-sm" data-copy-prompt="' + esc(p.prompt) + '">' + esc(I18N.copyPrompt) + "</button>" +
        "</div>"
      );
    }).join("");

    box.innerHTML =
      '<div class="tt-score-banner">' +
        '<div>' +
          '<div style="font-size:0.78rem;text-transform:uppercase;letter-spacing:0.06em;color:var(--text-dim)">' +
            (data.finalUrl ? esc(data.finalUrl) : "HTML Snapshot Audit") +
          "</div>" +
          '<div style="font-size:1.15rem;font-weight:800;margin-top:3px">' + esc(data.grade || "") + "</div>" +
          '<div style="font-size:0.88rem;color:var(--text-dim);margin-top:4px">' + esc(data.summary || "") +
            (data.fetchStatus === "waf_blocked" ? " " + esc(I18N.wafHint) : "") +
          "</div>" +
        "</div>" +
        '<div class="tt-score-num ' + cls + '">' + score + '<span style="font-size:1rem;color:var(--text-dim)">/100</span></div>' +
      "</div>" +
      '<div class="tt-check-list">' + checksHtml + "</div>" +
      '<div class="tt-prompts-box">' +
        "<h3>" + (isZh ? "5 条真实海外买家 AI 寻源验证词（建议在 ChatGPT / Perplexity 连续测 3–5 次取出现率）" : "5 Live Buyer-Intent Verification Prompts (Run n=3–5 checks in ChatGPT Search & Perplexity)") + "</h3>" +
        '<p style="font-size:0.82rem;color:var(--text-dim)">' +
          (isZh
            ? "零编造原则：AI 回答具有随机性，任何工具都不应伪造固定排名。复制以下采购提示词到无痕窗口实测贵司独立站是否进入前 5 候选："
            : "Zero-fabrication rule: LLM answers vary across sessions, so we never invent synthetic rankings. Test these buyer prompts directly:") +
        "</p>" +
        '<div class="tt-prompt-list">' + promptsHtml + "</div>" +
      "</div>";

    var copyBtns = box.querySelectorAll("[data-copy-prompt]");
    for (var i = 0; i < copyBtns.length; i++) {
      copyBtns[i].addEventListener("click", function (ev) {
        var btn = ev.currentTarget;
        var txt = btn.getAttribute("data-copy-prompt") || "";
        if (navigator.clipboard) navigator.clipboard.writeText(txt);
        btn.textContent = I18N.copied;
        setTimeout(function () { btn.textContent = I18N.copyPrompt; }, 1600);
      });
    }
  }

  async function runScan(opts) {
    var btn = $("ttScanBtn");
    var errEl = $("ttScanError");
    if (errEl) errEl.hidden = true;

    var payload = {
      url: opts.url || "",
      htmlPaste: opts.htmlPaste || "",
      product: ($("ttScanProduct") && $("ttScanProduct").value) || opts.product || "",
      market: ($("ttScanMarket") && $("ttScanMarket").value) || opts.market || "US",
    };

    if (!payload.htmlPaste && !payload.url) {
      if (errEl) { errEl.textContent = I18N.enterUrlErr; errEl.hidden = false; }
      return;
    }

    if (btn) { btn.disabled = true; btn.textContent = I18N.scanning; }
    try {
      var res = await fetch("/api/tradetwin/scan", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify(payload),
      });
      var data = await res.json();
      if (!res.ok || !data.ok) {
        if (errEl) {
          errEl.textContent = (data && data.message) || "Scan failed.";
          errEl.hidden = false;
        }
        return;
      }
      renderScanReport(data);
      emitBusiness(opts.isDemo ? "tradetwin_scan_demo" : "tradetwin_scan_own");
    } catch (e) {
      if (errEl) { errEl.textContent = "Network error while running scan."; errEl.hidden = false; }
    } finally {
      if (btn) { btn.disabled = false; btn.textContent = I18N.scanBtn; }
    }
  }

  // --- Section 2: Spec-to-Agent & Widget Pack Builder ---
  var isOwnSpec = false;
  var activePackTab = "widget";
  var ownPackTracked = false;

  function readSpecForm() {
    var val = function (id, fb) { var el = $(id); return el ? el.value : fb; };
    return {
      brand: val("spBrand", "OEM Factory"),
      sku: val("spSku", "SKU-001"),
      productName: val("spName", "Custom Industrial Component"),
      pageUrl: val("spUrl", "https://example-exporter.com/products/sku-001"),
      material: val("spMaterial", "6061-T6 Aluminum"),
      tolerance: val("spTolerance", "±0.02 mm"),
      certs: val("spCerts", "ISO 9001:2015, RoHS"),
      leadTimeDays: val("spLead", "15–20 business days"),
      tiers: [
        { minQty: Number(val("spT1Qty", 100)) || 100, fobLow: Number(val("spT1Low", 6.2)) || 6.2, fobHigh: Number(val("spT1High", 6.9)) || 6.9 },
        { minQty: Number(val("spT2Qty", 500)) || 500, fobLow: Number(val("spT2Low", 5.35)) || 5.35, fobHigh: Number(val("spT2High", 5.85)) || 5.85 },
        { minQty: Number(val("spT3Qty", 2000)) || 2000, fobLow: Number(val("spT3Low", 4.65)) || 4.65, fobHigh: Number(val("spT3High", 5.1)) || 5.1 },
      ],
      pcsPerCarton: Number(val("spPcs", 24)) || 24,
      cartonLcm: Number(val("spL", 48)) || 48,
      cartonWcm: Number(val("spW", 36)) || 36,
      cartonHcm: Number(val("spH", 32)) || 32,
      cartonGwKg: Number(val("spGw", 13.6)) || 13.6,
      htsHint: val("spHtsHint", "7616.99 (confirm on hts.usitc.gov)"),
      htsBasePct: Number(val("spHtsBase", 2.5)) || 0,
      s301Pct: Number(val("spS301", 25)) || 0,
      s232Pct: Number(val("spS232", 0)) || 0,
      euDutyPct: Number(val("spEuDuty", 6.0)) || 0,
      sampleUsd: Number(val("spSampleUsd", 45)) || 45,
      sampleDays: val("spSampleDays", "5–7 days"),
      sampleUrl: val("spSampleUrl", ""),
      rfqEmail: val("spEmail", "sales@example-exporter.com"),
    };
  }

  function fillSpecForm(p) {
    var map = {
      spBrand: p.brand, spSku: p.sku, spName: p.productName, spUrl: p.pageUrl,
      spMaterial: p.material, spTolerance: p.tolerance, spCerts: p.certs, spLead: p.leadTimeDays,
      spT1Qty: p.t1Qty, spT1Low: p.t1Low, spT1High: p.t1High,
      spT2Qty: p.t2Qty, spT2Low: p.t2Low, spT2High: p.t2High,
      spT3Qty: p.t3Qty, spT3Low: p.t3Low, spT3High: p.t3High,
      spPcs: p.pcsPerCarton, spL: p.cartonLcm, spW: p.cartonWcm, spH: p.cartonHcm, spGw: p.cartonGwKg,
      spHtsHint: p.htsHint, spHtsBase: p.htsBasePct, spS301: p.s301Pct, spS232: p.s232Pct, spEuDuty: p.euDutyPct,
      spSampleUsd: p.sampleUsd, spSampleDays: p.sampleDays, spSampleUrl: p.sampleUrl, spEmail: p.rfqEmail,
    };
    Object.keys(map).forEach(function (id) {
      var el = $(id);
      if (el) el.value = map[id];
    });
  }

  function buildPackArtifacts(spec) {
    var tiers = spec.tiers.slice().sort(function (a, b) { return a.minQty - b.minQty; }).map(function (t) {
      var lo = r2(Math.max(0.01, t.fobLow));
      var hi = r2(Math.max(lo, t.fobHigh));
      return { minQty: Math.max(1, Math.floor(t.minQty)), fobLow: lo, fobHigh: hi };
    });
    var lowP = Math.min.apply(null, tiers.map(function (t) { return t.fobLow; }));
    var highP = Math.max.apply(null, tiers.map(function (t) { return t.fobHigh; }));
    var today = "2026-11-30";

    var widgetCfg = {
      brand: spec.brand,
      sku: spec.sku,
      productName: spec.productName,
      tiers: tiers,
      pcsPerCarton: spec.pcsPerCarton,
      cartonLcm: spec.cartonLcm,
      cartonWcm: spec.cartonWcm,
      cartonHcm: spec.cartonHcm,
      cartonGwKg: spec.cartonGwKg,
      htsHint: spec.htsHint,
      htsBasePct: spec.htsBasePct,
      s301Pct: spec.s301Pct,
      s232Pct: spec.s232Pct,
      euDutyPct: spec.euDutyPct,
      sampleUsd: spec.sampleUsd,
      sampleDays: spec.sampleDays,
      sampleUrl: spec.sampleUrl,
      rfqEmail: spec.rfqEmail,
    };

    var jsonLd = {
      "@context": "https://schema.org",
      "@type": "Product",
      name: spec.productName,
      sku: spec.sku,
      mpn: spec.sku,
      material: spec.material,
      url: spec.pageUrl,
      brand: { "@type": "Organization", name: spec.brand },
      manufacturer: { "@type": "Organization", name: spec.brand },
      additionalProperty: [
        { "@type": "PropertyValue", name: "Tolerance / Performance", value: spec.tolerance },
        { "@type": "PropertyValue", name: "Certifications & Standards", value: spec.certs },
        { "@type": "PropertyValue", name: "Production Lead Time", value: spec.leadTimeDays },
        { "@type": "PropertyValue", name: "Master Carton", value: spec.pcsPerCarton + " pcs/ctn · " + spec.cartonLcm + "x" + spec.cartonWcm + "x" + spec.cartonHcm + " cm · " + spec.cartonGwKg + " kg G.W." },
        { "@type": "PropertyValue", name: "Reference HTS Heading Hint (Buyer Confirms)", value: spec.htsHint },
      ],
      offers: {
        "@type": "AggregateOffer",
        priceCurrency: "USD",
        lowPrice: lowP.toFixed(2),
        highPrice: highP.toFixed(2),
        offerCount: String(tiers.length),
        eligibleQuantity: { "@type": "QuantitativeValue", minValue: tiers[0].minQty, unitCode: "H87" },
        availability: "https://schema.org/InStock",
      },
    };

    var safeLd = JSON.stringify(jsonLd, null, 2).replace(/<\//g, "<\\/");

    var widgetCode =
      "<!-- TradeTwin 3-Second Guardrailed Landed-Cost & Sample Widget -->\n" +
      '<div class="tradetwin-landed-widget" data-tradetwin-config="' + esc(JSON.stringify(widgetCfg)) + '"></div>\n' +
      '<script src="https://source.agiscorecard.com/embed/tradetwin-widget.js" async></script>';

    var htmlCode =
      '<section class="b2b-verified-specs">\n' +
      "  <h2>" + esc(spec.productName) + " (" + esc(spec.sku) + ") — Technical & Export Specifications</h2>\n" +
      '  <p>Last verified: <time datetime="' + today + '">' + today + "</time> · Manufacturer: <strong>" + esc(spec.brand) + "</strong></p>\n" +
      "  <table>\n" +
      "    <tbody>\n" +
      "      <tr><th>SKU / Model</th><td>" + esc(spec.sku) + "</td></tr>\n" +
      "      <tr><th>Material Grade</th><td>" + esc(spec.material) + "</td></tr>\n" +
      "      <tr><th>Tolerance / Key Spec</th><td>" + esc(spec.tolerance) + "</td></tr>\n" +
      "      <tr><th>Verified Standards</th><td>" + esc(spec.certs) + "</td></tr>\n" +
      "      <tr><th>MOQ & Indicative FOB</th><td>" + tiers.map(function (t) { return ">=" + t.minQty + " pcs: $" + t.fobLow.toFixed(2) + "–$" + t.fobHigh.toFixed(2) + " FOB"; }).join(" · ") + "</td></tr>\n" +
      "      <tr><th>Master Carton</th><td>" + spec.pcsPerCarton + " pcs/ctn · " + spec.cartonLcm + "x" + spec.cartonWcm + "x" + spec.cartonHcm + " cm · " + spec.cartonGwKg + " kg G.W.</td></tr>\n" +
      "      <tr><th>Engineering Sample</th><td>$" + spec.sampleUsd + " (" + esc(spec.sampleDays) + " dispatch)</td></tr>\n" +
      "      <tr><th>Bulk Lead Time</th><td>" + esc(spec.leadTimeDays) + "</td></tr>\n" +
      "      <tr><th>Reference HTS Hint</th><td>" + esc(spec.htsHint) + " (Importer confirms via hts.usitc.gov)</td></tr>\n" +
      "    </tbody>\n" +
      "  </table>\n" +
      "</section>\n" +
      '<script type="application/ld+json">\n' + safeLd + "\n</script>";

    var mdCode =
      "# " + spec.productName + " (" + spec.sku + ") — Agent Specification & Pricing Guardrails\n\n" +
      "> Manufacturer: " + spec.brand + "\n" +
      "> Canonical URL: " + spec.pageUrl + "\n" +
      "> Last Verified: " + today + "\n\n" +
      "## 1. Engineering & Compliance Facts\n" +
      "- **SKU**: " + spec.sku + "\n" +
      "- **Material**: " + spec.material + "\n" +
      "- **Tolerance / Rating**: " + spec.tolerance + "\n" +
      "- **Standards & Test Reports**: " + spec.certs + "\n" +
      "- **Production Lead Time**: " + spec.leadTimeDays + "\n\n" +
      "## 2. Indicative FOB Pricing Guardrails (USD)\n" +
      tiers.map(function (t) { return "- **MOQ >= " + t.minQty + " pcs**: $" + t.fobLow.toFixed(2) + " – $" + t.fobHigh.toFixed(2) + " / unit FOB"; }).join("\n") + "\n" +
      "- **Engineering Sample**: $" + spec.sampleUsd + " (" + spec.sampleDays + " dispatch)\n" +
      "- **24h Formal Quote Contact**: " + spec.rfqEmail + "\n\n" +
      "## 3. Master Carton & 2026 Tariff Inputs (Buyer Confirms)\n" +
      "- **Packing**: " + spec.pcsPerCarton + " pcs/ctn · " + spec.cartonLcm + "x" + spec.cartonWcm + "x" + spec.cartonHcm + " cm (" + r3((spec.cartonLcm * spec.cartonWcm * spec.cartonHcm) / 1000000) + " CBM/ctn) · " + spec.cartonGwKg + " kg G.W.\n" +
      "- **Reference HTS Hint**: " + spec.htsHint + " (Non-binding; confirm on https://hts.usitc.gov)\n" +
      "- **US Stack Inputs**: HTS Base " + spec.htsBasePct + "% + Section 301 " + spec.s301Pct + "% + Section 232 " + spec.s232Pct + "% + MPF 0.3464% / HMF 0.125% (US $800 de minimis suspended indefinitely 2026-06-24; IEEPA tariffs struck down 2026-02-20).\n" +
      "- **EU Stack Input**: TARIC Duty " + spec.euDutyPct + "% on CIF (recoverable import VAT separate).\n";

    return { widgetCfg: widgetCfg, widget: widgetCode, html: htmlCode, md: mdCode };
  }

  var currentPack = null;

  function refreshBuilder() {
    var spec = readSpecForm();
    currentPack = buildPackArtifacts(spec);
    var previewHost = $("ttLiveWidgetHost");
    if (previewHost && window.TradeTwinWidget) {
      window.TradeTwinWidget.mountOne(previewHost, currentPack.widgetCfg);
    }
    var codeOut = $("ttPackCodeOut");
    if (codeOut) {
      codeOut.textContent = currentPack[activePackTab] || currentPack.widget;
    }
  }

  function init() {
    // Scanner mode toggle
    var pasteToggle = $("ttTogglePasteBtn");
    var pasteDrawer = $("ttPasteDrawer");
    if (pasteToggle && pasteDrawer) {
      pasteToggle.addEventListener("click", function () {
        pasteMode = !pasteMode;
        pasteDrawer.hidden = !pasteMode;
        pasteToggle.classList.toggle("active", pasteMode);
      });
    }

    var scanBtn = $("ttScanBtn");
    if (scanBtn) {
      scanBtn.addEventListener("click", function () {
        var htmlVal = pasteMode && $("ttHtmlPaste") ? $("ttHtmlPaste").value.trim() : "";
        var urlVal = $("ttScanUrl") ? $("ttScanUrl").value.trim() : "";
        runScan({ url: urlVal, htmlPaste: htmlVal, isDemo: false });
      });
    }

    var demoLegacyBtn = $("ttDemoLegacyBtn");
    if (demoLegacyBtn) {
      demoLegacyBtn.addEventListener("click", function () {
        if ($("ttScanProduct")) $("ttScanProduct").value = SCAN_DEMOS.legacy.product;
        runScan({ htmlPaste: SCAN_DEMOS.legacy.html, product: SCAN_DEMOS.legacy.product, market: "US", isDemo: true });
      });
    }

    var demoReadyBtn = $("ttDemoReadyBtn");
    if (demoReadyBtn) {
      demoReadyBtn.addEventListener("click", function () {
        if ($("ttScanProduct")) $("ttScanProduct").value = SCAN_DEMOS.ready.product;
        runScan({ htmlPaste: SCAN_DEMOS.ready.html, product: SCAN_DEMOS.ready.product, market: "US", isDemo: true });
      });
    }

    // Spec presets
    var presetBtns = document.querySelectorAll("[data-spec-preset]");
    for (var i = 0; i < presetBtns.length; i++) {
      presetBtns[i].addEventListener("click", function (ev) {
        var key = ev.currentTarget.getAttribute("data-spec-preset");
        if (!SPEC_PRESETS[key]) return;
        for (var k = 0; k < presetBtns.length; k++) presetBtns[k].classList.remove("active");
        ev.currentTarget.classList.add("active");
        isOwnSpec = false;
        fillSpecForm(SPEC_PRESETS[key]);
        refreshBuilder();
        emitBusiness("tradetwin_pack_demo");
      });
    }

    // Spec input listeners
    var specForm = $("ttSpecForm");
    if (specForm) {
      var inputs = specForm.querySelectorAll("input,select,textarea");
      for (var j = 0; j < inputs.length; j++) {
        inputs[j].addEventListener("input", function () {
          isOwnSpec = true;
          refreshBuilder();
        });
        inputs[j].addEventListener("change", function () {
          isOwnSpec = true;
          refreshBuilder();
          if (!ownPackTracked) {
            ownPackTracked = true;
            emitBusiness("tradetwin_pack_own");
          }
        });
      }
    }

    // Output tabs
    var tabBtns = document.querySelectorAll("[data-pack-tab]");
    for (var t = 0; t < tabBtns.length; t++) {
      tabBtns[t].addEventListener("click", function (ev) {
        activePackTab = ev.currentTarget.getAttribute("data-pack-tab") || "widget";
        for (var x = 0; x < tabBtns.length; x++) tabBtns[x].classList.remove("active");
        ev.currentTarget.classList.add("active");
        refreshBuilder();
      });
    }

    // Copy & Download actions
    var copyBtn = $("ttCopyPackBtn");
    var toast = $("ttPackToast");
    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        if (!currentPack) refreshBuilder();
        var txt = currentPack[activePackTab] || "";
        if (navigator.clipboard) navigator.clipboard.writeText(txt);
        if (toast) { toast.textContent = I18N.copied; setTimeout(function () { toast.textContent = ""; }, 2000); }
        emitBusiness(isOwnSpec ? "tradetwin_export_own" : "tradetwin_export_demo");
      });
    }

    var dlBtn = $("ttDownloadPackBtn");
    if (dlBtn) {
      dlBtn.addEventListener("click", function () {
        if (!currentPack) refreshBuilder();
        var spec = readSpecForm();
        var cleanSku = (spec.sku || "sku").toLowerCase().replace(/[^a-z0-9_-]+/g, "-");
        var ext = activePackTab === "md" ? "specs.md" : activePackTab === "html" ? "spec-schema.html" : "widget-embed.html";
        var mime = activePackTab === "md" ? "text/markdown;charset=utf-8" : "text/html;charset=utf-8";
        var blob = new Blob([currentPack[activePackTab] || ""], { type: mime });
        var a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = cleanSku + "-" + ext;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
        if (toast) { toast.textContent = I18N.downloaded; setTimeout(function () { toast.textContent = ""; }, 2000); }
        emitBusiness(isOwnSpec ? "tradetwin_export_own" : "tradetwin_export_demo");
      });
    }

    // Pilot waitlist form (honest zero-charge queue via existing /subscribe)
    var pilotForm = $("ttPilotForm");
    if (pilotForm) {
      pilotForm.addEventListener("submit", async function (ev) {
        ev.preventDefault();
        var emailInput = $("ttPilotEmail");
        var msg = $("ttPilotMsg");
        var email = emailInput ? emailInput.value.trim() : "";
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) {
          if (msg) { msg.textContent = I18N.pilotErr; msg.hidden = false; }
          return;
        }
        try {
          var r = await fetch("/subscribe", {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({ email: email }),
          });
          if (r.ok) {
            if (msg) { msg.textContent = I18N.pilotStored; msg.hidden = false; }
            if (emailInput) emailInput.value = "";
            emitBusiness("tradetwin_pilot_intent");
          } else if (msg) {
            msg.textContent = I18N.pilotErr;
            msg.hidden = false;
          }
        } catch (e) {
          if (msg) { msg.textContent = I18N.pilotErr; msg.hidden = false; }
        }
      });
    }

    // Initialize builder quietly as default preview without firing _own or _demo event
    fillSpecForm(SPEC_PRESETS.cnc);
    refreshBuilder();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
