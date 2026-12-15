# Delivery preference

For website launches and material product improvements, complete the product, live verification, marketing design, authorized marketing actions and measurement. Deployment alone does not complete the task.

Define the intended buyer, concrete free and paid value, actual payment readiness and evidence required to improve the offer. Use existing channels and reporting where appropriate. Distinguish tests, scheduled posts, published posts, visits, checkout intent and verified revenue. Record remaining uncertainties honestly.

This preference does not authorize new advertising spend, domain purchases, recurring expenses or unsolicited messages to people. Continue following the repository and site-specific instructions.

# Mandatory GA4 on future releases (owner instruction, 2026-10-03)

Every new website, subdomain, public page and tool must ship with working GA4
pageview measurement and the meaningful actions needed to assess its growth.
This includes pages added by scheduled generators. Analytics is a release
requirement alongside SEO, GEO and applicable IndexNow checks.

Register each hostname and its approved existing property in
`tools/fleet-analytics/registry.json`. After ALL page generators, run
`coverage.py --site SITE --write`, then the same command without `--write`.
Run `verify-live.mjs SITE` after deployment. Missing, duplicate or wrong-property
tags block release. New tools must wire fixed actions such as actual completion,
export, affiliate click or signup; examples and clicks are not revenue.

Use the shared opt-in channel, preserve refusal/withdrawal across templates,
keep first-party counts separate, and never send customer inputs or files.
Private account, purchase-delivery and customer-document exceptions must be
explicitly documented. Do not remove these privacy exclusions to pass a gate.
Documented exception (`siteready.agiscorecard.com`): public `(marketing)` routes
report via dedicated cookieless Consent Mode v2 stream `G-PJXS6PG6EG` (EU TDDDG § 25
`client_storage: "none"`), while statutory EU Battery Regulation (EU) 2023/1542
GS1 Digital Link customer documents under `(dpp)/01/*` and `/p/*` render via an
isolated root layout with zero cookies, zero GA4, and zero external Google Fonts.
Frontend tests are not proof of GA4 backend receipt; verify receipt separately
with genuine traffic, and report missing access or processing lag honestly.

# Fleet account integration (2026-10-04)

All new canonical fleet sites must support the shared Google registration entry. Follow `tools/fleet-account/README.md`: explicit hub consent, exact host allowlist, per-host sessions and private account routes. Include the shared module in deployment path filters and run account security/live checks. Registration does not grant paid access or subscribe users to marketing.

# Default analytics (owner instruction, 2026-10-05)
Public fleet pages start GA4 by default without a consent popup. This supersedes
the earlier opt-in startup requirement. Preserve explicit stored opt-outs, the
footer toggle, QA/DNT/GPC exclusions, isolated Google frame, fixed sanitized
events and private-page exclusions. Do not restore a first-visit consent panel.

# MCP observability release requirement (owner instruction, 2026-11-27)

Every new or materially changed fleet MCP must be traceable and measurable before
release. Use bounded, privacy-preserving server-side records for tool/outcome,
time window and available caller signals. Distinguish authenticated principals,
self-declared client metadata, User-Agent heuristics and unknown/unmeasured data;
never present those signals as verified people or referring websites. Separate
CI/operator/indexer/demo/probe traffic from business evidence, honor existing
QA/DNT/GPC exclusions, and expose aggregate reporting without raw credentials,
customer inputs or private identities. Verify coverage, exclusions and the
reporting window in tests; disclose unsupported routes and historical gaps.
Deployment must verify the live version before publishing its registry version.

# Unattended automation Git push protocol (owner instruction, 2026-12-15)

In scheduled or unattended automation sessions (`21:00` Rainmaker, `22:00` IC Chair, `07:00` CRO, or any automated repository sync across `agi-site` and `../siteready-ai`), never rely on bare `git push origin main`:
1. Unattended sandbox policy may reject direct `POST git-receive-pack` to `refs/heads/main` with `HTTP 403`, fresh VMs require a standalone `gh auth status` call before git's credential helper is wired, isolated Git worktrees may run on detached `HEAD`, and hourly bots frequently advance `origin/main`.
2. Always commit and push via `python3 /home/antigravity/f-tiger/agi-site/tools/fleet/opc_git_ship.py --repo <repo_path> --role <opc-rainmaker|opc-ic|opc-cro> --message "<commit_msg>" --paths <file1> <file2> ...` (run `--selftest` when modifying the shipper). It bootstraps `gh auth status`, rebases with `--autostash` onto latest `origin/main`, pushes `HEAD:refs/heads/main`, and on `HTTP 403` automatically falls back to pushing `opc-auto/*` + `gh pr create --base main` + `gh pr merge --rebase --delete-branch`.

