---
name: adversarial-traffic-breakout
description: Surgical diagnostic and breakout playbook for rescuing commercial websites stuck at zero/low organic traffic, Google GSC indexing walls (1/44 or 2/10), Cloudflare WAF crawler self-blocks, or high-dwell zero-click conversion leaks. Activate whenever a site has strong engineering/product depth but fails to break out in real human traffic or paid conversions.
---

# Adversarial Traffic Breakout & High-Dwell Conversion Rescue (`adversarial-traffic-breakout`)

Executes a **red-team forensic audit and 5-step breakout protocol** whenever a live website is stuck in traffic famine (`<1,000` denoised external engaged sessions/28d) or converting `0` buyers despite high visitor dwell (`>=30s–300s`).

---

## Step 1 — Red-Team Self-Sabotage Audit (Unchoke Hidden Blockers in 15 Minutes)

Before blaming "market demand", verify the site is not silently choking its own crawlers and buyers:
1. **Cloudflare WAF / CDN `403` Probe**: Test `/robots.txt`, `/llms.txt`, `/<indexnow-key>.txt`, `/.well-known/ucp`, `/pricing.md`, `/feed.xml`, and `/api/creem/checkout` from cloud IPs and AI crawler User-Agents. Fix WAF Rule 01 immediately if managed/ASN challenges block IndexNow verification or AI search bots.
2. **Crawl-Budget Bloat & Sitemap Spoofing Check**:
   - Strip `new Date().toISOString()` dynamic `<lastmod>` spoofing (causes Google GSC to distrust the entire sitemap).
   - Apply `noindex, follow` to `0`-impression combinatoric/thin pages and off-topic legacy tools so domain quality density rises (proven on `thedollscout.com` `+131%–144% MoM` Google Organic lift).
   - Confirm `llms.txt` conforms to v2.1 (**zero `## Optional` headings**).
3. **Bot Foam De-Noising**: Strip datacenter cities (`Ashburn`, `Quincy`, `Council Bluffs`, `Boardman`), fake viewports (`800x600`, `1600x1600`), `Direct + Windows + 1920x1080` bot clusters, CI Playwright traffic (`?ci_audit=1`), and automated `/submit` browser agents (`CASE-BOT-005`) so you see real human baseline (`D-1` and `7d`).

---

## Step 2 — Borrow `DR 96` External Authority Boats (Escape `DR-0` Island)

Because `99%` of AI answer citations come from third-party ecosystems and `DR-0` domains sit in Google's sandbox:
1. **Export First-Party Empirical Data as CC-BY-4.0 Packages**: Compile real on-disk calculator matrices, tariff/price shocks, or cohort audits (e.g., `n=273` storefronts audited) into Frictionless `datapackage.json` + CSV/JSON.
2. **Autonomous Satellite GitHub Mirror + Weekly Releases**: Host a dedicated public GitHub repo with a pull-based GitHub Actions cron (`contents: write`, Python `3.12`) that syncs the dataset weekly, publishes semantic Releases, and ships copy-pasteable `n8n` JSON workflows / GitHub Actions calling your live public endpoints.
3. **SHA-256 Content-Hash Delta IndexNow + WebSub**: Push only genuinely new/changed canonical URLs to `api.indexnow.org` (feeding Bing, ChatGPT Search, DuckDuckGo, Perplexity) and ping `pubsubhubbub.appspot.com` for Atom/RSS feeds.

---

## Step 3 — Dual-Format YouTube BOFU Search Capture (`75.1%` Google AI Overview Wedge)

Google AI Overviews cite YouTube on `75.1%` of BOFU buying queries and `87%` of product comparisons (`IND-YTR-003`):
1. **16:9 BOFU Search Walkthrough Packaging**:
   - **Title (`<70` chars, zero `' - '` dashes)**: Include concrete `$`/`€` cost contrast (`>=10x` spread -> `10.12x` view multiplier, e.g. `(555 € vs. 45 €)`), first-person/test framing (`4.90x`), and `[Brackets]` (`2.98x`).
   - **Description**: Line 1 clickable tracked destination URL + `00:00` Key-Moments chapter timestamps matching buyer sub-questions.
   - **Visuals**: High-contrast `1280x720` triple-element thumbnail baked at `0.55s` + real Playwright live calculator interactions (never static slide shows).
2. **Shorts-to-16:9 Bridge (`IND-YTR-004`)**:
   - Keep Shorts `<=15–25s` (`2.72x` reach), `1–10` word punchy description (`1.74x`), prime-time schedule only, FFmpeg burned short-code visual bridge (`/go · #XX`), and cross-link topic-matched Shorts to the 16:9 BOFU video so viewers get a clickable conversion path.

---

## Step 4 — Zero-Link Empirical Proof & Pre-Scanned `1:30` Agency Wedge (`0 -> 1` Human Ignition)

