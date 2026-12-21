import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const pullMath = JSON.parse(fs.readFileSync(path.join(root, 'data/pull-math.json'), 'utf8'));

export const MATRIX_UPDATED = '2026-12-21';
export const MATRIX_JSON_PATH = '/collector-assets/series-matrix.json';

function summarizeBrand(records, brandId) {
  const list = records.filter(s => s.brand === brandId);
  const figureCount = list.reduce((sum, s) => sum + s.names.length, 0);
  const sizes = [...new Set(list.map(s => s.names.length))].sort((a, b) => a - b);
  const latestChecked = list.map(s => s.checked).filter(Boolean).sort().at(-1) || MATRIX_UPDATED;
  return {brand: brandId, seriesCount: list.length, figureCount, stylesPerSeries: sizes, latestChecked, series: list};
}

const brandLabel = id => (id === 'smiski' ? 'SMISKI' : id === 'sonny-angel' ? 'Sonny Angel' : id);

const copy = {
  en: {
    smiskiTitle: 'Complete SMISKI Series Checklist Matrix',
    sonnyTitle: 'Complete Sonny Angel Regular Series Matrix',
    allTitle: 'Complete SMISKI & Sonny Angel Series Reference Matrix',
    summaryHeading: 'Verified Series Coverage Summary',
    colsBrand: 'Brand',
    colsSeriesCount: 'Verified Series',
    colsFigures: 'Named Regular Figures',
    colsPerSeries: 'Regular Styles / Series',
    colsLatestCheck: 'Latest Source Check',
    colsSeries: 'Series',
    colsCount: 'Styles',
    colsNames: 'All Official Named Regular Figures',
    colsSource: 'Official Source',
    colsChecked: 'Checked',
    colsAction: 'Checklist',
    openList: 'Open checklist',
    officialLink: 'Official page',
    introBrand: (name, sc, fc) =>
      `All ${sc} source-verified ${name} series and ${fc} official named regular figures compiled in one crawlable reference table. Use each row to compare pose names, jump straight to its printable checklist, and verify the exact official source page. Secret variants, live stock, weights, prices, and release dates are intentionally omitted when not published on the official gallery.`,
    introAll: (sc, fc, smCount, smFigs, saCount, saFigs) =>
      `Master index of ${sc} source-verified blind-box series and ${fc} official named regular figures (${smCount} SMISKI series / ${smFigs} figures and ${saCount} Sonny Angel series / ${saFigs} figures). Every name comes directly from the official brand gallery recorded in series-catalog.json. No secret odds, box weights, release dates, or resale prices are fabricated.`,
    dataNote: (jsonPath) => `Download the machine-readable dataset (CC BY 4.0, JSON): `,
    mathHeading: 'Independent-Draw Blind-Box Formula Reference (Package-Printed Odds Only)',
    mathNote:
      'These ratios are pure arithmetic examples from our pull-math model (1 - (1 - 1/N)^boxes) for common blind-box odds printed on packaging. They are NOT official SMISKI or Sonny Angel pull rates. Always read the odds printed on your exact box.',
    mathCols: ['Example Rate (1 in N)', '1 Box', '6 Boxes', '12 Boxes', '50% Threshold', '90% Threshold'],
    mathRowUnit: n => `${n} boxes`,
    faqHeading: 'Frequently Asked Questions',
    matrixLimitation: 'Source-check dates reflect when the official gallery page was last checked by DollScout, not original retail release dates.',
    allSeriesNote: 'Official Hippers or limited collaborations without a complete six-style verified regular gallery are excluded until verified.',
  },
  de: {
    smiskiTitle: 'Vollständige SMISKI-Serienmatrix',
    sonnyTitle: 'Vollständige Sonny-Angel-Serienmatrix',
    allTitle: 'Vollständige SMISKI- & Sonny-Angel-Serienmatrix',
    summaryHeading: 'Geprüfte Serienabdeckung im Überblick',
    colsBrand: 'Marke',
    colsSeriesCount: 'Geprüfte Serien',
    colsFigures: 'Benannte Standardfiguren',
    colsPerSeries: 'Figuren / Serie',
    colsLatestCheck: 'Letzte Quellenprüfung',
    colsSeries: 'Serie',
    colsCount: 'Figuren',
    colsNames: 'Alle offiziell benannten Standardfiguren',
    colsSource: 'Offizielle Quelle',
    colsChecked: 'Geprüft',
    colsAction: 'Checkliste',
    openList: 'Checkliste öffnen',
    officialLink: 'Offizielle Seite',
    introBrand: (name, sc, fc) =>
      `Alle ${sc} quellengeprüften ${name}-Serien mit insgesamt ${fc} offiziell benannten Standardfiguren in einer Tabelle. Jede Zeile verlinkt direkt zur druckbaren Checkliste und zur offiziellen Markenseite. Secret-Quoten, Gewichte, Preise und Erscheinungsdaten werden bewusst nicht geschätzt.`,
    introAll: (sc, fc, smCount, smFigs, saCount, saFigs) =>
      `Gesamtübersicht aller ${sc} quellengeprüften Blindbox-Serien mit ${fc} offiziell benannten Standardfiguren (${smCount} SMISKI-Serien / ${smFigs} Figuren und ${saCount} Sonny-Angel-Serien / ${saFigs} Figuren). Alle Namen stammen aus den offiziellen Galerien in series-catalog.json.`,
    dataNote: () => `Maschinenlesbarer Datensatz (CC BY 4.0, JSON): `,
    mathHeading: 'Rechenbeispiele für unabhängige Ziehungen (nur bei aufgedruckter Quote)',
    mathNote:
      'Diese Werte sind reine Rechenbeispiele aus dem Modell 1 - (1 - 1/N)^Boxen. Sie sind KEINE offiziellen SMISKI- oder Sonny-Angel-Quoten. Maßgeblich ist ausschließlich die Angabe auf der jeweiligen Verpackung.',
    mathCols: ['Beispielquote (1 : N)', '1 Box', '6 Boxen', '12 Boxen', '50%-Schwelle', '90%-Schwelle'],
    mathRowUnit: n => `${n} Boxen`,
    faqHeading: 'Häufige Fragen',
    matrixLimitation: 'Das Prüfdatum nennt die letzte Kontrolle der offiziellen Galerie durch DollScout, nicht das Erscheinungsdatum.',
    allSeriesNote: 'Limitationen oder Hippers-Serien ohne vollständig geprüfte Sechser-Galerie bleiben bis zur Prüfung ausgeschlossen.',
  },
  zh: {
    smiskiTitle: 'SMISKI 全部已核实系列对照矩阵',
    sonnyTitle: 'Sonny Angel 常规系列全部已核实对照矩阵',
    allTitle: 'SMISKI 与 Sonny Angel 全部已核实系列总表',
    summaryHeading: '已核实系列覆盖汇总',
    colsBrand: '品牌',
    colsSeriesCount: '已核实系列数',
    colsFigures: '已核实常规款总数',
    colsPerSeries: '每系列常规款数',
    colsLatestCheck: '最近核对日期',
    colsSeries: '系列',
    colsCount: '款数',
    colsNames: '官方全部常规款式名称',
    colsSource: '官方来源',
    colsChecked: '核对日期',
    colsAction: '清单',
    openList: '打开清单',
    officialLink: '官方页面',
    introBrand: (name, sc, fc) =>
      `将 ${sc} 个已核实 ${name} 系列、共 ${fc} 个官方常规款式名汇总为一张完整对照表，可直接跳转到对应可打印清单与官方来源页。官方图册未公开隐藏款概率、克重、售价或发售日时，本表一律不作猜测。`,
    introAll: (sc, fc, smCount, smFigs, saCount, saFigs) =>
      `汇总全部 ${sc} 个已核实盲盒系列与 ${fc} 个官方常规款式名（SMISKI ${smCount} 个系列 / ${smFigs} 款，Sonny Angel ${saCount} 个系列 / ${saFigs} 款）。所有名称均来自 series-catalog.json 所记录的官方页面，绝不编造概率或克重。`,
    dataNote: () => `下载机器可读开放数据集（CC BY 4.0，JSON）：`,
    mathHeading: '独立抽盒概率公式参考表（仅作包装标注概率算例）',
    mathNote:
      '以下数值仅依据独立抽盒公式 1 - (1 - 1/N)^盒数 演示常见包装标注分母 N 的数学结果，并非 SMISKI 或 Sonny Angel 官方公布隐藏款概率。实际请以手中包装标注为准。',
    mathCols: ['示例概率 (1 : N)', '1 盒', '6 盒', '12 盒', '50% 概率需', '90% 概率需'],
    mathRowUnit: n => `${n} 盒`,
    faqHeading: '常见问题',
    matrixLimitation: '核对日期表示 DollScout 最近一次检查官方图册页面的日期，不代表商品发售日期。',
    allSeriesNote: '未在官方图册列出完整六款以上常规名的限定或 Hippers 系列暂不纳入本表。',
  },
};

