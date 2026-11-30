# Product marketing context

**Document version: v29** — **Last updated: 2026-11-30**. Draft from repository, owner statements and public sources; no invented customer interviews. Read `docs/commercial-skills-review-2026-09-18.md` before extending an experiment. Unknowns below are blockers to investment, not blanks to fill with assumptions.

## Business goal and proof

Owner's latest staged goals are USD 1,000, USD 5,000 and USD 10,000 in monthly revenue (2026-10-03 conversation). These supersede the historical euro milestones; deadlines and gross/net accounting treatment remain unspecified. Record gross customer payments, refunds, settled receipts and delivery/acquisition costs separately; revenue is not profit or MRR. Manual selling/delivery and automation are both acceptable to the owner. Eco has historical owner-reported affiliate commissions; do not re-label them as a new service sale or assume they have settled. New experiments have no verified customers, paid retention, CAC or revenue. Prices displayed on discovery experiments are hypotheses. The original four probes remain closed; BPJ has separate live wallet checkout for placements and membership, whose readiness and sales need independent checks.

## Current revenue directions — owner steering 2026-10-04

### TradeTwin AI B2B exporter spec hub & landed-cost closer — owner steering 2026-11-30

The owner (foreign-trade background, willing to run paid ads once payment rails open, currently zero payment rail configured) selected Direction 1 (`TradeTwin AI / 智采双擎`) on `source.agiscorecard.com` (`/tradetwin`, `/zh/tradetwin`, and three bilingual vertical playbooks `/tradetwin/{cnc-enclosures,custom-packaging,electronics-assemblies}`) to pursue a two-stage path: first-dollar self-serve conversion (`营收破单`) followed by recurring B2B SaaS scale (`规模化`). Read `sites/buysomething/docs/tradetwin-launch-2026-11-30.md` and `sites/buysomething/docs/TRADETWIN-OWNER-CHECKOUT-SETUP.md`.

Intended buyer: Chinese OEM/ODM export factories (CNC/sheet metal, custom packaging, electronics/interconnects) operating independent storefronts (`外贸独立站`) who need overseas buyers and AI sourcing engines (`ChatGPT Search`, `Perplexity`, `Claude`) to read verifiable HTML engineering specs and compute 3-second US/EU landed unit cost without leaking factory floor prices. Free value: live 6-gate HTTP/robots.txt/JSON-LD readiness audit, 1-click audit-to-schema builder, standalone Shadow-DOM landed-cost widget (`/embed/tradetwin-widget.js`), and 1–3 SKU CSV/BOM batch `/llms.txt` compilation. First-dollar paid wedge: USD 39 one-time 50-SKU CSV/BOM Batch Compiler Pass (stateless HMAC token claimed at private `noindex` `/delivery/tradetwin-pack`). Scale hypothesis: USD 149/month (CNY 6,800/year) Pro Cloud multi-SKU auto-sync.

Payment & evidence boundaries: `/api/tradetwin/status`, `/api/tradetwin/webhook` (dual Stripe + Creem HMAC), and `/api/tradetwin/claim` are deployed fail-closed (`configured: false`, HTTP 503 on claim/webhook) until the owner sets Cloudflare Worker Secrets. Verified revenue today is USD 0. Separate demo clicks, own-URL scans (`tradetwin_scan_own`), spec/CSV exports (`tradetwin_export_own`, `tradetwin_batch_free_own`), checkout opens (`tradetwin_checkout_open`), pilot queue signups (`tradetwin_pilot_intent`), and settled non-refunded orders (`tradetwin_orders_by_state.paid`). Never guess HS/HTS classifications or fabricate AI rankings; no live ad spend or unsolicited outreach is executed from the repository.

### ECO multi-category products and tools — owner correction 2026-11-13

The owner clarified that “expand 100-fold” means **different product categories and concrete products**, then explicitly required useful tools for the different categories. Do not substitute a traffic brief or another Meaco-only rewrite for that request. The first implemented catalog contains 48 source-checked model records across 12 household categories at `/produkte.html`; it complements the existing specialist buying guides. Count unique models/categories and publication status honestly; this batch is not a claim that a 100-fold inventory increase has been completed.

Read `sites/getecoback/docs/multicategory-products-2026-11-13.md`. Each category has a relevant local selection/planning tool or a precise existing tool entry. Manufacturer sources, exact variants and buying limits remain visible; stale, future or unresolved evidence removes merchant actions. Use the confirmed German affiliate search destination, with search labels and no invented ASIN/price/stock/own-test claim. Preserve existing free work, source privacy, the permanent storage/balcony-PV veto and the owned-channel publication receipts. Product expansion, actual use, merchant clicks and revenue remain independent measures.


### ECO click growth — owner clarification 2026-11-13

The owner clarified the immediate target as **200 on-site affiliate product-click events per day**, not 200 external arrivals. Use the existing filtered `affiliate_click` contract over seven complete UTC days: at least 1,400 actions, with merchant product-page and merchant-search destinations reported separately. Repeated actions are not distinct people; no automatic redirects, incentives or synthetic events qualify. This supplements the separate historical 1,000 daily GA4 totalUsers goal and fleet revenue goals; none is achieved by publication.

Read `docs/eco-200-affiliate-clicks-2026-11-13.md`. Prioritize qualified acquisition and concrete model/variant decisions, preserving cooling entries with observed merchant intent. This iteration strengthens the existing Meaco article's One-versus-Two subquestion using current first-party sources and the already approved model catalog. No new category or duplicated page is required. Search reports, platform performance, merchant orders and commission remain distinct; inaccessible values stay unknown. Existing pilot windows, cadence and publication receipts still govern distribution.

### CEO / CTO execution — owner steering 2026-11-13

The owner asked the assistant to own the business and engineering work toward the existing USD 1k / 5k / 10k monthly revenue goals. Read `docs/ceo-revenue-execution-2026-11-13.md`. The reviewed targets now appear in the existing evolution report, explicitly separate from measured revenue; no deadline, net/gross treatment or verified total is invented. Prioritize the existing ECO acquisition/affiliate path and BPJ sponsorship, preserving AGI/TDS useful tasks and the original experiment windows. Do not restart the stopped CRM service direction.

