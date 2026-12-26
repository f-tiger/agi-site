#!/usr/bin/env python3
"""Zero-dependency 8-module live production verifier for the 4-site fleet + SiteReady AI.

Modules:
  1. funnel     - AI 3-site closed loop (BPJ <-> AGI <-> SiteReady) + physical isolation from ECO & TDS
  2. siteready  - GET ?url= deep-scan launchpad + POST /api/audit public preview + SSRF loopback block
  3. eco        - getecoback.com 8 core pages DE /dp/ASIN coverage, tag=getecoback-21, storage veto, DOM/CBAM hygiene, /api/pulse
  4. tds        - thedollscout.com EN root purity, 5-page US /dp/ASIN >=75%, tag=ecoback0d-20, POST /mcp <=8 tools
  5. redirects  - First-hop 301/308 root->guide redirects & 410/404 takedowns across ECO & TDS
  6. ga4        - Single-entry /analytics-assets/consent.mjs & coverage.json against tools/fleet-analytics/registry.json
  7. creem      - SiteReady Creem webhook signature guard (400/401) & live starter/pro/agency checkout URLs
  8. kv_guard   - agentready.agiscorecard.com 301 consolidation (?url= passthrough), cacheable /api/stats, 410 /api/verify
"""
from __future__ import annotations

import argparse
import datetime as dt
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request

REPO_ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = REPO_ROOT / "tools" / "fleet-analytics" / "registry.json"
VETO_PATH = REPO_ROOT / "sites" / "getecoback" / "tools" / "storage_veto.txt"

PROBE_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36 FleetAnalyticsProbe/1.0"
)

ALL_MODULES = ("funnel", "siteready", "eco", "tds", "redirects", "ga4", "creem", "kv_guard")


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class _LinkAndFormParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.anchors: list[dict[str, str]] = []
        self.forms: list[dict[str, object]] = []
        self.inputs: list[dict[str, str]] = []
        self.html_lang: str = ""
        self._current_form: dict[str, object] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        ad = {k.lower(): (v or "") for k, v in attrs}
        t = tag.lower()
        if t == "html" and not self.html_lang:
            self.html_lang = ad.get("lang", "")
        elif t == "a" and ad.get("href"):
            self.anchors.append(ad)
        elif t == "form":
            form = {"attrs": ad, "inputs": []}
            self.forms.append(form)
            self._current_form = form
        elif t == "input":
            self.inputs.append(ad)
            if self._current_form is not None:
                cast_list = self._current_form["inputs"]
                if isinstance(cast_list, list):
                    cast_list.append(ad)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "form":
            self._current_form = None


def parse_html(body: str) -> _LinkAndFormParser:
    p = _LinkAndFormParser()
    p.feed(body)
    return p


def http_fetch(
    url: str,
    *,
    method: str = "GET",
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
    follow_redirects: bool = True,
    timeout: int = 20,
) -> dict:
    ctx = ssl.create_default_context()
    req_headers = {
        "User-Agent": PROBE_UA,
        "Accept": "text/html,application/json,*/*;q=0.8",
        "X-Probe": "fleet-live-verify",
    }
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    handlers: list[urllib.request.BaseHandler] = [urllib.request.HTTPSHandler(context=ctx)]
    if not follow_redirects:
        handlers.append(_NoRedirectHandler())
    opener = urllib.request.build_opener(*handlers)
    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read()
            hdrs = {k.lower(): v for k, v in resp.headers.items()}
            return {
                "status": resp.status,
                "url": resp.geturl(),
                "headers": hdrs,
                "body": raw.decode("utf-8", errors="replace"),
                "error": None,
            }
    except urllib.error.HTTPError as err:
        raw = err.read() if err.fp else b""
        hdrs = {k.lower(): v for k, v in (err.headers.items() if err.headers else [])}
        return {
            "status": err.code,
            "url": url,
            "headers": hdrs,
            "body": raw.decode("utf-8", errors="replace"),
            "error": None,
        }
    except Exception as exc:
        return {
            "status": 0,
            "url": url,
            "headers": {},
            "body": "",
            "error": str(exc),
        }