function fmtPct(v) {
  return (v * 100).toFixed(2) + '%';
}

function buildMathRows() {
  const byBoxes = Object.fromEntries(pullMath.purchaseSizes.map(p => [p.boxes, p.byFormat]));
  return ['72', '120', '144', '168'].map(n => ({
    oddsN: Number(n),
    oneBox: byBoxes[1][n].atLeastOneSecret,
    sixBoxes: byBoxes[6][n].atLeastOneSecret,
    twelveBoxes: byBoxes[12][n].atLeastOneSecret,
    boxes50: pullMath.thresholds[n].boxesFor50pct,
    boxes90: pullMath.thresholds[n].boxesFor90pct,
  }));
}

function buildBrandFaq(lang, brandId, stats) {
  const name = brandLabel(brandId);
  const perSeries = stats.stylesPerSeries.join('/');
  const sampleSeries = stats.series.slice(0, 3).map(s => s.title).join(', ');
  if (lang === 'de') {
    return [
      {
        q: `Wie viele ${name}-Serien sind hier vollständig gelistet?`,
        a: `Diese Matrix enthält ${stats.seriesCount} quellengeprüfte ${name}-Serien mit insgesamt ${stats.figureCount} offiziell benannten Standardfiguren (${perSeries} Figuren pro Serie), darunter ${sampleSeries}.`,
      },
      {
        q: `Veröffentlicht DollScout offizielle Secret-Quoten für ${name}?`,
        a: `Nein. Die offiziellen Galerien nennen die Namen der Standardfiguren, aber keine universellen Secret-Quoten oder Gewichte. Maßgeblich ist die Angabe auf deiner Verpackung.`,
      },
      {
        q: `Wie erstelle ich eine druckbare ${name}-Checkliste?`,
        a: `Öffne eine beliebige Serien-Checkliste in der Tabelle, hake vorhandene Figuren lokal im Browser ab und wähle Drucken oder Als PDF speichern.`,
      },
    ];
  }
  if (lang === 'zh') {
    return [
      {
        q: `本表收录了多少个已核实的 ${name} 系列？`,
        a: `本表共收录 ${stats.seriesCount} 个有官方来源的 ${name} 系列，合计 ${stats.figureCount} 个官方常规款式名（每系列 ${perSeries} 款），包含 ${sampleSeries} 等。`,
      },
      {
        q: `本表是否包含 ${name} 官方隐藏款概率或克重？`,
        a: `不包含。官方图册页仅列出常规款式名称，未公布统一的隐藏款概率、盒重或整箱配比；任何概率计算均须以对应包装标注为准。`,
      },
      {
        q: `如何打印或保存 ${name} 系列收藏清单？`,
        a: `点击表格中任意系列的打开清单链接，在浏览器本地勾选已拥有款式后，即可使用打印或保存 PDF 功能导出单系列清单。`,
      },
    ];
  }
  return [
    {
      q: `How many verified ${name} series and figures are listed in this checklist matrix?`,
      a: `This table lists ${stats.seriesCount} source-verified ${name} series covering ${stats.figureCount} officially named regular figures (${perSeries} regular styles per series), including ${sampleSeries}.`,
    },
    {
      q: `Does this ${name} matrix include official secret pull odds or box weights?`,
      a: `No. Official ${name} product gallery pages list regular figure names, not universal secret pull odds, box weights, or sealed-case guarantees. Always rely on the rate printed on your exact package.`,
    },
    {
      q: `How do I print or save a PDF checklist for a specific ${name} series?`,
      a: `Select Open checklist in any row of the matrix, check off the figures you own locally in your browser, and use the Print / save PDF control to save a single-series checklist with no account required.`,
    },
  ];
}

