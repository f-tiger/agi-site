#!/usr/bin/env node
/**
 * Zero-network local static auditor CLI for SkillShield Agent Skill.
 * Reads specified local manifest/skill files strictly in local process memory,
 * masks secrets before printing, and outputs the 6-gate deterministic audit JSON.
 */
import { readFileSync } from 'node:fs';
import { basename, resolve } from 'node:path';
import { auditWorkspace } from './core.mjs';

const args = process.argv.slice(2).filter((a) => a !== '--batch');
if (args.length === 0) {
  console.error('Usage: node audit-local.mjs <file1> [file2 ...] (e.g. .mcp.json SKILL.md .gitmodules)');
  process.exit(2);
}

const files = args.map((rel) => {
  const abs = resolve(process.cwd(), rel);
  const content = readFileSync(abs, 'utf8');
  return { name: rel || basename(abs), content };
});

const report = await auditWorkspace(files, { allowBatch: true });
process.stdout.write(JSON.stringify(report, null, 2) + '\n');
