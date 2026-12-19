/* EcoBack DACH — Single-Vertical Moisture, Dew-Point & 3-Year TCO Homepage Configurator
 * Strictly Zero-Storage (no Web Storage, no cookies, 100% UWG & PartnerNet compliant).
 */
(function () {
  "use strict";

  var TAG = "getecoback-21";
  var AMZ_CTA = "Auf Amazon.de prüfen ↗ *";
  var AMZ_SUB = "Anzeige · Live-Preis & Verfügbarkeit bei Amazon.de";

  var CASES = {
    keller: {
      subLabel: "Kellertemperatur & Abfluss vor Ort:",
      subs: [
        {
          id: "kalt",
          label: "Ungeheizt unter 12 °C",
          title: "Kalter Keller (< 12 °C): Adsorptions-Entfeuchter statt vereisendem Kompressor",
          text: "Unter 12 °C fällt ein 12-L-Kompressor auf rund 1,97 L/Tag und taut ständig ab. Ein Adsorptionsgerät hält konstanten Entzug ab 1 °C ohne Kältekreislauf.",
          mainPick: {
            slug: "dd8l-junior",
            badge: "Empfohlene Bauart · Keller < 12 °C (Adsorption)",
            name: "Meaco DD8L Junior (inkl. Schlauch)",
            specs: ["ca. 8,0 L/Tag bei 5–12 °C", "330 / 650 W", "Ab 1 °C ohne Vereisung", "2,0-L-Tank + Schlauch"],
            asin: "B085D9N28F",
          },
          comboTip: {
            slug: "tp357",
            prefix: "💡 Kombi-Tipp für denselben Warenkorb: ",
            body: "Min/Max-Hygrometer (ThermoPro TP357) gleich mitbestellen, um die 50–55 % Zielfeuchte & 7-Tage-Tiefsttemperatur zu prüfen",
            linkLabel: "ThermoPro TP357 prüfen ↗ *",
            asin: "B093PT1NL1",
          },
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
          mainPick: {
            slug: "meaco-one-20",
            badge: "Empfohlene Bauart · Keller ≥ 15 °C (4,8-L-Tank)",
            name: "MeacoDry Arete One 20L",
            specs: ["8,50 L/Tag @ 20 °C", "3,40 L/Tag @ 10 °C", "216 W · ≤ 40 dB(A)", "4,8-L-Tank + Ablauf"],
            asin: "B093TK2M7F",
          },
          comboTip: {
            slug: "tfa-305055",
            prefix: "💡 Kombi-Tipp für denselben Warenkorb: ",
            body: "Min/Max-Hygrometer (TFA 30.5055.01) gleich mitbestellen, um die 50–55 % Zielfeuchte an der Außenwand zu prüfen",
            linkLabel: "TFA 30.5055.01 prüfen ↗ *",
            asin: "B09T3K8HFN",
          },
          primaryHref: "/feuchte-entfeuchtung.html?zweck=wohnraum&temp_c=17&rh=68&wand_c=13",
          primaryLabel: "3-Jahres-Stromkosten live vergleichen →",
          secondaryHref: "/guide/trotec-ttk-32-e-vs-ttk-53-e-vs-ttk-66-e.html",
          secondaryLabel: "Trotec TTK 32 / 53 / 66 Vergleich",
        },
        {
          id: "ablauf",
          label: "Abfluss liegt höher als Gerät",
          title: "Kein Bodenablauf im Keller? Schwerkraft-Schlauch fördert niemals bergauf!",
          text: "Liegt das Waschbecken oder Kellerfenster über dem Schlauchstutzen, läuft ein normaler Drainageschlauch nicht ab — entweder Gerät erhöht sicher aufstellen oder Modell mit großem Tank / optionaler Pumpe nutzen.",
          mainPick: {
            slug: "meaco-one-20",
            badge: "Großer Tank & kompatibel mit optionaler Meaco-Pumpe",
            name: "MeacoDry Arete One 20L (4,8-L-Tank)",
            specs: ["4,8-L-Tank (seltener leeren)", "8,50 L/Tag @ 20 °C", "3,40 L/Tag @ 10 °C", "216 W · Hygrostat"],
            asin: "B093TK2M7F",
          },
          comboTip: {
            slug: "trotec-schlauch-10mm",
            prefix: "💡 Kombi-Tipp bei vorhandenem Bodenablauf mit Gefälle: ",
            body: "Passenden PVC-Kondensatschlauch (10 mm) für den Dauerbetrieb direkt mitbestellen",
            linkLabel: "10-mm-Schlauch suchen ↗ *",
            skuQuery: "Trotec Kondensatschlauch 10mm TTK",
          },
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
          mainPick: {
            slug: "bosch-glassvac-set",
            badge: "Sofort-Lösung · Morgendliches Kondenswasser",
            name: "Bosch GlassVAC Set (06008B7000)",
            specs: ["133-mm- & 266-mm-Düse", "Passt in schmale Sprossen", "Zieht Wasser streifenfrei ab"],
            asin: "B079GW7H9V",
          },
          comboTip: {
            slug: "tfa-305055",
            prefix: "💡 Kombi-Tipp für denselben Warenkorb: ",
            body: "Min/Max-Hygrometer (TFA 30.5055.01) gleich mitbestellen, um die 50–55 % Zielfeuchte am Morgen zu überwachen",
            linkLabel: "TFA 30.5055.01 prüfen ↗ *",
            asin: "B09T3K8HFN",
          },
          primaryHref: "/guide/kaercher-wv-vs-bosch-glassvac-kondenswasser.html",
          primaryLabel: "Kärcher WV vs. Bosch GlassVAC Duell →",
          secondaryHref: "/guide/fenster-beschlagen-innen.html",
          secondaryLabel: "Scheiben-Taupunkt erklären",
        },
        {
          id: "gummi",
          label: "Schwarze Punkte am Fenstergummi",
          title: "DIN 4108-2 (80 % rF ab 12,6 °C): Mit 70–80 % Isopropanol reinigen — kein Speiseessig!",
          text: "Essig hinterlässt organische Nährstoffe und wird an Putz neutralisiert. Glattes Gummi mit 70–80 % Isopropylalkohol abnehmen, Glasrand morgens trockenziehen und Raumfeuchte unter 55 % rF halten.",
          mainPick: {
            slug: "meaco-two-12",
            badge: "Dauer-Lösung · Hält Raumfeuchte unter 55 % rF",
            name: "MeacoDry Arete Two 12L",
            specs: ["5,40 L/Tag @ 20 °C", "136 W · ≤ 38 dB(A)", "Hygrostat-Automatik", "2,5-L-Tank"],
            asin: "B0D2Q8DF1M",
          },
          comboTip: {
            slug: "tfa-305055",
            prefix: "💡 Kombi-Tipp für denselben Warenkorb: ",
            body: "Min/Max-Hygrometer (TFA 30.5055.01) gleich mitbestellen, um die kritische 55-%-Grenze am Fenster zu prüfen",
            linkLabel: "TFA 30.5055.01 prüfen ↗ *",
            asin: "B09T3K8HFN",
          },
          primaryHref: "/guide/schimmel-am-fenstergummi-entfernen.html",
          primaryLabel: "3-Schritte-Protokoll fürs Fenstergummi →",
          secondaryHref: "/feuchte-entfeuchtung.html?temp_c=20&rh=58&wand_c=11.5",
          secondaryLabel: "Oberflächenfeuchte live berechnen",
        },
        {
          id: "rollladen",
          label: "Kalter Rollladenkasten / Sturz",
          title: "Ungedämmter Rollladenkasten: Versteckte 11-°C-Wärmebrücke über dem Fenster",
          text: "Strömt feuchtwarme Zimmerluft durch Gurtschlitz oder Deckelfuge bzw. kühlt der Kastendeckel unter 12,6 °C aus, entstehen Stockflecken am Fenstersturz. Zugluftfuge schließen & Raumfeuchte unter 55 % halten.",
          mainPick: {
            slug: "meaco-two-12",
            badge: "Wärmebrücke entschärfen · Raumfeuchte < 55 % rF",
            name: "MeacoDry Arete Two 12L",
            specs: ["5,40 L/Tag @ 20 °C", "1,97 L/Tag @ 10 °C", "136 W · ≤ 38 dB(A)", "Hygrostat + App"],
            asin: "B0D2Q8DF1M",
          },
          comboTip: {
            slug: "tp357",
            prefix: "💡 Kombi-Tipp für denselben Warenkorb: ",
            body: "Bluetooth-Hygrometer (ThermoPro TP357) mitbestellen, um die 7-Tage-Feuchtekurve am Sturz für das Mietergespräch zu belegen",
            linkLabel: "ThermoPro TP357 prüfen ↗ *",
            asin: "B093PT1NL1",
          },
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
          mainPick: {
            slug: "meaco-two-12",
            badge: "Empfohlene Bauart · Wohnraum & Wäsche (136 W)",
            name: "MeacoDry Arete Two 12L",
            specs: ["5,40 L/Tag @ 20 °C", "1,97 L/Tag @ 10 °C", "136 W · ≤ 38 dB(A)", "DC-Wäscheklappe"],
            asin: "B0D2Q8DF1M",
          },
          comboTip: {
            slug: "pm-231-e",
            prefix: "💡 Kombi-Tipp für denselben Warenkorb: ",
            body: "Steckdosen-Messgerät (Brennenstuhl PM 231 E) mitbestellen, um die echten kWh je Waschladung direkt abzulesen",
            linkLabel: "Brennenstuhl PM 231 E prüfen ↗ *",
            asin: "B007459MH6",
          },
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
          mainPick: {
            slug: "meaco-one-20",
            badge: "Empfohlene Bauart · Große Wäscheladungen (4,8-L-Tank)",
            name: "MeacoDry Arete One 20L",
            specs: ["8,50 L/Tag @ 20 °C", "3,40 L/Tag @ 10 °C", "216 W · ≤ 40 dB(A)", "4,8-L-Tank"],
            asin: "B093TK2M7F",
          },
          comboTip: {
            slug: "pm-231-e",
            prefix: "💡 Kombi-Tipp für denselben Warenkorb: ",
            body: "Energiemessgerät (Brennenstuhl PM 231 E) mitbestellen, um Entfeuchter vs. Trockner an derselben Steckdose zu messen",
            linkLabel: "Brennenstuhl PM 231 E prüfen ↗ *",
            asin: "B007459MH6",
          },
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
          text: "Virale Mini-Entfeuchter ohne Kältemittelkompressor sammeln im kühlen Winterzimmer oft unter 200 ml pro Tag und laufen ohne Hygrostat 24/7 durch. Ein echter 136-W-Kompressor entzieht rund das 25-Fache.",
          mainPick: {
            slug: "meaco-two-12",
            badge: "Echter Kompressor · 25× mehr Entzug als Mini-Peltier",
            name: "MeacoDry Arete Two 12L",
            specs: ["5,40 L/Tag @ 20 °C", "1,97 L/Tag @ 10 °C", "136 W mit Hygrostat", "≤ 38 dB(A)"],
            asin: "B0D2Q8DF1M",
          },
          comboTip: {
            slug: "tfa-305055",
            prefix: "💡 Kombi-Tipp für denselben Warenkorb: ",
            body: "Min/Max-Hygrometer (TFA 30.5055.01) mitbestellen, um vor dem Dauerbetrieb die reale Raumfeuchte (50–55 % Ziel) zu prüfen",
            linkLabel: "TFA 30.5055.01 prüfen ↗ *",
            asin: "B09T3K8HFN",
          },
          primaryHref: "/guide/mini-luftentfeuchter-peltier-granulat-faktencheck.html",
          primaryLabel: "Vollständigen Physik-Faktencheck lesen →",
          secondaryHref: "/feuchte-entfeuchtung.html",
          secondaryLabel: "12 echte Modelle vergleichen",
        },
        {
          id: "tco",
          label: "3-Jahres-Stromkosten (136 W vs. 270 W)",
          title: "3-Jahres-TCO bei 37 ct/kWh: Ein billiger 270-W-Kompressor kostet deutlich mehr Strom",
          text: "Bei 675 aktiven Stunden pro Wintersaison summiert sich der Unterschied zwischen 136 W und 270 W in drei Jahren auf rund 270 kWh. Rechne deinen Tarif und deine Stunden vor dem Kauf exakt durch.",
          mainPick: {
            slug: "meaco-two-12",
            badge: "Niedrigste 20-°C-Last · ~275 kWh über 3 Winter",
            name: "MeacoDry Arete Two 12L",
            specs: ["136 W @ 20 °C", "5,40 L/Tag @ 20 °C", "1,97 L/Tag @ 10 °C", "2,5-L-Tank"],
            asin: "B0D2Q8DF1M",
          },
          comboTip: {
            slug: "pm-231-e",
            prefix: "💡 Kombi-Tipp für denselben Warenkorb: ",
            body: "Steckdosen-Leistungsmesser (Brennenstuhl PM 231 E) gleich mitbestellen, um die echte Hygrostat-Taktung in kWh zu prüfen",
            linkLabel: "Brennenstuhl PM 231 E prüfen ↗ *",
            asin: "B007459MH6",
          },
          primaryHref: "/feuchte-entfeuchtung.html?zweck=wohnraum&strom=0.37&stunden=6&tage=150",
          primaryLabel: "3-Jahres-TCO-Rechner starten →",
          secondaryHref: "/guide/comfee-mddf-16den7-vs-meaco-arete-vergleich.html",
          secondaryLabel: "Comfee MDDF vs. Meaco Arete",
        },
      ],
    },
  };

  function amazonHref(pick) {
    if (pick.asin) {
      return "https://www.amazon.de/dp/" + pick.asin + "?tag=" + TAG;
    }
    return "https://www.amazon.de/s?k=" + encodeURIComponent(pick.skuQuery) + "&tag=" + TAG;
  }

  function buildMainDeviceCard(pick) {
    var card = document.createElement("div");
    card.className = "wh-pick-main";

    var head = document.createElement("div");
    head.className = "wh-pick-main-head";

    var badge = document.createElement("span");
    badge.className = "wh-pick-badge";
    badge.textContent = pick.badge;

    var name = document.createElement("strong");
    name.className = "wh-pick-name";
    name.setAttribute("lang", "de");
    name.textContent = pick.name;

    head.appendChild(badge);
    head.appendChild(name);
    card.appendChild(head);

    if (pick.specs && pick.specs.length) {
      var specRow = document.createElement("div");
      specRow.className = "wh-pick-specs";
      for (var i = 0; i < pick.specs.length; i++) {
        var pill = document.createElement("span");
        pill.className = "wh-spec-pill";
        pill.textContent = pick.specs[i];
        specRow.appendChild(pill);
      }
      card.appendChild(specRow);
    }

    var ctaWrap = document.createElement("div");
    ctaWrap.className = "wh-amz-wrap";

    var a = document.createElement("a");
    a.className = "wh-amz-cta";
    a.href = amazonHref(pick);
    a.target = "_blank";
    a.rel = "sponsored nofollow noopener";
    a.setAttribute("data-affiliate-event", "affiliate_outbound_click");
    a.setAttribute("data-store-tag", TAG);
    a.setAttribute("data-slot", "hero");
    a.setAttribute("data-amz-slot", "home_router_main");
    a.setAttribute("data-slug", pick.slug);
    a.setAttribute("aria-label", AMZ_CTA + " – " + pick.name);
    a.textContent = AMZ_CTA;

    var note = document.createElement("small");
    note.className = "wh-amz-note";
    note.textContent = AMZ_SUB;

    ctaWrap.appendChild(a);
    ctaWrap.appendChild(note);
    card.appendChild(ctaWrap);
    return card;
  }

  function buildComboTipStrip(combo) {
    var box = document.createElement("div");
    box.className = "wh-combo-tip";

    var text = document.createElement("p");
    text.className = "wh-combo-text";
    var strong = document.createElement("strong");
    strong.textContent = combo.prefix;
    text.appendChild(strong);
    text.appendChild(document.createTextNode(combo.body + " →"));

    var action = document.createElement("div");
    action.className = "wh-combo-action";

    var a = document.createElement("a");
    a.className = "wh-combo-link";
    a.href = amazonHref(combo);
    a.target = "_blank";
    a.rel = "sponsored nofollow noopener";
    a.setAttribute("data-affiliate-event", "affiliate_outbound_click");
    a.setAttribute("data-store-tag", TAG);
    a.setAttribute("data-slot", "inline");
    a.setAttribute("data-amz-slot", "home_router_combo");
    a.setAttribute("data-slug", combo.slug);
    a.textContent = combo.linkLabel;

    var ad = document.createElement("small");
    ad.className = "wh-combo-ad";
    ad.textContent = "Anzeige · Amazon.de";

    action.appendChild(a);
    action.appendChild(ad);
    box.appendChild(text);
    box.appendChild(action);
    return box;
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
      if (chosen.mainPick) picksWrap.appendChild(buildMainDeviceCard(chosen.mainPick));
      if (chosen.comboTip) picksWrap.appendChild(buildComboTipStrip(chosen.comboTip));
      out.appendChild(picksWrap);

      var actions = document.createElement("div");
      actions.className = "wh-router-actions";
      var a1 = document.createElement("a");
      a1.className = "wh-btn-secondary";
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

  function initDiagramZoom() {
    var triggers = document.querySelectorAll("[data-diag-zoom]");
    if (!triggers.length || typeof HTMLDialogElement === "undefined") return;
    var dialog = document.getElementById("wh-diag-dialog");
    if (!dialog) {
      dialog = document.createElement("dialog");
      dialog.id = "wh-diag-dialog";
      dialog.className = "wh-diag-dialog";
      var head = document.createElement("div");
      head.className = "wh-diag-dialog-head";
      var title = document.createElement("strong");
      title.id = "wh-diag-dialog-title";
      var closeBtn = document.createElement("button");
      closeBtn.type = "button";
      closeBtn.className = "wh-diag-dialog-close";
      closeBtn.setAttribute("aria-label", "Ansicht schließen");
      closeBtn.textContent = "Schließen ×";
      closeBtn.addEventListener("click", function () { dialog.close(); });
      head.appendChild(title);
      head.appendChild(closeBtn);
      var body = document.createElement("div");
      body.className = "wh-diag-dialog-body";
      var img = document.createElement("img");
      img.id = "wh-diag-dialog-img";
      img.alt = "";
      body.appendChild(img);
      dialog.appendChild(head);
      dialog.appendChild(body);
      dialog.addEventListener("click", function (ev) {
        if (ev.target === dialog) dialog.close();
      });
      document.body.appendChild(dialog);
    }

    for (var i = 0; i < triggers.length; i++) {
      triggers[i].addEventListener("click", function (ev) {
        var btn = ev.currentTarget;
        var card = btn.closest(".wh-diag-card");
        var srcImg = card ? card.querySelector("img") : null;
        if (!srcImg) return;
        var dImg = document.getElementById("wh-diag-dialog-img");
        var dTitle = document.getElementById("wh-diag-dialog-title");
        if (dImg) {
          dImg.src = srcImg.getAttribute("src") || "";
          dImg.alt = srcImg.getAttribute("alt") || "";
        }
        if (dTitle) {
          dTitle.textContent = btn.getAttribute("data-diag-title") || srcImg.getAttribute("alt") || "Grafik";
        }
        if (typeof dialog.showModal === "function") dialog.showModal();
      });
    }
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

  function boot() {
    initRouter();
    initDiagramZoom();
    initLivePulse();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