Three German dehumidifier routes now offer native reading/comparison shortcuts before the optional helper; the full catalog follows authored advice. Existing exact models, evidence dates, stale-source withdrawal, no-purchase branches and merchant links remain. The change fixes a reproduced reading obstruction, not a validated conversion uplift. Keep raw metrics, payment status and platform receipts private; no new fee, spend, recurring job or unsolicited contact is introduced.

### Fleet direction, expansion, acquisition and revenue — owner steering 2026-11-13

The owner requested comprehensive continued use of the installed startup/marketing Skills. Read `docs/fleet-growth-operating-plan-2026-11-13.md` and its machine-readable `data/fleet-growth-policy.json`. Each core site keeps a distinct buyer, free value, existing revenue route, acquisition mechanism and expansion gate. Other sites remain bounded probes until a repeated task, delivery gap and reachable buyer justify more work. The daily evolution report reads this reviewed policy; it does not invent market demand or authorize new fees/spend.

Referrer/page-view events cannot qualify a membership buyer or prove AI citations. The queue now calls for product-matched demand and attribution review, and expires volatile member status after four hours rather than accepting any same-day timestamp. The AGI thesis export leads to the correct public company and language through existing registered referral labels; private conditions and notes stay out of the link and telemetry. Existing pilot windows, the 2026-11-15 vendor deadline, prices, entitlements and free local work remain. Current raw reports and platform receipts stay private; promotion, useful tasks, actual receipts, commission and profit remain separate.

### AGI commercial benchmarks and task-matched referrals — owner steering 2026-11-13

The owner asked for deep comparable-site research and implementation. Read `docs/agi-commercial-benchmarks-2026-11-13.md`: six commercial comparables plus the free SEC alternative. The existing bilingual infrastructure page adds a collapsed task-based comparison after free local saving, before existing cloud membership. Four official links are ordinary non-commission links; published affiliate programs do not establish AGI approval, attribution or payment eligibility. No broker recommendation, paid SKU, new financial feed or model quota is added.

Use the existing complete-UTC-day thesis report for fixed `thesis_resource_*` official-link action counts, separate from sample/own completions, membership intent and merchant-confirmed revenue. Keep the original 28-check window and marketing limits. Do not infer paid demand from vendor pricing or raw clicks. Next commercial connection requires verified affiliate eligibility, an owner-controlled link, payout/attribution/refund terms and clear disclosure; no personal-data application or merchant outreach was submitted by this change.

### AGI investment thesis checks — owner steering 2026-11-12

The owner continued AGI after BPJ, retaining the differentiated investment-tool objective. Extend the existing bilingual AI infrastructure workspace with explicit annual financial review conditions, source-linked arithmetic and saved review checkpoints. Free local use remains; the existing optional membership stores records across devices. This is a commercial hypothesis, not a proven subscription business or a personal alert service. Annual facts are company-wide, and daily source checks do not produce new daily earnings data.

Read `docs/agi-thesis-watch-2026-11-12.md`. Preserve the existing homepage, investment modules, model quotas and portfolio rules. Missing or incompatible facts remain unknown. The live member readiness flag must be displayed and verified; the scoped receipt-recovery action uses existing chain verification without creating orders, transferring money or deleting records. Demo actions, own-rule checks, later rechecks, cloud intent, paid receipts and revenue are separate. Use existing owned channels, bounded publication and daily observation; no additional spend or unsolicited outreach.

### Fleet revenue execution — owner steering 2026-11-12

Use the newly installed startup and marketing Skills to improve existing revenue paths. Read `docs/fleet-revenue-execution-2026-11-12.md`. Check current payment readiness before interpreting missing orders: a closed checkout is an operational blocker, not rejected demand. The existing four-site receipts-only workflow restored readiness during this run, without an order, transfer, schedule or safety-threshold change; that status is time-bounded and must be rechecked.

BPJ's house-placement entries retain the originating category into the existing sponsorship form and describe referred page-view events accurately. ECO remains the affiliate acquisition priority using its already authorized pilot; cloud-membership expansion requires real task/repeat/paid-delivery evidence. Keep current prices, free capabilities and separate site entitlements. Preserve the 2026-11-15 vendor-inquiry deadline and existing campaign observation windows. No new ad spend, accounts, subscriptions, unsolicited outreach or recurring job is authorized by this execution record. Private metrics stay outside the public repository; inaccessible Google data and current Amazon commissions remain unknown.

### BPJ AI table rewrite review — owner steering 2026-11-12

The owner authorized launching the validated CSV review prototype and automatic owned-channel marketing. The bilingual `/studio/table-review` tool checks original and rewritten CSV by stable ID, restores locked strings and retains permitted edits for human review. Checking, repair and export are free and local, with no new model call, cloud storage or paid SKU. It does not verify facts or translation meaning. Recurring paid demand, savings and revenue remain unproven.

Read `sites/baipiaoji/docs/PRD-table-review-2026-11-12.md` and `sites/baipiaoji/docs/table-review-growth-2026-11-12.md`. The bounded launch uses a labelled synthetic demonstration of real tool operation, existing YouTube/TikTok accounts, zero ad spend, separate demo/own action counts and registered campaign attribution. A 28-check pilot separates daily health/receipt checks from at most one new creative per channel per rolling seven days. Keep publication state and analytics private; do not duplicate existing fleet data collection or ECO campaigns. Scheduled, published, useful visits, exports and revenue remain separate facts.

### ECO DACH category research — 2026-11-12

**Owner follow-through:** the owner explicitly requested the remaining numbered product categories 3 (robot vacuum/mop decisions) and 4 (humidifiers). Read `sites/getecoback/docs/categories-34-release-2026-11-12.md`. This overrides the earlier conditional robot deferral; do not silently shrink the requested four-category delivery to the first two. Exact catalogs, generator integration and live release receipts determine completion. The robot creative `data/marketing/de-robot-fit-20261112.json` is reviewed but deliberately not scheduled: existing Nov12/Nov14 posts and their results must be reconciled before any new publication. PR294/296 record thermostat post425658724; do not recreate it from the prepared manifest.

