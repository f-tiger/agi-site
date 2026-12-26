/* EcoBack DE — Stateless Outbound Beacon + Dynamic Calculator Result Cards (v3)
 * Strict Privacy Invariant: 100% stateless in-memory execution.
 */
(function () {
  "use strict";

  var TAG = "getecoback-21";
  var CTA = "Preis & Verfügbarkeit auf Amazon.de prüfen *";
  var DISC = "* Affiliate-Links zu Amazon.de: Für dich ändert sich der Preis nicht.";

  function isExcludedSession() {
    var s = location.search || "";
    if (/[?&](?:ci|__ci|ci_audit|__probe|qa|__qa)(?:=|&|$)/i.test(s)) return true;
    if (/[?&]utm_source=verify(?:&|$)/i.test(s)) return true;
    if (navigator.webdriver) return true;
    if (/getecoback-ci/i.test(navigator.userAgent || "")) return true;
    if (navigator.doNotTrack === "1" || navigator.globalPrivacyControl === true) return true;
    return false;
  }

  function inferSlot(anchor) {
    var explicit = anchor.getAttribute("data-slot");
    if (explicit === "hero" || explicit === "calc" || explicit === "card" || explicit === "inline") {
      return explicit;
    }
    if (anchor.closest(".eb-kurz-auswahl, .eb-schnellcheck, [data-eb-tp], .cro-scenarios")) return "hero";
    if (anchor.closest(".eb-calc-cards, #eb-sizer, #eb-sz-res")) return "calc";
    if (anchor.closest(".eb-inline-acc")) return "inline";
    return "card";
  }

  function inferSlug(anchor, href) {
    var explicit = anchor.getAttribute("data-slug");
    if (explicit && /^[a-z0-9][a-z0-9_-]{0,48}$/i.test(explicit)) return explicit.toLowerCase();
    var dpMatch = /\/dp\/(B0[A-Z0-9]{8})/i.exec(href);
    if (dpMatch) return dpMatch[1].toLowerCase();
    try {
      var u = new URL(href);
      var k = (u.searchParams.get("k") || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
      if (k) return k.slice(0, 48);
    } catch (_e) {}
    return "amazon-de";
  }

  // 1. Dual-track zero-storage beacon listener (GA4 beacon + same-origin /_t)
  document.addEventListener(
    "click",
    function (ev) {
      if (ev.isTrusted === false) return;
      var target = ev.target;
      var a = target && target.closest ? target.closest('a[href*="amazon.de"]') : null;
      if (!a) return;
      var href = a.href || "";
      if (!/^https:\/\/(?:www\.)?amazon\.de\//i.test(href)) return;
      if (isExcludedSession()) return;

      var slot = inferSlot(a);
      var slug = inferSlug(a, href);
      var isDp = /\/dp\/B0[A-Z0-9]{8}/i.test(href);
      var src = "direct";
      try {
        src = new URLSearchParams(location.search).get("utm_source") || "direct";
      } catch (_e) {}

      try {
        if (typeof window.gtag === "function") {
          window.gtag("event", "affiliate_outbound_click", {
            transport_type: "beacon",
            slot: slot,
            product_slug: slug,
            link_type: isDp ? "dp" : "exact_search",
          });
        }
      } catch (_e) {}

      try {
        if (typeof navigator.sendBeacon === "function") {
          var payload = JSON.stringify({
            slug: slug,
            slot: slot,
            path: location.pathname || "/",
            lt: isDp ? "dp" : "s",
            src: String(src).slice(0, 48),
          });
          navigator.sendBeacon("/_t", payload);
        }
      } catch (_e) {}
    },
    true
  );

  // 2. Dynamic calculator result monetization cards (data-slot="calc")
  var CALC_PROFILES = {
    btu_ac: [
      {
        slug: "delonghi-n90",
        badge: "9.800 BTU/h · Räume bis ~26 m²",
        name: "De'Longhi PAC N90 ECO Silent",
        desc: "Kompakter R290-Monoblock mit Silent-Modus für typische Schlaf- und Arbeitszimmer bis ca. 26 m².",
        url: "https://www.amazon.de/dp/B07NC5CP6F?tag=" + TAG,
      },
      {
        slug: "delonghi-ap98",
        badge: "11.500 BTU/h · Leise GentleJet-Klasse",
        name: "De'Longhi Pinguino GentleJet PAC AP98",
        desc: "11.500 BTU/h Kühlleistung mit sanfter Luftverteilung ohne Außengerät vor dem Fenster.",
        url: "https://www.amazon.de/dp/B0F3XL6LK6?tag=" + TAG,
      },
      {
        slug: "klarstein-12k",
        badge: "12.000 BTU/h · Große Räume 28–36 m²",
        name: "Klarstein Kraftwerk Smart 12K",
        desc: "Stärkere 3,5-kW-Klasse (12.000 BTU/h) mit App-Steuerung und Timer für größere Wohnräume.",
        url: "https://www.amazon.de/dp/B08VWSP8FW?tag=" + TAG,
      },
    ],
    laundry: [
      {
        slug: "meaco-two-12",
        badge: "136 W Wäsche-Entfeuchter (20 °C / 60 % RH)",
        name: "MeacoDry Arete Two 12L",
        desc: "5,40 L/24h bei nur 136 W Leistungsaufnahme — trocknet Wäsche im geschlossenen Raum deutlich sparsamer als 2.000-W-Heizgeräte.",
        url: "https://www.amazon.de/dp/B0D2Q8DF1M?tag=" + TAG,
      },
      {
        slug: "pm-231-e",
        badge: "Reale kWh je Trocknungsladung messen",
        name: "Brennenstuhl Primera-Line PM 231 E",
        desc: "Steckdosen-Leistungsmesser (Art. 1506600): Taktung, kWh und Euro-Tarif direkt am eigenen Gerät ablesen.",
        url: "https://www.amazon.de/dp/B007459MH6?tag=" + TAG,
      },
    ],
    thermostat: [
      {
        slug: "fritz-302",
        badge: "Zeitsteuerung ohne Extra-Bridge (FRITZ!Box)",
        name: "FRITZ!Smart Thermo 302",
        desc: "DECT-ULE Heizkörperthermostat mit E-Paper-Anzeige und Fenster-offen-Erkennung für M30 × 1,5 Ventile.",
        url: "https://www.amazon.de/dp/B0G2T5J493?tag=" + TAG,
      },
      {
        slug: "danfoss-adapter-set",
        badge: "Altbau-Ventil vor Montage sichern",
        name: "Danfoss RA / RAV / RAVL Metall-Adapter-Set",
        desc: "Massiver Metall-Klemmadapter auf M30 × 1,5 mm statt rutschender Kunststoffringe.",
        url: "https://www.amazon.de/dp/B0H9Y22N91?tag=" + TAG,
      },
    ],
    dehum: [
      {
        slug: "meaco-two-12",
        badge: "Sparsame 136-W-Klasse mit Hygrostat",
        name: "MeacoDry Arete Two 12L",
        desc: "Schaltet am Ziel-Feuchtewert ab statt im Dauerlauf Strom zu verbrauchen (2,5-L-Tank + Schlauchanschluss).",
        url: "https://www.amazon.de/dp/B0D2Q8DF1M?tag=" + TAG,
      },
      {
        slug: "tp50",
        badge: "Feuchteziel vorab kontrollieren",
        name: "ThermoPro / TempPro TP50 Digitales Thermo-Hygrometer",
        desc: "24h-Min-/Max-Speicher für relative Feuchte (% RH) und Raumtemperatur am Stellplatz.",
        url: "https://www.amazon.de/dp/B0G1M6TKD4?tag=" + TAG,
      },
    ],
    heating_compare: [
      {
        slug: "ir600",
        badge: "Infrarot mit Thermostat (600 W)",
        name: "Könighaus P600 Eco · 600 W",
        desc: "Gezielte Zonenwärme am festen Sitzplatz inkl. Steckdosenthermostat — schaltet am Sollwert automatisch ab.",
        url: "https://www.amazon.de/dp/B0BWFPKH28?tag=" + TAG,
      },
      {
        slug: "stadler-anna",
        badge: "Kurzzeit-Heizlüfter mit Thermostat",
        name: "Stadler Form Anna (A-021E)",
        desc: "PTC-Keramik-Heizlüfter (1.200 / 2.000 W) mit integriertem Raumthermostat für kurze Einsätze im Wohnraum.",
        url: "https://www.amazon.de/dp/B005HGD9J6?tag=" + TAG,
      },
      {
        slug: "pm-231-e",
        badge: "Tatsächliche Watt & kWh nachmessen",
        name: "Brennenstuhl Primera-Line PM 231 E",
        desc: "Misst reale Leistungsaufnahme, Thermostatpausen und Euro-Kosten direkt zwischen Steckdose und Heizgerät.",
        url: "https://www.amazon.de/dp/B007459MH6?tag=" + TAG,
      },
    ],
    heating: [
      {
        slug: "hd75",
        badge: "~60–100 W Körperwärme statt 2.000-W-Heizlüfter",
        name: "Beurer HD 75 Nordic Wärmezudecke",
        desc: "6 Heizstufen mit 3h-Abschaltautomatik — senkt den Direktstrombedarf am Schreibtisch oder Sofa drastisch.",
        url: "https://www.amazon.de/dp/B08KB3FHGH?tag=" + TAG,
      },
      {
        slug: "pm-231-e",
        badge: "Tatsächliche Watt & Taktung nachmessen",
        name: "Brennenstuhl Primera-Line PM 231 E",
        desc: "Misst reale Leistungsaufnahme, Standby und kWh-Kosten direkt zwischen Steckdose und Gerät.",
        url: "https://www.amazon.de/dp/B007459MH6?tag=" + TAG,
      },
    ],
  };

  function isZeroAmazonEditorialPath(p) {
    return /fenster-beschlagen-aussen|klimaanlage-mit-heizfunktion|mobile-klimaanlage-ueberwintern/.test(p);
  }

  function pickProfile() {
    var p = (location.pathname || "").toLowerCase();
    if (/btu|klimaanlage|kuehl|portasplit/.test(p)) return CALC_PROFILES.btu_ac;
    if (/waesche|trockner/.test(p)) return CALC_PROFILES.laundry;
    if (/thermostat|ventil|nachtabsenkung/.test(p)) return CALC_PROFILES.thermostat;
    if (/entfeuchter|feucht|schimmel|keller|lueften/.test(p)) return CALC_PROFILES.dehum;
    if (/heizkosten-vergleich|heizluefter-stromverbrauch|heizung-\d+-qm/.test(p)) return CALC_PROFILES.heating_compare;
    return CALC_PROFILES.heating;
  }

  function createCalcBlock(cards) {
    var wrap = document.createElement("div");
    wrap.className = "eb-calc-cards";
    wrap.setAttribute("data-calc-monetize", "1");

    var title = document.createElement("p");
    title.className = "eb-calc-cards-title";
    var isBtu = /btu|klimaanlage|kuehl|portasplit/.test((location.pathname || "").toLowerCase());
    title.textContent = isBtu
      ? "Geprüfte BTU-Geräteklassen direkt vergleichen"
      : "Passende Stromspar-Alternative & Messzubehör zum Ergebnis";
    wrap.appendChild(title);

    var grid = document.createElement("div");
    grid.className = "eb-calc-cards-grid";

    for (var i = 0; i < cards.length; i++) {
      var item = cards[i];
      var card = document.createElement("div");
      card.className = "eb-calc-card";

      var top = document.createElement("div");
      var badge = document.createElement("span");
      badge.className = "eb-kurz-badge";
      badge.textContent = item.badge;
      top.appendChild(badge);

      var nameEl = document.createElement("strong");
      nameEl.style.display = "block";
      nameEl.style.marginTop = "6px";
      nameEl.textContent = item.name;
      top.appendChild(nameEl);

      var descEl = document.createElement("p");
      descEl.style.marginTop = "4px";
      descEl.textContent = item.desc;
      top.appendChild(descEl);

      var btn = document.createElement("a");
      btn.className = "eb-amz-btn";
      btn.href = item.url;
      btn.target = "_blank";
      btn.rel = "sponsored nofollow noopener";
      btn.setAttribute("data-affiliate-event", "affiliate_outbound_click");
      btn.setAttribute("data-store-tag", TAG);
      btn.setAttribute("data-slot", "calc");
      btn.setAttribute("data-slug", item.slug);
      btn.textContent = CTA;

      card.appendChild(top);
      card.appendChild(btn);
      grid.appendChild(card);
    }

    wrap.appendChild(grid);

    var disc = document.createElement("p");
    disc.className = "eb-kurz-disc";
    disc.textContent = DISC;
    wrap.appendChild(disc);

    return wrap;
  }

  function mountCalcCardsInContainer(container) {
    if (!container) return;
    var p = (location.pathname || "").toLowerCase();
    if (isZeroAmazonEditorialPath(p) || /btu-rechner/.test(p)) return;
    if (container.hidden) return;
    var host = container.tagName === "OUTPUT" ? container.parentElement || container : container;
    var priceEl = container.id === "result" ? document.getElementById("price") : null;
    var bigEl = container.querySelector ? container.querySelector(".big") : null;
    var zeroCost =
      (priceEl && priceEl.value !== "" && Number(priceEl.value) <= 0) ||
      (bigEl && /^0[,.]00\s*€$/.test((bigEl.textContent || "").trim()));
    if (zeroCost) {
      var stale = host.querySelector('[data-calc-monetize="1"]');
      if (stale) stale.remove();
      return;
    }
    if (container.querySelector('[data-calc-monetize="1"]') || host.querySelector('[data-calc-monetize="1"]')) return;
    if (container.querySelector('a[href*="#hohe-kuehllast"]')) return;
    var text = (container.textContent || "").trim();
    if (!text || text.length < 8) return;
    var unitRe = container.id === "eb-sz-res"
      ? /(?:€|EUR|kWh|Watt|BTU|Jahr|Monat|Tag)/i
      : /(?:€|EUR|kWh|Watt|Jahr|Monat|Tag)/i;
    if (!unitRe.test(text)) return;
    if (/Gib die Leistungsaufnahme vom Typenschild ein/i.test(text)) return;

    host.appendChild(createCalcBlock(pickProfile()));
  }

  function initMobileCalcJumpPill() {
    var kurz = document.querySelector(".eb-kurz-auswahl");
    if (!kurz || kurz.querySelector(".eb-kurz-mjump") || document.querySelector(".eb-calc-jump-bar")) return;
    var calcTarget = document.querySelector(
      "#eb-sizer, #eb-heater-cost, #winter-stromkosten, #waerme-rechner, #laundry-check, .winter-calculator, #rechner"
    );
    if (!calcTarget || !calcTarget.id) return;
    var bar = document.createElement("div");
    bar.className = "eb-calc-jump-bar";
    var link = document.createElement("a");
    link.className = "eb-calc-jump-pill";
    link.href = "#" + calcTarget.id;
    var isBtu = calcTarget.id === "eb-sizer";
    link.textContent = isBtu
      ? "🧮 Direkt zum BTU-Raumrechner auf dieser Seite ↓"
      : "🧮 Direkt zum interaktiven Kostenrechner ↓";
    bar.appendChild(link);
    kurz.insertBefore(bar, kurz.firstChild);
  }

  function initCalculatorMonetization() {
    var lang = (document.documentElement.getAttribute("lang") || "").toLowerCase();
    if (lang && lang.indexOf("de") !== 0) return;
    if (isZeroAmazonEditorialPath((location.pathname || "").toLowerCase())) return;

    initMobileCalcJumpPill();

    var selectors = [
      "#result",
      "#hk-res",
      "#ir-ergebnis",
      "#eb-sz-res",
      ".winter-calculator [data-result]",
      "#laundry-check [data-results]",
      "#eb-heater-cost [data-result]",
      "#eb-heater-cost output",
      "#waerme-rechner [data-result]",
      "#waerme-rechner output",
      "#winter-stromkosten output",
    ];
    var containers = document.querySelectorAll(selectors.join(","));
    var heaterSection = document.getElementById("eb-heater-cost");
    if (!containers.length && !heaterSection) return;

    var checkAll = function () {
      for (var i = 0; i < containers.length; i++) {
        mountCalcCardsInContainer(containers[i]);
      }
      if (
        heaterSection &&
        heaterSection.querySelector(".eb-demand-examples") &&
        !heaterSection.querySelector('[data-calc-monetize="1"]')
      ) {
        var anchorEl =
          heaterSection.querySelector("[data-result]") ||
          heaterSection.querySelector("form");
        var block = createCalcBlock(pickProfile());
        if (anchorEl && anchorEl.parentNode === heaterSection) {
          heaterSection.insertBefore(block, anchorEl.nextSibling);
        } else {
          heaterSection.appendChild(block);
        }
      }
    };

    checkAll();

    if (typeof MutationObserver === "function") {
      var observer = new MutationObserver(function (mutations) {
        for (var i = 0; i < mutations.length; i++) {
          var m = mutations[i];
          if (m.target && m.target.closest && m.target.closest('[data-calc-monetize="1"]')) continue;
          checkAll();
          break;
        }
      });
      for (var j = 0; j < containers.length; j++) {
        observer.observe(containers[j], {
          childList: true,
          subtree: true,
          characterData: true,
          attributes: true,
          attributeFilter: ["hidden", "style", "class"],
        });
      }
    }
  }

  // 3. Zero-storage #fragment share-receipt helper for #winter-stromkosten calculators
  function initWinterCostShare() {
    var calc = document.getElementById("winter-stromkosten");
    if (!calc) return;
    var watts = calc.querySelector("#winter-watt");
    var rate = calc.querySelector("#winter-rate");
    if (!watts || !rate) return;

    // Restore hash parameters (#winter-watt=...&winter-rate=...) without any storage
    try {
      var hash = (location.hash || "").replace(/^#/, "");
      if (hash && /(?:^|&)winter-(?:watt|rate)=/.test(hash)) {
        var params = new URLSearchParams(hash);
        var w = params.get("winter-watt");
        var r = params.get("winter-rate");
        if (w !== null && /^\d+(?:[.,]\d+)?$/.test(w)) watts.value = w.replace(",", ".");
        if (r !== null && /^\d+(?:[.,]\d+)?$/.test(r)) rate.value = r.replace(",", ".");
        calc.dispatchEvent(new Event("input", { bubbles: true }));
      }
    } catch (_e) {}

    if (calc.querySelector(".eb-share-calc-row")) return;
    var row = document.createElement("div");
    row.className = "eb-share-calc-row";
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "eb-share-calc-btn";
    btn.textContent = "Rechenergebnis als Link kopieren";
    var status = document.createElement("span");
    status.className = "eb-share-calc-status";
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");

    btn.addEventListener("click", function () {
      var wVal = String(watts.value || "").trim();
      var rVal = String(rate.value || "").trim();
      if (!wVal || !rVal) {
        status.textContent = "Bitte zuerst Watt und Strompreis eingeben.";
        return;
      }
      var shareUrl =
        location.origin +
        location.pathname +
        "#winter-watt=" +
        encodeURIComponent(wVal) +
        "&winter-rate=" +
        encodeURIComponent(rVal);
      if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
        navigator.clipboard
          .writeText(shareUrl)
          .then(function () {
            status.textContent = "Link kopiert — ohne Konto oder Cookies teilbar.";
          })
          .catch(function () {
            status.textContent = shareUrl;
          });
      } else {
        status.textContent = shareUrl;
      }
    });

    row.appendChild(btn);
    row.appendChild(status);
    calc.appendChild(row);
  }

  // 4. Universal Stateful Query-Param Hydration for Agent/MCP & Shared Deep Links (Zero Storage)
  function initQueryHydration() {
    var search = location.search || "";
    if (!search || search.length < 3) return;
    var qs;
    try {
      qs = new URLSearchParams(search);
    } catch (_e) {
      return;
    }
    var hydrated = 0;
    var forms = document.querySelectorAll("form");
    for (var f = 0; f < forms.length; f++) {
      var controls = forms[f].querySelectorAll("input[name], select[name], input[id], select[id]");
      var touchedForm = false;
      for (var c = 0; c < controls.length; c++) {
        var el = controls[c];
        var key = el.getAttribute("name") || el.getAttribute("id");
        if (!key || !qs.has(key)) continue;
        var rawVal = qs.get(key);
        if (rawVal === null || rawVal.length > 40) continue;
        if (el.tagName === "SELECT") {
          for (var o = 0; o < el.options.length; o++) {
            if (el.options[o].value === rawVal) {
              el.value = rawVal;
              touchedForm = true;
              hydrated++;
              break;
            }
          }
        } else if (el.type === "number" || el.inputMode === "decimal") {
          if (/^-?\d+(?:[.,]\d+)?$/.test(rawVal)) {
            el.value = rawVal.replace(",", ".");
            touchedForm = true;
            hydrated++;
          }
        }
      }
      if (touchedForm) {
        forms[f].dispatchEvent(new Event("input", { bubbles: true }));
        forms[f].dispatchEvent(new Event("change", { bubbles: true }));
      }
    }
    if (hydrated > 0 && qs.get("utm_source") === "mcp") {
      var host = document.querySelector("article, main");
      if (host && !document.querySelector(".eb-prefill-notice")) {
        var banner = document.createElement("p");
        banner.className = "eb-prefill-notice";
        banner.setAttribute("role", "status");
        banner.textContent = "Werte aus deinem KI-Assistenten übernommen — du kannst alle Eingaben im Rechner direkt anpassen.";
        host.insertBefore(banner, host.firstChild);
      }
    }
  }

  // 5. Dismissible Mobile Sticky Quick-Compare Bar (only when no #eb-sticky or [data-compare-tray] exists)
  function initMobileQuickBar() {
    var lang = (document.documentElement.getAttribute("lang") || "").toLowerCase();
    if (lang && lang.indexOf("de") !== 0) return;
    if (document.getElementById("eb-sticky") || document.querySelector("[data-compare-tray]")) return;
    var hero = document.querySelector(".eb-kurz-auswahl");
    if (!hero) return;
    var firstOffer = hero.querySelector('a[href*="amazon.de/dp/"], a[href*="amazon.de/s?"]');
    if (!firstOffer) return;
    if (!hero.id) hero.id = "eb-kurz-top";

    var bar = document.createElement("aside");
    bar.className = "eb-msticky";
    bar.setAttribute("aria-label", "Schnellzugriff Modellvergleich");

    var jump = document.createElement("a");
    jump.className = "eb-msticky-jump";
    jump.href = "#" + hero.id;
    jump.textContent = "↑ Kurz-Vergleich (Anzeige)";

    var cta = document.createElement("a");
    cta.className = "eb-msticky-cta";
    cta.href = firstOffer.href;
    cta.target = "_blank";
    cta.rel = "sponsored nofollow noopener";
    cta.setAttribute("data-affiliate-event", "affiliate_outbound_click");
    cta.setAttribute("data-slot", "card");
    cta.setAttribute("data-slug", inferSlug(firstOffer, firstOffer.href));
    cta.textContent = "Top-Modell prüfen *";

    var closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "eb-msticky-close";
    closeBtn.setAttribute("aria-label", "Schnellleiste schließen");
    closeBtn.textContent = "×";

    bar.appendChild(jump);
    bar.appendChild(cta);
    bar.appendChild(closeBtn);
    var footer = document.querySelector("footer");
    if (footer && footer.parentNode) {
      footer.parentNode.insertBefore(bar, footer);
    } else {
      return;
    }

    var dismissed = false;
    closeBtn.addEventListener("click", function () {
      dismissed = true;
      bar.classList.remove("is-visible");
    });
    window.addEventListener(
      "scroll",
      function () {
        if (dismissed) return;
        if (window.scrollY > 560) bar.classList.add("is-visible");
        else bar.classList.remove("is-visible");
      },
      { passive: true }
    );
  }

  // 6. Browser-Native WebMCP (navigator.modelContext) for AI Browser Agents (Zero Affiliate Links)
  function initWebMcp() {
    var mc = typeof navigator !== "undefined" ? navigator.modelContext : null;
    if (!mc || typeof mc.registerTool !== "function") return;
    try {
      mc.registerTool({
        name: "ecoback_dew_point_calc",
        description: "Calculate indoor dew point (°C) from room temperature (°C) and relative humidity (%) using the Magnus formula and evaluate condensation risk.",
        inputSchema: {
          type: "object",
          properties: {
            temp_c: { type: "number", description: "Indoor air temperature in °C" },
            rh_pct: { type: "number", description: "Relative humidity in % (1-100)" },
            surface_c: { type: "number", description: "Optional cold wall or window glass surface temperature in °C" },
          },
          required: ["temp_c", "rh_pct"],
        },
        annotations: { readOnlyHint: true },
        execute: async function (args) {
          var t = Number(args && args.temp_c);
          var rh = Number(args && args.rh_pct);
          if (!Number.isFinite(t) || !Number.isFinite(rh) || rh <= 0 || rh > 100) {
            return { error: "Valid temp_c and rh_pct (1..100) required." };
          }
          var a = 17.625, b = 243.04;
          var gamma = Math.log(rh / 100) + (a * t) / (b + t);
          var dew = Math.round(((b * gamma) / (a - gamma)) * 10) / 10;
          var out = { dew_point_c: dew, rh_above_60_mould_signal: rh >= 60, canonical_url: location.origin + location.pathname };
          if (Number.isFinite(Number(args.surface_c))) {
            var sc = Number(args.surface_c);
            out.margin_to_surface_k = Math.round((sc - dew) * 10) / 10;
            out.condensation_risk = sc <= dew ? "acute_condensation" : sc - dew < 2 ? "narrow_margin" : "clear";
          }
          return out;
        },
      });
      mc.registerTool({
        name: "ecoback_electricity_cost_calc",
        description: "Calculate German household appliance electricity consumption (kWh) and cost (EUR) from wattage, hours per day, days, and EUR/kWh rate.",
        inputSchema: {
          type: "object",
          properties: {
            watts: { type: "number" },
            hours_per_day: { type: "number" },
            days: { type: "number" },
            eur_per_kwh: { type: "number" },
          },
          required: ["watts", "hours_per_day"],
        },
        annotations: { readOnlyHint: true },
        execute: async function (args) {
          var w = Number(args && args.watts);
          var h = Number(args && args.hours_per_day);
          var d = Number.isFinite(Number(args && args.days)) ? Number(args.days) : 30;
          var p = Number.isFinite(Number(args && args.eur_per_kwh)) ? Number(args.eur_per_kwh) : 0.32;
          var kwh = Math.round(((w * h * d) / 1000) * 100) / 100;
          return { kwh: kwh, cost_eur: Math.round(kwh * p * 100) / 100, days: d, eur_per_kwh: p, schuko_16a_headroom_w: Math.max(0, 3500 - w) };
        },
      });
      mc.registerTool({
        name: "ecoback_din4108_and_dehum_tco_check",
        description: "Evaluate DIN 4108-2 80% surface-RH mold threshold (e.g. 12.6 °C at 20 °C / 50% RH), compressor vs. adsorption dehumidifier regime (<12 °C cold cellar vs. >=15 °C living room), and 3-year hygrostat electricity cost.",
        inputSchema: {
          type: "object",
          properties: {
            room_c: { type: "number", description: "Room temperature in °C (e.g. 10 or 20)" },
            room_rh_pct: { type: "number", description: "Relative humidity in % (10-99)" },
            surface_c: { type: "number", description: "Optional window edge or wall temperature in °C" },
            watts: { type: "number", description: "Optional dehumidifier input watts (e.g. 136 for 12L compressor, 330 for adsorption)" },
            eur_per_kwh: { type: "number", description: "Electricity rate in EUR/kWh (default 0.37)" },
          },
          required: ["room_c", "room_rh_pct"],
        },
        annotations: { readOnlyHint: true },
        execute: async function (args) {
          var tc = Number(args && args.room_c);
          var rh = Number(args && args.room_rh_pct);
          if (!Number.isFinite(tc) || !Number.isFinite(rh) || rh < 10 || rh > 99) {
            return { error: "Valid room_c and room_rh_pct (10..99) required." };
          }
          var eIn = 6.112 * Math.exp((17.62 * tc) / (243.12 + tc)) * (rh / 100);
          var inv = function (e) { var l = Math.log(Math.max(e, 0.05) / 6.112); return Math.round(((243.12 * l) / (17.62 - l)) * 10) / 10; };
          var dp = inv(eIn), t80 = inv(eIn / 0.8);
          var tech = tc < 12 ? "adsorption_below_12c" : tc <= 15 ? "borderline_check_10c_datasheet" : "compressor_with_hygrostat";
          var w = Number.isFinite(Number(args && args.watts)) ? Number(args.watts) : (tc < 12 ? 330 : 151);
          var rate = Number.isFinite(Number(args && args.eur_per_kwh)) ? Number(args.eur_per_kwh) : 0.37;
          var kwh3y = Math.round(((w * 0.72) / 1000) * 6 * 150 * 3 * 10) / 10;
          var res = {
            dew_point_c: dp,
            din_4108_2_mold_threshold_80rh_c: t80,
            recommended_tech: tech,
            est_3yr_kwh_hygrostat: kwh3y,
            est_3yr_electricity_eur: Math.round(kwh3y * rate * 100) / 100,
            workbench_url: "https://getecoback.com/feuchte-entfeuchtung.html",
          };
          if (Number.isFinite(Number(args && args.surface_c))) {
            var sc = Number(args.surface_c);
            res.surface_status = sc <= dp ? "acute_condensation" : sc <= t80 ? "din4108_mold_risk_above_80rh" : "below_80rh_threshold";
          }
          return res;
        },
      });
    } catch (_e) {}
  }

  function boot() {
    initQueryHydration();
    initCalculatorMonetization();
    initWinterCostShare();
    initMobileQuickBar();
    initWebMcp();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();

