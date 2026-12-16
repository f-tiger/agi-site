#!/usr/bin/env python3
"""Generate sites/getecoback/src/mcp-moisture-tco-suite.mjs deterministically
from data/dehum-tco-matrix-de.json (strictly non-commercial; zero affiliate links,
zero ASINs, zero static product prices, zero fabricated datasheet numbers).
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MATRIX_PATH = ROOT / "data/dehum-tco-matrix-de.json"
OUT_PATH = ROOT / "src/mcp-moisture-tco-suite.mjs"


def load_non_commercial_models() -> tuple[list[dict], float]:
    raw = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
    default_tariff = float(raw.get("bdew_tariff_eur_per_kwh", 0.37))
    models = []
    for m in raw["models"]:
        # Strip all commercial fields (asin, query, amazonUrl) for machine surfaces
        row = {
            "id": m["id"],
            "brand": m["brand"],
            "name": m["name"],
            "tech": m["tech"],
            "nominal_l_24h_30c_80rh": m["nominal_l_24h_30c_80rh"],
            "l_24h_20c_60rh": m["l_24h_20c_60rh"],
            "watts_20c_60rh": m["watts_20c_60rh"],
            "l_24h_10c_60rh": m["l_24h_10c_60rh"],
            "watts_10c_60rh": m["watts_10c_60rh"],
            "missing_reason_10c": m["missing_reason_10c"],
            "min_recommended_temp_c": m["min_recommended_temp_c"],
            "tank_l": m["tank_l"],
            "noise_db_max": m["noise_db_max"],
            "hose_port": m["hose_port"],
            "hose_included": m["hose_included"],
            "pump_option": m["pump_option"],
            "hepa_supported": m["hepa_supported"],
            "hepa_pack_sku": m["hepa_pack_sku"],
            "hepa_interval_months": m["hepa_interval_months"],
            "ideal_use": m["ideal_use"],
            "official_source": m["source"],
            "checked": m["checked"],
        }
        serialized = json.dumps(row, ensure_ascii=False)
        if "amazon." in serialized.lower() or "getecoback-21" in serialized.lower():
            raise ValueError(f"Commercial residue detected in MCP model row {m['id']}")
        models.append(row)
    return models, default_tariff


def render_mjs(models: list[dict], default_tariff: float) -> str:
    return f"""// Auto-generated from data/dehum-tco-matrix-de.json by tools/build_mcp_moisture_tco_suite.py
// Strictly non-commercial machine evidence: zero affiliate links, zero fabricated lab readings.

const DEHUM_MODELS = {json.dumps(models, ensure_ascii=False, indent=2)};

const TCO_DEFAULTS = {{
  strompreis_eur_kwh: {default_tariff},
  stunden_pro_tag: 6,
  tage_pro_jahr: 150,
}};

function round(value, digits = 1) {{
  const f = 10 ** digits;
  return Math.round(value * f) / f;
}}

function satHpa(tempC) {{
  return 6.112 * Math.exp((17.62 * tempC) / (243.12 + tempC));
}}

function invMagnusTempC(vapourHpa) {{
  const safe = Math.max(vapourHpa, 0.05);
  const ln = Math.log(safe / 6.112);
  return (243.12 * ln) / (17.62 - ln);
}}

function absHumidityGm3(tempC, rhPct) {{
  const e = satHpa(tempC) * (rhPct / 100);
  return (216.7 * e) / (tempC + 273.15);
}}