Implementation follow-through: `sites/getecoback/docs/dach-products-release-2026-11-12.md` records the first sourced thermostat/floor-cleaner buying paths and their release/marketing gates. Product implementation is separate from verified growth; use live and publication receipts before claiming delivery status. Conditional later-wave categories are not launched by this first batch.

The owner asked to research German-speaking market trends before expanding categories. Read `docs/eco-dach-category-research-2026-11-12.md` for sourced market evidence, country differences and the bounded implementation brief. The recommended first batch deepens the existing smart-thermostat buying path and pilots German wet/dry floor cleaners; robot vacuum buying decisions follow conditionally. These are research recommendations, not validated ECO conversion or revenue outcomes. Preserve cooling and dehumidifier/laundry paths.

Reuse the existing valve, home-fit and maintenance tools. Add exact sourced models and meaningful role differences before multiplying URLs. The valve database currently covers tado V3+ and earlier generations, not X; the replacement-filter database is US-specific. Do not transfer compatibility across generations or markets. DE is the first commercial test; AT delivery and CH local merchant/CHF readiness must be checked separately. Google Trends seasonality and autocomplete fallback are not current sales growth or absolute search volume.

This research does not publish new categories, change the legacy expansion queue or alter the already authorized owned-channel marketing pilot. The project ECO growth skill and existing delivery receipts govern its cadence, deduplication and status verification. Scheduled posts remain distinct from published posts and useful visits. No additional ad spend, accounts, outreach or recurring work is introduced here; storage and balcony PV remain excluded.

### ECO CEO acquisition review — owner steering 2026-11-10

Treat low reach as the first bottleneck until matched landing and completion data says otherwise. Retain existing German cooling pages with observed merchant intent; keep the cellar/dehumidifier/laundry cluster as a bounded seasonal acquisition hypothesis. Do not replace converting cooling paths solely because it is winter, bulk-expand countries, or add more tools from raw MCP request counts.

GEO success requires identifiable useful arrivals and downstream actions, not crawler access, AI files, requests or IndexNow acceptance. Use complete-week filtered affiliate_audit channels for pageview-event shares; raw refs is capped and has different filtering. Missing Search Console/GA4 access remains unknown. Google AI Search traffic is not separately identifiable from these referrers. No automatic expansion based on a tiny AI share or unverified MCP adoption.

Next content work should strengthen an existing German problem-specific answer with verifiable original comparison/calculation value, clear assumptions and a matching next step. First inspect property-level indexing and query/page impressions through an existing authorized connection; missing reports do not justify guessing CTR rewrites. Preserve the published campaign destinations and evaluate complete observation windows. See sites/getecoback/docs/ceo-acquisition-2026-11-10.md.

### ECO acquisition goal — owner steering 2026-11-07

The owner confirmed ECO (getecoback.com) as the target and requested continued improvement toward 1,000 visitors per day. The measurement convention is daily GA4 totalUsers as a browser/device estimate, with activeUsers and engaged sessions as quality checks; none establishes verified human identities. Sum daily totalUsers over seven complete property-timezone days and divide by seven, rather than dividing a period-deduplicated user count. Report Germany separately from global arrivals. Raw first-party pageview events, bot-labelled traffic, MCP calls and affiliate clicks are not substitute user totals. Existing revenue goals and historical commissions remain separate.

Acquisition now takes priority over adding comparison features: preserve the existing source-backed buying paths and observe the published YouTube campaign. Apply home&smart's concrete seasonal problem entry and CHIP's promise-to-answer-to-next-step continuity without copying sensational claims, third-party photographs or laboratory credibility. This iteration repairs missing topic-specific social previews on existing URLs and sends indoor-laundry cost links to the actual laundry calculator. Large-image metadata does not guarantee Discover eligibility, display or traffic; source-check dates must remain distinct from material page-update dates.

Expand a proven acquisition path in stages (100, 300, then 1,000 daily users as operating milestones, not forecasts). Without readable first-party user/search reports or sufficient complete-day observations, record the outcome as unknown. No new paid promotion, account changes, recurring jobs or unsolicited outreach is authorized by this goal; use existing publication and measurement channels.

### ECO German buying decisions — owner steering 2026-11-06

The owner requested a deep comparison of two mature German affiliate publishers and implementation on ECO. The current product is an existing household decision guide, not a new marketplace or a laboratory test. Prioritize readers comparing dehumidifiers after measuring room conditions, while retaining the measurement, no-purchase, damage-first, cold-room and laundry-cost outcomes. The six existing German/English guides use the same sourced comparison; other country assets and the US replacement-filter product remain in place.

Free value: clarify whether a purchase is justified, inspect the exact model and compare what official evidence actually establishes. The two existing candidates have uniform evidence fields, explicit missing same-condition data and a three-part pre-purchase checklist. Monetization remains qualifying transactions through the established disclosed merchant links. A product-page link and a model-search link must be named accurately; no live-price, stock, best-value or own-testing claim is introduced.

Acquisition uses existing topic/category and task entry points, useful sourced explanations and shareable guide URLs. Research on home&smart and CHIP supports these information patterns, not a forecast of traffic or conversion uplift. Avoid copying their full catalogs, experimental rankings, paid traffic costs or unverified merchant mappings. Meaningful results, evidence inspection, merchant clicks and verified commission are separate. Newly respected opt-out states change event coverage; annotate this intervention in the existing observation window. Product forms must remain non-submitting when their JavaScript is unavailable.

The follow-up product correction treats acquisition, qualification, comparison, and ongoing use as different page jobs. The home page prioritizes existing household tasks; the air-quality hub groups the retained inventory by task. Reviewed measurement, diagnosis and repair routes defer generic shopping overlays. Core routes have at most two reasoned next steps. Prepared buyers can open the existing comparison without answering the questionnaire, including static evidence without JavaScript; this direct navigation is not a completed needs assessment. Keep the two existing models and sourced restrictions, not invented best-in-class roles. Seasonal promotional copy must land at the matching existing task, and competing content modules should be consolidated rather than accumulated. These are tested usability changes, not demonstrated revenue gains.

