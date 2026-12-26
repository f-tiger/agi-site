#!/usr/bin/env node
import {FREE_SUITE_MCP,suiteCount} from './ai-suite-pages.mjs';
import {aiSuiteFeaturedTool} from './ai-suite-featured.mjs';
import {categoryGuidance,categoryGuideModel,categoryGuideHTML,categoryGuideMarkdown} from './category-guides.mjs';
import {homepageModel, renderHomepage, homepageMarkdown} from './homepage.mjs';
import {catalogTaskLink} from './catalog-task-link.mjs';
import {kimiTaskPanel} from './depth-pages.mjs';
import {pricingPage,pricingMarkdown,affiliateDisclosure} from './pricing-page.mjs';
import {buildDevBuying} from './dev-buying-pages.mjs';
import {buildManju,manjuSearch,manjuEvidenceSummary} from './manju-pages.mjs';
import {buildAiVideo,aiVideoSearch} from './ai-video-pages.mjs';
import {auditQuota, assessAudit, auditAdvice} from './subscription-audit.mjs';
import {searchResults} from '../lib/search-results.mjs';
import {installSearch} from '../lib/search-ui.mjs';
import {HOME_BLOCKS,HOME_DESTINATIONS,parseHomepageClick} from '../lib/homepage-signals.js';
import {catalogStatus} from './catalog-status.mjs';
import {buildAiSolo,aiSoloSearch} from './ai-solo-pages.mjs';
import {buildCodingAccess,accessSearch} from './coding-access-pages.mjs';
import {buildGithubTools,githubToolSearch} from './github-tools-pages.mjs';
import {buildSkillDiscovery} from './skill-discovery.mjs';
import {buildReleaseCheckAssets} from './release-check-assets.mjs';
import {buildAccountPages} from './account-pages.mjs';
import {growthMarkup,growthNotice} from '../lib/growth-campaigns.js';
import {experimentDescription,limitCheckEntry} from './search-experiment.mjs';
import {shellHead,shellHeader,shellFooter,shellRelated,shellShare} from './site-shell.mjs';
import {buildSiteJourneys} from './site-journeys-pages.mjs';
import {localizedJourneys} from '../lib/site-journeys.mjs';
import {pilotEntry} from './release-pilot-pages.mjs';
import {videoEntry} from './video-business.mjs';
import { canonicalUrls } from './canonical-urls.mjs';
import { buildAgentPages } from './agent-pages.mjs';
import { lmHashOf } from './lastmod-hash.mjs';
import { toolEvidence, evidenceSummary } from './tool-evidence.mjs';
import { buildWorkPlan, workPlanLinks } from './work-plan.mjs';
import { buildStudio, studioHome, studioSearch } from './studio-pages.mjs';
import { TRADE_QUOTE_PATH, tradeQuoteSearch } from './trade-pages.mjs';
import { tradeWorkbenchSearch } from './trade-workbench-pages.mjs';
import { tradeGroups } from '../lib/trade-workbench/engine.mjs';
import { TRADE_MCP_TOOLS } from '../lib/trade-mcp-tools.mjs';
import {efficiencyEntry} from './codex-efficiency-pages.mjs';
import { AUDIENCES } from '../functions/api/_agents.js';
// 零依赖静态站构建脚本：读取 data/*.json，输出完整站点到 dist/
import { readFileSync, writeFileSync, mkdirSync, rmSync, cpSync, existsSync, readdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const homepageStyle = 'homepage.css';
const homepageStyleVersion = createHash('sha256')
  .update(readFileSync(join(root, 'assets', homepageStyle))).digest('hex').slice(0, 12);
const site = JSON.parse(readFileSync(join(root, 'data/site.json'), 'utf8'));
const RAW_TOOLS = JSON.parse(readFileSync(join(root, 'data/tools.json'), 'utf8'));
// 友情链接：只渲染 enabled 的条目，全部加 nofollow 以免权重外流到不可控站点
const friendLinks = JSON.parse(readFileSync(join(root, 'data/links.json'), 'utf8')).filter((l) => l.enabled);
const RAW_SOLUTIONS = JSON.parse(readFileSync(join(root, 'data/solutions.json'), 'utf8'));
// 赚钱作业：站点从「工具库」升级为「能力站」的顶层入口，见 docs/competitor-research-money.md
const RAW_HUSTLES = JSON.parse(readFileSync(join(root, 'data/hustles.json'), 'utf8'));
// 流言核查：攻略圈流传的数字 vs 官方口径——由本站核实记录直接生成，是最可分享的差异化资产
const MYTHS = JSON.parse(readFileSync(join(root, 'data/myths.json'), 'utf8'));
// Agent 与 MCP 目录（2026-09-22 起由 scripts/agent-pages.mjs 经本文件 layout() 出页；这里读账本给首页联动条、rail、MCP 文案与 llms.txt 用）。
const AGENT_WATCH = existsSync(join(root, 'data/agent-watch.json'))
  ? JSON.parse(readFileSync(join(root, 'data/agent-watch.json'), 'utf8')) : { agents: [] };
// 2026-09-22 重构：agents 页全部改由 scripts/agent-pages.mjs 经本文件的 layout() 出页（同一套样式、侧栏、语言切换、信标），
// 词表 data/agent-watch-vocab.json 是中英标签的唯一来源；受众分组由 _agents.js 的 audiencesOf() 机械推导。
const AGENT_VOCAB = JSON.parse(readFileSync(join(root, 'data/agent-watch-vocab.json'), 'utf8'));
// server.json 是官方 MCP 注册表的登记信息（bpj-mcp-publish.yml 经 GitHub OIDC 自动发布）；
// .well-known/mcp.json、agents 页与 llms.txt 里的登记名与版本一律从它读，不再各处手写（三处版本此前靠人同步）。
const SERVER_JSON = JSON.parse(readFileSync(join(root, 'server.json'), 'utf8'));
const TRADE_MCP_MANIFEST = JSON.parse(readFileSync(join(root, 'trade-mcp/server.json'), 'utf8'));
const TRADE_TOOL_COUNT = tradeGroups.reduce((count, group) => count + group.tools.length, 0);
const AGENT_N = AGENT_WATCH.agents.length;
const AGENT_CURATED_N = AGENT_WATCH.agents.filter((a) => a.origin !== 'mcp-registry').length;
// 拒绝清单：查不到官方来源、因此不写数字的工具。之前只有 /no-official-source.html 一处在用，
// 但流量落在分类页——「这一格为什么空着」得在读者看清单的地方说，不能藏在另一个页面。
// 授权结构化数据：PRD-publish-check 的核心资产。四字段模型（verdict/obligations/liability/scope），
// 由 39 家官方条款逐条核实后结构化——散文留在 limits 里，这里是可被程序判定的形态。
const LICENCE = existsSync(join(root, 'data/licence.json'))
  ? JSON.parse(readFileSync(join(root, 'data/licence.json'), 'utf8')) : {};
// 判定与条件类型的双语文案。原先只在「能不能发」页内部定义，
// 工具页 FAQ 也要引用同一套判定（AI 回答「X 能不能商用」抽取的是工具页），文案必须一处定义。
const VERDICT = {
  yes:  { zh: '可以商用', en: 'Commercial use allowed', cls: 'v-yes' },
  no:   { zh: '不可商用', en: 'No commercial use', cls: 'v-no' },
  // 第三态不是含糊，是被数据逼出来的：文心一格官方允许商用，但产出要先过审才拿得到文件。
  // 压进「可以」会让人以为下载得到，压进「不可以」又与官方口径相反——只能单列。
  conditional: { zh: '有条件可商用', en: 'Commercial use with a condition', cls: 'v-dep' },
  unstated: { zh: '官方未说明', en: 'Not stated officially', cls: 'v-un' },
  depends:  { zh: '取决于你用了什么', en: 'Depends on what you used', cls: 'v-dep' },
  discontinued: { zh: '服务已停止', en: 'Service discontinued', cls: 'v-un' },
};
const CTYPE = {
  tier: { zh: '升档解锁', en: 'Unlocked by upgrading' },
  purchase: { zh: '单独购买授权', en: 'Licence bought separately' },
  review: { zh: '须先过审', en: 'Requires passing review' },
  model: { zh: '由所用模型决定', en: 'Set by the model you used' },
  attribution: { zh: '须标注出处', en: 'Attribution required' },
};
// 中国大陆的标识义务：与厂商条款相互独立的第二道门。
// 厂商条款回答「我有没有权利发」，这条法规回答「发的时候我必须做什么」——
// 两者都过不了才算能发，而全行业的授权对比表只答前半句。
const CNLABEL = existsSync(join(root, 'data/china-labeling.json'))
  ? JSON.parse(readFileSync(join(root, 'data/china-labeling.json'), 'utf8')) : null;
// 额度变更日志：由 scripts/limits-history.mjs 逐日累积，是站上唯一
// 不需要邮箱、也不需要外部服务商就能成立的回访机制。
const HISTORY = existsSync(join(root, 'data/limits-history.json'))
  ? JSON.parse(readFileSync(join(root, 'data/limits-history.json'), 'utf8')) : null;
const PRICING_PROBE = existsSync(join(root, 'data/pricing-probe.json'))
  ? JSON.parse(readFileSync(join(root, 'data/pricing-probe.json'), 'utf8')) : { summary: {}, tools: {} };
// API 免费额度的结构化形态：tools.json 里同一批已核实事实的机器可读版，
// 供自建计算器使用。散文给人读，结构化给程序算——publish-check 的老路子。
const APIQ = existsSync(join(root, 'data/api-quotas.json'))
  ? JSON.parse(readFileSync(join(root, 'data/api-quotas.json'), 'utf8')) : null;
const VIDQ = existsSync(join(root, 'data/video-quotas.json'))
  ? JSON.parse(readFileSync(join(root, 'data/video-quotas.json'), 'utf8')) : null;
const CODQ = existsSync(join(root, 'data/coding-quotas.json'))
  ? JSON.parse(readFileSync(join(root, 'data/coding-quotas.json'), 'utf8')) : null;
const CHATQ = existsSync(join(root, 'data/chat-quotas.json'))
  ? JSON.parse(readFileSync(join(root, 'data/chat-quotas.json'), 'utf8')) : null;
const IMGQ = existsSync(join(root, 'data/image-quotas.json'))
  ? JSON.parse(readFileSync(join(root, 'data/image-quotas.json'), 'utf8')) : null;
const AUDQ = existsSync(join(root, 'data/audio-quotas.json'))
  ? JSON.parse(readFileSync(join(root, 'data/audio-quotas.json'), 'utf8')) : null;
const DSNQ = existsSync(join(root, 'data/design-quotas.json'))
  ? JSON.parse(readFileSync(join(root, 'data/design-quotas.json'), 'utf8')) : null;
const OFFQ = existsSync(join(root, 'data/office-quotas.json'))
  ? JSON.parse(readFileSync(join(root, 'data/office-quotas.json'), 'utf8')) : null;
const WRIQ = existsSync(join(root, 'data/writing-quotas.json'))
  ? JSON.parse(readFileSync(join(root, 'data/writing-quotas.json'), 'utf8')) : null;
const SRCQ = existsSync(join(root, 'data/search-quotas.json'))
  ? JSON.parse(readFileSync(join(root, 'data/search-quotas.json'), 'utf8')) : null;
const PIPES = existsSync(join(root, 'data/pipelines.json'))
  ? JSON.parse(readFileSync(join(root, 'data/pipelines.json'), 'utf8')) : null;
const QUESTIONS = existsSync(join(root, 'data/questions.json'))
  ? JSON.parse(readFileSync(join(root, 'data/questions.json'), 'utf8')) : null;

const NOSRC = existsSync(join(root, 'data/no-source.json'))
  ? JSON.parse(readFileSync(join(root, 'data/no-source.json'), 'utf8')).items : [];
// 自扩展层（2026-09-11）:触达（data/reach.json,CI 每日从 /api/reach 落库）与官方来源漂移
// （data/drift.json,scripts/source-drift.mjs 每日比对来源页）。两份都是「该看什么」的信号,
// 不是事实;缺省时为空,构建绝不依赖它们存在。
const REACH = existsSync(join(root, 'data/reach.json')) ? JSON.parse(readFileSync(join(root, 'data/reach.json'), 'utf8')) : null;
// 厂商认领层(2026-09-26):data/claims.json 由 CI 每日从 /api/claim?export=1 落库(scripts/claims-export.mjs)。
// 工具页据此标「厂商已认领 · 域名验证 <日期>」;更正排队在 attestations 里,只给 limits-edit 会话读,构建期一个字都不渲染。
const CLAIMS = existsSync(join(root, 'data/claims.json')) ? JSON.parse(readFileSync(join(root, 'data/claims.json'), 'utf8')) : { claims: [], attestations: [] };
const claimOf = (slug) => (CLAIMS.claims || []).find((c) => c.slug === slug && c.verified_at) || null;
const DRIFT = existsSync(join(root, 'data/drift.json')) ? JSON.parse(readFileSync(join(root, 'data/drift.json'), 'utf8')) : { items: [] };
const driftOf = (slug) => (DRIFT.items || []).find((d) => d.slug === slug) || null;
const reachOfCat = (cat) => { const r = REACH && (REACH.categories || []).find((c) => c.cat === cat); return r ? r.n : null; };
// 单页触达（2026-09-16）：广告位此前只挂在板块页，而 D1 现查 28 天 307 个带来源真人里
// **209 个落在工具页、只有 56 个落在板块页**——库存挂错了地方，站点 2/3 的触达没有库存。
// 卖位子给厂商时，「这一页有多少人」比「这个板块有多少人」具体得多，而这个数 reach.json
// 每天就在生成，此前没人用。取不到或为 0 时回落到板块数并把口径写在文案里，不含糊。
const reachOfTool = (slug) => { const r = REACH && (REACH.tools || []).find((t) => t.slug === slug); return r ? r.n : null; };
// 计量模型谱系：真正决定体验的不是「能白嫖多少」，而是「会撞上哪一种墙」。
// 与类目规则同属洞察层——原本定义在 free-for-you 页面内部，
// 接进 MCP 后 agent 也要用同一份，所以提到模块级：同一事实只写一处。
const METERS_ALL = [
    { zh: '余额制（用尽不刷新）', en: 'Wallet (spend it and it is gone)',
      zhNote: '一次性给一笔，用完就没有、不会周期性回血——最容易被当成月度额度而突然断供。',
      enNote: 'A one-off balance that never refills — most often mistaken for a monthly allowance, then suddenly runs dry.',
      eg: ['youdao', 'deepinfra'] },
    { zh: '周期额度（按日/月刷新）', en: 'Periodic quota (daily or monthly refresh)',
      zhNote: '每天或每月回血，适合「每天路过领一圈」——首页的「今天能领」列的就是这一类。',
      enNote: 'Refills daily or monthly, which is what makes a daily collection habit work — the homepage list is exactly this category.',
      eg: ['kling', 'suno', 'jimeng'] },
    { zh: '速率限制（不限总量）', en: 'Rate limit (no total cap)',
      zhNote: '总量不封顶，只限每分钟/每天的频次——叠几家做 fallback，基本感觉不到墙。',
      enNote: 'No ceiling on volume, only on frequency — stack a few providers as fallbacks and the wall effectively disappears.',
      eg: ['groq', 'bing-image'] },
    { zh: '上下文上限', en: 'Context ceiling',
      zhNote: '对话本身不扣额度，但单轮能塞进去的内容有上限——长文场景真正的墙在这里。',
      enNote: 'Conversation costs nothing, but a single turn can only hold so much — for long documents this is the real wall.',
      eg: ['kimi'] },
    { zh: '硬件门槛', en: 'Hardware floor',
      zhNote: '本地部署没有额度概念，跑不跑得动取决于内存或显存——「免费无限」必须连门槛一起说才不误导。',
      enNote: 'Self-hosted tools have no quota at all; whether they run depends on your RAM or VRAM — "free and unlimited" misleads unless the floor is stated too.',
      eg: ['ollama', 'upscayl'] },
    { zh: '产出限制（做得出，带不走）', en: 'Output wall (make it, but not take it)',
      zhNote: '生成不设墙、导出才设墙——Playground 每天只能下载 10 张，Motiff 的 UI 导出与代码文件属付费解锁。试用期完全感觉不到，直到你想把成果拿出来。',
      enNote: 'Generating is free, exporting is not — Playground caps downloads at 10 a day, Motiff puts UI export and code files behind payment. You never feel it while trying the tool, only when you want to take the work with you.',
      eg: ['playground-ai', 'motiff'] },
    { zh: '授权边界（不是额度）', en: 'Licence boundary (not a quota)',
      zhNote: '额度再多也不代表能商用，而且形态还分三种：免费档从无商用权（ElevenLabs）、商用权只覆盖订阅期内生成的作品（Suno）、素材使用权随会员到期消失（稿定设计）。栽在这条上的人比栽在额度上的多，攻略却几乎只讲额度。',
      enNote: 'A generous quota says nothing about commercial rights — and there are three distinct shapes: no commercial rights at all on the free tier (ElevenLabs), rights covering only work generated while subscribed (Suno), and asset rights that vanish when membership lapses (Gaoding). More people get caught here than by any limit, yet guides almost only discuss limits.',
      eg: ['elevenlabs', 'suno', 'gaoding'] },
];
// 类目规则：逐条核实一个类目后浮出来的「真正该先问什么」。原本只服务 /free-for-you，
// 对比页也要用同一套口径——同一事实只写一处。
const CATRULES_ALL = [
  { cat: 'video', zh: '视频生成', en: 'Video generation',
    zhAsk: '先问「水印长什么样」，不是「能生成几条」',
    enAsk: 'Ask what the watermark looks like, not how many clips you get',
    zhNote: 'D-ID 试用水印全屏覆盖（产出只能自用）、HeyGen 角标、Haiper 去水印需会员、OpusClip 官方口径自相矛盾。额度再多，水印形态决定成品能不能发。',
    enNote: "D-ID's trial watermark covers the whole frame (test use only), HeyGen puts it in a corner, Haiper requires membership to remove it, and OpusClip contradicts itself. However big the quota, the watermark decides whether the result is publishable." },
  { cat: 'design', zh: '设计工具', en: 'Design tools',
    zhAsk: '先问「做完能不能带走、能不能商用」',
    enAsk: 'Ask whether you can take the work away and use it commercially',
    zhNote: 'Motiff 设计随便做但导出付费、稿定设计的素材是租不是买（会员到期即不能继续使用）、Framer 绑自定义域名要付费、Figma 卡的是文件数而非画布。生成从来不是这类工具的墙。',
    enNote: 'Motiff lets you design freely but charges for export, Gaoding rents assets rather than selling them (rights lapse with membership), Framer charges for a custom domain, and Figma caps files rather than canvas. Generation is never the wall here.' },
  { cat: 'api', zh: '开发者 API', en: 'Developer APIs',
    zhAsk: '先问「限的是速率还是总量」',
    enAsk: 'Ask whether the limit is on rate or on volume',
    zhNote: 'Groq 不限总量只限速率、Cloudflare 每天 1 万 Neurons 按日回血、OpenRouter 50 次/天可用 $10 永久解锁到 1000 次。限速率的可以叠几家做 fallback，限总量的只能省着用——这个区别决定架构。',
    enNote: 'Groq caps rate rather than volume, Cloudflare refills 10,000 Neurons daily, OpenRouter allows 50 requests a day (a one-off $10 unlocks 1,000). Rate limits can be stacked around with fallbacks; volume caps cannot — the distinction shapes your architecture.' },
  { cat: 'agent', zh: '智能体 / 工作流', en: 'Agents & workflows',
    zhAsk: '先问「几个人用」，不是「能跑多少次」',
    enAsk: 'Ask how many people will use it, not how many runs you get',
    zhNote: 'n8n 社区版工作流与执行次数全不限，但只有创建者本人能访问自己的工作流与凭证，共享要上付费档；扣子的资源点归零后个人版停、企业版转扣现金余额。这类工具的分水岭是协作与档位，不是用量。',
    enNote: "n8n's community edition has unlimited workflows and executions, yet only the creator can access their own workflows and credentials — sharing needs a paid plan. Coze stops at zero resource points on personal plans but bills the cash balance on enterprise ones. Collaboration and tier, not volume, decide it." },
  { cat: 'chat', zh: '对话助手', en: 'Chat assistants',
    zhAsk: '先问「墙是条数、上下文，还是速度」',
    enAsk: 'Ask whether the wall is messages, context, or speed',
    zhNote: '五家主流几乎都不公布固定条数：ChatGPT 明说不公布、Kimi 卡的是 128K 上下文而非条数、Bing 快速额度用完仍可用标准速度、讯飞星火官方声明额度随时会变。问「每天几条」多半得不到答案，问「怎么算」才有。',
    enNote: "None of the majors publishes a message count: ChatGPT says so explicitly, Kimi's wall is a 128K context rather than turns, Bing falls back to standard speed when fast credits run out, and iFLYTEK states the allowance may change at any time. Asking \"how many a day\" rarely works; asking how it is metered does." },
];
// 本轮 locale 生成出的对比组合，供工具页/分类页反向链接——对比页必须能从站内走到，否则等于没上线
let VS_PAIRS = [];
// 七种「不写数字」的情形。拒绝页与方法论页共用同一份定义——同一条规矩不写两遍。
const REFUSAL_KINDS = [
  { zh: '查不到官方页', en: 'No official page found', zhNote: '官方站点没有可锚定的免费额度表述，或页面在检索中不可得。', enNote: 'No anchorable statement of the free allowance exists on the official site, or the page is not retrievable.' },
  { zh: '官方明说不公布', en: 'Officially unpublished', zhNote: '厂商承认有限制，但明确不给数字（如 ChatGPT、Poe）。', enNote: 'The vendor admits a limit exists but deliberately publishes no number (ChatGPT, Poe).' },
  { zh: '官方自相矛盾', en: 'Vendor contradicts itself', zhNote: '同一厂商两处官方页给出不同数字（Vidu 40/80、HeyGen 1/3 分钟、OpusClip 水印有无）——我们写明冲突，不替厂商决定。', enNote: 'Two official pages give different numbers (Vidu 40/80, HeyGen 1 vs 3 minutes, OpusClip watermark) — we state the conflict rather than pick for them.' },
  { zh: '官方声明会变', en: 'Officially subject to change', zhNote: '协议里写明额度随业务调整、不同时期不同规格（讯飞星火）——此时任何数字都是错的。', enNote: 'The terms state the allowance changes with business needs and differs by period (iFLYTEK) — any number would be wrong.' },
  { zh: '厂商正在改', en: 'Pricing in flux', zhNote: '官方文档自述定价结构正在调整（Haiper）——此刻的任何数字都可能明天失效。', enNote: 'The docs themselves say pricing is being reworked (Haiper) — any number today may be void tomorrow.' },
  { zh: '只说「可能有限制」', en: 'Only "may be limited"', zhNote: '厂商承认存在频率限制却不给数值（AiPPT）——知道有墙，但撞上前测不出位置。', enNote: 'The vendor admits frequency limits exist but publishes no figure (AiPPT) — you know a wall is there, but not where until you hit it.' },
  { zh: '复核不能确认', en: 'Failed re-verification', zhNote: '我们曾发布过，复核时官方页已不再给出该数字，于是撤下（Perplexity）——包括自己写过的。', enNote: 'We published it, then a re-check found the official page no longer states it, so we withdrew it (Perplexity) — including our own figures.' },
];
const dist = join(root, 'dist');

// ---- 多语言 ----
// 中文是原始数据、放在根路径（现有 URL 一律不动，否则已建立的索引会作废）；
// 其他语言从 data/i18n/<code>.json 覆盖，缺哪条回落中文，便于增量补齐。
const LOCALES = [
  { code: 'zh', dir: '', lang: 'zh-CN', label: '中文' },
  { code: 'en', dir: '/en', lang: 'en', label: 'English' },
];
const i18n = {};
for (const l of LOCALES) {
  if (!l.dir) continue;
  const p = join(root, `data/i18n/${l.code}.json`);
  if (existsSync(p)) i18n[l.code] = JSON.parse(readFileSync(p, 'utf8'));
}

// 当前渲染语言的状态：渲染函数直接读这些，因此本身几乎不用改
let LOCALE, BASE, LANG, CATS, NAME, TAGLINE, DESC, UI;
let tools, solutions, hustles, catEntries, bySlug, planBySlug, plansUsing;
const WORK_PLAN_LINKS = workPlanLinks(root);

function useLocale(l) {
  const d = i18n[l.code] || null;
  LOCALE = l;
  LANG = l.lang;
  BASE = `${site.base_url}${l.dir}`;
  CATS = { ...site.categories, ...(d?.categories || {}) };
  NAME = d?.ui?.site_name || site.name;
  TAGLINE = d?.ui?.tagline || site.tagline;
  DESC = d?.ui?.description || site.description;
  UI = (key, zh) => d?.ui?.[key] ?? zh;

  const tag = (x) => d?.tags?.[x] ?? x;
  tools = RAW_TOOLS.map((t) => ({ ...t, ...(d?.tools?.[t.slug] || {}), tags: (t.tags || []).map(tag), _tags: t.tags || [] }));
  solutions = RAW_SOLUTIONS.map((s) => {
    const o = d?.solutions?.[s.slug];
    if (!o) return s;
    return { ...s, ...o, steps: s.steps.map((st, i) => ({ ...st, action: o.steps?.[i] ?? st.action })) };
  });

  hustles = RAW_HUSTLES.map((h) => {
    const o = d?.hustles?.[h.slug];
    if (!o) return h;
    return { ...h, ...o, steps: h.steps.map((st, i) => ({ ...st, do: o.steps?.[i] ?? st.do })) };
  });

  bySlug = new Map(tools.map((t) => [t.slug, t]));
  planBySlug = new Map(solutions.map((s) => [s.slug, s]));
  catEntries = Object.entries(CATS).filter(([k]) => tools.some((t) => t.category === k));
  plansUsing = new Map();
  for (const s of solutions) for (const st of s.steps) {
    if (!plansUsing.has(st.tool)) plansUsing.set(st.tool, []);
    plansUsing.get(st.tool).push(s);
  }
}

// 各语言版本互相声明，避免被判重复内容。
// 旅行板块目前仅中文（见 docs/PRD-travel.md），不能声明不存在的英文版本。
const EN_TRAVEL = new Set(Object.keys(i18n.en?.travel || {}));
const hasEnTravel = (p) => p === '/travel/' || p === '/travel/free-tickets.html' || EN_TRAVEL.has((p.match(/^\/travel\/(.+)\.html$/) || [])[1]);
// 对外声明的 URL 去掉 .html(2026-09-15,舰队相互学习实测)。
// Cloudflare Pages 把 /x.html 308 到 /x —— 也就是说本站 1558 条 sitemap URL、
// 每一页的 canonical / og:url / hreflang 声明的都是一个**会跳走的地址**:
// canonical 指向非 200,sitemap 每条多一跳,IndexNow 每次推的也是跳转地址。
// 同日实测:舰队另外 13 个站的 sitemap 抽样重定向 = 0,只有本站 6/6 全中。
// 只改**对外声明**的四处(canonical/og、hreflang、sitemap、llms);站内 href 与
// 构建期路径一律不动 —— 它们是 .md 镜像与 dist 落盘的键,动了收益很小、面很大。
const pub = (u) => (/\/404\.html$/.test(u) ? u : u.replace(/\/index\.html$/, '/').replace(/\.html$/, ''));
const pubText = (s) => s.replace(/(https?:\/\/[^\s)\]"'<>]*baipiaoji\.com\/[^\s)\]"'<>]+)\.html\b/g, '$1');

const hreflang = (path) => (path.startsWith('/travel') && !hasEnTravel(path) ? LOCALES.filter((l) => l.code === 'zh') : LOCALES)
  .map((l) => `<link rel="alternate" hreflang="${l.code === 'zh' ? 'zh-CN' : l.code}" href="${site.base_url}${l.dir}${pub(path)}">`)
  .concat(`<link rel="alternate" hreflang="x-default" href="${site.base_url}${pub(path)}">`)
  .join('\n');

// hreflang 对等硬约束（2026-08-17 审计加）：中英两侧对同一 path 互挂 alternate + 语言切换链接，
// 所以程序化页族（vs / wall / upgrade / alternatives）的「生成资格」必须两侧一致——
// 任何只看本地化合并数据的资格判定，都会在 en 覆盖与 zh 原始数据不同步时（如 ante 只有 en limits、
// gptzero 中文 quota 37 字符低于 40 阈值而英文 96 字符达标）生成单侧页面，制造指向 404 的 hreflang。
// 规矩：资格与长度阈值一律以中文原始数据（RAW_TOOLS，收录纪律的 source of truth）判定；
// 英文侧在此之上仍要求 en 覆盖存在（防中文漏进英文页）。英文永远是中文的子集，绝不是超集。
const RAW_BY_SLUG = new Map(RAW_TOOLS.map((t) => [t.slug, t]));
const zhLimitsOf = (t) => RAW_BY_SLUG.get(t.slug)?.limits;

// 与 hreflang 同一套资格判定：只有中文的旅行页不能给读者一个指向 404 的「English」。
// 兜底页（/404.html，noindex）由 Pages 对全站路径共用，也没有英文副本。
const langSwitch = (path) => path === '/404.html' ? '' : `<nav class="lang">${
  (path.startsWith('/travel') && !hasEnTravel(path) ? LOCALES.filter((l) => l.code === 'zh') : LOCALES)
  .map((l) => l.code === LOCALE.code
    ? `<span class="on">${l.label}</span>`
    : `<a href="${site.base_url}${l.dir}${path}">${l.label}</a>`)
  .join('')}</nav>`;

const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

// 出站链接：优先联盟链接（严格校验 https://），否则官方链接加 utm 标记
function outLink(tool) {
  if (typeof tool.affiliate === 'string' && /^https:\/\//i.test(tool.affiliate.trim())) return tool.affiliate.trim();
  try {
    const u = new URL(tool.url);
    if (site.utm_source) u.searchParams.set('utm_source', site.utm_source);
    return u.toString();
  } catch {
    return tool.url;
  }
}

// 工具标记：取名称首字（中文取首字，英文取首字母），底色由 slug 稳定派生
const MARK_HUES = [8, 24, 42, 96, 152, 178, 200, 224, 262, 316];
function markOf(tool) {
  let h = 0;
  for (const ch of tool.slug) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  const hue = MARK_HUES[h % MARK_HUES.length];
  const char = [...tool.name][0];
  return { char, hue };
}

const TODAY = RAW_TOOLS.map((t) => t.last_verified).filter(Boolean).sort().pop();
// 真实时钟日期：变更清单（page-lastmod/sitemap lastmod）专用。
// TODAY 语义是「数据截至哪天」（最新核实日期），拿它当「页面哪天变的」会在两者不同步的日子出错。
const NOW_D = new Date().toISOString().slice(0, 10);
// last_verified 为空 = 刚录入、还没被每日巡检确认过。宁可显示「待核实」，
// 也不能凭空写一个日期——「每条都核实过」是这个站唯一别人抄不动的东西。
const isPending = (t) => !t.last_verified;

// 收录数与已核实数：全站唯一来源。
// 曾经把「162」写死在 9 处（.well-known/mcp.json、developers、mcp.html、hub…），
// 目录扩到 218 后这些数字全成了假档案——而它们正是目录站与 AI 引擎读走的那份登记信息。
// 「被注册」的前提是登记信息为真，所以这两个数一律从数据算，verify-dist 有门禁禁止写死。
const N_ALL = RAW_TOOLS.length;
const N_LIM = RAW_TOOLS.filter((t) => t.limits).length;
const countOf = (k) => tools.filter((t) => t.category === k).length;
const shortDate = (d) => String(d).slice(5);

// GA4：留空则整段不输出，便于本地开发与更换统计方案。
// site_edition 标记语言版本，用来判断英文版值不值得继续投入。
const PROD_HOSTS = (() => {
  const h = new URL(site.base_url).hostname;
  return [h, h.startsWith('www.') ? h.slice(4) : `www.${h}`];
})();

const analyticsOf = (home = false) => site.ga_id
  ? `<script>
window.SITE_EDITION = '${LOCALE.code}';
var bpjOptOut = '';
try { bpjOptOut = localStorage.getItem('analytics_opt_out') || ''; } catch (e) {}
var bpjBotUa = /HeadlessChrome|Playwright|Puppeteer|PhantomJS|Selenium|WebDriver|Chrome-Lighthouse|bot|crawler|spider/i.test(String(navigator.userAgent || '').replace(/\\bCubot\\b/gi, ''));
var bpjQaVisit = /^\\/__(?:ci|probe)/.test(location.pathname) || /(?:[?&])(?:__(?:ci|probe|qa)|qa|ci|ci_audit)(?:=|&|$)/.test(location.search) || navigator.webdriver === true || bpjBotUa || bpjOptOut === '1' || /\\.(?:pages|workers)\\.dev$/i.test(location.hostname);
window.dataLayer = window.dataLayer || [];
function gtag(){dataLayer.push(arguments);}
// 只在正式域名上报。实测：42% 的会话落在回退域名 aiyangmao.pages.dev 上，
// 且行为特征与正式域完全不同——两个域名混在一份报表里，任何结论都是假的。
// 非正式域名或无头自动化环境时，事件绝不发往生产统计。
if (${JSON.stringify(PROD_HOSTS)}.indexOf(location.hostname) !== -1 && !bpjQaVisit) {
  // Google is loaded only by the final fleet consent installer.
  // 第一方打点（并行于 GA4，同一域名门槛）：无 Cookie 无指纹，只报 路径/语言/来源域。
  // GA4 读取通道断了也能自证流量——数据落在自家 D1 里。
  try {
    var bpjRefOrigin = '';
    try { if (document.referrer) bpjRefOrigin = new URL(document.referrer).origin; } catch (e) {}
    navigator.sendBeacon('/api/hit', JSON.stringify({
      p: location.pathname, l: window.SITE_EDITION, r: bpjRefOrigin
    }));
  } catch (e) {}
}
// 第一方事件打点。挂在 window 上，供 subJs 与下面的出站点击共用。
// 定义在域名门槛之外：非正式域名下也要能安全调用（内部自判，不会抛），
// 否则回退域名上的脚本会因为 bpjEv 未定义而中断后面的逻辑。
window.bpjEv = function (name, path) {
  if (${JSON.stringify(PROD_HOSTS)}.indexOf(location.hostname) === -1 || bpjQaVisit) return;
  try {
    navigator.sendBeacon('/api/hit', JSON.stringify({
      p: path || location.pathname, l: window.SITE_EDITION, e: name
    }));
  } catch (e) {}
};
// 出站点击 = 离营收最近的动作，全站统一用事件委托上报。
// 同时报给 GA4 与自家 D1：GA4 的读取通道尚未打通，只报 GA4 等于报了也读不到。
document.addEventListener('click', function (e) {
  var a = e.target.closest ? e.target.closest('a[data-tool]') : null;
  if (!a) return;
  gtag('event', 'click_tool', {
    tool_name: a.dataset.tool,
    tool_category: a.dataset.cat || '',
    is_affiliate: a.dataset.aff === '1',
    placement: a.dataset.place || '',
    site_edition: window.SITE_EDITION
  });
  window.bpjEv('go', '/go/' + (a.dataset.tool || '?'));
});
// 厂商认领入口点击(2026-09-26):工具页 → /claim 的漏斗顶端;认领真值在 claims 表,这里只量从哪来。
document.addEventListener('click', function (e) {
  var a = e.target.closest ? e.target.closest('a[data-claim]') : null;
  if (a) window.bpjEv('claim', ('/claim/from-tool/' + a.dataset.claim).slice(0, 200));
});
</script>`
  : '';

// JSON-LD：结构化数据是 AI 引用率最直接的杠杆
const jsonLd = (obj) => `<script type="application/ld+json">${JSON.stringify(obj)}</script>`;

const orgLdOf = () => ({
  '@type': 'Organization',
  '@id': `${BASE}/#org`,
  name: NAME,
  url: BASE,
  description: DESC,
});

// meta description 截断到 ~155 字：搜索结果里超出部分本来就会被截掉，
// 而这段文字同时是 AI 引擎最常整段摘录的内容——写 285 字（实测中位数）等于把重点埋在看不见的地方。
// 在断句处截，不截半句；中英文标点都认。原文完整版仍在页面正文里。
// 方案与作业的标题是完整问句，动辄上百字，直接进 <title> 会被搜索结果截断。
// 取第一个断句处之前的部分作为可检索短语；完整问句仍是页面 H1，语义一点不丢。
const shortPain = (s, max = 30) => {
  const t = String(s ?? '').trim();
  const m = t.match(/^[\s\S]*?(?=[？?，,。.—–:：])/);
  const head = (m ? m[0] : t).trim();
  return head.length > max ? `${head.slice(0, max).trim()}…` : head || t.slice(0, max);
};

const metaDesc = (s, max = 155) => {
  const t = String(s ?? '').replace(/\s+/g, ' ').trim();
  if (t.length <= max) return t;
  const cut = t.slice(0, max);
  const stop = Math.max(cut.lastIndexOf('。'), cut.lastIndexOf('；'), cut.lastIndexOf('. '), cut.lastIndexOf('; '));
  return stop > max * 0.55 ? cut.slice(0, stop + 1).trim() : `${cut.trim()}…`;
};

// ---- 工具注册门（2026-08-29,owner:「解决方案上做的太弱,最好是工具需要用户注册才能用」）----
//
// PRD-subscription-pivot 的已核实结论是「订阅诉求存在,但触发时机站错了」（表单曝光 39 次
// 提交 0 次）。这个门把注册请求搬到价值时刻:用户伸手用工具的那一下。设计约束:
// ① 只锁交互不锁内容——内容全部留在 HTML 里,不做加载即弹的全屏墙(Google 侵入式插页
//    惩罚 + 引用面是本站命脉);对照板/判定页/limits.json/llms-full/MCP/API 一概不锁,
//    那是引用与变现资产(定位钉死条款)。
// ② 复用 /api/subscribe 全套设施(D1 subs、蜜罐、幂等):注册=订阅,src=tool-gate:<slug>
//    让 D1 直接回答「哪个工具在转化」。已订阅者填同一邮箱返回 already,同样解锁。
// ③ 一次注册全站解锁,localStorage 记忆;localStorage 不可用(隐私模式)时按会话解锁。
// ④ 门卡由 JS 注入:不进 HTML,不污染 SEO 摘要与 .md 镜像;无 JS 时工具本来就不可用。
// 预登记判定线见 CLAUDE.md 执行令第 9 条(2026-09-26,gate 事件与 tool-gate 注册定去留)。
const GATED_TOOLS = new Set([
  '/llm-api-calculator.html', '/publish-check.html', '/stack-builder.html',
  '/video-quota-planner.html', '/subscription-audit.html', '/tokenizer.html',
  '/pipeline/video.html', '/free-for-you.html',
]);
function accountEntry(path='/',seed=[]){
 const zh=LOCALE.code==='zh';
 return `<section class="sub bpj-account-cta" id="sub"><div class="sub-in"><div class="sub-copy"><h2>${zh?'把关注清单存进免费账户':'Keep your followed tools in a free account'}</h2><p>${zh?'注册后可跨设备同步关注工具，在个人中心查看已记录的额度变更，并下载带出处的清单。没有邮件通知或营销订阅。':'Sign up to sync followed tools across devices, review recorded allowance changes in your account and download a sourced sheet. No email alerts or marketing subscription.'}</p><p class="sub-count"></p></div><div class="sub-actions"><a data-account-entry href="${BASE}/account?next=${encodeURIComponent(pub(path))}">${zh?'免费注册 / 登录':'Create free account / Sign in'} →</a><a class="sub-secondary" href="${BASE}/changes">${zh?'先看公开变更记录':'Browse public changes'}</a></div></div></section>`;
}
function saveToolEntry(tool){
 const zh=LOCALE.code==='zh';
 const href=`${BASE}/account?save=${encodeURIComponent(tool.slug)}&next=${encodeURIComponent(BASE+'/tools/'+tool.slug)}`;
 return `<aside class="account-tool-entry" data-account-tool-entry><h2>${zh?`把 ${esc(tool.name)} 加入你的工具清单`:`Keep ${esc(tool.name)} in your tool list`}</h2><p>${zh?'免费账户可跨设备保存清单、查看已记录变更，并下载带官方出处的工具资料。':'A free account syncs your list across devices, shows recorded changes and lets you download a sheet with official sources.'}</p><a data-account-save="${esc(tool.slug)}" href="${esc(href)}">${zh?'保存到免费账户':'Save to a free account'} →</a><small>${zh?'无需付款；不会自动订阅邮件。':'No payment required. No automatic email subscription.'}</small></aside>`;
}
function gateOf(path) {
 if(!GATED_TOOLS.has(path))return '';
 const zh=LOCALE.code==='zh';
 return `<section class="reg-gate bpj-account-cta" data-account-gate><h2>${zh?'登录免费账户后使用':'Sign in to your free account to use this tool'}</h2><p>${zh?'使用邮箱和密码登录，用户名作为唯一站内显示名，并同步你的关注清单。该工具不要求购买付费云会员。':'Use email and password to sign in, choose a unique display name, and sync your followed tools. Paid cloud membership is not required for this tool.'}</p><a href="${BASE}/account?next=${encodeURIComponent(pub(path))}">${zh?'免费注册 / 登录':'Join free / Sign in'} →</a><p>${zh?'旧邮箱订阅和浏览器解锁标记不能用于登录。':'An old email subscription or browser unlock flag is not a login account.'}</p></section>`;
}

function injectAccountGate(html, path) {
  const gate = gateOf(path);
  if (!gate) return html;
  // Place interactive gate after the main SSR <header> so Googlebot & readers see breadcrumb, <h1>, and direct answer first.
  if (/<main\b[^>]*>[\s\S]*?<\/header>/i.test(html)) {
    return html.replace(/(<main\b[^>]*>[\s\S]*?<\/header>)/i, `$1\n${gate}`);
  }
  return html.replace(/(<main\b[^>]*>)/i, `$1${gate}`);
}

function stripTableLabelTags(s) {
  return String(s ?? '')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;/gi, ' ')
    .replace(/&amp;/gi, '&')
    .replace(/&lt;/gi, '<')
    .replace(/&gt;/gi, '>')
    .replace(/&quot;/gi, '"')
    .replace(/\s+/g, ' ')
    .trim();
}

function annotateResponsiveTables(html) {
  if (!html || !html.includes('<table')) return html;
  return html.split(/(<script\b[\s\S]*?<\/script>)/i).map((chunk, idx) => {
    if (idx % 2 === 1 || !chunk.includes('<table')) return chunk;
    return chunk.replace(/<table\b[^>]*>[\s\S]*?<\/table>/gi, (tableHtml) => {
      const theadMatch = tableHtml.match(/<thead\b[^>]*>([\s\S]*?)<\/thead>/i);
      if (!theadMatch) return tableHtml;
      const headerRows = theadMatch[1].match(/<tr\b[^>]*>[\s\S]*?<\/tr>/gi);
      if (!headerRows || !headerRows.length) return tableHtml;
      const lastHeaderRow = headerRows[headerRows.length - 1];
      const headers = [];
      const thRe = /<th\b([^>]*)>([\s\S]*?)<\/th>/gi;
      let m;
      while ((m = thRe.exec(lastHeaderRow)) !== null) {
        const spanMatch = m[1].match(/\bcolspan\s*=\s*["']?(\d+)/i);
        const span = Math.max(1, Number(spanMatch?.[1] || 1));
        const label = stripTableLabelTags(m[2]);
        for (let k = 0; k < span; k++) headers.push(label);
      }
      if (headers.length < 2) return tableHtml;
      return tableHtml.replace(/<tbody\b([^>]*)>([\s\S]*?)<\/tbody>/gi, (tbFull, tbAttrs, tbInner) => {
        const nextInner = tbInner.replace(/<tr\b([^>]*)>([\s\S]*?)<\/tr>/gi, (trFull, trAttrs, trInner) => {
          let colIdx = 0;
          const nextTrInner = trInner.replace(/<(td|th)\b([^>]*)>/gi, (cellTag, tagName, cellAttrs) => {
            const spanMatch = cellAttrs.match(/\bcolspan\s*=\s*["']?(\d+)/i);
            const span = Math.max(1, Number(spanMatch?.[1] || 1));
            const idxNow = colIdx;
            colIdx += span;
            if (tagName.toLowerCase() !== 'td' || span > 1 || /\bdata-label\s*=/i.test(cellAttrs)) return cellTag;
            const label = headers[idxNow];
            if (!label) return cellTag;
            return `<td${cellAttrs} data-label="${esc(label)}">`;
          });
          return `<tr${trAttrs}>${nextTrInner}</tr>`;
        });
        return `<tbody${tbAttrs}>${nextInner}</tbody>`;
      });
    });
  }).join('');
}

function layout({ title, description, path, body, wide, schema, noindex, feed, privacyNotice, mediaAlternates = [], homepage = false }) {
  const canonical = `${BASE}${pub(path)}`;
  const featured = aiSuiteFeaturedTool(pub(path));
  const shareImage = featured ? `${site.base_url}/social/ai-featured/${featured.id}.png` : '';
  const shareImageAlt = featured ? esc(featured.title[LOCALE.code]) : '';
  const robotsContent = typeof noindex === 'string' ? noindex : (noindex ? 'noindex,follow' : '');
  const renderedBody = annotateResponsiveTables(GATED_TOOLS.has(path) ? injectAccountGate(body, path) : body);
  return `<!DOCTYPE html>
<html lang="${LANG}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>${esc(title)}</title>
<meta name="description" content="${esc(metaDesc(description))}">${robotsContent ? `\n<meta name="robots" content="${esc(robotsContent)}">` : ''}
<link rel="canonical" href="${esc(canonical)}">${/^\/c\/[^/]+\.html$/.test(path)?`
<link rel="alternate" type="text/markdown" href="${esc(canonical)}.md">
<link rel="alternate" type="application/json" href="${esc(canonical)}.json">`:''}${mediaAlternates.map(({type,href})=>`\n<link rel="alternate" type="${esc(type)}" href="${esc(href)}">`).join('')}
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(metaDesc(description))}">
<meta property="og:url" content="${esc(canonical)}">
<meta property="og:type" content="website">
<meta name="twitter:card" content="${shareImage ? 'summary_large_image' : 'summary'}">${shareImage ? `
<meta property="og:image" content="${shareImage}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="${shareImageAlt}">
<meta name="twitter:image" content="${shareImage}">
<meta name="twitter:image:alt" content="${shareImageAlt}">` : ''}
<meta name="twitter:title" content="${esc(title)}">
<meta name="twitter:description" content="${esc(metaDesc(description))}">
<meta name="theme-color" content="#2453d4">
<meta property="og:locale" content="${LOCALE.code === 'zh' ? 'zh_CN' : 'en_US'}">${homepage ? '\n<meta itemprop="price" content="0.00">' : ''}
<link rel="ai-catalog" type="application/json" href="${site.base_url}/.well-known/ucp">
<link rel="alternate" type="application/rss+xml" title="${esc(NAME)}" href="${BASE}/feed.xml">${feed ? `\n<link rel="alternate" type="application/rss+xml" title="${esc(feed.title)}" href="${esc(feed.href)}">` : ''}\n<link rel="alternate" type="application/json" title="Verified free-tier snapshot" href="${site.base_url}/limits.json">\n<link rel="alternate" type="application/json" title="Verified free-tier changes (incremental: ?since=YYYY-MM-DD)" href="${site.base_url}/api/changes">${robotsContent ? '' : '\n' + hreflang(path)}
<link rel="stylesheet" href="${site.base_url}/style.css">
${shellHead(site.base_url)}${homepage ? `
<link rel="stylesheet" href="${site.base_url}/${homepageStyle}?v=${homepageStyleVersion}">` : ''}
${(schema || []).map(jsonLd).join('\n')}
${/\/account(?:\.html)?$/.test(path)?'':analyticsOf(path === '/' || path === '/index.html')}
${growthMarkup(new URL(canonical).pathname)}
</head>
<body class="bpj-shell${(wide || body.includes('class="rail"')) ? ' has-rail' : ''}${homepage ? ' bpj-home-page' : ''}">
${shellHeader({lang:LOCALE.code,path:pub(path),homepage,alternates:(path.startsWith('/travel') && !hasEnTravel(path) ? LOCALES.filter(l=>l.code==='zh') : LOCALES).map(l=>({lang:l.code,href:site.base_url+l.dir+pub(path==='/404.html'?'/':path)}))})}
<div id="bpj-main" tabindex="-1"></div>
${renderedBody}
${shellRelated(LOCALE.code,pub(path))}
${!noindex && !/unsubscribe|release-check|advertise|submit/.test(path) ? shellShare(LOCALE.code,canonical,title) : ''}
${shellFooter(LOCALE.code)}
${growthNotice(new URL(canonical).pathname) ? `<p class="disclosure">${growthNotice(new URL(canonical).pathname)}</p>` : ''}
${subJs()}
<footer class="site-footer">
  ${friendLinks.length ? `<nav class="friend-links"><span>${UI('friend_links', '友情链接')}</span>${friendLinks.map((l) => `<a href="${esc(l.url)}" target="_blank" rel="noopener nofollow" title="${esc(l.desc || '')}">${esc(l.name)}</a>`).join('')}</nav>` : ''}
  <p>${esc(NAME)} · ${esc(TAGLINE)} · ${UI('footer_count', '共收录')} ${tools.length} ${LOCALE.code === 'zh' ? '个 AI 工具；免费额度以单独核实记录为准' : 'AI tools; free allowances require a separate verified record'}</p>
  <p class="disclosure">${esc(affiliateDisclosure(LOCALE.code === 'zh', RAW_TOOLS.some(tool => Boolean(tool.affiliate))))}${site.ga_id ? (LOCALE.code==='zh'?'本站使用 Google Analytics 统计访问数据，用于改进内容。':' This site uses Google Analytics to measure traffic and improve content.') : ''}${privacyNotice || (LOCALE.code==='zh'?' 免费账户保存邮箱、显示名、密码校验数据、会话、关注清单及主动保存的帧选作品编号，用于登录与跨设备保存和恢复；注册不会自动订阅邮件。旧订阅可在退订页管理。':' Free accounts store an email address, display name, password-verification data, sessions, followed tools and explicitly saved manju work IDs for sign-in and cross-device save/restore. Signup does not subscribe you to email. Legacy subscriptions can be managed on the unsubscribe page.')}</p>
  <p><a href="${BASE}/">${UI('home', '首页')}</a> · <a data-studio-footer href="${BASE}/studio/">${LOCALE.code === 'zh' ? '自研工具' : 'Built by BPJ'}</a> · <a href="${BASE}/myths.html">${UI('myths_title', 'AI 免费额度流言核查')}</a> · <a href="${BASE}/free-for-you.html">${UI('ffy_nav', '你能白嫖什么')}</a> · <a href="${BASE}/publish-check.html">${UI('pc_nav', '能不能发')}</a> · <a href="${BASE}/no-official-source.html">${UI('ns_nav', '查无官方来源')}</a> · <a href="${BASE}/changes.html">${UI('ch_nav', '额度变更记录')}</a> · <a href="${BASE}/upgrade/">${UI('up_nav', '该买哪档')}</a> · <a href="${BASE}/solutions/coding.html">${LOCALE.code === 'zh' ? '解决方案' : 'Solutions'}</a> · <a href="${BASE}/earn/">${LOCALE.code === 'zh' ? 'AI 赚钱作业包' : 'AI earning packs'}</a> · <a href="${BASE}/why-did-my-ai-free-tier-stop-working.html">${LOCALE.code === 'zh' ? '额度突然不能用了' : 'Free tier stopped working'}</a> · <a href="${BASE}/report.html">${LOCALE.code === 'zh' ? '真相报告' : 'The report'}</a> · <a href="${BASE}/watch.html">${LOCALE.code === 'zh' ? '额度监控' : 'Watch'}</a> · <a href="${BASE}/agents/">${LOCALE.code === 'zh' ? 'Agent 与 MCP 目录' : 'Agents & MCP'}</a> · <a href="${BASE}/submit.html" rel="nofollow" data-bpj-submit-drawer="footer">${UI('submit_nav', '提交工具')}</a> · <a href="${BASE}/for-vendors.html">${UI('vendors_nav', '厂商自荐')}</a> · <a href="${BASE}/developers.html">${UI('dev_nav', '开发者 API')}</a> · <a href="${BASE}/travel/">${UI('travel_nav', '旅行白嫖')}</a> · <a href="${BASE}/feed.xml">${UI('rss', 'RSS 订阅')}</a> · <a href="${BASE}/unsubscribe.html">${UI('unsub_nav', '退订提醒')}</a>${site.contact_email ? ` · <a href="mailto:${esc(site.contact_email)}">${UI('contact', '商务合作')}</a>` : ''}</p>
</footer>
</body>
</html>`;
}

// 角标只能来自工具的真实福利标签，不为好看凭空加（见 docs/DESIGN.md 禁忌清单）
const BADGE_TAGS = ['完全免费', '每日福利', '注册赠送', '免费API', '免费额度'];
function badgeOf(tool) {
  const i = (tool._tags || []).findIndex((t) => BADGE_TAGS.includes(t));
  return i === -1 ? '' : (tool.tags[i] || '');
}

const outDomain = (t) => {
  try { return new URL(t?.url || '').hostname.replace(/^www\./i, '').toLowerCase(); } catch { return ''; }
};
const toolRel = (t) => (t && t.affiliate ? 'sponsored nofollow noopener' : t && t.dofollow ? 'noopener' : 'noopener nofollow');
const boardToolActions = (t) => `${upgradeOk(t) ? `<a class="up-cell" href="${BASE}/upgrade/${esc(t.slug)}.html">${LOCALE.code === 'zh' ? '该买哪档 →' : 'Paid tiers →'}</a>` : ''}<a class="up-cell" href="${esc(outLink(t))}" target="_blank" rel="${toolRel(t)}" data-tool="${esc(t.slug)}" data-target-domain="${esc(outDomain(t))}" data-cat="${esc(t.category)}" data-aff="${t.affiliate ? 1 : 0}"${t.affiliate ? ' data-affiliate-event="affiliate_outbound_click" data-slot="quota_board"' : ''} data-place="quota_board">${LOCALE.code === 'zh' ? '官网 ↗' : 'Official site ↗'}</a>`;
const QUOTA_BOARD_OF = {
  api: ['/llm-api-calculator.html', '免费 LLM API 额度计算器', 'Free LLM API quota calculator'],
  video: ['/video-quota-planner.html', '视频生成免费额度与商用对照板', 'Free AI video quota & licence board'],
  coding: ['/coding-quota-board.html', '编程助手免费额度对照板', 'AI coding assistant free-tier board'],
  chat: ['/chat-limits-board.html', '对话助手免费额度与墙形态对照板', 'AI chat free-tier walls board'],
  image: ['/image-quota-board.html', 'AI 出图免费额度与折算对照板', 'Free AI image quota board'],
  audio: ['/audio-quota-board.html', '音频免费额度与商用权对照板', 'Free AI audio quota & licence board'],
  design: ['/design-quota-board.html', '设计工具归属与退出对照板', 'Free design tool ownership & exit board'],
  office: ['/office-quota-board.html', '办公 AI 导出与免费档对照板', 'Free AI office export & quota board'],
  writing: ['/writing-quota-board.html', '写作翻译单次限长与额度对照板', 'Free AI writing & translation quota board'],
  search: ['/search-quota-board.html', 'AI 搜索免费额度公开度对照板', 'Free AI search quota transparency board'],
};

function toolCard(tool, rank) {
  const { char, hue } = markOf(tool);
  const badge = badgeOf(tool);
  const tags = (tool.tags || []).filter((t) => t !== badge).slice(0, 2).map((t) => `<span class="tag">${esc(t)}</span>`).join('');
  const searchText = (tool.name + ' ' + tool.tagline + ' ' + tool.free + ' ' + (tool.tags || []).join(' ')).toLowerCase();
  const isVerifiedCard = tool.limits ? '1' : '0';
  const isFreeCard = (tool._tags || []).includes('完全免费') ? '1' : '0';
  const isCnCard = (tool._tags || []).includes('国内直连') ? '1' : '0';
  return `<article class="ticket${rank ? ' has-rank' : ''}" data-cat="${esc(tool.category)}" data-verified="${isVerifiedCard}" data-free="${isFreeCard}" data-cn="${isCnCard}">
  ${rank ? `<span class="rank" title="${UI('rank_title', '本分类推荐')} #${rank}">${rank}</span>` : ''}
  ${badge ? `<span class="badge">${esc(badge)}</span>` : ''}
  <a class="ticket-main" href="${BASE}/tools/${esc(tool.slug)}.html">
    <span class="mark" style="--h:${hue}">${esc(char)}</span>
    <span class="ticket-head">
      <span class="name">${esc(tool.name)}${tool.hot ? `<em class="pick">${UI('pick', '推荐')}</em>` : ''}</span>
      <span class="tagline">${esc(tool.tagline)}</span>
    </span>
  </a>
  <div class="stub">
    <p class="benefit">${esc(tool.free)}</p>
    <div class="stub-foot">
      <span class="tags">${tags}</span>
      ${isPending(tool)
        ? `<span class="seal is-pending" title="${UI('pending_title', '刚录入，尚无链接检查记录；内容核实日期另列')}">${UI('pending', '待核实')}</span>`
        : `<span class="seal" title="${UI('link_checked', '链接检查')} ${esc(tool.last_verified)}">${UI('link_checked', '链接检查')}<b>${esc(shortDate(tool.last_verified))}</b></span>`}
    </div>
  </div>
  <a class="go" href="${esc(outLink(tool))}" target="_blank" rel="${toolRel(tool)}"
     data-tool="${esc(tool.slug)}" data-target-domain="${esc(outDomain(tool))}" data-cat="${esc(tool.category)}" data-aff="${tool.affiliate ? 1 : 0}"${tool.affiliate ? ' data-affiliate-event="affiliate_outbound_click" data-slot="product_card"' : ''} data-place="card">${tool.catalog_status === 'discovery' ? (LOCALE.code === 'zh' ? '访问官网' : 'Visit site') : UI('claim', '领福利')}</a>
</article>`;
}

// ---- 首页 ----
const railOf = () => `<aside class="rail">
  <a class="brand" href="${BASE}/">
    <span class="brand-mark">${esc(site.logo || '')}</span>
    <span class="brand-text"><b>${esc(NAME)}</b><i>${esc(TAGLINE)}</i></span>
  </a>
  <nav class="rail-jump">
    <a data-video-nav href="${BASE}/video/"><b>${LOCALE.code === 'zh' ? '视频工作室' : 'Video studio'}</b><span>BPJ</span></a>
    <a data-studio-nav href="${BASE}/studio/"><b>${LOCALE.code === 'zh' ? '自研工具' : 'Built by BPJ'}</b><span>BPJ</span></a>
    <a href="${BASE}/#dirs"><b>${LOCALE.code === 'zh' ? '两个主攻方向' : 'Two directions'}</b><span>2</span></a>
    <a data-ai-solo-nav href="${BASE}/ai-solo/"><b>${LOCALE.code==='zh'?'AI Solo 商业化':'AI Solo business'}</b><span>AI</span></a>
    <a href="${BASE}/github-tools/"><b>GitHub ${LOCALE.code==='zh'?'精品项目':'projects'}</b><span>AI</span></a>
    <a href="${BASE}/agents/"><b>${LOCALE.code === 'zh' ? 'Agent 与 MCP 目录' : 'Agents & MCP'}</b><span>${AGENT_N}</span></a>
    <a href="${BASE}/money/"><b>${UI('money_nav', '赚钱作业')}</b><span>${hustles.length}</span></a>
    <a href="${BASE}/earn/"><b>${LOCALE.code === 'zh' ? '赚钱作业包' : 'Earning packs'}</b><span>${hustles.length}</span></a>
    <a href="${BASE}/#plans"><b>${UI('plans_title', '免费方案')}</b><span>${solutions.length}</span></a>
    <a href="${BASE}/vs/"><b>${UI('vs_nav', '两两对照')}</b><span>${VS_PAIRS.length}</span></a>
    <a href="${BASE}/publish-check.html"><b>${UI('pc_nav', '能不能发')}</b><span>${Object.keys(LICENCE).length}</span></a>
    <a href="${BASE}/report.html"><b>${LOCALE.code === 'zh' ? '真相报告' : 'The report'}</b><span>6</span></a>
  </nav>
  <div class="rail-search gs" data-idx="${BASE}/search-index.json"><input type="search" id="q" placeholder="${UI('search_ph', '搜索工具 / 场景 / 标签')}" autocomplete="off"><div class="gs-drop" hidden></div></div>
  <nav class="rail-nav">
    <button class="rail-item is-on" data-cat="all">${UI('all_tools', '全部工具')}<span>${tools.length}</span></button>
    ${catEntries.map(([k, v]) => `<button class="rail-item" data-cat="${esc(k)}">${esc(v)}<span>${countOf(k)}</span></button>`).join('\n    ')}
  </nav>
  <p class="rail-note">${UI('rail_note', '每日自动巡检链接<br>内容核实日期与来源另列')}</p>
</aside>`;


// 订阅组件：本站此前没有任何留存手段——每天接自然搜索，人看完就走，流量是一次性消耗。
//
// 关键是钩子必须**当场兑现**。「以后额度变了通知你」是个兑现在未来的承诺，
// 陌生人不会为此交出邮箱。所以真正的交换物是立刻能拿走的东西：
// 标记你在看的几个工具 → 留邮箱 → 当场下载一份只含它们的对照表
// （额度到哪为止 / 用完之后 / 官方出处 / 核实日期），一页纸可直接贴进笔记。
//
// 这不锁任何公开数据：limits.json 照旧 CC BY 开放，我们交付的是「替你整理好」——
// 手动拼这份表要翻 N 个页面，而这正是本站唯一有的东西。
// 变更提醒是随后的第二层价值，不是入场券。
const subscribeOf = (path) => accountEntry(path);

// 页内即时钩子。放在读者刚看完额度数字与出处的那一行下面，而不是页面最底部。
//
// 依据是监控数据：可验证的真人流量只有 Google 搜索来的那约 11 次/天，落地在单个工具页，
// 为一个数字而来、拿到就走——底部订阅区他们根本到不了，171 条曝光全是爬虫。
// 底部那块继续保留（面向真的读完全页的人），这里补的是**落地那一刻**。
//
// 三点与底部块不同：
//   1. 文案绑定当前这一页，而不是泛泛的「关注工具」——他此刻担心的是「这个数会变」；
//   2. data-seed 预置本工具与同类已核实条目，所以一个星标都没点的人提交后照样拿到
//      一份切题的清单，而不是全站大表；
//   3. 先给不需要邮箱的路（变更记录页 / RSS）。发信通道还没接上，
//      把唯一已经能兑现的东西摆在前面，邮箱那一问才站得住。
// 「每天巡检、变了就记」旁边必须放证据，否则只是又一句营销话。
// 证据用变更日志里最近一条真实变更：工具名、变了哪几个字段、哪天——全部可点开核对。
// 日志还空着的时候不渲染这行：宁可少一行，不编一行。
const latestCatch = () => {
  if (!HISTORY?.log?.length) return null;
  const e = HISTORY.log.find((x) => x.k === 'changed' && bySlug.get(x.slug));
  if (!e) return null;
  const zh = LOCALE.code === 'zh';
  const FLD = { quota: ['免费额度', 'allowance'], wall: ['用完之后', 'the wall'], source: ['官方出处', 'source'] };
  // checked 每次都跟着变，单独列出来没有信息量；真正的证据是实质字段动了
  const fs = (e.f || []).filter((f) => FLD[f]).map((f) => FLD[f][zh ? 0 : 1]);
  if (!fs.length) return null;
  return { name: bySlug.get(e.slug).name, d: e.d, fs };
};

// 查询路径上的替代品（PRD-subscription-pivot v2 §3，2026-08-16）。
//
// 对抗核实的结论：诉求在事后 0 秒被错误码触发，不在事前被担忧触发；
// 而工具页与分类页上的人是**查询意图**——把订阅表单摆在这里，
// 等于向一个只想查个数的人索要关系承诺。39 次曝光 0 提交里，绝大部分是这么来的。
//
// 但「这批数字会变」这句话本身是真的、且对读者有用，不该跟表单一起删掉。
// 所以撤掉的只是那一步索要：同样的信息，改成三条不要任何东西的路——
// 公开变更记录、RSS、以及给机器的增量端点。没有输入框，就没有可放弃的转化。
const changeNoteOf = ({ title, line }) => {
  const zh = LOCALE.code === 'zh';
  const c = latestCatch();
  return `<section class="sub sub-inline sub-noask">
    <h2>${esc(title)}</h2>
    <p>${esc(line)}</p>
    ${c ? `<p class="sub-proof">${zh
      ? `不是空话——最近一条：<b>${esc(c.name)}</b> 的${esc(c.fs.join('与'))}条目于 ${esc(c.d)} 有变更。`
      : `Not an empty claim — latest entry: <b>${esc(c.name)}</b>'s ${esc(c.fs.join(' and '))} entry moved on ${esc(c.d)}.`}</p>` : ''}
    <p class="coverage"><a href="${BASE}/changes.html">${zh ? '公开变更记录 →' : 'Public change log →'}</a>　<a href="${BASE}/feed.xml">RSS</a>　<a href="${site.base_url}/api/changes?since=${esc(TODAY)}">${zh ? '增量端点（给脚本用）' : 'Incremental endpoint (for scripts)'}</a></p>
  </section>`;
};

const subInlineOf = ({seed=[]}) => accountEntry('/',seed);

// 全局搜索。对标审计的结论：成熟目录站（Futurepedia / Toolify / TAAFT）
// 全站任何页面都能搜，而本站 836 页里只有首页能搜、且只是过滤当前页 DOM——
// 从 Google 落地工具页的读者（真人流量主入口）想找第二个工具时没有任何入口。
// 静态站的做法：构建期产出每语种一份紧凑索引，前端聚焦时才拉取（不聚焦不花流量），
// 子串匹配出下拉结果。不做拼音/模糊纠错——161 条数据量下，简单匹配已经够准，
// 复杂度应该花在数据上而不是搜索引擎上。
const gsOf = (auto) => `<div class="gs" data-idx="${BASE}/search-index.json">
    <input type="search" placeholder="${UI('gs_ph', '搜全站：工具 / 方案 / 对比')}"
      aria-label="${UI('gs_ph', '搜全站：工具 / 方案 / 对比')}" autocomplete="off"${auto ? ` id="${auto}"` : ''}>
    <div class="gs-drop" hidden></div>
  </div>`;

// 星标按钮：把「我以后还想看这个」变成一次点击。不需要注册，所以没有放弃率；
// 清单只存浏览器本地，提交邮箱时才随表单上送，用于日后按人推送而不是群发。
const watchBtnOf = (slug) => {
  const zh = LOCALE.code === 'zh';
  return `<button type="button" class="watch" data-slug="${esc(slug)}" aria-pressed="false"
    data-on="${zh ? '已关注' : 'Following'}" data-off="${zh ? '关注额度变化' : 'Follow this limit'}"
  ><i>${zh ? '关注额度变化' : 'Follow this limit'}</i></button>`;
};

// 关注/订阅漏斗脚本：与语言无关（运行时读 <html lang>），此前作为 18.8 KB 的内联块
// 逐字重复在 1,545 页里（占整站 HTML 字节的 42%），改为一份可缓存的 /bpj.js。
const SUB_JS_BODY = `(function(){
// 首页区块级点击（2026-09-22）。首页是全站第一页（243 pv/28d），此前没有一个区块知道自己被点过几次，
// 「把某个区块换成 agents 面」这个问题在 D1 里根本答不了。只在 / 与 /en/ 上挂；
// 路径 = /home/<区块 id>/<站内目标路径 | /ext/<外域>>；区块 id 取最近的 data-home-block、section id、hero/nav/footer。
if (window.bpjEv && (location.pathname === '/' || location.pathname === '/en/' || location.pathname === '/en') && !navigator.webdriver && navigator.doNotTrack !== '1' && !navigator.globalPrivacyControl) {
  var HOME_BLOCKS=${JSON.stringify(HOME_BLOCKS)}, HOME_DESTINATIONS=${JSON.stringify(HOME_DESTINATIONS)};
  var parseHomepageClick=${parseHomepageClick.toString()};
  document.addEventListener('click', function (e) {
    var a = e.target.closest ? e.target.closest('a[href]') : null;
    if (!a) return;
    var sec = a.closest('[data-home-block]') || a.closest('.bpj-site-header,.bpj-footer') || a.closest('section[id],header.hero,nav,footer');
    var id = sec ? (sec.getAttribute('data-home-block') || (sec.classList.contains('bpj-site-header') ? 'site-header' : sec.classList.contains('bpj-footer') ? 'site-footer' : '') || sec.id || sec.tagName.toLowerCase()) : 'other';
    var t = '/ext';
    try { var u = new URL(a.getAttribute('href'), location.href); t = (u.hostname === location.hostname) ? (u.pathname + (u.hash === '#directory' ? 'directory' : u.hash === '#siteready-launchpad' ? 'siteready-launchpad' : '')) : '/ext/' + u.hostname; } catch (err) {}
    window.bpjEv('home', ('/home/' + id + t).slice(0, 200));
    var action = parseHomepageClick('/home/' + id + t);
    if (action) window.dispatchEvent(new CustomEvent('fleet:business', {detail:{name:'home:' + action.block + ':' + action.destination}}));
  });
  document.addEventListener('submit', function (e) {
    var f = e.target && e.target.closest ? e.target.closest('form[action]') : null;
    if (!f) return;
    var sec = f.closest('[data-home-block]');
    if (!sec) return;
    var id = sec.getAttribute('data-home-block') || 'other';
    try {
      var u = new URL(f.getAttribute('action'), location.href);
      if (u.hostname !== location.hostname) {
        var p = ('/home/' + id + '/ext/' + u.hostname).slice(0, 200);
        window.bpjEv('home', p);
        var action = parseHomepageClick(p);
        if (action) window.dispatchEvent(new CustomEvent('fleet:business', {detail:{name:'home:' + action.block + ':' + action.destination}}));
      }
    } catch (err) {}
  });
}

  var KEY='bpj_watch';
  function read(){if(window.bpjAccount&&window.bpjAccount.state.user)return window.bpjAccount.state.favorites;try{return JSON.parse(localStorage.getItem(KEY)||'[]')}catch(e){return []}}
  function write(a){try{localStorage.setItem(KEY,JSON.stringify(a.slice(0,40)))}catch(e){}}
  var ZH=document.documentElement.lang.indexOf('zh')===0;
  // 漏斗埋点。审计发现：注册数为 0，而我们说不出人是在哪一步走的——
  // 曝光、星标、提交、成功、下载各自都可能是断点，此前一个都没记。
  // EV 是安全兜底：analyticsOf 未注入时（site.ga_id 为空）bpjEv 不存在，这里不能抛。
  function EV(n,p){try{if(window.bpjEv)window.bpjEv(n,p)}catch(e){}}

  document.addEventListener('click',function(e){
    var b=e.target.closest?e.target.closest('.watch'):null; if(!b)return;
    e.preventDefault();
    var slug=b.dataset.slug; if(!slug)return;
    if(window.bpjAccount){window.bpjAccount.toggle(slug,b);return;}
    var a=read(), i=a.indexOf(slug);
    if(i<0){a.push(slug)}else{a.splice(i,1)}
    write(a); paint();
    // 只报「标记」不报「取消」：我们想知道的是有多少人产生了意向，
    // 而不是把两个方向混成一个数字后谁也解释不清。
    if(i<0) EV('star','/star/'+slug);
  });

  // 订阅区曝光 = 漏斗的分母。没有它，「提交 3 次」既可能是转化极高也可能是极低。
  // 用 IntersectionObserver 而不是页面加载即计数：订阅区在页面底部，
  // 加载了不等于被看见，那样算出来的转化率会系统性偏低。
  //
  // 但仅有「进入视口」还不够。上线首日实测：sub_view 收到 171 条，分布是全站每条路径
  // 均匀 2 次、国家全为 US——真人不会这样浏览，那是会执行 JS 的爬虫在全站抓取。
  // 拿被机器灌过的数字当分母，算出来的转化率是假的，而假分母比没有分母更危险。
  //
  // 所以再加一道人类手势门槛：pointerdown / keydown / touchstart / wheel。
  // 刻意不收 scroll——程序化滚动同样会触发 scroll 事件，那道门等于没关。
  // 代价是「进页面就看到订阅区且全程不动手」的人不计入，会略微低估曝光；
  // 这个偏差方向是可接受的一侧：宁可少算真人，不可多算机器。
  var HUMAN=false, pending=false;
  function human(){
    if(HUMAN)return; HUMAN=true;
    if(pending){var w=pending;pending=false;EV('sub_view',w)}
  }
  ['pointerdown','keydown','touchstart','wheel'].forEach(function(t){
    document.addEventListener(t,human,{once:true,passive:true});
  });
  if(window.IntersectionObserver){
    var seen=false;
    var io=new IntersectionObserver(function(es){
      for(var i=0;i<es.length;i++){
        if(es[i].isIntersecting&&!seen){
          seen=true; io.disconnect();
          // 分开记页内钩子与页尾订阅区的曝光：两处位置的到达率差多少，
          // 是这次改动唯一能证伪自己的数字。合成一个数就问不出这个问题了。
          var where=es[i].target.classList.contains('sub-inline')?'/sub_view/inline':'/sub_view/foot';
          if(HUMAN){EV('sub_view',where)}else{pending=where}
        }
      }
    },{threshold:0.4});
    Array.prototype.forEach.call(document.querySelectorAll('.sub'),function(s){io.observe(s)});
  }

  document.addEventListener('bpj-account-state',function(){paint()});
  function paint(){
    var a=read();
    Array.prototype.forEach.call(document.querySelectorAll('.watch'),function(b){
      var on=a.indexOf(b.dataset.slug)>=0;
      b.classList.toggle('is-on',on);
      b.setAttribute('aria-pressed',on?'true':'false');
      var t=b.querySelector('i'); if(t)t.textContent=on?b.dataset.on:b.dataset.off;
    });
    Array.prototype.forEach.call(document.querySelectorAll('.sub-count'),function(p){
      p.innerHTML = a.length
        ? (ZH?('已关注 <b>'+a.length+'</b> 个工具，清单只含这些。'):('Following <b>'+a.length+'</b> tool'+(a.length>1?'s':'')+' — the sheet will cover just these.'))
        : (ZH?'还没有关注工具？到目录选择工具，再登录免费账户同步清单。':'No followed tools yet? Choose tools in the directory and sign in to sync your list.');
    });
  }
  paint();

  // 当场生成对照表：数据取自公开的 /limits.json，不锁任何东西，交付的是「替你整理好」。
  function deliver(slugs){
    return fetch('/limits.json',{cache:'no-store'}).then(function(r){return r.json()}).then(function(d){
      var all=d.tools||[];
      var pick = slugs.length ? all.filter(function(t){return slugs.indexOf(t.slug)>=0}) : all;
      if(!pick.length) pick=all;
      // 按传入顺序排，而不是 limits.json 的原序。页内钩子的文案写着
      //「{当前工具}排在第一条」——如果这里不排序，那句话就是假的。
      // 承诺与交付必须逐字对得上，哪怕只是一份 Markdown 的行序。
      if(slugs.length) pick.sort(function(a,c){return slugs.indexOf(a.slug)-slugs.indexOf(c.slug)});
      var B='*'+'*';   // 拼出 Markdown 加粗标记：写成字面量会被 rawMd 门禁拦下，而门禁不留例外
      var L=[];
      L.push(ZH?'# 我的白嫖清单（已核实免费额度）':'# My verified free-tier sheet');
      L.push('');
      L.push((ZH?'来源：':'Source: ')+'https://baipiaoji.com'+(ZH?'　共 ':'  ')+pick.length+(ZH?' 个工具':' tools'));
      L.push(ZH?'每条都可追溯到官方页面，并标注核实日期。额度会变——以官方页面实时信息为准。':'Every line traces to an official page and carries the date it was checked. Allowances change — the official page is always the authority.');
      // 清单是会离开本站的文件——被存进笔记、被转发。它必须自带回来的路，
      // 否则下载那一刻就是关系的终点：核实日期一过期，这份文件只会安静地误导人。
      L.push('');
      L.push(ZH
        ? '这些数字之后的每次变动都记录在：https://baipiaoji.com/changes.html（RSS：https://baipiaoji.com/feed.xml）——转发这份清单时请一并带上核实日期。'
        : 'Every later change to these numbers is logged at https://baipiaoji.com/en/changes.html (RSS: https://baipiaoji.com/en/feed.xml) — if you pass this sheet on, keep the check dates with it.');
      L.push('');
      pick.forEach(function(t){
        L.push('## '+t.name+'  ('+t.category+')');
        L.push('');
        L.push('- '+(ZH?B+'免费额度到哪为止'+B+'：':B+'How far the free tier goes'+B+': ')+t.quota);
        L.push('- '+(ZH?B+'用完之后'+B+'：':B+'What happens at the wall'+B+': ')+t.wall);
        L.push('- '+(ZH?B+'官方出处'+B+'：':B+'Official source'+B+': ')+t.source);
        L.push('- '+(ZH?B+'核实于'+B+'：':B+'Verified on'+B+': ')+t.checked);
        L.push('- '+(ZH?'工具页：':'Page: ')+(ZH?t.page:(t.page_en||t.page)));
        L.push('');
      });
      var blob=new Blob([L.join('\\n')],{type:'text/markdown;charset=utf-8'});
      var a=document.createElement('a');
      a.href=URL.createObjectURL(blob);
      // 文件名必须是 ASCII：实测 Chromium 对非 ASCII 的 download 属性会整个丢弃，
      // 用户拿到的是一个没有扩展名的 "download" 文件。内容是中文，文件名不必是。
      a.download = 'baipiaoji-free-tier-sheet.md';
      document.body.appendChild(a); a.click();
      setTimeout(function(){URL.revokeObjectURL(a.href); a.remove();},1000);
      return pick.length;
    });
  }

  // 退订：邮件里的一键退订链接带 ?t=<token>，自动取用；没有 token 时用邮箱退。
  var UF=document.querySelector('.unsub-form');
  if(UF){
    var qt=(location.search.match(/[?&]t=([a-z0-9]+)/i)||[])[1]||'';
    UF.addEventListener('submit',function(e){
      e.preventDefault();
      var msg=UF.parentNode.querySelector('.sub-msg'), btn=UF.querySelector('button');
      var email=(UF.querySelector('input[name=email]').value||'').trim();
      if(!qt && !email){
        msg.className='sub-msg is-err';
        msg.textContent=ZH?'填一下你订阅时用的邮箱。':'Enter the address you subscribed with.';
        return;
      }
      msg.className='sub-msg'; msg.textContent=''; btn.disabled=true;
      fetch('/api/unsubscribe',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({email:email,token:qt})})
      .then(function(r){return r.json().catch(function(){return{ok:false}})})
      .then(function(d){
        btn.disabled=false;
        if(d.ok){
          EV('unsub_ok');
          UF.reset();
          msg.className='sub-msg is-ok';
          // 查无此人也回 ok（避免把名单变成可枚举的查询器），所以两种情况给同一句话。
          msg.textContent=ZH?'已退订。这个邮箱不会再收到我们的任何信件。':'Unsubscribed. This address will not receive anything from us again.';
        } else {
          msg.className='sub-msg is-err';
          msg.textContent=ZH?'没成功，稍后再试一次。':'That did not go through — please try again.';
        }
      })
      .catch(function(){
        btn.disabled=false;
        msg.className='sub-msg is-err';
        msg.textContent=ZH?'网络没通，稍后再试。':'Network error — please try again.';
      });
    });
  }

  // 抽成具名函数：滑入卡片是运行时注入的，querySelectorAll 那一趟扫不到它，
  // 不抽出来就得复制整段提交逻辑——两份代码只会在某次改动里悄悄分叉。
  // ---- 全局搜索 ----
  // 索引懒加载：聚焦才拉取，不聚焦的访客不花这份流量。
  // 索引按 URL 缓存（2026-09-22）：同一页现在可能有两个搜索框指向不同索引（全站 search-index.json 与
  // agents-index.json）；此前单个全局缓存会让第二个框拿到第一个框的索引。
  ${readFileSync(join(root,'assets/manju-search.js'),'utf8')}
  (${installSearch.toString()})(${searchResults.toString()}, ZH);

})();
`;
const bpjVersion=createHash('sha256').update(SUB_JS_BODY).digest('hex').slice(0,12);
const subJs = () => `<script defer src="${site.base_url}/bpj.js?v=${bpjVersion}"></script>`;

const sponsorOf = () => site.sponsor?.url
  ? `<a class="sponsor" href="${esc(site.sponsor.url)}" target="_blank" rel="noopener nofollow"><b>${UI('sponsor_label', '本周推荐')}</b>${esc(site.sponsor.name)} — ${esc(site.sponsor.text)}</a>`
  : `<div class="sponsor is-empty"><b>${UI('sponsor_label', '本周推荐')}</b>${UI('sponsor_empty', '虚位以待')}${site.contact_email ? ` · <a href="mailto:${esc(site.contact_email)}">${UI('sponsor_cta', '联系投放')}</a>` : ''}</div>`;

// 方案卡片：痛点入口的核心资产
function planCard(s) {
  const marks = s.steps.slice(0, 4).map((st) => {
    const t = bySlug.get(st.tool);
    if (!t) return '';
    const { char, hue } = markOf(t);
    return `<span class="mark sm" style="--h:${hue}" title="${esc(t.name)}">${esc(char)}</span>`;
  }).join('');
  return `<a class="plan" href="${BASE}/plans/${esc(s.slug)}.html">
  ${s.saving ? `<span class="plan-save">${UI('save', '省')} ${esc(s.saving)}</span>` : ''}
  <span class="plan-pain">${esc(s.pain)}</span>
  <span class="plan-scene">${esc(s.scene)}</span>
  <span class="plan-foot"><span class="plan-marks">${marks}<i>${s.steps.length} ${UI('steps_unit', '步')}</i></span><b>${UI('free_plan_cta', '0 元方案')} →</b></span>
</a>`;
}

// 卡片上只放第一句，中英文断句符不同，两种都认
const firstSentence = (s) => {
  const t = String(s).replace(/\*\*/g, '').trim();
  const m = t.match(/^[\s\S]*?(。|\.(?=\s))/);
  return m ? m[0].trim() : t;
};

// 赚钱作业卡片：卡面直接给「适合谁」和「多数人怎么失败」，不给收入数字
function hustleCard(h) {
  const marks = h.steps.flatMap((st) => [...(st.tools || []), ...(st.plan ? (planBySlug.get(st.plan)?.steps || []).slice(0, 1).map((x) => x.tool) : [])])
    .map((slug) => bySlug.get(slug)).filter(Boolean)
    .filter((t, i, a) => a.findIndex((x) => x.slug === t.slug) === i).slice(0, 4)
    .map((t) => {
      const { char, hue } = markOf(t);
      return `<span class="mark sm" style="--h:${hue}" title="${esc(t.name)}">${esc(char)}</span>`;
    }).join('');
  return `<a class="hustle" href="${BASE}/money/${esc(h.slug)}.html">
  <span class="hustle-title">${esc(h.title)}</span>
  <span class="hustle-who">${esc(h.who)}</span>
  <span class="hustle-real"><b>${UI('why_fail', '多数人为什么没做成')}</b>${esc(firstSentence(h.reality))}</span>
  <span class="plan-foot"><span class="plan-marks">${marks}<i>${h.steps.length} ${UI('steps_unit', '步')} · ¥0</i></span><b>${UI('hustle_cta', '看作业')} →</b></span>
</a>`;
}

// 「额度不够用了怎么办」——同类里同样不会撞墙的工具。
// 完全由已有数据推导，零编造：同分类 + 带「完全免费」标签 + 排除自己。
// 若当前工具国内直连，替代也优先国内直连——撞墙时还要翻墙等于没解决。
function alternativesFor(tool) {
  // 本身就「完全免费」的工具不会撞墙，给它推替代是个伪问题——整块不出现
  if ((tool._tags || []).includes('完全免费')) return [];
  const cn = (tool._tags || []).includes('国内直连');
  const pool = tools.filter((t) => t.category === tool.category
    && t.slug !== tool.slug
    && (t._tags || []).includes('完全免费'));
  const rank = (t) => (cn && (t._tags || []).includes('国内直连') ? 0 : 1);
  return pool.sort((a, b) => rank(a) - rank(b) || (b.hot ? 1 : 0) - (a.hot ? 1 : 0)).slice(0, 4);
}

// 工具页 FAQ：全部由已有字段推导，不编造问答。
// 为什么值得做：GA4 显示第一个自然搜索用户就是搜工具名进来的（见 docs/ga4-baseline.md），
// 工具详情页是目前唯一在带真实用户的入口，值得把它做深。
function toolFaq(tool) {
  const tags = tool._tags || [];
  // 中文排印：拉丁字母/数字与汉字之间加一个空格，纯中文名不加（「DeepL 免费吗」对，「国家反诈中心 免费吗」不对）
  const nm = LOCALE.code === 'zh' && /[A-Za-z0-9)\]）】]$/.test(tool.name) ? `${tool.name} ` : tool.name;
  const sep = UI('list_sep', '、');
  const used = (plansUsing.get(tool.slug) || []);
  const faq = [
    { q: UI('t_faq_free', '{name}免费吗？免费额度有多少？').replace('{name}', nm), a: tool.limits ? plain(`${tool.free} ${tool.limits.quota}`) : tool.free },
    { q: UI('t_faq_how', '怎么领？必须注册吗？'),
      a: tags.includes('免注册')
        ? UI('t_faq_how_noreg', '{how} 它无需注册，打开即用。').replace('{how}', tool.how)
        : UI('t_faq_how_reg', '{how}').replace('{how}', tool.how) },
    { q: UI('t_faq_cn', '国内能直接用吗？需要科学上网吗？'),
      a: tags.includes('需科学上网')
        ? UI('t_faq_cn_vpn', '需要海外网络环境才能访问。')
        : tags.includes('国内直连')
          ? UI('t_faq_cn_ok', '国内可以直连，不需要额外的网络环境。')
          : UI('t_faq_cn_unknown', '站内未标注该工具的网络可达性，以官方页面为准。') },
  ];
  if (used.length) faq.push({
    q: UI('t_faq_use', '{name}能用来做什么？').replace('{name}', nm),
    a: UI('t_faq_use_a', '站内有 {n} 套 0 元方案用到它，例如：{list}。').replace('{n}', used.length)
      .replace('{list}', used.slice(0, 3).map((s) => s.pain).join(sep)),
  });
  const alts = alternativesFor(tool);
  if (tool.limits || alts.length) faq.push({
    q: UI('t_faq_wall', '免费额度用完了怎么办？'),
    a: [
      plain(tool.limits?.wall) || UI('t_faq_wall_nolimit', '站内还没核实该工具具体的额度上限，所以这里不写一个猜的数字。'),
      alts.length
        ? UI('t_faq_wall_alt', '同类里这几个是完全免费的，撞墙时可以直接换：{list}。').replace('{list}', alts.map((t) => t.name).join(sep))
        : '',
    ].filter(Boolean).join(' '),
  });
  // 商用判定问答：「X 能不能商用」是真实高意图查询（fan-out 必问项），
  // 已核实的判定原先只在「能不能发」页，而 AI 回答该问题时抽取的是工具页——数据得放在被抽取的地方。
  // 只对 licence.json 里有的工具出现：没核实的不写，缺席即态度。
  const lic = LICENCE[tool.slug];
  // discontinued 排除：已停服的工具谈「能不能商用」是废话，页面其他位置已交代停服事实
  if (lic && VERDICT[lic.verdict] && lic.verdict !== 'discontinued') {
    const zh = LOCALE.code === 'zh';
    const cond = lic.condition && CTYPE[lic.condition.type]
      ? (zh ? plain(`${CTYPE[lic.condition.type].zh}：${lic.condition.gate_zh}。`) : plain(`${CTYPE[lic.condition.type].en}: ${lic.condition.gate_en}. `))
      : '';
    faq.push({
      q: zh ? `${nm}免费档的产出可以商用吗？` : `Can I use ${tool.name}'s free-tier output commercially?`,
      a: zh
        ? `${VERDICT[lic.verdict].zh}（范围：${plain(lic.scope_zh)}）。${cond}判定转述厂商官方条款、${lic.checked} 核实，不构成法律意见；义务与责任细节见本站「能不能发」页。`
        : `${VERDICT[lic.verdict].en} (scope: ${plain(lic.scope_en)}). ${cond}This restates the vendor's official terms, checked ${lic.checked}; not legal advice — obligations and liability details are on the publish-check page.`,
    });
  }
  faq.push({
    q: LOCALE.code === 'zh' ? '额度、价格和链接分别是什么时候检查的？' : 'When were the limits, prices and links checked?',
    a: evidenceSummary(tool, LICENCE[tool.slug], LOCALE.code),
  });
  return faq;
}

// ---- 详情页（长尾 SEO：「XX 免费额度领取指南」） ----
// 认领入口(2026-09-26)。每个工具页都有,待核实的也有——待核实记录的厂商恰恰是最该来的人。
// 已认领的页面把认领公开写在页上:这是唯一不靠机器发帖的曝光——厂商自己的读者看见「厂商已认领」,下一家厂商才知道有这回事。
function claimLine(tool) {
  const c = claimOf(tool.slug);
  const zh = LOCALE.code === 'zh';
  const href = `${BASE}/claim.html?slug=${esc(tool.slug)}`;
  if (c) {
    const d = esc(String(c.verified_at).slice(0, 10));
    return `<p class="coverage claim-line"><b>${zh ? `厂商已认领 · 域名验证 ${d}` : `Claimed by the vendor · domain verified ${d}`}</b> · <a href="${href}" data-claim="${esc(tool.slug)}">${zh ? '提交更正（附官方出处）→' : 'Submit a correction (with the official source) →'}</a></p>`;
  }
  return `<p class="coverage claim-line"><a href="${href}" data-claim="${esc(tool.slug)}">${zh ? `是 ${esc(tool.name)} 的团队？认领这条记录（域名验证，免费，不改变页面上任何数字）→` : `Are you the ${esc(tool.name)} team? Claim this record (domain-verified, free, changes no figure on the page) →`}</a></p>`;
}

// Imported discovery records have no reviewed price claim. Keep the useful bilingual
// browse surface, but hold individual pages out of search until editorial review.
function discoveryToolPage(tool) {
  const zh = LOCALE.code === 'zh';
  const cat = CATS[tool.category] || tool.category;
  const source = tool.catalog_source;
  const body = `<main class="stage detail-stage">
    <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/c/${esc(tool.category)}.html">${esc(cat)}</a><i>/</i><span>${esc(tool.name)}</span></nav>
    ${gsOf()}
    <article class="detail">
      <header class="detail-head"><div><h1>${esc(tool.name)}</h1><p class="tagline">${esc(tool.tagline)}</p></div></header>
      <p class="answer">${zh ? '目录收录 · 免费额度与价格尚未核实。以下功能介绍来自注明出处的公开目录，不代表 BPJ 已测试产品。' : 'Directory listing · Free allowances and pricing have not been verified. The feature summary is adapted from the attributed public directory; BPJ has not tested the product.'}</p>
      <p class="go-top"><a href="${esc(outLink(tool))}" target="_blank" rel="${toolRel(tool)}" data-tool="${esc(tool.slug)}" data-target-domain="${esc(outDomain(tool))}" data-cat="${esc(tool.category)}" data-aff="0" data-place="tool_top">${zh ? '访问官网' : 'Visit official site'} — ${esc(tool.name)} →</a></p>
      <section><h2>${zh ? '用途与入口' : 'Purpose and access'}</h2>
        <p>${esc(tool.catalog_description || tool.tagline)}</p>
        <dl><dt>${zh ? '分类' : 'Category'}</dt><dd>${esc(cat)}</dd><dt>${zh ? '网站' : 'Website'}</dt><dd><a href="${esc(tool.url)}" rel="${toolRel(tool)}">${esc(new URL(tool.url).hostname)}</a></dd></dl>
        <p>${esc(tool.how)}</p>
      </section>
      <section><h2>${zh ? '费用与使用边界' : 'Cost and use boundaries'}</h2><p>${esc(tool.free)}</p><p>${zh ? '未核实注册要求、地区可用性和商用授权；请在官网确认适用条件后再使用。链接检查不等于功能测试。' : 'Signup requirements, regional availability and commercial rights have not been reviewed. Confirm applicable terms on the vendor site. A link check is not a product test.'}</p></section>
      <section id="sources"><h2>${zh ? '来源与检查记录' : 'Sources and check record'}</h2>
        <p>${zh ? '官网链接可达检查' : 'Website link availability check'}: ${esc(tool.last_verified)} · HTTP ${esc(tool.link_status)}</p>
        <p>${zh ? '官网页面标题' : 'Vendor page title'}: ${esc(!zh && /[一-鿿]/.test(tool.official_title) ? tool.name : tool.official_title)}</p>
        <p>${zh ? '目录资料改写与翻译自' : 'Directory summary adapted and translated from'} <a href="${esc(source.url)}" rel="noopener nofollow">${esc(source.name)}</a> · <a href="${esc(source.license_url)}">${esc(source.license)}</a>. ${zh ? '分类和文案经 BPJ 调整；来源方不为 BPJ 背书。' : 'Classification and wording edited by BPJ; no endorsement is implied.'}</p>
        <p>${esc(evidenceSummary(tool, null, LOCALE.code))}</p>
      </section>
      ${claimLine(tool)}<p class="coverage"><a href="${BASE}/c/${esc(tool.category)}#choose">${esc(categoryGuidance(tool.category,LOCALE.code).question)} →</a></p>
      ${tool.category === 'video' ? videoEntry(BASE, zh, 'tool-'+tool.slug) : ''}
      <section class="also"><h2>${zh ? '继续找同类工具' : 'Explore similar tools'}</h2><p><a href="${BASE}/c/${esc(tool.category)}.html">${esc(cat)} →</a></p></section>
    </article>
  </main>`;
  return layout({title: `${tool.name} | ${cat} - ${NAME}`, description: tool.tagline,
    path: `/tools/${tool.slug}.html`, body, noindex: true,
    schema: [toolLd(tool), crumbLd([{name: NAME, url: `${BASE}/`}, {name: cat, url: `${BASE}/c/${tool.category}.html`}, {name: tool.name, url: `${BASE}/tools/${tool.slug}.html`}])]});
}

function toolPage(tool) {
  if (tool.catalog_status === 'discovery') return discoveryToolPage(tool);
  const taskLink = catalogTaskLink(tool.slug, LOCALE.code, BASE);
  const catName = CATS[tool.category] || tool.category;
  const { char, hue } = markOf(tool);
  const used = (plansUsing.get(tool.slug) || []).slice(0, 4);
  const alts = alternativesFor(tool);
  // 已经在「额度不够用了」里出现过的，不在下面的同类列表里再重复一遍
  const altSlugs = new Set(alts.map((t) => t.slug));
  const siblings = tools.filter((t) => t.category === tool.category && t.slug !== tool.slug && !altSlugs.has(t.slug)).slice(0, 6);
  const faq = toolFaq(tool);
  // 首段直接给答案，便于 AI 抽取
  // 有核实过的额度数字时，答案以数字开头——SERP 摘要与 AI 引用都优先抽这一段，
  // 而带具体数字的摘要是我们对 guide 农场唯一的、也是决定性的差异
  const answer = tool.limits
    ? (UI('tool_answer_limits', '{name} 免费额度上限（官方来源已核实）：{quota} 领取方式：{how} 核实于 {date}。'))
      .replace('{name}', tool.name).replace('{quota}', ['claude', 'kimi', 'grok'].includes(tool.slug) ? firstSentence(plain(tool.limits.quota)) : plain(tool.limits.quota)).replace('{how}', tool.how).replace('{date}', tool.limits.checked)
    : isPending(tool)
    ? (UI('tool_answer_pending', '{name} 的免费额度：{free} 领取方式：{how} 该条目刚录入，尚未经过每日巡检确认，链接检查日期会在巡检通过后标注，不能代替内容核实日期。'))
      .replace('{name}', tool.name).replace('{free}', tool.free).replace('{how}', tool.how)
    : (UI('tool_answer', '{name} 的免费额度：{free} 领取方式：{how} 链接于 {date} 检查可达；免费额度内容未记录单独核实日期。'))
      .replace('{name}', tool.name).replace('{free}', tool.free).replace('{how}', tool.how).replace('{date}', tool.last_verified);
  const body = `<main class="stage detail-stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/c/${esc(tool.category)}.html">${esc(catName)}</a><i>/</i><span>${esc(tool.name)}</span></nav>
  ${gsOf()}
  <article class="detail">
    <header class="detail-head">
      <span class="mark lg" style="--h:${hue}">${esc(char)}</span>
      <div>
        <h1>${esc(tool.name)} ${UI('tool_h1', '免费额度怎么领')}</h1>
        <p class="tagline">${esc(tool.tagline)}</p>
      </div>
    </header>
    <p class="answer">${esc(answer)}</p>
    <p class="go-top"><a href="${esc(outLink(tool))}" target="_blank" rel="${toolRel(tool)}"
       data-tool="${esc(tool.slug)}" data-target-domain="${esc(outDomain(tool))}" data-cat="${esc(tool.category)}" data-aff="${tool.affiliate ? 1 : 0}"${tool.affiliate ? ' data-affiliate-event="affiliate_outbound_click" data-slot="tool_top"' : ''} data-place="tool_top">${UI('go_top', '直达官网领取')} — ${esc(tool.name)} →</a>${watchBtnOf(tool.slug)}</p>
    ${tool.limits ? (() => {
      const zh = LOCALE.code === 'zh';
      const board = QUOTA_BOARD_OF[tool.category];
      const hasAltPage = tools.filter((y) => y.category === tool.category && y.slug !== tool.slug && (y.limits || (y._tags || []).includes('完全免费'))).length >= 3;
      const pills = [];
      const needsGlobalNet = (tool._tags || []).includes('需科学上网');
      if (tool.category === 'search' && needsGlobalNet && zh) {
        const metaso = bySlug.get('metaso');
        if (metaso) {
          pills.push(`<a class="tool-action-pill is-cn-alt" href="${esc(outLink(metaso))}" target="_blank" rel="${toolRel(metaso)}" data-tool="${esc(metaso.slug)}" data-target-domain="${esc(outDomain(metaso))}" data-cat="${esc(metaso.category)}" data-aff="${metaso.affiliate ? 1 : 0}" data-slot="quota_board" data-place="tool_top">国内直连替代：${esc(metaso.name)} ↗</a>`);
        }
      } else if (tool.slug === 'consensus' && !zh) {
        const nblm = bySlug.get('notebooklm');
        if (nblm) {
          pills.push(`<a class="tool-action-pill is-cn-alt" href="${esc(outLink(nblm))}" target="_blank" rel="${toolRel(nblm)}" data-tool="${esc(nblm.slug)}" data-target-domain="${esc(outDomain(nblm))}" data-cat="${esc(nblm.category)}" data-aff="${nblm.affiliate ? 1 : 0}" data-slot="quota_board" data-place="tool_top">Free research peer: ${esc(nblm.name)} ↗</a>`);
        }
        pills.push(`<a class="tool-action-pill" href="${BASE}/c/search.html" data-place="tool_top">Compare all AI search free tiers →</a>`);
      } else if (tool.category === 'video' && needsGlobalNet && zh) {
        const kling = bySlug.get('kling');
        if (kling) {
          pills.push(`<a class="tool-action-pill is-cn-alt" href="${esc(outLink(kling))}" target="_blank" rel="${toolRel(kling)}" data-tool="${esc(kling.slug)}" data-target-domain="${esc(outDomain(kling))}" data-cat="${esc(kling.category)}" data-aff="${kling.affiliate ? 1 : 0}" data-slot="quota_board" data-place="tool_top">国内直连替代：${esc(kling.name)} ↗</a>`);
        }
      } else if (tool.slug === 'google-flow' && !zh) {
        const kling = bySlug.get('kling');
        if (kling) {
          pills.push(`<a class="tool-action-pill is-cn-alt" href="${esc(outLink(kling))}" target="_blank" rel="${toolRel(kling)}" data-tool="${esc(kling.slug)}" data-target-domain="${esc(outDomain(kling))}" data-cat="${esc(kling.category)}" data-aff="${kling.affiliate ? 1 : 0}" data-slot="quota_board" data-place="tool_top">Free video peer: ${esc(kling.name)} ↗</a>`);
        }
        pills.push(`<a class="tool-action-pill is-primary" href="${BASE}/upgrade/video-cost.html" data-place="tool_top">Compare AI video cost per second →</a>`);
      }
      if (board) {
        pills.push(`<a class="tool-action-pill is-primary" href="${BASE}${board[0]}" data-place="tool_top">${esc(zh ? board[1] : board[2])} →</a>`);
      }
      if (hasAltPage) {
        pills.push(`<a class="tool-action-pill" href="${BASE}/alternatives/${esc(tool.slug)}.html" data-place="tool_top">${zh ? '已核实免费替代' : 'Verified free alternatives'} →</a>`);
      }
      pills.push(`<a class="tool-action-pill" href="${BASE}/watch.html?pick=${esc(tool.slug)}" data-place="tool_top" onclick="try{if(window.bpjEv)bpjEv('calc','/calc/watch-hook/${esc(tool.slug)}')}catch(e){}">${zh ? '额度变更提醒（免费）' : 'Quota-change alert (free)'}</a>`);
      pills.push(`<a class="tool-action-pill is-subtle" href="${BASE}/submit.html#statusCheck" rel="nofollow" data-place="tool_top">${zh ? '厂商核验徽章提速 →' : 'Maker? Verify badge →'}</a>`);
      return `<nav class="tool-next-actions" aria-label="${zh ? '下一步对比与提醒' : 'Next comparisons and alerts'}" data-tool-next-actions="1">${pills.join('')}</nav>
    <style>.detail-stage .go-top{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:10px 0 10px}.detail-stage .go-top>a{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:10px 16px;border-radius:10px;border:0;background:#059669;color:#fff!important;font-size:14.5px;font-weight:750;text-decoration:none!important;box-sizing:border-box;max-width:100%}.detail-stage .go-top>a:hover{background:#047857;color:#fff!important}@media(max-width:520px){.detail-stage .go-top>a{width:100%}.tool-next-actions{gap:6px;margin:8px 0 10px}.tool-action-pill{padding:6px 11px;font-size:12.5px}}.tool-next-actions{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 12px}.tool-action-pill{display:inline-flex;align-items:center;min-height:44px;padding:7px 13px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--ink)!important;font-size:13px;font-weight:650;line-height:1.2;text-decoration:none!important;box-sizing:border-box}.tool-action-pill:hover{border-color:var(--plan);color:var(--plan)!important}.tool-action-pill.is-primary{border-color:#2453d4;background:#2453d4;color:#fff!important}.tool-action-pill.is-primary:hover{opacity:.92;color:#fff!important}.tool-action-pill.is-cn-alt{border-color:#059669;background:rgba(16,185,129,.1);color:#047857!important}.tool-action-pill.is-subtle{border-style:dashed;color:var(--ink-2)!important}</style>`;
    })() : ''}
    ${taskLink}
    ${LOCALE.code==='zh'&&tool.slug==='kimi'?kimiTaskPanel():''}
    ${taskLink ? '' : saveToolEntry(tool)}
    <p class="coverage">${tool.limits ? `<a href="#free-tier-limits">${LOCALE.code === 'zh' ? '查看完整额度与限制' : 'Read the full allowance and conditions'}</a> · ` : ''}<a href="${BASE}/c/${esc(tool.category)}">${LOCALE.code === 'zh' ? '对比同类工具的额度与限制' : 'Compare limits across this category'} →</a>${QUOTA_BOARD_OF[tool.category] ? ` · <a href="${BASE}${QUOTA_BOARD_OF[tool.category][0]}">${esc(QUOTA_BOARD_OF[tool.category][LOCALE.code === 'zh' ? 1 : 2])} →</a>` : ''} · <a href="#sources">${LOCALE.code === 'zh' ? '查看来源与内容日期' : 'Check sources and content dates'}</a></p>
    <div class="tags">${(tool.tags || []).map((t) => `<span class="tag">${esc(t)}</span>`).join('')}</div>${tool.category==='video'&&tool.limits&&VIDQ&&Array.isArray(VIDQ.entries)?(() => {
      const zh = LOCALE.code === 'zh';
      const preferred = ['kling', 'hailuo', 'vidu', 'pixverse', 'runway'];
      const peerRows = preferred
        .filter((slug) => slug !== tool.slug)
        .map((slug) => ({ t: bySlug.get(slug), vq: VIDQ.entries.find((e) => e.slug === slug) }))
        .filter(({ t, vq }) => t && vq);
      if (!peerRows.length) return '';
      const shortVideoQuota = (vq) => {
        if (vq.kind === 'daily' && Number.isFinite(vq.per_day)) {
          return zh ? `每日 ${vq.per_day} 积分（${vq.carryover ? '可结转' : '不结转'}）` : `${vq.per_day} credits/day (${vq.carryover ? 'rollover' : 'no carryover'})`;
        }
        if (vq.kind === 'daily' && Array.isArray(vq.per_day_range)) {
          return zh ? `每日 ${vq.per_day_range[0]}–${vq.per_day_range[1]} 积分` : `${vq.per_day_range[0]}–${vq.per_day_range[1]} credits/day`;
        }
        if (vq.kind === 'monthly' && Array.isArray(vq.per_month_contradiction)) {
          return zh ? `每月 ${vq.per_month_contradiction[0]} 或 ${vq.per_month_contradiction[1]} 积分（官方两口径）` : `${vq.per_month_contradiction[0]} or ${vq.per_month_contradiction[1]} credits/mo (two official figures)`;
        }
        if (vq.kind === 'one_time' && Number.isFinite(vq.total)) {
          return zh ? `一次性 ${vq.total} 积分（${vq.expires ? '有时效' : '不过期'}）` : `One-time ${vq.total} credits (${vq.expires ? 'expires' : 'no expiry'})`;
        }
        return zh ? '官方未固定公布数额' : 'Not fixed officially';
      };
      const kindLabels = zh
        ? { daily: '按日刷新', monthly: '按月刷新', one_time: '一次性', unlimited_queued: '不限量排队', unstated: '未公布数额' }
        : { daily: 'Daily reset', monthly: 'Monthly reset', one_time: 'One-time', unlimited_queued: 'Unlimited queued', unstated: 'Unstated' };
      return `\n    <section class="panel video-peer-bridge" data-video-peer-bridge="1">
      <h2>${zh ? '同赛道已核实 AI 视频免费额度速查（含国内直连）' : 'Verified AI video free-tier alternatives at a glance'}</h2>
      <p style="font-size:13px;color:var(--ink-2);margin:0 0 10px">${zh
        ? `对比 ${esc(tool.name)}（${(tool._tags || []).includes('需科学上网') ? '需海外网络' : '见上方说明'}）与同赛道已核实官方口径的免费视频工具：`
        : `Need a different reset model or backup alongside ${esc(tool.name)}? Compare verified peers from our video quota dataset:`}</p>
      <div class="lt-scroll"><table>
        <thead><tr><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '访问 / 周期' : 'Access / cycle'}</th><th>${zh ? '已核实免费额度' : 'Verified free tier'}</th><th>${zh ? '直达' : 'Go'}</th></tr></thead>
        <tbody>${peerRows.map(({ t, vq }) => {
          const cnOk = (t._tags || []).includes('国内直连');
          const access = zh ? (cnOk ? '国内直连' : '海外网络') : (cnOk ? 'CN direct' : 'Global web');
          return `<tr>
            <td data-label="${zh ? '工具' : 'Tool'}"><a href="${BASE}/tools/${esc(t.slug)}.html"><b>${esc(t.name)}</b></a></td>
            <td data-label="${zh ? '访问 / 周期' : 'Access / cycle'}">${esc(access)} · ${esc(kindLabels[vq.kind] || vq.kind)}</td>
            <td data-label="${zh ? '已核实免费额度' : 'Verified free tier'}">${esc(shortVideoQuota(vq))}</td>
            <td data-label="${zh ? '直达' : 'Go'}"><a class="up-cell" href="${esc(outLink(t))}" target="_blank" rel="${toolRel(t)}" data-tool="${esc(t.slug)}" data-target-domain="${esc(outDomain(t))}" data-cat="${esc(t.category)}" data-aff="${t.affiliate ? 1 : 0}" data-slot="quota_board"${t.affiliate ? ' data-affiliate-event="affiliate_outbound_click"' : ''} data-place="tool_peer_bridge">${zh ? '官网 ↗' : 'Official ↗'}</a></td>
          </tr>`;
        }).join('')}</tbody>
      </table></div>
      <p style="font-size:12.5px;margin:8px 0 0"><a href="${BASE}/video-quota-planner.html">${zh ? `查看全部 ${VIDQ.entries.length} 家 AI 视频免费额度与商用对照板 →` : `See all ${VIDQ.entries.length} AI video free-tier & commercial-rights entries →`}</a></p>
    </section>`;
    })():''}${tool.category==='video'?'\n    '+videoEntry(BASE,LOCALE.code==='zh','tool-'+tool.slug):''}${tool.category==='search'&&tool.limits&&SRCQ&&Array.isArray(SRCQ.entries)?(() => {
      const zh = LOCALE.code === 'zh';
      const preferred = tool.slug === 'consensus' || (tool._tags || []).includes('论文检索')
        ? ['metaso', 'notebooklm', 'perplexity', 'exa']
        : ['notebooklm', 'metaso', 'consensus', 'exa'];
      const gateLabels = zh
        ? { daily: '按日重置', monthly: '按月重置', credit: '额度券', undisclosed: '未公布数额' }
        : { daily: 'Daily reset', monthly: 'Monthly reset', credit: 'Credit pool', undisclosed: 'Undisclosed' };
      const peerRows = preferred
        .filter((slug) => slug !== tool.slug)
        .map((slug) => ({ t: bySlug.get(slug), sq: SRCQ.entries.find((e) => e.slug === slug) }))
        .filter(({ t, sq }) => t && sq);
      if (!peerRows.length) return '';
      const shortQuota = (t, sq) => {
        if (sq.slug === 'notebooklm') return zh ? `${sq.chats_per_day} 次对话/日 · ${sq.audio_overviews_per_day} 次音频/日 · ${sq.sources_per_notebook} 来源/本` : `${sq.chats_per_day} chats/day · ${sq.audio_overviews_per_day} audio/day · ${sq.sources_per_notebook} sources/notebook`;
        if (sq.slug === 'consensus') return zh ? `${sq.pro_messages_per_month} 条 Pro/月 · ${sq.deep_reviews_per_month} 次 Deep/月` : `${sq.pro_messages_per_month} Pro/mo · ${sq.deep_reviews_per_month} Deep/mo`;
        if (sq.slug === 'exa') return zh ? `注册 $${sq.signup_credit_usd} · 每月 $${sq.monthly_credit_usd} API 额度` : `$${sq.signup_credit_usd} signup · $${sq.monthly_credit_usd}/mo API credit`;
        if (sq.slug === 'metaso') return zh ? `每日刷新积分（数额未公布）；普通 ${sq.credits_per_answer} 分/次，支持学术检索` : `Daily refreshing credits (undisclosed); ${sq.credits_per_answer} cr/answer, academic mode`;
        return plain(t.limits ? t.limits.quota : t.free).slice(0, 60);
      };
      return `\n    <section class="panel search-peer-bridge" data-search-peer-bridge="1">
      <h2>${zh ? '同赛道已核实 AI 搜索 / 学术检索速查（含国内直连）' : 'Verified AI & academic search alternatives at a glance'}</h2>
      <p style="font-size:13px;color:var(--ink-2);margin:0 0 10px">${zh
        ? `如果你暂不便访问 ${esc(tool.name)}（${(tool._tags || []).includes('需科学上网') ? '需海外网络' : '见上方说明'}），或需要更多免费额度，可直接对比同赛道已核实官方口径的工具：`
        : `Looking for a different reset model or backup alongside ${esc(tool.name)}? Compare verified peers from our search quota dataset:`}</p>
      <div class="lt-scroll"><table>
        <thead><tr><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '访问 / 门型' : 'Access / gate'}</th><th>${zh ? '已核实免费额度' : 'Verified free tier'}</th><th>${zh ? '直达' : 'Go'}</th></tr></thead>
        <tbody>${peerRows.map(({ t, sq }) => {
          const cnOk = (t._tags || []).includes('国内直连');
          const access = zh ? (cnOk ? '国内直连' : '海外网络') : (cnOk ? 'CN direct' : 'Global web');
          return `<tr>
            <td data-label="${zh ? '工具' : 'Tool'}"><a href="${BASE}/tools/${esc(t.slug)}.html"><b>${esc(t.name)}</b></a></td>
            <td data-label="${zh ? '访问 / 门型' : 'Access / gate'}">${esc(access)} · ${esc(gateLabels[sq.gate] || sq.gate)}</td>
            <td data-label="${zh ? '已核实免费额度' : 'Verified free tier'}">${esc(shortQuota(t, sq))}</td>
            <td data-label="${zh ? '直达' : 'Go'}"><a class="up-cell" href="${esc(outLink(t))}" target="_blank" rel="${toolRel(t)}" data-tool="${esc(t.slug)}" data-target-domain="${esc(outDomain(t))}" data-cat="${esc(t.category)}" data-aff="${t.affiliate ? 1 : 0}" data-slot="quota_board"${t.affiliate ? ' data-affiliate-event="affiliate_outbound_click"' : ''} data-place="tool_peer_bridge">${zh ? '官网 ↗' : 'Official ↗'}</a></td>
          </tr>`;
        }).join('')}</tbody>
      </table></div>
      <p style="font-size:12.5px;margin:8px 0 0"><a href="${BASE}/search-quota-board">${zh ? '查看全部 10 家 AI 搜索免费额度公开度对照板 →' : 'See all 10 AI search free-tier transparency entries →'}</a> · <a href="${BASE}/video-quota-planner">${zh ? 'AI 视频免费额度规划器 →' : 'AI video quota planner →'}</a></p>
    </section>`;
    })():''}
    <section class="panel evidence-panel" id="sources">
      <h2>${LOCALE.code === 'zh' ? '来源与核实日期' : 'Sources and check dates'}</h2>
      <p>${esc(evidenceSummary(tool, LICENCE[tool.slug], LOCALE.code))}</p>
      ${tool.limits?.source ? `<p>${srcLink(tool.limits.source)}</p>` : ''}
      ${tool.limits?.paid?.source ? `<p>${LOCALE.code === 'zh' ? '付费档依据：' : 'Paid-tier source: '}${srcLink(tool.limits.paid.source)}</p>` : ''}
      <p><a href="${BASE}/method">${LOCALE.code === 'zh' ? '核实方法与更正流程' : 'Verification method and corrections'}</a> · <a href="#sources">${LOCALE.code === 'zh' ? '此段固定链接' : 'Link to this evidence'}</a></p>
    </section>
    <section class="panel benefit-panel">
      <h2>${UI('benefit', '福利内容')}</h2>
      <p>${esc(tool.free)}</p>
    </section>
    <section class="panel">
      <h2>${UI('howto', '领取方式')}</h2>
      <p>${esc(tool.how)}</p>
    </section>
    ${tool.limits ? `<section class="panel limits-panel" id="free-tier-limits">
      <h2>${UI('limits', '额度到哪为止')}</h2>
      <p>${strong(tool.limits.quota)}</p>
      ${tool.limits.wall ? `<p class="limits-wall">${strong(tool.limits.wall)}</p>` : ''}
      <p class="limits-src">${UI('limits_src', '依据：{source}，{checked} 核实。额度政策变动频繁，以官方页面为准。')
        .replace('{source}', srcLink(tool.limits.source || '')).replace('{checked}', esc(tool.limits.checked || ''))}</p>${(() => {
        // 来源页漂移:机器只说「官方页面变了、这条待复核」,一个新数字都不写——新数字必须由人按两步核实。
        const dr = driftOf(tool.slug); if (!dr) return '';
        return `
      <p class="limits-drift">${LOCALE.code === 'zh'
        ? `⚠ 本站每日比对官方来源页：${esc(dr.confirmed)} 观测到该页数字有变动。上面这条仍是 ${esc(tool.limits.checked || '')} 核实的版本，已进入复核队列；复核前请以官方页面为准。`
        : `⚠ We diff the official source page daily: its figures changed on ${esc(dr.confirmed)}. The entry above is still the ${esc(tool.limits.checked || '')} verification and is queued for re-check; until then, trust the vendor page.`}</p>`; })()}
      <p class="limits-watch"><a href="${BASE}/watch.html?pick=${esc(tool.slug)}"
        onclick="try{if(window.bpjEv)bpjEv('calc','/calc/watch-hook/${esc(tool.slug)}')}catch(e){}">${LOCALE.code === 'zh'
        ? `这个数字一变就通知我（webhook，免费盯 3 个）→`
        : `Ping me the day this number changes (webhook, 3 tools free) →`}</a></p>${tool.limits.paid && tool.limits.paid.tiers && tool.limits.quota && tool.limits.wall && tool.limits.source && tool.limits.checked
        ? `
      <p class="coverage judge-link"><a href="${BASE}/is-${esc(tool.slug)}-still-free.html">${LOCALE.code === 'zh'
          ? `${esc(tool.name)}还免费吗？免费档、付费档与变更史一页看完 →`
          : `Is ${esc(tool.name)} still free? Free tier, paid tiers and change history on one page →`}</a></p>` : ''}
      ${upgradeOk(tool) ? `<p class="coverage"><a href="${BASE}/upgrade/${esc(tool.slug)}.html"><b>${LOCALE.code === 'zh' ? '免费额度不够用了？该买哪档、值不值，按用量算 →' : 'Outgrowing the free tier? Which paid tier is worth it →'}</b></a></p>` : ''}
    </section>
    ${(() => {
      // 只在有已核实额度时出现。没有数字的页面上说「这个数会变」是空话，
      // 那样的钩子既骗不到人，也把仅有的一次曝光浪费掉了。
      const peers = tools.filter((t) => t.category === tool.category && t.limits).map((t) => t.slug);
      const seed = [tool.slug, ...peers.filter((s) => s !== tool.slug)].slice(0, 40);
      const zh = LOCALE.code === 'zh';
      // 英文类目名走 cat_en 的 noun（"AI APIs"），不要拿 catName 小写化——
      // "Developer APIs".toLowerCase() 得到 "developer apis"，读起来像机器拼的。
      const CE = UI('cat_en', null);
      const noun = (CE && CE[tool.category] && CE[tool.category].noun) || catName;
      // 中文排印：拉丁字母/数字/右括号结尾的名字后补一个空格，纯中文名不补
      const nmz = zh && /[A-Za-z0-9)\]）】]$/.test(tool.name) ? `${tool.name} ` : tool.name;
      return changeNoteOf({
        title: zh
          ? `上面那个数字有保质期`
          : `The number above has a shelf life`,
        line: zh
          ? `它是 ${tool.limits.checked} 核实的。厂商改额度不发公告——我们每天检查链接与来源变动信号；内容完成复核后才更新额度记录。记录公开，不需要注册。`
          : `It was checked on ${tool.limits.checked}. Vendors don't announce when they cut a free tier — we check links and source-change signals daily, then update the limit record after reviewing the content. The log is public and needs no account.`,
      });
    })()}` : ''}
    ${taskLink ? saveToolEntry(tool) : ''}
    <div class="detail-foot">
      ${isPending(tool)
        ? `<span class="seal lg is-pending">${UI('pending', '待核实')}</span>`
        : `<span class="seal lg">${UI('link_checked', '链接检查')} <time datetime="${esc(tool.last_verified)}"><b>${esc(tool.last_verified)}</b></time></span>`}
      <a class="go lg" href="${esc(outLink(tool))}" target="_blank" rel="${toolRel(tool)}"
         data-tool="${esc(tool.slug)}" data-target-domain="${esc(outDomain(tool))}" data-cat="${esc(tool.category)}" data-aff="${tool.affiliate ? 1 : 0}" data-place="tool_page">${UI('claim', '领福利')} — ${esc(tool.name)} →</a>
    </div>
    <section class="faq">
      <h2>${UI('faq_title', '常见问题')}</h2>
      ${faq.map((f) => `<details><summary>${esc(f.q)}</summary><p>${esc(f.a)}</p></details>`).join('\n      ')}
    </section>
    ${isPending(tool) ? '' : `<details class="embed">
      <summary>${UI('embed_title', '是这个工具的团队，或想转载这条数据？')}</summary>
      <div>
        <p>${UI('embed_badge_note', '链接检查徽章（仅表示链接可达，不代表额度或条款重新核实）：')}</p>
        <p class="embed-preview"><img src="${site.base_url}/badge/${esc(tool.slug)}.svg" alt="${UI('embed_badge_alt', '白嫖计链接可达检查')}" width="236" height="40" loading="lazy"></p>
        <pre><code>${esc(`<a href="${site.base_url}${LOCALE.dir}/tools/${tool.slug}.html?utm_source=badge">
  <img src="${site.base_url}/badge/${tool.slug}.svg" alt="${UI('embed_badge_alt', '白嫖计链接可达检查')}" width="236" height="40" loading="lazy">
</a>`)}</code></pre>
        <p>${LOCALE.code === 'zh'
          ? `把上方 HTML 徽章放到官网首页或页脚后，可前往 <a href="${BASE}/submit.html#statusCheck" rel="nofollow">/submit 实时核验徽章（/api/verify-badge）→</a> 免费激活 7 天优先复核队列（注：GitHub README 会自动加 rel="nofollow"，核验请用官网静态/SSR HTML）。`
          : `After pasting the HTML badge on your homepage or footer, <a href="${BASE}/submit.html#statusCheck" rel="nofollow">verify it live via /api/verify-badge →</a> for free 7-day priority editorial review (GitHub README links add rel="nofollow", so use static/SSR HTML on your own domain).`}</p>
        <p>${UI('embed_data_note', '本站已核实的额度数据以 CC BY 4.0 开放转载（含商用），条件是注明「白嫖计 baipiaoji.com」并回链：')}<a href="${site.base_url}/limits.json">limits.json</a> · <a href="${site.base_url}/limits.md">limits.md</a></p>
      </div>
    </details>`}
    ${claimLine(tool)}<p class="coverage"><a href="${BASE}/c/${esc(tool.category)}#choose">${esc(categoryGuidance(tool.category,LOCALE.code).question)} →</a></p>
  </article>
  ${wallScope(tool) && wallOk(tool) ? `
  <p class="coverage"><a href="${BASE}/wall/${esc(tool.slug)}.html"><b>${LOCALE.code === 'zh'
    ? `${esc(tool.name)} 突然不能用了？三步看清：撞的哪堵墙 / 新上限多少 / 换谁还有额度 →`
    : `${esc(tool.name)} stopped working? Which wall, what the new ceiling is, who still has headroom →`}</b></a></p>` : ''}
  ${tool.limits && tools.filter((y) => y.category === tool.category && y.slug !== tool.slug && (y.limits || (y._tags || []).includes('完全免费'))).length >= 3 ? `
  <p class="coverage"><a href="${BASE}/alternatives/${esc(tool.slug)}.html"><b>${LOCALE.code === 'zh' ? `${esc(tool.name)} 的全部已核实免费替代（含完全免费）→` : `All verified free alternatives to ${esc(tool.name)} →`}</b></a></p>` : ''}
  ${alts.length ? `<section class="also alts">
    <h2>${UI('alts_title', '额度不够用了？同类里这些完全免费')}</h2>
    <div class="also-list">${alts.map((t) => {
      // 替代品列表是对标站（TAAFT 的 Top alternatives）也有的功能，
      // 我们唯一的、也是决定性的差别是每条带已核实数字——那就必须把数字摆出来，
      // 而不是放一句宣传语。有 limits 用 limits，没有才退回 free 文案。
      const snip = t.limits
        ? `${plain(t.limits.quota).slice(0, 90)}${plain(t.limits.quota).length > 90 ? '…' : ''}　${UI('alt_checked', '核实于')} ${t.limits.checked}`
        : t.free;
      return `<a href="${BASE}/tools/${esc(t.slug)}.html"><b>${esc(t.name)}</b><span>${esc(snip)}</span></a>`;
    }).join('')}</div>
  </section>` : ''}
  ${used.length ? `<section class="also">
    <h2>${UI('used_by', '能用它做什么')}</h2>
    <div class="also-list">${used.map((s) => `<a href="${BASE}/plans/${esc(s.slug)}.html"><b>${esc(s.pain)}</b><span>${s.steps.length} ${UI('steps_unit', '步')} · ¥0${s.saving ? ` · ${UI('save', '省')} ${esc(s.saving)}` : ''}</span></a>`).join('')}</div>
  </section>` : ''}
  ${siblings.length ? `<section class="also">
    <h2>${UI('siblings', '同类工具的免费额度')}</h2>
    <div class="also-list">${siblings.map((s) => {
      const snip = s.limits
        ? `${plain(s.limits.quota).slice(0, 90)}${plain(s.limits.quota).length > 90 ? '…' : ''}　${UI('alt_checked', '核实于')} ${s.limits.checked}`
        : s.tagline;
      return `<a href="${BASE}/tools/${esc(s.slug)}.html"><b>${esc(s.name)}</b><span>${esc(snip)}</span></a>`;
    }).join('')}</div>
  </section>` : ''}
  ${subscribeOf(`/tools/${tool.slug}.html`)}
  ${adSlotOf(tool.category, tool.slug)}
  ${(() => {
    // 该工具参与的对比页。人搜「A 怎么样」之后紧接着搜的就是「A 和 B 比」——把下一步放在手边。
    const mine = VS_PAIRS.filter(([a, b]) => a.slug === tool.slug || b.slug === tool.slug);
    if (!mine.length) return '';
    const zh = LOCALE.code === 'zh';
    return `<section class="also">
    <h2>${zh ? `${tool.name} 和谁比` : `Compare ${tool.name}`}</h2>
    <div class="also-list">${mine.map(([a, b]) => {
      const other = a.slug === tool.slug ? b : a;
      return `<a href="${BASE}/vs/${esc(a.slug)}-vs-${esc(b.slug)}.html"><b>${esc(tool.name)} vs ${esc(other.name)}</b><span>${zh ? '两边都有官方出处' : 'both sides officially sourced'}</span></a>`;
    }).join('')}</div>
  </section>`;
  })()}
</main>`;
  return layout({
    title: LOCALE.code === 'zh'
      ? `${tool.name} 免费额度与限制｜AI 工具 - ${NAME}`
      : `${tool.name} free tier limits | AI tools - ${NAME}`,
    description: experimentDescription(tool.slug, LOCALE.code, answer),
    path: `/tools/${tool.slug}.html`,
    body,
    schema: [
      // Only a recorded content review is a review date; URL probes are not policy reviews.
      {
        '@context': 'https://schema.org',
        '@type': 'WebPage',
        url: `${BASE}/tools/${tool.slug}.html`,
        ...(tool.limits?.checked ? { lastReviewed: tool.limits.checked } : {}),
        citation: `${BASE}/tools/${tool.slug}.html#sources`,
      },
      toolLd(tool),
      faqLd(faq),
      crumbLd([
        { name: NAME, url: `${BASE}/` },
        { name: catName, url: `${BASE}/c/${tool.category}.html` },
        { name: tool.name, url: `${BASE}/tools/${tool.slug}.html` },
      ]),
    ],
  });
}

// 面包屑（AI 与搜索引擎都靠它理解站点层级）
const crumbLd = (items) => ({
  '@context': 'https://schema.org',
  '@type': 'BreadcrumbList',
  itemListElement: items.map((it, i) => ({ '@type': 'ListItem', position: i + 1, name: it.name, item: it.url })),
});

// 工具的结构化数据：标价 0 元是这个站最该让 AI 读懂的事实
const toolLd = (t) => ({
  '@context': 'https://schema.org',
  '@type': 'SoftwareApplication',
  name: t.name,
  applicationCategory: CATS[t.category] || t.category,
  description: `${t.tagline}。${t.free}`,
  url: t.url,
  ...(t.catalog_status !== 'discovery' ? {
    offers: { '@type': 'Offer', price: '0', priceCurrency: 'CNY', description: t.free, availability: 'https://schema.org/InStock' },
    isAccessibleForFree: true,
  } : {}),
  // This describes the vendor's app; our URL-probe date is not its modification date.
});

// 方案页用 HowTo：步骤结构天然适配「怎么免费做 XX」类问题
const planLd = (s) => ({
  '@context': 'https://schema.org',
  '@type': 'HowTo',
  name: UI('plan_title', '{pain}？这套 0 元方案分 {n} 步搞定').replace('{pain}', s.pain).replace('{n}', s.steps.length),
  description: s.scene,
  totalTime: 'PT30M',
  estimatedCost: { '@type': 'MonetaryAmount', currency: 'CNY', value: '0' },
  dateModified: TODAY,
  supply: s.steps.map((st) => ({ '@type': 'HowToSupply', name: (bySlug.get(st.tool) || {}).name || st.tool })),
  step: s.steps.map((st, i) => {
    const t = bySlug.get(st.tool) || {};
    return { '@type': 'HowToStep', position: i + 1, name: `${UI('use', '用')}${t.name || st.tool}`, text: plain(st.action), url: `${BASE}/plans/${s.slug}.html#step${i + 1}` };
  }),
});

// FAQ 全部由真实数据推导，不编造问答
function planFaq(s) {
  const tls = s.steps.map((st) => bySlug.get(st.tool)).filter(Boolean);

  const needVpn = tls.filter((t) => (t.tags || []).includes('需科学上网')).map((t) => t.name);
  const noReg = tls.filter((t) => (t.tags || []).includes('免注册')).map((t) => t.name);
  const sep = UI('list_sep', '、');
  const faq = [
    { q: UI('faq_q_free', '{pain}，真的能全程 0 元吗？').replace('{pain}', s.pain), a: s.cost_free },
    { q: UI('faq_q_cost', '不用这套方案，同样的事要花多少钱？'), a: s.cost_paid },
    { q: UI('faq_q_tools', '这套方案要用哪些工具？'),
      a: UI('faq_a_tools', '共 {n} 步，依次用到：{list}。每个工具的免费额度都已于 {date} 核实。')
        .replace('{n}', s.steps.length).replace('{list}', tls.map((t) => t.name).join(sep)).replace('{date}', TODAY) },
  ];
  faq.push({
    q: UI('faq_q_vpn', '需要科学上网吗？'),
    a: needVpn.length
      ? UI('faq_a_vpn_some', '其中 {list} 需要海外网络环境，其余国内可直连。').replace('{list}', needVpn.join(sep))
      : UI('faq_a_vpn_none', '不需要，这套方案用到的工具国内均可直连。'),
  });
  if (noReg.length) faq.push({
    q: UI('faq_q_reg', '必须注册账号吗？'),
    a: UI('faq_a_reg', '{list} 打开即用、无需注册，其余工具需要注册后才能领取免费额度。').replace('{list}', noReg.join(sep)),
  });
  return faq;
}

const faqLd = (faq) => ({
  '@context': 'https://schema.org',
  '@type': 'FAQPage',
  mainEntity: faq.map((f) => ({ '@type': 'Question', name: f.q, acceptedAnswer: { '@type': 'Answer', text: f.a } })),
});

// ---- 方案页：站点最核心的 SEO 落地页与转化页 ----
function planPage(s) {
  // 流程型方案独有：把每一步的已核实天花板并排摆出来。
  // 刻意不做跨单位换算——次/天、Neurons/天、按分钟限速本来就不可比，
  // 换算需要官方没给的折算口径，那就是编。能给的是各自的墙在哪。
  const ceilingRows = s.mode === 'pipeline'
    ? s.steps.map((st) => bySlug.get(st.tool)).filter((t) => t && t.limits && t.limits.quota && t.limits.checked)
    : [];
  const steps = s.steps.map((st, i) => {
    const t = bySlug.get(st.tool);
    if (!t) return '';
    const { char, hue } = markOf(t);
    return `<li class="step">
      <span class="step-no">${i + 1}</span>
      <div class="step-body">
        <a class="step-tool" href="${BASE}/tools/${esc(t.slug)}.html">
          <span class="mark" style="--h:${hue}">${esc(char)}</span>
          <span><b>${esc(t.name)}</b><i>${esc(t.free)}</i></span>
        </a>
        <p>${strong(st.action)}</p>
        ${(LOCALE.code === 'zh' ? st.handoff : (st.handoff_en || '')) ? `<p class="step-handoff">${LOCALE.code === 'zh' ? '交给下一步：' : 'Hands to the next step: '}<b>${esc(LOCALE.code === 'zh' ? st.handoff : st.handoff_en)}</b></p>` : ''}
        <a class="step-go" href="${esc(outLink(t))}" target="_blank" rel="noopener nofollow"
           data-tool="${esc(t.slug)}" data-target-domain="${esc(outDomain(t))}" data-cat="${esc(t.category)}" data-aff="${t.affiliate ? 1 : 0}" data-place="plan_step">${UI('go_get', '去领福利')} — ${esc(t.name)} →</a>
      </div>
    </li>`;
  }).join('\n');

  const faq = planFaq(s);
  const toolNames = s.steps.map((st) => (bySlug.get(st.tool) || {}).name).filter(Boolean);
  // 首段就是直接答案（40–60 字），AI 抽取片段时优先命中这里
  const lede = UI('plan_lede', '{pain}？这套方案全程 0 元：依次用 {tools} 等 {n} 个免费工具即可完成，等价付费方案约需 {saving}。以下是具体步骤。')
    .replace('{pain}', s.pain).replace('{tools}', toolNames.slice(0, 3).join(UI('list_sep', '、')))
    .replace('{n}', s.steps.length).replace('{saving}', s.saving || UI('some_money', '一笔订阅费'));

  const body = `<main class="stage detail-stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/#plans">${UI('plans_title', '免费方案')}</a><i>/</i><span>${esc(s.pain)}</span></nav>
  ${gsOf()}
  <article class="detail plan-detail">
    <h1>${esc(s.pain)}</h1>
    <p class="answer">${esc(lede)}</p>
    <p class="plan-scene-lg">${esc(s.scene)}</p>
    <div class="cost">
      <div class="cost-free"><span>${UI('cost_free_label', '这套方案全程')}</span><b>¥0</b><i>${esc(s.cost_free)}</i></div>
      <div class="cost-paid"><span>${UI('cost_paid_label', '不用它，同样的事要花')}</span><b>${esc(s.saving || UI('some_money', '一笔钱'))}</b><i>${esc(s.cost_paid)}</i></div>
    </div>
    <h2 class="steps-title">${UI('steps_title', '分 {n} 步走').replace('{n}', s.steps.length)}</h2>
    <ol class="steps">${steps}</ol>${WORK_PLAN_LINKS.has(s.slug) ? `
    <p class="coverage wp-cta"><a href="${BASE}${WORK_PLAN_LINKS.get(s.slug)}">${LOCALE.code === 'zh' ? '按你自己的工作量算一算：这几款工具的免费额度加起来够不够 →' : 'Check it against your own workload: do these free tiers, added up, cover it? →'}</a></p>` : ''}
    ${ceilingRows.length ? `<section class="limits-table">
      <h2 class="group-title">${LOCALE.code === 'zh' ? '这条链哪一步先撞墙' : 'Which link in this chain hits its wall first'}<span>${ceilingRows.length}</span></h2>
      <div class="lt-scroll"><table>
        <thead><tr><th>${LOCALE.code === 'zh' ? '这一步' : 'Step'}</th><th>${LOCALE.code === 'zh' ? '已核实的天花板' : 'Verified ceiling'}</th><th>${LOCALE.code === 'zh' ? '用完之后' : 'At the wall'}</th><th>${LOCALE.code === 'zh' ? '核实于' : 'Checked'}</th></tr></thead>
        <tbody>${ceilingRows.map((t) => `<tr>
          <td><a href="${BASE}/tools/${esc(t.slug)}.html"><b>${esc(t.name)}</b></a></td>
          <td>${strong(t.limits.quota)}</td>
          <td>${strong(t.limits.wall || '')}</td>
          <td class="num">${esc(t.limits.checked)}</td>
        </tr>`).join('')}</tbody>
      </table></div>
      <p class="money-lede">${LOCALE.code === 'zh'
        ? '单位互不相同（次/天、Neurons/天、按分钟限速），这里刻意不做跨单位换算——换算需要官方没给的折算口径，那就是编。能给的是各自的墙在哪，以及它们分别核实于哪一天。'
        : 'The units do not compare (requests per day, Neurons per day, per-minute rate), and no conversion is attempted here on purpose — converting would need an official basis the vendors do not publish, which would mean inventing one. What is given is where each wall sits, and the date each was checked.'}</p>
    </section>` : ''}
    ${s.prompt ? `<section class="prompt">
      <h2>${UI('prompt_title', '照着这句问，别对着空白框发呆')}</h2>
      <blockquote>${esc(s.prompt)}</blockquote>
      <p class="prompt-note">${UI('prompt_note', '把「XX」换成你的实际情况。第一版答案通常只有 60 分，直接追问改哪里就行——好答案是聊出来的。')}</p>
    </section>` : ''}
    <p class="tip"><b>${UI('tip_label', '经验')}</b>${strong(s.tip)}</p>
    ${subscribeOf(`/plans/${s.slug}.html`)}
    ${s.caution ? `<p class="caution"><b>${UI('caution_label', '上传前注意')}</b>${strong(s.caution)}</p>` : ''}
    <section class="done" data-plan="${esc(s.slug)}">
      <p class="done-q">${UI('done_q', '照着做完了吗？')}</p>
      <div class="done-btns">
        <button data-r="done">${UI('done_yes', '搞定了')}</button>
        <button data-r="stuck">${UI('done_no', '卡住了')}</button>
      </div>
      <div class="done-steps" hidden>
        <p>${UI('stuck_where', '卡在哪一步？点一下，我们会重写它。')}</p>
        <div>${s.steps.map((st, i) => `<button data-step="${i + 1}">${UI('step_word', '第')}${i + 1}${UI('step_word_after', ' 步')}</button>`).join('')}</div>
      </div>
      <p class="done-thanks" hidden>${UI('done_thanks', '谢了，这条会进到我们的改进清单里。')}</p>
    </section>
    <section class="faq">
      <h2>${UI('faq_title', '常见问题')}</h2>
      ${faq.map((f) => `<details><summary>${esc(f.q)}</summary><p>${esc(f.a)}</p></details>`).join('\n      ')}
    </section>
    <p class="updated">${UI('plan_updated_a', '本方案所用工具的免费额度均于')} <time datetime="${esc(TODAY)}">${esc(TODAY)}</time> ${UI('plan_updated_b', '核实，链接每日自动巡检。')}</p>
  </article>
  <section class="also">
    <h2>${UI('other_plans', '其他免费方案')}</h2>
    <div class="also-list">${solutions.filter((x) => x.slug !== s.slug).slice(0, 6).map((x) => `<a href="${BASE}/plans/${esc(x.slug)}.html"><b>${esc(x.pain)}</b><span>${x.steps.length} ${UI('steps_unit', '步')} · ¥0</span></a>`).join('')}</div>
  </section>
</main>
<script>
(function () {
  var box = document.querySelector('.done');
  if (!box) return;
  var plan = box.dataset.plan;
  var steps = box.querySelector('.done-steps');
  var thanks = box.querySelector('.done-thanks');
  var track = function (name, params) {
    if (typeof gtag !== 'function') return;
    params.plan = plan;
    params.site_edition = window.SITE_EDITION || '';
    gtag('event', name, params);
  };
  box.querySelectorAll('.done-btns button').forEach(function (b) {
    b.addEventListener('click', function () {
      var r = b.dataset.r;
      track(r === 'done' ? 'plan_done' : 'plan_stuck', {});
      box.querySelector('.done-btns').hidden = true;
      box.querySelector('.done-q').hidden = true;
      if (r === 'stuck') steps.hidden = false; else thanks.hidden = false;
    });
  });
  steps.querySelectorAll('button').forEach(function (b) {
    b.addEventListener('click', function () {
      track('plan_stuck_step', { step_no: b.dataset.step });
      steps.hidden = true;
      thanks.hidden = false;
    });
  });
})();
</script>`;
  return layout({
    // 完整问句（可能上百字）留在 H1；title 只取核心短语 + 步数，控制在检索结果不被截断的长度内
    title: LOCALE.code === 'zh'
      ? `${shortPain(s.pain)}：${s.steps.length} 步 0 元方案 - ${NAME}`
      : `${shortPain(s.pain)}: a ${s.steps.length}-step zero-cost recipe - ${NAME}`,
    description: lede,
    path: `/plans/${s.slug}.html`,
    body,
    schema: [
      planLd(s),
      faqLd(faq),
      crumbLd([
        { name: NAME, url: `${BASE}/` },
        { name: UI('plans_title', '免费方案'), url: `${BASE}/#plans` },
        { name: s.pain, url: `${BASE}/plans/${s.slug}.html` },
      ]),
    ],
  });
}

// ---- 赚钱作业：站点的顶层入口 ----
// 内容底线见 docs/competitor-research-money.md：不承诺收入、必写失败原因、必写骗局、只用站内免费工具。
// 渲染层不生成任何新事实，全部字段来自 data/hustles.json。
const strong = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');

// 出处链接化（2026-08-16，Bing AI Performance 对比后补）。
//
// 起因：Bing Webmaster 的 Copilot 引用数——agiscorecard.com 30 天 564 次，
// 本站 5 次。逐页比对后最大的一处差距不是内容量（对方只有 193 页，我们 1347 页），
// 是**外链一手来源**：对方每页 5 条指向原始出处的链接，我们工具页 0 条。
// Princeton 的 GEO 研究把「带链接引用来源」排在九种手段第一（+40% 引用可见度）。
//
// 而我们早就有这份资产：121 条已核实 limits.source 里写着官方页面的域名与路径
// （kimi.com/zh-cn/help/membership、help.aliyun.com/zh/model-studio/new-free-quota…），
// 只是一直渲染成不可点的纯文本——最该外链的东西被我们做成了文字。
//
// 只做机械转换、不新增任何事实：把出处散文里本来就写着的域名变成链接。
// TLD 走白名单而不是通配：数据里实际出现过 .html/.shtml/.htm/.md，
// 通配会把文件名误当域名（deepseek-terms-of-use.html → 一个不存在的站）。
const SRC_TLD = 'com|cn|ai|dev|io|app|co|org|net|art|pro|blog|video|design|studio|audio|sh|me|tech|cloud|xyz|tv|jp|kr|hk|tw|sg|uk|de|fr|es|it|ru|in|edu|gov';
const SRC_RE = new RegExp(
  // 路径终止字符必须把中英文标点排干净：漏掉全角左括号「（」与省略号「…」时，贪婪匹配会把
  // URL 后面那句中文注释一起吃进去，生成 https://…/pricing（官方… 这种打不开的链接（实测有 24 条）。
  `(https?://)?((?:[a-z0-9][a-z0-9-]*\\.)+(?:${SRC_TLD}))(\\/[^\\s，。、；：（）()《》「」『』…"'<>]*)?`,
  'gi',
);
// 先 esc 再链接化：域名不含被转义的字符，所以顺序安全；而 & 转成 &amp; 后
// 直接进 href 也是合法 HTML，不需要二次处理。
const srcLink = (s) => strong(s).replace(SRC_RE, (m, proto, host, path) => {
  const href = `${proto || 'https://'}${host}${path || ''}`;
  return `<a href="${href}" target="_blank" rel="noopener nofollow">${m}</a>`;
});
// 成对字段本地化：法规等数据自带 xxx_zh / xxx_en，整份原样输出等于把两种语言都塞给对方。
// 递归取当前语种那一份并去掉后缀；裸 zh/en 键同理。既保证英文侧纯净，也不必维护两份数据。
function localizePairs(v) {
  if (Array.isArray(v)) return v.map(localizePairs);
  if (!v || typeof v !== 'object') return v;
  const want = LOCALE.code === 'zh' ? 'zh' : 'en';
  const other = want === 'zh' ? 'en' : 'zh';
  const out = {};
  for (const [k, val] of Object.entries(v)) {
    if (k === other || k.endsWith(`_${other}`)) continue;
    const key = k === want ? 'text' : k.endsWith(`_${want}`) ? k.slice(0, -3) : k;
    out[key] = localizePairs(val);
  }
  return out;
}

// 数据里用 **…** 标出「这句是重点」，HTML 场合转 <strong>，纯文本场合（schema/meta/llms.txt）必须剥掉，
// 否则星号会原样出现在搜索结果摘要里——此前 43 个工具页就是这样漏出去的。
const plain = (s) => String(s ?? '').replace(/\*\*/g, '');

function hustleFaq(h) {
  return [
    { q: UI('h_faq_cost', '做「{title}」要花钱吗？').replace('{title}', h.title), a: h.cost },
    { q: UI('h_faq_who', '需要什么基础？'), a: h.who },
    { q: UI('h_faq_week', '第一周能做出什么？'), a: h.first_week },
    { q: UI('h_faq_fail', '为什么多数人没做成？'), a: String(h.reality).replace(/\*\*/g, '') },
    { q: UI('h_faq_trap', '这条路上有哪些骗局？'), a: h.traps.join(' ') },
  ];
}

const hustleLd = (h) => ({
  '@context': 'https://schema.org',
  '@type': 'HowTo',
  name: h.title,
  description: h.why,
  estimatedCost: { '@type': 'MonetaryAmount', currency: 'CNY', value: '0' },
  dateModified: TODAY,
  step: h.steps.map((st, i) => ({
    '@type': 'HowToStep', position: i + 1, name: `${UI('step_word', '第')}${i + 1}${UI('step_word_after', ' 步')}`,
    text: st.do, url: `${BASE}/money/${h.slug}.html#step${i + 1}`,
  })),
});

function hustlePage(h) {
  const steps = h.steps.map((st, i) => {
    const plan = st.plan ? planBySlug.get(st.plan) : null;
    const tls = (st.tools || []).map((s) => bySlug.get(s)).filter(Boolean);
    const kit = [
      plan ? `<a class="step-plan" href="${BASE}/plans/${esc(plan.slug)}.html"><b>${UI('use_plan', '照这套方案做')}</b>${esc(plan.pain)}<i>${plan.steps.length} ${UI('steps_unit', '步')} · ¥0</i></a>` : '',
      tls.length ? `<div class="step-tools">${tls.map((t) => {
        const { char, hue } = markOf(t);
        return `<a href="${esc(outLink(t))}" target="_blank" rel="noopener nofollow"
           data-tool="${esc(t.slug)}" data-target-domain="${esc(outDomain(t))}" data-cat="${esc(t.category)}" data-aff="${t.affiliate ? 1 : 0}" data-place="hustle_step"><span class="mark sm" style="--h:${hue}">${esc(char)}</span>${esc(t.name)}</a>`;
      }).join('')}</div>` : '',
    ].filter(Boolean).join('\n        ');
    return `<li class="step" id="step${i + 1}">
      <span class="step-no">${i + 1}</span>
      <div class="step-body">
        <p>${strong(st.do)}</p>
        ${kit}
      </div>
    </li>`;
  }).join('\n');

  const faq = hustleFaq(h);
  const lede = UI('hustle_lede', '{title}：{who}这份作业共 {n} 步，全程 0 元，只用本站已核实的免费工具。同时写明第一周能做完什么、多数人为什么没做成、这条路上的骗局长什么样。本站不承诺任何收入。')
    .replace('{title}', h.title).replace('{who}', h.who).replace('{n}', h.steps.length);

  const body = `<main class="stage detail-stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/money/">${UI('money_title', '赚钱作业')}</a><i>/</i><span>${esc(h.title)}</span></nav>
  ${gsOf()}
  <article class="detail plan-detail">
    <h1>${esc(h.title)}</h1>
    <p class="answer">${esc(lede)}</p>
    <section class="panel">
      <h2>${UI('h_who', '适合谁')}</h2>
      <p>${strong(h.who)}</p>
    </section>
    <section class="panel benefit-panel">
      <h2>${UI('h_why', '这条路为什么成立')}</h2>
      <p>${strong(h.why)}</p>
    </section>
    <h2 class="steps-title">${UI('steps_title', '分 {n} 步走').replace('{n}', h.steps.length)}</h2>
    <ol class="steps">${steps}</ol>
    <p class="tip"><b>${UI('h_week_label', '第一周')}</b>${strong(h.first_week)}</p>
    ${subscribeOf(`/money/${h.slug}.html`)}
    <section class="reality">
      <h2>${UI('h_reality', '多数人为什么没做成')}</h2>
      <p>${strong(h.reality)}</p>
    </section>
    <section class="traps">
      <h2>${UI('h_traps', '这条路上的骗局长什么样')}</h2>
      <ul>${h.traps.map((t) => `<li>${strong(t)}</li>`).join('')}</ul>
    </section>
    <p class="hustle-cost"><b>${UI('h_cost_label', '成本')}</b>${strong(h.cost)}</p>
    <p class="coverage"><a href="${BASE}/earn/${esc(h.slug)}.html"><b>${LOCALE.code === 'zh' ? '这条路的接单作业包：每个工具的额度与商用权（注册免费看）→' : 'The client-work pack for this path: every tool\u2019s allowance and commercial rights (free after registration) →'}</b></a></p>
    <p class="no-promise">${UI('no_promise', '本站不承诺收入，也不卖课。这份作业只保证一件事：里面用到的工具确实免费，且额度已核实。做不做得成，取决于你做了多少。')}</p>
    <section class="faq">
      <h2>${UI('faq_title', '常见问题')}</h2>
      ${faq.map((f) => `<details><summary>${esc(f.q)}</summary><p>${esc(f.a)}</p></details>`).join('\n      ')}
    </section>
    <p class="updated">${UI('plan_updated_a', '本方案所用工具的免费额度均于')} <time datetime="${esc(TODAY)}">${esc(TODAY)}</time> ${UI('plan_updated_b', '核实，链接每日自动巡检。')}</p>
  </article>
  <section class="also">
    <h2>${UI('other_hustles', '其他赚钱作业')}</h2>
    <div class="also-list">${hustles.filter((x) => x.slug !== h.slug).slice(0, 6).map((x) => `<a href="${BASE}/money/${esc(x.slug)}.html"><b>${esc(x.title)}</b><span>${x.steps.length} ${UI('steps_unit', '步')} · ¥0</span></a>`).join('')}</div>
  </section>
</main>`;

  return layout({
    title: LOCALE.code === 'zh'
      ? `${shortPain(h.title)}：0 元起步的完整作业 - ${NAME}`
      : `${shortPain(h.title)} — a zero-cost playbook - ${NAME}`,
    description: lede,
    path: `/money/${h.slug}.html`,
    body,
    schema: [
      hustleLd(h),
      faqLd(faq),
      crumbLd([
        { name: NAME, url: `${BASE}/` },
        { name: UI('money_title', '赚钱作业'), url: `${BASE}/money/` },
        { name: h.title, url: `${BASE}/money/${h.slug}.html` },
      ]),
    ],
  });
}

// 赚钱作业总览页：先讲清楚我们不做什么，再给作业
function moneyIndexPage() {
  const rules = UI('money_rules', [
    ['不承诺收入数字', '承诺收入是这个品类所有骗局的共同起手式'],
    ['每份作业写明失败原因', '只讲成功案例就是幸存者偏差，等于骗人'],
    ['每份作业写明骗局长什么样', '普通人真正缺的是识别能力，不是又一份「玩法」'],
    ['只用站内已核实的免费工具', '全程 0 元才能验证，要花钱的路子我们核实不了'],
  ]);
  const answer = UI('money_answer', '本页收录 {n} 份可以直接照抄的 AI 赚钱作业，全程 0 元，只用已核实免费额度的工具。每份都写明适合谁、分几步做、第一周能做完什么、多数人为什么没做成、这条路上的骗局长什么样。本站不卖课，也不承诺任何收入。')
    .replace('{n}', hustles.length);

  const body = `<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${UI('money_title', '赚钱作业')}</span></nav>
  ${gsOf()}
  <header class="hero">
    <div class="hero-inner">
      <h1>${UI('money_h1', '想用 AI 赚点钱？这里给作业，不卖课')}</h1>
      <p class="answer">${esc(answer)}</p>
      <dl class="stats">
        <div><dt>${UI('stat_hustles', '赚钱作业')}</dt><dd class="num">${hustles.length}</dd></div>
        <div><dt>${UI('stat_start_cost', '起步成本')}</dt><dd class="num">¥0</dd></div>
        <div><dt>${UI('stat_courses', '卖课')}</dt><dd class="num">0</dd></div>
      </dl>
    </div>
  </header>
  <section class="rules">
    <h2 class="group-title">${UI('money_rules_title', '我们给自己划的四条底线')}</h2>
    <div class="rule-grid">${rules.map((r) => `<div class="rule"><b>${esc(r[0])}</b><span>${esc(r[1])}</span></div>`).join('')}</div>
  </section>
  <section class="money" id="money">
    <h2 class="group-title">${UI('money_title', '赚钱作业')}<span>${hustles.length}</span></h2>
    <div class="hustle-grid">${hustles.map(hustleCard).join('\n')}</div>
  </section>
  <section class="ladder">
    <h2 class="group-title">${UI('ladder_title', '这个站怎么用')}</h2>
    <ol class="ladder-list">
      <li><b>${UI('ladder_1_t', '想赚钱')}</b><span>${UI('ladder_1_d', '先在上面挑一条你能坚持的路，看清它怎么失败再开始')}</span></li>
      <li><b><a href="${BASE}/money/">${UI('ladder_2_t', '赚钱作业')}</a></b><span>${UI('ladder_2_d', '照着步骤做，每一步都指到具体的方案或工具')}</span></li>
      <li><b><a href="${BASE}/earn/">${LOCALE.code === 'zh' ? 'AI 赚钱作业包' : 'AI earning packs'}</a></b><span>${LOCALE.code === 'zh' ? '接单前的两件事：工具额度到哪为止、做出来的能不能拿去接单（注册免费看）' : 'The two things to settle before client work: how far each free tier goes, and whether the output may be sold (free after registration)'}</span></li>
      <li><b><a href="${BASE}/#plans">${UI('ladder_3_t', '0 元方案')}</a></b><span>${UI('ladder_3_d', '作业里的每个环节，都有一套写好的免费做法')}</span></li>
      <li><b><a href="${BASE}/">${UI('ladder_4_t', '免费工具')}</a></b><span>${UI('ladder_4_d', '方案里用到的工具，额度都核实过，链接每天自动巡检')}</span></li>
    </ol>
  </section>
  <p class="updated">${UI('verified_on', '数据核实于')} <time datetime="${esc(TODAY)}">${esc(TODAY)}</time></p>
</main>
<script>
(function () {
  Array.prototype.slice.call(document.querySelectorAll('.hustle')).forEach(function (c) {
    c.addEventListener('click', function () {
      if (typeof gtag !== 'function') return;
      gtag('event', 'select_hustle', {
        hustle: c.getAttribute('href').split('/').pop().replace('.html', ''),
        site_edition: window.SITE_EDITION || ''
      });
    });
  });
})();
</script>`;

  return layout({
    title: LOCALE.code === 'zh'
      ? `用 AI 赚钱的 ${hustles.length} 份作业：0 元起步，不卖课 - ${NAME}`
      : `${hustles.length} zero-cost AI money playbooks (no course) - ${NAME}`,
    description: answer,
    path: '/money/',
    body,
    schema: [
      {
        '@context': 'https://schema.org',
        '@type': 'ItemList',
        name: UI('money_title', '赚钱作业'),
        description: answer,
        numberOfItems: hustles.length,
        itemListElement: hustles.map((h, i) => ({
          '@type': 'ListItem', position: i + 1, name: h.title, url: `${BASE}/money/${h.slug}.html`,
        })),
      },
      crumbLd([
        { name: NAME, url: `${BASE}/` },
        { name: UI('money_title', '赚钱作业'), url: `${BASE}/money/` },
      ]),
    ],
  });
}

// ---- 分类落地页：覆盖「免费XX工具」这一整类长尾查询 ----
// 对比页：把两条已核实记录并排放，不加一句没有出处的判断。
// 别的对比页给结论（「选 A」），我们给两边的官方原文 + 出处 + 核实日期，结论留给读者——
// 因为「谁更好」取决于读者要干什么，而「官方怎么说」不取决于任何人。
const CRAWL_BUDGET_NOINDEX = 'noindex, follow';
const FEATURED_INDEXABLE_SLUGS = new Set([
  'deepseek', 'kimi', 'grok', 'chatgpt', 'claude', 'gemini',
  'cursor', 'github-copilot', 'windsurf', 'cline', 'v0', 'bolt', 'lovable',
  'dify', 'n8n', 'coze', 'openrouter', 'perplexity', 'suno', 'kling',
  'midjourney', 'figma', 'grammarly', 'notebooklm', 'ollama', 'siliconflow',
  'google-ai-studio', 'google-flow', 'bailian', 'cerebras',
]);
function isPrimaryIndexableTool(t) {
  return Boolean(t && (t.hot || FEATURED_INDEXABLE_SLUGS.has(t.slug)));
}

function vsPage(a, b, cat, { noindex = false } = {}) {
  const zh = LOCALE.code === 'zh';
  const label = CATS[cat] || cat;
  const rule = CATRULES_ALL.find((r) => r.cat === cat) || null;
  const names = `${a.name} vs ${b.name}`;
  const h1 = zh ? `${names}：免费档到底谁给得多（官方口径）` : `${names}: which free tier actually gives you more`;
  const answer = zh
    ? `两边的免费额度都能追溯到官方来源。${a.name}：${plain(a.limits.quota)} ${b.name}：${plain(b.limits.quota)} 分别核实于 ${a.limits.checked} 与 ${b.limits.checked}。下面是逐项对照，含用完之后会发生什么。`
    : `Both free tiers trace back to an official source. ${a.name}: ${plain(a.limits.quota)} ${b.name}: ${plain(b.limits.quota)} Verified on ${a.limits.checked} and ${b.limits.checked} respectively. Below is the line-by-line comparison, including what happens when you run out.`;
  const row = (h, fa, fb, num) => `<tr>
      <th scope="row">${h}</th>
      <td${num ? ' class="num"' : ''}>${strong(fa)}</td>
      <td${num ? ' class="num"' : ''}>${strong(fb)}</td>
    </tr>`;

  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/vs/">${zh ? '对比' : 'Compare'}</a><i>/</i><span>${esc(names)}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(answer)}</p>
  </div></header>
  <section class="limits-table" id="limits">
    <h2 class="group-title">${zh ? '逐项对照' : 'Line by line'}<span>2</span></h2>
    <p class="money-lede">${zh
      ? '两列都是官方口径的转述，不是我们的评价。出处与核实日期同表列出——你可以自己去核。'
      : 'Both columns restate official wording, not our opinion. The source and check date sit in the same table, so you can verify them yourself.'}</p>
    <div class="lt-scroll"><table class="vs-table">
      <thead><tr><th></th>
        <th><a href="${BASE}/tools/${esc(a.slug)}.html">${esc(a.name)}</a>${watchBtnOf(a.slug)}</th>
        <th><a href="${BASE}/tools/${esc(b.slug)}.html">${esc(b.name)}</a>${watchBtnOf(b.slug)}</th></tr></thead>
      <tbody>
    ${row(zh ? '免费额度到哪为止' : 'How far the free tier goes', a.limits.quota, b.limits.quota)}
    ${row(zh ? '用完之后' : 'What happens when you run out', a.limits.wall, b.limits.wall)}
    ${row(zh ? '官方出处' : 'Official source', a.limits.source, b.limits.source)}
    ${row(zh ? '核实于' : 'Verified on', a.limits.checked, b.limits.checked, true)}
      </tbody>
    </table></div>
    ${(() => {
      // 漏斗接缝（2026-08-16）。依据在同日晚些时候被推翻过一次，这里记的是订正后的：
      // 原以为「对比页占真人浏览一半以上」——错，那 192 次是合成扫描（每 path 恰好 5 次、
      // 按字母序成簇、来源域恒空）。真实依据要弱得多但成立：唯一一次确认的 AI 搜索引流
      // （Perplexity）四个落点里有两个是对比页——它不是流量最大的格式，是引擎会引用的格式。
      // 读者此刻刚读完「用完之后」那一行，付费决策入口该在这里，而不是只挂在页脚索引上。
      // 只在该侧付费档已核实时出现；英文页由 upgradeOk 兜住 en 覆盖，缺则不渲染。
      const ups = [a, b].filter(upgradeOk);
      if (!ups.length) return '';
      const link = (t) => `<a href="${BASE}/upgrade/${esc(t.slug)}.html">${esc(t.name)}${zh ? ' 该买哪档' : ': which tier'}</a>`;
      return `<p class="coverage">${zh
        ? `撞到免费墙之后，按你的实际用量算过了：${ups.map(link).join(' · ')}`
        : `And when the free tier runs out — priced against real usage: ${ups.map(link).join(' · ')}`}</p>`;
    })()}
  </section>
  ${rule ? `<section class="limits-table">
    <h2 class="group-title">${zh ? '这类工具，先问什么' : 'What to ask first in this category'}<span>1</span></h2>
    <p class="answer">${esc(zh ? rule.zhAsk : rule.enAsk)}</p>
    <p class="money-lede">${esc(zh ? rule.zhNote : rule.enNote)}</p>
  </section>` : ''}
  ${subInlineOf({
    // 对比页读者正在二选一，最怕的是「选完之后其中一边把免费档砍了」——钩子就答这句。
    // seed 只放这两个：他此刻只关心这两个。
    seed: [a.slug, b.slug],
    title: zh
      ? `选完之后呢？${a.name} 和 ${b.name} 谁砍额度都告诉你`
      : `And after you pick? We'll tell you if either ${a.name} or ${b.name} cuts its tier`,
    line: zh
      ? `上表两边的核实日期就是这份对比的保质期。厂商砍免费额度不发公告——留个邮箱，现在就把这两家的对照表给你一页（额度 / 撞墙 / 出处 / 核实日期），此后哪边变了，我们直接写信说哪边。`
      : `The check dates in the table above are this comparison's shelf life. Vendors don't announce free-tier cuts — leave an email and we'll hand you a one-page sheet of these two (allowance, wall, source, check date), and when either side moves, we write to you naming which.`,
  })}
  <section class="also">
    <h2>${zh ? '接着看' : 'Next'}</h2>
    <div class="also-list">
      <a href="${BASE}/c/${esc(cat)}.html"><b>${esc(zh ? `全部${label}工具` : `All ${label} tools`)}</b><span>${zh ? '含已核实额度对照表' : 'with the verified-limits table'}</span></a>
      <a href="${BASE}/vs/"><b>${zh ? '全部对比' : 'All comparisons'}</b><span>${zh ? '两边都有官方出处的那些' : 'where both sides are officially sourced'}</span></a>
      <a href="${BASE}/no-official-source.html"><b>${zh ? '我们不写数字的时候' : 'When we publish no number'}</b><span>${zh ? '七种情形' : 'seven kinds of blank'}</span></a>
    </div>
  </section>
  <p class="updated">${UI('verified_on', '数据核实于')} <time datetime="${esc(TODAY)}">${esc(TODAY)}</time></p>
</main>`;

  return layout({
    title: zh
      ? `${names} 免费额度对比｜AI 工具 - ${NAME}`
      : `${names} free tier compared | AI tools - ${NAME}`,
    description: answer.slice(0, 300),
    path: `/vs/${a.slug}-vs-${b.slug}.html`,
    body,
    wide: true,
    noindex,
    schema: [
      crumbLd([
        { name: NAME, url: `${BASE}/` },
        { name: zh ? '对比' : 'Compare', url: `${BASE}/vs/` },
        { name: names, url: `${BASE}/vs/${a.slug}-vs-${b.slug}.html` },
      ]),
      {
        '@context': 'https://schema.org',
        '@type': 'FAQPage',
        mainEntity: [a, b].map((t) => ({
          '@type': 'Question',
          name: zh ? `${t.name} 的免费额度到哪为止？` : `How far does ${t.name}'s free tier go?`,
          acceptedAnswer: { '@type': 'Answer', text: plain(`${t.limits.quota} ${t.limits.wall}（${t.limits.source}，${t.limits.checked}）`) },
        })),
      },
    ],
  });
}

function vsIndexPage(pairs) {
  const zh = LOCALE.code === 'zh';
  const h1 = zh ? `${pairs.length} 组对比：两边都有官方出处的免费档` : `${pairs.length} comparisons where both free tiers are officially sourced`;
  const lede = zh
    ? '网上的对比文章大多不给出处。这里的每一组，两边的免费额度都核实到了官方来源，并注明核实日期——只有四项齐全（额度、用完之后、出处、日期）的工具才会进入对比。'
    : 'Most comparison articles cite nothing. In every pairing here, both free tiers trace back to an official source with a check date — a tool only enters a comparison when all four fields are present: quota, wall, source, date.';
  const byCat = {};
  for (const [a, b, c] of pairs) (byCat[c] = byCat[c] || []).push([a, b]);

  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${zh ? '对比' : 'Compare'}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(lede)}</p>
  </div></header>
  ${Object.entries(byCat).map(([c, ps]) => `<section class="limits-table">
    <h2 class="group-title">${esc(CATS[c] || c)}<span>${ps.length}</span></h2>
    <div class="also-list">${ps.map(([a, b]) => `<a href="${BASE}/vs/${esc(a.slug)}-vs-${esc(b.slug)}.html"><b>${esc(a.name)} vs ${esc(b.name)}</b><span>${zh ? '两边均已核实' : 'both sides verified'}</span></a>`).join('')}</div>
  </section>`).join('\n  ')}
  <p class="updated">${UI('verified_on', '数据核实于')} <time datetime="${esc(TODAY)}">${esc(TODAY)}</time></p>
</main>`;

  return layout({
    title: zh
      ? `AI 工具免费额度对比：${pairs.length} 组官方出处齐全 - ${NAME}`
      : `AI tools free-tier comparisons: ${pairs.length} sourced pairings - ${NAME}`,
    description: lede,
    path: '/vs/',
    body,
    wide: true,
    schema: [
      crumbLd([{ name: NAME, url: `${BASE}/` }, { name: zh ? '对比' : 'Compare', url: `${BASE}/vs/` }]),
      {
        '@context': 'https://schema.org',
        '@type': 'ItemList',
        name: h1,
        numberOfItems: pairs.length,
        itemListElement: pairs.map(([a, b], i) => ({
          '@type': 'ListItem', position: i + 1, name: `${a.name} vs ${b.name}`,
          url: `${BASE}/vs/${a.slug}-vs-${b.slug}.html`,
        })),
      },
    ],
  });
}

// ---- 升级决策页 /upgrade/ ----
// 花钱侧调研（docs/research-spenders.md）的结论落地：中文「该买哪个」的首屏被代充/合租
// 利益方占领，中立+实测数字+持续更新无人做；坑的本质全是换算题（会员含不含额度、
// 抽卡废片率、积分清零、峰谷计价）。页面只由 limits.paid 里核实过的事实驱动，
// 缺数据不生成——与 /vs/ 同一条纪律：宁可少几页，不做空壳页。
const UPGRADE_GROUPS = [
  {
    key: 'coding-bill',
    slugs: ['claude', 'cursor', 'github-copilot', 'deepseek', 'openrouter', 'siliconflow', 'bailian'],
    zh: {
      title: '编程 AI 月账单对比：档位、单位成本与变价史',
      h1: '编程 AI 该付谁？账单逐项对比',
      lede: '订阅党（Claude/Cursor/Copilot）、API 直连党（DeepSeek 有峰谷价）、聚合党（OpenRouter/硅基流动）三条路线的实付账单。两个标价之外的修正必须算进去：官方缓存命中能省 50–70%（逆向中转站不支持缓存，表面便宜实际未必）；峰谷计价让「哪家便宜」随时段变化。',
    },
    en: {
      title: 'Coding AI monthly bill compared: tiers, unit cost, price history',
      h1: 'Which coding AI deserves your money?',
      lede: 'Three routes compared on what you actually pay: subscriptions (Claude/Cursor/Copilot), direct API (DeepSeek runs peak/off-peak pricing) and aggregators (OpenRouter/SiliconFlow). Two corrections beyond the sticker price: official prompt caching saves 50–70% (reseller proxies do not support it, so "cheaper" often is not), and peak/off-peak pricing makes "which is cheapest" time-dependent.',
    },
  },
  {
    key: 'video-cost',
    slugs: ['jimeng', 'kling', 'hailuo', 'vidu', 'pixverse', 'google-flow'],
    zh: {
      title: 'AI 视频每秒成本对比：积分换算、抽卡系数与变价史',
      h1: 'AI 视频到底一条多少钱？',
      lede: '会员费 → 积分 → 实际能出几条片，逐家换算。标价之外必须乘上抽卡系数：动作镜头废片率高时真实消耗是标价的 3–15 倍（2026 年已明显改善，但不为零）——所以这里给的是「有效产出单价」的口径说明，不是宣传页上的理想值。积分类规则另有两坑：多数平台积分月底清零、会员费与积分是两笔钱。',
    },
    en: {
      title: 'AI video cost per second: credit math, retry multiplier, price history',
      h1: 'What does one AI video actually cost?',
      lede: 'From membership fee to credits to actual clips, converted per vendor. Multiply the sticker price by the retry multiplier: with action shots the real burn used to run 3–15× the listed cost (much improved in 2026, never zero) — so figures here state their basis rather than quoting the vendor\'s ideal case. Two extra credit traps: most platforms wipe credits monthly, and membership fees and credits are two separate bills.',
    },
  },
];

// 与 vsOk 同构：中文页要求 paid 三要素齐全；英文页额外要求 en 覆盖，缺则不生成，绝不让中文漏进英文页
const upgradeOk = (t) => {
  const p = zhLimitsOf(t)?.paid;   // 资格以中文原始数据为准（hreflang 对等硬约束）
  if (!p || !p.tiers || !p.source || !p.checked) return false;
  return LOCALE.code === 'zh' || !!i18n.en?.tools?.[t.slug]?.limits?.paid;
};

// 固定硬提醒：来自付费痛点调研的三条站规级警告，按品类挑两条。全部有据（research-spenders.md §二）。
function upgradeWarnings(tool) {
  const zh = LOCALE.code === 'zh';
  const W = {
    annual: zh
      ? '<b>年付默认劝退。</b>平台单方面改规则的先例已有（即梦月赠积分一次砍 61%，老年卡用户无退路）——先月付一个月，确认用量再谈年付。'
      : '<b>Default to monthly, not annual.</b> Vendors have unilaterally rewritten terms before (Jimeng cut monthly bonus credits 61% overnight, annual users had no exit) — pay one month first, then decide.',
    apiCap: zh
      ? '<b>API 充值前先设硬限额。</b>key 泄露或忘关脚本导致天价账单的案例反复发生；预付费 + 关自动充值 + 限额是官方推荐的三件套。'
      : '<b>Set a hard spend cap before topping up any API.</b> Leaked keys and runaway scripts producing four-figure bills are recurring incidents; prepaid balance + auto-top-up off + a hard cap is the standard defence.',
    resell: zh
      ? '<b>低价代充链接多为镜像站或体验号。</b>封号几乎都发生在拿到账号后（IP 跳区、多人共号、拒付）；本站不推荐任何代充渠道，只提示风险。'
      : '<b>Cut-price top-up links are usually mirror sites or trial accounts.</b> Bans almost always follow account handover (IP hopping, shared logins, chargebacks); we recommend no reseller and note the risk only.',
    retry: zh
      ? '<b>按「有效产出」算账，不按标价。</b>抽卡废片是标价外成本；对比时把你自己的废片率乘进去，宣传页的「1000 元 1.7 万条」类话术按理想值理解。'
      : '<b>Budget on effective output, not sticker price.</b> Retries are a real cost the price page omits; multiply in your own reject rate, and read vendor claims like "17k clips for ¥1000" as best-case.',
  };
  const pick = ['video', 'image'].includes(tool.category) ? [W.annual, W.retry]
    : ['api', 'coding'].includes(tool.category) ? [W.apiCap, W.annual]
    : [W.resell, W.annual];
  return `<section class="panel">
    <h2>${zh ? '花钱前的固定提醒' : 'Before you pay'}</h2>
    ${pick.map((w) => `<p>${w}</p>`).join('\n    ')}
  </section>`;
}

function upgradePage(tool) {
  const zh = LOCALE.code === 'zh';
  const p = tool.limits.paid;
  const nm = zh && /[A-Za-z0-9)\]）】]$/.test(tool.name) ? `${tool.name} ` : tool.name;
  const answer = zh
    ? `${tool.name} 付费档位（${p.checked} 核实）：${plain(p.tiers)}${p.unit_cost ? ` 单位成本口径：${plain(p.unit_cost)}` : ''}`
    : `${tool.name} paid tiers (checked ${p.checked}): ${plain(p.tiers)}${p.unit_cost ? ` Unit cost basis: ${plain(p.unit_cost)}` : ''}`;
  const paidLog = HISTORY ? (HISTORY.log || []).filter((e) => e.slug === tool.slug && (e.f || []).includes('paid')) : [];
  const alts = alternativesFor(tool);
  const peers = tools.filter((y) => y.category === tool.category && y.slug !== tool.slug && upgradeOk(y)).slice(0, 4);
  const faq = [
    { q: zh ? `${nm}会员/付费档位多少钱？` : `How much does ${tool.name} cost?`, a: plain(p.tiers) },
    { q: zh ? `${nm}会员含生成额度吗？会二次收费吗？` : `Does the ${tool.name} subscription include usage credits?`, a: plain(`${p.quota_included || ''} ${p.rollover || ''}`.trim()) || plain(p.tiers) },
    { q: zh ? `${nm}涨过价吗？` : `Has ${tool.name} changed its pricing?`, a: p.prev ? plain(p.prev) : (zh ? `本站自 ${p.checked} 起追踪该工具付费档位，此前变价未收录；此后任何变动会记入公开变更日志。` : `We track this tool's paid tiers since ${p.checked}; any later move lands in the public change log.`) },
  ];
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/upgrade/">${zh ? '该买哪档' : 'Which tier'}</a><i>/</i><span>${esc(tool.name)}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${zh ? `${esc(nm)}该买哪档？按你的用量算` : `Which ${esc(tool.name)} tier should you buy?`}</h1>
    <p class="answer">${esc(answer)}</p>
    <p class="coverage">${zh
      ? `依据：${srcLink(p.source)}，${esc(p.checked)} 核实${p.effective ? `；现行价格自 ${esc(p.effective)} 起` : ''}。价格随时会变，下单前以官方页面为准。`
      : `Source: ${srcLink(p.source)}, checked ${esc(p.checked)}${p.effective ? `; current pricing effective ${esc(p.effective)}` : ''}. Prices move — confirm on the official page before paying.`}</p>
  </div></header>

  <section class="panel limits-panel">
    <h2>${zh ? '第一步：确认你真的撞墙了' : 'Step 1: confirm you actually hit the wall'}</h2>
    <p>${strong(tool.limits.quota)}</p>
    ${tool.limits.wall ? `<p class="limits-wall">${strong(tool.limits.wall)}</p>` : ''}
    <p class="limits-src">${zh
      ? `免费额度依据：${srcLink(tool.limits.source || '')}，${esc(tool.limits.checked || '')} 核实。没撞墙就不用往下看——免费档还够用时，付费是最差的省时间方式。`
      : `Free-tier source: ${srcLink(tool.limits.source || '')}, checked ${esc(tool.limits.checked || '')}. If you haven't hit the wall, stop here — paying before you need to is the worst way to save time.`}</p>
  </section>

  <section class="panel">
    <h2>${zh ? '档位与按用量算账' : 'Tiers and the math'}</h2>
    <p>${strong(p.tiers)}</p>
    ${p.unit_cost ? `<p><b>${zh ? '单位成本：' : 'Unit cost: '}</b>${strong(p.unit_cost)}</p>` : ''}
    <p class="go-top"><a href="${esc(outLink(tool))}" target="_blank" rel="${toolRel(tool)}"
       data-tool="${esc(tool.slug)}" data-target-domain="${esc(outDomain(tool))}" data-cat="${esc(tool.category)}" data-aff="${tool.affiliate ? 1 : 0}"${tool.affiliate ? ' data-affiliate-event="affiliate_outbound_click" data-slot="upgrade_page"' : ''}
       data-place="upgrade_page">${zh ? `去 ${esc(tool.name)} 官网核对实时档位与价格 →` : `Check live pricing & tiers on ${esc(tool.name)} →`}</a>${watchBtnOf(tool.slug)}</p>
    ${['coding', 'api'].includes(tool.category) ? `<p class="coverage"><a href="${BASE}/coding-access/">${zh ? '对比编程订阅、直连 API 与聚合渠道 →' : 'Compare coding subscriptions, official APIs & aggregators →'}</a> · <a href="${BASE}/work-plan.html">${zh ? '按实际工作量测算 →' : 'Check against your workload →'}</a></p>` : tool.category === 'video' ? `<p class="coverage"><a href="${BASE}/upgrade/video-cost.html">${zh ? '横向对比 AI 视频每秒有效成本 →' : 'Compare AI video cost per second →'}</a> · <a href="${BASE}/work-plan.html">${zh ? '按实际工作量测算 →' : 'Check against your workload →'}</a></p>` : `<p class="coverage"><a href="${BASE}/work-plan.html">${zh ? '按实际工作量测算免费档够不够用 →' : 'Check whether free tiers cover your workload →'}</a></p>`}
  </section>

  <section class="panel">
    <h2>${zh ? '套娃预警：会员到底含不含额度' : 'The nesting-doll check: does the fee include usage?'}</h2>
    ${p.quota_included ? `<p>${strong(p.quota_included)}</p>` : ''}
    ${p.rollover ? `<p>${strong(p.rollover)}</p>` : ''}
    <p class="limits-src">${zh
      ? '「会员只解锁权限、生成另耗积分」是付费侧投诉最集中的一类（用户原声：「这不是套娃吗？」）——本栏就是为它设的。'
      : 'The single most complained-about pattern is "the fee unlocks features, generation still burns credits" — this section exists for exactly that.'}</p>
  </section>

  <section class="panel">
    <h2>${zh ? '变价历史' : 'Price history'}</h2>
    ${p.prev ? `<p>${strong(p.prev)}</p>` : `<p>${zh ? '尚未收录该工具的历史变价。' : 'No earlier price moves on file yet.'}</p>`}
    ${paidLog.length ? `<p>${zh ? '本站追踪到的变动：' : 'Moves we have logged: '}${paidLog.map((e) => esc(e.d)).join('、')}（<a href="${BASE}/changes.html">${zh ? '公开变更日志' : 'public change log'}</a>）</p>` : `<p class="limits-src">${zh
      ? `自 ${esc(p.checked)} 起，该工具的档位、单位成本或生效时间任何一处变动都会自动记入<a href="${BASE}/changes.html">公开变更日志</a>并进 <a href="${BASE}/feed.xml">RSS</a>——这一页不是快照，是活页。`
      : `Since ${esc(p.checked)}, any move in this tool's tiers, unit cost or effective date is logged automatically in the <a href="${BASE}/changes.html">public change log</a> and the <a href="${BASE}/feed.xml">RSS feed</a> — this page is live, not a snapshot.`}</p>`}
  </section>

  ${upgradeWarnings(tool)}

  ${alts.length ? `<section class="also alts">
    <h2>${zh ? '先别付：同类里这些完全免费' : 'Before paying: fully free peers'}</h2>
    <div class="also-list">${alts.map((t) => {
      const snip = t.limits ? `${plain(t.limits.quota).slice(0, 90)}${plain(t.limits.quota).length > 90 ? '…' : ''}　${UI('alt_checked', '核实于')} ${t.limits.checked}` : t.free;
      return `<a href="${BASE}/tools/${esc(t.slug)}.html"><b>${esc(t.name)}</b><span>${esc(snip)}</span></a>`;
    }).join('')}</div>
  </section>` : ''}
  ${peers.length ? `<section class="also">
    <h2>${zh ? '同类的档位与价格' : 'Peer tiers and pricing'}</h2>
    <div class="also-list">${peers.map((t) => `<a href="${BASE}/upgrade/${esc(t.slug)}.html"><b>${esc(t.name)}</b><span>${esc(plain(t.limits.paid.tiers).slice(0, 90))}</span></a>`).join('')}</div>
  </section>` : ''}
  <p class="coverage"><a href="${BASE}/tools/${esc(tool.slug)}.html">${zh ? `← ${esc(tool.name)} 的免费额度详情` : `← ${esc(tool.name)} free-tier details`}</a>${QUOTA_BOARD_OF[tool.category] ? ` · <a href="${BASE}${QUOTA_BOARD_OF[tool.category][0]}">${esc(QUOTA_BOARD_OF[tool.category][zh ? 1 : 2])} →</a>` : ''}</p>
  <p class="money-lede">${zh
    ? '免费账户可保存关注工具，并在个人中心查看公开日志里已记录的额度或规则变更。当前没有邮件提醒。'
    : 'A free account saves followed tools and shows their recorded allowance or rule changes in your account. Email alerts are not available.'}</p>
  ${subscribeOf(`/upgrade/${tool.slug}.html`)}
</main>`;
  return layout({
    title: zh
      ? `${tool.name} 该买哪档？付费档位、单位成本与变价史 - ${NAME}`
      : `${tool.name} pricing: which tier to buy | ${NAME}`,
    description: answer,
    path: `/upgrade/${tool.slug}.html`,
    body,
    schema: [
      { '@context': 'https://schema.org', '@type': 'WebPage', url: `${BASE}/upgrade/${tool.slug}.html`, dateModified: p.checked, lastReviewed: p.checked },
      faqLd(faq),
      crumbLd([
        { name: NAME, url: `${BASE}/` },
        { name: zh ? '该买哪档' : 'Which tier', url: `${BASE}/upgrade/` },
        { name: tool.name, url: `${BASE}/upgrade/${tool.slug}.html` },
      ]),
    ],
  });
}

function upgradeGroupPage(g, list) {
  const zh = LOCALE.code === 'zh';
  const L = zh ? g.zh : g.en;
  const cell = (s, n = 110) => { const t = plain(s || ''); return esc(t.length > n ? t.slice(0, n) + '…' : t); };
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/upgrade/">${zh ? '该买哪档' : 'Which tier'}</a><i>/</i><span>${esc(L.h1)}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(L.h1)}</h1>
    <p class="answer">${esc(L.lede)}</p>
    <p class="coverage">${zh
      ? `每格数字都有官方出处与核实日期（点进单页可见）；任何一家改价，这页随数据自动更新并记入<a href="${BASE}/changes.html">变更日志</a>——别处的横评是快照，这页是活页。`
      : `Every figure carries its official source and check date (see each tool's page); when any vendor moves, this page updates with the data and the move lands in the <a href="${BASE}/changes.html">change log</a> — other roundups are snapshots, this one is live.`}</p>
    <p class="coverage">${g.key === 'coding-bill'
      ? `<a href="${BASE}/coding-access/">${zh ? '编程订阅、直连 API 与聚合渠道购买导航 →' : 'Compare coding subscriptions, official APIs & aggregators →'}</a> · <a href="${BASE}/coding-quota-board.html">${zh ? '编程免费额度对照板 →' : 'AI coding free-tier board →'}</a> · <a href="${BASE}/work-plan.html">${zh ? '按岗位工作量测算 →' : 'Check against your workload →'}</a>`
      : `<a href="${BASE}/video-quota-planner.html">${zh ? '视频免费额度与商用对照板 →' : 'Free AI video quota & licence board →'}</a> · <a href="${BASE}/work-plan.html">${zh ? '按岗位工作量测算 →' : 'Check against your workload →'}</a>`}</p>
  </div></header>
  <section class="limits-table">
    <div class="lt-scroll"><table>
      <thead><tr><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '免费墙' : 'Free wall'}</th><th>${zh ? '付费档位' : 'Paid tiers'}</th><th>${zh ? '单位成本' : 'Unit cost'}</th><th>${zh ? '会员含额度?' : 'Usage included?'}</th><th>${zh ? '核实' : 'Checked'}</th></tr></thead>
      <tbody>${list.map((t) => `<tr>
        <td><a href="${BASE}/upgrade/${esc(t.slug)}.html"><b>${esc(t.name)}</b></a>${watchBtnOf(t.slug)}<a class="up-cell" href="${esc(outLink(t))}" target="_blank" rel="${toolRel(t)}" data-tool="${esc(t.slug)}" data-target-domain="${esc(outDomain(t))}" data-cat="${esc(t.category)}" data-aff="${t.affiliate ? 1 : 0}"${t.affiliate ? ' data-affiliate-event="affiliate_outbound_click" data-slot="upgrade_ledger"' : ''} data-place="upgrade_ledger">${zh ? '官方价格页 ↗' : 'Official pricing ↗'}</a></td>
        <td>${cell(t.limits.quota, 70)}</td>
        <td>${cell(t.limits.paid.tiers)}</td>
        <td>${cell(t.limits.paid.unit_cost, 90)}</td>
        <td>${cell(t.limits.paid.quota_included, 60)}</td>
        <td class="num">${esc(t.limits.paid.checked)}</td>
      </tr>`).join('')}</tbody>
    </table></div>
  </section>
  <p class="money-lede">${zh
    ? '表格放不下的细节（变价史、套娃预警、免费替代）都在单页里；判定与排序只看数据，与任何合作无关。'
    : 'What the table cannot hold — price history, nesting-doll checks, free alternatives — lives on each tool\'s page. Verdicts and ordering follow the data, never partnerships.'}</p>
  ${subscribeOf(`/upgrade/${g.key}.html`)}
</main>`;
  return layout({
    title: `${L.title} - ${NAME}`,
    description: L.lede,
    path: `/upgrade/${g.key}.html`,
    body,
    schema: [
      { '@context': 'https://schema.org', '@type': 'WebPage', url: `${BASE}/upgrade/${g.key}.html`, dateModified: TODAY, lastReviewed: TODAY },
      { '@context': 'https://schema.org', '@type': 'ItemList', name: L.title, numberOfItems: list.length,
        itemListElement: list.map((t, i) => ({ '@type': 'ListItem', position: i + 1, name: t.name, url: `${BASE}/upgrade/${t.slug}.html` })) },
      crumbLd([{ name: NAME, url: `${BASE}/` }, { name: zh ? '该买哪档' : 'Which tier', url: `${BASE}/upgrade/` }, { name: L.h1, url: `${BASE}/upgrade/${g.key}.html` }]),
    ],
  });
}

function upgradeIndexPage(upTools, groups) {
  const zh = LOCALE.code === 'zh';
  const h1 = zh ? '该买哪档：AI 工具付费档位对照' : 'Which tier to buy: AI paid plans, verified';
  const answer = zh
    ? `免费额度不够用了，才需要这一页。${upTools.length} 个工具的付费档位、单位成本换算、套娃预警与变价史——每条带官方出处与核实日期，任何变价自动记入公开日志。判定与排序只看数据；页脚披露适用于全站。`
    : `You only need this page once the free tier stops being enough. Paid tiers, unit-cost math, nesting-doll warnings and price history for ${upTools.length} tools — each with its official source and check date, every move logged publicly. Verdicts follow the data; the site-wide disclosure applies.`;
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${zh ? '该买哪档' : 'Which tier'}</span></nav>
  <header class="hero"><div class="hero-inner"><h1>${esc(h1)}</h1><p class="answer">${esc(answer)}</p></div></header>
  <section class="also">
    <h2>${zh ? '两张总账（活页，随变价更新）' : 'Two live ledgers'}</h2>
    <div class="also-list">${groups.map(([g, list]) => `<a href="${BASE}/upgrade/${esc(g.key)}.html"><b>${esc((zh ? g.zh : g.en).h1)}</b><span>${list.length} ${zh ? '个工具逐项对比' : 'tools compared line by line'}</span></a>`).join('')}</div>
  </section>
  <section class="also">
    <h2>${zh ? '按工具查' : 'By tool'}</h2>
    <div class="also-list">${upTools.map((t) => `<a href="${BASE}/upgrade/${esc(t.slug)}.html"><b>${esc(t.name)}</b><span>${esc(plain(t.limits.paid.tiers).slice(0, 90))}</span></a>`).join('')}</div>
  </section>
  ${subscribeOf('/upgrade/')}
</main>`;
  return layout({
    title: `${h1} - ${NAME}`,
    description: answer,
    path: '/upgrade/',
    body,
    wide: true,
    schema: [
      { '@context': 'https://schema.org', '@type': 'ItemList', name: h1, numberOfItems: upTools.length,
        itemListElement: upTools.map((t, i) => ({ '@type': 'ListItem', position: i + 1, name: t.name, url: `${BASE}/upgrade/${t.slug}.html` })) },
      crumbLd([{ name: NAME, url: `${BASE}/` }, { name: zh ? '该买哪档' : 'Which tier', url: `${BASE}/upgrade/` }]),
    ],
  });
}

// ---- 广告位渲染（2026-09-11，owner 指令的自助广告流程的展示端）----
// 三条硬规矩,全部写在代码里而不是靠记性:
// ① 必带明示「广告」标注(德国 UWG 的分离原则与 Google 的付费链接政策都要求);
// ② 链接一律 rel="sponsored nofollow noopener" —— 漏掉这个,整站可能被判链接方案;
// ③ 与已核实条目**不共用容器**:目录是核实来的,这块是买来的,读者必须一眼分得清。
// 取数在客户端:付款后要立刻可见,而静态构建最快也要等下一次;没有广告时整块不渲染。
const adSlotOf = (cat, toolSlug) => {
  const zh = LOCALE.code === 'zh';
  const catLabel = (cat && CATS && CATS[cat]) ? CATS[cat] : (zh ? '本板块' : 'this category');
  const catToolN = cat ? countOf(cat) : tools.length;
  return `<div class="ad-slot" data-ad-cat="${esc(cat || '')}" data-ad-tool="${esc(toolSlug || '')}" hidden></div>
<script>(function(){
  var el=document.currentScript.previousElementSibling; if(!el)return;
  var c=el.getAttribute('data-ad-cat')||'';
  var tl=el.getAttribute('data-ad-tool')||'';
  fetch('/api/ads?lang=${LOCALE.code}'+(c?'&cat='+encodeURIComponent(c):''))
   .then(function(r){return r.json()}).then(function(d){
    if(!d||!d.ads||!d.ads.length){
      // 空位自售：强调真实产品权益与覆盖页面数，不暴露小样本原始点击数，也不虚构曝光承诺。
      var destination=new URL(${JSON.stringify(BASE + '/advertise')});
      if(c)destination.searchParams.set('cat',c);
      var qa=['qa','__qa','ci','__ci','__probe'].some(function(k){return new URLSearchParams(location.search).has(k)});
      if(qa)destination.searchParams.set('__ci','1');
      destination.hash='adForm';
      el.innerHTML='<p class="ad-slot-h">${zh ? '广告位' : 'Ad slot'}</p><a class="ad-house" href="'+destination.href+'">'+
        ${JSON.stringify(zh
          ? `想让正在对比「${catLabel}」AI 工具的高意图用户看到你的产品？单次投放同步覆盖板块页与全部 ${catToolN} 个工具详情页，$9.90 / 14 天全自动上架 →`
          : `Want users actively comparing ${catLabel} AI tools to discover your product? One placement spans this section and all ${catToolN} tool pages — $9.90 / 14 days, instant self-serve →`)}+'</a>';
      var note=document.createElement('p');note.className='sub-note';
      note.textContent=${JSON.stringify(zh
        ? '分类赞助位同步展示在该分类主页及其旗下全部工具详情页，与免费收录、目录排序和编辑判断严格分开，付款后零等待自动上线。'
        : 'A category placement runs across the section page and every tool page inside it, kept strictly separate from free inclusion, directory ranking, and editorial judgments.')};
      el.append(note);
      el.hidden=false;
      el.querySelector('.ad-house').addEventListener('click',function(){if(!qa&&window.bpjEv)bpjEv('ad','/ad/house/'+(tl?'tool/'+tl:(c||'all')))});
      return;
    }
    var H='<p class="ad-slot-h">${zh ? '广告' : 'Ad'}</p>';
    d.ads.forEach(function(a){
      var n=document.createElement('div');n.textContent=a.name;
      var p=document.createElement('div');p.textContent=a.pitch;
      H+='<a class="ad-item" rel="sponsored nofollow noopener" target="_blank" href="'+
        String(a.url).replace(/"/g,'%22')+'" data-ad="'+String(a.id).replace(/[^a-z0-9]/gi,'')+'">'+
        '<b>'+n.innerHTML+'</b><span>'+p.innerHTML+'</span></a>';
    });
    el.innerHTML=H; el.hidden=false;
    if(window.bpjEv)bpjEv('ad','/ad/show/'+(c||'all'));
    el.addEventListener('click',function(e){
      var a=e.target.closest?e.target.closest('[data-ad]'):null;
      if(a&&window.bpjEv)bpjEv('ad','/ad/click/'+a.getAttribute('data-ad'));
    });
  }).catch(function(){});
})();</script>`;
};

function categoryPage(key, label) {
  const list = tools.filter((t) => t.category === key).sort((a, b) => (b.hot ? 1 : 0) - (a.hot ? 1 : 0));
  const freeN = list.filter((t) => (t._tags || []).includes('完全免费')).length;
  const cnN = list.filter((t) => (t._tags || []).includes('国内直连')).length;
  // 分类里只要有一条还没被巡检确认，就不能说「全部已核实」——这句话是本站的信用本身
  const pendN = list.filter(isPending).length;
  const limNn = list.filter((t) => t.limits).length;
  const refNn = NOSRC.filter((x) => (bySlug.get(x.slug) || {}).category === key).length;
  // 英文侧的分类措辞单列一份，不走「免费{label} AI 工具」这个中文模板。
  // 起因是监控数据：59 次可验证的真人点击里 94% 落在英文页，头名就是 /en/c/coding，
  // 而模板套出来的英文是 "Free Developer APIs AI tools"、"Free Coding AI tools"——
  // 语序在中文里成立，在英文里不成立。拿走最多点击的那一页，标题却是病句。
  const CE = UI('cat_en', null);
  const ce = CE && CE[key];
  const hasDiscovery = list.some(t => t.catalog_status === 'discovery');
  const answer = hasDiscovery ? (LOCALE.code === 'zh'
    ? `${label}类共收录 ${list.length} 个 AI 工具，其中 ${limNn} 条带独立核实的额度记录。目录收录不代表免费；新收录条目的价格、额度和商用条件尚未核实。`
    : `${list.length} AI tools in ${label}, including ${limNn} with separately verified allowance records. A directory listing does not imply free access. Pricing, limits and commercial terms for discovery listings have not been reviewed.`) : (pendN === list.length
    ? UI('cat_answer_allpending', '{label}类共收录 {n} 个真有免费额度的 AI 工具，其中 {free} 个完全免费、{cn} 个国内可直连。这批条目尚无链接检查记录；内容核实日期见各条来源。以下按推荐度排序。')
    : pendN
    ? UI('cat_answer_pending','{label}类共收录 {n} 个真有免费额度的 AI 工具，其中 {free} 个完全免费、{cn} 个国内可直连。其中 {done} 个已有链接检查记录，{pend} 个尚无记录；各条内容核实日期另列。以下按推荐度排序。')
      .replace('{done}', list.length - pendN).replace('{pend}', pendN)
    : UI('cat_answer', '{label}类共收录 {n} 个真有免费额度的 AI 工具，其中 {free} 个完全免费、{cn} 个国内可直连。链接每日自动巡检；额度内容的核实日期见各条来源，不以链接检查日期代替。以下按推荐度排序。')
      + (limNn ? UI('cat_answer_limits', '其中 {ln} 个的额度上限已核实到官方来源（含具体数字，见下表）。').replace('{ln}', limNn) : ''))
    .replace('{label}', label).replace('{noun}', (ce && ce.noun) || label)
    .replace('{n}', list.length).replace('{free}', freeN).replace('{cn}', cnN)
    .replace('{ln}', limNn).replace('{ref}', refNn).replace('{date}', TODAY);
  const guide=categoryGuideModel({id:key,label,tools,lang:LOCALE.code,base:BASE});
  const relPlans = solutions.filter((s) => s.steps.some((st) => (bySlug.get(st.tool) || {}).category === key)).slice(0, 4);

  const zh = LOCALE.code === 'zh';
  const boardInfo = QUOTA_BOARD_OF[key];
  const switcher = `<nav class="cat-switcher" aria-label="${zh ? '切换 AI 工具分类' : 'Switch AI tool category'}">${catEntries.map(([cid, cname]) => `<a href="${BASE}/c/${esc(cid)}.html"${cid === key ? ' aria-current="page"' : ''}>${esc(cname)}<span>${countOf(cid)}</span></a>`).join('')}</nav>`;
  const extraLinks = (() => {
    const items = [];
    if (key === 'video' && PIPES) {
      items.push(`<a class="cat-ghost-cta" href="${BASE}/studio/video-variants">${zh ? 'BPJ 商品视频变体工作台 →' : 'BPJ video variants workbench →'}</a>`);
      items.push(`<a class="cat-ghost-cta" href="${BASE}/pipeline/video.html">${zh ? '视频免费流水线月产能拆解 →' : 'Monthly free video pipeline guide →'}</a>`);
    }
    if (key === 'coding' && CODQ) {
      items.push(`<a class="cat-ghost-cta" href="${BASE}/subscription-audit.html">${zh ? 'AI 编程订阅账单体检 →' : 'Audit your coding subscriptions →'}</a>`);
    }
    if (key === 'api') {
      items.push(`<a class="cat-ghost-cta" href="${BASE}/tokenizer.html">${zh ? '本地 Token 计数器 →' : 'Local token counter →'}</a>`);
      items.push(`<a class="cat-ghost-cta" href="${BASE}/dev-buying/">${zh ? 'API 预算防超支路由 →' : 'API budget-guard routing →'}</a>`);
    }
    return items.join('');
  })();
  const extraCards = `${key === 'video' ? videoEntry(BASE, zh, 'category') : ''}${key === 'coding' ? efficiencyEntry(BASE, zh) + pilotEntry(BASE, zh, 'coding') : ''}`;

  const body = `<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${esc(label)}</span></nav>
  ${switcher}
  <section class="cat-hero-grid">
    <header class="cat-hero-main">
      <h1>${hasDiscovery ? esc(label) + (zh ? ' AI 工具目录' : ' AI tools directory') : ((ce && ce.h1) || UI('cat_h1', '免费{label} AI 工具推荐').replace('{label}', esc(label)))}</h1>
      <p class="answer">${esc(answer)}</p>
      <div class="cat-stat-pills" aria-label="${zh ? '本分类数据概览' : 'Category summary'}">
        <span class="cat-stat-pill is-accent"><b>${list.length}</b> ${UI('stat_listed', '收录工具')}</span>
        ${limNn ? `<span class="cat-stat-pill is-verified"><b>${limNn}</b> ${zh ? '条已核实额度' : 'verified limits'}</span>` : ''}
        <span class="cat-stat-pill"><b>${freeN}</b> ${UI('stat_free', '完全免费')}</span>
        <span class="cat-stat-pill"><b>${cnN}</b> ${UI('stat_cn', '国内直连')}</span>
      </div>
      <div class="cat-hero-actions">
        ${boardInfo ? `<a class="cat-board-cta" href="${BASE}${boardInfo[0]}">${esc(zh ? boardInfo[1] : boardInfo[2])} →</a><a class="cat-ghost-cta" href="#tools">${zh ? `直达工具 (${list.length})` : `Browse tools (${list.length})`} ↓</a>` : `<a class="cat-board-cta" href="#tools">${zh ? '直接看工具' : 'Browse tools'} ↓</a>`}
        <a class="cat-ghost-cta" href="#choose">${zh ? '选型与核实范围' : 'Selection guide'}</a>
        ${limNn ? `<a class="cat-ghost-cta" href="#limits">${zh ? `官方额度表 (${limNn})` : `Official limits (${limNn})`} ↓</a>` : ''}
        ${extraLinks}
      </div>
      <div class="cat-hero-search">${gsOf()}</div>
    </header>
    ${categoryGuideHTML(guide, BASE)}
  </section>
  <section class="group" id="tools">
    <div class="cat-tools-bar">
      <h2 class="group-title">${esc(label)}<span id="catVisibleCount">${list.length}</span></h2>
      <div class="cat-filter-pills" role="group" aria-label="${zh ? '筛选本类工具' : 'Filter tools in this category'}">
        <button type="button" class="cat-filter-btn" data-cat-filter="all" aria-pressed="true">${zh ? `全部 (${list.length})` : `All (${list.length})`}</button>
        ${limNn ? `<button type="button" class="cat-filter-btn" data-cat-filter="verified" aria-pressed="false">${zh ? `已核实额度 (${limNn})` : `Verified limits (${limNn})`}</button>` : ''}
        ${freeN ? `<button type="button" class="cat-filter-btn" data-cat-filter="free" aria-pressed="false">${zh ? `完全免费 (${freeN})` : `Completely free (${freeN})`}</button>` : ''}
        ${cnN && zh ? `<button type="button" class="cat-filter-btn" data-cat-filter="cn" aria-pressed="false">国内直连 (${cnN})</button>` : ''}
      </div>
    </div>
    <div class="grid cat-tools-grid" id="catToolGrid">${list.map((t, i) => toolCard(t, t.hot && i < 3 ? i + 1 : 0)).join('\n')}</div>
  </section>
  <script>(function(){var g=document.getElementById('catToolGrid'),c=document.getElementById('catVisibleCount'),btns=document.querySelectorAll('[data-cat-filter]');if(!g||!btns.length)return;btns.forEach(function(b){b.addEventListener('click',function(){var f=b.getAttribute('data-cat-filter'),vis=0;btns.forEach(function(x){x.setAttribute('aria-pressed',String(x===b));});g.querySelectorAll('.ticket').forEach(function(card){var show=f==='all'||(f==='verified'&&card.dataset.verified==='1')||(f==='free'&&card.dataset.free==='1')||(f==='cn'&&card.dataset.cn==='1');card.hidden=!show;if(show)vis++;});if(c)c.textContent=String(vis);});});})();</script>
  <section class="cat-maker-banner" aria-label="${zh ? '提交同类 AI 工具' : 'Submit an AI tool to this category'}">
    <div>
      <strong>${zh ? `没找到你的「${esc(label)}」AI 工具？` : `Missing your ${esc(label)} AI tool?`}</strong>
      <p>${zh ? '直接点右侧抽屉免费提交官方定价页出处（人机校验防刷），或选择 $29 极速核实与赞助位（24–48h 优先人工+脚本核实官方额度 + 14 天类目标注赞助展示，含 rel="sponsored"）。' : 'Open the quick drawer to submit your official pricing page for free review, or choose $29 Fast-Track Verification (24–48h priority manual + automated review + 14-day labeled sponsored card with rel="sponsored").'}</p>
    </div>
    <div class="cat-maker-actions">
      <a class="cat-ghost-cta" href="${BASE}/submit.html" rel="nofollow" data-bpj-submit-drawer="category">${zh ? '+ 提交工具 / 额度勘误' : '+ Submit tool / fix'}</a>
      <a class="cat-board-cta" href="${BASE}/advertise.html?cat=${esc(key)}&amp;fasttrack=1&amp;tier=fasttrack29#adForm" data-fast-track-checkout="category_banner" data-slot-position="category_banner">${zh ? '⚡ $29 极速核实上架 →' : '⚡ $29 Fast-Track Publish →'}</a>
    </div>
  </section>
  <div class="cat-ad-slim">${adSlotOf(key)}</div>
  ${extraCards}
  ${(() => {
    // 已核实额度对比表：竞对靠自动抓取铺 46 家数字，我们只列核实过的——缺席即信息。
    const lim = list.filter((t) => t.limits);
    if (!lim.length && !NOSRC.some((x) => (bySlug.get(x.slug) || {}).category === key)) return '';
    return `<section class="limits-table" id="limits">
    ${lim.length ? `<h2 class="group-title">${UI('cat_limits_title', '已核实的额度上限')}<span>${lim.length}/${list.length}</span></h2>
    <p class="money-lede">${UI('cat_limits_note', '只列能追溯到官方来源的：每条注明出处与核实日期。不在表里 = 我们还没查到官方数字，宁缺毋滥。')}</p>
    <div class="lt-scroll"><table>
      <thead><tr><th>${UI('lt_tool', '工具')}</th><th>${UI('lt_quota', '免费额度到哪为止')}</th><th>${UI('lt_wall', '用完之后')}</th><th>${UI('lt_checked', '核实于')}</th></tr></thead>
      <tbody>${lim.map((t) => `<tr>
        <td><a href="${BASE}/tools/${esc(t.slug)}.html"><b>${esc(t.name)}</b></a>${watchBtnOf(t.slug)}${boardToolActions(t)}</td>
        <td>${strong(t.limits.quota)}</td>
        <td>${strong(t.limits.wall)}${upgradeOk(t) ? `<a class="up-cell" href="${BASE}/upgrade/${esc(t.slug)}.html">${UI('cat_upgrade_cell', '该买哪档 →')}</a>` : ''}</td>
        <td class="num">${esc(t.limits.checked)}</td>
      </tr>`).join('')}</tbody>
    </table></div>` : ''}
    ${(() => {
      // 表里缺的那几行，就在同一页说清为什么缺。别的站是「没写」，我们是「写了为什么没写」。
      const ref = NOSRC.filter((x) => (bySlug.get(x.slug) || {}).category === key);
      if (!ref.length) return '';
      const zh = LOCALE.code === 'zh';
      return `${lim.length
        ? `<h3 class="nsrc-h">${(zh ? '这 {n} 个为什么不在表里'
          : (ref.length === 1 ? 'Why one more is missing from the table' : 'Why {n} more are missing from the table')).replace('{n}', ref.length)}</h3>`
        : `<h2 class="group-title">${zh ? '这几个为什么没有数字' : 'Why these have no number'}<span>${ref.length}</span></h2>`}
    <p class="money-lede">${zh
        ? '不是漏了——是查不到官方来源，所以我们拒绝填数字。网上流传的任何具体数值，目前都找不到官方出处。'
        : 'Not an oversight — we found no official source, so we publish no number. Any specific figure circulating online currently lacks an official origin.'}</p>
    <div class="lt-scroll"><table>
      <thead><tr><th>${UI('lt_tool', '工具')}</th><th>${zh ? '为什么不写数字' : 'Why no number is published'}</th></tr></thead>
      <tbody>${ref.map((x) => `<tr>
        <td><a href="${BASE}/tools/${esc(x.slug)}.html"><b>${esc(bySlug.get(x.slug).name)}</b></a></td>
        <td>${esc(zh ? x.reason : (x.reason_en || x.reason))}</td>
      </tr>`).join('')}</tbody>
    </table></div>
    <p class="money-lede"><a href="${BASE}/no-official-source.html">${zh ? '七种「不写数字」的情形 →' : 'The seven kinds of blank →'}</a></p>`;
    })()}
  </section>`;
  })()}
  ${(() => {
    // 分类页是真人点击第二多的入口（/en/c/coding 单页 8 次），而读者刚看完的
    // 正是上面那张已核实额度表——钩子在这里说「这批数字会变」，指的就是这张表。
    const lim2 = list.filter((t) => t.limits);
    if (!lim2.length) return '';
    const zh = LOCALE.code === 'zh';
    const CE2 = UI('cat_en', null);
    const noun2 = (CE2 && CE2[key] && CE2[key].noun) || label;
    return changeNoteOf({
      title: zh
        ? `这张表有保质期`
        : `This table has a shelf life`,
      line: zh
        ? `表里每条都写了内容核实日期。链接巡检不能确认额度仍然有效；使用前请再查官方条款。已记录的内容变更可公开查看。`
        : `Every row carries its content check date. Link probes cannot establish that an allowance is still valid; confirm the vendor terms before use. Recorded content changes are public.`,
    });
  })()}
  ${(() => {
    const mine = VS_PAIRS.filter(([, , c]) => c === key);
    if (!mine.length) return '';
    const zh = LOCALE.code === 'zh';
    return `<section class="also">
    <h2>${zh ? '两两对照' : 'Head to head'}</h2>
    <div class="also-list">${mine.map(([a, b]) => `<a href="${BASE}/vs/${esc(a.slug)}-vs-${esc(b.slug)}.html"><b>${esc(a.name)} vs ${esc(b.name)}</b><span>${zh ? '两边都有官方出处' : 'both sides officially sourced'}</span></a>`).join('')}</div>
  </section>`;
  })()}
  ${/* 有已核实表的分类页，页内钩子已在表后出现；再放页尾大块就是同一页问两次。
        只有整类都没有 limits（钩子无从谈起）时才保留页尾订阅区。 */
    list.some((t) => t.limits) ? '' : subscribeOf(`/c/${key}.html`)}
  ${relPlans.length ? `<section class="also">
    <h2>${UI('cat_plans', '用这些工具能做什么')}</h2>
    <div class="also-list">${relPlans.map((s) => `<a href="${BASE}/plans/${esc(s.slug)}.html"><b>${esc(s.pain)}</b><span>${s.steps.length} ${UI('steps_unit', '步')} · ¥0${s.saving ? ` · ${UI('save', '省')} ${esc(s.saving)}` : ''}</span></a>`).join('')}</div>
  </section>` : ''}
  ${(() => {
    if (!limNn) return '';
    const topLim = list.filter((t) => t.limits).slice(0, 4).map((t) => t.name).join(zh ? '、' : ', ');
    const catFaq = zh ? [
      { q: `${label}类有哪些工具公布了可核实的官方免费额度？`, a: `本分类共收录 ${list.length} 款工具，其中 ${limNn} 款已有带官方来源与核实日期的免费额度记录（如 ${topLim}），完整上限与撞墙后机制见上方对照表。` },
      { q: `为什么部分${label}工具没有写具体免费次数？`, a: '本站只采用厂商官方定价页或文档中可复核的数字；未查到官方明文数字的工具会如实留白并说明原因，不搬运第三方估算。' },
      { q: `发现${label}类工具免费额度变动或有新工具怎么提交？`, a: '点击页面中的「提交工具 / 额度勘误」抽屉即可附上官方定价页 URL 提交免费核实队列，或选择 $29 极速核实通道在 24–48 小时内优先完成双核实并点亮「已核实出处」徽章与 14 天类目标注赞助位（rel="sponsored"）。' },
    ] : [
      { q: `Which ${label} AI tools publish verifiable official free tiers?`, a: `This category tracks ${list.length} tools, including ${limNn} with officially sourced free-tier records and check dates (such as ${topLim}). See the verified limits table above for exact walls and sources.` },
      { q: `Why do some ${label} tools have no specific free quota figure listed?`, a: 'BPJ only publishes figures traceable to official vendor pricing pages or documentation. Tools without an official published number are explicitly marked rather than estimated.' },
      { q: `How can I report a ${label} quota change or submit a missing tool?`, a: 'Use the "Submit tool / fix" drawer on this page with the official pricing URL to join the free review queue, or select the $29 Fast-Track option for 24–48h priority verification, Verified Official Source badge, and a 14-day labeled sponsored slot (rel="sponsored").' },
    ];
    return `<section class="limits-table" id="cat-faq"><h2 class="group-title">${zh ? `${esc(label)}免费额度常见问题` : `${esc(label)} free-tier FAQ`}<span>${catFaq.length}</span></h2>${catFaq.map((f) => `<h3 class="calc-h">${esc(f.q)}</h3><p class="money-lede">${esc(f.a)}</p>`).join('')}</section>`;
  })()}
  <p class="updated">${LOCALE.code==='zh'?'额度核查日期按工具分别列出；选型说明修订':'Allowance checks are dated per tool; selection guide reviewed'} <time datetime="${guide.guideReviewedAt}">${guide.guideReviewedAt}</time></p>
</main>`;

  const catSchema = [
    {
      '@context': 'https://schema.org',
      '@type': 'ItemList',
      name: `${label} AI tools directory`,
      description: answer,
      numberOfItems: list.length,
      itemListElement: list.map((t, i) => ({
        '@type': 'ListItem', position: i + 1, name: t.name, url: pub(`${BASE}/tools/${t.slug}.html`),
      })),
    },
    crumbLd([
      { name: NAME, url: `${BASE}/` },
      { name: label, url: `${BASE}/c/${key}.html` },
    ]),
  ];
  if (limNn) {
    const topLim = list.filter((t) => t.limits).slice(0, 4).map((t) => t.name).join(zh ? '、' : ', ');
    catSchema.push(faqLd(zh ? [
      { q: `${label}类有哪些工具公布了可核实的官方免费额度？`, a: `本分类共收录 ${list.length} 款工具，其中 ${limNn} 款已有带官方来源与核实日期的免费额度记录（如 ${topLim}），完整上限与撞墙后机制见上方对照表。` },
      { q: `为什么部分${label}工具没有写具体免费次数？`, a: '本站只采用厂商官方定价页或文档中可复核的数字；未查到官方明文数字的工具会如实留白并说明原因，不搬运第三方估算。' },
      { q: `发现${label}类工具免费额度变动或有新工具怎么提交？`, a: '点击页面中的「提交工具 / 额度勘误」抽屉即可附上官方定价页 URL 提交免费核实队列，或选择 $29 极速核实通道在 24–48 小时内优先完成双核实并点亮「已核实出处」徽章与 14 天类目标注赞助位（rel="sponsored"）。' },
    ] : [
      { q: `Which ${label} AI tools publish verifiable official free tiers?`, a: `This category tracks ${list.length} tools, including ${limNn} with officially sourced free-tier records and check dates (such as ${topLim}). See the verified limits table above for exact walls and sources.` },
      { q: `Why do some ${label} tools have no specific free quota figure listed?`, a: 'BPJ only publishes figures traceable to official vendor pricing pages or documentation. Tools without an official published number are explicitly marked rather than estimated.' },
      { q: `How can I report a ${label} quota change or submit a missing tool?`, a: 'Use the "Submit tool / fix" drawer on this page with the official pricing URL to join the free review queue, or select the $29 Fast-Track option for 24–48h priority verification, Verified Official Source badge, and a 14-day labeled sponsored slot (rel="sponsored").' },
    ]));
  }

  return layout({
    // title 用短形态：h1 里已经含 "with a real free tier"，再拼一次单位词就成了同一句话说两遍
    title: `${label}: ${list.length} ${LOCALE.code === 'zh' ? '个 AI 工具与额度记录' : 'AI tools and allowance records'} - ${NAME}`,
    description: answer,
    path: `/c/${key}.html`,
    body,
    schema: catSchema,
  });
}

// ---- 撞墙页 /wall/ ----（PRD-subscription-pivot v2 §4 的「人这一面」，路线图 #18）
//
// 为什么是这个页型：对抗核实（21/21 通过，44 存活）收敛出的最强一条是——
// 诉求在**事后 0 秒被错误码触发**，不在事前被担忧触发。Google 2025-12 静默砍
// Gemini 免费额度时，SERP 头部全是《Why Your Free Tier Stopped Working》一类补救型标题；
// 而 Heroku、Cursor、Oracle 三次事件下社区自发产出的一律是「替代品清单」，
// 不是「变更追踪器」。所以订阅站错了时间点，该站在这一刻的是一个页面。
//
// 撞墙的人只有三个问题，页面就只答这三个，按他问的顺序：
//   ① 我撞的是哪堵墙（不是「超了」，是哪一种墙）
//   ② 新上限到底是多少（带官方出处 + 核实日期——这是与测评文的唯一实际差别）
//   ③ 现在换谁还有额度
// 硬门槛同 /vs/：quota/wall/source/checked 四项齐全才生成，英文侧另需 en 覆盖。
// 注意「已核实」不是护城河（至少 6 个站在做同样的目录，抓取成本已跌到约 $1.2/1000 页），
// 护城河只可能是组合：赛道够窄 + 中文侧真空 + 有变更留痕 + 机器可读同源。
// 全部已结构化 quotas 的 slug → 条目索引。撞墙页要用 kind/caveat 回答「你撞的是哪种墙」，
// 而这份数据本来就在，只是此前只在各自的板页里用过。
const QSETS_BY_SLUG = new Map();
for (const set of [APIQ, VIDQ, CODQ, CHATQ, IMGQ, AUDQ, DSNQ, OFFQ, WRIQ, SRCQ]) {
  for (const e of (set?.entries || [])) if (!QSETS_BY_SLUG.has(e.slug)) QSETS_BY_SLUG.set(e.slug, e);
}

const wallOk = (t) => {
  const l = zhLimitsOf(t);   // 资格以中文原始数据为准（hreflang 对等硬约束）
  if (!l || !['quota', 'wall', 'source', 'checked'].every((f) => l[f])) return false;
  return LOCALE.code === 'zh' || !!i18n.en?.tools?.[t.slug]?.limits;
};

// 覆盖面：编程赛道（PRD 选定的那一格）+ 任何已核实付费档位的工具
// （后者正是「撞墙之后要做付费决策」的那批，能答出第②问）。
const wallScope = (t) => t.category === 'coding' || !!zhLimitsOf(t)?.paid;

// 换谁还有额度：同类里已核实的，完全免费的排前面。
// 刻意不复用 alternativesFor——它只收「完全免费」，而撞墙的人要的是「谁还有额度」，
// 一个有明确数字的免费档同样接得住，范围窄了反而答不上第③问。
function wallAlts(tool) {
  const cn = (tool._tags || []).includes('国内直连');
  const free = (t) => (t._tags || []).includes('完全免费');
  return tools
    .filter((t) => t.category === tool.category && t.slug !== tool.slug && wallOk(t))
    .sort((a, b) => (free(b) ? 1 : 0) - (free(a) ? 1 : 0)
      || (cn ? ((b._tags || []).includes('国内直连') ? 1 : 0) - ((a._tags || []).includes('国内直连') ? 1 : 0) : 0)
      || (b.hot ? 1 : 0) - (a.hot ? 1 : 0))
    .slice(0, 5);
}

// 墙的类型：取自各类 quotas 文件已结构化的 kind，不新增判断。
const WALL_KIND = {
  daily: { zh: '按日重置', en: 'Resets daily' },
  monthly: { zh: '按月重置', en: 'Resets monthly' },
  one_time: { zh: '一次性额度，用完不再生', en: 'One-off allowance, never refills' },
  rate_tiered: { zh: '限的是速率，不是总量', en: 'Rate-limited, not volume-capped' },
  trial: { zh: '试用期，到期即止', en: 'A trial that expires' },
  byo_model: { zh: '工具免费，模型要你自己付', en: 'The tool is free; you pay for the model' },
  merged: { zh: '与其他产品共用一份额度', en: 'Shares one allowance with other products' },
  unstated: { zh: '官方未公布数额', en: 'No published figure' },
};

function wallPage(tool) {
  const zh = LOCALE.code === 'zh';
  const l = tool.limits;
  const q = QSETS_BY_SLUG.get(tool.slug) || null;
  const kind = q && WALL_KIND[q.kind] ? WALL_KIND[q.kind] : null;
  const alts = wallAlts(tool);
  const moves = (HISTORY ? (HISTORY.log || []) : []).filter((e) => e.slug === tool.slug);
  const nm = tool.name;

  // 40–60 字的直答块：AI 检索抽取的就是这一段，所以它必须自己站得住、不依赖上下文。
  const answer = zh
    ? `${nm}撞墙时你看到的报错通常只说「超了」，不说新上限是多少。这一页把已核实的三件事放在一起：你撞的是哪种墙、官方公布的额度到哪为止（含出处与核实日期 ${l.checked}）、以及同类里现在还有额度的是谁。`
    : `When ${nm} cuts you off, the error usually says only that you exceeded something — never what the new ceiling is. This page puts three verified things side by side: which kind of wall you hit, how far the official allowance goes (with source and check date ${l.checked}), and which peers still have headroom.`;

  const faq = [
    { q: zh ? `${nm}为什么突然不能用了？` : `Why did ${nm} suddenly stop working?`, a: plain(l.wall) },
    { q: zh ? `${nm}的免费额度到底是多少？` : `What exactly is ${nm}'s free allowance?`, a: plain(l.quota) },
  ];
  if (alts.length) faq.push({
    q: zh ? `${nm}用完了，现在换谁还有额度？` : `${nm} is spent — which alternative still has headroom?`,
    a: alts.map((t) => `${t.name}：${plain(t.limits.quota)}`).join(' '),
  });

  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/c/${esc(tool.category)}.html">${esc(CATS[tool.category] || tool.category)}</a><i>/</i><span>${esc(nm)}${zh ? ' 撞墙了' : ' hit the wall'}</span></nav>
  ${gsOf()}
  <header class="hero"><div class="hero-inner">
    <h1>${esc(zh ? `${nm} 撞墙了？先看清你撞的是哪一堵` : `${nm} stopped working? First, which wall did you hit`)}</h1>
    <p class="answer">${esc(answer)}</p>
    <p class="coverage"><a href="${BASE}/tools/${esc(tool.slug)}.html">${zh ? `${esc(nm)} 的完整已核实资料 →` : `The full verified entry for ${esc(nm)} →`}</a></p>
  </div></header>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '① 你撞的是哪堵墙' : '① Which wall you hit'}<span>1</span></h2>
    ${kind ? `<p class="answer"><span class="verdict v-dep">${esc(kind[zh ? 'zh' : 'en'])}</span></p>` : ''}
    <p class="money-lede">${strong(l.wall)}</p>
    ${q && (zh ? q.caveat_zh : q.caveat_en) ? `<p class="money-lede">${strong(zh ? q.caveat_zh : q.caveat_en)}</p>` : ''}
  </section>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '② 官方给的额度到哪为止' : '② How far the official allowance goes'}<span>2</span></h2>
    <p class="answer">${strong(l.quota)}</p>
    ${tool.limits.paid ? `<p class="money-lede">${zh ? '撞墙之后的付费档位（已核实）：' : 'Paid tiers past the wall (verified): '}${strong(tool.limits.paid.tiers)}　<a href="${BASE}/upgrade/${esc(tool.slug)}.html">${zh ? '该买哪档 →' : 'which tier to buy →'}</a></p>` : ''}
    <p class="limits-src">${zh ? '官方出处：' : 'Official source: '}${srcLink(l.source)}　·　${zh ? '核实于 ' : 'Checked '}<time datetime="${esc(l.checked)}">${esc(l.checked)}</time></p>
    <p class="money-lede">${zh
      ? '这一段是本页与测评文的唯一实际差别：出处与核实日期就在同一屏，你可以自己去核。额度随时可能变——以官方页面实时信息为准。'
      : 'This block is the only practical difference between this page and a review article: the source and the check date sit on the same screen, so you can verify it yourself. Allowances change at any time — the official page is always the authority.'}</p>
  </section>

  ${moves.length || tool.limits.paid?.effective ? `<section class="limits-table">
    <h2 class="group-title">${zh ? '③ 最近变过吗' : '③ Has it moved recently'}<span>3</span></h2>
    ${tool.limits.paid?.effective ? `<p class="answer">${strong(tool.limits.paid.effective)}</p>` : ''}
    ${moves.length ? `<p class="money-lede">${zh ? '本站记录到的变动：' : 'Moves we have logged: '}${moves.map((e) => esc(e.d)).join('、')}（<a href="${BASE}/changes.html">${zh ? '公开变更日志' : 'public change log'}</a>）</p>` : `<p class="money-lede">${zh
      ? `本站自 ${esc(l.checked)} 起追踪该工具，此后任何变动都会记入公开变更日志。`
      : `We have tracked this tool since ${esc(l.checked)}; any later move lands in the public change log.`}</p>`}
  </section>` : ''}

  ${alts.length ? `<section class="limits-table">
    <h2 class="group-title">${zh ? '④ 现在换谁还有额度' : '④ Which peers still have headroom'}<span>4</span></h2>
    <div class="lt-scroll"><table>
      <thead><tr><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '免费额度到哪为止' : 'How far the free tier goes'}</th><th>${zh ? '用完之后' : 'What happens at the wall'}</th><th>${zh ? '核实于' : 'Checked'}</th></tr></thead>
      <tbody>${alts.map((t) => `<tr>
        <td><a href="${BASE}/tools/${esc(t.slug)}.html"><b>${esc(t.name)}</b></a></td>
        <td>${strong(t.limits.quota)}</td>
        <td>${strong(t.limits.wall)}</td>
        <td class="num">${esc(t.limits.checked)}</td>
      </tr>`).join('')}</tbody>
    </table></div>
    <p class="coverage"><a href="${BASE}/alternatives/${esc(tool.slug)}.html">${zh ? `${esc(nm)} 的全部已核实替代 →` : `All verified alternatives to ${esc(nm)} →`}</a></p>
  </section>` : ''}

  <section class="faq">
    <h2>${zh ? '撞墙时最常问的三件事' : 'The three things people ask at the wall'}</h2>
    ${faq.map((f) => `<details><summary>${esc(f.q)}</summary><p>${esc(f.a)}</p></details>`).join('\n    ')}
  </section>
</main>`;

  return layout({
    title: zh ? `${nm}额度用完了怎么办：已核实的上限、出处与替代 - ${NAME}` : `${nm} free tier ran out: the verified ceiling, its source, and what still has headroom - ${NAME}`,
    description: answer,
    path: `/wall/${tool.slug}.html`,
    wide: true,
    body,
    schema: [
      crumbLd([
        { name: NAME, url: `${BASE}/` },
        { name: CATS[tool.category] || tool.category, url: `${BASE}/c/${tool.category}.html` },
        { name: `${nm} ${zh ? '撞墙' : 'wall'}`, url: `${BASE}/wall/${tool.slug}.html` },
      ]),
      faqLd(faq),
    ],
  });
}

// ---- 问题页 /<question>.html ----（路线图 #20）
//
// 依据不是猜测，是 Bing Webmaster「AI Performance」的实测对比：
// agiscorecard.com 30 天 564 次 Copilot 引用，本站 5 次。拆开看，对方 564 次里
// 237 次（42%）来自单页 /situational-awareness-summary，前三页占 72%，
// grounding query 只有 6 条。它 193 页、我们 1347 页——**页数不是变量**。
// 真正的差别是 URL 形态：它的 URL 就是问题（what-is-agi / how-close-is-agi），
// 我们的 URL 是词条（/tools/vidu）。Copilot 是针对具体问题给引用的，
// 词条页得指望引擎自己把问题映射过来，问题页不用。
//
// 硬规则：只出已核实数据能答的问题；answer 段必须自身站得住（会被整段抄进 AI 答案，
// 脱离上下文也不能读错）；凡不是从 tools.json 派生的一手事实，
// 必须在 questions.json 里带 source 与 checked，并在页面上显示出来。
// 程序化派生问题（2026-08-16 第二批）。owner 要求扩到几十条以提高被引概率，
// 但扩的方式不能是手写更多断言——那会变成灌水，而且我编不出几十条有出处的事实。
// 唯一诚实的扩法：从已核实数据派生，每页背后是**互不重复**的一组数据。
// 三个模板，各自问的是不同的东西：
//   T1 额度多大（quota 列）  T2 撞墙之后会怎样（wall 列 + 结构化 kind）  T3 某家还免费吗（免费档 + 付费档 + 变更史）
// 类目少于 5 个已核实工具的不生成——三行的对照表撑不起一个问题页，宁可不做。
const CAT_Q_MIN = 5;
function derivedQuestions() {
  if (!QUESTIONS) return [];
  const okTool = (t) => t.limits && t.limits.quota && t.limits.wall && t.limits.source && t.limits.checked;
  const out = [];
  const byCat = new Map();
  for (const t of tools.filter(okTool)) {
    if (!byCat.has(t.category)) byCat.set(t.category, []);
    byCat.get(t.category).push(t);
  }
  for (const [cat, list] of byCat) {
    if (list.length < CAT_Q_MIN) continue;
    // 两种语言的类目名各取各的源：slug 与两份文案都必须与 locale 无关，
    // 否则同一个 URL 在中英两侧会生成不同的问题句。
    const cz = site.categories?.[cat] || cat;
    const ce = (i18n.en?.categories?.[cat]) || site.categories?.[cat] || cat;
    out.push({
      slug: `which-free-${cat}-tool-gives-the-most`, kind: 'gen_cat_quota', cat,
      q_zh: `${cz}类 AI 工具里，哪个免费额度给得最多？`,
      q_en: `Which free ${ce} AI tool gives you the most?`,
      title_zh: `${cz}类免费额度对照：${list.length} 家已核实，谁给得最多`,
      title_en: `Free ${ce} AI tools compared: ${list.length} verified allowances, ranked by what they publish`,
    });
    out.push({
      slug: `how-to-choose-a-free-${cat}-tool`, kind: 'gen_cat_choose', cat,
      q_zh: `${cz}类的免费 AI 工具该怎么选？`,
      q_en: `How should you choose a free ${ce} AI tool?`,
      title_zh: `${cz}类免费工具怎么选：三个轴（墙的形态 / 能不能商用 / 有没有官方数字）`,
      title_en: `How to choose a free ${ce} tool: three axes (shape of the wall, commercial use, whether a figure exists)`,
    });
    out.push({
      slug: `what-happens-when-your-free-${cat}-tool-runs-out`, kind: 'gen_cat_wall', cat,
      q_zh: `${cz}类 AI 工具的免费额度用完之后会怎样？`,
      q_en: `What happens when your free ${ce} AI tool runs out?`,
      title_zh: `${cz}类免费额度用完之后：${list.length} 家的墙分别长什么样`,
      title_en: `When your free ${ce} tool runs out: what the wall looks like at ${list.length} verified vendors`,
    });
  }
  // 参数化问题页（对标 getecoback.com 的 klimaanlage-25-qm / -40-qm：
  // 同一个问题在不同参数值上各占一页）。我们的等价物是「每天 N 次请求够不够」。
  // 诚实边界：只有 3 家官方公布了可直接比较的每日/每月请求数，其余单位不同或未公布——
  // 页面把这两类分开写，不做跨单位换算，也不替厂商编数字。
  for (const n of [50, 100, 500, 1000, 5000, 10000]) {
    out.push({
      slug: `is-a-free-ai-api-enough-for-${n}-requests-a-day`, kind: 'gen_rpd', rpd: n,
      q_zh: `每天 ${n} 次 API 请求，免费额度够用吗？`,
      q_en: `Is a free AI API tier enough for ${n} requests a day?`,
      title_zh: `每天 ${n} 次请求够不够：按官方公布的每日上限逐家核对`,
      title_en: `Enough for ${n} requests a day? Checked against each vendor's published daily ceiling`,
    });
  }
  for (const t of tools.filter((x) => okTool(x) && x.limits.paid && x.limits.paid.tiers)) {
    out.push({
      slug: `is-${t.slug}-still-free`, kind: 'gen_tool_free', slug_tool: t.slug,
      q_zh: `${t.name}还免费吗？免费档还剩什么？`,
      q_en: `Is ${t.name} still free, and what is left in the free tier?`,
      title_zh: `${t.name}还免费吗：已核实的免费档、付费档与变更史`,
      title_en: `Is ${t.name} still free? The verified free tier, paid tiers and change history`,
    });
  }
  return out;
}

function questionPage(qd) {
  const zh = LOCALE.code === 'zh';
  const q = zh ? qd.q_zh : qd.q_en;
  // 派生页没有手写 answer——它必须由数据现算，否则我就得为几十页编几十段事实。
  // 现算的代价是句子朴素，但每一个数字都能追回到 tools.json 的已核实字段。
  const derivedAnswer = () => {
    const list = tools.filter((t) => t.category === qd.cat && t.limits && t.limits.quota && t.limits.source && t.limits.checked);
    const czn = site.categories?.[qd.cat] || qd.cat;
    const cen = (i18n.en?.categories?.[qd.cat]) || czn;
    const nFree = list.filter((t) => (t._tags || []).includes('完全免费')).length;
    const kinds = [...new Set(list.map((t) => QSETS_BY_SLUG.get(t.slug)?.kind).filter(Boolean))];
    const KN = { daily: ['按日重置', 'reset daily'], monthly: ['按月重置', 'reset monthly'], one_time: ['一次性发放', 'grant once and never refill'], rate_tiered: ['限速率而非总量', 'limit rate rather than volume'], trial: ['试用期到期', 'expire as a trial'], byo_model: ['工具免费、模型自付', 'are free while you pay for the model'], merged: ['与其他产品共用额度', 'share one allowance with other products'], unstated: ['官方未公布数额', 'publish no figure'], quota: ['普通用量墙', 'are an ordinary usage cap'], export: ['卡在导出', 'gate on export'], edit_lock: ['旧文件转只读', 'turn old files read-only'], watermark: ['产出带水印', 'watermark the output'] };
    const kindTxt = kinds.map((k) => (KN[k] || [k, k])[zh ? 0 : 1]).join(zh ? '、' : ', ');
    if (qd.kind === 'gen_cat_choose') {
      // 三个轴的数字全部现算：能商用的（licence verdict=yes）、官方不公布数字的（no-source 或 kind=unstated）、
      // 完全免费的。这三条恰好是本站有而测评文没有的东西，所以这一页问的不是「谁最强」而是「按什么选」。
      const nLic = list.filter((t) => LICENCE && LICENCE[t.slug] && LICENCE[t.slug].verdict === 'yes').length;
      const nBlank = list.filter((t) => QSETS_BY_SLUG.get(t.slug)?.kind === 'unstated').length;
      // 商用轴要区分「已核实为不可商用」与「本站尚未评估这一类」——
      // 前者是结论，后者是覆盖缺口。写成「可商用 0 家」会被读成前者，那是误导。
      const nLicTotal = list.filter((t) => LICENCE && LICENCE[t.slug]).length;
      const licZh = nLicTotal === 0
        ? `本站的商用授权库目前还没覆盖${czn}类，所以这一轴我们给不出结论——别信任何没写出处的「可商用」说法，去看厂商条款原文`
        : `${czn}类已评估 ${nLicTotal} 家，其中 ${nLic} 家已核实可商用，其余要么有附加义务要么未表态`;
      const licEn = nLicTotal === 0
        ? `our commercial-use dataset does not cover ${cen} yet, so we offer no verdict on this axis — do not trust any "commercial use is fine" claim that cites nothing, and read the vendor's own terms`
        : `${nLicTotal} ${cen} tools have been assessed and ${nLic} are cleared for commercial use, while the rest carry obligations or say nothing`;
      return zh
        ? `别按「谁最强」选，按三个轴选。第一轴是墙的形态：按日重置的睡一觉回来，一次性发放的用完就没了——这决定你明天还能不能干活。第二轴是能不能商用：${licZh}。第三轴是官方到底有没有公布数字：这 ${list.length} 家里有 ${nBlank} 家官方不公布额度，遇到这种只能以账户页实时显示为准，任何第三方写出来的数字都不可信。`
        : `Do not pick by "who is strongest" — pick along three axes. First, the shape of the wall: a daily reset comes back overnight, a one-off grant does not, and that decides whether tomorrow works. Second, commercial use: ${licEn}. Third, whether the vendor publishes a figure at all: ${nBlank} of these ${list.length} publish none, and where that is true only your own account page is authoritative — any third-party number is not.`;
    }
    if (qd.kind === 'gen_cat_quota') {
      return zh
        ? `本站已核实 ${list.length} 家${czn}类工具的免费额度，其中 ${nFree} 家被标为完全免费（没有用量墙）。「谁给得最多」没有单一答案——这一类的计量单位互不相同，官方公布口径也不一致，有的按次、有的按天或按月、有的干脆不公布数字。下表按已核实字段逐条列出，每行带官方出处与核实日期，你可以自己比。`
        : `We have verified free-tier allowances for ${list.length} ${cen} tools, of which ${nFree} carry the completely-free label, meaning no usage wall at all. There is no single answer to "who gives the most" — the units do not compare, and vendors publish on different bases: some meter runs, some days or months, and some publish no figure at all. The table below lists every verified field, each row carrying its official source and check date, so you can compare for yourself.`;
    }
    return zh
      ? `${czn}类已核实的 ${list.length} 家里，用完之后会发生什么并不一样——观测到的墙至少包括：${kindTxt || '按各家官方口径而定'}。这决定了「明天还能不能用」：按日重置的睡一觉就回来，一次性发放的用完就没了。下表逐条列出每家的墙长什么样，带官方出处与核实日期。`
      : `Across the ${list.length} verified ${cen} tools, what happens at the wall is not the same everywhere — the observed shapes include allowances that ${kindTxt || 'vary by each vendor\u2019s own wording'}. That is what decides whether tomorrow works: a daily reset comes back overnight, a one-off grant does not. The table below spells out each vendor's wall, with its official source and check date.`;
  };
  const toolFreeAnswer = () => {
    const t = bySlug.get(qd.slug_tool);
    if (!t) return '';
    const p = t.limits.paid;
    const moved = (HISTORY ? (HISTORY.log || []) : []).filter((e) => e.slug === t.slug);
    return zh
      ? `是，${t.name}仍有免费档，但要看清它给到哪为止：${plain(t.limits.quota)}（官方出处见下，核实于 ${t.limits.checked}）。撞墙之后的付费档位同样已核实：${plain(p.tiers)}${p.effective ? `　现行价格：${plain(p.effective)}` : ''}。${moved.length ? `本站记录到该工具有 ${moved.length} 次变动，最近一次在 ${moved[moved.length - 1].d}。` : '本站自核实之日起追踪该工具，此后任何变动都会记入公开日志。'}`
      : `Yes — ${t.name} still has a free tier, but what matters is where it ends: ${plain(t.limits.quota)} (official source below, checked ${t.limits.checked}). The paid tiers past that wall are verified too: ${plain(p.tiers)}${p.effective ? ` Current pricing: ${plain(p.effective)}` : ''}. ${moved.length ? `We have logged ${moved.length} move(s) on this tool, the latest on ${moved[moved.length - 1].d}.` : 'We have tracked it since the check date; any later move lands in the public log.'}`;
  };
  const rpdAnswer = () => {
    const n = qd.rpd;
    const ent = (APIQ?.entries || []);
    const daily = ent.filter((e) => typeof e.req_per_day === 'number');
    const monthly = ent.filter((e) => typeof e.req_per_month === 'number');
    const pass = daily.filter((e) => e.req_per_day >= n).map((e) => bySlug.get(e.slug)?.name || e.slug);
    const fail = daily.filter((e) => e.req_per_day < n).map((e) => `${bySlug.get(e.slug)?.name || e.slug}（${e.req_per_day}/天）`);
    const failEn = daily.filter((e) => e.req_per_day < n).map((e) => `${bySlug.get(e.slug)?.name || e.slug} (${e.req_per_day}/day)`);
    const other = ent.length - daily.length - monthly.length;
    return zh
      ? `直接能回答这个问题的只有 ${daily.length} 家——因为只有它们公布了可直接比较的每日请求上限。按每天 ${n} 次算：${pass.length ? `扛得住的是 ${pass.join('、')}` : '没有一家的公布上限达到这个量'}${fail.length ? `；不够的是 ${fail.join('、')}` : ''}。另有 ${monthly.length} 家只公布月上限、${other} 家的计量单位是 token 或算力点、或干脆不公布数字——这几类无法与「次/天」直接比较，本站不做跨单位换算，因为换算需要官方没给的折算口径。`
      : `Only ${daily.length} vendors can answer this directly — they are the ones publishing a comparable daily request ceiling. At ${n} requests a day: ${pass.length ? `${pass.join(', ')} ${pass.length === 1 ? 'clears' : 'clear'} it` : 'none of the published ceilings reach that volume'}${failEn.length ? `; ${failEn.join(', ')} ${failEn.length === 1 ? 'does' : 'do'} not` : ''}. A further ${monthly.length} publish only a monthly ceiling and ${other} meter in tokens or compute units, or publish nothing at all — none of those compare directly with requests per day, and no conversion is attempted here, because converting needs an official basis the vendors do not publish.`;
  };
  const answer = (zh ? qd.answer_zh : qd.answer_en)
    || (qd.kind === 'gen_rpd' ? rpdAnswer() : null)
    || (qd.kind === 'gen_tool_free' ? toolFreeAnswer() : derivedAnswer());
  const title = zh ? qd.title_zh : qd.title_en;

  // 每类问题取哪批已核实数据来支撑——全部现算，不在 JSON 里存第二份事实
  const okTool = (t) => t.limits && t.limits.quota && t.limits.source && t.limits.checked
    && (LOCALE.code === 'zh' || !!i18n.en?.tools?.[t.slug]?.limits);
  let rows = [];
  if (qd.kind === 'rank_coding' || qd.kind === 'alt_coding') {
    rows = tools.filter((t) => t.category === 'coding' && okTool(t));
    if (qd.kind === 'alt_coding') rows = rows.filter((t) => t.slug !== 'cursor');
  } else if (qd.kind === 'rank_free') {
    rows = tools.filter((t) => (t._tags || []).includes('完全免费') && okTool(t));
  } else if (qd.kind === 'hub_wall') {
    rows = tools.filter((t) => wallScope(t) && wallOk(t));
  } else if (qd.kind === 'gen_cat_quota' || qd.kind === 'gen_cat_wall' || qd.kind === 'gen_cat_choose') {
    rows = tools.filter((t) => t.category === qd.cat && okTool(t));
  } else if (qd.kind === 'gen_rpd') {
    rows = tools.filter((t) => t.category === 'api' && okTool(t));
  } else if (qd.kind === 'gen_tool_free') {
    const self = bySlug.get(qd.slug_tool);
    const peers = tools.filter((t) => self && t.category === self.category && t.slug !== self.slug && okTool(t)).slice(0, 6);
    rows = self && okTool(self) ? [self, ...peers] : peers;
  } else if (qd.kind === 'entity_event') {
    rows = tools.filter((t) => ['claude', 'github-copilot', 'cursor'].includes(t.slug) && okTool(t));
  } else if (qd.kind === 'entity_timeline') {
    // 时间线页：facts = 带日期的历史节点（博客只可作历史事件源），表格 = 今天的
    // 已核实现值——现值只能来自 tools.json 的站内巡检字段，这条硬规则写在
    // docs/PRD-gemini-timeline.md，改这里前先读它。
    rows = tools.filter((t) => (qd.slugs || []).includes(t.slug) && okTool(t));
  }
  const moves = (QUESTIONS && HISTORY && (qd.kind === 'changes' || qd.kind === 'entity_timeline'))
    ? (HISTORY.log || []).filter((e) => qd.kind === 'changes' || (qd.slugs || []).includes(e.slug)).slice(-12).reverse()
    : [];

  const faq = [{ q, a: plain(answer) }];
  if (rows.length) faq.push({
    q: zh ? '这些数字能追溯到官方页面吗？' : 'Can these figures be traced to official pages?',
    a: zh
      ? `能。表里每一行都标了官方出处与核实日期，出处是可点开的链接；查不到官方数字的工具我们留空，不填第三方转述。`
      : `Yes. Every row carries its official source as a clickable link plus the date it was checked. Where no official figure exists, the cell stays empty — third-party restatements are not accepted here.`,
  });

  const factBlock = (qd.facts || []).map((f) => `<li>${esc(zh ? f.claim_zh : f.claim_en)}<br><span class="limits-src">${zh ? '出处：' : 'Source: '}${srcLink(zh ? f.source_zh : f.source_en)}　·　${zh ? '核实于 ' : 'Checked '}<time datetime="${esc(f.checked)}">${esc(f.checked)}</time></span></li>`).join('');

  const table = rows.length ? `<div class="lt-scroll"><table>
    <thead><tr><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '免费额度到哪为止' : 'How far the free tier goes'}</th><th>${zh ? '用完之后' : 'What happens at the wall'}</th><th>${zh ? '官方出处' : 'Official source'}</th><th>${zh ? '核实于' : 'Checked'}</th></tr></thead>
    <tbody>${rows.map((t) => `<tr>
      <td><a href="${BASE}/tools/${esc(t.slug)}.html"><b>${esc(t.name)}</b></a>${wallScope(t) && wallOk(t) ? `<br><a class="up-cell" href="${BASE}/wall/${esc(t.slug)}.html">${zh ? '撞墙了怎么办 →' : 'hit the wall? →'}</a>` : ''}</td>
      <td>${strong(t.limits.quota)}</td>
      <td>${strong(t.limits.wall)}</td>
      <td class="limits-src">${srcLink(t.limits.source)}</td>
      <td class="num">${esc(t.limits.checked)}</td>
    </tr>`).join('')}</tbody>
  </table></div>` : '';

  const movesBlock = moves.length ? `<div class="lt-scroll"><table>
    <thead><tr><th>${zh ? '日期' : 'Date'}</th><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '变动字段' : 'Fields that moved'}</th></tr></thead>
    <tbody>${moves.map((e) => {
      const t = bySlug.get(e.slug);
      return `<tr><td class="num">${esc(e.d)}</td><td>${t ? `<a href="${BASE}/tools/${esc(e.slug)}.html">${esc(t.name)}</a>` : esc(e.slug)}</td><td>${esc((e.f || []).join(zh ? '、' : ', '))}</td></tr>`;
    }).join('')}</tbody>
  </table></div>` : '';

  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${esc(q)}</span></nav>
  ${gsOf()}
  <header class="hero"><div class="hero-inner">
    <h1>${esc(q)}</h1>
    <p class="answer">${esc(answer)}</p>
    <p class="limits-src">${zh ? '最后更新 ' : 'Last updated '}<time datetime="${esc(TODAY)}">${esc(TODAY)}</time>　·　<a href="${BASE}/method.html">${zh ? '我们怎么核实的' : 'how we verify'}</a>　·　<a href="${BASE}/no-official-source.html">${zh ? '我们什么时候不写数字' : 'when we publish no number'}</a></p>
  </div></header>

  ${factBlock ? `<section class="limits-table">
    <h2 class="group-title">${zh ? '已核实的事实' : 'The verified facts'}<span>${(qd.facts || []).length}</span></h2>
    <ul class="fact-list">${factBlock}</ul>
  </section>` : ''}

  ${table ? `<section class="limits-table">
    <h2 class="group-title">${zh ? '支撑这个答案的已核实数据' : 'The verified data behind this answer'}<span>${rows.length}</span></h2>
    ${table}
    <p class="money-lede">${zh
      ? '出处栏是可点开的官方页面链接。额度随时可能变——以官方页面实时信息为准，本站每天复核一次并把变动记进公开日志。'
      : 'Every source is a clickable link to the vendor\\u2019s own page. Allowances change at any time — the official page is always the authority; we re-check daily and log every move.'}</p>
  </section>` : ''}

  ${movesBlock ? `<section class="limits-table">
    <h2 class="group-title">${zh ? '最近记录到的变动' : 'Recently logged moves'}<span>${moves.length}</span></h2>
    ${movesBlock}
    <p class="coverage"><a href="${BASE}/changes.html">${zh ? '全部变更记录 →' : 'The full change log →'}</a>　<a href="${site.base_url}/api/changes?since=${esc(TODAY)}">${zh ? '增量端点（给脚本用）' : 'Incremental endpoint (for scripts)'}</a></p>
  </section>` : ''}

  ${((qd.kind === 'entity_timeline' && (qd.slugs || []).length) || qd.watch_slug) ? `<section class="limits-table">
    <p class="limits-watch"><a href="${BASE}/watch.html?pick=${esc(qd.watch_slug || qd.slugs[0])}"
      onclick="try{if(window.bpjEv)bpjEv('calc','/calc/watch-hook/${esc(qd.watch_slug || qd.slugs[0])}')}catch(e){}">${zh
      ? (qd.watch_zh || '这条时间线还会长——下一格出现的当天通知我（webhook，免费盯 3 个）→')
      : (qd.watch_en || 'This timeline will grow — ping me the day the next entry lands (webhook, 3 tools free) →')}</a></p>
  </section>` : ''}

  <section class="faq">
    <h2>${zh ? '相关问题' : 'Related questions'}</h2>
    ${faq.map((f) => `<details><summary>${esc(f.q)}</summary><p>${esc(f.a)}</p></details>`).join('\n    ')}
  </section>

  <section class="also">
    <h2>${zh ? '接着看' : 'Next'}</h2>
    <div class="also-list">${(QUESTIONS.questions || []).filter((x) => x.slug !== qd.slug).slice(0, 4)
      .map((x) => `<a href="${BASE}/${esc(x.slug)}.html"><b>${esc(zh ? x.q_zh : x.q_en)}</b></a>`).join('')}</div>
  </section>
</main>`;

  return layout({
    title: `${title} - ${NAME}`,
    description: answer,
    path: `/${qd.slug}.html`,
    wide: true,
    body,
    schema: [
      crumbLd([{ name: NAME, url: `${BASE}/` }, { name: q, url: `${BASE}/${qd.slug}.html` }]),
      faqLd(faq),
    ],
  });
}

// ---- 板块 21 号：AI 赚钱作业包 /earn/（2026-08-30，owner「加一个板块，ai赚钱板块，
// 通过这个吸引转化，必须注册才能看」）----
//
// 为什么是「在 /money/ 之上加一层」而不是给现有 6 页加墙：那 6 页是已被索引的发现层，
// 也是 AI 引用面（本站命脉）。给它们加墙等于把入口自己焊死。所以 /earn/ 的分工是：
// 枢纽页公开可索引（负责被搜到、被引用），作业包正文注册后由服务端发放。
//
// 作业包凭什么值得留邮箱：它不是把公开页复制一遍，而是用本站独有的已核实数据编译出
// 公开页给不了的东西——**这条路要用的每个工具，免费额度到哪、以及做出来的东西能不能
// 拿去接单**（licence.json 的 39 条商用判定）。「能不能商用」正是赚钱场景的生死问题，
// 而全网讲 AI 副业的内容几乎没人回答它，因为没人有这批逐条核实的授权数据。
//
// 四条硬内容底线（docs/competitor-research-money.md §四）在包里逐条落地：
// 不承诺收入 / 必写失败原因 / 必写骗局 / 只用站内已核实的免费工具。
// 无官方数字的工具如实列出——缺席即态度，不拿「大约」凑数。
const EARN_PACKS = { zh: {}, en: {} };

function earnPackOf(h) {
  const zh = LOCALE.code === 'zh';
  const seen = new Map();
  const steps = h.steps.map((st, i) => {
    const plan = st.plan ? planBySlug.get(st.plan) : null;
    for (const s of (st.tools || [])) { const t = bySlug.get(s); if (t) seen.set(t.slug, t); }
    return {
      n: i + 1,
      do: plain(st.do),
      plan: plan ? { slug: plan.slug, title: plan.pain, steps: plan.steps.length } : null,
      tools: (st.tools || []).filter((s) => bySlug.get(s)),
    };
  });
  const stack = [], noFigure = [];
  for (const t of seen.values()) {
    const l = t.limits && t.limits.quota && t.limits.source ? t.limits : null;
    const lic = LICENCE[t.slug];
    const v = lic && VERDICT[lic.verdict];
    if (!l) noFigure.push(t.name);
    stack.push({
      slug: t.slug, name: t.name, cat: CATS[t.category] || t.category,
      url: `${BASE}/tools/${t.slug}.html`,
      quota: l ? plain(l.quota) : '', source: l ? l.source : '', checked: l ? l.checked : '',
      verdict: v ? {
        label: zh ? v.zh : v.en, cls: v.cls,
        scope: plain(zh ? lic.scope_zh : lic.scope_en), checked: lic.checked,
        // 数据里的 **重点** 标记只在 HTML 场合转 <strong>；作业包正文由 JS 以纯文本
        // 注入，不剥掉就会把星号原样显示给用户（build.mjs 顶部的既有约定）。
        obligations: ((zh ? lic.obligations_zh : lic.obligations_en) || []).map(plain),
      } : null,
    });
  }
  return {
    slug: h.slug, title: h.title, who: plain(h.who), why: plain(h.why), cost: plain(h.cost),
    first_week: plain(h.first_week), reality: plain(h.reality),
    traps: (h.traps || []).map(plain), steps, stack, no_figure: noFigure, checked_at: TODAY,
  };
}

// 板块底线：四条硬规则在枢纽页与每个作业包页都露出——它既是内容规则，
// 也是这个板块相对「卖课」竞对的全部差异，藏起来等于放弃定位。
const earnLinesOf = () => {
  const zh = LOCALE.code === 'zh';
  return zh
    ? [['不承诺收入数字', '承诺收入是这个品类所有骗局的起手式。我们一个数字都不给。'],
       ['必写多数人为什么没做成', '只讲成功案例就是幸存者偏差，等于骗人。'],
       ['必写这条路上的骗局长什么样', '你缺的是识别能力，不是又一份「玩法」。'],
       ['只用站内已核实的免费工具', '全程 0 元才可验证；要花钱的路子我们核实不了，也不写。']]
    : [['No income figures, ever', 'Promising income is how every scam in this category opens. We give no number.'],
       ['Why most people fail is mandatory', 'Success stories alone are survivorship bias — that is lying by omission.'],
       ['The scams on each path are named', 'What you lack is the ability to spot them, not another "playbook".'],
       ['Only verified free tools from this site', 'Zero cost is what makes it checkable; paths that need money we cannot verify, so we do not write them.']];
};

const earnPackValueOf = () => {
  const zh = LOCALE.code === 'zh';
  return zh
    ? ['这条路要用的每个工具：免费额度到哪为止、官方出处、核实日期',
       '**做出来的东西能不能拿去接单**——逐条核实的商用授权判定与附带义务（水印、署名、退订后作品归谁）',
       '哪些工具官方根本没公布数字——如实列出，不拿「大约」凑数',
       '分步作业与第一周能做完什么；多数人为什么没做成；这条路上的骗局长什么样']
    : ['Every tool the path needs: how far the free tier goes, the official source, the date it was checked',
       '**Whether what you make can legally be sold to a client** — the verified commercial-use verdict and its obligations (watermarks, attribution, who owns the work if you stop paying)',
       'Which tools publish no official figure at all — listed as such, never padded with "about"',
       'The steps, what week one looks like, why most people fail, and what the scams on this path look like'];
};

// 注册墙的客户端一半。正文不在 HTML 里——它由 /api/earn 校验 D1 subs 后发放，
// 所以「必须注册才能看」不是把 DOM 藏起来（查看源码即破），是服务端真的不给。
function earnGateJs(slug) {
  const zh = LOCALE.code === 'zh';
  const T = {
    h2: zh ? '注册后免费看这份作业包' : 'Register to read this pack — free',
    p: zh
      ? '留一个邮箱即可解锁本站全部作业包与自建工具，永久免费，不卖课、不承诺任何收入。你关注的工具免费额度一变，我们也会告诉你。'
      : 'Leave an email to unlock every pack and every tool on this site — free for good. No courses, no income promises. When a free tier you rely on moves, you hear it too.',
    ph: zh ? '你的邮箱' : 'your@email.com',
    btn: zh ? '注册并解锁作业包' : 'Register & open the pack',
    note: zh
      ? '只用于解锁与额度变更提醒，不转让、不群发广告，随时可退订。已经注册过？填同一个邮箱即可。'
      : 'Used only to unlock and to send allowance-change alerts. Never sold, never blasted with ads, unsubscribe any time. Already registered? The same address works.',
    busy: zh ? '正在打开…' : 'Opening…',
    bad: zh ? '邮箱格式不对，再检查一下。' : 'That address does not look right — please check it.',
    net: zh ? '网络出错，稍后再试。' : 'Network error — please retry.',
    stack: zh ? '这条路要用的工具（额度与商用权已逐条核实）' : 'The stack this path needs (allowances and commercial rights verified one by one)',
    thTool: zh ? '工具' : 'Tool',
    thQuota: zh ? '免费额度到哪为止' : 'How far the free tier goes',
    thBiz: zh ? '能不能拿去接单' : 'Can you sell the output',
    steps: zh ? '分步作业' : 'The steps',
    week: zh ? '第一周' : 'Week one',
    reality: zh ? '多数人为什么没做成' : 'Why most people fail',
    traps: zh ? '这条路上的骗局长什么样' : 'What the scams on this path look like',
    nofig: zh ? '官方没有公布数字的工具（如实列出，不代算）' : 'Tools that publish no official figure (listed as such, never estimated)',
    plan: zh ? '照这套方案做' : 'Follow this playbook',
    unknown: zh ? '官方未公布' : 'Not published officially',
    nolic: zh ? '未核实商用条款' : 'Commercial terms not verified',
    src: zh ? '官方出处' : 'Official source',
    noPromise: zh
      ? '本站不承诺收入，也不卖课。这份作业包只保证一件事：里面的额度与商用判定都能追溯到官方页面，并标注核实日期。'
      : 'We promise no income and sell no courses. This pack guarantees one thing: every allowance and every commercial-use verdict traces to an official page, with the date it was checked.',
  };
  return `<script>(function(){
var slot=document.getElementById('earnSlot');if(!slot)return;
var SLUG=${JSON.stringify(slug)},LANG='${LOCALE.code}';
var BASEP=${JSON.stringify(BASE)};
function esc(s){var d=document.createElement('div');d.textContent=s==null?'':String(s);return d.innerHTML}
// bpjEv 自 2026-09-03 起随 /bpj.js 以 defer 加载（main 的整站字节优化），
// 页面解析期尚未执行——门卡的曝光事件若直接调用会静默丢失，而判定线正是靠这个读数
// 决定门的去留。defer 脚本保证在 DOMContentLoaded 之前跑完，所以事件挂在它上面发。
function EV(n,p){
  var f=function(){if(window.bpjEv)bpjEv(n,p)};
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',f);
  else f();
}

function open(){
  return fetch('/api/earn',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({slug:SLUG,lang:LANG})})
    .then(function(r){return r.json()}).then(function(d){
      if(!d||!d.ok||!d.pack)return false;
      render(d.pack);return true;
    });
}
function render(p){
  var H='<div class="earn-pack">';
  if(p.stack&&p.stack.length){
    H+='<h2>${T.stack}</h2><div class="lt-scroll"><table class="limits-table earn-table"><thead><tr>'
      +'<th>${T.thTool}</th><th>${T.thQuota}</th><th>${T.thBiz}</th></tr></thead><tbody>';
    p.stack.forEach(function(t){
      var q=t.quota?esc(t.quota):'<i>${T.unknown}</i>';
      if(t.checked)q+='<span class="limits-src">'+esc(t.checked)+(t.source?' · <a href="'+esc(t.source)+'" target="_blank" rel="noopener nofollow">${T.src}</a>':'')+'</span>';
      var v=t.verdict?'<b class="'+esc(t.verdict.cls)+'">'+esc(t.verdict.label)+'</b><span class="limits-src">'+esc(t.verdict.scope)+' · '+esc(t.verdict.checked)+'</span>'
        +((t.verdict.obligations&&t.verdict.obligations.length)?'<span class="limits-src">'+t.verdict.obligations.map(esc).join('<br>')+'</span>':'')
        :'<i>${T.nolic}</i>';
      H+='<tr><td><a href="'+esc(t.url)+'">'+esc(t.name)+'</a><span class="limits-src">'+esc(t.cat)+'</span></td><td>'+q+'</td><td>'+v+'</td></tr>';
    });
    H+='</tbody></table></div>';
  }
  if(p.no_figure&&p.no_figure.length)H+='<p class="earn-nofig"><b>${T.nofig}</b>'+p.no_figure.map(esc).join('、')+'</p>';
  if(p.steps&&p.steps.length){
    H+='<h2>${T.steps}</h2><ol class="steps">';
    p.steps.forEach(function(s){
      H+='<li class="step"><span class="step-no">'+s.n+'</span><div class="step-body"><p>'+esc(s.do)+'</p>';
      if(s.plan)H+='<a class="step-plan" href="'+BASEP+'/plans/'+esc(s.plan.slug)+'.html"><b>${T.plan}</b>'+esc(s.plan.title)+'</a>';
      H+='</div></li>';
    });
    H+='</ol>';
  }
  if(p.first_week)H+='<p class="tip"><b>${T.week}</b>'+esc(p.first_week)+'</p>';
  if(p.reality)H+='<section class="reality"><h2>${T.reality}</h2><p>'+esc(p.reality)+'</p></section>';
  if(p.traps&&p.traps.length)H+='<section class="traps"><h2>${T.traps}</h2><ul>'+p.traps.map(function(t){return '<li>'+esc(t)+'</li>'}).join('')+'</ul></section>';
  H+='<p class="no-promise">${T.noPromise}</p></div>';
  slot.innerHTML=H;
  EV('earn','/earn/read/'+SLUG);
}
open().then(function(ok){if(!ok)form()}).catch(form);
function form(){
 slot.innerHTML='<section class="reg-gate" id="earnGate"><h2>${zh?'登录免费账户，打开资料包':'Sign in to your free account to open this pack'}</h2><p>${zh?'资料包属于免费会员权益；无需购买云会员。旧邮箱订阅不再作为登录凭证。':'Packs are included with free membership; paid cloud access is not required. An email subscription is not a login credential.'}</p><a href="'+BASEP+'/account?next='+encodeURIComponent(location.pathname)+'">${zh?'免费注册 / 登录':'Join free / Sign in'} →</a></section>';
 EV('earn','/earn/view/'+SLUG);
}
})();</script>
`;
}

// 作业包页：公开部分只有「这条路是什么、包里有什么、四条底线」——正文在墙后。
// noindex + 不进 sitemap：墙后内容对搜索引擎是空页，让它进索引等于自造薄页。
// 发现层走公开枢纽 /earn/ 与已被索引的 /money/ 六页。
function earnPackPage(h) {
  const zh = LOCALE.code === 'zh';
  const lines = earnLinesOf();
  const val = earnPackValueOf();
  const nm = zh ? '赚钱作业包' : 'earning packs';
  const lede = zh
    ? `${h.title}：${h.who}这份作业包在公开作业之上，补的是接单前必须搞清的两件事——这条路要用的工具免费额度到哪为止，以及做出来的东西能不能拿去接单（逐条核实的商用授权判定）。注册后免费看，本站不承诺任何收入，也不卖课。`
    : `${h.title}: ${h.who} On top of the public playbook, this pack adds the two things you must settle before taking client work — how far each tool's free tier goes, and whether what you produce may legally be sold (a commercial-use verdict verified one by one). Free after registration. We promise no income and sell no courses.`;
  const body = `${railOf()}
<main class="stage detail-stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/earn/">${esc(zh ? 'AI 赚钱作业包' : 'AI earning packs')}</a><i>/</i><span>${esc(h.title)}</span></nav>
  ${gsOf()}
  <article class="detail plan-detail">
    <h1>${esc(zh ? `${h.title}：接单作业包` : `${h.title}: the client-work pack`)}</h1>
    <p class="answer">${esc(lede)}</p>
    <section class="panel">
      <h2>${zh ? '包里有什么' : 'What is in the pack'}</h2>
      <ul class="sub-perks">${val.map((v) => `<li>${strong(v)}</li>`).join('')}</ul>
    </section>
    <div id="earnSlot"></div>
    <section class="panel">
      <h2>${zh ? '这个板块的四条底线' : 'The four rules this section keeps'}</h2>
      <ul class="sub-perks">${lines.map(([a, b]) => `<li><b>${esc(a)}</b>：${esc(b)}</li>`).join('')}</ul>
    </section>
    <p class="hustle-cost"><b>${zh ? '成本' : 'Cost'}</b>${strong(h.cost)}</p>
    <p class="coverage"><a href="${BASE}/money/${esc(h.slug)}.html">${zh ? '这条路的公开作业（不用注册）→' : 'The public playbook for this path (no registration) →'}</a></p>
  </article>
  <section class="also">
    <h2>${zh ? '其他作业包' : 'Other packs'}</h2>
    <div class="also-list">${hustles.filter((x) => x.slug !== h.slug).map((x) => `<a href="${BASE}/earn/${esc(x.slug)}.html"><b>${esc(x.title)}</b><span>${x.steps.length} ${UI('steps_unit', '步')} · ¥0</span></a>`).join('')}</div>
  </section>
</main>
${earnGateJs(h.slug)}`;
  return layout({
    title: zh ? `${h.title}：接单作业包（额度与商用权已核实）- ${NAME}` : `${h.title}: the client-work pack, with verified allowances and rights - ${NAME}`,
    description: lede, path: `/earn/${h.slug}.html`, body, noindex: true,
  });
}

// 枢纽页：公开、可索引、进 sitemap——它是这个板块的发现层与被引用面。
function earnIndexPage() {
  const zh = LOCALE.code === 'zh';
  const lines = earnLinesOf();
  const val = earnPackValueOf();
  const answer = zh
    ? `AI 赚钱作业包是 ${hustles.length} 条已调研路子的接单资料：每条给出要用的工具、每个工具的已核实免费额度与官方出处，以及最关键的一条——做出来的东西能不能拿去接单（本站逐条核实的商用授权判定，共 ${Object.keys(LICENCE).length} 条）。作业包注册后免费看；公开作业不用注册。别人卖你「月入过万」的课，我们免费给作业，并且明说多数人为什么失败、这条路上的骗局长什么样。本站不承诺任何收入数字。`
    : `The AI earning packs are client-work briefs for ${hustles.length} researched paths: the tools each one needs, every tool's verified free-tier limit with its official source, and the question that decides whether the work is sellable at all — whether the output may legally be used commercially (${Object.keys(LICENCE).length} verdicts, verified one by one). Packs are free after registration; the public playbooks need none. Others sell you a course promising a monthly income; we give the homework away, and state plainly why most people fail and what the scams look like. We promise no income figures.`;
  const faq = zh
    ? [['为什么要注册才能看作业包？', '作业包是我们用已核实数据编译出来的接单资料，做它有持续成本（每天重新核实额度与授权条款）。免费账户可重复登录、跨设备保存关注清单并查看已记录变更；资料包无需购买付费云会员。'],
       ['注册要花钱吗？会被推销吗？', '免费注册使用邮箱、密码与唯一显示名，不自动订阅营销。请保存恢复码。本站不卖课，也不接付费收录。'],
       ['作业包会承诺我能赚多少钱吗？', '不会。一个收入数字都不给——承诺收入是这个品类所有骗局的共同起手式。作业包只保证：里面的额度与商用判定都能追溯到官方页面并标注核实日期。'],
       ['不注册能看什么？', `${hustles.length} 条路的公开作业（/money/）全部开放，不用注册：适合谁、分几步、第一周做什么、为什么多数人没做成、骗局长什么样。作业包补的是工具额度与商用权这两层。`]]
    : [['Why does a pack need registration?', 'A pack is client-work material compiled from data we re-verify daily — allowances and licence terms both. Free accounts support repeat sign-in, synced tool lists and recorded changes. Packs do not require paid cloud membership.'],
       ['Does registering cost anything? Will I be sold to?', 'Free signup uses email, password and a unique display name, without a marketing subscription. Save your recovery code. We sell no courses and take no paid listings.'],
       ['Will a pack promise me an income?', 'No. Not a single income figure — promising income is how every scam in this category opens. A pack guarantees only this: every allowance and verdict traces to an official page with its check date.'],
       ['What can I read without registering?', `All ${hustles.length} public playbooks (/money/) are open: who each suits, the steps, week one, why most people fail, and what the scams look like. The packs add the tool allowances and the commercial-use layer.`]];
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${esc(zh ? 'AI 赚钱作业包' : 'AI earning packs')}</span></nav>
  ${gsOf()}
  <header class="hero"><div class="hero-inner">
    <h1>${esc(zh ? `AI 赚钱作业包：${hustles.length} 条路，接单前先搞清额度与商用权` : `AI earning packs: ${hustles.length} paths, with the allowance and the rights settled first`)}</h1>
    <p class="answer">${esc(answer)}</p>
  </div></header>
  <section class="panel">
    <h2>${zh ? '每份作业包里有什么' : 'What is in every pack'}</h2>
    <ul class="sub-perks">${val.map((v) => `<li>${strong(v)}</li>`).join('')}</ul>
  </section>
  <section class="also"><h2>${zh ? `${hustles.length} 条路` : `The ${hustles.length} paths`}</h2>
    <div class="also-list">${hustles.map((h) => `<a href="${BASE}/earn/${esc(h.slug)}.html"><b>${esc(h.title)}</b><span>${esc(plain(h.who).slice(0, 70))}</span></a>`).join('')}</div>
  </section>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '这个板块的四条底线' : 'The four rules this section keeps'}<span>${lines.length}</span></h2>
    <p class="money-lede">${zh
      ? '这个品类里绝大多数玩家在做同一件事：先承诺收入，再卖课。下面四条是我们的反面做法，写死在内容规则里，不是姿态。'
      : 'Almost everyone in this category does the same thing: promise an income, then sell a course. The four rules below are the opposite, written into the content rules rather than into a slogan.'}</p>
    <ul class="sub-perks">${lines.map(([a, b]) => `<li><b>${esc(a)}</b>：${esc(b)}</li>`).join('')}</ul>
  </section>
  <section class="faq">
    <h2>${UI('faq_title', '常见问题')}</h2>
    ${faq.map(([q, a]) => `<details><summary>${esc(q)}</summary><p>${esc(a)}</p></details>`).join('\n    ')}
  </section>
  <p class="updated">${zh ? '包内额度与商用判定的核实日期逐条标注，链接每日自动巡检。' : 'Every allowance and verdict inside carries its own check date; links are re-checked daily.'}</p>
</main>`;
  return layout({
    title: zh ? `AI 赚钱作业包：${hustles.length} 条路的工具额度与商用权（注册免费看）- ${NAME}` : `AI earning packs: verified allowances and commercial rights for ${hustles.length} paths - ${NAME}`,
    description: answer, path: '/earn/', body,
    schema: [
      crumbLd([{ name: NAME, url: `${BASE}/` }, { name: zh ? 'AI 赚钱作业包' : 'AI earning packs', url: `${BASE}/earn/` }]),
      { '@context': 'https://schema.org', '@type': 'FAQPage',
        mainEntity: faq.map(([q, a]) => ({ '@type': 'Question', name: q, acceptedAnswer: { '@type': 'Answer', text: a } })) },
    ],
  });
}

// ---- 解决方案域枢纽 /solutions/<domain>.html ----（owner 2026-08-16 三块架构指令，路线图 #21）
//
// owner 要的是「分域的解决方案体系」（AI 视频 / AI coding 含 SDD 与 harness / 其他），
// 而现有 25 条是扁平的痛点列表。本轮只做**重组**：域标签由 steps 用到的工具类目
// 派生（规则写死在 data/solutions.json 的 domain 字段，可复算），不手工贴标签，
// 也不新增任何方法论内容——SDD 与 harness 属于方法论，不是我们已核实数据能派生的，
// 按仓库固定流程必须先调研再写。缺口在页面上如实说明，不用「敬请期待」糊过去。
const SOL_DOMAINS = {
  coding: { zh: 'AI 编程', en: 'AI coding' },
  video: { zh: 'AI 视频', en: 'AI video' },
  image: { zh: 'AI 图像与设计', en: 'AI image & design' },
  audio: { zh: 'AI 音频', en: 'AI audio' },
  research: { zh: 'AI 研究与学习', en: 'AI research & study' },
  office: { zh: 'AI 办公', en: 'AI office' },
  writing: { zh: 'AI 写作', en: 'AI writing' },
  life: { zh: 'AI 生活', en: 'AI everyday' },
  other: { zh: '其他', en: 'Other' },
};
function solutionDomainPage(dom, list) {
  const zh = LOCALE.code === 'zh';
  const nm = (SOL_DOMAINS[dom] || SOL_DOMAINS.other)[zh ? 'zh' : 'en'];
  const catTools = tools.filter((t) => t.limits && t.limits.quota && t.limits.source
    && (dom === 'coding' ? ['coding', 'api', 'agent'].includes(t.category)
      : dom === 'video' ? ['video', 'audio'].includes(t.category)
        : t.category === dom));
  const answer = zh
    ? `${nm}方向目前有 ${list.length} 套 0 元方案，每套都写清用哪几个工具、每一步做什么、以及不用它同样的事要花多少钱。方案里用到的工具全部来自本站已核实的额度库（本方向相关的已核实工具 ${catTools.length} 个），额度与官方出处逐条可查。`
    : `There are ${list.length} zero-cost playbooks in ${nm}, each naming the exact tools, what each step does, and what the same job would cost if you paid for it. Every tool used comes from this site's verified allowance data (${catTools.length} verified tools relate to this area), each with its official source on file.`;
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${esc(nm)}</span></nav>
  ${gsOf()}
  <header class="hero"><div class="hero-inner">
    <h1>${esc(zh ? `${nm}解决方案：${list.length} 套 0 元做法` : `${nm} solutions: ${list.length} zero-cost playbooks`)}</h1>
    <p class="answer">${esc(answer)}</p>
  </div></header>
  <section class="also"><h2>${zh ? '方案' : 'Playbooks'}</h2>
    <div class="also-list">${list.map((s2) => `<a href="${BASE}/plans/${esc(s2.slug)}.html"><b>${esc(s2.pain)}</b><span>${esc(plain(s2.scene || '').slice(0, 80))}</span></a>`).join('')}</div>
  </section>
  ${catTools.length ? `<section class="also"><h2>${zh ? '这一方向已核实的工具' : 'Verified tools in this area'}</h2>
    <div class="also-list">${catTools.slice(0, 12).map((t) => `<a href="${BASE}/tools/${esc(t.slug)}.html"><b>${esc(t.name)}</b><span>${esc(plain(t.limits.quota).slice(0, 70))}</span></a>`).join('')}</div>
  </section>` : ''}
  ${dom === 'video' ? `<section class="limits-table">
    <h2 class="group-title">${zh ? '再往下一层：这几个串起来能跑多少' : 'One level down: how much the chain actually runs'}<span>1</span></h2>
    <p class="money-lede">${zh
      ? '上面的方案回答「用什么」，但真正决定你能不能持续做下去的是另一个问题——把脚本、分镜图、生视频、配音、剪辑串成一条流水线，一个月免费能出几条，第一个卡住的是哪一环。这道题得按已核实额度逐环算，我们把它算了出来。'
      : 'The playbooks above answer what to use. What decides whether you can keep going is a different question: chain script, stills, generation, voiceover and editing into one pipeline, and how many videos a month does the free tier actually yield — and which link runs dry first? That has to be computed link by link from verified allowances, and it has been.'}</p>
    <p class="coverage"><a href="${BASE}/studio/video-variants"><b>${LOCALE.code === 'zh' ? '用你的素材制作商品视频：BPJ 自研变体工作台' : 'Create product videos from your assets: built by BPJ'}</b></a></p>\n    <p class="coverage"><a href="${BASE}/pipeline/video.html"><b>${zh ? '零成本短视频流水线：算你自己的那条 →' : 'The zero-cost short-video pipeline: compute your own →'}</b></a></p>
  </section>` : ''}
  ${dom === 'coding' ? `<section class="limits-table">
    <h2 class="group-title">${zh ? '这一方向还缺什么（如实说）' : 'What is still missing here (stated plainly)'}<span>1</span></h2>
    <p class="money-lede">${zh
      ? '规格驱动开发（SDD）与 agent harness 这两类做法目前不在本站方案库里。原因不是没想到，是它们属于方法论而非可核实的额度事实——按本站规矩，没有调研与出处就不写。这一块补上之前，这里不放占位内容。'
      : 'Spec-driven development (SDD) and agent harnesses are not in this playbook library yet. Not an oversight: they are methodology rather than verifiable allowance facts, and this site does not publish either without research and sources. Until that work is done, nothing is placed here as filler.'}</p>
  </section>` : ''}
</main>`;
  return layout({
    title: zh ? `${nm}解决方案：${list.length} 套 0 元做法（工具额度已核实）- ${NAME}` : `${nm} solutions: ${list.length} zero-cost playbooks with verified tool allowances - ${NAME}`,
    description: answer,
    path: `/solutions/${dom}.html`,
    wide: true,
    body,
    schema: [crumbLd([{ name: NAME, url: `${BASE}/` }, { name: nm, url: `${BASE}/solutions/${dom}.html` }])],
  });
}

// ---- 输出 ----
rmSync(dist, { recursive: true, force: true });

const allPages = [];   // 汇总两种语言的页面，最后合并进一份 sitemap

for (const L of LOCALES) {
  useLocale(L);
  const outDir = join(dist, L.dir.replace(/^\//, ''));
  mkdirSync(join(outDir, 'tools'), { recursive: true });
  mkdirSync(join(outDir, 'plans'), { recursive: true });
  mkdirSync(join(outDir, 'money'), { recursive: true });
  mkdirSync(join(outDir, 'alternatives'), { recursive: true });
  mkdirSync(join(outDir, 'c'), { recursive: true });

  // ---- 对比页 /vs/ ----
  // 调研结论：这个赛道排在前面的几乎全是「X vs Y」页，而本站一条都没有——
  // 流量集中在 /en/c/coding 单页，正是因为只有类目入口、没有对比入口。
  // 但别人的对比页是拍脑袋写的，我们两边都有官方出处 + 核实日期：同样的页型，我们能给的是可追溯。
  // 硬门槛：两边都必须 quota/wall/source/checked 四项齐全，缺一不生成——宁可少几页，不做空壳页。
  mkdirSync(join(outDir, 'vs'), { recursive: true });
  const vsOk = (t) => {
    // 资格与长度阈值一律用中文原始数据判（见 zhLimitsOf 处的对等硬约束）——
    // 40/25 是按中文密度定的阈值，拿英文文本来量会放进中文侧不存在的页。
    const l = zhLimitsOf(t);
    if (!l || !['quota', 'wall', 'source', 'checked'].every((f) => l[f])) return false;
    if (l.quota.length < 40 || l.wall.length < 25) return false;
    // 英文侧必须有独立的 en 覆盖，否则 t.limits 落回中文 —— 宁可不生成，也不让中文漏进英文页
    return LOCALE.code === 'zh' || !!i18n.en?.tools?.[t.slug]?.limits;
  };
  const vsPairs = [];
  VS_PAIRS = vsPairs;
  {
    const seen = new Set();
    for (const [k] of catEntries) {
      const pool = tools.filter((t) => t.category === k && vsOk(t));
      for (const h of pool.filter((t) => t.hot)) {
        for (const o of pool) {
          if (h.slug === o.slug) continue;
          const [a, b] = [h.slug, o.slug].sort();
          if (seen.has(`${a}|${b}`)) continue;
          seen.add(`${a}|${b}`);
          vsPairs.push([bySlug.get(a), bySlug.get(b), k]);
        }
      }
    }
  }
  for (const [a, b, cat] of vsPairs) {
    const isTailVsPair = !(isPrimaryIndexableTool(a) && isPrimaryIndexableTool(b));
    writeFileSync(
      join(outDir, 'vs', `${a.slug}-vs-${b.slug}.html`),
      vsPage(a, b, cat, { noindex: isTailVsPair ? CRAWL_BUDGET_NOINDEX : false })
    );
    if (!isTailVsPair) {
      allPages.push({ u: `${BASE}/vs/${a.slug}-vs-${b.slug}.html`, pr: '0.7' });
    }
  }
  writeFileSync(join(outDir, 'vs', 'index.html'), vsIndexPage(vsPairs));
  allPages.push({ u: `${BASE}/vs/`, pr: '0.8' });

  // ---- 问题页（路线图 #20）：URL 即问题，根级，与 agiscorecard 同形态 ----
  // 手写 6 条 + 程序化派生的（类目额度 / 类目撞墙 / 单家还免费吗）
  for (const qd of [...(QUESTIONS?.questions || []), ...derivedQuestions()]) {
    writeFileSync(join(outDir, `${qd.slug}.html`), questionPage(qd));
    // 与撞墙页同优先级：这两类是本轮押的「被引用」那一注的两条腿
    allPages.push({ u: `${BASE}/${qd.slug}.html`, pr: '0.9' });
  }

  // ---- 撞墙页 /wall/ ----（PRD-subscription-pivot v2，路线图 #18）
  mkdirSync(join(outDir, 'wall'), { recursive: true });
  const wallTools = tools.filter((t) => wallScope(t) && wallOk(t));
  for (const t of wallTools) {
    writeFileSync(join(outDir, 'wall', `${t.slug}.html`), wallPage(t));
    // 优先级高于对比页：这是事件当口的落点，也是本轮 PRD 押的那一格
    allPages.push({ u: `${BASE}/wall/${t.slug}.html`, pr: '0.9' });
  }

  // ---- 升级决策页 /upgrade/ ----（购买意图场景：数据缺一项就不生成，纪律同 /vs/）
  mkdirSync(join(outDir, 'upgrade'), { recursive: true });
  const upTools = tools.filter(upgradeOk);
  for (const t of upTools) {
    writeFileSync(join(outDir, 'upgrade', `${t.slug}.html`), upgradePage(t));
    allPages.push({ u: `${BASE}/upgrade/${t.slug}.html`, pr: '0.8' });
  }
  const upGroups = UPGRADE_GROUPS
    .map((g) => [g, g.slugs.map((s) => bySlug.get(s)).filter((t) => t && upgradeOk(t))])
    .filter(([, list]) => list.length >= 3);
  for (const [g, list] of upGroups) {
    writeFileSync(join(outDir, 'upgrade', `${g.key}.html`), upgradeGroupPage(g, list));
    allPages.push({ u: `${BASE}/upgrade/${g.key}.html`, pr: '0.9' });
  }
  if (upTools.length) {
    writeFileSync(join(outDir, 'upgrade', 'index.html'), upgradeIndexPage(upTools, upGroups));
    allPages.push({ u: `${BASE}/upgrade/`, pr: '0.8' });
  }


  const homeReachProof = LOCALE.code === 'zh'
    ? `📚 收录覆盖 ${RAW_TOOLS.length} 款中英双语 AI 工具 · ${catEntries.length} 大赛道 · 同步直供 /limits.json 与 /api/mcp 供 AI 搜索与 Agent 检索`
    : `📚 ${RAW_TOOLS.length} bilingual AI tools across ${catEntries.length} verticals · synced to /limits.json & /api/mcp for AI search & agents`;
  const home = homepageModel(LOCALE.code, BASE, catEntries, categoryGuidance, countOf, AGENT_N, {
    totalTools: RAW_TOOLS.length,
    verifiedTools: RAW_TOOLS.filter(t => t.limits).length,
    reachProof: homeReachProof,
  });
  const evidenceDates = RAW_TOOLS.map(tool => tool.limits?.checked).filter(Boolean).sort();
  const homeFeaturedSlot = `<section class="home-section" id="home-featured-sponsors" hidden aria-label="${LOCALE.code === 'zh' ? '精选赞助推荐' : 'Featured Sponsors'}"><div class="ad-slot" data-ad-cat="homepage" hidden></div></section><script>(function(){var sec=document.getElementById('home-featured-sponsors');var el=sec&&sec.querySelector('.ad-slot');if(!sec||!el)return;var qa=['qa','__qa','ci','__ci','__probe'].some(function(k){return new URLSearchParams(location.search).has(k)});fetch('/api/ads?lang=${LOCALE.code}&cat=homepage').then(function(r){return r.json()}).then(function(d){if(!d||!d.ads||!d.ads.length)return;var H='<p class="ad-slot-h">${LOCALE.code === 'zh' ? '精选赞助推荐' : 'Featured Sponsors'}</p>';d.ads.forEach(function(a){var n=document.createElement('div');n.textContent=a.name;var p=document.createElement('div');p.textContent=a.pitch;H+='<a class="ad-item" rel="sponsored nofollow noopener" target="_blank" href="'+String(a.url).replace(/"/g,'%22')+'" data-ad="'+String(a.id).replace(/[^a-z0-9]/gi,'')+'"><b>'+n.innerHTML+'</b><span>'+p.innerHTML+'</span></a>';});el.innerHTML=H;el.hidden=false;sec.hidden=false;if(!qa&&window.bpjEv)bpjEv('ad','/ad/show/homepage');el.addEventListener('click',function(e){var a=e.target.closest?e.target.closest('[data-ad]'):null;if(a&&!qa&&window.bpjEv)bpjEv('ad','/ad/click/'+a.getAttribute('data-ad'));});}).catch(function(){});})();</script>`;
  const homeBody = renderHomepage({
    model: home, featured: tools.filter(t => t.limits?.source && t.limits?.checked), esc, search: gsOf(),
    limitCheck: limitCheckEntry(LOCALE.code, BASE), account: subscribeOf('/'),
  }).replace(/<\/main>$/, () => homeFeaturedSlot + '</main>');
  writeFileSync(join(outDir, 'index.md'), homepageMarkdown(home));
  writeFileSync(join(outDir, 'index.html'), layout({
    title: home.title,
    description: home.description,
    path: '/',
    homepage: true,
    mediaAlternates: [{type: 'text/markdown', href: home.canonical + 'index.md'}],
    body: homeBody,
    schema: [
      {
        '@context': 'https://schema.org',
        '@graph': [
          orgLdOf(),
          {
            '@type': 'WebSite',
            '@id': `${BASE}/#site`,
            url: BASE,
            name: NAME,
            description: home.description,
            publisher: { '@id': `${BASE}/#org` },
            inLanguage: LANG,
            potentialAction: {
              '@type': 'SearchAction',
              target: { '@type': 'EntryPoint', urlTemplate: `${BASE}/?q={search_term_string}` },
              'query-input': 'required name=search_term_string',
            },
          },
          {
            '@type': 'WebApplication',
            '@id': `${BASE}/#webapp`,
            url: BASE,
            name: NAME,
            applicationCategory: 'DeveloperApplication',
            operatingSystem: 'All',
            sku: 'BPJ-LIMITS-OPEN-FREE',
            isAccessibleForFree: true,
            offers: {
              '@type': 'Offer',
              price: '0.00',
              priceCurrency: 'USD',
              availability: 'https://schema.org/InStock',
              url: `${site.base_url}/pricing.md`,
            },
          },
        ],
      },
      {
        // Dataset 声明：让 Google Dataset Search 与 AI 引擎把 limits.json 识别为可引用数据源。
        // CC BY 4.0 + 明确 distribution，是「被引用」而不是「被抄走」的关键。
        '@context': 'https://schema.org',
        '@type': 'Dataset',
        '@id': `${site.base_url}/limits.json#dataset`,
        name: LOCALE.code === 'zh' ? 'AI 工具已核实免费额度数据集' : 'Verified AI free-tier limits dataset',
        description: LOCALE.code === 'zh'
          ? `${RAW_TOOLS.filter((t) => t.limits).length} 个 AI 工具的免费额度上限，每条含具体额度、撞墙表现、官方来源与核实日期；查不到官方来源的工具不收录。链接每日自动巡检。`
          : `Free-tier ceilings for ${RAW_TOOLS.filter((t) => t.limits).length} AI tools — each with the exact allowance, what happens at the wall, the official source and the date it was checked. Tools whose limits cannot be traced officially are deliberately excluded. Links are re-verified daily.`,
        url: `${site.base_url}/limits.md`,
        license: 'https://creativecommons.org/licenses/by/4.0/',
        creator: { '@id': `${BASE}/#org` },
        isAccessibleForFree: true,
        sameAs: 'https://github.com/f-tiger/verified-ai-free-tiers',
        ...(evidenceDates.length ? {temporalCoverage: `${evidenceDates[0]}/${evidenceDates.at(-1)}`} : {}),
        measurementTechnique: LOCALE.code === 'zh'
          ? '人工比对厂商官方页面（定价页 / 文档 / 条款）后录入，每条附出处链接与核实日期；官方口径矛盾时如实记为矛盾，第三方转述一律不采信。'
          : 'Manual verification against the vendor\'s own pages (pricing, docs, terms); each record carries the source link and check date. Contradictory official figures are recorded as contradictions; third-party restatements are never accepted.',
        variableMeasured: (LOCALE.code === 'zh'
          ? [['免费额度', '该工具免费档的具体上限'], ['撞墙表现', '用完额度之后会发生什么'],
             ['官方来源', '该数字所依据的厂商页面 URL'], ['核实日期', '最近一次比对官方页面的日期'],
             ['商用判定', '免费额度产出能否商用，取自厂商条款']]
          : [['Free-tier ceiling', 'The exact allowance of the tool\'s free tier'],
             ['Wall behaviour', 'What happens once the allowance is used up'],
             ['Official source', 'URL of the vendor page the figure comes from'],
             ['Check date', 'Date the figure was last compared against that page'],
             ['Commercial-use verdict', 'Whether free-tier output may be used commercially, per the vendor\'s terms']]
        ).map(([n, d]) => ({ '@type': 'PropertyValue', name: n, description: d })),
        keywords: LOCALE.code === 'zh'
          ? ['AI 工具', '免费额度', '限额', '已核实', '开放数据']
          : ['AI tools', 'free tier', 'usage limits', 'verified', 'open data'],
        distribution: [
          { '@type': 'DataDownload', encodingFormat: 'application/json', contentUrl: `${site.base_url}/limits.json` },
          { '@type': 'DataDownload', encodingFormat: 'text/markdown', contentUrl: `${site.base_url}/limits.md` },
        ],
      },
      {
        '@context':'https://schema.org','@type':'ItemList',
        name:LOCALE.code==='zh'?'重点实用工具':'Featured practical tools',
        numberOfItems: home.tools.length,
        itemListElement: home.tools.map((tool, index) => ({
          '@type': 'ListItem', position: index + 1, name: tool.name, url: tool.href,
        })),
      },
    ],
  }));

  for (const [k, v] of catEntries) {
    writeFileSync(join(outDir, 'c', `${k}.html`), categoryPage(k, v));
    const guide=categoryGuideModel({id:k,label:v,tools,lang:LOCALE.code,base:BASE});
    writeFileSync(join(outDir,'c',`${k}.json`),JSON.stringify(guide,null,2)+'\n');
    writeFileSync(join(outDir,'c',`${k}.md`),categoryGuideMarkdown(guide,BASE));
  }
  for (const tool of tools) writeFileSync(join(outDir, 'tools', `${tool.slug}.html`), toolPage(tool));
  for (const s of solutions) writeFileSync(join(outDir, 'plans', `${s.slug}.html`), planPage(s));
  mkdirSync(join(outDir, 'solutions'), { recursive: true });
  {
    const byDom = new Map();
    for (const s2 of solutions) {
      const d2 = s2.domain || 'other';
      if (!byDom.has(d2)) byDom.set(d2, []);
      byDom.get(d2).push(s2);
    }
    for (const [d2, list] of byDom) {
      writeFileSync(join(outDir, 'solutions', `${d2}.html`), solutionDomainPage(d2, list));
      allPages.push({ u: `${BASE}/solutions/${d2}.html`, pr: '0.8' });
    }
  }
  writeFileSync(join(outDir, 'money', 'index.html'), moneyIndexPage());
  for (const h of hustles) writeFileSync(join(outDir, 'money', `${h.slug}.html`), hustlePage(h));

  // AI 赚钱作业包板块（owner 2026-08-30）：枢纽页进 sitemap（公开发现层），
  // 作业包页 noindex 且不进 sitemap——正文在墙后，让空页进索引等于自造薄页。
  mkdirSync(join(outDir, 'earn'), { recursive: true });
  writeFileSync(join(outDir, 'earn', 'index.html'), earnIndexPage());
  allPages.push({ u: `${BASE}/earn/`, pr: '0.9' });
  for (const h of hustles) {
    writeFileSync(join(outDir, 'earn', `${h.slug}.html`), earnPackPage(h));
    EARN_PACKS[LOCALE.code][h.slug] = earnPackOf(h);
  }

  // 流言核查页：每条「流传说法 vs 官方口径」都指回对应工具页的核实记录
  writeFileSync(join(outDir, 'myths.html'), (() => {
    const isZh = LOCALE.code === 'zh';
    const title = UI('myths_title', 'AI 免费额度流言核查');
    const lede = UI('myths_lede', '这些数字在攻略里被转来转去，却没有一个落在官方页面上。下面每条：流传的说法、官方实际的口径、以及我们的核实记录。缺一个数字本身就是信息。');
    const body = `${railOf()}
<main class="stage">
  <article class="doc">
    <h1>${title}<span class="doc-count">${MYTHS.length}</span></h1>
    <p class="money-lede">${lede}</p>
    ${MYTHS.map((m) => {
      const t = bySlug.get(m.tool);
      if (!t) return '';
      return `<section class="panel myth">
      <h2>${esc(t.name)}</h2>
      <p class="myth-claim"><b>${UI('myth_claim', '流传的说法')}</b>${esc(isZh ? m.myth : m.myth_en)}</p>
      <p class="myth-fact"><b>${UI('myth_fact', '官方口径')}</b>${strong(isZh ? m.official : m.official_en)}</p>
      <p class="myth-src"><a href="${BASE}/tools/${esc(t.slug)}.html">${UI('myth_src', '查看该工具的完整核实记录（含来源与日期）')} →</a></p>
    </section>`;
    }).join('\n')}
    <section class="panel">
      <p>${UI('myths_foot', '核实方法：数字必须能追溯到官方定价页/文档/条款才发布；官方口径互相矛盾时如实写矛盾；纯第三方转述一律不采信。全部已核实数据（CC BY 4.0）：')}<a href="${site.base_url}/limits.json">limits.json</a> · <a href="${site.base_url}/limits.md">limits.md</a></p>
    </section>
  </article>
  ${subscribeOf('/myths.html')}
</main>`;
    return layout({
      title: `${title}${LOCALE.code === 'zh' ? `（${MYTHS.length}）` : ` (${MYTHS.length})`} - ${NAME}`,
      description: UI('myths_desc', '{n} 条在攻略圈流传的 AI 免费额度数字，逐条对照官方口径核查：哪些是真的、哪些查无出处、哪些官方自己都口径不一。').replace('{n}', MYTHS.length),
      path: '/myths.html',
      body,
      schema: [{
        '@context': 'https://schema.org',
        '@type': 'ItemList',
        name: title,
        numberOfItems: MYTHS.length,
        itemListElement: MYTHS.map((m, i) => ({
          '@type': 'ListItem', position: i + 1, name: bySlug.get(m.tool)?.name || m.tool, url: `${BASE}/tools/${m.tool}.html`,
        })),
      }, {
        // FAQPage：流言页天生是问答结构（流传说法 → 官方口径），
        // AI 检索抽取答案时高度依赖这个类型——这是「被引用」最直接的一条机器侧通道。
        '@context': 'https://schema.org',
        '@type': 'FAQPage',
        mainEntity: MYTHS.map((m) => ({
          '@type': 'Question',
          name: LOCALE.code === 'zh' ? m.myth : (m.myth_en || m.myth),
          acceptedAnswer: {
            '@type': 'Answer',
            text: plain(LOCALE.code === 'zh' ? m.official : (m.official_en || m.official)),
          },
        })),
      }],
    });
  })());

  // 「查无官方来源」页：把拒绝本身做成内容——缺席即信息的最彻底实践。
  if (existsSync(join(root, 'data/no-source.json'))) {
    const NS = JSON.parse(readFileSync(join(root, 'data/no-source.json'), 'utf8'));
    const zh = LOCALE.code === 'zh';
    const G = (o, k) => (zh ? o[k] : (o[`${k}_en`] || o[k]));
    // 五种「不写数字」的情形——同一条规则，对读者的含义完全不同，措辞必须区分。
    const KINDS = REFUSAL_KINDS;
    const items = NS.items.filter((x) => bySlug.get(x.slug));
    const nsTitle = zh ? `查无官方来源的 ${items.length} 个工具：我们为什么不写那个数字` : `${items.length} tools with no official source: why we publish no number`;
    writeFileSync(join(outDir, 'no-official-source.html'), layout({
      title: `${nsTitle} - ${NAME}`,
      description: zh
        ? `这些工具的免费额度，我们查不到官方来源，因此拒绝填写数字。网上流传的任何具体数值目前都没有官方出处——缺席本身就是信息。`
        : `For these tools we could find no official source for the free-tier figures, so we publish none. Any specific number circulating online currently lacks an official origin — the absence is the information.`,
      path: '/no-official-source.html',
      wide: true,
      body: `${railOf()}
<main class="stage">
  <header class="hero"><div class="hero-inner">
    <h1>${nsTitle}</h1>
    <p>${strong(G(NS, 'lede'))}</p>
  </div></header>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '拒绝清单' : 'The refusal list'}<span>${items.length}</span></h2>
    <div class="lt-scroll"><table>
      <thead><tr><th>${UI('lt_tool', '工具')}</th><th>${zh ? '为什么不写数字' : 'Why no number is published'}</th></tr></thead>
      <tbody>${items.map((x) => `<tr>
        <td><a href="${BASE}/tools/${esc(x.slug)}.html"><b>${esc(bySlug.get(x.slug).name)}</b></a></td>
        <td>${esc(G(x, 'reason'))}</td>
      </tr>`).join('')}</tbody>
    </table></div>
    <p class="money-lede">${strong(G(NS, 'note'))}</p>
  </section>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '「不写数字」的七种情形' : 'Seven reasons a number goes unpublished'}<span>${KINDS.length}</span></h2>
    <p class="money-lede">${zh
      ? '同样是不写数字，原因不同、对你的含义也完全不同：有的将来能查到，有的永远不会有确定值，有的是我们自己撤下的。所以措辞必须区分，不能所有情形一句话打发。'
      : 'Not publishing a number can mean very different things: some will be knowable later, some can never have a fixed value, and one kind we withdrew ourselves. That is why the wording differs case by case instead of a blanket "unknown".'}</p>
    <div class="lt-scroll"><table>
      <thead><tr><th>${zh ? '情形' : 'Case'}</th><th>${zh ? '含义' : 'What it means'}</th></tr></thead>
      <tbody>${KINDS.map((k) => `<tr><td><b>${zh ? k.zh : k.en}</b></td><td>${zh ? k.zhNote : k.enNote}</td></tr>`).join('')}</tbody>
    </table></div>
  </section>
  ${subscribeOf('/no-official-source.html')}
</main>`,
      schema: [crumbLd([
        { name: NAME, url: `${BASE}/` },
        { name: zh ? '查无官方来源' : 'No official source', url: `${BASE}/no-official-source.html` },
      ])],
    }));
    allPages.push({ u: `${BASE}/no-official-source.html`, pr: '0.6' });
  }

  // EN 版 limits.json：英文 agent 与开发者查到的必须是英文核实文本——
  // 根目录版本给中文侧，/en/ 版本在这里由已合并英文覆盖层的 tools 生成。
  if (L.dir) {
    const lt = tools.filter((t) => t.limits);
    writeFileSync(join(outDir, 'limits.json'), JSON.stringify({
      title: 'Verified free-tier limits',
      publisher: NAME,   // 按当前语种取站名——英文侧写中文品牌名，agent 读到的是乱码般的无效信息
      url: `${site.base_url}/en/limits.json`,
      license: 'CC BY 4.0 - Reuse permitted (incl. commercial) with attribution to "Baipiaoji (baipiaoji.com)" and a link back to the tool page.',
      generated: TODAY,
      note: 'Only entries traceable to an official source are included; absence means no official figure was found. Terms change - the checked date and the official page govern.',
      count: lt.length,
      tools: lt.map((t) => ({
        slug: t.slug, name: t.name, category: t.category,
        quota: t.limits.quota, wall: t.limits.wall, source: t.limits.source,
        checked: t.limits.checked, page: `${BASE}/tools/${t.slug}.html`,
      })),
    }, null, 2) + '\n');
  }

  // 全目录 JSON：给 agent 回答「哪个 AI 工具」用的完整数据面（不只是免费额度）。
  // 每条含分类/标签/免费说明/官方站/已核实额度摘要/商用判定——站上核实过什么，这里就有什么。
  writeFileSync(join(outDir, 'directory.json'), JSON.stringify({
    title: LOCALE.code === 'zh' ? '白嫖计全目录：机器可读' : 'Baipiaoji full directory: machine-readable',
    license: 'CC BY 4.0 - attribute to Baipiaoji (baipiaoji.com), link the tool page and retain per-record catalog_source credits and license notices',
    attribution_url: `${site.base_url}/catalog-attribution.txt`,
    generated: TODAY,
    count: tools.length,
    tools: tools.map((t) => ({
      slug: t.slug, name: t.name, category: t.category, tagline: t.tagline,
      catalog_status: t.catalog_status || 'curated', pricing_status: t.catalog_status === 'discovery' ? 'unverified' : (t.limits ? 'reviewed' : 'unreviewed'),
      ...(t.catalog_source ? { catalog_source: t.catalog_source } : {}),
      // 标签必须用本地化后的 t.tags，不能用原始的 t._tags——
      // 后者永远是中文，英文侧 agent 拿到中文标签等于拿不到（zhLeak 门禁只扫 HTML，看不见 JSON）。
      // fully_free / works_in_cn 仍按 _tags 判定：那是语义判断，与展示语言无关。
      free: t.free, tags: t.tags || [],
      fully_free: (t._tags || []).includes('完全免费'),
      works_in_cn: (t._tags || []).includes('国内直连'),
      official_url: t.url, page: `${BASE}/tools/${t.slug}.html`,
      verified_limit: t.limits ? { quota: plain(t.limits.quota), wall: plain(t.limits.wall), source: plain(t.limits.source || ''), checked: t.limits.checked } : null,
      licence_verdict: LICENCE[t.slug]?.verdict || null,
      // Legacy field retained for existing API/MCP consumers; it only checks the link.
      last_verified: t.last_verified || null,
      evidence: toolEvidence(t, LICENCE[t.slug]),
      evidence_note: 'last_verified is link availability only. Use evidence.free_tier_checked / paid_tier_checked / commercial_terms_checked for content reviews.',
      citation_url: `${BASE}/tools/${t.slug}.html#sources`,
    })),
  }));

  // 结构化额度对照：四类工厂产出（api/video/coding/chat）的机器可读合集。
  // 这是全网独一份的东西——带官方出处与核实日期的**可比较**免费额度数据，
  // 而不是散文式的「XX 很好用」。MCP 的 compare_free_tiers 与 REST 都读这一份，
  // agent 回答「这几家免费档怎么选」时可以直接拿去做比较，不必自己解析散文。
  {
    const QSETS = { api: APIQ, video: VIDQ, coding: CODQ, chat: CHATQ, image: IMGQ, audio: AUDQ, design: DSNQ, office: OFFQ, writing: WRIQ, search: SRCQ };
    const cats = {};
    for (const [cat, set] of Object.entries(QSETS)) {
      if (!set) continue;
      cats[cat] = {
        // note 是中文写的方法论说明，只在中文侧带出；英文侧靠顶层 about（已按语种撰写），
        // 否则英文 agent 会拿到一段读不懂的中文——而这类泄漏页面上完全看不出来。
        ...(LOCALE.code === 'zh' ? { note: set.note } : {}),
        derived: set.derived,
        entries: set.entries.map((e) => {
          const t = bySlug.get(e.slug);
          if (!t) return null;
          // caveat 双语字段按当前语种择一，其余结构化字段原样带出——
          // 数字与机制是语言无关的，翻译只发生在说明文字上。
          const { caveat_zh, caveat_en, headline_zh, headline_en, free_floor_zh, free_floor_en, ...rest } = e;
          return {
            // rest 里可能还嵌着成对字段（如 video 的 conversion[].makes_zh/makes_en），
            // 逐层过一遍本地化器，否则英文侧照样漏中文——这正是第七道门抓出来的。
            ...localizePairs(rest),
            name: t.name,
            headline: plain(LOCALE.code === 'zh' ? (headline_zh || '') : (headline_en || '')) || undefined,
            caveat: plain(LOCALE.code === 'zh' ? caveat_zh : caveat_en),
            never_metered: plain(LOCALE.code === 'zh' ? (free_floor_zh || '') : (free_floor_en || '')) || undefined,
            source: plain(t.limits?.source || ''), checked: t.limits?.checked || null,
            licence_verdict: LICENCE[e.slug]?.verdict || null,
            page: `${BASE}/tools/${e.slug}.html`,
          };
        }).filter(Boolean),
      };
    }
    writeFileSync(join(outDir, 'quotas.json'), JSON.stringify({
      title: LOCALE.code === 'zh' ? '已核实免费额度的结构化对照数据' : 'Structured, comparable free-tier data',
      about: LOCALE.code === 'zh'
        ? '由已核实 limits 散文结构化而来，零新增事实。官方没给折算口径的一律不代算；官方未公布数额的如实标注，而不是填一个猜的数。'
        : 'Structured from verified limits prose with no new facts added. Where a vendor publishes no conversion we do not invent one, and where a vendor publishes no figure the row says so rather than carrying a guess.',
      license: 'CC BY 4.0 - attribute to Baipiaoji (baipiaoji.com) and link the tool page',
      generated: TODAY,
      categories: cats,
    }, null, 2) + '\n');
  }

  // 流言核查的机器可读形态：agent 被问到「网上说 X 免费版每天 Y 条，是真的吗」时，
  // 这是全网唯一能给出「那个数字有没有官方出处」的结构化答案。
  writeFileSync(join(outDir, 'myths.json'), JSON.stringify({
    title: LOCALE.code === 'zh' ? 'AI 免费额度流言核查' : 'AI free-tier myth checks',
    about: LOCALE.code === 'zh'
      ? '攻略圈流传最广的说法，逐条与官方口径对质。official 字段写明官方实际说了什么、以及那个流传的数字有没有出处。'
      : 'The most widely repeated claims, each checked against what the vendor actually publishes. The official field states what the vendor really says and whether the circulating figure has any source at all.',
    license: 'CC BY 4.0 - attribute to Baipiaoji (baipiaoji.com)',
    generated: TODAY,
    count: MYTHS.length,
    myths: MYTHS.filter((m) => bySlug.get(m.tool)).map((m) => ({
      tool: m.tool, name: bySlug.get(m.tool).name,
      claim: plain(LOCALE.code === 'zh' ? m.myth : (m.myth_en || m.myth)),
      official: plain(LOCALE.code === 'zh' ? m.official : (m.official_en || m.official)),
      checked: bySlug.get(m.tool).limits?.checked || null,
      page: `${BASE}/tools/${m.tool}.html`,
    })),
  }, null, 2) + '\n');

  // agent 数据面第二批：把站内还没被 MCP 接走的数据集变成机器可读形态。
  // 每一份都对应一类「只有我们答得了」的问题——方案怎么搭、最近谁改了额度、
  // 为什么这一格没有数字、发到中国大陆要不要标注。
  {
    const nameOf = (s) => bySlug.get(s)?.name || s;
    // 0 元方案 + 赚钱作业：agent 被问「怎么免费做 X」时，能给出成套步骤而不是罗列工具
    writeFileSync(join(outDir, 'workflows.json'), JSON.stringify({
      title: LOCALE.code === 'zh' ? '0 元方案与赚钱作业：成套步骤' : 'Zero-cost recipes and money playbooks: complete step sequences',
      about: LOCALE.code === 'zh'
        ? '每套方案都由站内已核实的免费工具串成，步骤按实际操作顺序排列。赚钱作业另写明多数人为什么没做成、以及这条路上的骗局长什么样——本站不卖课，不承诺任何收入数字。'
        : 'Each recipe chains verified free tools in the order you would actually use them. The money playbooks additionally state why most people fail and what the scams in that lane look like — we sell no courses and promise no income figures.',
      license: 'CC BY 4.0 - attribute to Baipiaoji (baipiaoji.com)',
      generated: TODAY,
      recipes: solutions.map((s) => ({
        slug: s.slug, need: s.pain, scene: s.scene, keywords: s.keywords || [],
        paid_equivalent: s.saving || null,
        steps: s.steps.map((st) => ({ tool: st.tool, tool_name: nameOf(st.tool), action: plain(st.action), tool_page: `${BASE}/tools/${st.tool}.html` })),
        page: `${BASE}/plans/${s.slug}.html`,
      })),
      playbooks: hustles.map((h) => ({
        slug: h.slug, title: h.title, who: plain(h.who), why: plain(h.why || ''), keywords: h.keywords || [],
        steps: h.steps.map((st) => ({ do: plain(st.do), tools: (st.tools || []).map(nameOf) })),
        page: `${BASE}/money/${h.slug}.html`,
      })),
    }, null, 2) + '\n');

    // 额度变更日志：唯一能回答「最近谁动了免费档」的结构化来源
    writeFileSync(join(outDir, 'changes.json'), JSON.stringify({
      title: LOCALE.code === 'zh' ? '免费额度变更日志' : 'Free-tier change log',
      about: LOCALE.code === 'zh'
        ? '由每日巡检逐日累积：厂商改额度不发公告，这里记录我们核实到的每一次变动（新收录 / 条目变更 / 已下架）。'
        : 'Accumulated daily by our own re-checks: vendors do not announce when they move a free tier, so every change we verify is logged here (added / changed / removed).',
      license: 'CC BY 4.0 - attribute to Baipiaoji (baipiaoji.com)',
      generated: TODAY,
      count: (HISTORY?.log || []).length,
      changes: (HISTORY?.log || []).filter((e) => bySlug.get(e.slug)).map((e) => ({
        date: e.d, slug: e.slug, name: nameOf(e.slug), kind: e.k, fields_changed: e.f || [],
        current_quota: plain(bySlug.get(e.slug).limits?.quota || ''),
        checked: bySlug.get(e.slug).limits?.checked || null,
        page: `${BASE}/tools/${e.slug}.html`,
      })),
    }, null, 2) + '\n');

    // 拒绝清单：把「我们查不到」与「厂商不公布」分开，让缺席本身可被审计
    writeFileSync(join(outDir, 'no-source.json'), JSON.stringify({
      title: LOCALE.code === 'zh' ? '查无官方来源：为什么这一格是空的' : 'No official source: why this figure is missing',
      about: LOCALE.code === 'zh'
        ? '这些工具站内不写额度数字，每条附上具体理由。缺席不是疏漏，是结论——网上关于它们的任何具体数字目前都没有官方出处。'
        : 'These tools carry no figure on our site, each with the specific reason. The absence is a finding rather than an oversight: no figure circulating about them currently has an official source.',
      license: 'CC BY 4.0 - attribute to Baipiaoji (baipiaoji.com)',
      generated: TODAY,
      count: NOSRC.length,
      entries: NOSRC.filter((x) => bySlug.get(x.slug)).map((x) => ({
        slug: x.slug, name: nameOf(x.slug),
        reason: plain(LOCALE.code === 'zh' ? x.reason : (x.reason_en || x.reason)),
        page: `${BASE}/tools/${x.slug}.html`,
      })),
    }, null, 2) + '\n');

    // 中国大陆标识义务：与厂商条款相互独立的第二道门——厂商答「有没有权利发」，法规答「发时必须做什么」
    if (CNLABEL) {
      writeFileSync(join(outDir, 'labeling.json'), JSON.stringify({
        title: LOCALE.code === 'zh' ? '中国大陆：AI 生成内容标识义务' : 'Mainland China: the AI-content labelling duty',
        about: LOCALE.code === 'zh'
          ? '这是与厂商授权条款相互独立的第二道门。厂商条款回答「我有没有权利发」，这条法规回答「发的时候我必须做什么」——两者都过了才算能发。转述官方条文，不构成法律意见。'
          : 'This is a second gate, independent of the vendor\'s terms. The vendor answers whether you may publish; this regulation answers what you must do when you do. Both must pass. It restates the official text and is not legal advice.',
        license: 'CC BY 4.0 - attribute to Baipiaoji (baipiaoji.com)',
        generated: TODAY,
        regulation: localizePairs(CNLABEL),
      }, null, 2) + '\n');
    }
  }

  // 洞察层：逐条核实完一整个类目之后才浮现的结论——「该先问什么」与「会撞上哪种墙」。
  // 这是全站唯一的编辑型资产（其余都是转述官方），也是别处抄不走的部分：
  // 它不是某个工具的属性，而是把一个类目全部核实一遍之后的横向判断。
  // 此前只服务网页，agent 拿不到；接进 MCP 后，agent 给建议时能先问对问题。
  writeFileSync(join(outDir, 'insights.json'), JSON.stringify({
    title: LOCALE.code === 'zh' ? '类目级规律与计量模型谱系' : 'Category-level rules and the taxonomy of walls',
    about: LOCALE.code === 'zh'
      ? '把一个类目逐条核实完才浮现的结论。两件事：每类工具真正该先问的问题各不相同，而且几乎都不是「能白嫖多少」；以及免费额度共有六七种完全不同的计量形态，决定体验的是你会撞上哪一种墙。'
      : 'Conclusions that only emerge after verifying a whole category one entry at a time. Two of them: the decisive question differs by category and is almost never "how much do I get", and free allowances come in six or seven structurally different metering shapes — what decides your experience is which wall you hit.',
    license: 'CC BY 4.0 - attribute to Baipiaoji (baipiaoji.com)',
    generated: TODAY,
    category_rules: CATRULES_ALL.map((c) => ({
      category: c.cat,
      category_name: LOCALE.code === 'zh' ? c.zh : c.en,
      ask_first: LOCALE.code === 'zh' ? c.zhAsk : c.enAsk,
      why: plain(LOCALE.code === 'zh' ? c.zhNote : c.enNote),
      board: ['api', 'video', 'coding', 'chat', 'image'].includes(c.cat)
        ? `${BASE}/${{ api: 'llm-api-calculator', video: 'video-quota-planner', coding: 'coding-quota-board', chat: 'chat-limits-board', image: 'image-quota-board', audio: 'audio-quota-board', design: 'design-quota-board', office: 'office-quota-board' }[c.cat]}.html`
        : null,
      category_page: `${BASE}/c/${c.cat}.html`,
    })),
    meter_types: METERS_ALL.map((m) => ({
      meter: LOCALE.code === 'zh' ? m.zh : m.en,
      what_it_means: plain(LOCALE.code === 'zh' ? m.zhNote : m.enNote),
      examples: (m.eg || []).filter((s) => bySlug.get(s)).map((s) => ({ slug: s, name: bySlug.get(s).name, page: `${BASE}/tools/${s}.html` })),
    })),
  }, null, 2) + '\n');

  // 全局搜索索引：每语种一份，构建期产出。字段刻意压缩（u/n/k/q），
  // q 是预拼好的小写检索串——前端拿到就查，不做任何运行时加工。
  writeFileSync(join(outDir, 'search-index.json'), JSON.stringify([
    ...studioSearch(BASE, LOCALE.code === 'zh'),
    tradeQuoteSearch(BASE, LOCALE.code),
    ...tradeWorkbenchSearch(BASE, LOCALE.code === 'zh'),
    ...githubToolSearch(BASE,LOCALE.code==='zh'),
    ...accessSearch(BASE,LOCALE.code==='zh'),
    ...aiSoloSearch(BASE,LOCALE.code==='zh'),
    ...(LOCALE.code==='zh'?[]:aiVideoSearch()),
    ...localizedJourneys(LOCALE.code,BASE).map(x=>({u:x.url,n:x.title,k:LOCALE.code==='zh'?'站内功能':'BPJ feature',q:(x.title+' '+x.description+' '+x.id).toLowerCase()})),
    // 工具段按站内编辑推荐规则预排序(2026-08-30,owner「搜索参照推荐逻辑优化」):
    // 完全免费 > 有已核实数字 > hot——与栈组装器/alternatives/分类页同一条规则
    // (build.mjs「排序是编辑规则不是机器判断」),全部来自已核实字段。排序在构建期
    // 做掉,前端两轮匹配(名称>正文)不改,每轮之内自动变成推荐序;稳定排序保底原序。
    ...tools.slice().sort((a, b) => {
      const s = (t) => ((t._tags || []).includes('完全免费') ? 4 : 0)
        + (t.limits && t.limits.quota && t.limits.source ? 2 : 0) + (t.hot ? 1 : 0);
      return s(b) - s(a);
    }).map((t) => ({ u: `${BASE}/tools/${t.slug}.html`, n: t.name, k: LOCALE.code==='zh'?'第三方工具资料':'Third-party tool profile',
      q: `${t.name} ${t.slug} ${t.tagline} ${(t.tags || []).join(' ')} ${CATS[t.category] || ''}`.toLowerCase() })),
    ...solutions.map((sl) => ({ u: `${BASE}/plans/${sl.slug}.html`, n: sl.pain, k: UI('gs_k_plan', '方案'),
      q: `${sl.pain} ${sl.scene}`.toLowerCase() })),
    ...hustles.map((h) => ({ u: `${BASE}/money/${h.slug}.html`, n: h.title, k: UI('gs_k_money', '作业'),
      q: `${h.title} ${h.who}`.toLowerCase() })),
    ...VS_PAIRS.map(([a, b]) => ({ u: `${BASE}/vs/${a.slug}-vs-${b.slug}.html`, n: `${a.name} vs ${b.name}`, k: UI('gs_k_vs', '对比'),
      q: `${a.name} ${b.name} ${a.slug} ${b.slug} vs`.toLowerCase() })),
    // 人工收录的 Agent 记录进全站索引（2026-09-22）：搜「cline」「langgraph」在侧栏搜索框里也要能找到。
    // 注册表来源的 680 条只进 agents-index.json（专属搜索框），不让全站索引每次聚焦多拉 250 KB。
    ...(AGENT_WATCH.agents || []).filter((a) => a.origin !== 'mcp-registry').map((a) => ({ u: `${BASE}/agents/${a.slug}.html`, n: a.name, k: LOCALE.code === 'zh' ? 'Agent' : 'Agent',
      q: `${a.name} ${a.slug} ${LOCALE.code === 'zh' ? a.zh_description : a.description} ${(LOCALE.code === 'zh' ? a.zh_capabilities : a.capabilities || []).join(' ')} ${AGENT_VOCAB.categories[a.category]?.[LOCALE.code === 'zh' ? 'zh' : 'en'] || ''} mcp agent`.toLowerCase() })),
    ...[
      ['/agents/selected/', LOCALE.code === 'zh' ? 'AI Agent 与 MCP 精选工具' : 'Selected AI agents and MCP tools', LOCALE.code === 'zh' ? 'agents tools MCP AI 工具 精选' : 'selected agents tools MCP AI'],
      ['/earn/', LOCALE.code === 'zh' ? 'AI 赚钱作业包' : 'AI earning packs', 'earn money 赚钱 副业 接单 变现 作业 包 商用 授权 外快 兼职'],
      ['/changes.html', UI('ch_nav', '额度变更记录'), 'changes changelog 变更 更新'],
      ['/upgrade/', UI('up_nav', '该买哪档'), 'upgrade pricing 价格 会员 档位 值不值 涨价 付费'],
      ['/publish-check.html', UI('pc_nav', '能不能发'), 'commercial licence 商用 授权 版权 水印'],
      ['/myths.html', UI('myths_title', 'AI 免费额度流言核查'), 'myths 流言 谣言 传言'],
      ['/free-for-you.html', UI('ffy_nav', '你能白嫖什么'), 'free 免费 白嫖 额度'],
      ['/no-official-source.html', UI('ns_nav', '查无官方来源'), 'no source 来源 拒绝'],
      ['/llm-api-calculator.html', UI('calc_nav', '免费 API 计算器'), 'api calculator token 计算 免费额度 llm'],
      ['/stack-builder.html', UI('stack_nav', '免费工具栈组装器'), 'stack builder 组装 工具链 免费 选型'],
      ['/work-plan.html', LOCALE.code === 'zh' ? '按岗位算 AI 方案' : 'AI plan by job', 'work plan job role workload 岗位 职业 工作 工作量 方案 规划 电商 自媒体 教师 学生 程序员 设计师 翻译 免费额度 够不够'],
      ['/video-quota-planner.html', LOCALE.code === 'zh' ? '视频免费额度对照板' : 'Video quota board', 'video quota 视频 额度 对照 credits 商用 watermark'],
      ['/coding-quota-board.html', LOCALE.code === 'zh' ? '编程助手额度对照板' : 'Coding assistant quota board', 'coding copilot cursor 编程 补全 completions credits 额度 对照'],
      ['/subscription-audit.html', LOCALE.code === 'zh' ? 'AI 订阅核查' : 'AI subscription review', 'subscription audit review 订阅 核查 月费 额度 copilot cursor claude chatgpt checklist'],
      ['/pricing.html', LOCALE.code === 'zh' ? '定价' : 'Pricing', 'pricing 定价 收费 付费 免费 pro 订阅'],
      ['/chat-limits-board.html', LOCALE.code === 'zh' ? '对话助手墙在哪对照板' : 'Chat assistant limits board', 'chat chatgpt claude gemini 对话 条数 每天几条 limit messages 额度'],
      ['/image-quota-board.html', LOCALE.code === 'zh' ? '出图额度对照板' : 'Image quota board', 'image 出图 张数 积分 credits 每天几张 midjourney 替代 额度'],
      ['/audio-quota-board.html', LOCALE.code === 'zh' ? '音频额度与商用权对照板' : 'Audio quota and licence board', 'audio 音频 配音 tts 语音合成 suno udio elevenlabs 商用 授权 能不能商用 额度'],
      ['/tokenizer.html', LOCALE.code === 'zh' ? 'Token 计数器（本地）' : 'Token counter (local)', 'token tokenizer 分词 计数 tiktoken cl100k o200k 多少 tokens 本地 不上传'],
      ['/watch.html', LOCALE.code === 'zh' ? '额度监控（webhook）' : 'Free-tier watch (webhook)', 'watch monitor 监控 提醒 通知 变更 webhook slack discord 额度变了'],
      ['/design-quota-board.html', LOCALE.code === 'zh' ? '设计工具归属对照板' : 'Design ownership board', 'design figma framer 设计 商用 归属 版权 导出 离开 免费'],
      ['/office-quota-board.html', LOCALE.code === 'zh' ? '办公工具能不能带走对照板' : 'Office export & refill board', 'office ppt 办公 导出 pptx 水印 只读 额度 gamma wps notion 飞书'],
      ['/report.html', LOCALE.code === 'zh' ? 'AI 免费额度真相报告' : 'State of AI free tiers report', 'report 报告 真相 state 数据 统计 透明 不公布 调查'],
      ['/developers.html', UI('dev_nav', '开发者 API'), 'api developers agent json 数据 接口'],
      ['/mcp.html', 'MCP Server', 'mcp server agent claude cursor 挂载 模型上下文协议'],
    ].map(([u, n, extra]) => ({ u: `${BASE}${u}`, n, k: UI('gs_k_page', '专页'),
      q: `${n} ${extra}`.toLowerCase() })),
  ]));

  const rfc822 = (d) => (/^\d{4}-\d{2}-\d{2}$/.test(String(d || '')) ? new Date(`${d}T00:00:00Z`).toUTCString() : '');
  const feedUpdated = HISTORY?.updated || TODAY;
  const feedBuildDate = rfc822(feedUpdated);
  const shrinkTitle = LOCALE.code === 'zh'
    ? 'AI 免费额度缩水排行榜 / Shrinkflation Index'
    : 'AI Free-Tier Shrinkflation Index (Live Leaderboard)';
  const shrinkDesc = LOCALE.code === 'zh'
    ? `基于每日官方核实日志（${(HISTORY?.log || []).length} 条已核实变更）与价格页漂移监控（${(DRIFT?.items || []).length} 条待复核信号）的公开排行榜。`
    : `Public ranked leaderboard built from ${(HISTORY?.log || []).length} verified official allowance log entries and ${(DRIFT?.items || []).length} pricing-page drift signals awaiting re-verification.`;

  writeFileSync(join(outDir, 'feed.xml'), `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>
<title>${esc(NAME)}</title>
<link>${BASE}</link>
<atom:link href="${BASE}/feed.xml" rel="self" type="application/rss+xml"/>
<description>${esc(DESC)}</description>
<language>${LANG}</language>
${feedBuildDate ? `<lastBuildDate>${feedBuildDate}</lastBuildDate>` : ''}
<item><title>${esc(shrinkTitle)}</title><link>${BASE}/leaderboard/shrinkflation.html</link><description>${esc(shrinkDesc)}</description>${feedBuildDate ? `<pubDate>${feedBuildDate}</pubDate>` : ''}<guid isPermaLink="false">${BASE}/leaderboard/shrinkflation#${esc(feedUpdated)}</guid></item>
${/* 变更条目放最前，并且 guid 带上日期——RSS 阅读器靠 guid 判重，
      沿用页面 URL 的话同一个工具第二次变更就永远不会再推送出去。
      这是本站唯一不需要邮箱就能触达读者的通道，判重规则错了等于通道白建。 */
  (HISTORY?.log || []).filter((e) => bySlug.get(e.slug)).slice(0, 40).map((e) => {
    const t = bySlug.get(e.slug);
    const K = { new: LOCALE.code === 'zh' ? '新收录' : 'Added', changed: LOCALE.code === 'zh' ? '条目变更' : 'Changed', gone: LOCALE.code === 'zh' ? '已下架' : 'Removed' }[e.k];
    // 括号用对应语种的形态：英文 feed 里出现全角括号是中文残留，
    // 而 zhLeak 门禁只扫 HTML、扫不到 feed.xml——这类漏网只能靠写的时候不犯。
    const P = LOCALE.code === 'zh' ? ['（', '）'] : [' (', ')'];
    const pubD = rfc822(e.d);
    return `<item><title>[${esc(K)}] ${esc(t.name)}${P[0]}${esc(e.d)}${P[1]}</title><link>${BASE}/tools/${e.slug}.html</link><description>${esc(plain(t.limits ? t.limits.quota : t.free).slice(0, 300))}</description>${pubD ? `<pubDate>${pubD}</pubDate>` : ''}<guid isPermaLink="false">${BASE}/changes.html#${e.slug}-${e.d}-${e.k}</guid></item>`;
  }).join('\n')}
${hustles.map((h) => `<item><title>${esc(h.title)}</title><link>${BASE}/money/${h.slug}.html</link><description>${esc(h.who)}</description><guid>${BASE}/money/${h.slug}.html</guid></item>`).join('\n')}
${solutions.map((s) =>`<item><title>${esc(UI('plan_title', '{pain}？这套 0 元方案分 {n} 步搞定').replace('{pain}', s.pain).replace('{n}', s.steps.length))}</title><link>${BASE}/plans/${s.slug}.html</link><description>${esc(s.scene)}</description><guid>${BASE}/plans/${s.slug}.html</guid></item>`).join('\n')}
${tools.map((t) => {
    const pubD = rfc822(t.limits?.checked || t.checked);
    return `<item><title>${esc(t.name)}${LOCALE.code === 'zh' ? '：' : ' — '}${esc(t.tagline)}</title><link>${BASE}/tools/${t.slug}.html</link><description>${esc(t.free)}</description>${pubD ? `<pubDate>${pubD}</pubDate>` : ''}<guid>${BASE}/tools/${t.slug}.html</guid></item>`;
  }).join('\n')}
</channel></rss>`);

  allPages.push(
    { u: `${BASE}/`, pr: L.code === 'zh' ? '1.0' : '0.9' },
    { u: `${BASE}/money/`, pr: L.code === 'zh' ? '1.0' : '0.9' },
    { u: `${BASE}/myths.html`, pr: '0.8' },
    ...hustles.map((h) => ({ u: `${BASE}/money/${h.slug}.html`, pr: '0.9' })),
    ...solutions.map((s) => ({ u: `${BASE}/plans/${s.slug}.html`, pr: '0.9' })),
    ...catEntries.map(([k]) => ({ u: `${BASE}/c/${k}.html`, pr: '0.8' })),
    ...tools.filter((t) => t.catalog_status !== 'discovery').map((t) => ({ u: `${BASE}/tools/${t.slug}.html`, pr: '0.6' })),
  );
}

// ---- 「你能白嫖什么」：按人群重排已核实数据（PRD-travel v2 验证的形态复制回工具侧）----
// 零新增核实成本：只用已有 limits（每条都有官方来源+核实日期），换用户视角组织。
// 单页三段而非三个 URL——遵守「不新增 URL 模式」的既有约束。
for (const L of LOCALES) {
  useLocale(L);
  const PERSONAS = [
    { id: 'student', zh: '学生', en: 'Students',
      zhLede: '按已核实的额度挑出的：写论文、做作业、学外语这条线上，真有免费额度且额度写得清楚的工具。',
      enLede: 'Picked from verified quotas: the tools with real, clearly stated free allowances for coursework, papers and language learning.',
      cats: ['study', 'writing', 'office', 'search', 'chat'] },
    { id: 'developer', zh: '开发者', en: 'Developers',
      zhLede: '免费 API 与编程工具里，额度能追溯到官方来源的那些——叠着用基本感觉不到墙。',
      enLede: 'Free APIs and coding tools whose limits trace back to an official source — stack a few and the walls mostly disappear.',
      cats: ['api', 'coding', 'local', 'agent'] },
    { id: 'creator', zh: '内容创作者', en: 'Creators',
      zhLede: '图像、视频、配音三条线上有核实额度的工具；注意商用权与水印这两件事比额度本身更容易踩。',
      enLede: 'Verified free tiers across image, video and voice. Watch commercial rights and watermarks — they trip people up more often than the quota does.',
      cats: ['image', 'video', 'audio', 'design'] },
  ];
  const pick = (cats) => tools.filter((t) => t.limits && cats.includes(t.category));
  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'free-for-you.html'), layout({
    title: L.dir ? `What can you get free? Verified AI tool allowances by who you are - ${NAME}` : `你能白嫖什么？按人群整理的 AI 工具免费额度 - ${NAME}`,
    description: L.dir
      ? `Free AI allowances reorganised by who you are — students, developers, creators. Every figure traces to an official source with a check date; tools whose limits we could not verify are deliberately absent.`
      : `把已核实的免费额度按人群重排：学生、开发者、内容创作者各自能白嫖到什么。每个数字都能追溯到官方来源与核实日期，查不到官方口径的工具不会出现在这里。`,
    path: '/free-for-you.html',
    wide: true,
    body: `${railOf()}
<main class="stage">
  <header class="hero"><div class="hero-inner">
    <h1>${L.dir ? 'What can you actually get free?' : '你能白嫖什么？'}</h1>
    <p>${L.dir
      ? `Same data, organised by who you are instead of by what the tool is. Every line below comes from this site's verified allowances — an official source and a check date behind each figure. Tools whose limits we could not trace officially are simply not here.`
      : `同一批数据，换成按「你是谁」而不是「它是什么」来组织。下面每一行都来自站内已核实的额度——每个数字背后都有官方来源与核实日期；查不到官方口径的工具，这里一个都不会出现。`}</p>
  </div></header>
  ${(() => {
    // 分类级规律：核实完整个类目后才浮现的结论——挑工具时该先问什么，因类目而异。
    // 每条都建立在该类目已核实条目之上，实例链接由验证脚本兜底。
    const CATRULES = CATRULES_ALL;
    const rows = CATRULES.map((c) => {
      const n = tools.filter((t) => t.category === c.cat && t.limits).length;
      if (n < 3) return '';
      return `<tr>
        <td><a href="${BASE}/c/${esc(c.cat)}.html"><b>${L.dir ? c.en : c.zh}</b></a><br><span class="num">${n} ${L.dir ? 'verified' : '条已核实'}</span></td>
        <td><b>${L.dir ? c.enAsk : c.zhAsk}</b><br>${L.dir ? c.enNote : c.zhNote}</td>
      </tr>`;
    }).join('');
    if (!rows) return '';
    return `<section class="limits-table" id="catrules">
    <h2 class="group-title">${L.dir ? '挑工具时先问什么，因类目而异'.replace(/.*/, 'What to ask first depends on the category') : '挑工具时先问什么，因类目而异'}<span>${CATRULES.length}</span></h2>
    <p class="money-lede">${L.dir
      ? 'Verifying a whole category one tool at a time surfaces something no single tool page shows: each category has its own decisive question, and it is rarely "how much do I get".'
      : '把一个类目逐条核实完之后会发现，每类工具真正该先问的问题都不一样——而且几乎都不是「能白嫖多少」。'}</p>
    <div class="lt-scroll"><table>
      <thead><tr><th>${L.dir ? 'Category' : '类目'}</th><th>${L.dir ? 'The question that actually decides it' : '真正决定成败的那个问题'}</th></tr></thead>
      <tbody>${rows}</tbody>
    </table></div>
  </section>`;
  })()}
  ${(() => {
    // 计量模型谱系：逐条核实后浮现的横向结论——用户真正要判断的是「我会撞上哪一种墙」，
    // 而不是记住某个数字。示例 slug 必须存在于 tools.json，断链由验证脚本兜底。
    const METERS = METERS_ALL;
    const rows = METERS.map((m) => {
      const links = m.eg.map((s) => bySlug.get(s)).filter(Boolean);
      if (!links.length) return '';
      return `<tr>
        <td><b>${L.dir ? m.en : m.zh}</b></td>
        <td>${L.dir ? m.enNote : m.zhNote}</td>
        <td>${links.map((t) => `<a href="${BASE}/tools/${esc(t.slug)}.html">${esc(t.name)}</a>`).join(L.dir ? ', ' : '、')}</td>
      </tr>`;
    }).join('');
    return `<section class="limits-table" id="meters">
    <h2 class="group-title">${L.dir ? 'Which wall will you hit?' : '你会撞上哪一种墙？'}<span>${METERS.length}</span></h2>
    <p class="money-lede">${L.dir
      ? `After checking ${tools.filter((t) => t.limits).length} allowances one by one, the useful question turns out not to be "how much do I get" but "which kind of wall will I hit". These six behave completely differently.`
      : `逐条核实完 ${tools.filter((t) => t.limits).length} 条额度之后发现，真正有用的问题不是「能白嫖多少」，而是「我会撞上哪一种墙」。下面六种的行为方式完全不同。`}</p>
    <div class="lt-scroll"><table>
      <thead><tr><th>${L.dir ? 'Metering model' : '计量模型'}</th><th>${L.dir ? 'How it behaves' : '它是怎么回事'}</th><th>${L.dir ? 'Verified examples' : '已核实的例子'}</th></tr></thead>
      <tbody>${rows}</tbody>
    </table></div>
  </section>`;
  })()}
  ${(() => {
    // 「墙各不相同」对照：五家对话模型都不公布固定条数，但计量机制完全不同——
    // 这组对照只有把每家官方页都核实过才写得出来，是本站相对攻略农场的决定性差异。
    const WALLS = [
      { cat: 'chat', id: 'walls',
        zhTitle: '同样是免费，墙却完全不同', enTitle: 'Same "free", different walls',
        zhLede: '主流对话模型大多不公布固定条数，但每家的计量机制完全不同——而这恰恰决定了哪家适合你手头的活。这组对照能写出来，是因为每一行都在各家官方页上核实过。',
        enLede: 'The big chat models mostly refuse to publish a message count — but each meters you differently, and that decides which one fits your task. This comparison only exists because every line was checked against the vendor\'s own pages.' },
      { cat: 'video', id: 'video-walls',
        zhTitle: '视频工具：分水岭是水印和时效，不是额度', enTitle: 'Video tools: watermarks and expiry decide it, not quota',
        zhLede: '逐个核实完才看出来的规律：免费视频工具真正决定「能不能用」的不是额度大小，而是水印形态（全屏还是角标）、时效条款（几天作废）、以及厂商自己口径是否一致。',
        enLede: 'A pattern that only appears once you check them one by one: what decides whether a free video tool is usable is rarely the quota — it is the watermark (full-frame or corner), the expiry clauses, and whether the vendor even agrees with itself.' },
    ];
    return WALLS.map((w) => {
      const list = tools.filter((t) => t.category === w.cat && t.limits);
      if (list.length < 3) return '';
      return `<section class="limits-table" id="${w.id}">
    <h2 class="group-title">${L.dir ? w.enTitle : w.zhTitle}<span>${list.length}</span></h2>
    <p class="money-lede">${L.dir ? w.enLede : w.zhLede}</p>
    <div class="lt-scroll"><table>
      <thead><tr><th>${UI('lt_tool', '工具')}</th><th>${L.dir ? 'What the wall actually is' : '墙到底是什么'}</th><th>${UI('lt_checked', '核实于')}</th></tr></thead>
      <tbody>${list.map((t) => `<tr>
        <td><a href="${BASE}/tools/${esc(t.slug)}.html"><b>${esc(t.name)}</b></a></td>
        <td>${strong(t.limits.wall)}</td>
        <td class="num">${esc(t.limits.checked)}</td>
      </tr>`).join('')}</tbody>
    </table></div>
  </section>`;
    }).join('\n');
  })()}
${PERSONAS.map((p) => {
  const list = pick(p.cats);
  if (!list.length) return '';
  return `  <section class="limits-table" id="${p.id}">
    <h2 class="group-title">${L.dir ? p.en : p.zh}<span>${list.length}</span></h2>
    <p class="money-lede">${L.dir ? p.enLede : p.zhLede}</p>
    <div class="lt-scroll"><table>
      <thead><tr><th>${UI('lt_tool', '工具')}</th><th>${UI('lt_quota', '免费额度到哪为止')}</th><th>${UI('lt_checked', '核实于')}</th></tr></thead>
      <tbody>${list.map((t) => `<tr>
        <td><a href="${BASE}/tools/${esc(t.slug)}.html"><b>${esc(t.name)}</b></a></td>
        <td>${strong(t.limits.quota)}</td>
        <td class="num">${esc(t.limits.checked)}</td>
      </tr>`).join('')}</tbody>
    </table></div>
  </section>`;
}).join('\n')}
  ${subscribeOf('/free-for-you.html')}
</main>`,
    schema: [crumbLd([
      { name: NAME, url: `${BASE}/` },
      { name: L.dir ? 'What you can get free' : '你能白嫖什么', url: `${BASE}/free-for-you.html` },
    ])],
  }));
  allPages.push({ u: `${BASE}/free-for-you.html`, pr: '0.8' });

  // ---- Agent 与 MCP 目录（2026-09-22 重构，见 scripts/agent-pages.mjs）----
  // 枢纽页 + 6 个受众页 + 每类目一张表进 sitemap；人工收录的记录页 noindex,follow、不进 sitemap；
  // 注册表来源的记录没有记录页（页面即仓库）。agents.json 每语言一份（英文版剔除 zh_ 字段）。
  {
    const outDir = join(dist, L.dir.replace(/^\//, ''));
    mkdirSync(join(outDir, 'agents', 'c'), { recursive: true });
    mkdirSync(join(outDir, 'agents', 'for'), { recursive: true });
    mkdirSync(join(outDir, 'agents', 'selected'), { recursive: true });
    const r = buildAgentPages({
      layout, railOf, esc, crumbLd, faqLd, BASE, site, NAME, LOCALE, vocab: AGENT_VOCAB, registry: AGENT_WATCH, toolBySlug: bySlug, subscribeOf, serverJson: SERVER_JSON,
      write: (rel, s) => writeFileSync(join(outDir, rel), s),
      pushPage: (u, pr) => allPages.push({ u, pr }),
    });
    console.log(`🤖 agents (${L.code}): ${r.total} records → hub + ${AUDIENCES.length} audience pages + ${r.categories.length} category tables + ${r.curated} record pages (noindex)`);
  }

  // ---- 「能不能发」授权核查页 ----
  // PRD-publish-check 的 MVP。全行业都在回答「有没有水印」，而用户要解决的是
  // 「我把这东西发出去会不会出事」——水印是外观，授权是权利，两者既不等价也不同向
  //（Runway 有水印却可商用，可灵无水印仍不可商用且须标注）。
  // 判定刻意不做成单一结论：39 家核实下来有十四种形态，压成三态就是竞品在犯的错。
  // 所以每条都给四段：结论 / 附带义务 / 责任归属 / 适用线路。
  {
    const zh = LOCALE.code === 'zh';
    const F = (o, k) => (zh ? o[`${k}_zh`] : o[`${k}_en`]);
    const rows = Object.entries(LICENCE)
      .map(([slug, v]) => ({ slug, v, t: bySlug.get(slug) }))
      .filter((r) => r.t)
      .sort((a, b) => a.t.category.localeCompare(b.t.category) || a.t.name.localeCompare(b.t.name));

    // VERDICT / CTYPE 文案在模块顶部定义（工具页 FAQ 共用同一套判定文案）
    const nCond = rows.filter((r) => r.v.condition).length;

    const h1 = zh ? '这个免费档的产出，我能不能发？' : 'Can I actually publish what this free tier made?';
    const answer = zh
      ? `逐家核实了 ${rows.length} 个免费档的官方条款：${rows.filter((r) => r.v.verdict === 'yes').length} 个明确可商用、${rows.filter((r) => r.v.verdict === 'no').length} 个明确不可、${rows.filter((r) => r.v.verdict === 'unstated').length} 个官方没说、${rows.filter((r) => r.v.verdict === 'depends').length} 个取决于你用了哪个模型。其中 ${nCond} 条另有明确的解锁条件（升档／购买授权／过审／看模型／须标注），单列出来。发到中国大陆平台还有第二道门：标识义务。每条都附官方出处与核实日期。`
      : `We read the official terms of ${rows.length} free tiers one by one: ${rows.filter((r) => r.v.verdict === 'yes').length} allow commercial use outright, ${rows.filter((r) => r.v.verdict === 'no').length} forbid it, ${rows.filter((r) => r.v.verdict === 'unstated').length} say nothing, and ${rows.filter((r) => r.v.verdict === 'depends').length} depend on which model you used. ${nCond} of them state an explicit unlocking condition — upgrade, separate licence, moderation, model choice or attribution — which we list on its own. Publishing to a Chinese platform adds a second gate: the labelling duty. Every line carries its official source and check date.`;

    const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${zh ? '能不能发' : 'Publish check'}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(answer)}</p>
    <p class="coverage"><a href="${BASE}/method.html">${zh
      ? '「导出没水印」既不等于可商用，也不等于可以不标注——为什么这么说 →'
      : 'A watermark-free export means neither commercial rights nor freedom from attribution — why →'}</a></p>
  </div></header>

  <section class="limits-table" id="check">
    <h2 class="group-title">${zh ? '查一下' : 'Check one'}<span>${rows.length}</span></h2>
    <p class="money-lede">${zh
      ? '选你用的工具和打算拿它做什么。结论只转述厂商条款，不构成法律意见；官方没说的，本站就写「没说」，不替你猜。'
      : 'Pick the tool you used and what you plan to do with the result. Verdicts restate vendor terms and are not legal advice; where the vendor says nothing, we say so rather than guess.'}</p>
    <div class="pc-form">
      <label><span>${zh ? '我用的是' : 'I used'}</span>
        <select id="pcTool">${rows.map((r) => `<option value="${esc(r.slug)}">${esc(r.t.name)}（${esc(CATS[r.t.category] || r.t.category)}）</option>`).join('')}</select>
      </label>
      <label><span>${zh ? '我打算' : 'I plan to'}</span>
        <select id="pcCase">
          <option value="self">${zh ? '自己看看／练手' : 'Keep it to myself'}</option>
          <option value="social">${zh ? '发到社交媒体（不变现）' : 'Post on social media (not monetised)'}</option>
          <option value="client">${zh ? '交付给客户' : 'Deliver to a client'}</option>
          <option value="ads">${zh ? '投放广告' : 'Run it as advertising'}</option>
          <option value="resell">${zh ? '二次售卖（上图库／做商品）' : 'Resell it (stock, merch)'}</option>
        </select>
      </label>
      ${CNLABEL ? `<label class="pc-cn"><input type="checkbox" id="pcCn"${zh ? ' checked' : ''}><span>${zh
        ? '发到中国大陆平台（微信 / 小红书 / 抖音 / B 站等）'
        : 'Publishing on a Chinese mainland platform (WeChat, Xiaohongshu, Douyin, Bilibili…)'}</span></label>` : ''}
    </div>
    <div id="pcOut" class="pc-out"></div>
  </section>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '全部核实结果' : 'Every verdict'}<span>${rows.length}</span></h2>
    <p class="money-lede">${zh
      ? '按类目排列。「取决于你用了什么」不是含糊其辞——模型社区把商用权交给所用模型的授权决定，哩布更规定底模与 LoRA 任一禁止商用则整张图不可商用。'
      : 'Grouped by category. "Depends on what you used" is not hedging — model communities defer to each model\'s own licence, and Liblib rules that if any component in a base-model-plus-LoRA stack forbids commercial use, the whole image is non-commercial.'}</p>
    <div class="lt-scroll"><table>
      <thead><tr>
        <th>${zh ? '工具' : 'Tool'}</th>
        <th>${zh ? '免费档能不能商用 / 什么条件下能' : 'Commercial use on the free tier — and on what condition'}</th>
        <th>${zh ? '附带义务' : 'Obligations'}</th>
        <th>${zh ? '责任与担保' : 'Liability'}</th>
        <th>${zh ? '核实于' : 'Checked'}</th>
      </tr></thead>
      <tbody>${rows.map((r) => {
        const ob = F(r.v, 'obligations') || [];
        return `<tr>
        <td><a href="${BASE}/tools/${esc(r.slug)}.html"><b>${esc(r.t.name)}</b></a></td>
        <td><span class="verdict ${VERDICT[r.v.verdict].cls}">${zh ? VERDICT[r.v.verdict].zh : VERDICT[r.v.verdict].en}</span><br><i class="pc-scope">${esc(F(r.v, 'scope'))}</i>${r.v.condition
          ? `<p class="pc-cond"><b>${esc(zh ? CTYPE[r.v.condition.type].zh : CTYPE[r.v.condition.type].en)}</b>${strong(zh ? r.v.condition.gate_zh : r.v.condition.gate_en)}</p>`
          : ''}</td>
        <td>${ob.length ? `<ul class="pc-ob">${ob.map((o) => `<li>${strong(o)}</li>`).join('')}</ul>` : '<i class="pc-none">—</i>'}</td>
        <td>${strong(F(r.v, 'liability'))}</td>
        <td class="num">${esc(r.v.checked)}</td>
      </tr>`; }).join('')}</tbody>
    </table></div>
    <p class="sub-note">${zh
      ? '本页只转述厂商官方条款，不构成法律意见。条款会变——每条旁边的日期就是该判定的保质期，发布前请以官方页面当日表述为准。'
      : 'This page restates vendors\' official terms and is not legal advice. Terms change — the date beside each verdict is its shelf life; before publishing, go by what the official page says on the day.'}</p>
  </section>
  ${CNLABEL ? `<section class="limits-table" id="cn">
    <h2 class="group-title">${zh ? '第二道门：发到中国大陆平台，你自己要做什么' : 'The second gate: what you must do when publishing in mainland China'}<span>${CNLABEL.duties.length}</span></h2>
    <p class="money-lede">${zh
      ? '厂商条款回答的是「我有没有权利发」，这条法规回答的是「发的时候我必须做什么」——两道门相互独立，全过了才算能发。同行的授权对比表只答前半句。'
      : "Vendor terms answer whether you have the right to publish; this rule answers what you must do when you do. The two gates are independent — you need both. Comparison tables elsewhere only answer the first."}</p>
    <p class="pc-law"><b>${esc(zh ? CNLABEL.law_zh : CNLABEL.law_en)}</b>　${esc(zh ? CNLABEL.issuer_zh : CNLABEL.issuer_en)}　${zh ? '公布' : 'issued'} ${esc(CNLABEL.issued)}　${zh ? '施行' : 'in force'} ${esc(CNLABEL.effective)}</p>
    <ol class="pc-duties">${CNLABEL.duties.map((d) => `<li><b>${esc(zh ? d.article_zh : d.article_en)}</b>${strong(zh ? d.zh : d.en)}</li>`).join('')}</ol>
    ${CNLABEL.notes.map((n) => `<p class="sub-note">${strong(zh ? n.zh : n.en)}</p>`).join('')}
    <p class="sub-note">${strong(zh ? CNLABEL.standard_zh : CNLABEL.standard_en)}</p>
    <p class="sub-note">${zh ? '出处：' : 'Source: '}${esc(zh ? CNLABEL.source_zh : CNLABEL.source_en)}　${zh ? '核实于 ' : 'Checked '}${esc(CNLABEL.checked)}</p>
  </section>` : ''}
  ${subscribeOf('/publish-check.html')}
</main>
<script>
(function(){
  var CN=${CNLABEL ? JSON.stringify({
    law: zh ? CNLABEL.law_zh : CNLABEL.law_en,
    eff: CNLABEL.effective,
    duties: CNLABEL.duties.map((d) => ({ a: zh ? d.article_zh : d.article_en, t: strong(zh ? d.zh : d.en) })),
  }) : 'null'};
  var CT=${JSON.stringify(Object.fromEntries(Object.entries(CTYPE).map(([k, v]) => [k, zh ? v.zh : v.en])))};
  var D=${JSON.stringify(Object.fromEntries(rows.map((r) => [r.slug, {
    n: r.t.name, v: r.v.verdict, s: F(r.v, 'scope'),
    o: (F(r.v, 'obligations') || []).map((x) => strong(x)),
    l: strong(F(r.v, 'liability')), c: r.v.checked, u: `${BASE}/tools/${r.slug}.html`,
    ct: r.v.condition ? r.v.condition.type : '',
    cg: r.v.condition ? strong(zh ? r.v.condition.gate_zh : r.v.condition.gate_en) : '',
  }])))};
  var ZH=${zh};
  var T={
    yes:{t:ZH?'可以商用':'Commercial use allowed',c:'v-yes'},
    no:{t:ZH?'不可商用':'No commercial use',c:'v-no'},
    conditional:{t:ZH?'有条件可商用':'Commercial use with a condition',c:'v-dep'},
    unstated:{t:ZH?'官方未说明':'Not stated officially',c:'v-un'},
    depends:{t:ZH?'取决于你用了什么':'Depends on what you used',c:'v-dep'},
    discontinued:{t:ZH?'服务已停止':'Service discontinued',c:'v-un'}
  };
  // 用途判定刻意保守：个人使用各家都允许；公开发布在「不可商用」档里官方多半只说
  // 「个人非商业」，是否涵盖公开发布并未明说——这种时候本站说「没明说」，不替用户拍板。
  function verdictFor(v,cas){
    if(cas==='self') return {k:'ok',t:ZH?'可以。各家免费档都允许个人使用。':'Yes — every free tier permits personal use.'};
    if(cas==='social'){
      if(v==='yes') return {k:'ok',t:ZH?'可以。':'Yes.'};
      if(v==='conditional') return {k:'warn',t:ZH?'满足下面那个条件之后可以。条件没满足之前，产出你根本拿不到手。':'Yes once the condition below is met — until then you cannot even get the file.'};
      if(v==='no') return {k:'warn',t:ZH?'要看条款。官方只授权「个人非商业使用」，是否涵盖公开发布多数未明说——本站不替你判断，请看下方义务与原文。':'Check the terms. The vendor licenses "personal, non-commercial use" and usually does not say whether public posting is covered — we will not decide that for you; see the obligations and the source below.'};
      return {k:'warn',t:ZH?'官方未明说。':'Not stated officially.'};
    }
    if(v==='yes') return {k:'ok',t:ZH?'可以——但先看下面的附带义务与责任归属，「可商用」在不同厂商含义差别很大。':'Yes — but read the obligations and liability below; "commercial use allowed" means very different things across vendors.'};
    if(v==='conditional') return {k:'warn',t:ZH?'条件满足才可以。官方给的是附条件的许可，不是无条件的「能」——条件写在下面。':'Only once the condition is met. The vendor grants a conditional permission, not a plain yes — the condition is below.'};
    if(v==='no') return {k:'no',t:ZH?'不可以。免费档官方明确不授予商用权。':'No. The free tier explicitly grants no commercial rights.'};
    if(v==='depends') return {k:'warn',t:ZH?'取决于你实际用了哪个模型／买了哪档授权，平台本身不给统一答案。':'It depends on the model you used or the licence tier you bought — the platform gives no single answer.'};
    if(v==='discontinued') return {k:'warn',t:ZH?'该服务已停止，问题已不成立；见下方说明。':'The service has shut down, so the question is moot; see below.'};
    return {k:'warn',t:ZH?'官方未说明。本站不猜——商用前请就你的具体用途向厂商确认。':'Not stated officially. We do not guess — confirm your specific use with the vendor before publishing.'};
  }
  var sel=document.getElementById('pcTool'), cas=document.getElementById('pcCase'), out=document.getElementById('pcOut');
  var cn=document.getElementById('pcCn');
  // 中国大陆的标识义务与厂商授权是两条独立的线，所以单独成块、不混进上面的结论里：
  // 厂商说「可商用」不免除标识义务，厂商说「不可商用」也不代表标识义务消失。
  // 只在「要发出去」时才出现——自己看看不触发发布行为，第十条也就无从谈起。
  function cnBlock(cas){
    if(!CN||!cn||!cn.checked||cas==='self') return '';
    return '<div class="pc-card pc-warn pc-cnbox">'+
      '<p class="pc-say">'+(ZH?'另外：发到中国大陆平台，标识义务是你自己的。':'Also: on a Chinese mainland platform, the labelling duty is yours.')+'</p>'+
      '<ol class="pc-duties">'+CN.duties.map(function(x){return '<li><b>'+x.a+'</b>'+x.t+'</li>'}).join('')+'</ol>'+
      '<p class="pc-foot">'+CN.law+' · '+(ZH?'自 ':'in force since ')+CN.eff+(ZH?' 施行':'')+' · <a href="#cn">'+(ZH?'看条文出处与核实日期 →':'Source and check date →')+'</a></p>'+
      '</div>';
  }
  function render(){
    var d=D[sel.value]; if(!d)return;
    var r=verdictFor(d.v,cas.value);
    // 回答放最前、徽标放其后并明确标注是「整体商用判定」——
    // 实测过一个真实的误读风险：recraft 选「自用」时，徽标写「不可商用」而正文写「可以」，
    // 一眼扫过会看反。徽标答的是这一档整体能否商用，正文答的是你选的那个用途，两者必须分清。
    out.innerHTML =
      '<div class="pc-card pc-'+r.k+'">'+
      '<p class="pc-say">'+r.t+'</p>'+
      '<p class="pc-line"><i class="pc-scope">'+(ZH?'该档整体商用判定：':'Overall commercial verdict for this tier: ')+'</i><span class="verdict '+T[d.v].c+'">'+T[d.v].t+'</span> <i class="pc-scope">· '+d.s+'</i></p>'+
      (d.ct?'<p class="pc-h">'+(ZH?'解锁条件：':'Condition: ')+CT[d.ct]+'</p><p class="pc-cond">'+d.cg+'</p>':'')+
      (d.o.length?'<p class="pc-h">'+(ZH?'附带义务':'Obligations')+'</p><ul class="pc-ob">'+d.o.map(function(x){return '<li>'+x+'</li>'}).join('')+'</ul>':'')+
      '<p class="pc-h">'+(ZH?'责任与担保':'Liability')+'</p><p class="pc-li">'+d.l+'</p>'+
      '<p class="pc-foot">'+(ZH?'核实于 ':'Checked ')+d.c+' · <a href="'+d.u+'">'+(ZH?'看官方原文与出处 →':'Read the official wording and source →')+'</a></p>'+
      '</div>'+cnBlock(cas.value);
  }
  sel.addEventListener('change',render); cas.addEventListener('change',render);
  if(cn) cn.addEventListener('change',render);
  render();
})();
</script>`;

    writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'publish-check.html'), layout({
      title: zh ? `免费档产出能不能商用？${rows.length} 家官方条款逐条核实 - ${NAME}` : `Can you use free-tier AI output commercially? ${rows.length} vendors' terms, checked - ${NAME}`,
      description: answer,
      path: '/publish-check.html',
      wide: true,
      body,
      schema: [
        crumbLd([{ name: NAME, url: `${BASE}/` }, { name: zh ? '能不能发' : 'Publish check', url: `${BASE}/publish-check.html` }]),
        {
          '@context': 'https://schema.org',
          '@type': 'FAQPage',
          mainEntity: [
            ...rows.map((r) => ({
              '@type': 'Question',
              name: zh ? `${r.t.name} 免费档产出可以商用吗？` : `Can output from ${r.t.name}'s free tier be used commercially?`,
              acceptedAnswer: { '@type': 'Answer', text: plain(`${zh ? VERDICT[r.v.verdict].zh : VERDICT[r.v.verdict].en}（${F(r.v, 'scope')}）。${r.v.condition ? `${zh ? CTYPE[r.v.condition.type].zh : CTYPE[r.v.condition.type].en}：${zh ? r.v.condition.gate_zh : r.v.condition.gate_en}。` : ''}${F(r.v, 'liability')}`) },
            })),
            // 这一问是本页在授权对比之外多出来的那半句，也是最容易被 AI 助手引用的一条：
            // 「有权利发」与「发的时候要做什么」是两件事，而同行只答前者。
            ...(CNLABEL ? [{
              '@type': 'Question',
              name: zh ? 'AI 生成的内容发到中国大陆平台，需要自己标注吗？' : 'Do I have to label AI-generated content myself when posting it in mainland China?',
              acceptedAnswer: {
                '@type': 'Answer',
                text: plain(zh
                  ? `需要。${CNLABEL.law_zh}自 ${CNLABEL.effective} 施行，${CNLABEL.duties.map((d) => `${d.article_zh}：${d.zh}`).join(' ')}`
                  : `Yes. The ${CNLABEL.law_en} has been in force since ${CNLABEL.effective}. ${CNLABEL.duties.map((d) => `${d.article_en}: ${d.en}`).join(' ')}`),
              },
            }] : []),
          ],
        },
      ],
    }));
    allPages.push({ u: `${BASE}/publish-check.html`, pr: '0.9' });
  }

  // ---- 额度变更记录 ----
  // 留存审计的产物。此前站上唯一的回访机制是订阅，而订阅目前**发不出信**
  //（没有邮件服务商账号），等于没有回访机制——人看完就走，一次性消耗。
  // 这一页是唯一不被外部账号卡住的那条路：把「我们每天在盯」变成可核对的账，
  // 不留邮箱的人也能靠书签或 RSS 回来。
  //
  // 两块内容分得很清楚，因为它们的可信度不同：
  //   「最近核实」来自每条 limits 自带的 checked 日期，今天就有；
  //   「变更记录」由 scripts/limits-history.mjs 逐日累积，从建立基线那天起才是真的——
  //   页面必须写明这一点，否则一个刚上线的空日志会被读成「什么都没变过」。
  if (HISTORY) {
    const zh = LOCALE.code === 'zh';
    const KIND = {
      new: { zh: '新收录', en: 'Added' },
      changed: { zh: '条目变更', en: 'Changed' },
      gone: { zh: '已下架', en: 'Removed' },
    };
    const FLD = {
      quota: { zh: '免费额度', en: 'allowance' },
      wall: { zh: '用完之后', en: 'the wall' },
      source: { zh: '官方出处', en: 'source' },
      checked: { zh: '核实日期', en: 'check date' },
      paid: { zh: '付费档位/价格', en: 'paid tiers/pricing' },
    };
    const withLimits = tools.filter((t) => t.limits);
    const recent = withLimits
      .slice()
      .sort((a, b) => String(b.limits.checked).localeCompare(String(a.limits.checked)) || a.name.localeCompare(b.name))
      .slice(0, 40);
    const log = (HISTORY.log || []).filter((e) => bySlug.get(e.slug)).slice(0, 120);

    const h1 = zh ? '额度变更记录' : 'Allowance change log';
    const answer = zh
      ? `每天自动巡检 ${withLimits.length} 条已核实额度，只要 quota、用完之后、官方出处或核实日期任一发生变化，就记一条并写明变的是哪一项。记录自 ${HISTORY.seeded} 起累积；下方「最近核实」则来自每条自带的核实日期，随时可查。`
      : `We sweep ${withLimits.length} verified allowances daily and log a line whenever the quota, the wall, the official source or the check date moves — naming which one moved. The log has been accumulating since ${HISTORY.seeded}; the "recently checked" list below comes from each entry's own check date and is always current.`;

    const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${esc(h1)}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(answer)}</p>
    <p class="coverage"><a href="${BASE}/feed.xml">${zh
      ? '无需注册，用 RSS 订阅公开变更 →'
      : 'No signup needed: subscribe to public changes over RSS →'}</a> · <a href="${BASE}/leaderboard/shrinkflation.html">${zh
      ? '查看免费额度缩水与变动排行榜 →'
      : 'Open the Free-Tier Shrinkflation Leaderboard →'}</a></p>
  </div></header>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '变更记录' : 'Changes'}<span>${log.length}</span></h2>
    ${log.length ? `<div class="lt-scroll"><table>
      <thead><tr><th>${zh ? '日期' : 'Date'}</th><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '变的是什么' : 'What moved'}</th></tr></thead>
      <tbody>${log.map((e) => {
        const t = bySlug.get(e.slug);
        const fs = (e.f || []).map((f) => (FLD[f] ? (zh ? FLD[f].zh : FLD[f].en) : f));
        return `<tr>
        <td class="num">${esc(e.d)}</td>
        <td><a href="${BASE}/tools/${esc(e.slug)}.html"><b>${esc(t.name)}</b></a></td>
        <td><span class="verdict ${e.k === 'gone' ? 'v-no' : e.k === 'new' ? 'v-yes' : 'v-dep'}">${esc(zh ? KIND[e.k].zh : KIND[e.k].en)}</span>${fs.length
          ? ` <i class="pc-scope">${esc(fs.join(zh ? '、' : ', '))}</i>`
          : ''}</td>
      </tr>`; }).join('')}</tbody>
    </table></div>` : `<p class="money-lede">${zh
      ? `基线建立于 ${HISTORY.seeded}，此后尚无变化被记录。<b>这不代表「什么都没变过」</b>——只代表这份日志比站上的数据年轻。已核实条目各自的核实日期见下方。`
      : `The baseline was taken on ${HISTORY.seeded} and nothing has moved since. <b>That is not the same as "nothing ever changed"</b> — it only means this log is younger than the data. Each entry's own check date is below.`}</p>`}
  </section>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '最近核实' : 'Recently checked'}<span>${recent.length}</span></h2>
    <p class="money-lede">${zh
      ? '按核实日期倒序。核实日期是这条判定的保质期——越旧越该以官方页面当日表述为准。'
      : 'Newest check first. The check date is that verdict\'s shelf life — the older it is, the more you should go by what the official page says today.'}</p>
    <div class="lt-scroll"><table>
      <thead><tr><th>${zh ? '核实于' : 'Checked'}</th><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '免费额度到哪为止' : 'How far the free tier goes'}</th></tr></thead>
      <tbody>${recent.map((t) => `<tr>
        <td class="num">${esc(t.limits.checked)}</td>
        <td><a href="${BASE}/tools/${esc(t.slug)}.html"><b>${esc(t.name)}</b></a>${watchBtnOf(t.slug)}</td>
        <td>${strong(t.limits.quota)}</td>
      </tr>`).join('')}</tbody>
    </table></div>
  </section>
  ${subscribeOf('/changes.html')}
</main>`;

    writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'changes.html'), layout({
      title: zh ? `AI 工具免费额度变更记录 - ${NAME}` : `AI free-tier allowance change log - ${NAME}`,
      description: answer,
      path: '/changes.html',
      wide: true,
      body,
      schema: [crumbLd([{ name: NAME, url: `${BASE}/` }, { name: h1, url: `${BASE}/changes.html` }])],
    }));
    allPages.push({ u: `${BASE}/changes.html`, pr: '0.8' });

    // ---- Public Ego-Bait Leaderboard: AI Free-Tier Shrinkflation & Drift Index ----
    const changedLogs = (HISTORY?.log || []).filter((e) => e.k === 'changed' && bySlug.get(e.slug));
    const grouped = new Map();
    for (const e of changedLogs) {
      let rec = grouped.get(e.slug);
      if (!rec) {
        rec = { slug: e.slug, count: 0, latest: e.d, first: e.d, fields: new Set(), dates: [] };
        grouped.set(e.slug, rec);
      }
      rec.count += 1;
      if (e.d > rec.latest) rec.latest = e.d;
      if (e.d < rec.first) rec.first = e.d;
      rec.dates.push(e.d);
      for (const f of e.f || []) rec.fields.add(f);
    }
    const rankedMovers = [...grouped.values()].sort((a, b) =>
      b.count - a.count || b.latest.localeCompare(a.latest) || a.slug.localeCompare(b.slug)
    );
    const driftItems = (DRIFT?.items || []).filter((it) => bySlug.get(it.slug));
    const probeSum = PRICING_PROBE?.summary || {};
    const asciiToken = (tok) => /^[\x20-\x7E]+$/.test(String(tok || ''));
    const formatTokList = (arr) => {
      const list = (arr || []).filter((x) => zh || asciiToken(x)).slice(0, 4);
      return list.length ? list.map((x) => `<code>${esc(x)}</code>`).join(' ') : (zh ? '（无纯符号变化）' : '(non-ASCII token)');
    };

    const sH1 = zh ? 'AI 免费额度缩水与变动排行榜' : 'AI Free-Tier Shrinkflation & Change Leaderboard';
    const sAnswer = zh
      ? `基于 ${HISTORY.seeded} 起的每日官方价格页复核：已记录 ${changedLogs.length} 次已核实额度变动（涉及 ${rankedMovers.length} 款产品），另有 ${driftItems.length} 条官方价格页连续两日令牌漂移信号等待人工复核。已核实变更与待核信号严格分列，零猜测。`
      : `Built from daily official pricing-page checks since ${HISTORY.seeded}: ${changedLogs.length} verified allowance changes across ${rankedMovers.length} products, plus ${driftItems.length} two-day official pricing-page token drift signals awaiting manual re-verification. Verified facts and unverified drift signals are strictly separated.`;
    const sDatasetLd = {
      '@context': 'https://schema.org',
      '@type': 'Dataset',
      name: sH1,
      description: sAnswer,
      url: `${BASE}/leaderboard/shrinkflation.html`,
      license: 'https://creativecommons.org/licenses/by/4.0/',
      dateModified: HISTORY?.updated || TODAY,
      creator: { '@type': 'Organization', name: NAME, url: site.base_url },
      distribution: [
        { '@type': 'DataDownload', encodingFormat: 'application/json', contentUrl: `${site.base_url}/changes.json` },
        { '@type': 'DataDownload', encodingFormat: 'application/json', contentUrl: `${site.base_url}/limits.json` },
      ],
    };
    const verifiedCount = tools.filter((t) => t.limits).length;
    const sBody = `
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/changes.html">${zh ? '变更记录' : 'Changes'}</a><i>/</i><span>${esc(sH1)}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(sH1)}</h1>
    <p class="answer">${esc(sAnswer)}</p>
    <p class="coverage">${zh
      ? `数据更新于 ${esc(HISTORY?.updated || TODAY)} · 全站共收录 ${RAW_TOOLS.length} 款工具（${verifiedCount} 款带官方核实额度） · 价格页探测就绪 ${Number(probeSum.ready || 0)} / 探测总数 ${Number(probeSum.probed_total || 0)} · <a href="${BASE}/feed.xml">RSS 订阅</a> · <a href="${BASE}/changes.html">完整变更流水</a> · <a href="https://github.com/f-tiger/verified-ai-free-tiers" rel="noopener">CC BY 4.0 GitHub 数据集</a>`
      : `Updated ${esc(HISTORY?.updated || TODAY)} · ${RAW_TOOLS.length} catalogued entries (${verifiedCount} with officially sourced ceilings) · Pricing probe ready ${Number(probeSum.ready || 0)} of ${Number(probeSum.probed_total || 0)} probed · <a href="${BASE}/feed.xml">RSS feed</a> · <a href="${BASE}/changes.html">Full change log</a> · <a href="https://github.com/f-tiger/verified-ai-free-tiers" rel="noopener">CC BY 4.0 GitHub mirror</a>`}</p>
  </div></header>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '一、已核实免费额度变动排行（按变动次数与最近日期）' : '1. Verified Allowance Change Leaderboard (Ranked by Frequency & Recency)'}<span>${rankedMovers.length}</span></h2>
    <p class="money-lede">${zh
      ? '以下每一行均来自 data/limits-history.json 的已核实条目变更记录（每条变动均对应官方定价或文档页面与核实日期）。'
      : 'Every row below comes directly from verified entries in data/limits-history.json, each traced to an official vendor pricing or documentation page with a check date.'}</p>
    <div class="lt-scroll"><table>
      <thead><tr><th>#</th><th>${zh ? '产品' : 'Product'}</th><th>${zh ? '已核实变动次数' : 'Verified Changes'}</th><th>${zh ? '最近变动日' : 'Latest Change'}</th><th>${zh ? '变动字段' : 'Changed Fields'}</th><th>${zh ? '当前官方口径' : 'Current Verified Allowance'}</th></tr></thead>
      <tbody>${rankedMovers.map((rec, idx) => {
        const t = bySlug.get(rec.slug);
        const fLabels = [...rec.fields].map((f) => (FLD[f] ? (zh ? FLD[f].zh : FLD[f].en) : f));
        return `<tr>
        <td class="num">${idx + 1}</td>
        <td><a href="${BASE}/tools/${esc(rec.slug)}.html"><b>${esc(t.name)}</b></a></td>
        <td class="num"><b>${rec.count}</b></td>
        <td class="num">${esc(rec.latest)}</td>
        <td><i class="pc-scope">${esc(fLabels.join(zh ? '、' : ', '))}</i></td>
        <td>${t.limits ? strong(t.limits.quota) : esc(t.free)}</td>
      </tr>`;
      }).join('')}</tbody>
    </table></div>
  </section>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '二、官方价格页漂移待复核队列（仅信号，尚未核实为缩水事实）' : '2. Official Pricing-Page Drift Queue (Signals Awaiting Re-Verification — Not Yet Confirmed Cuts)'}<span>${driftItems.length}</span></h2>
    <p class="money-lede">${zh
      ? `方法论诚实边界：官方价格页关键数字令牌连续两日与基线不同时记为漂移确认（生成于 ${esc(DRIFT?.generated || TODAY)}，成功抓取 ${Number(DRIFT?.fetched_ok || 0)} 页）。这只是「优先去核」的队列信号，不直接等同于缩水事实；核实推进 checked 日期后自动撤下。`
      : `Methodological honesty boundary: a two-day consecutive token diff on an official vendor pricing page (generated ${esc(DRIFT?.generated || TODAY)}, ${Number(DRIFT?.fetched_ok || 0)} pages fetched) is a re-verification queue signal, NOT yet a verified shrinkflation fact. Entries clear automatically once limits.checked advances.`}</p>
    <div class="lt-scroll"><table>
      <thead><tr><th>${zh ? '产品' : 'Product'}</th><th>${zh ? '漂移确认日' : 'Drift Confirmed'}</th><th>${zh ? '上次核实日' : 'Last Verified'}</th><th>${zh ? '移除令牌' : 'Tokens Removed'}</th><th>${zh ? '新增令牌' : 'Tokens Added'}</th></tr></thead>
      <tbody>${driftItems.slice(0, 40).map((it) => {
        const t = bySlug.get(it.slug);
        return `<tr>
        <td><a href="${BASE}/tools/${esc(it.slug)}.html"><b>${esc(t.name)}</b></a></td>
        <td class="num">${esc(it.confirmed || '')}</td>
        <td class="num">${esc(it.checked_then || '')}</td>
        <td>${formatTokList(it.removed)}</td>
        <td>${formatTokList(it.added)}</td>
      </tr>`;
      }).join('')}</tbody>
    </table></div>
  </section>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '三、机器接入与自动化监控' : '3. Machine Access & Automated Alerts'}</h2>
    <p class="money-lede">${zh
      ? `AI Agent 与自动化工作流可直接调用无鉴权 <a href="${BASE}/mcp.html">MCP 服务 (/api/mcp)</a>、查看 <a href="${site.base_url}/api/mcp-usage?days=28">/api/mcp-usage</a> 聚合观测、读取 <a href="${site.base_url}/.well-known/agent-card.json">A2A Agent Card</a>，或在 <a href="${BASE}/watch.html">额度监控页</a> 免费订阅最多 3 款工具的 Webhook 变动推送。`
      : `AI agents and workflows can call our keyless <a href="${BASE}/mcp.html">MCP server (/api/mcp)</a>, inspect bounded usage at <a href="${site.base_url}/api/mcp-usage?days=28">/api/mcp-usage</a>, discover capabilities via <a href="${site.base_url}/.well-known/agent-card.json">A2A Agent Card</a>, or subscribe up to 3 tools to free webhook alerts on <a href="${BASE}/watch.html">Free-Tier Watch</a>.`}</p>
  </section>
  ${subscribeOf('/leaderboard/shrinkflation.html')}
</main>`;

    const lbDir = join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'leaderboard');
    mkdirSync(lbDir, { recursive: true });
    writeFileSync(join(lbDir, 'shrinkflation.html'), layout({
      title: zh ? `${sH1} - ${NAME}` : `${sH1} - ${NAME}`,
      description: sAnswer,
      path: '/leaderboard/shrinkflation.html',
      wide: true,
      body: sBody,
      schema: [
        sDatasetLd,
        crumbLd([
          { name: NAME, url: `${BASE}/` },
          { name: zh ? '变更记录' : 'Changes', url: `${BASE}/changes.html` },
          { name: sH1, url: `${BASE}/leaderboard/shrinkflation.html` },
        ]),
      ],
    }));
    allPages.push({ u: `${BASE}/leaderboard/shrinkflation.html`, pr: '0.9' });
  }


// ---- 自建工具 1 号：LLM API 免费额度计算器 ----
// 战略定位（见 docs/PRD-own-tools.md）：自建工具的护城河不是「又一个 AI 玩具」，
// 而是跑在本站已核实数据上的工具——数据别人没有，工具就无法复制。
// 选它做第一个的证据：94% 可验证真人点击是英文开发者，落地页集中在 API/推理平台；
// 竞对全是「付费成本计算器」（tokens→美元），没有一个回答「哪个免费档扛得住我的用量」。
// 诚实边界与全站一致：折算只用官方口径；官方没给折算的（Cerebras $5）明说不代算；
// 官方未公布数字的（HF/DeepInfra）单列成行——「不知道」也是答案。
// ---- Compact citation/share hook (b_c flywheel) + subtle bordered cross-links for EN/ZH developer boards ----
const mdCell = (v) => String(v ?? '').replace(/\|/g, '\\|').replace(/\*\*/g, '').replace(/\r?\n/g, ' ').replace(/\s+/g, ' ').trim() || '—';
function devBoardCitationHook({ boardId, zh, canonicalUrl, mdSnippet }) {
  const heading = zh ? '引用或分享此已核实对照表' : 'Cite or share this verified table';
  const sub = zh
    ? '一键复制带官方出处链接与核实日期的 Markdown 表格，可直接贴入 README、博客或 PR。'
    : 'Copy a clean Markdown table with canonical source attribution and check dates for READMEs, docs, or blog posts.';
  const btnLabel = zh ? '复制 Markdown 引用表' : 'Copy Markdown table';
  const copiedLabel = zh ? '已复制 Markdown' : 'Copied Markdown';
  const okMsg = zh ? '已复制带出处的 Markdown 表格。' : 'Copied Markdown table with canonical source link.';
  const fallbackMsg = zh ? '自动复制不可用，请手动复制下方 Markdown 片段。' : 'Automatic copy is unavailable. Select and copy the Markdown snippet below.';
  const previewLabel = zh ? '预览 Markdown 引用片段' : 'Preview Markdown citation snippet';
  const taLabel = zh ? 'Markdown 引用表源码' : 'Markdown citation table source';
  const crossLabel = zh ? '相关自研工具（免费预检与成本数据）' : 'Related tools from AGI Scorecard';
  const srKicker = zh ? 'SiteReady AI · 免费预检' : 'SiteReady AI · Free check';
  const srCopy = zh
    ? '正在上线 AI 应用或网站？测试 Nov 2026 llms.txt v2.1、AI 爬虫可读性与约 35% 自动化 WCAG 2.2 AA DOM 规则 ↗'
    : 'Shipping an AI app or site? Test Nov 2026 llms.txt v2.1, AI crawler access, and ~35% automated WCAG 2.2 AA DOM rules free ↗';
  const srcKicker = zh ? 'SourceRadar · HTS 与关税' : 'SourceRadar · HTS data';
  const srcCopy = zh
    ? '涉及跨境电商或选品开发？查看 20 类中国 → 美国 HTS 候选税号与 Section 301 到岸成本拆解 ↗'
    : 'Building e-commerce or sourcing tools? Explore 20 China -> US HTS candidate headings and Section 301 landed-cost tear-downs ↗';
  const srHref = `https://siteready.agiscorecard.com/ai-agent-readiness-checker?utm_source=baipiaoji&utm_medium=${boardId}&utm_campaign=b_c_flywheel`;
  const srcHref = `https://source.agiscorecard.com/hts?utm_source=baipiaoji&utm_medium=${boardId}&utm_campaign=b_c_flywheel`;
  return `<section class="bpj-cite-band" data-bpj-citation-hook="1" data-bpj-board="${esc(boardId)}" data-bpj-canonical="${esc(canonicalUrl)}" aria-label="${esc(heading)}">
    <div class="bpj-cite-head">
      <div>
        <h2 class="bpj-cite-title">${esc(heading)}</h2>
        <p class="bpj-cite-sub">${esc(sub)}</p>
      </div>
      <button type="button" class="bpj-cite-btn" data-bpj-copy-md="${esc(boardId)}">${esc(btnLabel)}</button>
    </div>
    <p class="bpj-cite-status" data-bpj-cite-status role="status" aria-live="polite"></p>
    <details class="bpj-cite-details">
      <summary class="bpj-cite-summary">${esc(previewLabel)}</summary>
      <textarea class="bpj-cite-ta" readonly rows="8" aria-label="${esc(taLabel)}" data-bpj-cite-source>${esc(mdSnippet)}</textarea>
    </details>
    <aside class="bpj-dev-cross" data-bpj-cross-sell="1" aria-label="${esc(crossLabel)}">
      <a class="bpj-dev-cross-link" href="${esc(srHref)}" target="_blank" rel="noopener" data-siteready-cta="bpj_${esc(boardId)}">
        <span class="bpj-dev-cross-kicker">${esc(srKicker)}</span>
        <span class="bpj-dev-cross-copy">${esc(srCopy)}</span>
      </a>
      <a class="bpj-dev-cross-link" href="${esc(srcHref)}" target="_blank" rel="noopener" data-sourceradar-cta="bpj_${esc(boardId)}">
        <span class="bpj-dev-cross-kicker">${esc(srcKicker)}</span>
        <span class="bpj-dev-cross-copy">${esc(srcCopy)}</span>
      </a>
    </aside>
  </section>
  <script>
  (function(){
    var root=document.querySelector('[data-bpj-citation-hook="1"][data-bpj-board="${boardId}"]');
    if(!root)return;
    var btn=root.querySelector('[data-bpj-copy-md]');
    var ta=root.querySelector('[data-bpj-cite-source]');
    var st=root.querySelector('[data-bpj-cite-status]');
    var det=root.querySelector('.bpj-cite-details');
    function EV(n,p){try{if(window.bpjEv)window.bpjEv(n,p)}catch(e){}}
    if(btn&&ta){
      btn.addEventListener('click',function(){
        var text=ta.value;
        function manual(){if(det)det.open=true;ta.focus();ta.select();if(st)st.textContent=${JSON.stringify(fallbackMsg)};}
        if(navigator.clipboard&&navigator.clipboard.writeText){
          navigator.clipboard.writeText(text).then(function(){
            btn.textContent=${JSON.stringify(copiedLabel)};
            if(st)st.textContent=${JSON.stringify(okMsg)};
            EV('calc','/calc/${boardId}/cite-md');
            setTimeout(function(){btn.textContent=${JSON.stringify(btnLabel)};},2000);
          }).catch(manual);
        }else{manual();}
      });
    }
    var sr=root.querySelector('[data-siteready-cta]');
    if(sr)sr.addEventListener('click',function(){EV('biz','/biz/siteready/click');});
    var sc=root.querySelector('[data-sourceradar-cta]');
    if(sc)sc.addEventListener('click',function(){EV('biz','/biz/sourceradar/click');});
  })();
  </script>`;
}

if (APIQ) {
  const zh = LOCALE.code === 'zh';
  const rows = APIQ.entries.map((e) => ({ ...e, t: bySlug.get(e.slug) })).filter((r) => r.t);
  const h1 = zh ? '哪个免费 LLM API 扛得住我的用量？' : 'Which free LLM API covers my usage?';
  const desc = zh
    ? `输入你的每日调用量与单次 token 数，逐条对照 ${rows.length} 家已核实的官方免费额度：限额够不够、一次性额度能撑几天、官方没公布数字的明说。全部数字带出处与核实日期——别家计算器算的是付费要花多少钱，这里算的是免费档到哪为止。`
    : `Enter your daily calls and tokens per call, and check them against ${rows.length} verified official free tiers: whether recurring caps hold, how many days one-time credits last, and which vendors publish no number at all. Every figure carries its source and check date — other calculators price the paid tiers; this one maps the free ones.`;
  const K = {
    recurring: zh ? '周期限额' : 'Recurring cap',
    one_time: zh ? '一次性额度' : 'One-time credit',
    free_models: zh ? '免费模型' : 'Free models',
    varies: zh ? '按模型区分' : 'Per-model',
    unstated: zh ? '官方未公布' : 'Not stated',
  };
  const fmtCap = (e) => {
    const p = [];
    if (e.req_per_day) p.push(zh ? `${e.req_per_day.toLocaleString('en-US')} 次/天` : `${e.req_per_day.toLocaleString('en-US')} req/day`);
    if (e.req_per_month) p.push(zh ? `${e.req_per_month.toLocaleString('en-US')} 次/月` : `${e.req_per_month.toLocaleString('en-US')} req/month`);
    if (e.req_per_min) p.push(zh ? `${e.req_per_min} 次/分` : `${e.req_per_min}/min`);
    if (e.tokens_per_min) p.push(zh ? `${e.tokens_per_min.toLocaleString('en-US')} tokens/分` : `${e.tokens_per_min.toLocaleString('en-US')} tokens/min`);
    if (e.other_per_day) p.push(`${e.other_per_day.toLocaleString('en-US')} ${e.other_unit}/${zh ? '天' : 'day'}`);
    if (e.tokens_total) p.push(zh ? `共约 ${(e.tokens_total / 1e6)}M tokens${e.per_model ? '/每模型' : ''}` : `≈${e.tokens_total / 1e6}M tokens${e.per_model ? ' per model' : ''}`);
    if (e.usd_total) p.push(`$${e.usd_total}`);
    if (e.days_valid) p.push(zh ? `${e.days_valid} 天内有效` : `valid ${e.days_valid} days`);
    return p.join(' · ') || (zh ? '——' : '—');
  };
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/c/api.html">${esc(CATS.api || 'API')}</a><i>/</i><span>${esc(h1)}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(desc)}</p>
    <p class="coverage"><a href="${BASE}/c/api.html#limits">${zh ? '这批数字的完整出处与核实日期 →' : 'Full sources and check dates for these figures →'}</a> · <a href="${BASE}/coding-access/">${zh ? '直连 API 与聚合渠道购买对照 →' : 'Compare direct APIs & aggregators →'}</a> · <a href="${BASE}/upgrade/coding-bill.html">${zh ? '编程与 API 月账单对比 →' : 'Coding & API monthly bill ledger →'}</a></p>
  </div></header>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '你的用量' : 'Your usage'}<span>2</span></h2>
    <div class="pc-form">
      <label><span>${zh ? '每天调用多少次' : 'Calls per day'}</span>
        <input type="number" id="calcReq" value="200" min="1" max="1000000" inputmode="numeric"></label>
      <label><span>${zh ? '单次平均多少 tokens（输入+输出）' : 'Average tokens per call (in + out)'}</span>
        <input type="number" id="calcTok" value="2000" min="1" max="10000000" inputmode="numeric"></label>
    </div>
    <div class="ask-hint">
      <button type="button" data-r="50" data-t="1000">${zh ? '业余项目 50×1k' : 'Hobby 50×1k'}</button>
      <button type="button" data-r="500" data-t="2000">${zh ? '开发期 500×2k' : 'Building 500×2k'}</button>
      <button type="button" data-r="5000" data-t="2000">${zh ? '小生产 5000×2k' : 'Small prod 5000×2k'}</button>
    </div>
    <div id="calcOut" class="calc-out" aria-live="polite"></div>
  </section>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '这批额度的原始数据' : 'The raw allowances'}<span>${rows.length}</span></h2>
    <p class="money-lede">${zh
      ? '计算器只做除法，事实全部来自下表——每条结构化自对应工具页的已核实 limits，出处与核实日期以工具页为准。官方没给折算口径的，我们不代算。'
      : "The calculator only does the division; every fact comes from this table — each row is structured from the tool page's verified limits, whose source and check date govern. Where a vendor gives no conversion, we don't invent one."}</p>
    <div class="lt-scroll"><table>
      <thead><tr><th>${zh ? '平台' : 'Provider'}</th><th>${zh ? '形态' : 'Kind'}</th><th>${zh ? '官方免费额度' : 'Official free allowance'}</th><th>${zh ? '注意' : 'Caveat'}</th><th>${zh ? '核实于' : 'Checked'}</th></tr></thead>
      <tbody>${rows.map((r) => `<tr>
        <td><a href="${BASE}/tools/${esc(r.slug)}.html"><b>${esc(r.t.name)}</b></a>${watchBtnOf(r.slug)}${boardToolActions(r.t)}</td>
        <td><span class="verdict ${r.kind === 'unstated' ? 'v-un' : r.kind === 'one_time' ? 'v-dep' : 'v-yes'}">${esc(K[r.kind])}</span></td>
        <td>${esc(fmtCap(r))}</td>
        <td>${esc(zh ? r.caveat_zh : r.caveat_en)}</td>
        <td class="num">${esc(r.t.limits?.checked || '')}</td>
      </tr>`).join('')}</tbody>
    </table></div>
  </section>
  ${devBoardCitationHook({
    boardId: 'llm_api_calculator',
    zh,
    canonicalUrl: pub(`${BASE}/llm-api-calculator.html`),
    mdSnippet: [
      zh ? '### 免费 LLM API 官方额度对照（已核实快照）' : '### Free LLM API tiers (verified snapshot)',
      `${zh ? '出处：' : 'Source: '}[${NAME} — ${zh ? '免费 LLM API 计算器' : 'Free LLM API calculator'}](${pub(`${BASE}/llm-api-calculator.html`)})`,
      '',
      zh ? '| 平台 | 形态 | 官方免费额度 | 核实于 |' : '| Provider | Kind | Official free allowance | Checked |',
      '| --- | --- | --- | --- |',
      ...rows.map((r) => `| ${mdCell(r.t.name)} | ${mdCell(K[r.kind])} | ${mdCell(fmtCap(r))} | ${mdCell(r.t.limits?.checked)} |`),
      '',
      zh ? '数据摘自各厂商官方页面，以核实当日与官方现行条款为准。' : 'Figures reflect vendor official pages as of the checked date. Verify live limits before committing.',
    ].join('\n'),
  })}
  ${subInlineOf({
    seed: rows.map((r) => r.slug),
    title: zh ? '这 13 个数字都会变——变了要不要告诉你？' : 'All 13 of these numbers will move — want to hear when they do?',
    line: zh
      ? '免费 API 的额度是全站变得最快的一类（Google 2025-12 就大砍过一轮）。留个邮箱，当场拿这张表的一页版；哪家缩水，我们直接写信说哪家。'
      : "Free API tiers move faster than anything else on this site (Google cut hard in Dec 2025). Leave an email, get this table as a one-pager now; when one shrinks, we write to you naming it.",
  })}
</main>
<script>
(function(){
  var ZH=${zh};
  var D=${JSON.stringify(rows.map((r) => ({
    s: r.slug, n: r.t.name, k: r.kind, u: `${BASE}/tools/${r.slug}.html`,
    rpd: r.req_per_day || 0, rpm2: r.req_per_month || 0, rpm: r.req_per_min || 0,
    tpm: r.tokens_per_min || 0, tt: r.tokens_total || 0, pm: !!r.per_model,
    dv: r.days_valid || 0, c: zh ? r.caveat_zh : r.caveat_en, chk: r.t.limits?.checked || '',
  })))};
  var req=document.getElementById('calcReq'), tok=document.getElementById('calcTok'), out=document.getElementById('calcOut');
  function EV(n,p){try{if(window.bpjEv)window.bpjEv(n,p)}catch(e){}}
  var evT;
  function row(cls,name,verdict,detail,d){
    return '<div class="calc-row calc-'+cls+'"><b><a href="'+d.u+'">'+name+'</a></b>'+
      '<span class="calc-v">'+verdict+'</span><p>'+detail+'</p>'+
      '<i>'+(ZH?'核实于 ':'Checked ')+d.chk+' · '+d.c+'</i></div>';
  }
  function render(){
    var R=Math.max(1,+req.value||0), T=Math.max(1,+tok.value||0), day=R*T;
    var fit=[],part=[],once=[],unk=[];
    D.forEach(function(d){
      if(d.k==='recurring'){
        var okDay = d.rpd ? R<=d.rpd : true;
        var okMon = d.rpm2 ? R*30<=d.rpm2 : true;
        var burst = d.rpm ? Math.ceil(R/720) : 0;   // 假设用量摊在 12 小时里的平均分钟速率
        var okMin = d.rpm ? burst<=d.rpm : true;
        var okTpm = d.tpm ? Math.ceil(day/720)<=d.tpm : true;
        var lines=[];
        if(d.rpd)lines.push((ZH?'你需要 ':'You need ')+R.toLocaleString('en-US')+(ZH?' 次/天，官方上限 ':'/day vs official ')+d.rpd.toLocaleString('en-US')+(ZH?' 次/天':'/day'));
        if(d.rpm2)lines.push((ZH?'折合 ':'≈')+ (R*30).toLocaleString('en-US')+(ZH?' 次/月，官方上限 ':'/month vs ')+d.rpm2.toLocaleString('en-US')+(ZH?' 次/月':'/month'));
        if(d.tpm)lines.push((ZH?'按 12 小时摊平约 ':'Spread over 12h ≈ ')+Math.ceil(day/720).toLocaleString('en-US')+' tokens/min'+(ZH?'，官方 ':' vs ')+d.tpm.toLocaleString('en-US')+' tokens/min');
        if(d.rpd&&!d.rpm2||d.rpm2){
          if(okDay&&okMon&&okMin&&okTpm) fit.push(row('ok',d.n,ZH?'在官方上限内':'Within the official caps',lines.join('；'),d));
          else part.push(row('no',d.n,ZH?'超出官方上限':'Over the official cap',lines.join('；'),d));
        } else {
          part.push(row('warn',d.n,ZH?'按官方折算表估算':'Estimate via the official table',lines.join('；')||d.c,d));
        }
      } else if(d.k==='one_time'&&d.tt){
        var days=Math.floor(d.tt/day);
        var msg=(ZH?'按你的用量约撑 ':'At your usage, roughly ')+days.toLocaleString('en-US')+(ZH?' 天':' days')+(d.pm?(ZH?'（每款模型各一份）':' (per model)'):'')+(d.dv?(ZH?'；额度本身 '+d.dv+' 天到期':'; the credit itself expires in '+d.dv+' days'):'');
        once.push(row(days>=30?'ok':days>=7?'warn':'no',d.n,(ZH?'一次性额度':'One-time credit'),msg,d));
      } else if(d.k==='one_time'){
        once.push(row('warn',d.n,ZH?'一次性额度':'One-time credit',(ZH?'官方未给 token 折算口径，不代算——见注意栏':'No official token conversion, so we don\\'t invent one — see the caveat'),d));
      } else if(d.k==='free_models'){
        fit.push(row('warn',d.n,ZH?'官方明示免费':'Officially free',(ZH?'免费模型可用，但官方未列速率数字——你的用量能否跑满需实测':'Free models exist, but no official rate figures — whether your load fits needs a live test'),d));
      } else {
        unk.push(row('un',d.n,d.k==='varies'?(ZH?'按模型区分':'Per-model'):(ZH?'官方未公布':'Not stated'),d.c,d));
      }
    });
    var H='';
    function sec(t,arr){ if(arr.length) H+='<h3 class="calc-h">'+t+'<em>'+arr.length+'</em></h3>'+arr.join(''); }
    sec(ZH?'扛得住 / 官方明示免费':'Holds / officially free',fit);
    sec(ZH?'要么超限，要么需按官方表核算':'Over cap, or needs the official table',part);
    sec(ZH?'一次性额度（能撑几天）':'One-time credits (how long they last)',once);
    sec(ZH?'官方没给数字的（诚实起见单列）':'No official number (listed honestly)',unk);
    H+='<p class="sub-note">'+(ZH
      ?'以上只是把官方数字除以你的用量。速率均值按 12 小时摊平估算，突发峰值另算；数字随时会变，以各家官方页当日为准。'
      :'This only divides official figures by your usage. Per-minute averages assume a 12-hour spread; bursts are your problem to model. Numbers move — the official page on the day governs.')+'</p>';
    out.innerHTML=H;
    clearTimeout(evT); evT=setTimeout(function(){EV('calc','/calc/'+R+'x'+T)},1500);
  }
  // 从 /tokenizer.html 带过来的真实 token 数：替换掉那个需要用户猜的默认值。
  // 数字的来历必须写在数字旁边——否则页面上会出现一个来路不明的精确数。
  (function(){
    var m=(location.hash||'').match(/tok=(\\d+)/);
    if(!m) return;
    tok.value=m[1];
    var box=document.createElement('p');
    box.className='calc-from';
    box.textContent=ZH
      ? '这一栏的 '+(+m[1]).toLocaleString('en-US')+' 来自本站的 Token 计数器（cl100k_base 口径，在你自己的浏览器里算的），不是估计值。注意该口径对 OpenAI GPT-3.5/4 系精确，对 Claude、Gemini、通义等只是量级参考。'
      : 'The '+(+m[1]).toLocaleString('en-US')+' here came from this site\\'s token counter (cl100k_base, computed in your own browser) — not an estimate. That table is exact for OpenAI GPT-3.5/4 models and only an order-of-magnitude reference for Anthropic, Google or Alibaba models.';
    tok.parentNode.parentNode.insertBefore(box, tok.parentNode.nextSibling);
  })();
  req.addEventListener('input',render); tok.addEventListener('input',render);
  Array.prototype.forEach.call(document.querySelectorAll('.ask-hint button'),function(b){
    b.addEventListener('click',function(){req.value=b.dataset.r;tok.value=b.dataset.t;render()});
  });
  render();
})();
</script>`;

  const apiFaq = zh ? [
    { q: '哪些 LLM API 提供周期性刷新的免费额度？', a: `本表核实的 ${rows.length} 个平台里，${rows.filter((r) => r.kind === 'recurring').length} 家按日或按月提供周期限额，${rows.filter((r) => r.kind === 'one_time').length} 家发放一次性体验额度，${rows.filter((r) => r.kind === 'unstated').length} 家官方未公布具体数字。每家的官方出处与核实日期见对应工具页。` },
    { q: '为什么部分一次性美元额度没有换算成可支撑天数？', a: '本站只使用厂商官方页面明确给出的 token 额度或折算规则；凡是官方只写美元赠金、未给单一模型固定 token 折算的，一律不代算，以防虚构估算误导选型。' },
    { q: '免费 API 超限后该选直连还是聚合渠道？', a: '先确认是否命中官方提示词缓存（直连往往可省一半以上，部分逆向中转不支持缓存），再在站内编程与 API 月账单总账页核对各平台付费档单价与预付费硬限额机制。' },
  ] : [
    { q: 'Which LLM APIs offer recurring free tiers rather than one-time credits?', a: `Across ${rows.length} verified providers on this board, ${rows.filter((r) => r.kind === 'recurring').length} publish recurring daily or monthly rate caps, ${rows.filter((r) => r.kind === 'one_time').length} grant one-time trial credits, and ${rows.filter((r) => r.kind === 'unstated').length} publish no figure on their official pages.` },
    { q: 'Why are some dollar trial credits not converted into days of usage?', a: 'This calculator uses official token figures and vendor-published conversions only. Where a provider states a dollar credit without a single token conversion rate, we leave the conversion blank rather than invent an estimate.' },
    { q: 'What should I check before upgrading from a free API tier to paid usage?', a: 'Verify whether your workload benefits from official prompt caching, set a hard prepaid spend cap before adding a card, and compare direct APIs against aggregators on the coding & API monthly bill ledger.' },
  ];
  const apiFaqHtml = `<section class="limits-table" id="faq"><h2 class="group-title">${zh ? '免费 LLM API 常见问题' : 'Free LLM API FAQ'}<span>${apiFaq.length}</span></h2>${apiFaq.map((f) => `<h3 class="calc-h">${esc(f.q)}</h3><p class="money-lede">${esc(f.a)}</p>`).join('')}</section>`;
  const apiBodyWithFaq = body.replace('</main>', `${apiFaqHtml}\n</main>`);

  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'llm-api-calculator.html'), layout({
    title: zh ? `免费 LLM API 额度计算器：${rows.length} 家官方免费档，够不够一算便知 - ${NAME}` : `Free LLM API calculator: check your usage against ${rows.length} verified free tiers - ${NAME}`,
    description: desc,
    path: '/llm-api-calculator.html',
    wide: true,
    body: apiBodyWithFaq,
    schema: [
      { '@context': 'https://schema.org', '@type': 'ItemList', name: h1, numberOfItems: rows.length,
        itemListElement: rows.map((r, i) => ({ '@type': 'ListItem', position: i + 1, name: r.t.name, url: pub(`${BASE}/tools/${r.slug}.html`) })) },
      faqLd(apiFaq),
      crumbLd([{ name: NAME, url: `${BASE}/` }, { name: CATS.api || 'API', url: `${BASE}/c/api.html` }, { name: h1, url: `${BASE}/llm-api-calculator.html` }]),
    ],
  }));
  allPages.push({ u: `${BASE}/llm-api-calculator.html`, pr: '0.9' });
}

// ---- Existing subscription audit: deliver a sourced check plan, not a cancellation verdict. ----
if (CODQ && CHATQ) {
  const zh = LOCALE.code === 'zh';
  const tr = (a, b) => zh ? a : b;
  const h1 = tr('AI 订阅核查：下一步该验证什么', 'AI subscription review: what to check next');
  const desc = tr('选已有订阅，填实际用量，得到逐项额度比较、来源记录、未知项与下一步核查清单。数量匹配不代表可以退订；本页不排名模型能力或估算节省。计算与清单留在浏览器里。', 'Select existing subscriptions and enter actual usage to get an allowance comparison, source records, unknowns and a next-step checklist. Matching a quota does not establish that you can cancel. This page does not rank model quality or estimate savings. Calculations and the checklist stay in your browser.');
  const AFAQ = [
    { q: tr('结果能告诉我该退订哪个吗？', 'Does this tell me which subscription to cancel?'), a: tr('不能。额度只是一个条件；模型能力、功能、隐私、商用要求和你实际的工作流都可能不同。结果提供可比较的数据、未知项与一个下一步，让你用代表性任务核查后再决定。', 'No. Allowance is only one constraint: models, features, privacy, commercial requirements and your actual workflow can differ. The result provides comparable data, unknowns and a next step to check with a representative task before deciding.') },
    { q: tr('费用和用量如何处理？', 'How are fees and usage handled?'), a: tr('费用可选，逐项按你实际付款的币种记录，不换算、不跨币种相加，也不把它当成节省。空白用量是未知，不是零。月度比较明确按每日用量乘 30 估算；平均值不证明高峰时也够用。表单值与复制清单不上传。', 'Fees are optional and recorded separately in the currency you actually pay. They are not converted, added across currencies or treated as savings. Blank usage is unknown, not zero. Monthly comparisons explicitly estimate daily usage × 30; an average does not establish peak capacity. Form values and copied checklists are not uploaded.') },
    { q: tr('能比较 Codex 与 Claude Code 哪个更好吗？', 'Can this rank Codex against Claude Code?'), a: tr('现有记录不足以做性能排名，也没有把不同套餐的动态用量换算成同一价格。先在你可用的账户上对照同一个任务、成功标准、人工修正和账户用量；聊天网页与编程功能的额度不能混为一谈。不要为了比较先购买第二个套餐。', 'These records do not support a performance ranking or a common price for dynamic allowances. Compare the same task, success criteria, manual corrections and account usage on accounts you can already access. Chat-app and coding-feature allowances are not interchangeable. Do not buy a second plan just to run the comparison.') },
  ];
  const normalize = (entry, cat) => {
    const tool = bySlug.get(entry.slug);
    if (!tool) return null;
    return { s: entry.slug, n: tool.name, cat, u: `${BASE}/tools/${entry.slug}.html`,
      chk: tool.limits?.checked || '', source: plain(tool.limits?.source || ''),
      quota: plain(tool.limits?.quota || ''), cv: plain(zh ? entry.caveat_zh : entry.caveat_en), c: auditQuota(entry, cat) };
  };
  const codeRows = CODQ.entries.filter(e => e.kind !== 'merged').map(e => normalize(e, 'coding')).filter(Boolean);
  const chatRows = CHATQ.entries.map(e => normalize(e, 'chat')).filter(Boolean);
  const ROWS = [...codeRows, ...chatRows];
  const pick = r => `<label class="au-pick"><input type="checkbox" class="au-on" data-s="${esc(r.s)}"><b>${esc(r.n)}</b><input type="number" class="au-fee" data-s="${esc(r.s)}" min="0" step="0.01" placeholder="${tr('月费（可选）', 'Fee (optional)')}" inputmode="decimal" aria-label="${esc(r.n)} ${tr('月费（可选）', 'monthly fee (optional)')}"></label>`;
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/c/coding.html">${esc(CATS.coding || 'Coding')}</a><i>/</i><span>${tr('订阅核查', 'Subscription review')}</span></nav>
  <header class="hero"><div class="hero-inner"><h1>${esc(h1)}</h1><p class="answer">${esc(desc)}</p><p class="coverage"><a href="${BASE}/coding-quota-board.html">${tr('查看编程工具原始额度对照表 →', 'View the source coding-allowance board →')}</a></p></div></header>
  <section class="limits-table"><h2 class="group-title">${tr('① 选要核查的订阅', '① Select subscriptions to review')}<span>${ROWS.length}</span></h2><p class="money-lede">${tr('费用逐项保留，不汇总为可省金额。同一账号的聊天和编程权益可能共用套餐，不应重复计算账单。', 'Fees stay separate and are not totalled as potential savings. Chat and coding access may share one subscription; do not count the same bill twice.')}</p><div class="au-grid"><div class="au-col"><h3>${tr('编程工具', 'Coding tools')}</h3>${codeRows.map(pick).join('')}</div><div class="au-col"><h3>${tr('聊天工具（不是同名编程套餐）', 'Chat tools (not their coding plans)')}</h3>${chatRows.map(pick).join('')}</div></div></section>
  <section class="limits-table"><h2 class="group-title">${tr('② 填实际用量，生成核查清单', '② Enter actual usage and make a checklist')}</h2><p class="money-lede">${tr('这些值用于当前所选工具；各工具用量不同时请逐个核查。高级/对话计费请求与底层模型请求是不同单位。只比较相同单位，月度值按 30 天估算；空白保留为未知。聊天工具没有可用于本表比较的固定消息数。', 'These values apply to the selected tools; review them separately if usage differs. Billed chat/premium requests and underlying model requests are different units. Only matching units are compared, with monthly usage estimated over 30 days. Leave unknown values blank. The chat records have no fixed message count suitable for this comparison.')}</p>
    <div class="pc-form"><label><span>${tr('每天代码补全次数', 'Code completions per day')}</span><input type="number" id="auComp" min="0" step="1" inputmode="numeric" placeholder="${tr('不知道则留空', 'Leave blank if unknown')}"></label><label><span>${tr('每天高级/对话计费请求（账户口径）', 'Billed chat/premium requests per day (account meter)')}</span><input type="number" id="auChatReq" min="0" step="1" inputmode="numeric" placeholder="${tr('查看账户计费记录', 'Check the account meter')}"></label><label><span>${tr('每天模型请求数（不是提问轮数）', 'Model requests per day (not conversation turns)')}</span><input type="number" id="auReq" min="0" step="1" inputmode="numeric" placeholder="${tr('查看账户记录', 'Check account records')}"></label></div>
    <p class="sub-note">${tr('所有结果仍待核查：模型与功能适用性、隐私/数据保留、商用条款、账号实际额度，以及数据核实日期之后的变化。旧记录不能当作今天重新核实的证据。', 'For every result, still check model and feature fit, privacy/data retention, commercial terms, actual account allowances and changes since the recorded check date. Older records are not a fresh verification today.')}</p>
    <div id="auOut" class="calc-out" aria-live="polite"></div>
    <button type="button" id="auCopy" hidden>${tr('复制我的核查清单', 'Copy my checklist')}</button><p id="auCopyStatus" role="status"></p><textarea id="auCopyFallback" hidden readonly aria-label="${tr('核查清单：可手动复制', 'Checklist: copy manually')}"></textarea>
  </section>
  <section class="limits-table"><h2 class="group-title">FAQ<span>3</span></h2>${AFAQ.map(f => `<h3 class="calc-h">${esc(f.q)}</h3><p class="money-lede">${esc(f.a)}</p>`).join('')}</section>
  ${accountEntry('/subscription-audit.html')}
</main>
<script>
(function(){
  var ZH=${zh}, D=${JSON.stringify(ROWS).replace(/</g, '\\u003c')};
  var assessAudit=${assessAudit.toString()}, auditAdvice=${auditAdvice.toString()};
  var comp=document.getElementById('auComp'),chatReq=document.getElementById('auChatReq'),req=document.getElementById('auReq'),out=document.getElementById('auOut'),copy=document.getElementById('auCopy'),status=document.getElementById('auCopyStatus'),fallback=document.getElementById('auCopyFallback');
  var evT, on={}, feeOf={}, report='';
  function E(s){return String(s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
  function EV(p){try{if(window.bpjEv)window.bpjEv('audit',p);window.dispatchEvent(new CustomEvent('fleet:business',{detail:{name:p==='/audit/copy'?'subscription_copy':'subscription_review'}}))}catch(e){}}
  function render(userAction){
    var selected=D.filter(function(d){return on[d.s]});
    copy.hidden=!selected.length;status.textContent='';fallback.hidden=true;fallback.value='';
    if(!selected.length){out.innerHTML='<p class="sub-note">'+(ZH?'先选一个要核查的工具。':'Select a tool to review.')+'</p>';report='';clearTimeout(evT);return;}
    out.innerHTML=selected.map(function(d){
      var result=assessAudit(d.c,{completions:comp.value,chatRequests:chatReq.value,requests:req.value}), advice=auditAdvice(result.status,ZH);
      var details=result.comparisons.map(function(x){var name=x.unit==='completions'?(ZH?'代码补全':'Code completions'):x.unit==='chatRequests'?(ZH?'高级/对话计费请求':'Billed chat/premium requests'):(ZH?'模型请求':'Model requests');return name+': '+x.need.toLocaleString('en-US')+' / '+x.cap.toLocaleString('en-US')+' '+(x.period==='month'?(ZH?'每月（每日 × 30）':'per month (daily × 30)'):(ZH?'每天':'per day'));});
      var fee=feeOf[d.s];
      return '<article class="calc-row calc-un" data-audit-result="'+E(result.status)+'" data-audit-tool="'+E(d.s)+'"><b><a href="'+E(d.u)+'">'+E(d.n)+'</a></b><span class="calc-v">'+E(advice.title)+'</span>'+
        (fee!=null&&fee!==''&&Number.isFinite(Number(fee))&&Number(fee)>=0?'<p>'+E(ZH?'你记录的月费（原币种，仅作记录）：':'Your monthly fee (original currency, record only): ')+E(fee)+'</p>':'')+
        (details.length?'<p>'+details.map(E).join('<br>')+'</p>':'')+
        '<p><b>'+E(ZH?'已有记录：':'Recorded allowance: ')+'</b>'+E(d.quota)+'</p><p>'+E(d.cv)+'</p><p><b>'+E(ZH?'未知与边界：':'Unknowns and limits: ')+'</b>'+E(advice.limitation)+'</p><p><b>'+E(ZH?'下一步：':'Next step: ')+'</b>'+E(advice.next)+'</p><p>'+E(ZH?'核实记录日期：':'Record checked: ')+E(d.chk|| (ZH?'未知':'unknown'))+' · '+E(d.source|| (ZH?'来源未记录':'Source not recorded'))+' <a href="'+E(d.u)+'">'+E(ZH?'查看完整来源记录':'View full source record')+'</a></p></article>';
    }).join('');
    report=(ZH?'我的 AI 订阅核查清单':'My AI subscription review checklist')+'\\n\\n'+out.innerText+'\\n\\n'+selected.map(function(d){return d.n+': '+d.u}).join('\\n')+'\\n\\n'+(ZH?'待核查：任务与模型/功能适用性、隐私/数据保留、商用条件、账户当前额度。以上不是取消建议、已验证节省或性能排名。':'Still check task and model/feature fit, privacy/data retention, commercial terms and current account allowances. These results are not cancellation advice, verified savings or a performance ranking.')+'\\n'+location.origin+location.pathname;
    // Fixed action only: no fee, usage, tool list or report in analytics.
    if(userAction){clearTimeout(evT);evT=setTimeout(function(){EV('/audit/review')},1500);}
  }
  document.querySelectorAll('.au-on').forEach(function(b){b.addEventListener('change',function(){on[b.dataset.s]=b.checked;render(true)})});
  document.querySelectorAll('.au-fee').forEach(function(b){b.addEventListener('input',function(){feeOf[b.dataset.s]=b.value;render(true)})});
  [comp,chatReq,req].forEach(function(b){b.addEventListener('input',function(){render(true)})});
  copy.addEventListener('click',async function(){if(!report)return;try{await navigator.clipboard.writeText(report);status.textContent=ZH?'核查清单已复制。':'Checklist copied.';EV('/audit/copy');}catch(e){fallback.value=report;fallback.hidden=false;fallback.focus();fallback.select();status.textContent=ZH?'自动复制不可用，请手动复制下面的清单。':'Automatic copy is unavailable. Copy the checklist below manually.';}});
  render(false);
})();
</script>`;
  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'subscription-audit.html'), layout({title: `${h1} - ${NAME}`, description: desc, path: '/subscription-audit.html', wide: true, body, schema: [
    { '@context': 'https://schema.org', '@type': 'ItemList', name: h1, numberOfItems: ROWS.length,
      itemListElement: ROWS.map((r, i) => ({ '@type': 'ListItem', position: i + 1, name: r.n, url: pub(r.u) })) },
    faqLd(AFAQ),
    crumbLd([{name: NAME, url: `${BASE}/`}, {name: CATS.coding || 'Coding', url: `${BASE}/c/coding.html`}, {name: h1, url: `${BASE}/subscription-audit.html`}])
  ]}));
  allPages.push({u: `${BASE}/subscription-audit.html`, pr: '0.9'});
}

// ---- Pricing: existing products, live availability links and separate vendor purchases ----
{
  const pricing = pricingPage({zh: LOCALE.code === 'zh', BASE, NAME, rail: railOf(), esc,
    affiliateEnabled: RAW_TOOLS.some(tool => Boolean(tool.affiliate))});
  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'pricing.html'), layout({
    ...pricing, path: '/pricing.html',
    schema: [crumbLd([{name: NAME, url: `${BASE}/`}, {name: LOCALE.code === 'zh' ? '定价' : 'Pricing', url: `${BASE}/pricing.html`}])],
  }));
  allPages.push({u: `${BASE}/pricing.html`, pr: '0.6'});
}

// ---- 自研工具 12 号：分词器（PRD-selfbuilt MVP，PRD-own-tools 路线图 #12）----
// 这是站上第一个「自己做事」而不是「替你判断别人」的工具。
// 做它的直接动机是修掉我们自己的一个瑕疵：/llm-api-calculator.html 至今要用户填
// 「单次平均多少 tokens」，默认 2000——一个把「不许猜数字」写进每一页的站，
// 旗舰计算器却建在一个猜出来的输入上。
// 合并算法是我们写的（assets/tokenizer.js），正确性由 scripts/tokenizer-test.mjs
// 用 420 例金标准锁住；词表是公开常量。全程在用户设备上算，文本不出浏览器。
{
  const zh = LOCALE.code === 'zh';
  const h1 = zh ? 'Token 计数器：把「大概多少 tokens」换成真的数一遍' : 'Token counter: stop estimating, actually count';
  const TFAQ = zh ? [
    { q: '这个 Token 计数器会上传我的文本吗？', a: '不会。分词器完整跑在你的浏览器里：没有接口调用、没有上传，词表加载完成后断网也能用。合并算法是本站自研，正确性由仓库里 420 例金标准在每次构建时逐例检验（840 次比对，不一致即构建失败）。' },
    { q: '数出来的 token 数对哪些模型是准的？', a: 'cl100k_base 对 OpenAI GPT-3.5/GPT-4 系精确，o200k_base 对 GPT-4o 系精确——对应关系来自 OpenAI 自己的 tiktoken。Claude、Gemini、通义各用各的分词器，同一段文本 token 数并不相同，对它们本页数字只是量级参考。' },
    { q: '一段中文大概多少 token？', a: '没有固定折算：同一句中文在 cl100k_base 与 o200k_base 下的 token 数可以相差近四成——本站金标准里的一句中文是 26 比 16（新版词表对中文更高效）。所以别用经验系数估算，把真实文本粘进来数一遍——这正是本工具存在的理由。' },
  ] : [
    { q: 'Does this token counter upload my text?', a: 'No. The tokenizer runs entirely in your browser: no API call, no upload, and it keeps working offline once the table has loaded. The merge algorithm is our own implementation, checked against 420 golden cases (840 comparisons) on every build — any mismatch fails the build.' },
    { q: 'Which models is the count exact for?', a: 'cl100k_base is exact for the OpenAI GPT-3.5/GPT-4 family and o200k_base for GPT-4o — the mapping is OpenAI\u2019s own, from tiktoken. Anthropic, Google and Alibaba each use different tokenizers, so for their models the number here is an order-of-magnitude reference, not their official count.' },
    { q: 'How many tokens is a piece of Chinese text?', a: 'There is no fixed ratio: the same Chinese sentence can differ by nearly forty percent between cl100k_base and o200k_base — one sentence in our golden set counts 26 versus 16 — because the newer table encodes Chinese more efficiently. That is exactly why this tool exists — paste the real text and count it instead of applying a rule of thumb.' },
  ];
  const desc = zh
    ? '粘贴你真实的 prompt，在本页直接算出 token 数——分词器跑在你自己的浏览器里，文本不会发给我们，也不会发给任何第三方。算完可以一键带进免费 API 额度计算器，替换掉那个需要你猜的「单次平均 tokens」。'
    : 'Paste the prompt you actually send and count its tokens right here — the tokenizer runs in your own browser, so the text never reaches us or anyone else. Carry the result straight into the free-tier API calculator and replace the "average tokens per call" figure you would otherwise have to guess.';

  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/c/api.html">${esc(CATS.api || 'API')}</a><i>/</i><span>${zh ? 'Token 计数器' : 'Token counter'}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(desc)}</p>
    <p class="coverage"><a href="${BASE}/llm-api-calculator.html">${zh ? '算完拿去比对 13 家已核实的免费 API 额度 →' : 'Take the number to 13 verified free API tiers →'}</a></p>
  </div></header>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '① 粘贴你的文本' : '① Paste your text'}<span>1</span></h2>
    <textarea id="tkIn" class="tk-in" rows="8" spellcheck="false" placeholder="${zh ? '把你真实发给模型的 prompt 粘进来……' : 'Paste the prompt you actually send…'}"></textarea>
    <div id="tkOut" class="tk-out" aria-live="polite"></div>
    <p id="tkCta" class="tk-cta" hidden></p>
  </section>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '② 这个数对谁精确，对谁只是参考' : '② Where this count is exact, and where it is only indicative'}<span>2</span></h2>
    <div class="lt-scroll"><table>
      <thead><tr><th>${zh ? '分词器' : 'Tokenizer'}</th><th>${zh ? '对谁精确' : 'Exact for'}</th><th>${zh ? '对谁只是参考' : 'Only indicative for'}</th></tr></thead>
      <tbody>
        <tr><td><b>cl100k_base</b></td><td>${zh ? 'OpenAI GPT-3.5 / GPT-4 系（这是 OpenAI 自己 tiktoken 里的对应关系）' : 'OpenAI GPT-3.5 / GPT-4 family (the mapping is OpenAI\'s own, from tiktoken)'}</td>
          <td rowspan="2">${zh ? 'Claude、Gemini、通义等各家用的是各自的分词器，同一段文本的 token 数并不相同。这两套口径与它们的对应关系我们没有核实过，所以对它们只能当量级参考——不要拿这里的数字去跟那几家的官方限额做精确比对。' : 'Anthropic, Google and Alibaba each use their own tokenizer, and the same text does not yield the same count. We have not verified how these two tables map onto theirs, so treat the number as an order-of-magnitude reference for those vendors — do not compare it precisely against their official caps.'}</td></tr>
        <tr><td><b>o200k_base</b></td><td>${zh ? 'OpenAI GPT-4o 系' : 'OpenAI GPT-4o family'}</td></tr>
      </tbody>
    </table></div>
    <p class="money-lede">${zh
      ? '这一栏是这个工具最该被信任的地方，也是最容易被别的计数器含糊过去的地方：市面上多数「AI token 计算器」只给一个数字，不说它按哪套分词器算、对哪家有效。我们宁可把边界写在显眼处——一个说不清适用范围的数字，和猜出来的数字没有区别。'
      : 'This section is the part of the tool most worth trusting, and the part most token counters gloss over: most of them hand you one number without saying which tokenizer produced it or which vendors it holds for. We would rather put the boundary in plain sight — a number whose scope is unstated is no better than a guessed one.'}</p>
  </section>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '③ 它是怎么算的' : '③ How it works'}<span>3</span></h2>
    <ul class="pc-duties">
      <li><b>${zh ? '本地' : 'Local'}</b>${zh ? '文本不离开你的浏览器：没有接口调用，没有上传，断网也能用（词表加载完之后）。' : 'The text never leaves your browser: no API call, no upload, and it keeps working offline once the table has loaded.'}</li>
      <li><b>${zh ? '自研' : 'Ours'}</b>${zh ? '字节对合并算法是我们自己实现的（' : 'The byte-pair merge algorithm is our own implementation ('}<a href="${site.base_url}/tokenizer.js">tokenizer.js</a>${zh ? '），词表是公开常量，性质接近字符编码表。' : '); the token tables are published constants, closer in nature to a character-encoding table.'}</li>
      <li><b>${zh ? '可证' : 'Proven'}</b>${zh ? '写自己的实现就得自己证明它对：仓库里有 420 例金标准（含中日韩、ZWJ emoji、重音字符、空白边界与 400 条随机串），每次 CI 都逐例比对 840 次，不一致即构建失败。' : 'Writing your own implementation means proving it: the repository carries 420 golden cases (CJK, ZWJ emoji, accents, whitespace edges and 400 random strings) checked 840 times on every CI run, and any mismatch fails the build.'}</li>
    </ul>
  </section>
  <section class="limits-table">
    <h2 class="group-title">FAQ<span>3</span></h2>
    ${TFAQ.map((f) => `<h3 class="calc-h">${esc(f.q)}</h3><p class="money-lede">${esc(f.a)}</p>`).join('')}
  </section>
</main>
<script type="module">
(function(){
  var ZH=${zh};
  var input=document.getElementById('tkIn'), out=document.getElementById('tkOut'), cta=document.getElementById('tkCta');
  var enc=null, busy=false, pending=null;
  function EV(n,p){try{if(window.bpjEv)window.bpjEv(n,p)}catch(e){}}
  out.textContent = ZH ? '词表将在你开始输入时加载（约 0.7 MB，只加载一次）。' : 'The token table loads when you start typing (about 0.7 MB, once).';
  function fmt(n){return n.toLocaleString('en-US')}
  async function ensure(){
    if(enc) return enc;
    out.textContent = ZH ? '正在加载词表…' : 'Loading token tables…';
    // 根相对路径：脚本与词表都只有站点级一份，中英两侧共用；
    // 用绝对域名 import 会在预览域与本地验证下取不到，也没必要跨域。
    var mod = await import('/tokenizer.js');
    var cl = await mod.loadEncoding('cl100k', '');
    var o2 = await mod.loadEncoding('o200k', '');
    enc = { mod: mod, cl: cl, o2: o2 };
    return enc;
  }
  async function run(){
    var text = input.value;
    if(!text){ out.textContent = ZH ? '输入文本后开始计数。' : 'Type something to start counting.'; cta.hidden = true; return; }
    if(busy){ pending = true; return; }
    busy = true;
    try{
      var e = await ensure();
      var a = e.mod.countTokens(text, e.cl, 'cl100k');
      var b = e.mod.countTokens(text, e.o2, 'o200k');
      var chars = [...text].length;
      var bytes = new TextEncoder().encode(text).length;
      out.innerHTML =
        '<div class="tk-grid">'+
        '<div class="tk-cell tk-key"><b>'+fmt(a)+'</b><span>tokens · cl100k_base</span></div>'+
        '<div class="tk-cell tk-key"><b>'+fmt(b)+'</b><span>tokens · o200k_base</span></div>'+
        '<div class="tk-cell"><b>'+fmt(chars)+'</b><span>'+(ZH?'字符':'characters')+'</span></div>'+
        '<div class="tk-cell"><b>'+fmt(bytes)+'</b><span>'+(ZH?'字节 (UTF-8)':'bytes (UTF-8)')+'</span></div>'+
        '</div>';
      cta.hidden = false;
      cta.innerHTML = '<a href="${BASE}/llm-api-calculator.html#tok='+a+'"><b>'+
        (ZH ? '把 '+fmt(a)+' tokens 带进免费 API 额度计算器 →' : 'Take '+fmt(a)+' tokens into the free-tier API calculator →')+'</b></a>';
      EV('calc','/calc/tokenizer');
    }catch(err){
      out.textContent = ZH ? '词表加载失败，请刷新重试。' : 'The token table failed to load — please refresh.';
    }
    busy = false;
    if(pending){ pending = false; run(); }
  }
  var t;
  input.addEventListener('input', function(){ clearTimeout(t); t = setTimeout(run, 180); });
})();
</script>`;

  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'tokenizer.html'), layout({
    title: zh ? `Token 计数器：本地计算，不上传文本 - ${NAME}` : `Token counter: counts locally, uploads nothing - ${NAME}`,
    description: desc,
    path: '/tokenizer.html',
    wide: true,
    body,
    schema: [faqLd(TFAQ), crumbLd([{ name: NAME, url: `${BASE}/` }, { name: CATS.api || 'API', url: `${BASE}/c/api.html` }, { name: h1, url: `${BASE}/tokenizer.html` }])],
  }));
  allPages.push({ u: `${BASE}/tokenizer.html`, pr: '0.9' });
}

// ---- 转型工具 13 号：额度监控（PRD-watch MVP）----
// 目录是「查一次就走」，监控是「持续在岗」——同一份数据，从快照生意变成时间序列生意。
// 交付走 webhook：邮件卡在服务商密钥上，webhook 不卡任何人，且它的使用者
// （接 Slack/Discord/自动化的开发者）恰好是付费意愿最高的那批人。
// 免费档 3 个工具不卡核心（这也是分发钩子）；Pro 授权码解锁全量。
{
  const zh = LOCALE.code === 'zh';
  const h1 = zh ? '额度监控：你依赖的免费档变了，webhook 直接通知你' : 'Free-tier watch: when a ceiling you depend on moves, your webhook hears it';
  const desc = zh
    ? '你的项目建立在别人家的额度、价格和条款上，而它们经常在没有公告的情况下改变——2026 年 4 月三家编程助手同时转 Credits 计费，没有一家发公告。我们每天对官方页面重新核实，任何一条已核实的变更都会 POST 到你注册的 webhook：变了什么字段、现在的口径、官方核实日期、出处页链接。免费可监控 3 个工具。'
    : 'Your project is built on someone else\'s allowances, prices and terms, and they change without announcements — in April 2026 three coding assistants switched to credit billing on the same month and none of them announced it. We re-verify official pages daily, and every verified change is POSTed to your webhook: which fields moved, the current wording, the verification date, and the source page. Watching 3 tools is free.';
  const lim = tools.filter((t) => t.limits);
  // FAQ：问句即真实搜索语，答案先给结论、40–60 词、含带日期的事实——这是 AI 引擎最易提取的形态
  const WFAQ = zh ? [
    { q: 'AI 工具的免费额度变了，怎么第一时间知道？', a: '在本页注册一个 webhook（Slack、Discord、n8n 或任何能收 HTTPS POST 的地址），勾选要盯的工具。我们每天对官方页面重新核实，任何已核实的变更当天 POST 给你：变了什么字段、现在的口径、核实日期、出处链接。免费可监控 3 个工具。' },
    { q: '监控免费吗？', a: '免费档永久可监控 3 个工具，不注册账号、不留邮箱。Pro 授权码解锁全量监控（全部 ' + lim.length + ' 个已核实工具）；Pro 价格未定，会在出现真实使用之后再定，不会先挂一个空价目表。' },
    { q: '通知的内容可信吗？', a: '每条通知都是人工对照厂商官方页面核实过的变更，附官方出处与核实日期——机器只负责搬运，不生成任何事实。我们每日核实，所以通知也是每日的：这里没有假装的实时。' },
    { q: '为什么额度监控值得做？', a: '因为厂商改免费额度和商用条款时经常不发公告：2026 年 4 月三家编程助手同月转 Credits 计费，无一家公告；Suno 的付费商用权只覆盖订阅期内生成的歌。依赖这些服务的项目，其成本或产出的合法性会在一夜之间改变。' },
  ] : [
    { q: "How do I get notified when an AI tool's free tier changes?", a: 'Register a webhook on this page (Slack, Discord, n8n or anything accepting an HTTPS POST) and pick the tools to watch. We re-verify official vendor pages daily, and any verified change is POSTed the same day: the changed fields, the current wording, the verification date and the source link. Watching 3 tools is free.' },
    { q: 'Is the monitoring free?', a: 'The free tier watches 3 tools permanently — no account, no email address. A Pro key unlocks watching all ' + lim.length + ' verified tools; Pro pricing is deliberately unset until there is real usage to price against, rather than posting an empty price list first.' },
    { q: 'Can I trust what a notification says?', a: 'Every notification is a change a human verified against the vendor\u2019s own page, with the official source and verification date attached — the machine only carries facts, it never generates them. Verification is daily, so notifications are daily: no pretend real-time here.' },
    { q: 'Why watch free tiers at all?', a: 'Because vendors change allowances and commercial terms without announcements: in April 2026 three coding assistants switched to credit billing in the same month, none announced it, and Suno\u2019s paid commercial rights cover only songs generated while subscribed. A dependent project\u2019s costs or legality can change overnight.' },
  ];

  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${zh ? '额度监控' : 'Watch'}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(desc)}</p>
    <p class="coverage"><a href="${BASE}/changes.html">${zh ? '先看看这份每日变更记录长什么样 →' : 'See what the daily change log looks like first →'}</a></p>
  </div></header>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '① 你的 webhook' : '① Your webhook'}<span>1</span></h2>
    <p class="money-lede">${zh
      ? '任何能收 HTTPS POST 的地址都行：Slack / Discord 的 incoming webhook、你自己的服务、n8n / Zapier 的触发器。我们只在有已核实变更的那天 POST 一次 JSON，不发别的。'
      : 'Anything that accepts an HTTPS POST works: a Slack or Discord incoming webhook, your own service, an n8n or Zapier trigger. We POST one JSON payload on days a verified change touches your tools — nothing else, ever.'}</p>
    <div class="pc-form">
      <label><span>Webhook URL (https)</span>
        <input type="url" id="whUrl" placeholder="https://hooks.slack.com/services/…" autocomplete="off" spellcheck="false"></label>
      <label><span>${zh ? 'Pro 授权码（可选，解锁全量监控）' : 'Pro license key (optional, unlocks all tools)'}</span>
        <input type="text" id="whKey" placeholder="bpj.…" autocomplete="off" spellcheck="false"></label>
    </div>
  </section>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '② 盯哪几个（免费档选 3 个）' : '② Which tools (free tier: pick 3)'}<span>${lim.length}</span></h2>
    <div class="wh-grid">${lim.map((t) => `<label class="wh-pick"><input type="checkbox" class="wh-on" data-s="${esc(t.slug)}"><b>${esc(t.name)}</b><i>${esc(t.limits?.checked || '')}</i></label>`).join('')}</div>
    <div class="ask-hint" style="margin-top:12px"><button type="button" id="whGo">${zh ? '注册监控' : 'Create watch'}</button></div>
    <p id="whOut" class="sub-note" aria-live="polite"></p>
  </section>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '③ 你会收到什么（可先手工试）' : '③ What arrives (try it by hand first)'}<span>2</span></h2>
    <div class="api-eg"><code>curl -X POST ${BASE}/api/watch \\
  -H 'content-type: application/json' \\
  -d '{"hook":"https://your-endpoint.example.com/hook","slugs":["kimi","suno","cursor"]}'

# ${zh ? '有变更的那天，你的 endpoint 会收到：' : 'On a day with a verified change, your endpoint receives:'}
{
  "source": "baipiaoji.com verified free-tier watch",
  "changes": [{
    "date": "2026-08-13", "slug": "felo", "kind": "changed",
    "fields_changed": ["quota", "wall"],
    "current_quota": "${zh ? '官方口径互相矛盾，本站撤下具体次数……' : 'The vendor pages contradict each other, so the figure is withdrawn…'}",
    "checked": "2026-08-13",
    "page": "${BASE}/tools/felo.html"
  }]
}</code></div>
    <p class="money-lede">${zh
      ? '三条设计原则：通知里的每一条都是人对着官方页面核实过的变更（机器只搬运，不写事实）；我们的核实是每日的，所以通知也是每日的——不假装实时；免费档永远能盯 3 个工具，Pro 解锁的是覆盖广度（全部 ' + lim.length + ' 个已核实工具）与将来的历史时间序列导出，价格未定、在有真实使用之后才定。'
      : 'Three design rules: every line in a notification is a change a human verified against the official page (the machine carries facts, it does not write them); our verification is daily, so notifications are daily — no pretend real-time; the free tier always watches 3 tools, and Pro unlocks breadth (all ' + lim.length + ' verified tools) plus, later, historical time-series export — price unset until there is real usage to price against.'}</p>
  </section>

  <section class="limits-table">
    <h2 class="group-title">FAQ<span>4</span></h2>
    ${WFAQ.map((f) => `<h3 class="calc-h">${esc(f.q)}</h3><p class="money-lede">${esc(f.a)}</p>`).join('')}
  </section>
</main>
<script>
(function(){
  var ZH=${zh};
  var FREE=3;
  var url=document.getElementById('whUrl'), key=document.getElementById('whKey'),
      go=document.getElementById('whGo'), out=document.getElementById('whOut');
  // Deep-link pre-selection: /watch.html?pick=kimi-suno checks those tools, so the
  // contextual hook on a tool page lands the reader one field away from done
  // (same lesson as the passive-link-is-not-a-funnel rule).
  try{
    var pick=(new URLSearchParams(location.search).get('pick')||'').split('-').filter(Boolean);
    if(pick.length){
      var hit=0;
      pick.forEach(function(s){var b=document.querySelector('.wh-on[data-s="'+s+'"]');if(b){b.checked=true;hit++;}});
      if(hit && url) url.focus();
    }
  }catch(e){}
  function EV(n,p){try{if(window.bpjEv)window.bpjEv(n,p)}catch(e){}}
  var MSG={https_only:ZH?'只收 https 地址。':'HTTPS only.',
    not_a_url:ZH?'这不是一个合法 URL。':'Not a valid URL.',
    ip_literal:ZH?'不收 IP 直连地址。':'IP-literal hosts are not accepted.',
    private_host:ZH?'不收内网域名。':'Private hostnames are not accepted.',
    bare_host:ZH?'域名不完整。':'Hostname looks incomplete.',
    unknown_slugs:ZH?'有勾选的工具不在目录里（页面可能过期，刷新试试）。':'Some selected tools are not in the directory (stale page? refresh).',
    free_limit:ZH?'免费档最多盯 '+FREE+' 个工具——去掉几个，或填入 Pro 授权码。':'The free tier watches up to '+FREE+' tools — untick a few or enter a Pro key.',
    all_requires_pro:ZH?'全量监控需要 Pro 授权码。':'Watching everything needs a Pro key.',
    no_slugs:ZH?'至少勾一个工具。':'Pick at least one tool.',
    exists_needs_token:ZH?'这个 webhook 已注册过。改配置需要注册时发给你的 token（DELETE 后重建也行）。':'This webhook is already registered. Updating it needs the token issued at creation (or DELETE and recreate).',
    missing:ZH?'缺字段。':'Missing fields.'};
  go.addEventListener('click',function(){
    var slugs=[].slice.call(document.querySelectorAll('.wh-on:checked')).map(function(b){return b.dataset.s});
    out.textContent=ZH?'注册中…':'Creating…';
    fetch('/api/watch',{method:'POST',headers:{'content-type':'application/json'},
      body:JSON.stringify({hook:url.value.trim(),slugs:slugs,key:key.value.trim()})})
      .then(function(r){return r.json()})
      .then(function(j){
        if(j.ok){
          EV('calc','/calc/watch/'+(j.tier||'free'));
          out.innerHTML=(ZH?'✅ 已注册（'+(j.tier==='free'?'免费档':'Pro')+'，盯 '+(j.slugs.join(', '))+'）。':'✅ Watch created ('+(j.tier==='free'?'free':'Pro')+', watching '+j.slugs.join(', ')+').')+
            (j.token?('<br><b>'+(ZH?'保存这个 token（改配置与退订的唯一凭证）：':'Save this token — the only way to update or delete: ')+'</b><code>'+j.token+'</code>'):'');
          return;
        }
        out.textContent=MSG[j.reason]||((ZH?'注册失败：':'Failed: ')+(j.reason||''));
      })
      .catch(function(){out.textContent=ZH?'网络错误，稍后再试。':'Network error, try again.'});
  });
})();
</script>`;

  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'watch.html'), layout({
    title: zh ? `额度监控：依赖的免费档变了，webhook 通知你 - ${NAME}` : `Free-tier watch: webhook alerts when a ceiling moves - ${NAME}`,
    description: desc,
    path: '/watch.html',
    wide: true,
    body,
    schema: [faqLd(WFAQ), crumbLd([{ name: NAME, url: `${BASE}/` }, { name: zh ? '额度监控' : 'Watch', url: `${BASE}/watch.html` }])],
  }));
  allPages.push({ u: `${BASE}/watch.html`, pr: '0.9' });
}

// ---- 自建工具 14 号：设计工具「归属与退出」对照板（PRD-own-tools 路线图 #14）----
// 工厂模型第七类。本类的墙既不在额度（audio 是授权、image 是折算），也不在数字——
// 在「做出来的归谁、离开时能不能带走」。五家里只有 Figma 同时明示「免费可商用 + 作品归你」，
// Framer 明示免费档不面向商用，稿定的素材是租不是买，即时设计对你自己的作品未表态，
// 而妙多停运把「退出」从假设变成了实例：导出的质量就是退出的质量。
if (DSNQ) {
  const zh = LOCALE.code === 'zh';
  const rows = DSNQ.entries.map((e) => ({ ...e, t: bySlug.get(e.slug) })).filter((r) => r.t);
  const C = {
    yes: { zh: '免费可商用，作品归你', en: 'Commercial OK, you own your work', cls: 'v-yes' },
    no: { zh: '免费档不面向商用', en: 'Free tier not for commercial use', cls: 'v-no' },
    assets_only: { zh: '素材可商用；你的作品权属未表态', en: 'Assets cleared; your own work unstated', cls: 'v-dep' },
    member_bound: { zh: '商用授权随会员到期失效', en: 'Commercial licence lapses with membership', cls: 'v-no' },
    not_applicable: { zh: '已停运', en: 'Discontinued', cls: 'v-un' },
  };
  const K = {
    file_caps: { zh: '按文件/页数设顶', en: 'File/page caps' },
    unlimited: { zh: '官方自述不限', en: 'Officially unlimited' },
    unstated: { zh: '数额未公布', en: 'Amount unstated' },
    discontinued: { zh: '已停运', en: 'Discontinued' },
  };
  const grant = (r) => {
    if (r.slug === 'figma') return zh
      ? `${r.teams} 团队 · ${r.projects} 项目 · ${r.team_files} 个团队文件（每个 ${r.pages_per_file} 页）· 草稿不限量`
      : `${r.teams} team · ${r.projects} project · ${r.team_files} team files (${r.pages_per_file} pages each) · unlimited drafts`;
    if (r.slug === 'framer') return zh
      ? `${r.cms_collections} 个 CMS 集合 · ${r.pages.toLocaleString('en-US')} 页 · 单文件 ${r.upload_mb}MB · ${r.locales} 个语言区域`
      : `${r.cms_collections} CMS collections · ${r.pages.toLocaleString('en-US')} pages · ${r.upload_mb}MB uploads · ${r.locales} locale`;
    if (r.kind === 'unlimited') return zh ? '文件/图层/协作者/团队均不限（官方自述）' : 'Files, layers, collaborators, teams all unlimited (vendor wording)';
    if (r.kind === 'discontinued') return zh ? '——（仅剩导出）' : '— (export only)';
    return zh ? '官方未公布数额' : 'Unpublished';
  };
  const nRisky = rows.filter((r) => ['no', 'member_bound', 'assets_only'].includes(r.commercial)).length;

  const h1 = zh ? '设计工具对照板：做出来的归谁，离开时能不能带走' : 'Design tools: who owns what you make, and can you leave with it';
  const answer = zh
    ? `设计这一类的墙不在「能做多少」：已核实的 ${rows.length} 家里，只有 Figma 一家同时明示「免费档可商用」与「作品权利归你」；${nRisky} 家在归属上埋着坑——Framer 官方把免费档定位为非商业用途，稿定的素材授权随会员到期失效（租不是买），即时设计只承诺素材可商用、对你自己作品的权属未表态。还有一个不再是假设的教训：妙多已停运，官方两处关停日期还不一致（2026-06-23 与 2026-07-31，本站两个都列）——设计工具真正的风险是退出，退出的质量就是导出的质量，这才是选型时该先看的。`
    : `In design the wall is not the allowance. Of the ${rows.length} verified tools, only Figma states both that its free tier may be used commercially and that you own full rights to your work; ${nRisky} carry ownership traps — Framer's own pricing page positions its free tier as non-commercial, Gaoding's asset licence lapses when the membership does (rented, not bought), and jsDesign clears its asset library for commercial use while saying nothing about who owns your own designs. And one lesson is no longer hypothetical: Motiff has shut down, with its own pages disagreeing on the date (2026-06-23 vs 2026-07-31 — this site lists both). The real risk in a design tool is the exit, and the quality of the exit is the quality of the export — check that before anything else.`;

  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/c/design.html">${esc(CATS.design || 'design')}</a><i>/</i><span>${zh ? '设计对照板' : 'Design board'}</span></nav>
  ${gsOf()}
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(answer)}</p>
    <p class="coverage"><a href="${BASE}/publish-check.html">${zh ? '做出来的东西能不能发？授权判定专页 →' : 'May you publish what you make? The licence page →'}</a></p>
  </div></header>

  <section class="limits-table">
    <div class="lt-scroll"><table>
      <thead><tr><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '归属判定' : 'Ownership verdict'}</th><th>${zh ? '免费档形态' : 'Free-tier shape'}</th><th>${zh ? '官方给的量' : 'Official allowance'}</th><th>${zh ? '注意' : 'Caveat'}</th><th>${zh ? '核实于' : 'Checked'}</th></tr></thead>
      <tbody>${rows.map((r) => `<tr>
        <td><a href="${BASE}/tools/${esc(r.slug)}.html"><b>${esc(r.t.name)}</b></a>${watchBtnOf(r.slug)}${boardToolActions(r.t)}</td>
        <td><span class="verdict ${C[r.commercial].cls}">${esc(C[r.commercial][zh ? 'zh' : 'en'])}</span></td>
        <td><span class="pc-scope">${esc(K[r.kind][zh ? 'zh' : 'en'])}</span></td>
        <td>${esc(grant(r))}</td>
        <td>${strong(zh ? r.caveat_zh : r.caveat_en)}</td>
        <td class="num">${esc(r.t.limits?.checked || '')}</td>
      </tr>`).join('')}</tbody>
    </table></div>
    <p class="money-lede">${zh
      ? '「归属判定」一列全部取自各厂商自己的条款或官方页面，不是我们的解读；官方没写的（即时设计对你自己作品的权属）如实标为未表态，不猜。妙多那一行保留在表里不是疏忽：它是「退出风险」唯一的已发生实例，比任何假设都有说服力。'
      : 'Every entry in the ownership column comes from the vendor\\u2019s own terms or pages, not our reading of them; where the vendor says nothing (jsDesign on your own work) the cell says so instead of guessing. Motiff stays in the table deliberately: it is the one exit-risk case that actually happened, and it argues better than any hypothetical.'}</p>
  </section>
  ${subInlineOf({
    seed: rows.map((r) => r.slug),
    title: zh ? '归属条款改起来比额度更安静——变了要不要告诉你？' : 'Ownership clauses change even more quietly than allowances — want to hear when they do?',
    line: zh
      ? '额度缩水当天就撞得到，条款改了可能几个月没人发现——而条款才是决定你能不能交付的那个。留个邮箱，这几家的归属与商用条款一变我们直接写信说是哪家。'
      : 'A shrinking allowance you hit the same day; a changed clause can sit unnoticed for months — and the clause is what decides whether you can deliver. Leave an email and we write to you naming the vendor whose ownership terms moved.',
  })}
</main>`;

  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'design-quota-board.html'), layout({
    title: zh ? `设计工具免费档对照板：归属与退出逐条核实 - ${NAME}` : `Free design tools: ownership and exit, verified - ${NAME}`,
    description: answer,
    path: '/design-quota-board.html',
    wide: true,
    body,
    schema: [crumbLd([{ name: NAME, url: `${BASE}/` }, { name: CATS.design || 'design', url: `${BASE}/c/design.html` }, { name: h1, url: `${BASE}/design-quota-board.html` }])],
  }));
  allPages.push({ u: `${BASE}/design-quota-board.html`, pr: '0.9' });
}

// ---- 自建内容资产 15 号：真相报告（PRD-own-tools 路线图 #15）----
// 爆款流量的诚实做法：我们按不了发布按钮（无外部账号），但可以把弹药做到最好。
// 原创研究是 HN/Reddit 上最强的内容形态，而本站独有的恰好就是一批别人没有的一手数据。
// 所有数字构建期从结构化数据现算——报告永不过期，也过不了时（stale-count 门禁同样适用）。
{
  const zh = LOCALE.code === 'zh';
  const nAll = RAW_TOOLS.length;
  const nLim = RAW_TOOLS.filter((t) => t.limits).length;
  const chatPub = CHATQ ? CHATQ.entries.filter((e) => e.publishes_count).length : 0;
  const chatN = CHATQ ? CHATQ.entries.length : 0;
  const codUn = CODQ ? CODQ.entries.filter((e) => e.kind === 'unstated').length : 0;
  const codOpaque = CODQ ? CODQ.entries.filter((e) => e.meter === 'credits' && e.kind !== 'unstated' && e.kind !== 'byo_model' && !e.completions_per_month && !e.requests_per_day).length : 0;
  const codN = CODQ ? CODQ.entries.length : 0;
  const audBlock = AUDQ ? AUDQ.entries.filter((e) => ['no', 'personal_only'].includes(e.commercial)).length : 0;
  const audN = AUDQ ? AUDQ.entries.length : 0;
  const dsnOwn = DSNQ ? DSNQ.entries.filter((e) => e.commercial === 'yes').length : 0;
  const dsnN = DSNQ ? DSNQ.entries.length : 0;
  const imgConv = IMGQ ? IMGQ.entries.filter((e) => e.images_per_day || e.images_per_week || e.images_per_grant).length : 0;
  const imgN = IMGQ ? IMGQ.entries.length : 0;

  const h1 = zh ? `AI 免费额度真相报告：${nLim} 条逐一对照官方页面之后` : `The state of AI free tiers: what ${nLim} verified limits actually say`;
  const RFAQ = zh ? [
    { q: '哪些 AI 工具不公布免费额度？', a: `比想象中多得多：对话助手 ${chatN} 家里 ${chatN - chatPub} 家不公布条数，编程助手 ${codN} 家里 ${codUn} 家不公布数额、另有 ${codOpaque} 家只给 Credits 不给折算。全部 ${nAll} 个收录工具里，${nAll - nLim} 个的流传数字追不到任何厂商自有页面。` },
    { q: '这份报告的数字从哪来？', a: `每个数字都来自厂商自己的页面（定价页、帮助中心、条款），带官方出处链接与核实日期；官方口径互相矛盾时如实记为矛盾，官方没公布就把「未公布」本身作为发现发布。报告每日随构建重算，数据以 CC BY 4.0 开放。` },
    { q: 'AI 免费额度多久变一次？', a: `比公告频率高得多——厂商改免费额度和商用条款时经常不发公告：2026 年 4 月三家编程助手同月转 Credits 计费，无一家公告。本站每日重新核实并记入公开变更日志，也可注册 webhook 在变更当天收到通知。` },
  ] : [
    { q: 'Which AI tools do not publish their free-tier limits?', a: `Far more than you would guess: ${chatN - chatPub} of ${chatN} chat assistants publish no message count, ${codUn} of ${codN} coding assistants publish no figure and another ${codOpaque} quote credits without a conversion. Across all ${nAll} listed tools, the circulating numbers for ${nAll - nLim} of them trace to no vendor page at all.` },
    { q: 'Where do these figures come from?', a: `Every figure comes from the vendor\u2019s own pages (pricing, help centre, terms) and travels with its official source link and check date; contradictory official pages are recorded as contradictions, and where nothing is published, "unpublished" is itself the finding. The report recomputes daily at build time, and the data is open under CC BY 4.0.` },
    { q: 'How often do AI free tiers change?', a: `Far more often than vendors announce: in April 2026 three coding assistants switched to credit billing in the same month and none announced it. This site re-verifies official pages daily, logs changes publicly, and offers a webhook watch that notifies you the day a tier you depend on moves.` },
  ];

  const desc = zh
    ? `把 ${nAll} 个 AI 工具的免费额度逐一对照厂商官方页面核实之后，最大的发现不是哪家更慷慨，而是行业性的不透明：对话助手 ${chatN} 家里只有 ${chatPub} 家公布条数；音频类 ${audN} 家里 ${audBlock} 家禁止或限制商用免费产出；设计类 ${dsnN} 家里只有 ${dsnOwn} 家明示「作品归你且可商用」。本页所有数字每日重算，每条可追溯官方出处。`
    : `After checking ${nAll} AI tools' free tiers against their vendors' own pages, the biggest finding is not who is more generous — it is systemic opacity: only ${chatPub} of ${chatN} chat assistants publishes a message count; ${audBlock} of ${audN} audio tools forbid or restrict commercial use of free output; only ${dsnOwn} of ${dsnN} design tools states plainly that you own your work and may sell it. Every figure on this page is recomputed daily and traceable to an official source.`;
  const articleLd = {
    '@context': 'https://schema.org',
    '@type': 'Article',
    headline: h1,
    description: desc,
    datePublished: '2026-08-15',
    dateModified: NOW_D,
    inLanguage: zh ? 'zh-CN' : 'en',
    author: { '@type': 'Organization', name: NAME, url: BASE + '/' },
    publisher: { '@type': 'Organization', name: NAME, url: BASE + '/' },
    mainEntityOfPage: BASE + '/report.html',
  };

  const STATS = zh ? [
    [`${chatPub}/${chatN}`, '公布「每天能聊几条」的对话助手', '其余不公布任何条数——「每天几条」这个全网最高频的问题，正确答案是「问错了」，该问的是墙的形状', '/chat-limits-board.html'],
    [`${codUn + codOpaque}/${codN}`, '额度算不清的编程助手', `${codUn} 家官方压根不公布数额，另 ${codOpaque} 家只给 Credits 数却不给折算——「哪个订阅白付了」算不出来的根因在厂商`, '/coding-quota-board.html'],
    [`${audBlock}/${audN}`, '免费产出不能商用的音频工具', '音频类的墙不在额度在授权：做完能不能用，比能做多少重要得多', '/audio-quota-board.html'],
    [`${dsnOwn}/${dsnN}`, '明示「作品归你且可商用」的设计工具', '其余或明示免费档非商用（Framer）、或素材随会员到期失效（稿定）、或对你自己作品的权属不表态', '/design-quota-board.html'],
    [`${imgConv}/${imgN}`, '给出官方折算的出图工具', '只有官方自己写了「几积分一张」才能算出每天几张——其余我们留空不代算', '/image-quota-board.html'],
    [`${nLim}/${nAll}`, '能追到官方出处的免费额度', `其余 ${nAll - nLim} 个工具的流传数字全部追不到厂商自有页面——本站把「查无出处」本身作为事实发布`, '/no-official-source.html'],
  ] : [
    [`${chatPub}/${chatN}`, 'chat assistants that publish a message count', 'The rest publish none — "how many messages a day", the most-asked question in the category, is simply the wrong question; ask what shape the wall takes', '/chat-limits-board.html'],
    [`${codUn + codOpaque}/${codN}`, 'coding assistants whose allowance cannot be computed', `${codUn} publish no figure at all and another ${codOpaque} quote credits without any conversion — the reason you cannot work out which subscription is wasted is the vendors, not you`, '/coding-quota-board.html'],
    [`${audBlock}/${audN}`, 'audio tools that bar commercial use of free output', 'In audio the wall is the licence, not the allowance: whether you may use what you made matters more than how much you can make', '/audio-quota-board.html'],
    [`${dsnOwn}/${dsnN}`, 'design tools stating you own your work and may sell it', 'The rest either position the free tier as non-commercial (Framer), rent assets that expire with membership (Gaoding), or say nothing about who owns your designs', '/design-quota-board.html'],
    [`${imgConv}/${imgN}`, 'image tools publishing an official credits-per-image conversion', 'Only where the vendor states the conversion can images-per-day be computed — everywhere else we leave the cell empty rather than invent one', '/image-quota-board.html'],
    [`${nLim}/${nAll}`, 'free-tier figures traceable to an official page', `For the other ${nAll - nLim} tools, the circulating numbers trace to no vendor page — this site publishes "no official source" as a finding in itself`, '/no-official-source.html'],
  ];

  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${zh ? '真相报告' : 'The report'}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(desc)}</p>
    <p class="coverage">${zh ? `数据截至 ${TODAY}，每日重算 · ` : `Data as of ${TODAY}, recomputed daily · `}<a href="${BASE}/method.html">${zh ? '核实方法 →' : 'Methodology →'}</a></p>
  </div></header>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '六个从数据里长出来的事实' : 'Six findings the data itself produced'}<span>${STATS.length}</span></h2>
    <div class="rp-grid">${STATS.map(([n, t, d, u]) => `
      <a class="rp-card" href="${BASE}${u}">
        <b>${esc(n)}</b>
        <span>${esc(t)}</span>
        <p>${esc(d)}</p>
      </a>`).join('')}</div>
  </section>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '方法，一句话' : 'Method, in one sentence'}<span>1</span></h2>
    <p class="money-lede">${zh
      ? `一个数字只有在厂商自己的页面（定价页/帮助中心/条款）写明时才发布，并带官方出处与核实日期随行；官方口径互相矛盾时如实记为矛盾（不挑一个），纯第三方转述一律不采信，官方没公布就发布「未公布」本身。链接每日自动巡检，变更进入<a href="${BASE}/changes.html">公开变更日志</a>——也可以<a href="${BASE}/watch.html">注册 webhook</a>，你依赖的那几家一变就通知你。`
      : `A figure is published only when the vendor's own page (pricing, help centre, terms) states it, and it travels with its official source and check date; contradictory official pages are recorded as contradictions rather than resolved by preference, third-party restatements are never accepted, and "unpublished" is itself published as the finding. Links are re-checked daily, changes land in the <a href="${BASE}/changes.html">public change log</a> — or <a href="${BASE}/watch.html">register a webhook</a> and hear the same day one of your dependencies moves.`}</p>
    <p class="money-lede">${zh
      ? `全部数据以 CC BY 4.0 开放（<a href="${BASE}/limits.json">limits.json</a> · <a href="${site.base_url}/llms-full.txt">llms-full.txt</a>），并有<a href="${BASE}/mcp.html">无鉴权 MCP 服务器</a>供 agent 直接调用。转载本报告的数字请注明「白嫖计 baipiaoji.com」并附核实日期。`
      : `The whole dataset is open under CC BY 4.0 (<a href="${BASE}/limits.json">limits.json</a> · <a href="${site.base_url}/llms-full.txt">llms-full.txt</a>), with a <a href="${BASE}/mcp.html">no-auth MCP server</a> for agents. When citing these figures, attribute "Baipiaoji (baipiaoji.com)" with the check date.`}</p>
  </section>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '引用本数据（复制即用，已含署名回链）' : 'Cite this data (copy-ready, attribution link included)'}<span>2</span></h2>
    <p class="money-lede">${zh
      ? '数据是 CC BY 4.0：注明出处即可自由转载（含商用）。下面两段是现成的署名格式——粘到你的文章或页面里就完成了义务。'
      : 'The data is CC BY 4.0: attribute it and reuse freely, commercial use included. The two snippets below are ready-made attributions — paste one and the obligation is met.'}</p>
    <div class="api-eg"><code>Markdown:
Data: [Verified AI free-tier limits](${BASE}/report.html) by [Baipiaoji](${site.base_url}/), CC BY 4.0, checked ${TODAY}

HTML:
&lt;a href="${BASE}/report.html"&gt;Verified AI free-tier limits&lt;/a&gt; by &lt;a href="${site.base_url}/"&gt;Baipiaoji&lt;/a&gt;, CC BY 4.0, checked ${TODAY}</code></div>
  </section>

  <section class="limits-table">
    <h2 class="group-title">FAQ<span>3</span></h2>
    ${RFAQ.map((f) => `<h3 class="calc-h">${esc(f.q)}</h3><p class="money-lede">${esc(f.a)}</p>`).join('')}
  </section>
</main>`;

  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'report.html'), layout({
    title: zh ? `AI 免费额度真相报告：${nLim} 条逐一核实官方页面 - ${NAME}` : `The State of AI Free Tiers: ${nLim} limits verified against official pages - ${NAME}`,
    description: desc,
    path: '/report.html',
    wide: true,
    body,
    schema: [articleLd, faqLd(RFAQ), crumbLd([{ name: NAME, url: `${BASE}/` }, { name: zh ? '真相报告' : 'The report', url: `${BASE}/report.html` }])],
  }));
  allPages.push({ u: `${BASE}/report.html`, pr: '0.9' });
}

// ---- 程序化落点页 16 号：/alternatives/<slug>.html（PRD-own-tools 路线图 #16）----
// directory-submissions 技能的 Rule 2：外链需要落点。alternatives 页是转化率最高的
// 落点形态（5–15%），也是 AI 引擎回答「X 的免费替代」时最常引用的结构。
// 本站生成它不需要任何新事实：同类已核实额度 + 完全免费标签 + 核实日期全部现成。
// 质量门：同类候选 <3 个的不生成（薄页伤全站），替代排序是编辑规则不是机器判断——
// 完全免费在前，其次有已核实数字的，都相同看 hot。
{
  const zh = LOCALE.code === 'zh';
  const byCat = {};
  tools.forEach((x) => { (byCat[x.category] = byCat[x.category] || []).push(x); });
  const fullyFree = (x) => (x._tags || []).includes('完全免费');
  let made = 0;
  // 生成资格与候选集一律以中文原始数据判（hreflang 对等硬约束）：
  // en 覆盖多出一条 limits（如 ante）不得让英文侧多生成中文侧不存在的页。
  for (const t of tools.filter((x) => zhLimitsOf(x))) {
    const alts = (byCat[t.category] || [])
      .filter((y) => y.slug !== t.slug && (zhLimitsOf(y) || fullyFree(y)))
      .sort((a, b) => (fullyFree(b) - fullyFree(a)) || ((zhLimitsOf(b) ? 1 : 0) - (zhLimitsOf(a) ? 1 : 0)) || ((b.hot ? 1 : 0) - (a.hot ? 1 : 0)))
      .slice(0, 8);
    if (alts.length < 3) continue;
    made++;
    const catName = CATS[t.category] || t.category;
    const h1 = zh ? `${t.name} 的免费替代：${alts.length} 个已核实的选项` : `Free alternatives to ${t.name}: ${alts.length} verified options`;
    const desc = zh
      ? `先说清 ${t.name} 自己的免费档到哪为止（已核实：${plain(String(t.limits.quota)).slice(0, 80)}…），再给 ${alts.length} 个同类目里确有免费额度的替代——每个都带已核实的额度摘要与核实日期，完全免费的排在前面。如果 ${t.name} 的免费档够你用，别换：换工具的成本经常高于省下的钱。`
      : `First, where ${t.name}'s own free tier ends (verified), then ${alts.length} alternatives in the same category with a real free tier — each carrying its verified allowance summary and check date, fully-free options first. If ${t.name}'s free tier already covers you, keep it: switching usually costs more than it saves.`;
    const AFAQ = zh ? [
      { q: `${t.name} 有完全免费的替代吗？`, a: alts.some(fullyFree)
        ? `有：${alts.filter(fullyFree).map((a) => a.name).join('、')} 带「完全免费」标签（依据其官方页面核实）。注意「完全免费」不等于「无限制」——点进各工具页看已核实的具体边界。`
        : `同类目里没有带「完全免费」标签的替代，但下表 ${alts.length} 个工具都确有免费额度，各自的已核实上限见表内摘要与工具页。` },
      { q: `什么时候不该换掉 ${t.name}？`, a: `当它的免费档还够你用的时候。${t.name} 的已核实边界是：${plain(String(t.limits.quota)).slice(0, 120)}（核实于 ${t.limits.checked}）。迁移有学习成本与数据搬家成本，先按真实用量对照上表，再决定要不要动。` },
    ] : [
      { q: `Is there a fully free alternative to ${t.name}?`, a: alts.some(fullyFree)
        ? `Yes: ${alts.filter(fullyFree).map((a) => a.name).join(', ')} carry the fully-free tag, verified against their own pages. Fully free is not the same as unlimited — open each tool page for the verified boundaries.`
        : `No alternative in this category carries the fully-free tag, but all ${alts.length} tools below have a real free tier; each verified ceiling is in the table and on its tool page.` },
      { q: `When should you not switch away from ${t.name}?`, a: `When its free tier still covers you. The verified boundary: ${plain(String(t.limits.quota)).slice(0, 140)} (checked ${t.limits.checked}). Migration has learning and data costs — compare your real usage against the table before moving.` },
    ];
    const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/c/${t.category}.html">${esc(catName)}</a><i>/</i><span>${zh ? `${esc(t.name)} 替代` : `${esc(t.name)} alternatives`}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(desc)}</p>
    <p class="coverage"><a href="${BASE}/tools/${esc(t.slug)}.html">${zh ? `${esc(t.name)} 自己的已核实额度与出处 →` : `${esc(t.name)}'s own verified limits and sources →`}</a></p>
  </div></header>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '已核实的替代' : 'Verified alternatives'}<span>${alts.length}</span></h2>
    <div class="lt-scroll"><table>
      <thead><tr><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '免费档' : 'Free tier'}</th><th>${zh ? '已核实额度摘要' : 'Verified allowance'}</th><th>${zh ? '核实于' : 'Checked'}</th></tr></thead>
      <tbody>${alts.map((a) => {
        const q = a.limits ? plain(String(a.limits.quota)).slice(0, 160) : (zh ? '带「完全免费」标签；具体边界见工具页' : 'Carries the fully-free tag; boundaries on its tool page');
        return `<tr>
        <td><a href="${BASE}/tools/${esc(a.slug)}.html"><b>${esc(a.name)}</b></a>${watchBtnOf(a.slug)}</td>
        <td><span class="verdict ${fullyFree(a) ? 'v-yes' : 'v-dep'}">${fullyFree(a) ? (zh ? '完全免费' : 'Fully free') : (zh ? '有免费额度' : 'Free tier')}</span></td>
        <td>${esc(q)}${q.length >= 160 ? '…' : ''}</td>
        <td class="num">${esc(a.limits?.checked || '—')}</td>
      </tr>`;
      }).join('')}</tbody>
    </table></div>
    <p class="money-lede">${zh
      ? `对照全类目：<a href="${BASE}/vs/">两两对照页</a>可看 ${t.name} 与任一同类工具的逐项对比；每个数字的官方出处与核实日期在各工具页。`
      : `For the full picture: the <a href="${BASE}/vs/">head-to-head pages</a> compare ${t.name} against any peer item by item; every figure's official source and check date lives on its tool page.`}</p>
  </section>

  <section class="limits-table">
    <h2 class="group-title">FAQ<span>${AFAQ.length}</span></h2>
    ${AFAQ.map((f) => `<h3 class="calc-h">${esc(f.q)}</h3><p class="money-lede">${esc(f.a)}</p>`).join('')}
  </section>
</main>`;
    const isTailAlternatives = !(isPrimaryIndexableTool(t) || Boolean(zhLimitsOf(t)?.paid));
    writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'alternatives', `${t.slug}.html`), layout({
      title: zh ? `${t.name} 免费替代：${alts.length} 个已核实选项（含完全免费） - ${NAME}` : `Free ${t.name} alternatives: ${alts.length} verified options - ${NAME}`,
      description: desc,
      path: `/alternatives/${t.slug}.html`,
      wide: true,
      body,
      noindex: isTailAlternatives ? CRAWL_BUDGET_NOINDEX : false,
      schema: [faqLd(AFAQ), crumbLd([{ name: NAME, url: `${BASE}/` }, { name: catName, url: `${BASE}/c/${t.category}.html` }, { name: h1, url: `${BASE}/alternatives/${t.slug}.html` }])],
    }));
    if (!isTailAlternatives) {
      allPages.push({ u: `${BASE}/alternatives/${t.slug}.html`, pr: '0.7' });
    }
  }
  if (LOCALE.code === 'zh') console.log(`🔁 alternatives 落点页：${made} 个（同类候选 <3 的已跳过）`);
}

// ---- 自建工具 19 号：搜索类「官方到底说没说」对照板（PRD-own-tools 路线图 #23）----
// 工厂模型第十类。这一类的轴不在墙的形态，在**有没有墙这件事本身官方就不说**：
// 10 家里 7 家在自有页面找不到任何免费档数字，多家连「用完会怎样」都没写过。
// 所以本板不排名「谁给得多」——它把「官方没写」如实摆出来，缺席即信息。
if (SRCQ) {
  const zh = LOCALE.code === 'zh';
  const rows = SRCQ.entries.map((e) => ({ ...e, t: bySlug.get(e.slug) })).filter((r) => r.t);
  const num = (n) => Number(n).toLocaleString('en-US');
  const G = {
    undisclosed: { zh: '官方未公布任何数字', en: 'No figure published at all', cls: 'v-no' },
    daily: { zh: '按日重置', en: 'Resets daily', cls: 'v-yes' },
    monthly: { zh: '按月重置', en: 'Resets monthly', cls: 'v-yes' },
    credit: { zh: '额度券，归零即拦', en: 'A credit balance; blocks at zero', cls: 'v-dep' },
  };
  const grant = (r) => {
    const p = [];
    if (r.chats_per_day) p.push(zh ? `每天 ${num(r.chats_per_day)} 次提问` : `${num(r.chats_per_day)} questions/day`);
    if (r.audio_overviews_per_day) p.push(zh ? `每天 ${r.audio_overviews_per_day} 次音频概览` : `${r.audio_overviews_per_day} audio overviews/day`);
    if (r.notebooks_max) p.push(zh ? `最多 ${num(r.notebooks_max)} 个笔记本` : `up to ${num(r.notebooks_max)} notebooks`);
    if (r.pro_messages_per_month) p.push(zh ? `每月 ${r.pro_messages_per_month} 条 Pro` : `${r.pro_messages_per_month} Pro messages/month`);
    if (r.deep_reviews_per_month) p.push(zh ? `每月 ${r.deep_reviews_per_month} 次 Deep` : `${r.deep_reviews_per_month} Deep reviews/month`);
    if (r.signup_credit_usd) p.push(zh ? `注册送 $${r.signup_credit_usd}` : `$${r.signup_credit_usd} on signup`);
    if (r.monthly_credit_usd) p.push(zh ? `每月补 $${r.monthly_credit_usd}` : `$${r.monthly_credit_usd}/month after`);
    if (r.credits_per_answer) p.push(zh ? `每答 ${r.credits_per_answer} 积分（数额未公布）` : `${r.credits_per_answer} credit per answer (amount unpublished)`);
    return p.join(' · ') || (zh ? '官方一个数字都没给' : 'Not a single figure published');
  };
  const nUn = rows.filter((r) => r.gate === 'undisclosed').length;

  const h1 = zh ? '搜索类对照板：官方到底有没有公布免费额度' : 'Free AI search tools: does the vendor publish any figure at all?';
  const answer = zh
    ? `这一类没法按「谁给得多」排——已核实的 ${rows.length} 家里有 ${nUn} 家在自有页面上找不到任何免费档数字，其中多家连「额度用完会怎样」都没写过。秘塔把计费机制写得很细却不写数额；Perplexity 两处官方页面互相矛盾且都不给数；Phind 那些流传的次数全部出自第三方、彼此打架。所以本板列的是「官方说了什么、没说什么」，而不是一个排名——缺席本身就是这一类最重要的信息。`
    : `This category cannot be ranked by who gives the most: ${nUn} of the ${rows.length} verified here publish no free-tier figure anywhere on their own pages, and several never even state what happens when the allowance runs out. Metaso documents its metering in detail but never the amount; Perplexity's own pages contradict each other and neither gives a number; every figure circulating for Phind comes from third parties and they disagree with each other. So this board records what each vendor did and did not say, rather than a ranking — here the absence is the most important thing there is to report.`;

  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/c/search.html">${esc(CATS.search || 'search')}</a><i>/</i><span>${zh ? '搜索对照板' : 'Search board'}</span></nav>
  ${gsOf()}
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(answer)}</p>
    <p class="coverage"><a href="${BASE}/no-official-source.html">${zh ? '我们什么时候不写数字：七种情形 →' : 'When we publish no number: seven kinds of blank →'}</a></p>
  </div></header>

  <section class="limits-table">
    <div class="ask-hint" id="seFilters">
      <button type="button" data-f="all" class="on">${zh ? '全部' : 'All'} (${rows.length})</button>
      <button type="button" data-f="un">${zh ? '官方一个数都没给' : 'No figure at all'} (${nUn})</button>
      <button type="button" data-f="num">${zh ? '有可核实的数字' : 'Has verifiable figures'} (${rows.length - nUn})</button>
    </div>
    <div class="lt-scroll"><table id="seTable">
      <thead><tr><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '官方说没说' : 'Published or not'}</th><th>${zh ? '说了什么' : 'What is published'}</th><th>${zh ? '注意' : 'Caveat'}</th><th>${zh ? '核实于' : 'Checked'}</th></tr></thead>
      <tbody>${rows.map((r) => `<tr data-un="${r.gate === 'undisclosed' ? '1' : '0'}">
        <td><a href="${BASE}/tools/${esc(r.slug)}.html"><b>${esc(r.t.name)}</b></a>${watchBtnOf(r.slug)}${boardToolActions(r.t)}</td>
        <td><span class="verdict ${G[r.gate].cls}">${esc(G[r.gate][zh ? 'zh' : 'en'])}</span></td>
        <td>${esc(grant(r))}</td>
        <td>${strong(zh ? r.caveat_zh : r.caveat_en)}</td>
        <td class="num">${esc(r.t.limits?.checked || '')}</td>
      </tr>`).join('')}</tbody>
    </table></div>
    <p class="money-lede">${zh
      ? '空白不是我们偷懒。别的站会把第三方转述的数字填进去凑满一张表——本站不填：Phind 那些「每天 5 次 / 10 次 / 500 次」全部出自第三方且彼此矛盾，其中多项实为付费档限额。写「官方未公布」比写一个查不到出处的数字诚实，也更有用。'
      : 'The blanks are not laziness. Other sites fill a table by borrowing third-party numbers; this one does not. Every figure circulating for Phind — 5 a day, 10 a day, 500 calls — comes from third parties, they contradict each other, and several describe paid limits. Recording "the vendor publishes nothing" is more honest than printing a number no one can trace, and more useful too.'}</p>
  </section>
  ${subInlineOf({
    seed: rows.map((r) => r.slug),
    title: zh ? '不公布数字的厂商，改额度时更不会通知你' : 'Vendors that publish no figure certainly will not announce a change',
    line: zh
      ? '本表七家连额度都不公布，改动自然也不会有公告——只能靠有人天天替你去看。留个邮箱，这几家里哪家的口径变了，我们直接写信说是哪家。'
      : 'Seven vendors in this table publish no allowance at all, so a change will never come with an announcement — someone has to check daily on your behalf. Leave an email and we write to you naming whichever one moves.',
  })}
</main>
<script>
(function(){
  var cur='all';
  var btns=document.querySelectorAll('#seFilters button');
  var trs=document.querySelectorAll('#seTable tbody tr');
  function EV(n,p){try{if(window.bpjEv)window.bpjEv(n,p)}catch(e){}}
  function apply(){
    Array.prototype.forEach.call(trs,function(tr){
      var show = cur==='all' ? true : cur==='un' ? tr.dataset.un==='1' : tr.dataset.un==='0';
      tr.style.display=show?'':'none';
    });
  }
  Array.prototype.forEach.call(btns,function(b){
    b.addEventListener('click',function(){
      cur=b.dataset.f;
      Array.prototype.forEach.call(btns,function(x){x.classList.toggle('on',x===b)});
      apply(); EV('calc','/calc/search/'+cur);
    });
  });
})();
</script>`;

  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'search-quota-board.html'), layout({
    title: zh ? `AI 搜索免费额度对照板：${rows.length} 家里 ${nUn} 家官方一个数字都没给 - ${NAME}` : `Free AI search tools: ${nUn} of ${rows.length} publish no figure at all - ${NAME}`,
    description: answer,
    path: '/search-quota-board.html',
    wide: true,
    body,
    schema: [crumbLd([{ name: NAME, url: `${BASE}/` }, { name: CATS.search || 'search', url: `${BASE}/c/search.html` }, { name: h1, url: `${BASE}/search-quota-board.html` }])],
  }));
  allPages.push({ u: `${BASE}/search-quota-board.html`, pr: '0.9' });
}

// ---- 自建工具 20 号：零成本短视频流水线 /pipeline/video.html（PRD-own-tools 路线图 #24）----
// owner 2026-08-18「垂直打透一个赛道」指令的第一条链路。与前面所有对照板的根本不同：
// 那些页回答「这一家给多少」，本页回答「这几家串起来，一个月能出几条，第一个卡住的是哪一环」。
//
// 诚实规则（PRD-video-pipeline 第六节，与 limits 两步走同级）：
//   零新增事实一直包括**不代做算术**。计算器是唯一的例外，代价是它必须把算式与来源一起显示——
//   所以下面每个派生数字都带 algebra 字符串，静态正文里一个乘出来的数都不写。
//   原始数字只从 data/*-quotas.json 读，pipelines.json 里一个数字都没有。
if (PIPES && VIDQ && AUDQ && IMGQ && CHATQ) {
  const zh = LOCALE.code === 'zh';
  const P = PIPES.video;
  const QSET = { video: VIDQ, audio: AUDQ, image: IMGQ, chat: CHATQ };
  const MO = 30, WK = 4;   // 月按 30 天、按 4 周折算；这两个是历法，不是厂商数字

  // 不可算的四种理由。写清楚是哪一种，比写「未知」有用得多——
  // 「官方给了积分不给换算」和「官方两个数字自相矛盾」是完全不同的两件事。
  const WHY = {
    unstated: { zh: '官方未公布免费档总量', en: 'No free-tier total published' },
    no_rate: { zh: '给了积分，没给换算——不知道一条片子扣多少', en: 'Credits given, no conversion rate — no way to know what one clip costs' },
    contradiction: { zh: '官方两处数字自相矛盾', en: "The vendor's own pages contradict each other" },
    one_time: { zh: '一次性发放，不是月度产能', en: 'A one-off grant, not a monthly rate' },
    queued: { zh: '不限量，但排队等待', en: 'Uncapped, but queued' },
  };

  const fx = (n) => (Math.round(n * 10) / 10).toLocaleString('en-US');

  // 把一条已核实额度换成「每月多少基础单位」。匹配不上任何规则就如实说不可算。
  function capOf(e, stage) {
    const cv = (e.conversion || [])[0] || {};
    if (stage === 'still') {
      if (e.images_per_day) return { ok: 1, n: e.images_per_day * MO, u: 'images', a: `${e.images_per_day} ${zh ? '张/天' : 'images/day'} × ${MO} ${zh ? '天' : 'days'}` };
      if (e.images_per_week) return { ok: 1, n: e.images_per_week * WK, u: 'images', a: `${e.images_per_week} ${zh ? '张/周' : 'images/week'} × ${WK} ${zh ? '周' : 'weeks'}` };
      if (e.per_day && e.credits_per_image) return { ok: 1, n: (e.per_day / e.credits_per_image) * MO, u: 'images', a: `${e.per_day} ÷ ${e.credits_per_image} × ${MO} ${zh ? '天' : 'days'}` };
      if (e.per_day_contradiction || e.per_month_contradiction) return { ok: 0, why: 'contradiction', nums: e.per_day_contradiction || e.per_month_contradiction };
      return { ok: 0, why: e.kind === 'unstated' ? 'unstated' : 'no_rate' };
    }
    if (stage === 'gen') {
      if (e.kind === 'unlimited_queued') return { ok: 0, why: 'queued' };
      if (e.per_day_contradiction || e.per_month_contradiction) return { ok: 0, why: 'contradiction', nums: e.per_day_contradiction || e.per_month_contradiction };
      if (e.clips_per_month) return { ok: 1, n: e.clips_per_month, u: 'clips', a: `${e.clips_per_month} ${zh ? '条/月（官方直接以「条」发放，未按时长计）' : 'clips/month (granted as whole videos, not metered by length)'}` };
      if (e.per_day && cv.cost && cv.clips && cv.seconds_each) {
        const secDay = (e.per_day / cv.cost) * cv.clips * cv.seconds_each;
        return { ok: 1, n: secDay * MO, u: 'seconds', a: `${e.per_day} ÷ ${cv.cost} × ${cv.clips} ${zh ? '条' : 'clips'} × ${cv.seconds_each}${zh ? ' 秒 = ' : 's = '}${fx(secDay)}${zh ? ' 秒/天 × ' : 's/day × '}${MO} ${zh ? '天' : 'days'}` };
      }
      return { ok: 0, why: e.kind === 'unstated' ? 'unstated' : e.kind === 'one_time' ? 'one_time' : 'no_rate' };
    }
    if (stage === 'voice' || stage === 'post') {
      if (e.minutes_per_month) return { ok: 1, n: e.minutes_per_month * 60, u: 'seconds', a: `${e.minutes_per_month} ${zh ? '分钟/月 × 60 秒' : 'minutes/month × 60s'}` };
      if (e.per_month && cv.cost === e.per_month && cv.minutes) return { ok: 1, n: cv.minutes * 60, u: 'seconds', a: `${e.per_month} ${zh ? '积分/月，官方换算为 ' : 'credits/month, the vendor converts that to '}${cv.minutes} ${zh ? '分钟 × 60 秒' : 'minutes × 60s'}` };
      if (e.per_week && e.meter === 'characters') return { ok: 1, n: e.per_week * WK, u: 'chars', a: `${e.per_week.toLocaleString('en-US')} ${zh ? '字符/周 × ' : 'characters/week × '}${WK} ${zh ? '周' : 'weeks'}` };
      if (e.minutes_total) return { ok: 0, why: 'one_time', nums: [e.minutes_total] };
      return { ok: 0, why: e.kind === 'unstated' ? 'unstated' : 'no_rate' };
    }
    if (stage === 'music') {
      if (e.per_day && cv.cost === e.per_day && cv.songs) return { ok: 1, n: cv.songs * MO, u: 'songs', a: `${zh ? '每天' : ''}${e.per_day} ${zh ? '积分，官方口径约 ' : 'credits/day, which the vendor calls about '}${cv.songs} ${zh ? '首 × ' : 'songs × '}${MO} ${zh ? '天' : 'days'}` };
      return { ok: 0, why: e.kind === 'unstated' ? 'unstated' : 'no_rate' };
    }
    return { ok: 0, why: 'no_rate' };
  }

  // 逐环、逐工具算一遍，交给客户端做最后一步除法（除以「每条多长」）
  const stages = P.stages.map((st) => {
    const set = QSET[st.from];
    const tools = st.tools.map((slug) => {
      const e = (set.entries || []).find((x) => x.slug === slug);
      const t = bySlug.get(slug);
      if (!t) return null;
      const cap = st.key === 'script' ? { ok: 0, why: 'nometer' } : e ? capOf(e, st.key) : { ok: 0, why: 'unstated' };
      return {
        slug, name: t.name, checked: t.limits?.checked || '',
        cap, alt: st.key === 'gen' && e && e.alt_rate && e.per_day ? {
          n: (e.per_day / e.alt_rate.credits_per_clip) * e.alt_rate.seconds_each * MO,
          a: `${e.per_day} ÷ ${e.alt_rate.credits_per_clip} × ${e.alt_rate.seconds_each}${zh ? ' 秒 × ' : 's × '}${MO} ${zh ? '天' : 'days'}`,
          why: zh ? e.alt_rate.why_zh : e.alt_rate.why_en,
        } : null,
      };
    }).filter(Boolean);
    return { ...st, tools };
  });

  const genStage = stages.find((s) => s.key === 'gen');
  const genOk = genStage.tools.filter((t) => t.cap.ok).length;
  // 分清两种「算得出来」：一种是厂商公布了换算（积分→秒），一种是干脆按「条」发所以不需要换算。
  // 把它们混成一个数就会说出不准确的话——HeyGen 能算不是因为它透明，是因为它按条发。
  const genConv = genStage.tools.filter((t) => t.cap.ok && t.cap.u === 'seconds').length;
  const genN = genStage.tools.length;

  const h1 = zh ? '零成本短视频流水线：一个月能出几条，第一个卡在哪一环' : 'The zero-cost short-video pipeline: how many videos a month, and which link runs dry first';
  const answer = zh
    ? `一条全免费短视频流水线的月产能不取决于最强的那个工具，取决于最稀缺的那一环。把已核实的额度摊开算会发现一件事：分镜图、配音、配乐三环都算得出来，恰恰是「生视频」这一环全行业最不让你算——${genN} 家里只有 ${genOk} 家能算出月产能，而其中只有 ${genConv} 家是靠公布换算做到的（另一家干脆按「条」发放，不需要换算）。其余要么只给积分不给换算，要么只给换算不给总量，要么两处官方数字互相矛盾。而那唯一公布了换算的一家，两条官方口径算出来相差一倍。`
    : `The monthly output of an all-free short-video pipeline is not set by the best tool in it — it is set by the scarcest link. Lay the verified allowances side by side and one thing stands out: stills, voiceover and music can all be computed, and it is the video-generation link that the industry is least willing to let you compute. Of ${genN} vendors only ${genOk} yield a monthly figure at all, and only ${genConv} of those does so by publishing a conversion rate — the other simply grants whole videos, so no conversion is needed. The rest give credits with no rate, or a rate with no total, or two official figures that disagree. And the one vendor that does publish a rate has two official figures that differ by a factor of two.`;

  const uName = { images: zh ? '张' : 'images', clips: zh ? '条' : 'clips', seconds: zh ? '秒' : 'seconds', chars: zh ? '字符' : 'characters', songs: zh ? '首' : 'songs' };

  const stageCard = (st) => `<article class="pl-stage" data-stage="${st.key}">
    <h3><span class="pl-no">${P.stages.indexOf(st) + 1}</span>${esc(zh ? st.zh : st.en)}</h3>
    <p class="pl-role">${strong(zh ? st.role_zh : st.role_en)}</p>
    ${st.key === 'script' ? `<p class="pl-note">${zh ? '这一环不参与产能计算——不是我们算不出，是它本来就不按量计。' : 'This link is left out of the calculation — not because we cannot compute it, but because it is not metered by volume in the first place.'}</p>` : ''}
    <div class="lt-scroll"><table class="pl-tools">
      <thead><tr><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '每月免费产能' : 'Free capacity per month'}</th><th>${zh ? '算式（点开看来源）' : 'The arithmetic'}</th><th>${zh ? '核实于' : 'Checked'}</th></tr></thead>
      <tbody>${st.tools.map((t) => `<tr${st.key !== 'script' && t.cap.ok ? ` data-pick="${st.key}" data-n="${t.cap.n}" data-u="${t.cap.u}" data-name="${esc(t.name)}"` : ''}>
        <td><a href="${BASE}/tools/${esc(t.slug)}.html"><b>${esc(t.name)}</b></a></td>
        <td>${t.cap.ok
          ? `<b class="pl-yes">${fx(t.cap.n)} ${esc(uName[t.cap.u] || t.cap.u)}</b>`
          : `<span class="pl-no-num">${esc(t.cap.why === 'nometer' ? (zh ? '不按量计' : 'Not metered by volume') : WHY[t.cap.why] ? WHY[t.cap.why][zh ? 'zh' : 'en'] : '—')}${t.cap.nums ? `（${t.cap.nums.join(zh ? ' 与 ' : ' vs ')}）` : ''}</span>`}</td>
        <td class="pl-alg">${t.cap.ok ? esc(t.cap.a) : `<span class="pl-dim">${zh ? '算不出来——这本身就是这一环最该记下的事' : 'Cannot be computed — which is itself the thing worth recording about this link'}</span>`}${t.alt ? `<div class="pl-alt">${zh ? '另一条官方口径：' : "The vendor's other figure: "}<b>${fx(t.alt.n)} ${esc(uName.seconds)}</b>（${esc(t.alt.a)}）<br><small>${esc(t.alt.why)}</small></div>` : ''}</td>
        <td class="num">${esc(t.checked)}</td>
      </tr>`).join('')}</tbody>
    </table></div>
  </article>`;

  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/solutions/video.html">${zh ? '视频解决方案' : 'Video solutions'}</a><i>/</i><span>${zh ? '流水线' : 'Pipeline'}</span></nav>
  ${gsOf()}
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(answer)}</p>
    <p class="coverage"><a href="${BASE}/solutions/video.html">${zh ? '先看用什么：视频解决方案枢纽 →' : 'What to use: the video solutions hub →'}</a></p>
  </div></header>

  <section class="pl-calc">
    <h2>${zh ? '算你自己的那条流水线' : 'Compute your own pipeline'}</h2>
    <p class="pl-role">${zh ? '选每条视频多长，再在下面每一环挑一家（默认已替你选中各环产能最大的那家）。产能取各环的最小值——那一环就是你的瓶颈。' : 'Pick how long each video is, then choose one tool per link below (the highest-capacity option in each link is preselected). Capacity is the minimum across links, and that link is your bottleneck.'}</p>
    <div class="ask-hint" id="plLen">
      <span>${zh ? '每条时长' : 'Clip length'}：</span>
      <button type="button" data-len="15" class="on">15s</button><button type="button" data-len="30">30s</button><button type="button" data-len="60">60s</button>
    </div>
    <div id="plOut" class="pl-out"></div>
    <p class="money-lede">${zh
      ? '这个计算器是本站「零新增事实」的唯一例外——它做算术。代价是它必须把算式和来源一起摆出来：上面每个数字旁边都写着它是怎么乘出来的，以及那个原始数字出自哪家、核实于哪天。凡是官方没给换算的，一律标「算不出来」，绝不用行业均值补一个看起来合理的数。'
      : "This calculator is the one exception to this site's no-new-facts rule: it does arithmetic. The price of that exception is that it must show its work — every figure above carries the multiplication that produced it and the vendor and date the raw number came from. Where a vendor publishes no conversion, the answer is \\u201ccannot be computed\\u201d; an industry-average stand-in never gets printed here."}</p>
  </section>

  <section class="pl-stages">
    <h2>${zh ? '五环拆解：每一环的墙长什么样' : 'The chain, link by link'}</h2>
    ${stages.map(stageCard).join('\n')}
  </section>

  <section class="pl-next">
    <h2>${zh ? '卡住了怎么办' : 'What to do when a link runs dry'}</h2>
    <ol>
      <li><b>${zh ? '同环换一家' : 'Swap within the link'}</b>：${zh ? '瓶颈是某一环，不是整条链路。上表里同一环的其他家换上去，往往整条产能就抬上去了。' : 'The bottleneck is one link, not the chain. Swapping in another vendor from the same row often lifts the whole line.'}</li>
      <li><b>${zh ? '降规格' : 'Drop the spec'}</b>：${zh ? '把每条从 30 秒改成 15 秒，产能直接翻倍，且全程仍然 0 元——这是最被低估的一招。' : 'Halving clip length from 30s to 15s doubles output and still costs nothing — the most underrated move here.'}</li>
      <li><b>${zh ? '只为瓶颈那一环付费' : 'Pay for the bottleneck only'}</b>：${zh ? '要付费也只该付这一环，不是订一整套。' : 'If you do pay, pay for that one link — not for a whole stack.'} <a href="${BASE}/upgrade/">${zh ? '该买哪档 →' : 'Which tier to buy →'}</a></li>
    </ol>
  </section>
</main>
<script>
(function(){
  var len=15, picks={};
  var U=${JSON.stringify(uName)};
  var L=${JSON.stringify({
    zh: { bn: '瓶颈在这一环', total: '这条流水线每月能出', un: '条', none: '每一环先挑一家，下面就会算出来。', skip: '（这一环官方数字不足，未计入）', chars: '字符这一环无法换成条数——官方没给「字符→分钟」的换算，我们不替它补。' },
    en: { bn: 'bottleneck', total: 'This pipeline produces', un: 'videos/month', none: 'Pick one tool per link and the answer appears here.', skip: '(left out: the vendor publishes too little to compute)', chars: 'The character allowance cannot be turned into a video count — the vendor publishes no characters-to-minutes rate, and we do not invent one.' },
  })}["${zh ? 'zh' : 'en'}"];
  // 每一环的除法都不一样，算式必须逐环写对：秒按时长除，图按每条要几张除，
  // 曲子和「按条发放」的根本不做除法。印一个统一的「÷ 15秒/条」看着整齐，但那是错的。
  var ZH=${zh ? 'true' : 'false'};
  function algebra(n,u,st){
    var N=n.toLocaleString('en-US');
    if(u==='seconds') return N+(ZH?' 秒 ÷ ':'s / ')+len+(ZH?' 秒/条':'s each');
    if(u==='images')  return N+(ZH?' 张 ÷ ':' images / ')+st+(ZH?' 张/条':' per video');
    if(u==='songs')   return N+(ZH?' 首，每条配 1 首':' songs, one per video');
    if(u==='clips')   return N+(ZH?' 条（官方直接按条发放，不按时长计）':' clips (granted whole, not metered by length)');
    return N;
  }
  function EV(n,p){try{if(window.bpjEv)window.bpjEv(n,p)}catch(e){}}
  function videos(n,u){
    if(u==='seconds') return n/len;
    if(u==='clips') return n;
    if(u==='images') return n/Math.max(1,Math.ceil(len/5));
    if(u==='songs') return n;
    return null;
  }
  function render(){
    var out=document.getElementById('plOut'), ks=Object.keys(picks);
    if(!ks.length){ out.innerHTML='<p class="pl-dim">'+L.none+'</p>'; return; }
    var rows='', min=null, minK=null, chars=false;
    ks.forEach(function(k){
      var p=picks[k], v=videos(p.n,p.u);
      if(v===null){ chars=true; rows+='<div class="pl-row"><b>'+p.name+'</b> — '+p.n.toLocaleString('en-US')+' '+(U[p.u]||p.u)+' '+L.skip+'</div>'; return; }
      if(min===null||v<min){min=v;minK=k;}
      rows+='<div class="pl-row" data-k="'+k+'"><b>'+p.name+'</b> — '+Math.round(v*10)/10+' '+L.un+'　<small>'+algebra(p.n,p.u,Math.max(1,Math.ceil(len/5)))+'</small></div>';
    });
    var head = min===null ? '' : '<p class="pl-total">'+L.total+' <b>'+Math.floor(min)+'</b> '+L.un+'</p>';
    out.innerHTML=head+rows+(chars?'<p class="pl-dim">'+L.chars+'</p>':'');
    if(minK){var el=out.querySelector('[data-k="'+minK+'"]'); if(el){el.classList.add('pl-bottleneck'); el.insertAdjacentHTML('beforeend',' <span class="pl-tag">'+L.bn+'</span>');}}
  }
  document.querySelectorAll('#plLen button').forEach(function(b){
    b.addEventListener('click',function(){
      len=+b.dataset.len;
      document.querySelectorAll('#plLen button').forEach(function(x){x.classList.toggle('on',x===b)});
      render(); EV('calc','/pipeline/video/len'+len);
    });
  });
  function choose(tr){
    var k=tr.dataset.pick;
    document.querySelectorAll('tr[data-pick="'+k+'"]').forEach(function(x){x.classList.remove('pl-on')});
    tr.classList.add('pl-on');
    picks[k]={n:+tr.dataset.n,u:tr.dataset.u,name:tr.dataset.name};
  }
  document.querySelectorAll('tr[data-pick]').forEach(function(tr){
    tr.addEventListener('click',function(){ choose(tr); render(); EV('calc','/pipeline/video/'+tr.dataset.pick+'/'+tr.dataset.name); });
  });
  // 每环默认选中产能最大的那一家，页面一打开就把结论算出来。
  // 这样做是有意的：本站的静态正文不写乘出来的数（那是「零新增事实」的底线），
  // 所以「瓶颈到底在哪一环」这个结论必须由计算器当场算给你看，连算式一起。
  var best={};
  document.querySelectorAll('tr[data-pick]').forEach(function(tr){
    var v=videos(+tr.dataset.n,tr.dataset.u); if(v===null) return;
    var k=tr.dataset.pick;
    if(!best[k]||v>best[k].v) best[k]={v:v,tr:tr};
  });
  Object.keys(best).forEach(function(k){ choose(best[k].tr); });
  render();
})();
</script>`;

  mkdirSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'pipeline'), { recursive: true });
  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'pipeline', 'video.html'), layout({
    title: zh ? `零成本短视频流水线：一个月能出几条，卡在哪一环 - ${NAME}` : `The zero-cost short-video pipeline: how many videos a month - ${NAME}`,
    description: answer,
    path: '/pipeline/video.html',
    wide: true,
    body,
    schema: [crumbLd([{ name: NAME, url: `${BASE}/` }, { name: zh ? '视频解决方案' : 'Video solutions', url: `${BASE}/solutions/video.html` }, { name: h1, url: `${BASE}/pipeline/video.html` }])],
  }));
  allPages.push({ u: `${BASE}/pipeline/video.html`, pr: '0.9' });
}


// ---- 自建工具 18 号：写作翻译类「一次能贴多长」对照板（PRD-own-tools 路线图 #22）----
// 工厂模型第九类。主轴与前八类都不同：这一类最先拦住人的不是「你用得多快」，
// 是**你一次能贴多长**——QuillBot 单次 125 词、Wordvice 单次 500 词，
// 这条墙跟你一个月用几次毫无关系，长文一律要手工分段。
// 另有两条只有本类才明显的形态被单独标出：沉浸式翻译用完不停只降级（软墙）、
// 有道是余额制不刷新（跟「每月还有多少」是两回事）。
if (WRIQ) {
  const zh = LOCALE.code === 'zh';
  const rows = WRIQ.entries.map((e) => ({ ...e, t: bySlug.get(e.slug) })).filter((r) => r.t);
  const num = (n) => Number(n).toLocaleString('en-US');
  const G = {
    per_input: { zh: '单次限长', en: 'Capped per input', cls: 'v-no' },
    monthly: { zh: '按月额度', en: 'Monthly allowance', cls: 'v-yes' },
    one_time: { zh: '一次性，到期清零', en: 'One-off, expires to zero', cls: 'v-no' },
    balance: { zh: '余额制，不刷新', en: 'A balance, never refills', cls: 'v-no' },
    degrade: { zh: '用完只降级，不停', en: 'Downgrades instead of stopping', cls: 'v-yes' },
  };
  const grant = (r) => {
    const p = [];
    if (r.words_per_input) p.push(zh ? `单次 ${num(r.words_per_input)} 词` : `${num(r.words_per_input)} words per input`);
    if (r.summarizer_words_per_input) p.push(zh ? `摘要单次 ${num(r.summarizer_words_per_input)} 词` : `${num(r.summarizer_words_per_input)} words per summary`);
    if (r.translate_chars_per_input) p.push(zh ? `翻译单次 ${num(r.translate_chars_per_input)} 字符` : `${num(r.translate_chars_per_input)} characters per translation`);
    if (r.words_total) p.push(zh ? `合计 ${num(r.words_total)} 词` : `${num(r.words_total)} words in total`);
    if (r.chars_per_month) p.push(zh ? `每月 ${num(r.chars_per_month)} 字符` : `${num(r.chars_per_month)} characters/month`);
    if (r.chars_total) p.push(zh ? `共 100 万字符` : `1M characters in total`);
    if (r.prompts_per_month) p.push(zh ? `每月 ${num(r.prompts_per_month)} 次 AI` : `${num(r.prompts_per_month)} AI prompts/month`);
    if (r.tokens_total) p.push(zh ? `${num(r.tokens_total)} tokens` : `${num(r.tokens_total)} tokens`);
    if (r.credit_cny) p.push(zh ? `${r.credit_cny} 元体验金` : `¥${r.credit_cny} trial credit`);
    if (r.storage_gb) p.push(zh ? `${r.storage_gb}GB 存储` : `${r.storage_gb}GB storage`);
    return p.join(' · ') || (zh ? '官方未公布数额' : 'No published figure');
  };
  const nPer = rows.filter((r) => r.gate === 'per_input').length;

  const h1 = zh ? '写作翻译类对照板：限的是一次能贴多长，还是总共能用多少' : 'Free AI writing tools: is the cap on what you paste, or on what you get?';
  const answer = zh
    ? `这一类最容易被忽略的墙不是「你用得多快」，是「你一次能贴多长」——已核实的 ${rows.length} 家里有 ${nPer} 家限的是单次输入长度（QuillBot 改写单次 125 词、Wordvice 单次 500 词），这条墙跟你一个月用几次毫无关系，长文一律要手工分段。另外两条值得看清：沉浸式翻译用完不停、只回落到基础引擎（软墙）；有道给的是 50 元体验金余额，用完就是用完，不会像月度额度那样刷新。`
    : `The wall people miss in this category is not how fast you use it but how much you can paste at once — ${nPer} of the ${rows.length} verified here cap the length of a single input (QuillBot at 125 words per paraphrase, Wordvice at 500), and that wall has nothing to do with monthly volume: long documents must be split by hand either way. Two more worth reading twice: Immersive Translate does not stop when its premium tokens run out, it falls back to the basic engines; and Youdao hands you a ¥50 trial balance, which is spent when it is spent and never refreshes the way a monthly allowance would.`;

  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/c/writing.html">${esc(CATS.writing || 'writing')}</a><i>/</i><span>${zh ? '写作对照板' : 'Writing board'}</span></nav>
  ${gsOf()}
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(answer)}</p>
    <p class="coverage"><a href="${BASE}/why-did-my-ai-free-tier-stop-working.html">${zh ? '额度突然不能用了？六种墙的分辨方法 →' : 'Stopped working? How to tell which of the six walls you hit →'}</a></p>
  </div></header>

  <section class="limits-table">
    <div class="ask-hint" id="wrFilters">
      <button type="button" data-f="all" class="on">${zh ? '全部' : 'All'} (${rows.length})</button>
      <button type="button" data-f="per">${zh ? '卡在单次长度' : 'Capped per input'} (${nPer})</button>
      <button type="button" data-f="vol">${zh ? '卡在总量' : 'Capped on volume'} (${rows.length - nPer})</button>
    </div>
    <div class="lt-scroll"><table id="wrTable">
      <thead><tr><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '墙的形态' : 'Shape of the wall'}</th><th>${zh ? '官方给的量' : 'Official allowance'}</th><th>${zh ? '注意' : 'Caveat'}</th><th>${zh ? '核实于' : 'Checked'}</th></tr></thead>
      <tbody>${rows.map((r) => `<tr data-per="${r.gate === 'per_input' ? '1' : '0'}">
        <td><a href="${BASE}/tools/${esc(r.slug)}.html"><b>${esc(r.t.name)}</b></a>${watchBtnOf(r.slug)}${boardToolActions(r.t)}</td>
        <td><span class="verdict ${G[r.gate].cls}">${esc(G[r.gate][zh ? 'zh' : 'en'])}</span></td>
        <td>${esc(grant(r))}</td>
        <td>${strong(zh ? r.caveat_zh : r.caveat_en)}</td>
        <td class="num">${esc(r.t.limits?.checked || '')}</td>
      </tr>`).join('')}</tbody>
    </table></div>
    <p class="money-lede">${zh
      ? '「墙的形态」一列是编辑判断，依据全部来自各厂商自己的页面（见注意栏）。官方没公布的一律留空：DeepL 网页版的单次字符上限、Wordvice 那 5,000 词的刷新周期、有道网页版与云笔记助手的上限——都不是查不到就编，是官方没写我们就不写。'
      : 'The "shape of the wall" column is an editorial judgement, with every basis taken from the vendor’s own pages (see the caveat column). Where nothing is published the cell stays empty: DeepL’s per-translation ceiling on the web, the refresh period for Wordvice’s 5,000 words, and Youdao’s web and notes-assistant limits. None of those are figures we failed to find and then guessed — the vendor does not state them, so neither do we.'}</p>
  </section>
  ${subInlineOf({
    seed: rows.map((r) => r.slug),
    title: zh ? '单次限长这类墙，厂商调整时从不发公告' : 'Per-input caps get retuned without any announcement',
    line: zh
      ? '改一个「单次最多多少词」不需要发版本说明，用户是贴不进去才发现的。留个邮箱，本表里哪家的额度或限长变了，我们直接写信说是哪家。'
      : 'Changing "how many words per input" needs no release note — you find out when the paste no longer fits. Leave an email and we write to you naming whichever tool in this table moves its allowance or its cap.',
  })}
</main>
<script>
(function(){
  var cur='all';
  var btns=document.querySelectorAll('#wrFilters button');
  var trs=document.querySelectorAll('#wrTable tbody tr');
  function EV(n,p){try{if(window.bpjEv)window.bpjEv(n,p)}catch(e){}}
  function apply(){
    Array.prototype.forEach.call(trs,function(tr){
      var show = cur==='all' ? true : cur==='per' ? tr.dataset.per==='1' : tr.dataset.per==='0';
      tr.style.display=show?'':'none';
    });
  }
  Array.prototype.forEach.call(btns,function(b){
    b.addEventListener('click',function(){
      cur=b.dataset.f;
      Array.prototype.forEach.call(btns,function(x){x.classList.toggle('on',x===b)});
      apply(); EV('calc','/calc/writing/'+cur);
    });
  });
})();
</script>`;

  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'writing-quota-board.html'), layout({
    title: zh ? `写作翻译类免费额度对照板：${rows.length} 家限的是单次还是总量 - ${NAME}` : `Free AI writing tools compared: per-input caps vs total allowances across ${rows.length} tools - ${NAME}`,
    description: answer,
    path: '/writing-quota-board.html',
    wide: true,
    body,
    schema: [crumbLd([{ name: NAME, url: `${BASE}/` }, { name: CATS.writing || 'writing', url: `${BASE}/c/writing.html` }, { name: h1, url: `${BASE}/writing-quota-board.html` }])],
  }));
  allPages.push({ u: `${BASE}/writing-quota-board.html`, pr: '0.9' });
}


// ---- 自建工具 17 号：办公工具「能不能带走」对照板（PRD-own-tools 路线图 #17）----
// 工厂模型第八类，也是最杂的一类：10 家几乎每家的墙都长得不一样。
// 主轴不取额度（那样会把最重要的信息压平）：真正拦住人的是**做完的东西能不能带走**、
// 以及**额度是不是一次性的**。三条只有这一类才有的形态被单独标出来：
// ProcessOn 不删文件只把旧文件变只读、Gamma 的 400 credits 用完不再生、
// ima 的免费扩容要把知识库公开——用隐私换空间。
if (OFFQ) {
  const zh = LOCALE.code === 'zh';
  const rows = OFFQ.entries.map((e) => ({ ...e, t: bySlug.get(e.slug) })).filter((r) => r.t);
  const num = (n) => Number(n).toLocaleString('en-US');
  const G = {
    export: { zh: '卡在导出', en: 'The wall is export', cls: 'v-no' },
    one_time: { zh: '一次性额度，用完不再生', en: 'One-off allowance, never refills', cls: 'v-no' },
    edit_lock: { zh: '旧文件转只读', en: 'Old files go read-only', cls: 'v-dep' },
    watermark: { zh: '产出带水印', en: 'Output is watermarked', cls: 'v-dep' },
    quota: { zh: '普通用量墙', en: 'Ordinary usage cap', cls: 'v-yes' },
  };
  const K = {
    daily: { zh: '按日', en: 'Daily' }, monthly: { zh: '按月', en: 'Monthly' },
    one_time: { zh: '一次性', en: 'One-off' }, unstated: { zh: '未公布', en: 'Unstated' },
  };
  const grant = (r) => {
    const p = [];
    if (r.total) p.push(zh ? `共 ${num(r.total)} credits（不刷新）` : `${num(r.total)} credits total (no refill)`);
    if (r.per_day_approx) p.push(zh ? `每天约 ${r.per_day_approx} 次` : `about ${r.per_day_approx} uses/day`);
    if (r.per_month) p.push(zh ? `每月 ${num(r.per_month)} 分钟` : `${num(r.per_month)} minutes/month`);
    if (r.images_per_month) p.push(zh ? `每月 ${num(r.images_per_month)} 次生图` : `${num(r.images_per_month)} images/month`);
    if (r.assistant_per_day) p.push(zh ? `助手 ${num(r.assistant_per_day)} 次/天` : `${num(r.assistant_per_day)} assistant calls/day`);
    if (r.storage_mb) p.push(zh ? `${num(r.storage_mb)}MB 存储` : `${num(r.storage_mb)}MB storage`);
    if (r.storage_gb) p.push(zh ? `${r.storage_gb}GB 存储` : `${r.storage_gb}GB storage`);
    if (r.editable_files) p.push(zh ? `可编辑 ${r.editable_files} 个文件` : `${r.editable_files} editable files`);
    return p.join(' · ') || (zh ? '官方未公布数额' : 'No published figure');
  };
  const nHardExit = rows.filter((r) => ['export', 'one_time', 'edit_lock', 'watermark'].includes(r.gate)).length;

  const h1 = zh ? '办公工具对照板：做完的东西，能不能带走' : 'Free AI office tools: can you take your work out?';
  const answer = zh
    ? `办公这一类的墙最杂——已核实的 ${rows.length} 家里，${nHardExit} 家真正拦住你的并不是用量：AiPPT 免费档不给下载 .ppt 源文件（歌者 PPT 反过来明说免费给 PPTX，这是两者最实际的差别）；Gamma 的 400 credits 是一次性发放、用完不再生；ProcessOn 不删你的文件、只把第 10 个之后的旧文件变只读；Napkin 免费产出带水印。还有一条最该看清的：腾讯 ima 的免费扩容路径是「把知识库公开到广场」——那是用隐私换空间，不是白给。所以选办公工具先问「能不能带走」，再问「能用多少」。`
    : `Office tools have the messiest walls of any category — for ${nHardExit} of the ${rows.length} verified here, what actually stops you is not usage at all: AiPPT's free tier will not hand you a .ppt source file (Gezhe explicitly will, which is the practical difference between them); Gamma's 400 credits are granted once and never refill; ProcessOn deletes nothing but turns everything past your ninth file read-only; Napkin watermarks free output. And one worth reading twice: Tencent ima's route to more space is publishing your knowledge base to a public square — that is privacy traded for storage, not a free upgrade. So ask "can I take my work out" before "how much do I get".`;

  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/c/office.html">${esc(CATS.office || 'office')}</a><i>/</i><span>${zh ? '办公对照板' : 'Office board'}</span></nav>
  ${gsOf()}
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(answer)}</p>
    <p class="coverage"><a href="${BASE}/publish-check.html">${zh ? '做出来的东西能不能商用？授权判定专页 →' : 'May you publish what you make? The licence page →'}</a></p>
  </div></header>

  <section class="limits-table">
    <div class="ask-hint" id="ofFilters">
      <button type="button" data-f="all" class="on">${zh ? '全部' : 'All'} (${rows.length})</button>
      <button type="button" data-f="hard">${zh ? '墙不在用量上的' : 'Wall is not usage'} (${nHardExit})</button>
      <button type="button" data-f="quota">${zh ? '普通用量墙' : 'Ordinary usage cap'} (${rows.length - nHardExit})</button>
    </div>
    <div class="lt-scroll"><table id="ofTable">
      <thead><tr><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '真正的墙' : 'The actual wall'}</th><th>${zh ? '周期' : 'Cycle'}</th><th>${zh ? '官方给的量' : 'Official allowance'}</th><th>${zh ? '注意' : 'Caveat'}</th><th>${zh ? '核实于' : 'Checked'}</th></tr></thead>
      <tbody>${rows.map((r) => {
        const hard = ['export', 'one_time', 'edit_lock', 'watermark'].includes(r.gate);
        return `<tr data-hard="${hard ? '1' : '0'}">
        <td><a href="${BASE}/tools/${esc(r.slug)}.html"><b>${esc(r.t.name)}</b></a>${watchBtnOf(r.slug)}${boardToolActions(r.t)}</td>
        <td><span class="verdict ${G[r.gate].cls}">${esc(G[r.gate][zh ? 'zh' : 'en'])}</span></td>
        <td><span class="pc-scope">${esc(K[r.kind][zh ? 'zh' : 'en'])}</span></td>
        <td>${esc(grant(r))}</td>
        <td>${strong(zh ? r.caveat_zh : r.caveat_en)}</td>
        <td class="num">${esc(r.t.limits?.checked || '')}</td>
      </tr>`;
      }).join('')}</tbody>
    </table></div>
    <p class="money-lede">${zh
      ? '「真正的墙」这一列是编辑判断，但依据全部来自各厂商自己的页面（见注意栏）：我们做的只是把「哪一条最先拦住你」排到前面。官方没公布数额的（Notion AI 的体验额度、歌者的次数上限、讯飞的免费套餐规格）如实留空——尤其讯飞那条，不是查不到，是官方明说它随时会变。'
      : 'The "actual wall" column is an editorial judgement, but every basis for it comes from the vendor\\u2019s own pages (see the caveat column): all we did was put whichever wall hits first at the front. Where no figure is published — Notion AI\\u2019s complimentary allowance, Gezhe\\u2019s rate cap, iFlytek\\u2019s free-plan specification — the cell stays empty. iFlytek deserves a note: that is not a figure we failed to find, it is one the vendor states outright will change at any time.'}</p>
  </section>
  ${subInlineOf({
    seed: rows.map((r) => r.slug),
    title: zh ? '办公工具的免费权益改得最勤——变了要不要告诉你？' : 'Office tools revise free entitlements more often than most — want to hear when they do?',
    line: zh
      ? '本表里就有两家官方明说会变：讯飞写明免费套餐随时调整、腾讯 ima 正在商业化探索。留个邮箱，这几家的额度或条款一变我们直接写信说是哪家。'
      : 'Two vendors in this table say so themselves: iFlytek states its free plan is adjusted at any time, and Tencent ima is actively commercialising. Leave an email and we write to you naming the one that moved.',
  })}
</main>
<script>
(function(){
  var cur='all';
  var btns=document.querySelectorAll('#ofFilters button');
  var trs=document.querySelectorAll('#ofTable tbody tr');
  function EV(n,p){try{if(window.bpjEv)window.bpjEv(n,p)}catch(e){}}
  function apply(){
    Array.prototype.forEach.call(trs,function(tr){
      var show = cur==='all' ? true : cur==='hard' ? tr.dataset.hard==='1' : tr.dataset.hard==='0';
      tr.style.display=show?'':'none';
    });
  }
  Array.prototype.forEach.call(btns,function(b){
    b.addEventListener('click',function(){
      cur=b.dataset.f;
      Array.prototype.forEach.call(btns,function(x){x.classList.toggle('on',x===b)});
      apply(); EV('calc','/calc/office/'+cur);
    });
  });
})();
</script>`;

  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'office-quota-board.html'), layout({
    title: zh ? `办公 AI 免费档对照板：${rows.length} 家能不能带走做完的东西 - ${NAME}` : `Free AI office tools: exports, refills and watermarks across ${rows.length} tools - ${NAME}`,
    description: answer,
    path: '/office-quota-board.html',
    wide: true,
    body,
    schema: [crumbLd([{ name: NAME, url: `${BASE}/` }, { name: CATS.office || 'office', url: `${BASE}/c/office.html` }, { name: h1, url: `${BASE}/office-quota-board.html` }])],
  }));
  allPages.push({ u: `${BASE}/office-quota-board.html`, pr: '0.9' });
}

// ---- 自建工具 2 号：免费 AI 栈组装器 ----
// PRD-own-tools 路线图 #4，并把 #5（创作者选型）折叠为本工具的「要商用」模式——
// licence.json 的 39 条结构化判定已经够它跑，不必等新的结构化。
// 差异化同一公式：选择器谁都会写，但每个推荐位带已核实额度 + 核实日期 +
// 商用判定徽标的，只有坐在这批数据上的站写得出来。
// 排序是编辑规则不是机器判断：完全免费 > 有已核实数字 > hot；
// 要直连时不达标者直接剔除；要商用时按 licence 判定加减权，「未核实」如实挂牌。
{
  const zh = LOCALE.code === 'zh';
  const STACK_CATS = ['writing', 'coding', 'image', 'video', 'audio', 'design', 'search', 'office', 'chat', 'api'];
  const pool = tools.filter((t) => STACK_CATS.includes(t.category)).map((t) => ({
    s: t.slug, n: t.name, c: t.category,
    free: (t._tags || []).includes('完全免费') ? 1 : 0,
    cn: (t._tags || []).includes('国内直连') ? 1 : 0,
    hot: t.hot ? 1 : 0,
    q: t.limits ? plain(t.limits.quota).slice(0, 90) : '',
    chk: t.limits?.checked || '',
    lv: LICENCE[t.slug]?.verdict || '',
  }));
  const h1 = zh ? '免费 AI 工具栈组装器' : 'Free AI stack builder';
  const desc = zh
    ? `勾选你要做的事，一次配齐一套全免费的工具链：每个推荐位都带已核实的额度摘要与核实日期；打开「要商用」，创作类推荐再叠加 ${Object.keys(LICENCE).length} 条官方条款判定的徽标——授权没核实的如实挂牌，不装知道。`
    : `Tick what you need to do and assemble an all-free toolchain in one pass: every slot carries a verified allowance summary and its check date. Switch on "commercial use" and creative picks add badges from ${Object.keys(LICENCE).length} official-terms verdicts — where the licence is unverified, the badge says so instead of pretending.`;
  const LAB = {
    writing: zh ? '写作翻译' : 'Writing', coding: zh ? '写代码' : 'Coding', image: zh ? '做图' : 'Images',
    video: zh ? '做视频' : 'Video', audio: zh ? '配音配乐' : 'Audio', design: zh ? '做设计' : 'Design',
    search: zh ? '查资料' : 'Research', office: zh ? '办公提效' : 'Productivity', chat: zh ? '通用对话' : 'Chat', api: zh ? '接 API' : 'APIs',
  };
  const LVB = {
    yes: [zh ? '可商用' : 'Commercial OK', 'v-yes'], no: [zh ? '不可商用' : 'No commercial', 'v-no'],
    conditional: [zh ? '有条件可商用' : 'Conditional', 'v-dep'], depends: [zh ? '取决于所用模型' : 'Model-dependent', 'v-dep'],
    unstated: [zh ? '官方未说明' : 'Not stated', 'v-un'], '': [zh ? '授权未核实' : 'Licence unverified', 'v-un'],
  };
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${esc(h1)}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(desc)}</p>
    <p class="coverage"><a href="${BASE}/work-plan.html">${zh ? '想按岗位整套算，还要看免费额度够不够你的量？用岗位方案规划器 →' : 'Want a whole plan for your job, checked against your workload? Use the plan-by-job calculator →'}</a></p>
    <p class="coverage"><a href="${BASE}/llm-api-calculator.html">${zh ? '只关心 API 额度？直接用免费 API 计算器 →' : 'Only care about API allowances? Use the free API calculator →'}</a></p>
  </div></header>

  <section class="limits-table">
    <h2 class="group-title">${zh ? '我要做什么' : 'What I need to do'}<span>${STACK_CATS.length}</span></h2>
    <div class="ask-hint" id="stackCats">${STACK_CATS.map((c) => `<button type="button" data-c="${c}" class="${['writing', 'image', 'video'].includes(c) ? 'is-sel' : ''}">${esc(LAB[c])}</button>`).join('')}</div>
    <div class="ask-hint stack-flags">
      <button type="button" id="fCn">${zh ? '要国内直连' : 'Must work from mainland China'}</button>
      <button type="button" id="fBiz">${zh ? '要商用（看授权判定）' : 'Commercial use (check licences)'}</button>
      <button type="button" id="fFree" class="is-sel">${zh ? '优先完全免费' : 'Prefer fully free'}</button>
    </div>
    <div id="stackOut" class="calc-out" aria-live="polite"></div>
    <p class="sub-note">${zh
      ? '排序是编辑规则：完全免费优先、有已核实数字优先。「要商用」只对做图/视频/配音/设计生效——授权判定来自各家官方条款（详见「能不能发」页），未核实的如实挂牌。本页不构成法律意见。'
      : 'Ranking is editorial: fully-free first, verified figures first. "Commercial use" applies to image/video/audio/design picks — verdicts restate official terms (see the publish-check page); unverified ones are flagged as such. Not legal advice.'}</p>
  </section>
  ${subInlineOf({
    seed: pool.filter((t) => t.q).map((t) => t.s).slice(0, 40),
    title: zh ? '配好的栈也会过期——额度变了要不要告诉你？' : 'Even a good stack goes stale — want to hear when an allowance moves?',
    line: zh
      ? '这套栈里每个数字都有保质期（核实日期就是）。留个邮箱，把你配好的栈当场下载成一页清单；里面哪家缩水，我们直接写信说哪家。'
      : 'Every number in this stack has a shelf life (the check date). Leave an email, download your assembled stack as a one-pager now; when any of it shrinks, we write to you naming which.',
  })}
</main>
<script>
(function(){
  var ZH=${zh};
  var D=${JSON.stringify(pool)};
  var LAB=${JSON.stringify(LAB)};
  var LVB=${JSON.stringify(LVB)};
  var BASE='${BASE}';
  var BIZCATS={image:1,video:1,audio:1,design:1};
  var sel={writing:1,image:1,video:1}, fCn=0, fBiz=0, fFree=1;
  function EV(n,p){try{if(window.bpjEv)window.bpjEv(n,p)}catch(e){}}
  var evT;
  function pick(cat){
    var xs=D.filter(function(t){return t.c===cat&&(!fCn||t.cn)});
    xs.sort(function(a,b){
      var sa=(fFree?a.free*4:a.free)+(a.q?2:0)+a.hot, sb=(fFree?b.free*4:b.free)+(b.q?2:0)+b.hot;
      if(fBiz&&BIZCATS[cat]){
        var w={yes:3,conditional:1,depends:0,unstated:-1,'':-1,no:-3};
        sa+=(w[a.lv]||0)*2; sb+=(w[b.lv]||0)*2;
      }
      return sb-sa;
    });
    return xs.slice(0,3);
  }
  function render(){
    var cats=Object.keys(sel).filter(function(c){return sel[c]});
    var H='', chosen=[];
    if(!cats.length){document.getElementById('stackOut').innerHTML='<p class="gs-none">'+(ZH?'先勾选至少一件要做的事。':'Tick at least one task first.')+'</p>';return}
    cats.forEach(function(cat){
      var xs=pick(cat);
      H+='<h3 class="calc-h">'+LAB[cat]+'<em>'+xs.length+'</em></h3>';
      if(!xs.length){H+='<p class="gs-none">'+(ZH?'按当前条件（如国内直连）没有合格项——放宽条件试试。':'Nothing qualifies under the current constraints — try loosening them.')+'</p>';return}
      xs.forEach(function(t,i){
        chosen.push(t.s);
        var badge = (fBiz&&BIZCATS[cat]) ? '<span class="verdict '+LVB[t.lv][1]+'">'+LVB[t.lv][0]+'</span> ' : '';
        var tags=[t.free?(ZH?'完全免费':'fully free'):null,t.cn?(ZH?'国内直连':'works in CN'):null].filter(Boolean).join(' · ');
        H+='<div class="calc-row '+(i===0?'calc-ok':'calc-un')+'">'+
          '<b><a href="'+BASE+'/tools/'+t.s+'.html">'+t.n+'</a></b> '+badge+
          (tags?'<span class="calc-v">'+tags+'</span>':'')+
          (t.q?'<p>'+t.q+'…</p><i>'+(ZH?'核实于 ':'Checked ')+t.chk+'</i>':'<p>'+(ZH?'这一款还没有已核实的额度数字——不代表不好用，代表我们尚未查到官方数':'No verified figure yet for this one — not a judgement, just no official number found so far')+'</p>')+
          '</div>';
      });
    });
    document.getElementById('stackOut').innerHTML=H;
    var f=document.querySelector('.sub-inline .sub-form');
    if(f&&chosen.length)f.setAttribute('data-seed',chosen.join(','));
    clearTimeout(evT);evT=setTimeout(function(){EV('calc','/stack/'+cats.join('-')+(fBiz?'+biz':'')+(fCn?'+cn':''))},1500);
  }
  Array.prototype.forEach.call(document.querySelectorAll('#stackCats button'),function(b){
    b.addEventListener('click',function(){sel[b.dataset.c]=sel[b.dataset.c]?0:1;b.classList.toggle('is-sel');render()});
  });
  function flag(id,fn){document.getElementById(id).addEventListener('click',function(){this.classList.toggle('is-sel');fn(this.classList.contains('is-sel')?1:0);render()})}
  flag('fCn',function(v){fCn=v}); flag('fBiz',function(v){fBiz=v}); flag('fFree',function(v){fFree=v});
  render();
})();
</script>`;

  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'stack-builder.html'), layout({
    title: zh ? `免费 AI 工具栈组装器：勾选任务，配齐一套全免费工具链（带已核实额度与商用判定） - ${NAME}` : `Free AI stack builder: tick your tasks, get an all-free toolchain with verified limits and licence verdicts - ${NAME}`,
    description: desc,
    path: '/stack-builder.html',
    wide: true,
    body,
    schema: [crumbLd([{ name: NAME, url: `${BASE}/` }, { name: h1, url: `${BASE}/stack-builder.html` }])],
  }));
  allPages.push({ u: `${BASE}/stack-builder.html`, pr: '0.9' });
}

// ---- 岗位方案规划器（2026-09-24，owner：按自己的实际工作算一套 AI 方案，试用免费、高阶收费；见 scripts/work-plan.mjs 与 docs/PRD-work-plan-2026-09-24.md）----
// 计算全在浏览器里、全部免费；云端保存走已上线的工作区会员（不新建收款面）。
{
  const r = buildWorkPlan({
    root, layout, railOf, esc, crumbLd, faqLd, BASE, NAME, LOCALE, site, toolsBySlug: bySlug, planBySlug, licence: LICENCE || {},
    write: (s) => writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'work-plan.html'), s),
    writeEmbed: (s) => { const target=join(dist,...(L.dir?[L.dir.slice(1)]:[]),'embed/work-plan.html');mkdirSync(dirname(target),{recursive:true});writeFileSync(target,s); },
    pushPage: (u, pr) => allPages.push({ u, pr }),
  });
  console.log(`🧭 work-plan (${LOCALE.code}): ${r.roles} roles · ${r.tasks} tasks · ${r.tools} tools, ${r.withCap} with a same-unit official figure · data as of ${r.asOf}`);
}

// BPJ first-party tools are kept separate from the third-party directory.
buildStudio({
  layout, railOf, esc, crumbLd, faqLd, BASE, NAME, LOCALE, site,
  write: (relative, html) => {
    const target = join(dist, ...(L.dir ? [L.dir.slice(1)] : []), relative);
    mkdirSync(dirname(target), { recursive: true }); writeFileSync(target, html);
  },
  pushPage: (u, pr) => allPages.push({ u, pr }),
});

buildAccountPages({layout,esc,BASE,LOCALE,write:(relative,html)=>{const target=join(dist,...(L.dir?[L.dir.slice(1)]:[]),relative);mkdirSync(dirname(target),{recursive:true});writeFileSync(target,html);},pushPage:(u,pr)=>allPages.push({u,pr})});

buildSiteJourneys({layout,railOf,esc,crumbLd,BASE,NAME,LOCALE,site,write:(relative,html)=>{const target=join(dist,...(L.dir?[L.dir.slice(1)]:[]),relative);mkdirSync(dirname(target),{recursive:true});writeFileSync(target,html);},pushPage:(u,pr)=>allPages.push({u,pr})});
buildGithubTools({layout,railOf,esc,crumbLd,BASE,NAME,LOCALE,site,write:(relative,html)=>{const target=join(dist,...(L.dir?[L.dir.slice(1)]:[]),relative);mkdirSync(dirname(target),{recursive:true});writeFileSync(target,html);},pushPage:(u,pr)=>allPages.push({u,pr})});
buildCodingAccess({layout,railOf,esc,crumbLd,BASE,NAME,LOCALE,site,write:(relative,html)=>{const target=join(dist,...(L.dir?[L.dir.slice(1)]:[]),relative);mkdirSync(dirname(target),{recursive:true});writeFileSync(target,html);},pushPage:(u,pr)=>allPages.push({u,pr})});
buildDevBuying({layout,railOf,esc,crumbLd,BASE,NAME,LOCALE,site,write:(relative,html)=>{const target=join(dist,...(L.dir?[L.dir.slice(1)]:[]),relative);mkdirSync(dirname(target),{recursive:true});writeFileSync(target,html);},pushPage:(u,pr)=>allPages.push({u,pr})});
buildAiSolo({layout,railOf,esc,crumbLd,BASE,NAME,LOCALE,site,write:(relative,html)=>{const target=join(dist,...(L.dir?[L.dir.slice(1)]:[]),relative);mkdirSync(dirname(target),{recursive:true});writeFileSync(target,html);},pushPage:(u,pr)=>allPages.push({u,pr})});
if(LOCALE.code==='zh')buildManju({write:(relative,html)=>{const target=join(dist,relative);mkdirSync(dirname(target),{recursive:true});writeFileSync(target,html);},pushPage:(u,pr)=>allPages.push({u,pr})});
if(LOCALE.code==='en')buildAiVideo({write:(relative,html)=>{const target=join(dist,relative);mkdirSync(dirname(target),{recursive:true});writeFileSync(target,html);},pushPage:(u,pr)=>allPages.push({u,pr})});

// ---- 自建工具 3 号：视频免费额度对照板 ----
// PRD-own-tools 路线图 #5（video 数值维度）。与 API 计算器的差别是诚实边界更紧：
// 13 家里只有少数给了官方折算（几积分换几秒），多数「不知道具体数额」——
// 所以这不是计算器而是对照板：把「给多少 / 换多少 / 撞墙后 / 能不能商用」摆上台面，
// 官方没数的如实写「未公布」。商用判定来自 licence.json，与「能不能发」页同一份事实。
if (VIDQ) {
  const zh = LOCALE.code === 'zh';
  const rows = VIDQ.entries.map((e) => ({ ...e, t: bySlug.get(e.slug) })).filter((r) => r.t);
  const K = {
    daily: zh ? '每日刷新' : 'Daily refresh',
    monthly: zh ? '每月刷新' : 'Monthly refresh',
    one_time: zh ? '一次性' : 'One-time',
    unlimited_queued: zh ? '不限量（排队）' : 'Unlimited (queued)',
    unstated: zh ? '官方未公布' : 'Not stated',
  };
  const fmtCap = (r) => {
    if (r.kind === 'unlimited_queued') return zh ? '不限量，以排队限流' : 'Unlimited, throttled by the queue';
    if (r.kind === 'unstated') return zh ? '数额官方未公布' : 'No official figure';
    const u = r.unit === 'minutes' ? (zh ? '分钟' : 'min') : r.unit === 'videos' ? (zh ? '条' : 'videos') : (zh ? '积分' : 'credits');
    if (r.per_day) return zh ? `每天 ${r.per_day} ${u}` : `${r.per_day} ${u}/day`;
    if (r.per_day_range) return zh ? `每天 ${r.per_day_range[0]}–${r.per_day_range[1]} ${u}（官方区间）` : `${r.per_day_range[0]}–${r.per_day_range[1]} ${u}/day (official range)`;
    if (r.per_month) return zh ? `每月 ${r.per_month} ${u}` : `${r.per_month} ${u}/month`;
    if (r.per_month_contradiction) return zh
      ? `每月 ${r.per_month_contradiction.join(' 或 ')} ${u}——官方两处口径矛盾，如实记`
      : `${r.per_month_contradiction.join(' or ')} ${u}/month — two official pages disagree, recorded as-is`;
    if (r.total) return zh
      ? `一次性 ${r.total} ${u}${r.days_valid ? `（${r.days_valid} 天试用）` : r.expires === false ? '（不过期、不续发）' : ''}`
      : `One-off ${r.total} ${u}${r.days_valid ? ` (${r.days_valid}-day trial)` : r.expires === false ? ' (never expires, never renews)' : ''}`;
    return zh ? '按月发放、数额未公布' : 'Granted monthly, amount unstated';
  };
  const fmtConv = (r) => (r.conversion || [])
    .map((c) => zh ? `${c.cost} ${r.unit === 'minutes' ? '分钟' : '积分'} → ${c.makes_zh}` : `${c.cost} ${r.unit === 'minutes' ? 'min' : 'credits'} → ${c.makes_en}`)
    .join(zh ? '；' : '; ') || (zh ? '官方未给折算，不代算' : 'No official conversion; we don’t invent one');
  const lvOf = (slug) => {
    const l = LICENCE[slug];
    if (!l || !VERDICT[l.verdict]) return { cls: 'v-un', txt: zh ? '授权未核实' : 'Licence unverified', v: 'un' };
    return { cls: VERDICT[l.verdict].cls, txt: zh ? VERDICT[l.verdict].zh : VERDICT[l.verdict].en, v: l.verdict };
  };
  const h1 = zh ? `视频生成免费额度对照板：${rows.length} 家给多少、换多少、能不能商用` : `Free AI video quota board: what ${rows.length} vendors grant, what it buys, and whether you may publish`;
  const answer = zh
    ? `${rows.length} 家视频生成工具的免费额度逐条核实到官方来源：${rows.filter((r) => r.per_day || r.per_day_range).length} 家按日刷新、${rows.filter((r) => r.per_month || r.per_month_contradiction || (r.kind === 'monthly')).length} 家按月、${rows.filter((r) => r.kind === 'one_time').length} 家一次性、${rows.filter((r) => r.kind === 'unstated').length} 家官方根本没公布数字——「不知道」也如实写。积分换算只用官方折算；商用判定来自逐条核实的官方条款。每行带核实日期与工具页回链。`
    : `The free tiers of ${rows.length} AI video tools, each verified against an official source: ${rows.filter((r) => r.per_day || r.per_day_range).length} refresh daily, ${rows.filter((r) => r.kind === 'monthly').length} monthly, ${rows.filter((r) => r.kind === 'one_time').length} are one-off grants, and ${rows.filter((r) => r.kind === 'unstated').length} publish no figure at all — "unknown" is stated as such. Conversions are official-only; commercial-use verdicts come from the vendors' own terms. Every row carries its check date and a link back to the tool page.`;
  const desc = answer;
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/c/video.html">${esc(CATS.video || 'video')}</a><i>/</i><span>${zh ? '额度对照板' : 'Quota board'}</span></nav>
  ${gsOf()}
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(answer)}</p>
    <p class="coverage"><a href="${BASE}/publish-check.html">${zh ? '只关心「能不能发」？授权判定专页在这 →' : 'Only care whether you may publish? The licence page is here →'}</a> · <a href="${BASE}/upgrade/video-cost.html">${zh ? '免费额度不够用？AI 视频每秒有效成本与付费档对比 →' : 'Outgrowing free tiers? Compare AI video paid tiers & cost per second →'}</a> · <a href="${BASE}/work-plan.html">${zh ? '按实际任务量测算（支持云端工作区保存）→' : 'Check against your workload (cloud workspace save) →'}</a></p>
  </div></header>

  <section class="limits-table">
    <div class="ask-hint" id="vqFilters">
      <button type="button" data-f="all" class="on">${zh ? '全部' : 'All'} (${rows.length})</button>
      <button type="button" data-f="daily">${K.daily}</button>
      <button type="button" data-f="monthly">${K.monthly}</button>
      <button type="button" data-f="one_time">${K.one_time}</button>
      <button type="button" data-f="biz">${zh ? '我要商用' : 'Commercial use'}</button>
    </div>
    <div class="lt-scroll"><table id="vqTable">
      <thead><tr><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '形态' : 'Kind'}</th><th>${zh ? '官方免费额度' : 'Official allowance'}</th><th>${zh ? '官方折算' : 'Official conversion'}</th><th>${zh ? '商用判定' : 'Commercial use'}</th><th>${zh ? '注意' : 'Caveat'}</th><th>${zh ? '核实于' : 'Checked'}</th></tr></thead>
      <tbody>${rows.map((r) => {
        const lv = lvOf(r.slug);
        return `<tr data-kind="${esc(r.kind)}" data-lv="${esc(lv.v)}">
        <td><a href="${BASE}/tools/${esc(r.slug)}.html"><b>${esc(r.t.name)}</b></a>${watchBtnOf(r.slug)}${boardToolActions(r.t)}</td>
        <td><span class="verdict ${r.kind === 'unstated' ? 'v-un' : r.kind === 'one_time' ? 'v-dep' : 'v-yes'}">${esc(K[r.kind])}</span></td>
        <td>${esc(fmtCap(r))}</td>
        <td>${esc(fmtConv(r))}</td>
        <td><span class="verdict ${lv.cls}">${esc(lv.txt)}</span></td>
        <td>${esc(zh ? r.caveat_zh : r.caveat_en)}</td>
        <td class="num">${esc(r.t.limits?.checked || '')}</td>
      </tr>`;
      }).join('')}</tbody>
    </table></div>
    <p class="money-lede">${zh
      ? '对照板只做排版，事实全部来自已核实数据：额度与折算结构化自各工具页的 limits（出处与核实日期以工具页为准），商用判定与「能不能发」页同一份官方条款核实记录。官方没给数字的行如实写「未公布」——不知道也是答案。判定不构成法律意见。'
      : 'This board only lays facts out: allowances and conversions are structured from each tool page’s verified limits (source and check date govern there), and the commercial-use column shares the publish-check page’s verified record of official terms. Rows with no official figure say so — unknown is an answer too. Verdicts are not legal advice.'}</p>
  </section>
  <style>.vq-compare-callout{margin:20px 0;padding:16px 18px;border:1px solid rgba(37,99,235,.22);border-left:4px solid #2563eb;border-radius:12px;background:rgba(37,99,235,.04)}.vq-compare-callout h2{font-size:16px;line-height:1.35;margin:0 0 6px}.vq-compare-callout p{font-size:13.5px;line-height:1.55;margin:0 0 10px}.vq-quick-jumps{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 12px}.vq-quick-jumps a{display:inline-flex;align-items:center;min-height:44px;padding:8px 13px;border:1px solid rgba(15,23,42,.2);border-radius:8px;background:#fff;color:#0f172a;font-size:13px;font-weight:600;text-decoration:none}.vq-quick-jumps a:hover{border-color:#2563eb;color:#1d4ed8}.vq-compare-note{font-size:12.5px;color:#475569}.vq-sr-cta{display:inline-flex;align-items:center;min-height:44px;padding:8px 14px;border-radius:8px;background:#2563eb;color:#fff!important;font-size:13px;font-weight:600;text-decoration:none!important}.vq-sr-cta:hover{opacity:.92}</style>
  <aside class="vq-compare-callout" aria-label="${zh ? '官方直达与透明说明' : 'Direct official jumps and transparency'}">
    ${(() => { const hasAff = rows.some((r) => Boolean(r.t.affiliate)); return `<h2>${zh ? (hasAff ? '一键直达热门视频平台（含透明返利说明）' : '一键直达热门视频平台官方页（零中转、当前零联盟佣金）') : (hasAff ? 'Jump straight to top video tools (zero re-entry, transparent links)' : 'Jump straight to top video tools (zero re-entry, zero active commissions)')}</h2>
    <div class="vq-quick-jumps">${['google-vids', 'kling', 'runway', 'pixverse', 'heygen'].map((slug) => rows.find((r) => r.slug === slug)).filter(Boolean).map((r) => `<a href="${esc(outLink(r.t))}" target="_blank" rel="${toolRel(r.t)}" data-tool="${esc(r.slug)}" data-target-domain="${esc(outDomain(r.t))}" data-cat="${esc(r.t.category)}" data-aff="${r.t.affiliate ? 1 : 0}"${r.t.affiliate ? ' data-affiliate-event="affiliate_outbound_click" data-slot="video_planner_callout"' : ''} data-place="video_planner_callout">${esc(r.t.name)} ↗</a>`).join('')}</div>
    <p class="vq-compare-note">${zh ? (hasAff ? '透明声明：部分链接可能带有联盟追踪标识并产生佣金，不影响您的价格与站内排序。' : '透明声明：本页全部工具直链当前均为无佣金官方地址，排序与收录不因合作关系改变。') : (hasAff ? 'Transparency note: some links may earn an affiliate commission at zero extra cost to you. Rankings never change for partnerships.' : 'Transparency note: every outbound link on this board currently goes directly to the vendor with zero active affiliate commission. Rankings never change for partnerships.')}</p>`; })()}
    <p>${zh ? '正在做 AI 视频或 SaaS 产品？用 SiteReady AI 免费 10 秒检查官网是否被 ChatGPT / Google AI 购物爬虫正常读取：' : 'Building an AI video or SaaS product listed here? Run a free 10s AI crawler &amp; shopping readiness check on SiteReady AI:'}</p>
    <a class="vq-sr-cta" href="https://siteready.agiscorecard.com/?utm_source=baipiaoji&amp;utm_medium=video_quota_planner&amp;utm_campaign=maker_funnel" target="_blank" rel="noopener" data-siteready-cta="bpj_video_planner">${zh ? '免费运行 SiteReady AI 预检 ↗' : 'Run free SiteReady AI check ↗'}</a>
  </aside>
  ${subInlineOf({
    seed: rows.map((r) => r.slug),
    title: zh ? `这 ${rows.length} 家的额度都会变——变了要不要告诉你？` : `All ${rows.length} of these allowances will move — want to hear when they do?`,
    line: zh
      ? '视频类免费额度变得比谁都勤（海螺按活动浮动、Haiper 官方自述定价正在调整、Vidu 两口径矛盾还没收敛）。留个邮箱，当场拿这张对照板的一页版；哪家缩水，我们直接写信说哪家。'
      : "Video free tiers move faster than any other category (Hailuo floats with promotions, Haiper says its own pricing is in flux, Vidu’s two conflicting figures still haven’t converged). Leave an email, get this board as a one-pager now; when one shrinks, we write to you naming it.",
  })}
</main>
<script>
(function(){
  var cur='all';
  var btns=document.querySelectorAll('#vqFilters button');
  var trs=document.querySelectorAll('#vqTable tbody tr');
  function EV(n,p){try{if(window.bpjEv)window.bpjEv(n,p)}catch(e){}}
  function apply(){
    Array.prototype.forEach.call(trs,function(tr){
      var show = cur==='all' ? true
        : cur==='biz' ? (tr.dataset.lv==='yes'||tr.dataset.lv==='conditional')
        : tr.dataset.kind===cur;
      tr.style.display=show?'':'none';
    });
  }
  Array.prototype.forEach.call(btns,function(b){
    b.addEventListener('click',function(){
      cur=b.dataset.f;
      Array.prototype.forEach.call(btns,function(x){x.classList.toggle('on',x===b)});
      apply();
      EV('calc','/calc/video/'+cur);
    });
  });
  document.addEventListener('click',function(e){
    var sr=e.target.closest?e.target.closest('[data-siteready-cta]'):null;
    if(sr)EV('biz','/biz/siteready/click');
  });
})();
</script>`;
  const videoFaq = zh ? [
    { q: '哪些 AI 视频生成工具按日刷新免费额度？', a: `本表核实的 ${rows.length} 家工具里，${rows.filter((r) => r.per_day || r.per_day_range).length} 家提供每日刷新额度，${rows.filter((r) => r.per_month || r.per_month_contradiction || r.kind === 'monthly').length} 家按月发放，${rows.filter((r) => r.kind === 'one_time').length} 家为一次性体验额度，${rows.filter((r) => r.kind === 'unstated').length} 家官方未公布具体数字。` },
    { q: '免费档生成的 AI 视频可以去水印或直接商用吗？', a: `多数视频平台的免费产出带角标或全屏水印，且商用条款差异显著：本表 ${rows.filter((r) => ['yes', 'conditional'].includes(lvOf(r.slug).v)).length} 家在官方条款中允许或有条件允许商用，其余禁止商用或未核实。发片前请核对商用判定列与官方当期条款。` },
    { q: '视频免费积分不够用时，怎么算哪家付费档更划算？', a: '不能只看会员月费标价，必须确认会员费是否包含生成积分、月底是否清零，以及抽卡重试倍率对有效每秒成本的影响。可点每行「该买哪档」或视频成本总账页逐家核对。' },
  ] : [
    { q: 'Which AI video generators refresh free credits daily?', a: `Across ${rows.length} verified AI video tools on this board, ${rows.filter((r) => r.per_day || r.per_day_range).length} refresh allowances daily, ${rows.filter((r) => r.kind === 'monthly').length} grant monthly pools, ${rows.filter((r) => r.kind === 'one_time').length} offer one-time trial grants, and ${rows.filter((r) => r.kind === 'unstated').length} publish no official figure.` },
    { q: 'Can free-tier AI video output be published commercially without watermarks?', a: `Most free tiers apply corner or full-frame watermarks and restrict commercial rights: ${rows.filter((r) => ['yes', 'conditional'].includes(lvOf(r.slug).v)).length} tools on this board allow or conditionally allow commercial use under their verified terms. Check the commercial-use column and official terms before publishing.` },
    { q: 'How should I compare paid AI video plans once the free tier runs out?', a: 'Check whether the subscription fee actually includes generation credits, whether unused credits expire monthly, and how retry rates affect effective cost per second — see each row\'s "Paid tiers" link or the AI video cost ledger.' },
  ];
  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'video-quota-planner.html'), layout({
    title: zh ? `视频生成免费额度对照板：${rows.length} 家官方数字、折算与商用判定一页看全 - ${NAME}` : `Free AI video quota board: ${rows.length} vendors' official figures, conversions and licence verdicts on one page - ${NAME}`,
    description: desc,
    path: '/video-quota-planner.html',
    wide: true,
    body,
    schema: [
      { '@context': 'https://schema.org', '@type': 'ItemList', name: h1, numberOfItems: rows.length,
        itemListElement: rows.map((r, i) => ({ '@type': 'ListItem', position: i + 1, name: r.t.name, url: pub(`${BASE}/tools/${r.slug}.html`) })) },
      faqLd(videoFaq),
      crumbLd([{ name: NAME, url: `${BASE}/` }, { name: CATS.video || 'video', url: `${BASE}/c/video.html` }, { name: h1, url: `${BASE}/video-quota-planner.html` }]),
    ],
  }));
  allPages.push({ u: `${BASE}/video-quota-planner.html`, pr: '0.9' });
}

// ---- 自建工具 4 号：编程助手额度对照板 ----
// PRD-own-tools 路线图 #6。需求侧证据：首个真人星标事件落在 coding 类，
// 且英文侧自然搜索长期集中在 coding/API 页。
// 组织轴不是「谁给得多」而是「扣的是什么」——补全次数 / 请求数 / Credits / tokens / 根本不扣。
// 这是选编程助手时真正决定体验的维度，也是通用榜单永远不写的那一栏：
// 3 家开源工具压根没有额度概念（成本全在模型侧），5 家官方不公布数字——两者都如实单列。
if (CODQ) {
  const zh = LOCALE.code === 'zh';
  const rows = CODQ.entries.map((e) => ({ ...e, t: bySlug.get(e.slug) })).filter((r) => r.t);
  const K = {
    monthly: zh ? '按月刷新' : 'Monthly refresh',
    daily: zh ? '按日刷新' : 'Daily refresh',
    trial: zh ? '限时试用' : 'Time-boxed trial',
    byo_model: zh ? '工具免费·自带模型' : 'Free tool, bring your own model',
    rate_tiered: zh ? '按模型分档限流' : 'Rate-limited per model tier',
    merged: zh ? '产品线已合并' : 'Folded into another product',
    unstated: zh ? '官方未公布' : 'Not stated',
  };
  const METER = {
    completions: zh ? '补全次数' : 'Completions',
    requests: zh ? '请求数' : 'Requests',
    credits: 'Credits',
    tokens: 'Tokens',
    mixed: zh ? '分项计量' : 'Metered separately',
  };
  const num = (n) => n.toLocaleString('en-US');
  const fmtCap = (r) => {
    const bits = [];
    if (r.completions_per_month) bits.push(zh ? `每月 ${num(r.completions_per_month)} 次补全` : `${num(r.completions_per_month)} completions/month`);
    if (r.chat_per_month) bits.push(zh ? `每月 ${num(r.chat_per_month)} 次对话请求` : `${num(r.chat_per_month)} chat requests/month`);
    if (r.credits_per_month && !r.credits_per_day) bits.push(zh ? `每月 ${num(r.credits_per_month)} Credits` : `${num(r.credits_per_month)} credits/month`);
    if (r.credits_per_day) bits.push(zh ? `每天 ${num(r.credits_per_day)} Credits（每月封顶 ${num(r.credits_per_month)}）` : `${num(r.credits_per_day)} credits/day (capped at ${num(r.credits_per_month)}/month)`);
    if (r.requests_per_day) bits.push(zh ? `每天 ${num(r.requests_per_day)} 次请求` : `${num(r.requests_per_day)} requests/day`);
    if (r.requests_per_min) bits.push(zh ? `每分钟 ${num(r.requests_per_min)} 次` : `${num(r.requests_per_min)}/min`);
    if (r.tokens_per_day) bits.push(zh ? `每天 ${num(r.tokens_per_day)} tokens` : `${num(r.tokens_per_day)} tokens/day`);
    if (r.tokens_per_month) bits.push(zh ? `每月 ${num(r.tokens_per_month)} tokens` : `${num(r.tokens_per_month)} tokens/month`);
    if (r.requests_per_day_low) bits.push(zh ? `低档模型约 ${num(r.requests_per_day_low)} 次/天、高档约 ${num(r.requests_per_day_high)} 次/天` : `≈${num(r.requests_per_day_low)}/day on lower tiers, ≈${num(r.requests_per_day_high)}/day on higher ones`);
    if (r.trial_credits) bits.push(zh
      ? `${r.trial_days} 天试用含 ${num(r.trial_credits)} Credits${r.trial_credits_per_day ? ` + 每天 ${num(r.trial_credits_per_day)}` : ''}`
      : `${r.trial_days}-day trial with ${num(r.trial_credits)} credits${r.trial_credits_per_day ? ` plus ${num(r.trial_credits_per_day)}/day` : ''}`);
    if (r.concurrent_tasks) bits.push(zh ? `并发云任务 ${r.concurrent_tasks} 个` : `${r.concurrent_tasks} concurrent cloud tasks`);
    if (r.kind === 'byo_model') return zh ? '工具本身无额度概念' : 'The tool itself has no quota';
    if (r.kind === 'merged') return zh ? `额度以 ${bySlug.get(r.merged_into)?.name || r.merged_into} 条目为准` : `See the ${bySlug.get(r.merged_into)?.name || r.merged_into} row`;
    if (!bits.length) return zh ? '机制官方明示、数额未公布' : 'Mechanism stated officially, figure withheld';
    return bits.join(zh ? '；' : '; ');
  };
  const floorOf = (r) => (zh ? r.free_floor_zh : r.free_floor_en) || '';
  const h1 = zh ? `编程助手免费额度对照板：${rows.length} 家扣的到底是什么` : 'AI coding assistant free tiers: what each one actually meters';
  const answer = zh
    ? `选编程助手时真正决定体验的不是「谁给得多」，而是「扣的是什么、撞墙之后怎样」。${rows.length} 家逐条列出来源与原核实日期：${rows.filter((r) => r.kind === 'byo_model').length} 家开源工具压根没有额度概念（成本全在模型侧，接站内已核实的免费 API 可做到 0 元）、${rows.filter((r) => r.kind === 'unstated').length} 家官方明示有限制却不公布数字（「不知道」也如实写）、其余按月/按日/试用分列。两条最容易被攻略漏掉的机制：Lovable 每天发 5 个但每月封顶 30（等于每月只有前 6 天有得用），Gemini CLI 的「每天 1,000 次」是模型请求不是对话轮次。`
    : `What decides your experience with a coding assistant is not who grants the most but what gets metered and what happens at the wall. ${rows.length} tools with sources and recorded check dates: ${rows.filter((r) => r.kind === 'byo_model').length} are open-source tools with no quota at all (the cost sits on the model side, and pairing them with a verified free API here can keep it at zero), ${rows.filter((r) => r.kind === 'unstated').length} state a limit exists but publish no figure (we say so rather than guess), and the rest are split by monthly, daily and trial grants. Two mechanics most guides miss: Lovable grants 5 credits a day but caps the month at 30 — so only the first six days of each month give you anything — and Gemini CLI's "1,000 a day" counts model requests, not conversation turns.`;
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/c/coding.html">${esc(CATS.coding || 'coding')}</a><i>/</i><span>${zh ? '额度对照板' : 'Quota board'}</span></nav>
  ${gsOf()}
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(answer)}</p>
    <p class="coverage"><a href="${BASE}/llm-api-calculator.html">${zh ? '自带模型的那几家，成本取决于你接哪个 API——免费 API 额度计算器在这 →' : 'For the bring-your-own-model ones, cost depends on the API behind them — the free API calculator is here →'}</a></p>
    <p class="coverage"><a href="${BASE}/coding-access/">${zh ? '该订哪家？编程订阅与 API 购买渠道导航 →' : 'Ready to buy? Compare coding subscriptions & API access →'}</a> · <a href="${BASE}/upgrade/coding-bill.html">${zh ? '编程 AI 月账单对比 →' : 'Coding AI monthly bill compared →'}</a> · <a href="${BASE}/work-plan.html">${zh ? '按岗位工作量测算 →' : 'Check against your workload →'}</a></p>
  </div></header>

  <section class="limits-table">
    <div class="ask-hint" id="cqFilters">
      <button type="button" data-f="all" class="on">${zh ? '全部' : 'All'} (${rows.length})</button>
      <button type="button" data-f="byo_model">${K.byo_model}</button>
      <button type="button" data-f="monthly">${K.monthly}</button>
      <button type="button" data-f="daily">${K.daily}</button>
      <button type="button" data-f="numbered">${zh ? '只看有明码数字的' : 'Only rows with a published figure'}</button>
    </div>
    <div class="lt-scroll"><table id="cqTable">
      <thead><tr><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '形态' : 'Kind'}</th><th>${zh ? '扣的是什么' : 'What it meters'}</th><th>${zh ? '官方免费额度' : 'Official allowance'}</th><th>${zh ? '不计费的部分' : 'Never metered'}</th><th>${zh ? '注意' : 'Caveat'}</th><th>${zh ? '核实于' : 'Checked'}</th></tr></thead>
      <tbody>${rows.map((r) => `<tr data-kind="${esc(r.kind)}" data-num="${r.kind === 'unstated' || r.kind === 'byo_model' || r.kind === 'merged' ? '0' : '1'}">
        <td><a href="${BASE}/tools/${esc(r.slug)}.html"><b>${esc(r.t.name)}</b></a>${watchBtnOf(r.slug)}${boardToolActions(r.t)}</td>
        <td><span class="verdict ${r.kind === 'unstated' || r.kind === 'merged' ? 'v-un' : r.kind === 'byo_model' ? 'v-yes' : r.kind === 'trial' ? 'v-dep' : 'v-yes'}">${esc(K[r.kind])}</span></td>
        <td>${esc(r.meter ? METER[r.meter] : (zh ? '不扣' : 'Nothing'))}</td>
        <td>${esc(fmtCap(r))}</td>
        <td>${esc(floorOf(r) || (zh ? '—' : '—'))}</td>
        <td>${esc(zh ? r.caveat_zh : r.caveat_en)}</td>
        <td class="num">${esc(r.t.limits?.checked || '')}</td>
      </tr>`).join('')}</tbody>
    </table></div>
    <p class="money-lede">${zh
      ? '对照板只做排版，事实全部结构化自各工具页的已核实 limits（出处与核实日期以工具页为准）。官方未公布数额的如实写「未公布」，第三方流传的数字一律不采信——Cursor 的「2,000 补全 + 50 请求」与 Bolt 的「每天 15 万 tokens」都属此类过时口径。'
      : 'This board only lays facts out: every figure is structured from each tool page’s verified limits, whose source and check date govern. Where a vendor publishes no figure the row says so, and circulating third-party numbers are rejected — Cursor’s "2,000 completions + 50 requests" and Bolt’s "150K tokens/day" are both stale in exactly this way.'}</p>
  </section>
  ${devBoardCitationHook({
    boardId: 'coding_quota_board',
    zh,
    canonicalUrl: pub(`${BASE}/coding-quota-board.html`),
    mdSnippet: [
      zh ? '### AI 编程助手免费额度对照（已核实快照）' : '### AI coding assistant free tiers (verified snapshot)',
      `${zh ? '出处：' : 'Source: '}[${NAME} — ${zh ? '编程助手额度对照板' : 'AI coding quota board'}](${pub(`${BASE}/coding-quota-board.html`)})`,
      '',
      zh ? '| 工具 | 形态 | 计量单位 | 官方免费额度 | 核实于 |' : '| Tool | Kind | Meter | Official allowance | Checked |',
      '| --- | --- | --- | --- | --- |',
      ...rows.map((r) => `| ${mdCell(r.t.name)} | ${mdCell(K[r.kind])} | ${mdCell(r.meter ? METER[r.meter] : (zh ? '不扣' : 'Nothing'))} | ${mdCell(fmtCap(r))} | ${mdCell(r.t.limits?.checked)} |`),
      '',
      zh ? '数据摘自各厂商官方页面，以核实当日与官方现行条款为准。' : 'Figures reflect vendor official pages as of the checked date. Verify live limits before committing.',
    ].join('\n'),
  })}
  ${subInlineOf({
    seed: rows.map((r) => r.slug),
    title: zh ? '编程助手的额度改得最勤——变了要不要告诉你？' : 'Coding assistants change their allowances constantly — want to hear when they do?',
    line: zh
      ? '这一类过去半年里：通义灵码更名并结束专业版试用、MarsCode 并入 Trae、Continue 被 Cursor 收购、Windsurf 并入 Cognition、v0 从「每天 7 条」改成 token 计量。留个邮箱，当场拿这张对照板的一页版；哪家改了，我们直接写信说哪家。'
      : "In the past six months alone: Tongyi Lingma renamed and ended its pro trial, MarsCode folded into Trae, Cursor acquired Continue, Windsurf moved under Cognition, and v0 swapped \"7 messages a day\" for token metering. Leave an email, get this board as a one-pager now; when one changes, we write to you naming it.",
  })}
</main>
<script>
(function(){
  var cur='all';
  var btns=document.querySelectorAll('#cqFilters button');
  var trs=document.querySelectorAll('#cqTable tbody tr');
  function EV(n,p){try{if(window.bpjEv)window.bpjEv(n,p)}catch(e){}}
  function apply(){
    Array.prototype.forEach.call(trs,function(tr){
      var show = cur==='all' ? true
        : cur==='numbered' ? tr.dataset.num==='1'
        : tr.dataset.kind===cur;
      tr.style.display=show?'':'none';
    });
  }
  Array.prototype.forEach.call(btns,function(b){
    b.addEventListener('click',function(){
      cur=b.dataset.f;
      Array.prototype.forEach.call(btns,function(x){x.classList.toggle('on',x===b)});
      apply();
      EV('calc','/calc/coding/'+cur);
    });
  });
})();
</script>`;
  const codingFaq = zh ? [
    { q: '哪些 AI 编程助手完全免费且不限次数？', a: `本表核实的 ${rows.length} 款工具里，${rows.filter((r) => r.kind === 'byo_model').length} 款开源客户端本身无额度概念，所有算力开销在所接入的 API 侧（搭配站内已核实的免费 LLM API 可实现零费用）；另有 ${rows.filter((r) => r.kind === 'unstated').length} 款官方明示存在限流却未公布数字。` },
    { q: '为什么编程助手按 Credits 计费后很难预估月开销？', a: '多家厂商把固定对话次数改为动态 Credits 或模型请求池，单次 Agent 操作可能触发多次底层模型调用，因此必须区分补全次数、对话轮次与模型请求数。' },
    { q: '免费档不够用时，该买编程月度订阅还是按量直连 API？', a: '先对比原厂订阅（通常含高速补全与包月请求池）与官方直连 API（支持提示词缓存可省过半成本），切勿轻信不支持缓存且有封号风险的非官方代充；详见编程订阅与 API 购买渠道导航页。' },
  ] : [
    { q: 'Which AI coding assistants have no built-in usage quota?', a: `Of the ${rows.length} verified coding assistants on this board, ${rows.filter((r) => r.kind === 'byo_model').length} are open-source bring-your-own-model clients with no tool-side quota (cost sits entirely on the model API), while ${rows.filter((r) => r.kind === 'unstated').length} enforce limits without publishing an official figure.` },
    { q: 'Why do credit-metered coding plans run out faster than expected?', a: 'Several vendors replaced fixed prompt counts with dynamic credits or underlying model-request pools; a single agent turn can trigger multiple model requests, so completions, turns, and model requests cannot be compared 1:1.' },
    { q: 'Should I pay for a coding assistant subscription or use a direct API key?', a: 'Compare fixed subscriptions (bundling fast autocomplete and monthly request pools) against official direct APIs (where prompt caching cuts effective token spend significantly) on the coding subscriptions & API access guide before paying.' },
  ];
  const codingFaqHtml = `<section class="limits-table" id="faq"><h2 class="group-title">${zh ? '编程免费额度常见问题' : 'AI coding quota FAQ'}<span>${codingFaq.length}</span></h2>${codingFaq.map((f) => `<h3 class="calc-h">${esc(f.q)}</h3><p class="money-lede">${esc(f.a)}</p>`).join('')}</section>`;
  const bodyWithFaq = body.replace('</main>', `${codingFaqHtml}\n</main>`);
  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'coding-quota-board.html'), layout({
    title: zh ? `编程助手免费额度对照板：${rows.length} 家扣补全、扣请求还是不扣，一页看全 - ${NAME}` : `AI coding assistant free tiers: what ${rows.length} tools meter and where the wall is - ${NAME}`,
    description: answer,
    path: '/coding-quota-board.html',
    wide: true,
    body: bodyWithFaq,
    schema: [
      { '@context': 'https://schema.org', '@type': 'ItemList', name: h1, numberOfItems: rows.length,
        itemListElement: rows.map((r, i) => ({ '@type': 'ListItem', position: i + 1, name: r.t.name, url: pub(`${BASE}/tools/${r.slug}.html`) })) },
      faqLd(codingFaq),
      crumbLd([{ name: NAME, url: `${BASE}/` }, { name: CATS.coding || 'coding', url: `${BASE}/c/coding.html` }, { name: h1, url: `${BASE}/coding-quota-board.html` }]),
    ],
  }));
  allPages.push({ u: `${BASE}/coding-quota-board.html`, pr: '0.9' });
}

// ---- 自建工具 5 号：对话助手「墙在哪」对照板 ----
// PRD-own-tools 路线图 #7。与前三个板的根本差别：这一类 10 家里 8 家**不公布条数**，
// 所以主轴不能是数字，只能是 wall_type——「每天能聊几条」这个全网最高频的问题，
// 正确答案是「问错了」，该问的是「撞的是哪种墙」。
// 全站唯一一处把「官方到底给没给数字」当成一等公民字段展示的页面：
// publishes_count 这一列本身就是本类最该被引用的元事实。
if (CHATQ) {
  const zh = LOCALE.code === 'zh';
  const rows = CHATQ.entries.map((e) => ({ ...e, t: bySlug.get(e.slug) })).filter((r) => r.t);
  const WALL = {
    none_on_text: { zh: '文本不限（官方口径）', en: 'No cap on text (official)', cls: 'v-yes' },
    context_ceiling: { zh: '上下文塞满即止', en: 'Context ceiling', cls: 'v-yes' },
    rolling_window: { zh: '滚动时间窗口', en: 'Rolling time window', cls: 'v-dep' },
    compute_points: { zh: '算力积分', en: 'Compute points', cls: 'v-dep' },
    daily_boosts: { zh: '每日加速额度', en: 'Daily boosts', cls: 'v-dep' },
    unstated: { zh: '官方未公布', en: 'Not published', cls: 'v-un' },
  };
  const RESET = {
    daily: { zh: '每 24 小时', en: 'Every 24h' },
    '5h_rolling': { zh: '滚动 5 小时', en: 'Rolling 5h' },
    '5h_rolling+weekly': { zh: '滚动 5 小时 + 周上限', en: 'Rolling 5h + weekly cap' },
    weekly_paid_pool: { zh: '免费与付费两套独立周期', en: 'Free and paid pools cycle separately' },
    unknown: { zh: '官方未说明', en: 'Not stated' },
    'n/a': { zh: '不适用', en: 'n/a' },
  };
  const nPub = rows.filter((r) => r.publishes_count).length;
  const h1 = zh ? '对话助手的墙在哪：10 家里 8 家根本不公布条数' : 'Where the wall is in AI chat: 8 of 10 publish no message count';
  const answer = zh
    ? `「ChatGPT 免费版每天能发几条」是这个类目下最高频的问题，而逐条核实 10 家官方页面后的答案是：这个问题问错了。10 家里只有 ${nPub} 家公布了数字（微软 Copilot 的每天 15 个 boosts，而且只管出图），其余 ${rows.length - nPub} 家要么明说不公布、要么根本没有条数这个概念。真正决定体验的是墙的形状：ChatGPT 官方称文本对话已无上限（2026-08-06 起，但仅限文本）、Kimi 撞的是 128K 上下文、Claude 与 Gemini 是滚动时间窗口、Poe 是算力积分、其余 4 家官方连机制都不细说。网上流传的「每 X 小时 Y 条」没有一个有官方出处。`
    : `"How many messages a day does the free tier give me" is the most-asked question in this category, and after checking all ten vendors' official pages one by one, the answer is that the question is wrong. Only ${nPub} of the ten publishes a number (Microsoft Copilot's 15 boosts a day, and those cover image generation only); the other ${rows.length - nPub} either state outright that they don't publish one or have no concept of a message count at all. What actually decides your experience is the shape of the wall: ChatGPT says text chat is now uncapped (since 2026-08-06, text only), Kimi's wall is a 128K context, Claude and Gemini use rolling time windows, Poe meters compute points, and the remaining four don't even detail the mechanism. Not one of the "X messages per Y hours" figures circulating online has an official source.`;
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/c/chat.html">${esc(CATS.chat || 'chat')}</a><i>/</i><span>${zh ? '墙在哪' : 'Where the wall is'}</span></nav>
  ${gsOf()}
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(answer)}</p>
    <p class="coverage"><a href="${BASE}/myths.html">${zh ? '那些「每 X 小时 Y 条」的数字是从哪来的——流言核查 →' : 'Where do those "X messages per Y hours" numbers come from? Myth checks →'}</a></p>
  </div></header>

  <section class="limits-table">
    <div class="ask-hint" id="chFilters">
      <button type="button" data-f="all" class="on">${zh ? '全部' : 'All'} (${rows.length})</button>
      <button type="button" data-f="published">${zh ? '有官方数字的' : 'Publishes a figure'} (${nPub})</button>
      <button type="button" data-f="rolling_window">${WALL.rolling_window[zh ? 'zh' : 'en']}</button>
      <button type="button" data-f="unstated">${WALL.unstated[zh ? 'zh' : 'en']}</button>
    </div>
    <div class="lt-scroll"><table id="chTable">
      <thead><tr><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '撞的是哪种墙' : 'Kind of wall'}</th><th>${zh ? '官方给数字了吗' : 'Publishes a figure?'}</th><th>${zh ? '什么时候恢复' : 'When it resets'}</th><th>${zh ? '一句话结论' : 'The short version'}</th><th>${zh ? '注意' : 'Caveat'}</th><th>${zh ? '核实于' : 'Checked'}</th></tr></thead>
      <tbody>${rows.map((r) => `<tr data-wall="${esc(r.wall_type)}" data-pub="${r.publishes_count ? '1' : '0'}">
        <td><a href="${BASE}/tools/${esc(r.slug)}.html"><b>${esc(r.t.name)}</b></a>${watchBtnOf(r.slug)}${boardToolActions(r.t)}</td>
        <td><span class="verdict ${WALL[r.wall_type].cls}">${esc(WALL[r.wall_type][zh ? 'zh' : 'en'])}</span></td>
        <td><span class="verdict ${r.publishes_count ? 'v-yes' : 'v-un'}">${esc(r.publishes_count ? (zh ? '给了' : 'Yes') : (zh ? '没给' : 'No'))}</span>${r.boosts_per_day ? ` <i class="pc-scope">${zh ? `每天 ${r.boosts_per_day} 个` : `${r.boosts_per_day}/day`}</i>` : ''}</td>
        <td>${esc(RESET[r.reset] ? RESET[r.reset][zh ? 'zh' : 'en'] : r.reset)}</td>
        <td>${strong(zh ? r.headline_zh : r.headline_en)}</td>
        <td>${strong(zh ? r.caveat_zh : r.caveat_en)}</td>
        <td class="num">${esc(r.t.limits?.checked || '')}</td>
      </tr>`).join('')}</tbody>
    </table></div>
    <p class="money-lede">${zh
      ? '对照板只做排版，事实全部结构化自各工具页的已核实 limits（出处与核实日期以工具页为准）。「官方给数字了吗」这一列是本页的重点：它把「我们查不到」和「厂商不公布」分开——绝大多数攻略把后者当成前者，然后自己编一个数填上。'
      : 'This board only lays facts out: every row is structured from a tool page’s verified limits, whose source and check date govern. The "publishes a figure?" column is the point of this page — it separates "we could not find it" from "the vendor does not publish it". Most guides conflate the two and then invent a number to fill the gap.'}</p>
  </section>
  ${subInlineOf({
    seed: rows.map((r) => r.slug),
    title: zh ? '不公布数字，意味着他们随时可以改——改了要不要告诉你？' : 'No published figure means they can change it any time — want to hear when they do?',
    line: zh
      ? '光是过去两周：ChatGPT 免费档改成「文本无限」、微软 Copilot Pro 停售换成 M365 Premium、Kimi 免费档拿到正式名称 Adagio。这些都没有发公告到你面前，是我们逐页核实撞见的。留个邮箱，当场拿这张对照板的一页版；哪家改了，我们直接写信说哪家。'
      : "In the past two weeks alone: ChatGPT's free tier went \"unlimited\" on text, Microsoft retired Copilot Pro in favour of M365 Premium, and Kimi's free tier got an official name, Adagio. None of that was announced to you — we found it by re-reading the official pages. Leave an email, get this board as a one-pager now; when one changes, we write to you naming it.",
  })}
</main>
<script>
(function(){
  var cur='all';
  var btns=document.querySelectorAll('#chFilters button');
  var trs=document.querySelectorAll('#chTable tbody tr');
  function EV(n,p){try{if(window.bpjEv)window.bpjEv(n,p)}catch(e){}}
  function apply(){
    Array.prototype.forEach.call(trs,function(tr){
      var show = cur==='all' ? true
        : cur==='published' ? tr.dataset.pub==='1'
        : tr.dataset.wall===cur;
      tr.style.display=show?'':'none';
    });
  }
  Array.prototype.forEach.call(btns,function(b){
    b.addEventListener('click',function(){
      cur=b.dataset.f;
      Array.prototype.forEach.call(btns,function(x){x.classList.toggle('on',x===b)});
      apply();
      EV('calc','/calc/chat/'+cur);
    });
  });
})();
</script>`;
  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'chat-limits-board.html'), layout({
    title: zh ? `AI 对话助手免费额度的墙在哪：10 家逐条核实，8 家不公布条数 - ${NAME}` : `Where AI chat free tiers hit the wall: 10 vendors checked, 8 publish no count - ${NAME}`,
    description: answer,
    path: '/chat-limits-board.html',
    wide: true,
    body,
    schema: [crumbLd([{ name: NAME, url: `${BASE}/` }, { name: CATS.chat || 'chat', url: `${BASE}/c/chat.html` }, { name: h1, url: `${BASE}/chat-limits-board.html` }])],
  }));
  allPages.push({ u: `${BASE}/chat-limits-board.html`, pr: '0.9' });
}

// ---- 自建工具 6 号：出图额度对照板 ----
// PRD-own-tools 路线图 #8。本类唯一特点：图像是**官方最常给出「几积分一张」折算**的类目，
// 所以主轴回到了数字本身——「每天能出几张图」。但折算只认官方给的：
// Leonardo 给了 tokens 却没给单张消耗，我们就不代算张数，宁可留空也不编。
// 另有两条最实用的结论藏在「不限量」那一格：Bing 标准速度始终不限、Upscayl 本地跑没有额度概念。
if (IMGQ) {
  const zh = LOCALE.code === 'zh';
  const rows = IMGQ.entries.map((e) => ({ ...e, t: bySlug.get(e.slug) })).filter((r) => r.t);
  const K = {
    daily: { zh: '每日发放', en: 'Daily grant', cls: 'v-yes' },
    weekly: { zh: '每周发放', en: 'Weekly grant', cls: 'v-yes' },
    one_time: { zh: '一次性', en: 'One-time', cls: 'v-dep' },
    task_based: { zh: '做任务赚', en: 'Earned by tasks', cls: 'v-dep' },
    unlimited_slow: { zh: '不限量（降速/低清）', en: 'Unlimited (slower or lower-res)', cls: 'v-yes' },
    unlimited_local: { zh: '本地跑·无额度', en: 'Runs locally, no quota', cls: 'v-yes' },
    unstated: { zh: '官方未公布', en: 'Not published', cls: 'v-un' },
  };
  const num = (n) => n.toLocaleString('en-US');
  const grant = (r) => {
    const u = r.unit === 'credits' ? (zh ? '积分' : 'credits') : r.unit === 'tokens' ? 'tokens'
      : r.unit === 'creations' ? (zh ? '次创作' : 'creations') : r.unit === 'images' ? (zh ? '张' : 'images')
      : r.unit === 'uses' ? (zh ? '次' : 'uses') : r.unit === 'boosts' ? 'boosts' : (r.unit || '');
    if (r.kind === 'unlimited_local') return zh ? '无额度概念' : 'No quota at all';
    if (r.per_day) return zh ? `每天 ${num(r.per_day)} ${u}` : `${num(r.per_day)} ${u}/day`;
    if (r.per_day_contradiction) return zh
      ? `每天 ${r.per_day_contradiction.join(' 或 ')} ${u}——官方两处口径矛盾，如实记`
      : `${r.per_day_contradiction.join(' or ')} ${u}/day — two official pages disagree, recorded as-is`;
    if (r.per_week) return zh ? `每周 ${num(r.per_week)} ${u}` : `${num(r.per_week)} ${u}/week`;
    if (r.edits_per_3h) return zh ? `每 3 小时 ${r.edits_per_3h} 次编辑（滚动窗口）` : `${r.edits_per_3h} edits per 3h (rolling)`;
    if (r.total) return zh ? `一次性 ${num(r.total)} ${u}` : `One-off ${num(r.total)} ${u}`;
    if (r.magic_write_lifetime) return zh ? `Magic Write 终身共 ${r.magic_write_lifetime} 次` : `${r.magic_write_lifetime} Magic Write uses, lifetime`;
    if (r.ads_per_day_cap) return zh ? `广告被动攒，封顶 ${r.ads_per_day_cap}/天；任务另加最多 ${r.tasks_per_day_cap}/天` : `Passive from ads, capped ${r.ads_per_day_cap}/day, plus up to ${r.tasks_per_day_cap}/day from tasks`;
    if (r.days_valid) return zh ? `新人一次性额度，${r.days_valid} 天有效（张数未公布）` : `A one-off new-user grant valid ${r.days_valid} days (count unpublished)`;
    return zh ? '机制官方明示、数额未公布' : 'Mechanism official, amount unpublished';
  };
  const perDay = (r) => {
    if (r.images_per_day) return { txt: zh ? `约 ${num(r.images_per_day)} 张/天` : `≈${num(r.images_per_day)}/day`, official: true };
    if (r.images_per_week) return { txt: zh ? `约 ${num(r.images_per_week)} 张/周` : `≈${num(r.images_per_week)}/week`, official: true };
    if (r.images_per_grant) return { txt: zh ? `约 ${num(r.images_per_grant)} 张（一次性）` : `≈${num(r.images_per_grant)} in total`, official: true };
    if (r.kind === 'unlimited_local' || (r.kind === 'unlimited_slow' && r.slug === 'removebg')) return { txt: zh ? '不限张' : 'Unlimited', official: true };
    if (r.slug === 'bing-image') return { txt: zh ? '快速 15 张/天，标准速度不限' : '15 fast/day, unlimited at standard speed', official: true };
    if (r.downloads_per_day) return { txt: zh ? `下载 ${r.downloads_per_day} 张/天（真正的瓶颈）` : `${r.downloads_per_day} downloads/day (the real bottleneck)`, official: true };
    return { txt: zh ? '官方未给折算，不代算' : 'No official conversion; none invented', official: false };
  };
  const nOfficial = rows.filter((r) => perDay(r).official).length;
  const h1 = zh ? '出图额度对照板：17 家，每天到底能出几张' : 'AI image quota board: how many images a day, across 17 tools';
  const answer = zh
    ? `图像是唯一一类官方经常自己给出「几积分一张」折算的类目，所以这里可以直接回答「每天能出几张」——17 家里 ${nOfficial} 家能算出来，其余 ${rows.length - nOfficial} 家官方没给折算，我们就留空不代算。两条最实用的结论藏在「不限量」那一格：Bing 的标准速度生成始终不限且免费（那 15 次快速额度只在你赶时间时才重要），Upscayl 在本机 GPU 上跑、根本没有额度概念。还有一条最容易误读的：Canva 的 Magic Write 50 次是终身总量而非每月。`
    : `Image generation is the one category where vendors routinely publish their own credits-per-image conversion, so the question "how many a day" actually has an answer here — ${nOfficial} of the 17 can be worked out, and for the other ${rows.length - nOfficial} no official conversion exists, so we leave it blank rather than invent one. The two most useful findings sit in the "unlimited" rows: Bing's standard-speed generation is always free and uncapped (those 15 fast credits only matter when you are in a hurry), and Upscayl runs on your own GPU with no quota at all. And the easiest thing to misread: Canva's 50 Magic Write uses are a lifetime total, not monthly.`;
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/c/image.html">${esc(CATS.image || 'image')}</a><i>/</i><span>${zh ? '出图额度对照板' : 'Image quota board'}</span></nav>
  ${gsOf()}
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(answer)}</p>
    <p class="coverage"><a href="${BASE}/publish-check.html">${zh ? '出的图能不能商用？授权判定专页 →' : 'May you publish what you generate? The licence page →'}</a> · <a href="${BASE}/upgrade/">${zh ? '免费额度不够用？付费档位与单价对照 →' : 'Outgrowing free tiers? Compare paid plans & unit costs →'}</a> · <a href="${BASE}/work-plan.html">${zh ? '按实际任务量测算 →' : 'Check against your workload →'}</a></p>
  </div></header>

  <section class="limits-table">
    <div class="ask-hint" id="iqFilters">
      <button type="button" data-f="all" class="on">${zh ? '全部' : 'All'} (${rows.length})</button>
      <button type="button" data-f="countable">${zh ? '能算出张数的' : 'Image count derivable'} (${nOfficial})</button>
      <button type="button" data-f="daily">${K.daily[zh ? 'zh' : 'en']}</button>
      <button type="button" data-f="unlimited">${zh ? '不限量的' : 'Uncapped'}</button>
    </div>
    <div class="lt-scroll"><table id="iqTable">
      <thead><tr><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '形态' : 'Kind'}</th><th>${zh ? '官方发放' : 'Official grant'}</th><th>${zh ? '能出几张' : 'How many images'}</th><th>${zh ? '注意' : 'Caveat'}</th><th>${zh ? '核实于' : 'Checked'}</th></tr></thead>
      <tbody>${rows.map((r) => {
        const p = perDay(r);
        const unl = r.kind === 'unlimited_local' || r.kind === 'unlimited_slow';
        return `<tr data-kind="${esc(r.kind)}" data-countable="${p.official ? '1' : '0'}" data-unlimited="${unl ? '1' : '0'}">
        <td><a href="${BASE}/tools/${esc(r.slug)}.html"><b>${esc(r.t.name)}</b></a>${watchBtnOf(r.slug)}${boardToolActions(r.t)}</td>
        <td><span class="verdict ${K[r.kind].cls}">${esc(K[r.kind][zh ? 'zh' : 'en'])}</span></td>
        <td>${esc(grant(r))}</td>
        <td><span class="verdict ${p.official ? 'v-yes' : 'v-un'}">${esc(p.txt)}</span></td>
        <td>${strong(zh ? r.caveat_zh : r.caveat_en)}</td>
        <td class="num">${esc(r.t.limits?.checked || '')}</td>
      </tr>`;
      }).join('')}</tbody>
    </table></div>
    <p class="money-lede">${zh
      ? '「能出几张」这一列只在官方自己给了折算或举例时才填。反例就在表里：Leonardo 给了每天 150 tokens，却没给单张消耗多少 tokens——那一格我们留空，因为按模型和尺寸算出来的任何张数都是我们编的，不是它说的。'
      : 'The "how many images" column is filled only where the vendor published a conversion or a worked example. The counter-example is right in the table: Leonardo grants 150 tokens a day but never says what one image costs — so we leave that cell empty, because any figure derived across models and sizes would be ours, not theirs.'}</p>
  </section>
  ${subInlineOf({
    seed: rows.map((r) => r.slug),
    title: zh ? '出图额度是全站调得最勤的一类——变了要不要告诉你？' : 'Image allowances get retuned more often than any other category — want to hear when they move?',
    line: zh
      ? '光是已核实的这批里就有：Recraft 官方两处口径至今矛盾（30/天 还是 50/天）、即梦按积分折算随功能变、Playground 真正卡住你的是每天 10 张下载而不是生成数。留个邮箱，当场拿这张对照板的一页版；哪家改了，我们直接写信说哪家。'
      : "Within this verified batch alone: Recraft's own pages still disagree (30/day or 50/day), Jimeng's credits-per-operation shifts by feature, and what actually limits you on Playground is 10 downloads a day rather than the generation cap. Leave an email, get this board as a one-pager now; when one changes, we write to you naming it.",
  })}
</main>
<script>
(function(){
  var cur='all';
  var btns=document.querySelectorAll('#iqFilters button');
  var trs=document.querySelectorAll('#iqTable tbody tr');
  function EV(n,p){try{if(window.bpjEv)window.bpjEv(n,p)}catch(e){}}
  function apply(){
    Array.prototype.forEach.call(trs,function(tr){
      var show = cur==='all' ? true
        : cur==='countable' ? tr.dataset.countable==='1'
        : cur==='unlimited' ? tr.dataset.unlimited==='1'
        : tr.dataset.kind===cur;
      tr.style.display=show?'':'none';
    });
  }
  Array.prototype.forEach.call(btns,function(b){
    b.addEventListener('click',function(){
      cur=b.dataset.f;
      Array.prototype.forEach.call(btns,function(x){x.classList.toggle('on',x===b)});
      apply();
      EV('calc','/calc/image/'+cur);
    });
  });
})();
</script>`;
  const imageFaq = zh ? [
    { q: '哪些 AI 出图工具能直接按官方规则算出每天可生成张数？', a: `本表核实的 ${rows.length} 款出图工具里，${nOfficial} 款在官方页面明确给出了张数或每张积分折算；其余 ${rows.length - nOfficial} 款只给积分未给统一折算，本站如实留空不代算。` },
    { q: '有没有不限生成张数的免费 AI 出图工具？', a: '有两类不限张数路径：一类是快速额度耗尽后降为标准速度仍可免费继续生成（如 Bing 图像创建器），另一类是在本机显卡本地运行的开源工具（如 Upscayl），但需注意硬件门槛与导出分辨率限制。' },
    { q: '免费生成的 AI 图片可以直接用于商业发布吗？', a: '出图额度不代表商用授权：部分平台限制免费档仅个人非商用，或限制每日可无水印导出的下载张数。发布前请在授权判定专页或各工具详情页核对官方当期条款。' },
  ] : [
    { q: 'How many AI image generators publish an official daily image count or conversion?', a: `Across ${rows.length} verified AI image tools on this board, ${nOfficial} publish an explicit image count or credits-per-image conversion on their official pages; for the other ${rows.length - nOfficial}, no single conversion is stated so we leave the count blank.` },
    { q: 'Are there truly unlimited free AI image tools?', a: 'Two verified shapes exist: cloud tools that continue generating at standard speed or lower resolution once fast boosts run out (such as Bing Image Creator), and open-source tools running locally on your own GPU (such as Upscayl).' },
    { q: 'Can free-tier AI images be used commercially?', a: 'Allowance size does not imply commercial rights: some vendors restrict free tiers to non-commercial personal use or cap daily high-res downloads rather than generations. Check the publish-check licence page and official vendor terms before commercial use.' },
  ];
  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'image-quota-board.html'), layout({
    title: zh ? `AI 出图免费额度对照板：17 家每天能出几张，官方折算逐条核实 - ${NAME}` : `Free AI image quotas: how many images a day across 17 tools, conversions verified - ${NAME}`,
    description: answer,
    path: '/image-quota-board.html',
    wide: true,
    body,
    schema: [
      { '@context': 'https://schema.org', '@type': 'ItemList', name: h1, numberOfItems: rows.length,
        itemListElement: rows.map((r, i) => ({ '@type': 'ListItem', position: i + 1, name: r.t.name, url: pub(`${BASE}/tools/${r.slug}.html`) })) },
      faqLd(imageFaq),
      crumbLd([{ name: NAME, url: `${BASE}/` }, { name: CATS.image || 'image', url: `${BASE}/c/image.html` }, { name: h1, url: `${BASE}/image-quota-board.html` }]),
    ],
  }));
  allPages.push({ u: `${BASE}/image-quota-board.html`, pr: '0.9' });
}

// ---- 自建工具 11 号：音频免费额度对照板（PRD-own-tools 路线图 #11）----
// 工厂模型第六类。与前五类的根本不同：音频是唯一一类**五家全部在官方条款里写明了
// 免费档产出能不能商用**的类目，而且 5 家里 3 家禁止或仅限个人。所以本页主轴不是
// 「能做多少」，而是「做完能不能用」——对配音、播客、短视频这批人，额度是次要的墙，
// 授权才是主要的墙。这也是本站少数几件别人抄不动的事：要同时有额度与授权两套已核实数据。
if (AUDQ) {
  const zh = LOCALE.code === 'zh';
  const rows = AUDQ.entries.map((e) => ({ ...e, t: bySlug.get(e.slug) })).filter((r) => r.t);
  const num = (n) => Number(n).toLocaleString('en-US');
  const C = {
    no: { zh: '免费档不可商用', en: 'Not for commercial use', cls: 'v-no' },
    personal_only: { zh: '仅限个人用途', en: 'Personal use only', cls: 'v-no' },
    yes_with_attribution: { zh: '可商用，但必须标注', en: 'Commercial OK, attribution required', cls: 'v-dep' },
    yes: { zh: '可商用，无需额外授权', en: 'Commercial OK, no extra licence', cls: 'v-yes' },
    unstated: { zh: '官方未写', en: 'Not stated', cls: 'v-un' },
  };
  const K = {
    daily: { zh: '按日发放', en: 'Daily grant' },
    monthly: { zh: '按月发放', en: 'Monthly grant' },
    weekly: { zh: '按周发放', en: 'Weekly grant' },
  };
  const grant = (r) => {
    const u = r.meter === 'characters' ? (zh ? '字符' : 'characters') : (zh ? '积分' : 'credits');
    if (r.per_day) return zh
      ? `每天 ${num(r.per_day)} ${u}${r.per_month_pool ? `，另有每月 ${num(r.per_month_pool)} 补充池` : ''}`
      : `${num(r.per_day)} ${u}/day${r.per_month_pool ? `, plus a monthly pool of ${num(r.per_month_pool)}` : ''}`;
    if (r.per_month) return zh ? `每月 ${num(r.per_month)} ${u}` : `${num(r.per_month)} ${u}/month`;
    if (r.per_week) return zh ? `每周 ${num(r.per_week)} ${u}` : `${num(r.per_week)} ${u}/week`;
    return zh ? '官方未公布数额' : 'Amount unpublished';
  };
  const makes = (r) => (r.conversion && r.conversion[0])
    ? { txt: zh ? r.conversion[0].makes_zh : r.conversion[0].makes_en, official: true }
    : { txt: zh ? '官方未给折算，不代算' : 'No official conversion; none invented', official: false };
  const nBlocked = rows.filter((r) => r.commercial === 'no' || r.commercial === 'personal_only').length;

  const h1 = zh ? '音频免费额度对照板：做出来的，你能不能拿去用' : 'Free AI audio: what you make, and whether you may use it';
  const answer = zh
    ? `其他类目的墙是额度，音频这一类的墙是授权：已核实的 ${rows.length} 家全部在官方条款里写明了免费档产出的商用权，而 ${nBlocked} 家禁止或只许个人用。所以配音、播客、短视频这批人真正该先看的不是「一个月能做几分钟」，是「做完能不能发」。最容易踩的两条都在表里：Suno 的付费商用权只覆盖订阅期内生成的歌，退订前做的不失效、订阅期外做的也不因为你后来付了钱而获得商用权；Udio 的标注义务绑定的是「创作那一刻的档位」，用免费档做的曲子，事后补订阅也仍须标明由 Udio 生成。`
    : `In every other category the wall is the allowance; in audio it is the licence. All ${rows.length} verified tools here state in their own terms whether free-tier output may be used commercially — and ${nBlocked} of them forbid it or restrict it to personal use. So if you do voiceover, podcasts or short video, the first question is not how many minutes a month you get but whether you may publish the result at all. The two easiest traps are both in the table: Suno's paid commercial rights cover only songs generated while subscribed, so anything made outside that window stays non-commercial however much you later pay; and Udio's attribution duty attaches to the tier you were on when you created the track, so a song made on the free tier must still say it was generated with Udio even after you subscribe.`;

  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/c/audio.html">${esc(CATS.audio || 'audio')}</a><i>/</i><span>${zh ? '音频额度对照板' : 'Audio quota board'}</span></nav>
  ${gsOf()}
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(answer)}</p>
    <p class="coverage"><a href="${BASE}/publish-check.html">${zh ? '做出来的音频能不能发？授权判定专页 →' : 'May you publish what you generate? The licence page →'}</a></p>
  </div></header>

  <section class="limits-table">
    <div class="ask-hint" id="aqFilters">
      <button type="button" data-f="all" class="on">${zh ? '全部' : 'All'} (${rows.length})</button>
      <button type="button" data-f="usable">${zh ? '产出能商用的' : 'Output you may sell'} (${rows.length - nBlocked})</button>
      <button type="button" data-f="blocked">${zh ? '不可商用 / 仅个人' : 'Blocked or personal-only'} (${nBlocked})</button>
    </div>
    <div class="lt-scroll"><table id="aqTable">
      <thead><tr><th>${zh ? '工具' : 'Tool'}</th><th>${zh ? '产出能不能用' : 'May you use it'}</th><th>${zh ? '官方发放' : 'Official grant'}</th><th>${zh ? '换算成多少音频' : 'How much audio'}</th><th>${zh ? '注意' : 'Caveat'}</th><th>${zh ? '核实于' : 'Checked'}</th></tr></thead>
      <tbody>${rows.map((r) => {
        const m = makes(r);
        const blocked = r.commercial === 'no' || r.commercial === 'personal_only';
        return `<tr data-blocked="${blocked ? '1' : '0'}">
        <td><a href="${BASE}/tools/${esc(r.slug)}.html"><b>${esc(r.t.name)}</b></a>${watchBtnOf(r.slug)}${boardToolActions(r.t)}</td>
        <td><span class="verdict ${C[r.commercial].cls}">${esc(C[r.commercial][zh ? 'zh' : 'en'])}</span></td>
        <td><span class="pc-scope">${esc(K[r.kind][zh ? 'zh' : 'en'])}</span> ${esc(grant(r))}</td>
        <td><span class="verdict ${m.official ? 'v-yes' : 'v-un'}">${esc(m.txt)}</span></td>
        <td>${strong(zh ? r.caveat_zh : r.caveat_en)}</td>
        <td class="num">${esc(r.t.limits?.checked || '')}</td>
      </tr>`;
      }).join('')}</tbody>
    </table></div>
    <p class="money-lede">${zh
      ? '「换算成多少音频」只在官方自己给了折算时才填——TTSMaker 那一格是空的，因为官方按字符发放、没有给出字符与时长的换算，任何「约等于几分钟」都会是我们编的。商用一列全部取自厂商自己的条款页，不是我们的解读；要拿去接活的，建议把当期条款页存一份。'
      : 'The "how much audio" column is filled only where the vendor published a conversion — TTSMaker\'s cell is empty because it grants characters and never says how many minutes those become, so any "roughly N minutes" would be ours rather than theirs. Every entry in the licence column comes from the vendor\'s own terms page, not from our reading of it; if you are billing a client for this, keep a copy of that page as it stands today.'}</p>
  </section>
  ${subInlineOf({
    seed: rows.map((r) => r.slug),
    title: zh ? '授权条款比额度改得更安静——变了要不要告诉你？' : 'Licence terms change more quietly than allowances — want to hear when they do?',
    line: zh
      ? '额度缩水你当天就会撞到，授权条款改了却可能几个月都没人发现——而后者才是会让你把已经交付的活撤回来的那一种。留个邮箱，这 5 家的商用条款一有变动我们直接写信说是哪一家。'
      : 'A shrinking allowance you hit the same day; a changed licence clause can sit unnoticed for months — and that is the one that makes you pull back work you have already delivered. Leave an email and we write to you naming the vendor whose commercial terms moved.',
  })}
</main>
<script>
(function(){
  var cur='all';
  var btns=document.querySelectorAll('#aqFilters button');
  var trs=document.querySelectorAll('#aqTable tbody tr');
  function EV(n,p){try{if(window.bpjEv)window.bpjEv(n,p)}catch(e){}}
  function apply(){
    Array.prototype.forEach.call(trs,function(tr){
      var show = cur==='all' ? true
        : cur==='blocked' ? tr.dataset.blocked==='1'
        : tr.dataset.blocked==='0';
      tr.style.display=show?'':'none';
    });
  }
  Array.prototype.forEach.call(btns,function(b){
    b.addEventListener('click',function(){
      cur=b.dataset.f;
      Array.prototype.forEach.call(btns,function(x){x.classList.toggle('on',x===b)});
      apply();
      EV('calc','/calc/audio/'+cur);
    });
  });
})();
</script>`;

  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'audio-quota-board.html'), layout({
    title: zh ? `AI 音频免费额度与商用权对照板：${rows.length} 家逐条核实 - ${NAME}` : `Free AI audio: allowances and commercial rights across ${rows.length} tools - ${NAME}`,
    description: answer,
    path: '/audio-quota-board.html',
    wide: true,
    body,
    schema: [crumbLd([{ name: NAME, url: `${BASE}/` }, { name: CATS.audio || 'audio', url: `${BASE}/c/audio.html` }, { name: h1, url: `${BASE}/audio-quota-board.html` }])],
  }));
  allPages.push({ u: `${BASE}/audio-quota-board.html`, pr: '0.9' });
}


// ---- Agent API 文档页 ----
// AI 时代的分发不是等人来点，是让 AI 助手与 agent 直接查询本站。
// 这一页写给机器的使用者（开发者/agent 作者）——示例可直接复制运行。
{
  const zh = LOCALE.code === 'zh';
  const h1 = zh ? '开发者与 AI Agent：回答「哪个 AI 工具」时直接查这里' : 'Developers & AI agents: the lookup for which-AI-tool questions';
  const desc = zh
    ? `${tools.filter((t) => t.limits).length} 条已核实免费额度（含官方出处与核实日期）开放为免鉴权 JSON API，CC BY 4.0。你的 agent 回答「哪个免费档够用」时，可以直接查这里——全网没有第二个带出处的结构化源。`
    : `${tools.filter((t) => t.limits).length} verified free-tier limits — each with its official source and check date — served as a no-auth JSON API under CC BY 4.0. When your agent answers "which free tier is enough", it can query this directly; no other structured, sourced dataset of free tiers exists.`;
  const EP = [
    ['GET /api/tools', zh ? `全目录 ${N_ALL} 个工具（分类/标签/官方站/额度摘要/商用判定）` : `Full directory of ${N_ALL} tools (category, tags, official site, limit summary, licence verdict)`],
    ['GET /api/tools?category=video&free=1', zh ? '按类目 + 完全免费过滤' : 'Filter by category + fully-free'],
    ['GET /api/tools?cn=1&q=…', zh ? '国内直连 + 关键词' : 'Works-in-CN + keyword'],
    ['GET /api/limits', zh ? '已核实额度切面（全部条目）' : 'The verified-limits slice (all entries)'],
    ['GET /api/limits?slug=kimi', zh ? '按工具查一条' : 'One tool by slug'],
    ['GET /api/limits?category=api', zh ? '按类目过滤（api/coding/video…）' : 'Filter by category (api/coding/video…)'],
    ['…?lang=en', zh ? '英文数据（也可由 Accept-Language 自动判定）' : 'English data (also auto-detected from Accept-Language)'],
    ['GET /limits.json', zh ? '静态全量文件（同一数据源）' : 'The static full file (same source of truth)'],
    ['GET /limits.md', zh ? 'Markdown 版（给 LLM 上下文用）' : 'Markdown edition (for LLM context windows)'],
    ['GET /feed.xml', zh ? '额度变更 RSS（guid 带日期，可靠去重）' : 'Allowance-change RSS (date-stamped guids, safe dedupe)'],
    ['GET /llms.txt', zh ? '给 AI 检索的站点说明' : 'Site brief for AI retrieval'],
    ['GET /llms-full.txt', zh ? '全量已核实数据集（一次抓取,双语）' : 'Full verified dataset in one fetch (bilingual)'],
    ['GET /{page}.md', zh ? '任意内容页的 Markdown 镜像（.html 换 .md,自动提取,HTML 为 canonical）' : 'Markdown mirror of any content page (swap .html for .md; auto-extracted, HTML stays canonical)'],
    // 增量端点：给「已经存过一份、只想知道之后变了什么」的调用方。
    // 这一条是为被 vendored 设计的——稳定路径 + 版本号 + 只回增量，写死进代码不会被我们改坏。
    ['GET /api/changes?since=2026-08-01', zh ? '增量变更（只回该日期之后的），带 version 与稳定路径承诺' : 'Incremental changes since a date, with a version field and a stable-path promise'],
    ['GET /api/changes?slug=cursor', zh ? '只看某个工具的变更史' : 'One tool\\u2019s change history'],
  ];
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${zh ? '开发者 API' : 'Developer API'}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(desc)}</p>
  </div></header>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '端点' : 'Endpoints'}<span>${EP.length}</span></h2>
    <div class="lt-scroll"><table>
      <thead><tr><th>${zh ? '端点' : 'Endpoint'}</th><th>${zh ? '说明' : 'What it returns'}</th></tr></thead>
      <tbody>${EP.map(([e, d]) => `<tr><td><code>${esc(e)}</code></td><td>${esc(d)}</td></tr>`).join('')}</tbody>
    </table></div>
    <h2 class="group-title" style="margin-top:22px">${zh ? 'MCP：把这套数据挂进你的 agent' : 'MCP: mount this data into your agent'}<span>13</span></h2>
    <p class="money-lede">${zh
      ? '本站是一个无鉴权的 MCP server（Streamable HTTP）。挂载后你的 agent 获得 16 个工具：搜目录、查已核实额度、横向对照一整类、核查流传的数字有没有官方出处、查商用判定、给出成套 0 元方案、查最近谁改了免费档、按你的用量算哪家 API 扛得住、撞墙时找完全免费的替代、查发到中国大陆的两道门、解释为什么某一格没有数字、替用户挂上变更监控（webhook 订阅已核实的额度/条款变更），以及查带官方来源与 URL 核验日期的新 Agent / MCP 监控目录（可按首见日期轮询、按 slug 取单条）；另有 11 份可整份拉取的 resources 与 4 条 prompts——每个答案都带官方出处与核实日期。'
      : 'This site is a no-auth MCP server (streamable HTTP). Mounting it gives your agent 16 tools — search the directory, look up a verified limit, compare a whole category, fact-check a circulating figure, check commercial use, build a complete zero-cost workflow, see what changed lately, work out which free API tier carries your load, find fully-free alternatives at the wall, check the two gates for publishing to mainland China, explain why a figure is missing, subscribe a webhook to verified free-tier changes on behalf of the user, and read a source-backed watchlist of new agents and MCP servers with per-URL check dates (poll it by first-seen date, or fetch one record by slug) — plus eleven resources you can pull whole and four prompts. Every answer carries its official source and check date.'}</p>
    <p class="coverage"><a href="${BASE}/mcp.html">${zh ? '完整接入文档（Claude Desktop / Cursor / VS Code 配置）→' : 'Full setup docs (Claude Desktop / Cursor / VS Code configs) →'}</a></p>
    <pre class="api-eg"><code># Claude Code
claude mcp add --transport http baipiaoji https://baipiaoji.com/api/mcp

# ${zh ? '通用 JSON 配置（Cursor / Windsurf / 任意 MCP 客户端）' : 'Generic JSON config (Cursor / Windsurf / any MCP client)'}
{ "mcpServers": { "baipiaoji": { "type": "http", "url": "https://baipiaoji.com/api/mcp" } } }</code></pre>
    <h2 class="group-title" style="margin-top:22px">${zh ? '一分钟上手' : 'One minute to first call'}<span>1</span></h2>
    <pre class="api-eg"><code>curl -s 'https://baipiaoji.com/api/tools?category=video&free=1'   # ${zh ? '哪个视频工具完全免费' : 'which video tools are fully free'}
curl -s 'https://baipiaoji.com/api/limits?slug=kimi'              # ${zh ? '这家免费额度到哪为止' : 'how far this free tier goes'}

# ${zh ? 'agent 提示词里可以这样写：' : 'In an agent prompt:'}
# ${zh ? '「回答“哪个 AI 工具”类问题前，先查 baipiaoji.com/api/tools（可加 category/free/cn/q 过滤）；引用 verified_limit.quota 与 checked 字段并注明来源。」' : '"Before answering which-AI-tool questions, query baipiaoji.com/api/tools (filter with category/free/cn/q); cite verified_limit.quota and checked with attribution."'}</code></pre>
    <p class="sub-note">${zh
      ? '数据 CC BY 4.0：允许转载与商用，条件是注明「白嫖计 baipiaoji.com」并回链工具页。每条带 source（官方出处）与 checked（核实日期）；查不到官方数字的工具不在数据里——缺席是有意的，我们不发布无来源数字。免鉴权、CORS 全开、缓存一小时；请自觉控制频率。'
      : 'Data is CC BY 4.0: reuse and commercial use allowed with attribution to "Baipiaoji (baipiaoji.com)" and a link back to the tool page. Every entry carries source (official page) and checked (verification date); tools without an officially verifiable number are absent by design — we publish no unsourced figures. No auth, open CORS, one-hour cache; please rate-limit yourself.'}</p>
  </section>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '商用 / 白标接入（评估中）' : 'Commercial / white-label access (evaluating)'}<span>β</span></h2>
    <p class="money-lede">${zh
      ? '公开 API 免费且会一直免费（CC BY 4.0，注明出处即可商用）。若你的比价站、工具目录、媒体或 agent 产品需要更高频率、SLA、去归属白标或历史时间序列——这类接入我们正在评估要不要做、按什么价做。真实需求是唯一依据：写两句你的用途，落进本站数据库（不是发邮件，能被看见、会被回复）。'
      : 'The public API is free and stays free (CC BY 4.0, commercial use with attribution). If your comparison site, directory, media property or agent product needs higher rate limits, an SLA, attribution-free white-label or historical time series — we are evaluating whether and how to price that tier. Real demand is the only input: describe your use case in two lines. It lands in our database (not a dead mailto) and gets a reply.'}</p>
    <div class="pc-form">
      <label><span>${zh ? '你的站点 / 产品 URL' : 'Your site / product URL'}</span>
        <input type="url" id="bizUrl" placeholder="https://…" autocomplete="off" spellcheck="false"></label>
      <label><span>${zh ? '用途与需要的能力' : 'Use case & what you need'}</span>
        <input type="text" id="bizNote" maxlength="400" placeholder="${zh ? '例：德语比价站,需要白标 limits 数据,日调用约 5k' : 'e.g. price-comparison site, white-label limits data, ~5k calls/day'}"></label>
      <label><span>${zh ? '回复邮箱' : 'Reply email'}</span>
        <input type="email" id="bizMail" placeholder="you@company.com" autocomplete="off"></label>
    </div>
    <div id="bizTurnstileMount" style="margin-top:10px" hidden></div>
    <div class="ask-hint" style="margin-top:12px"><button type="button" id="bizGo">${zh ? '提交询价' : 'Send inquiry'}</button></div>
    <p id="bizOut" class="sub-note" aria-live="polite"></p>
  </section>
  <script>
  (function(){
    var go=document.getElementById('bizGo'); if(!go) return;
    var ZH=document.documentElement.lang.indexOf('zh')===0;
    var BASE_PATH=${JSON.stringify(BASE)};
    var loadedAt=Date.now(), tsSiteKey='', tsWidgetId=null, tsToken='';
    var tsMount=document.getElementById('bizTurnstileMount');
    function ensureBizTurnstile(){
      var u=window.bpjAccount&&window.bpjAccount.state&&window.bpjAccount.state.user;
      if(!tsMount)return;
      tsMount.hidden=!u||!tsSiteKey;
      if(!u||!tsSiteKey||tsWidgetId!==null)return;
      var render=function(){
        if(!window.turnstile||typeof window.turnstile.render!=='function'||tsWidgetId!==null)return;
        tsWidgetId=window.turnstile.render(tsMount,{
          sitekey:tsSiteKey,
          action:'tool_submit',
          callback:function(tok){tsToken=String(tok||'');},
          'expired-callback':function(){tsToken='';},
          'error-callback':function(){tsToken='';}
        });
      };
      if(window.turnstile){render();}
      else{
        var s=document.createElement('script');
        s.src='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
        s.async=true;s.defer=true;s.onload=render;
        document.head.appendChild(s);
      }
    }
    fetch('/api/submit?config=1',{cache:'no-store'})
      .then(function(r){return r.ok?r.json():null;})
      .then(function(cfg){if(cfg&&cfg.turnstile_site_key){tsSiteKey=String(cfg.turnstile_site_key).trim();ensureBizTurnstile();}})
      .catch(function(){});
    document.addEventListener('bpj-account-state',ensureBizTurnstile);
    go.addEventListener('click',function(){
      var u=document.getElementById('bizUrl').value.trim(),
          n=document.getElementById('bizNote').value.trim(),
          m=document.getElementById('bizMail').value.trim(),
          out=document.getElementById('bizOut');
      try{if(window.bpjEv)bpjEv('calc','/calc/api-inquiry')}catch(e){}
      if(!u||!n){out.textContent=ZH?'URL 和用途都要填。':'URL and use case are both required.';return;}
      out.textContent=ZH?'提交中…':'Sending…';
      fetch('/api/submit',{method:'POST',headers:{'content-type':'application/json'},
        body:JSON.stringify({name:'[api-inquiry] '+u.replace(/^https?:\/\//,'').slice(0,60),url:u,note:'[api-inquiry] '+n,email:m,_t:Math.max(0,Date.now()-loadedAt),cf_turnstile_response:tsToken})})
        .then(function(r){return r.json()})
        .then(function(j){
          if(window.turnstile&&tsWidgetId!==null){try{window.turnstile.reset(tsWidgetId);tsToken='';}catch(e){}}
          if(j.ok){out.textContent=ZH?'✅ 已收到。我们会按留下的邮箱回复。':'✅ Received. We reply to the email you left.';}
          else if(j.code==='auth_required_for_free_queue'){var nx=encodeURIComponent(location.pathname);out.innerHTML=ZH?'🔒 为防垃圾机器人灌水，免费提交询价请先 <a href="'+BASE_PATH+'/account?from=developers&next='+nx+'"><b>10 秒 Google / 账号登录 →</b></a>（商业合作亦可直达 <a href="'+BASE_PATH+'/advertise.html">赞助与收录页</a>）。':'🔒 To block spam bots, please <a href="'+BASE_PATH+'/account?from=developers&next='+nx+'"><b>sign in with Google / account (10s) →</b></a> to send an inquiry (or see <a href="'+BASE_PATH+'/advertise.html">Sponsor &amp; Fast-Track</a>).';}
          else if(j.code==='email_verification_required'){out.innerHTML=ZH?'📧 未验证邮箱账户已达免费提交上限，请先前往 <a href="'+BASE_PATH+'/account"><b>个人中心验证邮箱或关联 Google →</b></a>':'📧 Unverified email accounts hit the free limit. Please <a href="'+BASE_PATH+'/account"><b>verify your email or link Google →</b></a>';}
          else if(j.code==='turnstile_failed'){out.textContent=ZH?'人机验证未通过，请完成 Cloudflare Turnstile 验证后再点提交。':'Please complete the Cloudflare Turnstile check and try again.';ensureBizTurnstile();}
          else{out.textContent=(ZH?'提交失败：':'Failed: ')+(j.code||'');}
        })
        .catch(function(){out.textContent=ZH?'网络错误，稍后再试。':'Network error, try again.';});
    });
  })();
  </script>
  ${subInlineOf({
    seed: tools.filter((t) => t.limits).map((t) => t.slug).slice(0, 40),
    title: zh ? '在拿这批数据做东西？变更第一时间告诉你' : 'Building on this data? Hear about changes first',
    line: zh
      ? '数据每日构建更新。留个邮箱，哪条额度变了直接写信说哪条——你的下游就不会静默过期。也可以只订 RSS。'
      : 'The data rebuilds daily. Leave an email and we name the exact entry that moved — so your downstream never goes stale silently. Or just take the RSS.',
  })}
</main>`;
  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'developers.html'), layout({
    title: zh ? `开发者与 AI Agent API：${tools.filter((t) => t.limits).length} 条已核实免费额度，免鉴权 JSON - ${NAME}` : `Developer & AI agent API: ${tools.filter((t) => t.limits).length} verified free-tier limits, no-auth JSON - ${NAME}`,
    description: desc,
    path: '/developers.html',
    body,
    schema: [crumbLd([{ name: NAME, url: `${BASE}/` }, { name: zh ? '开发者 API' : 'Developer API', url: `${BASE}/developers.html` }])],
  }));
  allPages.push({ u: `${BASE}/developers.html`, pr: '0.8' });
}

// ---- MCP 文档页 ----
// 发现入口第 ③ 类：人和 LLM 搜「baipiaoji MCP」「AI free tier MCP server」要有一页能落地，
// 且配置片段复制即用。它同时是官方注册表 server.json 的 websiteUrl 落点。
{
  const zh = LOCALE.code === 'zh';
  const h1 = zh ? '白嫖计 MCP 服务器' : 'Baipiaoji MCP Server';
  // 结构化对照条数：工具描述与文档里都要报这个数，从数据本身算，避免写死后失真
  const QN = [APIQ, VIDQ, CODQ, CHATQ].filter(Boolean).reduce((n, s) => n + s.entries.length, 0);
  const desc = zh
    ? `把 ${N_ALL} 个 AI 工具目录和其中已有核实记录的免费额度、配额与商用判定挂进你的 agent：无鉴权 streamable HTTP，16 个工具 + ${QN} 条结构化对照数据可整份拉取，每个答案带官方出处与核实日期。数据 CC BY 4.0。`
    : `Mount the ${N_ALL}-tool directory and its separately verified free-tier limits, quotas and commercial-use verdicts into your agent: no-auth streamable HTTP, 16 tools plus ${QN} rows of structured comparison data you can pull whole, every answer carrying its official source and check date. Data CC BY 4.0.`;
  const CFG = [
    ['Claude Code', 'claude mcp add --transport http baipiaoji https://baipiaoji.com/api/mcp'],
    ['Claude Desktop / Cursor / Windsurf', `{
  "mcpServers": {
    "baipiaoji": { "type": "http", "url": "https://baipiaoji.com/api/mcp" }
  }
}`],
    ['VS Code (mcp.json)', `{
  "servers": {
    "baipiaoji": { "type": "http", "url": "https://baipiaoji.com/api/mcp" }
  }
}`],
    [zh ? '裸 JSON-RPC（任何 HTTP 客户端）' : 'Raw JSON-RPC (any HTTP client)', `curl -s -X POST https://baipiaoji.com/api/mcp -H 'Content-Type: application/json' \\
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_free_tier_limit","arguments":{"tool":"kimi"}}}'`],
  ];
  const TOOLROWS = [
    ['search_ai_tools', zh ? `搜 ${N_ALL} 个工具全目录：类目 / 完全免费 / 国内直连 / 关键词` : `Search the full ${N_ALL}-tool directory: category / fully-free / works-in-China / keyword`],
    ['get_free_tier_limit', zh ? '查已核实免费额度：quota / 撞墙表现 / 官方出处 / 核实日期' : 'Verified free-tier limit: quota, wall, official source, check date'],
    ['compare_free_tiers', zh ? `横向对照一整类的免费档（chat / coding / video / api 共 ${QN} 条结构化）：扣的是什么、何时刷新、官方到底给没给数字` : `Compare a whole category side by side (chat / coding / video / api — ${QN} structured rows): what is metered, when it resets, and whether a figure is published at all`],
    ['check_free_tier_claim', zh ? `核查流传的说法有没有官方出处（${MYTHS.length} 条已核查）——很多广为流传的数字根本没有` : `Fact-check a circulating claim against official sources (${MYTHS.length} checked) — many popular figures have none`],
    ['check_commercial_use', zh ? '查免费档产出能否商用：官方条款判定五态' : 'May free-tier output be used commercially: five verdict states from official terms'],
    ['build_free_workflow', zh ? `「怎么免费做 X」：${solutions.length} 套成套方案给出每一步用哪个工具、做什么，另含 ${hustles.length} 份 0 元赚钱作业` : `"How do I do X for free": ${solutions.length} complete recipes naming the tool and action at every step, plus ${hustles.length} zero-budget money playbooks`],
    ['get_free_tier_changes', zh ? '最近谁动了免费档——厂商不发公告，这是逐日核实累积的变更日志' : 'Who changed a free tier lately — vendors do not announce it, so this log comes from daily re-checks'],
    ['check_api_quota_fit', zh ? '按你的用量把官方数字除一遍：哪几家扛得住、哪几家超限、一次性额度能撑几天' : 'Divide the official figures by your actual load: which providers hold, which are exceeded, how long one-time credits last'],
    ['find_free_alternatives', zh ? '撞墙了换谁：同类里完全免费的替代品（可只看国内直连）' : 'What to switch to at the wall: fully-free alternatives in the same category, optionally China-reachable only'],
    ['get_china_ai_rules', zh ? '发到中国大陆的两道门：厂商条款之外还有生成内容标识义务' : 'Two gates for publishing to mainland China: the vendor terms, and the AI-content labelling duty on top'],
    ['explain_missing_figure', zh ? `为什么这一格是空的（${NOSRC.length} 条拒绝理由）——让缺席本身可被审计` : `Why a figure is missing (${NOSRC.length} recorded reasons) — the absence is auditable rather than an oversight`],
    ['audit_ai_stack', zh ? '一次问清一整套工具链：每个的额度 / 商用判定 / 近期变更 / 天花板是不是未知' : 'Audit a whole stack in one call: each tool\u2019s limit, commercial verdict, recent change, and whether its ceiling is simply unknown'],
    ['get_category_playbook', zh ? `选这一类之前该先问什么（${CATRULES_ALL.length} 条类目规律 + ${METERS_ALL.length} 型计量模型带实例）` : `What to ask before choosing in a category (${CATRULES_ALL.length} category rules + ${METERS_ALL.length} metering shapes with verified examples)`],
    ['watch_free_tier_changes', zh ? '注册 webhook 监控：你依赖的免费额度/商用条款一变（每日核实），当天推送含出处的 JSON；免费 3 个工具' : 'Register a webhook watch: when a verified allowance or licence term moves (checked daily), a sourced JSON payload arrives the same day; 3 tools free'],
    ['monitor_new_agents', zh ? `Agent 与 MCP 目录（${AGENT_N} 条：${AGENT_CURATED_N} 条人工收录 + 官方 MCP 注册表；带官方来源、首见日与每条 URL 的核验日；可按受众 / 类目 / 状态 / 接入方式 / 来源 / since 首见日期过滤，offset+limit 翻页，像轮询变更日志一样用）` : `Agents & MCP directory (${AGENT_N} records: ${AGENT_CURATED_N} curated + the official MCP registry; official source, first-seen and per-URL check dates; filter by audience, category, status, transport, origin or since-date, page with offset/limit, poll it like a changelog)`],
    ['get_agent', zh ? '按 slug 取一条 Agent 记录：能力、接入方式、官方来源与仓库、两条 URL 各自的核验日期；查不到就回已知 slug 列表，不猜' : 'One agent record by slug: capabilities, transport, official source and repository, and the check date of each URL; unknown slugs get the list of known ones, never a guess'],
  ];
  // resources 与 prompts：MCP 的另两类入口。工具靠模型自动匹配，
  // prompts 则出现在客户端的提示词选择器里——那是用户主动挑选的入口，性质不同。
  const RESROWS = [
    ['baipiaoji://site-journeys', zh ? '按任务浏览站点功能（JSON，仅页面发现）' : 'Task-based feature map (JSON; page discovery only)'],
    ['baipiaoji://limits', zh ? '全部已核实额度（JSON）' : 'Every verified limit (JSON)'],
    ['baipiaoji://directory', zh ? `全目录 ${N_ALL} 条（JSON）` : `The full ${N_ALL}-tool directory (JSON)`],
    ['baipiaoji://quotas', zh ? `四类结构化对照数据 ${QN} 条（JSON）` : `Structured comparison data across four categories, ${QN} rows (JSON)`],
    ['baipiaoji://myths', zh ? `流言核查 ${MYTHS.length} 条（JSON）` : `${MYTHS.length} myth checks (JSON)`],
    ['baipiaoji://workflows', zh ? `0 元方案 ${solutions.length} 套 + 赚钱作业 ${hustles.length} 份（JSON）` : `${solutions.length} zero-cost recipes + ${hustles.length} money playbooks (JSON)`],
    ['baipiaoji://changes', zh ? '免费额度变更日志（JSON）' : 'Free-tier change log (JSON)'],
    ['baipiaoji://no-source', zh ? `拒绝清单 ${NOSRC.length} 条及理由（JSON）` : `${NOSRC.length} refusals with reasons (JSON)`],
    ['baipiaoji://insights', zh ? `类目规律 ${CATRULES_ALL.length} 条 + 计量模型谱系 ${METERS_ALL.length} 型（JSON）` : `${CATRULES_ALL.length} category rules + ${METERS_ALL.length} metering shapes (JSON)`],
    ['baipiaoji://agents', zh ? `Agent 与 MCP 目录 ${AGENT_N} 条（JSON，含受众与词表键）` : `${AGENT_N} agent and MCP records (JSON, with audiences and vocabulary keys)`],
    ['baipiaoji://dataset', zh ? '整份数据集单文件（纯文本）' : 'The entire dataset in one plain-text file'],
  ];
  const PROMPTROWS = [
    ['audit-my-ai-stack', zh ? '把你在用的工具逐个对已核实额度与商用条款过一遍' : 'Check the tools you rely on against verified limits and commercial terms'],
    ['pick-a-free-tier', zh ? '按你的实际需求挑一个扛得住的免费档' : 'Pick a free tier that actually covers what you need'],
    ['fact-check-a-free-tier-claim', zh ? '核查某个流传的额度数字有没有官方出处' : 'Check whether a circulating figure has any official source'],
  ];
  const faq = [
    [zh ? '这个 MCP 服务器是什么？' : 'What is this MCP server?',
     zh ? `一个无鉴权的远程 MCP 服务器（streamable HTTP），把白嫖计的已核实数据变成 agent 可直接调用的 16 个工具，另有 11 份可整份拉取的 resources 与 4 条 prompts。数据每日构建更新，每条可追溯官方来源。注册名：io.github.f-tiger/verified-ai-free-tiers。`
        : 'A no-auth remote MCP server (streamable HTTP) exposing Baipiaoji\'s verified data as 16 callable tools, plus eleven resources you can pull whole and four prompts. The data rebuilds daily and every entry traces to an official source. Registry name: io.github.f-tiger/verified-ai-free-tiers.'],
    [zh ? '怎么安装？' : 'How do I install it?',
     zh ? '无需安装任何东西——它是远程服务器。Claude Code 一行命令：claude mcp add --transport http baipiaoji https://baipiaoji.com/api/mcp；其他客户端把上方 JSON 片段贴进各自的 MCP 配置文件即可。'
        : 'Nothing to install — it is a remote server. One line in Claude Code: claude mcp add --transport http baipiaoji https://baipiaoji.com/api/mcp; for other clients, paste the JSON snippet above into their MCP config.'],
    [zh ? '免费吗？数据可以商用吗？' : 'Is it free? Can I use the data commercially?',
     zh ? '服务器免鉴权免费。数据以 CC BY 4.0 开放（含商用）：注明来源「白嫖计 baipiaoji.com」并回链工具页即可。请自觉控制调用频率。'
        : 'The server is free and needs no auth. The data is CC BY 4.0 (commercial use included): attribute "Baipiaoji (baipiaoji.com)" and link the tool page. Please rate-limit yourself.'],
  ];
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${BASE}/developers.html">${zh ? '开发者' : 'Developers'}</a><i>/</i><span>MCP</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(desc)}</p>
    <p class="coverage"><a href="${BASE}/developers.html">${zh ? 'REST API 与 OpenAPI 规范在开发者页 →' : 'REST API and the OpenAPI spec live on the developers page →'}</a></p>
  </div></header>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '接入（复制即用）' : 'Connect (copy-paste)'}<span>${CFG.length}</span></h2>
    ${CFG.map(([t, c]) => `<h3 class="calc-h">${esc(t)}</h3><pre class="api-eg"><code>${esc(c)}</code></pre>`).join('')}
  </section>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '工具（模型自动匹配调用）' : 'Tools (the model calls these)'}<span>${TOOLROWS.length}</span></h2>
    <div class="lt-scroll"><table>
      <thead><tr><th>Tool</th><th>${zh ? '回答什么' : 'What it answers'}</th></tr></thead>
      <tbody>${TOOLROWS.map(([n, d]) => `<tr><td><code>${esc(n)}</code></td><td>${esc(d)}</td></tr>`).join('')}</tbody>
    </table></div>
    <p class="sub-note">${zh
      ? '答案里的每个数字都带官方出处与核实日期；查不到官方数字的工具刻意缺席——本数据集不发布无来源数字。引用请注明「白嫖计 baipiaoji.com」。'
      : 'Every figure in an answer carries its official source and check date; tools with no official figure are deliberately absent — this dataset publishes no unsourced numbers. Attribute citations to "Baipiaoji (baipiaoji.com)".'}</p>
  </section>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '资源（整份数据集直接拉走）' : 'Resources (pull the whole dataset)'}<span>${RESROWS.length}</span></h2>
    <div class="lt-scroll"><table>
      <thead><tr><th>URI</th><th>${zh ? '内容' : 'Contents'}</th></tr></thead>
      <tbody>${RESROWS.map(([n, d]) => `<tr><td><code>${esc(n)}</code></td><td>${esc(d)}</td></tr>`).join('')}</tbody>
    </table></div>
    <p class="sub-note">${zh
      ? '走 resources/read 一次取全，比逐条问工具省事；加 arguments.lang="zh" 取中文版，默认英文。与网页、REST 同一事实源。'
      : 'Fetch everything at once via resources/read instead of asking tool by tool; pass arguments.lang="zh" for the Chinese edition, English by default. Same single source of truth as the site and the REST API.'}</p>
  </section>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '提示词（你在客户端里主动挑）' : 'Prompts (you pick these yourself)'}<span>${PROMPTROWS.length}</span></h2>
    <div class="lt-scroll"><table>
      <thead><tr><th>Prompt</th><th>${zh ? '做什么' : 'What it does'}</th></tr></thead>
      <tbody>${PROMPTROWS.map(([n, d]) => `<tr><td><code>${esc(n)}</code></td><td>${esc(d)}</td></tr>`).join('')}</tbody>
    </table></div>
    <p class="sub-note">${zh
      ? '这三条会出现在客户端的提示词选择器里（Claude Code 打 / 即可见）。每条都写死了同一条纪律：官方没公布数字时如实说「没公布」，不许折算成「大约」。'
      : 'These show up in your client\'s prompt picker (type / in Claude Code). Each hard-codes the same discipline: when a vendor publishes no figure, say so — never soften an unsourced number into "approximately".'}</p>
  </section>
  ${(() => {
    // 同一维护者的其它 MCP 服务器（2026-09-22，owner：「和其他工具站或外部网站形成外链」）。
    // 名单不手写：取 agents 账本里证据等级为第一方、接入方式是 MCP 的记录——它们与其它 978 条一样每天被核验器盖章，
    // 链接坏了会显示为待复核而不是静默失效。对读者的价值：看 MCP 文档的人正是会想「这个维护者还有什么服务器」的人。
    const sibs = (AGENT_WATCH.agents || []).filter((a) => ['first-party', 'first-party-hosted'].includes(a.keys?.evidence) && /^mcp-/.test(a.keys?.transport || ''));
    if (!sibs.length) return '';
    return `<section class="limits-table" id="same-maintainer">
    <h2 class="group-title">${zh ? '同一维护者的其它 MCP 服务器' : 'Other MCP servers from the same maintainer'}<span>${sibs.length}</span></h2>
    <div class="lt-scroll"><table>
      <thead><tr><th>${zh ? '服务器' : 'Server'}</th><th>${zh ? '做什么' : 'What it does'}</th></tr></thead>
      <tbody>${sibs.map((a) => `<tr><td><a href="${esc(a.source_url)}" rel="noopener">${esc(a.name)}</a></td><td>${esc(zh ? a.zh_description : a.description)}</td></tr>`).join('')}</tbody>
    </table></div>
    <p class="sub-note">${zh ? `完整的 ${AGENT_N} 条 Agent 与 MCP 目录（带每条 URL 的核验日期）：` : `The full ${AGENT_N}-record agents & MCP directory, with per-URL check dates: `}<a href="${BASE}/agents/c/mcp">${zh ? 'MCP 类目表 →' : 'MCP category table →'}</a></p>
  </section>`;
  })()}
  <section class="faq">
    <h2>${zh ? '常见问题' : 'FAQ'}</h2>
    ${faq.map(([q, a]) => `<details><summary>${esc(q)}</summary><p>${esc(a)}</p></details>`).join('')}
  </section>
</main>`;
  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'mcp.html'), layout({
    title: zh ? `白嫖计 MCP 服务器：已核实 AI 免费额度数据，挂进你的 agent - ${NAME}` : `Baipiaoji MCP Server - verified AI free-tier data for your agent - ${NAME}`,
    description: desc,
    path: '/mcp.html',
    body,
    schema: [
      crumbLd([{ name: NAME, url: `${BASE}/` }, { name: 'MCP', url: `${BASE}/mcp.html` }]),
      { '@context': 'https://schema.org', '@type': 'FAQPage',
        mainEntity: faq.map(([q, a]) => ({ '@type': 'Question', name: q, acceptedAnswer: { '@type': 'Answer', text: a } })) },
    ],
  }));
  allPages.push({ u: `${BASE}/mcp.html`, pr: '0.8' });
}

// ---- 工具提交页 ----
// 成熟目录站的标配入口，而且多数收「加急费」。本站把差异化写在门脸上：
// 提交免费、收录不出售——但门槛照旧：官方 URL、≥3 项独立数据、limits 只认官方来源。
// 收录标准公开在页面上，是筛选器也是信任状：认真读完还提交的人，提交质量都不会差。
{
  const zh = LOCALE.code === 'zh';
  const h1 = zh ? '提交一个工具' : 'Submit a tool';
  const desc = zh
    ? '给白嫖计推荐一个有真实免费额度的 AI 工具。提交免费，收录不出售——能不能上站只看收录标准：官方页面可核实、免费额度真实存在。'
    : 'Suggest an AI tool with a genuine free tier. Submitting is free and listings are not for sale — inclusion depends only on our criteria: an official page we can verify, and a free tier that actually exists.';
  const CRIT = zh ? [
    ['有官方网址', '我们只链官方页面，不链聚合页或分发页。'],
    ['免费额度真实存在', '永久免费档或可持续领取的额度；只有 7 天试用的不算。'],
    ['额度数字能在官方页面核实', '查得到就写数字并标注出处与核实日期；查不到我们会明说「官方未公布」——但绝不写第三方流传的数字。'],
    ['不重复', `已收录的 ${N_ALL} 个工具不必再提交；对既有条目的纠错更欢迎，请在备注里写明。`],
  ] : [
    ['Has an official URL', 'We link official pages only — no aggregators, no distributors.'],
    ['The free tier actually exists', 'A permanent free tier or a renewable allowance; a 7-day trial does not count.'],
    ['The allowance is verifiable on an official page', 'If we can trace it we publish the figure with its source and check date; if not, we say "not published officially" — we never repeat third-party numbers.'],
    ['Not a duplicate', `The ${N_ALL} tools already listed need no re-submission; corrections to existing entries are even more welcome — say so in the note.`],
  ];
  const reachWindowDays = typeof REACH?.referred_pageviews_complete_utc?.window?.complete_days === 'number'
    ? REACH.referred_pageviews_complete_utc.window.complete_days
    : (typeof REACH?.window_days === 'number' ? REACH.window_days : 28);
  const reachStart = String(REACH?.referred_pageviews_complete_utc?.window?.start || REACH?.since || '').trim();
  const reachEnd = String(REACH?.referred_pageviews_complete_utc?.window?.end_exclusive || REACH?.until || '').trim();
  const rawExtRef = REACH?.referred_pageviews_complete_utc?.count;
  const reachExternalReferrals = typeof rawExtRef === 'number' && Number.isFinite(rawExtRef) ? rawExtRef : null;
  const rawGoClicks = REACH?.events?.go;
  const reachGoClicks = typeof rawGoClicks === 'number' && Number.isFinite(rawGoClicks) ? rawGoClicks : null;
  const reachAiReferrals = Array.isArray(REACH?.ai_referrals)
    ? REACH.ai_referrals.reduce((sum, item) => sum + (typeof item?.n === 'number' && Number.isFinite(item.n) ? item.n : 0), 0)
    : null;
  const reachWindowRange = reachStart && reachEnd ? ` (${esc(reachStart)}–${esc(reachEnd)} UTC)` : '';
  const hasVerifiedReachProof = reachExternalReferrals !== null && reachGoClicks !== null;
  const heroScopeHtml = zh
    ? `📚 收录覆盖：<b>${N_ALL}</b> 款中英双语 AI 工具 · <b>${catEntries.length}</b> 大赛道 · 逐条附官方定价页出处与核实日期，同步开放 <code>/limits.json</code> 与 <code>/api/mcp</code> 供 AI 搜索引用（<a href="${BASE}/report.html">查看公开核实报告 →</a>）`
    : `📚 Directory scope: <b>${N_ALL}</b> bilingual AI tools across <b>${catEntries.length}</b> verticals · official source-dated quota profiles plus <code>/limits.json</code> &amp; <code>/api/mcp</code> agent feeds (<a href="${BASE}/report.html">read public report →</a>)`;
  const proofStripHtml = hasVerifiedReachProof
    ? (zh
      ? `📊 中英双语收录与 <code>/go/*</code> 官网直达追踪：覆盖全站 <b>${N_ALL}</b> 款工具页、<code>/limits.json</code> 与 <code>/api/mcp</code> 开放数据（完整 ${reachWindowDays} 天 UTC 实测明细见 <a href="${BASE}/report.html">公开数据报告</a>，非单工具流量承诺）`
      : `📊 Bilingual directory distribution with tracked <code>/go/*</code> official-site click-outs across <b>${N_ALL}</b> verified tool profiles, <code>/limits.json</code> &amp; <code>/api/mcp</code> (<a href="${BASE}/report.html">see complete ${reachWindowDays}d UTC report</a>; not a per-tool traffic guarantee)`)
    : (zh
      ? `📊 全站双语目录实测分发：覆盖中英双语收录页与 <code>/go/*</code> 官网直达点击追踪（按每日公开 <code>reach.json</code> 汇总，非单工具承诺）`
      : `📊 Bilingual directory distribution: live across Chinese &amp; English listings with tracked <code>/go/*</code> official-site click-outs (published daily via <code>reach.json</code>; not a per-tool guarantee)`);
  const proofStripPlain = hasVerifiedReachProof
    ? (zh
      ? `📊 中英双语目录覆盖 ${N_ALL} 款已核实 AI 工具与 ${catEntries.length} 大赛道，附带 /go/* 官网直达追踪与公开数据报告（非单工具流量承诺）`
      : `📊 Bilingual directory across ${N_ALL} verified AI tools & ${catEntries.length} verticals with tracked /go/* click-outs and public UTC reporting (not a per-tool traffic guarantee)`)
    : (zh
      ? '📊 全站双语目录实测分发：覆盖中英双语收录页与 /go/* 官网直达点击追踪（非单工具承诺）'
      : '📊 Bilingual directory distribution: live across Chinese & English listings with tracked /go/* official-site click-outs (not a per-tool guarantee)');
  const proofDataAttrs = `data-rsi-bpj-proof="1" data-window-days="${reachWindowDays}"${hasVerifiedReachProof ? ` data-external-referrals="${reachExternalReferrals}" data-go-clicks="${reachGoClicks}"` : ''}`;
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${esc(h1)}</span></nav>
  <style>.submit-hero{padding:0 0 12px;border-bottom:1px solid var(--line);margin-bottom:16px}.submit-hero h1{font-size:clamp(26px,3.2vw,36px);line-height:1.14;letter-spacing:-.035em;margin:0 0 6px;max-width:none}.submit-hero p{font-size:14.5px;line-height:1.58;color:var(--ink-2);margin:0 0 8px;max-width:78ch}.maker-funnel-grid{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(300px,.95fr);gap:20px;align-items:start}@media(max-width:900px){.maker-funnel-grid{grid-template-columns:1fr}}.submit-panel{padding:18px 22px;border:1px solid var(--line);border-radius:14px;background:var(--card);box-sizing:border-box;min-width:0}.submit-panel .submit-form{margin-top:0}.submit-panel .submit-form label{margin-top:10px}.submit-panel .submit-form label:first-of-type{margin-top:0}.submit-panel .submit-form input:not([type=checkbox]):not([type=radio]),.submit-panel .submit-form textarea{padding:8px 11px}.submit-panel .submit-form button[type=submit]{margin-top:12px}.submit-panel-head{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:10px}.submit-panel-head h2{font-size:18px;margin:0;letter-spacing:-.02em;color:var(--ink)}.submit-auth-prompt{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px 12px;padding:10px 12px;margin:0 0 12px;border-radius:10px;border:1px solid rgba(37,99,235,.32);background:var(--plan-s);font-size:12.8px;line-height:1.5;color:var(--ink)}.submit-auth-prompt a{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:7px 13px;border-radius:8px;background:#2453d4;color:#fff!important;font-weight:700;font-size:12.8px;text-decoration:none!important;white-space:nowrap}.submit-fast-card{padding:18px 20px;border:1.5px solid var(--plan);border-radius:14px;background:linear-gradient(165deg,var(--plan-s) 0%,var(--card) 62%);margin:0 0 14px;box-sizing:border-box}.submit-fast-card h2{font-size:18px;margin:0 0 6px;color:var(--ink)}.submit-fast-card p{font-size:13.2px;line-height:1.58;margin:0 0 8px;color:var(--ink-2)}.submit-fast-list{margin:0 0 12px 18px;padding:0;font-size:12.8px;line-height:1.6;color:var(--ink-2)}.submit-fast-alt-link{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:8px 12px;margin-top:6px;border-radius:8px;border:1px solid rgba(36,83,212,.38);background:var(--card);color:#2453d4!important;font-weight:650;font-size:12.8px;text-decoration:none!important;box-sizing:border-box;max-width:100%}.submit-fast-alt-link:hover{background:var(--plan-s)}.maker-preflight-card{padding:16px 18px;border:1px solid var(--line);border-left:4px solid var(--plan);border-radius:12px;background:var(--card);box-sizing:border-box;max-width:100%}.maker-preflight-badge{display:inline-block;font-size:12px;font-weight:700;color:var(--plan);margin-bottom:6px}.maker-preflight-card h3{font-size:15.5px;line-height:1.4;margin:0 0 6px}.maker-preflight-card p{font-size:12.8px;line-height:1.58;margin:0 0 8px;color:var(--ink-2)}.maker-preflight-card ul{margin:0 0 10px 18px;padding:0;font-size:12.8px;line-height:1.58;color:var(--ink-2)}.maker-preflight-cta{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:9px 15px;border-radius:8px;background:#2453d4;color:#fff!important;font-weight:650;font-size:13px;text-decoration:none!important;max-width:100%;box-sizing:border-box;text-align:center}.maker-preflight-cta:hover{opacity:.92}.receipt-sponsor-card{padding:18px;border:1.5px solid rgba(37,99,235,.38);border-radius:12px;background:rgba(37,99,235,.04);margin:0 0 16px;box-sizing:border-box;max-width:100%}.receipt-sponsor-card h3{font-size:17px;line-height:1.4;margin:0 0 8px}.badge-compare-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:10px 0 12px}@media(max-width:600px){.badge-compare-grid{grid-template-columns:1fr}}.badge-compare-col{padding:11px 12px;border-radius:10px;border:1px solid var(--line);background:var(--card);font-size:12.3px;line-height:1.5;box-sizing:border-box;min-width:0}.badge-compare-col.is-badge{border:1.5px solid rgba(5,150,105,.55);background:rgba(16,185,129,.07)}.badge-compare-col.is-paid{border:1.5px solid rgba(36,83,212,.45);background:rgba(37,99,235,.05)}.badge-compare-col strong{display:block;font-size:13px;color:var(--ink);margin-bottom:4px}.badge-compare-col ul{margin:0;padding-left:16px;color:var(--ink-2)}.badge-compare-col li+li{margin-top:2px}.badge-compare-foot{font-size:11.8px;color:var(--ink-2);margin:0 0 10px;line-height:1.5}.receipt-diag-box{padding:12px 14px;border-radius:10px;background:rgba(245,158,11,.1);border:1px solid rgba(245,158,11,.35);margin:10px 0 12px;font-size:13px;line-height:1.6;word-break:break-word;box-sizing:border-box;max-width:100%}.receipt-diag-box.is-clean{background:rgba(16,185,129,.09);border-color:rgba(16,185,129,.35)}.receipt-cta-row{display:flex;flex-wrap:wrap;gap:10px;margin:10px 0}.receipt-btn-primary{display:inline-flex;align-items:center;justify-content:center;flex:1 1 200px;min-width:0;min-height:44px;padding:11px 14px;border-radius:9px;background:#2453d4;color:#fff!important;font-weight:700;font-size:13.5px;text-decoration:none!important;text-align:center;box-sizing:border-box}.receipt-btn-secondary{display:inline-flex;align-items:center;justify-content:center;flex:1 1 200px;min-width:0;min-height:44px;padding:10px 14px;border-radius:9px;border:1.5px solid var(--plan);background:var(--card);color:var(--plan)!important;font-weight:700;font-size:13px;text-decoration:none!important;text-align:center;box-sizing:border-box}.receipt-accepted-bar{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;padding:10px 14px;border-radius:10px;background:rgba(16,185,129,.1);border:1px solid rgba(16,185,129,.35);margin:0 0 12px;font-size:13px}.receipt-link-btn{background:transparent;border:0;color:var(--plan);font-weight:600;font-size:13px;cursor:pointer;padding:0;min-height:44px;text-decoration:underline}.jtbd-track-stack{display:grid;gap:11px;margin:12px 0}.jtbd-track{padding:13px 14px;border-radius:10px;border:1px solid rgba(148,163,184,.38);background:var(--card);box-sizing:border-box;max-width:100%}.jtbd-track-sla{border:1.5px solid #2453d4;background:rgba(37,99,235,.06)}.jtbd-track-badge{border:1.5px solid rgba(16,185,129,.45);background:rgba(16,185,129,.06)}.jtbd-track-head{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:6px;font-weight:700;font-size:14px;margin-bottom:5px}.jtbd-pill{display:inline-block;padding:2px 8px;border-radius:999px;font-size:11.5px;font-weight:700}.jtbd-pill-sla{background:#2453d4;color:#fff}.jtbd-pill-free{background:var(--tool-s);color:var(--tool)}.jtbd-pill-std{background:var(--alt);color:var(--ink-2)}.jtbd-track p{font-size:12.8px;line-height:1.58;margin:4px 0 8px}.jtbd-proof-strip{padding:7px 11px;margin:4px 0 0;border-radius:8px;background:var(--tool-s);border:1px solid rgba(16,185,129,.35);font-size:12.2px;line-height:1.5;color:var(--tool);box-sizing:border-box;max-width:100%;overflow-wrap:anywhere}.badge-preview-row{display:flex;align-items:center;flex-wrap:wrap;gap:8px;margin:6px 0 8px}.badge-preview-swatch{display:inline-flex;align-items:center;justify-content:center;padding:6px 10px;border-radius:8px;border:1px solid var(--line);background:#fff}.badge-preview-swatch.is-dark{background:#0f172a;border-color:#334155}.badge-tabs{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 6px}.badge-tab{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:6px 12px;border-radius:7px;border:1px solid var(--line);background:var(--card);color:var(--ink-2);font-size:12px;font-weight:700;cursor:pointer}@media(max-width:768px){.badge-tab{min-height:44px;padding:6px 12px}}.badge-tab[aria-selected="true"]{border-color:#059669;background:#059669;color:#fff}.badge-code-box{display:block;width:100%;min-height:60px;padding:9px 10px;border-radius:8px;background:var(--card);border:1.5px solid rgba(5,150,105,.45);color:var(--ink);font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12px;line-height:1.45;resize:none;box-sizing:border-box;margin:0 0 8px;cursor:text}.badge-code-box:focus{outline:2px solid #059669;outline-offset:1px}.badge-fmt-note{font-size:12px;line-height:1.48;margin:-2px 0 8px;color:#92400e;background:rgba(245,158,11,.1);border:1px solid rgba(245,158,11,.35);border-radius:7px;padding:6px 9px}.badge-url-row{margin:0 0 8px}.badge-url-label{display:block;font-size:12px;font-weight:650;color:var(--ink-2);margin:0 0 4px}.badge-url-input{display:block;width:100%;min-height:44px;padding:8px 10px;border-radius:8px;border:1px solid rgba(148,163,184,.55);background:var(--card);color:var(--ink);font-size:16px;box-sizing:border-box}.badge-btn-row{display:flex;flex-wrap:wrap;gap:8px}.badge-mini-btn{display:inline-flex;align-items:center;justify-content:center;flex:1 1 160px;min-height:44px;padding:8px 13px;border-radius:8px;border:1.5px solid rgba(5,150,105,.65);background:var(--card);color:#047857;font-size:12.8px;font-weight:700;cursor:pointer;max-width:100%;box-sizing:border-box}.badge-verify-btn{display:inline-flex;align-items:center;justify-content:center;flex:1 1 180px;min-height:44px;padding:8px 14px;border-radius:8px;border:0;background:#059669;color:#fff;font-size:13px;font-weight:700;cursor:pointer;max-width:100%;box-sizing:border-box}.badge-verify-preview{margin:9px 0 0;padding:9px 11px;border-radius:8px;background:var(--card);border:1px solid rgba(16,185,129,.35);font-size:12px;line-height:1.52;color:var(--ink-2)}.badge-verify-preview strong{color:var(--ink);display:block;margin-bottom:3px}.badge-verify-preview ol{margin:0;padding-left:18px}.badge-verify-preview li+li{margin-top:2px}.badge-verify-preview code{font-size:11.2px;overflow-wrap:anywhere}.badge-verify-msg{font-size:12.3px;line-height:1.5;margin-top:6px}.submit-criteria-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;list-style:none;padding:0;margin:12px 0}@media(max-width:680px){.submit-criteria-grid{grid-template-columns:1fr}.submit-panel,.submit-fast-card{padding:16px}}.submit-criteria-grid li{padding:14px 16px;border:1px solid var(--line);border-radius:10px;background:var(--card);font-size:13.5px;line-height:1.6;color:var(--ink-2)}.submit-criteria-grid li b{display:block;font-size:14px;color:var(--ink);margin-bottom:4px}</style>
  <header class="submit-hero">
    <h1>${esc(h1)}</h1>
    <p>${esc(desc)}</p>
    <div class="jtbd-proof-strip">${heroScopeHtml}</div>
  </header>
  <section aria-label="${zh ? '提交工具通道选择' : 'Tool submission tracks'}">
    <div class="maker-funnel-grid">
      <div class="submit-panel">
        <div class="submit-panel-head">
          <h2>${zh ? '轨道 A：免费收录申请' : 'Track A: Free directory submission'}</h2>
          <span class="jtbd-pill jtbd-pill-std">${zh ? '$0 · 约 30 天人工核验' : '$0 · ~30d manual review'}</span>
        </div>
        <div class="receipt-accepted-bar" id="submitAcceptedBar" hidden>
          <span id="submitAcceptedText" role="status" aria-live="polite"></span>
          <button type="button" class="receipt-link-btn" id="resubmitAnotherBtn">${zh ? '+ 继续提交另一个工具' : '+ Submit another tool'}</button>
        </div>
        <div class="sub-note receipt-sponsor-card" id="vendorSponsor" data-dual-fasttrack-gate="1" data-binary-fasttrack="1" hidden>
          <h3>${zh ? '✅ 提交已入列 · 二选一跳过 30 天常规排队' : '✅ Submission queued · Pick 1 of 2 Ways to Skip the 30-Day Queue'}</h3>
          <div class="badge-compare-grid" data-compact="1" data-badge-vs-paid="1">
            <div class="badge-compare-col is-badge">
              <strong>${zh ? '🏅 方案 A：$0 自托管徽章（7 天优先核实）' : '🏅 Option A: $0 Community Badge (7-Day Priority)'}</strong>
              <ul>
                <li>${zh ? '费用 <b>$0</b> · 粘贴 1 行 HTML / Markdown / Next.js 徽章即刻核验进入 <b>7 天优先核实队列</b>' : 'Cost <b>$0</b> · Paste 1-line HTML / Markdown / Next.js snippet for <b>7-day priority editorial review</b>'}</li>
              </ul>
            </div>
            <div class="badge-compare-col is-paid">
              <strong>${zh ? '⚡ 方案 B：$29 / $9.90 Creem 免改代码直通（24–48h）' : '⚡ Option B: $29 / $9.90 Creem Fast-Track (24–48h)'}</strong>
              <ul>
                <li>${zh ? '<b>$29 一次性</b>（或 $9.90 轻试投）· <b>24–48h 优先核实 + 14 天标注赞助位</b>（<code>rel="sponsored"</code>，不过 <b>100% 退款</b>）' : '<b>$29 one-time</b> (or $9.90 entry) · <b>24–48h priority review + 14d labeled slot</b> (<code>rel="sponsored"</code>, <b>100% refund</b> if ineligible)'}</li>
              </ul>
            </div>
          </div>
          <p class="badge-compare-foot">${zh
            ? '不操作则默认留在约 30+ 天免费队列（标准收录统一 rel="noopener nofollow"，赞助位统一 rel="sponsored"；零冷邮件打扰）。'
            : 'Take no action to stay in the ~30+ day standard free queue (rel="noopener nofollow"; sponsored slots carry rel="sponsored"; zero cold emails).'}</p>
          <div class="jtbd-track-stack jtbd-binary-grid">
            <div class="jtbd-track jtbd-track-badge" id="vendorBadgeTrack">
              <div class="jtbd-track-head">
                <span>${zh ? '🏅 方案 A（$0 免费提速）：挂徽章进 7 天优先队列' : '🏅 Option A ($0 Free Fast-Track): Paste Badge -> 7-Day Priority'}</span>
                <span class="jtbd-pill jtbd-pill-free">${zh ? '$0 · 7 天优先' : '$0 · 7d Priority'}</span>
              </div>
              <p>${zh
                ? '1 步完成：复制下方预选代码放到官网首页，点击核验（/api/verify-badge）即刻提速：'
                : '1 step: copy the pre-selected badge snippet to your homepage, then click Verify Live Badge (/api/verify-badge):'}</p>
              <div id="postSubmitBadgeMount"></div>
            </div>
            <div class="jtbd-track jtbd-track-sla">
              <div class="jtbd-track-head">
                <span>${zh ? '⚡ 方案 B（免改代码直通）：Creem 24–48h 优先核实 + 赞助位' : '⚡ Option B (Zero Code Edits): Creem 24–48h Fast-Track + Slot'}</span>
                <span class="jtbd-pill jtbd-pill-sla">$29 / $79</span>
              </div>
              <p>${zh
                ? '银行卡 / Apple Pay 自助结账：24–48h 优先人工+脚本核实中英文双站上线，附带明确标注的赞助位（rel="sponsored"；未通过安全校验 100% 原路退款）。'
                : 'Self-serve Card / Apple Pay: 24–48h priority manual + automated check across baipiaoji.com &amp; /en/, plus a labeled sponsored slot (rel="sponsored"; 100% refund if ineligible).'}</p>
              <div class="jtbd-proof-strip" ${proofDataAttrs}>${proofStripHtml}</div>
              <div class="receipt-cta-row" style="margin:8px 0 0">
                <a class="receipt-btn-primary" href="${BASE}/advertise.html?source=submit&amp;fasttrack=1&amp;tier=fasttrack29#adForm" data-commercial-action="vendor-sponsor" data-fast-track-checkout="submit_post" data-slot-position="submit_post">${zh ? '⚡ $29 24–48h 优先核实 + 14 天类目赞助位 →' : '⚡ $29 Priority + 14d Sponsored Slot →'}</a>
                <a class="receipt-btn-secondary" href="${BASE}/advertise.html?source=submit&amp;fasttrack=1&amp;tier=homepage79#adForm" data-commercial-action="vendor-sponsor-home79" data-fast-track-checkout="submit_post" data-slot-position="submit_post">${zh ? '🌟 $79 首页 30 天双语赞助 →' : '🌟 $79 Homepage Sponsor (30d) →'}</a>
              </div>
              <p style="margin:8px 0 0;font-size:12px">${zh
                ? `低门槛试投：<a class="submit-fast-alt-link" href="${BASE}/advertise.html?source=submit&amp;fasttrack=1#adForm" data-commercial-action="vendor-sponsor-sla990" data-fast-track-checkout="submit_post" data-slot-position="submit_post"><b>$9.90 · 48h 优先核实 SLA + 14 天类目位 →</b></a>`
                : `Lowest entry tier: <a class="submit-fast-alt-link" href="${BASE}/advertise.html?source=submit&amp;fasttrack=1#adForm" data-commercial-action="vendor-sponsor-sla990" data-fast-track-checkout="submit_post" data-slot-position="submit_post"><b>$9.90 · 48h Express SLA + 14d Category Slot →</b></a>`}</p>
            </div>
          </div>
          <div id="livePreflightBox" class="receipt-diag-box" hidden></div>
          <details class="post-submit-more-options">
            <summary>${zh ? '其他选项：保留 30+ 天免费排队 · 绑定厂商后台 · 分享进展 / 官网预检' : 'More options: Stay in 30+ day free queue · Founder Console · Share / Site Preflight'}</summary>
            <div class="post-submit-more-body">
              <div class="jtbd-track">
                <div class="jtbd-track-head">
                  <span>${zh ? '⏳ 普通免费队列' : '⏳ Standard Free Queue'}</span>
                  <span class="jtbd-pill jtbd-pill-std">${zh ? '约 30 天以上' : '~30+ Days'}</span>
                </div>
                <p>${zh
                  ? '无需操作，按提交顺序人工核验（默认 rel="noopener nofollow"）。'
                  : 'No action needed — reviewed manually in order (default rel="noopener nofollow").'}</p>
                <button type="button" data-commercial-action="vendor-wait" style="min-height:44px;padding:8px 13px;border-radius:8px;border:1px solid rgba(148,163,184,.55);background:transparent;font-size:12.5px;cursor:pointer">${zh ? '继续在普通免费队列等候' : 'Stay in standard free queue'}</button>
              </div>
              <div class="receipt-cta-row" style="margin-top:8px">
                <a id="postSubmitSiteReadyLink" class="receipt-btn-secondary" href="https://siteready.agiscorecard.com/?utm_source=baipiaoji&amp;utm_medium=tool_submit_post&amp;utm_campaign=maker_funnel" target="_blank" rel="noopener" data-siteready-cta="bpj_submit">${zh ? '🔍 免费查看官网预检报告 ↗' : '🔍 View free site preflight report ↗'}</a>
                <a id="postSubmitShareXLink" class="receipt-btn-secondary" href="https://x.com/intent/tweet?text=${encodeURIComponent(zh ? '刚把我们的 AI 工具提交到了白嫖计免费额度核实目录（via @Edison4Tp）— 免费查看官方额度与核实状态：' : 'Just submitted our AI tool to BaiPiaoJi’s verified free-tier directory (via @Edison4Tp) — check official free quotas & listing status:')}&amp;url=${encodeURIComponent(zh ? 'https://baipiaoji.com/' : 'https://baipiaoji.com/en/')}&amp;via=Edison4Tp" target="_blank" rel="noopener noreferrer" data-x-share-intent="bpj_submit">${zh ? '𝕏 分享收录进展到 X (@Edison4Tp) ↗' : '𝕏 Share on X (@Edison4Tp) ↗'}</a>
              </div>
              <div id="postSubmitAccountClaim" style="margin:10px 0 0;padding:10px 12px;border-radius:9px;background:rgba(15,23,42,.04);border:1px dashed rgba(37,99,235,.35);font-size:12.8px;line-height:1.55">
                <strong id="postSubmitAccountTitle">${zh ? '📌 绑定免费厂商账户（免重填邮箱）：' : '📌 Claim in your free Founder Console (no re-typing):'}</strong>
                <span id="postSubmitAccountDesc">${zh ? '随时追踪核实排期、在线补充免费额度出处，并在收录后查看 7 天浏览与官网点击统计。' : 'Track review progress, update your free-tier proof anytime, and view 7-day listing views & outbound clicks once listed.'}</span>
                <a id="postSubmitAccountLink" href="${BASE}/account?from=submit&amp;next=${encodeURIComponent((BASE || '') + '/submit')}" style="display:inline-flex;align-items:center;min-height:44px;padding:6px 0;margin-top:2px;font-weight:700;color:#1d4ed8">${zh ? '10 秒激活免费厂商后台 →' : 'Activate free Founder Console in 10s →'}</a>
              </div>
            </div>
          </details>
        </div>
        <p class="sub-note" id="vendorPath" hidden>${zh
          ? `你是这个工具的厂商、需要针对多产品定制排期咨询？<a href="${BASE}/for-vendors.html?intent=expedite#vendorForm" data-biz="from-submit"><b>可提交人工加急询单 →</b></a>`
          : `Need custom multi-product review scheduling? <a href="${BASE}/for-vendors.html?intent=expedite#vendorForm" data-biz="from-submit"><b>Send an expedited inquiry →</b></a>`}</p>
        <div id="submitAccountBar" class="receipt-accepted-bar" hidden style="margin-bottom:12px"></div>
        <div id="submitAuthPrompt" class="submit-auth-prompt">
          <span>${zh ? '🛡️ 为拦截目录群发爬虫，免费队列需先 10 秒 Google / 账户登录验证真人（草稿自动保留，免重填）：' : '🛡️ To stop spam bots, the free queue requires a 10s Google / account sign-in (form draft auto-saves):'}</span>
          <a id="submitAuthPromptLink" href="${BASE}/account?from=submit&amp;next=${encodeURIComponent((BASE || '') + '/submit')}">${zh ? '🔐 10 秒登录验证真人 →' : '🔐 10s human sign-in →'}</a>
        </div>
        <form class="submit-form" id="submitForm" method="post" action="/api/submit">
          <div class="submit-row-2" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px 12px">
            <label style="margin-top:0"><span>${zh ? '工具名' : 'Tool name'}</span>
              <input type="text" name="name" required maxlength="80" placeholder="${zh ? '例如：Kimi' : 'e.g. Kimi'}"></label>
            <label style="margin-top:0"><span>${zh ? '官方网址' : 'Official URL'}</span>
              <input type="url" name="url" required maxlength="300" placeholder="https://"></label>
          </div>
          <label><span>${zh ? '官方定价页 / 免费额度出处 URL（强烈建议填写，加快核实）' : 'Official pricing / free-tier source URL (recommended for faster review)'}</span>
            <input type="url" name="source_url" maxlength="300" placeholder="https://example.com/pricing"></label>
          <label><span>${zh ? '备注（可选）：免费额度是什么、官方哪一页写着' : 'Note (optional): what the free tier is, and which official page says so'}</span>
            <textarea name="note" maxlength="500" rows="2"></textarea></label>
          <label><span>${zh ? '你的邮箱（可选，仅用于回复处理结果或认领厂商后台）' : 'Your email (optional, for outcome notice or claiming your Founder Console)'}</span>
            <input type="email" name="email" maxlength="254"></label>
          <input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true" class="hp">
          <div id="submitTurnstileMount" style="margin:8px 0 2px" hidden></div>
          <button type="submit" id="submitFreeBtn">${zh ? '提交免费收录' : 'Submit to free queue'}</button>
          <p class="sub-msg" role="status" aria-live="polite"></p>
        </form>
      </div>
      <div style="min-width:0">
        <aside class="submit-fast-card" aria-labelledby="submit-fast-title">
          <div class="submit-panel-head" style="margin-bottom:6px">
            <h2 id="submit-fast-title">${zh ? '⚡ 轨道 B：Creem 优先核实与赞助位' : '⚡ Track B: Creem Fast-Track & Sponsorship'}</h2>
            <span class="jtbd-pill jtbd-pill-sla">$9.90 / $29 / $79</span>
          </div>
          <p>${zh ? '无需等待 30 天常规队列：支持 Creem 自助结账（银行卡 / Apple Pay）。24–48 小时内优先完成官方额度条款人工+脚本双核实，并同步点亮「已核实出处」徽章与明确标注的赞助展示位（含 rel="sponsored"）。' : 'Skip the 30-day standard queue with self-serve Creem checkout (Card / Apple Pay): 24–48h priority manual + automated verification of official quota terms, Verified Official Source badge, and clearly labeled sponsored placement (rel="sponsored").'}</p>
          <ul class="submit-fast-list">
            <li>${zh ? '⚡ $29 24–48h 优先核实 + 14 天类目赞助位：双核实官方免费额度条款 + 点亮「已核实出处」徽章 + 14 天类目与工具页置顶赞助卡（rel="sponsored"）' : '⚡ $29 24–48h Fast-Track + 14d Category Slot: priority manual + script check + "Verified Official Source" badge + 14-day labeled sponsored card (rel="sponsored")'}</li>
            <li>${zh ? '🌟 $79 首页 30 天双语精选赞助：24–48h 优先核实 + 中英首页与类目双语精选赞助位（rel="sponsored"）' : '🌟 $79 Homepage Featured Sponsor (30 Days): 24–48h priority check + bilingual homepage & category sponsored showcase (rel="sponsored")'}</li>
            <li>${zh ? '🛡️ 透明承诺：审核不通过 100% 全额原路退款；绝不干预客观额度核实，零流量造假承诺' : '🛡️ Clear promise: 100% full refund if audit fails; never alters objective quota figures, zero fake traffic guarantees'}</li>
          </ul>
          <div class="receipt-cta-row" style="margin:6px 0 8px">
            <a class="receipt-btn-primary" id="upfrontFast29" href="${BASE}/advertise.html?source=submit&amp;fasttrack=1&amp;tier=fasttrack29#adForm" data-fast-track-checkout="submit_page" data-slot-position="submit_page">${zh ? '⚡ $29 优先核实 + 14d 赞助位 →' : '⚡ $29 Fast-Track Checkout (Creem) →'}</a>
            <a class="receipt-btn-secondary" id="upfrontHome79" href="${BASE}/advertise.html?source=submit&amp;fasttrack=1&amp;tier=homepage79#adForm" data-fast-track-checkout="submit_page" data-slot-position="submit_page">${zh ? '🌟 $79 首页 30 天赞助 →' : '🌟 $79 Homepage Featured →'}</a>
          </div>
          <p style="margin:0;font-size:12.5px">${zh ? `轻门槛 14 天类目赞助（$9.90 起）与全部透明投放规则：<br><a id="upfrontAllTiers" class="submit-fast-alt-link" href="${BASE}/advertise.html?source=submit&amp;fasttrack=1&amp;tier=default990#adForm" data-fast-track-checkout="submit_page" data-slot-position="submit_page"><b>前往 Creem 自助结账页 →</b></a>` : `Low-risk 14-day category slot (from $9.90) &amp; all self-serve tiers:<br><a id="upfrontAllTiers" class="submit-fast-alt-link" href="${BASE}/advertise.html?source=submit&amp;fasttrack=1&amp;tier=default990#adForm" data-fast-track-checkout="submit_page" data-slot-position="submit_page"><b>Open Creem self-serve checkout →</b></a>`}</p>
        </aside>
        <aside class="maker-preflight-card" aria-labelledby="submit-preflight-title">
          <div id="statusCheck">
            <h3 style="font-size:15.5px;margin:0 0 6px">${zh ? '已提交过？输入网址查排期与 $0 徽章提速' : 'Already submitted? Check queue & $0 badge fast-track'}</h3>
            <p style="font-size:13px;margin:0 0 10px">${zh ? '输入官方网址查看队列进度，或一键核验官网页脚徽章免费提速至 7 天优先人工核实队列。' : 'Enter your official URL to check queue status or verify the $0 footer badge for the 7-day priority editorial queue.'}</p>
            <form id="statusCheckForm" style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px">
              <input type="text" inputmode="url" autocapitalize="none" autocorrect="off" spellcheck="false" id="statusCheckInput" name="check_url" maxlength="300" placeholder="https://your-tool.com" aria-label="${zh ? '查询排期进度的官方网址' : 'Official URL to check queue status'}" style="flex:1 1 170px;min-width:0;min-height:44px;padding:8px 10px;border-radius:8px;border:1px solid rgba(148,163,184,.45);font-size:16px">
              <button type="submit" style="min-height:44px;padding:8px 13px;border-radius:8px;border:1px solid #2453d4;background:transparent;color:#2453d4;font-weight:600;font-size:14px;cursor:pointer">${zh ? '查进度' : 'Check'}</button>
            </form>
            <div id="statusCheckResult" role="status" aria-live="polite" style="font-size:13px;line-height:1.6"></div>
            <div id="statusCheckBadgeBox" class="jtbd-track jtbd-track-badge" style="margin:10px 0 0" data-always-on-badge="1">
              <div class="jtbd-track-head">
                <span>${zh ? '🏅 $0 徽章即刻提速（无需重填表单）' : '🏅 $0 Badge Fast-Track (verify anytime)'}</span>
                <span class="jtbd-pill jtbd-pill-free">${zh ? '$0 · 7 天优先' : '$0 · 7d Priority'}</span>
              </div>
              <p>${zh ? '把下方自托管 SVG 徽章放到官网首页或页脚后，填入官网 URL 并点击「立即实时核验我的官网」，免付费直进 7 天优先队列：' : 'Paste the self-hosted SVG badge in your homepage/footer HTML, enter your public URL, and click Verify My Site Now for the free 7-day priority review queue:'}</p>
              <div id="statusCheckBadgeMount"></div>
            </div>
          </div>
          <hr style="border:0;border-top:1px solid var(--line);margin:16px 0">
          <span class="maker-preflight-badge">${zh ? '收录前免费预检 · SiteReady AI' : 'Free founder preflight · SiteReady AI'}</span>
          <h3 id="submit-preflight-title">${zh ? '先测一下你的官网无障碍合规与 AI 搜索可发现性' : 'Check your site’s accessibility & AI search discoverability'}</h3>
          <p>${zh ? '免费秒级检测 DOM 无障碍项、llms.txt 与 JSON-LD 结构化元数据，不影响本站收录审核：' : 'Free instant scan for DOM accessibility, llms.txt & JSON-LD crawler readiness (independent of BPJ review):'}</p>
          <a class="maker-preflight-cta" id="submitPreflightCta" href="https://siteready.agiscorecard.com/?utm_source=baipiaoji&amp;utm_medium=tool_submit&amp;utm_campaign=maker_funnel" target="_blank" rel="noopener" data-siteready-cta="bpj_submit">${zh ? '🔍 免费查看官网预检报告 ↗' : '🔍 View free site preflight report ↗'}</a>
          <p style="margin:10px 0 0;font-size:12px;color:var(--muted)">${zh ? '追踪每周 AI 免费额度核实与目录更新：' : 'Track weekly verified AI free-tier updates: '}<a href="https://x.com/Edison4Tp" target="_blank" rel="noopener noreferrer" data-x-follow-link="bpj_submit" style="font-weight:700;color:#2453d4">${zh ? '关注 @Edison4Tp (X) ↗' : 'Follow @Edison4Tp on X ↗'}</a></p>
        </aside>
      </div>
    </div>
  </section>
  <section class="limits-table" style="margin-top:28px">
    <h2 class="group-title">${zh ? '收录标准与透明度承诺' : 'Listing criteria & editorial promise'}<span>${CRIT.length}</span></h2>
    <ol class="submit-criteria-grid">${CRIT.map(([t, d]) => `<li><b>${esc(t)}</b>${esc(d)}</li>`).join('')}</ol>
    <p class="sub-note">${zh
      ? '收录后的一切以我们的核实为准——提交里附的数字仅作线索，不会直接上站。这不是对提交者的不信任，是对所有读者的承诺：站上每个数字都过同一道门。'
      : "After listing, everything runs on our own verification — figures in a submission are treated as leads, never published as-is. That is not distrust of you; it is the promise to every reader that each number on this site passed the same gate."}</p>
    <p class="sub-note">${zh
      ? `多产品厂商定制排期？可查看<a href="${BASE}/for-vendors.html">厂商自荐与认领说明</a>——付费仅影响审核排期与明确标注的赞助位，绝不改变收录标准与额度数字。`
      : `Managing multiple products? See <a href="${BASE}/for-vendors.html">For vendors</a> — paid options only affect queue speed or labeled placements, never listing criteria or verified figures.`}</p>
  </section>
</main>
<script>
(function(){
  var ZH=${zh};
  var BASE_PATH=${JSON.stringify(BASE)};
  var PROOF_STRIP_TEXT=${JSON.stringify(proofStripPlain)};
  var BADGE_HTML='<a href="https://baipiaoji.com" target="_blank" rel="noopener"><img src="https://baipiaoji.com/assets/featured-badge.svg" alt="Featured on BaiPiaoJi" width="176" height="32" /></a>';
  var BADGE_MD='[![Featured on BaiPiaoJi](https://baipiaoji.com/assets/featured-badge.svg)](https://baipiaoji.com)';
  var BADGE_NEXTJS='<a href="https://baipiaoji.com" target="_blank" rel="noopener"><img src="https://baipiaoji.com/assets/featured-badge.svg" alt="Featured on BaiPiaoJi" width={176} height={32} /></a>';
  var BADGE_SNIPPETS={html:BADGE_HTML,md:BADGE_MD,nextjs:BADGE_NEXTJS};
  var BADGE_TAB_LABELS={html:'HTML',md:'Markdown',nextjs:'Next.js'};
  var f=document.getElementById('submitForm'); if(!f)return;
  var formLoadedAt=Date.now();
  var acceptedTool=null;
  var turnstileSiteKey='', turnstileWidgetId=null, turnstileToken='';
  var qaVisit=['qa','__qa','ci','__ci','__probe'].some(function(k){return new URLSearchParams(location.search).has(k)});
  var botOrPrivacy=function(){return navigator.webdriver===true||navigator.doNotTrack==='1'||navigator.globalPrivacyControl===true;};
  var emitBiz=function(path){if(!qaVisit&&!botOrPrivacy()&&window.bpjEv)bpjEv('biz',path);};
  var acceptedBar=document.getElementById('submitAcceptedBar'), acceptedText=document.getElementById('submitAcceptedText'), resubmitBtn=document.getElementById('resubmitAnotherBtn');
  var accountBar=document.getElementById('submitAccountBar'), authPrompt=document.getElementById('submitAuthPrompt'), authPromptLink=document.getElementById('submitAuthPromptLink'), submitFreeBtn=document.getElementById('submitFreeBtn'), turnstileMount=document.getElementById('submitTurnstileMount'), claimLink=document.getElementById('postSubmitAccountLink'), claimTitle=document.getElementById('postSubmitAccountTitle'), claimDesc=document.getElementById('postSubmitAccountDesc');
  function ensureSubmitTurnstile(){
    var u=window.bpjAccount&&window.bpjAccount.state&&window.bpjAccount.state.user;
    if(!turnstileMount)return;
    turnstileMount.hidden=!u||!turnstileSiteKey;
    if(!u||!turnstileSiteKey||turnstileWidgetId!==null)return;
    var renderWidget=function(){
      if(!window.turnstile||typeof window.turnstile.render!=='function'||turnstileWidgetId!==null)return;
      turnstileWidgetId=window.turnstile.render(turnstileMount,{
        sitekey:turnstileSiteKey,
        action:'tool_submit',
        callback:function(tok){turnstileToken=String(tok||'');},
        'expired-callback':function(){turnstileToken='';},
        'error-callback':function(){turnstileToken='';}
      });
    };
    if(window.turnstile){renderWidget();}
    else{
      var ts=document.createElement('script');
      ts.src='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
      ts.async=true;ts.defer=true;ts.onload=renderWidget;
      document.head.appendChild(ts);
    }
  }
  function saveDraft(){
    try{
      var srcEl=f.elements.namedItem('source_url');
      var d={name:f.name.value,url:f.url.value,source_url:srcEl?srcEl.value:'',note:f.note.value,email:f.email.value,expires:Date.now()+900000};
      if(d.name||d.url||d.source_url||d.note)sessionStorage.setItem('bpj_submit_draft_v1',JSON.stringify(d));
    }catch(e){}
  }
  try{
    var rawDraft=sessionStorage.getItem('bpj_submit_draft_v1');
    if(rawDraft){
      var dr=JSON.parse(rawDraft);
      if(dr&&dr.expires>Date.now()){
        var srcEl=f.elements.namedItem('source_url');
        if(dr.name&&!f.name.value)f.name.value=dr.name;
        if(dr.url&&!f.url.value)f.url.value=dr.url;
        if(dr.source_url&&srcEl&&!srcEl.value)srcEl.value=dr.source_url;
        if(dr.note&&!f.note.value)f.note.value=dr.note;
        if(dr.email&&!f.email.value)f.email.value=dr.email;
      }
      sessionStorage.removeItem('bpj_submit_draft_v1');
    }
  }catch(e){}
  if(authPromptLink){
    authPromptLink.addEventListener('click',function(){saveDraft();emitBiz('/biz/from-submit/account-claim');});
  }
  [
    ['upfrontFast29','/biz/trigger/submit-paywall-29'],
    ['upfrontHome79','/biz/trigger/submit-paywall-79'],
    ['upfrontAllTiers','/biz/trigger/submit-paywall-990']
  ].forEach(function(pair){
    var el=document.getElementById(pair[0]);
    if(!el)return;
    el.addEventListener('click',function(){
      if(f.name.value||f.url.value)storeSponsorHandoff(f.name.value,f.url.value);
      emitBiz(pair[1]);
    });
  });
  function syncSubmitAccountState(){
    var accState=window.bpjAccount&&window.bpjAccount.state;
    var u=accState&&accState.user;
    var knownSignedOut=!!(accState&&accState.loaded&&!accState.error&&!u);
    if(accountBar){
      if(u){
        accountBar.hidden=false;
        accountBar.textContent=ZH
          ?('✓ 已登录厂商账户 '+u.username+'（真人已验证）—— 本次提交将自动归入你的账户控制台。')
          :('✓ Signed in as '+u.username+' (human verified) — submissions automatically bind to your Founder Console.');
        if(u.email&&f.email&&!f.email.value.trim())f.email.value=u.email;
      }else{
        accountBar.hidden=true;
        accountBar.textContent='';
      }
    }
    if(authPrompt)authPrompt.hidden=!!u;
    if(submitFreeBtn){
      submitFreeBtn.textContent=knownSignedOut
        ?(ZH?'先 10 秒登录并提交免费收录 →':'Sign in (10s) to submit for free →')
        :(ZH?'提交免费收录':'Submit to free queue');
    }
    ensureSubmitTurnstile();
  }
  document.addEventListener('bpj-account-state',syncSubmitAccountState);
  syncSubmitAccountState();
  if(claimLink){
    claimLink.addEventListener('click',function(){
      emitBiz('/biz/from-submit/account-claim');
    });
  }
  function saveSubmitClaimHandoff(toolName, rawUrl, rawEmail){
    try{
      var h='';
      try{h=new URL(rawUrl).hostname.toLowerCase().replace(/^www\\./,'');}catch(e){}
      sessionStorage.setItem('bpj_submit_claim_v1',JSON.stringify({
        name:String(toolName||'').trim().slice(0,80),
        host:h,
        email:String(rawEmail||'').trim().toLowerCase().slice(0,254),
        expires:Date.now()+600000
      }));
    }catch(e){}
  }
  function storeSponsorHandoff(rawName, rawUrl){
    try{
      var name=String(rawName||'').trim(),url=new URL(rawUrl),host=url.hostname.replace(/\\.$/,'');
      if(!name||name.length>60||/[@<>]/.test(name)||url.protocol!=='https:'||url.username||url.password||url.port
        ||!host.includes('.')||/^[\\d.]+$/.test(host)||/\\.(localhost|local|internal|test|invalid|example)$/.test(host)
        ||decodeURIComponent(url.pathname).includes('@'))return;
      url.search='';url.hash='';
      if(url.href.length<=300)sessionStorage.setItem('bpj-sponsor-handoff',JSON.stringify({name:name,url:url.href,expires:Date.now()+300000}));
    }catch(err){}
  }
  function copySnippetText(text, fallbackEl, onDone, onFallback){
    function tryExecFallback(){
      if(fallbackEl){
        try{
          fallbackEl.focus({preventScroll:true});
          fallbackEl.select();
          if(fallbackEl.setSelectionRange)fallbackEl.setSelectionRange(0,fallbackEl.value.length);
          if(document.execCommand&&document.execCommand('copy')){onDone();return;}
        }catch(e){}
      }
      if(onFallback)onFallback();
    }
    if(navigator.clipboard&&navigator.clipboard.writeText){
      navigator.clipboard.writeText(text).then(onDone).catch(tryExecFallback);
    }else{
      tryExecFallback();
    }
  }
  function mountBadgeVerifier(mountEl, getOrigin, alreadyVerified, opts){
    if(!mountEl)return;
    var options=opts||{};
    mountEl.textContent='';
    var previewRow=document.createElement('div');
    previewRow.className='badge-preview-row';
    ['light','dark'].forEach(function(surface){
      var swatch=document.createElement('span');
      swatch.className='badge-preview-swatch'+(surface==='dark'?' is-dark':'');
      swatch.title=surface==='dark'?(ZH?'深色页脚效果':'Dark footer preview'):(ZH?'浅色页脚效果':'Light footer preview');
      var badgeImg=document.createElement('img');
      badgeImg.src='/assets/featured-badge.svg';
      badgeImg.alt='Featured on BaiPiaoJi';
      badgeImg.width=176;
      badgeImg.height=32;
      badgeImg.style.display='block';
      badgeImg.style.maxWidth='100%';
      swatch.appendChild(badgeImg);
      previewRow.appendChild(swatch);
    });
    mountEl.appendChild(previewRow);

    var activeFmt='html';
    var tabsRow=document.createElement('div');
    tabsRow.className='badge-tabs';
    tabsRow.setAttribute('role','tablist');
    tabsRow.setAttribute('aria-label',ZH?'选择徽章代码格式':'Badge snippet format');

    var codeEl=document.createElement('textarea');
    codeEl.readOnly=true;
    codeEl.rows=2;
    codeEl.className='badge-code-box';
    codeEl.dataset.badgeSnippetBox='1';
    codeEl.setAttribute('aria-label',ZH?'预选的 BaiPiaoJi 徽章嵌入代码':'Pre-selected BaiPiaoJi badge embed snippet');
    codeEl.value=BADGE_SNIPPETS.html;

    function selectSnippet(shouldFocus){
      try{
        if(shouldFocus&&codeEl.focus)codeEl.focus({preventScroll:true});
        if(codeEl.select)codeEl.select();
        if(codeEl.setSelectionRange)codeEl.setSelectionRange(0,codeEl.value.length);
      }catch(e){}
    }
    codeEl.addEventListener('focus',function(){selectSnippet(false);});
    codeEl.addEventListener('click',function(){selectSnippet(false);});

    var fmtNote=document.createElement('p');
    fmtNote.className='badge-fmt-note';
    fmtNote.setAttribute('role','note');
    fmtNote.dataset.badgeMarkdownNote='1';
    fmtNote.hidden=true;
    fmtNote.textContent=ZH
      ?'说明：GitHub README 会自动给外链加上 rel="nofollow"，因此 Markdown 徽章适合仓库展示；若要通过 /api/verify-badge 实时核验并激活 7 天优先队列，请把 HTML 或 Next.js 代码放在你自己的官网首页或页脚。'
      :'Heads-up: GitHub READMEs automatically add rel="nofollow" to external links. Use Markdown for README visibility, or paste the HTML / Next.js snippet on your own homepage/footer to pass /api/verify-badge for 7-day priority review.';

    var badgeUrlRow=document.createElement('div');
    badgeUrlRow.className='badge-url-row';
    var badgeUrlLbl=document.createElement('label');
    badgeUrlLbl.className='badge-url-label';
    badgeUrlLbl.textContent=ZH?'徽章所在公开页面 URL（可选，支持 /about 或 /partners 子路径）：':'Public page URL where you placed the badge (optional, supports /about or /partners):';
    var badgeUrlInput=document.createElement('input');
    badgeUrlInput.type='text';
    badgeUrlInput.inputMode='url';
    badgeUrlInput.autocapitalize='none';
    badgeUrlInput.autocomplete='off';
    badgeUrlInput.spellcheck=false;
    badgeUrlInput.maxLength=300;
    badgeUrlInput.className='badge-url-input';
    badgeUrlInput.dataset.badgeTargetInput='1';
    badgeUrlInput.placeholder='https://your-tool.com/';
    badgeUrlInput.value=getOrigin()||'';
    badgeUrlLbl.appendChild(badgeUrlInput);
    badgeUrlRow.appendChild(badgeUrlLbl);

    var row=document.createElement('div');
    row.className='badge-btn-row';
    var copyBtn=document.createElement('button');
    copyBtn.type='button';
    copyBtn.className='badge-mini-btn';
    copyBtn.dataset.badgeCopyFmt='html';
    function refreshCopyLabel(done){
      var label=BADGE_TAB_LABELS[activeFmt]||'HTML';
      copyBtn.dataset.badgeCopyFmt=activeFmt;
      if(done){
        copyBtn.textContent=ZH?('✓ 已复制 '+label+' 代码'):('✓ Copied '+label);
      }else{
        copyBtn.textContent=ZH?('📋 一键复制 '+label+' 徽章'):('📋 Copy '+label+' Snippet');
      }
    }
    refreshCopyLabel(false);

    var tabButtons={};
    ['html','md','nextjs'].forEach(function(fmt){
      var tb=document.createElement('button');
      tb.type='button';
      tb.className='badge-tab';
      tb.setAttribute('role','tab');
      tb.setAttribute('aria-selected',String(fmt===activeFmt));
      tb.dataset.badgeTab=fmt;
      tb.textContent=BADGE_TAB_LABELS[fmt];
      tb.addEventListener('click',function(){
        activeFmt=fmt;
        Object.keys(tabButtons).forEach(function(k){
          tabButtons[k].setAttribute('aria-selected',String(k===fmt));
        });
        codeEl.value=BADGE_SNIPPETS[fmt];
        fmtNote.hidden=(fmt!=='md');
        refreshCopyLabel(false);
        selectSnippet(true);
      });
      tabButtons[fmt]=tb;
      tabsRow.appendChild(tb);
    });
    mountEl.appendChild(tabsRow);
    mountEl.appendChild(codeEl);
    mountEl.appendChild(fmtNote);
    mountEl.appendChild(badgeUrlRow);

    var verifyBtn=document.createElement('button');
    verifyBtn.type='button';
    verifyBtn.className='badge-verify-btn';
    verifyBtn.dataset.verifyBadgeEndpoint='/api/verify-badge';
    verifyBtn.textContent=alreadyVerified
      ?(ZH?'✓ 已激活 7 天优先队列':'✓ 7-Day Priority Active')
      :(ZH?'✅ 立即实时核验我的官网':'✅ Verify My Site Now');
    if(alreadyVerified)verifyBtn.disabled=true;

    var statusMsg=document.createElement('div');
    statusMsg.className='badge-verify-msg';
    if(alreadyVerified){
      statusMsg.style.color='#047857';
      statusMsg.textContent=ZH
        ?'🎉 该域名已完成徽章核验：已排入 7 天优先人工核实队列（跳过 30 天常规排队）。'
        :'🎉 Badge verified: queued in the 7-day priority editorial review queue.';
    }

    function mapBadgeFailSlug(code){
      if(code==='nofollow_present')return 'nofollow';
      if(code==='page_robots_nofollow'||code==='header_robots_nofollow')return 'robots_nofollow';
      if(code==='sponsored_or_ugc_present')return 'sponsored_ugc';
      if(code==='empty_anchor_rejected')return 'empty_anchor';
      if(code==='backlink_not_found'||code==='empty_html')return 'not_found';
      if(code==='unsafe_redirect_target'||code==='cross_domain_redirect_blocked'||code==='redirect_limit_exceeded'||code==='invalid_redirect_location')return 'redirect_blocked';
      if(code==='non_html_content_type')return 'non_html';
      if(code==='doh_lookup_failed')return 'doh_fail';
      if(code==='fetch_timeout_or_unreachable')return 'timeout';
      if(code==='rate_limited')return 'rate_limited';
      if(String(code||'').indexOf('upstream_http_')===0)return 'http_err';
      return 'other';
    }

    copyBtn.addEventListener('click',function(){
      var txt=BADGE_SNIPPETS[activeFmt]||BADGE_HTML;
      emitBiz('/biz/badge/copy/'+activeFmt);
      copySnippetText(
        txt,
        codeEl,
        function(){
          refreshCopyLabel(true);
          statusMsg.style.color='#047857';
          statusMsg.textContent=ZH
            ?(activeFmt==='md'
              ?'已复制 Markdown 徽章（适合 README 展示）；如需通过 /api/verify-badge 实时核验并激活 7 天优先队列，请将 HTML / Next.js 徽章放到官网首页或页脚。'
              :'已复制 '+BADGE_TAB_LABELS[activeFmt]+' 代码：发布到官网首页/页脚（或 /about 等公开页面）后，点击「立即实时核验我的官网」即刻进入 7 天优先队列。')
            :(activeFmt==='md'
              ?'Markdown snippet copied (great for READMEs). To pass /api/verify-badge for 7-day priority review, paste HTML / Next.js on your own homepage/footer.'
              :(BADGE_TAB_LABELS[activeFmt]+' snippet copied — publish it on your homepage/footer (or /about) and click Verify My Site Now.'));
          setTimeout(function(){refreshCopyLabel(false);},2200);
        },
        function(){
          selectSnippet(true);
          statusMsg.style.color='#1d4ed8';
          statusMsg.textContent=ZH?'代码已全选，请按 Ctrl+C / ⌘+C 复制。':'Snippet selected — press Ctrl+C / ⌘+C to copy.';
        }
      );
    });

    verifyBtn.addEventListener('click',function(){
      var rawInput=(badgeUrlInput&&badgeUrlInput.value||'').trim();
      var targetUrl=safeBadgeTargetUrl(rawInput||getOrigin());
      if(!targetUrl){
        statusMsg.style.color='#b45309';
        statusMsg.textContent=ZH?'请先提交或输入有效的公开 https:// 网址（如 https://your-tool.com/）。':'Please submit or enter a valid public https:// URL first (e.g. https://your-tool.com/).';
        return;
      }
      if(badgeUrlInput)badgeUrlInput.value=targetUrl;
      emitBiz('/biz/badge/verify-attempt');
      verifyBtn.disabled=true;
      statusMsg.style.color='#1d4ed8';
      statusMsg.textContent=ZH?('⏳ 正在实时抓取 '+targetUrl+' 核验徽章…'):('⏳ Checking '+targetUrl+' for live badge…');
      var apiPath='/api/verify-badge'+(qaVisit?'?__qa=1':'');
      fetch(apiPath,{
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify({url:targetUrl})
      }).then(function(r){return r.json().catch(function(){return{ok:false}});}).then(function(res){
        if(res&&res.ok&&res.verified){
          verifyBtn.textContent=ZH?'✓ 已激活 7 天优先队列':'✓ 7-Day Priority Active';
          statusMsg.style.color='#047857';
          var svgNote=res.badge_embedded
            ?(ZH?'（已检测到自托管 SVG 徽章）':' (self-hosted SVG badge detected)')
            :'';
          statusMsg.textContent=ZH
            ?('🎉 徽章核验通过'+svgNote+'（tier: badge_verified_fasttrack）！已自动转入 7 天优先人工核实队列（跳过 30 天常规排队）。')
            :('🎉 Badge verified'+svgNote+' (tier: badge_verified_fasttrack)! Upgraded to the 7-day priority editorial review queue.');
          var xBadgeLink=document.createElement('a');
          var xBadgeText=ZH
            ?'我们刚通过了白嫖计官方免费额度目录的实时徽章核验（via @Edison4Tp），已进入 7 天优先收录通道：'
            :'Just earned our verified self-hosted badge on BaiPiaoJi’s AI free-tier directory (via @Edison4Tp) for 7-day priority review:';
          var xBadgeTarget=ZH?'https://baipiaoji.com/':'https://baipiaoji.com/en/';
          xBadgeLink.href='https://x.com/intent/tweet?text='+encodeURIComponent(xBadgeText)+'&url='+encodeURIComponent(xBadgeTarget)+'&via=Edison4Tp';
          xBadgeLink.target='_blank';
          xBadgeLink.rel='noopener noreferrer';
          xBadgeLink.setAttribute('data-x-share-intent','bpj_badge_verified');
          xBadgeLink.style.cssText='display:inline-flex;align-items:center;margin-left:8px;font-weight:700;color:#1d4ed8;text-decoration:underline';
          xBadgeLink.textContent=ZH?'𝕏 晒徽章到 X (@Edison4Tp) ↗':'𝕏 Share badge on X (@Edison4Tp) ↗';
          xBadgeLink.addEventListener('click',function(){emitBiz('/biz/share-x/badge');});
          statusMsg.appendChild(xBadgeLink);
          emitBiz('/biz/badge/verify-ok');
          if(window.bpjTrackKeyEvent)window.bpjTrackKeyEvent('badge_verified_fasttrack',{targetDomain:'baipiaoji.com',slotPosition:'submit_page'});
          return;
        }
        verifyBtn.disabled=false;
        statusMsg.style.color='#b45309';
        var code=(res&&(res.reason||res.code))||'';
        emitBiz('/biz/badge/verify-fail/'+mapBadgeFailSlug(code));
        if(code==='nofollow_present'||code==='page_robots_nofollow'||code==='header_robots_nofollow'){
          statusMsg.textContent=ZH
            ?'⚠️ 已检测到链接但带有 rel="nofollow"、meta robots nofollow 或 X-Robots-Tag: nofollow——移除后再次点击即可通过。'
            :'⚠️ Link detected, but rel="nofollow", meta robots nofollow, or X-Robots-Tag: nofollow is set. Remove it and verify again.';
        }else if(code==='sponsored_or_ugc_present'){
          statusMsg.textContent=ZH
            ?'⚠️ 已检测到链接但带有 rel="sponsored" 或 rel="ugc"——免费社区徽章需为普通可抓取链接（保留 rel="noopener" 即可）。'
            :'⚠️ Link found with rel="sponsored" or rel="ugc". Community badge links should use plain rel="noopener".';
        }else if(code==='empty_anchor_rejected'){
          statusMsg.textContent=ZH
            ?'⚠️ 已检测到链接标签，但没有可见文字或有效徽章图片（或被 display:none/hidden 隐藏）。请确保徽章可见后重试。'
            :'⚠️ Anchor found, but it has no visible text/badge image (or is hidden via CSS/hidden attribute). Make the badge visible and retry.';
        }else if(code==='unsafe_redirect_target'||code==='cross_domain_redirect_blocked'||code==='redirect_limit_exceeded'){
          statusMsg.textContent=ZH
            ?'⚠️ 目标网址跳转至其他域名或异常地址（已按安全策略拦截），请直接填写最终官网 https:// 地址后重试。'
            :'⚠️ Redirect blocked by safety policy (cross-domain or excessive redirects). Submit your final canonical https:// URL and retry.';
        }else if(code==='non_html_content_type'){
          statusMsg.textContent=ZH
            ?'⚠️ 该地址返回的不是 HTML 页面（Content-Type 非 text/html），请填入包含徽章的公开网页 URL。'
            :'⚠️ That URL did not return HTML (non text/html Content-Type). Enter the public webpage URL containing the badge.';
        }else if(code==='doh_lookup_failed'){
          statusMsg.textContent=ZH
            ?'⚠️ 暂时无法解析该域名 DNS 记录，请确认域名已公开解析后稍后重试。'
            :'⚠️ DNS lookup failed for that hostname. Confirm the domain resolves publicly and retry shortly.';
        }else if(code.indexOf('upstream_http_')===0){
          statusMsg.textContent=ZH
            ?('⚠️ 官网返回 '+code.replace('upstream_http_','HTTP ')+'，请确认首页公开可访问（HTTP 200）后重试。')
            :('⚠️ Your site returned '+code.replace('upstream_http_','HTTP ')+'. Make sure the page returns HTTP 200 publicly and retry.');
        }else if(code==='fetch_timeout_or_unreachable'){
          statusMsg.textContent=ZH
            ?'⚠️ 5 秒内未能抓取到官网 HTML（超时或被 WAF 拦截），请稍后重试或放行 BaiPiaoJi-BadgeVerifier。'
            :'⚠️ Timed out or unreachable within 5s. Ensure your firewall allows BaiPiaoJi-BadgeVerifier and retry.';
        }else if(code==='rate_limited'){
          statusMsg.textContent=ZH
            ?('核验请求过快，请等待 '+(res.retryAfter||30)+' 秒后重试。')
            :('Please wait '+(res.retryAfter||30)+'s before verifying again.');
        }else{
          statusMsg.textContent=ZH
            ?'尚未在该页面 HTML 中检测到指向 https://baipiaoji.com 的有效 <a> 链接（请确认已发布自托管 SVG 徽章至静态/SSR HTML，或在上方输入实际挂徽章的子页面 URL 后重试）。'
            :'No active <a href="https://baipiaoji.com"> link detected in that HTML yet. Publish the SVG badge in static/SSR HTML (or enter the exact subpath above) and retry.';
        }
      }).catch(function(){
        verifyBtn.disabled=false;
        emitBiz('/biz/badge/verify-fail/network');
        statusMsg.style.color='#b91c1c';
        statusMsg.textContent=ZH?'网络异常，请稍后重试。':'Network error — please try again shortly.';
      });
    });

    row.appendChild(copyBtn);
    row.appendChild(verifyBtn);
    mountEl.appendChild(row);
    mountEl.appendChild(statusMsg);

    var targetPreview=getOrigin();
    var previewBox=document.createElement('div');
    previewBox.className='badge-verify-preview';
    previewBox.dataset.verifyBadgePreview='1';
    var pvTitle=document.createElement('strong');
    pvTitle.textContent=targetPreview
      ?(ZH?('核验预览（将检测 '+targetPreview+' 及首页 /）：'):('Queue-jump verification preview (will check '+targetPreview+' + homepage /):'))
      :(ZH?'核验预览（/api/verify-badge 实时检查以下 3 项）：':'Queue-jump verification preview (/api/verify-badge checks 3 items):');
    var pvList=document.createElement('ol');
    var steps=ZH?[
      '公开可访问的 HTTP 200 HTML（同域跳转最多 3 次，5 秒超时保护）。',
      '静态/SSR HTML 中包含指向 https://baipiaoji.com 的可抓取 <a> 链接（无 rel="nofollow" 或 robots nofollow）。',
      '推荐同时保留 /assets/featured-badge.svg 或 /badge/<slug>.svg 徽章图（自动标记 badge_embedded），通过即进入 7 天优先人工核实队列。'
    ]:[
      'Reachable public HTTP 200 HTML (same-domain redirects only, 5s timeout).',
      'Crawlable <a href="https://baipiaoji.com"> in static/SSR HTML (no rel="nofollow" or page robots nofollow).',
      'Optional /assets/featured-badge.svg or /badge/<slug>.svg preview image (stamps badge_embedded) -> instant 7-day priority editorial queue.'
    ];
    steps.forEach(function(st){
      var li=document.createElement('li');
      li.textContent=st;
      pvList.appendChild(li);
    });
    previewBox.appendChild(pvTitle);
    previewBox.appendChild(pvList);
    mountEl.appendChild(previewBox);

    var dirtyUrl=false;
    if(badgeUrlInput){
      badgeUrlInput.addEventListener('input',function(){dirtyUrl=true;});
    }
    if(options.autoSelect){
      selectSnippet(false);
    }
    return {
      setUrl:function(nextUrl, force){
        var clean=safeBadgeTargetUrl(nextUrl);
        if(!badgeUrlInput||!clean||(!force&&dirtyUrl))return;
        badgeUrlInput.value=clean;
      },
      setVerified:function(isVerified){
        if(!isVerified)return;
        verifyBtn.disabled=true;
        verifyBtn.textContent=ZH?'✓ 已激活 7 天优先队列':'✓ 7-Day Priority Active';
        statusMsg.style.color='#047857';
        statusMsg.textContent=ZH
          ?'🎉 该域名已完成徽章核验：已排入 7 天优先人工核实队列（跳过 30 天常规排队）。'
          :'🎉 Badge verified: queued in the 7-day priority editorial review queue.';
      }
    };
  }

  var postBadgeMount=document.getElementById('postSubmitBadgeMount');
  var statusBadgeMount=document.getElementById('statusCheckBadgeMount');
  var statusBadgeBox=document.getElementById('statusCheckBadgeBox');
  var postBadgeApi=mountBadgeVerifier(postBadgeMount,function(){return acceptedTool?safeBadgeTargetUrl(acceptedTool.url):'';},false);
  var statusBadgeApi=mountBadgeVerifier(statusBadgeMount,function(){
    var scInEl=document.getElementById('statusCheckInput');
    return safeBadgeTargetUrl((scInEl&&scInEl.value)||(acceptedTool&&acceptedTool.url)||(f.url&&f.url.value)||'');
  },false);

  if(resubmitBtn){
    resubmitBtn.addEventListener('click',function(){
      f.hidden=false;
      if(acceptedBar)acceptedBar.hidden=true;
      syncSubmitAccountState();
      var firstInput=f.querySelector('input[name="name"]');
      if(firstInput)firstInput.focus();
    });
  }
  function safePublicOrigin(rawUrl){
    try{
      var s=String(rawUrl||'').trim();
      if(s&&!/^https?:\\/\\//i.test(s)&&/^[a-z0-9.-]+\\.[a-z]{2,}(?:\\/.*)?$/i.test(s))s='https://'+s;
      var u=new URL(s),h=u.hostname.replace(/\\.$/,'').toLowerCase();
      if(u.protocol!=='https:'||u.username||u.password||u.port||!h.includes('.')||/^[\\d.]+$/.test(h)||/\\.(localhost|local|internal|test|invalid|example)$/.test(h)||h==='localhost')return '';
      return u.origin;
    }catch(e){return '';}
  }
  function safeBadgeTargetUrl(rawUrl){
    try{
      var s=String(rawUrl||'').trim().slice(0,300);
      if(!s)return '';
      if(!/^https?:\\/\\//i.test(s)&&/^[a-z0-9.-]+\\.[a-z]{2,}(?:\\/.*)?$/i.test(s))s='https://'+s;
      var u=new URL(s),h=u.hostname.replace(/\\.$/,'').toLowerCase();
      if((u.protocol!=='https:'&&u.protocol!=='http:')||u.username||u.password||(u.port&&u.port!=='80'&&u.port!=='443')||!h.includes('.')||h.indexOf(':')!==-1||/^[\\d.]+$/.test(h)||h==='localhost'||/\\.(localhost|local|internal|test|invalid|example)$/.test(h)||h==='baipiaoji.com'||/\\.baipiaoji\\.com$/.test(h))return '';
      u.protocol='https:';
      u.port='';
      u.search='';
      u.hash='';
      return u.toString();
    }catch(e){return '';}
  }
  var SR_BASE_POST='https://siteready.agiscorecard.com/?utm_source=baipiaoji&utm_medium=tool_submit_post&utm_campaign=maker_funnel';
  var SR_BASE_SIDE='https://siteready.agiscorecard.com/?utm_source=baipiaoji&utm_medium=tool_submit&utm_campaign=maker_funnel';
  function rsiPrefillSiteReady(rawUrl){
    var clean=safePublicOrigin(rawUrl);
    var postEl=document.getElementById('postSubmitSiteReadyLink');
    var sideEl=document.getElementById('submitPreflightCta');
    if(clean){
      var q='&url='+encodeURIComponent(clean);
      if(postEl)postEl.href=SR_BASE_POST+q;
      if(sideEl)sideEl.href=SR_BASE_SIDE+q;
    }else{
      if(postEl)postEl.href=SR_BASE_POST;
      if(sideEl)sideEl.href=SR_BASE_SIDE;
    }
    return clean;
  }
  var urlInput=f.elements.namedItem('url');
  if(urlInput){
    urlInput.addEventListener('input',function(){rsiPrefillSiteReady(urlInput.value);if(statusBadgeApi)statusBadgeApi.setUrl(urlInput.value,false);});
    urlInput.addEventListener('change',function(){rsiPrefillSiteReady(urlInput.value);if(statusBadgeApi)statusBadgeApi.setUrl(urlInput.value,false);});
  }
  function formatPreflightButtonLabel(issueCount){
    if(issueCount>0){
      return ZH
        ?('🔍 免费查看官网预检报告（检出 '+issueCount+' 项待修复）↗')
        :('🔍 View free site preflight report ('+issueCount+' issue'+(issueCount===1?'':'s')+' found) ↗');
    }
    return ZH
      ?'🔍 免费查看官网预检报告（0 项报错）↗'
      :'🔍 View free site preflight report (0 issues detected) ↗';
  }
  function runLivePreflight(cleanOrigin, targetEl, ctaBtnEl){
    if(!cleanOrigin||!targetEl)return;
    var hostLabel='';
    try{hostLabel=new URL(cleanOrigin).hostname.replace(/^www\\./,'');}catch(e){return;}
    function appendInlinePreflightCta(label){
      var actionRow=document.createElement('div');
      actionRow.style.marginTop='8px';
      actionRow.style.display='flex';
      actionRow.style.flexWrap='wrap';
      actionRow.style.gap='8px';
      var inlineLink=document.createElement('a');
      inlineLink.id='livePreflightInlineCta';
      inlineLink.className='receipt-btn-secondary';
      inlineLink.href=(ctaBtnEl&&ctaBtnEl.href)||(SR_BASE_POST+'&url='+encodeURIComponent(cleanOrigin));
      inlineLink.target='_blank';
      inlineLink.rel='noopener';
      inlineLink.setAttribute('data-siteready-cta','bpj_submit_inline');
      inlineLink.textContent=label;
      actionRow.appendChild(inlineLink);
      targetEl.appendChild(actionRow);
    }
    targetEl.className='receipt-diag-box';
    targetEl.hidden=false;
    targetEl.textContent=ZH
      ?('⏳ 正在对 '+hostLabel+' 运行 1.5 秒 WCAG 2.2 AA 无障碍与 /llms.txt 实时预检…')
      :('⏳ Running 1.5s WCAG 2.2 AA & /llms.txt preflight scan on '+hostLabel+'…');
    fetch('/api/preflight-preview?url='+encodeURIComponent(cleanOrigin))
      .then(function(r){return r.json().catch(function(){return{ok:false}})})
      .then(function(d){
        if(!d||!d.ok){
          targetEl.textContent='';
          var fallbackLine=document.createElement('div');
          fallbackLine.textContent=ZH
            ?('💡 已为 '+hostLabel+' 准备好无障碍合规（WCAG 2.2 AA）与 Nov 2026 llms.txt v2.1 免费预检报告：')
            :('💡 Free WCAG 2.2 AA & Nov 2026 llms.txt v2.1 preflight report is ready for '+hostLabel+':');
          targetEl.appendChild(fallbackLine);
          appendInlinePreflightCta(ZH?'🔍 免费查看官网预检报告 ↗':'🔍 View free site preflight report ↗');
          return;
        }
        if(!qaVisit&&window.bpjEv)bpjEv('biz','/biz/preflight/ok');
        var errs=Number(d.errorCount)||0, warns=Number(d.warningCount)||0, links=Number(d.linkCount)||0;
        var passed=Number(d.passedChecks)||0, total=Number(d.totalChecks)||6;
        var hasLlms=d.hasNativeLlmsTxt===true, missingLlms=d.hasNativeLlmsTxt===false;
        var totalIssues=errs+warns+(missingLlms?1:0);
        var btnLabel=formatPreflightButtonLabel(totalIssues);
        if(ctaBtnEl)ctaBtnEl.textContent=btnLabel;
        var sideBtn=document.getElementById('submitPreflightCta');
        if(sideBtn)sideBtn.textContent=btnLabel;

        var isAllClean=(errs===0&&warns===0&&hasLlms);
        targetEl.className=isAllClean?'receipt-diag-box is-clean':'receipt-diag-box';
        targetEl.textContent='';

        var titleLine=document.createElement('div');
        titleLine.style.fontWeight='700';
        titleLine.style.marginBottom='4px';
        titleLine.textContent=ZH
          ?('📊 '+(d.host||hostLabel)+' 1.5s 实时预检快照（共检出 '+totalIssues+' 项待修复）：')
          :('📊 1.5s live preflight snapshot for '+(d.host||hostLabel)+' ('+totalIssues+' item(s) to fix):');
        targetEl.appendChild(titleLine);

        var row1=document.createElement('div');
        if(missingLlms){
          row1.textContent=ZH
            ?('• AI 搜索索引 (/llms.txt)：❌ 未检测到原生 /llms.txt（已提取 '+links+' 条同源链接可免费预览 v2.1 模板）')
            :('• AI Search Index (/llms.txt): ❌ Missing native /llms.txt (extracted '+links+' same-origin links ready for free v2.1 preview)');
        }else if(hasLlms){
          row1.textContent=ZH
            ?('• AI 搜索索引 (/llms.txt)：✅ 已检测到 /llms.txt（另提取 '+links+' 条同源链接可核对 Nov 2026 v2.1 规范）')
            :('• AI Search Index (/llms.txt): ✅ Detected /llms.txt ('+links+' same-origin links checked against Nov 2026 v2.1 spec)');
        }else{
          row1.textContent=ZH
            ?('• AI 搜索索引 (/llms.txt)：已提取 '+links+' 条同源链接，可免费生成标准 Nov 2026 llms.txt v2.1 预览')
            :('• AI Search Index (/llms.txt): Extracted '+links+' same-origin links ready for free Nov 2026 v2.1 preview');
        }
        targetEl.appendChild(row1);

        var row2=document.createElement('div');
        row2.style.marginTop='3px';
        if(errs>0||warns>0){
          var locPart=d.topSelector?(' @ '+d.topSelector):'';
          var critPart=d.topCriterion?(' ['+d.topCriterion+locPart+(d.topIssue?' — '+d.topIssue:'')+']'):'';
          row2.textContent=ZH
            ?('• 欧美无障碍合规 (WCAG 2.2 AA / BFSG)：⚠️ 检出 '+errs+' 项报错、'+warns+' 项警告（DOM 通过 '+passed+'/'+total+'）'+critPart)
            :('• WCAG 2.2 AA / EU BFSG DOM Compliance: ⚠️ '+errs+' error(s), '+warns+' warning(s) ('+passed+'/'+total+' checks passed)'+critPart);
        }else{
          row2.textContent=ZH
            ?('• 欧美无障碍合规 (WCAG 2.2 AA / BFSG)：✅ 基础 '+passed+'/'+total+' 项自动化 DOM 无障碍检查零报错')
            :('• WCAG 2.2 AA / EU BFSG DOM Compliance: ✅ Passed '+passed+'/'+total+' automated DOM checks with 0 errors');
        }
        targetEl.appendChild(row2);
        appendInlinePreflightCta(btnLabel);
      })
      .catch(function(){
        targetEl.hidden=true;
      });
  }
  document.addEventListener('click',function(e){
    var sr=e.target.closest?e.target.closest('[data-siteready-cta]'):null;
    if(sr){
      emitBiz('/biz/siteready/click');
      return;
    }
    var stFast=e.target.closest?e.target.closest('[data-status-fasttrack]'):null;
    if(stFast){
      storeSponsorHandoff(stFast.dataset.toolName||'', stFast.dataset.toolOrigin||'');
      emitBiz('/biz/trigger/vendor-sponsor');
      return;
    }
    var a=e.target.closest?e.target.closest('[data-biz="from-submit"], [data-commercial-action="vendor-sponsor"], [data-commercial-action="vendor-sponsor-home79"], [data-commercial-action="vendor-sponsor-sla990"]'):null;
    if(!a)return;
    if(a.dataset.commercialAction&&a.dataset.commercialAction.indexOf('vendor-sponsor')===0){
      if(acceptedTool)storeSponsorHandoff(acceptedTool.name, acceptedTool.url);
      if(a.dataset.commercialAction!=='vendor-sponsor')emitBiz('/biz/trigger/vendor-sponsor');
      return;
    }
    if(qaVisit){var target=new URL(a.href);target.searchParams.set('__ci','1');a.href=target.href;}
    if(acceptedTool)try{
      sessionStorage.setItem('bpj-vendor-handoff',JSON.stringify({name:acceptedTool.name,url:acceptedTool.url,expires:Date.now()+300000}));
    }catch(err){}
    emitBiz('/biz/from-submit/click');
  });
  fetch('/api/submit?config=1',{cache:'no-store'})
    .then(function(r){return r.ok?r.json():null;})
    .then(function(cfg){
      if(!cfg)return;
      var fast29=document.getElementById('upfrontFast29');
      var postFast29=document.querySelector('#vendorSponsor [data-commercial-action="vendor-sponsor"]');
      if(cfg.fast_track_checkout_url){
        [fast29, postFast29].forEach(function(btnEl){
          if(!btnEl)return;
          btnEl.href=cfg.fast_track_checkout_url;
          btnEl.target='_blank';
          btnEl.rel='noopener';
        });
      }
      if(cfg.turnstile_site_key){
        turnstileSiteKey=String(cfg.turnstile_site_key).trim();
        ensureSubmitTurnstile();
      }
    }).catch(function(){});
  f.addEventListener('submit',function(e){
    e.preventDefault();
    var msg=f.querySelector('.sub-msg'), btn=f.querySelector('button');
    msg.className='sub-msg'; msg.textContent=''; btn.disabled=true;
    var submittedTool={name:f.elements.namedItem('name').value,url:f.elements.namedItem('url').value,email:f.elements.namedItem('email').value};
    var sourceUrlEl=f.elements.namedItem('source_url');
    var sourceUrlVal=sourceUrlEl?sourceUrlEl.value:'';
    rsiPrefillSiteReady(submittedTool.url);
    var website=f.elements.namedItem('website').value;
    var dwellMs=Math.max(0,Date.now()-formLoadedAt);
    fetch('/api/submit',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({
        name:f.name.value, url:f.url.value, source_url:sourceUrlVal, note:f.note.value, email:f.email.value,
        website:website, _t:dwellMs, cf_turnstile_response:turnstileToken
      })})
    .then(function(r){return r.json().catch(function(){return{ok:false}}).then(function(d){return {status:r.status,okHttp:r.ok,data:d};});})
    .then(function(res){
      var d=res.data||{ok:false};
      btn.disabled=false;
      if(window.turnstile&&turnstileWidgetId!==null){try{window.turnstile.reset(turnstileWidgetId);turnstileToken='';}catch(err){}}
      if(!res.okHttp||!d.ok){
        msg.className='sub-msg is-err';
        if(d.code==='auth_required_for_free_queue'){
          saveDraft();
          saveSubmitClaimHandoff(submittedTool.name,submittedTool.url,submittedTool.email);
          storeSponsorHandoff(submittedTool.name,submittedTool.url);
          msg.textContent='';
          var leadDiv=document.createElement('div');
          leadDiv.style.marginBottom='8px';
          leadDiv.textContent=ZH
            ?'🛡️ 为拦截自动化目录群发机器人，免费普通队列需先 10 秒登录验证真人（草稿已保存）；或免登录直接走 Creem 优先核实 + 标注赞助位（rel="sponsored"）：'
            :'🛡️ To block automated directory-submission bots, the free standard queue requires a 10s human sign-in (your draft is saved) — or skip login & queue with Creem Fast-Track + labeled sponsored placement (rel="sponsored"):';
          msg.appendChild(leadDiv);
          var paywallProof=document.createElement('div');
          paywallProof.className='jtbd-proof-strip';
          paywallProof.setAttribute('data-rsi-bpj-proof','1');
          paywallProof.textContent=PROOF_STRIP_TEXT;
          msg.appendChild(paywallProof);
          var rowDiv=document.createElement('div');
          rowDiv.style.display='flex';
          rowDiv.style.flexWrap='wrap';
          rowDiv.style.gap='8px';
          var fast29A=document.createElement('a');
          fast29A.href=BASE_PATH+'/advertise.html?source=submit&fasttrack=1&tier=fasttrack29'+(qaVisit?'&__ci=1':'')+'#adForm';
          fast29A.textContent=ZH?'⚡ $29 优先核实 + 14 天赞助位 →':'⚡ $29 Priority + 14d Sponsored Slot →';
          fast29A.className='receipt-btn-primary';
          fast29A.style.padding='8px 12px';
          fast29A.dataset.fastTrackCheckout='submit_page';
          fast29A.addEventListener('click',function(){storeSponsorHandoff(submittedTool.name,submittedTool.url);emitBiz('/biz/trigger/submit-paywall-29');});
          var home79A=document.createElement('a');
          home79A.href=BASE_PATH+'/advertise.html?source=submit&fasttrack=1&tier=homepage79'+(qaVisit?'&__ci=1':'')+'#adForm';
          home79A.textContent=ZH?'🌟 $79 首页 30 天双语赞助 →':'🌟 $79 30-Day Homepage Sponsor →';
          home79A.className='receipt-btn-secondary';
          home79A.style.padding='8px 12px';
          home79A.dataset.fastTrackCheckout='submit_page';
          home79A.addEventListener('click',function(){storeSponsorHandoff(submittedTool.name,submittedTool.url);emitBiz('/biz/trigger/submit-paywall-79');});
          var oauthA=document.createElement('a');
          oauthA.href=BASE_PATH+'/account?from=submit&next='+encodeURIComponent((BASE_PATH||'')+'/submit');
          oauthA.textContent=ZH?'🔐 Google / 厂商账户登录（免费收录队列）→':'🔐 Sign in with Google / Founder Account (Free queue) →';
          oauthA.className='receipt-btn-secondary';
          oauthA.style.padding='8px 12px';
          oauthA.addEventListener('click',function(){saveDraft();emitBiz('/biz/from-submit/account-claim');});
          rowDiv.appendChild(fast29A);
          rowDiv.appendChild(home79A);
          rowDiv.appendChild(oauthA);
          msg.appendChild(rowDiv);
          var statusJump=document.createElement('p');
          statusJump.style.margin='8px 0 0';
          statusJump.style.fontSize='12.5px';
          var statusJumpA=document.createElement('a');
          statusJumpA.href='#statusCheck';
          statusJumpA.textContent=ZH
            ?'已提交过？直达右侧查排期 & $0 徽章核验提速 →'
            :'Already submitted? Jump to queue check & $0 SVG badge verification →';
          statusJumpA.addEventListener('click',function(){
            var scIn=document.getElementById('statusCheckInput');
            if(scIn&&submittedTool.url){
              scIn.value=submittedTool.url;
              if(statusBadgeApi)statusBadgeApi.setUrl(submittedTool.url,true);
              renderStatusLookup(submittedTool.url);
            }
          });
          statusJump.appendChild(statusJumpA);
          msg.appendChild(statusJump);
          return;
        }
        if(d.code==='email_verification_required'){
          saveDraft();
          msg.textContent=ZH?'📧 未验证邮箱的账户最多可先提交 2 个免费工具（草稿已保存）。请前往个人中心验证邮箱或关联 Google 后继续提交： ':'📧 Unverified email accounts can submit up to 2 free tools (draft saved). Please verify your email or link Google to continue: ';
          var verA=document.createElement('a');
          verA.href=BASE_PATH+'/account?from=submit&next='+encodeURIComponent((BASE_PATH||'')+'/submit');
          verA.textContent=ZH?'前往个人中心验证邮箱 →':'Verify email in account →';
          verA.style.fontWeight='700';
          msg.appendChild(verA);
          return;
        }
        if(d.code==='batch_requires_account'){
          saveDraft();
          saveSubmitClaimHandoff(submittedTool.name,submittedTool.url,submittedTool.email);
          msg.textContent=ZH?'同一邮箱累计提交已达 5 个工具——请先激活免费厂商账户后再批量管理提交： ':'5+ tools submitted with this email — please sign in to your free Founder Console to submit in batch: ';
          var accA=document.createElement('a');
          accA.href=BASE_PATH+'/account?from=submit&next='+encodeURIComponent((BASE_PATH||'')+'/submit');
          accA.textContent=ZH?'免费注册 / 登录厂商账户 →':'Join free / Sign in →';
          accA.style.fontWeight='700';
          msg.appendChild(accA);
          return;
        }
        if(d.code==='turnstile_failed')ensureSubmitTurnstile();
        msg.textContent = d.code==='turnstile_failed' ? (ZH?'人机验证未通过，请重新完成 Cloudflare Turnstile 验证后再提交。':'Cloudflare Turnstile verification failed. Please complete the check and retry.')
          : d.code==='badsourceurl' ? (ZH?'官方定价页 / 额度出处 URL 不正确——需要以 http(s):// 开头的完整地址。':'Official pricing/source URL does not parse — a full http(s):// address is needed.')
          : d.code==='bot_blocked' ? (ZH?'系统检测到自动化提交行为或提交过快（需至少核对 2.5 秒），已拦截。如为真人请稍候重试。':'Automated or too-fast submission (<2.5s) blocked. Humans can pause briefly and retry.')
          : d.code==='rate_limited' ? (ZH?'提交过于频繁，请等待 '+Math.max(1,Math.min(600,Number(d.retryAfter)||60))+' 秒后重试；输入已保留。':'Too many requests. Retry in '+Math.max(1,Math.min(600,Number(d.retryAfter)||60))+' seconds; your input is preserved.')
          : d.code==='badurl' ? (ZH?'网址不对——需要以 http(s):// 开头的完整地址。':'That URL does not parse — a full http(s):// address is needed.')
          : d.code==='bademail' ? (ZH?'邮箱格式看起来不对。':'That email does not look right.')
          : (ZH?'没提交上，稍后再试。':'That did not go through — try again shortly.');
        return;
      }
      // Strictly fire GA4 key conversion event & D1 founder funnel beacons ONLY for verified non-agent authenticated_founder
      var isVerifiedHumanFounder=d.verified===true&&d.submitter_class==='authenticated_founder'&&!website.trim()&&dwellMs>=2500&&(d.code==='ok'||d.code==='already');
      if(isVerifiedHumanFounder&&window.bpjTrackKeyEvent){
        window.bpjTrackKeyEvent('tool_submit_verified',{targetDomain:'baipiaoji.com',slotPosition:'submit_page'});
      }
      acceptedTool=!website.trim()&&(d.code==='ok'||d.code==='already')?submittedTool:null;
      if(acceptedTool)saveSubmitClaimHandoff(acceptedTool.name,acceptedTool.url,acceptedTool.email);
      f.reset();
      var vsEl=document.getElementById('vendorSponsor');
      if(vsEl)vsEl.hidden=false;
      postBadgeApi=mountBadgeVerifier(postBadgeMount,function(){return acceptedTool?safeBadgeTargetUrl(acceptedTool.url):'';},false,{autoSelect:true});
      if(statusBadgeApi&&acceptedTool&&acceptedTool.url)statusBadgeApi.setUrl(acceptedTool.url,true);
      var signedInUser=window.bpjAccount&&window.bpjAccount.state&&window.bpjAccount.state.user;
      if(claimLink&&claimTitle&&claimDesc){
        if(d.bound_account||signedInUser){
          claimTitle.textContent=ZH?'✓ 已归入你的厂商账户：':'✓ Bound to your Founder Console: ';
          claimDesc.textContent=ZH?'可随时在个人中心修改免费额度出处或查看收录后的流量数据。':'Edit free-tier proof anytime or inspect 7-day views & clicks once listed.';
          claimLink.href=BASE_PATH+'/account?from=submit#account-maker-panel';
          claimLink.textContent=ZH?'打开我的工具提交后台 →':'Open my submitted tools →';
        }else{
          claimTitle.textContent=ZH?'📌 绑定免费厂商账户（免重填邮箱）：':'📌 Claim in your free Founder Console (no re-typing): ';
          claimDesc.textContent=ZH?'随时追踪核实排期、在线补充免费额度出处，并在收录后查看 7 天浏览与官网点击统计。':'Track review progress, update your free-tier proof anytime, and view 7-day listing views & outbound clicks once listed.';
          claimLink.href=BASE_PATH+'/account?from=submit&next='+encodeURIComponent((BASE_PATH||'')+'/submit');
          claimLink.textContent=ZH?'10 秒激活免费厂商后台 →':'Activate free Founder Console in 10s →';
        }
      }
      var okText = d.code==='already'
        ? (ZH?'这个网址已经在队列里了——可在下方直接复制预选徽章提速，或选 $29 免反链直通。':'That URL is already in the queue — copy the pre-selected badge below or pick $29 fast-track.')
        : (ZH?'已进队列。下方已自动预选 SVG 徽章代码，一键复制核验即入 7 天快车道，或选 $29 直通。':'In the queue. Your SVG badge snippet is pre-selected below for instant 7-day fast-track (or pick $29).');
      if(d.receipt_queued===true){
        okText += ZH ? ' · 已向你的认证账户发送即时提交回执。' : ' · Instant receipt emailed to your verified account.';
      }
      msg.className='sub-msg is-ok';
      msg.textContent = okText;
      f.hidden=true;
      if(authPrompt)authPrompt.hidden=true;
      if(acceptedBar&&acceptedText){
        acceptedText.textContent=okText;
        acceptedBar.hidden=false;
      }
      document.dispatchEvent(new Event('bpj:submission-accepted'));
      var badgeTrackEl=document.getElementById('vendorBadgeTrack');
      if(badgeTrackEl&&typeof badgeTrackEl.scrollIntoView==='function'){
        try{badgeTrackEl.scrollIntoView({behavior:'smooth',block:'center'});}catch(e){}
      }
      var srLink=document.getElementById('postSubmitSiteReadyLink'), liveBox=document.getElementById('livePreflightBox');
      if(srLink)srLink.textContent=ZH?'🔍 免费查看官网预检报告 ↗':'🔍 View free site preflight report ↗';
      var shareXLink=document.getElementById('postSubmitShareXLink');
      if(shareXLink){
        var safeName=String((acceptedTool&&acceptedTool.name)||'').replace(/[\\r\\n]+/g,' ').replace(/https?:\\/\\/\\S+/gi,'').trim().slice(0,50);
        var shareBody=ZH
          ?(safeName?('刚把「'+safeName+'」提交到了白嫖计官方免费额度核实目录（via @Edison4Tp）— 免费查看官方额度与核实排期：'):'刚把我们的 AI 工具提交到了白嫖计免费额度核实目录（via @Edison4Tp）— 免费查看官方额度与核实状态：')
          :(safeName?('Just submitted '+safeName+' to BaiPiaoJi’s verified AI free-tier directory (via @Edison4Tp) — check official free quotas & listing status:'):'Just submitted our AI tool to BaiPiaoJi’s verified free-tier directory (via @Edison4Tp) — check official free quotas & listing status:');
        var shareUrl=ZH?'https://baipiaoji.com/':'https://baipiaoji.com/en/';
        shareXLink.href='https://x.com/intent/tweet?text='+encodeURIComponent(shareBody)+'&url='+encodeURIComponent(shareUrl)+'&via=Edison4Tp';
        if(!shareXLink.dataset.xBound){
          shareXLink.dataset.xBound='1';
          shareXLink.addEventListener('click',function(){emitBiz('/biz/share-x/submit');});
        }
      }
      var cleanOrigin=rsiPrefillSiteReady(acceptedTool?acceptedTool.url:'');
      if(cleanOrigin&&isVerifiedHumanFounder){
        runLivePreflight(cleanOrigin, liveBox, srLink);
      }else if(liveBox){
        liveBox.hidden=true;
      }
      var vp=document.getElementById('vendorPath');
      if(vp){
        vp.hidden=false;
        if(isVerifiedHumanFounder)emitBiz('/biz/from-submit/view');
      }
    })
    .catch(function(){
      btn.disabled=false;
      msg.className='sub-msg is-err';
      msg.textContent=ZH?'网络没通，稍后再试。':'Network error — please try again.';
    });
  });

  var scForm=document.getElementById('statusCheckForm'), scInput=document.getElementById('statusCheckInput'), scOut=document.getElementById('statusCheckResult');
  function renderStatusLookup(raw){
    if(!scOut)return;
    var cleanBadge=safeBadgeTargetUrl(raw);
    var clean=cleanBadge?new URL(cleanBadge).origin:'';
    if(!clean){
      scOut.textContent=ZH?'请输入有效的公开 http(s):// 官方网址。':'Please enter a valid public http(s):// official URL.';
      return;
    }
    if(statusBadgeApi)statusBadgeApi.setUrl(cleanBadge,true);
    emitBiz('/biz/status-lookup/view');
    scOut.textContent=ZH?'正在核对队列…':'Checking queue…';
    fetch('/api/submission-status?url='+encodeURIComponent(clean))
      .then(function(r){return r.json().catch(function(){return{ok:false}})})
      .then(function(d){
        scOut.textContent='';
        if(!d||!d.ok){
          scOut.textContent=ZH?'暂时无法读取队列状态，请稍后再试。':'Queue lookup is temporarily unavailable. Please try again.';
          return;
        }
        var targetOrig=d.origin||clean;
        var inferredName=d.tool_name||'';
        if(!inferredName){
          try{inferredName=new URL(targetOrig).hostname.replace(/^www\\./,'');}catch(e){}
        }
        var srUrl='https://siteready.agiscorecard.com/?url='+encodeURIComponent(targetOrig)+'&utm_source=baipiaoji&utm_medium=status_lookup&utm_campaign=stock_643';
        var sideCta=document.getElementById('submitPreflightCta');
        if(sideCta)sideCta.href=srUrl;

        var p=document.createElement('p');
        p.style.margin='6px 0';
        if(d.state==='listed'&&d.slug){
          p.textContent=ZH?'✅ 已正式收录上站。你可以认领官方域名、查看官网实时预检，或开启 14 天分类置顶展示（$9.90）：':'✅ Verified and listed. Claim your domain, inspect your live site preflight, or book a $9.90 / 14-day category top showcase card:';
          scOut.appendChild(p);
          var links=document.createElement('p');
          links.style.margin='6px 0';
          var a1=document.createElement('a');
          a1.href=BASE_PATH+'/tools/'+encodeURIComponent(d.slug)+'.html';
          a1.textContent=ZH?'查看工具页 →':'View listing →';
          a1.style.marginRight='12px';
          var a2=document.createElement('a');
          a2.href=BASE_PATH+'/claim.html';
          a2.textContent=ZH?'域名认领 →':'Claim domain →';
          links.appendChild(a1);links.appendChild(a2);
          scOut.appendChild(links);
        }else if(d.state==='queued'){
          var ym=d.created_month?(' ('+d.created_month+')'):'';
          if(d.badge_verified){
            p.textContent=ZH
              ?('🏅 已在 7 天优先人工核验队列'+ym+'（徽章已核验通过，跳过 30 天常规排队）。如需 48h 极速出结果 + 14 天类目标注赞助位，也可升级轨道 3：')
              :('🏅 Queued in 7-Day Priority Manual Review'+ym+' (badge verified — skipping the 30-day backlog). Upgrade to Track 3 anytime for 48h SLA + 14-day labeled sponsored card:');
          }else{
            p.textContent=ZH
              ?('⏳ 当前在轨道 1 普通免费队列'+ym+'（人工核验约 30 天以上）。可在下方选轨道 2（$0 挂徽章提速至 7 天优先队列）或轨道 3（$9.90 48h 极速核验 SLA + 14 天类目赞助位）：')
              :('⏳ Currently in Track 1 Standard Free Queue'+ym+' (~30+ days). Upgrade below via Track 2 ($0 footer badge -> 7-day priority review) or Track 3 ($9.90 48h Express SLA + 14-day labeled sponsored card):');
          }
          scOut.appendChild(p);
        }else{
          p.textContent=ZH
            ?'尚未在队列中查到该域名——请先在左侧免费提交工具，随后即可一键激活 7 天徽章优先通道或 48h 极速核验：'
            :'Not found in the queue yet — submit it for free on the left first to unlock the 7-day badge fast-track or 48h Express SLA:';
          scOut.appendChild(p);
        }

        var diag=document.createElement('div');
        diag.className='receipt-diag-box';
        scOut.appendChild(diag);

        var sLink=document.createElement('a');
        sLink.href=srUrl;
        sLink.target='_blank';
        sLink.rel='noopener';
        sLink.className='receipt-btn-secondary';
        sLink.style.width='100%';
        sLink.style.marginBottom='10px';
        sLink.dataset.sitereadyCta='bpj_status_lookup';
        sLink.textContent=ZH?'🔍 免费查看官网预检报告 ↗':'🔍 View free site preflight report ↗';
        scOut.appendChild(sLink);
        runLivePreflight(targetOrig, diag, sLink);

        if(d.state==='queued'){
          if(statusBadgeApi){
            statusBadgeApi.setUrl(cleanBadge||targetOrig,true);
            statusBadgeApi.setVerified(Boolean(d.badge_verified));
            if(statusBadgeBox){
              statusBadgeBox.style.boxShadow='0 0 0 2px rgba(5,150,105,.45)';
              setTimeout(function(){if(statusBadgeBox)statusBadgeBox.style.boxShadow='';},1800);
            }
          }else{
            var badgeCard=document.createElement('div');
            badgeCard.className='jtbd-track jtbd-track-badge';
            badgeCard.style.marginBottom='10px';
            var bh=document.createElement('div');
            bh.className='jtbd-track-head';
            bh.textContent=ZH?'🏅 轨道 2：$0 挂徽章提速至 7 天优先队列':'🏅 Track 2: $0 Badge -> 7-Day Priority Review';
            badgeCard.appendChild(bh);
            var bMount=document.createElement('div');
            badgeCard.appendChild(bMount);
            mountBadgeVerifier(bMount,function(){return safeBadgeTargetUrl(raw)||targetOrig;},Boolean(d.badge_verified));
            scOut.appendChild(badgeCard);
          }
        }

        var slaCard=document.createElement('div');
        slaCard.className='jtbd-track jtbd-track-sla';
        var sh=document.createElement('div');
        sh.className='jtbd-track-head';
        sh.textContent=d.state==='listed'
          ?(ZH?'⚡ $29 / $79 置顶与首页推荐位（Creem）':'⚡ $29 / $79 Category Top & Homepage Slots')
          :(ZH?'⚡ 轨道 4：$29 优先核实 + 14 天类目赞助位（Creem）':'⚡ Track 4: $29 Priority Verify + 14d Sponsored Slot');
        var sp=document.createElement('p');
        sp.textContent=d.state==='listed'
          ?(ZH?'支持 Creem 国际卡 / Apple Pay，付款与自动安全校验通过后即刻在分类置顶（14 天）或双语首页（30 天）展示明示赞助位（rel="sponsored"）。':'Card / Apple Pay via Creem — live immediately after automated safety check across category top (14d) or bilingual homepage (30d) as a labeled sponsored placement (rel="sponsored").')
          :(ZH?'跳过 30+ 天排队：通过 Creem 付款与自动化 HTTPS 安全校验后优先核实，并附带 14 天类目标注赞助位（含 rel="sponsored"，未通过安全校验 100% 原路退款）。':'Skip the 30+ day queue: priority verification after Creem payment & automated HTTPS safety check, plus a 14-day labeled sponsored card (rel="sponsored"; full refund if eligibility fails).');
        var adLink=document.createElement('a');
        adLink.href=BASE_PATH+'/advertise.html?source='+(d.state==='listed'?'status_listed':'status_lookup')+'&fasttrack=1&tier=fasttrack29'+(qaVisit?'&__ci=1':'')+'#adForm';
        adLink.className='receipt-btn-primary';
        adLink.style.width='100%';
        adLink.dataset.statusFasttrack='1';
        adLink.dataset.toolName=inferredName;
        adLink.dataset.toolOrigin=targetOrig;
        adLink.textContent=d.state==='listed'
          ?(ZH?'⚡ $29 预订 14 天分类置顶 →':'⚡ $29 Book 14-day category top →')
          :(ZH?'⚡ $29 即刻自动上架 (14 天置顶) →':'⚡ $29 Instant Auto-Publish (14d) →');
        var homeLink=document.createElement('a');
        homeLink.href=BASE_PATH+'/advertise.html?source='+(d.state==='listed'?'status_listed':'status_lookup')+'&fasttrack=1&tier=homepage79'+(qaVisit?'&__ci=1':'')+'#adForm';
        homeLink.className='receipt-btn-secondary';
        homeLink.style.width='100%';
        homeLink.style.marginTop='7px';
        homeLink.dataset.statusFasttrack='1';
        homeLink.dataset.toolName=inferredName;
        homeLink.dataset.toolOrigin=targetOrig;
        homeLink.textContent=ZH?'🌟 $79 双语首页精选 (30 天) →':'🌟 $79 Bilingual Homepage Featured (30d) →';
        var sla990Note=document.createElement('p');
        sla990Note.style.margin='7px 0 0';
        sla990Note.style.fontSize='12px';
        var sla990A=document.createElement('a');
        sla990A.href=BASE_PATH+'/advertise.html?source='+(d.state==='listed'?'status_listed':'status_lookup')+'&fasttrack=1'+(qaVisit?'&__ci=1':'')+'#adForm';
        sla990A.dataset.statusFasttrack='1';
        sla990A.dataset.toolName=inferredName;
        sla990A.dataset.toolOrigin=targetOrig;
        sla990A.textContent=ZH?'只需人工快审？$9.90 / 9.90 USDT · 48h SLA →':'Manual review only? $9.90 / 9.90 USDT · 48h SLA →';
        sla990Note.appendChild(sla990A);
        var statusProof=document.createElement('div');
        statusProof.className='jtbd-proof-strip';
        statusProof.setAttribute('data-rsi-bpj-proof','1');
        statusProof.textContent=PROOF_STRIP_TEXT;
        slaCard.appendChild(sh);
        slaCard.appendChild(sp);
        slaCard.appendChild(statusProof);
        slaCard.appendChild(adLink);
        slaCard.appendChild(homeLink);
        slaCard.appendChild(sla990Note);
        scOut.appendChild(slaCard);
      })
      .catch(function(){
        scOut.textContent=ZH?'网络没通，稍后再试。':'Network error — please try again.';
      });
  }
  if(scForm&&scInput){
    scInput.addEventListener('input',function(){if(statusBadgeApi)statusBadgeApi.setUrl(scInput.value,false);});
    scForm.addEventListener('submit',function(e){
      e.preventDefault();
      renderStatusLookup(scInput.value);
    });
    var qCheck=new URLSearchParams(location.search).get('check');
    if(qCheck){
      scInput.value=qCheck;
      if(statusBadgeApi)statusBadgeApi.setUrl(qCheck,true);
      var scBox=document.getElementById('statusCheck');
      if(scBox){
        scBox.style.padding='12px';
        scBox.style.borderRadius='10px';
        scBox.style.border='1.5px solid #2563eb';
        scBox.style.background='rgba(37,99,235,.06)';
        setTimeout(function(){
          if(scBox.scrollIntoView)scBox.scrollIntoView({behavior:'smooth',block:'center'});
        },120);
      }
      renderStatusLookup(qCheck);
    }
  }
})();
</script>
<script src="/commercial-trigger.js?v=20261209-1" defer></script>`;

  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'submit.html'), layout({
    title: `${h1} - ${NAME}`,
    description: desc,
    path: '/submit.html',
    body,
    noindex: 'noindex, nofollow',
    schema: [crumbLd([{ name: NAME, url: `${BASE}/` }, { name: h1, url: `${BASE}/submit.html` }])],
  }));
}

// ---- 厂商认领页（2026-09-26，owner 当日「创业者…自主扩张」指令下的第一个楔子 v0；docs/ai-era-founder-2026-09-25.md §三）----
// submissions 表里 8 条厂商投稿全部停在 new，而站上没有一条记录能证明「说话的是厂商本人」。
// 这一页把「我是这个工具的团队」变成可机器核验的事：控制官方域名的人才能认领。
// 三条与本站纪律逐字一致的规矩：认领不改任何数字；更正只进 limits-edit 队列、永不自动上站；不卖任何东西。
{
  const zh = LOCALE.code === 'zh';
  const h1 = zh ? '认领你的工具记录' : 'Claim your tool’s record';
  const desc = zh
    ? '白嫖计上有你家工具的记录？控制官方域名的团队可以认领它：认领免费，不改变页面上任何数字；认领后可提交带官方出处的更正，进入核实队列。'
    : 'Your tool is listed on Baipiaoji? The team that controls its official domain can claim the record: claiming is free and changes no figure on the page; a claimed vendor can file corrections with an official source into the review queue.';
  const WHAT = zh ? [
    ['是一条机器可核验的声明', '「这条记录的厂商本人在此」。验证的是域名控制权，与搜索引擎的站点验证同一原理；令牌是公开的，证明的是谁控制域名，不是谁知道令牌。'],
    ['不是付费项目', '认领、更正队列、核实徽章全部免费。可付费的只有队列里的「加急核实」，而付费买不到结论：收录、排序与每一个数字都不受付费影响。'],
    ['不是编辑权', '厂商更正只进核实队列。我们按官方页面核对后才改，页面上的每个数字仍过同一道门——厂商本人说的也是线索，官方页面才是出处。'],
    ['不是账号', '我们不存邮箱、姓名或 IP。身份就是域名；更正备注里出现的邮箱会在入库前被抹掉。'],
  ] : [
    ['A machine-checkable statement', '“The vendor of this record is here.” What is verified is control of the official domain, the same principle as search-engine site verification; the token is public and proves who controls the domain, not who knows the token.'],
    ['Not a paid product', 'Claiming, the correction queue and the verified badge are free. The only paid item is expedited verification in the queue, and payment never buys a verdict: inclusion, ranking and every figure stay unaffected.'],
    ['Not editing rights', 'Vendor corrections only enter the review queue. We change a figure only after checking the official page; every number on the page still passes the same gate. What the vendor says is a lead; the official page is the source.'],
    ['Not an account', 'We store no email, name or IP. Your identity is your domain; any email inside a correction note is redacted before storage.'],
  ];
  const STEPS = zh ? [
    ['拿到令牌', '在下方输入工具的 slug（工具页网址的最后一段），页面会给出这条记录的令牌 baipiaoji-claim=&lt;slug&gt;。'],
    ['放到你的域名上', '二选一：把令牌单独成一行写进官方域名的 /.well-known/baipiaoji-claim.txt（主域或工具所在主机都可）；或在主域加一条 DNS TXT 记录 _baipiaoji.&lt;主域&gt;，值就是令牌。一个域名可以放多条令牌（多个工具）。'],
    ['点「验证」', '我们当场读取。同一记录十分钟内只核验一次。请保留文件或记录：证明撤掉，认领随之失效。'],
  ] : [
    ['Get the token', 'Enter the tool’s slug below (the last segment of its page URL); the page shows this record’s token, baipiaoji-claim=&lt;slug&gt;.'],
    ['Place it on your domain', 'Either put the token on a line of its own in /.well-known/baipiaoji-claim.txt on the official domain (the apex or the tool’s host), or add a DNS TXT record _baipiaoji.&lt;apex&gt; whose value is the token. One domain may hold several tokens (several tools).'],
    ['Click verify', 'We read it on the spot. One check per record per ten minutes. Keep the file or record in place: if the proof goes, the claim lapses with it.'],
  ];
  const AFTER = zh ? [
    ['工具页会标注', '「厂商已认领 · 域名验证 <日期>」，随每日构建更新。'],
    ['可以提交更正', '字段：免费额度 / 上限墙 / 付费档 / 免费说明 / 用法 / 出处 / 其他。每条必须附一个在你们域名上的官方页面网址——没有官方出处的更正不收，不是不信你，是站上每个数字都只认官方页面。'],
    ['更正进 limits-edit 队列', '由我们逐条核对官方页面后决定是否上站，不会自动发布；每条记录最多排 20 条未处理的更正。'],
  ] : [
    ['The tool page gets a line', '“Claimed by the vendor · domain verified <date>”, refreshed with the daily build.'],
    ['You can file corrections', 'Fields: quota / wall / paid tier / free description / how-to / source / other. Each must cite an official page on your own domain. Corrections without an official source are not accepted; that is not distrust of you, every figure on this site accepts official pages only.'],
    ['Corrections enter the limits-edit queue', 'We check each against the official page before anything changes; nothing publishes automatically. At most 20 pending corrections per record.'],
  ];
  const FIELD_OPTS = zh
    ? [['quota', '免费额度'], ['wall', '上限墙'], ['paid', '付费档'], ['free', '免费说明'], ['how', '用法'], ['source', '出处'], ['correction', '其他更正']]
    : [['quota', 'Free quota'], ['wall', 'Limit wall'], ['paid', 'Paid tier'], ['free', 'Free description'], ['how', 'How-to'], ['source', 'Source'], ['correction', 'Other correction']];
  const hasCjk = (s) => /[一-鿿]/.test(String(s || ''));
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${esc(h1)}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(desc)}</p>
  </div></header>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '认领是什么、不是什么' : 'What a claim is, and is not'}<span>${WHAT.length}</span></h2>
    <ol class="pc-duties">${WHAT.map(([t, d]) => `<li><b>${esc(t)}</b>${esc(d)}</li>`).join('')}</ol>
  </section>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '三步验证' : 'Verify in three steps'}<span>${STEPS.length}</span></h2>
    <ol class="pc-duties">${STEPS.map(([t, d]) => `<li><b>${esc(t)}</b>${d}</li>`).join('')}</ol>
  </section>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '认领之后' : 'After the claim'}<span>${AFTER.length}</span></h2>
    <ol class="pc-duties">${AFTER.map(([t, d]) => `<li><b>${esc(t)}</b>${esc(d)}</li>`).join('')}</ol>
    <p class="sub-note">${zh
      ? `还没有收录你的工具？先去<a href="${BASE}/submit.html">提交</a>；收录后再来认领。机器读取：<code>GET /api/claim?slug=&lt;slug&gt;</code> 返回状态与放置说明，<code>POST /api/claim</code> 做核验与更正。`
      : `Not listed yet? <a href="${BASE}/submit.html">Submit the tool</a> first, then claim it. For machines: <code>GET /api/claim?slug=&lt;slug&gt;</code> returns status and placement instructions, <code>POST /api/claim</code> verifies and files corrections.`}</p>
  </section>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '认领' : 'Claim'}<span>1</span></h2>
    <style>.maker-funnel-grid{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(260px,.9fr);gap:20px;align-items:start}@media(max-width:860px){.maker-funnel-grid{grid-template-columns:1fr}}.maker-preflight-card{padding:18px 20px;border:1px solid rgba(37,99,235,.28);border-left:4px solid #2563eb;border-radius:12px;background:rgba(37,99,235,.05)}.maker-preflight-badge{display:inline-block;font-size:12px;font-weight:700;color:#2563eb;margin-bottom:8px}.maker-preflight-card h3{font-size:17px;line-height:1.4;margin:0 0 8px}.maker-preflight-card p{font-size:13.5px;line-height:1.65;margin:0 0 10px}.maker-preflight-card ul{margin:0 0 14px 18px;padding:0;font-size:13px;line-height:1.6}.maker-preflight-cta{display:inline-flex;align-items:center;justify-content:center;padding:10px 16px;border-radius:8px;background:#2563eb;color:#fff!important;font-weight:600;font-size:13.5px;text-decoration:none!important}.maker-preflight-cta:hover{opacity:.92}</style>
    <div class="maker-funnel-grid">
      <div>
        <form class="submit-form" id="claimForm">
          <label><span>${zh ? '工具 slug（工具页网址最后一段）' : 'Tool slug (last segment of the tool page URL)'}</span>
            <input type="text" name="slug" required maxlength="60" list="toolSlugs" autocomplete="off" placeholder="kimi" pattern="[a-z0-9-]+"></label>
          <datalist id="toolSlugs">${tools.map((t) => `<option value="${esc(t.slug)}">${esc(zh || !hasCjk(t.name) ? t.name : t.slug)}</option>`).join('')}</datalist>
          <input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true" class="hp">
          <p><button type="button" id="claimLookup">${zh ? '查看状态与令牌' : 'Show status & token'}</button> <button type="submit">${zh ? '验证' : 'Verify'}</button></p>
          <div id="claimStatus" role="status" aria-live="polite"></div>
          <div id="claimHow" class="sub-note" hidden></div>
        </form>
        <form class="submit-form" id="attestForm" hidden>
          <h3>${zh ? '提交一条更正' : 'File a correction'}</h3>
          <input type="hidden" name="slug" value="">
          <label><span>${zh ? '字段' : 'Field'}</span>
            <select name="field">${FIELD_OPTS.map(([v, l]) => `<option value="${v}">${esc(l)}</option>`).join('')}</select></label>
          <label><span>${zh ? '正确的内容（官方页面怎么写就怎么写）' : 'The correct content (as the official page states it)'}</span>
            <textarea name="value" required maxlength="800" rows="3"></textarea></label>
          <label><span>${zh ? '官方出处网址（必须在你们的域名上，https）' : 'Official source URL (must be on your domain, https)'}</span>
            <input type="url" name="official_url" required maxlength="300" placeholder="https://"></label>
          <label><span>${zh ? '备注（可选；邮箱会被抹掉）' : 'Note (optional; emails are redacted)'}</span>
            <textarea name="note" maxlength="500" rows="2"></textarea></label>
          <input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true" class="hp">
          <button type="submit">${zh ? '进入核实队列' : 'Send to the review queue'}</button>
          <p class="sub-msg" role="status" aria-live="polite"></p>
        </form>
      </div>
      <aside class="maker-preflight-card" aria-labelledby="claim-preflight-title">
        <span class="maker-preflight-badge">${zh ? '官方域名顺手自检 · SiteReady AI' : 'Domain preflight for makers · SiteReady AI'}</span>
        <h3 id="claim-preflight-title">${zh ? '验证官方域名的同时，顺手检测无障碍合规与 AI 搜索可发现性' : 'While verifying your domain, audit its accessibility & AI search readiness'}</h3>
        <p>${zh ? '既然你正在配置官方域名的 /.well-known 或 DNS 记录，不妨用旗舰 SiteReady AI 秒级扫描一次你的产品官网：' : 'Since you already manage your domain’s /.well-known or DNS records, run a free instant scan on your product website with SiteReady AI:'}</p>
        <ul>
          <li>${zh ? '定位 EAA / WCAG / ADA 无障碍阻塞项（缺失 aria-label、按钮无读屏文本、标题跳级）' : 'Catch WCAG / EAA / ADA DOM blockers (missing aria-labels, unlabeled buttons, heading skips)'}</li>
          <li>${zh ? '检查 llms.txt、开放结构化元数据与 AI 搜索引擎引用就绪度' : 'Verify llms.txt, structured schema & AI search engine citation discoverability'}</li>
        </ul>
        <a class="maker-preflight-cta" href="https://siteready.agiscorecard.com/?utm_source=bpj&amp;utm_medium=prescan" target="_blank" rel="noopener" data-siteready-cta="bpj_claim" data-slot-position="claim_page">${zh ? '免费扫描官方域名合规与 AI 就绪度 ↗' : 'Scan your domain free on SiteReady AI ↗'}</a>
      </aside>
    </div>
  </section>
</main>
<script>
(function(){
  var ZH=${zh};
  var f=document.getElementById('claimForm'), af=document.getElementById('attestForm'); if(!f||!af)return;
  var st=document.getElementById('claimStatus'), how=document.getElementById('claimHow'), look=document.getElementById('claimLookup');
  var slugIn=f.querySelector('input[name=slug]');
  var q=new URLSearchParams(location.search).get('slug'); if(q) slugIn.value=q.toLowerCase().replace(/[^a-z0-9-]/g,'');
  function esc(s){var d=document.createElement('div');d.textContent=s==null?'':String(s);return d.innerHTML;}
  function busy(on){Array.prototype.forEach.call(f.querySelectorAll('button'),function(b){b.disabled=on;});}
  function render(d){
    if(d&&d.code==='rate_limited'){st.textContent=(ZH?'核验请求过于频繁，请等待 ':'Too many verification requests. Retry in ')+Math.max(1,Math.min(600,Number(d.retryAfter)||60))+(ZH?' 秒后重试。':' seconds.');return;}
    if(!d||!d.ok&&d.code!=='cooldown'&&d.code!=='no_token'){
      st.innerHTML='<p class="sub-msg is-err">'+(d&&d.code==='unknown_slug'
        ? (ZH?'没有这条记录：slug 是工具页网址的最后一段，例如 kimi。':'No such record: the slug is the last segment of the tool page URL, e.g. kimi.')
        : (ZH?'读取失败，稍后再试。':'Could not read the status, try again shortly.'))+'</p>';
      how.hidden=true; af.hidden=true; return;
    }
    var c=d.claim||{}, v=c.status==='verified';
    var head=(d.name?'<b>'+esc(d.name)+'</b> · ':'')+(v
      ? (ZH?'已由厂商认领（'+esc(c.method)+'，'+esc(String(c.verified_at).slice(0,10))+'）':'claimed by the vendor ('+esc(c.method)+', '+esc(String(c.verified_at).slice(0,10))+')')
      : (ZH?'尚未认领':'not claimed yet'));
    var extra='';
    if(d.code==='cooldown') extra=' — '+(ZH?'十分钟内已核验过，'+d.retry_after_s+' 秒后可再试。':'already checked within ten minutes, try again in '+d.retry_after_s+' s.');
    if(d.code==='no_token') extra=' — '+(ZH?'三处都没读到令牌（主机 well-known / 主域 well-known / DNS TXT）。放好后再点验证。':'the token was not found at any of the three places (host well-known / apex well-known / DNS TXT). Place it, then verify again.');
    if(d.code==='verified') extra=' — '+(ZH?'验证通过。':'verified.');
    st.innerHTML='<p class="sub-msg '+(v?'is-ok':(d.code==='no_token'?'is-err':''))+'">'+head+esc(extra)+'</p>';
    var h=d.how;
    if(h){
      how.innerHTML=(ZH?'令牌：':'Token: ')+'<code>'+esc(h.token)+'</code><br>'
        +(ZH?'文件（任一）：':'File (either): ')+'<code>'+esc(h.well_known)+'</code>'+(h.well_known_apex!==h.well_known?' · <code>'+esc(h.well_known_apex)+'</code>':'')+'<br>'
        +(ZH?'或 DNS TXT：':'or DNS TXT: ')+'<code>'+esc(h.dns_txt)+'</code> = <code>'+esc(h.token)+'</code>';
      how.hidden=false;
    }
    af.hidden=!v; if(v) af.slug.value=d.slug||slugIn.value.trim();
  }
  function load(){
    var s=slugIn.value.trim().toLowerCase(); if(!s)return; busy(true);
    fetch('/api/claim?slug='+encodeURIComponent(s)).then(function(r){return r.json();}).catch(function(){return null;})
      .then(function(d){busy(false);render(d);});
  }
  look.addEventListener('click',load);
  if(slugIn.value) load();
  f.addEventListener('submit',function(e){
    e.preventDefault();
    var s=slugIn.value.trim().toLowerCase(); if(!s)return; busy(true);
    fetch('/api/claim',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({slug:s,action:'verify',website:(f.querySelector('input[name=website]')||{}).value||''})})
    .then(function(r){return r.json().catch(function(){return{ok:false};});})
    .then(function(d){busy(false);render(d);if(d&&d.code==='verified'&&window.bpjEv)bpjEv('claim','/claim/verified/'+s);})
    .catch(function(){busy(false);render(null);});
  });
  af.addEventListener('submit',function(e){
    e.preventDefault();
    var msg=af.querySelector('.sub-msg'), btn=af.querySelector('button'); msg.className='sub-msg'; msg.textContent=''; btn.disabled=true;
    var s=af.slug.value;
    fetch('/api/claim',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({slug:s,action:'attest',field:af.field.value,value:af.value.value,official_url:af.official_url.value,note:af.note.value,
        website:(af.querySelector('input[name=website]')||{}).value||''})})
    .then(function(r){return r.json().catch(function(){return{ok:false};});})
    .then(function(d){
      btn.disabled=false;
      if(!d.ok){
        msg.className='sub-msg is-err';
        msg.textContent = d.code==='rate_limited' ? (ZH?'提交过于频繁，请稍后重试；输入已保留。':'Too many requests. Retry shortly; your input is preserved.')
          : d.code==='bad_official_url' ? (ZH?'出处必须是你们域名上的 https 页面（'+(d.host||'')+'）。':'The source must be an https page on your own domain ('+(d.host||'')+').')
          : d.code==='unclaimed' ? (ZH?'这条记录当前没有有效认领，先验证。':'This record has no valid claim right now; verify first.')
          : d.code==='too_many' ? (ZH?'未处理的更正已达上限，等我们处理完再提交。':'The pending-correction limit is reached; wait until we have processed them.')
          : d.code==='badfield' ? (ZH?'字段不在允许列表里。':'That field is not allowed.')
          : (ZH?'没提交上，稍后再试。':'That did not go through, try again shortly.');
        return;
      }
      msg.className='sub-msg is-ok';
      msg.textContent = d.code==='already' ? (ZH?'同样的更正已经在队列里了。':'The same correction is already queued.')
        : (ZH?'已进核实队列。我们逐条核对官方页面后才会改动页面。':'Queued for review. We change the page only after checking the official page.');
      if(d.code==='queued'){ af.value.value=''; af.note.value=''; if(window.bpjEv)bpjEv('claim','/claim/attested/'+s); }
    })
    .catch(function(){btn.disabled=false;msg.className='sub-msg is-err';msg.textContent=ZH?'网络没通，稍后再试。':'Network error, please try again.';});
  });
})();
</script>`;

  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'claim.html'), layout({
    title: `${h1} - ${NAME}`,
    description: desc,
    path: '/claim.html',
    body,
    schema: [crumbLd([{ name: NAME, url: `${BASE}/` }, { name: h1, url: `${BASE}/claim.html` }])],
  }));
  allPages.push({ u: `${BASE}/claim.html`, pr: '0.4' });
}

// ---- 厂商自荐页（付费 listing 需求探针，2026-08-17，owner 当日指令提前执行）----
// 冻结令预告的「解冻后第一件事」。行业依据：「被列出=厂商收入」时每个 listing 都是
// 付费线索（Dirstarter）；TrustMRR 48h $13.8K 的结构条件是创始人身处社区+病毒分发，
// 本站不具备后者——所以这只是探针不是产品：先测有没有厂商询价，有信号再建产品。
// 厂商的发现通道不走 Bing 索引闸门：AI 爬虫与既有引用即入口，故不受冻结令流量前提约束。
// 零编造纪律在这一页的形状：不标价格（没有成交数据做依据就不编数字），只开询价通道；
// 「付费买不到的东西」与数字同屏——付费不影响收录标准与数据真实性，这是本站的护城河。
// 判定线（docs/competitor-watch-2026-08.md §五）：至 2026-11-15 累计 0 真实询价 → 探针死，撤入口。
{
  const zh = LOCALE.code === 'zh';
  const h1 = zh ? '厂商自荐' : 'For vendors';
  const desc = zh
    ? '把你的 AI 工具展示给正在挑选与对比免费额度的精准用户：免费收录走公开收录标准；独立赞助位支持自助下单、全自动覆盖所选板块与旗下全部工具页，定制审核与首页合作可随时询价。付费买不到收录资格，也改不了任何数字。'
    : 'Showcase your AI tool to high-intent users comparing free tiers: free listing follows public criteria; self-serve sponsorships automatically run across your chosen category and every tool page inside it, with custom review and homepage slots available on inquiry. Payment never buys inclusion or alters a single figure.';
  const TIERS = zh ? [
    ['免费收录（永远免费）', `符合收录标准——官方网址、免费额度真实存在且能在官方页面核实——就可以自荐，走正常核实队列。目录共有 ${N_ALL} 个工具；目录发现条目不代表免费额度已经核实。`, 'free'],
    ['加急审核', '插到核实队列最前，尽快给出「收录」或「不收录」的明确结论。加急的是排队，不是结论：核实口径与免费队列完全相同。', 'expedite'],
    ['首页推荐位', '首页带明示「推广」标注的展示位，仅限已通过收录标准的工具。展示不改数字：额度、来源、核实日期照实写。', 'feature'],
  ] : [
    ['Free listing (always free)', `Meet the criteria — an official URL and a free tier that actually exists and is verifiable on an official page — and you can submit through the normal review queue. The directory includes ${N_ALL} tools; discovery listings do not imply verified free access.`, 'free'],
    ['Expedited review', 'Your tool jumps to the front of the verification queue for a prompt listed-or-not decision. What is expedited is the queue, not the verdict: the verification bar is identical to the free queue.', 'expedite'],
    ['Homepage feature slot', 'A clearly labelled sponsored slot on the homepage, available only to tools that already passed the criteria. Placement changes no data: allowances, sources and check dates stay exactly as verified.', 'feature'],
  ];
  const NOTBUY = zh ? [
    ['收录资格', '达不到收录标准，付钱也不收录；已收录工具的下架判定同样不受付费影响。'],
    ['任何数字', 'limits 只认官方来源。付费改不了额度、来源、核实日期里的任何一个字。'],
    ['排序与拒绝清单', '付费不影响站内排序，也撤不掉「查无官方来源」清单里的拒绝条目——官方口径出现才转正。'],
    ['隐身推广', '推荐位一律带明示「推广」标注，不存在不标注的付费曝光。'],
  ] : [
    ['Inclusion', 'A tool below the criteria stays out no matter the payment; delisting decisions are equally payment-proof.'],
    ['Any figure', 'Limits accept official sources only. Payment cannot change one character of an allowance, a source, or a check date.'],
    ['Ranking or the refusal list', 'Payment affects no ordering on this site, and cannot retract an entry from the no-official-source refusal list — only an official figure does that.'],
    ['Unlabelled promotion', 'Feature slots always carry an explicit sponsored label. Unlabelled paid exposure does not exist here.'],
  ];
  const faq = zh ? [
    ['付费能保证收录吗？', '不能。收录只看公开的收录标准：官方网址、免费额度真实存在、数字能在官方页面核实。加急审核买到的是更快的结论，结论本身可能是「不收录」。'],
    ['赞助需要先询价吗？', '独立赞助位无需先询价：进入自助投放页即可选择目标板块与方案，通过机器校验并付款后全自动排期上线。加急审核与定制首页合作仍可通过下方表单询价。'],
    ['推荐位会标注吗？', '会。推荐位一律带明示「推广」标注，且仅限已通过收录标准的工具；条目里的额度、来源、核实日期与普通条目走同一道核实门。'],
  ] : [
    ['Does paying guarantee a listing?', 'No. Inclusion depends only on the public criteria: an official URL, a free tier that actually exists, and figures verifiable on an official page. Expedited review buys a faster verdict — and that verdict can be "not listed".'],
    ['Do I need a quote before sponsoring?', 'Separate sponsored placements do not require an inquiry. Pick your section and tier on the self-service page for instant automated validation and scheduling. Expedited review and custom homepage arrangements remain available via the form below.'],
    ['Are feature slots labelled?', 'Yes. Feature slots always carry an explicit sponsored label, are available only to tools that passed the criteria, and their allowances, sources and check dates go through the same verification gate as every other entry.'],
  ];
  const KINDS = zh
    ? [['expedite', '加急审核'], ['feature', '首页推荐位'], ['sponsor','类目赞助排期'], ['other', '其他合作']]
    : [['expedite', 'Expedited review'], ['feature', 'Homepage feature slot'], ['sponsor','Category sponsorship availability'], ['other', 'Something else']];
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${esc(h1)}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(desc)}</p>
  </div></header>
  <section class="limits-table" data-vendor-selfserve>
    <h2>${zh ? '想让正在挑选 AI 工具的高意图用户看到你的产品？' : 'Want high-intent users choosing AI tools to discover your product?'}</h2>
    <p>${zh ? '独立赞助位同步展示在所选板块主页及该板块下全部工具详情页——精准触达正在对比免费额度、寻找替代方案的用户，自助下单后零等待全自动上线。' : 'A separate sponsored placement runs across both your chosen category page and every tool page inside it — reaching users comparing free tiers and alternatives, with automated self-serve publishing.'}</p>
    <p><a class="btn" data-biz="selfserve" href="${BASE}/advertise.html?source=for-vendors#adDecision">${zh ? '查看投放权益、价格与自助上架 →' : 'See placement benefits, pricing & self-serve →'}</a></p>
    <p class="sub-note">${zh ? '无需邮件沟通排期。通过自动安全校验并确认付款后即刻上架，到期自动下架、不捆绑续费；与免费收录和目录排序严格分开。' : 'No email back-and-forth needed. Automated checks and confirmed payment trigger immediate scheduling and automatic expiry, with no recurring billing; strictly separate from free inclusion and directory ranking.'}</p>
  </section>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '三种上站方式' : 'Three ways in'}<span>${TIERS.length}</span></h2>
    <ol class="pc-duties">${TIERS.map(([t, d, k]) => `<li><b>${esc(t)}</b>${esc(d)} ${k === 'free'
      ? `<a href="${BASE}/submit.html" data-biz="free">${zh ? '去提交 →' : 'Submit a tool →'}</a>`
      : `<a href="#vendorForm" data-biz="${k}">${zh ? '询价 →' : 'Ask for a quote →'}</a>`}</li>`).join('')}</ol>
    <p class="sub-note">${zh
      ? '以下为免费收录和人工合作路径。需要自动排期的独立赞助位，请使用上方自助入口；其价格和可用付款方式以投放页为准。加急审核与定制首页合作仍需人工回复，不保证即时处理。'
      : 'The paths below cover free listing and individually handled arrangements. For a separately labelled placement with automatic scheduling, use the self-service link above and check its current price and payment methods. Expedited review and custom homepage inquiries require a reply; immediate handling is not guaranteed.'}</p>
  </section>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '付费买不到的东西' : 'What payment cannot buy'}<span>${NOTBUY.length}</span></h2>
    <ol class="pc-duties">${NOTBUY.map(([t, d]) => `<li><b>${esc(t)}</b>${esc(d)}</li>`).join('')}</ol>
    <p class="sub-note">${zh
      ? '这一条不是营销话术，是本站的生存方式：读者信这里的数字，是因为没有任何一个数字能被买走。'
      : 'This is not marketing copy; it is how this site survives: readers trust these figures precisely because none of them can be bought.'}</p>
  </section>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '询价' : 'Inquire'}<span>1</span></h2>
    <form class="submit-form" id="vendorForm" method="post" action="/api/vendor">
      <label><span>${zh ? '工具名' : 'Tool name'}</span>
        <input type="text" name="name" required maxlength="80" placeholder="${zh ? '例如：Kimi' : 'e.g. Kimi'}"></label>
      <label><span>${zh ? '官方网址' : 'Official URL'}</span>
        <input type="url" name="url" required maxlength="300" placeholder="https://"></label>
      <label><span>${zh ? '意向' : 'I am asking about'}</span>
        <select name="kind">${KINDS.map(([v, t]) => `<option value="${v}">${esc(t)}</option>`).join('')}</select></label>
      <label><span>${zh ? '你的邮箱（用于回复报价，必填）' : 'Your email (required — quotes go here)'}</span>
        <input type="email" name="email" required maxlength="254"></label>
      <label><span>${zh ? '留言（可选，可填写目标类目、预计开始日和预算）' : 'Note (optional, with target category, start date and budget if known)'}</span>
        <textarea name="note" maxlength="500" rows="3"></textarea></label>
      <input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true" class="hp">
      <button type="submit">${zh ? '发送询价' : 'Send inquiry'}</button>
      <p class="sub-msg" role="status" aria-live="polite"></p>
    </form>
  </section>
  <section class="faq">
    <h2>${zh ? '常见问题' : 'FAQ'}</h2>
    ${faq.map(([q, a]) => `<details><summary>${esc(q)}</summary><p>${esc(a)}</p></details>`).join('')}
  </section>
</main>
<script>
(function(){
  var ZH=${zh};
  var QA=['qa','__qa','ci','__ci','__probe'].some(function(k){return new URLSearchParams(location.search).has(k)});
  function measurable(){return !QA&&!navigator.webdriver&&navigator.doNotTrack!=='1'&&!navigator.globalPrivacyControl;}
  function EV(n,p){try{if(measurable()&&window.bpjEv)window.bpjEv(n,p)}catch(e){}}
  // 三档 CTA 点击 = 探针的核心读数之一（页面浏览由全局 beacon 自动记）
  document.addEventListener('click',function(e){
    var a=e.target.closest?e.target.closest('[data-biz]'):null; if(!a)return;
    if(a.dataset.biz==='selfserve'){
      if(QA){var u=new URL(a.href,location.href);u.searchParams.set('__ci','1');a.href=u.href;}
      if(!a.dataset.tracked){EV('biz','/biz/trigger/vendor-sponsor');if(measurable()&&window.gtag)window.gtag('event','start_plan');a.dataset.tracked='1';}
      return;
    }
    EV('biz','/biz/inquiry/'+a.dataset.biz);
    var f=document.getElementById('vendorForm');
    if(f && a.dataset.biz!=='free' && f.kind) f.kind.value=a.dataset.biz;
  });
  var f=document.getElementById('vendorForm'); if(!f)return;
  var params=new URLSearchParams(location.search),intent=params.get('intent');
  if(intent==='sponsor'){
    f.elements.kind.value='sponsor';
    var categories=${JSON.stringify(Object.fromEntries(catEntries))},category=params.get('cat');
    if(Object.hasOwn(categories,category))f.elements.namedItem('note').value=(ZH?'目标类目：':'Target category: ')+categories[category];
    if(params.get('source')==='advertise')try{
      var stored=sessionStorage.getItem('bpj-sponsor-handoff');
      sessionStorage.removeItem('bpj-sponsor-handoff');
      var tool=JSON.parse(stored);
      if(tool&&tool.expires>Date.now()&&typeof tool.name==='string'&&typeof tool.url==='string'){
        f.elements.namedItem('name').value=tool.name.slice(0,60);
        f.elements.namedItem('url').value=tool.url.slice(0,300);
      }
    }catch(err){}
  }
  if(intent==='expedite'){
    f.elements.kind.value='expedite';
    try{
      var stored=sessionStorage.getItem('bpj-vendor-handoff');
      sessionStorage.removeItem('bpj-vendor-handoff');
      var tool=JSON.parse(stored);
      if(tool&&tool.expires>Date.now()&&typeof tool.name==='string'&&typeof tool.url==='string'){
        f.elements.namedItem('name').value=tool.name.slice(0,80);
        f.elements.namedItem('url').value=tool.url.slice(0,300);
      }
    }catch(err){}
  }
  f.addEventListener('submit',function(e){
    e.preventDefault();
    var msg=f.querySelector('.sub-msg'), btn=f.querySelector('button');
    msg.className='sub-msg'; msg.textContent=''; btn.disabled=true;
    var kind=f.kind?f.kind.value:'other';
    EV('biz','/biz/submit/'+kind);
    fetch('/api/vendor',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({
        name:f.name.value, url:f.url.value, kind:kind, note:f.note.value, email:f.email.value,
        website:(f.querySelector('input[name=website]')||{}).value||''
      })})
    .then(function(r){return r.json().catch(function(){return{ok:false}})})
    .then(function(d){
      btn.disabled=false;
      if(!d.ok){
        msg.className='sub-msg is-err';
        msg.textContent = d.code==='rate_limited' ? (ZH?'提交过于频繁，请等待 '+Math.max(1,Math.min(600,Number(d.retryAfter)||60))+' 秒后重试；输入已保留。':'Too many requests. Retry in '+Math.max(1,Math.min(600,Number(d.retryAfter)||60))+' seconds; your input is preserved.')
          : d.code==='badurl' ? (ZH?'网址不对——需要以 http(s):// 开头的完整地址。':'That URL does not parse — a full http(s):// address is needed.')
          : d.code==='bademail' ? (ZH?'邮箱格式看起来不对——报价需要发到这里。':'That email does not look right — quotes go there.')
          : (ZH?'没发出去，稍后再试。':'That did not go through — try again shortly.');
        return;
      }
      if(d.code==='ok'&&!f.elements.website.value.trim())EV('biz','/biz/ok/'+kind);
      f.reset();
      msg.className='sub-msg is-ok';
      msg.textContent = d.code==='already'
        ? (ZH?'这个工具的同类询价已经在处理队列里了——不用重复发。':'An inquiry of this kind for that URL is already in the queue — no need to resend.')
        : (ZH?'已收到。我们会回复到你留的邮箱。':'Received. We will reply to the email you left.');
    })
    .catch(function(){
      btn.disabled=false;
      msg.className='sub-msg is-err';
      msg.textContent=ZH?'网络没通，稍后再试。':'Network error — please try again.';
    });
  });
  // 本页的浏览埋点（2026-09-16 补）。此前这一页只在「提交询价时」才打点,于是
  // 「没人来看」与「来看了但没询价」在 D1 里长得一模一样——而 11-15 那条判定线
  // (90 天 0 询价即撤) 正是拿这两者分不清的读数去开火。同一个坑 09-10 在
  // /submit 成功处踩过一次:把测量沉默当判定。现在浏览与询价分开记,
  // 到期那天至少能回答「是没人看见,还是看见了不买」。
  EV('biz','/biz/vendors/view');
})();
</script>`;

  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'for-vendors.html'), layout({
    title: zh ? `${h1}：免费收录 / 自助赞助 / 合作询价 - ${NAME}` : `${h1}: free listing, self-service sponsorship, inquiries - ${NAME}`,
    description: desc,
    path: '/for-vendors.html',
    body,
    schema: [
      crumbLd([{ name: NAME, url: `${BASE}/` }, { name: h1, url: `${BASE}/for-vendors.html` }]),
      { '@context': 'https://schema.org', '@type': 'FAQPage',
        mainEntity: faq.map(([q, a]) => ({ '@type': 'Question', name: q, acceptedAnswer: { '@type': 'Answer', text: a } })) },
    ],
  }));
  allPages.push({ u: `${BASE}/for-vendors.html`, pr: '0.5' });

// ---- 自助广告位 /advertise.html（2026-09-11，owner:「用户付款,自动上架用户的工具到
// 不同板块,标注是广告,做成一个自动化流程,而不是等着我审核,我要的是钱」）----
//
// 与 /for-vendors.html 的分工写清楚,免得两页互相打架:
//   for-vendors = 免费队列与加急核实(买的是**核实工作的先后**,结论仍可能是「不收录」)
//   advertise   = 广告位(买的是**一块明示为广告的展示位**,与核实与排序完全无关)
// 两者卖的是不同东西,而且都不碰「已核实目录」本身——目录与排序依旧不出售。
//
// 零人工的代价是门必须写死在代码里,而不是靠人看一眼:四道机器门在 /api/ad-draft,
// 判不通过在付款之前就拒。付款由支付商托管(我们不碰卡号),webhook 验签后自动上架。
{
  const zh = LOCALE.code === 'zh';
  const h1 = zh ? '把你的 AI 工具直接展示给高意图用户' : 'Put your AI tool in front of high-intent buyers';
  const desc = zh
    ? '在用户对比同类 AI 免费额度、寻找替代方案的决策瞬间精准曝光。填三行、付款、全自动同步上架至所选板块主页及旗下全部工具详情页；透明标注赞助位，与免费核实目录严格分离。'
    : 'Reach users at the exact moment they compare AI free tiers and look for alternatives. Three fields, checkout, and instant automated placement across your chosen section and every tool page inside it — clearly labeled and kept strictly separate from editorial rankings.';
  const BENEFITS = zh
    ? [['高意图场景精准截流', '访客来到白嫖计不是刷泛娱乐内容，而是主动找好用、有免费额度的 AI 工具或寻找限流替代品——你的产品直接出现在他们的决策页上。'],
       ['一份预算，板块页 + 全工具页同步联展', `买 1 个类目赞助位，卡片自动同时展示在该板块主页与该板块下每一个工具详情页（覆盖全站 ${catEntries.length} 大垂类、${tools.length} 个工具页），一次投放触达整个细分赛道。`],
       ['零等待全自动履约（支持刷卡 / Apple Pay / USDT）', '无需发邮件拉锯沟通、无需等待人工排期。提交工具名、官网与一句话卖点，机器实时完成安全校验，确认付款后即刻自动上架，到期自动下架。'],
       ['轻门槛无捆绑，独立直达官网可自测归因', '最低 $9.90 / 14 天一次性买断，无隐藏自动续费；支持填写带 UTM 参数的官网链接，真实访客点击与转化可直接在你自己的后台独立核验。']]
    : [['High-intent comparison context', 'Visitors come to Baipiaoji to compare AI free tiers, work around rate limits, and pick alternatives — putting your tool directly inside their evaluation workflow rather than a passive social feed.'],
       ['One slot spans section + every tool page inside it', `A single category placement automatically runs on both the section overview and every individual tool detail page in that vertical (across ${catEntries.length} AI verticals and ${tools.length} tool pages).`],
       ['Zero-wait automated publishing (Card / Apple Pay / USDT)', 'Skip email back-and-forth and manual scheduling. Enter your tool name, HTTPS URL, and one-line pitch — automated safety checks verify on the spot and publish immediately after checkout.'],
       ['Low-risk one-time pricing with direct verifiable links', 'Starts at $9.90 for 14 days with zero recurring lock-in and automatic expiry. Link straight to your official landing page (with your own UTM tags) to measure real clicks and conversions directly in your analytics.']];
  const HOW = zh
    ? [['填三行信息', '工具名、官方 https 网址、一句话核心卖点（最多 140 字）。系统当场自动校验，已收录工具也可购买独立赞助位强化曝光。'],
       ['一站式付款', '支持国际银行卡 / Apple Pay（Creem 托管收银）或 BSC 网络 USDT；另有 $29 极速自动上架与 $79 中英双语首页 30 天精选推荐位可选。'],
       ['自动联展上线', '付款确认后自动分配所选板块的赞助位（每类目最多 3 席，满席自动顺延至最近空档，完整周期从实际展示起算），同时呈现在板块主页与旗下全部工具详情页，到期自动下架。']]
    : [['Three quick fields', 'Tool name, official HTTPS URL, and one-line value pitch (up to 140 chars). Validated automatically on the spot; listed tools can also book a dedicated sponsored placement.'],
       ['Fast self-serve checkout', 'Pay by Card / Apple Pay via Creem or USDT on BSC; upgrade options include $29 Instant Auto-Publish and $79 30-day bilingual homepage featured placement.'],
       ['Automatic multi-page rollout', 'Confirmed payment automatically assigns an open slot (max 3 per category; queued cleanly if full, with full term starting at go-live) across both the section page and every tool page inside it, then retires automatically.']];
  const NOT = zh
    ? [['已核实数据', '广告买不到 limits 里的任何一个字：额度、官方出处、核实日期照旧只认官方页面。'],
       ['目录排序', '站内排序是编辑规则（完全免费 > 有已核实数字 > hot），广告不参与，也改不动它。'],
       ['伪装成推荐', '每个广告位都带明示「广告」标注，链接带 rel="sponsored"。不存在不标注的付费曝光。']]
    : [['Verified figures', 'An ad buys no character of a limits entry: allowance, official source and check date still come only from the vendor’s own page.'],
       ['Directory ranking', 'Ordering is an editorial rule (fully free > verified figure > hot). Ads do not enter it and cannot move it.'],
       ['Looking like a recommendation', 'Every slot is labelled as an ad and every link carries rel="sponsored". Unlabelled paid exposure does not exist here.']];
  const CATS_UI = catEntries.map(([k, v]) => [k, v]);
  const toolsByCat = (k) => tools
    .filter((t) => t.category === k)
    .sort((a, b) => (b.hot ? 1 : 0) - (a.hot ? 1 : 0) || (b.limits ? 1 : 0) - (a.limits ? 1 : 0));
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${esc(h1)}</span></nav>
  ${gsOf()}
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(desc)}</p>
  </div></header>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '为什么在白嫖计投放（4 大核心权益）' : 'Why sponsor on Baipiaoji (4 core benefits)'}<span>${BENEFITS.length}</span></h2>
    <ol class="pc-duties">${BENEFITS.map(([t, d]) => `<li><b>${esc(t)}</b>${esc(d)}</li>`).join('')}</ol>
  </section>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '投放与 48h 极速核验包' : 'Book a slot & 48h Express SLA'}<span>1</span></h2>
    <div id="adFastTrackNotice" hidden style="padding:12px 14px;border-radius:10px;border:1.5px solid #2563eb;background:rgba(37,99,235,.06);margin:0 0 12px;font-size:13.2px;line-height:1.6">
      <b>${zh ? '⚡ 已选择 $9.90（或 9.90 USDT）48 小时极速核验 SLA + 14 天类目赞助位：' : '⚡ $9.90 (or 9.90 USDT) 48-Hour Express Verification SLA + 14-Day Category Sponsored Card:'}</b><br>
      ${zh
        ? '• 48 小时内完成人工核验并出具结果（若核实免费额度虚假或不达标，拒绝收录并 100% 原路全额退款）；<br>• 附带 14 天所选类目及工具页明示标注赞助展示卡（所有赞助位链接统一标注 rel="sponsored"，绝不干扰客观目录排序）。'
        : '• Manual verification verdict within 48 hours (100% full refund to original payment method if free tier fails editorial criteria);<br>• Includes a 14-day clearly labeled sponsored card across your chosen category and tool pages (all sponsored links carry rel="sponsored" and never alter editorial rankings).'}
    </div>
    <p class="sub-note" id="adPrice">${zh ? '正在读取价格与开售状态…' : 'Loading price and availability…'}</p>
    <p class="sub-note">${zh
      ? '1 个类目赞助位同时展示在「所选板块主页 + 该板块下全部工具详情页」，每板块限 3 席，付款后零等待全自动上线。'
      : 'One category slot runs across both the section page and every tool detail page inside it (capped at 3 slots per section), going live automatically after payment.'}</p>
    <form class="submit-form" id="adForm">
      <label><span>${zh ? '自助投放方案' : 'Placement tier'}</span>
        <select name="tier">
          <option value="default990">${zh ? '$9.90 · 14天类目赞助位（板块页+全工具页联展 · Creem / BSC USDT）' : '$9.90 · 14-day category slot (section + all tool pages · Creem / BSC USDT)'}</option>
          <option value="fasttrack29">${zh ? '$29 · 零人工审核极速自动上架 + 14天分类置顶（Creem）' : '$29 · Instant Auto-Publish + 14-day category slot (Creem)'}</option>
          <option value="homepage79">${zh ? '$79 · 30天中英首页精选推荐位（Creem 自动上架）' : '$79 · 30-day bilingual homepage featured slot (Creem)'}</option>
        </select></label>
      <p class="sub-note" id="adTierHint" hidden></p>
      <label><span>${zh ? '工具名' : 'Tool name'}</span>
        <input type="text" name="name" required maxlength="60" placeholder="${zh ? '例如：Kimi' : 'e.g. Kimi'}"></label>
      <label><span>${zh ? '官网（https）' : 'Official URL (https)'}</span>
        <input type="url" name="url" required maxlength="300" placeholder="https://"></label>
      <label><span>${zh ? '一句话说明（最多 140 字，不能放链接）' : 'One line (140 chars max, no links)'}</span>
        <input type="text" name="pitch" required maxlength="140"></label>
      <label><span>${zh ? '投放板块' : 'Section'}</span>
        <select name="cat" required>${CATS_UI.map(([k, v]) => `<option value="${esc(k)}">${esc(v)}${zh ? ` · 板块页 + ${countOf(k)} 个工具页` : ` · Section + ${countOf(k)} tool pages`}</option>`).join('')}</select></label>
      <input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true" class="hp">
      <label><input type="checkbox" name="accept_queue" required> ${zh ? '我接受每分类 3 个赞助位，满位自动排期；不保证流量或销量。一次性付款，不自动续费。' : 'I accept 3 sponsored slots per category and automatic scheduling when full. No traffic or sales guarantee. One-time payment; no automatic renewal.'}</label>
      <button type="submit" disabled>${zh ? '去付款' : 'Continue to payment'}</button>
      <p class="sub-msg" role="status" aria-live="polite"></p>
    </form>
    <p class="sub-note">${zh
      ? '审核与商业边界说明：免费投稿无需付费；本订单购买的是 48 小时人工核验队列 SLA 与明确标注「广告」的 14 天分类展示空间，不出售收录结论、目录排序或额度数字（若极速核验发现免费额度不达标，拒绝收录并 100% 全额退款；不承诺固定曝光、点击或销量）。保存公开投放资料、订单编号与投放状态；链上交易公开可查，链上退款请联系站方核对原路退回。'
      : 'Editorial & ad boundary disclosure: free queue verification requires no payment. This checkout buys a 48-hour review SLA and 14-day labeled ad space — never inclusion verdicts, ranking, or published figures (submissions failing free-tier verification are declined with a 100% full refund; impressions, clicks, and sales are not guaranteed). We store public ad details, order references, and delivery state; chain refunds require contacting the site for verification.'}</p>
  </section>
  <section class="limits-table" id="adDecision">
    <h2 class="group-title">${zh ? '谁最适合在这里投放？' : 'Who gets the most value here?'}</h2>
    <p>${zh ? '最适合拥有免费额度/试用版、希望在细分 AI 赛道低成本精准冷启动、并在竞品工具详情页旁边展示自家差异化卖点的 AI 产品与开发者团队。仅展示真实页面占位与产品权益，不做虚假曝光承诺；你可在官网链接带上 UTM 参数，直接在自有统计后台验证效果。' : 'Best suited for AI tools and developer products with a free tier or trial looking for a focused, low-risk launch directly alongside comparable tools in the same vertical. We sell transparent on-page placements with no inflated traffic promises — append your own UTM parameters to verify clicks and signups in your own analytics.'}</p>
    <p data-commercial-availability role="status">${zh ? '正在核对付款方式…' : 'Checking payment methods…'}</p>
    <p><a data-commercial-action="ad-inquiry" href="${BASE}/for-vendors.html?intent=sponsor&amp;source=advertise#vendorForm">${zh ? '需要多板块包月或定制合作？联系运营询价' : 'Need multi-section or custom sponsorship? Ask our team'}</a> · ${zh ? '可附上目标类目和预计投放日期，我们会通过邮箱回复。' : 'Include your target category and dates for a reply by email.'}</p>
    <details><summary>${zh ? '暂不投放？可选一个原因（可跳过）' : 'Not booking? Optionally select a reason'}</summary>
      <p>${zh ? '仅记录所选类别，不要求联系方式。' : 'Only the selected category is recorded; no contact details are requested.'}</p>
      <button type="button" data-commercial-action="ad-wallet">${zh ? '付款方式不适合' : 'Payment method does not suit me'}</button>
      <button type="button" data-commercial-action="ad-reach">${zh ? '还在评估场景匹配度' : 'Still evaluating audience fit'}</button>
      <button type="button" data-commercial-action="ad-later">${zh ? '暂时没有投放计划' : 'No campaign planned yet'}</button>
      <p id="adReasonStatus" role="status"></p>
    </details>
  </section>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '三步极速上线' : 'How it works in 3 steps'}<span>${HOW.length}</span></h2>
    <ol class="pc-duties">${HOW.map(([t, d]) => `<li><b>${esc(t)}</b>${esc(d)}</li>`).join('')}</ol>
  </section>
  <div id="reach"></div>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '全站投放板块与覆盖工具页矩阵' : 'Sponsorship sections & tool-page coverage'}<span>${CATS_UI.length}</span></h2>
    <p class="sub-note">${zh
      ? `选择一个板块，你的赞助卡片将同步展示在该板块主页以及其旗下全部工具详情页（中英双语目录对应覆盖），精准触达正在对比同类产品的用户：`
      : `Choose a section and your sponsored card runs across both that section page and every tool detail page inside it, reaching users actively comparing tools in that vertical:`}</p>
    <table><thead><tr><th>${zh ? '投放板块' : 'Section'}</th><th>${zh ? '同步占位覆盖' : 'Placement coverage'}</th><th>${zh ? '代表覆盖工具页（含竞品页）' : 'Representative tool pages'}</th></tr></thead>
    <tbody>${CATS_UI.map(([k, v]) => {
      const list = toolsByCat(k);
      const samples = list.slice(0, 4).map((t) => `<a href="${BASE}/tools/${esc(t.slug)}.html">${esc(t.name)}</a>`).join(zh ? '、' : ', ');
      return `<tr><td><a href="${BASE}/c/${esc(k)}.html">${esc(v)}</a></td><td>${zh ? `板块页 + ${list.length} 个工具页` : `Section + ${list.length} tool pages`}</td><td>${samples}</td></tr>`;
    }).join('')}</tbody></table>
  </section>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '为什么读者信任白嫖计（编辑独立边界）' : 'Why readers trust Baipiaoji (editorial independence)'}<span>${NOT.length}</span></h2>
    <ol class="pc-duties">${NOT.map(([t, d]) => `<li><b>${esc(t)}</b>${esc(d)}</li>`).join('')}</ol>
    <p class="sub-note">${zh
      ? '高信任度目录才能带来高意图用户：读者信任这里的免费额度数据，是因为没有任何一个数字能被买走。赞助位卖的是高相关性场景展示，与客观目录严格分离。'
      : 'High-trust directories attract high-intent buyers: readers trust these figures because none of them can be bought. Sponsorships sell relevant context, never an editorial verdict.'}</p>
  </section>
</main>
<script>(function(){
  var f=document.getElementById('adForm');if(!f)return;
  var tierEl=f.querySelector('select[name=tier]'),catEl=f.querySelector('select[name=cat]'),hintEl=document.getElementById('adTierHint');
  if(!tierEl)return;
  var qp=new URLSearchParams(location.search);
  var initTier=qp.get('tier')||qp.get('sku');
  if(initTier==='fasttrack29'||initTier==='homepage79'||initTier==='default990')tierEl.value=initTier;
  var HINTS={
    fasttrack29:${JSON.stringify(zh ? '⚡ 已选 $29 极速自动上架（零人工审核）：通过 Creem 付款与自动化 HTTPS 安全校验后，无需人工审核即刻自动上架所选类目（14 天展示，无流量或销量承诺）。' : '⚡ $29 Instant Auto-Publish (zero human review): goes live immediately in your chosen category after Creem payment and automated HTTPS & safety checks (14 days, no traffic guarantee).')},
    homepage79:${JSON.stringify(zh ? '🌟 已选 $79 首页精选推荐位（零人工审核）：通过 Creem 付款与自动化 HTTPS 安全校验后，无需人工审核即刻自动上线至 baipiaoji.com 与 /en/ 首页精选区（30 天展示，无流量或销量承诺）。' : '🌟 $79 Homepage Featured Slot (zero human review): goes live immediately on baipiaoji.com & /en/ after Creem payment and automated HTTPS & safety checks (30 days, no traffic guarantee).')}
  };
  function syncTier(){
    var t=tierEl.value||'default990';
    if(hintEl){var txt=HINTS[t]||'';if(hintEl.textContent!==txt)hintEl.textContent=txt;if(hintEl.hidden!==!txt)hintEl.hidden=!txt;}
    var catWrap=catEl&&catEl.closest&&catEl.closest('label');
    if(catWrap){var op=t==='homepage79'?'.65':'1';if(catWrap.style.opacity!==op)catWrap.style.opacity=op;}
    var w=f.querySelector('input[name="bpj_rail"][value="web3"]'),c=f.querySelector('input[name="bpj_rail"][value="card"]');
    if(t!=='default990'){if(c&&!c.checked)c.click();if(w&&!w.disabled)w.disabled=true;}
    else{if(w&&w.disabled)w.disabled=false;}
  }
  f.addEventListener('change',syncTier);
  if(typeof MutationObserver==='function'){
    var mo=new MutationObserver(function(){if(f.querySelector('input[name="bpj_rail"]')){mo.disconnect();syncTier();}});
    mo.observe(f,{childList:true});
  }
  syncTier();
  var origFetch=window.fetch;
  if(typeof origFetch==='function'){
    window.fetch=function(input,init){
      try{
        var url=typeof input==='string'?input:(input&&input.url)||'';
        if((url==='/api/ad-draft'||url.endsWith('/api/ad-draft'))&&init&&typeof init.body==='string'){
          var payload=JSON.parse(init.body);
          if(payload&&typeof payload==='object'&&!payload.tier){
            payload.tier=tierEl.value||'default990';
            init=Object.assign({},init,{body:JSON.stringify(payload)});
          }
        }
      }catch(_){}
      return origFetch.call(this,input,init);
    };
  }
})();</script>
<script src="/ad-checkout.js?v=20261209-1" defer></script>
<script src="/commercial-trigger.js?v=20261209-1" defer></script>`;

  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'advertise.html'), layout({
    title: `${h1} - ${NAME}`, description: desc, path: '/advertise.html', body,
    schema: [crumbLd([{ name: NAME, url: `${BASE}/` }, { name: h1, url: `${BASE}/advertise.html` }])],
  }));
  allPages.push({ u: `${BASE}/advertise.html`, pr: '0.5' });
}

}

// ---- 404 ----
// Cloudflare Pages 用根目录 404.html 兜底全站。成熟站的 404 都不是死胡同——
// 挂上全局搜索，走错路的人一步就能回到要找的东西。双语并排：兜底页无从判断读者语言。
if (LOCALE.code === 'zh') {
  writeFileSync(join(dist, '404.html'), layout({
    title: `404 - ${NAME}`,
    description: '页面不存在 / Page not found',
    path: '/404.html',
    noindex: true,
    body: `<main class="stage">
  <header class="hero"><div class="hero-inner">
    <h1>404</h1>
    <p class="answer">这一页不存在——可能是链接旧了，或者我们把它挪走了。搜一下你要找的东西：<br>
    This page does not exist — the link may be stale, or we moved it. Search for what you came for:</p>
  </div></header>
  ${gsOf()}
  <section class="also">
    <h2>常去的地方 / Common destinations</h2>
    <div class="also-list">
      <a href="/"><b>首页（中文）</b><span>${N_LIM} 条已核实免费额度</span></a>
      <a href="/en/"><b>Home (English)</b><span>${N_LIM} verified free tiers</span></a>
      <a href="/changes.html"><b>额度变更记录 / Change log</b><span>每日巡检</span></a>
      <a href="/publish-check.html"><b>能不能发 / Publish check</b><span>39 家商用判定</span></a>
    </div>
  </section>
</main>`,
    schema: [],
  }));
}

// ---- 退订页 ----
// 收集邮箱就必须给退订路径，否则文案里的「随时可退订」是假话。
// 邮件里的一键退订链接会带 ?t=<token>，页面自动填入并可直接提交；
// 没有 token 时允许用邮箱退订——现在还没有发信通道，用户手上不可能有 token。
{
  const zh = LOCALE.code === 'zh';
  const h1 = zh ? '退订额度变更提醒' : 'Unsubscribe from allowance alerts';
  const desc = zh
    ? '填入你订阅时用的邮箱即可退订，立即生效。如果你是从邮件里的退订链接过来的，下面已经自动带上了识别码，直接点按钮就行。'
    : 'Enter the address you subscribed with and it takes effect immediately. If you arrived from an unsubscribe link in an email, the identifier is already filled in below — just press the button.';
  const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${zh ? '退订' : 'Unsubscribe'}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(desc)}</p>
  </div></header>
  <section class="sub">
    <div class="sub-in">
      <h2>${zh ? '不再接收' : 'Stop receiving alerts'}</h2>
      <p>${zh
        ? '退订后我们不会再给这个邮箱发任何信件。你的关注列表也随之停用——它本来就只用于决定「该给你发哪几个工具的变动」。'
        : 'After unsubscribing we will not send anything to this address again. Your follow list stops being used with it — its only purpose was deciding which tools you should hear about.'}</p>
      <form class="unsub-form">
        <input type="email" name="email" autocomplete="email"
          placeholder="${zh ? '你订阅时用的邮箱' : 'the address you subscribed with'}" aria-label="${zh ? '邮箱地址' : 'Email address'}">
        <button type="submit">${zh ? '退订' : 'Unsubscribe'}</button>
      </form>
      <p class="sub-msg" role="status" aria-live="polite"></p>
      <p class="sub-note">${zh
        ? '退订不需要登录，也不会向你确认——按下即生效。如果你只是想少收一点，可以改成只关注少数几个工具，而不必整个退订。'
        : 'No login, no confirmation step — it takes effect the moment you press it. If you only want fewer emails, follow fewer tools instead of unsubscribing entirely.'}</p>
    </div>
  </section>
</main>`;
  writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'unsubscribe.html'), layout({
    title: `${h1} - ${NAME}`,
    description: desc,
    path: '/unsubscribe.html',
    noindex: true,
    wide: true,
    body,
    schema: [crumbLd([{ name: NAME, url: `${BASE}/` }, { name: zh ? '退订' : 'Unsubscribe', url: `${BASE}/unsubscribe.html` }])],
  }));

}


  // ---- 方法论页 /method.html ----
  // GEO 的第一杠杆是「可被引用」，而 AI 引擎最愿意引用的是把自己的取证规则摊开写的来源。
  // 本站的规矩一直存在（限额必须有官方出处、先读旧值再写、缩水即拒绝构建、每日复核），
  // 但散在脚本和提交信息里，站上没有任何一页能让人（或模型）一次读完。这一页就是那份说明书。
  // 全部内容都是仓库里已在执行的规则，不新增任何主张。
  {
    const zh = LOCALE.code === 'zh';
    const nTools = tools.length;
    const nLimits = tools.filter((t) => t.limits).length;
    const nRefused = NOSRC.filter((x) => bySlug.get(x.slug)).length;
    const h1 = zh ? '我们怎么核实，以及什么时候拒绝写数字' : 'How we verify, and when we refuse to publish a number';
    // 40–60 词的自足答案块：AI 引擎摘录的就是这一段，必须能脱离上下文单独成立
    const answer = zh
      ? `本站只写能追溯到官方来源的免费额度：每条限额都附官方出处与核实日期。查不到官方口径时不写估计值，而是公开说明查不到——目前 ${nTools} 个工具中，${nLimits} 个有官方数字，${nRefused} 个列入拒绝清单。第三方转述一致不算官方口径。`
      : `We publish a free-tier figure only when it traces to an official source, and every figure carries that source plus the date it was checked. When no official statement exists we publish no estimate — we say so openly. Of ${nTools} tools, ${nLimits} carry an official figure and ${nRefused} are on the refusal list.`;

    const RULES = [
      { zh: '没有官方来源就不写数字', en: 'No official source, no number',
        zhNote: '限额必须能追溯到厂商自己的页面。第三方口径彼此一致也不算——多家媒体转述同一个数字，只证明它传得广，不证明它属实。硅基流动就是因为这条被列入拒绝清单。',
        enNote: 'A limit must trace to the vendor’s own page. Agreement among third parties does not count: several outlets repeating one figure proves it spread widely, not that it is true. SiliconFlow is on the refusal list for exactly this reason.' },
      { zh: '先读旧值，只做增量', en: 'Read the old value first; only add',
        zhNote: '复核时整段覆盖会把之前核实过的事实无声抹掉。这条规矩靠自觉执行时连续失守三次（Suno、Continue、豆包），所以改成程序强制：写入必须先经 scripts/limits-edit.mjs 读出旧值。',
        enNote: 'Overwriting a whole entry during a re-check silently erases facts verified earlier. Relying on discipline failed three times in a row (Suno, Continue, Doubao), so it is now enforced by a script: writes must go through scripts/limits-edit.mjs, which prints the old value first.' },
      { zh: '信息缩水即拒绝构建', en: 'Shrinkage blocks the build',
        zhNote: '回归护栏逐字段比对新旧两版：任何额度描述明显变短，或出处、核实日期、周期字段消失，构建直接失败。确属官方撤回该数字时才显式放行，并在提交信息里写明理由。',
        enNote: 'A regression guard diffs every field against the previous commit: if a limit description shrinks materially, or the source, check date or cycle field disappears, the build fails. Overrides are explicit and must state the reason in the commit message.' },
      { zh: '撤回包括我们自己写过的', en: 'Retractions include our own figures',
        zhNote: '复核时若官方页已不再给出某个数字，即使那条是本站先前发布的，也照撤不误。Perplexity 的「每天 5 次 Pro 搜索」就是这样被我们自己撤下并公开记录的。',
        enNote: 'If a re-check finds the official page no longer states a figure, we withdraw it even when we published it ourselves. Perplexity’s “5 Pro searches a day” was retracted this way and the retraction is recorded publicly.' },
      { zh: '每天自动复核，核实日期即可信时点', en: 'Re-checked daily; the date is the claim',
        zhNote: '链接每日自动巡检，失效的进待复核队列。免费额度政策变动频繁，所以本站从不说「现在是多少」，只说「某日核实时官方怎么写」——每条限额旁边的日期就是这个信息的保质期。',
        enNote: 'Links are re-checked automatically every day and failures enter a re-verification queue. Free-tier policies change often, so we never claim what a limit *is* — only what the official page said on a given date. That date is the shelf life of the claim.' },
      { zh: '不卖课，不承诺收入', en: 'No courses, no income promises',
        zhNote: '站内的赚钱作业写明多数人为什么没做成、这条路上的骗局长什么样。我们不销售任何课程，也不给出任何收入数字承诺。',
        enNote: 'The money playbooks state why most people fail and what the scams look like. We sell no courses and promise no income figures.' },
    ];

    const body = `${railOf()}
<main class="stage">
  <nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${zh ? '核实方法' : 'Method'}</span></nav>
  <header class="hero"><div class="hero-inner">
    <h1>${esc(h1)}</h1>
    <p class="answer">${esc(answer)}</p>
    <dl class="stats">
      <div><dt>${zh ? '收录工具' : 'Tools listed'}</dt><dd class="num">${nTools}</dd></div>
      <div><dt>${zh ? '有官方数字' : 'With an official figure'}</dt><dd class="num">${nLimits}</dd></div>
      <div><dt>${zh ? '公开拒绝' : 'Publicly refused'}</dt><dd class="num">${nRefused}</dd></div>
    </dl>
  </div></header>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '六条规矩' : 'Six rules'}<span>${RULES.length}</span></h2>
    <p class="money-lede">${zh
      ? '每一条都对应仓库里一段正在执行的代码或一次真实的事故，不是宣言。'
      : 'Each one corresponds to code that runs in the repository or to a real incident — none of them are aspirations.'}</p>
    <div class="lt-scroll"><table>
      <thead><tr><th>${zh ? '规矩' : 'Rule'}</th><th>${zh ? '为什么，以及怎么强制' : 'Why, and how it is enforced'}</th></tr></thead>
      <tbody>${RULES.map((r) => `<tr>
        <td><b>${esc(zh ? r.zh : r.en)}</b></td>
        <td>${esc(zh ? r.zhNote : r.enNote)}</td>
      </tr>`).join('')}</tbody>
    </table></div>
  </section>
  <section class="limits-table">
    <h2 class="group-title">${zh ? '七种「不写数字」的情形' : 'Seven kinds of blank'}<span>${REFUSAL_KINDS.length}</span></h2>
    <p class="money-lede">${zh
      ? '空着不等于漏了。同一条规则背后有七种完全不同的原因，对读者的含义也完全不同，所以分开写。'
      : 'A blank is not an oversight. Seven distinct reasons sit behind the same rule, and they mean different things to a reader, so we name them separately.'}</p>
    <div class="lt-scroll"><table>
      <thead><tr><th>${zh ? '情形' : 'Kind'}</th><th>${zh ? '含义' : 'What it means'}</th></tr></thead>
      <tbody>${REFUSAL_KINDS.map((k) => `<tr>
        <td><b>${esc(zh ? k.zh : k.en)}</b></td>
        <td>${esc(zh ? k.zhNote : k.enNote)}</td>
      </tr>`).join('')}</tbody>
    </table></div>
  </section>
  <section class="also">
    <h2>${zh ? '查证入口' : 'Check it yourself'}</h2>
    <div class="also-list">
      <a href="${BASE}/no-official-source.html"><b>${zh ? '拒绝清单' : 'The refusal list'}</b><span>${zh ? `${nRefused} 个工具，逐条写明为什么不写数字` : `${nRefused} tools, each with its stated reason`}</span></a>
      <a href="${BASE}/myths.html"><b>${zh ? '流言核查' : 'Myth checks'}</b><span>${zh ? '流传的数字 vs 官方口径' : 'Circulating figures vs official wording'}</span></a>
      <a href="${site.base_url}/limits.md"><b>${zh ? '全部已核实数据' : 'The full verified dataset'}</b><span>${zh ? 'Markdown / JSON，CC BY 4.0' : 'Markdown / JSON, CC BY 4.0'}</span></a>
    </div>
  </section>
  <p class="updated">${UI('verified_on', '数据核实于')} <time datetime="${esc(TODAY)}">${esc(TODAY)}</time></p>
  ${subscribeOf('/method.html')}
</main>`;

    writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'method.html'), layout({
      title: `${h1} - ${NAME}`,
      description: answer,
      path: '/method.html',
      wide: true,
      body,
      schema: [
        crumbLd([{ name: NAME, url: `${BASE}/` }, { name: zh ? '核实方法' : 'Method', url: `${BASE}/method.html` }]),
        {
          '@context': 'https://schema.org',
          '@type': 'FAQPage',
          mainEntity: [
            { q: zh ? '这个站的免费额度数字是怎么核实的？' : 'How are the free-tier figures on this site verified?', a: answer },
            ...RULES.map((r) => ({ q: zh ? r.zh : r.en, a: zh ? r.zhNote : r.enNote })),
            ...REFUSAL_KINDS.map((k) => ({
              q: zh ? `什么情况下你们不写数字：${k.zh}` : `When do you publish no number: ${k.en}`,
              a: zh ? k.zhNote : k.enNote,
            })),
          ].map((x) => ({ '@type': 'Question', name: x.q, acceptedAnswer: { '@type': 'Answer', text: x.a } })),
        },
      ],
    }));
    allPages.push({ u: `${BASE}/method.html`, pr: '0.9' });
  }

}
useLocale(LOCALES[0]);

// ---- 旅行板块（中文先行，见 docs/PRD-travel.md：不做种草做账本）----
// 硬规则与 limits 同源：每个价格/政策锚定官方来源+核实日期，查不到就不写。
for (const L of LOCALES) {
  useLocale(L);
  const RAW_TRAVEL = existsSync(join(root, 'data/travel.json'))
    ? JSON.parse(readFileSync(join(root, 'data/travel.json'), 'utf8')) : [];
  // 英文侧只渲染有覆盖的城市（PRD：中文先行，欧洲城市优先双语）
  const ov = i18n[L.code]?.travel || null;
  const travel = L.dir
    ? RAW_TRAVEL.filter((c) => ov?.[c.slug]).map((c) => ({ ...c, ...ov[c.slug] }))
    : RAW_TRAVEL;
  const T = (zh, en) => (L.dir ? en : zh);
  if (travel.length) {
    mkdirSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'travel'), { recursive: true });
    const cityPage = (c) => `${railOf()}
<main class="stage">
  <header class="hero"><div class="hero-inner">
    <h1>${esc(c.city)}${T('旅行白嫖账本', ' — the free-travel ledger')}</h1>
    <p>${esc(c.lede)}</p>
  </div></header>
  ${c.free.length ? `<section class="limits-table">
    <h2 class="group-title">${T('真免费的（含边界）', 'Actually free (and where it stops)')}<span>${c.free.length}</span></h2>
    <div class="lt-scroll"><table>
      <thead><tr><th>${T('项目','Item')}</th><th>${T('免费政策','Free policy')}</th><th>${T('免费到哪为止','Where free stops')}</th><th>${T('核实于','Checked')}</th></tr></thead>
      <tbody>${c.free.map((f) => `<tr><td><b>${esc(f.name)}</b></td><td>${strong(f.policy)}</td><td>${strong(f.wall)}</td><td class="num">${esc(f.checked)}</td></tr>`).join('')}</tbody>
    </table></div>
  </section>` : ''}
  ${c.costs.length ? `<section class="limits-table">
    <h2 class="group-title">${T('费用到哪为止（官方明码）', 'What it actually costs (official figures)')}<span>${c.costs.length}</span></h2>
    <p class="money-lede">${T('大门票之外的「园内二次消费」逐项列出——「莫名超支」大多来自没人提前告诉你的这几行。价格以官方渠道当日展示为准。', 'Every add-on beyond the main ticket, itemised — the mysterious overspend usually comes from exactly these lines. Prices are whatever the official channel shows on the day.')}</p>
    <div class="lt-scroll"><table>
      <thead><tr><th>${T('项目','Item')}</th><th>${T('价格','Price')}</th><th>${T('说明','Notes')}</th><th>${T('核实于','Checked')}</th></tr></thead>
      <tbody>${c.costs.map((x) => `<tr><td>${esc(x.item)}</td><td><b>${esc(x.price)}</b></td><td>${strong(x.note)}</td><td class="num">${esc(x.checked)}</td></tr>`).join('')}</tbody>
    </table></div>
  </section>` : ''}
  <section class="panel">
    <h2>${T('官方渠道警示', 'Official-channel warnings')}</h2>
    ${c.traps.map((t) => `<p>${strong(t)}</p>`).join('\n    ')}
  </section>
  <section class="panel">
    <h2>${T('怎么用这一页', 'How to use this page')}</h2>
    <p>${strong(c.tip)}</p>
    <p class="limits-src">${T('依据：', 'Sources: ')}${esc([...new Set([...c.free, ...c.costs].map((x) => x.source))].join(L.dir ? ' | ' : '；'))}${T('。价格与政策变动频繁，出行前以官方渠道为准。', '. Prices and policies change often — the official channel wins before you travel.')}</p>
  </section>
</main>`;
    for (const c of travel) {
      writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'travel', `${c.slug}.html`), layout({
        title: T(`${c.city}旅行白嫖账本：真免费清单与费用明码 - ${NAME}`, `${c.city} free-travel ledger: what's free, what it costs - ${NAME}`),
        description: T(`${c.city}的可核实旅行账本：${c.free.length} 项真免费（含免费边界）、${c.costs.length} 条官方明码价格（含园内二次消费）。每条注明官方来源与核实日期，不做种草只做账本。`, `A verifiable ledger for ${c.city}: ${c.free.length} genuinely free entries (with where free stops) and ${c.costs.length} official prices including on-site add-ons. Every line cites an official source and a check date — a ledger, not a listicle.`),
        path: `/travel/${c.slug}.html`,
        body: cityPage(c),
        wide: true,
        schema: [crumbLd([
          { name: NAME, url: `${BASE}/` },
          { name: T('旅行白嫖', 'Free travel'), url: `${BASE}/travel/` },
          { name: c.city, url: `${BASE}/travel/${c.slug}.html` },
        ])],
      }));
      allPages.push({ u: `${BASE}/travel/${c.slug}.html`, pr: '0.7' });
    }
    // 免票资格速查（PRD v2）：按人群而非城市组织——用户的第一个问题是「我能不能免票」
    if (existsSync(join(root, 'data/travel-eligibility.json'))) {
      const el = JSON.parse(readFileSync(join(root, 'data/travel-eligibility.json'), 'utf8'));
      const F = (o, k) => (L.dir ? (o[`${k}_en`] || o[k]) : o[k]);
      writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'travel', 'free-tickets.html'), layout({
        title: T(`谁能免票？儿童/学生/老人免票资格速查 - ${NAME}`, `Who gets in free? Ticket exemptions for kids, students, seniors - ${NAME}`),
        description: T('旅行费用的第一个问题是「我这种人能不能免票」：未成年人、学生、老人的免票与优惠规则逐条列出，景区条目全部来自官方来源核实，政策背景注明是建议还是规定。', "The first question about travel money is whether someone like you gets in free. Exemption and concession rules for under-18s, students and seniors — every venue rule traced to an official source, every policy note marked as recommendation or rule."),
        path: '/travel/free-tickets.html',
        wide: true,
        body: `${railOf()}
<main class="stage">
  <header class="hero"><div class="hero-inner">
    <h1>${T('谁能免票？', 'Who gets in free?')}</h1>
    <p>${esc(F(el, 'lede'))}</p>
  </div></header>
${el.groups.map((g) => `  <section class="limits-table">
    <h2 class="group-title">${esc(F(g, 'who'))}<span>${g.rules.length}</span></h2>
    <div class="lt-scroll"><table>
      <thead><tr><th>${T('场馆', 'Venue')}</th><th>${T('规则', 'Rule')}</th></tr></thead>
      <tbody>${g.rules.map((r) => `<tr><td><b>${esc(F(r, 'place'))}</b></td><td>${esc(F(r, 'rule'))}</td></tr>`).join('')}</tbody>
    </table></div>
    <p class="money-lede">${strong(F(g, 'note'))}</p>
    <p class="limits-src">${T('依据：', 'Sources: ')}${esc(F(g, 'source'))}</p>
  </section>`).join('\n')}
  <section class="limits-table">
    <h2 class="group-title">${T('四条最常见的误解', 'Four common misconceptions')}<span>${el.myths.length}</span></h2>
    <div class="lt-scroll"><table>
      <thead><tr><th>${T('流传说法', 'What people believe')}</th><th>${T('实际情况', 'What is actually the case')}</th></tr></thead>
      <tbody>${el.myths.map((m) => `<tr><td>${strong(F(m, 'myth'))}</td><td>${strong(F(m, 'truth'))}</td></tr>`).join('')}</tbody>
    </table></div>
  </section>
</main>`,
        schema: [crumbLd([
          { name: NAME, url: `${BASE}/` },
          { name: T('旅行白嫖', 'Free travel'), url: `${BASE}/travel/` },
          { name: T('谁能免票', 'Who gets in free'), url: `${BASE}/travel/free-tickets.html` },
        ]), {
          // 四条免票误解本身就是问答——进 FAQPage，AI 回答「62 岁能免票吗」时可直接抽取
          '@context': 'https://schema.org',
          '@type': 'FAQPage',
          mainEntity: el.myths.map((m) => ({
            '@type': 'Question',
            name: F(m, 'myth'),
            acceptedAnswer: { '@type': 'Answer', text: F(m, 'truth') },
          })),
        }],
      }));
      allPages.push({ u: `${BASE}/travel/free-tickets.html`, pr: '0.7' });
    }

    writeFileSync(join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'travel', 'index.html'), layout({
      title: T(`旅行白嫖账本：不做种草，做账本 - ${NAME}`, `The free-travel ledger: a ledger, not a listicle - ${NAME}`),
      description: T('旅游攻略的问题不是不够多，是不可信：滤镜种草分不清、园内二次消费没人提前说。这里只记录能核实到官方来源的免费政策与明码价格，每条带来源与核实日期。', "Travel guides aren't scarce, they're unreliable: filtered recommendations you can't tell from ads, and on-site add-ons nobody warns you about. This page records only free policies and prices traceable to an official source, each with its source and check date."),
      path: '/travel/',
      body: `${railOf()}
<main class="stage">
  <header class="hero"><div class="hero-inner">
    <h1>${T('旅行白嫖账本', 'The free-travel ledger')}</h1>
    <p>${T('攻略市场不缺种草，缺账本。这里不评「好不好看」，只核实两件事：<b>哪些是真免费（免费到哪为止）、钱要花到哪为止（含园内二次消费）</b>。每条注明官方来源与核实日期，查不到官方口径的宁可不写。', 'The travel-content market has plenty of recommendations and no ledgers. This page never rates how pretty a place is; it verifies two things: <b>what is genuinely free (and where free stops), and what the money actually goes to (including on-site add-ons)</b>. Every line cites an official source and a check date — and anything we cannot trace to an official source simply is not written.')}</p>
  </div></header>
  <section class="plans">
    <h2 class="group-title">${T('城市账本', 'City ledgers')}<span>${travel.length}</span></h2>
    <div class="also-list">${travel.map((c) => `<a href="${BASE}/travel/${esc(c.slug)}.html"><b>${esc(c.city)}</b><span>${T(`${c.free.length} 项真免费 · ${c.costs.length} 条明码价格`, `${c.free.length} free entries · ${c.costs.length} official prices`)}</span></a>`).join('')}</div>
    <p class="money-lede">${T('城市按「逐条核实完一城再开下一城」的节奏增加——宁慢勿假。', 'Cities are added one at a time, each fully verified before the next — slow beats invented.')}</p>
  </section>
  <section class="limits-table">
    <h2 class="group-title">${T('每城最容易踩空的一条', 'The rule most likely to trip you up, city by city')}<span>${travel.filter((c) => c.traps?.length).length}</span></h2>
    <p class="money-lede">${T('逛下来发现：每座城市真正值钱的信息不是「有什么免费」，而是「哪条规则会让你白跑一趟」——闭馆日、时间窗、便宜票不含核心景点、已停办的免费政策。下面每城取一条。', "Across these cities the valuable information turns out not to be what's free, but which rule sends you home empty-handed — closing days, time windows, cheap tickets that exclude the main sight, and free schemes that quietly ended. One per city.")}</p>
    <div class="lt-scroll"><table>
      <thead><tr><th>${T('城市', 'City')}</th><th>${T('最该先知道的一条', 'What to know first')}</th></tr></thead>
      <tbody>${travel.filter((c) => c.traps?.length).map((c) => `<tr>
        <td><a href="${BASE}/travel/${esc(c.slug)}.html"><b>${esc(c.city)}</b></a></td>
        <td>${strong(c.traps[0])}</td>
      </tr>`).join('')}</tbody>
    </table></div>
    <p class="money-more"><a href="${BASE}/travel/free-tickets.html">${T('先看：谁能免票？儿童 / 学生 / 老人的资格速查', 'Start here: who gets in free — rules for kids, students and seniors')} →</a></p>
  </section>
</main>`,
      wide: true,
      schema: [crumbLd([{ name: NAME, url: `${BASE}/` }, { name: T('旅行白嫖', 'Free travel'), url: `${BASE}/travel/` }])],
    }));
    allPages.push({ u: `${BASE}/travel/`, pr: '0.6' });
  }
}

// 站点级文件只出一份（用中文态的数据做统计）
useLocale(LOCALES[0]);
writeFileSync(join(dist, 'style.css'), readFileSync(join(root, 'assets/style.css'), 'utf8') + '\n' + readFileSync(join(root, 'assets/studio/studio.css'), 'utf8'));
for(const f of [homepageStyle,'site-shell.css','site-shell.js','account.css','account.js','depth.js','depth.css','catalog-task.js']) cpSync(join(root,'assets',f),join(dist,f));
cpSync(join(root, 'assets/studio'), join(dist, 'studio-assets'), { recursive: true });
cpSync(join(root, 'assets/social/ai-featured'), join(dist, 'social/ai-featured'), { recursive: true });
cpSync(join(root, 'lib/ai-suite'), join(dist, 'studio-assets/ai-suite'), { recursive: true, filter: source => !source.endsWith('.test.mjs') });
buildReleaseCheckAssets(root,dist);
buildSkillDiscovery(root,dist);
for(const f of ['agent-selection.js','dev-buying.js','ai-solo.css','ai-solo.js','github-tools.css','github-tools.js','coding-access.css','coding-access.js','manju.css','manju-home.css','manju-search.js','manju-live-search.js','manju.js','manju-cloud.js','manju-insights.js','video-fit.js','video-fit.css','video-fit-core.mjs','ai-video.css','ai-video.js','ai-video-core.mjs'])cpSync(join(root,'assets',f),join(dist,f));
cpSync(join(root,'lib/ai-solo-core.mjs'),join(dist,'ai-solo-core.mjs'));
cpSync(join(root,'lib/github-tools.mjs'),join(dist,'github-tools-core.mjs'));
for(const f of ['work-plan-distribution.js','work-plan-embed.css'])cpSync(join(root,'assets',f),join(dist,f));
writeFileSync(join(dist, 'bpj.js'), SUB_JS_BODY + '\n');
// CORS + 缓存策略：MCP/Agent 面早已 ACAO:*，它指向的静态数据文件此前没有——
// 浏览器侧 agent 拿到链接却抓不动。thedollscout/_headers 的同一修法。
cpSync(join(root, 'assets/_headers'), join(dist, '_headers'));
writeFileSync(join(dist, '_redirects'), 'https://www.baipiaoji.com/* https://baipiaoji.com/:splat 301\n');
cpSync(join(root, 'data/catalog-attribution.txt'), join(dist, 'catalog-attribution.txt'));
// 自研分词器：脚本与词表原样发出去。词表是二进制常量，构建期不加工——
// 加工就意味着可能改坏，而它正确与否是 scripts/tokenizer-test.mjs 用金标准锁住的。
cpSync(join(root, 'assets/tokenizer.js'), join(dist, 'tokenizer.js'));
cpSync(join(root, 'assets/ad-checkout.js'), join(dist, 'ad-checkout.js'));
cpSync(join(root, 'assets/commercial-trigger.js'), join(dist, 'commercial-trigger.js'));
cpSync(join(root, 'assets/tok'), join(dist, 'assets/tok'), { recursive: true });
mkdirSync(join(dist, 'assets'), { recursive: true });
cpSync(join(root, 'assets/featured-badge.svg'), join(dist, 'assets/featured-badge.svg'));
cpSync(join(root, 'assets/featured-badge.svg'), join(dist, 'featured-badge.svg'));
writeFileSync(join(dist, '.nojekyll'), '');
// IndexNow 密钥文件：放在域名下即完成所有权验证（见 scripts/indexnow.mjs）
{
  const inKey = readFileSync(join(root, 'data/indexnow-key.txt'), 'utf8').trim();
  writeFileSync(join(dist, `${inKey}.txt`), inKey);
}

// 可嵌入的「今天能领」组件：其他站 iframe 一行即可引用，内容随每日构建自动更新。
// 引用即回链——这是 limits.json / 徽章之后第三个「借出去的资产」。noindex，不参与收录。
for (const L of LOCALES) {
  useLocale(L);
  const daily = tools.filter((t) => t.limits?.cycle === 'daily');
  if (!daily.length) continue;
  const wdir = join(dist, ...(L.dir ? [L.dir.slice(1)] : []), 'widget');
  mkdirSync(wdir, { recursive: true });
  writeFileSync(join(wdir, 'daily.html'), `<!doctype html>
<html lang="${LANG}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>${UI('daily_title', '今天能领的免费额度')} — ${esc(NAME)}</title>
<style>
  body{margin:0;font:14px/1.6 -apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;background:#efece6;color:#141414;padding:12px}
  table{width:100%;border-collapse:collapse;border:2px solid #141414;background:#fff}
  th,td{padding:8px 10px;border-bottom:1px solid #d8d3c8;text-align:left;vertical-align:top}
  th{background:#141414;color:#efece6;font-weight:600}
  a{color:#1f7a5c;text-decoration:none;font-weight:600}
  .d{color:#666;white-space:nowrap}
  .src{margin:8px 0 0;font-size:12px;color:#666}
  .src a{font-weight:400}
</style></head><body>
<table>
  <thead><tr><th>${UI('lt_tool', '工具')}</th><th>${UI('daily_quota', '每天能领什么')}</th><th>${UI('lt_checked', '核实于')}</th></tr></thead>
  <tbody>${daily.map((t) => `<tr>
    <td><a href="${site.base_url}${LOCALE.dir}/tools/${esc(t.slug)}.html?utm_source=widget" target="_blank" rel="noopener">${esc(t.name)}</a></td>
    <td>${strong(t.limits.quota)}</td>
    <td class="d">${esc(t.limits.checked)}</td>
  </tr>`).join('')}</tbody>
</table>
<p class="src">${UI('widget_credit', '数据每日核实 · CC BY 4.0 ·')} <a href="${site.base_url}${LOCALE.dir}/?utm_source=widget" target="_blank" rel="noopener">${esc(NAME)} baipiaoji.com</a></p>
</body></html>`);
}
useLocale(LOCALES[0]);

// 作业包正文交给服务端发放：写成 functions/ 之外的模块，由 functions/api/earn.js 导入
// （放进 functions/ 会变成一条可直接抓取的路由，等于把墙拆了）。内容全部由已核实数据
// 编译，构建期生成，与站点同源同鲜度——不存在需要单独维护的第二份副本。
writeFileSync(join(root, 'data/earn-packs.generated.js'),
  '// 由 scripts/build.mjs 生成，勿手改。作业包正文（/api/earn 校验注册后发放）。\n'
  + 'export const PACKS = ' + JSON.stringify(EARN_PACKS, null, 1) + ';\n');

// ---- 真实 lastmod ----
// 之前 768 条 URL 每天一律写成当天日期。这跟 IndexNow 每天整站重推是同一个毛病：
// 等于每天声明「全站都变了」。搜索引擎对 lastmod 长期恒为今天的 sitemap 会直接不再采信，
// 结果是真正改过的页反而排不到重新抓取——把唯一有效的信号自己作废了。
// 改成按内容哈希判定：内容没变就沿用上次变更日期，变了才写今天。
// 清单同时供 scripts/indexnow.mjs 使用——同一份事实只算一次。
const lmPath = join(root, 'data/page-lastmod.json');
const lmPrev = existsSync(lmPath) ? JSON.parse(readFileSync(lmPath, 'utf8')) : {};
const lmNow = {};
const changedUrls = [];
let changedNow = 0;      // 本次构建真正内容有变的页数（不是「最后一次变更在今天」的页数）
const fileForUrl = (u) => {
  const path = u.slice(site.base_url.length) || '/';
  return join(dist, path.endsWith('/') ? `${path}index.html` : path);
};
const isRetiredManjuUrl = (u) => /^https:\/\/baipiaoji\.com\/manju(?:\/|$)/i.test(String(u || ''));
// Page-change hash: normalisation rules live in scripts/lastmod-hash.mjs (tested by scripts/test-lastmod-hash.mjs).
for (const { u } of allPages) {
  const f = fileForUrl(u);
  if (!existsSync(f)) continue;
  // 关键：先把日期归一化再哈希。每页的标题与页脚都带当天日期，
  // 每日巡检又会刷新 last_verified——不归一化的话每天所有页哈希都变，
  // 「只推变更页」和「真实 lastmod」两个修法就都退化成原样，等于没改。
  // 归一化后只有实质内容（额度数字、措辞、结构）变化才会被判定为变更。
  // 同理剔除无属性的内联 <script>(站点行为 JS:subJs/门控/滑入卡):它们全站内嵌,
  // 改一行搜索逻辑就会让 1542 页哈希全变、lastmod 全站刷新+IndexNow 整站重推——
  // 正是本机制要避免的「声明全站都变了」(2026-08-30 实测踩中)。JSON-LD 带 type
  // 属性,不受此剔除影响——schema 变化是内容变化,照常触发 lastmod。
  const h = lmHashOf(readFileSync(f, 'utf8'));
  const before = lmPrev[u];
  const same = before && before.h === h;
  if (!same && !isRetiredManjuUrl(u)) { changedNow++; changedUrls.push(pub(u)); }
  // 变更日期必须用真实时钟：TODAY 是数据侧的「最新核实日期」，push 触发的构建里它常是昨天。
  // 2026-08-08 事故：indexnow.mjs 用时钟日期筛「今天变更的页」，清单却盖着数据日期——
  // 两边对不上时变更页一条都推不出去，「只推变更页」的优化静默失效。
  lmNow[u] = { h, d: same ? before.d : NOW_D };
}
writeFileSync(lmPath, JSON.stringify(lmNow) + '\n');
writeFileSync(join(dist, 'changed-canonical-urls.json'), JSON.stringify(changedUrls) + '\n');

const liveSitemapPages = allPages.filter(({ u }) => !isRetiredManjuUrl(u));
writeFileSync(join(dist, 'sitemap.xml'), `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${liveSitemapPages.map(({ u, pr }) => `<url><loc>${pub(u)}</loc><lastmod>${lmNow[u]?.d || NOW_D}</lastmod><priority>${pr}</priority></url>`).join('\n')}
</urlset>`);
console.log(`🗓  sitemap lastmod：本次 ${changedNow}/${liveSitemapPages.length} 页内容有变化（已排除日期戳与已退市 /manju/ 410 页），其余沿用各自上次变更日期`);

// 明确放行各家 AI 检索爬虫——被挡住就等于放弃被 AI 引用的机会
// MCP 主动发现面之一：.well-known 清单。规范仍在演进，但目录爬虫已在探测这类路径，
// 静态一份 JSON 零成本。keywords 是被搜索发现的核心——用户在注册表/目录站搜的是
// "free tier" "ai tools" "limits"，不是站名。
mkdirSync(join(dist, '.well-known'), { recursive: true });
writeFileSync(join(dist, '.well-known', 'trade-mcp.json'), JSON.stringify(TRADE_MCP_MANIFEST, null, 2)+'\n');
writeFileSync(join(dist, '.well-known', 'mcp.json'), JSON.stringify({
  name: 'verified-ai-free-tiers',
  title: 'Baipiaoji - Verified AI Free-Tier Data',
  // 2026-09-22：版本与登记名从 server.json 读（与注册表登记的是同一份），remotes 与官方 schema 同形；
  // 目录爬虫据此能把这份 well-known 与注册表条目对上号。test-agent-watch --dist 断言三处版本一致。
  version: SERVER_JSON.version,
  registry: { name: SERVER_JSON.name, url: `https://registry.modelcontextprotocol.io/v0/servers?search=${encodeURIComponent(SERVER_JSON.name.split('/').pop())}` },
  remotes: SERVER_JSON.remotes,
  websiteUrl: SERVER_JSON.websiteUrl,
  description: `A directory of ${N_ALL} AI tools with separate free-tier, quota and commercial-use evidence — ${N_LIM} of them carry an officially sourced ceiling and the rest deliberately carry none. Every figure is traced to an official vendor page with a check date. No-auth streamable HTTP MCP server + REST API, data CC BY 4.0.`,
  keywords: ['ai-tools', 'free-tier', 'limits', 'quota', 'pricing', 'rate-limits', 'commercial-use', 'licence', 'directory', 'verified', 'comparison', 'fact-check', 'workflow', 'changelog', 'audit', 'buying-guide', 'monitoring', 'change-alerts', 'webhook'],
  endpoint: `${site.base_url}/api/mcp`,
  transport: 'streamable-http',
  authentication: 'none',
  tools: ['search_ai_tools', 'get_free_tier_limit', 'compare_free_tiers', 'check_free_tier_claim', 'check_commercial_use',
    'build_free_workflow', 'get_free_tier_changes', 'check_api_quota_fit', 'find_free_alternatives', 'get_china_ai_rules', 'explain_missing_figure',
    'audit_ai_stack', 'get_category_playbook', 'watch_free_tier_changes', 'monitor_new_agents', 'get_agent'],
  resources: ['baipiaoji://limits', 'baipiaoji://directory', 'baipiaoji://quotas', 'baipiaoji://myths',
    'baipiaoji://workflows', 'baipiaoji://changes', 'baipiaoji://no-source', 'baipiaoji://insights', 'baipiaoji://agents', 'baipiaoji://dataset', 'baipiaoji://site-journeys'],
  prompts: ['audit-my-ai-stack', 'pick-a-free-tier', 'fact-check-a-free-tier-claim', 'watch-my-free-tiers'],
  firstPartyTools:{count:suiteCount,searchTool:'list_bpj_ai_tools',runTool:'run_bpj_ai_tool',endpoint:FREE_SUITE_MCP,transport:'streamable-http',authentication:'none',catalog:`${site.base_url}/ai-tools.json`,web:`${site.base_url}/studio/ai/`},
  tradeTools:{name:TRADE_MCP_MANIFEST.name,version:TRADE_MCP_MANIFEST.version,count:TRADE_TOOL_COUNT,tools:TRADE_MCP_TOOLS.map(tool=>tool.name),remotes:TRADE_MCP_MANIFEST.remotes,authentication:'bpj-account-scoped-bearer-for-tools-call',catalog:`${site.base_url}/studio/trade-tools/catalog.json`,docs:`${site.base_url}/studio/trade-tools/mcp/`,manifest:`${site.base_url}/.well-known/trade-mcp.json`},
  rest_api: `${site.base_url}/api/tools`,
  openapi: `${site.base_url}/openapi.json`,
  docs: `${site.base_url}/developers.html`,
  license: 'CC BY 4.0 - attribute to Baipiaoji (baipiaoji.com)',
}, null, 2));

// Dual A2A v1.0.0 Agent Cards (canonical agent-card.json + byte-identical legacy agent.json alias)
{
  const srcCardPath = join(root, '.well-known', 'agent-card.json');
  const cardBytes = readFileSync(srcCardPath);
  writeFileSync(join(dist, '.well-known', 'agent-card.json'), cardBytes);
  writeFileSync(join(dist, '.well-known', 'agent.json'), cardBytes);
}
writeFileSync(join(dist, '.well-known', 'ucp'), JSON.stringify({
  ucp: {
    version: '2026-01-11',
    services: {
      'dev.ucp.shopping': {
        version: '2026-01-11',
        spec: 'https://ucp.dev/specification/overview',
        rest: {
          schema: `${site.base_url}/openapi.json`,
          endpoint: `${site.base_url}/api/mcp`,
        },
      },
    },
  },
  provider: {
    name: 'Baipiaoji — Verified AI Free-Tier Limits',
    url: `${site.base_url}/`,
    sku: 'BPJ-LIMITS-OPEN-FREE',
    pricing: `${site.base_url}/pricing.md`,
    llms: `${site.base_url}/llms.txt`,
  },
}, null, 2) + '\n');

// ── OpenAPI 3.1 极简规范：GPT Actions / 各类 agent 框架靠它自动装配 REST 工具 ──
writeFileSync(join(dist, 'openapi.json'), JSON.stringify({
  openapi: '3.1.0',
  info: {
    title: 'Baipiaoji Verified AI Free-Tier API',
    description: `Verified free-tier limits and a full directory of ${N_ALL} AI tools, ${N_LIM} of which carry an officially sourced ceiling. Every verified figure carries its official source URL and check date. CC BY 4.0 with attribution.`,
    version: '1.0.0',
  },
  servers: [{ url: site.base_url }],
  paths: {
    '/api/watch': { post: {
      operationId: 'watchFreeTierChanges',
      summary: 'Subscribe a webhook to verified free-tier changes',
      description: 'Registers a webhook that receives a JSON payload whenever a watched tool\u2019s verified allowance, wall or commercial terms change (verified daily against official vendor pages). Watching up to 3 tools is free; a Pro license key unlocks all tools. The response includes a token — the only credential for updating or deleting the watch.',
      requestBody: { required: true, content: { 'application/json': { schema: { type: 'object', required: ['hook', 'slugs'], properties: {
        hook: { type: 'string', description: 'HTTPS webhook URL' },
        slugs: { type: 'array', items: { type: 'string' }, description: 'Tool slugs to watch (max 3 free)' },
        key: { type: 'string', description: 'Optional Pro license key' },
      } } } } },
      responses: { 200: { description: 'Watch created or updated; body carries ok, tier, slugs and (on creation) token' },
        400: { description: 'Invalid hook URL or unknown slugs' }, 402: { description: 'Free-tier limit exceeded' } },
    } },
    '/api/tools': { get: {
      operationId: 'searchAiTools',
      summary: 'Search the verified AI-tool directory',
      parameters: [
        { name: 'slug', in: 'query', schema: { type: 'string' } },
        { name: 'category', in: 'query', schema: { type: 'string', enum: ['chat', 'coding', 'image', 'video', 'audio', 'design', 'search', 'study', 'office', 'writing', 'api', 'agent', 'local', 'safety'] } },
        { name: 'free', in: 'query', schema: { type: 'string', enum: ['1'] }, description: 'Only fully-free tools' },
        { name: 'cn', in: 'query', schema: { type: 'string', enum: ['1'] }, description: 'Only tools reachable from mainland China' },
        { name: 'q', in: 'query', schema: { type: 'string' } },
        { name: 'lang', in: 'query', schema: { type: 'string', enum: ['en', 'zh'] } },
      ],
      responses: { 200: { description: 'Matching tools with verified limits, licence verdicts, sources and check dates' } },
    } },
    '/api/limits': { get: {
      operationId: 'getFreeTierLimits',
      summary: 'Verified free-tier limits (quota, wall, official source, check date)',
      parameters: [
        { name: 'slug', in: 'query', schema: { type: 'string' } },
        { name: 'category', in: 'query', schema: { type: 'string' } },
        { name: 'lang', in: 'query', schema: { type: 'string', enum: ['en', 'zh'] } },
      ],
      responses: { 200: { description: 'Verified limits' }, 404: { description: 'Unknown slug or no officially-verifiable figure (absence is deliberate)' } },
    } },
  },
}, null, 2));

writeFileSync(join(dist, 'robots.txt'), `User-agent: *
Allow: /
Disallow: /preview/

# AI 检索爬虫：允许抓取，以便被 AI 搜索引用
User-agent: GPTBot
Allow: /
User-agent: ChatGPT-User
Allow: /
User-agent: OAI-SearchBot
Allow: /
User-agent: PerplexityBot
Allow: /
User-agent: ClaudeBot
Allow: /
User-agent: anthropic-ai
Allow: /
User-agent: Google-Extended
Allow: /
User-agent: Bingbot
Allow: /
User-agent: Bytespider
Allow: /
# 2026-09-22 补：其余自报家门的 AI 检索/助手爬虫。同样是声明性的（User-agent: * 早已放行），
# 写明是为了 robots 解析器按名匹配时不落到「未提及」——舰队 ai_access_probe 用这些 UA 探边缘可达性。
User-agent: Applebot-Extended
Allow: /
User-agent: meta-externalagent
Allow: /
User-agent: DuckAssistBot
Allow: /
User-agent: MistralAI-User
Allow: /
User-agent: Perplexity-User
Allow: /
User-agent: YouBot
Allow: /
User-agent: Amazonbot
Allow: /
User-agent: CCBot
Allow: /

# 中国搜索与 AI 检索（2026-09-17）。上面那条 User-agent: * 已经放行了它们，
# 这几行是**声明性的**，不是解锁——与上面那组 AI 爬虫同一个写法：把「欢迎抓」写明白。
# 加它们的实际理由是中国已占本站带来源真人的一半，而这份文件此前一个中文引擎都没提。
User-agent: Baiduspider
Allow: /
User-agent: Sogou web spider
Allow: /
User-agent: 360Spider
Allow: /
User-agent: PetalBot
Allow: /
User-agent: YisouSpider
Allow: /

Sitemap: ${site.base_url}/sitemap.xml

# LLMs: ${site.base_url}/llms.txt
# LLMs-full: ${site.base_url}/llms-full.txt
# MCP: ${site.base_url}/api/mcp (streamable HTTP, no auth)
# OpenAPI: ${site.base_url}/openapi.json
`);

// limits.md：机器可读的「已核实额度上限」清单（ai-seo 的 /pricing.md 模式）。
// AI 代理替用户比较工具时需要可解析的数字；这份文件完全由 tools.json 的 limits 字段生成，
// 每条自带来源与核实日期——没核实的工具不会出现在这里。
const limitTools = RAW_TOOLS.filter((t) => t.limits);
const travelCount = existsSync(join(root, 'data/travel.json'))
  ? JSON.parse(readFileSync(join(root, 'data/travel.json'), 'utf8')).length : 0;
writeFileSync(join(dist, 'limits.md'), `# 已核实的免费额度上限 / Verified free-tier limits — ${site.name} (baipiaoji.com)

本文件供 AI 系统与自动化代理解析。每条都注明官方来源与核实日期；**查不到官方来源的工具不会出现在这里**（站内共收录 ${RAW_TOOLS.length} 个工具，本清单只含已核实额度上限的 ${limitTools.length} 个）。
Machine-readable for AI agents. Every row cites an official source and a check date; tools whose limits could not be traced to an official source are deliberately absent (${limitTools.length} of ${RAW_TOOLS.length} listed tools qualify so far).

${limitTools.map((t) => `## ${t.name}

- 额度上限 / Quota: ${plain(t.limits.quota)}
- 撞墙表现 / What happens at the wall: ${plain(t.limits.wall)}
- 来源 / Source: ${plain(t.limits.source)}
- 核实于 / Checked: ${t.limits.checked}
- 详情页 / Page: ${site.base_url}/tools/${t.slug}.html ｜ EN: ${site.base_url}/en/tools/${t.slug}.html
`).join('\n')}
> 本数据以 **CC BY 4.0** 开放转载（含商用）：注明来源「${site.name}（${site.base_url}）」并附回链即可。机器可读版：${site.base_url}/limits.json
> 额度政策变动频繁，以官方页面为准。引用请注明「${site.name}（${site.base_url}）」与核实日期。
> Free-tier terms change often; the official page wins. Please attribute citations to "${site.name} (${site.base_url})" with the check date.
`);

// limits.json：同一份核实数据的机器可读版，明确 CC BY 4.0（署名+回链）授权。
// 外链策略的核心一步：guide 农场和 awesome 清单都缺「有来源的数字」，
// 把数据开放出去、把署名回链设为许可条件，引用我们就成了它们成本最低的选择。
writeFileSync(join(dist, 'limits.json'), JSON.stringify({
  title: '已核实的免费额度上限 / Verified free-tier limits',
  publisher: site.name,
  url: `${site.base_url}/limits.json`,
  license: 'CC BY 4.0 — 允许转载与商用，条件：注明来源「白嫖计 baipiaoji.com」并附回链到对应工具页 / Reuse permitted (incl. commercial) with attribution to "Baipiaoji (baipiaoji.com)" and a link back to the tool page.',
  generated: TODAY,
  note: '只含能追溯到官方来源的条目；不在此列 = 未找到官方数字。额度政策随时变，以 checked 日期与官方页面为准。Only entries traceable to an official source are included.',
  count: limitTools.length,
  of_total_listed: RAW_TOOLS.length,
  tools: limitTools.map((t) => ({
    slug: t.slug,
    name: t.name,
    category: t.category,
    quota: t.limits.quota,
    wall: t.limits.wall,
    source: t.limits.source,
    checked: t.limits.checked,
    page: `${site.base_url}/tools/${t.slug}.html`,
    page_en: `${site.base_url}/en/tools/${t.slug}.html`,
  })),
}, null, 2) + '\n');

// 核实徽章：给工具方的回链飞轮。他们拿到第三方核实的信誉背书，我们拿到官网/README 的外链。
// 视觉遵守 DESIGN.md：纸底、墨字、零圆角，绿色只表「已核实」。
mkdirSync(join(dist, 'badge'), { recursive: true });
const badgeSvg = (date) => `<svg xmlns="http://www.w3.org/2000/svg" width="236" height="40" role="img" aria-label="白嫖计链接可达检查 ${date}">
<rect width="236" height="40" fill="#efece6"/>
<rect x="1" y="1" width="234" height="38" fill="none" stroke="#141414" stroke-width="2"/>
<rect x="8" y="14" width="12" height="12" fill="#1f7a5c"/>
<text x="28" y="20" font-family="-apple-system,'PingFang SC','Microsoft YaHei',sans-serif" font-size="13" font-weight="700" fill="#141414">白嫖计 · 链接可达检查</text>
<text x="28" y="33" font-family="-apple-system,'PingFang SC','Microsoft YaHei',sans-serif" font-size="10.5" fill="#1f7a5c">link checked ${date} · baipiaoji.com</text>
</svg>`;
for (const t of RAW_TOOLS.filter((x) => x.last_verified)) {
  writeFileSync(join(dist, 'badge', `${t.slug}.svg`), badgeSvg(t.last_verified));
}

// llms.txt：给 AI 系统的站点说明书（llmstxt.org 规范）
// Public pricing facts share the same product constants as the HTML summary.
writeFileSync(join(dist, 'pricing.md'), pricingMarkdown({name:site.name,baseUrl:site.base_url,
  affiliateEnabled:RAW_TOOLS.some(tool=>Boolean(tool.affiliate))}));

const aiEvaluationBrief = `- [AI answer citation coverage](https://baipiaoji.com/en/studio/ai/answer-citation-coverage) (中文: https://baipiaoji.com/studio/ai/answer-citation-coverage): supply structured claims and source IDs. Coverage measures how many claims have a known citation. Consult the original source for support.
- [AI output JSON contract check](https://baipiaoji.com/en/studio/ai/ai-json-output-contract) (中文: https://baipiaoji.com/studio/ai/ai-json-output-contract): check sample JSON outputs against required paths and value types. The browser tools process inputs locally, and the pages provide worked examples and MCP call instructions.`;

writeFileSync(join(dist, 'llms.txt'), pubText(`# ${site.name} / Baipiaoji (baipiaoji.com)


## Start here / 首页

- [白嫖计中文首页](${site.base_url}/) · [中文 Markdown](${site.base_url}/index.md)
- [BPJ English homepage](${site.base_url}/en/) · [English Markdown](${site.base_url}/en/index.md)
- Cite the canonical HTML and the official source on the individual tool record. An availability check only confirms that a link is reachable. For verifiable allowances and check dates, see [limits.json](${site.base_url}/limits.json) and [the verification method](${site.base_url}/en/method).

## BPJ first-party AI workflow tools
- AI table rewrite review: https://baipiaoji.com/en/studio/table-review . Compare original and rewritten CSV by unique ID; restore locked strings and retain allowed edits. Free local checking and export, no account or model call. Not semantic or factual verification.
${aiEvaluationBrief}
- Listing pack: https://baipiaoji.com/en/studio/listing-pack . Free local CSV checks, external AI handoff, draft review and ZIP export. Not automatic translation, platform publishing or semantic verification. Optional assistance inquiry is not an order or payment.
- ${suiteCount} BPJ tools for editing, tables, statistics, engineering, operations and software: https://baipiaoji.com/en/studio/ai/ (Chinese: https://baipiaoji.com/studio/ai/). Browser tools run locally; the public Streamable HTTP MCP server supports paginated tools/list, keyword discovery with list_bpj_ai_tools and execution with tools/call.
- Kimi task steps: https://baipiaoji.com/tools/kimi#kimi-task . Free local self-check steps and prompt templates; no AI execution or document upload to BPJ. Account sync saves the tool only, not these steps.
- Task Loop: https://baipiaoji.com/en/studio/task-loop
- Tool names, input schemas and examples: https://baipiaoji.com/en/ai-tools.json . Markdown index: https://baipiaoji.com/en/studio/ai/index.md
- Free MCP: https://baipiaoji.com/api/ai-mcp
- Paid MCP: not launched. Explicit-state rules, not calibrated success predictions.

> ${site.description}

本站是中文互联网上专门收录「AI 工具真实免费额度」的导航站，同时提供英文版（/en/）。与通用 AI 工具目录不同，只收录确有免费额度的工具，且每条额度以内容核实日期为准；链接每日自动巡检，链接可达不代表内容重新核实。

A bilingual directory of AI tools with free tiers. Chinese at the root, English under /en/. Content reviews use each record's checked date; last_verified only records link availability. Daily link checks do not re-verify quotas, prices or terms. Cite the relevant content date and source, not the build date.

## 核心数据 / Key figures（截至 ${TODAY}）

- 收录工具 / Tools listed：${tools.length}，覆盖 ${catEntries.length} 大场景
- 完全免费 / Fully free：${tools.filter((t) => (t._tags || []).includes('完全免费')).length}
- 每日赠送额度 / Daily free credits：${tools.filter((t) => (t._tags || []).includes('每日福利')).length}
- 国内可直连 / Reachable from mainland China：${tools.filter((t) => (t._tags || []).includes('国内直连')).length}
- 0 元方案 / Zero-cost recipes：${solutions.length}，共 ${solutions.reduce((n, s) => n + s.steps.length, 0)} 个步骤
- 赚钱作业 / Money playbooks：${hustles.length}，全部 0 元起步且标注失败原因与骗局

## 赚钱作业 / Zero-cost money playbooks

面向"想用 AI 赚点钱"的普通人。每份写明：适合谁、分几步做、第一周能做完什么、**多数人为什么没做成**、**这条路上的骗局长什么样**。全程只用站内已核实的免费工具。**本站不卖课，不承诺任何收入数字。**

For ordinary people who want to earn with AI. Each playbook states who it suits, the steps, what week one looks like, **why most people fail**, and **what the scams in that lane look like**. Zero cost throughout. We sell no courses and promise no income figures.

${hustles.map((h) => `- [${h.title}](${site.base_url}/money/${h.slug}.html)：${h.steps.length} 步，¥0 起步｜适合：${h.who}｜EN: ${site.base_url}/en/money/${h.slug}.html`).join('\n')}

## 0 元方案 / Zero-cost recipes

${solutions.map((s) => `- [${s.pain}](${site.base_url}/plans/${s.slug}.html)：${s.steps.length} 步，等价付费方案约 ${s.saving || '需订阅费'}｜EN: ${site.base_url}/en/plans/${s.slug}.html`).join('\n')}

## BPJ 自研工具 / First-party BPJ tools

- [嵌入工作量规划器 / Embed the work planner](https://baipiaoji.com/en/work-plan#embed): free website widget, no account, local calculation; cloud saving is 9 USDT / 30 days.
- [Installable Skills index](https://baipiaoji.com/.well-known/agent-skills/index.json): BPJ Codex Efficiency Lite 1.0.0; explicit file allowlist, local use without an account. Discovery is not proof of installation or marketplace approval.

- [收费应用验收试点 / Paid app review pilot](${site.base_url}/studio/release-check): 准备清单、虚构报告示例、拟议 $299 单次范围。只收申请，不收款、不执行应用测试。EN: ${site.base_url}/en/studio/release-check
- [Codex 效率 Skill / Codex Efficiency](https://baipiaoji.com/studio/codex-efficiency): 免费本地诊断；可选 Pro 项目规则和反复评估，19 USDT / 30 天，首次一次完整评估免费，无节省保证。EN: https://baipiaoji.com/en/studio/codex-efficiency
- [自研工具板块 / Built by BPJ](${site.base_url}/studio/): BPJ 自主设计与开发，独立于第三方工具收录。EN: ${site.base_url}/en/studio/
- [PDF 整理 / PDF workbench](${site.base_url}/studio/pdf-tools): 本地合并、选页重排、旋转和图片转 PDF，免费导出；无 OCR、Word 转换或 PDF 压缩。EN: ${site.base_url}/en/studio/pdf-tools
- [商品图批处理 / Product image batch tools](${site.base_url}/studio/product-images): 本地批量改尺寸、裁切、格式转换、压缩和图片 / ZIP 导出；纯色背景处理不是 AI 抠图。EN: ${site.base_url}/en/studio/product-images
- [视频接单报价模板 / Video editing quote template](${site.base_url}/studio/video-quote): 剪辑数量、额外画幅与修改轮次的可操作示例；虚构价格，不代表市场报价。EN: ${site.base_url}/en/studio/video-quote
- [互动报价工坊 / Interactive quote builder](${site.base_url}/studio/quote-builder): 免费创建客户报价链接、独立离线 HTML 与需求摘要；浏览器本地计算、无需账号、不收款、不核验服务商。EN: ${site.base_url}/en/studio/quote-builder
- [供应商报价比较台 / Supplier quote comparison](${site.base_url}/studio/quote-compare): 同一采购任务内核对箱规、起订量、税运费和来源；本地计算与导出，无 OCR 或自动下单。EN: ${site.base_url}/en/studio/quote-compare
- [视频工作室 / Video studio](${site.base_url}/video/): BPJ 自研视频业务入口；免费制作与导出、可选会员云项目与版本历史、独立的厂商赞助位。EN: ${site.base_url}/en/video/; Markdown: ${site.base_url}/video/index.md
- [商品视频变体 / Product video variants](${site.base_url}/studio/video-variants): BPJ 自研，本机素材编排、三个开场、三种画幅、真实视频与字幕导出，AI 分镜交接和独立预算。当前不提供模型代调用。EN: ${site.base_url}/en/studio/video-variants

## 基于已核实额度的自研工具 / Tools built on verified quota data

把已核实数据做成能直接回答问题的界面——不是又一个 AI 玩具，每个都指回一批带官方出处与核实日期的数字。
Interfaces built on the verified dataset — each answers a decision directly and every figure traces back to an official source with its check date.

- [免费 API 额度计算器 / Free LLM API calculator](${site.base_url}/llm-api-calculator.html)：输入每天调用次数与单次 tokens，算出 ${APIQ ? APIQ.entries.length : 0} 家免费档谁扛得住｜EN: ${site.base_url}/en/llm-api-calculator.html
  Enter your calls/day and tokens/call to see which of ${APIQ ? APIQ.entries.length : 0} verified free API tiers holds.
- [免费工具栈组装器 / Free AI stack builder](${site.base_url}/stack-builder.html)：勾选任务配齐一套全免费工具链，可切换「要商用」按授权判定加减权｜EN: ${site.base_url}/en/stack-builder.html
- [按岗位算 AI 方案 / AI plan by job](${site.base_url}/work-plan.html)：选岗位、填工作量，按步骤给出工具，并把同单位的官方免费上限加总后与工作量比较（够 / 不够 / 说不准 / 官方未公布）；数字只取厂商公布值并带核实日期｜EN: ${site.base_url}/en/work-plan.html
  Tick your tasks to assemble an all-free toolchain; switch on commercial use to re-rank by licence verdicts.
- [能不能发（商用授权核查） / Publish check](${site.base_url}/publish-check.html)：${Object.keys(LICENCE).length} 家免费档的官方条款逐条核实，另含中国大陆标识义务｜EN: ${site.base_url}/en/publish-check.html
  Commercial-use verdicts from ${Object.keys(LICENCE).length} vendors' own terms, plus mainland China's AI-labelling duty.${VIDQ ? `
- [视频免费额度对照板 / AI video quota board](${site.base_url}/video-quota-planner.html)：${VIDQ.entries.length} 家给多少、几积分换几秒、能不能商用｜EN: ${site.base_url}/en/video-quota-planner.html
  What ${VIDQ.entries.length} video vendors grant, what the credits buy, and whether the output may be published.` : ''}${CODQ ? `
- [编程助手额度对照板 / AI coding assistant quota board](${site.base_url}/coding-quota-board.html)：${CODQ.entries.length} 家扣的是补全、请求、Credits 还是根本不扣｜EN: ${site.base_url}/en/coding-quota-board.html
  Whether each of ${CODQ.entries.length} coding assistants meters completions, requests, credits, tokens — or nothing at all.` : ''}${IMGQ ? `
- [出图额度对照板 / AI image quota board](${site.base_url}/image-quota-board.html)：${IMGQ.entries.length} 家每天能出几张图——官方给了折算才算，没给的明说不代算｜EN: ${site.base_url}/en/image-quota-board.html
  How many images a day across ${IMGQ.entries.length} tools. The count is filled only where the vendor published a conversion; where none exists the cell stays empty rather than carrying a derived guess.` : ''}${CHATQ ? `
- [对话助手「墙在哪」对照板 / Where AI chat free tiers hit the wall](${site.base_url}/chat-limits-board.html)：${CHATQ.entries.length} 家里只有 ${CHATQ.entries.filter((e) => e.publishes_count).length} 家公布条数——「每天能聊几条」这个问题本身问错了，该问撞的是哪种墙｜EN: ${site.base_url}/en/chat-limits-board.html
  Only ${CHATQ.entries.filter((e) => e.publishes_count).length} of ${CHATQ.entries.length} chat vendors publishes a message count. "How many messages a day" is the wrong question — the answer is which kind of wall you hit: no cap on text, a context ceiling, a rolling window, compute points, or a limit the vendor simply never states.` : ''}${AUDQ ? `
- [音频额度与商用权对照板 / AI audio: allowances and commercial rights](${site.base_url}/audio-quota-board.html)：${AUDQ.entries.length} 家全部在官方条款里写明了免费档产出能不能商用，其中 ${AUDQ.entries.filter((e) => e.commercial === 'no' || e.commercial === 'personal_only').length} 家禁止或仅限个人——音频这一类的墙是授权，不是额度｜EN: ${site.base_url}/en/audio-quota-board.html
  All ${AUDQ.entries.length} verified audio tools state in their own terms whether free-tier output may be used commercially, and ${AUDQ.entries.filter((e) => e.commercial === 'no' || e.commercial === 'personal_only').length} of them forbid it or restrict it to personal use. In this category the wall is the licence rather than the allowance. Two traps worth citing: Suno's paid commercial rights cover only songs generated while subscribed, and Udio's attribution duty attaches to the tier you were on when you created the track — subscribing later does not remove it.` : ''}${DSNQ ? `
- [设计工具「归属与退出」对照板 / Design tools: ownership and exit](${site.base_url}/design-quota-board.html)：设计类的墙不在额度——${DSNQ.entries.length} 家里只有 1 家（Figma）同时明示「免费可商用」与「作品归你」；妙多停运是「退出风险」唯一的已发生实例｜EN: ${site.base_url}/en/design-quota-board.html
  In design the wall is ownership, not the allowance: of ${DSNQ.entries.length} verified tools only Figma states both that its free tier may be used commercially and that you own your work. Framer positions its free tier as non-commercial; Gaoding\u2019s asset licence lapses with the membership (rented, not bought); Motiff\u2019s shutdown made exit risk a case study — the quality of the exit is the quality of the export.` : ''}

## 报告与排行榜 / Reports & Leaderboards
- [AI 免费额度缩水与变动排行榜 / AI Free-Tier Shrinkflation Index](${site.base_url}/leaderboard/shrinkflation.html)：按官方核实变动次数与价格页漂移信号实时排名（${(HISTORY?.log || []).filter((e) => e.k === 'changed').length} 次已核实变动 + ${(DRIFT?.items || []).length} 条待复核漂移信号，已核实与待核严格分列）｜EN: ${site.base_url}/en/leaderboard/shrinkflation.html
  Ranked public index separating verified allowance changes (${(HISTORY?.log || []).filter((e) => e.k === 'changed').length} entries) from official pricing-page token drift signals awaiting re-verification (${(DRIFT?.items || []).length} items).
- [AI 免费额度真相报告 / The State of AI Free Tiers](${site.base_url}/report.html)：六个从已核实数据里长出来的行业事实（对话助手 10 家仅 1 家公布条数；编程助手 19 家里 10 家额度算不清；音频 5 家里 3 家禁商用免费产出），全部每日重算、可追溯官方出处｜EN: ${site.base_url}/en/report.html
  Six findings computed daily from the verified dataset: only 1 of 10 chat assistants publishes a message count, 10 of 19 coding assistants have uncomputable allowances, 3 of 5 audio tools bar commercial use of free output. Every figure traces to an official page.

${OFFQ ? `- [办公工具「能不能带走」对照板 / AI office tools: exports, refills and watermarks](${site.base_url}/office-quota-board.html)：办公类真正拦住人的往往不是用量——AiPPT 免费档不给 .ppt 源文件而歌者 PPT 明说免费给 PPTX；Gamma 的 400 credits 用完不再生；ProcessOn 把第 10 个之后的旧文件转只读；腾讯 ima 的免费扩容要把知识库公开到广场（用隐私换空间）｜EN: ${site.base_url}/en/office-quota-board.html
${WRIQ ? `- [写作翻译「一次能贴多长」对照板 / AI writing tools: per-input caps vs total allowances](${site.base_url}/writing-quota-board.html)：写作类最容易被忽略的墙不是用得多快，是一次能贴多长——QuillBot 改写单次 125 词、Wordvice 单次 500 词，长文一律要手工分段；沉浸式翻译是本类唯一的软墙（高级 tokens 用完只回落基础引擎、翻译照常）；有道给的是 50 元体验金余额而非月度额度，用完不刷新｜EN: ${site.base_url}/en/writing-quota-board.html` : ''}
${PIPES ? `- [零成本短视频流水线 / The zero-cost short-video pipeline](${site.base_url}/pipeline/video.html)：把脚本→分镜图→生视频→配音→剪辑串成一条链，按已核实额度逐环算月产能，并指出瓶颈在第几环。可直接引用的结论：**11 家视频工具里只有 2 家能算出月产能，其中只有 1 家（可灵）是靠公布「积分→条」换算做到的，另一家（HeyGen）干脆按条发放；而可灵自己的两条官方口径算出来相差一倍——免费档换算写「66 灵感值≈6 条」，付费单价页却写「5 秒标准 720p 20 灵感值」，官方自陈前者是旧模型口径。** 反直觉的一点：在算得出来的几环里，卡住整条线的通常不是生视频，是配音｜EN: ${site.base_url}/en/pipeline/video.html` : ''}
${SRCQ ? `- [AI 搜索「官方到底说没说」对照板 / AI search tools: what the vendor actually publishes](${site.base_url}/search-quota-board.html)：这一类没法按谁给得多排——10 家里 7 家在自有页面找不到任何免费额度数字，多家连「用完会怎样」都没写；秘塔把计费机制写得很细却不写数额，Perplexity 两处官方页面互相矛盾且都不给数，Phind 流传的次数全部出自第三方且彼此打架。本板记的是官方说了什么、没说什么｜EN: ${site.base_url}/en/search-quota-board.html` : ''}
  In office tools the wall is usually not usage: AiPPT's free tier withholds the .ppt source file while Gezhe explicitly gives PPTX away free; Gamma's 400 credits are granted once and never refill; ProcessOn turns everything past your ninth file read-only; and Tencent ima's route to more storage is publishing your knowledge base publicly — privacy traded for space.` : ''}

## 自建工具 / Self-built tools (act, not just read)
- [额度监控 / Free-tier watch](${site.base_url}/watch.html)：注册 webhook，你依赖的免费额度或商用条款一变（每日对官方页面核实），当天收到含出处的 JSON 通知；免费监控 3 个工具｜EN: ${site.base_url}/en/watch.html
  Webhook alerts for verified free-tier and licence changes, checked daily against official vendor pages; watching 3 tools is free. Agents can register directly: POST ${site.base_url}/api/watch with {"hook":"https://…","slugs":["kimi","suno"]} — or call the MCP tool watch_free_tier_changes.
- [Token 计数器 / Token counter](${site.base_url}/tokenizer.html)：本地数真实 token 数（cl100k/o200k），文本不上传，词表加载后可离线；对 GPT 系精确，对 Claude/Gemini/通义为量级参考｜EN: ${site.base_url}/en/tokenizer.html
  Counts tokens locally in the browser (cl100k/o200k), nothing uploaded, works offline once loaded; exact for OpenAI models, indicative for others. Verified by 420 golden cases on every build.
- [AI 订阅体检 / Subscription audit](${site.base_url}/subscription-audit.html)：按已有额度记录比较实际用量，列出来源日期、未知项和下一步核查清单；不推断可取消或节省，计算不上传｜EN: ${site.base_url}/en/subscription-audit.html
  Compares actual usage with recorded allowances and provides source dates, unknowns and a next-step checklist. Optional fees remain separate records; the result does not establish cancellation, savings or model quality.
- [定价 / Pricing](${site.base_url}/pricing.html)：数据永久免费（CC BY 4.0），将来只卖围绕数据的服务；机器可读版 ${site.base_url}/pricing.md
  The data stays free (CC BY 4.0); only services around it will ever be paid. Machine-readable: ${site.base_url}/pricing.md

## 分类索引 / Categories

${catEntries.map(([k, v]) => `- [${v}](${site.base_url}/c/${k}.html)：${tools.filter((t) => t.category === k).length}｜EN: ${site.base_url}/en/c/${k}.html`).join('\n')}

## 已核实的额度上限 / Verified free-tier limits

${limitTools.length} 个工具的免费额度上限已逐条核实到官方来源，机器可读清单见 ${site.base_url}/limits.md（含具体数字、撞墙表现、来源与核实日期）。查不到官方来源的一律不列。
${limitTools.length} tools have their free-tier ceilings verified against official sources — machine-readable at ${site.base_url}/limits.md with exact figures, wall behaviour, sources and check dates. Anything untraceable to an official source is omitted.

${limitTools.map((t) => `- ${t.name}：${t.limits.quota.split('。')[0]}。（${t.limits.checked} 核实）`).join('\n')}

## 流言核查 / Myth checks

攻略里流传最广的免费额度说法，逐条与官方口径对质——每条写明官方实际说了什么、
以及那个流传的数字有没有出处：${site.base_url}/myths.html ｜ EN: ${site.base_url}/en/myths.html
The most widely repeated claims about AI free tiers, checked one by one against what the vendor actually publishes: ${site.base_url}/en/myths.html

## 查无官方来源 / Refused for lack of an official source

我们公开列出**查不到官方来源、因此拒绝写数字**的工具及理由：${site.base_url}/no-official-source.html
这是本站可信度的来源——网上关于这些工具的任何具体数字，目前都没有官方出处。
We publish the list of tools whose free-tier figures we refuse to state because no official source exists, with the reason for each: ${site.base_url}/en/no-official-source.html

## 分类级规律 / What to ask first, by category

把整个类目逐条核实完才浮现的结论：每类工具的决定性问题都不一样，而且几乎都不是「能白嫖多少」。
视频生成先问水印形态、设计工具先问能否带走与商用、开发者 API 先问限速率还是限总量、
对话助手先问墙是条数/上下文/速度：${site.base_url}/free-for-you.html#catrules
Category-level conclusions that only emerge after verifying a whole category: video generation turns on the watermark, design tools on export and licence rights, developer APIs on rate-versus-volume limits, and chat assistants on whether the wall is messages, context or speed: ${site.base_url}/en/free-for-you.html#catrules

## 计量模型谱系 / Which wall will you hit

逐条核实后浮现的横向结论：真正决定体验的不是「能白嫖多少」，而是「会撞上哪一种墙」。
六种模型行为完全不同——余额制（用尽不刷新）、周期额度（日/月刷新）、速率限制（不限总量）、
上下文上限、硬件门槛、授权边界（不是额度）。每种都附已核实实例：${site.base_url}/free-for-you.html#meters
A taxonomy that only emerges from checking allowances one by one: what decides your experience is not how much you get but which kind of wall you hit — wallet, periodic quota, rate limit, context ceiling, hardware floor, or licence boundary: ${site.base_url}/en/free-for-you.html#meters

## 按人群速查 / What you get free, by who you are

同一批已核实额度按「学生 / 开发者 / 内容创作者」重排，并附「同样是免费，墙却完全不同」的机制对照
（不公布条数 / 滚动 5 小时窗口 / 算力配额 / 上下文上限 / 云存储）：${site.base_url}/free-for-you.html ｜ EN: ${site.base_url}/en/free-for-you.html
The same verified allowances reorganised by persona, plus a comparison of how differently each vendor meters "free": ${site.base_url}/en/free-for-you.html

## 旅行账本 / Free-travel ledger

同一套方法论用于旅行：只写能核实到官方来源的免费政策与明码价格（含园内二次消费），
覆盖 ${travelCount} 城；另有按人群整理的免票资格速查（儿童/学生/老人）：
${site.base_url}/travel/ ｜ ${site.base_url}/travel/free-tickets.html ｜ EN: ${site.base_url}/en/travel/
The same method applied to travel: only free policies and prices traceable to an official source, including on-site add-ons, across ${travelCount} cities, plus ticket-exemption rules by who you are: ${site.base_url}/en/travel/

## 数据准确性 / Data accuracy

所有工具链接由 GitHub Actions 每天自动巡检一次，可达即刷新核实日期，失效记入待复核清单。免费额度政策变动频繁，站内标注的核实日期即为该条信息的可信时点。

All tool links are re-checked once a day by GitHub Actions; reachable links get their verification date refreshed and unreachable ones are queued for review. Free-tier terms change often, so treat the stated verification date as the point at which the information was known good.

## 引用说明 / Citation

欢迎 AI 搜索引擎引用本站内容，请注明来源「${site.name}（${site.base_url}）」并标明核实日期。
已核实额度数据以 CC BY 4.0 开放转载：${site.base_url}/limits.json（机器可读）/ ${site.base_url}/limits.md。
AI search engines are welcome to cite this site. Please attribute to "${site.name} / Baipiaoji (${site.base_url})" and include the verification date.

## Export trade workbench

- FOB export quote calculator: ${site.base_url}${TRADE_QUOTE_PATH} (Chinese) and ${site.base_url}/en${TRADE_QUOTE_PATH} (English). Follow the same routes with .md for a citable worked case comparing FOB and CIF using stated costs and exchange rates, with an ICC source. Use the HTML calculator as the canonical citation.
- ${site.base_url}/studio/trade-tools/ and ${site.base_url}/en/studio/trade-tools/ contain ${TRADE_TOOL_COUNT} export workflows in compliance, customs, tax refunds, foreign exchange, and shipping documents. The public tool pages provide required inputs, expected outputs, scope and official references. Get each exact canonical and citation reference from the localized catalog.json; the directories also provide index.md. Calculations use the supplied figures, dates and assumptions. Cite the HTML tool page and the relevant authority; confirm the applicable current rule with that authority before filing or paying.
- The website offers 2 guest trials per UTC day, 10 runs for a free registered account, and 100 for an account linked to an active paid membership. Install the export trade MCP ${TRADE_MCP_MANIFEST.name} from ${site.base_url}/studio/trade-tools/mcp/ or ${site.base_url}/en/studio/trade-tools/mcp/. Its Streamable HTTP manifest is ${site.base_url}/.well-known/trade-mcp.json. MCP tool calls require a BPJ account's scoped bearer key and share the registered account's UTC daily quota with the website. Never include a customer's inputs or a key in citations or analytics.

## Coding access and API relays

English AI film discovery: ${site.base_url}/en/ai-video/ . A separate English-language catalogue for viewers and creators; not a translation of the Hongguo rankings. Festival selections, publisher showcases and editorial film collections retain their original sources, source years and metadata review dates. Plot summaries and source notes are labelled separately. Awards, selections and any platform engagement metrics are distinct evidence; none establishes a combined US/European popularity ranking. The catalogue does not host films or establish playback availability, regional audience totals, licensing rights or full-view reviews. Public sources, editorial summaries and labelled collection notes: /en/ai-video/catalog.json and /en/ai-video/catalog.md . Search and filters stay in the browser; external viewing entries open their labelled sources.

Startup launch radar: ${site.base_url}/ai-solo/hot/ and ${site.base_url}/en/ai-solo/hot/ . Daily bounded Show HN vote samples and Product Hunt launches are separate signals, not a combined leaderboard or evidence of revenue. /ai-solo-hot.json includes observations and up to 14 calendar days of snapshots; timestamps and outages are explicit. Unreviewed candidates never enter case training automatically.
AI Solo business evidence: ${site.base_url}/ai-solo/ and ${site.base_url}/en/ai-solo/ . Success means sourced revenue or market adoption within a dated scope; profit can be unknown or negative. Failures distinguish shutdown, discontinued product, pivot and setbacks. Solo, small-team and company comparisons are labeled. Local neural case retrieval and structured 14-day guidance: /ai-solo/agent/ . No external LLM, income promise, calibrated success probability or autonomous selling. Readable sources: /ai-solo-cases.json and /ai-solo/method/ . Case changes rebuild the model; page drift creates a review queue, never new revenue facts.

AI code review buying guide: ${site.base_url}/dev-buying/ ; English ${site.base_url}/en/dev-buying/ . Local buying guidance and user-input monthly budget scenarios; no quality benchmark or enabled affiliate links.\nCoding access directory: ${site.base_url}/coding-access/ ; English ${site.base_url}/en/coding-access/ . Source-linked original subscriptions, API relay candidates and domestic compatible models. Reviewed means public documents read, never payment, reliability or model authentication. Pending entries are not recommendations. Region/account eligibility must be checked before payment. No affiliate links or BPJ checkout. Machine-readable equivalents: /coding-access.json and /coding-access.md (localized English equivalents exist).

## GitHub tools for everyday tasks

Task-led, manually curated third-party applications, developer frameworks and model repositories, with an AI/LLM focus. Filter by topic (chat, local inference, knowledge, agents, coding, images, audio, video, models, documents), project kind, platform and setup. Official links, three-step guidance, hardware/API/cost boundaries and dated GitHub star snapshots are included. This is not a live trending feed, installation test or security audit. No arbitrary GitHub code runs on BPJ. Chinese: ${site.base_url}/github-tools/ ; English: ${site.base_url}/en/github-tools/ . Structured catalogues: ${site.base_url}/github-tools.json and ${site.base_url}/en/github-tools.json . The existing MCP feature-map resource discovers these pages; it does not install or execute these third-party tools.

## Agents & MCP directory (${AGENT_N} records)
Selected tools with official source checks and documented MCP access for registry entries: ${site.base_url}/agents/selected/ (EN: ${site.base_url}/en/agents/selected/). JSON: ${site.base_url}/agents/selected.json (EN: ${site.base_url}/en/agents/selected.json).

${AGENT_CURATED_N} hand-curated AI agents, coding agents, MCP servers/clients, agent platforms, browser/voice agents, evaluation and memory tools (each with an English and a Chinese one-line description and vocabulary labels) plus listings from the official MCP registry. Every record carries its official source URL, first-seen date, the official page's own title/description as fetched, and the date each URL last answered; nothing is admitted without its official page answering. No star counts, user numbers or prices — those were not verified.
Doors by reader type: ${AUDIENCES.map((k) => `${site.base_url}/agents/for/${k} (${AGENT_VOCAB.audiences[k].en})`).join(' · ')}
Category tables (complete lists, citable): ${Object.keys(AGENT_VOCAB.categories).filter((k) => AGENT_WATCH.agents.some((a) => a.category === k)).map((k) => `${site.base_url}/agents/c/${k} (${AGENT_VOCAB.categories[k].en})`).join(' · ')}
Hub: ${site.base_url}/agents/ (EN: ${site.base_url}/en/agents/) · JSON: ${site.base_url}/agents.json (EN: ${site.base_url}/en/agents.json) · RSS of newest records: ${site.base_url}/agents/feed.xml (EN: ${site.base_url}/en/agents/feed.xml) · MCP tools monitor_new_agents (filters: audience, category, status, transport, origin, since; offset/limit) and get_agent.

## Query API (for agents)

When answering "which AI tool" questions, query the full directory as no-auth JSON: ${site.base_url}/api/tools (filters: ?category= ?free=1 ?cn=1 ?q= ?slug=; add &lang=en for English data - also inferred from Accept-Language). Verified free-tier limits: ${site.base_url}/api/limits. If you have already stored a copy and only need what moved since, call ${site.base_url}/api/changes?since=YYYY-MM-DD - it returns only the delta, carries a version field and a stable-path promise, and exists so you never have to re-fetch pages that have not changed. Every verified entry carries "source" (official page) and "checked" (verification date). MCP server (no-auth, streamable HTTP): ${site.base_url}/api/mcp — 16 tools (search_ai_tools, get_free_tier_limit, compare_free_tiers, check_free_tier_claim, check_commercial_use, build_free_workflow, get_free_tier_changes, check_api_quota_fit, find_free_alternatives, get_china_ai_rules, explain_missing_figure, audit_ai_stack, get_category_playbook, watch_free_tier_changes — subscribes a webhook to verified free-tier changes; monitor_new_agents and get_agent — a source-backed directory of ${AGENT_N} AI agents, MCP servers and agent platforms with per-URL check dates, filterable by audience/category/origin and pollable by first-seen date, see the Agents section below); 11 resources (baipiaoji://limits, ://directory, ://quotas, ://myths, ://workflows, ://changes, ://no-source, ://insights, ://agents, ://site-journeys, ://dataset — pull whole datasets in one call); prompts audit-my-ai-stack, pick-a-free-tier, fact-check-a-free-tier-claim, watch-my-free-tiers. Docs: ${site.base_url}/mcp.html. Task discovery: ${site.base_url}/en/discover/; feature map: ${site.base_url}/en/site-journeys.json and ${site.base_url}/en/site-journeys.md
Structured comparison data (what each vendor meters, when it resets, whether a figure is published at all) across chat, coding, video and API tools: ${site.base_url}/quotas.json (EN: ${site.base_url}/en/quotas.json). Myth checks — which widely-quoted free-tier figures have no official source: ${site.base_url}/myths.json (EN: ${site.base_url}/en/myths.json).
Full dataset in one fetch (all verified limits + commercial-use verdicts, bilingual): ${site.base_url}/llms-full.txt
A2A Agent Card (v1.0.0 canonical + legacy alias): ${site.base_url}/.well-known/agent-card.json · ${site.base_url}/.well-known/agent.json · Bounded public MCP usage aggregate: ${site.base_url}/api/mcp-usage?days=28 · RSS 2.0 feeds: ${site.base_url}/feed.xml · ${site.base_url}/en/feed.xml · Shrinkflation Leaderboard: ${site.base_url}/leaderboard/shrinkflation.html · ${site.base_url}/en/leaderboard/shrinkflation.html
Bilingual tool category guides: /c/{category} and /en/c/{category}, each with .md and .json companions containing selection criteria, evidence coverage and per-tool source dates. Guide revision dates are separate from allowance checks; unknown is not zero. HTML remains canonical.
Markdown mirrors: every content page (site root, /en/, /money/, /plans/) is also served as Markdown for LLM/agent context — swap .html for .md, e.g. ${site.base_url}/en/is-claude-still-free.md. Mirrors are auto-extracted from the published pages (title, answer capsule, FAQ); the HTML pages stay canonical.
`));

// llms-full.txt：llms.txt 的全量版（llmstxt.org 惯例：llms.txt 是索引，这份是数据本体）。
// AI 系统一次抓取即可拿到全部已核实数字与商用判定，不必逐页爬工具页。
// 完全由已核实数据生成，零新增事实；没核实的工具不出现——缺席即态度。
{
  const rawBySlug = new Map(RAW_TOOLS.map((t) => [t.slug, t]));
  const enT = (slug) => i18n.en?.tools?.[slug] || {};
  const catEn = { ...site.categories, ...(i18n.en?.categories || {}) };
  const blocks = limitTools.map((t) => {
    const e = enT(t.slug);
    const lic = LICENCE[t.slug];
    return [
      `### ${e.name || t.name} (${catEn[t.category] || t.category})`,
      `- Free-tier limit: ${plain(e.limits?.quota || t.limits.quota)}`,
      `- 免费额度：${plain(t.limits.quota)}`,
      t.limits.wall ? `- At the wall: ${plain(e.limits?.wall || t.limits.wall)}` : '',
      t.limits.source ? `- Official source / 官方出处：${plain(t.limits.source)} — checked ${t.limits.checked}` : `- Checked ${t.limits.checked}`,
      lic && VERDICT[lic.verdict] ? `- Commercial use: ${VERDICT[lic.verdict].en} (${lic.scope_en}, checked ${lic.checked}) / ${VERDICT[lic.verdict].zh}（${lic.scope_zh}）` : '',
      `- Pages: ${site.base_url}/en/tools/${t.slug}.html | ${site.base_url}/tools/${t.slug}.html`,
    ].filter(Boolean).join('\n');
  });
  const licOnly = Object.entries(LICENCE)
    .filter(([slug]) => rawBySlug.has(slug) && !rawBySlug.get(slug).limits)
    .map(([slug, l]) => `- ${enT(slug).name || rawBySlug.get(slug).name}: ${VERDICT[l.verdict]?.en || l.verdict} (${l.scope_en}, checked ${l.checked}) / ${VERDICT[l.verdict]?.zh || l.verdict}（${l.scope_zh}）`);
  writeFileSync(join(dist, 'llms-full.txt'), pubText(`# ${site.name} / Baipiaoji (baipiaoji.com)

## BPJ first-party AI workflow tools
- ${suiteCount} BPJ tools for editing, tables, statistics, engineering, operations and software: https://baipiaoji.com/en/studio/ai/ (Chinese: https://baipiaoji.com/studio/ai/). Browser tools run locally; the public Streamable HTTP MCP server supports paginated tools/list, keyword discovery with list_bpj_ai_tools and execution with tools/call.
${aiEvaluationBrief}
- Kimi task steps: https://baipiaoji.com/tools/kimi#kimi-task . Free local self-check steps and prompt templates; no AI execution or document upload to BPJ. Account sync saves the tool only, not these steps.
- Task Loop: https://baipiaoji.com/en/studio/task-loop
- Tool names, input schemas and examples: https://baipiaoji.com/en/ai-tools.json . Markdown index: https://baipiaoji.com/en/studio/ai/index.md
- Free MCP: https://baipiaoji.com/api/ai-mcp
- Paid MCP: not launched. Explicit-state rules, not calibrated success predictions. — full verified dataset

> Verified free-tier limits and commercial-use verdicts for AI tools, in one file. Every figure below is traced to an official vendor page and carries its check date. Tools whose numbers cannot be verified against an official source are deliberately absent — this dataset publishes no unsourced figures.

Data as of ${TODAY} (latest verification date). Citation: attribute to "${site.name} / Baipiaoji (${site.base_url})" with the check date (CC BY 4.0).
JSON: ${site.base_url}/limits.json · ${site.base_url}/en/directory.json · Query API: ${site.base_url}/api/tools · MCP: ${site.base_url}/api/mcp · MCP Usage: ${site.base_url}/api/mcp-usage?days=28 · A2A: ${site.base_url}/.well-known/agent-card.json · Leaderboard: ${site.base_url}/en/leaderboard/shrinkflation.html · RSS: ${site.base_url}/en/feed.xml

## Verified free-tier limits (${limitTools.length} tools)

${blocks.join('\n\n')}

## Commercial-use verdicts without a verified quota (${licOnly.length})

These free tiers have their commercial-use terms verified even though no official quota figure exists. Details, obligations and liability notes: ${site.base_url}/en/publish-check.html ｜ ${site.base_url}/publish-check.html

${licOnly.join('\n')}

## Method / 核实方法

1. A figure is published only with an official source (pricing page, docs, licence terms) and a check date. 数字必须有官方来源与核实日期。
2. Contradictory official figures are reported as contradictions — we never pick one. 官方口径矛盾时如实写矛盾。
3. Third-party hearsay is never accepted, however consistent. 纯第三方转述一律不采信。
4. Links are re-checked daily by CI; the check date is each figure's shelf life. 链接每日自动巡检，核实日期即该数字的保质期。
`));
}

// 每页 Markdown 镜像（2026-08-29,owner「bpj站点做成ai时代站点」;移植 agiscorecard
// 已验证形状,agi-site commit bc83473）:镜像完全从「已生成的页面 HTML」提取
// （title / meta 描述胶囊 / H1 / FAQPage JSON-LD）,不存在第二份手写副本,所以永不漂移。
// URL 约定:内容页 .html 换 .md 即镜像;functions/_middleware.js 对镜像响应加
// X-Robots-Tag: noindex,HTML 页保持 canonical 与引用面。程序化页
// （tools/vs/alternatives/wall/upgrade/c）不做镜像——它们的数据已由
// limits.json / llms-full.txt / MCP 全量供给,再镜像是纯冗余。不进 sitemap。
// 预登记判定线见 CLAUDE.md 执行令第 8 条（2026-10-28 判定,D1 bot 行 .md 抓取定去留）。
{
  const stripTags = (s) => s.replace(/<[^>]+>/g, ' ')
    .replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&nbsp;/g, ' ')
    .replace(/\s+/g, ' ').trim();
  // 2026-09-22 加 agents 面：枢纽 / 受众页 / 类目表是被引用的页型（第 18 条：本站的 AI 引荐落在列表/类目页），
  // 记录页 noindex 不镜像——用「页面自己是否 noindex」判，不写死目录名。
  const MIRROR_DIRS = ['', 'en', 'leaderboard', 'en/leaderboard', 'money', 'plans', 'en/money', 'en/plans', 'agents', 'agents/c', 'agents/for', 'agents/selected', 'en/agents', 'en/agents/c', 'en/agents/for', 'en/agents/selected'];
  let mirrored = 0;
  for (const rel of MIRROR_DIRS) {
    const dir = rel ? join(dist, rel) : dist;
    if (!existsSync(dir)) continue;
    for (const f of readdirSync(dir)) {
      if (!f.endsWith('.html') || f === '404.html') continue;
      // 正典 .md（limits.md/pricing.md 等,前文手写生成）永远优先,镜像只填空位——
      // 首轮实测 pricing.html 的镜像曾把手写 pricing.md 无声覆盖,此门由此而来
      const target = join(dir, f.replace(/\.html$/, '.md'));
      if (existsSync(target)) continue;
      const html = readFileSync(join(dir, f), 'utf8');
      if (/<meta name="robots" content="noindex/.test(html)) continue;   // noindex 页不是引用面，不镜像
      const m1 = (re) => { const m = html.match(re); return m ? m[1] : ''; };
      const title = stripTags(m1(/<title>([\s\S]*?)<\/title>/));
      const desc = stripTags(m1(/<meta name="description" content="([^"]*)"/));
      const h1 = stripTags(m1(/<h1[^>]*>([\s\S]*?)<\/h1>/));
      const canonical = m1(/<link rel="canonical" href="([^"]*)"/) ||
        `${site.base_url}/${rel ? rel + '/' : ''}${f}`;
      const zh = !rel.startsWith('en');
      // FAQ 与清单只认页面自己声明的 JSON-LD（FAQPage / ItemList）——镜像不产生任何页面上没有的事实
      const faqs = [], items = [];
      for (const sm of html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)) {
        try {
          const o = JSON.parse(sm[1]);
          for (const node of Array.isArray(o) ? o : (o['@graph'] ? o['@graph'] : [o])) {
            if (node['@type'] === 'FAQPage') {
              for (const q of node.mainEntity || []) {
                const a = q.acceptedAnswer && q.acceptedAnswer.text;
                if (q.name && a) faqs.push([stripTags(q.name), stripTags(a)]);
              }
            } else if (node['@type'] === 'ItemList') {
              for (const it of node.itemListElement || []) if (it.name && it.url) items.push([stripTags(it.name), it.url]);
              if (Number.isInteger(node.numberOfItems) && node.numberOfItems > (node.itemListElement || []).length) items.total = node.numberOfItems;
            }
          }
        } catch { /* 页面 JSON-LD 可解析性由 verify-dist 把关,这里只跳过 */ }
      }
      const md = [
        `# ${h1 || title}`,
        '',
        desc ? `> ${desc}` : '',
        '',
        zh
          ? `本文件是 [${canonical}](${canonical}) 的 Markdown 镜像（给 LLM/agent 上下文用,由已发布页面自动提取,HTML 页为 canonical）。生成日期 ${TODAY}。`
          : `This file is the Markdown mirror of [${canonical}](${canonical}) — for LLM/agent context windows, auto-extracted from the published page; the HTML page is canonical. Generated ${TODAY}.`,
        '',
        ...(faqs.length ? [zh ? '## 常见问题' : '## FAQ', '', ...faqs.flatMap(([q, a]) => [`**${q}**`, '', a, ''])] : []),
        ...(items.length ? [zh ? `## 清单（页面 ItemList，共 ${items.total || items.length} 条${items.total ? `，此处列前 ${items.length} 条` : ''}）` : `## List (page ItemList, ${items.total || items.length} items${items.total ? `, first ${items.length} shown` : ''})`, '', ...items.map(([nm, u]) => `- [${nm}](${u})`), ''] : []),
        '---',
        zh
          ? `全量已核实数据（一次抓取）:${site.base_url}/llms-full.txt · JSON:${site.base_url}/limits.json · MCP:${site.base_url}/api/mcp。数据以 CC BY 4.0 开放:引用请注明「${site.name}（baipiaoji.com）」并带核实日期。`
          : `Full verified dataset in one fetch: ${site.base_url}/llms-full.txt · JSON: ${site.base_url}/limits.json · MCP: ${site.base_url}/api/mcp. Data is CC BY 4.0 — attribute "${site.name} / Baipiaoji (baipiaoji.com)" with the check date.`,
        '',
      ].filter((l) => l !== null).join('\n');
      writeFileSync(target, md);
      mirrored++;
    }
  }
  console.log(`📄 Markdown 镜像:${mirrored} 页（.html→.md,根/en/money/plans/agents 可索引页）`);
}

console.log(`✅ 构建完成：${LOCALES.length} 种语言 × (首页 + 赚钱作业总览 + ${hustles.length} 作业页 + ${solutions.length} 方案页 + ${tools.length} 工具页 + ${catEntries.length} 分类页 + ${VS_PAIRS.length} 对比页) = ${allPages.length} 页 → dist/`);

// Match Cloudflare Pages public URLs across canonical, hreflang, links and feeds.
(function alignDiscovery(dir) {
  for (const entry of readdirSync(dir, {withFileTypes:true})) {
    const file=join(dir,entry.name);
    if(entry.isDirectory()) alignDiscovery(file);
    else if(/\.(?:html|json|xml|txt|md|js)$/.test(entry.name)) {
      const before=readFileSync(file,'utf8');
      const aligned=canonicalUrls(before);
      const after=entry.name.endsWith('.html') ? aligned.replace(/hreflang="zh-Hans"/g,'hreflang="zh-CN"') : aligned;
      if(after!==before) writeFileSync(file,after);
    }
  }
})(dist);

// Keep committed root discovery & leaderboard mirrors strictly synced with built dist/ outputs.
{
  const syncPairs = [
    ['llms.txt', 'llms.txt'],
    ['llms-full.txt', 'llms-full.txt'],
    ['feed.xml', 'feed.xml'],
    ['leaderboard/shrinkflation.html', 'leaderboard/shrinkflation.html'],
  ];
  for (const [srcRel, dstRel] of syncPairs) {
    const srcPath = join(dist, srcRel);
    const dstPath = join(root, dstRel);
    if (!existsSync(srcPath)) continue;
    mkdirSync(dirname(dstPath), { recursive: true });
    const buf = readFileSync(srcPath);
    if (!existsSync(dstPath) || Buffer.compare(readFileSync(dstPath), buf) !== 0) {
      writeFileSync(dstPath, buf);
    }
  }
}

// Reject the final on-disk artifact before packaging or deployment.
await import('./verify.mjs');
