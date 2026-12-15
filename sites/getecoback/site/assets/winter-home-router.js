/* EcoBack DE — Homepage 30s Symptom Router & Live Dew-Point / EPEX Pulse
 * Strictly Zero-Storage (no Web Storage, no cookies, no unregistered events).
 */
(function () {
  "use strict";

  var ROUTES = {
    keller: {
      title: "Keller feucht oder unter 12 °C: erst Temperatur, dann Bauart wählen",
      text: "Unter 12 °C verliert ein Kompressor-Entfeuchter stark an Leistung. Prüfe erst die reale Kellertemperatur und vergleiche dann Kompressor gegen Adsorption.",
      primaryHref: "/guide/luftentfeuchter-keller.html",
      primaryLabel: "Keller-Entfeuchter nach Temperatur prüfen →",
      secondaryHref: "/guide/luftentfeuchter-ratgeber.html#eb-moisture-choice",
      secondaryLabel: "10 °C vs. 20 °C Vergleich öffnen",
    },
    fenster: {
      title: "Beschlagene Fenster & Schimmel vorbeugen: Taupunkt & 3 Hebel",
      text: "Miss Raumluft und kalte Außenwand. Der Taupunkt-Check zeigt sofort, ob kurzes Stoßlüften ausreicht oder mechanische Entfeuchtung nötig ist.",
      primaryHref: "/guide/fenster-beschlagen-innen.html",
      primaryLabel: "Kondenswasser-Check am Fenster starten →",
      secondaryHref: "/guide/richtig-lueften-im-winter.html",
      secondaryLabel: "Richtig lüften im Winter",
    },
    waesche: {
      title: "Wäsche trocknen im Winter: echte kWh pro Ladung vergleichen",
      text: "Wärmepumpentrockner gegen Luftentfeuchter im geschlossenen Raum — rechne mit deinem Arbeitspreis pro kWh statt pauschaler Schätzwerte.",
      primaryHref: "/waeschetrockner-oder-luftentfeuchter.html",
      primaryLabel: "Wäsche-Stromkosten-Rechner öffnen →",
      secondaryHref: "/guide/waesche-trocknen-wohnung.html",
      secondaryLabel: "Feuchte & Lüftungsregeln beim Trocknen",
    },
    homeoffice: {
      title: "Homeoffice warm halten: 60–600 W Zonenwärme statt 2.000-W-Falle",
      text: "Vier Stunden am Schreibtisch mit 600 W sind 2,4 kWh; eine 60-W-Wärmezudecke braucht nur ein Zehntel. Vergleiche deinen Tarif direkt im Rechner.",
      primaryHref: "/guide/homeoffice-warm-bleiben.html",
      primaryLabel: "Homeoffice-Wärmeplan öffnen →",
      secondaryHref: "/guide/heizkosten-vergleich-rechner.html",
      secondaryLabel: "Heizkosten-Vergleich rechnen",
    },
    thermostat: {
      title: "Thermostatkopf & Ventil: Passform und Zentrale in 2 Minuten klären",
      text: "Vor dem Kauf Gewinde (M30 × 1,5 oder Danfoss RA/RAV/RAVL) und vorhandene Zentrale (z. B. FRITZ!Box oder Matter/Thread) abgleichen.",
      primaryHref: "/guide/smarte-heizkoerperthermostate-lohnen-sich.html#thermostat-start",
      primaryLabel: "Ventil- & Zentrale-Check starten →",
      secondaryHref: "/guide/heizkoerper-wird-nicht-warm.html",
      secondaryLabel: "Heizkörper bleibt kalt? Ursachen prüfen",
    },
    ersatzteil: {
      title: "Ersatzfilter, Beutel & Typenschild: erst Nummer abgleichen, dann bestellen",
      text: "Mit der genauen Modellnummer vom Typenschild ordnest du Miele-Beutel, Kärcher-Düsen/Kartuschen, Kaffee-Wasserfilter und Luftreiniger-Filter fehlkauffrei zu.",
      primaryHref: "/produkte.html#ersatzteile-pruefen",
      primaryLabel: "Ersatzteil-Zuordnung nach Typenschild →",
      secondaryHref: "/ersatzfilter.html#finder",
      secondaryLabel: "Luftreiniger-Ersatzfilter-Finder",
    },
  };

  function initRouter() {
    var root = document.getElementById("winter-schnellwahl");
    var out = document.getElementById("wh-router-out");
    if (!root || !out) return;
    var buttons = root.querySelectorAll("button[data-wh-case]");
    if (!buttons.length) return;

    function selectCase(key) {
      var data = ROUTES[key];
      if (!data) return;
      for (var i = 0; i < buttons.length; i++) {
        buttons[i].setAttribute("aria-pressed", buttons[i].getAttribute("data-wh-case") === key ? "true" : "false");
      }
      out.textContent = "";
      var h = document.createElement("h3");
      h.textContent = data.title;
      var p = document.createElement("p");
      p.textContent = data.text;
      var actions = document.createElement("div");
      actions.className = "wh-router-actions";
      var a1 = document.createElement("a");
      a1.className = "wh-btn-primary";
      a1.href = data.primaryHref;
      a1.textContent = data.primaryLabel;
      var a2 = document.createElement("a");
      a2.className = "wh-btn-secondary";
      a2.href = data.secondaryHref;
      a2.textContent = data.secondaryLabel;
      actions.appendChild(a1);
      actions.appendChild(a2);
      out.appendChild(h);
      out.appendChild(p);
      out.appendChild(actions);
      out.hidden = false;
    }

    for (var j = 0; j < buttons.length; j++) {
      buttons[j].addEventListener("click", function (ev) {
        selectCase(ev.currentTarget.getAttribute("data-wh-case"));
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
