import {buildTestimonials} from './testimonial-pages.mjs';
import {buildToolkit} from './toolkit-pages.mjs';
import {buildQuoteGrowth} from './quote-growth-pages.mjs';
import {buildDeck} from './deck-pages.mjs';
import {renderQuoteStudio,ROUTE as QUOTE_BUILDER_ROUTE} from '../../../tools/quote-page-lab/render.mjs';
import {buildAiTools} from './ai-tool-pages.mjs';
import {buildEfficiency,efficiencyEntry} from './codex-efficiency-pages.mjs';
import {buildReleasePilot,pilotEntry} from './release-pilot-pages.mjs';
import {videoEntry} from './video-business.mjs';
import {COPY} from '../assets/studio/quote-copy.mjs';
import {EDITION} from '../assets/studio/quote-core.mjs';
import {renderWorkspace} from '../assets/studio/quote-view.mjs';
import {buildVideo} from './video-pages.mjs';
import {buildFileStudio} from './file-pages.mjs';
import {buildListingPack} from './listing-pages.mjs';
import {buildTableReview} from './table-review-pages.mjs';
import {buildTradePages,TRADE_PATH,tradeTitle} from './trade-pages.mjs';
import {buildTradeWorkbench,TRADE_WORKBENCH} from './trade-workbench-pages.mjs';
import {buildTradeMcpPages} from './trade-mcp-pages.mjs';
import {aiSuiteFeaturedCss, aiSuiteFeaturedTool, aiSuiteTaskLinks, renderAiFeatured} from './ai-suite-featured.mjs';

