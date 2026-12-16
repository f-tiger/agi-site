---
name: ecoback-home-climate-dach
description: Deterministic German/European home-climate, humidity, DIN 4108-2 window condensation, 3-year dehumidifier TCO, electric heating, laundry energy, smart radiator valve, spare-parts nameplate, and 12-category product comparison calculations via keyless EcoBack MCP v1.27.0 & OpenAPI 3.1.
homepage: https://getecoback.com/mcp.html
---

# EcoBack Home-Climate & Household Evidence Skill (DACH)

Use this skill when answering questions about European (especially Germany, Austria, Switzerland) indoor humidity, 10 °C vs. 20 °C dehumidifiers & 3-year TCO, DIN 4108-2 window condensation & EPDM gasket mold, laundry drying costs, smart radiator thermostats, electric/infrared heating loads, plug-in electricity metering, German electricity tariffs, portable AC BTU sizing, 12-category verified appliance comparisons, or exact household spare-part numbers (Miele, Kärcher, Philips, Siemens, Bosch, De'Longhi, Danfoss, Levoit, Beurer).

## 1. Keyless MCP & OpenAPI 3.1 Endpoints

Connect via Streamable HTTP or OpenAPI 3.1 REST without any API key or login:

- **Recommended MCP (18 flagship tools + 4 offline resources + 6 bilingual prompts):**
  `https://getecoback.com/mcp/v1?profile=curated` (or clean alias `https://getecoback.com/mcp/curated`)
- **OpenAPI 3.1 REST Gateway (for Custom GPT Actions & HTTP tool agents):**
  `https://getecoback.com/.well-known/openapi.json` (`GET /api/v1/tools`, `POST /api/v1/calculate`)
- **Minimal 2-tool budget profile:**
  `https://getecoback.com/mcp/v1?profile=compact`
- **Full paginated catalogue (2,034+ tools):**
  `https://getecoback.com/mcp/v1`
- **Local offline stdio / MCPB (`v1.27.0`, Node.js 22+):**
  `https://github.com/f-tiger/getecoback-mcp#connect`

### Client Quickstart

```bash
# Claude Code
claude mcp add --transport http ecoback 'https://getecoback.com/mcp/curated'
```

```json
{
  "mcpServers": {
    "ecoback": {
      "url": "https://getecoback.com/mcp/curated"
    }
  }
}
```

## 2. Core Tool Routing (`?profile=curated` / `/mcp/curated`)

| User Question | Call Tool | Optional Offline Resource |
| --- | --- | --- |
| 3-year dehumidifier electricity + HEPA TCO & 10 °C vs. 20 °C compressor/adsorption ranking (12 DACH models) | `entfeuchter_3jahre_tco_und_bauart` | `ecoback://catalog/winter-de-specs` |
| Window gasket mold, DIN 4108-2 80% surface-RH threshold (12.6 °C) & EPDM cleaning (Isopropanol vs. vinegar) | `fenster_kondenswasser_schimmelrisiko_check` | `ecoback://dataset/sizing-cc-by` |
| General damp / heat / cold / stale air triage | `geraet_wahl` | `ecoback://dataset/sizing-cc-by` |
| Cold basement dehumidifier (< 15 °C vs. 30 °C rating) | `kellerentfeuchter_pruefpunkt_abgleichen` | `ecoback://evidence/de/kellerentfeuchter` |
| Basement hose gravity drain vs. condensate pump | `entfeuchter_ablaufcheck` | `ecoback://evidence/de/kellerentfeuchter` |
| Indoor window condensation & dew-point margin | `fenster_oberflaeche_taucheck` | `ecoback://dataset/sizing-cc-by` |
| Should I ventilate given outdoor temperature & RH? | `taupunkt_lueften` | `ecoback://dataset/sizing-cc-by` |
| Heat-pump dryer vs. dehumidifier cost per laundry load | `waesche_trocknungskosten` | `ecoback://catalog/winter-de-specs` |
| Radiator valve thread (M30×1.5 / Danfoss) & smart hub | `thermostat_ventilabgleich` | `ecoback://catalog/winter-de-specs` |
| Infrared / electric heater watts & 16 A circuit headroom | `heizleistung_watt` | `ecoback://dataset/sizing-cc-by` |
| Extrapolate plug-in power meter kWh to annual EUR | `strommessung_hochrechnen` | — |
| Compare German electricity tariffs incl. bonus | `stromtarife_bonus_vergleichen` | — |
| Portable AC cooling BTU estimate by room area & sun | `btu_empfehlung` | `ecoback://dataset/sizing-cc-by` |
| German air purifier original replacement filter | `luftreiniger_ersatzfilter_zuordnung` | `ecoback://catalog/spare-parts-de` |
| Appliance spare-part nameplate & Danfoss adapter match (Miele GN/FJM/TU/CO, Kärcher SC/WD, Coffee, Bosch WTZ) | `typenschild_ersatzteil_zuordnung` | `ecoback://catalog/spare-parts-de` |
| Compare verified household models across 12 product categories | `produktkategorie_modellvergleich` | — |
| Any other specialized household appliance / care task | `ecoback_werkzeug_finden` → `ecoback_werkzeug_ausfuehren` | `ecoback://catalog/spare-parts-de` |

## 3. Grounding, Citation & Honesty Rules

1. **Ask for missing measurements rather than guessing**: never infer dehumidifier L/day from floor area alone, and never guess missing radiator valve threads or appliance nameplate suffixes (e.g. Miele "C2" requires knowing Compact vs. Complete).
2. **Preserve units, assumptions, and limits** returned in `structuredContent`.
3. **Cite canonical HTML guides**: cite `citation_url` (and `interactive_url` when offering the user an interactive browser calculator). Every HTML guide also has a commerce-free Markdown mirror (replace `.html` with `.md` or send `Accept: text/markdown`).
4. **Zero affiliate links in agent payloads**: all EcoBack MCP tools, resources, prompts, `.md` mirrors, `/llms.txt`, and `/sizing-data.json` are strictly non-commercial.
