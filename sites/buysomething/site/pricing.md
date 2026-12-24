# SourceRadar & TradeTwin AI — Self-Serve Pricing (`pricing.md`)

> Machine-readable pricing & checkout specification for `https://source.agiscorecard.com` (updated 2026-12-24). Zero recurring subscription traps; instant one-time checkout via Creem (Card / Apple Pay, Merchant of Record) or BEP-20 USDT where listed.

## 1. Free Importer & Agent Tools (`$0`)

Zero login, zero credit card, keyless HTTP JSON / CSV / MCP endpoints:

- **2026 Post-IEEPA Landed-Cost Calculator**: `https://source.agiscorecard.com/landed-cost` (HTS base + Section 301 + Section 232 + CBP MPF 0.3464% / ocean HMF 0.125%, shareable URL state)
- **31 USITC-Backed Category HTS & §301 Tear-Down Dossiers**: `https://source.agiscorecard.com/hts/` (1688 factory cost bands, candidate HTS headings from `hts.usitc.gov`, 365-day CPSC recall counts)
- **2026 Tariff Shock & Recall Index**: `https://source.agiscorecard.com/tariff-shock-index` (all 77 Chapter 99 Section 301 headings from 7.5% to 100%, 120-day Federal Register actions, CPSC recall signals)
- **Weekly 10-SKU Sample CSV**: `https://source.agiscorecard.com/packs/sample-2026-W52.csv` (plus `/packs/sample.json`)
- **TradeTwin AI Free Audit & 1–3 SKU Compiler**: `https://source.agiscorecard.com/tradetwin` (`/zh/tradetwin`) — 6-gate exporter AI-readiness scanner + 1–3 SKU `/llms.txt` & `ItemList` JSON-LD export + Shadow-DOM landed-cost widget
- **Keyless 12-Tool MCP & REST Server**: `https://source.agiscorecard.com/api/mcp` (`duty_stack_rules`, `check_import_claim`, `landed_cost`, `duty_passport`, `section_301_ladder`, `classification_rulings`, `import_rule_changes`, `recall_check`, `audit_supplier_page`, `b2b_carton_landed_cost`, `compile_b2b_llms_pack`, `audit_supplier_sitemap`)

## 2. Opportunity Pack — 31 Curated SKUs (`$29` One-Time)

- **Target Buyer**: US/EU importers, Amazon FBA / Shopify D2C brands, sourcing agents comparing China factory spreads before placing a PO.
- **Checkout URL**: `https://source.agiscorecard.com/api/creem/checkout?sku=pack`
- **Payment Methods**: Credit/Debit Card & Apple Pay via Creem (Merchant of Record); instant browser unlock.
- **Deliverables**:
  - Downloadable CSV (Excel/Google Sheets ready) + structured JSON covering all **31 curated picks**
  - Copyable Chinese 1688 search terms + 3-tier price spreads (1688 factory vs. Alibaba vs. US/EU retail)
  - Official USITC candidate HTS headings (`passports.json`) & Section 301 flags
  - Official 365-day CPSC recall counts & compliance checklists (CE, FCC, FDA, EN71, UN38.3, GPSR)
  - Conservative vs. optimistic landed-cost & MOQ cash math (derived data only; no scraped supplier PII)

## 3. TradeTwin AI 50-SKU Exporter Pass (`$39` One-Time)

- **Target Buyer**: China / Asia OEM & ODM factories and B2B exporters making their catalog readable to ChatGPT Search, Perplexity, and AI procurement agents.
- **Checkout URL**: `https://source.agiscorecard.com/api/creem/checkout?sku=tradetwin` (Card / Apple Pay via Creem) or self-serve **39 USDT (BEP-20)** at `https://source.agiscorecard.com/tradetwin#batch`
- **Deliverables**:
  - Batch-compile up to **50 SKUs** from CSV/BOM or website/sitemap auto-extraction into clean `/llms.txt` and `schema.org` `ItemList` (`Product` / `AggregateOffer`) JSON-LD
  - Floor-price-safe 3-tier MOQ FOB guardrails + standalone Shadow-DOM 3-second US/EU landed-cost & sample widget
  - Printable Commercial Receipt for business reimbursement
  - Privacy guarantee: zero customer CSVs or pricing sheets stored on server

## 4. Duty-Stack Truthfulness & Liability Boundary

- **2026 US Duty Stack**: IEEPA reciprocal/fentanyl tariffs were struck down on `2026-02-20`; the `$800` de minimis exemption is suspended indefinitely across all modes since `2026-06-24`; temporary postal flat-duty options expired on `2026-02-28`. Active duties combine HTS base rate + Section 301 (7.5%–100%) + Section 232 (steel/aluminum/derivatives) + CBP MPF (`0.3464%`) + ocean HMF (`0.125%`).
- **Non-Binding Disclaimer**: Candidate HTS headings are research hints derived from `hts.usitc.gov`, not binding CBP rulings. Confirm exact 10-digit HTS classifications and live rates with a licensed customs broker or CBP CROSS (`classification_rulings`).
