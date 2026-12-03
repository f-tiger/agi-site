import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { skillshieldRoute } from './server.mjs';

const sql = new DatabaseSync(':memory:');
sql.exec('CREATE TABLE events (ts INTEGER, day TEXT, name TEXT, location TEXT, label TEXT, path TEXT, ua_class TEXT);');
const db = {
  prepare: (q) => ({
    bind: (...args) => ({
      all: async () => ({ results: sql.prepare(q).all(...args) }),
      first: async () => sql.prepare(q).get(...args) ?? null,
      run: async () => sql.prepare(q).run(...args),
    }),
  }),
};
const env = { EVENTS: db, MEMBER_WALLET: '0x' + '1'.repeat(40), MEMBER_WATCH_SECRET: 's'.repeat(64) };

const usageRes = await skillshieldRoute(new Request('https://agiscorecard.com/api/skillshield/mcp-usage'), env);
assert.equal(usageRes.status, 200);
assert.equal((await usageRes.json()).ok, true);

const mcpRes = await skillshieldRoute(new Request('https://agiscorecard.com/api/skillshield/mcp'), env);
assert.equal(mcpRes.status, 200);
assert.equal((await mcpRes.json()).ok, true);

console.log(JSON.stringify(['api/skillshield/mcp-usage', 'api/skillshield/mcp', 'api/skillshield/status']));
