#!/usr/bin/env node
/**
 * Deterministic generator & verifier for SkillShield bilingual pages + private delivery vault:
 *   - sites/agiscorecard/skillshield.html
 *   - sites/agiscorecard/zh/skillshield.html
 *   - sites/agiscorecard/delivery/skillshield-pack.html (private noindex, exempt from sitemap & GA4)
 */
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '../..');
const DATE_ISO = '2026-12-03';
const ASSET_VER = '20261203v1';

const FAQS_EN = [
  {
    q: 'How does SkillShield differ from Perplexity Bumblebee (v0.1)?',
    a: 'Perplexity Bumblebee (Apache-2.0, Go 1.25 CLI) inventories local lockfiles and JSON MCP host configs on macOS/Linux endpoints, and documents in its README that Codex config.toml, Continue YAML, and loose SKILL.md files are out of v0.1 scope. SkillShield runs in your browser or over keyless HTTP MCP without installing Go, parses Codex config.toml, Continue YAML, and loose SKILL.md / CLAUDE.md files, and scans for Trojan Unicode, hidden HTML-comment prompt overrides, unpinned npx/curl pipes, and AGPL/CC-BY-NC commercial license traps.',
  },
  {
    q: 'Are my local mcp.json, .claude.json, or SKILL.md files uploaded to your server?',
    a: 'No. Local drag-and-drop and pasted files are parsed 100% inside browser memory using our shared zero-dependency ESM engine (/skillshield-assets/core.mjs). Detected API keys are masked locally (for example sk-ant-•••[REDACTED]) and never transmitted. Only public GitHub owner/repo scans call /api/skillshield/gh-scan to read public repository manifests.',
  },
  {
    q: 'Does a 90+/100 score certify that an MCP server or skill is safe to execute?',
    a: 'No. SkillShield performs deterministic static inspection of manifests, lockfiles, license metadata, and instruction text. It does not execute code, decompile binaries, or replace runtime sandboxing, network firewalls, or a formal security audit.',
  },
  {
    q: 'What is free forever vs. included in the 29.00 USDT One-Time Pass?',
    a: 'Public GitHub repository scans (?gh=owner/repo), 1-3 file local browser audits, hardened single-config exports (.mcp.json and .claude/settings.json), and the 4-tool keyless MCP server (https://agiscorecard.com/api/skillshield/mcp) are free without registration. The optional 29.00 USDT (BNB Smart Chain BEP-20) one-time pass unlocks 50-file full-repo batch compilation in browser memory, an OWASP LLM Top 10 AI-BOM Markdown report with SHA-256 digests, a zero-dependency Node 20+ CI gate script + GitHub Actions workflow, and a printable browser-memory Commercial Receipt / Technical Service Voucher.',
  },
  {
    q: 'Can Claude Code, Cursor, or Codex call SkillShield directly via MCP before installing a skill?',
    a: 'Yes. Connect the keyless Streamable-HTTP MCP server at https://agiscorecard.com/api/skillshield/mcp (registered as io.github.f-tiger/agent-skill-audit v1.0.0) and invoke audit_github_skill_repo or audit_agent_config_manifest before running npx skills add or claude mcp add.',
  },
];

const FAQS_ZH = [
  {
    q: 'SkillShield 与 Perplexity 开源的 Bumblebee (v0.1) 有什么区别？',
    a: 'Perplexity Bumblebee（Apache-2.0，需本机安装 Go 1.25+ CLI）专注于盘点终端本机的依赖锁文件与 JSON 格式 MCP 配置，并在其官方 README 中明确说明 v0.1 暂不解析 OpenAI Codex config.toml、Continue YAML 以及散落的 SKILL.md 目录。SkillShield 免安装直接在浏览器或免密钥 HTTP MCP 中运行，补齐了 config.toml、YAML 与散落 SKILL.md / CLAUDE.md 解析，并新增隐形双向 Unicode 投毒、HTML 注释提示词覆盖、npx/curl 未锁版本管道以及 AGPL/CC-BY-NC 商用传染协议排查。',
  },
  {
    q: '我拖入或粘贴的本地 mcp.json、.claude.json、SKILL.md 会上传到服务器吗？',
    a: '绝不上传。本地文件拖拽与粘贴 100% 在当前浏览器内存中由零依赖引擎（/skillshield-assets/core.mjs）完成解析，检出的明文 API Key 当场脱敏为 sk-ant-•••[REDACTED]，零字节发往服务端。仅当您主动输入公开 GitHub 仓库（owner/repo）时，服务端才会只读拉取该公开仓库的清单文件。',
  },
  {
    q: '拿到 90 分以上是否代表该开源技能或 MCP 服务绝对安全？',
    a: '不是。SkillShield 仅执行确定性的静态配置清单、锁文件、开源许可证与提示词指令层检查，不运行任何仓库代码、不反编译二进制产物，不能替代容器沙箱隔离或人工安全审计。',
  },
  {
    q: '哪些功能永久免费？29.00 USDT 一次性通行证包含什么交付物？',
    a: '公开 GitHub 仓库体检（支持 ?gh=owner/repo 分享链）、每次 1-3 个本地文件浏览器扫描、加固版 .mcp.json 与 .claude/settings.json 导出，以及 4 工具免密钥 MCP 服务（https://agiscorecard.com/api/skillshield/mcp）均免登录永久免费。可选的 29.00 USDT（BNB Smart Chain BEP-20，一次性买断零月租）在纯浏览器内存解锁最多 50 个文件的整仓批量编译、带 SHA-256 指纹与 OWASP LLM Top 10 映射的客户交付级 AI-BOM 报告、零依赖 Node 20+ CI 拦截脚本与 GitHub Actions 工作流，以及纯本机内存可打印的《商业收据 / 技术服务凭证》。',
  },
  {
    q: 'Claude Code、Cursor 或 Codex 能否在安装未知技能前直接通过 MCP 调用体检？',
    a: '可以。一行命令接入免密钥远程 MCP：claude mcp add --transport http skillshield https://agiscorecard.com/api/skillshield/mcp（官方注册表标识 io.github.f-tiger/agent-skill-audit v1.0.0），在执行 npx skills add 或 claude mcp add 之前先调用 audit_github_skill_repo 即可。',
  },
];

