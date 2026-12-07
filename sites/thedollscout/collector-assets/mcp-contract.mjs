// Shared public contract for the /mcp endpoint, /for-agents guide, and discovery manifests.
// Slimmed schema payload (~1,550 tokens) — collector tools only, zero off-topic digital utilities.
export const SERVER = { name: 'dollscout', version: '2.8.0' };
export const PROTOCOL_VERSION = '2025-06-18';
export const REGISTRY_NAME = 'io.github.f-tiger/dollscout-collecting';

const language = { type: 'string', enum: ['en', 'de', 'zh'], default: 'en' };
const figureNames = { type: 'array', maxItems: 100, items: { type: 'string', minLength: 1, maxLength: 120 } };
const eventNames = { type: 'array', maxItems: 8, items: { type: 'string', minLength: 1, maxLength: 120 } };
const dim = { type: 'number', exclusiveMinimum: 0, maximum: 100000 };

export const TOOLS = [
  {
    name: 'get_collecting_guide',
    description: 'Read a sourced brand collecting guide with official links and review date.',
    inputSchema: {
      type: 'object',
      properties: {
        brand: { type: 'string', enum: ['labubu', 'skullpanda', 'jellycat', 'sonny-angel', 'smiski', 'hirono', 'dimoo', 'molly'] },
        language,
      },
      required: ['brand'],
    },
  },
  {
    name: 'search_collection_series',
    description: 'Search verified SMISKI and Sonny Angel series/figure names with sources.',
    inputSchema: {
      type: 'object',
      properties: {
        query: { type: 'string', minLength: 1, maxLength: 120 },
        brand: { type: 'string', enum: ['smiski', 'sonny-angel'] },
        limit: { type: 'integer', minimum: 1, maximum: 10, default: 5 },
        language,
      },
      required: ['query'],
    },
  },
  {
    name: 'prepare_collection_checklist',
    description: 'Compare owned/wanted figure names against a verified seriesId and output Markdown.',
    inputSchema: {
      type: 'object',
      properties: {
        seriesId: { type: 'string', minLength: 1, maxLength: 100 },
        owned: figureNames,
        wanted: figureNames,
        language,
      },
      required: ['seriesId', 'owned'],
    },
  },
  {
    name: 'calculate_style_probability',
    description: 'Draw odds for regular (regularStyles+secretOddsN), secret (secretOddsN), or printed (probabilityPercent).',
    inputSchema: {
      type: 'object',
      properties: {
        target: { type: 'string', enum: ['regular', 'secret', 'printed'] },
        boxes: { type: 'integer', minimum: 1, maximum: 100000 },
        regularStyles: { type: 'integer', minimum: 1, maximum: 1000 },
        secretOddsN: { type: 'integer', minimum: 2, maximum: 100000 },
        probabilityPercent: { type: 'number', minimum: 0, maximum: 100 },
      },
      required: ['target', 'boxes'],
    },
  },
  {
    name: 'secret_pull_probability',
    description: 'Independent-draw secret chance in N boxes at 1:oddsN odds, plus 50%/90% box counts.',
    inputSchema: {
      type: 'object',
      properties: {
        oddsN: { type: 'integer', minimum: 2, maximum: 100000 },
        boxes: { type: 'integer', minimum: 1, maximum: 100000 },
      },
      required: ['oddsN', 'boxes'],
    },
  },
  {
    name: 'plan_display_fit',
    description: 'Single-layer rectangular shelf grid fit (same unit for all inputs; optional 90-deg rotation).',
    inputSchema: {
      type: 'object',
      properties: {
        width: dim,
        depth: dim,
        height: dim,
        itemWidth: dim,
        itemDepth: dim,
        itemHeight: dim,
        gap: { type: 'number', minimum: 0, maximum: 100000 },
        rotate: { type: 'boolean', default: true },
      },
      required: ['width', 'depth', 'height', 'itemWidth', 'itemDepth', 'itemHeight', 'gap'],
    },
  },
  {
    name: 'find_collector_tools',
    description: 'List TDS collecting tools and guides by task with URLs and MCP callability.',
    inputSchema: {
      type: 'object',
      properties: {
        task: { type: 'string', enum: ['all', 'odds', 'display', 'collection', 'guides', 'budget', 'progress', 'events'], default: 'all' },
        language,
      },
    },
  },
  {
    name: 'define_labubu_term',
    description: 'Define a Labubu or blind-box collecting term (e.g. lafufu, secret, case).',
    inputSchema: {
      type: 'object',
      properties: { term: { type: 'string', maxLength: 120 } },
      required: ['term'],
    },
  },
];