function buildAllFaq(lang, sm, sa, totalSeries, totalFigures) {
  if (lang === 'de') {
    return [
      {
        q: `Wie viele Serien umfasst die DollScout-Serienmatrix insgesamt?`,
        a: `Die Matrix umfasst ${totalSeries} quellengeprüfte Serien mit ${totalFigures} offiziell benannten Standardfiguren: ${sm.seriesCount} SMISKI-Serien (${sm.figureCount} Figuren) und ${sa.seriesCount} Sonny-Angel-Serien (${sa.figureCount} Figuren).`,
      },
      {
        q: `Warum fehlen einige Hippers- oder Sondereditionen in der Liste?`,
        a: `Eine Serie wird erst aufgenommen, wenn mindestens sechs benannte Standardfiguren von einer offiziellen Markenseite verifiziert wurden.`,
      },
      {
        q: `Enthält der JSON-Datensatz verifizierte Quoten oder Preise?`,
        a: `Nein. Der Datensatz unter ${MATRIX_JSON_PATH} dokumentiert ausschließlich verifizierte Namen, offizielle Quellen-URLs, Prüfdaten und allgemeine mathematische Beispielwerte.`,
      },
    ];
  }
  if (lang === 'zh') {
    return [
      {
        q: `DollScout 系列总表目前收录了多少个系列和款式？`,
        a: `总表共收录 ${totalSeries} 个已核实系列与 ${totalFigures} 个官方常规款式名，其中 SMISKI ${sm.seriesCount} 个系列（${sm.figureCount} 款）、Sonny Angel ${sa.seriesCount} 个系列（${sa.figureCount} 款）。`,
      },
      {
        q: `为什么部分 Hippers 或限定系列暂时不在表中？`,
        a: `仅当官方页面提供完整且可核实的至少六个常规款式名称时，系列才会进入每日自动核实目录。`,
      },
      {
        q: `开放 JSON 数据集是否包含真实隐藏款概率或价格？`,
        a: `不包含。${MATRIX_JSON_PATH} 仅记录官方款式名称、官方来源链接、核对日期以及独立抽盒算例公式，不编造概率、库存或售价。`,
      },
    ];
  }
  return [
    {
      q: `How many total SMISKI and Sonny Angel series are in the master matrix?`,
      a: `The master matrix covers ${totalSeries} source-verified series and ${totalFigures} officially named regular figures: ${sm.seriesCount} SMISKI series (${sm.figureCount} figures) and ${sa.seriesCount} Sonny Angel series (${sa.figureCount} figures).`,
    },
    {
      q: `Why are some Hippers or limited releases excluded from the checklist matrix?`,
      a: `DollScout only publishes a series page when an official brand gallery provides a complete checklist of at least six verified regular figure names. Unverified releases are held back until confirmed.`,
    },
    {
      q: `Does the downloadable series-matrix JSON include pull odds or live prices?`,
      a: `No. The CC BY 4.0 dataset at ${MATRIX_JSON_PATH} contains official figure names, source URLs, source-check dates, and pure independent-draw formula examples only—never fabricated odds, weights, stock, or prices.`,
    },
  ];
}

