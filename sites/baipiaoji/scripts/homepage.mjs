const categoryOrder = ['chat', 'coding', 'image', 'video', 'office', 'writing'];
const categoryMarks = {chat: 'Aa', coding: '</>', image: '▧', video: '▶', office: '▤', writing: '✎'};

export function homepageModel(lang, base, categories, guidance, countOf, agentCount) {
  const zh = lang === 'zh';
  const t = (cn, en) => zh ? cn : en;
  const links = rows => rows.map(([path, name, description, mark, block, id]) => ({
    href: path.startsWith('#') ? base + '/' + path : base + path, name, description, mark, block, id,
  }));
  const categoryLinks = categories.map(([id, name]) => ({
    id, name, href: base + '/c/' + id, description: guidance(id, lang).question,
    count: countOf(id), mark: categoryMarks[id],
  }));
  return {
    zh,
    canonical: base + '/',
    title: t('AI 工具导航、免费额度对比与实用工具箱 | 白嫖计',
      'AI Tool Directory & Free Tier Comparisons | BPJ'),
    heading: t('找对 AI 工具，查清免费额度', 'Find AI tools. Check the free limits.'),
    description: t('白嫖计（BPJ）是中英双语 AI 工具目录。按用途查找工具，对比免费额度、用量限制与商用条件，并使用 PDF、图片和视频工作台。',
      'Find AI tools by task, compare free-tier limits and commercial-use terms, and use BPJ tools for PDFs, images, and video.'),
    intro: t('按用途找工具，比较免费额度、使用限制和商用条件。核实过的记录附有官方来源和核实日期。',
      'Find tools by task and compare free allowances, usage limits, and commercial-use terms. Verified records include an official source and check date.'),
    examples: links([
      ['/coding-access/', t('AI 编程订阅防坑', 'Coding subscriptions & relays')],
      ['/llm-api-calculator', t('API 防爆表计算器', 'API free-tier calculator')],
      ['#siteready-launchpad', t('独立站合规预检', 'Audit your website')],
    ]),
    evidenceTitle: t('先核对，再选工具', 'Check before you choose'),
    evidenceIntro: t('看看免费档能用多少、用完会怎样、产出能不能商用。',
      'See what is included, what happens when it runs out, and how you can use the output.'),
    evidence: links([
      ['/chat-limits-board', t('聊天助手额度', 'Chat assistant limits'), t('对比消息次数、重置周期与限制', 'Compare messages, resets, and limits')],
      ['/coding-quota-board', t('编程工具额度', 'Coding assistant limits'), t('对比请求次数、点数与计费方式', 'Compare request caps, credits, and billing')],
      ['/publish-check', t('AI 产出商用条件', 'Commercial use of AI outputs'), t('查阅已核实的授权条件与出处', 'Check recorded license conditions and sources')],
    ]),
    categoriesTitle: t('按用途浏览', 'Browse by task'),
    categories: categoryOrder.map(id => categoryLinks.find(category => category.id === id)).filter(Boolean),
    moreCategories: categoryLinks.filter(category => !categoryOrder.includes(category.id))
      .map(({id, name, href}) => ({id, name, href})),
    toolsTitle: t('用 BPJ 工具与额度工具直接做事', 'Developer quota & practical BPJ tools'),
    toolbox: {href: base + '/studio/', name: t('全部自研工具', 'All BPJ tools')},
    videoStudio: {href: base + '/video/', name: t('视频工作室', 'Video studio')},
    codingQuota: {href: base + '/coding-quota-board', name: t('编程额度实测对比', 'Coding quota comparisons')},
    tools: links([
      ['/coding-access/', t('AI 编程订阅与免费额度对比', 'AI coding subscriptions & free tiers'), t('实测对比 Codex、Claude Code 官方订阅、中转与免费上限', 'Compare verified Codex & Claude Code subscriptions, relays, and free caps'), '</>'],
      ['/llm-api-calculator', t('API 免费层与防爆表路由选型', 'API free tiers & budget-guard routing'), t('对比主流模型 API 免费层、单价与月度防超支预算', 'Compare LLM API free tiers, token rates, and monthly spend-cap routing'), 'API'],
      ['/subscription-audit', t('AI 编程与订阅账单核查', 'AI coding & subscription audit'), t('排查重复付费席位与闲置额度，算清升级回本线', 'Audit overlapping seats and unused quotas before paying for another tier'), '¥/$'],
      ['/studio/pdf-tools', t('PDF 工具', 'PDF tools'), t('合并、拆分和重排页面', 'Merge, split, and reorder pages'), 'PDF'],
      ['/studio/product-images', t('商品图片', 'Product images'), t('批量调整尺寸与导出', 'Resize and export images in batches'), 'IMG'],
      ['/studio/video-variants', t('视频变体', 'Video variants'), t('用现有素材生成多版本视频', 'Create video variants from your assets'), '▶'],
    ]),
    launchpad: {
      title: t('独立站出海体检与前沿 AI 实证研究', 'Website Readiness Audit & Empirical AI Research'),
      intro: t('面向独立开发者与出海团队：秒扫站点无障碍与 AI 引用结构，或查阅姊妹站可复核的 AGI 预测与资本数据。',
        'For builders and indie teams: run an instant DOM & AI-citation check on your site, or inspect dated AGI prediction and capital evidence.'),
      siteready: {
        eyebrow: t('SiteReady AI · 独立站工程秒检', 'SiteReady AI · Instant Website Pre-Scan'),
        name: t('秒查 DOM 无障碍缺陷与 llms.txt 就绪度', 'Check DOM accessibility & llms.txt readiness'),
        description: t('输入公开网址，在新标签页生成标题层级、缺失 aria-label、对比度信号与脱敏 llms.txt v2.1 预览。',
          'Enter a public URL to inspect heading structure, missing aria-labels, contrast signals, and a sanitized llms.txt v2.1 preview in a new tab.'),
        scope: t('范围说明：覆盖约 35% 可机器自动检测的 WCAG 2.2 AA DOM 项与 llms.txt v2.1 预览；属开发者自检工具，不构成法律意见或合规保证。输入的网址不会写入本站统计。',
          'Scope: covers ~35% machine-detectable WCAG 2.2 AA DOM checks plus a sanitized llms.txt v2.1 preview; developer tool, not legal advice. Typed URLs are never logged by BPJ analytics.'),
        inputLabel: t('待检测的公开网址', 'Public website URL to scan'),
        cta: t('免费秒扫 DOM 与 llms.txt', 'Run free DOM & llms.txt scan'),
        directHref: 'https://siteready.agiscorecard.com/?utm_source=baipiaoji&utm_medium=homepage_launchpad&utm_campaign=maker_funnel',
        directLabel: t('直接打开扫描台 ↗', 'Open full scanner ↗'),
      },
      agi: {
        eyebrow: t('姊妹研究站 · AGI 记分牌', 'Sister Empirical Hub · AGI Scorecard'),
        name: t('AGI-2027 预测台账、模型进度与算力资本研究', 'AGI-2027 Prediction Ledger, Model Progress & Capital Research'),
        description: t('逐条追踪《态势感知》预测判定与翻转条件，核对前沿模型实证进展、SEC 13F 机构持仓与 AI 电力算力基建。',
          'Track dated Situational Awareness prediction verdicts and flip conditions, model progress evidence, and SEC 13F & AI infrastructure research.'),
        href: zh
          ? 'https://agiscorecard.com/cn?utm_source=baipiaoji&utm_medium=homepage_launchpad&utm_campaign=maker_funnel'
          : 'https://agiscorecard.com/?utm_source=baipiaoji&utm_medium=homepage_launchpad&utm_campaign=maker_funnel',
        cta: t('进入 AGI 记分牌中文站 ↗', 'Explore AGI Scorecard ↗'),
        trackerHref: zh
          ? 'https://agiscorecard.com/zh/progress-index?utm_source=baipiaoji&utm_medium=homepage_launchpad&utm_campaign=maker_funnel'
          : 'https://agiscorecard.com/progress-index?utm_source=baipiaoji&utm_medium=homepage_launchpad&utm_campaign=maker_funnel',
        trackerLabel: t('查看命题追踪指数 ↗', 'Inspect Thesis Tracker ↗'),
      },
    },
    discoverTitle: t('更多目录与工作台', 'Specialized directories and workspaces'),
    discover: [
      ...links([
        ['/github-tools/', t('GitHub 项目', 'GitHub projects'), t('按任务找开源项目和上手指南。', 'Find open-source projects and setup guides by task.'), '', 'github-tools', 'github-tools'],
        ['/agents/', t('Agent 与 MCP', 'Agents and MCP'), t(`查 ${agentCount} 条智能体与 MCP 服务记录。`, `Explore ${agentCount} agent and MCP records.`), '', 'agents', 'agents'],
        ['/studio/ai/', t('AI 工作工具', 'AI workflow tools'), t('处理数据、文档和业务任务。', 'Work with data, documents, and business workflows.'), '', 'ai-tools', 'ai-tools'],
        ['/dev-buying/', t('AI 代码审查与防爆表预算', 'AI code review & budget routing'), t('已有编程助手还要再买吗？核对免费层与月预算上限。', 'Already have a coding assistant? Check free tiers and cap monthly spend.'), '', 'ai-tools', 'dev-buying'],
        ['/ai-solo/', t('AI Solo 商业案例', 'AI Solo business cases'), t('查看创业案例与可复用的工作流。', 'Explore business cases and reusable workflows.'), '', 'ai-solo', 'ai-solo'],
      ]),
      {
        href: 'https://siteready.agiscorecard.com/?utm_source=baipiaoji&utm_medium=homepage_discover&utm_campaign=maker_funnel',
        name: t('SiteReady AI 独立站合规与 AI 搜索预检', 'SiteReady AI: Accessibility & AI Search Audit'),
        description: t('免费秒检独立站 DOM 无障碍项（约 35% 机器可测 WCAG 2.2 AA）与 llms.txt 可发现性。', 'Free instant DOM accessibility (~35% automated WCAG 2.2 AA) & llms.txt discoverability scan.'),
        block: 'siteready',
        id: 'siteready-ai',
        sitereadyCta: 'bpj_discover',
      },
      zh
        ? {href: '/manju/', name: '帧选漫剧', description: '按题材找漫剧与短剧，查看作品出处。'}
        : {href: base + '/ai-video/', name: 'AI films and shorts', description: 'Discover films and short videos with links to their sources.', block: 'video'},
    ],
    methodTitle: t('免费额度是怎样核实的？', 'How does BPJ verify free-tier limits?'),
    method: t('额度记录来自厂商的定价页、文档或条款，每条附核实日期。上限未公开时会标明。有些目录条目仍待核实；链接巡检只确认链接可访问。',
      'Allowance records cite vendor pricing pages, documentation, or terms and carry a check date. Unpublished caps are marked. Some listings are awaiting review; a link check confirms only that the page is reachable.'),
    sources: [
      ...links([
        ['/method', t('核实方法', 'Verification method')],
        ['/changes', t('额度变更', 'Allowance changes')],
      ]),
      {href: '/limits.json', name: t('额度数据 JSON', 'Free-tier data JSON')},
      {href: base + '/agents/', name: t('Agent 与 MCP 监测', 'Agent & MCP watch'), block: 'agent-watch'},
    ],
  };
}