export const COMPAT_TOOLS = [
  {
    name: 'labubu_rarity_odds',
    description: 'Sourced Labubu / The Monsters secret odds by series format (printed box odds govern).',
    inputSchema: { type: 'object', properties: {} },
  },
  {
    name: 'labubu_fake_signals',
    description: 'Eight sourced Labubu authenticity checks (teeth, box, QR seal, markings, price, seller).',
    inputSchema: { type: 'object', properties: {} },
  },
  {
    name: 'compare_blind_box_budget',
    description: 'Compare capped blind-box draw budget vs confirmed-figure price (stop-on-first-hit).',
    inputSchema: {
      type: 'object',
      properties: {
        budget: { type: 'number', minimum: 0, maximum: 1000000 },
        boxCost: { type: 'number', minimum: 0.01, maximum: 1000000 },
        fixedCost: { type: 'number', minimum: 0, maximum: 1000000 },
        confirmedCost: { type: 'number', minimum: 0, maximum: 1000000 },
        probabilityPercent: { type: 'number', minimum: 0, maximum: 100 },
      },
      required: ['budget', 'boxCost', 'fixedCost', 'confirmedCost', 'probabilityPercent'],
    },
  },
  {
    name: 'estimate_collection_progress',
    description: 'Estimate expected new regular styles, duplicates, and secrets from blind boxes.',
    inputSchema: {
      type: 'object',
      properties: {
        regularStyles: { type: 'integer', minimum: 1, maximum: 1000 },
        ownedStyles: { type: 'integer', minimum: 0, maximum: 1000 },
        boxes: { type: 'integer', minimum: 0, maximum: 100000 },
        secretPercent: { type: 'number', minimum: 0, maximum: 100 },
      },
      required: ['regularStyles', 'ownedStyles', 'boxes', 'secretPercent'],
    },
  },
  {
    name: 'prepare_swap_event_card',
    description: 'Build an unverified swap-event template or wanted/offered card (YYYY-MM-DD eventDate).',
    inputSchema: {
      type: 'object',
      properties: {
        kind: { type: 'string', enum: ['event', 'card'] },
        eventName: { type: 'string', minLength: 1, maxLength: 80 },
        eventDate: { type: 'string', minLength: 10, maxLength: 10 },
        exchangeMode: { type: 'string', enum: ['peer', 'store', 'display'] },
        rulesUrl: { type: 'string', maxLength: 500 },
        note: { type: 'string', maxLength: 240 },
        wanted: eventNames,
        offered: eventNames,
        language,
      },
      required: ['kind', 'eventName', 'eventDate', 'exchangeMode'],
    },
  },
];

for (const t of [...TOOLS, ...COMPAT_TOOLS]) {
  t.annotations = { readOnlyHint: true };
  t.inputSchema.additionalProperties = false;
}

export const RESOURCES = [
  { uri: 'https://thedollscout.com/collector-assets/series-catalog.json', name: 'Verified named collection series with source dates', mimeType: 'application/json' },
  { uri: 'https://thedollscout.com/collector-assets/learning-guides.json', name: 'Practical collecting guides with sources', mimeType: 'application/json' },
  { uri: 'https://thedollscout.com/collector-assets/tool-capabilities.json', name: 'Collector tool catalog', mimeType: 'application/json' },
  { uri: 'https://thedollscout.com/collector-assets/brand-guides.json', name: 'Published collecting guides', mimeType: 'application/json' },
];

export const DEMO_INPUT = { width: 40, depth: 25, height: 30, itemWidth: 8, itemDepth: 6, itemHeight: 15, gap: 1, rotate: true };
