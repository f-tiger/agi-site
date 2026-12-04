# Operations scripts

## `sync-cloudflare-waf.mjs` — edge anti-bot WAF custom rules

Manages three Cloudflare WAF custom rules (phase `http_request_firewall_custom`)
on the fleet zones through the official Rulesets API. Zero dependencies.

```sh
npm --prefix scripts run waf:dry-run                 # offline plan without a token; zone diff with one
CLOUDFLARE_API_TOKEN=... npm --prefix scripts run waf:sync
node scripts/sync-cloudflare-waf.mjs --dry-run --domains=agiscorecard.com,baipiaoji.com
npm --prefix scripts run test:waf
```

Default zones: `agiscorecard.com`, `baipiaoji.com`, `getecoback.com`,
`thedollscout.com` (subdomains such as `source.` or `compute.` belong to the
`agiscorecard.com` zone). The manual GitHub workflow `cloudflare-waf.yml`
runs the same script with the `CLOUDFLARE_API_TOKEN` secret (default dry-run).

| Order | Description | Action |
| --- | --- | --- |
| 1 | `01-Allow-AI-Search-And-Probes` | `skip` (rest of the custom-rules phase): Cloudflare verified bots, named AI/search agents, `FleetAnalyticsProbe`, `__probe=1`, `/.well-known/`, `llms*.txt`, `robots.txt`, `sitemap.xml`, MCP endpoints and payment webhooks |
| 2 | `02-Block-EmptyUA-And-Scanners` | `block`: empty UA, headless/automation and scraper UAs, `/wp-`, `.php`, `/.env`, `/.git` |
| 3 | `03-Challenge-Chrome116-And-CloudASN` | `managed_challenge`: `Chrome/116.`, Linux x86_64 + `Chrome/11`, cloud-hosting ASNs |

Behaviour:

- Rules whose description starts with `01-`, `02-` or `03-` are owned by the
  script and placed first in that order; every other custom rule is kept after
  them. A run that would change nothing makes no write (`unchanged`).
- The plan's custom-rule limit (Free 5, Pro 20, Business 100) is checked before
  writing; `over-limit` writes nothing and exits 1.
- Missing token, 401 or 403: prints the token permissions to enable
  (Zone › Zone › Read and Zone › Zone WAF › Edit), reports `blocked` and exits 0
  so Worker deployments are never blocked. `--strict` exits 2 instead.
- Expressions use Free-plan syntax only (no regex `matches`).

Paths added beyond the original list come from this repo and must stay
reachable by cloud-hosted callers: MCP remotes declared in `server.json` files
(`/api/skillshield/mcp`, `/api/startup-mcp`, `/api/trade-mcp`, `/api/video-mcp`,
`/api/home-mcp`, `/mcp/v1`) and payment webhooks (`/api/webhook`,
`/api/pack/webhook`, `/api/tradetwin/webhook`). Tests fail if a new registered
MCP remote or webhook is not skipped.

Known limits: user-agent and `__probe=1` allowances can be spoofed (the Worker
scanner short-circuit and Analytics Shield still apply behind the WAF); the ASN
challenge also reaches humans on cloud VPNs and unverified Google/AWS fetchers;
operator runs from cloud VMs are challenged unless they send the
`FleetAnalyticsProbe` UA. WAF events are visible in Security › Events; no
GA4 or revenue claim is derived from them.
