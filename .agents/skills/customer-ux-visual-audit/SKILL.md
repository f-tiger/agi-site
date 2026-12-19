---
name: customer-ux-visual-audit
description: Automated multi-viewport Customer-UX visual inspector (Desktop 1440px, Mobile Web 375px, In-App WebView 360px) and autonomous Cloudflare/Creem/GitHub configuration runbook for MOSS-CEO and all 4 OPC houses. Activate before & after any frontend, CRO, analytics, or checkout ship so customer-visible UI/mobile/config defects are found and fixed autonomously without manual Chairman screenshots or manual dashboard setup.
---

# Customer-First Multi-Viewport UX Audit & Autonomous Provisioning Runbook

Activate this skill during **MOSS-CEO (`23:00`)**, **Morning CRO (`07:00`)**, **IC Supervisor (`22:00`)**, **Rainmaker (`21:00`)**, or any UI/CRO/funnel release across `f-tiger/agi-site` and `../siteready-ai`.

## Why This Skill Exists (Permanent Chairman Post-Mortem)
Static unit tests and HTML regexes stay green even when real human customers hit severe visual and conversion breakage:
- **Desktop & Header Bloat**: 3-line wrapped headers, hidden `+ Submit Tool` entries, or checkout headers leaking high-intent buyers back to sister sites (`siteready` -> `agiscorecard`/`baipiaoji`).
- **CTA Color-Semantics Dilution**: 30 identical red buttons (`thedollscout`) or bright green internal buttons stealing clicks from Amazon/Creem outbound monetization CTAs (`getecoback`).
- **Grid Orphan Holes & Blank Media Walls**: 4/8/16 items in 3-column grids leaving 2/3 blank tail rows; giant 9:16 empty vertical video placeholders; unfolded 60-link long-tail link walls.
- **Mobile Web (`375px`) & In-App WebView (`360px` WeChat/TikTok/X/Reddit WKWebView) Breakage**: horizontal overflow, `<16px` inputs triggering iOS auto-zoom, `<44px` tap targets, wide tables overflowing instead of stacking into labeled vertical cards, unreadable shrunken SVGs.
- **Checkout Friction & Price/Config Drift**: re-typing scanned URLs at pricing instead of zero-re-entry pass-through; UI text (`$19` / `tier=fasttrack19`) drifting from live Creem SKUs (`$29` / `prod_5wDp6TvjQW1lnPSMG8yypV`); Turnstile/Pages env vars left unconfigured until the Chairman clicks dashboards manually.
- **GA4 Self-Pollution & `/submit` Spam Traps**: Playwright CI runs polluting production GA4; `/submit` indexed in `sitemap.xml` attracting 46% headless spam PV; `tool_submit_verified` firing prematurely instead of post-200 verified backend acceptance.

## 1. Mandatory Automated Multi-Viewport Inspection (`opc_customer_ux_audit.py`)

Run the Playwright Chromium auditor across **3 real buyer viewports** (`desktop_web 1440x900`, `mobile_web 375x812`, `app_webview_360 360x740` touch DPR 2) with **zero GA4 pollution** (`?ci_audit=1` + `navigator.webdriver` zero-beacon gate).

### Remote Headless Sandbox vs GitHub Actions Split Architecture
Antigravity Remote scheduled containers block non-GitHub external DNS and lack a local Chromium binary. Therefore:
- **In GitHub Actions (`.github/workflows/opc-moss-watchdog.yml`) or interactive devboxes with Chromium & outbound internet**: run real-browser `--mode live --write` and `tools/verify_fleet_live.py --skip-checkout --json data/fleet-live-verify-report.json`, committing fresh artifacts back to `main`.
- **In all 4 Remote Scheduled Houses (`07:00` CRO, `21:00` Rainmaker, `22:00` IC, `23:00` MOSS-CEO)**: NEVER call `--mode live` against external domains; always pull latest `origin/main` and run `--mode ci-read` (executes local static hygiene checks + reads the CI-generated real-Chromium `data/opc-customer-ux-audit.json` without clobbering it).

```bash
# In Remote Scheduled Containers (4 houses — zero external DNS, zero local Chromium):
python3 tools/fleet/opc_customer_ux_audit.py --selftest
python3 tools/fleet/opc_customer_ux_audit.py --mode ci-read --fail-on-p0

# Pre-ship local check when Chromium is installed locally (serves absolute same-site CSS/JS from localDir):
python3 tools/fleet/opc_customer_ux_audit.py --mode local --write

# In GitHub Actions (opc-moss-watchdog.yml) or interactive hosts with Chromium + internet:
python3 tools/fleet/opc_customer_ux_audit.py --mode live --write --fail-on-p0
```

For deep interactive visual review (screenshots, Lighthouse, computed CSS inspection), pair with **Chrome DevTools MCP** (`chrome-devtools-plugin`: `new_page` -> `resize_page` 1440x900 / 375x812 / 360x740 -> `take_screenshot` -> `lighthouse_audit` -> `evaluate_script`). Always append `?ci_audit=1` on live fleet URLs so inspections never contaminate GA4.

## 2. Hard Visual, Mobile & Conversion Acceptance Bar

Every change touching customer-facing HTML/CSS/JS across the 5 active engines (`getecoback.com`, `siteready.agiscorecard.com`, `thedollscout.com`, `source.agiscorecard.com`, `baipiaoji.com`) + `agiscorecard.com` MUST satisfy:

1. **Zero Horizontal Overflow (`0px`)** at `1440px`, `375px`, and `360px` App WebView.
2. **Single-Row Clean Header & Zero Checkout Leak**: desktop top nav `<= 96px`; checkout hosts (`siteready.agiscorecard.com`) NEVER put external ecosystem links in `<header>` (keep them strictly in Footer `ECOSYSTEM`).
3. **Exclusive Monetization CTA Color Semantics**: solid saturated primary color reserved exclusively for monetization actions (Amazon `/dp/` amber/rose, Creem checkout); internal navigation/calculators downgraded to bordered secondary buttons or whole-card links.
4. **Zero Grid Orphan Holes & Zero Blank Media Walls**: match column counts to card counts (`4` or `8` -> `lg:grid-cols-4`; `16` -> category tabs defaulting to `2×3`); replace tall empty video boxes with compact horizontal cards; fold non-core long-tail link walls into native `<details><summary>`.
5. **Mobile Web & App WebView Ergonomics**: every visible text/url/search/email input `>= 16px` with `inputmode="url"` + automatic `https://` prefixing where applicable; interactive buttons/chips/summaries `>= 44px` height; wide tables stamped with `data-label` and stacked as vertical cards at `< 768px`.
6. **Zero-Re-Entry Checkout & Live SKU Parity**: persist scanned URL globally straight into Creem checkout with 1-click unlock next to findings; verify every advertised price and `?tier=` param matches an active live Creem product (`https://api.creem.io/v1/products/search`).
7. **Net-Funnel GA4 & Anti-Spam Integrity**: block `localhost`, `*.pages.dev`, `navigator.webdriver`, `HeadlessChrome|Playwright|Puppeteer|PhantomJS`, `?ci_audit=1`, and `analytics_opt_out=1`; keep `/submit` `noindex, nofollow` + `X-Robots-Tag` + excluded from `sitemap.xml`; fire `tool_submit_verified` strictly after verified backend HTTP 200.

## 3. Autonomous Cloud Configuration Protocol (Zero Manual Chairman Busywork)

NEVER tell the Chairman "please manually configure X in Cloudflare/Creem/GitHub" when an API or MCP tool is available in the session:

1. **Cloudflare Turnstile, Pages & Workers (`cloudflare` MCP `search` + `execute`)**:
   - Inspect Pages projects (`GET /accounts/{accountId}/pages/projects`), Workers settings (`GET /accounts/{accountId}/workers/scripts/{name}/settings`), and Turnstile widgets (`GET /accounts/{accountId}/challenges/widgets`).
   - Auto-create missing Turnstile widgets (`POST /accounts/{accountId}/challenges/widgets`) and merge required `secret_text` env vars into Pages (`PATCH /accounts/{accountId}/pages/projects/{name}`), verifying `beforeProdKeyCount` vs `afterProdKeyCount` and `preservedAllExisting === true`.
   - **`wrangler.toml [vars]` Persistence Law**: Cloudflare Pages `wrangler pages deploy` reconciles all `plain_text` runtime vars from `wrangler.toml [vars]` and **wipes dashboard/API-only `plain_text` vars not declared in `wrangler.toml`** (while preserving `secret_text` secrets). Always declare public non-secret values (e.g., `TURNSTILE_SITE_KEY`, `CREEM_FAST_TRACK_CHECKOUT_URL`, `GA4_MEASUREMENT_ID`) inside `wrangler.toml [vars]`, keep secrets (`TURNSTILE_SECRET_KEY`, `CREEM_API_KEY`, `GA4_MP_API_SECRET`) strictly in Cloudflare `secret_text`, and verify live `/api/submit?config=1` AFTER deployment!
   - **Secret Hygiene**: NEVER return or print `secret` / API key values from MCP scripts or shell commands; sync cross-cloud secrets via GitHub Secrets (`gh secret set` via stdin) + GitHub Actions workflows.
2. **Creem Live Products (`$CREEM_LIVE_API_KEY`)**:
   - Query `https://api.creem.io/v1/products/search` to verify exact live product IDs, USD prices, and live checkout redirects (`307 -> /checkout/...`) before wiring UI copy or env vars.
3. **GA4 Admin API (`$GA4_SERVICE_ACCOUNT_JSON`)**:
   - Service account holds Editor access across the 9 active properties (never touch deprecated `blindtoys/357139677`). Manage `keyEvents`, `dataRetentionSettings` (`FOURTEEN_MONTHS`), and `measurementProtocolSecrets` (`creem-webhook-prod`) directly via API; escalate only if an API empirically returns `403 PERMISSION_DENIED`.
4. **Ship & Live Verify (`opc_git_ship.py` + GitHub Actions)**:
   - Always include `[deploy]` in commit messages when shipping `sites/baipiaoji/**` (and remove untracked `sites/baipiaoji/dist` build artifacts).
   - Monitor GitHub Actions deploy runs via `gh run list` / `gh run view` (which execute `verify-live.mjs` & full live checks on GitHub-hosted runners), and trigger `gh workflow run opc-moss-watchdog.yml` when an immediate fresh Chromium live UX + `fleet-live-verify-report.json` refresh is needed.
