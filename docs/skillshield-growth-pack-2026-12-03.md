# SkillShield (`智盾`) Customer Promotion & Distribution Pack (`2026-12-03`)

- **Status**: `prepared_not_sent` (`published: false`, `sends: 0`, `ad_spend_usd: 0.00`)
- **Governance**: Compliant with `AGENTS.md` Delivery Preference (`$0` ad spend, zero unsolicited bulk outreach, honest separation of live owned-channel links vs. owner-triggered external posts) and `social` skill rules (zero em-dashes, zero `"it's not X, it's Y"` AI tells, concrete proof and dated repository findings first).
- **Registered Campaign Slugs (`tools/fleet-analytics/campaign.mjs` & `data/marketing/campaigns.json`)**:
  - `skillshield-audit-en` -> `https://agiscorecard.com/skillshield`
  - `skillshield-audit-zh` -> `https://agiscorecard.com/zh/skillshield`
  - `skillshield-bom-pass` -> `https://agiscorecard.com/skillshield#batch` (`requires_checkout: true`, gated on live `/api/skillshield/status`)

---

## 1. Live Owned-Channel Distribution Already Deployed (`$0` Spend)

1. **AGI Scorecard Tools Hub (EN + ZH)**: Featured top card on `/ai-tools` and `/zh/ai-tools` with `utm_campaign=skillshield-audit-en` / `skillshield-audit-zh`.
2. **AGI MCP Directory Workflow Strip (EN + ZH)**: Featured pre-install security workflow on `/agents/` and `/zh/agents/` (`92` `search_mcp_catalog` calls/28d).
3. **Agent Protocol & LLM Discovery Surfaces**: Linked in `/for-agents`, `/llms.txt`, `/llms-full.txt`, `/skillshield.md`, `/zh/skillshield.md`, `/sitemap.xml`, `/feed.xml`, and `/changelog`.
4. **Official MCP Registry**: Published as `io.github.f-tiger/agent-skill-audit` (`v1.0.0`) via GitHub OIDC (`skillshield-mcp-publish.yml`) so Claude Code, Cursor, and MCP directories can discover `https://agiscorecard.com/api/skillshield/mcp` directly.

---

## 2. Shareable `?gh=` Diagnostic Audit Links (Instant Value-First Hooks)

Note: `?gh=` prefill is validated against `^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$` and stripped immediately on load via `history.replaceState` so repository slugs never leak into GA4.

- Audit Perplexity Bumblebee: `https://agiscorecard.com/skillshield?gh=perplexityai/bumblebee&utm_source=reddit&utm_medium=social&utm_campaign=skillshield-audit-en`
- Audit Unslop Skill (`SKILL.md` subfolder layout): `https://agiscorecard.com/skillshield?gh=heydamir/unslop&utm_source=reddit&utm_medium=social&utm_campaign=skillshield-audit-en`
- Audit FFmpeg Skill: `https://agiscorecard.com/skillshield?gh=kajisho5/ffmpeg-skill&utm_source=reddit&utm_medium=social&utm_campaign=skillshield-audit-en`
- Audit Plannotator: `https://agiscorecard.com/skillshield?gh=backnotprop/plannotator&utm_source=reddit&utm_medium=social&utm_campaign=skillshield-audit-en`

---

## 3. Ready-to-Publish Community & Social Drafts (`published: false`, `sends: 0`)

### 3A. Reddit `r/ClaudeAI` / `r/mcp` Technical Showcase Draft
- **Target**: `r/ClaudeAI` (Tooling / Showcase flair) or `r/mcp`
- **Title**: `I built a browser-only auditor + keyless HTTP MCP that checks SKILL.md, .mcp.json, and Codex config.toml for unpinned npx pipes, Trojan Unicode, and AGPL traps`
- **Body**:
```text
After reading last week's security audit threads here and testing Perplexity's open-source bumblebee CLI (v0.1), I noticed three practical gaps when vetting community skills and MCP repos before running `npx skills add` or `claude mcp add`:

1. Bumblebee v0.1 requires Go 1.25 locally and notes in its README that OpenAI Codex `config.toml`, Continue YAML, and loose `SKILL.md` folders are out of scope.
2. Static lockfile scanners skip prompt-layer attacks inside `SKILL.md` and `CLAUDE.md`, such as Trojan Source bidirectional/Tag Unicode characters (`U+202E`, `U+E0000..U+E007F`) and hidden HTML-comment instruction overrides.
3. Agencies handing AI-coded repos to clients rarely check whether a copied skill or MCP server carries `AGPL-3.0` or `CC-BY-NC-4.0` restrictions.

I shipped a free static checker at https://agiscorecard.com/skillshield?utm_source=reddit&utm_medium=social&utm_campaign=skillshield-audit-en

What runs free without login:
- Read-only public GitHub `owner/repo` manifest checks (try `?gh=heydamir/unslop` or `?gh=perplexityai/bumblebee`).
- 100% browser-memory local inspection for `.mcp.json`, `.claude.json`, Codex `config.toml`, YAML, and `SKILL.md`. Nothing is uploaded; any pasted `sk-ant-...` or `ghp_...` key is masked locally in memory and rewritten to `${ENV_VAR}` syntax.
- Keyless Streamable-HTTP MCP server so Claude Code can check a repo before installing it:
  `claude mcp add --transport http skillshield https://agiscorecard.com/api/skillshield/mcp`

