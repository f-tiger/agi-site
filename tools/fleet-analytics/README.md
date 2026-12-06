# Fleet GA4 release contract

Owner requirement (2026-10-03): every new website, subdomain, public page and tool
ships with pageviews and meaningful fixed actions, including scheduled expansion.
Analytics is part of release acceptance alongside SEO, GEO and applicable IndexNow.

`registry.json` is the explicit hostname/property/build-root mapping. The four
main sites retain their own properties. The 27 registered AGI subdomains share
AGI's existing property and preserve their hostname. Historical hosts outside
these build roots are not covered by this release contract.

After **all** generators, run:

```sh
python3 tools/fleet-analytics/coverage.py --site eco --write
python3 tools/fleet-analytics/coverage.py --site eco
node tools/fleet-analytics/verify-live.mjs eco
```

The final installer removes known legacy Google entrypoints while retaining
first-party callbacks, then installs exactly one default-on channel. Every generated
public HTML page is checked for canonical host, property, assets and duplicate
loaders. Each deploy workflow executes the installer and rejects a main revision
change before publication. The live gate checks every hostname/shared asset and
up to a representative spread of routes; use `--all` for exhaustive live checks.
`coverage.json` describes full build coverage and explicit exclusions.

Google runs in an empty same-origin document, created automatically unless opted out. The
parent sends build-time public URL/title, referrer origin, fixed actions and
registered campaign tags. URL queries, fragments, forms, file contents, filenames,
search terms, prices and arbitrary event parameters are excluded. Host-only,
prefixed cookies keep subsite analytics separate. Existing explicit refusals are
preserved; new visitors see no popup. A footer toggle enables opt-out. Withdrawal removes the frame and
its cookies. Old templates use the same choice as new tools. QA, probes, browser
automation, DNT and GPC remain excluded. No-transform excludes injected Cloudflare
beacons from the isolated frame; workers also bypass first-party PV collection
for analytics assets. Strict tool CSP remains separate from the frame's policy.

One capture listener owns eligible Amazon affiliate clicks; legacy affiliate
callbacks stay available to first-party counters but cannot double-send GA4.
Known fixed legacy actions bridge only while enabled; pre-consent queues are not
replayed. New tools should dispatch the strict `fleet:business` contract and add
meaningful completion/export events to `business.mjs`. Examples must have separate
events. Do not mark simulated checkout, signup intent or affiliate clicks as sales.
Register new public campaign identifiers in `campaign.mjs` before distributing links.

Private membership/account portals, purchase delivery, customer quote documents,
embeds, probes and error pages are explicit exclusions. Do not broaden an
exclusion just to silence a build failure. Dynamic private/reader-specific pages
retain their existing first-party handling and need a separate privacy review
before GA enrollment.

## Analytics Shield (2026-12-04)

`shield.mjs` classifies each HTML request at the edge as `probe` (fleet
verifiers send `X-Agi-Probe: 1` via `probeHeaders()`), `automation`
(HeadlessChrome, Playwright, Puppeteer, the shared `tools/fleet/bot_ua.txt`
tokens, legacy X11 Linux Chrome ≤120) or `datacenter` (Cloudflare ASN list).
A hit keeps the loader tag (coverage and live checks still see it) but marks it
`data-ga4-exclude="<reason>"` and returns `X-Fleet-Analytics-Shield`; consent and
engagement then never start GA4. The AGI worker also skips first-party D1 page
views for probes. The datacenter rule can hide cloud-VPN humans from GA4; D1
classification is unchanged. Common scanner paths (`/wp-login.php`, `/.env`,
`/xmlrpc.php`, …) short-circuit with a cacheable 404 before any routing; this
reduces CPU, not Worker invocation counts. Asset-first routes in
`tools/fleet/worker-budget-routing.json` are the real quota saving.

`fleet_page_engagement` is flushed only after a trusted pointer, key, touch or
wheel interaction. Human-verified funnel events (`tool_use_verified`,
`scan_submit`, `checkout_quote_click`, `fiat_demand_click`,
`matrix_bridge_click`, `siteready_audit_cta_click`) are mapped in `business.mjs`
(`FUNNEL`, `BRIDGE_TARGETS`, `SITEREADY_SURFACES`) and only fire after that latch
with `human_verified=yes`. `siteready_audit_cta_click` tracks clicks from
`agiscorecard.com`, `web3-studio` (`permit`/`proof`/`web3`), and `baipiaoji.com`
(`/submit`, `/claim`, homepage, Manju) into `siteready.agiscorecard.com`. AGI and
buysomething mirror them to D1; web3-studio is GA4-only. They are intent signals,
never revenue. `admin-setup.mjs` registers them as AGI and BPJ key events when the
admin secret is available.

`affiliate_outbound_click` (2026-12-04) is the human-verified layer on top of
`affiliate_click` for `getecoback.com`, `thedollscout.com`, and `baipiaoji.com`.
After the same latch, a validated Amazon link (amazon.de + `getecoback-21` or
amazon.com + `ecoback0d-20`; mixed or missing tags never count) sends only
`outbound:amazon:<de|us>:<slot>:<dp|search>`, and an explicit `baipiaoji.com`
affiliate CTA (`data-affiliate-event="affiliate_outbound_click"`) sends
`outbound:bpj:<slot>`; the frame derives `store_tag`, `site`, `slug` (public path),
`destination_type` (`dp`, `search`, or `partner`), and `slot`
(`hero_quickpick`, `comparison_table`, `product_card`, `catalog_card`, `guide_exit`,
`accessory_callout`, `bounty`, `inline`, from `data-slot`, `data-aff-slot`, or fixed
surface selectors). No product, query or page text is sent. It is click intent:
partner and Amazon PartnerNet reports remain the only commission evidence.

```sh
python3 tools/fleet-analytics/test_coverage.py
python3 tools/fleet-analytics/check-registry.py
node --test tools/fleet-analytics/business.test.mjs tools/fleet-analytics/integrity.test.mjs tools/fleet-analytics/shield.test.mjs tools/fleet-analytics/test-worker.mjs
```

Browser checks use the pinned Playwright dependency and intercept all Google
collection requests, including real-tag mode (`REAL_GTAG_DIR`). Synthetic tests
never enter production. `browser-test.mjs --site agi --out sites/agiscorecard`
checks refusal, withdrawal, one pageview, private-data exclusion and tool events.
Frontend success is **not** GA4 backend receipt. Read genuine events separately;
GA4 remains subject to opt-outs and blocking, not a census, and tool actions are not revenue.
