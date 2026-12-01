/* TradeTwin 3-Second Guardrailed Landed-Cost & Sample Checkout Widget v1.0
 * Standalone Shadow-DOM embed for B2B exporter product pages (WordPress / Shopify / Custom).
 * Zero cookies, zero third-party tracking, non-binding official-rule math (2026-06-24 US & EU).
 */
(function () {
  "use strict";

  var MPF_RATE = 0.003464;
  var MPF_FLOOR = 33;
  var HMF_RATE = 0.00125;

  function r2(n) { return Math.round((Number(n) + 1e-9) * 100) / 100; }
  function r3(n) { return Math.round((Number(n) + 1e-9) * 1000) / 1000; }
  function fmtUsd(n) {
    return "$" + r2(n).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }
  function fmtInt(n) {
    return Math.round(Number(n) || 0).toLocaleString("en-US");
  }
  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }
  function safeHttps(u) {
    try {
      var p = new URL(String(u || "").trim());
      return p.protocol === "https:" ? p.toString() : "";
    } catch (e) {
      return "";
    }
  }
  function safeEmail(e) {
    var s = String(e || "").trim();
    return /^[^\s@<>"]+@[^\s@<>"]+\.[^\s@<>"]{2,}$/.test(s) ? s : "";
  }

  function compute(cfg, state) {
    var qty = Math.max(1, Math.floor(Number(state.qty) || 100));
    var rawTiers = Array.isArray(cfg.tiers) && cfg.tiers.length
      ? cfg.tiers
      : [{ minQty: 100, fobLow: 5.5, fobHigh: 6.2 }];
    var tiers = rawTiers.map(function (t) {
      var lo = Math.max(0.01, Number(t.fobLow) || 1);
      var hi = Math.max(lo, Number(t.fobHigh) || lo);
      return { minQty: Math.max(1, Math.floor(Number(t.minQty) || 1)), fobLow: lo, fobHigh: hi };
    }).sort(function (a, b) { return a.minQty - b.minQty; });

    var active = tiers[0];
    var belowMoq = qty < tiers[0].minQty;
    for (var i = 0; i < tiers.length; i++) {
      if (qty >= tiers[i].minQty) active = tiers[i];
    }

    var pcs = Math.max(1, Math.floor(Number(cfg.pcsPerCarton) || 20));
    var L = Math.max(1, Number(cfg.cartonLcm) || 50);
    var W = Math.max(1, Number(cfg.cartonWcm) || 40);
    var H = Math.max(1, Number(cfg.cartonHcm) || 35);
    var gw = Math.max(0.1, Number(cfg.cartonGwKg) || 12);

    var cartons = Math.ceil(qty / pcs);
    var totalCbm = r3(cartons * ((L * W * H) / 1000000));
    var totalGw = r2(cartons * gw);
    var volKg = r2(cartons * ((L * W * H) / 5000));
    var chgKg = Math.max(totalGw, volKg);

    var mode = state.mode || "ocean_lcl";
    var freight = 0;
    if (mode === "air_express") {
      freight = r2(Math.max(45, chgKg * 5.8));
    } else if (mode === "ocean_fcl20") {
      freight = r2(Math.max(1, Math.ceil(totalCbm / 28)) * 2600);
    } else {
      freight = r2(Math.max(1, totalCbm) * 145);
    }

    var fobTotalLow = r2(active.fobLow * qty);
    var fobTotalHigh = r2(active.fobHigh * qty);
    var dest = state.destination === "EU" ? "EU" : "US";
    var dutyPct = 0, dutyLow = 0, dutyHigh = 0, feesLow = 0, feesHigh = 0, vatNote = "";

    if (dest === "US") {
      var base = Math.max(0, Math.min(100, Number(state.htsBasePct) || 0));
      var s301 = Math.max(0, Math.min(100, Number(state.s301Pct) || 0));
      var s232 = Math.max(0, Math.min(100, Number(state.s232Pct) || 0));
      dutyPct = r2(base + s301 + s232);
      dutyLow = r2((fobTotalLow * dutyPct) / 100);
      dutyHigh = r2((fobTotalHigh * dutyPct) / 100);
      var isOcean = mode !== "air_express";
      feesLow = r2(Math.max(MPF_RATE * fobTotalLow, MPF_FLOOR) + (isOcean ? HMF_RATE * fobTotalLow : 0));
      feesHigh = r2(Math.max(MPF_RATE * fobTotalHigh, MPF_FLOOR) + (isOcean ? HMF_RATE * fobTotalHigh : 0));
    } else {
      dutyPct = r2(Math.max(0, Math.min(100, Number(state.euDutyPct) || 0)));
      dutyLow = r2(((fobTotalLow + freight) * dutyPct) / 100);
      dutyHigh = r2(((fobTotalHigh + freight) * dutyPct) / 100);
      var vatLow = r2(((fobTotalLow + freight + dutyLow) * 0.19));
      var vatHigh = r2(((fobTotalHigh + freight + dutyHigh) * 0.19));
      vatNote = "Est. 19% import VAT (" + fmtUsd(vatLow) + "–" + fmtUsd(vatHigh) + ") excluded above (recoverable for EORI/VAT B2B buyers).";
    }

    var landedLow = r2(fobTotalLow + freight + dutyLow + feesLow);
    var landedHigh = r2(fobTotalHigh + freight + dutyHigh + feesHigh);

    return {
      qty: qty,
      tiers: tiers,
      active: active,
      belowMoq: belowMoq,
      cartons: cartons,
      totalCbm: totalCbm,
      totalGw: totalGw,
      chgKg: chgKg,
      freight: freight,
      fobTotalLow: fobTotalLow,
      fobTotalHigh: fobTotalHigh,
      dutyPct: dutyPct,
      dutyLow: dutyLow,
      dutyHigh: dutyHigh,
      feesLow: feesLow,
      feesHigh: feesHigh,
      landedLow: landedLow,
      landedHigh: landedHigh,
      unitLow: r2(landedLow / qty),
      unitHigh: r2(landedHigh / qty),
      vatNote: vatNote,
      dest: dest,
      mode: mode,
    };
  }

  var STYLES = [
    ":host{display:block;font-family:'Inter','Segoe UI',-apple-system,sans-serif;color:#111827;line-height:1.45}",
    ".tt-box{background:#ffffff;border:1px solid #d7dee8;border-radius:14px;padding:18px;box-shadow:0 8px 24px rgba(15,23,42,0.06)}",
    ".tt-top{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;border-bottom:1px solid #eef2f6;padding-bottom:12px;margin-bottom:14px;flex-wrap:wrap}",
    ".tt-title{font-size:15px;font-weight:700;color:#0f172a;margin:0}",
    ".tt-sub{font-size:12px;color:#475569;margin-top:2px}",
    ".tt-tag{font-size:11px;font-weight:600;color:#0f5132;background:#e8f8f0;border:1px solid #b7ebd1;padding:3px 9px;border-radius:999px;white-space:nowrap}",
    ".tt-controls{display:grid;grid-template-columns:repeat(auto-fit,minmax(135px,1fr));gap:10px;margin-bottom:12px}",
    ".tt-field label{display:block;font-size:11px;font-weight:600;color:#475569;margin-bottom:4px}",
    ".tt-field input,.tt-field select{width:100%;box-sizing:border-box;padding:7px 9px;border:1px solid #cbd5e1;border-radius:8px;font-size:13px;color:#0f172a;background:#f8fafc;font-variant-numeric:tabular-nums}",
    ".tt-tiers{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px}",
    ".tt-tier{padding:4px 10px;border-radius:999px;border:1px solid #cbd5e1;background:#fff;color:#334155;font-size:11.5px;cursor:pointer;font-variant-numeric:tabular-nums}",
    ".tt-tier.active{background:#0f172a;color:#fff;border-color:#0f172a;font-weight:600}",
    ".tt-hero{background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px 14px;display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:10px;margin-bottom:10px}",
    ".tt-unit{font-size:21px;font-weight:800;color:#0f172a;font-variant-numeric:tabular-nums}",
    ".tt-unit small{font-size:12px;font-weight:500;color:#64748b}",
    ".tt-total{font-size:12.5px;color:#334155;font-variant-numeric:tabular-nums}",
    ".tt-rows{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px;font-size:12px;color:#334155;margin-bottom:12px;font-variant-numeric:tabular-nums}",
    ".tt-row{background:#fcfcfd;border:1px solid #edf2f7;border-radius:8px;padding:7px 10px}",
    ".tt-row strong{display:block;color:#0f172a;font-size:12.5px}",
    ".tt-warn{font-size:11.5px;color:#9a3412;background:#fff7ed;border:1px solid #fed7aa;border-radius:8px;padding:6px 10px;margin-bottom:10px}",
    ".tt-actions{display:flex;flex-wrap:wrap;gap:8px;align-items:center}",
    ".tt-btn{display:inline-flex;align-items:center;justify-content:center;padding:9px 14px;border-radius:8px;font-size:12.5px;font-weight:700;text-decoration:none;cursor:pointer;border:1px solid transparent}",
    ".tt-btn-primary{background:#e84c2b;color:#fff}",
    ".tt-btn-secondary{background:#0f172a;color:#fff}",
    ".tt-foot{margin-top:10px;font-size:11px;color:#64748b;line-height:1.4}",
    ".tt-foot a{color:#0f172a;text-decoration:underline}"
  ].join("\n");

  function mountOne(el, overrideConfig) {
    if (!el) return;
    var cfg = overrideConfig;
    if (!cfg) {
      try {
        cfg = JSON.parse(el.getAttribute("data-tradetwin-config") || "{}");
      } catch (e) {
        cfg = {};
      }
    }
    var tiers = Array.isArray(cfg.tiers) && cfg.tiers.length ? cfg.tiers : [{ minQty: 100, fobLow: 5.5, fobHigh: 6.2 }];
    var state = {
      qty: tiers[0].minQty || 100,
      destination: "US",
      mode: "ocean_lcl",
      htsBasePct: Number.isFinite(Number(cfg.htsBasePct)) ? Number(cfg.htsBasePct) : 2.5,
      s301Pct: Number.isFinite(Number(cfg.s301Pct)) ? Number(cfg.s301Pct) : 25,
      s232Pct: Number.isFinite(Number(cfg.s232Pct)) ? Number(cfg.s232Pct) : 0,
      euDutyPct: Number.isFinite(Number(cfg.euDutyPct)) ? Number(cfg.euDutyPct) : 3.7,
    };

    var root = el.shadowRoot || el.attachShadow({ mode: "open" });

    function render() {
      var res = compute(cfg, state);
      var sampleUrl = safeHttps(cfg.sampleUrl);
      var email = safeEmail(cfg.rfqEmail);
      var subject = encodeURIComponent("Formal Quote Request: " + (cfg.productName || "OEM SKU") + " (" + (cfg.sku || "SKU") + ") — " + res.qty + " pcs");
      var body = encodeURIComponent(
        "Hello " + (cfg.brand || "Sales Team") + ",\n\n" +
        "Please send a formal 24h Proforma Invoice / Quote:\n" +
        "- Product: " + (cfg.productName || "OEM Component") + " (" + (cfg.sku || "") + ")\n" +
        "- Quantity: " + res.qty + " pcs (" + res.cartons + " cartons / " + res.totalCbm + " CBM)\n" +
        "- Destination: " + res.dest + " via " + res.mode + "\n" +
        "- Indicative FOB Guardrail Seen: " + fmtUsd(res.active.fobLow) + "–" + fmtUsd(res.active.fobHigh) + "/pc\n\n" +
        "Company Name:\nDestination Port / ZIP:\nTarget Spec / Drawing Notes:\n"
      );
      var mailHref = email ? ("mailto:" + email + "?subject=" + subject + "&body=" + body) : "#";

      var tierButtons = res.tiers.map(function (t) {
        var isAct = res.active.minQty === t.minQty && !res.belowMoq;
        return '<button type="button" class="tt-tier' + (isAct ? " active" : "") + '" data-minqty="' + t.minQty + '">≥' + fmtInt(t.minQty) + " pcs (" + fmtUsd(t.fobLow) + "–" + fmtUsd(t.fobHigh) + " FOB)</button>";
      }).join("");

      var tariffControls = state.destination === "US"
        ? '<div class="tt-field"><label>US HTS Base %</label><input type="number" step="0.1" min="0" max="100" data-k="htsBasePct" value="' + esc(state.htsBasePct) + '"></div>' +
          '<div class="tt-field"><label>Section 301 %</label><select data-k="s301Pct">' +
          [0, 7.5, 10, 15, 25, 50, 100].map(function (v) {
            return '<option value="' + v + '"' + (Number(state.s301Pct) === v ? " selected" : "") + ">" + v + "%</option>";
          }).join("") +
          "</select></div>" +
          '<div class="tt-field"><label>Section 232 %</label><input type="number" step="0.5" min="0" max="100" data-k="s232Pct" value="' + esc(state.s232Pct) + '"></div>'
        : '<div class="tt-field"><label>EU TARIC Duty %</label><input type="number" step="0.1" min="0" max="100" data-k="euDutyPct" value="' + esc(state.euDutyPct) + '"></div>';

      root.innerHTML =
        "<style>" + STYLES + "</style>" +
        '<div class="tt-box">' +
          '<div class="tt-top">' +
            '<div><p class="tt-title">' + esc(cfg.productName || "Factory Direct Landed-Cost Estimator") + " · " + esc(cfg.sku || "SKU") + '</p>' +
            '<div class="tt-sub">' + esc(cfg.brand || "Verified Manufacturer") + " · Master carton " + res.cartons + " ctn (" + res.totalCbm + " CBM / " + res.totalGw + " kg G.W.)</div></div>" +
            '<span class="tt-tag">2026 Official Duty Stack</span>' +
          "</div>" +
          '<div class="tt-tiers">' + tierButtons + "</div>" +
          '<div class="tt-controls">' +
            '<div class="tt-field"><label>Order Qty (pcs)</label><input type="number" min="1" step="10" data-k="qty" value="' + esc(state.qty) + '"></div>' +
            '<div class="tt-field"><label>Destination</label><select data-k="destination"><option value="US"' + (state.destination === "US" ? " selected" : "") + '>United States</option><option value="EU"' + (state.destination === "EU" ? " selected" : "") + '>European Union</option></select></div>' +
            '<div class="tt-field"><label>Freight Mode</label><select data-k="mode">' +
              '<option value="ocean_lcl"' + (state.mode === "ocean_lcl" ? " selected" : "") + '>Ocean LCL ($145/CBM)</option>' +
              '<option value="air_express"' + (state.mode === "air_express" ? " selected" : "") + '>Air Express ($5.8/kg)</option>' +
              '<option value="ocean_fcl20"' + (state.mode === "ocean_fcl20" ? " selected" : "") + '>20GP FCL ($2,600)</option>' +
            "</select></div>" +
            tariffControls +
          "</div>" +
          (res.belowMoq ? '<div class="tt-warn">Requested quantity (' + fmtInt(res.qty) + " pcs) is below standard MOQ (" + fmtInt(res.tiers[0].minQty) + " pcs). Order an engineering sample first or request custom small-batch pricing.</div>" : "") +
          '<div class="tt-hero">' +
            '<div><div class="tt-unit">' + fmtUsd(res.unitLow) + " – " + fmtUsd(res.unitHigh) + ' <small>/ unit landed (' + esc(res.dest) + ')</small></div>' +
            '<div class="tt-total">Total Est. Landed: <strong>' + fmtUsd(res.landedLow) + " – " + fmtUsd(res.landedHigh) + "</strong></div></div>" +
          "</div>" +
          '<div class="tt-rows">' +
            '<div class="tt-row">FOB Goods Guardrail<strong>' + fmtUsd(res.fobTotalLow) + " – " + fmtUsd(res.fobTotalHigh) + "</strong></div>" +
            '<div class="tt-row">Est. Freight (' + res.totalCbm + ' CBM)<strong>' + fmtUsd(res.freight) + "</strong></div>" +
            '<div class="tt-row">Duties (' + res.dutyPct + '%)' + (res.dest === "US" ? " + MPF/HMF" : "") + '<strong>' + fmtUsd(res.dutyLow + res.feesLow) + " – " + fmtUsd(res.dutyHigh + res.feesHigh) + "</strong></div>" +
          "</div>" +
          '<div class="tt-actions">' +
            (sampleUrl
              ? '<a class="tt-btn tt-btn-primary" href="' + esc(sampleUrl) + '" target="_blank" rel="noopener noreferrer">Order Sample ($' + esc(cfg.sampleUsd || 45) + " · " + esc(cfg.sampleDays || "5–7d") + ")</a>"
              : (email ? '<a class="tt-btn tt-btn-primary" href="' + esc(mailHref) + '">Request Sample ($' + esc(cfg.sampleUsd || 45) + " · " + esc(cfg.sampleDays || "5–7d") + ")</a>" : "")) +
            (email ? '<a class="tt-btn tt-btn-secondary" href="' + esc(mailHref) + '">Lock Exact 24h FOB/DDP Quote</a>' : "") +
          "</div>" +
          '<div class="tt-foot">' +
            (res.vatNote ? esc(res.vatNote) + " " : "") +
            "Indicative range protects supplier floor pricing and never constitutes a customs classification ruling (HTS hint: " + esc(cfg.htsHint || "confirm on hts.usitc.gov") + '). Verify rates on <a href="https://hts.usitc.gov/" target="_blank" rel="noopener noreferrer">hts.usitc.gov</a> · Powered by <a href="https://source.agiscorecard.com/tradetwin?utm_source=widget&amp;utm_medium=embed&amp;utm_campaign=tradetwin-audit-en" target="_blank" rel="noopener">TradeTwin</a>.' +
          "</div>" +
        "</div>";

      var inputs = root.querySelectorAll("[data-k]");
      for (var j = 0; j < inputs.length; j++) {
        inputs[j].addEventListener("change", function (ev) {
          var k = ev.target.getAttribute("data-k");
          state[k] = (k === "destination" || k === "mode") ? ev.target.value : Number(ev.target.value);
          render();
        });
      }
      var btns = root.querySelectorAll("[data-minqty]");
      for (var b = 0; b < btns.length; b++) {
        btns[b].addEventListener("click", function (ev) {
          state.qty = Number(ev.currentTarget.getAttribute("data-minqty")) || 100;
          render();
        });
      }
    }

    render();
  }

  function mountAll() {
    var nodes = document.querySelectorAll(".tradetwin-landed-widget,[data-tradetwin-config]");
    for (var i = 0; i < nodes.length; i++) {
      if (!nodes[i].hasAttribute("data-tradetwin-mounted")) {
        nodes[i].setAttribute("data-tradetwin-mounted", "1");
        mountOne(nodes[i]);
      }
    }
  }

  window.TradeTwinWidget = { mountAll: mountAll, mountOne: mountOne, compute: compute };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountAll);
  } else {
    mountAll();
  }
})();