export function renderHomepage({model, featured = [], esc, search, limitCheck, account}) {
  const {zh, canonical, launchpad} = model;
  const t = (cn, en) => zh ? cn : en;
  const arrow = '<span class="home-arrow" aria-hidden="true">›</span>';
  const url = href => esc(new URL(href, canonical).href);
  const category = ({id, href, name, description, count, mark}) => `
    <a class="home-category" id="${esc(id)}" href="${url(href)}">
      <span class="home-icon" aria-hidden="true">${esc(mark)}</span>
      <span class="home-category-copy"><strong>${esc(name)}</strong><span>${esc(description)}</span></span>
      <span class="home-count">${count} ${t('项', count === 1 ? 'tool' : 'tools')}</span>
    </a>`;
  return `<main class="stage bpj-home bpj-home-refresh">
  <section class="bpj-home-hero" data-home-block="hero" aria-labelledby="home-title">
    <div class="bpj-home-copy">
      <h1 id="home-title">${esc(model.heading)}</h1>
      <p class="home-lead">${esc(model.intro)}</p>
      ${search}
      <div class="bpj-quick">
        <a class="bpj-primary-cta" href="${canonical}#directory">${t('浏览工具分类', 'Browse categories')}</a>
        <a class="home-direct" href="${canonical}studio/">${t('直接用工具', 'Use a tool')}</a>
        ${model.examples.map(({href, name}) => `<a href="${url(href)}">${esc(name)}</a>`).join('')}
      </div>
    </div>
    <aside class="home-evidence" aria-labelledby="home-evidence-title">
      <div class="home-evidence-heading">
        <h2 id="home-evidence-title">${esc(model.evidenceTitle)}</h2>
        <p>${esc(model.evidenceIntro)}</p>
      </div>
      <div class="home-evidence-links">${model.evidence.map(({href, name, description}) => `
        <a href="${url(href)}"><div><strong>${esc(name)}</strong><span>${esc(description)}</span></div>${arrow}</a>`).join('')}
      </div>
      <a class="home-evidence-foot" href="${canonical}method">${t('查看核实方法', 'See how BPJ verifies limits')}</a>
    </aside>
  </section>
  <section class="home-section" id="studio" data-home-block="featured-tools" aria-labelledby="home-studio-title">
    <div class="home-section-heading">
      <div><h2 id="home-studio-title">${esc(model.toolsTitle)}</h2>
      <p>${t('编程额度与 API 预算对标官方来源，PDF 和图片工具在浏览器本机处理。', 'Coding allowances and API budgets cite official sources; PDF and image tools run locally in your browser.')}</p></div>
      <nav class="home-section-actions" aria-label="${t('浏览自研工作台', 'Browse BPJ workspaces')}">
        <a href="${url(model.codingQuota.href)}">${esc(model.codingQuota.name)}</a>
        <a data-video-nav href="${url(model.videoStudio.href)}">${esc(model.videoStudio.name)}</a>
        <a class="bpj-home-toolbox" href="${url(model.toolbox.href)}">${esc(model.toolbox.name)}</a>
      </nav>
    </div>
    <div class="home-tool-grid">${model.tools.map(({href, name, description, mark}) => `
      <a class="home-tool bpj-feature-tile" href="${url(href)}" data-bpj-next>
        <span class="home-icon" aria-hidden="true">${esc(mark)}</span>
        <div><strong>${esc(name)}</strong><p>${esc(description)}</p></div>${arrow}
      </a>`).join('')}
    </div>
  </section>
  <section class="home-section home-launchpad" id="siteready-launchpad" data-home-block="siteready" aria-labelledby="home-launchpad-title">
    <div class="home-section-heading">
      <div>
        <h2 id="home-launchpad-title">${esc(launchpad.title)}</h2>
        <p>${esc(launchpad.intro)}</p>
      </div>
    </div>
    <div class="launchpad-grid">
      <article class="launchpad-card launchpad-card-primary">
        <p class="launchpad-eyebrow">${esc(launchpad.siteready.eyebrow)}</p>
        <h3>${esc(launchpad.siteready.name)}</h3>
        <p>${esc(launchpad.siteready.description)}</p>
        <form class="launchpad-form" action="https://siteready.agiscorecard.com/" method="get" target="_blank" rel="noopener" data-siteready-cta="bpj_launchpad">
          <label class="launchpad-label" for="bpj-siteready-url">${esc(launchpad.siteready.inputLabel)}</label>
          <div class="launchpad-input-row">
            <input id="bpj-siteready-url" type="url" name="url" required placeholder="https://example.com" autocomplete="url" spellcheck="false">
            <input type="hidden" name="utm_source" value="baipiaoji">
            <input type="hidden" name="utm_medium" value="homepage_launchpad">
            <input type="hidden" name="utm_campaign" value="maker_funnel">
            <button type="submit" class="launchpad-submit">${esc(launchpad.siteready.cta)}</button>
          </div>
        </form>
        <p class="launchpad-scope">${esc(launchpad.siteready.scope)} <a href="${esc(launchpad.siteready.directHref)}" target="_blank" rel="noopener" data-siteready-cta="bpj_launchpad">${esc(launchpad.siteready.directLabel)}</a></p>
      </article>
      <article class="launchpad-card launchpad-card-companion">
        <p class="launchpad-eyebrow">${esc(launchpad.agi.eyebrow)}</p>
        <h3>${esc(launchpad.agi.name)}</h3>
        <p>${esc(launchpad.agi.description)}</p>
        <div class="launchpad-actions">
          <a class="launchpad-secondary-cta" href="${esc(launchpad.agi.href)}" target="_blank" rel="noopener">${esc(launchpad.agi.cta)}</a>
          <a class="launchpad-link" href="${esc(launchpad.agi.trackerHref)}" target="_blank" rel="noopener">${esc(launchpad.agi.trackerLabel)}</a>
        </div>
      </article>
    </div>
  </section>
  <section class="home-section" id="directory" data-home-block="directory" aria-labelledby="home-directory-title">
    <div class="home-section-heading"><div>
      <h2 id="home-directory-title">${esc(model.categoriesTitle)}</h2>
      <p>${t('从聊天、编程、视频等任务开始。', 'Start with chat, coding, video, and other everyday tasks.')}</p>
    </div></div>
    <div class="home-category-grid" id="dirs">${model.categories.map(category).join('')}</div>
    <nav class="home-more" aria-label="${t('更多工具分类', 'More tool categories')}">
      ${model.moreCategories.map(({id, href, name}) => `<a id="${esc(id)}" href="${url(href)}">${esc(name)}</a>`).join('')}
    </nav>
    ${zh ? [...model.categories, ...model.moreCategories].map(({id, name}) => {
      const picks = featured.filter(tool => tool.category === id).slice(0, 6);
      if (!picks.length) return '';
      return `<details><summary>${esc(name)}精选</summary>${picks.map(tool =>
        `<a href="/tools/${esc(tool.slug)}">${esc(tool.name)}</a>`).join(' · ')}</details>`;
    }).join('') : ''}
  </section>
  <section class="home-section" id="plans" data-home-block="task-lanes" aria-labelledby="home-explore-title">
    <div class="home-section-heading">
      <div><h2 id="home-explore-title">${esc(model.discoverTitle)}</h2></div>
      <a href="${canonical}discover/">${t('全部功能', 'Explore all features')}</a>
    </div>
    <div class="home-explore-grid">${model.discover.map(({href, name, description, block, id, sitereadyCta}) => `
      <a class="home-explore-link" href="${url(href)}"${id ? ` id="${esc(id)}"` : ''}${block ? ` data-home-block="${esc(block)}"` : ''}${sitereadyCta ? ` data-siteready-cta="${esc(sitereadyCta)}" target="_blank" rel="noopener"` : ''}>
        <strong>${esc(name)}</strong><p>${esc(description)}</p>${arrow}
      </a>`).join('')}
    </div>
  </section>
  ${limitCheck}
  <section class="home-method" id="verification" data-home-block="directory" aria-labelledby="home-method-title">
    <div><h2 id="home-method-title">${esc(model.methodTitle)}</h2><p>${esc(model.method)}</p></div>
    <div class="home-method-links">${model.sources.map(({href, name, block}) => `<a href="${url(href)}"${block ? ` data-home-block="${esc(block)}"` : ''}>${esc(name)}</a>`).join('')}</div>
  </section>
  ${account}
</main>`.replace(/>\n[ \t]+</g,'><');
}

