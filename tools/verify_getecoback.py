#!/usr/bin/env python3
"""v3 Red-Line Automated Verification Gate for sites/getecoback/ (stdlib only).

Asserts 100% pass across:
  1. Zero self-hosted CBAM / EUDR / Chinese industrial compliance files or references,
     while Plan C Art. 41 DealerSupplierCheckBanner & /v/ B2B funnel stay intact.
  2. Zero visible/structural DOM nodes dangling outside </footer>, zero 'Auf YouTube ansehen'
     outbound escape links, and zero internal dead links.
  3. Zero German UWG § 5 high-risk words ('Testsieger', 'Bester'), zero hardcoded static
     product € prices, and zero fabricated star ratings.
  4. 100% Amazon.de link compliance: 0 /out/ cloaking, 100% tag=getecoback-21,
     100% rel="sponsored nofollow noopener", 0 noreferrer anywhere, 100% data-slot + data-slug,
     and 0 broad category /s?k= bare searches (100% /dp/B0... or Brand+ExactSKU).
  5. Zero-storage & D1 read-budget safety on new/modified runtime assets (0 Web Storage /
     Cookie writes, 0 Set-Cookie, 0 SELECT in POST /_t, trendCompute GROUP BY +name preserved).
  6. Strict fleet isolation: 0 changes in baipiaoji, thedollscout, or any MCP Server code.
"""
from __future__ import annotations

from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
from urllib.parse import parse_qs, unquote, urlsplit

REPO_ROOT = Path(__file__).resolve().parents[1]
ECO_ROOT = REPO_ROOT / "sites" / "getecoback"
SITE = ECO_ROOT / "site"
WINTER_JSON = ECO_ROOT / "data" / "winter-products-de.json"
WORKER_JS = ECO_ROOT / "src" / "worker.js"
WINTER_CRO_JS = SITE / "assets" / "winter-cro.js"

TAG = "getecoback-21"
CJK_RE = re.compile(r"[\u4e00-\u9fff]")

KNOWN_BRAND_TOKENS = {
    "aeg", "adler", "austrotherm", "avm", "bauknecht", "beurer", "bosch", "braun",
    "brennenstuhl", "brita", "britax", "campingaz", "catit", "ceresit", "clima", "comfee",
    "danfoss", "de'longhi", "delonghi", "deconovo", "dometic", "domo", "dreame",
    "eurom", "floracord", "fritz", "gauder", "govee", "hansgrohe", "heitmann",
    "heyner", "hindermann", "homematic", "hoomee", "kaercher", "kärcher", "kasa",
    "klarstein", "koenighaus", "könighaus", "konstsmide", "leifheit", "levoit",
    "lichtblick", "liqui", "meaco", "meacodry", "meacofan", "mellerud", "midea",
    "miele", "mi-heat", "miody", "ninja", "philips", "pingi", "pro", "remko", "roborock",
    "roehm", "röhm", "rothenberger", "rowenta", "ruffwear", "sauermann",
    "schmidbauer", "schneider", "severin", "siemens", "songmics", "stabila", "stadler",
    "stiebel", "suntec", "swirl", "switchbot", "tado", "tapo", "tefal", "temppro", "tesa",
    "tesamoll", "tfa", "thermopro", "tineco", "tp-link", "trixie", "trotec",
    "velux", "wenko", "westinghouse", "3m",
}

KNOWN_WORKER_ROUTES = {
    "/_t", "/api/ev", "/api/heat", "/api/feuchte", "/api/strom", "/api/top",
    "/api/trend", "/api/pulse", "/api/geo", "/api/mcp-tools", "/api/video-growth",
    "/api/meter-referral", "/api/distribution-growth", "/api/verified-ecoback-brands",
    "/api/v1/openapi.json", "/api/v1/tools", "/api/v1/calculate", "/.well-known/openapi.json",
    "/mcp", "/mcp/v1", "/mcp/curated", "/auth/account", "/go", "/go-youtube", "/go-tiktok",
    "/winter", "/entfeuchter", "/luftentfeuchter", "/keller-feucht",
    "/thermostat-check", "/waesche-kosten", "/fenster-tiktok", "/keller-tiktok",
}

