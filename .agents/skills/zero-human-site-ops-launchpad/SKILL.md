---
name: zero-human-site-ops-launchpad
description: "Turnkey 8-Layer Zero-Human Site Operations Launchpad & Replication Playbook. Activate when launching a new commercial website/product, auditing an existing site's autonomous growth and monetization readiness, or replicating f-tiger's proven WAF-open, UCP/AI-ready, DR-96 open-data, 16x9 YouTube BOFU, delta-IndexNow, and self-serve Tripwire stack onto Site #N."
---

# 8-Layer Zero-Human Site Operations Launchpad (`zero-human-site-ops-launchpad`)

Stamps the complete, battle-tested **Zero-Human Operations Stack** onto any new or existing website so it never suffers from `DR-0` isolation, Cloudflare WAF self-blocking, bot-polluted analytics, or high-dwell `$0` conversion leaks.

> **Anti-Dilution Gate (`LAW_2_SINGLE_SPEARHEAD_NO_DILUTION`)**: Before spinning up a brand-new standalone domain inside an active solo-founder portfolio, confirm the current primary spearhead has either achieved `>=$100` settled 30d net cash (`>=3` paid orders) OR the founder explicitly authorized launching the new domain.

---

## 1. Quick-Start CLI (`opc_site_launchpad.py`)

When running inside `agi-site` (or copy `tools/fleet/opc_site_launchpad.py` into any target repo):

```bash
# 1. Self-test the 8-layer auditor & scaffolder
PYTHONPATH=. python3 tools/fleet/opc_site_launchpad.py --selftest

# 2. Scaffold a 100/100 (Grade A+) 8-Layer starter kit for a new site
PYTHONPATH=. python3 tools/fleet/opc_site_launchpad.py \
  --scaffold-blueprint /path/to/new-site \
  --domain newproduct.example.com \
  --site-slug newproduct \
  --archetype b2b_saas   # choices: b2b_saas | affiliate_calculator | open_data_directory | agent_protocol

# 3. Audit any existing site directory (0..100 score + exact remediation commands)
PYTHONPATH=. python3 tools/fleet/opc_site_launchpad.py \
  --audit-site /path/to/site \
  --domain example.com

# 4. Audit all canonical fleet domains and write readiness matrix
PYTHONPATH=. python3 tools/fleet/opc_site_launchpad.py --audit-fleet --write
```

---

## 2. The 8 Mandatory Layers (12.5 pts each = 100/100 Grade `A+`)

### Layer 1 — WAF & Crawler Open-Door Contract (`L1_WAF_AND_CRAWLER_OPEN_DOOR`)
- **`robots.txt`**: Explicitly allow `OAI-SearchBot`, `GPTBot`, `ClaudeBot`, `PerplexityBot`, and declare `Sitemap: https://<domain>/sitemap.xml`.
- **`llms.txt` (Nov 2026 v2.1)**: Root `llms.txt` linking calculators, `/pricing.md`, `/.well-known/ucp`, and CC-BY-4.0 datasets — **never use the deprecated `## Optional` heading** (causes crawlers to skip URLs).
- **IndexNow `<32-hex>.txt` + Cloudflare WAF Rule 01**: Serve `<32-hex>.txt` at root AND allowlist it alongside `/robots.txt`, `/llms.txt`, `/pricing.md`, `/.well-known/ucp`, `/api/creem/checkout*`, AI search bots, and read-only verification probes in Cloudflare WAF Rule 01 so datacenter ASN rules never return `HTTP 403`.

### Layer 2 — Agentic Commerce & WCAG 2.2 AA Baseline (`L2_AGENTIC_COMMERCE_AND_WCAG`)
- **`/.well-known/ucp` + `<link rel="ucp">`**: Publish Universal Commerce Protocol JSON manifest with concrete SKU prices and checkout endpoints.
- **`/pricing.md`**: Clean Markdown pricing table (`$0` free utility + `$9.90` impulse Tripwire + `$29/$79/$499` core tiers).
- **SSR JSON-LD & WCAG `6/6`**: Server-rendered `SoftwareApplication` / `Dataset` + `Offer` (`price`, `priceCurrency`, `availability`), `<html lang="...">`, `<header>`, `<main>`, `<h1>`, labeled `<form>` controls (`font-size >= 16px`, tap targets `>= 44px`), and zero horizontal overflow at `360px` WebView / `375px` Mobile / `1440px` Desktop.

### Layer 3 — Denoised GA4 & Anti-Bot Funnel Telemetry (`L3_DENOISED_GA4_AND_TELEMETRY`)
- Start GA4 by default on public marketing pages without a first-visit consent wall (preserving footer opt-out & statutory zero-cookie document isolation where required).
- Wire **concrete business outcome events** (`calculator_completed`, `checkout_started`, `affiliate_click`, `badge_copied`) — never judge growth on raw pageviews.
- Apply permanent anti-bot stripping: 9 fake viewports (`800x600`, `1600x1600`, `1280x1200`, etc.), 11 cloud datacenter cities (`Council Bluffs`, `Boardman`, `Ashburn`, `Quincy`, etc.), `?ci_audit=1` / `navigator.webdriver`, and `CASE-BOT-005` automated submitter filters.