### Automated niche sites — current task, owner steering 2026-10-31

The owner clarified that the requested new direction must follow agi-site's ECO/BPJ automated acquisition and monetization model. For this task, manual procurement services, paid manual audits and internal validation dashboards do not satisfy the requested product. ECO means getecoback.com and BPJ means baipiaoji.com. The existing historical allowance for manual services is not the scope of this task.

Selected first implementation: an English US-model Levoit replacement-filter finder under the existing approved ECO domain. Buyer: an owner replacing a filter for a specific device. Free value: exact manufacturer-backed model mapping and dated sources. Monetization: disclosed Amazon.com searches using the existing US affiliate tag; ordinary official-source links remain available. No inventory, marketplace checkout, new affiliate application, paid model dependency or recurring expense is introduced. Source checks and deployment use the existing daily release. Conflicting, unavailable or stale evidence disables buying actions. Search discovery, tool completion, affiliate clicks and independently verified commission remain separate; this release establishes the functional path, not new revenue or proven demand.

The owner stopped the CRM service direction and selected two existing-product tracks: AI-tool selection/content/affiliate revenue, and SunWatch investment research/monitoring/paid information. These supersede the service-acquisition hypothesis below; CRM samples and old prospecting records remain historical, not current growth priorities. Do not turn an isolated community question into another service offering or build a duplicate directory.

For BPJ, help a reader make a specific tool decision with sourced allowances, task constraints, explicit unknowns and a next step they can carry out. A free allowance does not establish equivalent output quality, paid features, privacy rights or a reason to cancel a subscription. Compare only the same unit and period; unknown is not zero. Keep selection aids distinct from head-to-head performance benchmarks. Affiliate revenue requires an actual approved program, usable attribution and verified orders/commission; ordinary outbound clicks and interest in another vendor's subscription are not BPJ sales.

For SunWatch, prioritize traceable official information and repeat research needs. Verify the current production coverage and actual customer delivery before advertising subscriptions or alerts; owner-only notifications are not a customer feature. Do not infer investment conclusions or returns from announcement metadata. Keep changes within the applicable repository's existing source, consent and deployment rules.

Borrow the useful product pattern from customer-discovery tools: turn a stated need into a concrete, reviewable result, expose missing evidence, and require human review before consequential action. Evaluate reader task completion, useful feedback and return visits separately from payment. No new price, payment flow, recurring expense or community outreach is authorized by this positioning update.

## Fleet registration — owner steering 2026-10-12

The owner explicitly requires registration growth across the entire fleet, including subsites, not a BPJ-only campaign. Audit scope contains 52 site identities; 39 canonical domains share the free account entry (38 exact return hosts plus the BPJ hub). Historical aliases, independent products and unknown implementations are not automatically part of that account system.

Start with a delivered result and a repeat-use reason to register. The current source audit verifies account-specific free value for BPJ (up to 40 followed tools synchronized across devices, matched public changes and existing free member resources) and AGI (continued bounded Jarvis tasks and a separate moderated discussion profile). On other shared-account sites, sign-in currently provides identity but no verified general cloud-result synchronization. Do not describe anonymous local storage, a paid workspace, a waitlist or an independent email/Telegram subscription as a free fleet-account entitlement.

First repair the common completion path: retain a safe public source pathname and language, keep the original tool tab open, explain the source site's connection to the BPJ account service, and make the explicit return action visible after sign-in or recovery-code acknowledgement. Never send task inputs, query strings or result fragments through the hub. Free registration must not grant paid entitlements or silently enroll marketing. Non-Chinese hub forms are presently English; translated entry pages do not imply fully translated account forms. Email verification/reset availability and Google onboarding requirements must remain accurate.

Public header entry clicks, server-created non-test accounts and first useful actions are independent measurements. The central account pool includes fleet signups and existing BPJ users, not AGI's independent native registrations. New registration counts are not independent external people; repeated authorizations are not new accounts. Use comparable UTC day rows when available, retain unknown source attribution, and keep private account pages outside GA4. Registration experiments must not add gates to currently anonymous tools or manufacture production signup/task events.

See `docs/fleet-registration-2026-10-12.md` for the per-family value decisions, source coverage, implementation and acceptance record. No new price, paid plan, recurring task or third-party outreach is introduced.

## First service sale validation — historical steering 2026-10-03

The owner requested automation of community problem discovery and validation toward a first sale. The initial candidate audience was people already using AI who still could not complete a specific business workflow. This was an investigation hypothesis, not a validated segment; the current directions above now govern new acquisition work. Preserve the evidence rules: start with an original request and its existing workarounds, provide task-specific help, and do not invent a replacement price or willingness to pay.

The owner challenged the $299 ReleaseCheck proposal relative to AI subscription prices. It is withdrawn as the default first-revenue recommendation, not validated by its historical public listing. This context change does not silently reprice or reopen the existing pilot. Preserve its recorded observation window and report its separate status.

Track discovered request, prepared reply, actually published reply, customer response, customer-confirmed useful outcome, agreed paid scope, payment and acceptance separately. A saved draft is not contact; a request for recommendations is not a service budget. Repeated sightings of one post, votes, comments and Google Trends overlap do not establish independent buyers or willingness to pay. The legacy radar field `demand-confirmed` means topic overlap with Trends only. Community messages and customer records belong in private working records, not this public repository. Automatic outbound posting, unsolicited DMs, new paid tools and ad spend are not authorized by this brief.

Keep the initial run bounded: review a small number of relevant requests, prepare tailored help and an input/acceptance checklist; do not build another monitoring product while awaiting responses. If messages have not been sent, record a distribution blocker rather than failed demand. Quote only a deliverable we can accept and verify, and use a payment route for that exact service; existing membership/advertising checkout must not be repurposed with the wrong entitlement. Count a first service payment only with attributable transaction evidence, distinguish deposits from completed sales and refunds, and report missing access as unknown.

## Products and provisional buyers

