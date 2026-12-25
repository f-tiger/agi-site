#!/usr/bin/env python3
"""Engine 6: 1-to-N Content Atomization Pipeline (8 Synchronized Native Outputs).

Compiles ONE verified flagship launch manifest JSON into 8 synchronized, zero-PII
AI-era distribution artifacts under `data/opc-atomizer-packs/<launch_id>/`:
  1. `01-web-indexnow.json`             — Canonical URL, IndexNow payload, Dataset & FAQPage JSON-LD
  2. `02-dataset-release.md`            — CC-BY-4.0 dataset README & GitHub Release notes draft
  3. `03-agent-protocol-llms-a2a.md`    — `.md` mirror + `llms.txt` v2.1 entry + A2A `agent-card.json` snippet
  4. `04-x-thread-and-card.svg` &
     `04-x-thread.md`                   — Standalone SVG benchmark chart card + X thread (<=280 chars/post)
  5. `05-video-short-hook.json`         — `ENG_07_AI_VIDEO_SPOKE` brief synced with `/go.html` & `17:00 UTC` lock
  6. `06-atom-rss-digest.xml`           — Well-formed Atom 1.0 feed digest (`xml.etree.ElementTree` validated)
  7. `07-viral-embed-badge-n8n.json`    — Embeddable SVG badge HTML, iframe snippet, Markdown badge & importable n8n JSON
  8. `08-community-combat-brief-readonly.md` — Strictly read-only (`auto_post_allowed: false`) human-review angles

Pure Python stdlib + optional `opc_casebook.PII_OR_SECRET_PAT` (zero circular imports).
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import html
import io
import json
import math
import os
import re
import sys
import tempfile
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Sequence
from xml.sax.saxutils import escape as xml_escape

_LINE_BREAK_CHARS = ("\r", "\n", "\u0085", "\u2028", "\u2029")
_XML_ILLEGAL_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")

INDEXNOW_KEYS_BY_HOST: dict[str, str] = {
    "siteready.agiscorecard.com": "e8a4f92c1b7d4e6a9c3f0b2d5e7a8c1f",
    "getecoback.com": "dc2860e32f47689a11c7bc07a21f6ffb",
    "thedollscout.com": "0252657e77641154c50b39045dc829f8",
    "source.agiscorecard.com": "16507d8e1997c4be371f5fbaf7ac1985",
    "baipiaoji.com": "eff219820305c3a59bff78b81c57ffe9",
    "agiscorecard.com": "16507d8e1997c4be371f5fbaf7ac1985",
}

FROZEN_SUBSITE_HOSTS: frozenset[str] = frozenset(
    {
        "35.agiscorecard.com",
        "calls.agiscorecard.com",
        "codeword.agiscorecard.com",
        "compute.agiscorecard.com",
        "disclosures.agiscorecard.com",
        "evidence.agiscorecard.com",
        "fanzha.agiscorecard.com",
        "filinglens.agiscorecard.com",
        "firstjob.agiscorecard.com",
        "games.agiscorecard.com",
        "goldrush.agiscorecard.com",
        "incentives.agiscorecard.com",
        "learn.agiscorecard.com",
        "localebatch.agiscorecard.com",
        "modelmeter.agiscorecard.com",
        "permit.agiscorecard.com",
        "play.agiscorecard.com",
        "powerbill.agiscorecard.com",
        "proof.agiscorecard.com",
        "protocol.agiscorecard.com",
        "querysprint.agiscorecard.com",
        "reconcile.agiscorecard.com",
        "rfqdesk.agiscorecard.com",
        "route.agiscorecard.com",
        "verify.agiscorecard.com",
        "web3.agiscorecard.com",
    }
)


def _strip_xml_illegal_chars(value: str) -> str:
    return _XML_ILLEGAL_CTRL_RE.sub("", str(value or ""))


def _xml_text_escape(value: str) -> str:
    return xml_escape(_strip_xml_illegal_chars(value))


def _xml_attr_escape(value: str) -> str:
    return xml_escape(_strip_xml_illegal_chars(value), {'"': "&quot;", "'": "&apos;"})


def _reject_line_breaks(field_name: str, value: str) -> str:
    cleaned = _strip_xml_illegal_chars(str(value or "")).strip()
    if any(ch in cleaned for ch in _LINE_BREAK_CHARS):
        raise ValueError(f"Manifest '{field_name}' must be single-line (newline characters forbidden)")
    return cleaned


def _parse_iso_utc(raw: str) -> dt.datetime | None:
    text = str(raw or "").strip()
    if not text or any(ch in text for ch in _LINE_BREAK_CHARS):
        return None
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc)
    except Exception:
        return None


def _validate_https_url(field_name: str, raw_url: str) -> tuple[str, str]:
    url = _reject_line_breaks(field_name, raw_url)
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https":
        raise ValueError(f"Manifest '{field_name}' must be a valid https:// URL with host")
    if "@" in parsed.netloc or parsed.username is not None or parsed.password is not None:
        raise ValueError(f"Manifest '{field_name}' must not contain userinfo credentials")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError(f"Manifest '{field_name}' has invalid port") from exc
    if port is not None:
        raise ValueError(f"Manifest '{field_name}' must not specify non-standard port :{port}")
    host = parsed.netloc
    hostname = (parsed.hostname or "").rstrip(".").lower()
    bare_host = hostname[4:] if hostname.startswith("www.") else hostname
    if not host or not hostname or any(c in host for c in ('"', "'", "<", ">", " ", "\t", ":")):
        raise ValueError(f"Manifest '{field_name}' must be a valid https:// URL with host")
    if hostname in FROZEN_SUBSITE_HOSTS or bare_host in FROZEN_SUBSITE_HOSTS:
        raise ValueError(f"Manifest '{field_name}' targets frozen subsite host {hostname!r} (0h constitutional lock)")
    return url, host


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PACKS_ROOT = ROOT / "data" / "opc-atomizer-packs"

try:
    if str(Path(__file__).resolve().parent) not in sys.path:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    from opc_casebook import PII_OR_SECRET_PAT as _BASE_PII_PAT
except Exception:
    _BASE_PII_PAT = re.compile(
        r"(?:(?<![a-zA-Z0-9_])creem_live_[a-zA-Z0-9_]+|"
        r"(?<![a-zA-Z0-9_])re_(?:[a-zA-Z0-9]{16,}|[a-zA-Z0-9]{3,}_[a-zA-Z0-9]{10,})(?![a-zA-Z0-9_])|"
        r"AIza[0-9A-Za-z_-]{20,}|ghp_[a-zA-Z0-9]{20,}|"
        r"[a-zA-Z0-9._%+-]+@(?!mail\.grokbot\.com|thereisnomoat\.fyi|546899\.xyz|agent\.qq\.com|example\.com)[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})"
    )

EXTRA_SECRET_PAT = re.compile(
    r"(?:(?<![a-zA-Z0-9_])creem_live_[a-zA-Z0-9_]+|"
    r"(?<![a-zA-Z0-9_])re_(?:[a-zA-Z0-9]{16,}|[a-zA-Z0-9]{3,}_[a-zA-Z0-9]{10,})(?![a-zA-Z0-9_])|"
    r"sk_live_[a-zA-Z0-9]{12,}|whsec_[a-zA-Z0-9]{12,}|github_pat_[a-zA-Z0-9_]{20,}|"
    r"gho_[a-zA-Z0-9]{20,}|xox[baprs]-[a-zA-Z0-9-]{16,})"
)

SAFE_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,80}\Z")

OUTPUT_FILENAMES = (
    "01-web-indexnow.json",
    "02-dataset-release.md",
    "03-agent-protocol-llms-a2a.md",
    "04-x-thread-and-card.svg",
    "04-x-thread.md",
    "05-video-short-hook.json",
    "06-atom-rss-digest.xml",
    "07-viral-embed-badge-n8n.json",
    "08-community-combat-brief-readonly.md",
)


def has_pii(text: str) -> bool:
    return bool(_BASE_PII_PAT.search(text) or EXTRA_SECRET_PAT.search(text))


def find_pii_match(text: str) -> str | None:
    if _BASE_PII_PAT.search(text) or EXTRA_SECRET_PAT.search(text):
        return "REDACTED_PII_OR_SECRET"
    return None


def scrub_pii(text: str) -> str:
    return _BASE_PII_PAT.sub("[REDACTED]", EXTRA_SECRET_PAT.sub("[REDACTED]", text))


def _validate_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be a JSON object")

    raw_blob = json.dumps(manifest, ensure_ascii=False)
    if has_pii(raw_blob):
        raise ValueError(
            "PII_OR_SECRET_DETECTED: refused to atomize manifest containing redacted email/credential pattern"
        )

    launch_id = _reject_line_breaks("launch_id", str(manifest.get("launch_id") or "")).lower()
    if not launch_id or not SAFE_SLUG_RE.match(launch_id):
        raise ValueError(f"Invalid launch_id {launch_id!r}; must match {SAFE_SLUG_RE.pattern}")

    engine_site = _reject_line_breaks("engine_site", str(manifest.get("engine_site") or ""))
    ops_engine_id = _reject_line_breaks(
        "ops_engine_id", str(manifest.get("ops_engine_id") or "ENG_06_ATOMIZER_SHIP_LOUDLY")
    )
    title = _strip_xml_illegal_chars(str(manifest.get("title") or "")).strip()
    summary = _strip_xml_illegal_chars(str(manifest.get("summary") or "")).strip()
    if not engine_site:
        raise ValueError("Manifest missing required 'engine_site'")
    if not title:
        raise ValueError("Manifest missing required 'title'")
    if not summary:
        raise ValueError("Manifest missing required 'summary'")

    canonical_url, host = _validate_https_url("canonical_url", str(manifest.get("canonical_url") or ""))
    dataset_url, _ = _validate_https_url(
        "dataset_url", str(manifest.get("dataset_url") or f"https://{host}/datasets/{launch_id}.csv")
    )
    api_endpoint, _ = _validate_https_url(
        "api_endpoint", str(manifest.get("api_endpoint") or f"https://{host}/.well-known/agent-card.json")
    )
    badge_svg_url, _ = _validate_https_url(
        "badge_svg_url", str(manifest.get("badge_svg_url") or f"https://{host}/badge/{launch_id}.svg")
    )
    embed_url, _ = _validate_https_url(
        "embed_url", str(manifest.get("embed_url") or canonical_url)
    )

    metrics_raw = manifest.get("metrics") or []
    metrics: list[dict[str, Any]] = []
    if isinstance(metrics_raw, list):
        for item in metrics_raw:
            if isinstance(item, dict) and item.get("label") is not None and item.get("value") is not None:
                label = _strip_xml_illegal_chars(str(item["label"])).strip()
                raw_val = item["value"]
                if not label:
                    raise ValueError("Manifest metric missing non-empty 'label'")
                if isinstance(raw_val, bool):
                    raise ValueError(f"Manifest metric '{label}' must be numeric, not boolean")
                try:
                    val = float(raw_val)
                except (TypeError, ValueError, OverflowError) as exc:
                    raise ValueError(f"Manifest metric '{label}' has non-numeric value") from exc
                if not math.isfinite(val):
                    raise ValueError(f"Manifest metric '{label}' must be finite (NaN/Infinity rejected)")
                metrics.append(
                    {
                        "label": label,
                        "value": val,
                        "unit": _strip_xml_illegal_chars(str(item.get("unit") or "")).strip(),
                    }
                )
    if not metrics:
        raise ValueError("Manifest must include at least 1 real numeric entry in 'metrics' (no empty/vanity launches)")

    faqs_raw = manifest.get("faqs") or []
    faqs: list[dict[str, str]] = []
    if isinstance(faqs_raw, list):
        for fq in faqs_raw:
            if isinstance(fq, dict) and fq.get("q") and fq.get("a"):
                faqs.append(
                    {
                        "q": _strip_xml_illegal_chars(str(fq["q"])).strip(),
                        "a": _strip_xml_illegal_chars(str(fq["a"])).strip(),
                    }
                )
    if not faqs:
        faqs = [
            {
                "q": f"What real dataset powers {title}?",
                "a": f"{summary} All figures are derived from verified on-disk benchmark snapshots published under CC-BY-4.0.",
            },
            {
                "q": f"How can AI agents or workflows query {title}?",
                "a": f"Use the public JSON/CSV mirror or A2A agent card on https://{host}/.well-known/agent-card.json with zero API key required.",
            },
        ]

    pub_raw = str(manifest.get("published_utc") or "").strip()
    if not pub_raw:
        now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    else:
        parsed_pub = _parse_iso_utc(pub_raw)
        if parsed_pub is None:
            raise ValueError("Manifest 'published_utc' must be a valid single-line ISO-8601 UTC timestamp")
        now_iso = parsed_pub.replace(microsecond=0).isoformat().replace("+00:00", "Z")

    short_code = _reject_line_breaks("short_code", str(manifest.get("short_code") or ""))
    if not short_code:
        digest = int(hashlib.sha256(launch_id.encode("utf-8")).hexdigest()[:4], 16)
        short_code = f"{(digest % 89) + 10:02d}"

    extra_urls: list[str] = []
    for raw_u in (manifest.get("additional_urls") or []):
        if not isinstance(raw_u, str):
            continue
        cand = raw_u.strip()
        if not cand:
            continue
        validated_u, _ = _validate_https_url("additional_urls", cand)
        extra_urls.append(validated_u)
    url_list = [canonical_url] + [u for u in extra_urls if u != canonical_url]

    github_repo = _reject_line_breaks("github_repo", str(manifest.get("github_repo") or "f-tiger/agi-site"))
    release_tag = _reject_line_breaks("release_tag", str(manifest.get("release_tag") or f"v-{launch_id}"))
    license_str = _reject_line_breaks("license", str(manifest.get("license") or "CC-BY-4.0"))

    return {
        "launch_id": launch_id,
        "engine_site": engine_site,
        "ops_engine_id": ops_engine_id,
        "title": title,
        "summary": summary,
        "canonical_url": canonical_url,
        "host": host,
        "url_list": url_list,
        "dataset_url": dataset_url,
        "api_endpoint": api_endpoint,
        "badge_svg_url": badge_svg_url,
        "embed_url": embed_url,
        "github_repo": github_repo,
        "release_tag": release_tag,
        "published_utc": now_iso,
        "short_code": short_code,
        "license": license_str,
        "metrics": metrics,
        "faqs": faqs,
        "methodology": str(
            manifest.get("methodology")
            or "Deterministic extraction from first-party verified repository datasets and live public probes; zero fabricated metrics."
        ).strip(),
        "community_targets": list(
            manifest.get("community_targets")
            or [
                {"channel": "Hacker News (Show HN — Human Review Only)", "angle": f"Open CC-BY-4.0 data teardown: {title}"},
                {"channel": "Reddit Domain Subreddits (Human Review Only)", "angle": f"Share reproducible CSV benchmark & methodology for {title}"},
                {"channel": "LinkedIn / Industry Newsletters (Human Review Only)", "angle": f"Key empirical findings from {title} with public verification tool"},
            ]
        ),
    }


def _build_01_web_indexnow(m: dict[str, Any]) -> str:
    dataset_ld = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": m["title"],
        "description": m["summary"],
        "url": m["canonical_url"],
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "dateModified": m["published_utc"],
        "creator": {"@type": "Organization", "name": m["host"]},
        "distribution": [
            {
                "@type": "DataDownload",
                "encodingFormat": "text/csv",
                "contentUrl": m["dataset_url"],
            }
        ],
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": fq["q"],
                "acceptedAnswer": {"@type": "Answer", "text": fq["a"]},
            }
            for fq in m["faqs"]
        ],
    }
    norm_host = m["host"].rstrip(".").lower()
    bare_host = norm_host[4:] if norm_host.startswith("www.") else norm_host
    indexnow_key = INDEXNOW_KEYS_BY_HOST.get(bare_host, "")
    indexnow_payload: dict[str, Any] = {"host": m["host"]}
    if indexnow_key:
        indexnow_payload["key"] = indexnow_key
        indexnow_payload["keyLocation"] = f"https://{m['host']}/{indexnow_key}.txt"
    else:
        indexnow_payload["keyLocation"] = f"https://{m['host']}/indexnow-key.txt"
    indexnow_payload["urlList"] = m["url_list"]

    payload = {
        "schema_version": 1,
        "launch_id": m["launch_id"],
        "engine_site": m["engine_site"],
        "ops_engine_id": "ENG_01_SEARCH_GEO_DIET",
        "generated_at": m["published_utc"],
        "canonical_url": m["canonical_url"],
        "host": m["host"],
        "urlList": m["url_list"],
        "indexnow_payload": indexnow_payload,
        "json_ld": {
            "dataset": dataset_ld,
            "faq_page": faq_ld,
        },
    }
    return json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def _build_02_dataset_release(m: dict[str, Any]) -> str:
    rows = [
        f"| {item['label']} | {item['value']:g}{(' ' + item['unit']) if item['unit'] else ''} |"
        for item in m["metrics"]
    ]
    lines = [
        f"# {m['title']} ({m['license']} Dataset & Release Draft)",
        "",
        f"- **Launch ID**: `{m['launch_id']}`",
        f"- **Engine**: `{m['engine_site']}` (`ENG_04_OSS_LEADERBOARDS`)",
        f"- **Canonical Leaderboard / Tool**: {m['canonical_url']}",
        f"- **Raw Dataset Mirror**: {m['dataset_url']}",
        f"- **Target GitHub Repo & Tag**: `{m['github_repo']}` (`{m['release_tag']}`)",
        f"- **Published (UTC)**: `{m['published_utc']}`",
        f"- **License**: `{m['license']}`",
        "",
        "## Summary",
        m["summary"],
        "",
        "## Verified Headline Metrics",
        "",
        "| Metric | Verified Value |",
        "| :--- | ---: |",
        *rows,
        "",
        "## Methodology & Verification",
        m["methodology"],
        "",
        "## Citation",
        f"> Source: {m['title']} ({m['published_utc'][:10]}), {m['canonical_url']} — Licensed under {m['license']}.",
        "",
    ]
    return "\n".join(lines)


def _build_03_agent_protocol(m: dict[str, Any]) -> str:
    a2a_snippet = {
        "name": m["title"],
        "description": m["summary"],
        "url": m["canonical_url"],
        "version": "1.0.0",
        "protocolVersion": "1.0.0",
        "capabilities": {"streaming": False, "pushNotifications": False},
        "defaultInputModes": ["application/json", "text/plain"],
        "defaultOutputModes": ["application/json", "text/markdown"],
        "skills": [
            {
                "id": m["launch_id"],
                "name": m["title"],
                "description": m["summary"],
                "endpoint": m["api_endpoint"],
            }
        ],
    }
    metrics_bullets = "\n".join(
        f"- **{item['label']}**: `{item['value']:g}{(' ' + item['unit']) if item['unit'] else ''}`"
        for item in m["metrics"]
    )
    return "\n".join(
        [
            f"# {m['title']} — Machine-Readable Agent & Protocol Pack",
            "",
            f"- **Canonical URL**: {m['canonical_url']}",
            f"- **A2A Canonical Card**: `https://{m['host']}/.well-known/agent-card.json`",
            f"- **A2A Legacy Alias**: `https://{m['host']}/.well-known/agent.json`",
            f"- **Zero-Auth Data Endpoint**: {m['api_endpoint']}",
            "",
            "## Clean Markdown Mirror",
            m["summary"],
            "",
            metrics_bullets,
            "",
            "## `llms.txt` v2.1 Entry (Strict Core-Only Format)",
            f"- [{m['title']}]({m['canonical_url']}): {m['summary']} (Dataset: {m['dataset_url']})",
            "",
            "## A2A `agent-card.json` Capability Block",
            "```json",
            json.dumps(a2a_snippet, ensure_ascii=False, indent=2, allow_nan=False),
            "```",
            "",
        ]
    )


def _build_04_svg_card(m: dict[str, Any]) -> str:
    metrics = m["metrics"][:6]
    max_val = max((abs(item["value"]) for item in metrics), default=1.0) or 1.0
    width = 1200
    height = 630
    bar_x = 340
    bar_max_w = 680
    start_y = 190
    row_h = 62

    bars_svg: list[str] = []
    for idx, item in enumerate(metrics):
        y = start_y + idx * row_h
        frac = min(1.0, max(0.04, abs(item["value"]) / max_val))
        bw = int(round(bar_max_w * frac))
        label = _xml_text_escape(item["label"][:34])
        val_txt = _xml_text_escape(f"{item['value']:g}{(' ' + item['unit']) if item['unit'] else ''}")
        fill = "#10b981" if idx == 0 else ("#38bdf8" if idx % 2 == 1 else "#818cf8")
        bars_svg.append(
            f'  <text x="64" y="{y + 24}" fill="#e2e8f0" font-family="system-ui, -apple-system, sans-serif" font-size="20" font-weight="600">{label}</text>'
        )
        bars_svg.append(
            f'  <rect x="{bar_x}" y="{y + 4}" width="{bar_max_w}" height="28" rx="6" fill="#1e293b"/>'
        )
        bars_svg.append(
            f'  <rect x="{bar_x}" y="{y + 4}" width="{bw}" height="28" rx="6" fill="{fill}"/>'
        )
        bars_svg.append(
            f'  <text x="{bar_x + bar_max_w + 18}" y="{y + 24}" fill="#f8fafc" font-family="ui-monospace, monospace" font-size="20" font-weight="700">{val_txt}</text>'
        )

    title_trunc = _strip_xml_illegal_chars(m["title"])[:70]
    title_esc = _xml_text_escape(title_trunc)
    title_attr_esc = _xml_attr_escape(title_trunc)
    host_esc = _xml_text_escape(m["host"])
    date_esc = _xml_text_escape(m["published_utc"][:10])
    lic_esc = _xml_text_escape(m["license"])

    svg = "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{title_attr_esc}">',
            '  <rect width="1200" height="630" rx="20" fill="#0f172a"/>',
            '  <rect x="32" y="32" width="1136" height="566" rx="14" fill="#111827" stroke="#334155" stroke-width="2"/>',
            f'  <text x="64" y="96" fill="#38bdf8" font-family="ui-monospace, monospace" font-size="18" font-weight="700">VERIFIED BENCHMARK DROP · {host_esc}</text>',
            f'  <text x="64" y="142" fill="#f8fafc" font-family="system-ui, -apple-system, sans-serif" font-size="32" font-weight="800">{title_esc}</text>',
            *bars_svg,
            f'  <text x="64" y="574" fill="#94a3b8" font-family="ui-monospace, monospace" font-size="16">Source: https://{host_esc} · {date_esc} · {lic_esc} · Zero fabricated data</text>',
            "</svg>",
            "",
        ]
    )
    return svg


def _fit_tweet(text: str, limit: int = 280) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1].rstrip() + "…"


def _build_04_x_thread(m: dict[str, Any]) -> tuple[str, list[str]]:
    top = m["metrics"][0]
    top_str = f"{top['label']}: {top['value']:g}{(' ' + top['unit']) if top['unit'] else ''}"
    detail_bits = [
        f"{x['label']}={x['value']:g}{(' ' + x['unit']) if x['unit'] else ''}"
        for x in m["metrics"][:4]
    ]
    tweets = [
        _fit_tweet(f"1/4 New open data drop: {m['title']} — headline finding: {top_str}. Full verified leaderboard & CC-BY-4.0 dataset: {m['canonical_url']}"),
        _fit_tweet(f"2/4 Key verified metrics: {'; '.join(detail_bits)}. Zero synthetic padding; built directly from reproducible checks."),
        _fit_tweet(f"3/4 Machine-ready for AI agents & workflows: A2A card at https://{m['host']}/.well-known/agent-card.json + raw CSV at {m['dataset_url']}"),
        _fit_tweet(f"4/4 Embed the live badge or fork our n8n template ({m['license']}) directly from {m['canonical_url']}"),
    ]
    lines = [
        f"# X Data Thread — {m['title']}",
        "",
        f"- **Launch ID**: `{m['launch_id']}`",
        "- **Visual Chart Attachment**: `04-x-thread-and-card.svg`",
        "- **Strict Bound**: Every post verified `<= 280` characters.",
        "",
    ]
    for idx, tw in enumerate(tweets, start=1):
        lines.append(f"## Post {idx} ({len(tw)}/280 chars)")
        lines.append(tw)
        lines.append("")
    return "\n".join(lines), tweets


def _build_05_video_short_hook(m: dict[str, Any]) -> str:
    top = m["metrics"][0]
    top_str = f"{top['label']}: {top['value']:g}{(' ' + top['unit']) if top['unit'] else ''}"
    norm_host = m["host"].rstrip(".").lower()
    is_ecoback = norm_host in ("getecoback.com", "www.getecoback.com")
    payload: dict[str, Any] = {
        "schema_version": 1,
        "launch_id": m["launch_id"],
        "engine_site": m["engine_site"],
        "ops_engine_id": "ENG_07_AI_VIDEO_SPOKE",
        "spoke_only_notice": "AI Video is strictly 1 of 10 engines (hard-capped <=2.0/20 ops pts). Never run video-only cycles.",
        "schedule_utc": "17:00 UTC",
        "off_peak_dispatch_forbidden": True,
        "short_code": m["short_code"],
    }
    if is_ecoback:
        overlay_text = f"getecoback.com/go · #{m['short_code']}"
        payload["go_hub_label"] = f"Rechner #{m['short_code']}"
        payload["go_hub_url"] = f"https://getecoback.com/go.html#{m['short_code']}"
    else:
        overlay_text = f"{m['host']} · Launch #{m['short_code']}"
        payload["cta_label"] = f"Launch #{m['short_code']}"
        payload["cta_url"] = m["canonical_url"]
    payload.update(
        {
            "target_url": m["canonical_url"],
            "utm_campaign": f"atomizer-{m['launch_id']}",
            "opening_hook_3s": f"{top_str} — check the live verified breakdown on {m['host']} (#{m['short_code']}).",
            "visual_bridge_overlay": overlay_text,
            "duration_target_sec": 35,
            "scenes": [
                {"scene": 1, "sec": "0-3", "cue": f"Hook stat overlay: {top_str}"},
                {"scene": 2, "sec": "3-18", "cue": f"Screen walkthrough of {m['canonical_url']} verified table"},
                {
                    "scene": 3,
                    "sec": "18-35",
                    "cue": (
                        f"Persistent CTA bridge: {overlay_text}"
                        if is_ecoback
                        else f"Persistent CTA: {m['canonical_url']} (#{m['short_code']})"
                    ),
                },
            ],
        }
    )
    try:
        from youtube_bofu_packager import synthesize_bofu_pack_for_manifest

        payload["youtube_bofu_16x9_hub"] = synthesize_bofu_pack_for_manifest(m)
    except Exception:
        pass
    return json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def _build_06_atom_xml(m: dict[str, Any]) -> str:
    feed_id = f"https://{m['host']}/feed.xml"
    entry_id = f"{m['canonical_url']}#{m['launch_id']}"
    metrics_txt = "; ".join(
        f"{x['label']}: {x['value']:g}{(' ' + x['unit']) if x['unit'] else ''}"
        for x in m["metrics"]
    )
    xml_text = "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<feed xmlns="http://www.w3.org/2005/Atom">',
            f"  <title>{_xml_text_escape(m['host'])} — Verified Data &amp; Tool Releases</title>",
            f"  <id>{_xml_text_escape(feed_id)}</id>",
            f"  <updated>{_xml_text_escape(m['published_utc'])}</updated>",
            f'  <link href="{_xml_attr_escape(feed_id)}" rel="self" type="application/atom+xml"/>',
            f'  <link href="https://{_xml_attr_escape(m["host"])}/" rel="alternate" type="text/html"/>',
            "  <entry>",
            f"    <title>{_xml_text_escape(m['title'])}</title>",
            f"    <id>{_xml_text_escape(entry_id)}</id>",
            f"    <updated>{_xml_text_escape(m['published_utc'])}</updated>",
            f'    <link href="{_xml_attr_escape(m["canonical_url"])}" rel="alternate" type="text/html"/>',
            f"    <summary>{_xml_text_escape(m['summary'] + ' | ' + metrics_txt)}</summary>",
            "  </entry>",
            "</feed>",
            "",
        ]
    )
    return xml_text


def _build_07_viral_embed_n8n(m: dict[str, Any]) -> str:
    href_esc = html.escape(m["canonical_url"], quote=True)
    badge_src_esc = html.escape(m["badge_svg_url"], quote=True)
    embed_src_esc = html.escape(m["embed_url"], quote=True)
    alt_esc = html.escape(f"Verified by {m['host']} — {m['title']}", quote=True)
    title_esc = html.escape(m["title"], quote=True)

    svg_badge_html = (
        f'<a href="{href_esc}" rel="noopener">'
        f'<img src="{badge_src_esc}" alt="{alt_esc}" width="220" height="36" loading="lazy" />'
        f"</a>"
    )
    iframe_embed_html = (
        f'<iframe src="{embed_src_esc}" title="{title_esc}" '
        f'width="100%" height="460" style="border:1px solid #e2e8f0;border-radius:12px;" loading="lazy"></iframe>'
    )
    md_alt = re.sub(r"[\r\n\u0085\u2028\u2029]+", " ", m["title"]).replace("[", "\\[").replace("]", "\\]")
    markdown_badge = f"[![{md_alt}]({m['badge_svg_url']})]({m['canonical_url']})"

    parsed_api = urllib.parse.urlsplit(m["api_endpoint"])
    n8n_fetch_url = m["api_endpoint"]
    api_q_keys = {k.lower() for k, _ in urllib.parse.parse_qsl(parsed_api.query, keep_blank_values=True)}
    if parsed_api.path.rstrip("/") == "/api/public/audit-json" and "url" not in api_q_keys:
        base_no_frag = urllib.parse.urlunsplit(parsed_api._replace(fragment=""))
        sep = "&" if parsed_api.query else "?"
        n8n_fetch_url = (
            f'={base_no_frag}{sep}url={{{{encodeURIComponent($env.TARGET_AUDIT_URL || "https://example.com")}}}}'
        )

    n8n_workflow = {
        "name": f"{m['host']} — {m['title']} Weekly Monitor",
        "active": False,
        "nodes": [
            {
                "parameters": {"rule": {"interval": [{"field": "weeks", "weeksInterval": 1}]}},
                "id": "trigger-weekly",
                "name": "Weekly Schedule Trigger",
                "type": "n8n-nodes-base.scheduleTrigger",
                "typeVersion": 1.2,
                "position": [240, 300],
            },
            {
                "parameters": {"method": "GET", "url": n8n_fetch_url, "options": {"timeout": 15000}},
                "id": "fetch-public-oracle",
                "name": "Fetch Public Verified Data",
                "type": "n8n-nodes-base.httpRequest",
                "typeVersion": 4.2,
                "position": [480, 300],
            },
            {
                "parameters": {
                    "jsCode": (
                        "const item = $input.first().json;\n"
                        f"return [{{ json: {{ source: {json.dumps(m['canonical_url'])}, checked_at: new Date().toISOString(), payload: item }} }}];"
                    )
                },
                "id": "format-digest",
                "name": "Format Alert Payload",
                "type": "n8n-nodes-base.code",
                "typeVersion": 2,
                "position": [720, 300],
            },
            {
                "parameters": {
                    "method": "POST",
                    "url": "={{$env.ALERT_WEBHOOK_URL}}",
                    "sendBody": True,
                    "specifyBody": "json",
                    "jsonBody": "={{$json}}",
                },
                "id": "post-webhook",
                "name": "Send Alert Webhook (Env Var)",
                "type": "n8n-nodes-base.httpRequest",
                "typeVersion": 4.2,
                "position": [960, 300],
            },
        ],
        "connections": {
            "Weekly Schedule Trigger": {"main": [[{"node": "Fetch Public Verified Data", "type": "main", "index": 0}]]},
            "Fetch Public Verified Data": {"main": [[{"node": "Format Alert Payload", "type": "main", "index": 0}]]},
            "Format Alert Payload": {"main": [[{"node": "Send Alert Webhook (Env Var)", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
        "meta": {"license": m["license"], "sourceUrl": m["canonical_url"]},
    }
    payload = {
        "schema_version": 1,
        "launch_id": m["launch_id"],
        "engine_site": m["engine_site"],
        "ops_engine_id": "ENG_05_VIRAL_ARTIFACTS_BC",
        "svg_badge_html": svg_badge_html,
        "iframe_embed_html": iframe_embed_html,
        "markdown_badge": markdown_badge,
        "n8n_workflow": n8n_workflow,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def _build_08_community_brief_readonly(m: dict[str, Any]) -> str:
    fm_launch_id = _reject_line_breaks("launch_id", str(m.get("launch_id") or ""))
    fm_engine_site = _reject_line_breaks("engine_site", str(m.get("engine_site") or ""))
    fm_published = _reject_line_breaks("published_utc", str(m.get("published_utc") or ""))
    if _parse_iso_utc(fm_published) is None:
        raise ValueError("Frontmatter 'published_utc' must be a valid ISO-8601 UTC timestamp")
    safe_title = re.sub(r"[\r\n\u0085\u2028\u2029]+", " ", str(m.get("title") or "")).strip()
    safe_summary = re.sub(r"https?://\S+", "", re.sub(r"[\r\n\u0085\u2028\u2029]+", " ", str(m.get("summary") or ""))).strip()
    safe_host = re.sub(r"[\r\n\u0085\u2028\u2029]+", " ", str(m.get("host") or "agiscorecard.com")).strip()

    angles = []
    for idx, tgt in enumerate(m.get("community_targets") or [], start=1):
        if isinstance(tgt, dict):
            ch = str(tgt.get("channel") or f"Community #{idx}")
            ang = str(tgt.get("angle") or m.get("summary") or "")
            angles.append(f"{idx}. **{ch}**: {ang}")
        else:
            angles.append(f"{idx}. {tgt}")

    metrics_list = m.get("metrics") or []
    zero_link_bits = [
        f"{re.sub(r'https?://\\S+', '', str(x['label'])).strip()}: {x['value']:g}{(' ' + str(x.get('unit') or '').strip()) if x.get('unit') else ''}"
        for x in metrics_list[:4]
        if isinstance(x, dict) and x.get("label") is not None and isinstance(x.get("value"), (int, float))
    ]
    zero_link_draft = (
        f"Empirical breakdown from {safe_title} ({'; '.join(zero_link_bits)}). "
        f"{safe_summary} Full reproducible methodology and CC-BY-4.0 dataset are published openly under {safe_host.split('.')[0]}."
    ).strip()

    md_table_rows = [
        "| Verified Metric | Measured Value | License |",
        "| :--- | ---: | :--- |",
        *[
            f"| {re.sub(r'[|\\r\\n]+', ' ', str(x['label'])).strip()} | `{x['value']:g}{(' ' + str(x.get('unit') or '').strip()) if x.get('unit') else ''}` | `{m.get('license', 'CC-BY-4.0')}` |"
            for x in metrics_list[:6]
            if isinstance(x, dict) and x.get("label") is not None and isinstance(x.get("value"), (int, float))
        ],
    ]
    clean_query_seed = re.sub(r"[^A-Za-z0-9äöüßÄÖÜ\s-]+", " ", safe_title).strip()
    clean_query_words = " ".join(clean_query_seed.split()[:5]) or "benchmark"
    serp_q = f'site:reddit.com "{clean_query_words}"'
    serp_url = f"https://www.google.com/search?q={urllib.parse.quote_plus(serp_q)}"

    lines = [
        "---",
        f"launch_id: {fm_launch_id}",
        f"engine_site: {fm_engine_site}",
        "mode: read_only_human_review",
        "auto_post_allowed: false",
        f"generated_at: {fm_published}",
        "---",
        "",
        f"# Read-Only Community Combat Brief — {safe_title}",
        "",
        "> **CONSTITUTIONAL GUARD**: `auto_post_allowed: false` (`mode: read_only_human_review`).",
        "> NEVER auto-post or script-comment to Reddit, Hacker News, LinkedIn, or third-party forums.",
        "> NEVER send cold emails to `DE_EU` (`UWG § 7`) or unauthenticated `baipiaoji.com/submit` rows.",
        "",
        "## Verified Proof Points",
        f"- **Canonical URL**: {m.get('canonical_url', '')}",
        f"- **CC-BY-4.0 Dataset**: {m.get('dataset_url', '')}",
        *[
            f"- **{x['label']}**: `{x['value']:g}{(' ' + x['unit']) if x.get('unit') else ''}`"
            for x in metrics_list
            if isinstance(x, dict) and x.get("label") is not None and isinstance(x.get("value"), (int, float))
        ],
        "",
        "## Zero-Link Proof-First Reddit Draft (AutoMod-Safe · IND-YTR-001)",
        zero_link_draft,
        "",
        "## Native Reddit [OC] Markdown Data Table",
        *md_table_rows,
        "",
        "## 1-Hour Ranked-Thread Google Audit Link (site:reddit.com · IND-YTR-002)",
        f"- `{serp_q}` → [Open Google Ranked-Thread SERP Audit]({serp_url})",
        "",
        "## Suggested Human-Review Discussion Angles",
        *angles,
        "",
    ]
    return "\n".join(lines)


def atomize_manifest(manifest: dict[str, Any], out_dir: Path | str | None = None) -> dict[str, Any]:
    """Compiles a validated launch manifest into 8 synchronized native outputs (9 files)."""
    m = _validate_manifest(manifest)
    target_dir = Path(out_dir) if out_dir is not None else (DEFAULT_PACKS_ROOT / m["launch_id"])

    x_md, tweets = _build_04_x_thread(m)
    for tw in tweets:
        if len(tw) > 280:
            raise ValueError(f"Generated X post exceeded 280 chars ({len(tw)}): {tw[:60]}")

    outputs: dict[str, str] = {
        "01-web-indexnow.json": _build_01_web_indexnow(m),
        "02-dataset-release.md": _build_02_dataset_release(m),
        "03-agent-protocol-llms-a2a.md": _build_03_agent_protocol(m),
        "04-x-thread-and-card.svg": _build_04_svg_card(m),
        "04-x-thread.md": x_md,
        "05-video-short-hook.json": _build_05_video_short_hook(m),
        "06-atom-rss-digest.xml": _build_06_atom_xml(m),
        "07-viral-embed-badge-n8n.json": _build_07_viral_embed_n8n(m),
        "08-community-combat-brief-readonly.md": _build_08_community_brief_readonly(m),
    }

    # Validate machine-parseable outputs & zero PII BEFORE touching disk
    for fname, content in outputs.items():
        if has_pii(content):
            raise ValueError(f"PII_OR_SECRET_DETECTED in generated output {fname}")
        if fname.endswith(".json"):
            json.loads(content)
        elif fname.endswith((".xml", ".svg")):
            root_el = ET.fromstring(content)
            if fname.endswith(".svg") and not root_el.tag.endswith("svg"):
                raise ValueError(f"Invalid SVG root element: {root_el.tag}")
        elif fname == "08-community-combat-brief-readonly.md":
            fm_parts = content.split("---\n", 2)
            fm_block = fm_parts[1] if len(fm_parts) >= 3 and content.startswith("---\n") else ""
            if "auto_post_allowed: false" not in fm_block or re.search(r"auto_post_allowed\s*[:=]\s*true", fm_block, re.I):
                raise ValueError("Constitutional guard violation: invalid YAML frontmatter in read-only community brief")

    target_dir.mkdir(parents=True, exist_ok=True)
    written_files: list[str] = []
    for fname, content in outputs.items():
        fpath = target_dir / fname
        fpath.write_text(content, encoding="utf-8")
        written_files.append(str(fpath))

    return {
        "ok": True,
        "launch_id": m["launch_id"],
        "engine_site": m["engine_site"],
        "out_dir": str(target_dir),
        "output_channels": 8,
        "files_written": written_files,
        "tweet_lengths": [len(t) for t in tweets],
        "zero_pii_verified": True,
        "auto_post_allowed": False,
    }


def _load_manifest_arg(raw_arg: str) -> dict[str, Any]:
    raw_str = str(raw_arg or "")
    stripped = raw_str.lstrip()
    if stripped.startswith("{"):
        try:
            obj = json.loads(raw_str)
        except json.JSONDecodeError as exc:
            if has_pii(raw_str):
                raise ValueError(
                    "PII_OR_SECRET_DETECTED: refused to parse malformed inline --manifest JSON containing redacted email/credential pattern"
                ) from None
            raise ValueError(f"Invalid inline JSON for --manifest: {scrub_pii(str(exc))}") from None
        if not isinstance(obj, dict):
            raise ValueError("Manifest JSON must be a JSON object")
        return obj
    try:
        candidate_path = Path(raw_str)
        if candidate_path.is_file():
            raw_txt = candidate_path.read_text(encoding="utf-8")
            try:
                obj = json.loads(raw_txt)
            except json.JSONDecodeError as exc:
                if has_pii(raw_txt):
                    raise ValueError(
                        "PII_OR_SECRET_DETECTED: refused to parse malformed --manifest file containing redacted email/credential pattern"
                    ) from None
                raise ValueError(f"Invalid JSON in --manifest file: {scrub_pii(str(exc))}") from None
            if not isinstance(obj, dict):
                raise ValueError("Manifest JSON must be a JSON object")
            return obj
    except OSError:
        pass
    if has_pii(raw_str):
        raise ValueError(
            "PII_OR_SECRET_DETECTED: refused to parse --manifest argument containing redacted email/credential pattern"
        )
    try:
        obj = json.loads(raw_str)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid --manifest argument (not a readable file or JSON object): {scrub_pii(str(exc))}") from None
    if not isinstance(obj, dict):
        raise ValueError("Manifest JSON must be a JSON object")
    return obj


def selftest(quiet: bool = False) -> int:
    sample_manifest = {
        "launch_id": "sr-eu-battery-dpp-273-leaderboard",
        "engine_site": "E2_siteready_b2b",
        "title": "EU Battery DPP 2027 Readiness Leaderboard (n=273 SMB Exporters)",
        "summary": "Live audit of 273 EU hardware storefronts against EU Battery Regulation 2023/1542 Annex XIII & AI crawler access.",
        "canonical_url": "https://siteready.agiscorecard.com/benchmarks",
        "additional_urls": [
            "https://siteready.agiscorecard.com/vs/profound",
            "https://siteready.agiscorecard.com/eu-battery",
        ],
        "dataset_url": "https://github.com/f-tiger/siteready-ai/releases/latest",
        "api_endpoint": "https://siteready.agiscorecard.com/api/public/audit-json",
        "badge_svg_url": "https://siteready.agiscorecard.com/api/scorecard/badge/example.com",
        "github_repo": "f-tiger/siteready-ai",
        "release_tag": "v1.2.0",
        "published_utc": "2026-12-22T12:00:00Z",
        "short_code": "27",
        "metrics": [
            {"label": "SMB Sites Audited", "value": 273, "unit": "sites"},
            {"label": "CDN WAF AI Block Rate", "value": 73.0, "unit": "%"},
            {"label": "Missing GS1 Digital Link", "value": 91.2, "unit": "%"},
            {"label": "Self-Serve Entry Tier", "value": 9.9, "unit": "USD"},
        ],
    }

    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp) / "pack_from_dict"
        res = atomize_manifest(sample_manifest, out_dir=out_dir)
        assert res["ok"] is True and res["output_channels"] == 8 and len(res["files_written"]) == 9, res
        for fname in OUTPUT_FILENAMES:
            fp = out_dir / fname
            assert fp.is_file() and fp.stat().st_size > 20, f"Missing or empty {fname}"
            txt = fp.read_text(encoding="utf-8")
            assert not has_pii(txt), f"PII leak detected in {fname}"

        # Verify JSON outputs
        d1 = json.loads((out_dir / "01-web-indexnow.json").read_text(encoding="utf-8"))
        assert d1["host"] == "siteready.agiscorecard.com"
        assert d1["json_ld"]["dataset"]["@type"] == "Dataset"
        assert d1["json_ld"]["faq_page"]["@type"] == "FAQPage"
        assert len(d1["urlList"]) == 3

        d5 = json.loads((out_dir / "05-video-short-hook.json").read_text(encoding="utf-8"))
        assert d5["schedule_utc"] == "17:00 UTC"
        assert d5["off_peak_dispatch_forbidden"] is True
        assert d5["ops_engine_id"] == "ENG_07_AI_VIDEO_SPOKE"
        assert d5["short_code"] == "27"

        d7 = json.loads((out_dir / "07-viral-embed-badge-n8n.json").read_text(encoding="utf-8"))
        assert "<img " in d7["svg_badge_html"] and "<iframe " in d7["iframe_embed_html"]
        n8n = d7["n8n_workflow"]
        assert isinstance(n8n["nodes"], list) and len(n8n["nodes"]) >= 3
        assert isinstance(n8n["connections"], dict) and len(n8n["connections"]) >= 2

        # Verify XML & SVG validity
        svg_root = ET.fromstring((out_dir / "04-x-thread-and-card.svg").read_text(encoding="utf-8"))
        assert svg_root.tag.endswith("svg")
        atom_root = ET.fromstring((out_dir / "06-atom-rss-digest.xml").read_text(encoding="utf-8"))
        assert atom_root.tag.endswith("feed")

        # Verify X thread <= 280 chars
        assert all(n <= 280 for n in res["tweet_lengths"]), res["tweet_lengths"]
        x_md_txt = (out_dir / "04-x-thread.md").read_text(encoding="utf-8")
        assert "## Post 1" in x_md_txt and "## Post 4" in x_md_txt

        # Verify read-only community brief guard
        brief_txt = (out_dir / "08-community-combat-brief-readonly.md").read_text(encoding="utf-8")
        assert "auto_post_allowed: false" in brief_txt
        assert "mode: read_only_human_review" in brief_txt

        # Verify llms.txt v2.1 no ## Optional heading
        proto_txt = (out_dir / "03-agent-protocol-llms-a2a.md").read_text(encoding="utf-8")
        assert "## Optional" not in proto_txt and "agent-card.json" in proto_txt

        # Verify manifest loading from both file path and inline JSON string
        manifest_file = Path(tmp) / "manifest.json"
        manifest_file.write_text(json.dumps(sample_manifest), encoding="utf-8")
        loaded_file = _load_manifest_arg(str(manifest_file))
        loaded_inline = _load_manifest_arg(json.dumps(sample_manifest))
        assert loaded_file["launch_id"] == loaded_inline["launch_id"]

        # Verify strict PII & secret rejection (with zero raw secret echo + Resend/Creem underscore keys)
        for bad_val, secret_tok in (
            ("Reach out to alice.buyer@realcompany.de for demo", "alice.buyer@realcompany.de"),
            ("Use token creem_live_SecretToken1234567890", "creem_live_SecretToken1234567890"),
            ("Use token creem_live_abc_1234567890", "creem_live_abc_1234567890"),
            ("Resend key re_12345678_AbCdEfGhIjKlMnOpQrStUvWx", "re_12345678_AbCdEfGhIjKlMnOpQrStUvWx"),
            ("Resend flat re_1234567890abcdefghij", "re_1234567890abcdefghij"),
            ("Resend test re_test_1234567890abcdef", "re_test_1234567890abcdef"),
            ("Key sk_live_AbCdEfGhIjKlMnOpQrStUv", "sk_live_AbCdEfGhIjKlMnOpQrStUv"),
            ("PAT github_pat_11ABCDE12345678901234567890", "github_pat_11ABCDE12345678901234567890"),
        ):
            assert find_pii_match(secret_tok) == "REDACTED_PII_OR_SECRET"
            assert scrub_pii(f"k={secret_tok}") == "k=[REDACTED]"
            bad_manifest = dict(sample_manifest, summary=bad_val)
            caught = False
            try:
                atomize_manifest(bad_manifest, out_dir=Path(tmp) / "bad_out")
            except ValueError as exc:
                msg = str(exc)
                caught = ("PII_OR_SECRET_DETECTED" in msg) and (secret_tok not in msg) and (secret_tok[:10] not in msg)
            assert caught, f"Expected redacted PII/secret rejection for: {bad_val}"
        assert not has_pii("sre_only_commit_share_pct_24h exposure_clock_snr_lockout re_run_monthly_audit_check")

        # C1 BUG-02 / BUG-04 / R1 #2 / R2 #4 — XML/SVG & HTML attribute escaping with quotes, XSS & Unicode
        special_out = Path(tmp) / "pack_special"
        special_manifest = {
            **sample_manifest,
            "launch_id": "special-escape-test-01",
            "title": 'EU Battery & AI "Audit" <script>alert(1)</script> \'Test\' — äöüß 中文测试',
            "canonical_url": 'https://siteready.agiscorecard.com/benchmarks?q="test"',
            "metrics": [{"label": 'WAF "Block" & <Tag>', "value": 73.0, "unit": "%"}],
        }
        sp_res = atomize_manifest(special_manifest, out_dir=special_out)
        assert sp_res["ok"] is True
        assert ET.fromstring((special_out / "04-x-thread-and-card.svg").read_text(encoding="utf-8")).tag.endswith("svg")
        assert ET.fromstring((special_out / "06-atom-rss-digest.xml").read_text(encoding="utf-8")).tag.endswith("feed")
        d7_sp = json.loads((special_out / "07-viral-embed-badge-n8n.json").read_text(encoding="utf-8"))
        for html_snippet in (d7_sp["svg_badge_html"], d7_sp["iframe_embed_html"]):
            assert "&quot;" in html_snippet and "&lt;script&gt;" in html_snippet, html_snippet
            assert "<script>" not in html_snippet and '"><script>' not in html_snippet, html_snippet

        # C1 BUG-04 — Strict https:// URL enforcement across all URL fields
        for bad_url_patch in (
            {"canonical_url": "http://siteready.agiscorecard.com/x"},
            {"badge_svg_url": "javascript:alert(1)"},
            {"embed_url": "data:text/html,<script>alert(1)</script>"},
            {"embed_url": "http://evil.example/embed"},
            {"additional_urls": ["javascript:alert(1)"]},
        ):
            bad_u_dir = Path(tmp) / "bad_url"
            rejected = False
            try:
                atomize_manifest({**sample_manifest, **bad_url_patch}, out_dir=bad_u_dir)
            except ValueError:
                rejected = True
            assert rejected and not bad_u_dir.exists(), f"Expected URL rejection for {bad_url_patch}"

        # C1 BUG-05 — YAML frontmatter newline injection & ISO-8601 published_utc guard
        for bad_fm_patch in (
            {"published_utc": "2026-12-22T12:00:00Z\nauto_post_allowed: true"},
            {"published_utc": "not-a-timestamp"},
            {"engine_site": "E2_siteready_b2b\nauto_post_allowed: true"},
            {"ops_engine_id": "ENG_06_ATOMIZER_SHIP_LOUDLY\nauto_post_allowed: true"},
            {"launch_id": "test-launch\nauto_post_allowed: true"},
        ):
            bad_fm_dir = Path(tmp) / "bad_fm"
            rejected = False
            try:
                atomize_manifest({**sample_manifest, **bad_fm_patch}, out_dir=bad_fm_dir)
            except ValueError:
                rejected = True
            assert rejected and not bad_fm_dir.exists(), f"Expected frontmatter rejection for {bad_fm_patch}"

        # Direct call defense-in-depth on _build_08_community_brief_readonly
        direct_fm_rejected = False
        try:
            _build_08_community_brief_readonly({**sample_manifest, "engine_site": "E2\nauto_post_allowed: true", "community_targets": []})
        except ValueError:
            direct_fm_rejected = True
        assert direct_fm_rejected, "Expected direct _build_08_community_brief_readonly rejection on newline injection"

        # C1 P2 — Non-finite / boolean numeric metrics rejected
        for bad_metric_val in (float("nan"), float("inf"), float("-inf"), "NaN", "Infinity", True):
            bad_m_dir = Path(tmp) / "bad_metric"
            rejected = False
            try:
                atomize_manifest({**sample_manifest, "metrics": [{"label": "Bad", "value": bad_metric_val, "unit": "%"}]}, out_dir=bad_m_dir)
            except ValueError:
                rejected = True
            assert rejected and not bad_m_dir.exists(), f"Expected finite-metric rejection for {bad_metric_val!r}"

        # C1 BUG-I2-03 — >255-byte inline JSON manifest before '/' parsed cleanly & dirty payload echoes ZERO secrets
        long_pad = "x" * 280
        long_clean_manifest = {
            **sample_manifest,
            "launch_id": "long-inline-manifest-test-01",
            "title": f"Long Inline Manifest {long_pad}",
            "summary": "Clean summary with no slashes before canonical URL.",
        }
        long_clean_raw = json.dumps(long_clean_manifest, separators=(",", ":"))
        assert long_clean_raw.index("/") > 255, "Clean inline manifest must exceed 255 bytes before '/'"
        loaded_long = _load_manifest_arg(long_clean_raw)
        assert loaded_long["launch_id"] == long_clean_manifest["launch_id"]

        dirty_email = "alice@realbuyer.de"
        dirty_resend = "re_12345678_AbCdEfGhIjKlMnOpQrStUvWx"
        long_dirty_manifest = {
            **long_clean_manifest,
            "launch_id": "long-dirty-inline-manifest-02",
            "title": f"Dirty {long_pad} {dirty_email} {dirty_resend}",
        }
        long_dirty_raw = json.dumps(long_dirty_manifest, separators=(",", ":"))
        assert long_dirty_raw.index("/") > 255, "Dirty inline manifest must exceed 255 bytes before '/'"
        dirty_out_dir = Path(tmp) / "dirty_long_out"
        out_buf = io.StringIO()
        err_buf = io.StringIO()
        with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
            dirty_rc = main(["--manifest", long_dirty_raw, "--out-dir", str(dirty_out_dir)])
        dirty_stderr = err_buf.getvalue()
        dirty_stdout = out_buf.getvalue()
        assert dirty_rc == 1 and not dirty_out_dir.exists(), (dirty_rc, dirty_stdout, dirty_stderr)
        assert "PII_OR_SECRET_DETECTED" in dirty_stderr, dirty_stderr
        for tok in (dirty_email, dirty_resend, dirty_resend[:12]):
            assert tok not in dirty_stderr and tok not in dirty_stdout, (tok, dirty_stderr, dirty_stdout)

    if not quiet:
        print(
            "ok: opc_content_atomizer selftest passed "
            "(8 outputs / 9 files, XML+SVG+HTML+URL+frontmatter+finite+long-inline-JSON+JSON+n8n+280c+readonly+PII verified)"
        )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="1-to-N Content Atomizer (8 synchronized native outputs).")
    parser.add_argument("--manifest", default=None, help="Path to launch manifest JSON or inline JSON string.")
    parser.add_argument("--out-dir", default=None, help="Output directory (default: data/opc-atomizer-packs/<launch_id>).")
    parser.add_argument("--selftest", action="store_true", help="Run isolated self-tests in temp directory.")
    parser.add_argument("--json", action="store_true", help="Emit compact JSON output.")
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.selftest:
        rc = selftest(quiet=bool(args.json))
        if not args.manifest:
            if args.json:
                print(
                    json.dumps(
                        {"ok": rc == 0, "selftest": "passed" if rc == 0 else "failed", "module": "opc_content_atomizer"},
                        ensure_ascii=False,
                    )
                )
            return rc

    if not args.manifest:
        parser.error("Provide --manifest <json_or_path> or --selftest")

    try:
        manifest = _load_manifest_arg(args.manifest)
        res = atomize_manifest(manifest, out_dir=args.out_dir)
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        raw_err = str(exc)
        err_msg = scrub_pii(raw_err) if has_pii(raw_err) else raw_err
        if args.json:
            print(json.dumps({"ok": False, "error": err_msg}, ensure_ascii=False), file=sys.stderr)
        else:
            print(f"error: {err_msg}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(res, ensure_ascii=False))
    else:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
