/* EcoBack DACH — Single-Vertical Moisture, Dew-Point & 3-Year TCO Homepage Configurator + WebMCP
 * Strictly Zero-Storage (no Web Storage, no cookies, 100% UWG & PartnerNet compliant).
 */
(function () {
  "use strict";

  var TAG = "getecoback-21";
  var AMZ_CTA = "Auf Amazon.de prüfen *";

  var CASES = {
    keller: {
      subLabel: "Kellertemperatur & Abfluss vor Ort:",
      subs: [
        {
          id: "kalt",
          label: "Ungeheizt unter 12 °C",
          title: "Kalter Keller (< 12 °C): Adsorptions-Entfeuchter statt vereisendem Kompressor",
          text: "Unter 12 °C fällt ein 12-L-Kompressor auf rund 1,97 L/Tag und taut ständig ab. Ein Adsorptionsgerät hält konstanten Entzug ab 1 °C ohne Kältekreislauf.",
          mainPick: { slug: "dd8l-junior", badge: "Stufe 2 · Keller < 12 °C (Adsorption)", name: "Meaco DD8L Junior (inkl. Schlauch)", asin: "B085D9N28F" },
          accPick: { slug: "tp357", badge: "Stufe 1 · 7-Tage-Kellerminimum messen", name: "ThermoPro TP357 Bluetooth-Hygrometer", asin: "B093PT1NL1" },
          primaryHref: "/feuchte-entfeuchtung.html?zweck=keller_kalt&temp_c=10&rh=72&wand_c=8.5",
          primaryLabel: "Im 10-°C- & 3-Jahres-TCO-Rechner öffnen →",
          secondaryHref: "/guide/adsorptionsentfeuchter-vs-kompressor-keller.html",
          secondaryLabel: "Adsorption vs. Kompressor Duell",
        },
        {
          id: "warm",
          label: "Keller / Souterrain ab 15 °C",
          title: "Ab 15 °C Raumtemperatur: Kompressor mit Hygrostat halbiert die Stromkosten",
          text: "Ab 15–20 °C entzieht ein effizienter Kompressor pro Kilowattstunde rund doppelt so viel Wasser wie Adsorption (z. B. 8,5 L/Tag bei 216 W am Arete One 20L).",
          mainPick: { slug: "meaco-one-20", badge: "Stufe 2 · 4,8-L-Tank · 8,5 L/Tag @ 20 °C", name: "MeacoDry Arete One 20L", asin: "B093TK2M7F" },
          accPick: { slug: "tfa-305055", badge: "Stufe 1 · 55-%-Zielfeuchte überwachen", name: "TFA Thermo-Hygrometer 30.5055.01", asin: "B09T3K8HFN" },
          primaryHref: "/feuchte-entfeuchtung.html?zweck=wohnraum&temp_c=17&rh=68&wand_c=13",
          primaryLabel: "3-Jahres-Stromkosten live vergleichen →",
          secondaryHref: "/guide/trotec-ttk-32-e-vs-ttk-53-e-vs-ttk-66-e.html",
          secondaryLabel: "Trotec TTK 32 / 53 / 66 Vergleich",
        },
        {
          id: "ablauf",
          label: "Abfluss liegt höher als Gerät",
          title: "Kein Bodenablauf im Keller? Schwerkraft-Schlauch fördert niemals bergauf!",
          text: "Liegt das Waschbecken oder Kellerfenster über dem Schlauchstutzen, läuft ein normaler Drainageschlauch nicht ab — entweder Gerät erhöht sicher aufstellen oder Modell mit Kondensatpumpe nutzen.",
          mainPick: { slug: "meaco-one-20", badge: "Kompatibel mit optionaler Meaco-Pumpe", name: "MeacoDry Arete One 20L (4,8-L-Tank)", asin: "B093TK2M7F" },
          accPick: { slug: "trotec-schlauch-10mm", badge: "Stufe 3 · Für Bodenablauf mit Gefälle", name: "PVC-Kondensatschlauch 10 mm", skuQuery: "Trotec Kondensatschlauch 10mm TTK" },
          primaryHref: "/guide/luftentfeuchter-schlauch-anschliessen.html",
          primaryLabel: "Schlauch-Durchmesser & Pumpen-Check →",
          secondaryHref: "/guide/luftentfeuchter-keller.html",
          secondaryLabel: "Keller-Ratgeber lesen",
        },
      ],
    },
    fenster: {
      subLabel: "Beobachtung am Fenster wählen:",
      subs: [
        {
          id: "tauwasser",
          label: "Innenscheibe morgens nass",
          title: "Taupunkt unterschritten: 50–150 ml Schwitzwasser flüssig abziehen statt verdunsten",
          text: "Verdunstet das Tropfwasser tagsüber wieder in die Zimmerluft, kondensiert es in der nächsten Nacht erneut. Morgens in 60 Sekunden flüssig absaugen + 5 Min. Stoßlüften unterbricht den Kreislauf.",
          mainPick: { slug: "bosch-glassvac-set", badge: "Stufe 2 · Inkl. 133-mm- & 266-mm-Düse", name: "Bosch GlassVAC Set (06008B7000)", asin: "B079GW7H9V" },
          accPick: { slug: "tfa-305055", badge: "Stufe 1 · Morgenspitze der Raumfeuchte", name: "TFA Thermo-Hygrometer 30.5055.01", asin: "B09T3K8HFN" },
          primaryHref: "/guide/kaercher-wv-vs-bosch-glassvac-kondenswasser.html",
          primaryLabel: "Kärcher WV vs. Bosch GlassVAC Duell →",
          secondaryHref: "/guide/fenster-beschlagen-innen.html",
          secondaryLabel: "Scheiben-Taupunkt erklären",
        },
        {
          id: "gummi",
          label: "Schwarze Punkte am Fenstergummi",
          title: "DIN 4108-2 (80 % rF ab 12,6 °C): Mit 70–80 % Isopropanol reinigen — kein Speiseessig!",
          text: "Essig hinterlässt organische Nährstoffe und wird an Putz neutralisiert. Glattes Gummi mit 70–80 % Isopropylalkohol bei offenem Fenster abnehmen; Raumfeuchte dauerhaft unter 55 % rF halten.",
          mainPick: { slug: "tfa-305055", badge: "Stufe 1 · Kritische 55-%-Grenze prüfen", name: "TFA Thermo-Hygrometer 30.5055.01", asin: "B09T3K8HFN" },
          accPick: { slug: "bosch-glassvac-set", badge: "Stufe 2 · Glasrand morgens trockenziehen", name: "Bosch GlassVAC Akku-Fenstersauger", asin: "B079GW7H9V" },
          primaryHref: "/guide/schimmel-am-fenstergummi-entfernen.html",
          primaryLabel: "3-Schritte-Protokoll fürs Fenstergummi →",
          secondaryHref: "/feuchte-entfeuchtung.html?temp_c=20&rh=58&wand_c=11.5",
          secondaryLabel: "Oberflächenfeuchte live berechnen",
        },
        {
          id: "rollladen",
          label: "Kalter Rollladenkasten / Sturz",
          title: "Ungedämmter Rollladenkasten: Versteckte 11-°C-Wärmebrücke über dem Fenster",
          text: "Strömt feuchtwarme Zimmerluft durch Gurtschlitz oder Deckelfuge bzw. kühlt der Kastendeckel unter 12,6 °C aus, entstehen Stockflecken am Fenstersturz. Erst Zugluftfuge schließen & Feuchte senken.",
          mainPick: { slug: "tp357", badge: "Stufe 1 · 7-Tage-Kurve für Mietergespräch", name: "ThermoPro TP357 Bluetooth-Hygrometer", asin: "B093PT1NL1" },
          accPick: { slug: "tesamoll-p-profil", badge: "Stufe 3 · Revisionsdeckel-Fuge abdichten", name: "tesamoll P-Profil EPDM-Dichtung", asin: "B000QB00YE" },
          primaryHref: "/guide/kondenswasser-rollladenkasten-daemmen.html",
          primaryLabel: "Rollladenkasten-Diagnose öffnen →",
          secondaryHref: "/feuchte-entfeuchtung.html?temp_c=20&rh=55&wand_c=11",
          secondaryLabel: "Sturz-Taupunkt nachrechnen",
        },
      ],
    },
    waesche: {
      subLabel: "Wäschemenge & Trocknungsweg:",
      subs: [
        {
          id: "wohnung",
          label: "Wäscheständer im Zimmer (1–2 Pers.)",
          title: "2,0–2,5 Liter Wasser je Waschladung im geschlossenen Raum gezielt entziehen",
          text: "Ein 136-W-DC-Kompressor mit schwenkbarer Wäscheklappe trocknet eine Ladung im kleinen geschlossenen Zimmer meist mit 0,8–1,3 kWh Strom und hält die Wandfeuchte unter 55 %.",
          mainPick: { slug: "meaco-two-12", badge: "Stufe 2 · 136 W · DC-Wäscheklappe · ≤38 dB", name: "MeacoDry Arete Two 12L", asin: "B0D2Q8DF1M" },
          accPick: { slug: "pm-231-e", badge: "Stufe 3 · Echte kWh je Ladung messen", name: "Brennenstuhl Energiemessgerät PM 231 E", asin: "B007459MH6" },
          primaryHref: "/guide/meacodry-arete-two-vs-arete-one-vergleich.html?einsatz=waesche_wohnraum",
          primaryLabel: "Arete Two vs. Arete One Vergleich →",
          secondaryHref: "/waeschetrockner-oder-luftentfeuchter.html",
          secondaryLabel: "Kosten je Ladung berechnen",
        },
        {
          id: "vergleich",
          label: "Familienwäsche / Trockner vs. Entfeuchter",
          title: "Große Wäschemengen: 4,8-L-Tank (20L-Klasse) gegen Wärmepumpentrockner rechnen",
          text: "Bei zwei Ladungen am Wochenende verhindert der 4,8-L-Tank des Arete One 20L nächtliche Voll-Stopps. Im Wäschemodus Staubsieb statt H13-HEPA nutzen für maximalen Luftdurchsatz!",
          mainPick: { slug: "meaco-one-20", badge: "Stufe 2 · 4,8-L-Tank · 8,5 L/Tag @ 20 °C", name: "MeacoDry Arete One 20L", asin: "B093TK2M7F" },
          accPick: { slug: "pm-231-e", badge: "Stufe 3 · Trockner vs. Entfeuchter messen", name: "Brennenstuhl Energiemessgerät PM 231 E", asin: "B007459MH6" },
          primaryHref: "/waeschetrockner-oder-luftentfeuchter.html",
          primaryLabel: "Entfeuchter vs. Trockner Rechner →",
          secondaryHref: "/guide/meaco-arete-hepa-filter-wechselintervall-kosten.html?modell=nur_waesche_keller",
          secondaryLabel: "Staubsieb-Trick im Wäschemodus",
        },
      ],
    },
    faktencheck: {
      subLabel: "Was möchtest du vor dem Kauf gegenprüfen?",
      subs: [
        {
          id: "peltier",
          label: "Mini-Entfeuchter (25 W) & Granulat",
          title: "Physik-Faktencheck: Warum 25-Watt-Peltier-Boxen (~0,2 L/Tag) im Zimmer scheitern",
          text: "Virale Mini-Entfeuchter ohne Kältemittelkompressor sammeln im kühlen Winterzimmer oft unter 200 ml pro Tag und laufen ohne Hygrostat 24/7 durch. Granulat taugt nur für geschlossene Schränke (< 2 m³).",
          mainPick: { slug: "tfa-305055", badge: "Stufe 1 · Erst 3 Tage echte % rF messen", name: "TFA Thermo-Hygrometer 30.5055.01", asin: "B09T3K8HFN" },
          accPick: { slug: "meaco-two-12", badge: "Zum Vergleich: Echter 136-W-Kompressor (5,4 L/Tag)", name: "MeacoDry Arete Two 12L", asin: "B0D2Q8DF1M" },
          primaryHref: "/guide/mini-luftentfeuchter-peltier-granulat-faktencheck.html",
          primaryLabel: "Vollständigen Physik-Faktencheck lesen →",
          secondaryHref: "/feuchte-entfeuchtung.html",
          secondaryLabel: "12 echte Modelle vergleichen",
        },
        {
          id: "tco",
          label: "3-Jahres-Stromkosten (136 W vs. 270 W)",
          title: "3-Jahres-TCO bei 37 ct/kWh: Ein billiger 270-W-Kompressor kostet ~100 € mehr Strom",
          text: "Bei 675 aktiven Stunden pro Wintersaison summiert sich der Unterschied zwischen 136 W und 270 W in drei Jahren auf rund 270 kWh. Rechne deinen Tarif und deine Stunden vor dem Kauf exakt durch.",
          mainPick: { slug: "meaco-two-12", badge: "Niedrigste 20-°C-Last (136 W · ~275 kWh / 3 J.)", name: "MeacoDry Arete Two 12L", asin: "B0D2Q8DF1M" },
          accPick: { slug: "pm-231-e", badge: "Stufe 3 · Hygrostat-Taktung kontrollieren", name: "Brennenstuhl Energiemessgerät PM 231 E", asin: "B007459MH6" },
          primaryHref: "/feuchte-entfeuchtung.html?zweck=wohnraum&strom=0.37&stunden=6&tage=150",
          primaryLabel: "3-Jahres-TCO-Rechner starten →",
          secondaryHref: "/guide/comfee-mddf-16den7-vs-meaco-arete-vergleich.html",
          secondaryLabel: "Comfee MDDF vs. Meaco Arete",
        },
      ],
    },
  };

  function buildOfferCard(pick, slotName) {
    var card = document.createElement("div");
    card.className = "wh-pick-card";
    var badge = document.createElement("span");
    badge.className = "wh-pick-badge";
    badge.textContent = pick.badge;
    var name = document.createElement("strong");
    name.className = "wh-pick-name";
    name.textContent = pick.name;
    var a = document.createElement("a");
    a.className = "wh-pick-cta";
    a.target = "_blank";
    a.rel = "sponsored nofollow noopener";
    a.setAttribute("data-affiliate-event", "affiliate_outbound_click");
    a.setAttribute("data-slot", slotName);
    a.setAttribute("data-slug", pick.slug);
    if (pick.asin) {
      a.href = "https://www.amazon.de/dp/" + pick.asin + "?tag=" + TAG;
      a.textContent = AMZ_CTA;
    } else {
      a.href = "https://www.amazon.de/s?k=" + encodeURIComponent(pick.skuQuery) + "&tag=" + TAG;
      a.textContent = "Exakte Teilesuche (Amazon.de) *";
    }
    card.appendChild(badge);
    card.appendChild(name);
    card.appendChild(a);
    return card;
  }

  function initRouter() {
    var root = document.getElementById("winter-schnellwahl");
    var subRow = document.getElementById("wh-subchips");
    var out = document.getElementById("wh-router-out");
    if (!root || !out) return;
    var buttons = root.querySelectorAll("button[data-wh-case]");
    if (!buttons.length) return;

    var activeCase = "keller";
    var activeSub = "kalt";

    function renderSelection(caseKey, subId, updateUrl) {
      var group = CASES[caseKey];
      if (!group) return;
      activeCase = caseKey;
      var chosen = group.subs[0];
      for (var s = 0; s < group.subs.length; s++) {
        if (group.subs[s].id === subId) chosen = group.subs[s];
      }
      activeSub = chosen.id;

      for (var i = 0; i < buttons.length; i++) {
        buttons[i].setAttribute("aria-pressed", buttons[i].getAttribute("data-wh-case") === caseKey ? "true" : "false");
      }

      if (subRow) {
        subRow.textContent = "";
        var lbl = document.createElement("span");
        lbl.className = "wh-subchip-label";
        lbl.textContent = group.subLabel;
        subRow.appendChild(lbl);
        for (var k = 0; k < group.subs.length; k++) {
          (function (subItem) {
            var b = document.createElement("button");
            b.type = "button";
            b.className = "wh-subchip";
            b.setAttribute("aria-pressed", subItem.id === activeSub ? "true" : "false");
            b.textContent = subItem.label;
            b.addEventListener("click", function () {
              renderSelection(activeCase, subItem.id, true);
            });
            subRow.appendChild(b);
          })(group.subs[k]);
        }
        subRow.hidden = false;
      }

      out.textContent = "";
      var h = document.createElement("h3");
      h.textContent = chosen.title;
      var p = document.createElement("p");
      p.textContent = chosen.text;
      out.appendChild(h);
      out.appendChild(p);

      var picksWrap = document.createElement("div");
      picksWrap.className = "wh-picks-wrap";
      var adKicker = document.createElement("small");
      adKicker.className = "wh-picks-kicker";
      adKicker.textContent = "Anzeige · Geprüfte 2-Stufen-Kombination (Messen + Lösung) auf Amazon.de (*):";
      picksWrap.appendChild(adKicker);

      var picksGrid = document.createElement("div");
      picksGrid.className = "wh-picks-grid";
      if (chosen.accPick) picksGrid.appendChild(buildOfferCard(chosen.accPick, "inline"));
      if (chosen.mainPick) picksGrid.appendChild(buildOfferCard(chosen.mainPick, "hero"));
      picksWrap.appendChild(picksGrid);
      out.appendChild(picksWrap);

      var actions = document.createElement("div");
      actions.className = "wh-router-actions";
      var a1 = document.createElement("a");
      a1.className = "wh-btn-primary";
      a1.href = chosen.primaryHref;
      a1.textContent = chosen.primaryLabel;
      var a2 = document.createElement("a");
      a2.className = "wh-btn-secondary";
      a2.href = chosen.secondaryHref;
      a2.textContent = chosen.secondaryLabel;
      actions.appendChild(a1);
      actions.appendChild(a2);
      out.appendChild(actions);
      out.hidden = false;

      if (updateUrl && window.history && history.replaceState) {
        var u = new URL(window.location.href);
        u.searchParams.set("fall", activeCase);
        u.searchParams.set("sub", activeSub);
        history.replaceState(null, "", u.pathname + u.search + u.hash);
      }
    }

    for (var j = 0; j < buttons.length; j++) {
      buttons[j].addEventListener("click", function (ev) {
        var c = ev.currentTarget.getAttribute("data-wh-case");
        if (CASES[c]) renderSelection(c, CASES[c].subs[0].id, true);
      });
    }

    try {
      var qs = new URLSearchParams(window.location.search);
      var qCase = qs.get("fall");
      var qSub = qs.get("sub");
      if (qCase && CASES[qCase]) {
        renderSelection(qCase, qSub || CASES[qCase].subs[0].id, false);
        return;
      }
    } catch (_e) {}
    renderSelection("keller", "kalt", false);
  }

  function initLivePulse() {
    var pulse = document.getElementById("wh-pulse");
    if (!pulse || typeof fetch !== "function") return;
    var dewSlot = pulse.querySelector("[data-pulse-dew]");
    var stromSlot = pulse.querySelector("[data-pulse-strom]");
    var fmt = new Intl.NumberFormat("de-DE", { maximumFractionDigits: 1 });

    if (dewSlot) {
      fetch("/api/feuchte")
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) {
          if (!d || !d.ok || !Number.isFinite(d.dew)) return;
          if (["Berlin", "Frankfurt", "München"].indexOf(d.region) < 0) return;
          dewSlot.textContent = "";
          var strong = document.createElement("strong");
          strong.textContent = "Live-Außentaupunkt (" + d.region + "): " + fmt.format(d.dew) + " °C · ";
          var link = document.createElement("a");
          link.href = "/feuchte-entfeuchtung.html";
          link.textContent = "Mit deiner Fenster-/Wandtemperatur abgleichen →";
          dewSlot.appendChild(strong);
          dewSlot.appendChild(link);
        })
        .catch(function () {});
    }

    if (stromSlot) {
      fetch("/api/strom")
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) {
          if (!d || !d.ok || !Array.isArray(d.hours) || !d.hours.length) return;
          var nowH;
          try {
            nowH = Number(new Intl.DateTimeFormat("de-DE", { hour: "numeric", hour12: false, timeZone: "Europe/Berlin" }).format(new Date()));
          } catch (_e) {
            nowH = new Date().getHours();
          }
          var cur = null, minCt = Infinity, maxCt = -Infinity;
          for (var i = 0; i < d.hours.length; i++) {
            var item = d.hours[i];
            if (!item || !Number.isFinite(item.ct)) continue;
            if (item.ct < minCt) minCt = item.ct;
            if (item.ct > maxCt) maxCt = item.ct;
            if (item.h === nowH) cur = item.ct;
          }
          if (!Number.isFinite(cur)) cur = d.hours[0].ct;
          if (!Number.isFinite(cur)) return;
          stromSlot.textContent = "";
          var strong = document.createElement("strong");
          var spanText = Number.isFinite(minCt) && Number.isFinite(maxCt)
            ? " (" + fmt.format(minCt) + "–" + fmt.format(maxCt) + " ct)"
            : "";
          strong.textContent = "EPEX-Börsenstrom: " + fmt.format(cur) + " ct/kWh netto" + spanText + " · ";
          var link = document.createElement("a");
          link.href = "/feuchte-entfeuchtung.html#fw-tco-h";
          link.textContent = "3-Jahres-Entfeuchter-TCO berechnen →";
          stromSlot.appendChild(strong);
          stromSlot.appendChild(link);
        })
        .catch(function () {});
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () {
      initRouter();
      initLivePulse();
    });
  } else {
    initRouter();
    initLivePulse();
  }
})();
