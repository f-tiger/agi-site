import { crawlerMeasurement } from '../../../../tools/fleet/pages-content-policy.mjs';
import {readDepthSignals} from '../../lib/depth-signals.mjs';
import {readAiSoloSignals} from '../../lib/ai-solo-events.mjs';
import {readHomepageSignals} from '../../lib/homepage-signals.js';
import {readManjuSignals} from '../../lib/manju.mjs';
import {readQuoteSignals} from '../../lib/quote-signals.js';
// 触达聚合端点（2026-09-11，owner:「让 bpj 站点可以自我扩展…为站点构建算法的后端能力」）。
//
// 为什么要有它:站点的增长算法（下一个该补哪个付费档、广告位值多少、判定线读数）
// 此前全部依赖「会话带 Cloudflare MCP 时手写 SQL 现查」——会话没 MCP 就瞎,
// CI 里的 D1 REST 导出在舰队里从未成功过一次（tds-traffic 的 d1-snapshot 至今没落过库,
// token 缺 D1 Read）。这个端点把取数搬回 Worker:它本来就绑着 HITS,不需要任何 token。
// CI 每天 curl 一次写进 data/reach.json,构建期与雷达按文件读,第①层从此自己看得见流量。
//
// 只出聚合计数,不出任何行级数据:没有邮箱、没有 IP、没有完整 UA。
// 来源只到域名（hit.js 入库时已只存 hostname）。这是公开端点,按公开数据的标准写。
//
// ⚠️ 2026-09-17 有意推翻了本文件原来那句「没有国家分布」,理由写在这里免得下次被当成疏忽:
// 这个端点存在的全部目的是「会话没 MCP 也看得见流量」,而 09-17 这天「中国流量是不是更大」
// 这个问题**只能靠手接 MCP 查 D1 才答得出来**——四周里中国从 0 涨到最近 14 天 60 次带来源
// 真人（同窗美国 63），而 reach.json 里一个字都没有。那正是它要防的失明。
// 但原来那句顾虑是对的,所以只开到「安全的最小粒度」:
//   · 只出**站点级**国家计数,不与 path、ref、事件做任何交叉（交叉才是重识别风险所在）;
//   · **k 匿名下限 K_COUNTRY=5**,不足 5 次的国家一律并进 `other`,不单独出现。
// 这两条由 foldSmallCountries() 保证,并有零网络单测（scripts/test-reach-shape.mjs）。
//
// 口径与 scripts/traffic-truth.mjs 的真人线 A 一致:ev='' 且来源域非空 = 可归因真人;
// 无来源的直接访问不计（那是本站被扫描的主要形态）,/__ 开头的自测路径不计。
import {readCommercialTriggers} from '../../lib/commercial-triggers.js';
import {HUMAN, EVENT_ROWS, NON_LOCAL_REFERRAL, REFERRED_PAGEVIEW_DEFINITION} from '../../lib/hits-schema.js';
import {createReachCache,REACH_CACHE_VERSION} from '../../lib/reach-cache.js';
import {readConversionStages,readWorkbenchOrderCohorts} from '../../lib/conversion-stages.js';
export const K_COUNTRY = 5;

// 小于 K 的国家并进 other:一个只有 1 次访问的国家配上 28 天窗口,在公开端点上离
// 「可指认某个人」太近。返回值按计数降序,other 恒定排在最后（它不是一个国家）。
export function foldSmallCountries(rows, k = K_COUNTRY) {
  const kept = [];
  let other = 0;
  for (const r of rows || []) {
    const cc = String((r && r.country) || '').trim().toUpperCase();
    const n = Number((r && r.n) || 0);
    if (!n) continue;
    if (cc && /^[A-Z]{2}$/.test(cc) && n >= k) kept.push({ country: cc, n });
    else other += n;                      // 含空国家码与所有 <k 的
  }
  kept.sort((a, b) => b.n - a.n);
  if (other) kept.push({ country: 'other', n: other });
  return kept;
}

const json = (o, status = 200) => new Response(JSON.stringify(o), {
  status,
  headers: {
    'Content-Type': 'application/json; charset=utf-8',
    'Access-Control-Allow-Origin': '*',
    // 浏览器侧缓存。服务端那一层在 lib/reach-cache.js——只靠这个头挡不住重复取数(2026-09-26 的 D1 额度事故),
    // Cloudflare 不缓存 Pages Functions 的响应。
    'Cache-Control': 'public, max-age=3600',
  },
});