### Layer 4 — `DR 96` Open-Data & OSS Boat-Borrowing (`L4_DR96_OPEN_DATA_BOAT`)
- Package the site's core empirical benchmark as a **CC-BY-4.0 Frictionless `datapackage.json` + CSV/JSON** dataset.
- Configure a **pull-based public GitHub mirror repository** (`auto-sync-dataset.yml` using native `GITHUB_TOKEN`, zero fragile cross-repo PAT dependency) that pulls fresh data weekly and publishes semantic GitHub Releases + `n8n` / GitHub Action templates linking back to the site's BOFU calculator.

### Layer 5 — Search-First BOFU Calculator + 16:9 Video / Short Bridge (`L5_SEARCH_BOFU_AND_VIDEO_BRIDGE`)
- Anchor the site on an interactive first-party **BOFU Calculator, Live Public Leaderboard, or Zero-Signup URL Checker** (never a static blog).
- Pair with automated **16:9 YouTube BOFU Search Walkthroughs** (`<70`-char zero-dash title, `>=10x` `$`/`€` savings contrast for `10.12x` view multiplier, `00:00` Key-Moments chapters for Google AI Overviews, `0.55s` baked high-contrast cover, line-1 clickable link) and auto-link topic-matched `<=25s` Shorts.

### Layer 6 — 1-to-8 Atomizer & SHA-256 Delta Discovery Push (`L6_ATOMIZER_AND_DELTA_DISCOVERY`)
- Maintain truthful static content `<lastmod>` in `sitemap.xml` (never per-request `new Date().toISOString()`).
- Serve `/feed.xml` (Atom/RSS) with WebSub hub `<link rel="hub" href="https://pubsubhubbub.appspot.com/"/>`.
- Wire into daily SHA-256 content-hash delta `IndexNow` push and weekly `opc_content_atomizer.py` 1-to-8 flagship launch packs (`auto_post_allowed: false`).

### Layer 7 — Last-1cm Self-Serve Cash & Free Viral Artifact (`L7_LAST_1CM_CASH_AND_VIRAL_BC`)
- **Cash Rail**: Place a `$9.90` impulse Tripwire (`100%` credited toward Pro upgrade), `0`-hop `/api/creem/checkout` card button, or `5`-gate verified direct `/dp/` product shelf right at the moment of peak utility completion.
- **Viral `b_c > 0` Artifact**: Offer a `100%` free, zero-signup embeddable SVG scorecard badge, iframe widget, or watermarked share card so users and top-ranked leaderboard entries distribute backlinks organically.

### Layer 8 — Closed-Loop `T+1/T+3/T+7` Attribution & `Stage 0/1/2` Routing (`L8_EXPERIMENT_AND_STAGE_GOVERNANCE`)
- Register every launch in `opc_experiment_ledger.py` with `expected_14d_human_exposures >= 15` and `PPoS < 0.08` early-stop discipline.
- Route daily ops strictly by bottleneck stage: `STAGE_0_PIPE_BROKEN` (fix pipe + add ratchet) -> `STAGE_1_TRAFFIC_STARVED` (off-site `DR 96` / BOFU video / IndexNow / crawl-budget `noindex` diet) -> `STAGE_2_CONVERSION_LEAK` (above-fold last-1cm cash close).

<!-- AUTO_EVOLVED_OPERATIONAL_MEMORY:START -->
---

## Auto-Evolved Operational Memory (`opc_skill_evolver.py` · Outcome-Driven RSI)

> Automatically synthesized by the Four-House Skill Evolution Loop from denoised GA4 `v2`, settled payment/affiliate ledgers, `T+1/T+3/T+7` experiment verdicts, `PPoS < 0.08` early-stops, and monotonic `RATCHET-*` locks. Never wait for manual prompt updates — apply these live empirical rules immediately.

- **Live 6-Domain Fleet Readiness Benchmark**: `95.42/100` (`Grade A/A+`) | **Replication Unlock Gate**: Spearhead `E2_siteready_b2b (55%)` clears `>=$100/30d` (or `>=3` paid orders) or explicit founder launch command.
- **Proven Modules Mandatory in Every New-Site Blueprint**:
  - `v27-bpj-search-recovery-1231` (`SUPERIOR_PPOS_LOCK`): Proven high-signal operational lever — keep active & compound.
  - `v26-eco-clicked-guides-dp-share-1231` (`SUPERIOR_PPOS_LOCK`): Proven high-signal operational lever — keep active & compound.
  - `bpj-creem-29-79-auto-fulfill-1228` (`SUPERIOR_PPOS_LOCK`): Proven high-signal operational lever — keep active & compound.
- **Latest Hardened Pre-Launch Guards**: Enforce `llms.txt` v2.1 (zero `## Optional`), WAF Rule 01 `<32-hex>.txt` + `/api/creem/checkout` allowlist, `/.well-known/ucp` + `/pricing.md` + SSR `Offer` JSON-LD, and `CASE-BOT-005` automated submitter filtering.
<!-- AUTO_EVOLVED_OPERATIONAL_MEMORY:END -->