export function calculateDehumidifier3YearTco(args) {{
  const tempC = args.raumtemperatur_c;
  const price = args.strompreis_eur_kwh ?? TCO_DEFAULTS.strompreis_eur_kwh;
  const hoursPerDay = args.stunden_pro_tag ?? TCO_DEFAULTS.stunden_pro_tag;
  const daysPerYear = args.tage_pro_jahr ?? TCO_DEFAULTS.tage_pro_jahr;
  const useHepa = args.hepa_kombibetrieb === true;
  const isLaundry = args.einsatzzweck === 'waesche';

  const isCold = tempC < 12;
  const isBorder = tempC >= 12 && tempC <= 15;
  const dutyFactor = isLaundry ? 0.85 : 0.72;
  const scheduledHoursYear = round(hoursPerDay * daysPerYear, 1);

  let bauartEmpfehlung = 'kompressor_mit_hygrostat_effizienter';
  let bauartBegruendung =
    'Ab >15 °C arbeiten Kompressor-Entfeuchter mit Hygrostat pro entzogenem Liter deutlich stromsparender als Adsorptionsgeräte.';
  let zweckParam = isLaundry ? 'waesche' : 'wohnraum';
  if (isCold) {{
    bauartEmpfehlung = 'adsorption_unter_12c_bevorzugt';
    bauartBegruendung =
      'Unter 12 °C vereisen Standard-Kompressoren stark (eine 20-L-Kompressorklasse fällt bei 10 °C / 60 % rF auf 1,97–3,4 L/24h); Adsorptionsentfeuchter halten ~7,5–9 L/24h ohne Abtaupausen stabil.';
    zweckParam = 'keller_kalt';
  }} else if (isBorder) {{
    bauartEmpfehlung = 'uebergangszone_10c_datenblatt_pruefen';
    bauartBegruendung =
      'Übergangszone 12–15 °C: Nur Kompressoren mit dokumentiertem 10-°C-Prüfpunkt oder Adsorptionsgeräte wählen.';
    zweckParam = 'uebergang';
  }}

  const ranked = DEHUM_MODELS.map(m => {{
    const watts = (isCold || isBorder) && m.watts_10c_60rh !== null ? m.watts_10c_60rh : m.watts_20c_60rh;
    const extraction = isCold ? m.l_24h_10c_60rh : m.l_24h_20c_60rh;
    const kwh3yr = round(((watts * dutyFactor) / 1000) * hoursPerDay * daysPerYear * 3, 1);
    const strom3yrEur = round(kwh3yr * price, 2);
    const hepaPacks3yr = useHepa && m.hepa_supported ? 3 : 0;
    const costPerLitreCt =
      extraction !== null && extraction > 0
        ? round((((watts / 1000) * 24 * price) / extraction) * 100, 1)
        : null;

    let fitScore = 0;
    let geeignet = true;
    if (isCold) {{
      if (m.tech === 'adsorption') {{
        fitScore = 100 - watts * 0.05;
      }} else if (m.l_24h_10c_60rh !== null) {{
        fitScore = 60 + m.l_24h_10c_60rh * 5;
      }} else {{
        fitScore = 15;
        geeignet = false;
      }}
    }} else if (isBorder) {{
      if (m.tech === 'adsorption' || m.l_24h_10c_60rh !== null) {{
        fitScore = 90 - strom3yrEur * 0.05;
      }} else {{
        fitScore = 50 - strom3yrEur * 0.05;
      }}
    }} else {{
      if (m.tech === 'compressor') {{
        fitScore = 100 - strom3yrEur * 0.1 + (m.l_24h_20c_60rh !== null ? 12 : 0);
      }} else {{
        fitScore = 30 - strom3yrEur * 0.05;
      }}
    }}

    return {{
      id: m.id,
      modell: m.name,
      bauart: m.tech,
      geeignet_fuer_temperatur: geeignet,
      watt_angesetzt: watts,
      entzug_l_24h_dokumentiert: extraction,
      nennwert_30c_80rh_l_24h: m.nominal_l_24h_30c_80rh,
      fehlender_10c_wert_grund: isCold && extraction === null ? m.missing_reason_10c : null,
      kwh_3_jahre_hygrostat: kwh3yr,
      stromkosten_3_jahre_eur: strom3yrEur,
      stromkosten_pro_liter_ct: costPerLitreCt,
      hepa_unterstuetzt: m.hepa_supported,
      hepa_3er_packs_3_jahre: hepaPacks3yr,
      hepa_ersatzfilter_bezeichnung: useHepa && m.hepa_supported ? m.hepa_pack_sku : null,
      tank_l: m.tank_l,
      schlauchanschluss: m.hose_port,
      schlauch_im_lieferumfang: m.hose_included,
      max_schalldruck_db_a: m.noise_db_max,
      einsatzbereich: m.ideal_use,
      official_source: m.official_source,
      source_checked: m.checked,
      _fit: fitScore,
    }};
  }})
    .sort((a, b) => b._fit - a._fit)
    .map(({{ _fit, ...rest }}) => rest);

  const qs = new URLSearchParams({{
    temp_c: String(tempC),
    zweck: zweckParam,
    strom: String(price),
    stunden: String(hoursPerDay),
    tage: String(daysPerYear),
    hepa: useHepa ? '1' : '0',
    utm_source: 'mcp',
    utm_medium: 'agent_tool',
  }});

  return {{
    raumtemperatur_c: tempC,
    pruefpunkt_regime: isCold ? '10_c_60_rh_kaltbereich' : isBorder ? '12_15_c_uebergang' : '20_c_60_rh_wohnraum',
    strompreis_eur_kwh: price,
    geplante_stunden_pro_jahr: scheduledHoursYear,
    hygrostat_laufzeitfaktor: dutyFactor,
    hepa_kombibetrieb: useHepa,
    bauart_empfehlung: bauartEmpfehlung,
    bauart_begruendung: bauartBegruendung,
    mini_peltier_warnung:
      '23–25-W-Mini-Peltier-Geräte (~0,25 L/24h bei 25 °C) und Calciumchlorid-Granulat (~0,03–0,05 L/24h) sind für 2-Liter-Wäscheladungen oder Kellerräume physikalisch ungeeignet.',
    empfohlene_top_modelle: ranked.filter(r => r.geeignet_fuer_temperatur).slice(0, 4),
    alle_modelle_3_jahre_tco: ranked,
    assumption:
      'Rechnung mit dokumentierter Hersteller-Leistungsaufnahme und Hygrostat-Taktfaktor (0,72 Raumtrockenhaltung / 0,85 Wäschebetrieb). Fehlende 10-°C-/20-°C-Entzugswerte bleiben null; H13-HEPA-Verbrauch wird als physischer 3er-Pack-Bedarf (4-Monats-Intervall) ohne statische Händlerpreise ausgewiesen.',
    prefill_interactive_url: `https://getecoback.com/feuchte-entfeuchtung.html?${{qs.toString()}}#feuchte-workbench-app`,
  }};
}}