class CheckRecorder:
    def __init__(self, module_id: str) -> None:
        self.module_id = module_id
        self.checks: list[dict] = []

    def add(self, status: str, name: str, detail: str) -> None:
        assert status in ("PASS", "WARN", "FAIL")
        self.checks.append({"status": status, "name": name, "detail": detail})

    def ok(self, cond: bool, name: str, detail: str, *, warn_only: bool = False) -> bool:
        if cond:
            self.add("PASS", name, detail)
            return True
        self.add("WARN" if warn_only else "FAIL", name, detail)
        return False

    def counts(self) -> dict[str, int]:
        return {
            "PASS": sum(1 for c in self.checks if c["status"] == "PASS"),
            "WARN": sum(1 for c in self.checks if c["status"] == "WARN"),
            "FAIL": sum(1 for c in self.checks if c["status"] == "FAIL"),
        }


def load_storage_veto() -> tuple[list[str], list[str]]:
    if not VETO_PATH.exists():
        return ["balkonkraftwerk", "powerstation", "solarspeicher", "ecoflow", "jackery", "bluetti"], ["nachtspeicher"]
    tokens: list[str] = []
    allow: list[str] = []
    for line in VETO_PATH.read_text(encoding="utf-8").splitlines():
        s = line.split("#", 1)[0].strip().lower()
        if not s:
            continue
        (allow if s.startswith("!") else tokens).append(s.lstrip("!"))
    return tokens, allow


def _is_storage_query(text: str, veto: tuple[list[str], list[str]]) -> str | None:
    tokens, allow = veto
    s = " ".join(urllib.parse.unquote_plus(text).lower().split())
    for a in allow:
        s = s.replace(a, " ")
    return next((t for t in tokens if t in s), None)


def scan_storage_veto_page(raw_html: str, visible_text: str, veto: tuple[list[str], list[str]]) -> str | None:
    # 1. Exact check_storage_veto.py scan across all Amazon URLs on the page
    for m in re.finditer(r"""https?://(?:www\.)?amazon\.[a-z.]{2,12}/[^\s"'<>)\\]*""", raw_html, flags=re.I):
        url_no_tag = re.sub(r"[?&](?:amp;)?tag=[^&\s\"']*", "", m.group(0))
        hit = _is_storage_query(url_no_tag, veto)
        if hit:
            return f"amazon_url:{hit}"
    # 2. Visible prose check for banned electrical storage / balcony PV product nouns
    _, allow = veto
    cleaned = re.sub(r"nachtspeicher\w*|wärmespeicher\w*|wasserspeicher\w*", " ", visible_text.lower())
    for a in allow:
        cleaned = cleaned.replace(a, " ")
    for explicit_term in (
        "balkonkraftwerk",
        "powerstation",
        "power station",
        "solarspeicher",
        "pv-speicher",
        "solarbank",
        "solarflow",
        "ecoflow",
        "jackery",
        "bluetti",
    ):
        if explicit_term in cleaned:
            return f"visible:{explicit_term}"
    return None


def _has_siteready_scan_form(parsed: _LinkAndFormParser, body: str) -> bool:
    for f in parsed.forms:
        attrs = f["attrs"]
        if isinstance(attrs, dict):
            action = attrs.get("action", "")
            inputs = f["inputs"] if isinstance(f["inputs"], list) else []
            has_url_input = any(isinstance(i, dict) and i.get("name") == "url" for i in inputs)
            if ("siteready-eu.com" in action or "siteready.agiscorecard.com" in action) and has_url_input:
                return True
    return ("siteready-eu.com" in body or "siteready.agiscorecard.com" in body) and 'name="url"' in body


def _linked_hosts(parsed: _LinkAndFormParser, base_url: str) -> set[str]:
    hosts: set[str] = set()
    for a in parsed.anchors:
        href = a.get("href", "").strip()
        if not href or href.startswith(("#", "mailto:", "javascript:", "tel:")):
            continue
        u = urllib.parse.urljoin(base_url, href)
        h = (urllib.parse.urlsplit(u).hostname or "").lower()
        if h:
            hosts.add(h)
    return hosts


