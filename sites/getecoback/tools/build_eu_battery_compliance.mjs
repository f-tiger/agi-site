#!/usr/bin/env node
/**
 * Idempotent injector mounting the EU-Batterieverordnung 2027 & BFSG Marken-Check
 * directory and B2B self-serve audit bridge directly below the payback calculator
 * results section on `sites/getecoback/site/rechner.html`.
 *
 * Never fails the build: upstream timeouts, offline sandboxes, or HTTP errors
 * degrade cleanly to `{ brands: [], fallback: true }` (cold-start countdown state).
 */

import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

import {
  fetchVerifiedEcobackBrands,
  renderEuBatteryComplianceDirectoryHtml,
} from "../site/assets/eu-battery-compliance.mjs";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, "..");
const SITE = path.join(ROOT, "site");

const BLOCK_NAME = "EB_EU_BATTERY_COMPLIANCE";
const TARGET_REL_PATH = "rechner.html";

export function computeAssetVersion(siteDir = SITE) {
  const files = [
    "eu-battery-compliance.mjs",
    "eu-battery-compliance.css",
  ];
  const hash = crypto.createHash("sha256");
  for (const fn of files) {
    hash.update(fs.readFileSync(path.join(siteDir, "assets", fn), "utf8"));
  }
  return hash.digest("hex").slice(0, 12);
}

/**
 * Injects or replaces `<!--EB_EU_BATTERY_COMPLIANCE-->...<!--/EB_EU_BATTERY_COMPLIANCE-->`
 * immediately after the calculator `<div class="workspace">...</div>` results block
 * (right before `<article>`).
 *
 * @param {string} html
 * @param {{
 *   brands?: Array<{ brandName: string; domain: string; category?: string; href?: string }>;
 *   now?: Date | number | string;
 *   sourcePage?: string;
 *   version: string;
 * }} opts
 * @returns {string}
 */
export function injectEuBatteryComplianceBlock(html, opts) {
  const blockPattern = new RegExp(
    `\\s*<!--${BLOCK_NAME}-->[\\s\\S]*?<!--\\/${BLOCK_NAME}-->\\s*`,
    "g"
  );
  const cleaned = html.replace(blockPattern, "\n");

  const widgetHtml = renderEuBatteryComplianceDirectoryHtml({
    brands: opts.brands || [],
    now: opts.now || new Date(),
    sourcePage: opts.sourcePage || "/rechner.html",
  });

  const assetsHtml =
    `<link rel="stylesheet" href="/assets/eu-battery-compliance.css?v=${opts.version}">` +
    `<script type="module" src="/assets/eu-battery-compliance.mjs?v=${opts.version}"></script>`;

  const wrapped = `\n<!--${BLOCK_NAME}-->${widgetHtml}${assetsHtml}<!--/${BLOCK_NAME}-->\n`;

  const anchor = "<article>";
  const idx = cleaned.indexOf(anchor);
  if (idx === -1) {
    throw new Error(
      `Expected '${anchor}' anchor right after calculator results workspace in ${TARGET_REL_PATH}`
    );
  }

  return cleaned.slice(0, idx) + wrapped + cleaned.slice(idx);
}

export async function buildEuBatteryCompliance(options = {}) {
  const siteDir = options.siteDir || SITE;
  const targetFile = path.join(siteDir, TARGET_REL_PATH);
  if (!fs.existsSync(targetFile)) {
    throw new Error(`Calculator page missing: ${targetFile}`);
  }

  const offline = Boolean(options.offline);
  const feedResult = offline
    ? { brands: [], fallback: true }
    : await fetchVerifiedEcobackBrands({
        fetchFn: options.fetchFn,
        timeoutMs: options.timeoutMs,
      });

  const version = computeAssetVersion(siteDir);
  const currentHtml = fs.readFileSync(targetFile, "utf8");
  const updatedHtml = injectEuBatteryComplianceBlock(currentHtml, {
    brands: feedResult.brands,
    now: options.now || new Date(),
    sourcePage: "/rechner.html",
    version,
  });

  if (updatedHtml !== currentHtml) {
    fs.writeFileSync(targetFile, updatedHtml, "utf8");
  }

  return {
    targetFile,
    version,
    brandCount: feedResult.brands.length,
    fallback: feedResult.fallback,
  };
}

const isMain =
  Boolean(process.argv[1]) &&
  import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href;

if (isMain) {
  const offline = process.argv.includes("--offline");
  buildEuBatteryCompliance({ offline })
    .then((summary) => {
      process.stdout.write(
        `EU Battery & BFSG compliance bridge mounted on /rechner.html (brands=${summary.brandCount}, fallback=${summary.fallback}, v=${summary.version})\n`
      );
    })
    .catch((err) => {
      process.stderr.write(`${err instanceof Error ? err.stack : String(err)}\n`);
      process.exitCode = 1;
    });
}