For B2B cold-start (`$0 -> $1K -> $10K MRR`):
1. **Pre-Scanned Zero-Re-Entry Teardowns (`IND-ZERO-001` Senja Playbook)**: Never pitch abstract features. Pre-scan live public target domains first and share 2–3 undeniable, factual DOM/compliance defects with a prefilled zero-signup link (`/check/<domain>`).
2. **Agency `1:30` Multiplier (`IND-ZERO-003`)**: Prioritize Shopify/WooCommerce/web agencies (`1` agency partner = `20–50` merchant stores, turning compliance into billable retainer revenue for the agency) while strictly blocking unsolicited `DE_EU` cold email (`UWG § 7`) and enterprise giants.
3. **Zero-Link Empirical Community Tables (`IND-YTR-001` / `IND-ZERO-002`)**: Prepare `95%-value-in-post`, `100%` URL-free native Markdown benchmark tables for manual founder review (`auto_post_allowed: false` — never run Reddit/HN auto-posting bots).

---

## Step 5 — High-Dwell Zero-Click Last-1cm Rescue

Inspect every URL with `>=2` external human users, `>=30s` average dwell, and `0` commercial clicks:
- **Friction Removal**: Replace crypto-only or login-gated walls with `0`-hop card checkout (`/api/creem/checkout`) and `$9.90` impulse Tripwires (`100%` credited toward full tiers).
- **Direct Merchant Shelf**: Replace leaky `/s?k=` search fallbacks with `5`-gate verified direct `/dp/<ASIN>` cards directly below the primary calculator output.
- **Mobile & WebView Integrity (`360px`)**: Verify primary CTA is visible without scrolling past empty boxes, uses a single exclusive action color, and passes `360px` In-App WebView geometry checks.

<!-- AUTO_EVOLVED_OPERATIONAL_MEMORY:START -->
---

## Auto-Evolved Operational Memory (`opc_skill_evolver.py` · Outcome-Driven RSI)

> Automatically synthesized by the Four-House Skill Evolution Loop from denoised GA4 `v2`, settled payment/affiliate ledgers, `T+1/T+3/T+7` experiment verdicts, `PPoS < 0.08` early-stops, and monotonic `RATCHET-*` locks. Never wait for manual prompt updates — apply these live empirical rules immediately.

- **Live 7-Day Sprouting Query Clusters (Clone Off-Site via `DR 96` + 16:9 BOFU Video + Delta IndexNow)**:
  - `E2_siteready_b2b` `/` (`10u/7d` external): Clone query cluster onto DR-96 dataset + 16:9 BOFU video + IndexNow.
  - `E2_siteready_b2b` `/eu-battery` (`8u/7d` external): Clone query cluster onto DR-96 dataset + 16:9 BOFU video + IndexNow.
  - `E2_siteready_b2b` `/check/[domain]` (`3u/7d` external): Clone query cluster onto DR-96 dataset + 16:9 BOFU video + IndexNow.
  - `E1_getecoback_de_au` `/guide/was-bedeutet-btu.html` (`2u/7d` external via `bing / organic`): Clone query cluster onto DR-96 dataset + 16:9 BOFU video + IndexNow.
- **Live High-Dwell (`>=30s`) Zero-Click Leak Rescues**:
  - `E1_getecoback_de_au` `/guide/was-bedeutet-btu.html` (`7u`, `314s` dwell, `bing / organic`, `0` clicks): Inject above-fold `$9.90` Tripwire / 0-hop Creem / 5-gate `/dp/`.
  - `E4_buysomething_sourceradar` `/` (`7u`, `230s` dwell, `chatgpt.com / ai-assistant`, `0` clicks): Inject above-fold `$9.90` Tripwire / 0-hop Creem / 5-gate `/dp/`.
  - `F0_agiscorecard_feeder` `/aschenbrenner-q3-2026-letter` (`8u`, `70s` dwell, `cn.bing.com / referral`, `0` clicks): Inject above-fold `$9.90` Tripwire / 0-hop Creem / 5-gate `/dp/`.
  - `F0_agiscorecard_feeder` `/situational-awareness-predictions` (`5u`, `51s` dwell, `chatgpt.com / ai-assistant`, `0` clicks): Inject above-fold `$9.90` Tripwire / 0-hop Creem / 5-gate `/dp/`.
- **Retired Zero-Lift Tactics (Never Repeat During Famine)**:
  - `cmo-3line-creem-partition-1227` (`PPoS < 0.08 FUTILITY_STOP`): Do NOT repeat isolated on-site modal/copy tweaks without external traffic injection.
  - `bpj-creem-29-79-auto-fulfill-1228` (`PPoS < 0.08 FUTILITY_STOP`): Do NOT repeat isolated on-site modal/copy tweaks without external traffic injection.
  - `v26-eco-clicked-guides-dp-share-1231` (`PPoS < 0.08 FUTILITY_STOP`): Do NOT repeat isolated on-site modal/copy tweaks without external traffic injection.
<!-- AUTO_EVOLVED_OPERATIONAL_MEMORY:END -->
