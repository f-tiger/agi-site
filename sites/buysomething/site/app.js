// SourceRadar front-end logic: filtering, sorting, product modal, landed-cost calculator.
(function () {
  const grid = document.getElementById("productGrid");
  const chipsWrap = document.getElementById("trackChips");
  function sr(n, l, v) {
    try {
      if (
        navigator.webdriver ||
        navigator.doNotTrack === "1" ||
        window.doNotTrack === "1" ||
        navigator.globalPrivacyControl === true ||
        /(?:^|[?&])(?:ci_audit|__probe|__ci|qa|__qa)(?:=|$|&)/.test(location.search) ||
        (typeof localStorage !== "undefined" && localStorage.getItem("fleet_ga4_choice_v1") === "denied")
      ) return;
      var b = JSON.stringify({ n: n, l: (l || "").slice(0, 80), v: v || 0, p: location.pathname });
      navigator.sendBeacon ? navigator.sendBeacon("/e", b) : fetch("/e", { method: "POST", body: b, keepalive: true });
      var gaMap = { pick_open: "sourceradar_pick_open", calc_use: "sourceradar_calc_use", checkout_quote_click: "sourceradar_checkout_click" };
      var gaName = n === "checkout_quote_click"
        ? (/sample_csv|:sample$/.test(l || "") ? "sourceradar_sample_csv" : "sourceradar_checkout_click")
        : gaMap[n];
      if (gaName) window.dispatchEvent(new CustomEvent("fleet:business", { detail: { name: gaName } }));
    } catch (e) { /* analytics must never break the site */ }
  }

  const searchInput = document.getElementById("searchInput");
  const sortSelect = document.getElementById("sortSelect");
  // Self-evolution loop (no AI in it): the worker serves 28d of real reader
  // clicks straight from D1 at /api/pop (cached 1h); when the sample is big
  // enough the default order switches from editorial trendScore to reader heat.
  let POP = null;
  // PRD P1 (2026-09-13): official duty passport (USITC HTS) and recall radar (CPSC) per pick, when published.
  var PASSPORTS = null, RECALLS = null;
  fetch("/passports.json").then(r => r.ok ? r.json() : null).then(j => { PASSPORTS = j; }).catch(() => {});
  fetch("/recalls.json").then(r => r.ok ? r.json() : null).then(j => { RECALLS = j; }).catch(() => {});
  const HTS_SLUGS = new Set(["led-mask", "pet-fountain", "pet-feeder", "litter-box", "robot-pet", "solar-storage", "smart-plug", "spin-scrubber", "carpet-cleaner", "flip-straw-bottle", "heatless-curler", "hair-dryer", "massage-gun", "leg-boots", "solar-camp-lights", "moon-chair", "blender-bottle", "veg-chopper", "cable-powerbank", "cosmetic-organizer"]);
  window.officialBlock = function (id) {
    var out = "";
    var pp = PASSPORTS && PASSPORTS.picks && PASSPORTS.picks[id];
    if (pp && pp.general_rate) out += '<span class="badge" title="Candidate heading, not a ruling; USITC HTS general rate as of ' + (pp.as_of || PASSPORTS.generated) + '">🛃 HTS ' + pp.candidate_htsno + ' · general ' + pp.general_rate + (pp.stale ? " (stale)" : "") + '</span> <a class="ext-link" rel="noopener" target="_blank" href="' + PASSPORTS.s301_lookup + '">§301: verify on USTR</a>';
    var rc = RECALLS && RECALLS.picks && RECALLS.picks[id];
    if (rc && rc.n != null) out += ' <span class="badge" title="CPSC recall titles matching this category in the last ' + RECALLS.window_days + ' days">' + (rc.n > 0 ? "⚠️ " : "✅ ") + rc.n + ' CPSC recall' + (rc.n === 1 ? "" : "s") + ' / 12 mo' + (rc.latest ? " · latest " + rc.latest : "") + (rc.stale ? " (stale)" : "") + '</span>';
    return out || '<span class="badge" style="opacity:.6">official duty / recall data: pending first fetch</span>';
  };
  fetch("/api/pop").then(r => r.ok ? r.json() : null).then(j => {
    if (!j || !j.picks) return;
    const total = Object.values(j.picks).reduce((a, v) => a + (v.o || 0), 0);
    POP = j.picks;
    const opt = document.createElement("option");
    opt.value = "readers"; opt.textContent = "Reader heat (28d)";
    sortSelect.appendChild(opt);
    if (total >= 20 && sortSelect.value === "trend") { sortSelect.value = "readers"; renderGrid(); }
  }).catch(() => {});
  const heat = (p) => { const v = POP && POP[p.id]; return v ? (v.x || 0) * 3 + (v.o || 0) : 0; };
  const hideSaturated = document.getElementById("hideSaturated");
  const emptyState = document.getElementById("emptyState");
  const backdrop = document.getElementById("modalBackdrop");
  const modalBody = document.getElementById("modalBody");
  const modalClose = document.getElementById("modalClose");

  let activeTrack = "All Tracks";

  // Live Google Trends data (written daily by tools/fetch_trends.py via CI).
  // Absent file → graceful fallback to editorial grades only.
  let TRENDS = null;
  fetch("trends.json")
    .then((r) => (r.ok ? r.json() : null))
    .then((t) => {
      if (!t || !t.products) return;
      TRENDS = t;
      const el = document.getElementById("trendsUpdated");
      if (el) el.textContent = "Live Google Trends: updated " + t.updated.slice(0, 10);
      renderGrid();
    })
    .catch(() => {});

  const MOMENTUM_LABELS = {
    rising: { arrow: "↗", cls: "mo-rising", word: "Rising" },
    stable: { arrow: "→", cls: "mo-stable", word: "Stable" },
    cooling: { arrow: "↘", cls: "mo-cooling", word: "Cooling" }
  };
  const trendOf = (p) => (TRENDS && TRENDS.products[p.id]) || null;
  const momentumBadge = (p) => {
    const t = trendOf(p);
    if (!t || !MOMENTUM_LABELS[t.label]) return "";
    const m = MOMENTUM_LABELS[t.label];
    const pct = t.momentum != null ? (t.momentum > 0 ? "+" : "") + Math.round(t.momentum * 100) + "%" : "";
    return `<span class="badge ${m.cls}" title="Google Trends momentum, last 14d vs prior 60d (${t.geo})">${m.arrow} ${m.word} ${pct}</span>`;
  };
  const sparkline = (points) => {
    if (!points || points.length < 2) return "";
    const w = 280, h = 48, max = Math.max(...points, 1);
    const pts = points.map((v, i) => `${((i / (points.length - 1)) * w).toFixed(1)},${(h - (v / max) * (h - 4) - 2).toFixed(1)}`).join(" ");
    return `<svg class="spark" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="90-day search interest">
      <polyline points="${pts}" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>
      <circle cx="${pts.split(" ").pop().split(",")[0]}" cy="${pts.split(" ").pop().split(",")[1]}" r="3" fill="currentColor"/>
    </svg>`;
  };
  const trendsUrl = (p) => {
    const t = trendOf(p);
    const geo = t ? t.geo : "US";
    return `https://trends.google.com/trends/explore?date=today%203-m&geo=${geo}&q=${encodeURIComponent(p.trendQuery)}`;
  };

  const mid = (range) => (range[0] + range[1]) / 2;
  const money = (n) => "$" + (n >= 100 ? Math.round(n) : n.toFixed(2).replace(/\.00$/, ""));
  const rangeStr = (r) => money(r[0]) + "–" + money(r[1]);
  // Indicative multiple: Western retail midpoint over 1688 factory midpoint.
  const spread = (p) => mid(p.retailPrice) / mid(p.price1688);

  // Header stats
  const statSpread = document.getElementById("statSpread");
  if (statSpread) {
    const avg = PRODUCTS.reduce((s, p) => s + spread(p), 0) / PRODUCTS.length;
    statSpread.textContent = "×" + avg.toFixed(1);
  }
  const statCount = document.getElementById("statCount");
  if (statCount) statCount.textContent = PRODUCTS.length;
  const statTracks = document.getElementById("statTracks");
  if (statTracks) statTracks.textContent = TRACKS.length - 1;

  function renderChips() {
    chipsWrap.innerHTML = "";
    TRACKS.forEach((t) => {
      const b = document.createElement("button");
      b.className = "chip" + (t === activeTrack ? " active" : "");
      b.textContent = t;
      b.onclick = () => { activeTrack = t; renderChips(); renderGrid(); };
      chipsWrap.appendChild(b);
    });
  }

  function filtered() {
    const q = searchInput.value.trim().toLowerCase();
    let list = PRODUCTS.filter((p) => {
      if (activeTrack !== "All Tracks" && p.track !== activeTrack) return false;
      if (hideSaturated.checked && p.lifecycle === "saturated") return false;
      if (!q) return true;
      const hay = [
        p.name, p.track, p.cnKeyword, p.whyHot, p.buyerTip, p.chinaSignal, p.risks,
        p.signals.join(" "), p.compliance.us.join(" "), p.compliance.eu.join(" ")
      ].join(" ").toLowerCase();
      return hay.includes(q);
    });
    const sort = sortSelect.value;
    if (sort === "readers" && POP) list.sort((a, b) => heat(b) - heat(a) || b.trendScore - a.trendScore);
    else if (sort === "trend") list.sort((a, b) => b.trendScore - a.trendScore);
    else if (sort === "spread") list.sort((a, b) => spread(b) - spread(a));
    else if (sort === "priceAsc") list.sort((a, b) => mid(a.price1688) - mid(b.price1688));
    else if (sort === "moq") list.sort((a, b) => a.moq - b.moq);
    return list;
  }

  const FREE_GRID_LIMIT = 5;

  function renderGrid() {
    const list = filtered();
    emptyState.hidden = list.length > 0;
    grid.innerHTML = "";
    list.forEach((p, idx) => {
      const lc = LIFECYCLE_LABELS[p.lifecycle];
      const tier = TIER_LABELS[p.tier];
      const isGated = idx >= FREE_GRID_LIMIT;
      const card = document.createElement("article");
      card.className = isGated ? "card card-pro-gated" : "card";
      if (isGated) {
        card.style.borderColor = "rgba(245,185,66,0.38)";
      }
      card.innerHTML = `
        <div class="card-top">
          <div class="card-emoji">${p.emoji}</div>
          <div>
            <h3 class="card-title">${p.name}</h3>
            <p class="card-track">${p.track} · MOQ ${p.moq}${isGated ? " · 🔒 Pro Pack Dossier" : ""}</p>
          </div>
        </div>
        <div class="trend-row">
          <div class="trend-bar"><div class="trend-fill" style="width:${p.trendScore}%"></div></div>
          <span class="trend-num">🔥 ${p.trendScore}</span>
        </div>
        ${
          isGated
            ? `<div class="card-prices">
          <div class="price-block"><span class="price-label">1688 factory</span><span class="price-value tier1688">🔒 In $29 Pack</span></div>
          <div class="price-block"><span class="price-label">USITC HTS 301</span><span class="price-value">🔒 Duty Audit</span></div>
          <div class="price-block"><span class="price-label">US/EU retail</span><span class="price-value retail">${rangeStr(p.retailPrice)}</span></div>
          <div class="price-block"><span class="price-label">Spread</span><span class="margin-value">×${spread(p).toFixed(1)}</span></div>
          <div class="price-note" style="grid-column:1/-1;font-size:.76rem;color:var(--gold);font-weight:600">Tap card for instant US Section 301 landed-cost preview &amp; $29 full-pack unlock &rarr;</div>
        </div>`
            : `<div class="card-prices">
          <div class="price-block"><span class="price-label">1688 factory</span><span class="price-value tier1688">${rangeStr(p.price1688)}</span></div>
          <div class="price-block"><span class="price-label">Alibaba</span><span class="price-value">${rangeStr(p.priceAlibaba)}</span></div>
          <div class="price-block"><span class="price-label">US/EU retail</span><span class="price-value retail">${rangeStr(p.retailPrice)}</span></div>
          <div class="price-block"><span class="price-label">Spread</span><span class="margin-value">×${spread(p).toFixed(1)}</span></div>
          <div class="price-note" style="grid-column:1/-1;font-size:.72rem;opacity:.7">${(typeof DATA_PROVENANCE !== "undefined" && DATA_PROVENANCE.basis === "editorial-estimate" && !p.prov) ? "Editorial estimates as of " + DATA_PROVENANCE.asOf + " — not observed listings" : "Sourced figures; see item"}</div>
        </div>`
        }
        <div class="card-badges">
          <span class="badge ${lc.cls}">${lc.label}</span>
          ${momentumBadge(p)}
          <span class="badge ${tier.cls}">${tier.label}</span>
          <span class="badge">🛃 cert complexity: ${p.compliance.difficulty}</span>
        </div>`;
      card.onclick = () => openModal(p);
      grid.appendChild(card);

      if (idx === FREE_GRID_LIMIT - 1 && list.length > FREE_GRID_LIMIT) {
        const remainingCount = list.length - FREE_GRID_LIMIT;
        const gate = document.createElement("aside");
        gate.className = "sr-grid-paywall";
        if (typeof gate.setAttribute === "function") {
          gate.setAttribute("data-sr-grid-paywall", "1");
        }
        gate.style.cssText =
          "grid-column:1/-1;padding:18px 20px;border-radius:14px;border:1.5px solid rgba(255,90,60,0.65);background:linear-gradient(135deg,rgba(255,90,60,0.14),rgba(245,185,66,0.08));display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:14px;";
        gate.innerHTML = `
          <div style="flex:1 1 340px;min-width:0;">
            <div style="font-size:0.75rem;font-weight:800;text-transform:uppercase;letter-spacing:0.05em;color:var(--gold);margin-bottom:4px;">⚡ 5 Free Dossiers Shown · ${remainingCount}+ More High-Spread SKUs Gated Below</div>
            <h3 style="margin:0 0 6px;font-size:1.05rem;color:var(--text);">Unlock Full 31-SKU 1688 Factory Keywords, USITC HTS + Section 301 Stack &amp; CPSC Recall CSV ($29)</h3>
            <p style="margin:0;font-size:0.84rem;color:var(--text-dim);line-height:1.45;">Stop guessing 2026 US-China landed margins one SKU at a time. Instant Card / Apple Pay download — one-time $29, zero subscription.</p>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;">
            <a href="/api/creem/checkout?sku=pack" rel="nofollow" data-sr-checkout-sku="pack" style="display:inline-flex;align-items:center;min-height:44px;padding:10px 16px;border-radius:9px;background:var(--accent);color:#fff;font-weight:800;font-size:0.88rem;text-decoration:none;">Unlock Full 31-SKU Pack ($29) &rarr;</a>
            <a href="/api/creem/checkout?sku=tradetwin" rel="nofollow" data-sr-checkout-sku="tradetwin" style="display:inline-flex;align-items:center;min-height:44px;padding:10px 14px;border-radius:9px;border:1px solid rgba(245,185,66,0.55);background:rgba(245,185,66,0.12);color:var(--gold);font-weight:700;font-size:0.84rem;text-decoration:none;">50-SKU Tariff Audit Pass ($39)</a>
            <a href="/packs/sample-2026-W52.csv" download style="display:inline-flex;align-items:center;min-height:44px;padding:10px 13px;border-radius:9px;border:1px solid var(--line);background:var(--card);color:var(--text);font-weight:600;font-size:0.82rem;text-decoration:none;">Free 10-SKU CSV Sample</a>
          </div>`;
        grid.appendChild(gate);
      }
    });
  }

  function openModal(p) {
    sr("pick_open", p && (p.id || p.name) || "");
    const escHtml = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;" }[c]));
    const lc = LIFECYCLE_LABELS[p.lifecycle];
    const tier = TIER_LABELS[p.tier];
    const certList = (arr) => arr.length ? arr.map((c) => `<span class="badge">${c}</span>`).join(" ") : '<span class="badge">Not targeted</span>';
    const midExwRaw = mid(p.price1688);
    const midRetailRaw = mid(p.retailPrice);
    const midExwInput = +midExwRaw.toFixed(2);
    const midRetailInput = +midRetailRaw.toFixed(2);
    const tariffPct = Math.round((p.tariffUS || 0) * 100);
    const freightUnit = +p.freightUnit || 0;
    const estDutyUnit = midExwInput * (tariffPct / 100);
    const estLandedUnit = (midExwInput * (1 + tariffPct / 100) + freightUnit) * 1.05;
    const estMarginPct = ((midRetailInput > 0 ? (midRetailInput - estLandedUnit) / midRetailInput : 0) * 100).toFixed(0);
    const ppMeta = PASSPORTS && PASSPORTS.picks && PASSPORTS.picks[p.id];
    const s301Note = ppMeta && ppMeta.general_rate
      ? `HTS ${ppMeta.heading || ppMeta.candidate} (${ppMeta.general_rate} MFN) + Section 301 stack`
      : "MFN + Section 301 2026 stack";
    modalBody.innerHTML = `
      <div class="modal-head">
        <div class="modal-emoji">${p.emoji}</div>
        <div>
          <h3 class="modal-title" id="modalTitle">${p.name}</h3>
          <p class="modal-track">${p.track} · <span class="badge ${lc.cls}">${lc.label}</span> <span class="badge ${tier.cls}">${tier.label}</span></p>
        </div>
      </div>

      <div class="facts">
        <div class="fact"><div class="fact-label">1688 factory (EXW)</div><div class="fact-value tier1688">${rangeStr(p.price1688)}</div></div>
        <div class="fact"><div class="fact-label">Alibaba listing</div><div class="fact-value">${rangeStr(p.priceAlibaba)}</div></div>
        <div class="fact"><div class="fact-label">US/EU retail</div><div class="fact-value retail">${rangeStr(p.retailPrice)}</div></div>
        <div class="fact"><div class="fact-label">Typical MOQ</div><div class="fact-value">${p.moq} units</div></div>
        <div class="fact"><div class="fact-label">Season window</div><div class="fact-value">${p.season}</div></div>
        <div class="fact"><div class="fact-label">Order by</div><div class="fact-value">${p.orderBy}</div></div>
      </div>

      <div class="modal-section modal-cta-box" data-sr-inline-checkout="1" style="margin-top:12px;margin-bottom:14px;padding:15px;border:1px solid rgba(255,90,60,0.5);border-radius:12px;background:rgba(255,90,60,0.09);">
        <h4 style="margin-bottom:6px;">🚀 Instant Checkout &amp; Duty Proof — ${escHtml(p.name)}</h4>
        <p class="modal-duty-proof" style="font-size:0.85rem;color:var(--text);background:var(--card);border:1px solid var(--line);border-radius:8px;padding:9px 11px;margin-bottom:9px;line-height:1.5;">
          <strong>Instant Duty &amp; Margin Proof (${escHtml(p.name)}):</strong> Midpoint EXW <strong>${money(midExwRaw)}</strong> + <strong>${tariffPct}%</strong> US tariff (${money(estDutyUnit)}/unit · ${escHtml(s301Note)}) + ${money(freightUnit)} freight &amp; 5% misc &rarr; est. landed <strong>${money(estLandedUnit)}/unit</strong> vs. <strong>${money(midRetailRaw)}</strong> midpoint retail (<strong>${estMarginPct}%</strong> est. gross margin).
        </p>
        <p style="font-size:0.83rem;color:var(--text-dim);margin-bottom:11px;">Unlocking delivers verified <strong>1688 factory keywords</strong>, <strong>USITC HTS &amp; Section 301 breakdown</strong>, CPSC 12-month recall radar &amp; the <strong>full 31-SKU CSV + JSON pack</strong> instantly via Card / Apple Pay (one-time, zero subscription).</p>
        <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;">
          <a href="/api/creem/checkout?sku=pack" rel="nofollow" data-sr-modal-cta="creem_pack_direct" style="display:inline-block;padding:9px 14px;border-radius:8px;background:var(--accent);color:#fff;font-weight:700;font-size:0.85rem;text-decoration:none;">Instant Card Checkout — Full 31-SKU Pack ($29) →</a>
          <a href="/api/creem/checkout?sku=tradetwin" rel="nofollow" data-sr-modal-cta="creem_tradetwin_direct" style="display:inline-block;padding:9px 13px;border-radius:8px;border:1px solid rgba(245,185,66,0.55);background:rgba(245,185,66,0.1);color:var(--gold);font-weight:700;font-size:0.84rem;text-decoration:none;">50-SKU Tariff Audit Pass ($39)</a>
          <a href="/packs/sample-2026-W52.csv" download data-sr-modal-cta="sample" style="display:inline-block;padding:8px 12px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--text);font-weight:600;font-size:0.82rem;text-decoration:none;">Free 10-SKU CSV Sample</a>
          <a href="/packs?pick=${encodeURIComponent(p.id)}#buyBtn" data-sr-modal-cta="pack" style="display:inline-block;padding:8px 11px;border-radius:8px;border:1px solid var(--line);background:transparent;color:var(--text-dim);font-weight:600;font-size:0.81rem;text-decoration:none;">Pack Overview &amp; Sample Dossier</a>
        </div>
      </div>

      <div class="modal-section">
        <h4>🇨🇳 China-first signal</h4>
        <p>${p.chinaSignal}</p>
        <p class="cn-keyword">1688 search term: <code>${p.cnKeyword}</code>
          <button class="copy-btn" data-copy="${p.cnKeyword}">Copy</button></p>
      </div>

      <div class="modal-section">
        <h4>📊 Live demand check — Google Trends</h4>
        ${(() => {
          const t = trendOf(p);
          if (t) {
            const m = MOMENTUM_LABELS[t.label] || { arrow: "•", cls: "", word: "—" };
            const pct = t.momentum != null ? (t.momentum > 0 ? "+" : "") + Math.round(t.momentum * 100) + "%" : "n/a";
            return `<div class="spark-row ${m.cls}">${sparkline(t.points)}
              <div class="spark-meta">
                <span class="badge ${m.cls}">${m.arrow} ${m.word} ${pct}</span>
                <span class="spark-note">last 14d vs prior 60d · geo ${t.geo} · updated ${TRENDS.updated.slice(0, 10)}</span>
              </div></div>`;
          }
          return `<p class="spark-note">Live trend data pending first pipeline run — editorial grade only for now.</p>`;
        })()}
        <p class="spark-note">Verify it yourself: <a class="ext-link" href="${trendsUrl(p)}" target="_blank" rel="noopener">"${p.trendQuery}" on Google Trends ↗</a></p>
      </div>

      <div class="modal-section">
        <h4>📈 Demand signals</h4>
        <div class="taglist">${p.signals.map((s) => `<span class="badge">${s}</span>`).join(" ")}</div>
        <p style="margin-top:8px">${p.whyHot}</p>
      </div>

      <div class="modal-section">
        <h4>🛃 Compliance snapshot (${p.compliance.difficulty} complexity)</h4>
        <p><strong>US:</strong></p><div class="taglist">${certList(p.compliance.us)}</div>
        <p style="margin-top:6px"><strong>EU:</strong></p><div class="taglist">${certList(p.compliance.eu)}</div>
        <p style="margin-top:8px">${p.compliance.note}</p>
        <div id="official-${p.id}" class="taglist" style="margin-top:8px">${officialBlock(p.id)}</div>
        ${HTS_SLUGS.has(p.id) ? `<p class="spark-note" style="margin-top:8px"><a class="ext-link" href="/hts/${encodeURIComponent(p.id)}" data-sr-hts-link="${escHtml(p.id)}">Open full USITC HTS &amp; Section 301 Tear-Down Calculator &rarr;</a></p>` : ""}
        <p class="spark-note" style="margin-top:8px">Importing this category typically involves the certifications above; requirements vary by state and member state. Verify supplier certificates and your local import requirements independently — as the importer of record, compliance responsibility is yours.</p>
      </div>

      <div class="modal-section">
        <h4>🧮 Landed cost & margin calculator (US)</h4>
        <div class="calc">
          <div class="calc-grid">
            <div class="calc-field"><label>Order qty</label><input type="number" id="cQty" value="${p.moq}" min="1"></div>
            <div class="calc-field"><label>EXW unit $ </label><input type="number" id="cExw" value="${mid(p.price1688).toFixed(2)}" step="0.1" min="0"></div>
            <div class="calc-field"><label>Freight $/unit</label><input type="number" id="cFreight" value="${p.freightUnit}" step="0.1" min="0"></div>
            <div class="calc-field"><label>Tariff %</label><input type="number" id="cTariff" value="${Math.round(p.tariffUS * 100)}" step="1" min="0"></div>
            <div class="calc-field"><label>Target retail $</label><input type="number" id="cRetail" value="${mid(p.retailPrice).toFixed(2)}" step="0.5" min="0"></div>
          </div>
          <div class="calc-results">
            <div class="calc-result"><span class="r-label">Landed $/unit</span><span class="r-value" id="rLanded">—</span></div>
            <div class="calc-result"><span class="r-label">Landed multiple</span><span class="r-value" id="rMultiple">—</span></div>
            <div class="calc-result"><span class="r-label">Gross margin</span><span class="r-value" id="rMargin">—</span></div>
            <div class="calc-result"><span class="r-label">Total order cost</span><span class="r-value" id="rTotal">—</span></div>
          </div>
          <p class="calc-note">Landed = EXW × (1 + tariff) + freight + 5% misc (MPF/HMF, brokerage, insurance). Forum rule of thumb: retail ≥ EXW × 4–5 to survive ads, returns and platform fees. Indicative only — confirm HS-code rates with your broker.</p>
        </div>
      </div>

      <div class="modal-section">
        <h4>🚢 Logistics</h4>
        <p>${p.freightMode}</p>
      </div>

      <div class="modal-section">
        <h4>⚠️ Risk notes</h4>
        <p>${p.risks}</p>
      </div>

      <div class="modal-section">
        <h4>💡 Buyer tip</h4>
        <p>${p.buyerTip}</p>
      </div>`;

    modalBody.querySelectorAll("[data-sr-modal-cta]").forEach((el) => {
      el.addEventListener("click", () => {
        if (typeof sr === "function") sr("checkout_quote_click", "modal:" + p.id + ":" + el.dataset.srModalCta);
      });
    });
    modalBody.querySelectorAll("[data-sr-hts-link]").forEach((el) => {
      el.addEventListener("click", () => {
        if (typeof sr === "function") sr("matrix_bridge_click", "modal_hts:" + el.dataset.srHtsLink);
      });
    });

    const recalc = () => {
      const qty = Math.max(1, +document.getElementById("cQty").value || 1);
      const exw = +document.getElementById("cExw").value || 0;
      const freight = +document.getElementById("cFreight").value || 0;
      const tariff = (+document.getElementById("cTariff").value || 0) / 100;
      const retail = +document.getElementById("cRetail").value || 0;
      const landed = exw * (1 + tariff) + freight;
      const landedFull = landed * 1.05;
      const margin = retail > 0 ? (retail - landedFull) / retail : 0;
      document.getElementById("rLanded").textContent = money(landedFull);
      document.getElementById("rMultiple").textContent = exw > 0 ? "×" + (landedFull / exw).toFixed(2) : "—";
      const mEl = document.getElementById("rMargin");
      mEl.textContent = (margin * 100).toFixed(0) + "%";
      mEl.className = "r-value " + (margin >= 0.6 ? "good" : margin >= 0.4 ? "" : "bad");
      document.getElementById("rTotal").textContent = money(landedFull * qty);
    };
    let srCalc = false;
    modalBody.querySelectorAll(".calc input").forEach((inp) => inp.addEventListener("input", () => { if (!srCalc) { srCalc = true; sr("calc_use", p && (p.id || p.name) || ""); } recalc(); }));
    recalc();

    modalBody.querySelectorAll(".copy-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        navigator.clipboard && navigator.clipboard.writeText(btn.dataset.copy).then(() => {
          btn.textContent = "Copied ✓";
          setTimeout(() => (btn.textContent = "Copy"), 1500);
        });
      });
    });

    backdrop.hidden = false;
    document.body.style.overflow = "hidden";
  }

  function closeModal() {
    backdrop.hidden = true;
    document.body.style.overflow = "";
  }

  modalClose.onclick = closeModal;
  backdrop.addEventListener("click", (e) => { if (e.target === backdrop) closeModal(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !backdrop.hidden) closeModal(); });

  let srSearched = false;
  searchInput.addEventListener("input", () => { if (!srSearched && searchInput.value.trim().length > 2) { srSearched = true; sr("search_use"); } renderGrid(); });
  sortSelect.addEventListener("change", renderGrid);
  hideSaturated.addEventListener("change", renderGrid);

  renderChips();
  renderGrid();
  document.addEventListener("click", (e) => {
    const t = e.target && e.target.closest ? e.target : null;
    if (!t) return;
    const ck = t.closest("a[data-sr-checkout-sku], a[href^='/api/creem/checkout']");
    if (ck && !(ck.dataset && ck.dataset.srModalCta) && !(ck.getAttribute && ck.getAttribute("data-sr-modal-cta"))) {
      const rawSku = (ck.getAttribute && ck.getAttribute("data-sr-checkout-sku")) || "";
      const href = (ck.getAttribute && ck.getAttribute("href")) || "";
      const sku = rawSku === "tradetwin" || href.includes("sku=tradetwin") ? "tradetwin" : "pack";
      sr("checkout_quote_click", "inline:creem_" + sku + "_direct");
      return;
    }
    const csv = t.closest("a[href^='/packs/sample-'][download]");
    if (csv && !(csv.dataset && csv.dataset.srModalCta) && !(csv.getAttribute && csv.getAttribute("data-sr-modal-cta"))) {
      sr("checkout_quote_click", "inline:sample_csv");
      return;
    }
    const a = t.closest("a[href^='http']");
    if (a && !a.href.includes(location.hostname)) sr("out_click", a.hostname);
  }, true);

  const subForm = document.getElementById("subForm");
  if (subForm) subForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const email = document.getElementById("subEmail").value.trim();
    const msg = document.getElementById("subMsg");
    fetch("/subscribe", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ email }) })
      .then((r) => r.json())
      .then((d) => { msg.hidden = false; msg.textContent = d.ok ? "You're on the list — next drop only, no filler." : "That email didn't look right — try again?"; if (d.ok) subForm.querySelector("button").disabled = true; })
      .catch(() => { msg.hidden = false; msg.textContent = "Something hiccuped — try once more."; });
  });

})();
