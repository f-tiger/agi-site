# SiteReady Lead Radar (`tools/siteready-lead-radar/`)

零外部依赖、100% 只读安全的「SiteReady AI 潜客半自动雷达」本地辅助 CLI，用于替代存在封号或供应链风险的未认证第三方浏览器插件。

## 设计边界与合规纪律

- **100% 只读 GET**：仅读取 Reddit 公开免登录 `.json` 最新帖流与目标独立站公开首屏 HTML / `/llms.txt`，不含任何登录态、Cookie、自动回帖、自动点赞或私信逻辑。
- **严禁接入自动群发 Cron**：本工具仅限创始人本地手动运行（每日约 10 分钟人工挑帖复核），不得加入 GitHub Actions 定时群发任务。
- **SSRF 与大包防护**：内置私有网段 / 本地回环地址拦截、8 秒超时与 512 KiB 响应体截断保护。

## 使用方法

```bash
# 默认扫描过去 24 小时内 r/shopify, r/webflow, r/wordpress, r/ecommerce, r/accessibility, r/webdev
node tools/siteready-lead-radar/scan.mjs --out /tmp/siteready-leads.md

# 可选优先尝试线上 SiteReady 公开扫描接口（不可达时自动回退本地轻量 DOM 检查）
node tools/siteready-lead-radar/scan.mjs --remote-api --out /tmp/siteready-leads.md

# 运行零网络单元测试
node --test tools/siteready-lead-radar/scan.test.mjs
```