function renderFaqHTML(heading, faq) {
  return `<section class="series-matrix-faq"><h2>${heading}</h2>${faq.map(f => `<details open><summary><h3>${f.q}</h3></summary><p>${f.a}</p></details>`).join('')}</section>`;
}

function faqSchema(faq) {
  return {
    '@type': 'FAQPage',
    mainEntity: faq.map(f => ({
      '@type': 'Question',
      name: f.q,
      acceptedAnswer: {'@type': 'Answer', text: f.a},
    })),
  };
}

function datasetSchema({name, description, url, origin, inLanguage, variableMeasured}) {
  return {
    '@type': 'Dataset',
    name,
    description,
    url,
    license: 'https://creativecommons.org/licenses/by/4.0/',
    isAccessibleForFree: true,
    inLanguage,
    dateModified: MATRIX_UPDATED,
    creator: {'@type': 'Organization', name: 'The Doll Scout', url: origin + '/'},
    variableMeasured,
    distribution: [
      {
        '@type': 'DataDownload',
        encodingFormat: 'application/json',
        contentUrl: origin + MATRIX_JSON_PATH,
      },
    ],
  };
}

export function buildSeriesMatrixForBrand({brandId, lang, records, route, esc, origin, localeTag}) {
  if (!['smiski', 'sonny-angel'].includes(brandId)) return null;
  const c = copy[lang] || copy.en;
  const stats = summarizeBrand(records, brandId);
  if (!stats.seriesCount) return null;
  const name = brandLabel(brandId);
  const title = brandId === 'smiski' ? c.smiskiTitle : c.sonnyTitle;
  const intro = c.introBrand(name, stats.seriesCount, stats.figureCount);
  const rowsHTML = stats.series
    .map(
      s =>
        `<tr><th scope="row"><a href="${route(lang, 'series/' + s.id)}#checklist">${esc(s.title)}</a></th><td>${s.names.length}</td><td>${esc(s.names.join(', '))}</td><td><a href="${esc(s.source)}" rel="noopener">${c.officialLink}</a></td><td><time datetime="${esc(s.checked)}">${esc(s.checked)}</time></td><td><a href="${route(lang, 'series/' + s.id)}#checklist">${c.openList}</a></td></tr>`
    )
    .join('');
  const mathRows = buildMathRows();
  const mathHTML = `<section id="${brandId}-odds-reference"><h3>${c.mathHeading}</h3><p>${c.mathNote}</p><table><thead><tr>${c.mathCols.map(h => `<th scope="col">${esc(h)}</th>`).join('')}</tr></thead><tbody>${mathRows.map(r => `<tr><th scope="row">1:${r.oddsN}</th><td>${fmtPct(r.oneBox)}</td><td>${fmtPct(r.sixBoxes)}</td><td>${fmtPct(r.twelveBoxes)}</td><td>${esc(c.mathRowUnit(r.boxes50))}</td><td>${esc(c.mathRowUnit(r.boxes90))}</td></tr>`).join('')}</tbody></table></section>`;
  const faq = buildBrandFaq(lang, brandId, stats);
  const html = `<section id="${brandId}-series-matrix" class="brand-method"><h2>${esc(title)} (${stats.seriesCount} / ${stats.figureCount})</h2><p>${esc(intro)}</p><p>${esc(c.matrixLimitation)} ${esc(c.allSeriesNote)}</p><p>${esc(c.dataNote())}<a href="${MATRIX_JSON_PATH}">series-matrix.json</a></p><table><caption>${esc(title)}</caption><thead><tr><th scope="col">${esc(c.colsSeries)}</th><th scope="col">${esc(c.colsCount)}</th><th scope="col">${esc(c.colsNames)}</th><th scope="col">${esc(c.colsSource)}</th><th scope="col">${esc(c.colsChecked)}</th><th scope="col">${esc(c.colsAction)}</th></tr></thead><tbody>${rowsHTML}</tbody></table>${mathHTML}${renderFaqHTML(c.faqHeading, faq)}</section>`;
  const paragraphs = [
    `${title} (${stats.seriesCount} series, ${stats.figureCount} named regular figures)`,
    intro,
    c.matrixLimitation,
    c.allSeriesNote,
    `JSON dataset: ${origin}${MATRIX_JSON_PATH}`,
    ...stats.series.map(s => `${s.title} (${s.names.length}): ${s.names.join(', ')} — ${origin}${route(lang, 'series/' + s.id)} (source: ${s.source}, checked: ${s.checked})`),
    c.mathHeading,
    c.mathNote,
    ...faq.map(f => `${f.q}\n${f.a}`),
  ];
  const schemas = [
    datasetSchema({
      name: `${title} (${name})`,
      description: intro,
      url: origin + route(lang, 'brands/' + brandId) + `#${brandId}-series-matrix`,
      origin,
      inLanguage: localeTag,
      variableMeasured: ['seriesId', 'seriesTitle', 'regularStyleCount', 'officialFigureNames', 'officialSourceUrl', 'sourceCheckedDate'],
    }),
    faqSchema(faq),
  ];
  return {html, paragraphs, schemas};
}

