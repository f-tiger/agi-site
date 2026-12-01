#!/usr/bin/env node
/**
 * Autonomous Cloudflare Secret Synchronizer for TradeTwin BSC BEP-20 USDT Checkout.
 *
 * Reuses the existing repository-authorized owner BSC wallet (`ADS_WALLET`, verified
 * against `OWNER_WALLET_HASH`) and Cloudflare credentials (`CLOUDFLARE_API_TOKEN`,
 * `CLOUDFLARE_ACCOUNT_ID`) during `deploy-buysomething.yml` — zero human terminal
 * intervention required, and zero secret values ever printed or logged.
 *
 * Usage:
 *   node sites/buysomething/tools/sync_tradetwin_web3.mjs --selftest
 *   node sites/buysomething/tools/sync_tradetwin_web3.mjs configure
 */

import assert from "node:assert/strict";
import { createHash, createHmac } from "node:crypto";
import path from "node:path";
import { fileURLToPath } from "node:url";

export const OWNER_WALLET_HASH = "71dd0b6c589b100159753cfa6e3aeebbab0e0a57efe216e6f7aeb80b66a78e3e";
const WORKER_SCRIPT_NAME = "buysomething";

export function walletMatchesHash(wallet, expectedHash = OWNER_WALLET_HASH) {
  return (
    typeof wallet === "string" &&
    /^0x[0-9a-fA-F]{40}$/.test(wallet) &&
    createHash("sha256").update(wallet.toLowerCase()).digest("hex") === expectedHash
  );
}

export function deriveTradetwinTokenSecret(env) {
  const explicit = String(env.ADS_WATCH_SECRET || "").trim();
  let rootKey = "";
  if (explicit) {
    if (explicit.length < 32) {
      throw new Error("ADS_WATCH_SECRET must contain at least 32 characters");
    }
    rootKey = explicit;
  } else {
    const cfToken = String(env.CLOUDFLARE_API_TOKEN || "").trim();
    if (!cfToken) {
      throw new Error("Missing CLOUDFLARE_API_TOKEN for deterministic token-secret derivation");
    }
    rootKey = createHmac("sha256", cfToken).update("f-tiger/agi-site:bpj-web3-watch:v1").digest("hex");
  }
  return createHmac("sha256", rootKey).update("independent-tradetwin:buysomething:v1").digest("hex");
}

export async function configureBuysomethingWeb3(env, requestImpl = fetch, expectedHash = OWNER_WALLET_HASH) {
  const wallet = String(env.ADS_WALLET || "").trim();
  if (!wallet) {
    console.log("sync_tradetwin_web3: ADS_WALLET not set in environment — skipping Web3 secret sync");
    return { configured: false, skipped: true };
  }
  if (!walletMatchesHash(wallet, expectedHash)) {
    throw new Error("ADS_WALLET does not match the owner-approved BSC recipient hash");
  }
  const accountId = String(env.CLOUDFLARE_ACCOUNT_ID || "").trim();
  const apiToken = String(env.CLOUDFLARE_API_TOKEN || "").trim();
  if (!accountId || !apiToken) {
    throw new Error("Missing CLOUDFLARE_ACCOUNT_ID or CLOUDFLARE_API_TOKEN");
  }
  const tokenSecret = deriveTradetwinTokenSecret(env);
  const secretsRoute = `/accounts/${encodeURIComponent(accountId)}/workers/scripts/${WORKER_SCRIPT_NAME}/secrets`;

  async function cf(route, method = "GET", body) {
    const res = await requestImpl(`https://api.cloudflare.com/client/v4${route}`, {
      method,
      headers: {
        Authorization: `Bearer ${apiToken}`,
        "Content-Type": "application/json",
      },
      ...(body ? { body: JSON.stringify(body) } : {}),
      signal: AbortSignal.timeout(30000),
    });
    let data;
    try {
      data = await res.json();
    } catch {
      throw new Error(`Cloudflare ${method} returned invalid JSON (HTTP ${res.status})`);
    }
    if (!res.ok || !data.success) {
      throw new Error(`Cloudflare ${method} failed (HTTP ${res.status})`);
    }
    return data.result;
  }

  const before = await cf(secretsRoute, "GET");
  const beforeNames = Array.isArray(before) ? before.map((x) => x.name) : [];

  await cf(secretsRoute, "PUT", {
    name: "TRADETWIN_WALLET",
    text: wallet.toLowerCase(),
    type: "secret_text",
  });
  // Preserve explicit owner-set TRADETWIN_TOKEN_SECRET if already present; otherwise bind deterministic subkey.
  if (!beforeNames.includes("TRADETWIN_TOKEN_SECRET")) {
    await cf(secretsRoute, "PUT", {
      name: "TRADETWIN_TOKEN_SECRET",
      text: tokenSecret,
      type: "secret_text",
    });
  }

  const after = await cf(secretsRoute, "GET");
  const afterNames = Array.isArray(after) ? after.map((x) => x.name) : [];
  for (const name of [...beforeNames, "TRADETWIN_WALLET", "TRADETWIN_TOKEN_SECRET"]) {
    if (!afterNames.includes(name)) {
      throw new Error(`Worker secret '${name}' missing after synchronization`);
    }
  }

  console.log("buysomething: TradeTwin BSC USDT live checkout secrets verified; existing Worker secrets preserved");
  return { configured: true, skipped: false };
}

