# TradeTwin AI — MVP Release, Measurement & Commercial Readiness Record (2026-11-30)

## 1. Intended Buyer & Positioning
- **Primary Buyer (ICP)**: Export-oriented OEM/ODM manufacturers and B2B independent-site operators (`外贸独立站工厂 / 工贸一体团队`) in high-spec categories (CNC/sheet metal, custom packaging, industrial connectors/cables, LED/enclosures, medical/lab consumables) spending `$1,500–$10,000/mo` on Google Ads, trade shows, or B2B directories while losing AI-sourcing shortlists and sample conversions due to PDF/JPG-locked specifications and `"Contact Us"` pricing friction.
- **Canonical Routes**:
  - English Buyer & Global Exporter Workbench: `https://source.agiscorecard.com/tradetwin`
  - Chinese Exporter Workbench (`中文工作台`): `https://source.agiscorecard.com/zh/tradetwin`
  - Standalone Cross-Origin Shadow-DOM Widget: `https://source.agiscorecard.com/embed/tradetwin-widget.js`
  - SSRF-Safe Live Audit Endpoint: `POST https://source.agiscorecard.com/api/tradetwin/scan`

## 2. Concrete Free vs. Paid Value & Honest Payment Readiness
- **Free Value (Live Today)**:
  1. Unlimited live HTTPS URL and raw HTML-paste B2B AI-Sourcing & Conversion Readiness audits across 6 deterministic gates (`robots.txt` citation-bot policy vs `GPTBot` training opt-out, `Product`/`AggregateOffer` JSON-LD, extractable HTML spec tables vs PDF/JPG traps, verifiable text certifications, MOQ/CBM/Incoterms closer, and 2026 tariff freshness).
  2. Five tailored buyer-intent verification prompts for live multi-session (`n=3–5`) testing in ChatGPT Search, Perplexity, and Claude.
  3. Single-SKU Spec-to-Agent & 3-Second Guardrailed Landed-Cost Pack Builder exporting:
     - Shadow-DOM `<script>` widget (confidential Indicative FOB range + master carton CBM + 2026 official US/EU duty stack + sample/24h PI closer);
     - Semantic HTML engineering spec table + `Product` JSON-LD;
     - Agent-readable `/specs.md`.
- **Planned Paid Offer (`TradeTwin Pro Cloud` — `$149/mo` | `¥6,800/yr`)**:
  - Multi-SKU (`50–200 SKU`) batch PDF/Excel ingestion, hosted edge spec hub, centralized US/EU tariff rule sync across all embedded widgets, and corporate-email-gated formal quote routing.
- **Actual Payment Readiness (`not_yet_configured` — Explicitly Disclosed)**:
  - No Stripe/Creem or corporate RMB payment credentials are configured yet (`verified revenue = $0`).
  - Both `/tradetwin` and `/zh/tradetwin` state `Pilot Queue · Zero Charge Today / 内测排队 · 当前 0 扣费` and route waitlist signups through the existing zero-billing `/subscribe` D1 queue. No fake checkout buttons or synthetic payment events exist.

## 3. Measurement, Privacy & Fleet Account Coverage
- **GA4 Property**: `G-FZXLMBB5QB` (`buysomething` -> `source.agiscorecard.com` in `tools/fleet-analytics/registry.json`), default analytics without consent popup, preserving footer opt-out toggle, DNT/GPC/QA exclusions, and isolated frame.
- **Sanitized Route-Bound Business Events (`tools/fleet-analytics/business.mjs`)**:
  - Allowed only on `source.agiscorecard.com` paths `['/tradetwin', '/zh/tradetwin']` with `{ name }` only (any extra field such as `url`, `sku`, `fob`, or `email` is rejected as `null`):
    - Own-input actions: `tradetwin_scan_own`, `tradetwin_pack_own`, `tradetwin_export_own`
    - Demo/preset actions (strictly separated): `tradetwin_scan_demo`, `tradetwin_pack_demo`, `tradetwin_export_demo`
    - Pilot waitlist intent (non-revenue): `tradetwin_pilot_intent`
- **First-Party D1 Telemetry (`sites/buysomething/worker.js`)**:
  - `tradetwin_scan` (`live_ok` | `waf_blocked` | `paste_ok`) and `tradetwin_action` (7 allowlisted fixed labels only), aggregated in `/api/pulse` `money` (`tradetwin_scan_28d`, `tradetwin_action_28d`), zero customer URLs or HTML persisted.
- **Widget Privacy Exemption**:
  - `/embed/tradetwin-widget.js` is a standalone script embedded on third-party exporter domains; it sets zero cookies and sends zero beacons to GA4 or SourceRadar.
- **Shared Fleet Account Integration**:
  - Both `/tradetwin` and `/zh/tradetwin` use `header.site-header` + paired `hreflang` links (`en` <-> `zh`), automatically receiving the unified language switcher and `Free account / 免费账户` PKCE entry via `withFleetAccount`.

## 4. Three-Pass Prompt / Spec Optimization & Two-Pass Adversarial Audit
- **Three-Pass Content & Prompt Refinement**:
  1. *Pass 1 (Accuracy)*: Aligned every tariff formula with `site/duty-stack.json` (`MPF 0.3464%` with `$33` formal-entry floor placeholder, `HMF 0.125%` ocean, `$800` de minimis suspended `2026-06-24`, IEEPA struck down `2026-02-20`).
  2. *Pass 2 (Exporter Objection Handling)*: Replaced rigid public unit prices with 3-tier **Indicative FOB Guardrails** so factories protect floor prices from domestic competitors while still giving Western buyers instant landed-cost ranges.
  3. *Pass 3 (Agent Retrieval Fidelity)*: Separated citation bots (`OAI-SearchBot`, `PerplexityBot`, `Claude-SearchBot`) from training bots (`GPTBot`, `Google-Extended`) so factories can block training scraping without disappearing from AI buyer search.
- **Two-Pass Adversarial Security & Honesty Review**:
  1. *Adversarial Pass 1 (SSRF & XSS)*: Added manual-redirect validation (`<= 3` hops, re-checking every `Location` against `validateScanTarget` to block `302 -> 127.0.0.1` SSRF), `250 KB` stream cap, same-origin check on `POST /api/tradetwin/scan`, and `<\/script>` + HTML escaping across JSON-LD, HTML tables, and Shadow-DOM widget attributes.
  2. *Adversarial Pass 2 (Zero Fabrication & Legal Boundary)*: Verified missing `htsBasePct` refuses calculation rather than guessing; EU import VAT is separated from CIF duty as recoverable for EORI-registered B2B importers; WAF `403/503` responses produce an honest firewall diagnostic + HTML-paste fallback rather than guessed scores.

## 5. Evidence Required to Unlock Paid Scale & Remaining Uncertainties
- **14-Day Validation Gate (Owner-Authorized Paid Search / Content Test Once Ready)**:
  - Require `>= 50` real `tradetwin_scan_own` completions, `>= 15` `tradetwin_export_own` downloads/copies, and `>= 3` qualified factory pilot inquiries (`tradetwin_pilot_intent` / corporate interviews) before investing engineering time into multi-SKU hosted cloud infrastructure.
- **Remaining Uncertainties**:
  1. Some exporter origin servers deploy aggressive geo/bot firewalls that return `403` to cloud-IP scanners; `Paste HTML Source` mode provides an immediate deterministic fallback, while verified browser-rendered audits remain future Pro scope.
  2. Payment rails (`Creem` / `Stripe` / corporate RMB account) are not yet connected (`$0` verified revenue); intent events (`tradetwin_pilot_intent`) measure waitlist demand only, never revenue.