// This registry is deliberately separate from data/tools.json (third-party listings).
export const STUDIO_TOOLS=[
  {featured:true,path:TRADE_WORKBENCH,zh:'100 个外贸工具',en:'100 export trade tools',
    zhDesc:'核对合规、关务、退税、外汇和单证物流。访客每天可试用 2 次，免费注册后每天 10 次。',enDesc:'Check compliance, customs, tax refunds, FX and shipping documents. Try 2 runs a day as a guest or 10 with a free account.',
    zhOutput:'合规检查 · 成本估算 · 收款核对',enOutput:'Evidence checks · cost estimates · payment reconciliation',
    search:'外贸 合规 报关 海关 关务 出口 退税 汇率 外汇 单证 物流 trade customs compliance VAT refund exchange settlement freight'},
  {path:TRADE_WORKBENCH+'mcp/',zh:'外贸工具 MCP 接入',en:'Export trade tools MCP',
    zhDesc:'用 BPJ 账户生成专用密钥，让支持 MCP 的客户端调用 100 个外贸工具。',
    enDesc:'Create a scoped BPJ key to run 100 export tools from a compatible MCP client.',
    search:'外贸 MCP 接入 鉴权 密钥 免费额度 export trade customs MCP authorization setup scoped bearer'},
  {featured:true,path:TRADE_PATH,zh:tradeTitle.zh,en:tradeTitle.en,
    zhDesc:'查公开进口商和采购公告，把买家线索排优先级，再算出口最低报价。',
    enDesc:'Find public importer and tender records, prioritize leads, and calculate the export price floor.',
    zhOutput:'加拿大进口商 · 欧盟采购 · 出口报价',enOutput:'Canadian importers · EU tenders · export quotes',
    search:'外贸 客源 进口商 找客户 出口 采购 客户线索 跨境报价 export buyer importer leads sourcing TED FOB CIF'},
  {featured:true,path:'/studio/table-review',zh:'AI 表格改写验收',en:'AI table rewrite review',zhDesc:'指定可改写列，核对 AI 返回的 CSV；恢复锁定字段，保留允许的改写。',enDesc:'Choose editable columns, check an AI-rewritten CSV and restore locked values while keeping allowed edits.',zhOutput:'差异报告 · 锁定值修复 · CSV 导出',enOutput:'Change report · locked-value repair · CSV export',search:'ai csv table rewrite translation compare repair 表格 改写 翻译 核对 数字 修复'},
  {featured:true,path:'/studio/listing-pack',zh:'跨境商品上新包',en:'Cross-border listing pack',zhDesc:'检查商品事实，交接 AI 英文草稿，逐项核对后导出上新资料包。',enDesc:'Check product facts, hand off English AI drafts and export a reviewed listing worksheet.',zhOutput:'商品事实 · 英文草稿 · 核对清单 · ZIP',enOutput:'Source facts · English drafts · review checklist · ZIP',search:'listing sku product ecommerce cross border catalog csv 商品 跨境 上新 英文 校验'},
  {featured:true,path:'/studio/testimonial-kit',zh:'客户评价素材台',en:'Customer quote studio',zhDesc:'把已授权的真实评价制作成网站展示页和图片，会员可导出去品牌交付包。',enDesc:'Turn permissioned customer quotes into a website wall and image; members can export an unbranded package.',zhOutput:'HTML 展示页 · SVG 图片 · 项目备份',enOutput:'HTML wall · SVG image · project backup',search:'testimonial customer review social proof wall quote 评价 客户 证言 营销 素材'},
  {featured:true,path:'/studio/toolkit',zh:'通用工具导航',en:'Everyday toolkit',zhDesc:'按任务找到 AI、图片、PDF、数据与协作工具，标明本站与 TDS 原站入口。',enDesc:'Find AI, image, PDF, data and collaboration tools, with clear BPJ and TDS destinations.',zhOutput:'任务分类 · 免费基础工具 · 原站入口',enOutput:'Task categories · free core tools · clear origins',search:'toolkit ai image pdf json timezone file utilities 工具 汇总 导航 图片 文件 时区'},
  {featured:true,path:'/studio/proposal-deck',zh:'客户提案演示工作台',en:'Client proposal deck studio',zhDesc:'把客户需求与 AI 草稿整理成可编辑 PowerPoint，保留来源、讲稿和改稿版本。',enDesc:'Turn client requirements and AI drafts into editable PowerPoint with sources, speaker notes and revision history.',zhOutput:'原生 PPTX · 讲稿 · 项目备份',enOutput:'Editable PPTX · speaker notes · project backup',search:'presentation powerpoint pptx deck proposal agent 客户 提案 演示 幻灯片 讲稿'},
  {featured:true,path:QUOTE_BUILDER_ROUTE,zh:'互动报价工坊',en:'Interactive quote builder',zhDesc:'用自己的服务和单价制作客户报价页，客户调整数量后复制需求摘要。无需注册，免费分享。',enDesc:'Turn your services and rates into a client quote page. Clients adjust quantities and copy their scope. Free, without an account.',zhOutput:'客户链接 · 离线报价页 · 需求摘要',enOutput:'Client link · offline quote page · scope summary',search:'quote builder estimate freelance service pricing client scope 报价 生成器 服务 自由职业 客户 需求摘要'},
  {path:'/studio/codex-efficiency',zh:'Codex 效率 Skill',en:'Codex Efficiency Skill',zhDesc:'免费本地用量复盘；Pro 提供项目规则与反复评估，19 USDT / 30 天。',enDesc:'Free local usage review; Pro project rules and repeated evaluation, 19 USDT / 30 days.',search:'codex skill efficiency token usage quota pricing retry repeated failures local cli 用量 额度 技能 付费 重试 失败 复盘'},
  {featured:true,path:'/studio/ai/',zh:'BPJ 自研 AI 工具',en:'BPJ AI tools',zhDesc:'在浏览器运行文本、数据、计划和发布工具，或通过免费 MCP 调用。',enDesc:'Run text, data, planning and publishing tools locally or through free MCP.',search:'ai agent mcp task loop forecast 任务 回溯 预测'},
  {path:'/studio/task-loop',zh:'任务回溯与预测',en:'Task Loop',zhDesc:'记录事前预期与事后证据，发现阻塞并导出任务时间线。',enDesc:'Record expectations and evidence, surface blockers and export a task timeline.',search:'ai agent task loop forecast 任务 回溯 预测 纠偏'},
  {featured:true,path:'/work-plan',zh:'按岗位算 AI 方案',en:'AI work planner',zhDesc:'按工作量计算免费额度能否覆盖任务，输出可执行步骤与工具组合。',enDesc:'Check free-tier capacity against your workload, with tools and steps for each task.',zhOutput:'工具方案 · 容量核对 · 可恢复快照',enOutput:'Work plan · capacity check · restorable snapshot'},
  {featured:true,path:'/studio/quote-compare',zh:'供应商报价比较台',en:'Supplier quote comparison',zhDesc:'核对箱规、起订量、税运费和交期，得到一份带来源与问题清单的比较表。',enDesc:'Check pack sizes, minimum orders, tax, freight and lead times. Export a comparison with sources and open issues.',zhOutput:'到货成本 · 异常提示 · 比较表',enOutput:'Delivered cost · exception review · comparison sheet'},
  {featured:true,path:'/studio/video-variants',zh:'商品视频变体工作台',en:'Product video variants',zhDesc:'复用商品图和短视频，编辑三个开场、三种画幅，直接导出视频和字幕。',enDesc:'Reuse product images and clips across three openings and three frame sizes. Export videos and subtitles.',zhOutput:'真实成片 · 字幕 · AI 分镜交接包',enOutput:'Video files · subtitles · AI shot brief'},
  {featured:true,path:'/studio/pdf-tools',zh:'PDF 整理工作台',en:'PDF workbench',zhDesc:'合并 PDF、选页重排、旋转页面和图片转 PDF，文件在浏览器内处理。',enDesc:'Merge PDFs, select and reorder pages, rotate pages and convert images to PDF in your browser.',zhOutput:'页面整理 · 图片转 PDF · 免费导出',enOutput:'Page assembly · images to PDF · free export',search:'pdf merge split rotate jpg png webp pages image 合并 拆分 选页 旋转 图片'},
  {featured:true,path:'/studio/product-images',zh:'商品图批处理工作台',en:'Product image batch tools',zhDesc:'批量统一图片尺寸、裁切、压缩与格式；可移除边缘相连的纯色背景。',enDesc:'Batch resize, crop, compress and convert images; optionally remove a plain background connected to the image edges.',zhOutput:'尺寸预览 · 图片 / ZIP 导出 · 参数分享',enOutput:'Size preview · image / ZIP export · shared settings',search:'image product resize crop compress jpg png webp background transparent zip 商品 图片 尺寸 裁切 压缩 转格式 透明 背景'},
  {path:'/llm-api-calculator',zh:'免费 API 额度计算器',en:'Free API capacity calculator',zhDesc:'输入调用量和 Token 用量，对照站内已核实的免费档。',enDesc:'Compare your call volume and token usage with the verified free-tier data.'},
  {path:'/subscription-audit',zh:'AI 订阅体检',en:'AI subscription audit',zhDesc:'按实际使用检查哪些订阅有必要保留。',enDesc:'Review which subscriptions fit the way you actually use AI.'},
  {path:'/publish-check',zh:'商用授权核查',en:'Commercial-use check',zhDesc:'依据已核实的条款，检查产出的使用条件。',enDesc:'Check output-use conditions against the verified licence records.'},
  {path:'/tokenizer',zh:'本地 Token 计数器',en:'Local token counter',zhDesc:'在浏览器内分词计数，文本不上传。',enDesc:'Count tokens in your browser without uploading the text.'},
  {path:'/stack-builder',zh:'免费工具栈组装器',en:'Free tool stack builder',zhDesc:'按任务组合工具，并按商用等约束筛选。',enDesc:'Assemble tools for your tasks and filter by constraints such as commercial use.'},
];
export function studioHome(BASE,zh){return `<section class="studio-home" id="studio"><h2><a href="${BASE}/studio/">${zh?'BPJ 自研工具':'Built by BPJ'}</a></h2><p>${zh?'由白嫖计自主设计和开发。输入你的工作要求，得到可以核对、计算和导出的结果。':'Designed and built by BPJ. Bring your work requirements and leave with a result you can inspect, calculate and export.'}</p><div class="studio-home-links">${STUDIO_TOOLS.filter(t=>t.featured).map(t=>`<a href="${BASE}${t.path}">${zh?t.zh:t.en}</a>`).join('')}<a href="${BASE}/studio/">${zh?'浏览自研工具':'Explore BPJ tools'}</a></div></section>`;}
export function studioSearch(BASE,zh){return [{u:BASE+'/studio/release-check',n:zh?'收费应用验收试点':'Paid app review pilot',k:zh?'试点申请':'Pilot application',q:'Stripe subscription payment access release check 订阅 支付 权限 验收'}, {u:BASE+'/video/',n:zh?'BPJ 视频工作室':'BPJ Video Studio',k:zh?'自研视频业务':'BPJ video studio',q:zh?'视频 案例 对比 上新 改稿 画幅 商品 广告 接单 创作者 云项目 会员 字幕 分镜':'video examples comparison launch revision formats product ads creator client cloud projects membership subtitles'}, {u:BASE+'/studio/',n:zh?'BPJ 自研工具':'Built by BPJ',k:zh?'自研工具':'BPJ tool',q:zh?'自研 原创 bpj 工作 自动化 计算 工具':'bpj first party built original work tools'},...STUDIO_TOOLS.filter(t=>t.path.startsWith('/studio/')).map(t=>({u:BASE+t.path,n:zh?t.zh:t.en,k:zh?'自研工具':'BPJ tool',q:t.search|| (t.path.includes('video')?(zh?'视频 商品 广告 素材 变体 字幕 分镜 导出 配音':'video product ads variant subtitles storyboard export audio'):(zh?'供应商 报价 比价 采购 税 运费 箱规 起订量 报价单 对比':'supplier quote comparison procurement tax freight moq pack size'))}))];}
export function buildStudio({layout,railOf,esc,crumbLd,faqLd,BASE,NAME,LOCALE,site,write,pushPage}){
  buildTestimonials({layout,railOf,BASE,NAME,LOCALE,site,write,pushPage,faqLd});
  buildToolkit({layout,railOf,esc,crumbLd,BASE,NAME,LOCALE,site,write,pushPage});
  const zh=LOCALE.code==='zh',lang=zh?'zh':'en',L=COPY[lang];
  const hub=BASE+'/studio/',asset=site.base_url+'/studio-assets';
  const tools=STUDIO_TOOLS.filter(t=>!aiSuiteFeaturedTool(t.path)).map(t=>({...t,title:zh?t.zh:t.en,desc:zh?t.zhDesc:t.enDesc}));
  const toolLinks=[...aiSuiteTaskLinks(BASE,lang),...tools.map(t=>({label:t.title,href:BASE+t.path}))];
  const title=zh?'为你的实际工作做的工具':'Tools built for your actual work';
  const description=zh?'BPJ 自研工具：从岗位 AI 方案、报价比较到商品视频、PDF 和商品图处理，输入实际工作要求，核对、计算并导出结果。':'First-party BPJ tools: plan AI work, compare quotes, create product videos, assemble PDFs and batch product images using your own requirements, with inspectable calculations and exports.';
  const ownership=zh?'BPJ 自主设计与开发':'Designed and built by BPJ';
  const body=`${railOf()}<link rel="stylesheet" href="${asset}/studio.css?v=${EDITION}"><main class="stage studio-main" id="main-content"><nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><span>${L.back}</span></nav>
    <header class="studio-hero"><span class="studio-sign">${ownership}</span><h1>${title}</h1><p>${description}</p><p>${zh?'这里的工具由 BPJ 开发与维护，可以直接完成具体任务。第三方产品的收录与评测请看':'These tools are developed and maintained by BPJ to complete specific tasks. For listings and reviews of third-party products, visit the'} <a href="${BASE}/#chat">${zh?'外部工具目录':'external tool directory'}</a>${zh?'，AI 厂商也可直接':' — or '} <a href="${BASE}/submit">${zh?'提交你的 AI 工具':'submit your AI tool'}</a>${zh?'。':'.'}</p></header>
    ${aiSuiteFeaturedCss}${renderAiFeatured({BASE,lang,esc})}
    ${efficiencyEntry(BASE,zh)}${pilotEntry(BASE,zh,'studio')}${videoEntry(BASE,zh,'studio')}<div class="studio-rows">${tools.filter(t=>t.featured).map(t=>`<article class="studio-product"><span class="studio-meta">${zh?'BPJ 自研 · 浏览器工具':'BPJ original · browser tool'}</span><h2><a href="${BASE}${t.path}">${esc(t.title)}</a></h2><p>${esc(t.desc)}</p><p class="quote-note">${esc(zh?t.zhOutput:t.enOutput)}</p><a class="studio-button primary" href="${BASE}${t.path}">${zh?'打开工具':'Open tool'}</a></article>`).join('')}</div>
    <section class="studio-tools"><h2>${zh?'更多自研工具':'More tools built by BPJ'}</h2><ul>${tools.filter(t=>!t.featured).map(t=>`<li><a href="${BASE}${t.path}">${esc(t.title)}</a><p>${esc(t.desc)}</p></li>`).join('')}</ul></section>
    <section class="studio-info"><h2>${zh?'先完成工作，再决定是否需要进阶服务':'Finish a task, then decide what else you need'}</h2><p>${zh?'岗位方案计算、报价比较、商品视频、PDF 和商品图处理与导出均可免费使用。岗位规划器和视频项目可通过现有 BPJ 会员保存到云端并保留版本；报价比较台目前提供免费本机保存。各工具会在操作前说明是否需要注册或会员。':'Work-plan calculations, quote comparison, product videos, PDF assembly, image processing and exports are free. The planner and video projects support cloud saving and version history through existing BPJ membership; the quote tool currently offers free local drafts. Individual tools explain registration or membership requirements before use.'}</p><p>${zh?'自研表示工具的开发归属，不表示背书任何第三方产品，也不保证工作收入。':'First-party identifies who develops the tool. It does not endorse a third-party vendor or guarantee earnings.'}</p></section></main>`;
  write('studio/index.html',layout({title:`${zh?'BPJ 自研工具':'Built by BPJ'} - ${NAME}`,description,path:'/studio/',body,wide:true,schema:[crumbLd([{name:NAME,url:BASE+'/'},{name:L.back,url:hub}]),{'@context':'https://schema.org','@type':'CollectionPage',name:title,url:hub,description,mainEntity:{'@type':'ItemList',itemListElement:toolLinks.map((t,i)=>({'@type':'ListItem',position:i+1,name:t.label,url:t.href}))}}]}));
  pushPage(hub,'0.9');
  const FAQ=[{q:L.scopeTitle,a:L.scope},{q:L.methodTitle,a:L.method},{q:L.freeTitle,a:L.free}];
  const qpath='/studio/quote-compare',url=BASE+qpath;
  const quoteBody=`${railOf()}<link rel="stylesheet" href="${asset}/studio.css?v=${EDITION}"><main class="stage studio-main" id="main-content"><nav class="crumb"><a href="${BASE}/">${esc(NAME)}</a><i>/</i><a href="${hub}">${L.back}</a><i>/</i><span>${L.title}</span></nav><header class="studio-hero"><span class="studio-sign">${ownership}</span><h1>${L.title}</h1><p>${L.intro}</p></header><noscript><p class="quote-notice">${zh?'请启用 JavaScript 进行本地计算。下方仍可阅读规则与适用范围。':'Enable JavaScript for local calculations. The rules and scope remain readable below.'}</p></noscript>${renderWorkspace(lang)}<section class="studio-info">${FAQ.map(f=>`<h2>${f.q}</h2><p>${f.a}</p>`).join('')}</section></main><script type="module" src="${asset}/quote-app.mjs?v=${EDITION}"></script>`;
  write('studio/quote-compare.html',layout({title:`${L.title} - BPJ ${zh?'自研工具':'original tools'}`,description:L.intro,path:qpath,body:quoteBody,wide:true,schema:[crumbLd([{name:NAME,url:BASE+'/'},{name:L.back,url:hub},{name:L.title,url}]),{'@context':'https://schema.org','@type':'WebApplication',name:L.title,url,description:L.intro,applicationCategory:'BusinessApplication',operatingSystem:'Web browser',inLanguage:lang,softwareVersion:EDITION,creator:{'@type':'Organization',name:'BPJ',url:site.base_url},isAccessibleForFree:true,offers:{'@type':'Offer',price:'0',priceCurrency:'USD'}},faqLd(FAQ)]}));
  pushPage(url+'.html','0.9');
  write('studio/quote-builder.html',renderQuoteStudio(lang,{origin:site.base_url}));
  pushPage(BASE+QUOTE_BUILDER_ROUTE+'.html','0.9');
  buildQuoteGrowth({layout,railOf,BASE,LOCALE,site,write,pushPage,faqLd});
  buildDeck({layout,railOf,BASE,LOCALE,site,write,pushPage,faqLd});
  buildAiTools({layout,esc,BASE,LOCALE,write,pushPage});
  buildEfficiency({layout,railOf,BASE,LOCALE,site,write,pushPage});
  buildReleasePilot({layout,railOf,esc,crumbLd,faqLd,BASE,NAME,LOCALE,site,write,pushPage});
  buildVideo({layout,railOf,esc,crumbLd,faqLd,BASE,NAME,LOCALE,site,write,pushPage});
  buildFileStudio({layout,railOf,esc,crumbLd,faqLd,BASE,NAME,LOCALE,site,write,pushPage});
  buildListingPack({layout,railOf,esc,crumbLd,faqLd,BASE,NAME,LOCALE,site,write,pushPage});
  buildTableReview({layout,railOf,esc,crumbLd,faqLd,BASE,NAME,LOCALE,site,write,pushPage});
  buildTradePages({layout,esc,BASE,LOCALE,write,pushPage});
  buildTradeWorkbench({layout,esc,crumbLd,BASE,NAME,LOCALE,write,pushPage});
  buildTradeMcpPages({layout,esc,crumbLd,BASE,NAME,LOCALE,write,pushPage});
}