| Product | Buyer / job hypothesis | Available today | Paid value hypothesis | Current decision |
|---|---|---|---|---|
| LocaleBatch | Shopify merchant with another locale or catalog batch to import | Translation CSV checks and fictional reviewed delivery example | Accepted, structurally checked translation batch, €19/batch hypothesis | Conditional first paid-product priority; quality/payment acceptance still required |
| RFQ Desk | Small buying team without an established quote workbook | Same-currency quote comparison and RFQ text export | Saved purchasing rounds / approval history, €19/month hypothesis | Free demand probe only; no marketplace build |
| ModelMeter | Small AI product team reconciling billed spend across projects/providers | Local normalized CSV review | Repeated imports and actionable cost exceptions, €29/month hypothesis | Freeze subscription features until a recurring unmet job is demonstrated |
| QuerySprint | Learner who knows basic SQL but struggles to finish a small report | Three linked exercises, real local SQLite, hints, SQL export | Additional original projects and explanations, €29 one-time hypothesis | Free education/distribution probe; do not build ten projects yet |

These are segment hypotheses, not researched personas. We do not yet have five independent consistent-segment observations for each direction. The user and payer may be the same individual in self-service; team authority, approval process and budget remain unknown.

## Alternatives and objections

- LocaleBatch: Shopify Translate & Adapt and manual/AI translation. Native free auto-translation supports two languages. An additional language is a plausible trigger, but CSV preparation, quality and import risk may outweigh the benefit. We have no comparative merchant delivery results.
- RFQ Desk: an existing spreadsheet and supplier conversations. Experienced buyers may prefer flexibility and manual review; our calculator does not parse messy PDF quotes, evaluate suppliers or create supply. Avoid targeting established sourcing agents by default.
- ModelMeter: provider dashboards, LiteLLM, Langfuse, Helicone and spreadsheets. A free CSV chart is easy to substitute. Native export mapping and recurring reconciliation remain gaps, not built differentiators.
- QuerySprint: SQLBolt, free tutorials and AI tutoring. Three tasks cannot support a complete-course claim. A paid collection needs an observed reason to buy beyond free syntax practice.

## Positioning, voice and evidence

Sell the exact deliverable and state its limitations. Show a working example before asking for data. Explain inputs and the next action for beginners. No fabricated testimonials, savings, certifications, suppliers, employment outcomes or revenue. Use customer language only with a source; our headlines are editorial hypotheses, not customer quotes. Friendly, concrete and task-focused English on these four tools; existing Learn content remains Chinese.

## Distribution and measurement

Existing sites are potential entry points, not proven channels for these products. Link only where the visitor's task matches. Do not assume a Chinese free-resource audience will buy an English SaaS. RFQ has no demonstrated owned acquisition channel. Do not publish promotional community posts or send outreach without authorization.

Separate sample use, own-data use, exercises and QA. Opt-in anonymous page-visit events are not verified people, retained customers or conversion rates. Record negative/zero-use answers as carefully as interest. Ask about the past 30 days, not hypothetical enthusiasm. An interest click is not a lead, reservation or sale.

## Investment rules

No new paid features for the three discovery probes until repeated task evidence and a reachable buyer segment are documented. After 100 relevant landing visits, 20 own-task completions and five contextual price-interest visits, investigate manually; this operating gate is not statistical proof or automatic permission to charge. Missing distribution is an inconclusive market result. Before scaling: three independent actual buyers, positive contribution after delivery/support and repeat buying evidence appropriate to the model. No advertising spend, purchased domains or new recurring provider expense in this release.

## Ecommerce Reporting Coach: single mentor focus, owner steering 2026-10-01

- One coach for one audience: adult junior ecommerce operators preparing a weekly store report. Public name: Ecommerce Reporting Coach / 电商运营周报导师. Initial user and proposed payer are the individual learner; team buying is unverified. Reach through relevant English/Chinese AGI entries and existing owned channels remains an acquisition hypothesis.
- Job: deliver an explainable weekly store report to an operations lead: paid orders, refunds, channel totals, week-over-week change and evidence for claims. Repeat on fresh data under consistent tool conditions. The practice groups refunds with their order week and omits discounts, tax, shipping, fees and cross-period reconciliation. It is not a replacement for Shopify or another platform’s sales/payment reporting policy.
- Competitive evidence: DataCamp offers fictional-store ecommerce analysis case studies; Yoodli offers individual and team communication roleplay; Shopify provides native sales reports and Sidekick. Their availability supports category comparisons, not demand or revenue for this product. Choose the narrower reporting practice for independently checkable answers and a bounded learner outcome.
- First-track boundary: all visible tasks, prompts and acquisition copy serve this same junior ecommerce-reporting learner. Do not launch a general workplace coach, other industries or unrelated age-based mentors until separately selected. Next depth, if observed learners need it, stays inside this reporting job.
- Editorial hook: “Your first store report has an $800 cancelled order in the total. Can you catch it before the weekly review?” This is marketing copy with fictional data, not an actual customer quotation.
- Promise: specific next actions and reproducible checks. Do not promise earnings, productivity gains, credentials, verified competence or human coaching. Fictional examples are labeled.
- Free: local practice, deterministic checks, targeted hints, backup export and limited Workers AI explanations. Paid: existing AGI cloud membership, 9 USDT/30 days plus matching decimal and network fees, 50 spaces/10 versions/64 KB per space/5 MB total. No auto-renewal and no additional AI quota. The earlier CNY49/14-day offer was a hypothesis, not a live checkout.
- AI reuses Relay's existing 12 site-wide attempts/24-hour window and 3 per-IP/UTC day; no budget expansion. This is a bounded pilot, not a scalable paid AI tutoring promise.
- Revenue hypothesis: repeat learners value portable versioned practice records enough to pay. Strong counter-case: local export is sufficient and crypto-only checkout deters the audience. Record payment-method/no-need feedback before adding scope.
- Distribution: useful report-checklist page, relevant site navigation and an original real-product demo on authorized owned channels. No fabricated outcomes, testimonials or promotional DMs.
- Measure actual product-attributed paid receipts separately from opt-in browser-day events, link tags and platform reach. Do not infer a person-level conversion rate from these incompatible denominators. Follow docs/mentor-revenue-launch-2026-10-01.md.
- Standing delivery preference: website work includes marketing design, authorized execution, live verification and measurement; deployment alone is incomplete.