export function buildSeriesMasterMatrix({lang, records, route, esc, origin, localeTag}) {
  const c = copy[lang] || copy.en;
  const sm = summarizeBrand(records, 'smiski');
  const sa = summarizeBrand(records, 'sonny-angel');
  const totalSeries = records.length;
  const totalFigures = records.reduce((sum, s) => sum + s.names.length, 0);
  const intro = c.introAll(totalSeries, totalFigures, sm.seriesCount, sm.figureCount, sa.seriesCount, sa.figureCount);
  const summaryRows = [sm, sa]
    .map(
      st =>
        `<tr><th scope="row"><a href="${route(lang, 'brands/' + st.brand)}">${brandLabel(st.brand)}</a></th><td>${st.seriesCount}</td><td>${st.figureCount}</td><td>${st.stylesPerSeries.join('/')}</td><td><time datetime="${esc(st.latestChecked)}">${esc(st.latestChecked)}</time></td></tr>`
    )
    .join('');
  const ordered = [...records].sort((a, b) => a.brand.localeCompare(b.brand) || a.title.localeCompare(b.title));
  const detailRows = ordered
    .map(
      s =>
        `<tr><td>${brandLabel(s.brand)}</td><th scope="row"><a href="${route(lang, 'series/' + s.id)}#checklist">${esc(s.title)}</a></th><td>${s.names.length}</td><td>${esc(s.names.join(', '))}</td><td><a href="${esc(s.source)}" rel="noopener">${c.officialLink}</a></td><td><time datetime="${esc(s.checked)}">${esc(s.checked)}</time></td></tr>`
    )
    .join('');
  const faq = buildAllFaq(lang, sm, sa, totalSeries, totalFigures);
  const html = `<section id="series-master-matrix" class="brand-method"><h2>${esc(c.allTitle)}</h2><p>${esc(intro)}</p><p>${esc(c.matrixLimitation)} ${esc(c.allSeriesNote)}</p><p>${esc(c.dataNote())}<a href="${MATRIX_JSON_PATH}">series-matrix.json</a></p><h3>${esc(c.summaryHeading)}</h3><table><thead><tr><th scope="col">${esc(c.colsBrand)}</th><th scope="col">${esc(c.colsSeriesCount)}</th><th scope="col">${esc(c.colsFigures)}</th><th scope="col">${esc(c.colsPerSeries)}</th><th scope="col">${esc(c.colsLatestCheck)}</th></tr></thead><tbody>${summaryRows}<tr><th scope="row">Total</th><td>${totalSeries}</td><td>${totalFigures}</td><td>6–12</td><td><time datetime="${MATRIX_UPDATED}">${MATRIX_UPDATED}</time></td></tr></tbody></table><table><caption>${esc(c.allTitle)}</caption><thead><tr><th scope="col">${esc(c.colsBrand)}</th><th scope="col">${esc(c.colsSeries)}</th><th scope="col">${esc(c.colsCount)}</th><th scope="col">${esc(c.colsNames)}</th><th scope="col">${esc(c.colsSource)}</th><th scope="col">${esc(c.colsChecked)}</th></tr></thead><tbody>${detailRows}</tbody></table>${renderFaqHTML(c.faqHeading, faq)}</section>`;
  const paragraphs = [
    c.allTitle,
    intro,
    c.matrixLimitation,
    c.allSeriesNote,
    `JSON dataset: ${origin}${MATRIX_JSON_PATH}`,
    ...ordered.map(s => `${brandLabel(s.brand)} — ${s.title} (${s.names.length}): ${s.names.join(', ')} — ${origin}${route(lang, 'series/' + s.id)} (source: ${s.source}, checked: ${s.checked})`),
    ...faq.map(f => `${f.q}\n${f.a}`),
  ];
  const schemas = [
    datasetSchema({
      name: c.allTitle,
      description: intro,
      url: origin + route(lang, 'series') + '#series-master-matrix',
      origin,
      inLanguage: localeTag,
      variableMeasured: ['brand', 'seriesId', 'seriesTitle', 'regularStyleCount', 'officialFigureNames', 'officialSourceUrl', 'sourceCheckedDate'],
    }),
    faqSchema(faq),
  ];
  return {html, paragraphs, schemas};
}

