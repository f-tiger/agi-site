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
      autoFillBtn: "Auto-Fill Step 2 Builder with Extracted Specs ->",
      autoFillDone: "Populated Step 2 Builder below",
      downloadAuditBtn: "Download Developer Fix Checklist (.md)",
      reportActionHint: "Turn this audit into deployable schema & a 3-second landed-cost widget:",
      compilingBatch: "Compiling multi-SKU catalog...",
      compileBatchBtn: "Compile Multi-SKU Spec Hub + llms.txt",
      batchEmptyErr: "Paste or upload a CSV with headers and at least 1 SKU row.",
      batchCompiledMsg: "Compiled {n} SKU(s) into /llms.txt + ItemList JSON-LD + /specs-catalog.md.",
      autoExtracting: "Discovering sitemap.xml & extracting SKU pages...",
      autoExtractBtn: "Auto-Extract SKUs from Website",
      autoExtractUrlErr: "Enter a public https:// factory domain or sitemap URL above.",
      autoExtractedMsg: "Auto-discovered & compiled {n} product page(s) from website into CSV + /llms.txt.",
      checkoutLiveLabel: "Live Self-Serve Checkout Active: 1–3 SKUs free · Unlock 4–50 SKUs per CSV for $39 one-time.",
      checkoutWeb3LiveLabel: "Live Self-Serve Checkout Active: 1–3 SKUs free · Instant 39 USDT (BEP-20) on-chain pass unlocks up to 50 SKUs/batch.",
      checkoutClosedLabel: "Honest checkout status: 1–3 SKUs/batch are 100% free right now. The $39 one-time 50-SKU Batch Pass awaits payment-link activation (zero charge today).",
      unlockBtnLabel: "Unlock 50-SKU Batch Pass ($39 One-Time)",
      unlockWeb3BtnLabel: "Unlock 50-SKU Pass (39 USDT Instant)",
      passNoteWeb3Live: "Live self-serve rail: BNB Smart Chain BEP-20 USDT (Chain ID 56) with finalized-block verification & instant stateless token delivery. 1–3 SKU batches remain 100% free.",
      passNoteClosed: "Honest checkout status: 1–3 SKU batches are free today and zero charges can occur while self-serve rails are offline.",
      web3ConsentErr: "Tick the confirmation box first (exact 6-decimal BEP-20 USDT on BNB Smart Chain, Chain ID 56).",
      web3Quoting: "Reserving unique 6-decimal USDT quote...",
      web3QuoteBtn: "Generate Exact 39.00xxxx USDT Order",
      web3Verifying: "Verifying finalized BSC block...",
      web3VerifyBtn: "Verify & Claim Token",
      web3TxErr: "Paste a valid 66-character 0x... BSC transaction hash.",
      web3PendingFinality: "Tx found in block {txb} (finalized head: {fin}). Wait ~15s and click Verify again.",
      web3QuoteReady: "Order #{id} reserved: send exact BEP-20 USDT amount before window expiry, then paste TxHash.",
      pilotStored: "Recorded in Pro Cloud waitlist (zero charge). Need 4–50 SKUs today? Use the live 50-SKU Batch Pass on the left.",
      pilotErr: "Enter a valid corporate email address.",
      prefillNotice: 'Diagnostic URL prefilled — click "Run Live Audit" above to run the 6-gate check (zero network scan fires until you click).',
      copyShareLinkBtn: "Copy Shareable Audit Link",
      copiedShareLink: "Copied Shareable Audit Link",
      voucherBadge: "VERIFIED ON-CHAIN · COMMERCIAL RECEIPT",
      voucherTitle: "Commercial Receipt / Technical Service Voucher",
      voucherDefaultBuyer: "(Corporate / Export Operations Buyer — enter company title above if needed)",
      voucherServiceDesc: "TradeTwin AI — 50-SKU B2B Catalog /llms.txt & ItemList JSON-LD Batch Compiler Pass (One-Time Technical Software Service, $0 Recurring)",
      voucherNote:
        "Accounting & privacy disclosure: International digital software technical service receipt and verified on-chain settlement voucher for corporate expense reimbursement. Explicitly not a PRC State Taxation Administration VAT invoice (fapiao). Buyer / Company Title is rendered 100% in local browser memory — 0 PII transmitted to or stored on server.",
    },
    zh: {
      scanning: "正在实时抓取 HTTP / robots.txt / JSON-LD 结构化规格...",
      scanBtn: "立即实测诊断",
      copied: "已复制到剪贴板",
      downloaded: "文件已下载",
      enterUrlErr: "请输入公开 https:// 独立站产品页网址，或切换至「粘贴网页 HTML 源码」模式。",
      wafHint: "提示：若独立站防火墙拦截海外爬虫，可在浏览器右键「查看网页源代码」粘贴至下方直接体检。",
      copyPrompt: "复制测试词",
      autoFillBtn: "一键带入第二步生成整改代码包 ->",
      autoFillDone: "已自动填入第二步工作台",
      downloadAuditBtn: "下载技术整改工单 (.md 发给建站技术)",
      reportActionHint: "下一步：把体检结果直接转化为可上线代码与 3 秒核价插件：",
      compilingBatch: "正在批量编译多 SKU 规格中枢...",
      compileBatchBtn: "批量生成多 SKU 规格中枢 + /llms.txt",
      batchEmptyErr: "请粘贴或上传包含表头及至少 1 行产品数据的 CSV 表格。",
      batchCompiledMsg: "已成功编译 {n} 款 SKU 的 /llms.txt、ItemList JSON-LD 与 /specs-catalog.md。",
      autoExtracting: "正在抓取 sitemap.xml 并自动提取产品参数...",
      autoExtractBtn: "输入独立站网址自动抓产品",
      autoExtractUrlErr: "请输入公开 https:// 工厂独立站域名或 sitemap 网址。",
      autoExtractedMsg: "已从网站自动抓取 {n} 款产品填入表格，并同步生成 /llms.txt 与 ItemList JSON-LD。",
      checkoutLiveLabel: "自助收款已就绪：每次 1–3 款 SKU 永久免费 · 单次 $39 买断解锁 50 款 SKU 批量编译。",
      checkoutWeb3LiveLabel: "自助收款已开通：每次 1–3 款 SKU 永久免费 · 39 USDT (BEP-20) 链上自动核验当场签发 50-SKU 通行证。",
      checkoutClosedLabel: "收款状态如实披露：每次 1–3 款 SKU 批量编译当前 100% 免费可用；50 款 SKU 批量通行证待激活（当前零扣费）。",
      unlockBtnLabel: "解锁 50-SKU 批量编译通行证 ($39 买断)",
      unlockWeb3BtnLabel: "立即解锁 50-SKU 通行证 (39 USDT 秒发码)",
      passNoteWeb3Live: "实时收款状态：BNB Smart Chain (BEP-20 USDT, Chain ID 56) 链上终局核验通道已在线开启，付款确认后当场签发 tt_w3_... 通行证；1–3 款批量编译永久免费。",
      passNoteClosed: "收款状态如实披露：当前收款通道处于安全关闭状态，每次 1–3 款 SKU 免费可用，零扣费。",
      web3ConsentErr: "请先勾选确认框（确认使用 BNB Smart Chain BEP-20 网络转入精确到 6 位小数的 USDT）。",
      web3Quoting: "正在锁链生成专属 6 位小数订单...",
      web3QuoteBtn: "生成专属 39.00xxxx USDT 订单",
      web3Verifying: "正在核验 BSC 终局区块...",
      web3VerifyBtn: "链上核验并领码",
      web3TxErr: "请粘贴 0x 开头的 66 位 BSC 交易哈希（TxHash）。",
      web3PendingFinality: "已检测到交易所在区块 {txb}（当前终局区块 {fin}），请等待约 15 秒后再点一次核验。",
      web3QuoteReady: "订单 #{id} 已锁定：请在有效期内转入精确金额后粘贴 TxHash 领码。",
      pilotStored: "已登记至 Pro 云托管内测队列（零扣费）。若需立即编译 4–50 款 SKU，可直接使用左侧 50-SKU 通行证。",
      pilotErr: "请输入有效的企业或工作邮箱。",
      prefillNotice: "已为您预填待检独立站网址 — 请点击上方「立即实测诊断」开始 6 项抓取检测（未点击前绝不自动发起扫描）。",
      copyShareLinkBtn: "复制可分享诊断链接",
      copiedShareLink: "已复制诊断分享链接",
      voucherBadge: "链上终局已核验 · 财务报销凭证",
      voucherTitle: "商业收据 / 软件技术服务报销入账凭证 (Commercial Receipt / Technical Service Voucher)",
      voucherDefaultBuyer: "（采购企业 —— 如需报销抬头请在上方输入框本地填写）",
      voucherServiceDesc: "TradeTwin AI — 50-SKU 外贸独立站 /llms.txt 与 ItemList JSON-LD 批量编译通行证（一次性软件技术服务，无自动续费）",
      voucherNote:
        "财务合规与隐私声明：本单据为跨境数字软件技术服务商业收据及链上终局结算核验凭证，供企业内部财务报销入账归档；明确非中国国家税务总局监制增值税专用/普通发票（非税务抵扣 Fapiao）。采购企业抬头 100% 在本地浏览器内存生成，服务端 0 上传、0 留存。",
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

  function shouldSuppressBeacon() {
    try {
      if (typeof navigator !== "undefined" && navigator) {
        if (navigator.doNotTrack === "1" || navigator.globalPrivacyControl === true) return true;
      }
    } catch (e) {}
    try {
      if (typeof localStorage !== "undefined" && localStorage && localStorage.getItem("fleet_ga4_choice_v1") === "denied") {
        return true;
      }
    } catch (e) {}
    try {
      if (typeof location !== "undefined" && location) {
        var path = String(location.pathname || "");
        if (path.indexOf("/__ci") === 0) return true;
        var rawSearch = String(location.search || "").replace(/^\?/, "");
        if (rawSearch) {
          var parts = rawSearch.split("&");
          for (var i = 0; i < parts.length; i++) {
            if (!parts[i]) continue;
            var eq = parts[i].indexOf("=");
            var k = decodeURIComponent(eq === -1 ? parts[i] : parts[i].slice(0, eq)).toLowerCase();
            var v = eq === -1 ? "" : decodeURIComponent(parts[i].slice(eq + 1)).toLowerCase();
            if (["ci", "__ci", "__probe", "qa", "__qa"].some(function (qk) { return qk === k; })) return true;
            if (k === "utm_source" && v === "verify") return true;
          }
        }
      }
    } catch (e) {}
    return false;
  }

  function emitBusiness(name) {
    try {
      window.dispatchEvent(new CustomEvent("fleet:business", { detail: { name: name } }));
    } catch (e) {}
    try {
      if (!shouldSuppressBeacon() && navigator.sendBeacon) {
        var shortLabel = name.replace(/^tradetwin_/, "");
        navigator.sendBeacon("/e", JSON.stringify({ n: "tradetwin_action", l: shortLabel, p: location.pathname }));
      }
    } catch (e) {}
  }

  // Human-verified funnel mirror (2026-12-04). The shared consent runtime emits
  // fleet:funnel with one of five fixed names only after a trusted pointer/key/
  // touch interaction on a non-webdriver page; D1 gets the same fixed name and
  // the fixed source action as label. Intent only, never a purchase.
  var FUNNEL_EVENTS = ["tool_use_verified", "scan_submit", "checkout_quote_click", "fiat_demand_click", "matrix_bridge_click"];
  try {
    window.addEventListener("fleet:funnel", function (event) {
      try {
        var d = (event && event.detail) || {};
        if (FUNNEL_EVENTS.indexOf(d.name) === -1 || shouldSuppressBeacon() || !navigator.sendBeacon) return;
        var source = String(d.tool || "").replace(/^tradetwin_/, "").replace(/[^a-z0-9_-]/g, "").slice(0, 40);
        navigator.sendBeacon("/e", JSON.stringify({ n: d.name, l: source, p: location.pathname }));
      } catch (e) {}
    });
  } catch (e) {}

  function triggerDownload(filename, content, mime) {
    var blob = new Blob([content || ""], { type: mime || "text/plain;charset=utf-8" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
  }

  var SHAREABLE_BLOCKED_SUFFIXES = [
    ".local", ".localhost", ".internal", ".invalid", ".test", ".example",
    ".lan", ".home", ".arpa", ".onion", ".workers.dev", ".pages.dev", ".localdomain"
  ];

  function validateShareableScanUrl(raw) {
    if (typeof raw !== "string") return null;
    var trimmed = raw.trim();
    if (!trimmed || trimmed.length > 512) return null;
    if (/[\u0000-\u001f\u007f]/.test(trimmed)) return null;
    if (!/^https?:\/\//i.test(trimmed)) return null;
    var authorityPart = trimmed.split(/[?#]/)[0];
    if (authorityPart.indexOf("\\") !== -1) return null;

    var proto = "";
    var rawHost = "";
    var port = "";
    var pathname = "/";
    var search = "";

    if (typeof URL === "function") {
      var u;
      try {
        u = new URL(trimmed);
      } catch (e) {
        return null;
      }
      if (u.protocol !== "https:" && u.protocol !== "http:") return null;
      if (u.username || u.password) return null;
      proto = u.protocol;
      port = u.port || "";
      rawHost = String(u.hostname || "").toLowerCase();
      var cleanHost = rawHost.replace(/\.$/, "");
      if (!cleanHost || cleanHost.slice(-1) === "." || cleanHost === "localhost" || cleanHost.indexOf(":") !== -1 || cleanHost.charAt(0) === "[" || cleanHost.slice(-1) === "]") {
        return null;
      }
      if (port && !((proto === "https:" && port === "443") || (proto === "http:" && port === "80"))) {
        return null;
      }
      if (rawHost !== cleanHost) u.hostname = cleanHost;
      rawHost = cleanHost;
      u.hash = "";
      pathname = u.pathname || "/";
      search = u.search || "";
    } else {
      var m = /^(https?:)\/\/([^/?#]*)([^?#]*)(\?[^#]*)?(?:#[\s\S]*)?$/i.exec(trimmed);
      if (!m) return null;
      proto = m[1].toLowerCase();
      var auth = m[2];
      if (!auth || auth.indexOf("@") !== -1 || auth.indexOf("[") !== -1 || auth.indexOf("]") !== -1) return null;
      var colonIdx = auth.indexOf(":");
      if (colonIdx !== -1) {
        if (auth.indexOf(":", colonIdx + 1) !== -1) return null;
        port = auth.slice(colonIdx + 1);
        if (!/^\d+$/.test(port)) return null;
        if (!((proto === "https:" && port === "443") || (proto === "http:" && port === "80"))) return null;
        rawHost = auth.slice(0, colonIdx).toLowerCase();
      } else {
        rawHost = auth.toLowerCase();
      }
      rawHost = rawHost.replace(/\.$/, "");
      if (!rawHost || rawHost.slice(-1) === "." || rawHost === "localhost") return null;
      pathname = m[3] || "/";
      search = m[4] || "";
    }

    var selfSuf = ".source.agiscorecard.com";
    if (rawHost === "source.agiscorecard.com" || rawHost.slice(-selfSuf.length) === selfSuf) {
      return null;
    }
    var labels = rawHost.split(".");
    if (labels.length < 2) return null;
    for (var i = 0; i < labels.length; i++) {
      var l = labels[i];
      if (!l || l.length > 63 || !/^[a-z0-9-]+$/.test(l) || l.charAt(0) === "-" || l.slice(-1) === "-") {
        return null;
      }
    }
    var tld = labels[labels.length - 1];
    if (!/^[a-z]{2,24}$/.test(tld)) return null;
    for (var s = 0; s < SHAREABLE_BLOCKED_SUFFIXES.length; s++) {
      var suf = SHAREABLE_BLOCKED_SUFFIXES[s];
      if (rawHost === suf.slice(1) || rawHost.slice(-suf.length) === suf) return null;
    }
    return proto + "//" + rawHost + pathname + search;
  }

  function toCanonicalHttpsScanUrl(raw) {
    var valid = validateShareableScanUrl(raw);
    if (!valid) return null;
    return valid.replace(/^http:\/\//i, "https://");
  }

  function consumeShareableUrlFromLocation() {
    try {
      if (typeof location === "undefined" || !location || !location.search) return null;
      var rawSearch = String(location.search || "").replace(/^\?/, "");
      if (!rawSearch) return null;
      var pairs = rawSearch.split("&");
      var foundKey = false;
      var rawValues = [];
      var keptPairs = [];
      for (var i = 0; i < pairs.length; i++) {
        var pair = pairs[i];
        if (!pair) continue;
        var eq = pair.indexOf("=");
        var rawK = eq === -1 ? pair : pair.slice(0, eq);
        var rawV = eq === -1 ? "" : pair.slice(eq + 1);
        var decK = "";
        var decV = "";
        try {
          decK = decodeURIComponent(rawK.replace(/\+/g, " "));
        } catch (e) {
          decK = rawK;
        }
        if (String(decK).toLowerCase() === "url") {
          foundKey = true;
          if (decK === "url") {
            try {
              decV = decodeURIComponent(rawV.replace(/\+/g, " "));
            } catch (e2) {
              decV = rawV;
            }
            rawValues.push(decV);
          }
        } else {
          keptPairs.push(pair);
        }
      }
      if (!foundKey) return null;
      var qs = keptPairs.join("&");
      var cleanRel = (location.pathname || "/") + (qs ? "?" + qs : "") + (location.hash || "");
      if (typeof history !== "undefined" && history && typeof history.replaceState === "function") {
        history.replaceState(null, "", cleanRel);
      }
      return rawValues.length === 1 ? rawValues[0] : "";
    } catch (e) {
      return null;
    }
  }

  // Strip ?url= synchronously at script execution BEFORE deferred ES modules (consent.mjs) evaluate location.search.
  var pendingShareableUrlParam = consumeShareableUrlFromLocation();

  function maskPassToken(tok) {
    var s = String(tok || "").trim();
    if (!s) return "tt_verified.[HMAC-MASKED]";
    var dot = s.indexOf(".");
    var pub = dot > 0 ? s.slice(0, dot) : s.slice(0, 12);
    return pub.slice(0, 28) + ".[HMAC-MASKED]";
  }

  function cleanCompanyTitle(raw) {
    return String(raw == null ? "" : raw)
      .replace(/[\u0000-\u001f\u007f]+/g, " ")
      .replace(/\s+/g, " ")
      .trim()
      .slice(0, 120);
  }

  function buildCommercialReceiptHtml(receiptState, companyTitle, lang) {
    var st = receiptState && typeof receiptState === "object" ? receiptState : {};
    var useZh = lang ? String(lang).toLowerCase().indexOf("zh") === 0 : isZh;
    var rawOrd = String(st.orderId || "verified").replace(/^tt_/, "").slice(0, 48);
    var receiptNo = "TT-RCPT-" + rawOrd;
    var issuedAt = String(st.issuedAtUtc || new Date().toISOString().replace(/\.\d{3}Z$/, "Z"));
    var cleanTitle = cleanCompanyTitle(companyTitle);
    var buyerFallback = useZh
      ? "（采购企业 —— 本地留空未填）"
      : "(Corporate Buyer — optional company title left blank)";
    var buyerText = cleanTitle || buyerFallback;
    var amountUsdt = String(st.amountUsdt || "39.00");
    var chainLabel = String(st.chainLabel || "BNB Smart Chain (BEP-20, Chain ID 56)");
    var contractAddr = String(st.contractAddress || "0x55d398326f99059ff775485246999027b3197955");
    var recipientAddr = String(st.recipientAddress || "");
    var txHash = String(st.txHash || "");
    var maskedToken = maskPassToken(st.tokenPrefix || st.token || "");

    var docTitle = useZh
      ? "商业收据 / 软件技术服务报销入账凭证 — " + receiptNo
      : "Commercial Receipt / Technical Service Voucher — " + receiptNo;
    var heading = useZh
      ? "商业收据 / 软件技术服务报销入账凭证 (Commercial Receipt / Technical Service Voucher)"
      : "Commercial Receipt / Technical Service Voucher";
    var badge = useZh
      ? "链上终局结算已核验 · 商业技术服务收据"
      : "VERIFIED ON-CHAIN SETTLEMENT · COMMERCIAL RECEIPT";
    var serviceDesc = useZh
      ? "TradeTwin AI — 50-SKU 外贸独立站 /llms.txt 与 ItemList JSON-LD 批量编译通行证（一次性软件技术服务，$0 自动续费）"
      : "TradeTwin AI — 50-SKU B2B Catalog /llms.txt & ItemList JSON-LD Batch Compiler Pass (One-Time Technical Software Service, $0 Recurring)";
    var note = useZh
      ? "财务合规与隐私声明：本文件系跨境数字软件技术服务商业收据及区块链终局结算核验凭证，仅供企业内部财务报销入账留档；明确非中国国家税务总局监制增值税专用发票或普通发票（非税务抵扣 Fapiao）。采购企业抬头 100% 由浏览器本地内存生成，服务端 0 上传、0 存储。"
      : "Accounting & Privacy Disclosure: This document is an international digital software technical service commercial receipt and verified blockchain settlement voucher for corporate expense reimbursement. Explicitly not a PRC State Taxation Administration VAT invoice (fapiao). Buyer / Company Title was entered 100% in local browser memory — 0 PII transmitted to or stored on server.";

    var rows = useZh
      ? [
          ["单据编号 (Receipt No.)", esc(receiptNo)],
          ["签发时间 (Issued UTC)", esc(issuedAt)],
          ["采购企业 / 报销抬头 (Buyer / Company Title)", esc(buyerText)],
          ["服务提供方 (Service Provider)", "SourceRadar &middot; TradeTwin AI (https://source.agiscorecard.com/tradetwin)"],
          ["软件技术服务项目 (Technical Service)", esc(serviceDesc)],
          ["实付结算金额 (Amount Paid)", "<strong>" + esc(amountUsdt) + " USDT</strong>（标价 39.00 USDT / 折合 $39.00 USD 一次性买断）"],
          ["结算网络与合约 (Settlement Network)", esc(chainLabel) + " &middot; USDT Contract <code>" + esc(contractAddr) + "</code>"],
          ["链上终局交易哈希 (Verified BSC TxHash)", "<code>" + esc(txHash) + "</code>" + (recipientAddr ? "<br>收款地址 (Recipient): <code>" + esc(recipientAddr) + "</code>" : "")],
          ["通行证脱敏编号 (Pass Reference)", "<code>" + esc(maskedToken) + "</code>"],
        ]
      : [
          ["Receipt Number", esc(receiptNo)],
          ["Issued Timestamp (UTC)", esc(issuedAt)],
          ["Buyer / Company Title", esc(buyerText)],
          ["Service Provider", "SourceRadar &middot; TradeTwin AI (https://source.agiscorecard.com/tradetwin)"],
          ["Technical Service Description", esc(serviceDesc)],
          ["Settlement Amount Paid", "<strong>" + esc(amountUsdt) + " USDT</strong> (List Price: 39.00 USDT / $39.00 USD equiv. &middot; One-Time)"],
          ["Blockchain Settlement Network", esc(chainLabel) + " &middot; USDT Contract <code>" + esc(contractAddr) + "</code>"],
          ["Verified Finalized TxHash", "<code>" + esc(txHash) + "</code>" + (recipientAddr ? "<br>Recipient: <code>" + esc(recipientAddr) + "</code>" : "")],
          ["Masked Pass Reference", "<code>" + esc(maskedToken) + "</code>"],
        ];

    var trHtml = rows
      .map(function (pair) {
        return "<tr><th>" + pair[0] + "</th><td>" + pair[1] + "</td></tr>";
      })
      .join("\n        ");

    return (
      "<!DOCTYPE html>\n" +
      '<html lang="' + (useZh ? "zh-CN" : "en") + '">\n' +
      "<head>\n" +
      '  <meta charset="UTF-8">\n' +
      '  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n' +
      '  <meta name="referrer" content="no-referrer">\n' +
      '  <meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\';">\n' +
      "  <title>" + esc(docTitle) + "</title>\n" +
      "  <style>\n" +
      '    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Microsoft YaHei", sans-serif; background: #ffffff; color: #111827; margin: 0; padding: 28px 16px; line-height: 1.5; }\n' +
      "    .sheet { max-width: 720px; margin: 0 auto; border: 1.5px solid #111827; border-radius: 8px; padding: 24px; }\n" +
      "    .badge { display: inline-block; font-size: 11px; font-weight: 700; letter-spacing: 0.05em; text-transform: uppercase; border: 1px solid #374151; padding: 2px 8px; border-radius: 999px; color: #111827; margin-bottom: 8px; }\n" +
      "    h1 { font-size: 18px; margin: 0 0 16px; color: #111827; }\n" +
      "    table { width: 100%; border-collapse: collapse; font-size: 13px; }\n" +
      "    th, td { border: 1px solid #d1d5db; padding: 9px 11px; text-align: left; vertical-align: top; overflow-wrap: anywhere; word-break: break-word; }\n" +
      "    th { width: 32%; background: #f9fafb; color: #374151; font-weight: 700; }\n" +
      '    code { font-family: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace; font-size: 12px; word-break: break-all; }\n' +
      "    .note { margin-top: 14px; font-size: 12px; color: #374151; border-top: 1px dashed #9ca3af; padding-top: 10px; }\n" +
      "  </style>\n" +
      "</head>\n" +
      "<body>\n" +
      '  <div class="sheet">\n' +
      '    <div class="badge">' + esc(badge) + "</div>\n" +
      "    <h1>" + esc(heading) + "</h1>\n" +
      "    <table>\n" +
      "      <tbody>\n" +
      "        " + trHtml + "\n" +
      "      </tbody>\n" +
      "    </table>\n" +
      '    <p class="note">' + esc(note) + "</p>\n" +
      "  </div>\n" +
      "</body>\n" +
      "</html>\n"
    );
  }

  if (typeof window !== "undefined" && window) {
    window.TradeTwinApp = {
      shouldSuppressBeacon: shouldSuppressBeacon,
      validateShareableScanUrl: validateShareableScanUrl,
      buildCommercialReceiptHtml: buildCommercialReceiptHtml,
      maskPassToken: maskPassToken,
    };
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
  var lastScanReport = null;
  var lastScanIsDemo = false;

  function buildAuditMarkdownClient(report) {
    var target = report.finalUrl || "HTML Snapshot Audit";
    var lines = [
      "# TradeTwin AI — B2B Website AI-Sourcing & Conversion Audit Handoff",
      "",
      "- **Target Audited**: " + target,
      "- **Overall Readiness Score**: **" + (report.overallScore || 0) + "/100** (" + (report.grade || "Audit") + ")",
      "- **Audit Date**: 2026-11-30",
      "- **Workbench**: https://source.agiscorecard.com/tradetwin",
      "",
      "## 1. Six-Gate Engineering Breakdown",
    ];
    (report.checks || []).forEach(function (c) {
      lines.push("- **[" + String(c.status || "").toUpperCase() + " · " + c.score + "/" + c.maxScore + "] " + c.title + "**");
      lines.push("  - Evidence: " + c.evidence);
      lines.push("  - Developer Fix: " + c.fix);
    });
    lines.push("");
    lines.push("## 2. Live Buyer-Intent Prompts for Multi-Session (n=3–5) Verification");
    (report.verificationPrompts || []).forEach(function (p, idx) {
      lines.push((idx + 1) + ". **[" + p.engine + "]** `" + p.prompt + "`");
    });
    lines.push("");
    return lines.join("\n");
  }

  function renderScanReport(data, isDemo) {
    var box = $("ttScanReport");
    if (!box) return;
    lastScanReport = data;
    lastScanIsDemo = !!isDemo;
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

    var shareTarget = !isDemo
      ? toCanonicalHttpsScanUrl(data.finalUrl || (!pasteMode && $("ttScanUrl") ? $("ttScanUrl").value : ""))
      : null;

    var actionBarHtml =
      '<div class="tt-report-actions">' +
        '<span class="tt-report-actions-hint">' + esc(I18N.reportActionHint) + "</span>" +
        (data.candidateSpec
          ? '<button id="ttAutoFillStep2Btn" type="button" class="tt-btn tt-btn-primary tt-btn-sm">' + esc(I18N.autoFillBtn) + "</button>"
          : "") +
        '<button id="ttDownloadAuditMdBtn" type="button" class="tt-btn tt-btn-secondary tt-btn-sm">' + esc(I18N.downloadAuditBtn) + "</button>" +
        (shareTarget
          ? '<button id="ttCopyShareLinkBtn" type="button" class="tt-btn tt-btn-secondary tt-btn-sm">' + esc(I18N.copyShareLinkBtn) + "</button>"
          : "") +
      "</div>";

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
      actionBarHtml +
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

    var autoFillBtn = $("ttAutoFillStep2Btn");
    if (autoFillBtn && data.candidateSpec) {
      autoFillBtn.addEventListener("click", function () {
        var cs = data.candidateSpec;
        if ($("spBrand") && cs.brand) $("spBrand").value = cs.brand;
        if ($("spSku") && cs.sku) $("spSku").value = cs.sku;
        if ($("spName") && cs.productName) $("spName").value = cs.productName;
        if ($("spUrl") && cs.pageUrl) $("spUrl").value = cs.pageUrl;
        if ($("spMaterial") && cs.material) $("spMaterial").value = cs.material;
        if ($("spTolerance") && cs.tolerance) $("spTolerance").value = cs.tolerance;
        if ($("spCerts") && cs.certs) $("spCerts").value = cs.certs;
        if (cs.moq1 && $("spT1Qty")) {
          var m1 = Math.max(1, Number(cs.moq1) || 100);
          $("spT1Qty").value = m1;
          if ($("spT2Qty")) $("spT2Qty").value = m1 * 5;
          if ($("spT3Qty")) $("spT3Qty").value = m1 * 20;
        }
        isOwnSpec = !lastScanIsDemo;
        refreshBuilder();
        autoFillBtn.textContent = I18N.autoFillDone;
        emitBusiness(lastScanIsDemo ? "tradetwin_pack_demo" : "tradetwin_autofill_own");
        var builderSec = $("builder");
        if (builderSec && builderSec.scrollIntoView) builderSec.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    }

    var dlAuditBtn = $("ttDownloadAuditMdBtn");
    if (dlAuditBtn) {
      dlAuditBtn.addEventListener("click", function () {
        var md = buildAuditMarkdownClient(data);
        triggerDownload("tradetwin-audit-checklist.md", md, "text/markdown;charset=utf-8");
        dlAuditBtn.textContent = I18N.downloaded;
        setTimeout(function () { dlAuditBtn.textContent = I18N.downloadAuditBtn; }, 1800);
        emitBusiness(lastScanIsDemo ? "tradetwin_export_demo" : "tradetwin_export_own");
      });
    }

    var copyShareBtn = shareTarget ? $("ttCopyShareLinkBtn") : null;
    if (copyShareBtn && shareTarget) {
      var onShareClick = function () {
        var baseOrigin =
          typeof location !== "undefined" && location && location.origin && location.origin !== "null"
            ? location.origin
            : "https://source.agiscorecard.com";
        var basePath =
          typeof location !== "undefined" && location && location.pathname
            ? location.pathname
            : isZh
              ? "/zh/tradetwin"
              : "/tradetwin";
        var shareHref = baseOrigin + basePath + "?url=" + encodeURIComponent(shareTarget) + "#scanner";
        if (typeof navigator !== "undefined" && navigator && navigator.clipboard && navigator.clipboard.writeText) {
          Promise.resolve(navigator.clipboard.writeText(shareHref)).catch(function () {});
        }
        copyShareBtn.textContent = I18N.copiedShareLink;
        setTimeout(function () { copyShareBtn.textContent = I18N.copyShareLinkBtn; }, 1800);
        emitBusiness("tradetwin_export_own");
      };
      if (copyShareBtn._ttShareHandler && typeof copyShareBtn.removeEventListener === "function") {
        copyShareBtn.removeEventListener("click", copyShareBtn._ttShareHandler);
      } else if (copyShareBtn._listeners && Array.isArray(copyShareBtn._listeners.click)) {
        copyShareBtn._listeners.click.length = 0;
      }
      copyShareBtn._ttShareHandler = onShareClick;
      copyShareBtn.addEventListener("click", onShareClick);
    }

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
    var noticeEl = $("ttScanPrefillNotice");
    if (errEl) errEl.hidden = true;
    if (noticeEl) noticeEl.hidden = true;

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

    if (payload.url && /^http:\/\//i.test(payload.url)) {
      var upgradedUrl = toCanonicalHttpsScanUrl(payload.url);
      if (upgradedUrl) {
        payload.url = upgradedUrl;
        if ($("ttScanUrl")) $("ttScanUrl").value = upgradedUrl;
      }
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
      renderScanReport(data, !!opts.isDemo);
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
    // Apply validated ?url= prefill into #ttScanUrl WITHOUT auto-running any network scan
    var prefillCandidate = pendingShareableUrlParam !== null ? pendingShareableUrlParam : consumeShareableUrlFromLocation();
    pendingShareableUrlParam = null;
    if (prefillCandidate) {
      var validPrefill = validateShareableScanUrl(prefillCandidate);
      if (validPrefill && $("ttScanUrl")) {
        $("ttScanUrl").value = validPrefill;
        var prefillNoticeEl = $("ttScanPrefillNotice");
        if (prefillNoticeEl) {
          prefillNoticeEl.textContent = I18N.prefillNotice;
          prefillNoticeEl.hidden = false;
        }
      }
    }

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

    var sitemapAuditBtn = $("ttSitemapAuditBtn");
    if (sitemapAuditBtn) {
      sitemapAuditBtn.addEventListener("click", function () {
        var urlVal = $("ttScanUrl") ? $("ttScanUrl").value.trim() : "";
        var marketVal = $("ttScanMarket") ? $("ttScanMarket").value : "US";
        var errEl = $("ttScanError");
        var boxEl = $("ttSitemapAuditResult");
        if (errEl) { errEl.hidden = true; errEl.textContent = ""; }
        if (!urlVal) {
          if (errEl) {
            errEl.textContent = isZh
              ? "请先在上方输入公开 HTTPS 独立站首页或 /sitemap.xml 网址，再运行整站 3 页体检。"
              : "Enter a public HTTPS factory domain or /sitemap.xml URL above first.";
            errEl.hidden = false;
          }
          return;
        }
        var origLabel = sitemapAuditBtn.textContent;
        sitemapAuditBtn.disabled = true;
        sitemapAuditBtn.textContent = isZh ? "正在扫描 Sitemap（最多 3 页）…" : "Auditing Sitemap (up to 3 pages)…";
        fetch("/api/tradetwin/sitemap-audit", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({ url: urlVal, market: marketVal }),
        })
          .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, data: d }; }); })
          .then(function (res) {
            if (!res.ok || !res.data || !res.data.ok) {
              if (errEl) {
                errEl.textContent = (res.data && (res.data.message || res.data.error)) || (isZh ? "整站体检失败，请尝试单页诊断或粘贴 HTML 源码。" : "Site-wide sitemap audit failed. Try single-page audit or paste HTML.");
                errEl.hidden = false;
              }
              return;
            }
            var d = res.data;
            emitBusiness("tradetwin_sitemap_audit_own");
            if (!boxEl) return;
            var rowsHtml = (d.pages || []).map(function (p) {
              var badge = p.score >= 85 ? "pass" : p.score >= 55 ? "warn" : "fail";
              return (
                "<tr>" +
                "<td class=\"tt-sm-url\">" + esc(p.url) + "</td>" +
                "<td><span class=\"tt-sm-score " + badge + "\">" + esc(String(p.score)) + "/100 (" + esc(p.grade) + ")</span></td>" +
                "<td>" + esc(p.top_fix) + "</td>" +
                "</tr>"
              );
            }).join("");
            var gapsHtml = (d.site_wide_top_gaps || []).map(function (g) {
              return "<li><strong>" + esc(g.title) + "</strong> (" + esc(String(g.affected_pages)) + "/" + esc(String(d.pages_audited)) + " " + (isZh ? "页缺失" : "pages affected") + "): " + esc(g.fix) + "</li>";
            }).join("");
            var upgradeNote = d.truncated_count > 0
              ? "<p class=\"tt-sm-upgrade\">" + (isZh
                  ? "共发现 " + esc(String(d.discovered_total)) + " 个产品页，免费预览已体检前 " + esc(String(d.pages_audited)) + " 页（剩余 " + esc(String(d.truncated_count)) + " 页可通过第三步 39 USDT 50-SKU 通行证一键批量编译）。"
                  : "Discovered " + esc(String(d.discovered_total)) + " URLs; free preview audited " + esc(String(d.pages_audited)) + " pages (" + esc(String(d.truncated_count)) + " remaining — compile up to 50 SKUs in Step 3 with the 39 USDT Batch Pass).") + "</p>"
              : "";
            boxEl.innerHTML =
              "<div class=\"tt-sm-head\">" +
                "<div>" +
                  "<p class=\"tt-step-tag\" style=\"margin-bottom:4px\">" + (isZh ? "整站 Sitemap 多页体检预览" : "Site-Wide Sitemap Readiness Preview") + "</p>" +
                  "<h3>" + (isZh ? "整站平均就绪分：" : "Site-Wide Average Score: ") + esc(String(d.avg_score)) + "/100 (" + esc(d.grade) + ") · " + esc(String(d.pages_audited)) + " " + (isZh ? "页已测" : "pages audited") + "</h3>" +
                "</div>" +
                "<a href=\"#batch\" id=\"ttSitemapJumpBatchBtn\" class=\"tt-btn tt-btn-primary tt-btn-sm\">" + (isZh ? "去第三步一键批量修复 &darr;" : "Fix Discovered SKUs in Step 3 &darr;") + "</a>" +
              "</div>" +
              "<div class=\"tt-table-wrap\"><table class=\"tt-sm-table\"><thead><tr>" +
                "<th>" + (isZh ? "已检产品页 URL" : "Audited Page URL") + "</th>" +
                "<th>" + (isZh ? "就绪分" : "Score") + "</th>" +
                "<th>" + (isZh ? "首要阻塞修复项" : "Top Blocking Fix") + "</th>" +
              "</tr></thead><tbody>" + rowsHtml + "</tbody></table></div>" +
              (gapsHtml ? "<ul class=\"tt-sm-gaps\">" + gapsHtml + "</ul>" : "") +
              upgradeNote;
            boxEl.hidden = false;
            var jumpBtn = $("ttSitemapJumpBatchBtn");
            if (jumpBtn) {
              jumpBtn.addEventListener("click", function () {
                if ($("ttCrawlUrl")) $("ttCrawlUrl").value = d.origin || urlVal;
              });
            }
          })
          .catch(function () {
            if (errEl) {
              errEl.textContent = isZh ? "网络请求超时，请稍后重试或粘贴 HTML 源码。" : "Network error running sitemap audit. Try again or paste HTML.";
              errEl.hidden = false;
            }
          })
          .finally(function () {
            sitemapAuditBtn.disabled = false;
            sitemapAuditBtn.textContent = origLabel;
          });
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

    // --- Section 3: Multi-SKU CSV / BOM Batch Spec-Hub Compiler ---
    var SAMPLE_CSV_HEADER = "brand,sku,product_name,page_url,material,tolerance,certs,moq_1,fob_1_low,fob_1_high,pcs_per_carton,carton_l_cm,carton_w_cm,carton_h_cm,carton_gw_kg,hts_hint,hts_base_pct,s301_pct,s232_pct,eu_duty_pct,sample_usd,rfq_email";

    var SAMPLE_3SKU_CSV = [
      SAMPLE_CSV_HEADER,
      "ApexPrecision OEM,APX-ENC-6061,IP67 CNC 6061-T6 Sensor Enclosure,https://example-cnc-factory.com/products/apx-enc-6061,6061-T6 Aluminum Anodized,±0.02 mm IP67,\"ISO 9001:2015, RoHS, EN 60529\",100,6.20,6.90,24,48,36,32,13.6,7616.99 (Confirm on hts.usitc.gov),2.5,25,0,6.0,45,rfq@example-cnc-factory.com",
      "VoltLink HV OEM,VL-NACS-350A,SAE J3400 UL 2251 350A EV Charging Cable Assembly,https://example-evcable-factory.com/products/vl-nacs-350a,6N OFC Copper TPU Jacket,1000V DC 350A PT1000 IP67,\"UL 2251, SAE J3400, IEC 62196-3, IATF 16949\",20,158.00,174.00,2,62,52,26,28.4,8544.42 (Confirm on hts.usitc.gov),2.6,25,0,3.7,210,rfq@example-evcable-factory.com",
      "HydroForge OEM,HF-CYL-3524,ISO 6020-2 3000 PSI Welded Hydraulic Cylinder SAE #8 ORB,https://example-hydraulics-factory.com/products/hf-cyl-3524,ST52-3 Barrel 42CrMo4 Chrome Rod,3000 PSI SAE J514 ORB,\"ISO 6020-2, NFPA T3.6.7, ISO 9001:2015\",25,138.00,154.00,4,92,46,28,108.0,8412.21 (Confirm on hts.usitc.gov),0.0,25,0,1.7,165,rfq@example-hydraulics-factory.com"
    ].join("\n");

    var SAMPLE_TEMPLATE_CSV = SAMPLE_3SKU_CSV;

    var BLANK_CSV_TEMPLATE = [
      SAMPLE_CSV_HEADER,
      "YourFactory Ltd.,SKU-001,Custom Industrial Product Name,https://your-factory.com/products/sku-001,6061-T6 Aluminum,±0.02 mm,\"ISO 9001:2015, RoHS\",100,5.20,5.90,24,48,36,32,13.5,7616.99 (Confirm on hts.usitc.gov),2.5,25,0,6.0,45,sales@your-factory.com"
    ].join("\n");

    function normCsvFixture(s) {
      return String(s || "").replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n").trim();
    }

    var SAMPLE_FIXTURES = [
      normCsvFixture(SAMPLE_3SKU_CSV),
      normCsvFixture(SAMPLE_TEMPLATE_CSV),
      normCsvFixture(BLANK_CSV_TEMPLATE),
    ];

    var SAMPLE_ROW_SIGNATURES = [
      "apexprecision oem,apx-enc-6061,",
      "apexprecision oem,apx-hs-6063,",
      "apexprecision oem,apx-brk-304,",
      "voltlink hv oem,vl-nacs-350a,",
      "hydroforge oem,hf-cyl-3524,",
      "yourfactory ltd.,sku-001,",
    ];

    function splitSampleRowCells(line, delimiter) {
      var out = [];
      var cur = "";
      var inQuotes = false;
      for (var i = 0; i < line.length; i++) {
        var ch = line.charAt(i);
        if (ch === '"') {
          if (inQuotes && line.charAt(i + 1) === '"') {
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

    function normSampleCell(cell) {
      return String(cell || "").replace(/^"+|"+$/g, "").replace(/""/g, '"').trim().toLowerCase();
    }

    function isSampleCsvPayload(csvText) {
      var clean = normCsvFixture(csvText);
      if (!clean) return false;
      for (var i = 0; i < SAMPLE_FIXTURES.length; i++) {
        if (clean === SAMPLE_FIXTURES[i]) return true;
      }
      var lines = clean.split("\n").map(function (l) { return l.trim(); }).filter(Boolean);
      if (lines.length < 2) return false;
      var delimiter = lines[0].indexOf("\t") !== -1 && lines[0].indexOf(",") === -1 ? "\t" : ",";
      for (var r = 1; r < lines.length; r++) {
        var rowLow = lines[r].toLowerCase();
        var cols = splitSampleRowCells(lines[r], delimiter);
        var brandSku = normSampleCell(cols[0]) + "," + normSampleCell(cols[1]) + ",";
        var matchesKnownSample = false;
        for (var s = 0; s < SAMPLE_ROW_SIGNATURES.length; s++) {
          if (brandSku === SAMPLE_ROW_SIGNATURES[s] &&
              (rowLow.indexOf("@example-") !== -1 || rowLow.indexOf("@your-factory.com") !== -1)) {
            matchesKnownSample = true;
            break;
          }
        }
        if (!matchesKnownSample) return false;
      }
      return true;
    }

    window.TradeTwinApp = {
      isSampleCsvPayload: isSampleCsvPayload,
      shouldSuppressBeacon: shouldSuppressBeacon,
      validateShareableScanUrl: validateShareableScanUrl,
      buildCommercialReceiptHtml: buildCommercialReceiptHtml,
      maskPassToken: maskPassToken,
      SAMPLE_TEMPLATE_CSV: "\uFEFF" + SAMPLE_TEMPLATE_CSV,
    };

    var isDemoBatch = false;
    var activeBatchTab = "llmsTxt";
    var currentBatch = null;
    var checkoutState = { configured: false, payment_link: null, price_cents: 3900, currency: "USD" };

    function renderBatchOutput() {
      var outEl = $("ttBatchCodeOut");
      if (!outEl) return;
      if (!currentBatch) {
        outEl.textContent = isZh
          ? "// 点击左侧「加载 3-SKU 工厂示例 CSV」或粘贴您自己的 BOM 表格即可一键生成整站 /llms.txt 与 ItemList JSON-LD..."
          : "// Click 'Load 3-SKU Factory Sample CSV' on the left or paste your own SKU sheet to compile /llms.txt + ItemList JSON-LD...";
        return;
      }
      outEl.textContent = currentBatch[activeBatchTab] || currentBatch.llmsTxt || "";
    }

    async function runBatchCompile(compileFreeSliceOnly) {
      var csvInput = $("ttBatchCsv");
      var tokenInput = $("ttBatchToken");
      var btn = $("ttBatchCompileBtn");
      var errEl = $("ttBatchError");
      var okEl = $("ttBatchSummary");
      var unlockBox = $("ttBatchUnlockBox");
      if (errEl) errEl.hidden = true;
      if (okEl) okEl.hidden = true;
      if (unlockBox) unlockBox.hidden = true;

      var csvText = csvInput ? csvInput.value.trim() : "";
      if (!csvText) {
        if (errEl) { errEl.textContent = I18N.batchEmptyErr; errEl.hidden = false; }
        return;
      }
      isDemoBatch = isSampleCsvPayload(csvText);
      var token = tokenInput ? tokenInput.value.trim() : "";

      if (btn) { btn.disabled = true; btn.textContent = I18N.compilingBatch; }
      try {
        var r = await fetch("/api/tradetwin/batch", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({
            csvText: csvText,
            token: token,
            compileFreeSliceOnly: !!compileFreeSliceOnly,
          }),
        });
        var data = await r.json();
        if (r.status === 402 && data && data.code === "batch_unlock_required") {
          if (unlockBox) {
            var unlockMsg = $("ttBatchUnlockMsg");
            if (unlockMsg) unlockMsg.textContent = data.message || "";
            unlockBox.hidden = false;
          }
          return;
        }
        if (!r.ok || !data.ok) {
          if (errEl) {
            errEl.textContent = (data && data.message) || "Batch compilation failed.";
            errEl.hidden = false;
          }
          return;
        }
        currentBatch = data;
        if (token) {
          try {
            localStorage.setItem("tradetwin_batch_token", token);
            localStorage.setItem("tradetwin_pass_token", token);
          } catch (e) {}
        }
        renderBatchOutput();
        if (okEl) {
          okEl.textContent = I18N.batchCompiledMsg.replace("{n}", String(data.compiledCount || 0));
          okEl.hidden = false;
        }
        if (token && !isDemoBatch) {
          emitBusiness("tradetwin_batch_paid_own");
        } else {
          emitBusiness(isDemoBatch ? "tradetwin_batch_free_demo" : "tradetwin_batch_free_own");
        }
      } catch (e) {
        if (errEl) { errEl.textContent = "Network error while compiling CSV batch."; errEl.hidden = false; }
      } finally {
        if (btn) { btn.disabled = false; btn.textContent = I18N.compileBatchBtn; }
      }
    }

    async function runAutoExtractCatalog() {
      var urlInput = $("ttAutoExtractUrl");
      var csvInput = $("ttBatchCsv");
      var tokenInput = $("ttBatchToken");
      var btn = $("ttAutoExtractBtn");
      var errEl = $("ttBatchError");
      var okEl = $("ttBatchSummary");
      var unlockBox = $("ttBatchUnlockBox");
      if (errEl) errEl.hidden = true;
      if (okEl) okEl.hidden = true;
      if (unlockBox) unlockBox.hidden = true;

      var targetUrl = urlInput ? urlInput.value.trim() : "";
      if (!targetUrl) {
        if (errEl) { errEl.textContent = I18N.autoExtractUrlErr; errEl.hidden = false; }
        return;
      }
      var token = tokenInput ? tokenInput.value.trim() : "";
      if (btn) { btn.disabled = true; btn.textContent = I18N.autoExtracting; }
      try {
        var r = await fetch("/api/tradetwin/extract-catalog", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({ url: targetUrl, token: token }),
        });
        var data = await r.json();
        if (!r.ok || !data.ok) {
          if (errEl) {
            errEl.textContent = (data && data.message) || "Website auto-extraction failed.";
            errEl.hidden = false;
          }
          return;
        }
        isDemoBatch = false;
        if (csvInput && data.csvText) csvInput.value = data.csvText;
        currentBatch = data;
        renderBatchOutput();
        if (okEl) {
          okEl.textContent = I18N.autoExtractedMsg.replace("{n}", String(data.compiledCount || 0));
          okEl.hidden = false;
        }
        emitBusiness("tradetwin_autocrawl_own");
      } catch (e) {
        if (errEl) { errEl.textContent = "Network error while auto-extracting website SKUs."; errEl.hidden = false; }
      } finally {
        if (btn) { btn.disabled = false; btn.textContent = I18N.autoExtractBtn; }
      }
    }

    var savedToken = "";
    try {
      savedToken = localStorage.getItem("tradetwin_pass_token") || localStorage.getItem("tradetwin_batch_token") || "";
    } catch (e) {}
    if (savedToken && $("ttBatchToken")) {
      $("ttBatchToken").value = savedToken;
    }

    var autoExtractBtn = $("ttAutoExtractBtn");
    if (autoExtractBtn) {
      autoExtractBtn.addEventListener("click", function () { runAutoExtractCatalog(); });
    }
    var autoExtractUrlEl = $("ttAutoExtractUrl");
    if (autoExtractUrlEl) {
      autoExtractUrlEl.addEventListener("keydown", function (ev) {
        if (ev.key === "Enter") { ev.preventDefault(); runAutoExtractCatalog(); }
      });
    }

    var batchCsvEl = $("ttBatchCsv");
    if (batchCsvEl) {
      batchCsvEl.addEventListener("input", function () {
        isDemoBatch = isSampleCsvPayload(batchCsvEl.value);
      });
    }

    var batchSampleBtn = $("ttBatchSampleBtn");
    if (batchSampleBtn && batchCsvEl) {
      batchSampleBtn.addEventListener("click", function () {
        isDemoBatch = true;
        batchCsvEl.value = SAMPLE_3SKU_CSV;
        runBatchCompile(false);
      });
    }

    var batchTplBtn = $("ttBatchTemplateBtn");
    if (batchTplBtn) {
      batchTplBtn.addEventListener("click", function () {
        triggerDownload("tradetwin-sample-3sku-template.csv", "\uFEFF" + SAMPLE_TEMPLATE_CSV, "text/csv;charset=utf-8");
        emitBusiness("tradetwin_export_demo");
      });
    }

    var batchFileEl = $("ttBatchFile");
    if (batchFileEl && batchCsvEl) {
      batchFileEl.addEventListener("change", function (ev) {
        var f = ev.target.files && ev.target.files[0];
        if (!f) return;
        var reader = new FileReader();
        reader.onload = function () {
          var rawLoaded = String(reader.result || "");
          isDemoBatch = isSampleCsvPayload(rawLoaded);
          batchCsvEl.value = rawLoaded;
        };
        reader.readAsText(f);
      });
    }

    var batchCompileBtn = $("ttBatchCompileBtn");
    if (batchCompileBtn) {
      batchCompileBtn.addEventListener("click", function () { runBatchCompile(false); });
    }

    var freeSliceBtn = $("ttCompileFreeSliceBtn");
    if (freeSliceBtn) {
      freeSliceBtn.addEventListener("click", function () { runBatchCompile(true); });
    }

    var batchTabs = document.querySelectorAll("[data-batch-tab]");
    for (var b = 0; b < batchTabs.length; b++) {
      batchTabs[b].addEventListener("click", function (ev) {
        activeBatchTab = ev.currentTarget.getAttribute("data-batch-tab") || "llmsTxt";
        for (var y = 0; y < batchTabs.length; y++) batchTabs[y].classList.remove("active");
        ev.currentTarget.classList.add("active");
        renderBatchOutput();
      });
    }

    var copyBatchBtn = $("ttCopyBatchBtn");
    var batchToast = $("ttBatchToast");
    if (copyBatchBtn) {
      copyBatchBtn.addEventListener("click", function () {
        if (!currentBatch) return;
        var txt = currentBatch[activeBatchTab] || "";
        if (navigator.clipboard) navigator.clipboard.writeText(txt);
        if (batchToast) { batchToast.textContent = I18N.copied; setTimeout(function () { batchToast.textContent = ""; }, 2000); }
        emitBusiness(isDemoBatch ? "tradetwin_export_demo" : "tradetwin_export_own");
      });
    }

    var dlBatchBtn = $("ttDownloadBatchBtn");
    if (dlBatchBtn) {
      dlBatchBtn.addEventListener("click", function () {
        if (!currentBatch) return;
        var fname = activeBatchTab === "llmsTxt" ? "llms.txt" : activeBatchTab === "specsCatalogMd" ? "specs-catalog.md" : "multi-sku-spec-hub.html";
        var mime = activeBatchTab === "specsHubHtml" ? "text/html;charset=utf-8" : "text/markdown;charset=utf-8";
        triggerDownload(fname, currentBatch[activeBatchTab] || "", mime);
        if (batchToast) { batchToast.textContent = I18N.downloaded; setTimeout(function () { batchToast.textContent = ""; }, 2000); }
        emitBusiness(isDemoBatch ? "tradetwin_export_demo" : "tradetwin_export_own");
      });
    }

    renderBatchOutput();

    var activeWeb3OrderId = null;
    var activeWeb3Order = null;
    var verifiedReceiptState = null;

    function renderLiveVoucherCard() {
      var cardEl = $("ttVoucherCard");
      if (!cardEl || !verifiedReceiptState) return;
      var compInput = $("ttVoucherCompanyInput");
      var cleanComp = cleanCompanyTitle(compInput ? compInput.value : "");
      var buyerLabel = cleanComp || I18N.voucherDefaultBuyer;
      var rawOrd = String(verifiedReceiptState.orderId || "verified").replace(/^tt_/, "").slice(0, 48);
      var receiptNo = "TT-RCPT-" + rawOrd;
      var dtReceipt = isZh ? "单据编号与 UTC 时间" : "Receipt No. & UTC Time";
      var dtBuyer = isZh ? "采购企业 / 报销抬头" : "Buyer / Company Title";
      var dtService = isZh ? "软件技术服务明细" : "Technical Service";
      var dtSettlement = isZh ? "实付金额与结算网络" : "Settlement & Network";
      var dtTx = isZh ? "链上终局哈希与脱敏编号" : "Verified TxHash & Pass Ref";

      cardEl.innerHTML =
        '<p class="tt-voucher-badge">' + esc(I18N.voucherBadge) + "</p>" +
        '<p class="tt-voucher-title">' + esc(I18N.voucherTitle) + "</p>" +
        '<dl class="tt-voucher-dl">' +
          "<div><dt>" + esc(dtReceipt) + "</dt><dd><span class=\"tt-voucher-mono\">" + esc(receiptNo) + "</span> &middot; " + esc(verifiedReceiptState.issuedAtUtc) + "</dd></div>" +
          "<div><dt>" + esc(dtBuyer) + "</dt><dd>" + esc(buyerLabel) + "</dd></div>" +
          "<div><dt>" + esc(dtService) + "</dt><dd>" + esc(I18N.voucherServiceDesc) + "</dd></div>" +
          "<div><dt>" + esc(dtSettlement) + "</dt><dd><strong>" + esc(verifiedReceiptState.amountUsdt) + " USDT</strong> &middot; " + esc(verifiedReceiptState.chainLabel) + "</dd></div>" +
          "<div><dt>" + esc(dtTx) + "</dt><dd><span class=\"tt-voucher-mono\">" + esc(verifiedReceiptState.txHash) + "</span><br><span class=\"tt-voucher-mono\">" + esc(verifiedReceiptState.tokenPrefix) + "</span></dd></div>" +
        "</dl>" +
        '<p class="tt-voucher-note">' + esc(I18N.voucherNote) + "</p>";
    }

    var voucherCompanyEl = $("ttVoucherCompanyInput");
    if (voucherCompanyEl) {
      voucherCompanyEl.addEventListener("input", function () {
        renderLiveVoucherCard();
      });
    }

    var dlVoucherBtn = $("ttDownloadVoucherBtn");
    if (dlVoucherBtn) {
      dlVoucherBtn.addEventListener("click", function () {
        if (!verifiedReceiptState) return;
        var compVal = $("ttVoucherCompanyInput") ? $("ttVoucherCompanyInput").value : "";
        var htmlDoc = buildCommercialReceiptHtml(verifiedReceiptState, compVal, isZh ? "zh" : "en");
        var safeOrd = String(verifiedReceiptState.orderId || "verified").replace(/[^A-Za-z0-9_-]+/g, "-").slice(0, 36);
        triggerDownload("tradetwin-commercial-receipt-" + safeOrd + ".html", htmlDoc, "text/html;charset=utf-8");
      });
    }

    var printVoucherBtn = $("ttPrintVoucherBtn");
    if (printVoucherBtn) {
      printVoucherBtn.addEventListener("click", function () {
        if (!verifiedReceiptState) return;
        var cleanupPrint = function () {
          if (document.body && document.body.classList) {
            document.body.classList.remove("tt-printing-voucher");
          }
        };
        if (document.body && document.body.classList) {
          document.body.classList.add("tt-printing-voucher");
        }
        if (typeof window !== "undefined" && window && typeof window.addEventListener === "function") {
          window.addEventListener("afterprint", cleanupPrint, { once: true });
        }
        if (typeof window !== "undefined" && window && typeof window.print === "function") {
          window.print();
        }
        setTimeout(cleanupPrint, 1000);
      });
    }

    function openWeb3Drawer(ev) {
      if (ev && ev.preventDefault) ev.preventDefault();
      var drawer = $("ttWeb3Drawer");
      if (drawer) drawer.hidden = false;
      var card = $("ttPricePassCard");
      if (card && card.scrollIntoView) card.scrollIntoView({ behavior: "smooth", block: "center" });
      emitBusiness("tradetwin_checkout_open");
    }

    // Wire BEP-20 USDT quote & verify actions
    var web3QuoteBtn = $("ttWeb3QuoteBtn");
    if (web3QuoteBtn) {
      web3QuoteBtn.addEventListener("click", async function () {
        var acceptEl = $("ttWeb3AcceptTerms");
        var msgEl = $("ttWeb3Msg");
        var detailsEl = $("ttWeb3QuoteDetails");
        if (!acceptEl || !acceptEl.checked) {
          if (msgEl) { msgEl.style.color = "var(--red)"; msgEl.textContent = I18N.web3ConsentErr; msgEl.hidden = false; }
          return;
        }
        web3QuoteBtn.disabled = true;
        web3QuoteBtn.textContent = I18N.web3Quoting;
        if (msgEl) msgEl.hidden = true;
        try {
          var r = await fetch("/api/tradetwin/web3/quote", {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({ accept_terms: true }),
          });
          var data = await r.json();
          if (!r.ok || !data || !data.ok || !data.order) {
            if (msgEl) {
              msgEl.style.color = "var(--red)";
              msgEl.textContent = (data && (data.message || data.detail || data.code || data.error)) || "Quote unavailable";
              msgEl.hidden = false;
            }
          } else {
            var ord = data.order;
            activeWeb3OrderId = ord.id;
            activeWeb3Order = {
              id: ord.id,
              amount: ord.amount,
              address: ord.address,
              chain: ord.chain,
              contract: ord.contract,
            };
            var amtEl = $("ttWeb3Amount");
            var addrEl = $("ttWeb3Address");
            var expEl = $("ttWeb3Expires");
            if (amtEl) amtEl.textContent = ord.amount + " USDT";
            if (addrEl) addrEl.textContent = ord.address;
            if (expEl && ord.expires_at) expEl.textContent = new Date(ord.expires_at).toLocaleTimeString();
            if (detailsEl) detailsEl.hidden = false;
            if (msgEl) {
              msgEl.style.color = "var(--gold)";
              msgEl.textContent = I18N.web3QuoteReady.replace("{id}", String(ord.id).slice(0, 11));
              msgEl.hidden = false;
            }
            emitBusiness("tradetwin_checkout_quote");
          }
        } catch (err) {
          if (msgEl) { msgEl.style.color = "var(--red)"; msgEl.textContent = String(err.message || err); msgEl.hidden = false; }
        } finally {
          web3QuoteBtn.disabled = false;
          web3QuoteBtn.textContent = I18N.web3QuoteBtn;
        }
      });
    }

    var copyAmtBtn = $("ttCopyWeb3Amount");
    if (copyAmtBtn) {
      copyAmtBtn.addEventListener("click", function () {
        var raw = (($("ttWeb3Amount") && $("ttWeb3Amount").textContent) || "").replace(/\s*USDT$/i, "").trim();
        if (raw && navigator.clipboard) navigator.clipboard.writeText(raw);
        var orig = copyAmtBtn.textContent;
        copyAmtBtn.textContent = I18N.copied;
        setTimeout(function () { copyAmtBtn.textContent = orig; }, 1600);
      });
    }

    var copyAddrBtn = $("ttCopyWeb3Addr");
    if (copyAddrBtn) {
      copyAddrBtn.addEventListener("click", function () {
        var raw = (($("ttWeb3Address") && $("ttWeb3Address").textContent) || "").trim();
        if (raw && navigator.clipboard) navigator.clipboard.writeText(raw);
        var orig = copyAddrBtn.textContent;
        copyAddrBtn.textContent = I18N.copied;
        setTimeout(function () { copyAddrBtn.textContent = orig; }, 1600);
      });
    }

    var web3VerifyBtn = $("ttWeb3VerifyBtn");
    if (web3VerifyBtn) {
      web3VerifyBtn.addEventListener("click", async function () {
        var txInput = $("ttWeb3TxInput");
        var msgEl = $("ttWeb3Msg");
        var readyBox = $("ttWeb3TokenReady");
        var tx = txInput ? txInput.value.trim() : "";
        if (!/^0x[0-9a-fA-F]{64}$/.test(tx) || !activeWeb3OrderId) {
          if (msgEl) { msgEl.style.color = "var(--red)"; msgEl.textContent = I18N.web3TxErr; msgEl.hidden = false; }
          return;
        }
        web3VerifyBtn.disabled = true;
        web3VerifyBtn.textContent = I18N.web3Verifying;
        try {
          var r = await fetch("/api/tradetwin/web3/verify", {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({ order_id: activeWeb3OrderId, tx: tx }),
          });
          var data = await r.json();
          if (data && (data.state === "confirming" || data.state === "pending_finality")) {
            if (msgEl) {
              msgEl.style.color = "var(--gold)";
              msgEl.textContent = data.message || I18N.web3PendingFinality.replace("{txb}", "?").replace("{fin}", "?");
              msgEl.hidden = false;
            }
          } else if (r.ok && data && data.ok && data.state === "paid" && data.token) {
            try {
              localStorage.setItem("tradetwin_pass_token", data.token);
              localStorage.setItem("tradetwin_batch_token", data.token);
            } catch (e) {}
            if ($("ttBatchToken")) $("ttBatchToken").value = data.token;
            if ($("ttBatchUnlockBox")) $("ttBatchUnlockBox").hidden = true;
            if ($("ttWeb3IssuedToken")) $("ttWeb3IssuedToken").textContent = data.token;
            if (readyBox) readyBox.hidden = false;
            if (msgEl) msgEl.hidden = true;
            verifiedReceiptState = {
              orderId: String(data.session || activeWeb3OrderId || "verified"),
              amountUsdt: (activeWeb3Order && activeWeb3Order.amount) || "39.00",
              recipientAddress: (activeWeb3Order && activeWeb3Order.address) || "",
              contractAddress: (activeWeb3Order && activeWeb3Order.contract) || "0x55d398326f99059ff775485246999027b3197955",
              chainLabel: "BNB Smart Chain (BEP-20, Chain ID 56)",
              txHash: tx.toLowerCase(),
              issuedAtUtc: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
              tokenPrefix: maskPassToken(data.token),
            };
            if ($("ttVoucherLiveBox")) $("ttVoucherLiveBox").hidden = false;
            renderLiveVoucherCard();
            emitBusiness("tradetwin_checkout_verified");
          } else if (msgEl) {
            msgEl.style.color = "var(--red)";
            msgEl.textContent = (data && (data.message || data.detail || data.code || data.error)) || "Verification failed";
            msgEl.hidden = false;
          }
        } catch (err) {
          if (msgEl) { msgEl.style.color = "var(--red)"; msgEl.textContent = String(err.message || err); msgEl.hidden = false; }
        } finally {
          web3VerifyBtn.disabled = false;
          web3VerifyBtn.textContent = I18N.web3VerifyBtn;
        }
      });
    }

    // Sync live / fail-closed checkout status from Worker
    if ($("ttBatchStatusText") || $("ttPassCheckoutWrap")) {
      fetch("/api/tradetwin/status", { cache: "no-store" })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (st) {
          if (!st || !st.ok) return;
          checkoutState = st;
          var statusText = $("ttBatchStatusText");
          var statusCta = $("ttBatchStatusCta");
          var unlockCheckoutBtn = $("ttUnlockCheckoutBtn");
          var passWrap = $("ttPassCheckoutWrap");
          var passFlag = $("ttPassFlag");
          var passNote = $("ttPassNote");
          var hasWeb3 = Boolean(st.rails && st.rails.web3_bsc_usdt);
          var hasCard = Boolean((st.rails && st.rails.card_checkout) || st.payment_link);

          if (st.configured && (hasWeb3 || hasCard)) {
            var priceUsd = ((Number(st.price_cents) || 3900) / 100).toFixed(0);
            if (statusText) {
              statusText.textContent = hasCard
                ? I18N.checkoutLiveLabel.replace("$39", "$" + priceUsd)
                : I18N.checkoutWeb3LiveLabel;
            }
            if (passFlag) {
              passFlag.textContent = hasCard
                ? (isZh ? "即买即用 · 支持信用卡 / Apple Pay" : "Instant Self-Serve Pass · Card / Apple Pay")
                : (isZh ? "链上即买即用 · 39 USDT 自动发码" : "Live Instant Pass · 39 USDT (BEP-20)");
            }
            if (passNote) {
              passNote.textContent = hasCard
                ? (isZh
                    ? "实时收款状态：支持信用卡 / Apple Pay 一次性买断 ($" + priceUsd + "，Creem 安全收款，无自动续费)，付款后即时自动签发 50-SKU 通行证；同时保留 BEP-20 39 USDT 链上核验备选。"
                    : "Live self-serve checkout: Card / Apple Pay via Creem ($" + priceUsd + " one-time, zero subscription) with instant 50-SKU token unlock; BNB Smart Chain BEP-20 USDT remains available as an alternative rail.")
                : (hasWeb3 ? I18N.passNoteWeb3Live : passNote.textContent);
            }
            if (passWrap) passWrap.innerHTML = "";

            if (hasCard && st.payment_link) {
              if (statusCta) {
                statusCta.href = st.payment_link;
                statusCta.target = "_blank";
                statusCta.rel = "noopener";
                statusCta.textContent = I18N.unlockBtnLabel.replace("$39", "$" + priceUsd);
                statusCta.hidden = false;
                statusCta.onclick = function () { emitBusiness("tradetwin_checkout_open"); };
              }
              if (unlockCheckoutBtn) {
                unlockCheckoutBtn.href = st.payment_link;
                unlockCheckoutBtn.target = "_blank";
                unlockCheckoutBtn.rel = "noopener";
                unlockCheckoutBtn.textContent = I18N.unlockBtnLabel.replace("$39", "$" + priceUsd);
                unlockCheckoutBtn.onclick = function () { emitBusiness("tradetwin_checkout_open"); };
              }
              if (passWrap) {
                var linkEl = document.createElement("a");
                linkEl.className = "tt-btn tt-btn-primary tt-btn-sm";
                linkEl.href = st.payment_link;
                linkEl.target = "_blank";
                linkEl.rel = "noopener";
                linkEl.textContent = I18N.unlockBtnLabel.replace("$39", "$" + priceUsd);
                linkEl.addEventListener("click", function () { emitBusiness("tradetwin_checkout_open"); });
                passWrap.appendChild(linkEl);
              }
            }

            if (hasWeb3) {
              var drawer = $("ttWeb3Drawer");
              if (drawer) drawer.hidden = hasCard;
              if (!hasCard && statusCta) {
                statusCta.href = "#ttPricePassCard";
                statusCta.removeAttribute("target");
                statusCta.textContent = I18N.unlockWeb3BtnLabel;
                statusCta.hidden = false;
                statusCta.onclick = openWeb3Drawer;
              }
              if (!hasCard && unlockCheckoutBtn) {
                unlockCheckoutBtn.href = "#ttPricePassCard";
                unlockCheckoutBtn.removeAttribute("target");
                unlockCheckoutBtn.textContent = I18N.unlockWeb3BtnLabel;
                unlockCheckoutBtn.onclick = openWeb3Drawer;
              }
              if (passWrap) {
                var w3Btn = document.createElement("button");
                w3Btn.type = "button";
                w3Btn.className = hasCard ? "tt-btn tt-btn-secondary tt-btn-sm" : "tt-btn tt-btn-primary tt-btn-sm";
                w3Btn.textContent = hasCard
                  ? (isZh ? "或使用 39 USDT (BEP-20)" : "Or Pay with 39 USDT (BEP-20)")
                  : I18N.unlockWeb3BtnLabel;
                w3Btn.addEventListener("click", openWeb3Drawer);
                passWrap.appendChild(w3Btn);
              }
            }
            if (!hasCard) {
              var fiatWrap = $("ttFiatDemandWrap");
              if (fiatWrap) fiatWrap.hidden = false;
            }
          } else {
            if (statusText) statusText.textContent = I18N.checkoutClosedLabel;
            if (passNote) passNote.textContent = I18N.passNoteClosed;
          }
        })
        .catch(function () {});
    }

    var fiatDemandBtn = $("ttFiatDemandBtn");
    var fiatDemandLogged = false;
    if (fiatDemandBtn) {
      fiatDemandBtn.addEventListener("click", function () {
        if (!fiatDemandLogged) {
          fiatDemandLogged = true;
          emitBusiness("tradetwin_fiat_demand");
        }
        var notice = $("ttFiatDemandNotice");
        if (notice) {
          notice.textContent = isZh
            ? "已记录 1 次信用卡/对公转账需求信号（0 扣费、0 个人信息留存）。当前仅 BEP-20 39 USDT 链上自助发码已开通，我们正依据真实需求计数决定法币通道上线优先级。"
            : "Card / corporate wire demand logged (no card charged, 0 PII stored). Only BEP-20 39 USDT instant checkout is live today; real demand counts prioritize fiat rail onboarding.";
          notice.hidden = false;
        }
        fiatDemandBtn.disabled = true;
      });
    }

    // Playbook schema copy buttons (if mounted on /tradetwin/<vertical>)
    var pbBtns = document.querySelectorAll("[data-playbook-copy]");
    for (var p = 0; p < pbBtns.length; p++) {
      pbBtns[p].addEventListener("click", function (ev) {
        var btn = ev.currentTarget;
        var targetId = btn.getAttribute("data-playbook-copy");
        var pre = $(targetId);
        if (pre && navigator.clipboard) navigator.clipboard.writeText(pre.textContent || "");
        var orig = btn.textContent;
        btn.textContent = I18N.copied;
        setTimeout(function () { btn.textContent = orig; }, 1800);
        emitBusiness("tradetwin_playbook_copy");
      });
    }

    // MCP 1-line CLI & JSON config copy buttons (first-party /e mcp_install_click only; zero UTMs on /api/mcp)
    var mcpCopyBtns = document.querySelectorAll("[data-mcp-copy]");
    for (var m = 0; m < mcpCopyBtns.length; m++) {
      mcpCopyBtns[m].addEventListener("click", function (ev) {
        var b = ev.currentTarget;
        var targetEl = $(b.getAttribute("data-mcp-copy"));
        var client = b.getAttribute("data-mcp-client") || "claude-code";
        var txt = targetEl ? (targetEl.textContent || "").trim() : "";
        var orig = b.textContent;
        var done = function () { b.textContent = I18N.copied; setTimeout(function () { b.textContent = orig; }, 1600); };
        if (txt && navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(txt).then(done).catch(done);
        } else {
          done();
        }
        try {
          if (!shouldSuppressBeacon() && navigator.sendBeacon) {
            var body = JSON.stringify({ n: "mcp_install_click", l: client, v: 0, p: location.pathname });
            navigator.sendBeacon("/e", body);
          }
        } catch (e) {}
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
    if ($("ttSpecForm")) {
      fillSpecForm(SPEC_PRESETS.cnc);
      refreshBuilder();
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
