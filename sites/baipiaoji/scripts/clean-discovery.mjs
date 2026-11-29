// Curated corrections preserve the product uses in the directory and vendor titles.
import {readFileSync, writeFileSync} from 'node:fs';
const file = new URL('../data/tools.json', import.meta.url);
const tools = JSON.parse(readFileSync(file));
const summaries = {
  'meshy-ai': '通过文字或图片生成 3D 模型，供创作者用于建模工作。',
  palette: '为黑白照片上色，也可以调整彩色图像的风格。',
  'det-practice': '为准备多邻国英语测试（DET）的学生提供练习。',
  daydrm: '使用大语言模型辅助广告团队构思创意、策略和制作方案。',
  storydoc: '将静态演示材料改为适合销售和营销团队分享的交互式演示文稿。',
  'kardsai-ai-flashcard-maker': '从 PDF、文本或提示生成抽认卡，可在手机上学习并分享卡组。',
};
let changed = 0;
for (const tool of tools.filter(t => t.catalog_status === 'discovery')) {
  const before = JSON.stringify(tool);
  if (summaries[tool.slug]) tool.tagline = tool.catalog_description = summaries[tool.slug];
  // The importer previously sliced taglines at 100 characters, including mid-word.
  if (tool.tagline.length === 100 && tool.catalog_description.startsWith(tool.tagline))
    tool.tagline = tool.catalog_description.match(/^.*?[。！？]/u)?.[0] || tool.catalog_description;
  if (JSON.stringify(tool) !== before) changed++;
}
writeFileSync(file, JSON.stringify(tools, null, 2) + '\n');
console.log('Updated discovery descriptions:', changed);
