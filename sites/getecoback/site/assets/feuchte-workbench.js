/* Zero-storage, URL-stateful Magnus Dew-Point, DIN 4108-2 & 3-Year Dehumidifier TCO Engine */
(function () {
  "use strict";

  var A = 17.62;
  var B = 243.12;

  function satVapour(tempC) {
    return 6.112 * Math.exp((A * tempC) / (B + tempC));
  }

  function dewPoint(tempC, rhPct) {
    var rh = Math.max(1, Math.min(100, rhPct));
    var gamma = Math.log(rh / 100) + (A * tempC) / (B + tempC);
    return (B * gamma) / (A - gamma);
  }

  // Surface temperature at which indoor vapour pressure reaches targetRh (e.g. 80% per DIN 4108-2)
  function tempForTargetRh(tempC, rhPct, targetRh) {
    var actualVp = satVapour(tempC) * (Math.max(1, Math.min(100, rhPct)) / 100);
    var reqSat = actualVp / (targetRh / 100);
    var lnRatio = Math.log(reqSat / 6.112);
    return (B * lnRatio) / (A - lnRatio);
  }

  function surfaceRh(roomTempC, roomRhPct, surfTempC) {
    var actualVp = satVapour(roomTempC) * (Math.max(1, Math.min(100, roomRhPct)) / 100);
    var surfSat = satVapour(surfTempC);
    return Math.min(100, Math.max(0, (actualVp / surfSat) * 100));
  }

  function fmtDe(num, digits) {
    return Number(num).toFixed(digits).replace(".", ",");
  }

  var root = document.getElementById("feuchte-workbench-app");
  if (!root) return;

  var modelsJsonEl = document.getElementById("fw-models-data");
  var models = [];
  if (modelsJsonEl) {
    try {
      models = JSON.parse(modelsJsonEl.textContent || "[]");
    } catch (_e) {
      models = [];
    }
  }

  var elRoomT = document.getElementById("fw-room-t");
  var elRoomRh = document.getElementById("fw-room-rh");
  var elSurfT = document.getElementById("fw-surf-t");
  var elOutT = document.getElementById("fw-out-t");
  var elOutRh = document.getElementById("fw-out-rh");

  var elZone = document.getElementById("fw-zone");
  var elTariff = document.getElementById("fw-tariff");
  var elHours = document.getElementById("fw-hours");
  var elDays = document.getElementById("fw-days");
  var elHepa = document.getElementById("fw-hepa");

  function hydrateFromQuery() {
    var q = new URLSearchParams(window.location.search);
    if (q.has("temp_c") && elRoomT) elRoomT.value = q.get("temp_c");
    if (q.has("rh") && elRoomRh) elRoomRh.value = q.get("rh");
    if (q.has("wand_c") && elSurfT) elSurfT.value = q.get("wand_c");
    if (q.has("aussen_c") && elOutT) elOutT.value = q.get("aussen_c");
    if (q.has("aussen_rh") && elOutRh) elOutRh.value = q.get("aussen_rh");
    if (q.has("zweck") && elZone) {
      var z = q.get("zweck");
      if (["keller_kalt", "uebergang", "wohnraum", "waesche"].indexOf(z) !== -1) {
        elZone.value = z;
      }
    } else if (q.has("temp_c") && elZone) {
      var tc = parseFloat(q.get("temp_c"));
      if (isFinite(tc)) {
        elZone.value = tc < 12 ? "keller_kalt" : tc < 16 ? "uebergang" : "wohnraum";
      }
    }
    if (q.has("strom") && elTariff) elTariff.value = q.get("strom");
    if (q.has("stunden") && elHours) elHours.value = q.get("stunden");
    if (q.has("tage") && elDays) elDays.value = q.get("tage");
    if (q.has("hepa") && elHepa) elHepa.checked = q.get("hepa") === "1";
  }

  function updateDewModule() {
    if (!elRoomT || !elRoomRh || !elSurfT || !elOutT || !elOutRh) return;
    var rt = parseFloat(elRoomT.value);
    var rrh = parseFloat(elRoomRh.value);
    var st = parseFloat(elSurfT.value);
    var ot = parseFloat(elOutT.value);
    var orh = parseFloat(elOutRh.value);
    if (![rt, rrh, st, ot, orh].every(isFinite)) return;

    var dpIn = dewPoint(rt, rrh);
    var t80 = tempForTargetRh(rt, rrh, 80);
    var sRh = surfaceRh(rt, rrh, st);
    var dpOut = dewPoint(ot, orh);

    var kpiDp = document.getElementById("fw-kpi-dp");
    var kpiT80 = document.getElementById("fw-kpi-t80");
    var kpiSrh = document.getElementById("fw-kpi-srh");
    var kpiOut = document.getElementById("fw-kpi-outdp");
    var verdictBox = document.getElementById("fw-dew-verdict");
    var verdictText = document.getElementById("fw-dew-text");

    if (kpiDp) kpiDp.textContent = fmtDe(dpIn, 1) + " °C";
    if (kpiT80) kpiT80.textContent = fmtDe(t80, 1) + " °C";
    if (kpiSrh) kpiSrh.textContent = fmtDe(sRh, 0) + " % rF";
    if (kpiOut) kpiOut.textContent = fmtDe(dpOut, 1) + " °C";

    var msg = "";
    var risk = "low";
    if (st <= dpIn) {
      risk = "high";
      msg = "Akutes Kondenswasser: Deine Oberfläche (" + fmtDe(st, 1) + " °C) liegt am oder unter dem Taupunkt (" + fmtDe(dpIn, 1) + " °C). Flüssiges Wasser fällt aus — morgens mit Tuch oder Fenstersauger abziehen und Raumfeuchte unter 55 % senken.";
    } else if (sRh >= 80) {
      risk = "warn";
      msg = "DIN-4108-2-Schimmelwarnung ohne sichtbare Tropfen: An der " + fmtDe(st, 1) + " °C kalten Fuge/Ecke herrschen " + fmtDe(sRh, 0) + " % Oberflächenfeuchte (kritisch ab 80 % / " + fmtDe(t80, 1) + " °C).";
    } else {
      risk = "low";
      msg = "Unkritischer Bereich an dieser Messstelle: Oberflächenfeuchte " + fmtDe(sRh, 0) + " % rF (unter der 80-%-Schwelle nach DIN 4108-2).";
    }

    if (dpOut < dpIn - 1.5) {
      msg += " Außenluft-Check: Außentaupunkt (" + fmtDe(dpOut, 1) + " °C) liegt klar unter Innentaupunkt — 5–10 Min. Stoßlüften trocknet den Raum effektiv.";
    } else if (dpOut >= st) {
      msg += " Lüftungswarnung: Außenluft-Taupunkt (" + fmtDe(dpOut, 1) + " °C) liegt über deiner Wand-/Kellertemperatur — Lüften trägt jetzt zusätzliche Feuchte ein! Fenster schließen und elektrisch entfeuchten.";
    } else {
      msg += " Außenluft-Taupunkt (" + fmtDe(dpOut, 1) + " °C) liegt nahe am Innenwert — Lüften allein trocknet nur langsam.";
    }

    if (verdictBox) verdictBox.setAttribute("data-risk", risk);
    if (verdictText) verdictText.textContent = msg;
  }

  function updateTcoModule() {
    if (!elZone || !elTariff || !elHours || !elDays) return;
    var zone = elZone.value;
    var tariff = Math.max(0.05, Math.min(1.5, parseFloat(elTariff.value) || 0.37));
    var hours = Math.max(0.5, Math.min(24, parseFloat(elHours.value) || 6));
    var days = Math.max(10, Math.min(365, parseFloat(elDays.value) || 150));
    var useHepa = !!(elHepa && elHepa.checked);
    var isCold = zone === "keller_kalt";
    var isBorder = zone === "uebergang";

    var tbody = document.getElementById("fw-tco-tbody");
    var summary = document.getElementById("fw-tco-summary");
    if (!tbody || !models.length) return;

    // Hygrostat duty-cycle factor: active compressor/rotor run fraction during scheduled hours
    var duty = zone === "waesche" ? 0.85 : 0.72;
    var rows = models.map(function (m) {
      var watts = isCold && m.watts_10c_60rh ? m.watts_10c_60rh : m.watts_20c_60rh;
      var lDay = isCold ? m.l_24h_10c_60rh : m.l_24h_20c_60rh;
      var kwh3y = ((watts * duty) / 1000) * hours * days * 3;
      var strom3y = kwh3y * tariff;
      var filterPacks3y = useHepa && m.hepa_supported ? 3 : 0;
      var ctPerLiter = null;
      if (lDay && lDay > 0) {
        var kwhPer24hFull = (watts / 1000) * 24;
        ctPerLiter = ((kwhPer24hFull * tariff) / lDay) * 100;
      }
      var fitScore = 0;
      var badgeHtml = "";
      var rowAttr = "";
      if (isCold) {
        if (m.tech === "adsorption") {
          fitScore = 100 - watts * 0.05;
          badgeHtml = '<span class="fw-badge fw-badge-cold">Keller-Empfehlung &lt; 12 °C (kein Vereisen)</span>';
          rowAttr = ' data-recommended="true"';
        } else if (m.l_24h_10c_60rh) {
          fitScore = 60 + m.l_24h_10c_60rh * 5;
          badgeHtml = '<span class="fw-badge fw-badge-null">10-°C-Wert belegt, aber Abtaupausen</span>';
        } else {
          fitScore = 15;
          badgeHtml = '<span class="fw-badge fw-badge-warn">Unter 12 °C Vereisungsrisiko · 10-°C-Wert fehlt</span>';
          rowAttr = ' data-warning="true"';
        }
      } else if (isBorder) {
        if (m.id === "meaco-one-20" || m.id === "dd8l-junior" || m.id === "meaco-two-12") {
          fitScore = 90 - strom3y * 0.05;
          badgeHtml = '<span class="fw-badge fw-badge-ok">Grenzbereich 12–15 °C mit 10-°C-Beleg</span>';
          rowAttr = ' data-recommended="true"';
        } else {
          fitScore = 50 - strom3y * 0.05;
          badgeHtml = '<span class="fw-badge fw-badge-null">Ab 15 °C effizient</span>';
        }
      } else {
        if (m.tech === "compressor") {
          fitScore = 100 - strom3y * 0.1 + (m.l_24h_20c_60rh ? 12 : 0);
          badgeHtml = strom3y <= 290
            ? '<span class="fw-badge fw-badge-ok">Sparsamer Kompressor ab 15 °C</span>'
            : '<span class="fw-badge fw-badge-null">Hohe Raumreserve</span>';
          if (m.id === "meaco-two-12" || m.id === "meaco-one-20") rowAttr = ' data-recommended="true"';
        } else {
          fitScore = 30 - strom3y * 0.05;
          badgeHtml = '<span class="fw-badge fw-badge-warn">Im warmen Raum höherer Strombedarf als Kompressor</span>';
        }
      }
      return {
        m: m,
        watts: watts,
        lDay: lDay,
        kwh3y: kwh3y,
        strom3y: strom3y,
        filterPacks3y: filterPacks3y,
        ctPerLiter: ctPerLiter,
        fitScore: fitScore,
        badgeHtml: badgeHtml,
        rowAttr: rowAttr
      };
    });

    rows.sort(function (a, b) {
      return b.fitScore - a.fitScore;
    });

    tbody.innerHTML = rows.map(function (r) {
      var m = r.m;
      var lText = r.lDay
        ? "<strong>" + fmtDe(r.lDay, 2) + " L/24h</strong> (" + (isCold ? "10 °C" : "20 °C") + "/60 %)"
        : '<span class="fw-badge fw-badge-null">nicht belegt</span> <small>(Karton: ' + fmtDe(m.nominal_l_24h_30c_80rh, 0) + " L @ 30 °C)</small>";
      var cplText = r.ctPerLiter !== null ? fmtDe(r.ctPerLiter, 1) + " ct/L" : "offen";
      var hepaNote = r.filterPacks3y > 0
        ? " + " + r.filterPacks3y + "× H13-3er-Pack"
        : (m.hepa_supported ? " (Staubsieb-Modus: 0 Filter)" : " (Staubsieb waschbar)");
      var amzHref = m.asin
        ? "https://www.amazon.de/dp/" + m.asin + "?tag=getecoback-21"
        : "https://www.amazon.de/s?k=" + encodeURIComponent(m.query) + "&tag=getecoback-21";
      return (
        "<tr" + r.rowAttr + ">" +
        "<td><strong>" + m.name + "</strong><br><small>" + (m.tech === "adsorption" ? "Adsorption · ab 1 °C" : "Kompressor · ab " + m.min_recommended_temp_c + " °C") + " · Tank " + fmtDe(m.tank_l, 1) + " L</small><br>" + r.badgeHtml + "</td>" +
        "<td>" + lText + "</td>" +
        "<td>" + r.watts + " W</td>" +
        "<td><strong>" + fmtDe(r.strom3y, 0) + " € Strom</strong><br><small>" + fmtDe(r.kwh3y, 0) + " kWh / 3 J." + hepaNote + "</small></td>" +
        "<td>" + cplText + "</td>" +
        '<td><a class="fw-amz-btn" href="' + amzHref + '" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-slot="calc" data-slug="' + m.id + '">Verfügbarkeit auf Amazon.de *</a></td>' +
        "</tr>"
      );
    }).join("");

    if (summary && rows[0]) {
      var top = rows[0];
      summary.textContent = isCold
        ? "Ergebnis für kalten Keller (< 12 °C): Kompressoren verlieren durch Abtaupausen massiv Leistung. Vorne liegt Adsorption (" + top.m.name + ", geschätzter 3-Jahres-Strombedarf rund " + fmtDe(top.strom3y, 0) + " Euro bei " + fmtDe(tariff, 2) + " €/kWh)."
        : "Ergebnis ab 15 °C Raumtemperatur: Sparsame Kompressoren mit dokumentiertem 20-°C-Prüfpunkt (" + top.m.name + ", geschätzter 3-Jahres-Strombedarf rund " + fmtDe(top.strom3y, 0) + " Euro bei " + fmtDe(tariff, 2) + " €/kWh) halbieren die Stromkosten gegenüber Adsorption.";
    }
  }

  function buildShareUrl() {
    var u = new URL(window.location.href);
    if (elRoomT) u.searchParams.set("temp_c", elRoomT.value);
    if (elRoomRh) u.searchParams.set("rh", elRoomRh.value);
    if (elSurfT) u.searchParams.set("wand_c", elSurfT.value);
    if (elOutT) u.searchParams.set("aussen_c", elOutT.value);
    if (elOutRh) u.searchParams.set("aussen_rh", elOutRh.value);
    if (elZone) u.searchParams.set("zweck", elZone.value);
    if (elTariff) u.searchParams.set("strom", elTariff.value);
    if (elHours) u.searchParams.set("stunden", elHours.value);
    if (elDays) u.searchParams.set("tage", elDays.value);
    if (elHepa) u.searchParams.set("hepa", elHepa.checked ? "1" : "0");
    return u;
  }

  hydrateFromQuery();
  updateDewModule();
  updateTcoModule();

  [elRoomT, elRoomRh, elSurfT, elOutT, elOutRh].forEach(function (el) {
    if (el) el.addEventListener("input", updateDewModule);
  });
  [elZone, elTariff, elHours, elDays, elHepa].forEach(function (el) {
    if (el) {
      el.addEventListener("input", updateTcoModule);
      el.addEventListener("change", updateTcoModule);
    }
  });

  var copyBtn = document.getElementById("fw-copy-link");
  var copyStatus = document.getElementById("fw-copy-status");
  if (copyBtn) {
    copyBtn.addEventListener("click", function () {
      var u = buildShareUrl();
      if (window.history && history.replaceState) {
        history.replaceState(null, "", u.pathname + u.search + u.hash);
      }
      var urlStr = u.toString();
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(urlStr).then(
          function () {
            if (copyStatus) copyStatus.textContent = "Diagnose-Link mit deinen Werten kopiert!";
          },
          function () {
            if (copyStatus) copyStatus.textContent = urlStr;
          }
        );
      } else if (copyStatus) {
        copyStatus.textContent = urlStr;
      }
    });
  }
})();