## AGI Future Guide — owner steering 2026-10-03

Owner rejected founder-only positioning and approved need-led segmentation, leading-site benchmarking and commercial user journeys. New bilingual Future Guide serves work/learning first, with understand/earn/family/forecast entry points. Segment needs and willingness to pay remain hypotheses. Free: source-linked interviews, editorial interpretation, private local judgments, action records and export. Optional paid value: the existing AGI cloud membership stores this same notebook with version history; 9 USDT/30 days plus matching decimal and network fees, unchanged quotas, no auto-renewal or extra AI. No paid video archive, personal-report subscription or autonomous Jarvis forecast is offered. Jarvis currently labels its guidance as editorial. Read `docs/agi-future-guide-design-2026-10-03.md`.

## AGI future simulator — owner steering 2026-10-31

The owner requests the existing AI→RSI→SI simulation to adopt AGI's design and go live on the canonical AGI site, with registration and revenue as outcomes. Routes `/ai-futures` and `/zh/ai-futures` serve readers comparing assumptions about research automation, society and investment exposure. This is a buyer/job hypothesis, not verified demand. Keep the numerical tool separate from Future Guide's interview evidence and from measured AGI capability scores. Conditional simulation frequencies and a neural surrogate of simulated data are not calibrated future probabilities or stock-return forecasts.

Free: inspect sources, change assumptions, run scenarios, save locally and export without registration. Free registration has existing, bounded Jarvis research and moderated-discussion value; it does not grant cloud storage or silently link an AGI paid membership key. Paid: the same existing AGI membership can keep simulator records and versions, using independent product `ai-futures`, 9 USDT/30 days plus matching decimal and network fees, unchanged quotas and no extra AI allowance. The member page checks live readiness and requires explicit Save; opening it is neither purchase nor upload. No new price, account system, payment method or recurring job is introduced.

Distribution uses the relevant bilingual tools directory, shared navigation's Tools group and Future Guide's related research link. Existing daily deployment refreshes allowlisted company sources, with dated cached content on failure. Measure own-assumption runs, exports/local saves, research and cloud intent separately from actual registered accounts, verified product-attributed orders and delivered records. Do not count default demonstrations or QA as customer completion; never send simulation values or notes to analytics. No external promotion, paid ads or manufactured account/payment events. Observe comparable UTC windows for two weeks; low reach is inconclusive. Investigate repeated use and payment friction before expanding paid scope. See `docs/agi-futures-release-2026-10-31.md`.

## Eco household expansion — owner steering 2026-10-29

The owner explicitly authorized expansion and deployment after selecting broader household tasks, including pools, garden robots and 3D-printed household repair. First release: free German/English constraint checks, downloadable local checklists and a bounded original drawer-divider STL generator. Existing confirmed DE/US Amazon category links are shown only after relevant comparison outcomes, with disclosure; no model certification, paid files, new subscription or checkout. All household inputs stay local. Family fit and repeat-task value remain hypotheses; downloads, shopping intent and merchant revenue are measured separately. This supersedes the earlier 3D-printer-accessory rejection only for the newly requested household repair/template direction. See `sites/getecoback/docs/family-workshop-release-2026-10-29.md`.

## Changelog
- v26 (2026-11-13): Applied CEO/CTO execution to the existing USD 1k/5k/10k monthly targets, preserving unspecified deadline/accounting and unknown actual revenue. Added native reading/comparison paths on three ECO guides and moved the full catalog after authored advice; preserves existing offers, evidence and trial windows.
- v25 (2026-11-13): Defined four-site buyer/value/acquisition/revenue policies and probe expansion gates, corrected event-based paid-demand/AI assumptions and volatile readiness, and added a clean company-specific referral path in existing AGI exports.
- v24 (2026-11-12): Applied startup/marketing Skills to existing fleet revenue paths, recorded time-bounded receipts-only checkout recovery and repaired BPJ category-specific sponsorship handoff; preserves current offers, campaign windows, concurrent AGI thesis work and private reporting boundaries.
- v22 (2026-11-12): Recorded the owner's research-first DACH category request and a sourced, bounded ECO expansion recommendation; preserves the authorized marketing pilot and separates sales, adoption and seasonality evidence.
- v21 (2026-11-07): Added the owner-confirmed ECO daily visitor goal, precise user-count convention, acquisition-first scope and source-aligned preview/next-step repair; preserves existing revenue and fleet directions.
- v19 (2026-11-06): Added the owner-authorized German affiliate comparison upgrade: existing decision paths, uniform model evidence, accurate merchant destinations and privacy-aware measurement; preserves other fleet directions.
- v18 (2026-10-31): Applied the owner’s automated-site requirement to the current niche-site task and selected ECO’s source-backed US replacement-filter affiliate product. Preserves concurrent fleet product updates.
- v15 (2026-10-29): Added the owner-authorized Eco household expansion, bounded free deliverables and commercialization/measurement limits.

- v14 (2026-10-12): Applied the whole-fleet registration goal, separated actual account benefits from shared identity, and defined source-preserving completion and honest registration measurements.

- v13 (2026-10-04): Recorded the owner's AI-tool selection and SunWatch directions, stopped CRM acquisition, and required concrete decision outputs with comparable units and explicit unknowns. No new offer, checkout or external outreach was authorized.

- v12 (2026-10-03): Applied the owner's USD 1k/5k/10k monthly revenue goals and acceptance of manual selling; withdrew $299 as the default recommendation and added evidence stages for a bounded community-to-first-sale validation run. No public offer or checkout changed.

- v11 (2026-10-03): Added need-led AGI Future Guide, differentiated free content/action records from existing optional cloud storage and future unvalidated report products. Preserved evidence identity and existing mentor scope.


