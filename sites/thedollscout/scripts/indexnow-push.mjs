/* IndexNow push — the non-Google discovery lane, made active.

   Why this exists (2026-08-25, owner: "有没有其他办法，你突破思考执行"):
   the site's three structural blocks (SafeSearch on product queries, AI
   assistants refusing product recs, domain age) all bite hardest on GOOGLE.
   The engines behind IndexNow — Bing, Yandex, Naver, Seznam — are exactly
   the lane where those blocks are weakest: Yandex is already this site's
   most frequent crawler (34 hits/28d, D1 'bot' line) and applies the laxest
   adult filtering; Naver serves the South Korea importing page's audience.
   The key file (0252657e77641154c50b39045dc829f8.txt) has been served at the
   site root since launch — there was simply no push mechanism. This is it.

   Protocol: one POST to api.indexnow.org fans out to all participating
   engines. Politeness: MODE=delta (default) submits only URLs whose sitemap
   <lastmod> is within the last N days (default 8 — a weekly schedule plus
   slack); MODE=all submits the full sitemap exactly once for the initial
   registration, meant for a manual workflow_dispatch.

   No secrets involved: the IndexNow key is public by design (it is served
   as a plain file on the site root).                                    */

import { existsSync, readFileSync } from "node:fs";

const KEY = readFileSync("scripts/indexnow-key.txt", "utf8").trim();
if (!/^[a-f0-9]{32,}$/i.test(KEY)) {
  console.error("::error::indexnow: malformed public key in scripts/indexnow-key.txt");
  process.exit(1);
}

const HOST = "thedollscout.com";
const ORIGIN = `https://${HOST}`;
const MODE = (process.env.MODE || "delta").toLowerCase();
const WINDOW_DAYS = Math.max(1, parseInt(process.env.WINDOW_DAYS || "8", 10) || 8);

const MACHINE_SURFACES = [
  { file: "llms.txt", url: `${ORIGIN}/llms.txt` },
  { file: "llms-full.txt", url: `${ORIGIN}/llms-full.txt` },
  { file: "feed.xml", url: `${ORIGIN}/feed.xml` },
  { file: ".well-known/agent-card.json", url: `${ORIGIN}/.well-known/agent-card.json` },
  { file: "SKILL.md", url: `${ORIGIN}/SKILL.md` },
  { file: "leaderboard/pull-odds.html", url: `${ORIGIN}/leaderboard/pull-odds` },
];

const xml = readFileSync("sitemap.xml", "utf8");
const entries = [...xml.matchAll(/<url>\s*<loc>([^<]+)<\/loc>(?:\s*<lastmod>([^<]+)<\/lastmod>)?/g)]
  .map((m) => ({ loc: m[1].trim(), lastmod: (m[2] || "").trim() }));

if (!entries.length) {
  console.error("::error::indexnow: sitemap.xml contains 0 <url> entries");
  process.exit(1);
}

let rawUrls;
if (MODE === "all") {
  rawUrls = [
    ...entries.map((e) => e.loc),
    ...MACHINE_SURFACES.filter((s) => existsSync(s.file)).map((s) => s.url),
  ];
} else {
  const cutoff = new Date(Date.now() - WINDOW_DAYS * 864e5);
  rawUrls = entries.filter((e) => e.lastmod && new Date(e.lastmod) >= cutoff).map((e) => e.loc);
  if (rawUrls.length) {
    for (const s of MACHINE_SURFACES) {
      if (existsSync(s.file)) rawUrls.push(s.url);
    }
  }
}

const urls = [...new Set(rawUrls.filter((u) => {
  try {
    return new URL(u).origin === ORIGIN;
  } catch {
    return false;
  }
}))];

if (!urls.length) {
  if (MODE === "all") {
    console.error("::error::indexnow: MODE=all resolved 0 valid URLs for " + ORIGIN);
    process.exit(1);
  }
  console.log(`indexnow: delta found no URL with a lastmod inside ${WINDOW_DAYS} days.`);
  console.log("::warning::indexnow: delta submitted 0 URLs. Check sitemap.xml <lastmod> dates or run MODE=all.");
  process.exit(0);
}

const keyLocation = `${ORIGIN}/${KEY}.txt`;
const keyRes = await fetch(keyLocation, {
  headers: { "x-probe": "indexnow-check" },
  signal: AbortSignal.timeout(20000),
});
if (keyRes.status !== 200 || (await keyRes.text()).trim() !== KEY) {
  console.error(`::error::indexnow: live key file verification failed at ${keyLocation} (HTTP ${keyRes.status})`);
  process.exit(1);
}

for (let i = 0; i < urls.length; i += 10000) {
  const batch = urls.slice(i, i + 10000);
  const body = {
    host: HOST,
    key: KEY,
    keyLocation,
    urlList: batch,
  };
  const r = await fetch("https://api.indexnow.org/indexnow", {
    method: "POST",
    headers: { "Content-Type": "application/json; charset=utf-8" },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(30000),
  });
  console.log(`indexnow: submitted ${batch.length} URL(s) (${MODE}) → HTTP ${r.status}`);
  if (r.status !== 200 && r.status !== 202) {
    console.error(await r.text().catch(() => ""));
    process.exit(1);
  }
}
