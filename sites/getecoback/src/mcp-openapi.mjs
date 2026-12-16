// OpenAPI 3.1 gateway + privacy-preserving 28-day MCP observability for getecoback.com.
// Zero affiliate links, zero personal data, zero raw user arguments stored.

export function mcpCallerClass(ua) {
  const u = String(ua || '');
  if (/deploy-selfcheck-bot|deploy-smoke-bot|getecoback-ci|bpj-ci-selftest|crawlprobe|FleetAnalyticsProbe/i.test(u)) {
    return 'ci';
  }
  if (/^(curl|wget|httpie|python-requests|node|go-http-client|libwww|okhttp)\b/i.test(u) || u === '') {
    return 'operator';
  }
  if (/collector|audit|census|verifier|index|prove|probe|research|crawler|spider|bot\b|bot\/|mcp\/\d/i.test(u)) {
    return 'indexer';
  }
  return 'other';
}

const SHAPE_ALPHABET = 'bcdfghjklmnpqrst';

function fnv1aConsonants(str) {
  let h = 0x811c9dc5;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  const u = h >>> 0;
  let out = '';
  for (let shift = 28; shift >= 0; shift -= 4) {
    out += SHAPE_ALPHABET[(u >>> shift) & 0xf];
  }
  return out;
}

export function mcpArgShape(toolName, schemaProps, rawArgs) {
  if (!rawArgs || typeof rawArgs !== 'object' || Array.isArray(rawArgs)) return 'z';
  const allowed = schemaProps && typeof schemaProps === 'object' ? Object.keys(schemaProps) : [];
  const matched = allowed.filter(k => Object.hasOwn(rawArgs, k)).sort();
  if (matched.length === 0) return 'z';
  return 's:' + fnv1aConsonants(`${toolName}:${matched.join(',')}`);
}

export const MCP_OBSERVABILITY_SQL = `
  WITH valid_mcp AS (
    SELECT day, ref, CASE WHEN json_valid(meta) THEN meta END AS vm
    FROM ev WHERE name='mcp_call' AND day >= date('now','-28 day')
  )
  SELECT substr(COALESCE(json_extract(vm,'$.ua'),''), 1, 60) AS ua,
    COUNT(*) AS n,
    COUNT(DISTINCT day) AS d,
    COUNT(DISTINCT CASE WHEN ref != '' THEN ref ELSE COALESCE(json_extract(vm,'$.tool'),'') END) AS shapes,
    SUM(CASE WHEN ref LIKE 's:%' THEN 1 WHEN ref = '' AND vm IS NOT NULL AND json_extract(vm,'$.outcome') IS NOT NULL AND json_extract(vm,'$.outcome') != 'invalid' THEN 1 ELSE 0 END) AS args
  FROM valid_mcp
  GROUP BY ua
`;

export function summarizeMcpObservability(rows) {
  const obs = {
    days: 28,
    variety: 'shape_only',
    calls: 0,
    ci: 0,
    operator: 0,
    indexer: 0,
    other: 0,
    with_args: 0,
    callers: 0,
    demand_callers: 0,
    best: { calls: 0, days: 0, shapes: 0 },
  };
  for (const r of rows || []) {
    const cls = mcpCallerClass(r.ua);
    const n = r.n | 0;
    const d = r.d | 0;
    const shapes = r.shapes | 0;
    const args = r.args | 0;
    obs.calls += n;
    obs[cls] += n;
    if (cls !== 'other') continue;
    obs.callers += 1;
    obs.with_args += args;
    if (args >= 10 && d >= 5 && shapes * 4 >= args) {
      obs.demand_callers += 1;
    }
    if (n > obs.best.calls) {
      obs.best = { calls: n, days: d, shapes };
    }
  }
  return obs;
}

export function buildOpenApiSpec(curatedTools, version, catalogueTotal) {
  const directTools = curatedTools.filter(
    t => t.name !== 'ecoback_werkzeug_finden' && t.name !== 'ecoback_werkzeug_ausfuehren'
  );
  return {
    openapi: '3.1.0',
    info: {
      title: 'EcoBack DACH Household & Home-Climate Decision API',
      version,
      description:
        'Keyless deterministic German/European home-climate, condensation dew-point, cold-cellar dehumidifier, smart radiator valve fit, appliance spare-part nameplate matching, and 12-category product comparison API. Strictly non-commercial (zero affiliate links). Every response includes canonical citation_url and pre-filled stateful interactive_url.',
      termsOfService: 'https://getecoback.com/datenschutz.html',
      contact: {
        name: 'EcoBack Machine Surfaces',
        url: 'https://getecoback.com/for-agents.html',
      },
      license: {
        name: 'CC BY 4.0 (Sizing formulas & non-commercial evidence)',
        url: 'https://creativecommons.org/licenses/by/4.0/',
      },
    },
    servers: [{ url: 'https://getecoback.com', description: 'Production Cloudflare Edge' }],
    paths: {
      '/api/v1/tools': {
        get: {
          operationId: 'listCuratedHouseholdTools',
          summary: `List the ${curatedTools.length} curated EcoBack flagship tools with JSON Schemas`,
          description:
            `Returns the ${directTools.length} direct DACH household calculators/matchers and 2 full-catalogue meta-tools (covering ` +
            catalogueTotal +
            ' total deterministic tasks), plus MCP Streamable HTTP endpoint links.',
          responses: {
            '200': {
              description: 'Curated tool schemas and discovery metadata',
              content: {
                'application/json': {
                  schema: {
                    type: 'object',
                    properties: {
                      version: { type: 'string' },
                      mcp_curated_url: { type: 'string' },
                      catalogue_total: { type: 'integer' },
                      tools: { type: 'array', items: { type: 'object' } },
                    },
                  },
                },
              },
            },
          },
        },
      },
      '/api/v1/calculate': {
        post: {
          operationId: 'executeHouseholdCalculation',
          summary: 'Execute a deterministic EcoBack household calculation or spare-part nameplate match',
          description:
            `Executes any of the ${directTools.length} flagship tools (or any tool name from the ` +
            catalogueTotal +
            '-tool catalogue) with validated inputs and returns structured non-commercial output, citation_url, and pre-filled stateful interactive_url.',
          requestBody: {
            required: true,
            content: {
              'application/json': {
                schema: {
                  type: 'object',
                  required: ['tool', 'arguments'],
                  additionalProperties: false,
                  properties: {
                    tool: {
                      type: 'string',
                      description:
                        'Exact tool name. Recommended flagship tools: ' +
                        directTools.map(t => t.name).join(', '),
                    },
                    arguments: {
                      type: 'object',
                      description: 'Input arguments matching the tool inputSchema from GET /api/v1/tools.',
                    },
                  },
                },
              },
            },
          },
          responses: {
            '200': {
              description: 'Deterministic calculation result with canonical citation_url and interactive_url',
              content: {
                'application/json': {
                  schema: {
                    type: 'object',
                    properties: {
                      ok: { type: 'boolean' },
                      version: { type: 'string' },
                      tool: { type: 'string' },
                      result: { type: 'object' },
                      text: { type: 'string' },
                      citation_url: { type: ['string', 'null'] },
                      interactive_url: { type: ['string', 'null'] },
                    },
                  },
                },
              },
            },
            '400': {
              description: 'Validation error or unknown tool name',
            },
          },
        },
      },
    },
  };
}
