// Content hash behind sitemap <lastmod> and the IndexNow change list (see build.mjs 「真实 lastmod」).
// Everything removed here is page chrome that moves without the page's own content moving.
import { createHash } from 'node:crypto';

// Three kinds of chrome sit on every page and move with any single edit: the rail's per-section and per-category counts, the footer's
// directory size ("共收录 N 个…" / "Listing N AI tools…") and the subscribe box's "latest entry: <tool> … moved on <date>" line. Together
// they restamped all 1 700 pages on 2026-09-25 (two coding agents added, Cursor re-verified), which would re-push the whole site to
// IndexNow and bury the pages that really changed. The hash ignores them (item 24's "900+" badge fixed one of these by display; the
// rest are exact numbers readers use, so they stay on the page and leave the hash instead). The manifest committed with this change was migrated once to the new formula (dates kept where only these moved).
export const FOOTER_COUNT = /(共收录|Listing) \d+ (个真有免费额度的 AI 工具|AI tools with a real free tier|个 AI 工具；免费额度以单独核实记录为准|AI tools; free allowances require a separate verified record)<\/p>/g;
export const lmNormalize = (s) => s
      .replace(/(<nav class="rail-(?:jump|nav)">)([\s\S]*?)(<\/nav>)/g, (m, a, b, c) => a + b.replace(/<span>[\d,+]+<\/span>/g, '<span>N</span>') + c)
      // Preserve historical hashes when the shared footer clarifies directory vs price evidence.
      .replace(FOOTER_COUNT, (_m, lang) => `${lang} N ${lang === '共收录' ? '个真有免费额度的 AI 工具' : 'AI tools with a real free tier'}</p>`)
      .replace(/<p class="sub-proof">[\s\S]*?<\/p>/g, '')
      .replace(/<script>[\s\S]*?<\/script>/g, '')
      // Global discovery chrome does not make every existing article newly updated.
      .replace(/\n    <a data-studio-nav[^>]*>[\s\S]*?<\/a>/g, '')
      .replace(/\n    <a data-video-nav[^>]*>[\s\S]*?<\/a>/g, '')
      .replace(/<a data-studio-footer[^>]*>[\s\S]*?<\/a> · /g, '')
      // This section's global navigation does not refresh unrelated case/article facts.
      .replace(/(?:\n\s*)?<a data-ai-solo-nav[^>]*>[\s\S]*?<\/a>/g, '')
      .replace(/<a[^>]* data-ai-solo-footer[^>]*>[\s\S]*?<\/a>/g, '')
      // Asset cache-busters (?v=EDITION) are not page content: a studio EDITION bump must not restamp ~50 pages (2026-09-25 audit V5).
      .replace(/(\/studio-assets\/[^"?]+)\?v=[^"]*/g, '$1')
      .replace(/(\/ai-solo\.(?:css|js))\?v=[^"]*/g, '$1')
      .replace(/(\/(?:site-shell\.(?:css|js)|account\.(?:css|js)|bpj\.js))\?v=[^"]*/g, '$1')
      // Only the eight reviewed Manju/video resource paths, only on resource tags.
      // Measurement/cache changes do not update a story. Body links, JSON-LD,
      // other query parameters and unlisted assets remain content-sensitive.
      .replace(/(<(?:script|link)\b[^>]*?\s(?:src|href)\s*=\s*)(["'])((?:https:\/\/baipiaoji\.com)?\/(?:manju(?:-home)?\.css|manju(?:-search|-live-search|-insights)?\.js|video-fit\.(?:css|js)))\?v=[A-Za-z0-9._-]+\2/g, '$1$2$3$2')
      .replace(/(<(?:script|link)\b[^>]*?\s(?:src|href)\s*=\s*)(["'])((?:https:\/\/baipiaoji\.com)?\/(?:analytics-assets|auth)\/[A-Za-z0-9._/-]+\.(?:js|mjs|css))\?v=[A-Za-z0-9._-]+\2/g, '$1$2$3$2')
      .replace(/\d{4}-\d{2}-\d{2}/g, 'D');
export const lmHashOf = (html) => createHash('sha1').update(lmNormalize(html)).digest('hex').slice(0, 16);