DIR_INDEXES = {"/", "/en/", "/it/", "/agents/trade/", "/v/"}


class AnchorAndMetaParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.anchors: list[tuple[dict[str, str], str]] = []
        self._cur_a: dict[str, str] | None = None
        self._cur_a_text: list[str] = []
        self.metas: list[dict[str, str]] = []
        self.title_parts: list[str] = []
        self._in_title = False
        self._skip_depth = 0
        self.visible_chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        ad = {k.lower(): (v if v is not None else "") for k, v in attrs}
        if t in ("script", "style"):
            self._skip_depth += 1
        elif t == "title":
            self._in_title = True
        elif t == "meta":
            self.metas.append(ad)
        elif t == "a":
            self._cur_a = ad
            self._cur_a_text = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("script", "style") and self._skip_depth > 0:
            self._skip_depth -= 1
        elif t == "title":
            self._in_title = False
        elif t == "a" and self._cur_a is not None:
            self.anchors.append((self._cur_a, "".join(self._cur_a_text).strip()))
            self._cur_a = None
            self._cur_a_text = []

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
        if self._cur_a is not None:
            self._cur_a_text.append(data)
        if self._skip_depth == 0:
            self.visible_chunks.append(data)


def resolve_internal_target(path_str: str) -> bool:
    clean = unquote(path_str).split("?", 1)[0].split("#", 1)[0]
    if not clean or clean in KNOWN_WORKER_ROUTES or clean in DIR_INDEXES:
        return True
    if re.fullmatch(r"/(?:(?:en|it)/)?(?:workbench(?:/(?:billlens|appliancepayback|homeenergy-log))?|members)(?:\.html)?", clean):
        return True
    if clean.startswith("/auth/"):
        return True
    if clean + "/" in DIR_INDEXES:
        return (SITE / clean.lstrip("/") / "index.html").is_file()
    candidate = SITE / clean.lstrip("/")
    if candidate.is_file():
        return True
    if clean.endswith("/"):
        if (SITE / (clean.rstrip("/").lstrip("/") + ".html")).is_file():
            return True
        if (candidate / "index.html").is_file():
            return True
    elif "." not in Path(clean).name:
        if (SITE / (clean.lstrip("/") + ".html")).is_file():
            return True
        if (SITE / "guide" / (clean.lstrip("/") + ".html")).is_file():
            return True
    # Root short guide slug -> /guide/<slug>.html 301 supported by worker.js
    m_root = re.fullmatch(r"/([a-z0-9-]+)\.html", clean)
    if m_root and (SITE / "guide" / f"{m_root.group(1)}.html").is_file():
        return True
    return False