# ---------------------------------------------------------------------------
# Module 1: funnel
# ---------------------------------------------------------------------------
def verify_funnel(timeout: int) -> tuple[CheckRecorder, dict]:
    rec = CheckRecorder("funnel")
    for u in ("https://baipiaoji.com/", "https://baipiaoji.com/en/"):
        r = http_fetch(u, timeout=timeout)
        p = parse_html(r["body"])
        hosts = _linked_hosts(p, u)
        rec.ok(r["status"] == 200, f"bpj_200:{u}", f"HTTP {r['status']}")
        rec.ok(_has_siteready_scan_form(p, r["body"]), f"bpj_siteready_form:{u}", "GET ?url= form to siteready-eu.com")
        rec.ok(
            any(h.endswith("agiscorecard.com") for h in hosts),
            f"bpj_to_agi_link:{u}",
            f"links to agiscorecard ecosystem ({sorted(h for h in hosts if 'agiscorecard' in h)})",
        )
        forbidden = sorted(h for h in hosts if "getecoback.com" in h or "thedollscout.com" in h)
        rec.ok(not forbidden, f"bpj_isolation:{u}", f"forbidden cross-links={forbidden}")

    for u in ("https://agiscorecard.com/", "https://agiscorecard.com/cn"):
        r = http_fetch(u, timeout=timeout)
        p = parse_html(r["body"])
        hosts = _linked_hosts(p, u)
        rec.ok(r["status"] == 200, f"agi_200:{u}", f"HTTP {r['status']}")
        rec.ok(_has_siteready_scan_form(p, r["body"]), f"agi_siteready_form:{u}", "GET ?url= form to siteready-eu.com")
        rec.ok("35%" in r["body"] and "WCAG" in r["body"], f"agi_wcag_35_disclosure:{u}", "35% + WCAG methodology disclosure present")
        has_bpj_return = ("/coding-access" in r["body"]) or any("baipiaoji.com" in h for h in hosts)
        rec.ok(has_bpj_return, f"agi_to_bpj_return:{u}", "contains /coding-access or baipiaoji.com return path")
        forbidden = sorted(h for h in hosts if "getecoback.com" in h or "thedollscout.com" in h)
        rec.ok(not forbidden, f"agi_isolation:{u}", f"forbidden cross-links={forbidden}")

    sr_url = "https://siteready-eu.com/"
    sr = http_fetch(sr_url, timeout=timeout)
    sr_p = parse_html(sr["body"])
    sr_hosts = _linked_hosts(sr_p, sr_url)
    rec.ok(sr["status"] == 200, "siteready_home_200", f"HTTP {sr['status']}")
    sr_legacy = http_fetch("https://siteready.agiscorecard.com/", follow_redirects=False, timeout=timeout)
    sr_legacy_loc = sr_legacy["headers"].get("location", "")
    rec.ok(
        sr_legacy["status"] == 301 and sr_legacy_loc.startswith("https://siteready-eu.com/"),
        "siteready_legacy_301",
        f"HTTP {sr_legacy['status']} -> {sr_legacy_loc}",
    )
    rec.ok(
        "agiscorecard.com" in sr_hosts and "baipiaoji.com" in sr_hosts,
        "siteready_return_nav",
        f"return nav hosts={sorted(h for h in sr_hosts if h in ('agiscorecard.com', 'baipiaoji.com'))}",
    )
    sr_forbidden = sorted(h for h in sr_hosts if "getecoback.com" in h or "thedollscout.com" in h)
    rec.ok(not sr_forbidden, "siteready_isolation", f"forbidden cross-links={sr_forbidden}")

    for u, other in (("https://getecoback.com/", "thedollscout.com"), ("https://thedollscout.com/", "getecoback.com")):
        r = http_fetch(u, timeout=timeout)
        p = parse_html(r["body"])
        hosts = _linked_hosts(p, u)
        bad = sorted(
            h for h in hosts
            if "baipiaoji.com" in h or "agiscorecard.com" in h or other in h
        )
        rec.ok(r["status"] == 200 and not bad, f"consumer_site_isolation:{u}", f"HTTP {r['status']}, cross-links={bad}")

    return rec, {}