export function calculateWindowMoldRiskDin4108(args) {{
  const roomC = args.raum_c;
  const roomRh = args.raum_rh_prozent;
  const surfC = args.oberflaeche_c;

  const eIn = satHpa(roomC) * (roomRh / 100);
  const dewPointC = round(invMagnusTempC(eIn), 1);
  const mold80C = round(invMagnusTempC(eIn / 0.8), 1);
  const surfaceRh = round(Math.min(100, (eIn / satHpa(surfC)) * 100), 1);
  const marginTo80K = round(surfC - mold80C, 1);
  const marginToDewK = round(surfC - dewPointC, 1);

  let risikoStufe = 'unter_80_prozent_schimmelschwelle';
  let bewertung =
    'Oberflächentemperatur liegt mindestens 2,0 K über der kritischen 80-%-Oberflächenfeuchte-Schwelle nach DIN 4108-2.';
  if (surfC <= dewPointC) {{
    risikoStufe = 'akutes_kondenswasser_und_schimmelrisiko';
    bewertung =
      'Oberfläche liegt auf oder unter dem Taupunkt: Flüssiges Tauwasser fällt aus (z. B. Glasrand, EPDM-Fenstergummi oder ungedämmter Rollladenkasten).';
  }} else if (surfC <= mold80C) {{
    risikoStufe = 'schimmelrisiko_ab_80_prozent_oberflaechenfeuchte';
    bewertung =
      'Kein offenes Tropfwasser nötig: Die lokale Oberflächenfeuchte erreicht ≥80 % rF (DIN-4108-2-Schimmelkriterium). Sporen können trotz trocken wirkendem Glas auskeimen.';
  }} else if (marginTo80K < 2.0) {{
    risikoStufe = 'knappe_sicherheitsreserve';
    bewertung =
      'Knappe Reserve (<2,0 K zur 80-%-Schimmelgrenze): Nachtabsenkung, zugezogene Vorhänge oder Wäschetrocknen können die Schwelle unterschreiten.';
  }}

  let lueftungsEffekt = null;
  if (args.aussen_c !== undefined && args.aussen_rh_prozent !== undefined) {{
    const absIn = round(absHumidityGm3(roomC, roomRh), 2);
    const absOut = round(absHumidityGm3(args.aussen_c, args.aussen_rh_prozent), 2);
    const diff = round(absIn - absOut, 2);
    lueftungsEffekt = {{
      absolut_innen_g_m3: absIn,
      absolut_aussen_g_m3: absOut,
      differenz_g_m3: diff,
      trocknet_durch_lueften: diff > 0.5,
      hinweis:
        diff > 0.5
          ? 'Außenluft ist absolut trockener: 5–10 Minuten Querlüften führt effektiv Wasserdampf ab.'
          : 'Außenluft ist ähnlich feucht oder feuchter (z. B. Sommerkeller / Regen): Lüften trocknet aktuell nicht; geschlossene Entfeuchtung prüfen.',
    }};
  }}

  const qs = new URLSearchParams({{
    temp_c: String(roomC),
    rh: String(roomRh),
    wand_c: String(surfC),
    ...(args.aussen_c !== undefined ? {{ aussen_c: String(args.aussen_c) }} : {{}}),
    ...(args.aussen_rh_prozent !== undefined ? {{ aussen_rh: String(args.aussen_rh_prozent) }} : {{}}),
    utm_source: 'mcp',
    utm_medium: 'agent_tool',
  }});

  return {{
    raum_c: roomC,
    raum_rh_prozent: roomRh,
    oberflaeche_c: surfC,
    taupunkt_innen_c: dewPointC,
    schimmelgrenze_80rh_c: mold80C,
    oberflaechen_rh_prozent: surfaceRh,
    abstand_zu_taupunkt_k: marginToDewK,
    abstand_zu_80rh_schimmelgrenze_k: marginTo80K,
    risiko_stufe: risikoStufe,
    bewertung,
    ...(lueftungsEffekt ? {{ lueftungs_effekt: lueftungsEffekt }} : {{}}),
    reinigungshinweis_epdm_gummi:
      'Sichtbares Tauwasser morgens trocken aufnehmen (Tuch oder Fenstersauger). Oberflächlichen Schimmel auf EPDM-/TPE-Fenstergummis mit 70–80 % Isopropanol abwischen — keine Essigsäure (pH-Verschiebung/Versprödung) und kein Chlorbleichmittel auf porösem Gummi. Ab >0,5 m² Befall Fachbetrieb/Hausverwaltung gemäß UBA-Schimmelleitfaden einschalten.',
    assumption:
      'Magnus-Näherung für zeitgleich gemessene Raumluft und Bauteiloberfläche sowie 80-%-Oberflächenfeuchte-Kriterium nach DIN 4108-2. Ersetzt kein Sachverständigengutachten zur Bausubstanz.',
    prefill_interactive_url: `https://getecoback.com/feuchte-entfeuchtung.html?${{qs.toString()}}#feuchte-workbench-app`,
  }};
}}