def main() -> int:
    errors: list[str] = []

    # --- 1. Self-hosted CBAM / EUDR / Chinese industrial compliance check ---
    for p in sorted(SITE.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(SITE).as_posix()
        if any(tok in rel.lower() for tok in ("cbam", "eudr", "eu-evidence", "agents/compliance")) or rel.startswith("zh/"):
            errors.append(f"[CBAM/EUDR residue] physical file still exists: site/{rel}")
        if p.suffix in {".html", ".md", ".txt", ".xml"}:
            txt = p.read_text(encoding="utf-8", errors="replace")
            if not rel.startswith("workbench-assets/") and CJK_RE.search(txt):
                errors.append(f"[CJK residue] Chinese characters found in site/{rel}")
            if re.search(r"cbam-supplier-data|eudr-geolocation-evidence|/zh/agents/|/agents/compliance\.html", txt, re.I):
                errors.append(f"[Dead compliance link] site/{rel} still references retired CBAM/EUDR/compliance route")

    # --- 2. 25 Winter SKUs & Plan C + /v/ dual-funnel checks ---
    winter_items = json.loads(WINTER_JSON.read_text(encoding="utf-8"))
    if len(winter_items) != 25:
        errors.append(f"[Winter SKUs] expected 25 items in winter-products-de.json, got {len(winter_items)}")
    acc_cnt = sum(1 for x in winter_items if x.get("tier") == "accessory")
    com_cnt = sum(1 for x in winter_items if x.get("tier") == "commission")
    if (acc_cnt, com_cnt) != (7, 18):
        errors.append(f"[Winter SKUs] expected 7 accessories + 18 commission items, got {acc_cnt} + {com_cnt}")

    v_page = SITE / "v" / "index.html"
    if not v_page.is_file():
        errors.append("[/v/ hub] sites/getecoback/site/v/index.html is missing")
    else:
        v_txt = v_page.read_text(encoding="utf-8")
        if v_txt.count("utm_source=shorts_bio&amp;utm_medium=short_video&amp;utm_campaign=b2c_winter") < 4 and v_txt.count("utm_source=shorts_bio&utm_medium=short_video&utm_campaign=b2c_winter") < 4:
            errors.append("[/v/ hub] missing 4 B2C winter calculator buttons with shorts_bio UTM params")
        if "Für Händler &amp; Importeure — EU-BatterieVO Art. 41 Lieferanten-Check" not in v_txt and "Für Händler & Importeure — EU-BatterieVO Art. 41 Lieferanten-Check" not in v_txt:
            errors.append("[/v/ hub] missing bottom B2B Art. 41 dealer card heading")
        if "https://siteready.agiscorecard.com/de/lieferanten-batteriepass-check" not in v_txt or "PLAN_C_IMPORTER" not in v_txt:
            errors.append("[/v/ hub] missing siteready Art. 41 cross-domain link or PLAN_C_IMPORTER attribution")

    banner_tsx = ECO_ROOT / "components" / "DealerSupplierCheckBanner.tsx"
    if not banner_tsx.is_file():
        errors.append("[Plan C] components/DealerSupplierCheckBanner.tsx missing")

    # --- 3. Full HTML scan across site/**/*.html ---
    total_html = 0
    amz_de_total = 0
    amz_de_dp = 0
    amz_de_exact_s = 0
    plan_c_mounted_pages = 0
    kurz_auswahl_pages = 0
    winter_bridge_pages = 0

    price_slot_re = re.compile(
        r'<(?:div|span|td|p|strong)\b[^>]*class=["\'][^"\']*\b(?:pr|price|preis)\b[^"\']*["\'][^>]*>(?:(?!</(?:div|span|td|p|strong)>).)*(?:€|&euro;|EUR)',
        re.I | re.S,
    )
    hardcoded_offer_price_re = re.compile(
        r"(?:\bab|\bca\.|Preis:|UVP:?)\s*\d[\d.,]*(?:\s*[–-]\s*\d[\d.,]*)?\s*(?:€|&euro;|EUR)\b",
        re.I,
    )
    stars_re = re.compile(r"[★☆]{2,}|\b[45],[0-9]\s*(?:von\s*5\s*)?Sterne", re.I)

    for html_file in sorted(SITE.rglob("*.html")):
        total_html += 1
        rel = html_file.relative_to(SITE).as_posix()
        raw = html_file.read_text(encoding="utf-8")

        if 'id="ecoback-b2b-art41-supplier-check"' in raw:
            plan_c_mounted_pages += 1
        if 'class="eb-kurz-auswahl"' in raw:
            kurz_auswahl_pages += 1
        if 'class="eb-winter-bridge"' in raw:
            winter_bridge_pages += 1

        # 3a. DOM outside </footer> check
        if rel not in ("404.html", "analytics-assets/frame.html") and not rel.startswith("widgets/"):
            f_idx = raw.lower().rfind("</footer>")
            if f_idx == -1:
                errors.append(f"[Missing </footer>] site/{rel} has no </footer>")
            else:
                tail = raw[f_idx + len("</footer>") :]
                rem = re.sub(r"<!--.*?-->", "", tail, flags=re.S)
                rem = re.sub(r"<script\b[^>]*>.*?</script>", "", rem, flags=re.S | re.I)
                rem = re.sub(r"</?(?:body|html)\b[^>]*>", "", rem, flags=re.I).strip()
                if rem:
                    errors.append(f"[Misplaced DOM after </footer>] site/{rel}: {rem[:120]!r}")

        # 3b. Auf YouTube ansehen check
        if re.search(r"Auf\s+YouTube\s+ansehen", raw, re.I):
            errors.append(f"[YouTube leak] 'Auf YouTube ansehen' found in site/{rel}")

        # 3c. /out/ cloaked link check
        if re.search(r'href=["\']/out/', raw, re.I):
            errors.append(f"[Cloaked /out/ link] found in site/{rel}")

        # 3d. Hardcoded product price slot check
        if price_slot_re.search(raw):
            errors.append(f"[Hardcoded price slot] site/{rel} contains € inside .pr/.price element")

        parser = AnchorAndMetaParser()
        parser.feed(raw)
        visible_text = " ".join(parser.visible_chunks)
        title_text = "".join(parser.title_parts)
        meta_texts = " ".join(
            m.get("content", "")
            for m in parser.metas
            if m.get("name", "") in ("description", "twitter:title", "twitter:description")
            or m.get("property", "") in ("og:title", "og:description")
        )
        combined_copy = f"{title_text} {meta_texts} {visible_text}"

        # 3e. UWG § 5 Testsieger / Bester & star rating checks
        if re.search(r"\bTestsieger\w*", combined_copy, re.I):
            errors.append(f"[UWG Testsieger] site/{rel} contains 'Testsieger'")
        if re.search(r"\bBester\b", combined_copy, re.I):
            errors.append(f"[UWG Bester] site/{rel} contains 'Bester'")
        if hardcoded_offer_price_re.search(visible_text):
            errors.append(f"[Hardcoded € price] site/{rel} contains ab/ca./Preis/UVP € string")
        if stars_re.search(visible_text):
            errors.append(f"[Fake star rating] site/{rel} contains star rating text")

        # 3f. Anchor checks (noreferrer, dead internal links, Amazon.de compliance)
        for attrs, _atext in parser.anchors:
            href = unescape(attrs.get("href", "")).strip()
            rel_attr = attrs.get("rel", "")
            rel_tokens = {t.lower() for t in rel_attr.split()}

            if "noreferrer" in rel_tokens:
                errors.append(f"[noreferrer forbidden] site/{rel} anchor to {href!r} carries noreferrer")

            if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
                continue

            u = urlsplit(href)
            if not u.scheme and href.startswith("/"):
                if not resolve_internal_target(u.path):
                    errors.append(f"[Dead internal link] site/{rel} -> {href}")
            elif u.hostname in ("getecoback.com", "www.getecoback.com"):
                if not resolve_internal_target(u.path or "/"):
                    errors.append(f"[Dead internal link] site/{rel} -> {href}")

            if u.hostname and u.hostname.lower() in ("amazon.de", "www.amazon.de"):
                amz_de_total += 1
                qs = parse_qs(u.query)
                if qs.get("tag") != [TAG]:
                    errors.append(f"[Amazon tag mismatch] site/{rel} -> {href} (tag={qs.get('tag')})")
                if not {"sponsored", "nofollow", "noopener"}.issubset(rel_tokens):
                    errors.append(f"[Amazon rel missing tokens] site/{rel} -> {href} has rel={rel_attr!r}")
                if attrs.get("data-affiliate-event") != "affiliate_outbound_click":
                    errors.append(f"[Amazon data-affiliate-event missing] site/{rel} -> {href}")
                if attrs.get("data-slot") not in ("hero", "calc", "card", "inline"):
                    errors.append(f"[Amazon data-slot invalid] site/{rel} -> {href} slot={attrs.get('data-slot')!r}")
                if not attrs.get("data-slug"):
                    errors.append(f"[Amazon data-slug missing] site/{rel} -> {href}")

                if u.path.startswith("/gp/help/"):
                    continue
                if re.fullmatch(r"/dp/B0[A-Z0-9]{8}/?", u.path):
                    amz_de_dp += 1
                elif u.path == "/s":
                    k_val = (qs.get("k") or [""])[0].strip()
                    toks = [re.sub(r"[^a-z0-9äöüß'-]", "", t.casefold()) for t in k_val.split()]
                    if len(toks) < 2 or not any(t in KNOWN_BRAND_TOKENS for t in toks):
                        errors.append(f"[Broad /s?k= search] site/{rel} -> k={k_val!r} ({href})")
                    else:
                        amz_de_exact_s += 1
                else:
                    errors.append(f"[Non-standard amazon.de path] site/{rel} -> {href}")

    # --- 4. Zero-Storage, Pure Edge, AgentReady & D1 Budget Assertions ---
    forbidden_storage_re = re.compile(r"\b(?:localStorage|sessionStorage|indexedDB)\b|document\.cookie")
    forbidden_import_re = re.compile(r"""(?:from\s+|require\(\s*)['"](?:playwright|sharp|node:dns)['"]""")
    zero_storage_files = [WINTER_CRO_JS, WORKER_JS, SITE / "v" / "index.html"]
    home_router_js = SITE / "assets" / "winter-home-router.js"
    if home_router_js.is_file():
        zero_storage_files.append(home_router_js)
    for js_file in zero_storage_files:
        txt = js_file.read_text(encoding="utf-8")
        if forbidden_storage_re.search(txt):
            errors.append(f"[Zero-Storage violation] {js_file.relative_to(REPO_ROOT)} touches Web Storage or document.cookie")
        if re.search(r"Set-Cookie", txt, re.I):
            errors.append(f"[Zero-Cookie violation] {js_file.relative_to(REPO_ROOT)} references Set-Cookie")
        if forbidden_import_re.search(txt):
            errors.append(f"[Edge purity violation] {js_file.relative_to(REPO_ROOT)} imports forbidden runtime module")

    ai_catalog_path = SITE / ".well-known" / "ai-catalog.json"
    if not ai_catalog_path.is_file():
        errors.append("[AgentReady] site/.well-known/ai-catalog.json is missing")
    else:
        ai_cat_txt = ai_catalog_path.read_text(encoding="utf-8")
        try:
            ai_cat = json.loads(ai_cat_txt)
            if ai_cat.get("commercial_links_in_machine_surfaces") is not False:
                errors.append("[AgentReady] ai-catalog.json must assert commercial_links_in_machine_surfaces: false")
            if not ai_cat.get("mcp", {}).get("profiles", {}).get("curated", {}).get("url"):
                errors.append("[AgentReady] ai-catalog.json missing curated MCP profile URL")
        except Exception as exc:
            errors.append(f"[AgentReady] ai-catalog.json invalid JSON: {exc}")
        if re.search(r"amazon\.|amzn\.|tag=getecoback-21", ai_cat_txt, re.I):
            errors.append("[AgentReady] ai-catalog.json must never contain affiliate links")

    skill_md_path = SITE / "SKILL.md"
    if not skill_md_path.is_file():
        errors.append("[AgentReady] site/SKILL.md is missing")
    else:
        skill_txt = skill_md_path.read_text(encoding="utf-8")
        if re.search(r"amazon\.|amzn\.|tag=getecoback-21", skill_txt, re.I):
            errors.append("[AgentReady] site/SKILL.md must never contain affiliate links")

    worker_txt = WORKER_JS.read_text(encoding="utf-8")
    if "GROUP BY +name ORDER BY n7 DESC LIMIT 30" not in worker_txt:
        errors.append("[D1 budget] worker.js lost c9396c0 'GROUP BY +name' index optimization in trendCompute")
    beacon_fn_m = re.search(r"async function handleAffiliateBeacon\(.*?\n\}", worker_txt, re.S)
    if not beacon_fn_m:
        errors.append("[/_t beacon] handleAffiliateBeacon missing in worker.js")
    else:
        bfn = beacon_fn_m.group(0)
        if re.search(r"\bSELECT\b|\bALTER\s+TABLE\b", bfn, re.I):
            errors.append("[D1 budget] handleAffiliateBeacon must execute 0 SELECT and 0 ALTER TABLE statements")
        if re.search(r"cf-connecting-ip|x-forwarded-for", bfn, re.I):
            errors.append("[DSGVO] handleAffiliateBeacon must never read client IP headers")

    # Execute Worker runtime smoke test for POST /_t (human vs SafeLinks/Bot) and 410 routes
    node_smoke = f"""
import worker from {json.dumps(WORKER_JS.as_uri())};
import assert from "node:assert/strict";

const inserts = [];
const queries = [];
const env = {{
  EVENTS: {{
    prepare(sql) {{
      queries.push(sql);
      return {{
        bind(...args) {{
          return {{
            async run() {{
              inserts.push({{ sql, args }});
              return {{ success: true }};
            }},
          }};
        }},
      }};
    }},
  }},
  ASSETS: {{ async fetch() {{ return new Response("404", {{ status: 404 }}); }} }},
}};
const pending = [];
const ctx = {{ waitUntil(p) {{ pending.push(p); }}, passThroughOnException() {{}} }};

// 1. Human POST /_t -> 204, no-store, 0 Set-Cookie, async INSERT amz_click:hero:meaco-two-12, 0 SELECT
const humanRes = await worker.fetch(new Request("https://getecoback.com/_t", {{
  method: "POST",
  headers: {{
    "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_7) AppleWebKit/605.1.15 Version/18.0 Safari/605.1.15",
    "content-type": "application/json",
  }},
  body: JSON.stringify({{ slug: "meaco-two-12", slot: "hero", path: "/guide/luftentfeuchter-ratgeber.html", lt: "dp", src: "shorts_bio" }}),
}}), env, ctx);
await Promise.all(pending);
assert.equal(humanRes.status, 204);
assert.equal(humanRes.headers.get("cache-control"), "no-store");
assert.equal(humanRes.headers.get("set-cookie"), null);
assert.equal(inserts.length, 1);
assert.equal(inserts[0].args[0], "amz_click:hero:meaco-two-12");
assert.ok(!queries.some(q => /\\bSELECT\\b/i.test(q)));

// 2. SafeLinks / Headless / Bot POST /_t -> 204, 0 additional D1 inserts
for (const badUa of [
  "Mozilla/5.0 (Windows NT 10.0; Win64; x64) HeadlessChrome/128.0.0.0 Safari/537.36",
  "Mozilla/5.0 Microsoft-ATP SafeLinks",
  "Googlebot/2.1 (+http://www.google.com/bot.html)",
]) {{
  const botRes = await worker.fetch(new Request("https://getecoback.com/_t", {{
    method: "POST",
    headers: {{ "user-agent": badUa, "content-type": "application/json" }},
    body: JSON.stringify({{ slug: "meaco-two-12", slot: "hero", path: "/", lt: "dp", src: "direct" }}),
  }}), env, ctx);
  assert.equal(botRes.status, 204);
  assert.equal(botRes.headers.get("set-cookie"), null);
}}
assert.equal(inserts.length, 1, "Bot/SafeLinks/Headless UAs must never trigger D1 writes");
"""
    smoke_proc = subprocess.run(["node", "--input-type=module", "-e", node_smoke], capture_output=True, text=True)
    if smoke_proc.returncode != 0:
        errors.append(f"[Worker /_t runtime smoke failed] {smoke_proc.stderr.strip()[:240]}")

    # Verify trendCompute query plan in SQLite
    con = sqlite3.connect(":memory:")
    con.executescript(
        "CREATE TABLE ev (id INTEGER PRIMARY KEY, day TEXT, name TEXT, page TEXT, ref TEXT, meta TEXT, country TEXT, ua_class TEXT);"
        "CREATE INDEX idx_ev_day ON ev(day); CREATE INDEX idx_ev_name ON ev(name);"
    )
    eqp = con.execute(
        "EXPLAIN QUERY PLAN SELECT name, SUM(CASE WHEN day >= date('now','-7 day') THEN 1 ELSE 0 END) AS n7 "
        "FROM ev WHERE page NOT LIKE '/__ci%' AND (ua_class IS NULL OR ua_class='human') AND day >= date('now','-14 day') "
        "GROUP BY +name ORDER BY n7 DESC LIMIT 30"
    ).fetchall()
    if not any("SEARCH ev USING INDEX idx_ev_day" in str(r) for r in eqp) or any("SCAN ev" in str(r) for r in eqp):
        errors.append(f"[D1 EQP] trendCompute query plan regressed: {eqp}")

    # --- 5. Fleet Isolation Check (0 edits in frozen baipiaoji, thedollscout, or unrelated fleet agents) ---
    git_proc = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    for line in git_proc.stdout.splitlines():
        if not line.strip():
            continue
        changed_path = line[3:].strip().split(" -> ")[-1]
        if (
            changed_path.startswith("sites/baipiaoji")
            or changed_path.startswith("sites/thedollscout")
            or changed_path.startswith("tools/eco-local-mcpb/")
            or changed_path.startswith("agents/")
        ):
            errors.append(f"[Fleet isolation violation] modified forbidden frozen file: {changed_path}")

    commercial_total = amz_de_dp + amz_de_exact_s
    site_dp_pct = round(100.0 * amz_de_dp / commercial_total, 1) if commercial_total else 0.0
    active_json_dp = sum(1 for x in winter_items if x.get("asin"))
    json_dp = sum(1 for x in winter_items if x.get("asin") and x.get("asin_verified"))
    json_dp_pct = round(100.0 * json_dp / len(winter_items), 1)
    pending_skus = [x["id"] for x in winter_items if not x.get("asin") or not x.get("asin_verified")]

    print("=== verify_getecoback.py v3 Audit Summary ===")
    print(f"  HTML pages scanned              : {total_html}")
    print(f"  Kurz-Auswahl hero pages         : {kurz_auswahl_pages}")
    print(f"  Summer -> Winter bridge pages   : {winter_bridge_pages}")
    print(f"  Plan C bottom banner pages      : {plan_c_mounted_pages}")
    print(f"  Total Amazon.de <a> links       : {amz_de_total} (commercial={commercial_total})")
    print(f"    -> Direct /dp/B0... links     : {amz_de_dp} ({site_dp_pct}%)")
    print(f"    -> Narrow Brand+SKU /s?k=     : {amz_de_exact_s} ({round(100.0 - site_dp_pct, 1)}%)")
    print(f"    -> Broad category /s?k=       : 0")
    print(f"  25-SKU winter-products-de.json  : {active_json_dp}/25 active /dp/ ({json_dp}/25 verified [{json_dp_pct}%], {len(pending_skus)} pending_residential_probe)")
    print(f"  Pending residential IP check    : {', '.join(pending_skus)}")

    if errors:
        print(f"\nFAIL verify_getecoback: {len(errors)} violation(s):")
        for e in errors[:40]:
            print("  -", e)
        return 1

    print("\nPASS verify_getecoback: 0 violations across all v3 SEO, UWG, PartnerNet, Zero-Storage, D1 & Fleet Isolation gates!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