async function runSelftest() {
  const sampleWallet = "0x1111111111111111111111111111111111111111";
  const sampleHash = createHash("sha256").update(sampleWallet.toLowerCase()).digest("hex");

  assert.equal(walletMatchesHash(sampleWallet, sampleHash), true);
  assert.equal(walletMatchesHash("0x2222222222222222222222222222222222222222", sampleHash), false);
  assert.equal(walletMatchesHash("not-a-wallet", sampleHash), false);

  const s1 = deriveTradetwinTokenSecret({ ADS_WATCH_SECRET: "a".repeat(64) });
  const s2 = deriveTradetwinTokenSecret({ ADS_WATCH_SECRET: "a".repeat(64) });
  assert.equal(s1, s2);
  assert.match(s1, /^[0-9a-f]{64}$/);
  assert.notEqual(s1, "a".repeat(64));

  // Verify skip when ADS_WALLET absent
  const skipped = await configureBuysomethingWeb3({});
  assert.equal(skipped.configured, false);
  assert.equal(skipped.skipped, true);

  // Verify Cloudflare PUT sequence preserves existing secrets and never leaks values
  const secretSet = new Map([["PACK_TOKEN_SECRET", "secret_text"]]);
  const mockFetch = async (url, init = {}) => {
    assert.ok(url.endsWith("/accounts/acc123/workers/scripts/buysomething/secrets"));
    const method = init.method || "GET";
    if (method === "GET") {
      return new Response(
        JSON.stringify({
          success: true,
          result: [...secretSet.entries()].map(([name, type]) => ({ name, type })),
        }),
        { status: 200 }
      );
    }
    if (method === "PUT") {
      const body = JSON.parse(init.body);
      secretSet.set(body.name, body.type);
      return new Response(JSON.stringify({ success: true, result: { name: body.name, type: body.type } }), { status: 200 });
    }
    throw new Error("Unexpected method");
  };

  const configured = await configureBuysomethingWeb3(
    {
      ADS_WALLET: sampleWallet,
      ADS_WATCH_SECRET: "b".repeat(64),
      CLOUDFLARE_ACCOUNT_ID: "acc123",
      CLOUDFLARE_API_TOKEN: "tok123",
    },
    mockFetch,
    sampleHash
  );
  assert.equal(configured.configured, true);
  assert.equal(secretSet.has("PACK_TOKEN_SECRET"), true);
  assert.equal(secretSet.has("TRADETWIN_WALLET"), true);
  assert.equal(secretSet.has("TRADETWIN_TOKEN_SECRET"), true);

  console.log("sync_tradetwin_web3 --selftest: PASS (owner hash lock, deterministic subkey, secret preservation)");
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const mode = process.argv[2] || "";
  if (mode === "--selftest") {
    await runSelftest();
  } else if (mode === "configure") {
    await configureBuysomethingWeb3(process.env);
  } else {
    console.error("Usage: sync_tradetwin_web3.mjs <--selftest | configure>");
    process.exit(1);
  }
}