export function homepageMarkdown(model) {
  const {zh, launchpad} = model;
  const label = (cn, en) => zh ? cn : en;
  const link = ({href, name}) => `[${name}](${new URL(href, model.canonical).href})`;
  const list = rows => rows.map(item => `- ${link(item)}${item.description ? ` — ${item.description}` : ''}`);
  return [
    `# ${model.heading}`,
    '', model.intro,
    '', `${label('HTML 正典', 'Canonical HTML')}: ${model.canonical}`,
    '', `## ${model.evidenceTitle}`, '', model.evidenceIntro, '', ...list(model.evidence),
    '', `## ${model.toolsTitle}`, '', ...list(model.tools), ...list([model.codingQuota, model.videoStudio, model.toolbox]),
    '', `## ${launchpad.title}`, '', launchpad.intro, '',
    `- [${launchpad.siteready.name}](${launchpad.siteready.directHref}) — ${launchpad.siteready.description} ${launchpad.siteready.scope}`,
    `- [${launchpad.agi.name}](${launchpad.agi.href}) — ${launchpad.agi.description}`,
    '', `## ${model.categoriesTitle}`, '', ...list([...model.categories, ...model.moreCategories]),
    '', `## ${model.discoverTitle}`, '', ...list(model.discover),
    '', `## ${model.methodTitle}`, '', model.method, '', ...list(model.sources),
    '',
  ].join('\n');
}