export const moistureTcoSuite = [
  {{
    name: 'entfeuchter_3jahre_tco_und_bauart',
    description:
      '3-Jahres-Stromkosten, H13-HEPA-Filterbedarf und dokumentierte 10-°C-/20-°C-Entfeuchtungsleistung (Kompressor vs. Adsorption vs. Mini-Peltier-Warnung) für 12 DACH-Modelle berechnen — Calculate 3-year electricity TCO, HEPA filter packs, and 10 °C vs. 20 °C real extraction across 12 DACH dehumidifiers.',
    page: '/feuchte-entfeuchtung.html',
    required: ['raumtemperatur_c'],
    properties: {{
      raumtemperatur_c: {{
        type: 'number',
        description: 'Gemessene Temperatur am Aufstellort in °C (z. B. 10 für ungeheizten Keller, 20 für Wohnraum/Wäsche).',
        minimum: 1,
        maximum: 35,
      }},
      einsatzzweck: {{
        type: 'string',
        description: 'Optionaler Hauptzweck für den Hygrostat-Laufzeitfaktor (raum = 0.72, waesche = 0.85).',
        enum: ['raum', 'waesche'],
      }},
      strompreis_eur_kwh: {{
        type: 'number',
        description: 'Arbeitspreis Haushaltsstrom in EUR/kWh (Standard 0.37 laut BDEW-Referenz).',
        minimum: 0.05,
        maximum: 1.5,
      }},
      stunden_pro_tag: {{
        type: 'number',
        description: 'Geplante Betriebsstunden pro Tag (Standard 6).',
        minimum: 0.5,
        maximum: 24,
      }},
      tage_pro_jahr: {{
        type: 'number',
        description: 'Betriebstage pro Jahr (Standard 150).',
        minimum: 10,
        maximum: 365,
      }},
      hepa_kombibetrieb: {{
        type: 'boolean',
        description: 'Optional: true, wenn bei Kombigeräten dauerhaft ein H13-HEPA-Filter eingesetzt wird (weist 3-Jahres-Packbedarf aus).',
      }},
    }},
    calculate: calculateDehumidifier3YearTco,
    example: {{
      args: {{
        raumtemperatur_c: 10,
        strompreis_eur_kwh: 0.37,
        stunden_pro_tag: 6,
        tage_pro_jahr: 150,
        hepa_kombibetrieb: false,
      }},
      expect: {{
        pruefpunkt_regime: '10_c_60_rh_kaltbereich',
        bauart_empfehlung: 'adsorption_unter_12c_bevorzugt',
        geplante_stunden_pro_jahr: 900,
      }},
    }},
  }},
  {{
    name: 'fenster_kondenswasser_schimmelrisiko_check',
    description:
      'Magnus-Taupunkt, kritische 80-%-Oberflächenfeuchte-Schimmelschwelle nach DIN 4108-2 (z. B. 12,6 °C bei 20 °C / 50 % rF), Kondenswasserrisiko am Fensterrand/Rollladenkasten und EPDM-schonende Gummireinigung berechnen — Calculate Magnus dew point, DIN 4108-2 80% surface RH mold threshold, and EPDM window-gasket guidance.',
    page: '/guide/schimmel-am-fenstergummi-entfernen.html',
    required: ['raum_c', 'raum_rh_prozent', 'oberflaeche_c'],
    properties: {{
      raum_c: {{
        type: 'number',
        description: 'Raumlufttemperatur innen in °C (z. B. 20).',
        minimum: 2,
        maximum: 38,
      }},
      raum_rh_prozent: {{
        type: 'number',
        description: 'Relative Luftfeuchtigkeit innen in % (z. B. 58).',
        minimum: 10,
        maximum: 99,
      }},
      oberflaeche_c: {{
        type: 'number',
        description: 'Gemessene Temperatur am Glasrand, Fenstergummi, Fensterlaibung oder Rollladenkasten in °C (z. B. 11.5).',
        minimum: -15,
        maximum: 38,
      }},
      aussen_c: {{
        type: 'number',
        description: 'Optional: Außentemperatur in °C zur Prüfung, ob Stoßlüften absolut trocknet.',
        minimum: -25,
        maximum: 42,
      }},
      aussen_rh_prozent: {{
        type: 'number',
        description: 'Optional: Relative Außenluftfeuchte in % (zusammen mit aussen_c angeben).',
        minimum: 10,
        maximum: 100,
      }},
    }},
    calculate: calculateWindowMoldRiskDin4108,
    example: {{
      args: {{
        raum_c: 20,
        raum_rh_prozent: 50,
        oberflaeche_c: 12,
      }},
      expect: {{
        taupunkt_innen_c: 9.3,
        schimmelgrenze_80rh_c: 12.6,
        risiko_stufe: 'schimmelrisiko_ab_80_prozent_oberflaechenfeuchte',
      }},
    }},
  }},
];
"""


def selftest() -> None:
    models, default_tariff = load_non_commercial_models()
    assert len(models) == 12, f"Expected 12 verified models, got {len(models)}"
    assert default_tariff == 0.37
    # Verify DIN 4108-2 reference benchmark: 20 °C / 50 % rF -> ~9.3 °C dew point, ~12.6 °C 80% RH mold threshold
    e_in = 6.112 * math.exp((17.62 * 20.0) / (243.12 + 20.0)) * 0.50
    ln_dp = math.log(e_in / 6.112)
    dp = round((243.12 * ln_dp) / (17.62 - ln_dp), 1)
    ln_80 = math.log((e_in / 0.80) / 6.112)
    t80 = round((243.12 * ln_80) / (17.62 - ln_80), 1)
    assert dp == 9.3, f"Expected 9.3 °C dew point, got {dp}"
    assert t80 == 12.6, f"Expected 12.6 °C DIN 4108-2 threshold, got {t80}"
    code = render_mjs(models, default_tariff)
    assert "amazon." not in code.lower() and "getecoback-21" not in code.lower()
    print("build_mcp_moisture_tco_suite --selftest: OK (12 non-commercial models, DIN 4108-2 12.6 °C benchmark verified)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        selftest()
        return
    models, default_tariff = load_non_commercial_models()
    OUT_PATH.write_text(render_mjs(models, default_tariff), encoding="utf-8")
    print(f"build_mcp_moisture_tco_suite: wrote {OUT_PATH.relative_to(ROOT)} ({len(models)} models, 2 MCP tools)")


if __name__ == "__main__":
    main()