function renderPublicPage(lang) {
  const zh = lang === 'zh';
  const canonical = zh ? 'https://agiscorecard.com/zh/skillshield' : 'https://agiscorecard.com/skillshield';
  const mdUrl = canonical + '.md';
  const title = zh
    ? 'SkillShield 智盾：AI Agent 技能 (SKILL.md) 与 MCP 供应链安全体检台 | AGI Scorecard'
    : 'SkillShield: AI Agent Skill (SKILL.md) & MCP Supply-Chain Auditor | AGI Scorecard';
  const desc = zh
    ? '免安装 2 秒排查 GitHub 开源 Agent 技能与本地 mcp.json / Codex config.toml / SKILL.md 中的未锁版本 npx/curl 管道、隐形 Unicode 提示词投毒、明文密钥泄露与 AGPL/CC-BY-NC 商用协议风险。本地文件 100% 浏览器内存运行。'
    : 'Audit public GitHub agent skills/MCP repos or local mcp.json, Codex config.toml, YAML, and SKILL.md files in 2 seconds for unpinned npx/curl pipes, Trojan Unicode prompt injection, leaked keys, and AGPL/CC-BY-NC license traps. Local files stay 100% in browser memory.';
  const faqs = zh ? FAQS_ZH : FAQS_EN;

  const appSchema = {
    '@context': 'https://schema.org',
    '@type': 'WebApplication',
    name: zh ? 'SkillShield 智盾：AI Agent 技能与 MCP 供应链静态审计台' : 'SkillShield: AI Agent Skill & MCP Supply-Chain Auditor',
    url: canonical,
    dateModified: DATE_ISO,
    description: desc,
    applicationCategory: 'DeveloperApplication',
    operatingSystem: 'Web browser',
    isAccessibleForFree: true,
    offers: { '@type': 'Offer', price: 0, priceCurrency: 'USD' },
    featureList: [
      'Read-only public GitHub SKILL.md and MCP repository manifest audit',
      '100% in-browser local inspection for mcp.json, Codex config.toml, Continue YAML, and SKILL.md',
      'Trojan Source bidirectional & Unicode Tag prompt-injection scanner',
      'Commercial SaaS/client handover license classifier (AGPL-3.0, CC-BY-NC, SSPL, MIT, Apache-2.0)',
      'Keyless Streamable-HTTP MCP server (io.github.f-tiger/agent-skill-audit v1.0.0)',
    ],
    isPartOf: { '@type': 'WebPage', url: zh ? 'https://agiscorecard.com/zh/ai-tools' : 'https://agiscorecard.com/ai-tools' },
  };

  const faqSchema = {
    '@context': 'https://schema.org',
    '@type': 'FAQPage',
    mainEntity: faqs.map((f) => ({
      '@type': 'Question',
      name: f.q,
      acceptedAnswer: { '@type': 'Answer', text: f.a },
    })),
  };

  const h1Text = zh
    ? '安装未知 Agent 技能或向客户交仓前，先做 2 秒供应链与投毒静态体检'
    : 'Audit AI Agent Skills, MCP Configs & Repo Manifests Before They Touch Your Keys';

  const breadcrumbSchema = {
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: [
      {
        '@type': 'ListItem',
        position: 1,
        name: zh ? 'AGI 记分牌' : 'The AGI Scorecard',
        item: zh ? 'https://agiscorecard.com/cn' : 'https://agiscorecard.com/',
      },
      {
        '@type': 'ListItem',
        position: 2,
        name: zh ? 'AI 工具' : 'AI Tools',
        item: zh ? 'https://agiscorecard.com/zh/ai-tools' : 'https://agiscorecard.com/ai-tools',
      },
      {
        '@type': 'ListItem',
        position: 3,
        name: h1Text,
        item: canonical,
      },
    ],
  };

  const capsuleText = zh
    ? '在执行 npx skills add、claude plugin install 或向客户交付 AI 编码仓库前，用 6 道确定性静态门禁排查未锁版本依赖、隐形 Unicode 提示词投毒、明文 API Key 暴露、0.0.0.0 未鉴权监听与 AGPL/CC-BY-NC 商用传染协议。公开仓库只读拉取清单，本地文件 100% 在浏览器内存中脱敏运行，不执行外部代码，也不替代运行时沙箱。'
    : 'Before running npx skills add, claude plugin install, or handing an AI-coded repository to a client, check any public GitHub skill/MCP repo or local workspace config across 6 deterministic static gates: version pinning, Trojan Unicode & hidden prompt overrides, secret & host-mount hygiene, Codex TOML / YAML / SKILL.md schema & AGPL/CC-BY-NC license safety, network binds, and hardened policy output. Local files stay 100% in browser memory; static manifest check only, never runtime safety certification.';

  return `<!doctype html>
<html lang="${zh ? 'zh-Hans' : 'en'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>${title}</title>
<meta name="description" content="${desc}">
<link rel="canonical" href="${canonical}">
<link rel="alternate" hreflang="en" href="https://agiscorecard.com/skillshield">
<link rel="alternate" hreflang="zh-Hans" href="https://agiscorecard.com/zh/skillshield">
<link rel="alternate" hreflang="x-default" href="https://agiscorecard.com/skillshield">
<link rel="alternate" type="text/markdown" href="${mdUrl}">
<meta property="og:title" content="${title}">
<meta property="og:description" content="${desc}">
<meta property="og:url" content="${canonical}">
<meta property="og:type" content="website">
<meta property="og:image" content="https://agiscorecard.com/og-image.png">
<meta name="twitter:card" content="summary">
<link rel="stylesheet" href="/skillshield-assets/skillshield.css?v=${ASSET_VER}">
<script type="module" src="/skillshield-assets/app.mjs?v=${ASSET_VER}"></script>
<script type="application/ld+json">${JSON.stringify(appSchema)}</script>
<script type="application/ld+json">${JSON.stringify(faqSchema)}</script>
<script type="application/ld+json">${JSON.stringify(breadcrumbSchema)}</script>
</head>
<body class="ss-body">
<header class="agi-header"><a href="${zh ? '/cn' : '/'}">AGI Scorecard</a></header>
<a class="ss-skip" href="#main">${zh ? '跳至主内容' : 'Skip to main content'}</a>
<main id="main" class="ss-wrap">
  <section class="ss-hero">
    <div class="updated">Last updated: December 3, 2026 · ${zh ? '免登录 · 本地文件零上传 · 支持免密钥 MCP' : 'No signup · Zero local file upload · Keyless HTTP MCP'}</div>
    <h1>${zh ? '安装未知 Agent 技能或向客户交仓前，先做 2 秒供应链与投毒静态体检' : 'Audit AI Agent Skills, MCP Configs & Repo Manifests Before They Touch Your Keys'}</h1>
    <div class="capsule">${capsuleText}</div>
    <div class="ss-proof-strip">
      <div class="ss-proof-item">
        <strong>${zh ? '补齐 Bumblebee v0.1 盲区' : 'Beyond Bumblebee v0.1 CLI'}</strong>
        <span>${zh ? '免装 Go 1.25，原生解析 Codex config.toml、YAML 与散落 SKILL.md' : 'Zero Go install; parses Codex config.toml, YAML & loose SKILL.md'}</span>
      </div>
      <div class="ss-proof-item">
        <strong>${zh ? '6 道 100 分确定性门禁' : '6 Deterministic 100-Pt Gates'}</strong>
        <span>${zh ? '锁版本 · 隐形 Unicode · 密钥脱敏 · 商用协议 · 监听边界 · 加固输出' : 'Pinning · Trojan Unicode · Secret Masks · License · Binds · Policy'}</span>
      </div>
      <div class="ss-proof-item">
        <strong>${zh ? '双通道：网页 + 免密钥 MCP' : 'Web + Keyless HTTP MCP'}</strong>
        <span><code>https://agiscorecard.com/api/skillshield/mcp</code></span>
      </div>
    </div>
  </section>

  <section class="ss-workbench" aria-label="${zh ? 'SkillShield 交互审计工作台' : 'SkillShield Interactive Audit Workbench'}">
    <div class="ss-panel">
      <div class="ss-tabs" role="tablist">
        <button type="button" class="ss-tab" id="ssTabRepo" role="tab" aria-selected="true" aria-controls="ssPaneRepo">${zh ? '1. 扫描 GitHub 公开仓库' : '1. Audit Public GitHub Repo'}</button>
        <button type="button" class="ss-tab" id="ssTabLocal" role="tab" aria-selected="false" aria-controls="ssPaneLocal">${zh ? '2. 本地配置文件检查（零上传）' : '2. Local Config / SKILL.md (0 Upload)'}</button>
      </div>

      <div id="ssPaneRepo" role="tabpanel" aria-labelledby="ssTabRepo">
        <form id="ssRepoForm">
          <label class="ss-field-label" for="ssRepoInput">${zh ? '输入 GitHub 仓库 owner/repo 或完整链接（只读检查清单，免 git clone）' : 'GitHub owner/repo or URL (read-only manifest check without git clone)'}</label>
          <div class="ss-input-row">
            <input id="ssRepoInput" class="ss-input" type="text" placeholder="perplexityai/bumblebee" autocomplete="off" spellcheck="false">
            <button id="ssRepoSubmit" class="ss-btn ss-btn-primary" type="submit">${zh ? '立即体检 →' : 'Audit Repo →'}</button>
          </div>
        </form>
        <div class="ss-chip-row" aria-label="${zh ? '热门 GitHub 仓库实测快捷入口' : 'Trending late-2026 GitHub repositories'}">
          <button type="button" class="ss-chip" data-ss-repo-chip="perplexityai/bumblebee">perplexityai/bumblebee</button>
          <button type="button" class="ss-chip" data-ss-repo-chip="heydamir/unslop">heydamir/unslop</button>
          <button type="button" class="ss-chip" data-ss-repo-chip="kajisho5/ffmpeg-skill">kajisho5/ffmpeg-skill</button>
          <button type="button" class="ss-chip" data-ss-repo-chip="backnotprop/plannotator">backnotprop/plannotator</button>
        </div>
        <p class="ss-privacy-note">${zh ? '隐私保护：?gh= 分享参数在加载瞬间即从地址栏剥离，绝不写入第三方分析标签。' : 'Privacy: ?gh= share parameters are stripped via history.replaceState on load and never sent to GA4.'}</p>
      </div>

      <div id="ssPaneLocal" role="tabpanel" aria-labelledby="ssTabLocal" hidden>
        <div id="ssDropzone" class="ss-dropzone">
          <label class="ss-field-label" for="ssFileInput">${zh ? '拖拽或选择本地配置文件（免费档 1-3 个，通行证最多 50 个）' : 'Drop or select local files (1-3 free; up to 50 with Pass)'}</label>
          <input id="ssFileInput" type="file" multiple accept=".json,.toml,.yaml,.yml,.md,.txt,.cursorrules,.windsurfrules,.gitmodules">
          <p class="ss-privacy-note">${zh ? '支持 .mcp.json、.claude.json、Codex config.toml、SKILL.md、CLAUDE.md、skills-lock.json、package.json。纯浏览器内存执行。' : 'Supports .mcp.json, .claude.json, Codex config.toml, SKILL.md, CLAUDE.md, skills-lock.json, package.json. 100% browser memory.'}</p>
        </div>
        <label class="ss-field-label" for="ssPasteFilename">${zh ? '或直接粘贴单个文件内容（本地即时脱敏）' : 'Or paste single file content (masked locally)'}</label>
        <input id="ssPasteFilename" class="ss-input" type="text" value=".mcp.json" style="margin-bottom:8px" aria-label="${zh ? '文件名' : 'Filename'}">
        <textarea id="ssPasteContent" class="ss-textarea" rows="5" placeholder="{&quot;mcpServers&quot;: { ... }}"></textarea>
        <div class="ss-action-bar">
          <button type="button" id="ssRunPasteBtn" class="ss-btn ss-btn-primary">${zh ? '本机静态扫描' : 'Run Local Check'}</button>
        </div>
      </div>

      <hr style="border:0;border-top:1px solid var(--ss-line);margin:18px 0">
      <div>
        <span class="ss-field-label">${zh ? '一键加载合成靶场样例（标明示范，不计入真实客户扫描）' : 'Try deterministic synthetic fixtures (labeled demo, separated in telemetry)'}</span>
        <div class="ss-chip-row">
          <button type="button" class="ss-chip" data-ss-demo="poisoned_mcp_skill">${zh ? '高危投毒 MCP + 隐形 Unicode' : 'Poisoned MCP + Trojan Unicode'}</button>
          <button type="button" class="ss-chip" data-ss-demo="vibecoded_agency_repo">${zh ? '外包仓 Codex 未锁权限 + AGPL' : 'Agency Repo: Unpinned + AGPL'}</button>
          <button type="button" class="ss-chip" data-ss-demo="hardened_enterprise">${zh ? '企业级加固规范配置' : 'Hardened Enterprise Baseline'}</button>
        </div>
      </div>
      <p id="ssStatusMsg" class="ss-status-msg" role="status" aria-live="polite"></p>
    </div>

    <div class="ss-panel">
      <div class="ss-score-header">
        <div>
          <strong id="ssResultTarget" style="display:block;font-size:1.02rem">${zh ? '等待体检结果…' : 'Audit Scorecard'}</strong>
          <span id="ssLicenseSummary" style="font-size:0.82rem;color:var(--ss-ink-muted)"></span>
        </div>
        <div>
          <span id="ssPassStateBadge" class="ss-chip" hidden style="margin-right:6px;background:var(--ss-ok-bg);color:var(--ss-ok)"></span>
          <span id="ssScoreBadge" class="ss-score-badge" data-grade="D">--/100</span>
        </div>
      </div>

      <p id="ssTruncBanner" class="ss-capsule" hidden></p>

      <h2 style="font-size:1rem;margin:0 0 8px">${zh ? '六门禁得分明细' : '6-Gate Deterministic Breakdown'}</h2>
      <ul id="ssGateList" class="ss-gate-list"></ul>

      <h2 style="font-size:1rem;margin:0 0 8px">${zh ? '检出风险与修复指令' : 'Detected Findings & Exact Remediations'}</h2>
      <ul id="ssFindingList" class="ss-finding-list"></ul>

      <details>
        <summary style="cursor:pointer;font-weight:600;font-size:0.9rem">${zh ? '查看自动生成的加固版 .mcp.json 与 .claude/settings.json' : 'Inspect Auto-Generated Hardened .mcp.json & .claude/settings.json'}</summary>
        <pre id="ssHardenedMcp" class="ss-code-box"></pre>
        <pre id="ssHardenedClaude" class="ss-code-box"></pre>
      </details>

      <details style="margin-top:8px">
        <summary style="cursor:pointer;font-weight:600;font-size:0.9rem">${zh ? '预览 AI-BOM 供应链清单（Markdown）' : 'Preview AI-BOM Supply-Chain Report (Markdown)'}</summary>
        <pre id="ssBomPreview" class="ss-code-box"></pre>
      </details>

      <div class="ss-action-bar">
        <button type="button" id="ssExportHardenedBtn" class="ss-btn ss-btn-primary">${zh ? '下载加固配置包 (.json)' : 'Download Hardened Configs (.json)'}</button>
        <button type="button" id="ssExportBomBtn" class="ss-btn">${zh ? '导出 AI-BOM 报告 (.md)' : 'Export AI-BOM Report (.md)'}</button>
        <button type="button" id="ssCopyShareBtn" class="ss-btn">${zh ? '复制 ?gh= 分享体检链' : 'Copy ?gh= Audit Link'}</button>
        <button type="button" id="ssCopyBadgeBtn" class="ss-btn">${zh ? '复制 README 徽章' : 'Copy README Badge'}</button>
      </div>
    </div>
  </section>

  <section id="batch" class="ss-section ss-hide-embed">
    <h2>${zh ? '免费基础工具 vs. 50 文件客户交仓与 CI 门禁买断通行证' : 'Free Forever Baseline vs. 50-File AI-BOM & CI Handover Pass'}</h2>
    <p style="margin:0;color:var(--ss-ink-secondary)">${
      zh
        ? '个人开发者日常排查单个开源技能永久免费；面向 AI 代开发团队、外包工作室与企业技术负责人提供一次性买断的整仓 50 文件本地批量审计与 CI 阻断包。'
        : 'Everyday pre-install checks remain free without an account. Engineering leads, fractional CTOs, and AI dev agencies delivering client repos can unlock full 50-file workspace compilation and drop-in CI gates via a one-time pass.'
    }</p>

    <div class="ss-tier-grid">
      <div class="ss-tier-card">
        <h3 style="margin:0">${zh ? '社区与个人版（永久免费）' : 'Community & Solo Dev'}</h3>
        <div class="ss-price">$0 <small>${zh ? '/ 免注册永久可用' : '/ forever · no login'}</small></div>
        <ul style="padding-left:18px;font-size:0.9rem;color:var(--ss-ink-secondary)">
          <li>${zh ? '任意 GitHub 公开技能 / MCP 仓库 6 门禁只读体检与 ?gh= 分享链' : 'Unlimited public GitHub skill/MCP repo 6-gate checks & ?gh= links'}</li>
          <li>${zh ? '每次 1-3 个本地文件纯浏览器内存脱敏扫描' : '1-3 local config/skill files audited 100% in browser memory'}</li>
          <li>${zh ? '导出单份加固版 .mcp.json 与 .claude/settings.json' : 'Single hardened .mcp.json & .claude/settings.json download'}</li>
          <li>${zh ? '4 工具免密钥远程 MCP 接入（Claude Code / Cursor / Codex）' : '4-tool keyless HTTP MCP server access'}</li>
        </ul>
      </div>

      <div class="ss-tier-card ss-tier-paid">
        <h3 style="margin:0">${zh ? '整仓交付与团队治理包（一次性买断）' : 'Repo Handover & CI Governance Pass'}</h3>
        <div class="ss-price">29.00 USDT <small>${zh ? '/ 一次性买断 · 零自动续费' : '/ one-time · BEP-20 · no subscription'}</small></div>
        <ul style="padding-left:18px;font-size:0.9rem;color:var(--ss-ink-secondary)">
          <li>${zh ? '纯浏览器内存一次批量审计最多 50 个项目文件（全仓 SKILL.md + 锁文件 + 工作流）' : 'Batch-audit up to 50 workspace files locally in browser memory (zero file upload)'}</li>
          <li>${zh ? '导出带 SHA-256 指纹与 OWASP LLM Top 10 映射的客户签收级 AI-BOM 报告' : 'Export client-ready OWASP LLM Top 10 AI-BOM Markdown with SHA-256 provenance'}</li>
          <li>${zh ? '内置零依赖 Node 20+ CI 门禁脚本 (skillshield-ci.mjs) 与 GitHub Actions 工作流' : 'Drop-in zero-dependency Node 20+ skillshield-ci.mjs + GitHub Actions PR gate'}</li>
          <li>${zh ? '纯本机内存可打印《商业收据 / 技术服务凭证》（支持填公司抬头、含 txHash）' : 'Browser-memory printable Commercial Receipt / Technical Service Voucher (with txHash)'}</li>
        </ul>
        <p id="ssCheckoutReadiness" style="font-size:0.82rem;color:var(--ss-accent);margin:8px 0">${zh ? '正在检测链上终局区块状态…' : 'Checking live BNB Smart Chain readiness…'}</p>
        <div class="ss-action-bar">
          <button type="button" id="ssOpenCheckoutBtn" class="ss-btn ss-btn-primary">${zh ? '解锁 29.00 USDT 买断通行证 →' : 'Unlock 29.00 USDT Pass →'}</button>
          <button type="button" id="ssPreviewVoucherBtn" class="ss-btn">${zh ? '预览商业收据样例' : 'Preview Commercial Receipt'}</button>
          <button type="button" id="ssFiatDemandBtn" class="ss-btn">${zh ? '需要银行卡 / 对公账单支付？' : 'Need Card / Corporate Invoice?'}</button>
        </div>
      </div>
    </div>

    <div id="ssCheckoutDrawer" class="ss-checkout-drawer" hidden>
      <h3 style="margin:0 0 8px">${zh ? '自助链上结算（BNB Smart Chain BEP-20 USDT，约 45 秒自动发码）' : 'Self-Serve On-Chain Checkout (BNB Smart Chain BEP-20 USDT)'}</h3>
      <label style="display:flex;gap:8px;align-items:flex-start;font-size:0.87rem;margin-bottom:12px">
        <input id="ssAcceptScope" type="checkbox" style="margin-top:4px">
        <span>${
          zh
            ? '我已确认：SkillShield 为确定性静态配置与指令层检查工具（非运行时安全认证或法律意见），本通行证为一次性技术工具买断（无自动扣费，链上转账确认后按微额标识即时签发密钥）。'
            : 'I confirm SkillShield is a deterministic static manifest & instruction-layer utility (not runtime safety certification or legal advice), and this 29.00 USDT BEP-20 transfer is a one-time non-recurring pass.'
        }</span>
      </label>
      <button type="button" id="ssCreateQuoteBtn" class="ss-btn ss-btn-primary">${zh ? '1. 生成专属微额 USDT 报价' : '1. Generate Unique 29.00XXXX USDT Quote'}</button>

      <div id="ssQuoteDetails" class="ss-voucher" hidden></div>

      <div id="ssVerifyBox" style="margin-top:14px" hidden>
        <label class="ss-field-label" for="ssTxHashInput">${zh ? '2. 转账完成后粘贴 BSC 交易哈希 (0x...)' : '2. Paste Completed BSC Transaction Hash (0x...)'}</label>
        <div class="ss-input-row">
          <input id="ssSessionInput" class="ss-input" type="text" placeholder="${zh ? '报价会话号（自动带入或手填 ssq_...）' : 'Quote session (auto-filled or ssq_...)'}" style="max-width:260px">
          <input id="ssTxHashInput" class="ss-input" type="text" placeholder="0x...">
          <button type="button" id="ssVerifyTxBtn" class="ss-btn ss-btn-primary">${zh ? '核验终局区块并发码' : 'Verify & Issue Pass'}</button>
        </div>
        <pre id="ssPassTokenDisplay" class="ss-code-box" hidden></pre>
      </div>

      <hr style="border:0;border-top:1px solid var(--ss-line-strong);margin:16px 0">
      <div>
        <label class="ss-field-label" for="ssRestoreTokenInput">${zh ? '已有通行证密钥 (ss_...)？在此恢复本地 50 文件权限' : 'Already hold a Pass Token (ss_...)? Restore in this browser'}</label>
        <div class="ss-input-row">
          <input id="ssRestoreTokenInput" class="ss-input" type="text" placeholder="ss_...">
          <button type="button" id="ssRestoreTokenBtn" class="ss-btn">${zh ? '验证并恢复' : 'Restore Pass'}</button>
          <a class="ss-btn" href="/delivery/skillshield-pack">${zh ? '打开独立私有交付舱' : 'Open Private Delivery Vault'}</a>
        </div>
      </div>
    </div>

    <div id="ssVoucherBox" class="ss-voucher" hidden>
      <div class="ss-input-row" style="margin-bottom:10px">
        <input id="ssVoucherCompany" class="ss-input" type="text" maxlength="120" placeholder="${zh ? '可选输入贵司报销抬头（100% 留在当前浏览器内存，绝不上传）' : 'Optional company title for expense receipt (100% browser memory, never sent)'}">
        <button type="button" id="ssPrintVoucherBtn" class="ss-btn">${zh ? '打印 / 存为 PDF 凭证' : 'Print / Save PDF Voucher'}</button>
      </div>
      <div id="ssVoucherContent"></div>
    </div>
  </section>

  <section id="mcp" class="ss-section ss-hide-embed">
    <h2>${zh ? '免密钥远程 MCP 接入（让编码智能体安装技能前先自检）' : 'Keyless HTTP MCP Server for Claude Code, Cursor & Codex'}</h2>
    <p style="margin:0 0 10px;color:var(--ss-ink-secondary)">${
      zh
        ? '已发布官方注册表标识 io.github.f-tiger/agent-skill-audit (v1.0.0)，暴露 4 个只读确定性工具，聚合可观测报表公开透明且不记录任何客户文件内容或查询文本。'
        : 'Published as io.github.f-tiger/agent-skill-audit (v1.0.0) with 4 deterministic tools and privacy-preserving 28-day aggregate observability (/api/skillshield/mcp-usage).'
    }</p>
    <pre class="ss-code-box">claude mcp add --transport http skillshield https://agiscorecard.com/api/skillshield/mcp</pre>
    <div class="ss-table-scroll">
      <table class="ss-table">
        <thead>
          <tr>
            <th>${zh ? 'MCP 工具名' : 'MCP Tool'}</th>
            <th>${zh ? '用途与输入边界' : 'Purpose & Input Boundary'}</th>
          </tr>
        </thead>
        <tbody>
          <tr><td><code>audit_github_skill_repo</code></td><td>${zh ? '输入 owner/repo，在 git clone 或 npx 前执行 6 门禁只读仓库清单扫描' : 'Audit any public GitHub owner/repo across all 6 static gates before cloning or running npx'}</td></tr>
          <tr><td><code>audit_agent_config_manifest</code></td><td>${zh ? '内存态审计 1-3 份 mcp.json / config.toml / SKILL.md 并返回脱敏加固配置' : 'Audit 1-3 inline config/skill manifests in memory and return redacted, pinned configs'}</td></tr>
          <tr><td><code>generate_hardened_agent_policy</code></td><td>${zh ? '生成最小权限 .claude/settings.json 与零依赖 Node 20+ CI 门禁脚本' : 'Generate least-privilege .claude/settings.json + zero-dep Node 20+ CI gate script'}</td></tr>
          <tr><td><code>check_license_commercial_safety</code></td><td>${zh ? '识别 AGPL-3.0 / CC-BY-NC / SSPL / MIT / Apache-2.0 商用交付合规边界' : 'Classify SPDX or LICENSE text for AGPL-3.0 / CC-BY-NC / SSPL commercial obligations'}</td></tr>
        </tbody>
      </table>
    </div>
    <p class="ss-privacy-note">${zh ? '透明可观测端点：' : 'Aggregate observability & methodology: '} <a href="/api/skillshield/mcp-usage">/api/skillshield/mcp-usage</a> · <a href="/agents/">${zh ? '浏览 AGI MCP 目录' : 'Browse AGI MCP Directory'}</a> · <a href="/for-agents">${zh ? 'Agent 数据协议总览' : 'All Agent Endpoints'}</a></p>

    <details style="margin-top:14px">
      <summary style="cursor:pointer;font-weight:600;font-size:0.9rem">${zh ? '嵌入此免费审计器到您的内网 Wiki 或技术博客 (?embed=1)' : 'Embed this free auditor on your internal docs or blog (?embed=1)'}</summary>
      <pre id="ssEmbedCode" class="ss-code-box">&lt;iframe src="${canonical}?embed=1" title="SkillShield Agent &amp; MCP Auditor" width="100%" height="780" loading="lazy" style="border:1px solid #e2e8f0;border-radius:12px"&gt;&lt;/iframe&gt;</pre>
      <button type="button" id="ssCopyEmbedBtn" class="ss-btn">${zh ? '复制嵌入代码' : 'Copy Embed Snippet'}</button>
    </details>
  </section>

  <section id="faq" class="ss-section ss-hide-embed">
    <h2>${zh ? '常见问题与方法边界' : 'Frequently Asked Questions & Scope Boundaries'}</h2>
    ${faqs
      .map(
        (f) => `<div class="ss-faq-item"><h3 class="faq-q">${f.q}</h3><p>${f.a}</p></div>`
      )
      .join('\n    ')}
  </section>
</main>
<footer class="ss-footer">
  <span><a href="${zh ? '/cn' : '/'}">AGI Scorecard</a> · SkillShield v1.0.0</span>
  <nav aria-label="Footer">
    <a href="${zh ? '/zh/ai-tools' : '/ai-tools'}">${zh ? '全部 AI 工具' : 'All AI Tools'}</a>
    <a href="${zh ? '/zh/agents/' : '/agents/'}">${zh ? 'MCP 服务目录' : 'MCP Directory'}</a>
    <a href="/for-agents">For Agents</a>
    <a href="/privacy">${zh ? '隐私说明' : 'Privacy'}</a>
  </nav>
</footer>
</body>
</html>
`;
}

