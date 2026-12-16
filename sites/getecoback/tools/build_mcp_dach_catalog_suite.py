#!/usr/bin/env python3
"""Generate sites/getecoback/src/mcp-dach-catalog-suite.mjs deterministically
from data/product-catalog.json (non-commercial fields only; zero affiliate links).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "data/product-catalog.json"
OUT = ROOT / "src/mcp-dach-catalog-suite.mjs"


def build() -> None:
    raw = json.loads(CATALOG.read_text(encoding="utf-8"))
    cats = [
        {
            "id": c["id"],
            "name": c["name"],
            "intro": c["intro"],
            "no_purchase": c["no_purchase"],
            "category_url": f"https://getecoback.com/produkte/{c['id']}.html",
        }
        for c in raw["categories"]
    ]
    prods = [
        {
            "id": p["id"],
            "category": p["category"],
            "brand": p["brand"],
            "name": p["name"],
            "variant": p["variant"],
            "role": p["role"],
            "facts": p["facts"],
            "limit": p["limit"],
            "official_source": p["source"],
            "checked": p["checked"],
        }
        for p in raw["products"]
        if p.get("status") == "verified"
    ]

    code = f"""// Auto-generated from data/product-catalog.json (non-commercial evidence only; zero affiliate links).
const CATEGORIES = {json.dumps(cats, ensure_ascii=False, indent=2)};

const PRODUCTS = {json.dumps(prods, ensure_ascii=False, indent=2)};

const CATEGORY_ALIASES = {{
  luftreiniger: 'luftreiniger',
  air_purifier: 'luftreiniger',
  airpurifier: 'luftreiniger',
  ventilatoren: 'ventilatoren',
  ventilator: 'ventilatoren',
  fan: 'ventilatoren',
  fans: 'ventilatoren',
  hygrometer: 'hygrometer',
  thermo_hygrometer: 'hygrometer',
  dampfreiniger: 'dampfreiniger',
  steam_cleaner: 'dampfreiniger',
  fenstersauger: 'fenstersauger',
  window_vac: 'fenstersauger',
  window_vacuum: 'fenstersauger',
  'nass-trockensauger': 'nass-trockensauger',
  nass_trockensauger: 'nass-trockensauger',
  wet_dry_vac: 'nass-trockensauger',
  bodenstaubsauger: 'bodenstaubsauger',
  staubsauger: 'bodenstaubsauger',
  vacuum: 'bodenstaubsauger',
  vacuum_cleaner: 'bodenstaubsauger',
  heizluefter: 'heizluefter',
  fan_heater: 'heizluefter',
  heater: 'heizluefter',
  waeschetrockner: 'waeschetrockner',
  waermepumpentrockner: 'waeschetrockner',
  dryer: 'waeschetrockner',
  heat_pump_dryer: 'waeschetrockner',
  wasserkocher: 'wasserkocher',
  kettle: 'wasserkocher',
  heissluftfritteusen: 'heissluftfritteusen',
  airfryer: 'heissluftfritteusen',
  air_fryer: 'heissluftfritteusen',
  kontaktgrills: 'kontaktgrills',
  kontaktgrill: 'kontaktgrills',
  contact_grill: 'kontaktgrills',
}};