- v10 (2026-10-02): Expanded GitHub discovery to 80 projects with 68 AI-related additions, source/license distinctions and task/type filters. See sites/baipiaoji/docs/github-ai-expansion-2026-10-02.md. No new paid service opened.
- v9 (2026-10-02): Added BPJ GitHub tool discovery for nontechnical task seekers; free source-backed guidance, existing separately labeled vendor services, and a closed USD29 onboarding-service hypothesis. No validated new buyer or revenue.

- v7 (2026-10-01): Narrowed Work Mentor to Ecommerce Reporting Coach for junior ecommerce operators; aligned audience, task, report-policy boundaries and acquisition message with the owner’s single-type focus. Retained current paid entitlement and treated willingness to pay as unverified.

- v6 (2026-10-01): Added the owner-requested task-led Work Mentor pilot, concrete existing payment entitlement, AI cost boundary, marketing delivery requirement and daily aggregate review.


- v5 (2026-09-26): Audited BPJ current reach and payment readiness; optional sponsorship decision support after free submission, explicit buyer fit and rejection reasons. Keep video expansion on hold and the $299 pilot independent. See docs/bpj-commercial-triggers-2026-09-26.md.

- v4 (2026-09-26): Added the owner-requested BPJ paid-app review demand pilot, distinct from x402 verification and prior portfolio hypotheses. Structured task applications, proposed USD299 scope, no checkout; see docs/bpj-release-pilot-2026-09-26.md.

- v3 (2026-09-20): Added the owner-requested AGI discussion experiment. Free community participation is distinct from paid workspaces; existing same-site AGI identity is preserved. Growth is unverified.

- v2 (2026-09-19): Added eight-track/24-product portfolio, separated BPJ vendor placements from reader memberships, and gated automated marketing drafts on real checkout readiness. Owner requested implementation of BPJ checkout; historical general feature freezes do not block this scope.

- 2026-09-18: Adopted product-marketing, customer-research, pricing and free-tools methods; downgraded three new sites from paid-business candidates to bounded discovery probes. Existing Eco revenue remains the portfolio benchmark.

## Latest owner steering: five additional directions

Read `docs/creator-agent-opportunities-2026-09-18.md`. Creator business cases + short-video workflows and task-based Agent selection + startup opportunity research are two higher-priority research candidates. They can replace investment in weak old experiments; they are not validated businesses yet. Celebrity fandom remains a bounded event/official-commerce hypothesis. No affiliate application has been submitted or approved in this session.

## Vertical Agent / MCP steering

Owner explicitly requested efficiency, structured-language work, finance, foreign trade and stocks, preferring a vertical product. Read `docs/vertical-agent-commercial-review-2026-09-18.md`. TradeCheck is now a bounded importer invoice/PO review beta inside RFQDesk, with a local MCP and host-guided agent prompt. It has no verified paying buyer. The public package permits internal evaluation only; the main repository remains private. Team workspace at €29/month is a hypothesis and is unavailable. Generic stock-price MCP wrapping is deprioritized because data suppliers already offer it. Evidence-linked filing changes remain a separate research candidate. Do not claim OCR, autonomous payments, three-way matching or recovered funds.

## 19 September 2026 expansion

Read `docs/vertical-agent-expansion-2026-09-19.md`. TradeCheck v0.2 adds explicit CSV/TSV mapping to reduce preparation friction, with source rows and unknown history preserved. FilingLens is a separate SEC same-period fact comparison beta and local MCP for financial research. Incumbents already provide fundamentals, source links and agents; this is a narrow usability experiment with low commercial confidence, no verified buyer and no checkout. €19/month saved-workspace/watchlist proposal is not built. Relevant entry: English/Chinese Invest hub. Do not infer restatement causes, stock returns, current holdings or investment recommendations from the comparison. Exact periods, conflict handling and source provenance are core product constraints.


## 19 September portfolio and checkout steering

Read `docs/revenue-portfolio-2026-09-19.md` and BPJ `docs/PRD-automatic-checkout-2026-09-19.md`. The owner explicitly requested multi-track revenue research, subsite/tool expansion and automated marketing, prioritizing BPJ payment and automatic placement. Twenty-four candidates across eight tracks are hypotheses, not launched paid products. Existing EUR49/30-day BPJ placement price remains a hypothesis. Vendor ads are a different buyer from free-resource readers. No invented buyer quotes or testimonials.

BPJ implementation uses server-owned Checkout pricing, signed payment events, three sponsored lanes per category with an explicit queue, expiry and refund/dispute suspension. It is one-time payment, not automatic recurring membership. Production readiness and actual payments must be verified separately. Marketing automation prepares tagged links/drafts on the existing daily pipeline; no external messages have been sent and missing metrics remain unknown. Membership value must be saved work, history, batch processing or team access, backed by subscription events and server entitlements before sale.


## Web3 × AI validation and launch — 2026-09-19

Agent Delivery Lab (`verify.agiscorecard.com`) is a bounded free experiment for developers consuming paid API results. Read `docs/agent-delivery-lab-validation-2026-09-19.md`. It checks x402 v2 exact EVM challenge shapes, declared JSON response rules and payment snapshot differences, with an offline Node runner. It does not verify payments or factual accuracy. Hosted history and monitoring at €29/month remain an unavailable price hypothesis; no checkout or verified buyer. Anonymous feedback explicitly includes zero frequency and no-interest answers and separates QA. Launch authorization was explicit in the owner's current request; commercial scaling still requires real purchase and repeat-task evidence.


## AGI community experiment — 2026-09-20

Read `docs/agi-community-research-2026-09-20.md`. The owner requested deep research and an AGI homepage discussion area to grow registrations and traffic. Target hypothesis: readers who want first-hand AI tool evidence, testable AGI predictions and concrete work changes. The first release has three topics, editorial prompts, free same-site registration, moderated submissions, follows and shareable SSR pages. Existing AGI access keys work; free registration grants no paid workspace entitlement.

Alternatives include staying on Reddit/Hugging Face, embedded GitHub comments, and external chat. We have not validated willingness to migrate or contribute. Login-key backup is a friction risk; no email recovery or off-site notifications are promised. All user submissions require review. Editorial prompts are explicitly labeled and excluded from forum-post schema. Shares, external referrals, registrations, approved contributions and return visits remain separate measures. Do not publish generated promotional text into communities that prohibit it, or equate a share button with acquired backlinks.