export function writeSeriesMatrixDataset({write, records, origin, locales, route}) {
  const sm = summarizeBrand(records, 'smiski');
  const sa = summarizeBrand(records, 'sonny-angel');
  const payload = {
    schema: 1,
    name: 'SMISKI & Sonny Angel Verified Official Series Checklist Matrix',
    description:
      'Complete source-verified checklist matrix of official SMISKI and Sonny Angel regular series names compiled from brand product galleries, paired with pure independent-draw arithmetic formula references. Contains zero fabricated pull odds, weights, prices, release dates, or Amazon ASINs.',
    license: 'https://creativecommons.org/licenses/by/4.0/',
    publisher: origin + '/',
    documentation: origin + '/series#series-master-matrix',
    isBasedOn: origin + '/collector-assets/series-catalog.json',
    updated: MATRIX_UPDATED,
    limitations: [
      'Official gallery pages list regular figure names, not universal secret pull odds, box weights, or sealed-case ratios.',
      'Source-check dates reflect when DollScout last verified the official gallery URL, not product release dates.',
      'Independent-draw formula examples in oddsFormulaReference model loose boxes only at user-supplied package-printed N.',
    ],
    totals: {
      seriesCount: records.length,
      namedRegularFigures: records.reduce((sum, s) => sum + s.names.length, 0),
      byBrand: {
        smiski: {seriesCount: sm.seriesCount, namedRegularFigures: sm.figureCount, stylesPerSeries: sm.stylesPerSeries, latestChecked: sm.latestChecked},
        'sonny-angel': {seriesCount: sa.seriesCount, namedRegularFigures: sa.figureCount, stylesPerSeries: sa.stylesPerSeries, latestChecked: sa.latestChecked},
      },
    },
    oddsFormulaReference: {
      model: pullMath.method.atLeastOne,
      note: 'Pure arithmetic examples for common box-printed secret denominators N. NOT official SMISKI or Sonny Angel pull rates.',
      rows: buildMathRows(),
    },
    series: [...records]
      .sort((a, b) => a.brand.localeCompare(b.brand) || a.title.localeCompare(b.title))
      .map(({hash, ...s}) => ({
        id: s.id,
        brand: s.brand,
        title: s.title,
        regularStyleCount: s.names.length,
        names: s.names,
        source: s.source,
        checked: s.checked,
        modified: s.modified,
        urls: Object.fromEntries(Object.keys(locales).map(l => [l, origin + route(l, 'series/' + s.id)])),
      })),
  };
  write(MATRIX_JSON_PATH.slice(1), JSON.stringify(payload, null, 2) + '\n');
}