const SPARE_PART_RULES = [
  {{
    id: 'miele-compact-fjm',
    match: /compact\\s*c[12]|complete\\s*c1|\\bs6\\d{{0,3}}\\b|\\bs4\\d{{0,3}}\\b|\\bfjm\\b|12421180/i,
    part_name: 'Miele HyClean Pure FJM (rote Halteplatte)',
    part_number: '12421180',
    compatible_models: 'Compact C1, Compact C2, Complete C1, S6000–S6999 (S6), S4000–S4999 (S4)',
    trap_warning: 'Nicht mit Complete C2 / C3 (GN 12421170, blau) verwechseln! Compact C2 braucht zwingend FJM.',
    specific_guide_url: 'https://getecoback.com/guide/miele-staubsaugerbeutel-gn-oder-fjm.html',
    prefill_query: 'serie=compact-c1-c2',
  }},
  {{
    id: 'miele-complete-gn',
    match: /complete\\s*c[23]|classic\\s*c1|\\bs8\\d{{0,3}}\\b|\\bs5\\d{{0,3}}\\b|\\bs2\\d{{0,3}}\\b|\\bgn\\b|12421170|12498270/i,
    part_name: 'Miele HyClean Pure GN (blaue Halteplatte)',
    part_number: '12421170 (4er) / 12498270 (XXL 16er)',
    compatible_models: 'Complete C2, Complete C3, Classic C1, S8000–S8999 (S8), S5, S2',
    trap_warning: 'Passt NICHT in Compact C2 oder Complete C1 (diese brauchen FJM 12421180). HEPA-Kassette vorab getrennt prüfen.',
    specific_guide_url: 'https://getecoback.com/guide/miele-staubsaugerbeutel-gn-oder-fjm.html',
    prefill_query: 'serie=complete-c2-c3',
  }},
  {{
    id: 'miele-guard-tu-co',
    match: /guard\\s*[sml]1|12557060|12557080|\\bhyclean\\s*(?:pure\\s*)?(?:tu|co)\\b/i,
    part_name: 'Miele HyClean Pure TU (Guard S1 / L1) bzw. CO (Guard M1)',
    part_number: '12557060 (TU für Guard S1/L1) · 12557080 (CO für Guard M1)',
    compatible_models: 'Miele Guard S1, Guard L1 (TU) und Guard M1 (CO)',
    trap_warning: 'Guard M1 nutzt CO (12557080), während Guard S1 und L1 TU (12557060) nutzen. Am Typenschild abgleichen.',
    specific_guide_url: 'https://getecoback.com/guide/miele-staubsaugerbeutel-gn-oder-fjm.html',
    prefill_query: 'serie=guard-s1-l1',
  }},
  {{
    id: 'miele-ambiguous-c2',
    match: /miele.*\\bc2\\b|\\bc2\\b.*miele/i,
    part_name: 'Typenschild zuerst prüfen: Complete C2 = GN (12421170) vs. Compact C2 = FJM (12421180)',
    part_number: 'ambiguous_c2_check_nameplate',
    compatible_models: 'Nur „Miele C2“ ohne Zusatz Complete/Compact ist mehrdeutig.',
    trap_warning: 'Warte mit der Bestellung! Lies an der Geräteunterseite ab, ob dort Complete C2 (GN) oder Compact C2 (FJM) steht.',
    specific_guide_url: 'https://getecoback.com/guide/miele-staubsaugerbeutel-gn-oder-fjm.html',
    prefill_query: 'serie=nur-c2',
  }},
  {{
    id: 'kaercher-sc3-cartridge',
    match: /sc\\s*3|1\\.513-650\\.0|2\\.863-018\\.0|4054278026213/i,
    part_name: 'Kärcher Entkalkungskartusche (groß)',
    part_number: '2.863-018.0 (EAN 4054278026213)',
    compatible_models: 'Kärcher SC 3 EasyFix (1.513-650.0)',
    trap_warning: 'Beim Neugerät liegt bereits eine Kartusche bei. Passt NICHT in SC 1 Multi (2.863-104.0) und wird im SC 2 / SC 4 (Kessel) nicht genutzt.',
    specific_guide_url: 'https://getecoback.com/guide/kaercher-sc3-sc1-entkalkungskartusche.html',
    prefill_query: 'scmodel=sc3-easyfix',
  }},
  {{
    id: 'kaercher-sc1-cartridge',
    match: /sc\\s*1|1\\.516-404\\.0|2\\.863-104\\.0|4066529064912/i,
    part_name: 'Kärcher Entkalkungskartusche klein',
    part_number: '2.863-104.0 (EAN 4066529064912)',
    compatible_models: 'Kärcher SC 1 Multi (1.516-404.0)',
    trap_warning: 'Nicht mit der großen SC-3-Kartusche 2.863-018.0 verwechseln.',
    specific_guide_url: 'https://getecoback.com/guide/kaercher-sc3-sc1-entkalkungskartusche.html',
    prefill_query: 'scmodel=sc1-multi',
  }},
  {{
    id: 'kaercher-wd3-kfi357',
    match: /wd\\s*3|1\\.628-130\\.0|kfi\\s*357|2\\.863-314\\.0|4054278777689/i,
    part_name: 'Kärcher Vliesfilterbeutel KFI 357 (4 Stück)',
    part_number: '2.863-314.0 (EAN 4054278777689)',
    compatible_models: 'Kärcher WD 3 V-17/4/20 (1.628-130.0)',
    trap_warning: 'Passt nicht in WD 4 (KFI 487). Beim Aufsaugen freier Flüssigkeit Vliesbeutel zwingend vorher entnehmen.',
    specific_guide_url: 'https://getecoback.com/guide/kaercher-wd3-wd4-filterbeutel.html',
    prefill_query: 'wdcase=wd3-trocken',
  }},
  {{
    id: 'kaercher-wd4-kfi487',
    match: /wd\\s*[456]|1\\.628-270\\.0|kfi\\s*487|2\\.863-006\\.0|4039784945241/i,
    part_name: 'Kärcher Vliesfilterbeutel KFI 487 (4 Stück)',
    part_number: '2.863-006.0 (EAN 4039784945241)',
    compatible_models: 'Kärcher WD 4 P V-20/5/22 (1.628-270.0) & freigegebene WD 4–6 Ausführungen',
    trap_warning: 'Beim Nasssaugen freier Flüssigkeiten Beutel vorab ausbauen.',
    specific_guide_url: 'https://getecoback.com/guide/kaercher-wd3-wd4-filterbeutel.html',
    prefill_query: 'wdcase=wd4-trocken',
  }},
  {{
    id: 'coffee-philips-aquaclean',
    match: /aquaclean|ca6903|ep2220|ep2231|philips.*kaffee|philips.*series/i,
    part_name: 'Philips AquaClean Kalk- und Wasserfilter',
    part_number: 'CA6903/10 (1er) · CA6903/22 (2er)',
    compatible_models: 'Philips EP2220/10, EP2231/40 und Vollautomaten mit AquaClean-Tankkennzeichnung',
    trap_warning: 'Filter vor dem Einsetzen entlüften, im Menü aktivieren und vor jedem Entkalken aus dem Tank nehmen.',
    specific_guide_url: 'https://getecoback.com/guide/kaffeevollautomat-wasserfilter-zuordnung.html',
    prefill_query: 'maschine=philips-ep22',
  }},
  {{
    id: 'coffee-siemens-bosch-intenza',
    match: /eq\\.?6|te653|te654|17008835|17008836|verocafe|tie20301|tcz7003|tcz7033|intenza/i,
    part_name: 'Siemens / Bosch BRITA Intenza Wasserfilter',
    part_number: 'Siemens 17008835 (1er) / 17008836 (3er) · Bosch TCZ7003 / TCZ7033',
    compatible_models: 'Siemens EQ.6 plus (TE653501DE/13, TE654509DE/12) & Bosch VeroCafe (TIE20301)',
    trap_warning: 'Vollständige E-Nr. inklusive Index hinter dem Schrägstrich (/12, /13) am Typenschild prüfen.',
    specific_guide_url: 'https://getecoback.com/guide/kaffeevollautomat-wasserfilter-zuordnung.html',
    prefill_query: 'maschine=siemens-eq6',
  }},
  {{
    id: 'coffee-delonghi-dlsc002',
    match: /delonghi|de'longhi|magnifica|ecam22|dlsc002/i,
    part_name: 'De’Longhi Wasserfilter DLSC002',
    part_number: 'DLSC002',
    compatible_models: 'De’Longhi Magnifica S ECAM22.110.B & freigegebene ECAM-Baureihen',
    trap_warning: 'Filter vor dem Eindrücken unter Wasser füllen, damit keine Luftblase die Pumpe blockiert.',
    specific_guide_url: 'https://getecoback.com/guide/kaffeevollautomat-wasserfilter-zuordnung.html',
    prefill_query: 'maschine=delonghi-ecam',
  }},
  {{
    id: 'bosch-stacking-wtz',
    match: /wtz\\s*27400|wtz\\s*27410|wqg241001|waeschesaeule|verbindungssatz|zwischenbaurahmen/i,
    part_name: 'Bosch Verbindungssatz WTZ27400 (mit Auszug) oder WTZ27410 (ohne Auszug)',
    part_number: 'WTZ27400 · WTZ27410',
    compatible_models: 'Passende 60-cm-Bosch-Wasch-Trocken-Säule (z. B. Trockner WQG241001 auf 60-cm-Bosch-Waschmaschine > 55 cm Tiefe)',
    trap_warning: 'Waschmaschine immer unten! Auf Slimline-Waschmaschinen (< 55 cm Tiefe) nicht ohne Sonderfreigabe montieren.',
    specific_guide_url: 'https://getecoback.com/guide/bosch-waeschesaeule-wtz27400-wtz27410.html',
    prefill_query: 'tiefe=standard-auszug',
  }},
  {{
    id: 'danfoss-rtl-incompatible',
    match: /\\brtl\\b|fjvr|ruecklauftemperatur/i,
    part_name: 'Nicht kompatibel: RTL-Rücklauftemperaturbegrenzer (Fußbodenheizung)',
    part_number: 'incompatible_rtl_valve',
    compatible_models: 'Kein Raumluft-Funkthermostat zulässig',
    trap_warning: 'Ein RTL-Ventil begrenzt die Wassertemperatur der Fußbodenheizung und darf NICHT durch ein smartes Heizkörperthermostat ersetzt werden.',
    specific_guide_url: 'https://getecoback.com/guide/danfoss-ventil-adapter-erkennen.html',
    prefill_query: 'flansch=rtl',
  }},
  {{
    id: 'danfoss-rav-34',
    match: /\\brav\\b|34\\s*mm/i,
    part_name: 'Danfoss RAV Adapter (Ø ~34 mm) + Stiftverlängerung',
    part_number: 'Danfoss RAV → M30 × 1,5 inkl. Pin-Extension',
    compatible_models: 'Altbau-Heizkörperventile Danfoss RAV (~34 mm Hals mit 4 Kerben)',
    trap_warning: 'Ohne die kleine Stiftverlängerung auf dem Ventilstößel erreicht der Thermostatmotor den Schließpunkt nicht!',
    specific_guide_url: 'https://getecoback.com/guide/danfoss-ventil-adapter-erkennen.html',
    prefill_query: 'flansch=rav34',
  }},
  {{
    id: 'danfoss-ravl-26',
    match: /\\bravl\\b|26\\s*mm/i,
    part_name: 'Danfoss RAVL Klemmadapter (Ø ~26 mm)',
    part_number: 'Danfoss RAVL → M30 × 1,5',
    compatible_models: 'Danfoss RAVL (~26 mm glatter Hals mit 4 Kerben)',
    trap_warning: 'Vor Bestellung prüfen, ob RAVL im Lieferumfang des Thermostats liegt (nicht mit RA 23 mm verwechseln).',
    specific_guide_url: 'https://getecoback.com/guide/danfoss-ventil-adapter-erkennen.html',
    prefill_query: 'flansch=ravl26',
  }},
  {{
    id: 'danfoss-ra-23',
    match: /danfoss|\\bra\\b|23\\s*mm/i,
    part_name: 'Danfoss RA Adapter auf M30 × 1,5 (Ø ~23 mm, Messing empfohlen)',
    part_number: 'Danfoss RA (23 mm, 4 Kerben) → M30 × 1,5',
    compatible_models: 'Danfoss RA Klickventil (~23 mm Flansch) für FRITZ!Smart Thermo 302, tado° X, Homematic IP, Bosch II',
    trap_warning: 'Weiche Kunststoff-Klemmringe rutschen bei 65 °C Vorlauf oft nach und leeren die Batterien — Metalladapter sitzt spielfrei.',
    specific_guide_url: 'https://getecoback.com/guide/danfoss-ventil-adapter-erkennen.html',
    prefill_query: 'flansch=ra23',
  }},
];

