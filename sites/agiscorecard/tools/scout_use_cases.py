#!/usr/bin/env python3
"""Deterministic, zero-LLM candidate scout for AGI Scorecard AI Agent Use Cases.

Queries public Hacker News Algolia API (primary-source high-signal developer workflows)
and optionally reads pending community submissions from Cloudflare D1 `usecase_submissions`,
deduplicates against `data/use-cases.json`, verifies HTTP 200-399 public HTTPS reachability,
and writes review-ready candidates to `data/use-cases-candidates.json`.

Never auto-publishes unreviewed content to `data/use-cases.json` or `index.html`.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
USE_CASES_PATH = ROOT / "data" / "use-cases.json"
CANDIDATES_PATH = ROOT / "data" / "use-cases-candidates.json"
D1_DB_ID = "f84f9d29-3ad9-4b37-b28e-3a78027d2f22"

HN_QUERIES = [
    "claude code workflow",
    "codex cli agent",
    "mcp server tool",
    "gemini cli workflow",
    "playwright mcp",
]

EXCLUDED_HOSTS = {
    "x.com", "twitter.com", "mobile.twitter.com", "reddit.com", "www.reddit.com",
    "youtube.com", "www.youtube.com", "youtu.be", "medium.com", "substack.com",
    "linkedin.com", "www.linkedin.com", "news.ycombinator.com", "t.co",
}


def is_safe_public_https(raw: str) -> bool:
    try:
        u = urllib.parse.urlsplit(str(raw or "").strip())
    except Exception:
        return False
    if u.scheme != "https" or not u.hostname:
        return False
    host = u.hostname.lower().strip("[]")
    if "." not in host or host == "localhost" or host.endswith((".local", ".internal")):
        return False
    if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host) or ":" in host:
        return False
    return True


def normalize_url(raw: str) -> str:
    u = urllib.parse.urlsplit(raw.strip())
    path = u.path.rstrip("/") or "/"
    return f"https://{u.hostname.lower()}{path}"


def infer_category(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ("invoice", "billing", "csv", "ledger", "accounting", "tax", "duckdb")):
        return "finance-billing"
    if any(k in t for k in ("security", "audit", "cve", "ssrf", "compliance", "wcag", "dpp", "vuln")):
        return "security-compliance"
    if any(k in t for k in ("seo", "marketing", "newsletter", "digest", "analytics", "ga4", "copy")):
        return "marketing-growth"
    if any(k in t for k in ("shopify", "amazon", "tariff", "hts", "ecommerce", "supplier")):
        return "ecommerce-sourcing"
    if any(k in t for k in ("paper", "arxiv", "research", "sec ", "filing", "earnings", "synthesis")):
        return "research-synthesis"
    if any(k in t for k in ("cron", "n8n", "slack", "webhook", "ops", "incident", "triage", "alert")):
        return "ops-automation"
    if any(k in t for k in ("calendar", "email", "inbox", "obsidian", "notes", "personal")):
        return "personal-admin"
    return "software-devops"


def infer_agents(text: str) -> list[str]:
    t = text.lower()
    found = []
    mapping = [
        ("claude-code", ("claude code", "claude-code", "anthropic")),
        ("codex", ("codex", "openai")),
        ("gemini-cli", ("gemini cli", "gemini-cli", "gemini")),
        ("mcp", ("mcp", "model context protocol")),
        ("playwright-mcp", ("playwright",)),
        ("github-actions", ("github action", "gh action", "ci/cd")),
        ("n8n", ("n8n",)),
        ("cursor", ("cursor",)),
        ("duckdb", ("duckdb",)),
    ]
    for aid, keys in mapping:
        if any(k in t for k in keys):
            found.append(aid)
    return found or ["mcp"]


def check_url_live(url: str, timeout: int = 8) -> bool:
    if not is_safe_public_https(url):
        return False
    req = urllib.request.Request(
        url,
        method="HEAD",
        headers={"User-Agent": "AGIScorecard-UseCaseScout/1.0 (+https://agiscorecard.com/)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return 200 <= r.status < 400
    except urllib.error.HTTPError as e:
        if e.code == 405:
            try:
                req_get = urllib.request.Request(
                    url,
                    method="GET",
                    headers={"User-Agent": "AGIScorecard-UseCaseScout/1.0 (+https://agiscorecard.com/)"},
                )
                with urllib.request.urlopen(req_get, timeout=timeout) as r2:
                    return 200 <= r2.status < 400
            except Exception:
                return False
        return False
    except Exception:
        return False


def fetch_hn_candidates(existing_urls: set[str], days: int = 14, min_points: int = 25, max_items: int = 10) -> list[dict[str, Any]]:
    cutoff = int((dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).timestamp())
    seen: set[str] = set(existing_urls)
    found: list[dict[str, Any]] = []

    for q in HN_QUERIES:
        params = urllib.parse.urlencode({
            "tags": "story",
            "query": q,
            "numericFilters": f"created_at_i>{cutoff},points>={min_points}",
            "hitsPerPage": 15,
        })
        api_url = f"https://hn.algolia.com/api/v1/search_by_date?{params}"
        try:
            req = urllib.request.Request(api_url, headers={"User-Agent": "AGIScorecard-UseCaseScout/1.0"})
            with urllib.request.urlopen(req, timeout=12) as r:
                hits = json.loads(r.read().decode("utf-8")).get("hits", [])
        except Exception:
            continue
        for h in hits:
            raw_url = str(h.get("url") or "").strip()
            title = str(h.get("title") or "").strip()
            if not raw_url or not title or not is_safe_public_https(raw_url):
                continue
            host = urllib.parse.urlsplit(raw_url).hostname.lower()
            if host in EXCLUDED_HOSTS:
                continue
            norm = normalize_url(raw_url)
            if norm in seen:
                continue
            if not check_url_live(raw_url):
                continue
            seen.add(norm)
            found.append({
                "source_channel": "hn_algolia",
                "title": title[:140],
                "source_url": raw_url,
                "source_name": host,
                "points": int(h.get("points") or 0),
                "hn_discussion": f"https://news.ycombinator.com/item?id={h.get('objectID')}",
                "suggested_category": infer_category(title),
                "suggested_agents": infer_agents(title + " " + raw_url),
                "discovered_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
                "status": "pending_editorial_review",
            })
            if len(found) >= max_items:
                return found
    return found


def fetch_d1_submissions(existing_urls: set[str]) -> list[dict[str, Any]]:
    account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not account_id or not token:
        return []
    api_url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/d1/database/{D1_DB_ID}/query"
    payload = json.dumps({
        "sql": "SELECT id, day, title, agent, category, source_url, prompt, failure_mode, lang FROM usecase_submissions WHERE status='pending_review' ORDER BY created_ts DESC LIMIT 20"
    }).encode("utf-8")
    req = urllib.request.Request(
        api_url,
        data=payload,
        method="POST",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            res = json.loads(r.read().decode("utf-8"))
        rows = res.get("result", [{}])[0].get("results", [])
    except Exception:
        return []
    out: list[dict[str, Any]] = []
    for row in rows:
        src = str(row.get("source_url") or "").strip()
        if not is_safe_public_https(src):
            continue
        if normalize_url(src) in existing_urls:
            continue
        out.append({
            "source_channel": "community_submit_d1",
            "submission_id": row.get("id"),
            "title": str(row.get("title") or "")[:140],
            "source_url": src,
            "source_name": urllib.parse.urlsplit(src).hostname.lower(),
            "suggested_category": row.get("category") or "software-devops",
            "suggested_agents": [row.get("agent") or "mcp"],
            "draft_prompt": row.get("prompt") or "",
            "draft_failure_mode": row.get("failure_mode") or "",
            "lang": row.get("lang") or "en",
            "discovered_at": row.get("day") or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
            "status": "pending_editorial_review",
        })
    return out


def merge_candidates(existing: list[dict[str, Any]], incoming: list[dict[str, Any]], published_urls: set[str], cap: int = 30) -> list[dict[str, Any]]:
    seen = set(published_urls)
    merged: list[dict[str, Any]] = []
    for item in incoming + existing:
        url = str(item.get("source_url") or "").strip()
        if not is_safe_public_https(url):
            continue
        norm = normalize_url(url)
        if norm in seen:
            continue
        seen.add(norm)
        merged.append(item)
        if len(merged) >= cap:
            break
    return merged


def selftest() -> int:
    assert is_safe_public_https("https://github.com/anthropics/claude-code")
    assert not is_safe_public_https("http://github.com/anthropics/claude-code")
    assert not is_safe_public_https("https://127.0.0.1/test")
    assert not is_safe_public_https("https://localhost/test")
    assert infer_category("DuckDB invoice CSV reconciler") == "finance-billing"
    assert infer_category("WCAG 2.2 compliance scanner") == "security-compliance"
    assert "claude-code" in infer_agents("Claude Code CI fix with Playwright MCP")
    merged = merge_candidates(
        [{"source_url": "https://github.com/a/old", "title": "Old"}],
        [{"source_url": "https://github.com/a/new", "title": "New"}, {"source_url": "https://github.com/a/published", "title": "Dup"}],
        {"https://github.com/a/published"},
    )
    assert len(merged) == 2 and merged[0]["source_url"] == "https://github.com/a/new"
    print("scout_use_cases selftest: OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    published = json.loads(USE_CASES_PATH.read_text(encoding="utf-8"))
    published_urls = {normalize_url(c["source_url"]) for c in published.get("cases", []) if is_safe_public_https(c.get("source_url", ""))}
    prev_doc = json.loads(CANDIDATES_PATH.read_text(encoding="utf-8")) if CANDIDATES_PATH.is_file() else {"candidates": []}
    prev_list = prev_doc.get("candidates", []) if isinstance(prev_doc, dict) else []

    existing_urls = set(published_urls) | {normalize_url(c["source_url"]) for c in prev_list if is_safe_public_https(c.get("source_url", ""))}
    hn_new = fetch_hn_candidates(existing_urls)
    d1_new = fetch_d1_submissions(existing_urls)
    incoming = d1_new + hn_new
    merged = merge_candidates(prev_list, incoming, published_urls, cap=30)

    payload = {
        "updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
        "policy": "Review-only candidate queue. Never auto-published without primary-source + failure-mode editorial verification.",
        "new_this_run": len(incoming),
        "total_pending": len(merged),
        "candidates": merged,
    }
    if "--write" in argv and incoming:
        CANDIDATES_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "hn_new": len(hn_new), "d1_new": len(d1_new), "total_pending": len(merged), "wrote": bool("--write" in argv and incoming)}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
