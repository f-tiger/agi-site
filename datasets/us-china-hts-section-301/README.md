# US-China HTS Tariff, Section 301 Duty Stack & CPSC Recall Dataset (CC-BY-4.0)

Open, reproducible **China → US landed-cost & regulatory dataset** maintained weekly by **[SourceRadar (`source.agiscorecard.com`)](https://source.agiscorecard.com)**. Built for Amazon FBA / TikTok Shop importers, supply-chain analysts, and AI research agents verifying **post-IEEPA 2026 US tariff stacks** (HTS base MFN + Section 301 + MPF/HMF, with the `$800` de minimis suspended indefinitely).

- **Latest release**: `2026-W52` (generated `2026-12-21`) | **Covered weeks**: `2026-W51, 2026-W52`
- **License**: [CC BY 4.0](LICENSE) — free to use, chart, and cite with attribution to `SourceRadar (source.agiscorecard.com)`
- **Interactive calculator & live rule tracker**: [`source.agiscorecard.com/landed-cost`](https://source.agiscorecard.com/landed-cost) · [`/sourcing-margins`](https://source.agiscorecard.com/sourcing-margins) · [`/import-rule-changes`](https://source.agiscorecard.com/import-rule-changes) · [`/hts`](https://source.agiscorecard.com/hts)
- **Keyless MCP Server (12 tools for Claude/Cursor/Codex)**: [`source.agiscorecard.com/mcp`](https://source.agiscorecard.com/mcp)
- **Full weekly 31-SKU Margin Pack (`$29`) / 50-SKU TradeTwin Pack (`$39`)**: [`source.agiscorecard.com/packs`](https://source.agiscorecard.com/packs) *(only free public samples & official agency extracts are mirrored here)*

## Files Included

| File | Description | Source & Cadence |
| --- | --- | --- |
| `datasets/sample-2026-W52.csv` | Latest free 10-SKU sample CSV with 1688 FOB bands, est. US tariff %, worst-case landed cost, retail multiple, candidate HTS8 & CPSC recalls | First-party derived public sample (weekly) |
| `datasets/tariff-history.csv` | Longitudinal tracker (`62` SKU-week rows across `2026-W51, 2026-W52`) tracking tariff % and landed-cost shifts | First-party weekly archive |
| `datasets/duty-stack.json` | `7` active China → US duty rules, MPF/HMF fees, and `4` superseded pre-2026 claims | Dated official sources (`updated 2026-09-16`) |
| `datasets/s301-ladder.json` | `77` official USITC Chapter 99 subchapter III headings (`7.5%, 10%, 15%, 25%, 50%, 100%` additional duty tiers) | `hts.usitc.gov` REST export (`2026-12-05`) |
| `datasets/recalls.json` | 365-day CPSC recall keyword hits across `31` product categories (`11` categories with >=1 hit) | `saferproducts.gov` REST API (`2026-12-21`) |
| `datasets/import-rule-changes.json` | `26` recent Federal Register documents affecting general US import rules | Federal Register API (`2026-12-21`) |
| `templates/google-sheets/hts-section-301-ai-audit-3000.csv` | Formula-injection-safe **Google Sheets `Fill with Gemini` & `=AI()` 3,000-SKU bulk tariff triage CSV** (`=AI(G2)` populates up to 3,000 rows per request with clickable cell-level web source citations) | First-party workflow template |
| `datapackage.json` | Frictionless Open Data Package metadata with SHA-256 checksums | Auto-generated |

## Bulk 3,000-SKU Audit in Google Sheets (`=AI()` + Web Citations)

1. Import [`templates/google-sheets/hts-section-301-ai-audit-3000.csv`](./templates/google-sheets/hts-section-301-ai-audit-3000.csv) (or download [`/packs/sample-sheets-ai-3000-hts-triage.csv`](https://source.agiscorecard.com/packs/sample-sheets-ai-3000-hts-triage.csv)) into Google Sheets.
2. In Column `H2`, enter `=AI(G2)` and drag/fill across your PO sheet (Google Sheets `Fill with Gemini` processes up to **3,000 cells per request** with clickable cell-level web citations on Google AI Pro/Ultra & Workspace Business/Enterprise Standard/Plus).
3. Need all 31 verified USITC HTS8 + Section 301 + CPSC recall CSV/JSON benchmarks (`$29`) or a 50-SKU custom catalog compiler (`$39`)? Unlock instantly at [`https://source.agiscorecard.com/packs`](https://source.agiscorecard.com/packs).

## Latest Free 10-SKU Snapshot (`2026-W52`)

| SKU | Product | Category | Candidate HTS8 | MFN Rate | Est. Total Tariff % | Worst-Case Landed | US Retail | Multiple | CPSC Recalls (365d) | Live Calculator |
| --- | --- | --- | :---: | :---: | :---: | ---: | :---: | ---: | :---: | --- |
| `veg-chopper` | 14-in-1 Vegetable Chopper | Kitchen | `8210.00.00` | 3.7% | 33% | $5.92 | $25–$35 | 4.22x | 0 | [`/hts/veg-chopper`](https://source.agiscorecard.com/hts/veg-chopper) |
| `heatless-curler` | Heatless Curling Set | Hair Tools | `9615.90.60` | 11% | 38% | $3.01 | $12–$25 | 3.99x | 0 | [`/hts/heatless-curler`](https://source.agiscorecard.com/hts/heatless-curler) |
| `flip-straw-bottle` | Flip-Straw Dual-Lid Water Bottle | Drinkware | `3924.10.40` | 3.4% | 33% | $6.99 | $22–$40 | 3.15x | 1 | [`/hts/flip-straw-bottle`](https://source.agiscorecard.com/hts/flip-straw-bottle) |
| `vac-consumables` | Robot-Vacuum Compatible Consumables Kit | Home Cleaning | `8508.70.00` | Free | 33% | $4.96 | $15–$35 | 3.02x | 1 | [`/hts/vac-consumables`](https://source.agiscorecard.com/hts/vac-consumables) |
| `massage-gun` | Mini Massage Gun (Type-C) | Recovery & Wellness | `9019.10.60` | Free | 33% | $9.98 | $30–$100 | 3.01x | 0 | [`/hts/massage-gun`](https://source.agiscorecard.com/hts/massage-gun) |
| `cosmetic-organizer` | Rotating Clear Cosmetics Organizer | Home Storage | `3924.90.56` | 3.4% | 33% | $6.99 | $18–$35 | 2.58x | 0 | [`/hts/cosmetic-organizer`](https://source.agiscorecard.com/hts/cosmetic-organizer) |
| `walking-pad` | Foldable Walking Pad | Home Fitness | `9506.91.00` | 4.6% | 33% | $162.63 | $199–$299 | 1.22x | 1 | [`/hts/walking-pad`](https://source.agiscorecard.com/hts/walking-pad) |
| `mamian-skirt` | Modern Mamian (Horse-Face) Skirt | New Chinese Style | `6204.59.30` | 16% | 40% | $17.40 | $20–$60 | 1.15x | 0 | [`/hts/mamian-skirt`](https://source.agiscorecard.com/hts/mamian-skirt) |
| `car-fridge` | Compressor Car Fridge (Dual-Zone) | Auto & Overlanding | `8418.69.01` | Free | 33% | $178.25 | $199–$399 | 1.12x | 0 | [`/hts/car-fridge`](https://source.agiscorecard.com/hts/car-fridge) |
| `aroma-diffuser` | Smart Aroma Diffuser + Car Vent Clip | Home Fragrance | `8509.80.50` | 4.2% | 33% | $23.31 | $25–$129 | 1.07x | 0 | [`/hts/aroma-diffuser`](https://source.agiscorecard.com/hts/aroma-diffuser) |

## Post-IEEPA Superseded Figures (Do Not Use in 2026 Margin Models)

- **$800 de minimis exemption still applies to small parcels** — `false since 2026-06-24`. CBP suspended the exemption indefinitely for postal and for all other modes. ([source](https://www.federalregister.gov/documents/2026/06/24/2026-12670/indefinite-suspension-of-the-de-minimis-exemption-for-merchandise-arriving-through-all-modes-other))
- **Postal flat duty of $80 to $200 per item** — `expired 2026-02-28`. The temporary flat-rate option lapsed; postal parcels are assessed ad valorem. ([source](https://regulations.justia.com/regulations/fedreg/2026/06/24/2026-12669.html))
- **Courier shipments pay about 54% ad valorem, or $100 flat per shipment** — `dead since 2026-02-20`. Those figures were tied to the IEEPA tariff orders struck down by the Supreme Court. ([source](https://www.wilmerhale.com/en/insights/client-alerts/20260220-supreme-court-strikes-down-ieepa-tariffs-what-now))
- **'Reciprocal' baseline tariffs apply on top of the stack** — `dead since 2026-02-20`. Imposed under IEEPA; struck down in Learning Resources, Inc. v. Trump. ([source](https://www.congress.gov/crs-product/LSB11398))

## 365-Day CPSC Recall Keyword Hits (`recalls.json`, window since `2025-12-21`)

| Product Slug | CPSC Keyword Recall Hits (365d) | Live Dossier |
| --- | ---: | --- |
| `cable-powerbank` | 6 | [`/hts/cable-powerbank`](https://source.agiscorecard.com/hts/cable-powerbank) |
| `hair-dryer` | 3 | [`/hts/hair-dryer`](https://source.agiscorecard.com/hts/hair-dryer) |
| `robot-pet` | 3 | [`/hts/robot-pet`](https://source.agiscorecard.com/hts/robot-pet) |
| `smart-plug` | 2 | [`/hts/smart-plug`](https://source.agiscorecard.com/hts/smart-plug) |
| `blender-bottle` | 1 | [`/hts/blender-bottle`](https://source.agiscorecard.com/hts/blender-bottle) |
| `bottle-warmer` | 1 | [`/hts/bottle-warmer`](https://source.agiscorecard.com/hts/bottle-warmer) |
| `flip-straw-bottle` | 1 | [`/hts/flip-straw-bottle`](https://source.agiscorecard.com/hts/flip-straw-bottle) |
| `leg-boots` | 1 | [`/hts/leg-boots`](https://source.agiscorecard.com/hts/leg-boots) |
| `solar-camp-lights` | 1 | [`/hts/solar-camp-lights`](https://source.agiscorecard.com/hts/solar-camp-lights) |
| `vac-consumables` | 1 | [`/hts/vac-consumables`](https://source.agiscorecard.com/hts/vac-consumables) |
| `walking-pad` | 1 | [`/hts/walking-pad`](https://source.agiscorecard.com/hts/walking-pad) |

> Official CPSC keyword matches flag category risk (`365d` window) — a hit means the product keyword appeared in a recall title, not that a specific supplier or SKU is recalled.

## Recent Federal Register US Import Rule Changes (Latest 5 of `26`)

- **2026-12-16** (`2026-25558`): [Notice of Determination in the Section 301 Investigation of Acts, Policies, and Practices of Mexico Relating to Structural Excess Capacity and Production in Manufacturing Sectors](https://www.federalregister.gov/documents/2026/12/16/2026-25558/notice-of-determination-in-the-section-301-investigation-of-acts-policies-and-practices-of-mexico)
- **2026-12-15** (`2026-25588`): [Protecting Americans From Foreign Extremism](https://www.federalregister.gov/documents/2026/12/15/2026-25588/protecting-americans-from-foreign-extremism)
- **2026-12-15** (`2026-25497`): [Determination of Trade Surplus in Certain Sugar and Syrup Goods and Sugar-Containing Products of Chile, Morocco, Costa Rica, the Dominican Republic, El Salvador, Guatemala, Honduras, Nicaragua, Peru, Colombia, and Panama](https://www.federalregister.gov/documents/2026/12/15/2026-25497/determination-of-trade-surplus-in-certain-sugar-and-syrup-goods-and-sugar-containing-products-of)
- **2026-12-04** (`2026-24600`): [Technical Corrections to the Harmonized Tariff Schedule of the United States](https://www.federalregister.gov/documents/2026/12/04/2026-24600/technical-corrections-to-the-harmonized-tariff-schedule-of-the-united-states)
- **2026-12-03** (`2026-24559`): [Notice of Determination and Request for Comments Concerning Proposed Action in the Section 301 Investigation of Acts, Policies, and Practices of Cambodia Relating to Structural Excess Capacity and Production in Manufacturing Sectors](https://www.federalregister.gov/documents/2026/12/03/2026-24559/notice-of-determination-and-request-for-comments-concerning-proposed-action-in-the-section-301)

Full list: `datasets/import-rule-changes.json` and [`source.agiscorecard.com/import-rule-changes`](https://source.agiscorecard.com/import-rule-changes).

## Live Category HTS8 & Section 301 Tear-Down Calculators (`31` pages)

- [`/hts/aroma-diffuser`](https://source.agiscorecard.com/hts/aroma-diffuser)
- [`/hts/blender-bottle`](https://source.agiscorecard.com/hts/blender-bottle)
- [`/hts/bottle-warmer`](https://source.agiscorecard.com/hts/bottle-warmer)
- [`/hts/cable-powerbank`](https://source.agiscorecard.com/hts/cable-powerbank)
- [`/hts/car-fridge`](https://source.agiscorecard.com/hts/car-fridge)
- [`/hts/carpet-cleaner`](https://source.agiscorecard.com/hts/carpet-cleaner)
- [`/hts/cosmetic-organizer`](https://source.agiscorecard.com/hts/cosmetic-organizer)
- [`/hts/flip-straw-bottle`](https://source.agiscorecard.com/hts/flip-straw-bottle)
- [`/hts/hair-dryer`](https://source.agiscorecard.com/hts/hair-dryer)
- [`/hts/heatless-curler`](https://source.agiscorecard.com/hts/heatless-curler)
- [`/hts/led-mask`](https://source.agiscorecard.com/hts/led-mask)
- [`/hts/leg-boots`](https://source.agiscorecard.com/hts/leg-boots)
- [`/hts/litter-box`](https://source.agiscorecard.com/hts/litter-box)
- [`/hts/mamian-skirt`](https://source.agiscorecard.com/hts/mamian-skirt)
- [`/hts/massage-gun`](https://source.agiscorecard.com/hts/massage-gun)
- [`/hts/moon-chair`](https://source.agiscorecard.com/hts/moon-chair)
- [`/hts/panku-shirt`](https://source.agiscorecard.com/hts/panku-shirt)
- [`/hts/pet-feeder`](https://source.agiscorecard.com/hts/pet-feeder)
- [`/hts/pet-fountain`](https://source.agiscorecard.com/hts/pet-fountain)
- [`/hts/pill-organizer`](https://source.agiscorecard.com/hts/pill-organizer)
- [`/hts/pruning-set`](https://source.agiscorecard.com/hts/pruning-set)
- [`/hts/robot-pet`](https://source.agiscorecard.com/hts/robot-pet)
- [`/hts/rollator`](https://source.agiscorecard.com/hts/rollator)
- [`/hts/smart-plug`](https://source.agiscorecard.com/hts/smart-plug)
- [`/hts/solar-camp-lights`](https://source.agiscorecard.com/hts/solar-camp-lights)
- [`/hts/solar-storage`](https://source.agiscorecard.com/hts/solar-storage)
- [`/hts/spin-scrubber`](https://source.agiscorecard.com/hts/spin-scrubber)
- [`/hts/tea-set`](https://source.agiscorecard.com/hts/tea-set)
- [`/hts/vac-consumables`](https://source.agiscorecard.com/hts/vac-consumables)
- [`/hts/veg-chopper`](https://source.agiscorecard.com/hts/veg-chopper)
- [`/hts/walking-pad`](https://source.agiscorecard.com/hts/walking-pad)

## Citation

```bibtex
@dataset{sourceradar_us_china_hts_301_2026_W52,
  author = {SourceRadar},
  title = {US-China HTS Tariff, Section 301 Duty Stack and CPSC Recall Dataset (2026-W52)},
  year = {2026},
  url = {https://github.com/f-tiger/agi-site/tree/main/datasets/us-china-hts-section-301},
  note = {Canonical interactive calculators at https://source.agiscorecard.com/hts — CC-BY-4.0}
}
```

## Disclaimer

This dataset provides non-binding research references derived from public USITC, CBP, USTR, CPSC, and Federal Register records plus SourceRadar public sample rows. Confirm formal 10-digit HTSUS classification, Section 301 list exclusions, and product-safety compliance with a licensed US customs broker before shipping commercial cargo.