export const dachCatalogSuite = [
  {{
    name: 'typenschild_ersatzteil_zuordnung',
    description:
      'Ordnet deutsche Haushaltsgeräte-Ersatzteile und Ventiladapter anhand von Typenschild, E-Nr. oder Flanschmaß fehlkauffrei zu (Miele GN/FJM/TU/CO, Kärcher SC 3/SC 1 & WD 3/WD 4, Kaffee-Wasserfilter Philips/Siemens/Bosch/De’Longhi, Bosch Wäschesäule WTZ, Danfoss RA/RAV/RAVL/RTL). — Resolve exact German appliance spare-part numbers, EANs, and radiator valve adapters from nameplate or flange mm.',
    page: '/produkte.html',
    required: ['suchanfrage'],
    properties: {{
      suchanfrage: {{
        type: 'string',
        description: 'Modell vom Typenschild, Teilenummer oder Ventilmaß (DE/EN), z. B. "Miele Compact C2", "Kärcher SC 3 1.513-650.0", "Siemens EQ.6 TE653501DE/13", "Danfoss RAV 34 mm".',
      }},
    }},
    calculate({{ suchanfrage }}) {{
      const q = String(suchanfrage || '').trim();
      if (q.length < 2 || q.length > 160) {{
        throw new RangeError('Suchanfrage zwischen 2 und 160 Zeichen erforderlich.');
      }}
      for (const rule of SPARE_PART_RULES) {{
        if (rule.match.test(q)) {{
          return {{
            status: rule.part_number.startsWith('ambiguous') ? 'typenschild_nachpruefen' :
              rule.part_number.startsWith('incompatible') ? 'nicht_kompatibel' : 'zugeordnet',
            rule_id: rule.id,
            empfohlenes_teil: rule.part_name,
            teilenummer: rule.part_number,
            passende_modelle: rule.compatible_models,
            fehlkauf_hinweis: rule.trap_warning,
            spezialratgeber_url: rule.specific_guide_url,
            prefill_interactive_url: `${{rule.specific_guide_url}}?${{rule.prefill_query}}&utm_source=mcp&utm_medium=agent_tool`,
          }};
        }}
      }}
      return {{
        status: 'offen_typenschild_pruefen',
        hinweis: 'Keine eindeutige Kurzregel getroffen. Vollständige E-Nr. / 8-stellige Gerätenummer am Typenschild ablesen oder im Gesamtkatalog prüfen.',
        spezialratgeber_url: 'https://getecoback.com/produkte.html#ersatzteile-pruefen',
        prefill_interactive_url: 'https://getecoback.com/produkte.html?utm_source=mcp&utm_medium=agent_tool#ersatzteile-pruefen',
      }};
    }},
    example: {{
      args: {{ suchanfrage: 'Miele Compact C2' }},
      expect: {{ status: 'zugeordnet', teilenummer: '12421180' }},
    }},
  }},
  {{
    name: 'produktkategorie_modellvergleich',
    description:
      'Vergleicht die 48 nach deutschen Herstellerquellen geprüften Haushaltsgeräte in 12 Produktgruppen (Luftreiniger, Bodenstaubsauger, Dampfreiniger, Fenstersauger, Nass-/Trockensauger, Wärmepumpentrockner, Heizlüfter, Hygrometer, Heißluftfritteusen, Wasserkocher, Kontaktgrills, Ventilatoren) ohne Werbelinks. — Compare verified DACH household appliance specs, roles, and pre-purchase limits across 12 categories.',
    page: '/produkte.html',
    required: ['kategorie'],
    properties: {{
      kategorie: {{
        type: 'string',
        description: 'Deutsche oder englische Produktgruppe (z. B. luftreiniger, bodenstaubsauger, dampfreiniger, fenstersauger, nass-trockensauger, waeschetrockner, heizluefter, hygrometer, heissluftfritteusen, wasserkocher, kontaktgrills, ventilatoren — oder air_purifier, vacuum, steam_cleaner, air_fryer, dryer, kettle).',
      }},
      filter: {{
        type: 'string',
        description: 'Optionaler Suchfilter innerhalb der Kategorie (Marke oder Merkmal, z. B. "Bosch", "133 mm", "Dual").',
      }},
    }},
    calculate({{ kategorie, filter }}) {{
      const key = String(kategorie || '').trim().toLowerCase().replace(/[\\s-]+/g, '_');
      const resolved = CATEGORY_ALIASES[key] || CATEGORY_ALIASES[String(kategorie || '').trim().toLowerCase()];
      if (!resolved) {{
        return {{
          status: 'unbekannte_kategorie',
          verfuegbare_kategorien: CATEGORIES.map(c => ({{ id: c.id, name: c.name, url: c.category_url }})),
        }};
      }}
      const cat = CATEGORIES.find(c => c.id === resolved);
      const needle = typeof filter === 'string' && filter.trim() ? filter.trim().toLowerCase() : '';
      const models = PRODUCTS.filter(p => p.category === resolved && (
        !needle || `${{p.brand}} ${{p.name}} ${{p.variant}} ${{p.role}} ${{p.facts}}`.toLowerCase().includes(needle)
      ));
      return {{
        status: 'verifiziert',
        kategorie_id: cat.id,
        kategorie_name: cat.name,
        einordnung: cat.intro,
        vorhandenes_weiter_nutzen: cat.no_purchase,
        modelle_anzahl: models.length,
        modelle: models,
        kategorie_url: cat.category_url,
        prefill_interactive_url: `${{cat.category_url}}?utm_source=mcp&utm_medium=agent_tool`,
      }};
    }},
    example: {{
      args: {{ kategorie: 'fenstersauger' }},
      expect: {{ status: 'verifiziert', kategorie_id: 'fenstersauger', modelle_anzahl: 4 }},
    }},
  }},
];
"""
    OUT.write_text(code, encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)} ({len(prods)} products across {len(cats)} categories)")


if __name__ == "__main__":
    build()