const CANONICAL_REACH_DAYS = [7, 14, 28, 30, 90];
export function reachDays(url) {
  const raw = parseInt(new URL(url).searchParams.get('days') || '28', 10);
  if (!Number.isFinite(raw)) return 28;
  if (raw <= 7) return 7;
  if (raw >= 90) return 90;
  return CANONICAL_REACH_DAYS.reduce((best, cur) =>
    Math.abs(cur - raw) < Math.abs(best - raw) ? cur : best, 28);
}

const reachCache = createReachCache({cachePath:`/__bpj-cache/reach/${REACH_CACHE_VERSION}.5`});

export async function onRequestGet(ctx) {
  const { request, env } = ctx;
  if (!env.HITS) return json({ ok: false, code: 'no_db' }, 503);
  const days = reachDays(request.url);
  return reachCache(ctx, days, () => computeReach(env, days));
}

// 真人线 A 的公共谓词 HUMAN 在 lib/hits-schema.js:它的前三项必须与 hits_referred 部分索引逐字相同,
// 否则 SQLite 不用那个索引、退回整表扫描。ref 已是 hostname;自家域在 hit.js 入库时就清空了,谓词里再挡一次。
export async function computeReach(env, days) {
  const now = Date.now();
  const since = new Date(now - days * 86400000).toISOString().slice(0, 10);
  const today = new Date(now).toISOString().slice(0, 10);
  const endSeconds = Date.parse(today) / 1000;
  try {
    const q = (sql, ...params) => env.HITS.prepare(sql).bind(...params).all().then((r) => (r && r.results) || []);
    const [total, paths, referrers, aiRefs, events, subsNew, subsAll, adsRows, countryRows, subsByStatus, checkoutByState, web3Rows, watchRows, wbOrderRows, videoOrders, proofkitOrders, claimRows, attRows, workbenchOrders] = await Promise.all([
      q(`SELECT count(*) n, count(*) FILTER (WHERE d < ? AND ${NON_LOCAL_REFERRAL}) complete_referred
        FROM hits WHERE d >= ? AND ${HUMAN}`, today, since),
      q(`SELECT path, count(*) n FROM hits WHERE d >= ? AND ${HUMAN} GROUP BY path ORDER BY n DESC, path LIMIT 400`, since),
      q(`SELECT ref, count(*) n FROM hits WHERE d >= ? AND ${HUMAN} GROUP BY ref ORDER BY n DESC, ref LIMIT 30`, since),
      // AI 助手引流:雷达里「AI 引用第一次转化为点击」那条信号的数据源（原来指向一个从未存在的快照文件）
      q(`SELECT ref, path, count(*) n FROM hits WHERE d >= ? AND ${HUMAN} AND (ref LIKE '%chatgpt.com%' OR ref LIKE '%openai.com%' OR ref LIKE '%perplexity.ai%' OR ref LIKE '%claude.ai%' OR ref LIKE '%gemini.google%' OR ref LIKE '%copilot.microsoft%' OR ref LIKE '%you.com%' OR ref LIKE '%phind.com%' OR ref LIKE '%kagi.com%' OR ref = 'meta.ai' OR ref LIKE '%.meta.ai' OR ref IN ('doubao.com', 'www.doubao.com', 'yuanbao.tencent.com', 'kimi.moonshot.cn', 'kimi.ai', 'www.kimi.com', 'chat.deepseek.com', 'deepseek.com')) GROUP BY ref, path ORDER BY n DESC, ref, path LIMIT 40`, since),
      // 事件计数:手势/转化/广告/作业包全部按 ev 聚合。剔 CI 自测路径与 CI 语言标记。
      q(`SELECT ev, count(*) n FROM hits WHERE d >= ? AND ${EVENT_ROWS} AND ev NOT IN ('bot','bot_spoofed','bot_maybe_probe','api') AND path NOT LIKE '/\\_\\_%' ESCAPE '\\' AND lang != 'ci' GROUP BY +ev ORDER BY n DESC, ev`, since),
      // 厂商投稿:只出数量。表可能尚不存在（首次投稿时才建）——失败按 0 计,不让整个端点陪葬。
      q("SELECT count(*) n FROM submissions WHERE status = 'new' AND name NOT LIKE '\\_\\_ci%' ESCAPE '\\'").catch(() => [{ n: null }]),
      q("SELECT count(*) n FROM submissions WHERE name NOT LIKE '\\_\\_ci%' ESCAPE '\\'").catch(() => [{ n: null }]),
      q('SELECT status, count(*) n FROM ads GROUP BY status').catch(() => []),
      // 市场面:只按国家计数,**不与 path / ref / 事件交叉**,并在下面过 k 匿名下限。
      // 有它之前,「中国流量是不是更大」这种问题只有手接 MCP 查 D1 才答得出来。
      q(`SELECT country, count(*) n FROM hits WHERE d >= ? AND ${HUMAN} GROUP BY country ORDER BY n DESC, country`, since),
      // 钱线(2026-09-21 舰队钱线仪表盘,读侧 tools/fleet/money_line.py):订阅按状态、广告收银台按状态、
      // 钱包轨订单数、免费额度告警订阅数、会员订单按状态。全部只出计数;表可能不存在,失败按 null。
      q('SELECT status, count(*) n FROM subs GROUP BY status').catch(() => []),
      q('SELECT state, count(*) n FROM bpj_ad_checkout GROUP BY state').catch(() => []),
      q('SELECT count(*) n FROM bpj_ad_web3').catch(() => [{ n: null }]),
      q('SELECT count(*) n FROM watches').catch(() => [{ n: null }]),
      q('SELECT state, count(*) n FROM wb_orders GROUP BY state').catch(() => []),
      q("SELECT o.state, count(*) n FROM wb_orders o JOIN wb_order_sources s ON s.order_id=o.id WHERE s.product='bpj-video-variants' AND o.created>=? GROUP BY o.state",Math.floor(Date.parse(since)/1000)).catch(() => null),
      q(`SELECT state, count(*) n,
          count(*) FILTER (WHERE bucket='pending') pending,
          count(*) FILTER (WHERE bucket='expired') expired,
          count(*) FILTER (WHERE bucket='paid') paid
        FROM (SELECT o.state,
          CASE WHEN o.created >= ? OR o.state NOT IN ('pending','paid') THEN NULL
               WHEN o.state='paid' AND o.paid_at < ? THEN 'paid'
               WHEN o.expires < ? THEN 'expired' ELSE 'pending' END bucket
          FROM wb_orders o JOIN wb_order_sources s ON s.order_id=o.id
          WHERE s.product='bpj-testimonial-kit' AND o.created>=?) GROUP BY state`,
        endSeconds,endSeconds,endSeconds,Date.parse(since)/1000).catch(() => null),
      // 厂商认领层(2026-09-26,functions/api/claim.js):已验证认领数与排队中的厂商更正数,判定线 bpj-claim-* 的读数源。
      // 两张表首次认领时才建,按 slug 一行,极小;表不存在按 null 计。
      q("SELECT count(*) n FROM claims WHERE last_result = 'ok'").catch(() => [{ n: null }]),
      q("SELECT count(*) n FROM attestations WHERE status = 'queued'").catch(() => [{ n: null }]),
      readWorkbenchOrderCohorts(env.HITS, since, today),
    ]);
    const ads = {};
    for (const r of adsRows) ads[String(r.status || '')] = r.n;
    const proofkitComplete = proofkitOrders?.reduce((counts,row)=>({
      pending:counts.pending+row.pending, expired:counts.expired+row.expired, paid:counts.paid+row.paid,
    }),{pending:0,expired:0,paid:0}) ?? null;
    const [commercial, conversionStages, quoteSignals, homepageSignals, manjuSignals, depthSignals, aiSoloSignals] = await Promise.all([
      readCommercialTriggers(env.HITS, since),
      readConversionStages(env.HITS, days, now),
      readQuoteSignals(env.HITS, since),
      readHomepageSignals(env.HITS, since, today),
      readManjuSignals(env.HITS, since),
      readDepthSignals(env.HITS, since, today),
      readAiSoloSignals(env.HITS, since),
    ]);
    return json({
      ok: true,
      generated: new Date().toISOString(),
      window_days: days, since, until: today,
      definition: "ev='' AND ref != '' — client-reported external-referrer page-view events; not verified humans, unique visitors, search-engine clicks or conversions. Direct/no-referrer visits and /__ self-test paths excluded. Historical rows can contain automated visits or repeated loads; no row-level data.",
      crawler_measurement: crawlerMeasurement,
      measurement_note: 'Legacy humans_referred and the path/referrer/country breakdowns include the current partial UTC day and may include historical local test referrers. For date-aligned comparison use referred_pageviews_complete_utc. GSC uses a different reporting time zone and settled-date window.',
      humans_referred: (total[0] && total[0].n) || 0,
      referred_pageviews_complete_utc: {
        count: total[0]?.complete_referred ?? null,
        window: { start: since, end_exclusive: today, complete_days: days, date_basis: 'UTC' },
        definition: REFERRED_PAGEVIEW_DEFINITION,
      },
      paths, referrers, ai_referrals: aiRefs,
      events: Object.fromEntries(events.map((r) => [r.ev, r.n])),
      submissions: { new: subsNew[0] ? subsNew[0].n : null, total: subsAll[0] ? subsAll[0].n : null },
      ads,
      commercial_triggers: commercial,
      conversion_stages: conversionStages,
      quote_signals: quoteSignals,
      homepage_signals: homepageSignals,
      manju_signals: manjuSignals,
      depth_signals: depthSignals,
      ai_solo_signals: aiSoloSignals,
      // 有一块没读出来(09-26 额度边缘时实见:主查询成功、商业触发那条被拒)就标 partial,
      // lib/reach-cache.js 不缓存它——否则缺一块的结果会被原样挂一小时。
      ...(commercial.ok === false || !conversionStages.ok || !quoteSignals.ok || !homepageSignals.ok || !aiSoloSignals.ok || !depthSignals.ok || workbenchOrders === null || proofkitComplete === null ? { partial: true } : {}),
      money: {
        days,
        subs_by_status: Object.fromEntries(subsByStatus.map((r) => [String(r.status || ''), r.n])),
        ads_by_status: ads,
        ad_checkout_by_state: Object.fromEntries(checkoutByState.map((r) => [String(r.state || ''), r.n])),
        ad_web3_orders: web3Rows[0] ? web3Rows[0].n : null,
        watches: watchRows[0] ? watchRows[0].n : null,
        member_orders_by_state: Object.fromEntries(wbOrderRows.map((r) => [String(r.state || ''), r.n])),
        proofkit_orders_by_state: proofkitOrders===null?null:Object.fromEntries(proofkitOrders.map(r=>[String(r.state||''),r.n])),
        proofkit_order_definition:'BPJ membership orders first attributed to the customer quote studio; states are not export counts or profit. Other membership tools and older orders excluded; failed query is null.',
        proofkit_orders_complete_utc: {window:conversionStages.window, by_state:proofkitComplete,
          definition:'First-source ProofKit membership orders created in the stated UTC window, with payment and expiry classified at the window end. Each order counts once. Package generation and profit require separate records.'},
        video_orders_by_state: videoOrders===null?null:Object.fromEntries(videoOrders.map(r=>[String(r.state||''),r.n])),
        video_order_definition: 'Orders first created from the video membership entry within this window; paid means confirmed payment, not profit or causal attribution.',
        proposal_deck_orders_by_state: workbenchOrders?.proposalDeck ?? null,
        proposal_deck_order_window: conversionStages.window,
        proposal_deck_order_definition: 'Membership orders first attributed to ProposalDeck and created during this complete UTC window, classified at its exclusive end. Paid means a confirmed payment recorded by then. Each order is counted once. Buyer, cloud delivery and profit metrics require separate records. A failed read is null.',
        trade_workbench_orders_complete_utc: {window:conversionStages.window, by_state:workbenchOrders?.tradeWorkbench ?? null,
          definition:'Membership orders first attributed to the trade workbench and created in this complete UTC window, classified at its exclusive end. Paid means a confirmed payment recorded by then. Orders count once. A failed read is null.'},
        scope_note: 'Inventory/state counts are lifetime unless a metric explicitly says window; go_28d and biz_28d retain legacy names and use the requested window. Video-order states are windowed. These are not an attributed acquisition funnel.',
        submissions_total: subsAll[0] ? subsAll[0].n : null,
        go_28d: (events.find((r) => r.ev === 'go') || {}).n || 0,
        biz_28d: (events.find((r) => r.ev === 'biz') || {}).n || 0,
        claims_verified: claimRows[0] ? claimRows[0].n : null,
        attestations_queued: attRows[0] ? attRows[0].n : null,
      },
      countries: foldSmallCountries(countryRows),
      country_floor: K_COUNTRY,
    });
  } catch (e) {
    return json({ ok: false, code: 'query_failed' }, 500);
  }
}
