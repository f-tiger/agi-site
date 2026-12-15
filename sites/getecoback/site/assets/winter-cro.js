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
    if (/[?&](?:__ci|__probe|qa|__qa)(?:=|&|$)/i.test(s)) return true;
    if (navigator.webdriver) return true;
    if (navigator.doNotTrack === "1" || navigator.globalPrivacyControl === true) return true;
    return false;
  }

  function inferSlot(anchor) {
    var explicit = anchor.getAttribute("data-slot");
    if (explicit === "hero" || explicit === "calc" || explicit === "card" || explicit === "inline") {
      return explicit;
    }
    if (anchor.closest(".eb-kurz-auswahl, .eb-schnellcheck, [data-eb-tp], .cro-scenarios")) return "hero";
    if (anchor.closest(".eb-calc-cards")) return "calc";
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

  function pickProfile() {
    var p = (location.pathname || "").toLowerCase();
    if (/waesche|trockner/.test(p)) return CALC_PROFILES.laundry;
    if (/thermostat|ventil|nachtabsenkung/.test(p)) return CALC_PROFILES.thermostat;
    if (/entfeuchter|feucht|schimmel|keller|lueften/.test(p)) return CALC_PROFILES.dehum;
    return CALC_PROFILES.heating;
  }

  function createCalcBlock(cards) {
    var wrap = document.createElement("div");
    wrap.className = "eb-calc-cards";
    wrap.setAttribute("data-calc-monetize", "1");

    var title = document.createElement("p");
    title.className = "eb-calc-cards-title";
    title.textContent = "Passende Stromspar-Alternative & Messzubehör zum Ergebnis";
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
    if (!container || container.querySelector('[data-calc-monetize="1"]')) return;
    if (container.hidden) return;
    var text = (container.textContent || "").trim();
    if (!text || text.length < 8) return;
    if (!/(?:€|EUR|kWh|Watt|Jahr|Monat|Tag)/i.test(text)) return;
    if (/Gib die Leistungsaufnahme vom Typenschild ein/i.test(text)) return;

    // If container is an inline <output>, mount inside its parent section right after <output>
    var host = container.tagName === "OUTPUT" ? container.parentElement || container : container;
    if (host.querySelector('[data-calc-monetize="1"]')) return;
    host.appendChild(createCalcBlock(pickProfile()));
  }

  function initCalculatorMonetization() {
    var lang = (document.documentElement.getAttribute("lang") || "").toLowerCase();
    if (lang && lang.indexOf("de") !== 0) return;

    var selectors = [
      "#result",
      "#hk-res",
      "#ir-ergebnis",
      ".winter-calculator [data-result]",
      "#laundry-check [data-results]",
      "#eb-heater-cost [data-result]",
      "#eb-heater-cost output",
      "#waerme-rechner [data-result]",
      "#waerme-rechner output",
      "#winter-stromkosten output",
    ];
    var containers = document.querySelectorAll(selectors.join(","));
    if (!containers.length) return;

    var checkAll = function () {
      for (var i = 0; i < containers.length; i++) {
        mountCalcCardsInContainer(containers[i]);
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

  function boot() {
    initCalculatorMonetization();
    initWinterCostShare();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