## BPJ paid-app review pilot — 2026-09-26

Hypothesis: studios maintaining at least two paid apps may pay to reduce payment/access acceptance labor before a release. User/payer authority, actual task, current alternative and buyer net value remain unverified. Existing coding-category visits provide a distribution entry, not proof of buyer fit. Proposed one-time $299 scope is public; no checkout or reserved delivery. Avoid claims of bug-free releases, security audit, saved hours or real customer findings. A sample report is fictional; checklist export prepares work and does not execute tests. Structured applications include a no-budget choice, private email consent and withdrawal. Full protocol and subsequent paid-delivery gates: docs/bpj-release-pilot-2026-09-26.md. This is a specific current-owner exception to historical expansion freezes, not a fleetwide repositioning.

## v8: Fleet outcome audit — 2026-10-01

TDS targets creators and small teams preparing files for publication or handover. This is a segment hypothesis, not validated customer research. Its first three jobs are resizing images, reviewing PDF text changes and recording delivered files. The homepage now demonstrates an actual runnable local sample before the complete twelve-tool directory. AI, JSON, time-zone, PDF and collector routes remain available. Model download and supported-input limitations remain explicit.

Free value is a downloadable processed file or report, without registration. TDS has no validated paid upgrade for this same job; do not map the unrelated membership checkout to document-tool willingness to pay. Consider paid collaboration only after repeated, independently observed requests for history or approvals. No pricing or checkout is being opened in this audit.

AGI retains the evidence-tracking identity and dated verdicts; BPJ retains tool selection and work planning; ECO retains room-climate calculations and purchase research, with affiliate disclosure; Web3 Workbench retains bounded free-beta utilities. Audit changes do not revoke the owner's existing continuous-expansion instructions or restart unrelated experiments. ECO examples must be labelled illustrative unless actual reader evidence exists.

Measurement: GSC 2026-09-01–28 gives AGI 1/143, BPJ 1/704, ECO 0/77, TDS 5/328 (clicks/impressions). TDS public document metrics at 2026-10-01T15:13:27.955Z show 39 anonymous view events and no recorded non-sample completion. These are neither total site users nor proof of no demand. GA4 remains unavailable through the connected reporting scope, and coverage was repaired today. Review the dated audit in docs/fleet-outcome-audit-2026-10-01.md before interpreting growth.

## BPJ GitHub tools for everyday tasks — 2026-10-02

Owner language: “普通人根本不了解 github 的工具 … github 离普通人太远”. Audience hypothesis: nontechnical office workers, students and creators with a concrete file/media/organization job. The free product translates a task into a usable official entry, setup steps, device fit and cost boundaries. Expanded to 80 curated projects, including 68 AI-related additions, following the owner’s explicit request. Applications, frameworks and model repositories are distinct; category/type/device/setup filters and full-catalogue search keep the collection usable. Dated stars are not live trends or hands-on safety certification. AI emphasis covers local chat, knowledge, agents, coding, media, OCR and model inference.

Buyer candidates are commercial maintainers or hosting providers using the existing vendor/sponsorship funnel, separate from organic recommendations. A scoped USD29/application/device onboarding service is a closed hypothesis requiring real requests, fulfillment/support/refund scope and positive delivery margin before sale. Free-source access is never presented as BPJ-owned software or a paid download. Marketing entry: “从 GitHub 找好工具，先看它能帮你做什么。” Owned homepage, contextual Agents links, search, feature map, bilingual JSON and llms distribution. Guide opens and official link opens are actions, not users, installations or revenue. PRD: sites/baipiaoji/docs/PRD-github-tools-2026-10-02.md.


## Tianya Echo joins AGI — owner steering 2026-10-31

Goal: registered users and revenue on the existing AGI domain. Audience hypothesis: Chinese and English readers turning technology/investment narratives into a bounded startup trial or paper-investment plan. This is a focused continuation of the existing Tianya research site, not a new domain or forecast subscription.

Free: complete source-linked research archive, pilot-cost/profit calculator, paper-position scenario, counter-case and review notes, explicit browser save, JSON export/import. A free Fleet account supports the existing AGI community/Jarvis identity; it does not grant cloud storage. Optional paid value: the same record saved with existing AGI membership and version history, 9 USDT/30 days plus matching decimal and network fees, separate backed-up member key, unchanged quotas and no auto-renewal/extra AI. Product attribution: tianya-validation.

Positioning: turn one judgment into a testable next step. The historical snapshot remains 2026-10-05; all 60 curated claims are strictly unknown. Do not sell foreknowledge, guaranteed returns, refreshed models or unverified customer outcomes. Examples are fictional; user inputs and review notes are self-reported.

Owned distribution: bilingual AI-tools hubs, search/agent-readable pages and the existing research site's migration entry. No outside outreach, ad spend or new scheduler. Track fixed demo/own calculation, local-save/export and account/member-entry intents without input text. Account creation, actual member saves and source-attributed settled receipts remain separate server outcomes. Visits/actions are not independent people; membership page opens are not purchases. Revenue and profit remain unverified until actual receipts and costs are reconciled. Main counter-case: JSON is sufficient, separate keys and crypto payment add friction. Diagnose repeat use and checkout friction before adding features.

Version note v16: adds the owner-authorized AGI Tianya migration and its real free/paid boundaries; retains earlier product directions and historical evidence.

Version note v17: adds the AGI AI futures simulator and its registration/revenue measurement boundaries, preserving the concurrent Tianya launch.

Version note v29 (2026-11-30): adds TradeTwin AI (`source.agiscorecard.com/tradetwin` & `/zh/tradetwin`) B2B exporter AI-sourcing spec hub, 3 bilingual manufacturing playbooks, free 1–3 SKU vs USD 39 one-time 50-SKU CSV Batch Pass first-dollar wedge, and fail-closed Stripe/Creem checkout telemetry boundaries.
