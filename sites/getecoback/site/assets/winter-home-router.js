/* EcoBack DE — Homepage 2-Step 30s Decision Configurator & Live Dew-Point / EPEX Pulse
 * Strictly Zero-Storage (no Web Storage, no cookies, 100% UWG & PartnerNet compliant).
 */
(function () {
  "use strict";

  var TAG = "getecoback-21";
  var AMZ_CTA = "Auf Amazon.de prüfen *";

  var CASES = {
    keller: {
      subLabel: "Kellertemperatur wählen:",
      subs: [
        {
          id: "kalt",
          label: "Ungeheizt unter 12 °C",
          title: "Kalter Keller (< 12 °C): Adsorptions-Entfeuchter statt vereisendem Kompressor",
          text: "Unter 12 °C fällt ein 12-L-Kompressor auf ~1,97 L/Tag und taut ständig ab. Ein Adsorptionsgerät hält ~8 L/Tag ohne Kältekreislauf.",
          mainPick: { slug: "dd8l-junior", badge: "Kalter Keller ab 5 °C (Adsorption)", name: "Meaco DD8L Junior", asin: "B085D9N28F" },
          accPick: { slug: "tp357", badge: "Mitprüfen: Keller-Temperaturverlauf", name: "ThermoPro TP357 Bluetooth-Hygrometer", asin: "B093PT1NL1" },
          primaryHref: "/guide/luftentfeuchter-vereist-im-keller.html?kellertemp=unter10",
          primaryLabel: "Kälte-Kennlinie & Ablauf prüfen →",
          secondaryHref: "/guide/luftentfeuchter-keller.html",
          secondaryLabel: "Keller-Rechner öffnen",
        },
        {
          id: "warm",
          label: "Beheizt / ab 15 °C",
          title: "Keller oder Wohnraum ab 15 °C: Sparsamer Kompressor mit Hygrostat",
          text: "Ab 15–20 °C arbeitet ein Kompressor pro Liter deutlich stromsparender (z. B. 5,40 L/Tag bei nur 136 W am MeacoDry Arete Two 12L).",
          mainPick: { slug: "meaco-two-12", badge: "136 W · 5,40 L/Tag bei 20 °C / 60 % rF", name: "MeacoDry Arete Two 12L", asin: "B0D2Q8DF1M" },
          accPick: { slug: "tfa-305055", badge: "Mitprüfen: 60-%-Schwelle kontrollieren", name: "TFA Thermo-Hygrometer 30.5055.01", asin: "B09T3K8HFN" },
          primaryHref: "/guide/luftentfeuchter-ratgeber.html#eb-moisture-choice",
          primaryLabel: "10 °C / 20 °C Modelle vergleichen →",
          secondaryHref: "/guide/luftentfeuchter-schlauch-anschliessen.html",
          secondaryLabel: "Schlauch-Gefälle prüfen",
        },
      ],
    },
    thermostat: {
      subLabel: "Vorhandenes Ventil / Router wählen:",
      subs: [
        {
          id: "fritz-m30",
          label: "FRITZ!Box vorhanden (M30 / RA)",
          title: "FRITZ!Box im Haus: DECT-ULE Thermostat ohne zusätzliche Smart-Home-Bridge",
          text: "Auf M30 × 1,5 mm Gewinde direkt aufschrauben. Sitzt ein glattes 23-mm-Danfoss-RA-Ventil am Heizkörper, sorgt ein Messing-Adapter für festen Sitz ohne Batteriefraß.",
          mainPick: { slug: "fritz-302", badge: "DECT ULE direkt an FRITZ!Box · E-Paper", name: "FRITZ!Smart Thermo 302", asin: "B0G2T5J493" },
          accPick: { slug: "danfoss-adapter-set", badge: "Fehlkauf-Schutz bei Danfoss-Ventil", name: "Massiver Messing-Adapter Danfoss RA → M30", asin: "B0H9Y22N91" },
          primaryHref: "/guide/danfoss-ventil-adapter-erkennen.html",
          primaryLabel: "Ventil in 60 Sek. per Maß bestimmen →",
          secondaryHref: "/guide/smarte-heizkoerperthermostate-lohnen-sich.html#thermostat-start",
          secondaryLabel: "Alle Systeme vergleichen",
        },
        {
          id: "matter",
          label: "Ohne FRITZ!Box (Matter / Thread)",
          title: "Herstellerübergreifend (Apple Home / Google / Alexa): Matter-over-Thread Starter",
          text: "Das tado° X Starter Kit bringt Bridge X und 6 Ventiladapter (Danfoss RA, RAV inkl. Stiftverlängerung, RAVL) im Karton mit — RTL-Fußbodenventile vorher ausschließen.",
          mainPick: { slug: "tado-x-starter", badge: "Matter/Thread inkl. Bridge X & 6 Adaptern", name: "tado° Thermostat X Starter Kit", asin: "B0CWPHPNFG" },
          accPick: { slug: "danfoss-adapter-set", badge: "Optional für straffen Metallsitz (RA)", name: "Messing-Ventiladapter Danfoss RA → M30", asin: "B0H9Y22N91" },
          primaryHref: "/guide/smarte-heizkoerperthermostate-lohnen-sich.html#thermostat-start",
          primaryLabel: "Ventil- & Bridge-Check öffnen →",
          secondaryHref: "/guide/danfoss-ventil-adapter-erkennen.html?flansch=rav34",
          secondaryLabel: "Danfoss RA / RAV / RAVL Maße",
        },
      ],
    },
    ersatzteil: {
      subLabel: "Gerätefamilie wählen:",
      subs: [
        {
          id: "miele",
          label: "Miele Staubsauger (C1/C2/C3/Guard)",
          title: "Miele-Typenschild prüfen: Complete C2 braucht GN, Compact C2 braucht FJM!",
          text: "Dreh den Sauger vor der Bestellung um: Complete C2/C3 = GN (12421170), Compact C1/C2 = FJM (12421180), neue Guard S1/L1 = TU (12557060), Guard M1 = CO.",
          mainPick: { slug: "bosch-bgbs2ba1p-alt", badge: "Geprüftes Luftreiniger-Originalteil", name: "Levoit Core 300S / Miele & Kärcher Katalog", skuQuery: "Miele HyClean Pure GN 12421170 Staubsaugerbeutel" },
          accPick: { slug: "miele-fjm-12421180", badge: "Für Compact C1 / Compact C2 (Rot)", name: "Miele HyClean Pure FJM (12421180)", skuQuery: "Miele HyClean Pure FJM 12421180 Staubsaugerbeutel" },
          primaryHref: "/guide/miele-staubsaugerbeutel-gn-oder-fjm.html",
          primaryLabel: "Miele GN / FJM / TU Interaktiv-Check →",
          secondaryHref: "/produkte/bodenstaubsauger.html",
          secondaryLabel: "Bodenstaubsauger-Vergleich",
        },
        {
          id: "kaercher-kaffee",
          label: "Kärcher SC/WD & Kaffeevollautomat",
          title: "Exakte 8-stellige Gerätenummer bzw. E-Nummer vor dem Teilekauf abgleichen",
          text: "Kärcher SC 3 (2.863-018.0) vs. SC 1 (2.863-104.0), WD 3 (KFI 357) vs. WD 4 (KFI 487) sowie AquaClean CA6903/10 vs. Intenza 17008835 / DLSC002.",
          mainPick: { slug: "kaercher-28630180", badge: "Für SC 3 EasyFix (1.513-650.0)", name: "Kärcher Entkalkungskartusche 2.863-018.0", skuQuery: "Kärcher Entkalkungskartusche 2.863-018.0" },
          accPick: { slug: "philips-ca6903", badge: "Für Philips EP2220 / AquaClean-Tanks", name: "Philips AquaClean CA6903/10 Filter", skuQuery: "Philips AquaClean CA6903/10 Wasserfilter" },
          primaryHref: "/guide/kaercher-sc3-sc1-entkalkungskartusche.html",
          primaryLabel: "Kärcher Kartuschen-Check →",
          secondaryHref: "/guide/kaffeevollautomat-wasserfilter-zuordnung.html",
          secondaryLabel: "Kaffee-Wasserfilter-Check",
        },
      ],
    },
    waesche: {
      subLabel: "Stellplatz & Wohnsituation:",
      subs: [
        {
          id: "wohnung",
          label: "Wäscheständer in kleiner Wohnung",
          title: "Wäsche im geschlossenen Zimmer trocknen: ~0,8–1,4 kWh im Wäschemodus",
          text: "Eine Waschladung gibt ~2 Liter Wasser in die Raumluft ab. Ein leiser Kompressor-Entfeuchter hält den Raum unter der 60-%-Schimmelschwelle bei ~30–45 Cent Strom pro Ladung.",
          mainPick: { slug: "meaco-two-12", badge: "Wäschemodus · 136 W bei 20 °C / 60 % rF", name: "MeacoDry Arete Two 12L", asin: "B0D2Q8DF1M" },
          accPick: { slug: "pm-231-e", badge: "Mitprüfen: kWh pro Ladung nachmessen", name: "Brennenstuhl Energiemessgerät PM 231 E", asin: "B007459MH6" },
          primaryHref: "/waeschetrockner-oder-luftentfeuchter.html",
          primaryLabel: "Wäsche-Stromkosten-Rechner öffnen →",
          secondaryHref: "/produkte/waeschetrockner.html",
          secondaryLabel: "Wärmepumpentrockner vergleichen",
        },
        {
          id: "trockner",
          label: "60-cm-Stellplatz / Wasch-Trocken-Säule",
          title: "Wärmepumpentrockner oder Wasch-Trocken-Säule (WTZ27400 vs. WTZ27410)",
          text: "Spart den Wäscheständer im Wohnraum (~1,3–1,9 kWh/Ladung). Bei Montage auf einer 60-cm-Bosch-Waschmaschine vorher Plattentiefe (> 55 cm) und Rahmen prüfen.",
          mainPick: { slug: "bosch-wqg235d00", badge: "8 kg Serie 6 Wärmepumpentrockner", name: "Bosch WQG235D00 Wärmepumpentrockner", asin: "B0BK547HL7" },
          accPick: { slug: "pm-231-e", badge: "Mitprüfen: Sieb-Mehrverbrauch erkennen", name: "Brennenstuhl Energiemessgerät PM 231 E", asin: "B007459MH6" },
          primaryHref: "/produkte/waeschetrockner.html",
          primaryLabel: "4 Bosch-Trockner & Ablauf vergleichen →",
          secondaryHref: "/guide/bosch-waeschesaeule-wtz27400-wtz27410.html",
          secondaryLabel: "WTZ27400 / WTZ27410 Säulen-Check",
        },
      ],
    },
    homeoffice: {
      subLabel: "Heizdauer & Arbeitsplatz:",
      subs: [
        {
          id: "schreibtisch",
          label: "1 Person am Schreibtisch (Zonenwärme)",
          title: "Körpernah wärmen statt ganzen Raum mit 2.000 W Strom aufheizen",
          text: "Vier Stunden mit 2.000-W-Heizlüfter kosten bis zu ~2,50 € pro Vormittag; eine 60–100-W-Wärmezudecke liegt unter 12 Cent, ein getaktetes 600-W-IR-Paneel dazwischen.",
          mainPick: { slug: "hd75", badge: "~60–100 W Körperwärme · 3h Auto-Aus", name: "Beurer HD 75 Nordic Wärmezudecke", asin: "B08KB3FHGH" },
          accPick: { slug: "pm-231-e", badge: "Mitprüfen: Echte Taktung in kWh messen", name: "Brennenstuhl Energiemessgerät PM 231 E", asin: "B007459MH6" },
          primaryHref: "/guide/heizoel-oder-strom-zuheizen-rechner.html",
          primaryLabel: "Strom vs. Gas/Heizöl gegenrechnen →",
          secondaryHref: "/guide/homeoffice-warm-bleiben.html",
          secondaryLabel: "Homeoffice-Wärmeplan",
        },
        {
          id: "ir-paneel",
          label: "Infrarotpaneel mit Steckdosenthermostat",
          title: "600-W-Strahlungswärme sauber regeln (max. 3.500 W am 16-A-Kreis)",
          text: "Ein externes Steckdosenthermostat verhindert teuren Dauerlauf — Voraussetzung ist ein Paneel mit mechanischem Ein-Zustand und Fühler außerhalb der Stauwärme.",
          mainPick: { slug: "ir600", badge: "600 W Direkt-Strahlungswärme", name: "Könighaus Infrarotheizung 600 W", asin: "B0BWFPKH28" },
          accPick: { slug: "steckdosen-thermostat", badge: "Pflicht-Ergänzung gegen Dauerlauf", name: "Brennenstuhl Steckdosenthermostat", asin: "B0193J499Q" },
          primaryHref: "/guide/steckdosenthermostat-infrarotheizung-einstellen.html",
          primaryLabel: "Thermostat-Regelung & 16-A-Check →",
          secondaryHref: "/produkte/heizluefter.html",
          secondaryLabel: "Keramik-Heizlüfter vergleichen",
        },
      ],
    },
    fenster: {
      subLabel: "Beobachtung am Morgen:",
      subs: [
        {
          id: "tauwasser",
          label: "Innenscheibe morgens nass (> 55 % rF)",
          title: "Taupunkt unterschritten: Erst Feuchte an kältester Wand messen & abziehen",
          text: "Schlägt sich morgens Wasser am unteren Glasrand nieder, liegt die Scheibentemperatur unter dem Raum-Taupunkt. Wasser abnehmen, kurz querlüften und Ziel < 55 % rF prüfen.",
          mainPick: { slug: "tfa-305055", badge: "Schritt 1: Min/Max-Feuchte kontrollieren", name: "TFA Thermo-Hygrometer 30.5055.01", asin: "B09T3K8HFN" },
          accPick: { slug: "bosch-glassvac-set", badge: "Inkl. schmaler 133-mm-Düse für Sprossen", name: "Bosch GlassVAC Set (06008B7000)", asin: "B079GW7H9V" },
          primaryHref: "/guide/fenster-beschlagen-innen.html",
          primaryLabel: "Fenster-Taupunkt-Rechner öffnen →",
          secondaryHref: "/produkte/fenstersauger.html",
          secondaryLabel: "Fenstersauger nach Düsenbreite",
        },
        {
          id: "trocken",
          label: "Luft zu trocken (< 30 % rF bei Frost)",
          title: "Trockene Winterluft unter 30 %: Kippfenster schließen & Kaltverdunster prüfen",
          text: "Dauergekippte Fenster bei Frost senken die Innenfeuchte radikal. Zielwert im Altbau auf 40–45 % rF begrenzen, damit kalte Wandecken trocken bleiben.",
          mainPick: { slug: "tfa-305055", badge: "Messort fernab der Heizung prüfen", name: "TFA Thermo-Hygrometer 30.5055.01", asin: "B09T3K8HFN" },
          accPick: { slug: "stadler-oskar-little", badge: "Kaltverdunster ohne weißen Kalknebel", name: "Stadler Form Oskar little", skuQuery: "Stadler Form Oskar little Luftbefeuchter" },
          primaryHref: "/guide/trockene-heizungsluft-unter-30-prozent.html",
          primaryLabel: "30-%-Winterluft-Check öffnen →",
          secondaryHref: "/guide/luftbefeuchter-ratgeber.html#modelle-vergleichen",
          secondaryLabel: "Luftbefeuchter-Ratgeber",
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
      adKicker.textContent = "Anzeige · Geprüfte Modell- & Zubehör-Kombination auf Amazon.de (*):";
      picksWrap.appendChild(adKicker);

      var picksGrid = document.createElement("div");
      picksGrid.className = "wh-picks-grid";
      if (chosen.mainPick) picksGrid.appendChild(buildOfferCard(chosen.mainPick, "hero"));
      if (chosen.accPick) picksGrid.appendChild(buildOfferCard(chosen.accPick, "inline"));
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
          strong.textContent = "Außentaupunkt (" + d.region + "): " + fmt.format(d.dew) + " °C · ";
          var link = document.createElement("a");
          link.href = "/guide/keller-lueften-sommer.html#taupunkt";
          link.textContent = "Mit Innenwerten vergleichen →";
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
          } catch (e) {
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
          strong.textContent = "Börsenstrom aktuell: " + fmt.format(cur) + " ct/kWh netto" + spanText + " · ";
          var link = document.createElement("a");
          link.href = "/guide/strompreis-radar.html";
          link.textContent = "Verlauf & Haushaltstarif prüfen →";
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