# ---------------------------------------------------------------------------
# Module 2: siteready
# ---------------------------------------------------------------------------
def verify_siteready(timeout: int) -> tuple[CheckRecorder, dict]:
    rec = CheckRecorder("siteready")
    deep_url = "https://siteready-eu.com/?url=https%3A%2F%2Fagiscorecard.com&utm_source=baipiaoji&utm_medium=homepage_launchpad"
    r_get = http_fetch(deep_url, timeout=timeout)
    rec.ok(
        r_get["status"] == 200 and ("audit" in r_get["body"].lower() or 'type="url"' in r_get["body"].lower() or 'name="url"' in r_get["body"].lower()),
        "siteready_deep_url_200",
        f"HTTP {r_get['status']} len={len(r_get['body'])}",
    )

    r_pub = http_fetch(
        "https://siteready-eu.com/api/audit",
        method="POST",
        data=json.dumps({"url": "https://example.com"}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        timeout=max(timeout, 30),
    )
    pub_json = {}
    try:
        pub_json = json.loads(r_pub["body"])
    except Exception:
        pub_json = {}
    has_preview = bool(pub_json.get("preview") or pub_json.get("checks") or pub_json.get("overallScore") is not None)
    rec.ok(
        r_pub["status"] == 200 and has_preview,
        "siteready_api_audit_public",
        f"HTTP {r_pub['status']} keys={sorted(pub_json.keys())[:8]}",
    )

    r_ssrf = http_fetch(
        "https://siteready-eu.com/api/audit",
        method="POST",
        data=json.dumps({"url": "http://127.0.0.1:8080/admin"}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        timeout=timeout,
    )
    rec.ok(r_ssrf["status"] == 400, "siteready_api_audit_ssrf_400", f"HTTP {r_ssrf['status']} body={r_ssrf['body'][:120]}")
    return rec, {"public_audit_keys": sorted(pub_json.keys())}


# ---------------------------------------------------------------------------
# Module 3: eco
# ---------------------------------------------------------------------------
def verify_eco(timeout: int) -> tuple[CheckRecorder, dict]:
    rec = CheckRecorder("eco")
    veto = load_storage_veto()
    pages = [
        "/",
        "/produkte.html",
        "/go.html",
        "/guide/luftentfeuchter-keller.html",
        "/guide/infrarotheizung-ratgeber.html",
        "/guide/thermovorhang-ratgeber.html",
        "/guide/klimaanlage-wann-kaufen.html",
        "/guide/midea-portasplit-ausverkauft-alternativen.html",
    ]
    total_dp = 0
    total_sk = 0
    unique_asins: set[str] = set()
    untagged: list[str] = []
    us_leaks: list[str] = []
    veto_hits: list[str] = []
    cbam_hits: list[str] = []
    per_page: dict[str, dict] = {}

    for path in pages:
        u = f"https://getecoback.com{path}"
        r = http_fetch(u, timeout=timeout)
        body = r["body"]
        rec.ok(r["status"] == 200, f"eco_200:{path}", f"HTTP {r['status']}")
        p = parse_html(body)
        page_dp = 0
        page_sk = 0
        for a in p.anchors:
            href = a.get("href", "")
            if "amazon.com" in href.lower():
                us_leaks.append(f"{path}:{href[:80]}")
            if "amazon.de" in href.lower():
                parsed_u = urllib.parse.urlsplit(href)
                qs = urllib.parse.parse_qs(parsed_u.query)
                if qs.get("tag") != ["getecoback-21"]:
                    untagged.append(f"{path}:{href[:90]}")
                m_dp = re.search(r"/dp/([A-Z0-9]{10})\b", parsed_u.path)
                if m_dp:
                    page_dp += 1
                    unique_asins.add(m_dp.group(1))
                elif parsed_u.path.startswith("/s"):
                    page_sk += 1
        total_dp += page_dp
        total_sk += page_sk
        per_page[path] = {"dp": page_dp, "sk": page_sk}

        visible_text = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", body, flags=re.I)
        visible_text = re.sub(r"<[^>]+>", " ", visible_text)
        vh = scan_storage_veto_page(body, visible_text, veto)
        if vh:
            veto_hits.append(f"{path}:{vh}")
        if re.search(r"\b(?:CBAM|EUDR)\b", visible_text):
            cbam_hits.append(path)

        if path == "/":
            idx = body.lower().rfind("</footer>")
            tail = body[idx + 9:] if idx >= 0 else ""
            dangling = re.findall(r"<(?:section|div|article|aside|main)\b", tail, flags=re.I)
            rec.ok(idx >= 0 and not dangling, "eco_home_clean_after_footer", f"dangling_after_footer={len(dangling)}")

    total_amz = total_dp + total_sk
    dp_ratio = (total_dp / total_amz * 100.0) if total_amz else 0.0
    rec.ok(
        dp_ratio >= 60.0,
        "eco_dp_coverage_ge_60pct",
        f"dp={total_dp}, search={total_sk}, dp_ratio={dp_ratio:.1f}% (min 60.0%), unique_asins={len(unique_asins)}",
    )
    rec.ok(not untagged, "eco_all_de_links_tagged", f"untagged={untagged[:5]}")
    rec.ok(not us_leaks, "eco_zero_amazon_com", f"amazon.com_leaks={us_leaks[:5]}")
    rec.ok(not veto_hits, "eco_storage_veto_clean", f"veto_hits={veto_hits}")
    rec.ok(not cbam_hits, "eco_zero_cbam_eudr", f"cbam_eudr_hits={cbam_hits}")

    pulse = http_fetch("https://getecoback.com/api/pulse", timeout=timeout)
    pulse_ok = False
    try:
        pj = json.loads(pulse["body"])
        pulse_ok = pulse["status"] == 200 and isinstance(pj, dict)
    except Exception:
        pulse_ok = False
    rec.ok(pulse_ok, "eco_api_pulse_200_json", f"HTTP {pulse['status']}")

    metrics = {
        "dp_links": total_dp,
        "search_links": total_sk,
        "total_amazon_links": total_amz,
        "dp_coverage_pct": round(dp_ratio, 2),
        "unique_asins": len(unique_asins),
        "per_page": per_page,
    }
    return rec, metrics


# ---------------------------------------------------------------------------
# Module 4: tds
# ---------------------------------------------------------------------------
def verify_tds(timeout: int) -> tuple[CheckRecorder, dict]:
    rec = CheckRecorder("tds")
    pages = ["/", "/shop.html", "/brands/labubu.html", "/brands/sonny-angel.html", "/fake-check.html"]
    german_hw_words = ("Leifheit", "RÖSLE", "Käsereibe", "Staubwedel")

    total_dp = 0
    total_sk = 0
    unique_asins: set[str] = set()
    untagged: list[str] = []
    de_leaks: list[str] = []
    per_page: dict[str, dict] = {}

    for path in pages:
        u = f"https://thedollscout.com{path}"
        r = http_fetch(u, timeout=timeout)
        body = r["body"]
        p = parse_html(body)
        rec.ok(r["status"] == 200, f"tds_200:{path}", f"HTTP {r['status']}")
        if path == "/":
            rec.ok(p.html_lang.lower().startswith("en"), "tds_root_lang_en", f"html lang={p.html_lang!r}")
            hw_hits = [w for w in german_hw_words if w.lower() in body.lower()]
            rec.ok(not hw_hits, "tds_root_zero_german_hardware", f"hits={hw_hits}")

        page_dp = 0
        page_sk = 0
        for a in p.anchors:
            href = a.get("href", "")
            if "amazon.de" in href.lower():
                de_leaks.append(f"{path}:{href[:80]}")
            if "amazon.com" in href.lower():
                parsed_u = urllib.parse.urlsplit(href)
                qs = urllib.parse.parse_qs(parsed_u.query)
                if qs.get("tag") != ["ecoback0d-20"]:
                    untagged.append(f"{path}:{href[:90]}")
                m_dp = re.search(r"/dp/([A-Z0-9]{10})\b", parsed_u.path)
                if m_dp:
                    page_dp += 1
                    unique_asins.add(m_dp.group(1))
                elif parsed_u.path.startswith("/s"):
                    page_sk += 1
        total_dp += page_dp
        total_sk += page_sk
        per_page[path] = {"dp": page_dp, "sk": page_sk}

    total_amz = total_dp + total_sk
    dp_ratio = (total_dp / total_amz * 100.0) if total_amz else 0.0
    rec.ok(
        dp_ratio >= 75.0,
        "tds_us_dp_coverage_ge_75pct",
        f"dp={total_dp}/{total_amz} ({dp_ratio:.1f}%), unique_asins={len(unique_asins)}",
    )
    rec.ok(not untagged, "tds_all_us_links_tagged", f"untagged={untagged[:5]}")
    rec.ok(not de_leaks, "tds_zero_amazon_de_on_en", f"amazon.de_leaks={de_leaks[:5]}")

    mcp_res = http_fetch(
        "https://thedollscout.com/mcp?ci=1",
        method="POST",
        data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"},
        timeout=timeout,
    )
    if mcp_res["status"] in (404, 410):
        rec.ok(True, "tds_mcp_slim_or_retired", f"HTTP {mcp_res['status']}")
        tool_names: list[str] = []
    else:
        tool_names = []
        try:
            mj = json.loads(mcp_res["body"])
            tools = (mj.get("result") or {}).get("tools") or []
            tool_names = [str(t.get("name", "")) for t in tools]
        except Exception:
            tool_names = ["<invalid_json>"]
        bloat = [n for n in tool_names if re.search(r"pdf|digital|audio|ocr|summariz", n, re.I)]
        rec.ok(
            mcp_res["status"] == 200 and 0 < len(tool_names) <= 8 and not bloat,
            "tds_mcp_slim_le_8_tools",
            f"HTTP {mcp_res['status']} count={len(tool_names)} tools={tool_names} bloat={bloat}",
        )

    metrics = {
        "dp_links": total_dp,
        "search_links": total_sk,
        "total_amazon_links": total_amz,
        "dp_coverage_pct": round(dp_ratio, 2),
        "unique_asins": len(unique_asins),
        "mcp_tool_count": len(tool_names),
        "per_page": per_page,
    }
    return rec, metrics


# ---------------------------------------------------------------------------
# Module 5: redirects
# ---------------------------------------------------------------------------
def verify_redirects(timeout: int) -> tuple[CheckRecorder, dict]:
    rec = CheckRecorder("redirects")
    for slug in ("stromkosten-rechner.html", "infrarotheizung-ratgeber.html", "thermovorhang-ratgeber.html"):
        u = f"https://getecoback.com/{slug}"
        r = http_fetch(u, follow_redirects=False, timeout=timeout)
        loc = r["headers"].get("location", "")
        rec.ok(
            r["status"] in (301, 308) and f"/guide/{slug}" in loc,
            f"eco_root_to_guide_301:{slug}",
            f"HTTP {r['status']} -> {loc}",
        )

    for gone_path in (
        "/guide/balkonkraftwerk-speicher-nachruesten.html",
        "/guide/growatt-noah-2000-probleme.html",
        "/guide/stromausfall-heizen.html",
    ):
        u = f"https://getecoback.com{gone_path}"
        r = http_fetch(u, follow_redirects=False, timeout=timeout)
        rec.ok(r["status"] == 410, f"eco_storage_410:{gone_path}", f"HTTP {r['status']}")

    for agents_dir in ("/zh/agents/", "/en/agents/"):
        u = f"https://getecoback.com{agents_dir}"
        r = http_fetch(u, follow_redirects=False, timeout=timeout)
        rec.ok(r["status"] in (410, 404), f"eco_industrial_gone:{agents_dir}", f"HTTP {r['status']}")

    r_hmcp = http_fetch("https://thedollscout.com/api/home-mcp", follow_redirects=False, timeout=timeout)
    rec.ok(r_hmcp["status"] == 410, "tds_api_home_mcp_410", f"HTTP {r_hmcp['status']}")

    for tds_gone in ("/ai-audio-to-text.html", "/document-sitemap.xml"):
        u = f"https://thedollscout.com{tds_gone}"
        r = http_fetch(u, follow_redirects=False, timeout=timeout)
        rec.ok(r["status"] in (410, 404), f"tds_retired_gone:{tds_gone}", f"HTTP {r['status']}")

    return rec, {}


# ---------------------------------------------------------------------------
# Module 6: ga4
# ---------------------------------------------------------------------------
def verify_ga4(timeout: int) -> tuple[CheckRecorder, dict]:
    rec = CheckRecorder("ga4")
    reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    sites_map = {
        host: entry["id"]
        for entry in reg.values()
        if isinstance(entry, dict) and "id" in entry
        for host in entry.get("hosts", [])
    }
    all_ids = {
        sites_map[h]
        for h in ("agiscorecard.com", "baipiaoji.com", "getecoback.com", "thedollscout.com")
        if h in sites_map
    }
    details: dict[str, dict] = {}

    for host in ("agiscorecard.com", "baipiaoji.com", "getecoback.com", "thedollscout.com"):
        expected_id = sites_map[host]
        cov = http_fetch(f"https://{host}/analytics-assets/coverage.json", timeout=timeout)
        cov_id = None
        try:
            cj = json.loads(cov["body"])
            cov_id = cj.get("measurementId") or cj.get("ga4Id") or cj.get("id")
        except Exception:
            cov_id = None
        rec.ok(
            cov["status"] == 200 and cov_id == expected_id,
            f"ga4_coverage_json:{host}",
            f"HTTP {cov['status']} measurementId={cov_id} expected={expected_id}",
        )

        home = http_fetch(f"https://{host}/", timeout=timeout)
        body = home["body"]
        consent_scripts = re.findall(r'<script[^>]+src="[^"]*/analytics-assets/consent\.mjs[^"]*"[^>]*>', body, flags=re.I)
        raw_gtag = re.findall(r"googletagmanager\.com/gtag/js", body, flags=re.I)
        foreign_ids = sorted(gid for gid in (all_ids - {expected_id}) if gid in body)
        has_expected_attr = f'data-ga4-id="{expected_id}"' in body
        rec.ok(
            home["status"] == 200 and len(consent_scripts) == 1 and has_expected_attr and not raw_gtag and not foreign_ids,
            f"ga4_single_consent_loader:{host}",
            f"consent_tags={len(consent_scripts)}, id_match={has_expected_attr}, raw_gtag={len(raw_gtag)}, foreign_ids={foreign_ids}",
        )
        details[host] = {"expected": expected_id, "coverageId": cov_id, "consentTags": len(consent_scripts)}

    return rec, details


# ---------------------------------------------------------------------------
# Module 7: creem
# ---------------------------------------------------------------------------
def verify_creem(timeout: int, *, skip_checkout: bool = False) -> tuple[CheckRecorder, dict]:
    rec = CheckRecorder("creem")
    wh = http_fetch(
        "https://siteready-eu.com/api/webhooks/creem",
        method="POST",
        data=json.dumps({"eventType": "checkout.completed", "object": {"id": "ch_fake"}}).encode("utf-8"),
        headers={"Content-Type": "application/json", "creem-signature": "sha256=0000000000000000"},
        timeout=timeout,
    )
    rec.ok(wh["status"] in (400, 401), "creem_webhook_forged_sig_rejected", f"HTTP {wh['status']}")

    tiers_out: dict[str, dict] = {}
    if skip_checkout:
        rec.add("WARN", "creem_checkout_skipped", "Skipped via --skip-checkout")
        return rec, {"skipped": True}

    for tier in ("starter", "pro", "agency"):
        res = http_fetch(
            "https://siteready-eu.com/api/checkout",
            method="POST",
            data=json.dumps({"tier": tier, "plan": tier, "url": "https://agiscorecard.com"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            timeout=max(timeout, 25),
        )
        cj = {}
        try:
            cj = json.loads(res["body"])
        except Exception:
            cj = {}
        checkout_url = str(cj.get("checkoutUrl") or cj.get("url") or "")
        mode = str(cj.get("mode") or "live").lower()
        is_live_url = (
            checkout_url.startswith("https://")
            and "/test/" not in checkout_url.lower()
            and "ch_test_" not in checkout_url.lower()
            and mode == "live"
        )
        rec.ok(
            res["status"] == 200 and is_live_url,
            f"creem_live_checkout:{tier}",
            f"HTTP {res['status']} mode={mode} url={checkout_url[:72]}",
        )
        tiers_out[tier] = {"status": res["status"], "mode": mode, "checkoutUrlPrefix": checkout_url[:64]}

    return rec, tiers_out


# ---------------------------------------------------------------------------
# Module 8: kv_guard
# ---------------------------------------------------------------------------
def verify_kv_guard(timeout: int) -> tuple[CheckRecorder, dict]:
    rec = CheckRecorder("kv_guard")
    for path in ("/", "/pricing"):
        u = f"https://agentready.agiscorecard.com{path}"
        r = http_fetch(u, follow_redirects=False, timeout=timeout)
        loc = r["headers"].get("location", "")
        rec.ok(
            r["status"] == 301 and loc.startswith(("https://siteready-eu.com/", "https://siteready.agiscorecard.com/")),
            f"agentready_301:{path}",
            f"HTTP {r['status']} -> {loc}",
        )

    r_pass = http_fetch(
        "https://agentready.agiscorecard.com/?url=https%3A%2F%2Fagiscorecard.com",
        follow_redirects=False,
        timeout=timeout,
    )
    loc_pass = r_pass["headers"].get("location", "")
    rec.ok(
        r_pass["status"] == 301
        and loc_pass.startswith(("https://siteready-eu.com/", "https://siteready.agiscorecard.com/"))
        and "url=https%3A%2F%2Fagiscorecard.com" in loc_pass,
        "agentready_301_url_passthrough",
        f"HTTP {r_pass['status']} -> {loc_pass}",
    )

    r_stats = http_fetch("https://agentready.agiscorecard.com/api/stats", timeout=timeout)
    cc = r_stats["headers"].get("cache-control", "").lower()
    rec.ok(
        r_stats["status"] == 200 and "max-age" in cc and "no-store" not in cc,
        "agentready_stats_cached_zero_kv",
        f"HTTP {r_stats['status']} Cache-Control={cc!r}",
    )

    r_ver = http_fetch(
        "https://agentready.agiscorecard.com/api/verify",
        method="POST",
        data=json.dumps({"url": "https://agiscorecard.com", "email": "probe@example.com"}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        timeout=timeout,
    )
    rec.ok(
        r_ver["status"] == 410 and ("siteready-eu.com" in r_ver["body"] or "siteready.agiscorecard.com" in r_ver["body"]),
        "agentready_verify_410_zero_kv_write",
        f"HTTP {r_ver['status']} body={r_ver['body'][:120]}",
    )
    return rec, {}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", dest="json_out", type=Path, default=None, help="Write structured JSON report to path")
    parser.add_argument("--skip-checkout", action="store_true", help="Skip live Creem checkout session creation")
    parser.add_argument("--only", type=str, default="", help="Comma-separated subset of modules to run")
    parser.add_argument("--timeout", type=int, default=20, help="Per-request HTTP timeout in seconds")
    args = parser.parse_args()

    if args.only.strip():
        selected = [m.strip() for m in args.only.split(",") if m.strip()]
        unknown = [m for m in selected if m not in ALL_MODULES]
        if unknown:
            print(f"Unknown module(s): {unknown}. Valid: {ALL_MODULES}", file=sys.stderr)
            return 2
    else:
        selected = list(ALL_MODULES)

    runners = {
        "funnel": lambda: verify_funnel(args.timeout),
        "siteready": lambda: verify_siteready(args.timeout),
        "eco": lambda: verify_eco(args.timeout),
        "tds": lambda: verify_tds(args.timeout),
        "redirects": lambda: verify_redirects(args.timeout),
        "ga4": lambda: verify_ga4(args.timeout),
        "creem": lambda: verify_creem(args.timeout, skip_checkout=args.skip_checkout),
        "kv_guard": lambda: verify_kv_guard(args.timeout),
    }

    modules_out: dict[str, dict] = {}
    totals = {"PASS": 0, "WARN": 0, "FAIL": 0}

    print("=" * 78)
    print(f"FLEET LIVE PRODUCTION VERIFICATION ({dt.datetime.now(dt.timezone.utc).isoformat()})")
    print("=" * 78)

    for mod in selected:
        rec, metrics = runners[mod]()
        c = rec.counts()
        for k in totals:
            totals[k] += c[k]
        modules_out[mod] = {
            "counts": c,
            "metrics": metrics,
            "checks": rec.checks,
        }
        badge = "FAIL" if c["FAIL"] else ("WARN" if c["WARN"] else "PASS")
        print(f"[{badge:4s}] {mod:10s} | PASS={c['PASS']:2d} WARN={c['WARN']:2d} FAIL={c['FAIL']:2d}")
        for chk in rec.checks:
            if chk["status"] != "PASS":
                print(f"       -> {chk['status']}: {chk['name']} ({chk['detail']})")

    print("-" * 78)
    print(f"TOTAL: PASS={totals['PASS']} WARN={totals['WARN']} FAIL={totals['FAIL']}")
    print("=" * 78)

    report = {
        "generatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
        "selectedModules": selected,
        "totals": totals,
        "modules": modules_out,
    }
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote JSON report to {args.json_out}")

    return 1 if totals["FAIL"] > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