Scope limit: this is deterministic static manifest, license, and instruction-text inspection only. It does not execute code or replace container sandboxing. Feedback on false positives or missing config formats is very welcome.
```

### 3B. X (Twitter) / LinkedIn Launch Post (EN)
```text
Perplexity's Bumblebee CLI (5.1k stars) put MCP supply-chain hygiene on the map this week, yet Go 1.25 setup leaves Codex config.toml, YAML, loose SKILL.md files, and Trojan Unicode prompt overrides unchecked.

Shipped SkillShield: a 2-second static auditor in the browser + keyless HTTP MCP.

- Local .mcp.json & SKILL.md files stay 100% in browser memory (keys auto-masked to ${ENV_VAR})
- Flags unpinned npx/uvx/curl pipes, hidden bidi/tag Unicode, git submodule CVE-2026-111760 patterns & AGPL/CC-BY-NC traps
- One-line Claude Code MCP:
  claude mcp add --transport http skillshield https://agiscorecard.com/api/skillshield/mcp

Try a live GitHub repo scan free:
https://agiscorecard.com/skillshield?utm_source=x&utm_medium=social&utm_campaign=skillshield-audit-en
```

### 3C. Chinese Developer / Agency Post (V2EX `create` / 即刻 / 知乎 / 公众号短帖)
```text
最近不少团队直接 `npx skills add` 装第三方 SKILL.md 或社区 MCP，交仓给甲方前也没查许可证和明文 Key。Perplexity 刚开源的 Bumblebee (5.1k Star) 需要本机配 Go 1.25，且 v0.1 暂不支持 Codex `config.toml`、YAML 和散落的 `SKILL.md`，也不扫隐形 Unicode 提示词投毒。

刚在主站上线了免安装的静态体检台 SkillShield（智盾）：
https://agiscorecard.com/zh/skillshield?utm_source=v2ex&utm_medium=social&utm_campaign=skillshield-audit-zh

1. 公开 GitHub 仓库输入 `owner/repo` 2 秒出 6 门禁评分（锁版本、隐形双向/Tag Unicode、密钥暴露、0.0.0.0 监听、AGPL/CC-BY-NC 商用传染协议）。
2. 本地 `.mcp.json`、`config.toml`、`SKILL.md` 拖拽或粘贴 100% 在浏览器内存运行，零字节上传，自动导出脱敏加固版 `.mcp.json` 与 `.claude/settings.json`。
3. 支持 Claude Code 一行接入免密钥 MCP，在安装未知技能前先自检：
   `claude mcp add --transport http skillshield https://agiscorecard.com/api/skillshield/mcp`

个人与单仓检查永久免费免登录；外包交仓若需一次在本地内存批量编译 50 个文件并导出带 SHA-256 指纹的 OWASP AI-BOM 报告与 Node 20+ CI 拦截脚本，提供可选的一次性通行证。欢迎拿手头的配置测测误报率。
```

---

## 4. Opt-In 1-to-1 Peer / Agency Diagnostic Note (`sends: 0` — Owner Manual Use Only)

*Use strictly with opted-in engineering peers, existing warm contacts, or inbound leads asking about Claude Code / Cursor repo handover.*

```text
Subject: Quick static check on [Repo Name] MCP / SKILL.md handover

Hi [Name],

Ran a read-only static manifest check on [owner/repo] before client handover using SkillShield:
https://agiscorecard.com/skillshield?gh=[owner/repo]&utm_source=peer_note&utm_medium=referral&utm_campaign=skillshield-audit-en

It checks 6 static gates (unpinned npx/uvx args, Trojan Unicode in SKILL.md/CLAUDE.md, env secret hygiene, Codex TOML / YAML / AGPL-3.0 license safety, and 0.0.0.0 binds). If you also have private .mcp.json or .claude/settings.json files, the second tab runs 100% in browser memory with zero upload.

Sharing in case it saves you a pre-delivery review pass.
```

---

## 5. Staged Google Ads Editor CSV Rows (`Campaign Status = Paused`, `$0.00` Spend)

```csv
Campaign,Campaign Status,Campaign Type,Networks,Budget,Budget type,Bid Strategy Type,Languages,Ad Group,Ad Group Status,Keyword,Criterion Type,Final URL,Headline 1,Headline 2,Headline 3,Description 1,Description 2,Path 1,Path 2
SkillShield-EN-Search,Paused,Search,Google search,10.00,Daily,Maximize clicks,en,MCP-Skill-Security-Audit,Enabled,mcp config security scanner,Phrase,https://agiscorecard.com/skillshield?utm_source=google_ads&utm_medium=paid_search&utm_campaign=skillshield-audit-en,Audit MCP & SKILL.md Configs,Zero Local File Upload,6 Static Supply-Chain Gates,Check GitHub skill repos or local mcp.json and config.toml in 2s. Free browser & MCP tool.,Detect unpinned npx pipes Trojan Unicode leaked keys and AGPL traps before client handover.,skillshield,mcp-audit
SkillShield-EN-Search,Paused,Search,Google search,10.00,Daily,Maximize clicks,en,AI-BOM-Repo-Handover,Enabled,ai agent sbom generator,Phrase,https://agiscorecard.com/skillshield?utm_source=google_ads&utm_medium=paid_search&utm_campaign=skillshield-bom-pass,Generate OWASP AI-BOM Report,50-File Browser Compiler,Node 20 CI Gate Included,Compile up to 50 SKILL.md lockfiles & MCP configs in browser memory with SHA-256 digests.,Free 1-3 file check. Optional 29 USDT one-time pass unlocks 50-file BOM & CI workflow.,skillshield,ai-bom
```