function renderPrivateDeliveryPage() {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex, nofollow, noarchive">
<meta name="referrer" content="no-referrer">
<title>SkillShield Private 50-File AI-BOM &amp; CI Delivery Vault</title>
<link rel="stylesheet" href="/skillshield-assets/skillshield.css?v=${ASSET_VER}">
<script type="module" src="/skillshield-assets/app.mjs?v=${ASSET_VER}"></script>
</head>
<body class="ss-body">
<main id="main" class="ss-wrap">
  <section class="ss-hero">
    <div class="ss-meta-line">Private Purchase-Delivery Vault · noindex · Zero Analytics · 100% Browser-Memory Execution</div>
    <h1>SkillShield 50-File AI-BOM &amp; CI Governance Delivery Vault</h1>
    <p class="ss-capsule">Paste or restore your <code>ss_...</code> Pass Token below, then drop up to 50 workspace files (<code>.mcp.json</code>, <code>config.toml</code>, <code>SKILL.md</code>, <code>CLAUDE.md</code>, <code>skills-lock.json</code>, <code>package.json</code>, <code>.github/workflows/*.yml</code>). All compilation and Commercial Receipt generation stays 100% inside your browser memory; no third-party analytics runs on this route.</p>
    <div class="ss-input-row">
      <input id="ssRestoreTokenInput" class="ss-input" type="text" placeholder="ss_...">
      <button type="button" id="ssRestoreTokenBtn" class="ss-btn ss-btn-primary">Verify &amp; Unlock 50-File Compiler</button>
      <a class="ss-btn" href="/skillshield">Back to Public Workbench</a>
    </div>
    <p id="ssStatusMsg" class="ss-status-msg" role="status" aria-live="polite"></p>
  </section>

  <section class="ss-workbench">
    <div class="ss-panel">
      <div id="ssDropzone" class="ss-dropzone">
        <label class="ss-field-label" for="ssFileInput">Drop up to 50 local agent config, lockfile &amp; SKILL.md files (0 bytes uploaded)</label>
        <input id="ssFileInput" type="file" multiple accept=".json,.toml,.yaml,.yml,.md,.txt,.cursorrules,.windsurfrules,.gitmodules">
      </div>
      <div id="ssVoucherBox" class="ss-voucher">
        <div class="ss-input-row" style="margin-bottom:10px">
          <input id="ssVoucherCompany" class="ss-input" type="text" maxlength="120" placeholder="Optional company title for Commercial Receipt (browser memory only)">
          <button type="button" id="ssPrintVoucherBtn" class="ss-btn">Print / Save PDF Receipt</button>
        </div>
        <div id="ssVoucherContent"></div>
      </div>
    </div>

    <div class="ss-panel">
      <div class="ss-score-header">
        <div>
          <strong id="ssResultTarget">Workspace Scorecard</strong>
          <span id="ssLicenseSummary" style="display:block;font-size:0.82rem;color:var(--ss-ink-muted)"></span>
        </div>
        <div>
          <span id="ssPassStateBadge" class="ss-chip" hidden></span>
          <span id="ssScoreBadge" class="ss-score-badge" data-grade="A">--/100</span>
        </div>
      </div>
      <p id="ssTruncBanner" class="ss-capsule" hidden></p>
      <ul id="ssGateList" class="ss-gate-list"></ul>
      <ul id="ssFindingList" class="ss-finding-list"></ul>
      <pre id="ssBomPreview" class="ss-code-box"></pre>
      <div class="ss-action-bar">
        <button type="button" id="ssExportBomBtn" class="ss-btn ss-btn-primary">Download Full AI-BOM + CI Gate (.md)</button>
        <button type="button" id="ssExportHardenedBtn" class="ss-btn">Download Hardened Configs (.json)</button>
      </div>
    </div>
  </section>
</main>
</body>
</html>
`;
}

function ensureSitemapEntries(sitemapPath, checkOnly) {
  let xml = fs.readFileSync(sitemapPath, 'utf8');
  const urls = [
    'https://agiscorecard.com/skillshield',
    'https://agiscorecard.com/zh/skillshield',
  ];
  let changed = false;
  for (const loc of urls) {
    if (!xml.includes(`<loc>${loc}</loc>`)) {
      changed = true;
      const entry = `  <url>\n    <loc>${loc}</loc>\n    <lastmod>${DATE_ISO}</lastmod>\n  </url>\n</urlset>`;
      xml = xml.replace('</urlset>', entry);
    }
  }
  assert.ok(!xml.includes('delivery/skillshield-pack'), 'Private delivery vault must never enter sitemap.xml');
  if (changed && !checkOnly) {
    fs.writeFileSync(sitemapPath, xml, 'utf8');
  }
  if (checkOnly) {
    for (const loc of urls) {
      assert.ok(xml.includes(`<loc>${loc}</loc>`), `Missing ${loc} in sitemap.xml`);
    }
  }
}

function validateGeneratedPage(filePath, expectedCanonical) {
  const html = fs.readFileSync(filePath, 'utf8');
  const openDivs = (html.match(/<div\b/g) || []).length;
  const closeDivs = (html.match(/<\/div>/g) || []).length;
  assert.equal(openDivs, closeDivs, `${filePath}: div imbalance ${openDivs}/${closeDivs}`);
  assert.ok(html.includes(`<link rel="canonical" href="${expectedCanonical}">`), `${filePath}: missing canonical`);
  const visibleFaqs = (html.match(/class="faq-q"/g) || []).length;
  assert.equal(visibleFaqs, 5, `${filePath}: expected 5 visible .faq-q items`);
}

const checkOnly = process.argv.includes('--check');
const enPath = path.join(ROOT, 'skillshield.html');
const zhPath = path.join(ROOT, 'zh', 'skillshield.html');
const deliveryDir = path.join(ROOT, 'delivery');
const deliveryPath = path.join(deliveryDir, 'skillshield-pack.html');
const sitemapPath = path.join(ROOT, 'sitemap.xml');

if (!checkOnly) {
  fs.mkdirSync(path.dirname(zhPath), { recursive: true });
  fs.mkdirSync(deliveryDir, { recursive: true });
  fs.writeFileSync(enPath, renderPublicPage('en'), 'utf8');
  fs.writeFileSync(zhPath, renderPublicPage('zh'), 'utf8');
  fs.writeFileSync(deliveryPath, renderPrivateDeliveryPage(), 'utf8');
}

ensureSitemapEntries(sitemapPath, checkOnly);
validateGeneratedPage(enPath, 'https://agiscorecard.com/skillshield');
validateGeneratedPage(zhPath, 'https://agiscorecard.com/zh/skillshield');

const delivHtml = fs.readFileSync(deliveryPath, 'utf8');
assert.ok(delivHtml.includes('noindex, nofollow, noarchive'), 'Private delivery page must declare noindex');
assert.ok(!delivHtml.includes('consent.mjs'), 'Private delivery page must stay exempt from GA4');

console.log(JSON.stringify({ ok: true, mode: checkOnly ? 'check' : 'build', pages: ['skillshield.html', 'zh/skillshield.html', 'delivery/skillshield-pack.html'] }));
