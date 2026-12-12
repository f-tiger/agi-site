#!/usr/bin/env node
/**
 * Fleet-Wide Deterministic MCP SemVer & Tool-Schema Contract Drift Guard (`tools/verify-mcp-semver.mjs`)
 *
 * Guards all fleet MCP endpoints across `agi-site` (including `agiscorecard`, `getecoback`,
 * `web3-studio` 10-subdomain endpoints, `skillshield`, `buysomething`, `siteready-sync`, and
 * read-only frozen `baipiaoji` / `thedollscout` contracts) against StillOS / AgentCaliper
 * "tool change with no version bump" (`MCP_UNVERSIONED_TOOL_DRIFT`) flags.
 *
 * NOTE: Read-only inspection only — NEVER modifies `sites/baipiaoji/**` or `sites/thedollscout/**`.
 */

import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
export const DEFAULT_REPO_ROOT = path.resolve(__dirname, "..");
export const DEFAULT_LOCK_PATH = path.join(DEFAULT_REPO_ROOT, "tools", "mcp-contracts-lock.json");

const SEMVER_RE = /^(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$/;

export function parseSemver(rawVersion) {
  const clean = String(rawVersion ?? "").trim();
  const match = SEMVER_RE.exec(clean);
  if (!match) return null;
  return {
    raw: clean,
    major: Number.parseInt(match[1], 10),
    minor: Number.parseInt(match[2], 10),
    patch: Number.parseInt(match[3], 10),
    prerelease: match[4] ?? null,
  };
}

export function compareSemver(a, b) {
  const pa = parseSemver(a);
  const pb = parseSemver(b);
  if (!pa || !pb) {
    throw new Error(`INVALID_SEMVER: Cannot compare "${String(a)}" and "${String(b)}".`);
  }
  if (pa.major !== pb.major) return pa.major - pb.major;
  if (pa.minor !== pb.minor) return pa.minor - pb.minor;
  if (pa.patch !== pb.patch) return pa.patch - pb.patch;
  if (pa.prerelease === pb.prerelease) return 0;
  if (pa.prerelease === null) return 1;
  if (pb.prerelease === null) return -1;
  return pa.prerelease.localeCompare(pb.prerelease);
}

export function computeCanonicalToolFilesHash(repoRoot, relativeFiles, extraSalt = "") {
  const hash = crypto.createHash("sha256");
  if (extraSalt) {
    hash.update(`SCOPE:${extraSalt}\n`, "utf8");
  }
  const sorted = [...relativeFiles].sort();
  for (const rel of sorted) {
    const abs = path.join(repoRoot, rel);
    if (!fs.existsSync(abs)) {
      throw new Error(`MISSING_MCP_CONTRACT_SOURCE: Expected "${rel}" at "${abs}".`);
    }
    const normalized = fs
      .readFileSync(abs, "utf8")
      .replace(/\r\n/g, "\n")
      .replace(/\/\*[\s\S]*?\*\//g, "")
      .replace(/^\s*\/\/.*$/gm, "")
      .trim();
    hash.update(`FILE:${rel}\n${normalized}\n---\n`, "utf8");
  }
  return hash.digest("hex");
}

function listRelativeMjsFiles(repoRoot, dirRel, prefixFilter = "") {
  const absDir = path.join(repoRoot, dirRel);
  if (!fs.existsSync(absDir)) return [];
  return fs
    .readdirSync(absDir)
    .filter((f) => f.endsWith(".mjs") && (!prefixFilter || f.startsWith(prefixFilter)))
    .sort()
    .map((f) => path.posix.join(dirRel, f));
}

export function collectFleetMcpEndpoints(repoRoot = DEFAULT_REPO_ROOT) {
  const endpoints = [];

  // 1. agiscorecard.com/mcp (primary hub MCP)
  const agiIndexSrc = fs.readFileSync(
    path.join(repoRoot, "sites/agiscorecard/tools/analytics-worker/index.js"),
    "utf8"
  );
  const agiVerMatch = /MCP_SERVER_INFO\s*=\s*\{[^}]*version\s*:\s*['"]([^'"]+)['"]/.exec(
    agiIndexSrc
  );
  if (!agiVerMatch?.[1]) {
    throw new Error("Could not extract MCP_SERVER_INFO.version from agiscorecard index.js");
  }
  const agiSources = ["sites/agiscorecard/tools/analytics-worker/index.js"];
  endpoints.push({
    name: "com.agiscorecard/agi-scorecard",
    endpoint: "https://agiscorecard.com/mcp",
    manifestPath: "sites/agiscorecard/tools/analytics-worker/index.js",
    version: agiVerMatch[1],
    toolsSha256: computeCanonicalToolFilesHash(repoRoot, agiSources),
    contractSources: agiSources,
  });

  // 2. SkillShield MCP (agiscorecard.com/api/skillshield/mcp)
  const skillManifest = JSON.parse(
    fs.readFileSync(path.join(repoRoot, "sites/agiscorecard/skillshield-server.json"), "utf8")
  );
  const skillSrc = fs.readFileSync(
    path.join(repoRoot, "sites/agiscorecard/tools/skillshield/server.mjs"),
    "utf8"
  );
  const skillRuntimeVer = /SKILLSHIELD_MCP_VERSION\s*=\s*['"]([^'"]+)['"]/.exec(skillSrc)?.[1];
  if (skillRuntimeVer && skillRuntimeVer !== skillManifest.version) {
    throw new Error(
      `MCP_RUNTIME_VERSION_MISMATCH: skillshield-server.json (${skillManifest.version}) !== SKILLSHIELD_MCP_VERSION (${skillRuntimeVer})`
    );
  }
  const skillSources = [
    "sites/agiscorecard/skillshield-server.json",
    "sites/agiscorecard/tools/skillshield/server.mjs",
  ];
  endpoints.push({
    name: skillManifest.name,
    endpoint: skillManifest.remotes[0].url,
    manifestPath: "sites/agiscorecard/skillshield-server.json",
    version: skillManifest.version,
    toolsSha256: computeCanonicalToolFilesHash(repoRoot, skillSources),
    contractSources: skillSources,
  });

  // 3. getecoback.com/mcp/v1
  const ecoManifest = JSON.parse(
    fs.readFileSync(path.join(repoRoot, "sites/getecoback/mcp/server.json"), "utf8")
  );
  const ecoSources = listRelativeMjsFiles(repoRoot, "sites/getecoback/src", "mcp-");
  endpoints.push({
    name: ecoManifest.name,
    endpoint: ecoManifest.remotes[0].url,
    manifestPath: "sites/getecoback/mcp/server.json",
    version: ecoManifest.version,
    toolsSha256: computeCanonicalToolFilesHash(repoRoot, ecoSources),
    contractSources: ecoSources,
  });

  // 4-8. Frozen baipiaoji 5 MCP endpoints (strictly read-only contract verification)
  const bpjSpecs = [
    {
      manifestPath: "sites/baipiaoji/server.json",
      sources: ["sites/baipiaoji/lib/mcp-protocol.mjs", "sites/baipiaoji/data/mcp-discovery.json"],
    },
    {
      manifestPath: "tools/mcp-registry/manifests/bpj-ai-tools.json",
      sources: ["sites/baipiaoji/lib/ai-mcp.mjs"],
    },
    {
      manifestPath: "sites/baipiaoji/startup-mcp/server.json",
      sources: ["sites/baipiaoji/lib/startup-mcp-tools.mjs"],
    },
    {
      manifestPath: "sites/baipiaoji/trade-mcp/server.json",
      sources: ["sites/baipiaoji/lib/trade-mcp-tools.mjs"],
    },
    {
      manifestPath: "sites/baipiaoji/video-mcp/server.json",
      sources: ["sites/baipiaoji/lib/video-mcp.mjs"],
    },
  ];
  for (const spec of bpjSpecs) {
    const m = JSON.parse(fs.readFileSync(path.join(repoRoot, spec.manifestPath), "utf8"));
    endpoints.push({
      name: m.name,
      endpoint: m.remotes[0].url,
      manifestPath: spec.manifestPath,
      version: m.version,
      toolsSha256: computeCanonicalToolFilesHash(repoRoot, spec.sources),
      contractSources: spec.sources,
    });
  }

  // 9. Frozen thedollscout.com/mcp (strictly read-only contract verification)
  const dollManifest = JSON.parse(
    fs.readFileSync(path.join(repoRoot, "sites/thedollscout/mcp/server.json"), "utf8")
  );
  const dollSources = [
    "sites/thedollscout/functions/mcp.js",
    "sites/thedollscout/collector-assets/mcp-contract.mjs",
    "sites/thedollscout/lib/mcp-input-schema.mjs",
  ];
  endpoints.push({
    name: dollManifest.name,
    endpoint: dollManifest.remotes[0].url,
    manifestPath: "sites/thedollscout/mcp/server.json",
    version: dollManifest.version,
    toolsSha256: computeCanonicalToolFilesHash(repoRoot, dollSources),
    contractSources: dollSources,
  });

  // 10. buysomething (source.agiscorecard.com/api/mcp)
  const buyManifest = JSON.parse(
    fs.readFileSync(path.join(repoRoot, "sites/buysomething/server.json"), "utf8")
  );
  const buySources = ["sites/buysomething/mcp.js"];
  endpoints.push({
    name: buyManifest.name,
    endpoint: buyManifest.remotes[0].url,
    manifestPath: "sites/buysomething/server.json",
    version: buyManifest.version,
    toolsSha256: computeCanonicalToolFilesHash(repoRoot, buySources),
    contractSources: buySources,
  });

  // 11. web3-studio workbench hub + 10 scoped web3-* manifests
  const web3HubManifest = JSON.parse(
    fs.readFileSync(path.join(repoRoot, "sites/web3-studio/server.json"), "utf8")
  );
  const web3Sources = [
    "sites/web3-studio/mcp.mjs",
    "sites/web3-studio/market.mjs",
    "sites/web3-studio/research.mjs",
  ];
  endpoints.push({
    name: web3HubManifest.name,
    endpoint: web3HubManifest.remotes[0].url,
    manifestPath: "sites/web3-studio/server.json",
    version: web3HubManifest.version,
    toolsSha256: computeCanonicalToolFilesHash(repoRoot, web3Sources, "hub"),
    contractSources: web3Sources,
  });

  const web3ManifestFiles = fs
    .readdirSync(path.join(repoRoot, "tools/mcp-registry/manifests"))
    .filter((f) => f.startsWith("web3-") && f.endsWith(".json"))
    .sort();
  for (const file of web3ManifestFiles) {
    const relManifest = path.posix.join("tools/mcp-registry/manifests", file);
    const wm = JSON.parse(fs.readFileSync(path.join(repoRoot, relManifest), "utf8"));
    if (wm.version !== web3HubManifest.version) {
      throw new Error(
        `MCP_RUNTIME_VERSION_MISMATCH: ${relManifest} (${wm.version}) !== sites/web3-studio/server.json (${web3HubManifest.version})`
      );
    }
    endpoints.push({
      name: wm.name,
      endpoint: wm.remotes[0].url,
      manifestPath: relManifest,
      version: wm.version,
      toolsSha256: computeCanonicalToolFilesHash(repoRoot, [...web3Sources, relManifest], wm.name),
      contractSources: [...web3Sources, relManifest],
    });
  }

  // 22. siteready-sync mirror manifest (siteready.agiscorecard.com/api/mcp)
  const srSyncManifest = JSON.parse(
    fs.readFileSync(path.join(repoRoot, "tools/siteready-sync/server.json"), "utf8")
  );
  endpoints.push({
    name: srSyncManifest.name,
    endpoint: srSyncManifest.remotes[0].url,
    manifestPath: "tools/siteready-sync/server.json",
    version: srSyncManifest.version,
    toolsSha256: computeCanonicalToolFilesHash(repoRoot, ["tools/siteready-sync/server.json"]),
    contractSources: ["tools/siteready-sync/server.json"],
  });

  return endpoints;
}

export function verifyMcpSemverContracts({ currentEndpoints, baselineLock }) {
  if (!baselineLock || !Array.isArray(baselineLock.endpoints)) {
    throw new Error("MISSING_MCP_CONTRACTS_LOCK: Baseline lock file is missing or malformed.");
  }

  const baselineByName = new Map(
    baselineLock.endpoints.map((entry) => [String(entry.name), entry])
  );

  const violations = [];
  const checked = [];

  for (const curr of currentEndpoints) {
    if (!parseSemver(curr.version)) {
      violations.push(
        `INVALID_SEMVER: Endpoint "${curr.name}" (${curr.manifestPath}) has invalid SemVer "${curr.version}".`
      );
      continue;
    }

    const prev = baselineByName.get(curr.name);
    if (!prev) {
      violations.push(
        `UNREGISTERED_MCP_ENDPOINT_IN_LOCK: Endpoint "${curr.name}" is absent from mcp-contracts-lock.json.`
      );
      continue;
    }

    const semverCmp = compareSemver(curr.version, prev.version);
    if (semverCmp < 0) {
      violations.push(
        `MCP_VERSION_DOWNGRADE: Endpoint "${curr.name}" version regressed from "${prev.version}" to "${curr.version}".`
      );
      continue;
    }

    if (curr.toolsSha256 !== prev.toolsSha256 && semverCmp === 0) {
      violations.push(
        `MCP_UNVERSIONED_TOOL_DRIFT: Endpoint "${curr.name}" (${curr.endpoint}) modified tools/list schema or descriptions (${prev.toolsSha256.slice(0, 12)} -> ${curr.toolsSha256.slice(0, 12)}) without incrementing version "${curr.version}" in ${curr.manifestPath}.`
      );
      continue;
    }

    checked.push({
      name: curr.name,
      endpoint: curr.endpoint,
      version: curr.version,
      previousVersion: prev.version,
      toolsChanged: curr.toolsSha256 !== prev.toolsSha256,
      toolsSha256: curr.toolsSha256,
    });
  }

  return {
    ok: violations.length === 0,
    endpointCount: currentEndpoints.length,
    checked,
    violations,
  };
}

function parseCliArgs(argv) {
  return {
    writeLock: argv.includes("--write-lock"),
    initial: argv.includes("--initial"),
    lockPath: (() => {
      const idx = argv.indexOf("--lock");
      return idx !== -1 && argv[idx + 1] ? path.resolve(argv[idx + 1]) : DEFAULT_LOCK_PATH;
    })(),
  };
}

const isDirectCli =
  process.argv[1] && path.resolve(process.argv[1]) === path.resolve(fileURLToPath(import.meta.url));

if (isDirectCli) {
  try {
    const args = parseCliArgs(process.argv.slice(2));
    const currentEndpoints = collectFleetMcpEndpoints(DEFAULT_REPO_ROOT);

    if (args.writeLock) {
      if (!args.initial && fs.existsSync(args.lockPath)) {
        const existingLock = JSON.parse(fs.readFileSync(args.lockPath, "utf8"));
        const check = verifyMcpSemverContracts({
          currentEndpoints,
          baselineLock: existingLock,
        });
        if (!check.ok) {
          process.stderr.write(
            `[verify-mcp-semver] REFUSING --write-lock without SemVer increment:\n${check.violations.join("\n")}\n`
          );
          process.exit(1);
        }
      }
      const lockPayload = {
        schema_version: "mcp-contracts-lock.v1",
        repository: "f-tiger/agi-site",
        endpoint_count: currentEndpoints.length,
        endpoints: currentEndpoints,
      };
      fs.writeFileSync(args.lockPath, `${JSON.stringify(lockPayload, null, 2)}\n`, "utf8");
      process.stdout.write(
        `${JSON.stringify({ ok: true, wroteLock: args.lockPath, endpointCount: currentEndpoints.length }, null, 2)}\n`
      );
      process.exit(0);
    }

    const baselineLock = JSON.parse(fs.readFileSync(args.lockPath, "utf8"));
    const report = verifyMcpSemverContracts({ currentEndpoints, baselineLock });
    process.stdout.write(`${JSON.stringify(report, null, 2)}\n`);
    if (!report.ok) {
      process.exit(1);
    }
  } catch (err) {
    process.stderr.write(
      `[verify-mcp-semver] ERROR: ${err instanceof Error ? err.message : String(err)}\n`
    );
    process.exit(1);
  }
}
