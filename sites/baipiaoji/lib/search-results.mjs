import '../assets/manju-search.js';
// Shared by the build and browser. Rank all candidates before limiting results.
export function searchResults(rows, query, limit = 8) {
  const kw = String(query).trim().toLowerCase();
  if (!kw) return [];
  // This catalogue has useful per-project anchors, not separate thin profile pages.
  const projectHash = url => ((url.pathname === '/manju/rankings' && /^#rank-[a-z0-9-]{1,100}$/.test(url.hash)) || (/^\/(?:en\/)?github-tools\/$/.test(url.pathname) && /^#[a-z0-9-]{1,40}$/.test(url.hash)) || (url.pathname === '/manju/' && /^#work-(?:mj-[a-f0-9]{12}|hg-[0-9]{1,24})$/.test(url.hash))) ? url.hash : '';
  const canonical = value => {
    const url = new URL(value, 'https://baipiaoji.com');
    return url.origin + (url.pathname.replace(/\.html$/, '').replace(/\/+$/, '') || '/') + projectHash(url);
  };
  const normKw = kw.replace(/[？?！!。,.，、·:：()（）《》【】\[\]"'“”‘’]/g, ' ').replace(/\s+/g, ' ').trim();
  const rawTokens = (normKw || kw).split(/[\s/+]+/).filter(Boolean);
  const STOP = new Set([
    'a', 'an', 'the', 'to', 'of', 'for', 'in', 'on', 'with', 'and', 'or', 'is', 'are', 'my',
    'best', 'top', 'good', 'how', 'what', 'which', 'online', 'ai', 'tool', 'tools', 'app', 'apps',
    'site', 'website', 'generator', 'maker', 'assistant', 'software', 'platform',
    '推荐', '哪个', '什么', '怎么', '好用', '最好', '工具', '软件', '网站', '在线', '助手', '生成', '生成器', '有哪些', '怎么用',
  ]);
  const SYN = {
    pricing: ['upgrade', 'paid', 'price', '价格', '付费', '档位', '会员'],
    price: ['upgrade', 'pricing', 'paid', '价格', '付费', '档位'],
    paid: ['upgrade', 'pricing', '付费', '档位', '会员'],
    cost: ['upgrade', 'pricing', 'calculator', 'quota', '价格', '成本', '单价'],
    tier: ['upgrade', 'pricing', '档位', '付费'],
    upgrade: ['pricing', 'paid', '该买哪档', '付费', '档位'],
    alternative: ['vs', '替代', '对比', 'quota', 'free'],
    alternatives: ['vs', '替代', '对比', 'quota', 'free'],
    free: ['免费', '0元', '额度', 'quota', 'allowance'],
    quota: ['limit', 'credits', 'allowance', '额度', '对照'],
    limits: ['quota', 'limit', 'allowance', '额度', '对照'],
    limit: ['quota', 'allowance', '额度', '限制'],
    credits: ['quota', '积分', '额度', 'allowance'],
    watermark: ['commercial', 'publish-check', '商用', '水印', '能不能发'],
    commercial: ['licence', 'license', 'publish-check', '商用', '版权'],
    license: ['licence', 'commercial', 'publish-check', '商用', '版权'],
    relay: ['coding-access', 'api', '中转', '订阅'],
    video: ['视频', 'video-quota-planner', 'kling', 'runway', 'vidu', 'pika', 'luma', 'hailuo', 'jimeng', 'sora'],
    t2v: ['video', '视频', 'video-quota-planner'],
    i2v: ['video', '视频', 'video-quota-planner'],
    image: ['出图', '生图', '绘画', '画图', 'image-quota-board', 'flux', 'midjourney', 'ideogram', 'recraft', 'leonardo'],
    draw: ['image', '出图', '生图', '绘画', '画图'],
    photo: ['image', '出图', '生图', '修图', '图片'],
    coding: ['编程', '代码', 'coding-quota-board', 'coding-access', 'cursor', 'copilot', 'windsurf', 'cline', 'codex'],
    code: ['coding', '编程', '代码', 'coding-quota-board', 'cursor', 'copilot'],
    ide: ['coding', 'cursor', 'windsurf', 'trae', 'copilot', '编程'],
    audio: ['音频', '配音', '语音', '音乐', 'tts', 'audio-quota-board', 'suno', 'udio', 'elevenlabs'],
    tts: ['audio', '配音', '语音', 'voice', 'elevenlabs', 'fish', 'minimax', 'audio-quota-board'],
    speech: ['audio', 'tts', '配音', '语音', 'elevenlabs', 'audio-quota-board'],
    voice: ['audio', 'tts', '配音', '语音', 'elevenlabs', 'audio-quota-board'],
    text: ['tts', 'audio', 'video', 'image', 'writing', '文案', '文字'],
    music: ['audio', '音乐', 'suno', 'udio', 'audio-quota-board'],
    chat: ['对话', '聊天', 'chat-limits-board', 'chatgpt', 'claude', 'gemini', 'deepseek', 'kimi', 'grok'],
    writing: ['写作', '文案', '翻译', 'writing-quota-board'],
    translate: ['翻译', 'writing', 'deepl', 'immersive', '沉浸式翻译'],
    office: ['办公', 'ppt', '文档', '表格', 'office-quota-board', 'gamma', 'wps', 'notion'],
    ppt: ['office', 'gamma', 'slides', '办公', 'office-quota-board'],
    slides: ['office', 'ppt', 'gamma', '办公', 'office-quota-board'],
    design: ['设计', 'figma', 'framer', 'canva', 'design-quota-board'],
    search: ['搜索', 'perplexity', 'metaso', '秘塔', 'search-quota-board'],
    api: ['llm-api-calculator', 'token', '免费api', 'groq', 'openrouter', 'gemini', 'deepseek', 'siliconflow'],
    llm: ['api', 'chat', 'llm-api-calculator', '大模型'],
    token: ['tokenizer', 'api', 'llm-api-calculator', 'tokens'],
    tokens: ['tokenizer', 'api', 'llm-api-calculator', 'token'],
    gpt: ['chatgpt', 'openai', 'gpt-4', 'gpt4'],
    'gpt-4': ['chatgpt', 'openai'],
    gpt4: ['chatgpt', 'openai'],
    openai: ['chatgpt', 'codex', 'sora'],
    anthropic: ['claude'],
    sonnet: ['claude'],
    opus: ['claude'],
    google: ['gemini', 'notebooklm', 'aistudio', 'google-flow'],
    mj: ['midjourney', 'image-quota-board', '出图'],
    midjourney: ['image-quota-board', 'flux', 'ideogram', 'leonardo', '出图'],
    qwen: ['tongyi', '通义', '千问'],
    tongyi: ['qwen', '通义', '千问'],
    wan: ['tongyi-wanxiang', '万相', '通义万相'],
    veo: ['google-flow', 'video', '视频'],
    doubao: ['豆包', 'bytedance', '字节', '即梦'],
    jimeng: ['即梦', 'dreamina', 'video', '视频', '出图'],
    dreamina: ['即梦', 'jimeng', 'video', '出图'],
    kling: ['可灵', 'video', 'video-quota-planner', '视频'],
    hailuo: ['海螺', 'minimax', 'video', 'video-quota-planner', '视频'],
    minimax: ['海螺', 'hailuo', 'video', 'audio'],
    coze: ['扣子', 'agent', 'bot'],
    metaso: ['秘塔', 'search', '搜索'],
    capcut: ['剪映', 'video', '视频'],
    zhipu: ['智谱', '清言', 'chatglm', 'glm'],
    glm: ['智谱', '清言', 'chatglm'],
    chatglm: ['智谱', '清言', 'glm'],
    hunyuan: ['混元', '腾讯', '元宝'],
    yuanbao: ['元宝', '混元', '腾讯'],
    ernie: ['文心', '百度', 'yiyan'],
    yiyan: ['文心', '百度', 'ernie'],
    deepseek: ['深度求索', 'api', 'chat', 'coding'],
    mcp: ['agents', 'agent', 'claude', 'cursor', 'cline', 'windsurf', 'github-tools', 'coding', 'coding-quota-board'],
    agent: ['agents', '智能体', 'mcp', 'coze', 'dify', 'n8n', 'manus', 'claude', 'cursor', 'github-tools'],
    agents: ['agent', '智能体', 'mcp', 'coze', 'dify', 'n8n', 'manus', 'claude', 'github-tools'],
    lovable: ['v0', 'bolt', 'replit', 'cursor', 'windsurf', 'coding', 'coding-quota-board', '编程'],
    bolt: ['bolt.new', 'lovable', 'v0', 'replit', 'cursor', 'coding', 'coding-quota-board', '编程'],
    v0: ['lovable', 'bolt', 'cursor', 'coding', 'coding-quota-board', 'design', '编程'],
    dify: ['coze', 'n8n', 'fastgpt', 'ragflow', 'flowise', 'langflow', 'agent', 'agents', '智能体', '工作流'],
    n8n: ['dify', 'coze', 'make', 'zapier', 'activepieces', 'flowise', 'agent', 'agents', '工作流', '智能体'],
    '价格': ['付费', '档位', '会员', '该买哪档', 'upgrade', 'pricing'],
    '多少钱': ['价格', '付费', '档位', '该买哪档', 'upgrade'],
    '付费': ['价格', '档位', '会员', '该买哪档', 'upgrade'],
    '会员': ['付费', '档位', '价格', '该买哪档', 'upgrade', 'members'],
    '买哪档': ['该买哪档', '付费', '档位', 'upgrade'],
    '免费': ['0元', '额度', 'free', 'quota'],
    '白嫖': ['免费', '0元', '额度', 'free', 'quota'],
    '额度': ['免费', '对照', 'quota', 'allowance', 'limits'],
    '去水印': ['水印', '商用', '能不能发', 'watermark'],
    '水印': ['商用', '能不能发', 'watermark', 'publish-check'],
    '商用': ['版权', '能不能发', 'watermark', 'publish-check'],
    '中转': ['代充', 'api', 'coding-access', '编程'],
    '视频': ['video', 'video-quota-planner', '可灵', '即梦', '海螺', 'vidu', 'runway'],
    '短剧': ['漫剧', 'manju', '视频', 'video'],
    '漫剧': ['manju', '短剧', '视频'],
    '生图': ['出图', '绘画', '画图', 'image', 'image-quota-board', 'flux', '即梦'],
    '出图': ['生图', '绘画', '画图', 'image', 'image-quota-board'],
    '绘画': ['出图', '生图', '画图', 'image', 'image-quota-board'],
    '画图': ['出图', '生图', '绘画', 'image', 'image-quota-board'],
    '图片': ['出图', '生图', 'image', 'product-images'],
    '编程': ['代码', 'coding', 'coding-quota-board', 'coding-access', 'cursor', 'copilot'],
    '代码': ['编程', 'coding', 'coding-quota-board', 'cursor', 'copilot'],
    '配音': ['语音', '音频', 'tts', 'audio', 'audio-quota-board', 'elevenlabs'],
    '语音': ['配音', '音频', 'tts', 'audio', 'audio-quota-board'],
    '音频': ['配音', '语音', '音乐', 'audio', 'audio-quota-board', 'suno'],
    '音乐': ['音频', 'suno', 'udio', 'audio-quota-board'],
    '写作': ['文案', '文章', 'writing', 'writing-quota-board'],
    '翻译': ['writing', 'translate', '沉浸式翻译', 'deepl'],
    '办公': ['ppt', '文档', '表格', 'office', 'office-quota-board'],
    '搜索': ['search', 'perplexity', '秘塔', 'search-quota-board'],
    '对话': ['聊天', 'chat', 'chat-limits-board', 'deepseek', 'kimi', '豆包'],
    '聊天': ['对话', 'chat', 'chat-limits-board'],
    '设计': ['design', 'figma', 'canva', 'design-quota-board'],
    '豆包': ['doubao', '字节', '即梦', '对话'],
    '即梦': ['jimeng', 'dreamina', '字节', '视频', '出图'],
    '可灵': ['kling', '快手', '视频', 'video-quota-planner'],
    '海螺': ['hailuo', 'minimax', '视频', 'video-quota-planner'],
    '千问': ['通义', 'qwen', 'tongyi'],
    '通义': ['千问', 'qwen', 'tongyi', '万相'],
    '万相': ['wan', 'tongyi-wanxiang', '通义', '视频'],
    '秘塔': ['metaso', '搜索', 'search'],
    '扣子': ['coze', '字节', 'agent'],
    '剪映': ['capcut', '视频', '剪辑'],
    '智谱': ['清言', 'chatglm', 'glm', 'zhipu'],
    '清言': ['智谱', 'chatglm', 'glm'],
    '混元': ['腾讯', '元宝', 'hunyuan'],
    '元宝': ['腾讯', '混元', 'yuanbao'],
    '文心': ['百度', 'ernie', 'yiyan'],
    '讯飞': ['星火', 'spark', '语音'],
    '星火': ['讯飞', 'spark'],
    '替代': ['vs', '对比', 'alternative'],
    '智能体': ['agent', 'agents', 'mcp', 'coze', '扣子', 'dify', 'n8n', 'manus', '工作流', 'claude', 'coding'],
    '工作流': ['workflow', 'agent', 'agents', 'n8n', 'dify', 'coze', '扣子', 'make', 'zapier', '智能体'],
  };
  let tokens = rawTokens.filter(t => !STOP.has(t));
  if (!tokens.length) tokens = rawTokens;
  // Decompose continuous CJK/mixed compounds without spaces (e.g. "免费视频", "免费api", "可灵免费额度", "豆包生图").
  if (tokens.length === 1 && /[\u4e00-\u9fff]/.test(tokens[0]) && tokens[0].length >= 3 && !SYN[tokens[0]]) {
    const raw = tokens[0];
    const extracted = [];
    const vocab = Object.keys(SYN).filter(k => k.length >= 2).sort((a, b) => b.length - a.length);
    for (const v of vocab) {
      if (raw.includes(v) && !extracted.some(e => e.includes(v) || v.includes(e))) {
        extracted.push(v);
      }
    }
    const asciiParts = raw.match(/[a-z0-9]{2,}/g) || [];
    for (const ap of asciiParts) {
      if (!STOP.has(ap) && !extracted.includes(ap)) extracted.push(ap);
    }
    if (extracted.length >= 1) tokens = extracted;
  }
  const tokenHitsHay = (tok, hay) => {
    const alts = SYN[tok] ? [tok, ...SYN[tok]] : [tok];
    return alts.some(a => hay.includes(a));
  };
  const scoreRows = (allowPartial) => rows.map((row, order) => {
    const name = row.n.toLowerCase();
    const rowUrl = new URL(row.u, 'https://baipiaoji.com');
    const pathname = rowUrl.pathname.toLowerCase();
    const slug = pathname.match(/\/tools\/([^/]+?)(?:\.html)?$/)?.[1];
    const qLower = String(row.q || '').toLowerCase();
    let score = name === kw ? 120 : slug === kw ? 110 : name.includes(kw) ? 60 : qLower.includes(kw) ? 10 : 0;
    if (!score && tokens.length >= 1) {
      const hay = `${name} ${slug || ''} ${qLower} ${String(row.k || '').toLowerCase()}`;
      const matchedTokens = tokens.filter(tok => tokenHitsHay(tok, hay));
      const allHit = matchedTokens.length === tokens.length;
      const partialHit = allowPartial && tokens.length >= 2 && matchedTokens.length >= Math.ceil(tokens.length * 0.5)
        && matchedTokens.some(t => Boolean(SYN[t]) && !['free', '免费', '白嫖', 'alternative', 'alternatives', '替代'].includes(t));
      if ((allHit && (tokens.length > 1 || SYN[tokens[0]] || tokens[0] !== kw)) || partialHit) {
        const titleHits = matchedTokens.filter(tok => {
          const alts = SYN[tok] ? [tok, ...SYN[tok]] : [tok];
          return alts.some(a => name.includes(a) || (slug && slug.includes(a)));
        }).length;
        const isDecisionHub = /\/upgrade(?:\/|$)|quota-planner|quota-board|limits-board|llm-api-calculator|\/coding-access(?:\/|$)|publish-check/.test(pathname);
        score = (allHit ? 10 : 4) + matchedTokens.length * 4 + Math.min(titleHits * 14, 28) + (isDecisionHub ? 6 : 0);
      }
    }
    if(rowUrl.pathname.startsWith('/manju/')&&globalThis.ManjuSearch){score=globalThis.ManjuSearch.score({title:row.n,genre:row.genre||'',tags:row.tags||[],search:row.q},query);}
    return {row, score, order};
  }).filter(x => x.score).sort((a,b) => b.score-a.score || a.order-b.order);

  let ranked = scoreRows(false);
  if (!ranked.length && tokens.length >= 2) ranked = scoreRows(true);
  const seen = new Set(), hits = [];
  for (const {row} of ranked) {
    const url = canonical(row.u);
    if (seen.has(url)) continue;
    seen.add(url);
    const destination = new URL(row.u, 'https://baipiaoji.com');
    destination.pathname = destination.pathname.replace(/\.html$/, '');
    destination.search = ''; destination.hash = projectHash(destination);
    hits.push({...row, u:destination.href});
    if (hits.length === limit) break;
  }
  return hits;
}
