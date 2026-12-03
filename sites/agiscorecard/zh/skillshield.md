# SkillShield 智盾：AI Agent 技能 (SKILL.md) 与 MCP 供应链安全体检台 | AGI Scorecard

_Last updated: December 3, 2026 · 免登录 · 本地文件零上传 · 支持免密钥 MCP_

**Answer:** 在执行 npx skills add、claude plugin install 或向客户交付 AI 编码仓库前，用 6 道确定性静态门禁排查未锁版本依赖、隐形 Unicode 提示词投毒、明文 API Key 暴露、0.0.0.0 未鉴权监听与 AGPL/CC-BY-NC 商用传染协议。公开仓库只读拉取清单，本地文件 100% 在浏览器内存中脱敏运行，不执行外部代码，也不替代运行时沙箱。

## FAQ

**SkillShield 与 Perplexity 开源的 Bumblebee (v0.1) 有什么区别？**

Perplexity Bumblebee（Apache-2.0，需本机安装 Go 1.25+ CLI）专注于盘点终端本机的依赖锁文件与 JSON 格式 MCP 配置，并在其官方 README 中明确说明 v0.1 暂不解析 OpenAI Codex config.toml、Continue YAML 以及散落的 SKILL.md 目录。SkillShield 免安装直接在浏览器或免密钥 HTTP MCP 中运行，补齐了 config.toml、YAML 与散落 SKILL.md / CLAUDE.md 解析，并新增隐形双向 Unicode 投毒、HTML 注释提示词覆盖、npx/curl 未锁版本管道以及 AGPL/CC-BY-NC 商用传染协议排查。

**我拖入或粘贴的本地 mcp.json、.claude.json、SKILL.md 会上传到服务器吗？**

绝不上传。本地文件拖拽与粘贴 100% 在当前浏览器内存中由零依赖引擎（/skillshield-assets/core.mjs）完成解析，检出的明文 API Key 当场脱敏为 sk-ant-•••[REDACTED]，零字节发往服务端。仅当您主动输入公开 GitHub 仓库（owner/repo）时，服务端才会只读拉取该公开仓库的清单文件。

**拿到 90 分以上是否代表该开源技能或 MCP 服务绝对安全？**

不是。SkillShield 仅执行确定性的静态配置清单、锁文件、开源许可证与提示词指令层检查，不运行任何仓库代码、不反编译二进制产物，不能替代容器沙箱隔离或人工安全审计。

**哪些功能永久免费？29.00 USDT 一次性通行证包含什么交付物？**

公开 GitHub 仓库体检（支持?gh=owner/repo 分享链）、每次 1-3 个本地文件浏览器扫描、加固版.mcp.json 与.claude/settings.json 导出，以及 4 工具免密钥 MCP 服务（https://agiscorecard.com/api/skillshield/mcp）均免登录永久免费。可选的 29.00 USDT（BNB Smart Chain BEP-20，一次性买断零月租）在纯浏览器内存解锁最多 50 个文件的整仓批量编译、带 SHA-256 指纹与 OWASP LLM Top 10 映射的客户交付级 AI-BOM 报告、零依赖 Node 20+ CI 拦截脚本与 GitHub Actions 工作流，以及纯本机内存可打印的《商业收据 / 技术服务凭证》。

**Claude Code、Cursor 或 Codex 能否在安装未知技能前直接通过 MCP 调用体检？**

可以。一行命令接入免密钥远程 MCP：claude mcp add --transport http skillshield https://agiscorecard.com/api/skillshield/mcp（官方注册表标识 io.github.f-tiger/agent-skill-audit v1.0.0），在执行 npx skills add 或 claude mcp add 之前先调用 audit_github_skill_repo 即可。

---
Canonical page: https://agiscorecard.com/zh/skillshield
Machine-readable verdicts: https://agiscorecard.com/data.json (CC BY 4.0)
This Markdown mirror is generated from the page; the HTML page is canonical.
