# TradeTwin AI — MVP Release, Measurement & Commercial Readiness Record (2026-11-30)

## 1. Intended Buyer & Positioning
- **Primary Buyer (ICP)**: Export-oriented OEM/ODM manufacturers and B2B independent-site operators (`外贸独立站工厂 / 工贸一体团队`) in high-spec categories (CNC/sheet metal, custom packaging, industrial connectors/cables, LED/enclosures, medical/lab consumables) spending `$1,500–$10,000/mo` on Google Ads, trade shows, or B2B directories while losing AI-sourcing shortlists and sample conversions due to PDF/JPG-locked specifications and `"Contact Us"` pricing friction.
- **Canonical & Private Routes**:
  - English Buyer & Global Exporter Workbench: `https://source.agiscorecard.com/tradetwin`
  - Chinese Exporter Workbench (`中文工作台`): `https://source.agiscorecard.com/zh/tradetwin`
  - Bilingual Vertical Playbooks (6 generated routes): `/tradetwin/{cnc-enclosures,custom-packaging,electronics-assemblies}` and `/zh/tradetwin/{cnc-enclosures,custom-packaging,electronics-assemblies}`
  - Standalone Cross-Origin Shadow-DOM Widget: `https://source.agiscorecard.com/embed/tradetwin-widget.js`
  - Private Purchase-Delivery Token Claim Route (Analytics & Indexing Excluded): `https://source.agiscorecard.com/delivery/tradetwin-pack`
  - Worker APIs: `POST /api/tradetwin/scan`, `POST /api/tradetwin/batch`, `GET /api/tradetwin/status`, `POST /api/tradetwin/webhook`, `GET /api/tradetwin/claim`

## 2. Concrete Free vs. Paid Value & Honest Payment Readiness
- **Free Value (Live Today)**:
  1. Unlimited live HTTPS URL and raw HTML-paste B2B AI-Sourcing & Conversion Readiness audits across 6 deterministic gates + 1-click Step 2 Builder auto-fill (`tradetwin_autofill_own`) + downloadable developer fix checklist (`.md`).
  2. Five tailored buyer-intent verification prompts for live multi-session (`n=3–5`) testing in ChatGPT Search, Perplexity, and Claude.
  3. Single-SKU Spec-to-Agent & 3-Second Guardrailed Landed-Cost Pack Builder + **Multi-SKU CSV/BOM Batch Compiler (`1–3` SKUs free)** generating `/llms.txt`, `ItemList` JSON-LD, and `/specs-catalog.md` (zero CSV retained on server).
  4. Six bilingual manufacturing playbooks synced daily with `duty-stack.json`, `s301-ladder.json`, and `recalls.json`.
- **First-Dollar Paid Wedge (`50-SKU Batch Compiler Pass` — `$39` One-Time)**:
  - Unlocks `4–50` SKUs per CSV/TSV batch compile via a stateless HMAC receipt token (`tt_<session>.<hmac>`) verified against `tradetwin_orders` (supports both Stripe `Stripe-Signature` and Creem `creem-signature` / `x-creem-signature`). See `sites/buysomething/docs/TRADETWIN-OWNER-CHECKOUT-SETUP.md`.
- **Scale Recurring Offer (`TradeTwin Pro Cloud` — `$149/mo` | `¥6,800/yr` Planned)**:
  - Multi-SKU (`50–200 SKU`) raw PDF/Excel cloud hosting, centralized US/EU tariff rule auto-sync across embedded widgets, and corporate-email-gated formal quote routing.
- **Actual Payment Readiness (`not_yet_configured` — Fail-Closed)**:
  - Until the owner sets `TRADETWIN_PAYMENT_LINK`, `TRADETWIN_WEBHOOK_SECRET`, and `TRADETWIN_TOKEN_SECRET`, `/api/tradetwin/status` returns `configured: false, selling: false, mode: "closed"`, `/api/tradetwin/webhook` & `/api/tradetwin/claim` return HTTP `503`, and `marketing_queue.py` holds `tradetwin-batch50-pass` in `blocked: ["live_checkout_not_ready"]`. Verified revenue today is `$0`.

## 3. Measurement, Privacy Exclusions & Fleet Account Coverage
- **GA4 Property**: `G-FZXLMBB5QB` (`buysomething` -> `source.agiscorecard.com` in `tools/fleet-analytics/registry.json`), default analytics without consent popup, preserving footer opt-out toggle, DNT/GPC/QA exclusions, and isolated frame across all 15 public pages.
- **Sanitized Route-Bound Business Events (`tools/fleet-analytics/business.mjs`)**:
  - Allowed only on `source.agiscorecard.com` public TradeTwin workbenches and playbooks (`/tradetwin`, `/zh/tradetwin`, `/tradetwin/<vertical>`, `/zh/tradetwin/<vertical>`) with `{ name }` only:
    - Own-input actions: `tradetwin_scan_own`, `tradetwin_autofill_own`, `tradetwin_pack_own`, `tradetwin_export_own`, `tradetwin_batch_free_own`, `tradetwin_batch_paid_own`
    - Demo/preset actions (strictly separated): `tradetwin_scan_demo`, `tradetwin_pack_demo`, `tradetwin_export_demo`, `tradetwin_batch_free_demo`
    - Playbook & intent actions (non-revenue): `tradetwin_playbook_copy`, `tradetwin_checkout_open`, `tradetwin_pilot_intent`
- **Explicit Private Purchase-Delivery & Widget Exclusions**:
  1. `/delivery/tradetwin-pack` (`site/delivery/tradetwin-pack.html`): Exempted in `tools/fleet-analytics/coverage.py` (`private-purchase-delivery`), rejected in `business.mjs`, excluded from `autopilot/config/buysomething.json` and `sitemap.xml`, strips `?session_id=` / `?checkout_id=` via `history.replaceState`, and served by `worker.js` with `Cache-Control: private, no-store`, `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`, and zero D1 `page_view` logging.
  2. `/embed/tradetwin-widget.js`: Standalone Shadow-DOM script embedded on external exporter sites; sets zero cookies and sends zero beacons to GA4 or SourceRadar.
- **First-Party D1 Telemetry (`sites/buysomething/worker.js`)**:
  - `tradetwin_scan`, `tradetwin_action` (13 allowlisted fixed labels), and `tradetwin_paid` + `tradetwin_orders` (`paid` vs `refunded`), surfaced in `/api/pulse` `money` (`tradetwin_checkout_ready`, `tradetwin_funnel_28d`, `tradetwin_orders_by_state`) and evaluated daily by `tools/fleet/evolution.py`.
- **Shared Fleet Account Integration**:
  - All 8 public TradeTwin workbench and playbook pages use `header.site-header` + paired `hreflang` links (`en` <-> `zh`), automatically receiving the unified language switcher and `Free account / 免费账户` PKCE entry via `withFleetAccount`.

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
