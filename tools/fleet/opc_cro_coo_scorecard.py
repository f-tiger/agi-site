#!/usr/bin/env python3
"""Engine 10: Anti-Goodhart Multiplicative CRO/COO KPI Scorecard & 5 Hard Grade Caps.

Audits MOSS-CEO & 07:00 CRO operational execution across the Expanded 10-Engine
AI-Native Operations Matrix (`ENG_01..ENG_10`) with:
  - Multiplicative Anti-Goodhart formula:
      final_kpi_score = round(base_score * anti_goodhart_multiplier, 1)
      base_score = revenue_pipeline (0..35) + ext_traffic_citations_bc (0..30)
                 + ten_engine_launch_ops (0..20, ENG_07 hard-capped <= 2.0)
                 + reliability_compliance (0..15)
      anti_goodhart_multiplier = round(m_diversity * m_reputation * m_experiment_closure, 4)
  - 5 Hard Grade Caps (strictly ordered via GRADE_ORDER):
      1. zero_ops_output_24h -> D; zero_micro_ui_cap_violated_24h -> <= C (opc_ga4_truth excluded!)
      2. single_channel_concentration_violated_7d (>70% or <3 active engines/7d) -> <= B-;
         video_tunnel_vision_violated_24h (video-only 24h) -> <= C
      3. stagnation_auto_pivot_triggered (>=14d SEVERE_TRAFFIC_FAMINE flat/negative GA4) ->
         OFFER_OR_CHANNEL_PIVOT_REQUIRED (<= C+ if repeating without pivot experiment)
      4. reputation_anti_slop_breaker_tripped (>2.0% bounce, >0.1% complaint, un-noindexed 0-imp filler,
         Shorts off 17:00 UTC, or redline_breach) -> outbound_auto_paused=True & <= C (VETO on redline)
      5. weekly_ship_loudly_missed_7d (0 atomized launches in 7d) -> <= B-

Architecture: Pure Python stdlib + optional `opc_casebook.PII_OR_SECRET_PAT`.
ZERO imports of `opc_ic_audit_pack`, `opc_cro_ops_audit`, `opc_moss_watchdog`, or `opc_rsi_*` (acyclic DAG).

CLI:
  python3 tools/fleet/opc_cro_coo_scorecard.py [--write] [--selftest] [--json]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Sequence

ROOT = Path(__file__).resolve().parents[2]
OUT_JSON = ROOT / "data" / "opc-cro-coo-scorecard.json"
OUT_MD = ROOT / "docs" / "opc-cro-coo-scorecard.md"

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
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

OPS_ENGINE_IDS: tuple[str, ...] = (
    "ENG_01_SEARCH_GEO_DIET",
    "ENG_02_PROTOCOL_AGENT_DIST",
    "ENG_03_WORKFLOW_TEMPLATES",
    "ENG_04_OSS_LEADERBOARDS",
    "ENG_05_VIRAL_ARTIFACTS_BC",
    "ENG_06_ATOMIZER_SHIP_LOUDLY",
    "ENG_07_AI_VIDEO_SPOKE",
    "ENG_08_COMPETITOR_VACUUM",
    "ENG_09_MONETIZATION_LIFECYCLE",
    "ENG_10_EXPERIMENTS_GOVERNANCE",
)

OPS_ENGINE_LABELS: dict[str, str] = {
    "ENG_01_SEARCH_GEO_DIET": "Search + AI-Search GEO/AEO + Crawl-Budget Diet",
    "ENG_02_PROTOCOL_AGENT_DIST": "Protocol & Agent-Led Distribution (MCP/A2A/SKILL/CLI/Action)",
    "ENG_03_WORKFLOW_TEMPLATES": "Workflow & Template Marketplace (n8n / GH Actions / Kits)",
    "ENG_04_OSS_LEADERBOARDS": "Open-Source Wedge & Public Live Leaderboards (DR96)",
    "ENG_05_VIRAL_ARTIFACTS_BC": "Artifact-as-Distribution & Viral Embed Flywheel (b_c > 0)",
    "ENG_06_ATOMIZER_SHIP_LOUDLY": "1-to-N Content Atomization & Ship-Loudly Social/RSS",
    "ENG_07_AI_VIDEO_SPOKE": "AI Video Spoke (Shorts/TikTok 17:00 UTC — Capped <= 2/20)",
    "ENG_08_COMPETITOR_VACUUM": "Competitor-Vacuum & High-Intent Comparison Warfare",
    "ENG_09_MONETIZATION_LIFECYCLE": "Full-Funnel Monetization, Price Ladder & Lifecycle Ops",
    "ENG_10_EXPERIMENTS_GOVERNANCE": "Closed-Loop Experiment Ledger & Anti-Goodhart Governance",
}

ACTIVE_SIBLING_REPOS: tuple[str, ...] = (
    "siteready-cloud-private",
    "siteready-ai",
    "agiscorecard-mcp",
    "getecoback-mcp",
    "verified-ai-free-tiers",
    "shopify-woocommerce-eu-battery-dpp",
    "evolutionary-furnace",
)

ACTIVE_REVENUE_ENGINE_IDS: tuple[str, ...] = (
    "E1_getecoback_de_au",
    "E2_siteready_b2b",
    "E3_thedollscout_us",
    "E4_buysomething_sourceradar",
    "E5_baipiaoji",
)

GRADE_ORDER: tuple[str, ...] = (
    "VETO",
    "F",
    "D",
    "C-",
    "C",
    "C+",
    "B-",
    "B",
    "B+",
    "A-",
    "A",
    "A+",
)

BOT_AUTHOR_PAT = re.compile(
    r"github-actions\[bot\]|\Agithub-actions\Z|\Adependabot|\[bot\]\Z|(?:^|[-_])bot\Z|\AClaude\Z|\Atds-series-bot\Z",
    re.I,
)
BOT_MSG_PAT = re.compile(
    r"\Achore\((?:cmo-monitor|ga4-truth|fleet|trends|shorts|opc-ic|opc-rainmaker|opc-moss|"
    r"benchmarks|agi|d1|tds|autopilot|bofu-16x9|skill-rsi|watchdog)\):|"
    r"\[skip ci\].*(?:refresh|snapshot|heartbeat|metrics|watchdog|daily-refresh)",
    re.I,
)

EXCLUDED_TELEMETRY_FILE_PAT = re.compile(
    r"(?:^|/)(?:opc_ga4_truth\.py|opc-ga4-truth\.(?:json|md)|data/cmo-monitor/|"
    r"data/fleet-[^/]+\.json\Z|"
    r"data/ecoback-shorts-metrics\.json\Z|"
    r"data/community-combat-digest\.json\Z|"
    r"data/opc-(?!atomizer-packs/|moss-charter\.json\Z|eval/|experiment-ledger\.jsonl\Z)[^/]+\.json\Z|"
    r"data/rsi-company/(?!rsi-eval-ratchet\.json\Z)[^/]+\.json\Z|"
    r"docs/opc-[^/]+-review\.md\Z|"
    r"docs/opc-(?:ga4-truth|cro-coo-scorecard|experiment-ledger|agent-maturity-scorecard|skill-evolution-report)\.md\Z)",
    re.I | re.S,
)

SRE_OR_MICRO_UI_ONLY_FILE_PAT = re.compile(
    r"(?:\.(?:css|scss)\Z|"
    r"\A(?:\.agents/|\.claude/|\.cursor/|\.gemini/|(?:AGENTS|CLAUDE)\.md\Z)|"
    r"(?:^|/)\.(?:gitignore|editorconfig|prettierrc(?:\.[^/]*)?|eslintrc(?:\.[^/]*)?|npmrc|nvmrc)\Z|"
    r"(?:^|/)\.github/workflows/(?!daily_ecoback_short\.yml\Z|deploy-buysomething\.yml\Z|[^/]*indexnow[^/]*\.yml\Z)[^/]+\.ya?ml\Z|"
    r"(?:^|/)tools/verify_|(?:^|/)tools/fleet/d1_budget\.py\Z|(?:^|/)tools/fleet/d1_ttl_archive\.py\Z|"
    r"(?:^|/)tools/fleet/opc_ga4_truth\.py\Z|(?:^|/)tools/fleet/opc_customer_ux_|(?:^|/)sr-mcp-telemetry\.js\Z|"
    r"(?:^|/)test[-_][^/]*\.(?:py|m?js|cjs|ts|tsx)\Z|"
    r"(?:^|/)[^/]*\.(?:test|spec)\.(?:[^/]*\.)?(?:m?js|cjs|ts|tsx|py)\Z|"
    r"(?:^|/)(?:tests|e2e)/.*\.(?:py|m?js|cjs|ts|tsx)\Z)",
    re.I | re.S,
)

PLAIN_AGI_DOCS_ONLY_FILE_PAT = re.compile(
    r"(?:\A(?:docs/(?!awesome-list-pr-packs/|opc-casebook/).+\.md)\Z|(?:^|/)(?:README|CHANGELOG)\.md\Z)",
    re.I | re.S,
)

_STATIC_BINARY_ASSET_EXT_PAT = re.compile(
    r"\.(?:ico|png|jpe?g|webp|gif|bmp|avif|svg|woff2?|ttf|eot|otf)\Z",
    re.I | re.S,
)
_VIRAL_BADGE_OR_CARD_PATH_PAT = re.compile(
    r"(?:badge|wish-card|share|embed|opc-atomizer-packs|demo-poster|scorecard)",
    re.I | re.S,
)
VIDEO_ONLY_FILE_PAT = re.compile(
    r"(?:\Aecoback_shorts/|(?:^|/)\.github/workflows/daily_ecoback_short\.yml\Z|(?:^|/)tools/fleet/fleet_demo_media\.py\Z)",
    re.I | re.S,
)


def _is_bare_static_asset_file(path: str) -> bool:
    return bool(_STATIC_BINARY_ASSET_EXT_PAT.search(path)) and not bool(_VIRAL_BADGE_OR_CARD_PATH_PAT.search(path))

ENGINE_CLASSIFIERS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "ENG_01_SEARCH_GEO_DIET",
        re.compile(
            r"(?:indexnow|sitemap|robots\.txt|llms(?:-full)?\.txt|for-agents\.md|noindex|crawl[-_ ]?(?:budget|diet)|"
            r"\bgsc\b|tools/seo/|lib/seo/|faqpage|geo[-_ ]?diet)",
            re.I | re.S,
        ),
    ),
    (
        "ENG_02_PROTOCOL_AGENT_DIST",
        re.compile(
            r"(?:\.well-known/agent(?:-card)?\.json|agent-card|"
            r"(?:^|[\s\"'])(?!\.agents/|\.claude/|\.cursor/|\.gemini/)(?:sites/[^/\s]+/(?:site/)?|skills/[^/\s]+/)?skill\.md\b|"
            r"mcp-registry|agiscorecard-mcp|getecoback-mcp|"
            r"api/mcp|api/public/audit-json|action\.yml|awesome-list|pr-comment|@siteready/)",
            re.I | re.S,
        ),
    ),
    (
        "ENG_03_WORKFLOW_TEMPLATES",
        re.compile(r"(?:templates/n8n|\bn8n\b|workflow[-_ ]?template|example-pr-gate|shopify-woocommerce-eu-battery-dpp)", re.I | re.S),
    ),
    (
        "ENG_04_OSS_LEADERBOARDS",
        re.compile(
            r"(?:leaderboard|/benchmarks|sample-2026-w|export_dr96_dataset|datasets/|tariff-shock|pull-odds|"
            r"shrinkflation|tco-entfeuchter|verified-ai-free-tiers|gen_hts_teardowns|gen_idea_packs|/hts/)",
            re.I | re.S,
        ),
    ),
    (
        "ENG_05_VIRAL_ARTIFACTS_BC",
        re.compile(
            r"(?:verify-badge|scorecard/badge|svg[-_ ]?badge|featured-badge|viral[-_ ]?badge|badge[-_ ]?drawer|"
            r"badge/[^/]+\.svg|embed/|tradetwin-widget|wish-card|collection-tracker|"
            r"bofu[-_ ]?bridge|backlinks\.py|\bb_c\b|shareable[-_ ]?card|widget\.html)",
            re.I | re.S,
        ),
    ),
    (
        "ENG_06_ATOMIZER_SHIP_LOUDLY",
        re.compile(
            r"(?:opc_content_atomizer|opc-atomizer-packs|feed\.xml|community_combat_desk|ship[-_ ]?loudly|"
            r"gen_tradetwin_growth_pack|atomiz|x-thread)",
            re.I | re.S,
        ),
    ),
    (
        "ENG_07_AI_VIDEO_SPOKE",
        re.compile(
            r"(?:ecoback_shorts/|daily_ecoback_short|tiktok_api_publisher|fleet_demo_media|youtube_public_metrics|"
            r"\bshorts?\b|\btiktok\b|video[-_ ]?spoke)",
            re.I | re.S,
        ),
    ),
    (
        "ENG_08_COMPETITOR_VACUUM",
        re.compile(
            r"(?:vs/profound|profound[-_ ]?vacuum|competitor[-_ ]?vacuum|secret-odds|eu-battery/guides|"
            r"woocommerce-ai-shopping-rescue|alternativen|comparison[-_ ]?warfare|"
            r"sites/getecoback/site/guide/[^/]+-(?:test|alternativen|vergleich)\.html\Z)",
            re.I | re.S,
        ),
    ),
    (
        "ENG_09_MONETIZATION_LIFECYCLE",
        re.compile(
            r"(?:creem|checkout|pricing|tripwire|dispatch-changes|auto-dispatcher|outreach|1-touch|energy-partner|"
            r"ad-draft|verify_asins|apply_winter_cro|winter-products|/dp/|affiliate|paywall|fasttrack)",
            re.I | re.S,
        ),
    ),
    (
        "ENG_10_EXPERIMENTS_GOVERNANCE",
        re.compile(
            r"(?:opc_cro_coo_scorecard|opc_experiment_ledger|opc_ic_audit_pack|opc_moss_watchdog|opc_rsi_|"
            r"opc_casebook|data/opc-eval/|rsi-eval-ratchet|opc-moss-charter|opc_furnace_v3_gates|evolutionary-furnace)",
            re.I | re.S,
        ),
    ),
)

VERIFIED_IDE_FAMILIES = ("cursor", "claude", "chatgpt", "vscode", "copilot", "windsurf", "cline", "codex", "gemini")


def has_pii(text: str) -> bool:
    return bool(_BASE_PII_PAT.search(text) or EXTRA_SECRET_PAT.search(text))


def scrub_pii(text: str) -> str:
    return _BASE_PII_PAT.sub("[REDACTED]", EXTRA_SECRET_PAT.sub("[REDACTED]", text))


def _as_dict(val: Any) -> dict[str, Any]:
    return val if isinstance(val, dict) else {}


def _as_list(val: Any) -> list[Any]:
    return list(val) if isinstance(val, (list, tuple)) else []


def _safe_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        out = float(val)
    except (TypeError, ValueError, OverflowError):
        return None
    return out if math.isfinite(out) else None


def _safe_nonneg_float(val: Any, default: float = 0.0) -> float:
    out = _safe_float(val)
    if out is None or out < 0.0:
        return default
    return 0.0 if out == 0.0 else out


_MAX_SAFE_INT = 10**15


def _safe_int(val: Any, default: int = 0) -> int:
    if val is None or isinstance(val, bool):
        return default
    try:
        out = int(val)
    except (TypeError, ValueError, OverflowError):
        f = _safe_float(val)
        if f is None:
            return default
        try:
            out = int(f)
        except (TypeError, ValueError, OverflowError):
            return default
    if abs(out) > _MAX_SAFE_INT:
        return default
    try:
        if not math.isfinite(float(out)):
            return default
    except (OverflowError, ValueError):
        return default
    return out


def _safe_nonneg_int(val: Any, default: int = 0) -> int:
    out = _safe_int(val, default)
    return out if out >= 0 else default


def min_grade(*grades: str) -> str:
    """Returns the strictest (lowest) grade according to GRADE_ORDER."""
    idx_map = {g: i for i, g in enumerate(GRADE_ORDER)}
    best_idx = len(GRADE_ORDER) - 1
    for g in grades:
        if g in idx_map and idx_map[g] < best_idx:
            best_idx = idx_map[g]
    return GRADE_ORDER[best_idx]


def score_to_raw_grade(score: float) -> str:
    if score >= 93.0:
        return "A+"
    if score >= 88.0:
        return "A"
    if score >= 84.0:
        return "A-"
    if score >= 79.0:
        return "B+"
    if score >= 74.0:
        return "B"
    if score >= 70.0:
        return "B-"
    if score >= 64.0:
        return "C+"
    if score >= 58.0:
        return "C"
    if score >= 50.0:
        return "C-"
    if score >= 40.0:
        return "D"
    return "F"


_GIT_SIMPLE_ESCAPES: dict[str, int] = {
    "\\": 0x5C,
    '"': 0x22,
    "a": 0x07,
    "b": 0x08,
    "f": 0x0C,
    "n": 0x0A,
    "r": 0x0D,
    "t": 0x09,
    "v": 0x0B,
}


def _unquote_git_path(raw: str) -> str:
    """Decode Git C-quoted paths ("..." with \\\\, \\", \\t, \\ooo octal bytes -> UTF-8)."""
    if not isinstance(raw, str):
        return ""
    if len(raw) >= 2 and raw[0] == '"' and raw[-1] == '"':
        inner = raw[1:-1]
        buf = bytearray()
        i = 0
        n = len(inner)
        while i < n:
            ch = inner[i]
            if ch == "\\" and i + 1 < n:
                nxt = inner[i + 1]
                if nxt in _GIT_SIMPLE_ESCAPES:
                    buf.append(_GIT_SIMPLE_ESCAPES[nxt])
                    i += 2
                elif "0" <= nxt <= "7":
                    j = i + 1
                    end = min(n, i + 4)
                    while j < end and "0" <= inner[j] <= "7":
                        j += 1
                    buf.append(int(inner[i + 1 : j], 8) & 0xFF)
                    i = j
                else:
                    buf.extend(nxt.encode("utf-8"))
                    i += 2
            else:
                buf.extend(ch.encode("utf-8"))
                i += 1
        return buf.decode("utf-8", errors="replace")
    return raw


def _norm_rel_path(path: str) -> str:
    return re.sub(r"\A(?:\./)+", "", str(path)).lstrip("/")


def classify_commit_to_ops_engines(
    files: Sequence[str],
    subject: str = "",
    repo_name: str = "agi-site",
) -> dict[str, Any]:
    """Maps a single non-bot commit to matching ENG_01..ENG_10 engines & external-ship status.

    Strictly excludes `opc_ga4_truth`, pure internal telemetry snapshots, pure CSS/SRE/test churn,
    and plain `agi-site` docs-only (`README.md`, `CHANGELOG.md`, plain `docs/*.md` excluding
    `docs/awesome-list-pr-packs/` & `docs/opc-casebook/`) from external acquisition or ENG_01..ENG_09.
    """
    if not isinstance(files, (list, tuple, set, frozenset)):
        norm_files: list[str] = []
    else:
        norm_files = []
        for f in files:
            if not isinstance(f, (str, os.PathLike)):
                continue
            raw_f = os.fspath(f)
            if not isinstance(raw_f, str):
                continue
            nf = _norm_rel_path(raw_f.strip()).strip()
            if nf and nf != ".":
                norm_files.append(nf)
    if not norm_files:
        return {
            "ops_engines": [],
            "is_external_or_revenue_ship": False,
            "is_video_only": False,
            "is_micro_ui_or_sre_only": True,
        }
    repo_str = repo_name.strip() if isinstance(repo_name, str) else "agi-site"
    if not repo_str:
        repo_str = "agi-site"

    # Pure telemetry, pure micro-UI/CSS/SRE/test/dotfile/CI, bare static binary assets, or plain agi-site docs-only check
    def _is_non_actionable_file(f: str) -> bool:
        return bool(
            EXCLUDED_TELEMETRY_FILE_PAT.search(f)
            or SRE_OR_MICRO_UI_ONLY_FILE_PAT.search(f)
            or _is_bare_static_asset_file(f)
            or (repo_str == "agi-site" and PLAIN_AGI_DOCS_ONLY_FILE_PAT.search(f))
        )

    actionable_files = [f for f in norm_files if not _is_non_actionable_file(f)]
    only_telemetry_or_sre = not actionable_files
    all_actionable_are_video = bool(actionable_files) and all(VIDEO_ONLY_FILE_PAT.search(f) for f in actionable_files)

    if only_telemetry_or_sre:
        matched: list[str] = []
        external_or_rev_engines: list[str] = []
        is_external_or_revenue_ship = False
    elif all_actionable_are_video:
        # 100% video-only actionable file edits can NEVER smuggle non-video engines via subject buzzwords or dummy/telemetry files.
        matched = ["ENG_07_AI_VIDEO_SPOKE"]
        external_or_rev_engines = ["ENG_07_AI_VIDEO_SPOKE"]
        is_external_or_revenue_ship = True
    else:
        # Structural file-path-anchored classification: NEVER allow commit subject keywords to claim
        # engines that lack matching actionable file-path (or non-agi-site repo) evidence!
        haystack_parts = list(actionable_files)
        if repo_str != "agi-site":
            haystack_parts.append(repo_str)
        haystack = " ".join(haystack_parts)
        matched = [eng_id for eng_id, pat in ENGINE_CLASSIFIERS if pat.search(haystack)]
        external_or_rev_engines = [e for e in matched if e != "ENG_10_EXPERIMENTS_GOVERNANCE"]
        is_external_or_revenue_ship = bool(external_or_rev_engines)

    is_video_only = bool(external_or_rev_engines) and all(
        e == "ENG_07_AI_VIDEO_SPOKE" for e in external_or_rev_engines
    )
    return {
        "ops_engines": matched,
        "is_external_or_revenue_ship": is_external_or_revenue_ship,
        "is_video_only": is_video_only,
        "is_micro_ui_or_sre_only": only_telemetry_or_sre or not is_external_or_revenue_ship,
    }


def _parse_git_log_z(raw: bytes) -> list[dict[str, Any]]:
    """Parse unforgeable NUL-delimited `git log -z --no-merges --no-renames --name-only --pretty=format:%h%x00%cI%x00%an%x00%s%x00` output."""
    if not raw:
        return []
    tokens = raw.split(b"\x00")
    out: list[dict[str, Any]] = []
    i = 0
    n = len(tokens)
    while i + 3 < n:
        sha = tokens[i].decode("utf-8", errors="replace")
        c_iso = tokens[i + 1].decode("utf-8", errors="replace")
        author = tokens[i + 2].decode("utf-8", errors="replace")
        subj = tokens[i + 3].decode("utf-8", errors="replace")
        i += 4
        files: list[str] = []
        first_file = True
        while i < n and tokens[i] != b"":
            tok = tokens[i]
            if first_file and tok.startswith(b"\n"):
                tok = tok[1:]
            first_file = False
            path_str = tok.decode("utf-8", errors="replace")
            if path_str:
                files.append(path_str)
            i += 1
        if i < n and tokens[i] == b"":
            i += 1
        out.append(
            {
                "sha": sha.strip(),
                "committed_at": c_iso.strip(),
                "author": author.strip(),
                "subject": subj.strip(),
                "files": files,
            }
        )
    return out


def _collect_repo_commits(repo_dir: Path, repo_name: str, hours: int, now: dt.datetime) -> list[dict[str, Any]]:
    if not (repo_dir / ".git").exists():
        return []
    since_iso = (now - dt.timedelta(hours=hours)).astimezone(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    try:
        proc = subprocess.run(
            [
                "git",
                "-c",
                "core.quotepath=false",
                "log",
                "-z",
                "--no-merges",
                "--no-renames",
                f"--since={since_iso}",
                "--name-only",
                "--pretty=format:%h%x00%cI%x00%an%x00%s%x00",
            ],
            cwd=str(repo_dir),
            capture_output=True,
            timeout=15,
            check=False,
        )
    except Exception:
        return []
    if proc.returncode != 0 or not proc.stdout:
        return []

    commits: list[dict[str, Any]] = []
    for rec in _parse_git_log_z(proc.stdout):
        if BOT_AUTHOR_PAT.search(rec["author"]) or BOT_MSG_PAT.search(rec["subject"]):
            continue
        c = {"repo": repo_name, **rec}
        c.update(classify_commit_to_ops_engines(c["files"], c["subject"], repo_name=repo_name))
        commits.append(c)
    return commits


def collect_fleet_commits(root: Path, hours: int, now: dt.datetime) -> tuple[list[dict[str, Any]], list[str]]:
    commits = _collect_repo_commits(root, "agi-site", hours, now)
    scanned_repos = ["agi-site"]
    parent = root.parent
    for sib in ACTIVE_SIBLING_REPOS:
        sib_dir = parent / sib
        if (sib_dir / ".git").exists():
            scanned_repos.append(sib)
            commits.extend(_collect_repo_commits(sib_dir, sib, hours, now))
    return commits, scanned_repos


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    out: list[dict[str, Any]] = []
    for line in raw.splitlines():
        s = line.strip()
        if not s:
            continue
        try:
            obj = json.loads(s)
            if isinstance(obj, dict):
                out.append(obj)
        except Exception:
            continue
    return out


def _check_shorts_1700_utc_lock(root: Path) -> bool:
    wf = root / ".github" / "workflows" / "daily_ecoback_short.yml"
    if not wf.is_file():
        return True
    txt = wf.read_text(encoding="utf-8", errors="ignore")
    return ("0 17 * * *" in txt) or ("23 15 * * 2,4,6,0" in txt)


def _count_atomized_packs_7d(root: Path, now: dt.datetime) -> int:
    packs_dir = root / "data" / "opc-atomizer-packs"
    if not packs_dir.is_dir():
        return 0
    cutoff = now.timestamp() - 7 * 86400
    count = 0
    for child in packs_dir.iterdir():
        if not child.is_dir():
            continue
        idx_file = child / "01-web-indexnow.json"
        if not idx_file.is_file():
            continue
        parsed_gen_ts = False
        try:
            doc = json.loads(idx_file.read_text(encoding="utf-8"))
            gen = str(doc.get("generated_at") or "").strip() if isinstance(doc, dict) else ""
            if gen:
                parsed_dt = dt.datetime.fromisoformat(gen.replace("Z", "+00:00"))
                if parsed_dt.tzinfo is None:
                    parsed_dt = parsed_dt.replace(tzinfo=dt.timezone.utc)
                ts = parsed_dt.timestamp()
                parsed_gen_ts = True
                if ts >= cutoff:
                    count += 1
        except Exception:
            pass
        if parsed_gen_ts:
            continue
        try:
            if idx_file.stat().st_mtime >= cutoff:
                count += 1
        except OSError:
            continue
    return count


def compute_cro_coo_scorecard(
    *,
    now: dt.datetime,
    commits_24h: Sequence[dict[str, Any]],
    commits_7d: Sequence[dict[str, Any]],
    ga4_truth: dict[str, Any] | None = None,
    cmo: dict[str, Any] | None = None,
    money: dict[str, Any] | None = None,
    okr: dict[str, Any] | None = None,
    d1_budget: dict[str, Any] | None = None,
    verify: dict[str, Any] | None = None,
    customer_ux: dict[str, Any] | None = None,
    mcp_usage: dict[str, Any] | None = None,
    experiment_records: Sequence[dict[str, Any]] = (),
    episodes: Sequence[dict[str, Any]] = (),
    atomized_packs_7d: int = 0,
    hard_bounce_pct_override: float | None = None,
    complaint_rate_pct_override: float | None = None,
    un_noindexed_zero_imp_filler_detected: bool = False,
    shorts_locked_1700_utc: bool = True,
    redline_breach: bool = False,
    stagnation_days_by_engine: dict[str, int] | None = None,
    scanned_repos: Sequence[str] = ("agi-site",),
    observation_hold_exempt_24h: bool = False,
) -> dict[str, Any]:
    """Pure deterministic Anti-Goodhart CRO/COO KPI Scorecard evaluator."""
    now_utc = now.astimezone(dt.timezone.utc).replace(microsecond=0)
    now_iso = now_utc.isoformat().replace("+00:00", "Z")

    ga4 = _as_dict(ga4_truth)
    cmo_doc = _as_dict(cmo)
    money_doc = _as_dict(money)
    okr_doc = _as_dict(okr)
    d1_doc = _as_dict(d1_budget)
    verify_doc = _as_dict(verify)
    ux_doc = _as_dict(customer_ux)
    mcp_doc = _as_dict(mcp_usage)

    # Normalize commit classifications if caller passed raw dicts
    norm_24h: list[dict[str, Any]] = []
    for c in _as_list(commits_24h):
        if not isinstance(c, dict):
            continue
        item = dict(c)
        if "ops_engines" not in item:
            raw_repo = item.get("repo")
            repo_arg = raw_repo.strip() if isinstance(raw_repo, str) and raw_repo.strip() else "agi-site"
            item.update(classify_commit_to_ops_engines(item.get("files"), str(item.get("subject") or ""), repo_arg))
        norm_24h.append(item)

    norm_7d: list[dict[str, Any]] = []
    for c in _as_list(commits_7d):
        if not isinstance(c, dict):
            continue
        item = dict(c)
        if "ops_engines" not in item:
            raw_repo = item.get("repo")
            repo_arg = raw_repo.strip() if isinstance(raw_repo, str) and raw_repo.strip() else "agi-site"
            item.update(classify_commit_to_ops_engines(item.get("files"), str(item.get("subject") or ""), repo_arg))
        norm_7d.append(item)

    # 1. Per-Engine 24h & 7d activity counts
    actions_24h: dict[str, int] = {e: 0 for e in OPS_ENGINE_IDS}
    actions_7d: dict[str, int] = {e: 0 for e in OPS_ENGINE_IDS}
    repos_by_engine: dict[str, set[str]] = {e: set() for e in OPS_ENGINE_IDS}

    for c in norm_24h:
        for e in _as_list(c.get("ops_engines")):
            if isinstance(e, str) and e in actions_24h:
                actions_24h[e] += 1
    for c in norm_7d:
        repo = str(c.get("repo") or "agi-site")
        for e in _as_list(c.get("ops_engines")):
            if isinstance(e, str) and e in actions_7d:
                actions_7d[e] += 1
                repos_by_engine[e].add(repo)

    # Count experiment ledger campaigns shipped in 7d + closure rate + anti-bulk-stamp pivot experiments
    due_t7_count = 0
    graded_due_t7_count = 0
    ledger_atomized_7d = 0
    pivot_engines_14d: set[str] = set()
    pending_pivots_per_engine: dict[str, int] = {}
    exp_list = [r for r in _as_list(experiment_records) if isinstance(r, dict)]
    for rec in reversed(exp_list):
        verdict = str(rec.get("verdict") or "PENDING").upper()
        shipped_s = str(rec.get("shipped_utc") or "")
        shipped_dt = None
        if shipped_s:
            try:
                shipped_dt = dt.datetime.fromisoformat(shipped_s.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
            except Exception:
                shipped_dt = None
        if shipped_dt is not None:
            age_h = (now_utc - shipped_dt).total_seconds() / 3600.0
            if age_h >= 168.0:
                due_t7_count += 1
                if verdict in ("WIN", "FLAT", "KILL"):
                    graded_due_t7_count += 1
            if 0.0 <= age_h <= 168.0:
                ops_e = str(rec.get("ops_engine_id") or "")
                if ops_e in actions_7d:
                    actions_7d[ops_e] += 1
                if (
                    ops_e == "ENG_06_ATOMIZER_SHIP_LOUDLY"
                    or "atomiz" in str(rec.get("channel_pillar") or "").lower()
                    or "ship_loudly" in str(rec.get("channel_pillar") or "").lower()
                ):
                    ledger_atomized_7d += 1
            if 0.0 <= age_h <= 336.0 and bool(rec.get("is_pivot_experiment")) and verdict not in ("KILL", "FLAT"):
                eng_site = str(rec.get("engine_site") or "")
                ops_e = str(rec.get("ops_engine_id") or "")
                valid_pivot_engine = (not ops_e) or ops_e not in ("ENG_07_AI_VIDEO_SPOKE", "ENG_10_EXPERIMENTS_GOVERNANCE")
                chk = _as_dict(rec.get("checkpoints"))
                t3_doc = _as_dict(chk.get("t3")) if isinstance(chk.get("t3"), dict) else {}
                # Once >=72h old, if T+3 checkpoint was evaluated and showed neither conversion nor promising lift, revoke pivot immunity
                t3_verified = (
                    True
                    if (age_h < 72.0 or not t3_doc)
                    else (
                        _safe_nonneg_float(t3_doc.get("conversion_delta"), 0.0) >= 1.0
                        or str(t3_doc.get("early_signal") or "") == "PROMISING"
                    )
                )
                if valid_pivot_engine and t3_verified:
                    if verdict == "WIN":
                        pivot_engines_14d.add(eng_site)
                    elif pending_pivots_per_engine.get(eng_site, 0) < 2:
                        pending_pivots_per_engine[eng_site] = pending_pivots_per_engine.get(eng_site, 0) + 1
                        pivot_engines_14d.add(eng_site)

    atomized_launches_7d = max(_safe_nonneg_int(atomized_packs_7d, 0), ledger_atomized_7d)
    if atomized_launches_7d > 0 and actions_7d["ENG_06_ATOMIZER_SHIP_LOUDLY"] == 0:
        actions_7d["ENG_06_ATOMIZER_SHIP_LOUDLY"] = atomized_launches_7d

    total_engine_actions_7d = sum(actions_7d.values())
    active_engines_7d_list = [e for e in OPS_ENGINE_IDS if actions_7d[e] > 0]
    dormant_engines_7d = [e for e in OPS_ENGINE_IDS if actions_7d[e] == 0]
    active_engines_7d = len(active_engines_7d_list)

    if total_engine_actions_7d > 0:
        shares_7d = {e: round((actions_7d[e] / total_engine_actions_7d) * 100.0, 1) for e in OPS_ENGINE_IDS}
        max_single_engine_actions_7d = max(actions_7d.values())
        max_single_engine_share_7d_pct = max(shares_7d.values())
        dominant_engine_7d = max(OPS_ENGINE_IDS, key=lambda e: (actions_7d[e], e))
    else:
        shares_7d = {e: 0.0 for e in OPS_ENGINE_IDS}
        max_single_engine_actions_7d = 0
        max_single_engine_share_7d_pct = 0.0
        dominant_engine_7d = None

    # 2. 24h Output & Channel Tunnel-Vision Checks
    total_non_bot_commits_24h = len(norm_24h)
    ext_rev_commits_24h = [c for c in norm_24h if bool(c.get("is_external_or_revenue_ship"))]
    video_only_commits_24h = [c for c in norm_24h if bool(c.get("is_video_only"))]
    non_video_ops_commits_24h = [
        c
        for c in norm_24h
        if any(
            isinstance(e, str) and e not in ("ENG_07_AI_VIDEO_SPOKE", "ENG_10_EXPERIMENTS_GOVERNANCE")
            for e in _as_list(c.get("ops_engines"))
        )
    ]

    hold_exempt_active = bool(observation_hold_exempt_24h and total_non_bot_commits_24h == 0)
    zero_ops_output_24h = (total_non_bot_commits_24h == 0) and (not hold_exempt_active)
    zero_micro_ui_cap_violated_24h = bool(total_non_bot_commits_24h > 0 and len(ext_rev_commits_24h) == 0)
    video_tunnel_vision_violated_24h = bool(
        total_non_bot_commits_24h > 0 and len(video_only_commits_24h) > 0 and len(non_video_ops_commits_24h) == 0
    )
    single_channel_share_gt_70 = bool(
        total_engine_actions_7d > 0 and (max_single_engine_actions_7d * 10 > 7 * total_engine_actions_7d)
    )
    single_channel_concentration_violated_7d = bool(
        single_channel_share_gt_70 or active_engines_7d < 3
    )

    # 3. Revenue & Pipeline Subscore (0..35)
    creem_sum = _as_dict(_as_dict(cmo_doc.get("creem")).get("summary"))
    creem_net_usd = _safe_nonneg_float(creem_sum.get("verifiedNetUsd"), 0.0)
    creem_paid_orders = _safe_nonneg_int(creem_sum.get("verifiedPaidOrders"), 0)
    d1_cmo = _as_dict(cmo_doc.get("d1"))
    rails = _as_dict(_as_dict(cmo_doc.get("railHealth")).get("rails"))
    rails_ok_cnt = sum(1 for v in rails.values() if v is True)
    rails_total = max(len(rails), 1)
    sr_checkouts_7d = _safe_nonneg_int(_as_dict(d1_cmo.get("siteReadyWeb7d")).get("externalCheckoutStartsOk"), 0)
    bpj_drafts_7d = _safe_nonneg_int(_as_dict(d1_cmo.get("checkoutIntentAndOrders")).get("bpjCardDraftsCreated"), 0)
    bpj_badges_7d = _safe_nonneg_int(_as_dict(d1_cmo.get("submitFunnel7d")).get("badgeVerifiedCount"), 0)

    okr_goals = _as_dict(okr_doc.get("goals"))
    g2_cur = _as_dict(_as_dict(okr_goals.get("G2_us_associates_keepalive")).get("current"))
    g3_cur = _as_dict(_as_dict(okr_goals.get("G3_de_winter_cashflow")).get("current"))
    g2_us_orders = _safe_nonneg_int(g2_cur.get("ordered_items_180d"), 0)
    g3_de_eur = _safe_nonneg_float(g3_cur.get("net_commission_eur_cumulative"), 0.0)
    g3_de_direct = _safe_nonneg_int(g3_cur.get("direct_orders_cumulative"), 0)

    money_sites = {
        s.get("site"): _as_dict(s.get("money"))
        for s in _as_list(money_doc.get("sites"))
        if isinstance(s, dict) and isinstance(s.get("site"), str)
    }
    eco_money = _as_dict(money_sites.get("getecoback"))
    eco_clicks_28d = _safe_nonneg_int(eco_money.get("affiliate_click_28d"), 0)
    eco_dest = _as_dict(_as_dict(eco_money.get("affiliate_diagnostics")).get("destinations_28d"))
    eco_dp_clicks = _safe_nonneg_int(eco_dest.get("product") or eco_dest.get("product_dp"), 0)
    eco_dp_share = round((eco_dp_clicks / eco_clicks_28d) * 100.0, 1) if eco_clicks_28d > 0 else 0.0

    ga4_engines = _as_dict(ga4.get("engines"))
    e2_ev = _as_dict(_as_dict(ga4_engines.get("E2_siteready_b2b")).get("commercial_events_28d"))
    sr_audit_engaged = _safe_nonneg_int(e2_ev.get("sr_audit_engaged"), 0)
    sr_pricing_cta = _safe_nonneg_int(e2_ev.get("sr_pricing_cta_clicked"), 0)

    cash_pts = min(
        20.0,
        min(20.0, (creem_net_usd / 50.0) * 10.0)
        + min(6.0, (g3_de_eur / 30.0) * 2.0)
        + min(4.0, (creem_paid_orders + g2_us_orders + g3_de_direct) * 2.0),
    )
    pipeline_pts = min(
        10.0,
        min(3.5, (sr_checkouts_7d + sr_pricing_cta + bpj_drafts_7d) * 1.0)
        + min(2.5, sr_audit_engaged * 0.4)
        + min(2.0, (eco_dp_share / 50.0) * 2.0)
        + min(2.0, bpj_badges_7d * 0.8),
    )
    rail_pts = round((rails_ok_cnt / rails_total) * 5.0, 2) if rails else 5.0
    revenue_pipeline_score = round(min(35.0, cash_pts + pipeline_pts + rail_pts), 2)

    # 4. External Traffic, Citations & b_c Subscore (0..30)
    fd = _as_dict(ga4.get("fleet_diagnostics"))
    curr_7d_ext = _safe_nonneg_float(fd.get("curr_7d_fleet_external_engaged"), 0.0)
    prev_7d_ext = _safe_nonneg_float(fd.get("prev_7d_fleet_external_engaged"), 0.0)
    fleet_wow_pct = _safe_float(fd.get("fleet_wow_engaged_delta_pct"))
    if fleet_wow_pct is None and prev_7d_ext > 0.0:
        try:
            raw_wow = ((curr_7d_ext - prev_7d_ext) / prev_7d_ext) * 100.0
        except (OverflowError, ZeroDivisionError, ValueError):
            raw_wow = float("nan")
        if math.isfinite(raw_wow):
            rounded_wow = round(raw_wow, 1)
            fleet_wow_pct = rounded_wow if math.isfinite(rounded_wow) else None

    ext_28d_total = sum(
        _safe_nonneg_float(_as_dict(eng.get("external_28d")).get("engagedSessions"), 0.0)
        for eng in ga4_engines.values()
        if isinstance(eng, dict)
    )
    sr_audit_viewed = _safe_nonneg_int(e2_ev.get("sr_audit_viewed"), 0)
    sr_mcp_sig = _as_dict(_as_dict(d1_cmo.get("siteReadyMcp7d")).get("byClientSignal"))
    verified_ide_calls_7d = sum(
        _safe_nonneg_int(v, 0)
        for k, v in sr_mcp_sig.items()
        if any(fam in str(k).lower() for fam in VERIFIED_IDE_FAMILIES)
    )
    mcp_demand_callers = _safe_nonneg_int(_as_dict(mcp_doc.get("fleet")).get("demand_callers"), 0)

    traffic_vol_pts = min(14.0, (ext_28d_total / 1000.0) * 14.0) if math.isfinite(ext_28d_total) else 14.0
    wow_pts = 6.0 if (fleet_wow_pct is not None and fleet_wow_pct >= 10.0) else (
        4.0 if (fleet_wow_pct is not None and fleet_wow_pct >= 0.0) else (
            2.0 if (fleet_wow_pct is not None and fleet_wow_pct > -20.0) else 0.0
        )
    )
    citation_bc_pts = min(10.0, min(4.0, sr_audit_viewed * 0.2) + min(3.0, (verified_ide_calls_7d + mcp_demand_callers) * 1.0) + min(3.0, bpj_badges_7d * 1.0))
    ext_traffic_citations_bc_score = round(min(30.0, traffic_vol_pts + wow_pts + citation_bc_pts), 2)

    # 5. Ten-Engine Launch Ops Subscore (0..20, ENG_07_AI_VIDEO_SPOKE hard-capped <= 2.0 pts;
    # non-video engines earn 2.5 pts/action up to 5.0 pts so focused deep saturation on 4 core engines achieves 20.0/20.0 without 10-bucket commit scatter!)
    engines_10: dict[str, dict[str, Any]] = {}
    ten_engine_pts_sum = 0.0
    for eng_id in OPS_ENGINE_IDS:
        a24 = actions_24h[eng_id]
        a7 = actions_7d[eng_id]
        if eng_id == "ENG_07_AI_VIDEO_SPOKE":
            # HARD CAP: Video spoke can NEVER exceed 2.0/20 pts regardless of video volume
            eng_max_pts = 2.0
            pts = min(2.0, float(a7) * 1.0)
        else:
            eng_max_pts = 5.0
            pts = min(5.0, float(a7) * 2.5)
        ten_engine_pts_sum += pts
        if a7 == 0:
            st = "DORMANT"
        elif eng_id == "ENG_06_ATOMIZER_SHIP_LOUDLY" and atomized_launches_7d == 0:
            st = "UNDERPERFORMING"
        elif total_engine_actions_7d > 0 and (a7 * 10 > 7 * total_engine_actions_7d):
            st = "UNDERPERFORMING"
        else:
            st = "ACTIVE"
        engines_10[eng_id] = {
            "engine_id": eng_id,
            "label": OPS_ENGINE_LABELS[eng_id],
            "actions_24h": a24,
            "actions_7d": a7,
            "share_7d_pct": shares_7d[eng_id],
            "pts_awarded": round(pts, 2),
            "max_pts": eng_max_pts,
            "status": st,
            "repos_touched": sorted(repos_by_engine[eng_id]),
        }
    eng07_video_pts_capped = engines_10["ENG_07_AI_VIDEO_SPOKE"]["pts_awarded"]
    ten_engine_launch_ops_score = round(min(20.0, ten_engine_pts_sum), 2)

    # 6. Stagnation Auto-Pivot Detection (Cap 3: >= 14d SEVERE_TRAFFIC_FAMINE with flat/negative GA4 v2)
    stagnation_pivot_engines: list[str] = []
    days_map = _as_dict(stagnation_days_by_engine)
    okr_hist_len = sum(1 for item in _as_list(okr_doc.get("history")) if isinstance(item, dict))
    sprint_elapsed_days = 0
    sprint_start_raw = str(_as_dict(okr_doc.get("sprint")).get("start_date") or "").strip()
    if sprint_start_raw:
        try:
            sprint_elapsed_days = max(0, (now_utc.date() - dt.date.fromisoformat(sprint_start_raw[:10])).days)
        except Exception:
            sprint_elapsed_days = 0
    inferred_window_days = max(okr_hist_len, sprint_elapsed_days)
    for eid in ACTIVE_REVENUE_ENGINE_IDS:
        g_eng = _as_dict(ga4_engines.get(eid))
        ext_28 = _safe_nonneg_float(_as_dict(g_eng.get("external_28d")).get("engagedSessions"), 0.0)
        if eid == "E2_siteready_b2b":
            sr_v = _safe_nonneg_float(_as_dict(g_eng.get("commercial_events_28d")).get("sr_audit_viewed"), 0.0)
            b_eff_14d = max(ext_28 * 0.5, sr_v * 0.5)
        else:
            b_eff_14d = ext_28 * 0.5

        in_famine = b_eff_14d < 15.0
        wow_map = _as_dict(g_eng.get("wow_delta_pct"))
        wow_eng = _safe_float(wow_map.get("external_engaged_sessions"))
        wow_users = _safe_float(wow_map.get("external_users"))
        ext_yest = _as_dict(g_eng.get("external_yesterday"))
        d1_eng = _safe_nonneg_float(ext_yest.get("engagedSessions"), 0.0)
        d1_users = _safe_nonneg_float(ext_yest.get("activeUsers"), 0.0)
        flat_or_neg = (
            (wow_eng is not None and wow_eng <= 0.0)
            or (eid == "E2_siteready_b2b" and wow_users is not None and wow_users <= 0.0)
            or (d1_eng <= 0.0 and d1_users <= 0.0 and b_eff_14d < 15.0)
        )
        stag_days = _safe_nonneg_int(days_map[eid], 0) if eid in days_map else (inferred_window_days if (in_famine and flat_or_neg) else 0)
        if in_famine and flat_or_neg and stag_days >= 14:
            stagnation_pivot_engines.append(eid)

    stagnation_auto_pivot_triggered = len(stagnation_pivot_engines) > 0
    unpivoted_stagnation_engines = [e for e in stagnation_pivot_engines if e not in pivot_engines_14d]
    stagnation_repeating_without_pivot = len(unpivoted_stagnation_engines) > 0

    # 7. Reputation & Anti-Slop Circuit Breaker (Cap 4 — fail-closed on non-null malformed bounce/complaint rates & raw complaintsTotal)
    outreach = _as_dict(cmo_doc.get("outreach"))
    sr_gtm = _as_dict(cmo_doc.get("sitereadyGtm")) or _as_dict(d1_cmo.get("sitereadyGtm"))
    siteready_paused = bool(sr_gtm.get("systemPaused"))
    bpj_breaker = bool(outreach.get("circuitBreakerTripped"))
    bpj_outreach_mode = str(outreach.get("mode") or "")
    bpj_bounce_breaker = bool(bpj_breaker and bpj_outreach_mode == "circuit_breaker_tripped_bounce_gt_5pct")
    bpj_cold_outreach_retired_stoploss = bool(
        (bpj_breaker and not bpj_bounce_breaker) or bpj_outreach_mode == "retired_in_flow_post_submit_only"
    )

    def _merge_rate_pct(override_val: Any, *candidates: Any) -> tuple[float | None, bool]:
        if override_val is not None:
            parsed = _safe_float(override_val)
            if parsed is None or parsed < 0.0:
                return None, True
            return parsed, False
        vals: list[float] = []
        for raw in candidates:
            if raw is None:
                continue
            parsed = _safe_float(raw)
            if parsed is None or parsed < 0.0:
                return None, True
            vals.append(parsed)
        return (max(vals) if vals else 0.0), False

    sr_raw_complaint_pct = sr_gtm.get("complaintRate14dPct")
    if sr_raw_complaint_pct is None:
        sr_complaints = _safe_nonneg_int(
            sr_gtm.get("complaints14d") if sr_gtm.get("complaints14d") is not None else sr_gtm.get("complaintsTotal"),
            0,
        )
        sr_sent_denom = max(
            _safe_nonneg_int(sr_gtm.get("sent14d") or sr_gtm.get("sentTotal") or sr_gtm.get("sentRolling50"), 0),
            1,
        )
        if sr_complaints > 0:
            sr_raw_complaint_pct = round((sr_complaints / sr_sent_denom) * 100.0, 3)

    bpj_outreach_active_14d = not (
        bpj_cold_outreach_retired_stoploss
        and _safe_nonneg_int(outreach.get("sent14d") if outreach.get("sent14d") is not None else outreach.get("sent"), 0) == 0
    )
    hard_bounce_pct, bounce_telemetry_malformed = _merge_rate_pct(
        hard_bounce_pct_override,
        outreach.get("hardBounceRatePct") if bpj_outreach_active_14d else None,
        sr_gtm.get("hardBounceRatePct"),
    )
    complaint_rate_pct, complaint_telemetry_malformed = _merge_rate_pct(
        complaint_rate_pct_override,
        outreach.get("complaintRatePct") if bpj_outreach_active_14d else None,
        sr_raw_complaint_pct,
    )

    reputation_telemetry_malformed = bounce_telemetry_malformed or complaint_telemetry_malformed
    shorts_off_1700_utc = not bool(shorts_locked_1700_utc)
    slop_or_redline_breach = bool(un_noindexed_zero_imp_filler_detected or shorts_off_1700_utc or redline_breach)
    reputation_anti_slop_breaker_tripped = bool(
        reputation_telemetry_malformed
        or (hard_bounce_pct is not None and hard_bounce_pct > 2.0)
        or (complaint_rate_pct is not None and complaint_rate_pct > 0.1)
        or siteready_paused
        or bpj_bounce_breaker
        or slop_or_redline_breach
    )
    outbound_auto_paused = reputation_anti_slop_breaker_tripped

    # 8. Reliability & Compliance Subscore (0..15) — fail-closed on malformed/non-finite telemetry
    v_totals = _as_dict(verify_doc.get("totals"))
    raw_v_fail = v_totals.get("FAIL")
    raw_v_pass = v_totals.get("PASS")
    v_fail_f = _safe_float(raw_v_fail) if raw_v_fail is not None else 0.0
    v_pass_f = _safe_float(raw_v_pass) if raw_v_pass is not None else 0.0
    verify_malformed = (
        (raw_v_fail is not None and (v_fail_f is None or v_fail_f < 0.0))
        or (raw_v_pass is not None and (v_pass_f is None or v_pass_f < 0.0))
    )
    v_fail = _safe_nonneg_int(raw_v_fail, 0)
    v_pass = _safe_nonneg_int(raw_v_pass, 0)

    d1_y_raw = _as_dict(d1_doc.get("yesterday")).get("pct_of_limit")
    d1_t_raw = _as_dict(d1_doc.get("today")).get("pct_of_limit_at_pace")
    d1_h_raw = _as_dict(d1_doc.get("today")).get("hours_elapsed")
    d1_y_f = _safe_float(d1_y_raw) if d1_y_raw is not None else 0.0
    d1_t_f = _safe_float(d1_t_raw) if d1_t_raw is not None else 0.0
    d1_h_f = _safe_float(d1_h_raw) if d1_h_raw is not None else 0.0
    d1_malformed = (
        (d1_y_raw is not None and (d1_y_f is None or d1_y_f < 0.0))
        or (d1_t_raw is not None and (d1_t_f is None or d1_t_f < 0.0))
        or (d1_h_raw is not None and (d1_h_f is None or d1_h_f < 0.0))
    )
    d1_y = d1_y_f if (d1_y_f is not None and d1_y_f >= 0.0) else 0.0
    d1_t = d1_t_f if (d1_t_f is not None and d1_t_f >= 0.0) else 0.0
    d1_h = d1_h_f if (d1_h_f is not None and d1_h_f >= 0.0) else 0.0
    d1_steady = max(d1_y, d1_t if d1_h >= 6.0 else 0.0)

    raw_ux_p0 = _as_dict(ux_doc.get("counts")).get("p0_critical")
    ux_p0_f = _safe_float(raw_ux_p0) if raw_ux_p0 is not None else 0.0
    ux_malformed = raw_ux_p0 is not None and (ux_p0_f is None or ux_p0_f < 0.0)
    ux_p0 = _safe_nonneg_int(raw_ux_p0, 0)

    rel_pts = 0.0
    rel_pts += 4.0 if (not verify_malformed and v_fail == 0 and (v_pass >= 70 or not v_totals)) else 0.0
    rel_pts += 3.0 if (not d1_malformed and d1_steady <= 80.0) else 0.0
    rel_pts += 3.0 if (not ux_malformed and ux_p0 == 0) else 0.0
    rel_pts += 5.0 if not reputation_anti_slop_breaker_tripped else 0.0
    reliability_compliance_score = round(min(15.0, rel_pts), 2)

    # 9. Weekly Ship-Loudly Check (Cap 5)
    weekly_ship_loudly_missed_7d = atomized_launches_7d == 0

    # 10. Multiplicative Anti-Goodhart Formula
    base_score = round(
        min(
            100.0,
            revenue_pipeline_score
            + ext_traffic_citations_bc_score
            + ten_engine_launch_ops_score
            + reliability_compliance_score,
        ),
        1,
    )
    if video_tunnel_vision_violated_24h:
        m_diversity = 0.50
    elif not single_channel_concentration_violated_7d:
        m_diversity = 1.00
    else:
        m_diversity = 0.70

    m_reputation = 1.00 if not reputation_anti_slop_breaker_tripped else 0.50
    if due_t7_count > 0:
        closure_rate_pct: float | None = round((graded_due_t7_count / due_t7_count) * 100.0, 1)
        m_experiment_closure = 0.85 if (graded_due_t7_count / due_t7_count) < 0.80 else 1.00
    else:
        closure_rate_pct = None
        # Penalize stacking >12 unclosed pending campaigns without a single verified T+7 closure
        m_experiment_closure = 0.85 if len(exp_list) > 12 else 1.00

    anti_goodhart_multiplier = round(max(0.0, min(1.0, m_diversity * m_reputation * m_experiment_closure)), 4)
    final_kpi_score = round(base_score * m_diversity * m_reputation * m_experiment_closure, 1)

    # 11. Apply ALL 5 Hard Grade Caps (lowest ceiling wins!)
    active_caps: list[dict[str, Any]] = []
    ceilings: list[str] = ["B" if hold_exempt_active else "A+"]

    if zero_ops_output_24h:
        ceilings.append("D")
        active_caps.append({"cap_id": "CAP_1A_ZERO_OPS_OUTPUT_24H", "ceiling": "D", "reason": "0 non-bot operational commits in 24h window."})
    elif zero_micro_ui_cap_violated_24h:
        ceilings.append("C")
        active_caps.append(
            {
                "cap_id": "CAP_1B_ZERO_MICRO_UI_ONLY_24H",
                "ceiling": "C",
                "reason": f"{total_non_bot_commits_24h} non-bot commit(s) in 24h had 0 external distribution/revenue ships (pure internal UI/SRE/telemetry churn).",
            }
        )

    if video_tunnel_vision_violated_24h:
        ceilings.append("C")
        active_caps.append(
            {
                "cap_id": "CAP_2B_VIDEO_TUNNEL_VISION_24H",
                "ceiling": "C",
                "reason": "24h non-bot ships were 100% concentrated in ENG_07_AI_VIDEO_SPOKE with 0 ships across the other 9 engines.",
            }
        )
    if single_channel_concentration_violated_7d:
        ceilings.append("B-")
        active_caps.append(
            {
                "cap_id": "CAP_2A_SINGLE_CHANNEL_CONCENTRATION_7D",
                "ceiling": "B-",
                "reason": f"7d ops diversity failed: active_engines_7d={active_engines_7d} (<3) or max_share={max_single_engine_share_7d_pct}% (>70%).",
            }
        )

    if stagnation_auto_pivot_triggered and stagnation_repeating_without_pivot:
        ceilings.append("C+")
        active_caps.append(
            {
                "cap_id": "CAP_3_STAGNATION_14D_AUTO_PIVOT",
                "ceiling": "C+",
                "reason": f"Engines stuck >=14d in SEVERE_TRAFFIC_FAMINE with flat/negative GA4 and no active pivot experiment: {unpivoted_stagnation_engines}.",
            }
        )

    if reputation_anti_slop_breaker_tripped:
        cap4_ceiling = "VETO" if redline_breach else "C"
        ceilings.append(cap4_ceiling)
        b_disp = "MALFORMED" if hard_bounce_pct is None else f"{hard_bounce_pct}%"
        c_disp = "MALFORMED" if complaint_rate_pct is None else f"{complaint_rate_pct}%"
        active_caps.append(
            {
                "cap_id": "CAP_4_REPUTATION_ANTI_SLOP_BREAKER",
                "ceiling": cap4_ceiling,
                "reason": (
                    f"Reputation/anti-slop breaker tripped (siteready_paused={siteready_paused}, "
                    f"bpj_breaker={bpj_breaker}, bounce={b_disp}, complaint={c_disp}, "
                    f"telemetry_malformed={reputation_telemetry_malformed}, "
                    f"un_noindexed_filler={un_noindexed_zero_imp_filler_detected}, shorts_off_1700_utc={shorts_off_1700_utc}, "
                    f"redline_breach={redline_breach}); outbound_auto_paused=True."
                ),
            }
        )

    if weekly_ship_loudly_missed_7d:
        ceilings.append("B-")
        active_caps.append(
            {
                "cap_id": "CAP_5_WEEKLY_SHIP_LOUDLY_MISSED_7D",
                "ceiling": "B-",
                "reason": "0 atomized 1-to-N flagship launches shipped in rolling 7d window.",
            }
        )

    recommended_grade_ceiling = min_grade(*ceilings)
    raw_grade = score_to_raw_grade(final_kpi_score)
    final_grade = min_grade(raw_grade, recommended_grade_ceiling)

    if redline_breach:
        mandatory_consequence_action = "HARD_REDLINE_VETO_AND_REVERT"
    elif outbound_auto_paused:
        mandatory_consequence_action = "PAUSE_OUTBOUND_AND_REPAIR_REPUTATION"
    elif stagnation_auto_pivot_triggered:
        mandatory_consequence_action = "OFFER_OR_CHANNEL_PIVOT_REQUIRED"
    elif zero_ops_output_24h or zero_micro_ui_cap_violated_24h:
        mandatory_consequence_action = "SHIP_EXTERNAL_ACQUISITION_IMMEDIATELY"
    elif video_tunnel_vision_violated_24h or single_channel_concentration_violated_7d:
        mandatory_consequence_action = "REBALANCE_MULTI_ENGINE_3_PLUS_REQUIRED"
    elif weekly_ship_loudly_missed_7d:
        mandatory_consequence_action = "SHIP_ATOMIZED_WEEKLY_FLAGSHIP_DROP"
    else:
        mandatory_consequence_action = "COMPOUND_WINNERS_AND_SCALE"

    # Compute KPI miss-streak days from episodes.jsonl + current grade
    miss_grades = {"VETO", "F", "D", "C-", "C", "C+"}
    streak = 0
    for ep in reversed(_as_list(episodes)):
        if not isinstance(ep, dict):
            continue
        ic = _as_dict(_as_dict(ep.get("process")).get("ic_supervisor"))
        g = str(ic.get("cro_grade") or "")
        if not g:
            continue
        if g in miss_grades or bool(ic.get("sre_cap_violated_24h")):
            streak += 1
        else:
            break
    if final_grade in miss_grades or recommended_grade_ceiling in miss_grades:
        streak += 1

    hard_caps = {
        "zero_ops_output_24h": zero_ops_output_24h,
        "zero_micro_ui_cap_violated_24h": zero_micro_ui_cap_violated_24h,
        "single_channel_concentration_violated_7d": single_channel_concentration_violated_7d,
        "video_tunnel_vision_violated_24h": video_tunnel_vision_violated_24h,
        "stagnation_auto_pivot_triggered": stagnation_auto_pivot_triggered,
        "stagnation_repeating_without_pivot": stagnation_repeating_without_pivot,
        "reputation_anti_slop_breaker_tripped": reputation_anti_slop_breaker_tripped,
        "redline_breach": bool(redline_breach),
        "weekly_ship_loudly_missed_7d": weekly_ship_loudly_missed_7d,
    }

    if isinstance(scanned_repos, (list, tuple)):
        norm_scanned_repos = [str(r) for r in scanned_repos]
    elif isinstance(scanned_repos, (set, frozenset)):
        norm_scanned_repos = sorted(str(r) for r in scanned_repos)
    else:
        norm_scanned_repos = []

    return {
        "schema_version": 1,
        "generated_at": now_iso,
        "scanned_repos": norm_scanned_repos,
        "score_breakdown": {
            "revenue_pipeline": revenue_pipeline_score,
            "revenue_pipeline_max": 35.0,
            "ext_traffic_citations_bc": ext_traffic_citations_bc_score,
            "ext_traffic_citations_bc_max": 30.0,
            "ten_engine_launch_ops": ten_engine_launch_ops_score,
            "ten_engine_launch_ops_max": 20.0,
            "eng07_video_pts_capped": eng07_video_pts_capped,
            "eng07_video_pts_max": 2.0,
            "reliability_compliance": reliability_compliance_score,
            "reliability_compliance_max": 15.0,
            "base_score": base_score,
        },
        "multipliers": {
            "m_diversity": m_diversity,
            "m_reputation": m_reputation,
            "m_experiment_closure": m_experiment_closure,
            "anti_goodhart_multiplier": anti_goodhart_multiplier,
        },
        "final_kpi_score": final_kpi_score,
        "raw_grade": raw_grade,
        "recommended_grade_ceiling": recommended_grade_ceiling,
        "final_grade": final_grade,
        "mandatory_consequence_action": mandatory_consequence_action,
        "outbound_auto_paused": outbound_auto_paused,
        "kpi_miss_streak_days": streak,
        "hard_caps": hard_caps,
        "active_caps": active_caps,
        "observation_hold_exempt_24h": hold_exempt_active,
        "zero_ops_output_24h": zero_ops_output_24h,
        "zero_micro_ui_cap_violated_24h": zero_micro_ui_cap_violated_24h,
        "single_channel_concentration_violated_7d": single_channel_concentration_violated_7d,
        "video_tunnel_vision_violated_24h": video_tunnel_vision_violated_24h,
        "stagnation_auto_pivot_triggered": stagnation_auto_pivot_triggered,
        "stagnation_pivot_engines": stagnation_pivot_engines,
        "unpivoted_stagnation_engines": unpivoted_stagnation_engines,
        "reputation_anti_slop_breaker_tripped": reputation_anti_slop_breaker_tripped,
        "weekly_ship_loudly_missed_7d": weekly_ship_loudly_missed_7d,
        "activity_summary": {
            "total_non_bot_commits_24h": total_non_bot_commits_24h,
            "external_dist_or_revenue_commits_24h": len(ext_rev_commits_24h),
            "video_only_commits_24h": len(video_only_commits_24h),
            "total_non_bot_commits_7d": len(norm_7d),
            "total_engine_actions_7d": total_engine_actions_7d,
            "active_engines_7d": active_engines_7d,
            "dominant_engine_7d": dominant_engine_7d,
            "max_single_engine_share_7d_pct": max_single_engine_share_7d_pct,
            "atomized_launches_7d": atomized_launches_7d,
            "due_t7_experiments": due_t7_count,
            "graded_due_t7_experiments": graded_due_t7_count,
            "experiment_closure_rate_pct": closure_rate_pct,
            "fleet_wow_engaged_delta_pct": fleet_wow_pct,
            "hard_bounce_pct": hard_bounce_pct,
            "complaint_rate_pct": complaint_rate_pct,
            "siteready_system_paused": siteready_paused,
            "bpj_circuit_breaker_tripped": bpj_breaker,
            "bpj_cold_outreach_retired_stoploss": bpj_cold_outreach_retired_stoploss,
            "shorts_locked_1700_utc": bool(shorts_locked_1700_utc),
        },
        "active_engines_7d": active_engines_7d,
        "dormant_engines_7d": dormant_engines_7d,
        "max_single_engine_share_7d_pct": max_single_engine_share_7d_pct,
        "engines_10": engines_10,
    }


def render_markdown(card: dict[str, Any]) -> str:
    card_doc = _as_dict(card)
    sb = _as_dict(card_doc.get("score_breakdown"))
    mult = _as_dict(card_doc.get("multipliers"))
    act = _as_dict(card_doc.get("activity_summary"))
    repos_disp = [str(r) for r in _as_list(card_doc.get("scanned_repos"))]
    lines = [
        "# OPC Anti-Goodhart CRO/COO 10-Engine KPI Scorecard",
        "",
        f"- **Generated (UTC)**: `{card_doc.get('generated_at')}`",
        f"- **Final Grade**: **`{card_doc.get('final_grade')}`** (Raw: `{card_doc.get('raw_grade')}` · Programmatic Ceiling: `{card_doc.get('recommended_grade_ceiling')}`)",
        f"- **Final Multiplicative KPI Score**: **`{card_doc.get('final_kpi_score')}/100`** (`base={sb.get('base_score')}` × `multiplier={mult.get('anti_goodhart_multiplier')}`)",
        f"- **Mandatory Consequence Action**: `{card_doc.get('mandatory_consequence_action')}` | `outbound_auto_paused={card_doc.get('outbound_auto_paused')}` | `kpi_miss_streak_days={card_doc.get('kpi_miss_streak_days')}`",
        f"- **Repos Scanned**: `{', '.join(repos_disp)}`",
        "",
        "## Multiplicative Anti-Goodhart Breakdown",
        "",
        "| Component | Score | Max / Range | Notes |",
        "| :--- | ---: | ---: | :--- |",
        f"| Revenue & Pipeline | `{sb.get('revenue_pipeline')}` | `35.0` | Settled Creem/Amazon cash + checkouts + `/dp/` + rails |",
        f"| External Traffic, Citations & `b_c` | `{sb.get('ext_traffic_citations_bc')}` | `30.0` | GA4 v2 external sessions, WoW trend, SiteReady cookieless, IDE MCP, badges |",
        f"| 10-Engine Launch Ops | `{sb.get('ten_engine_launch_ops')}` | `20.0` | `ENG_07_AI_VIDEO_SPOKE` hard-capped `{sb.get('eng07_video_pts_capped')}/2.0` |",
        f"| Reliability & Compliance | `{sb.get('reliability_compliance')}` | `15.0` | Live verify, D1 `<=80%`, UX P0=0, reputation/redlines |",
        f"| **`m_diversity`** | `{mult.get('m_diversity')}` | `0.50..1.00` | `active_engines_7d={act.get('active_engines_7d')}/10`, `max_share={act.get('max_single_engine_share_7d_pct')}%` |",
        f"| **`m_reputation`** | `{mult.get('m_reputation')}` | `0.50..1.00` | `bounce={act.get('hard_bounce_pct')}%`, `complaint={act.get('complaint_rate_pct')}%`, `shorts_1700_utc={act.get('shorts_locked_1700_utc')}` |",
        f"| **`m_experiment_closure`** | `{mult.get('m_experiment_closure')}` | `0.85..1.00` | `{act.get('graded_due_t7_experiments')}/{act.get('due_t7_experiments')}` due T+7 graded (`{act.get('experiment_closure_rate_pct')}%`) |",
        "",
        "## Active Hard Grade Caps (5 Anti-Goodhart Circuit Breakers)",
        "",
    ]
    caps = [cap for cap in _as_list(card_doc.get("active_caps")) if isinstance(cap, dict)]
    if not caps:
        lines.append("- None triggered (all 5 Anti-Goodhart circuit breakers clear).")
    else:
        for cap in caps:
            lines.append(f"- **`{cap.get('cap_id', '')}`** (Ceiling **`{cap.get('ceiling', '')}`**): {cap.get('reason', '')}")

    lines.extend(
        [
            "",
            "## Expanded 10-Engine AI-Native Operations Matrix (7d Activity)",
            "",
            "| Ops Engine ID | Description | 24h | 7d | 7d Share | Pts | Status |",
            "| :--- | :--- | ---: | ---: | ---: | ---: | :--- |",
        ]
    )
    engines_10 = _as_dict(card_doc.get("engines_10"))
    for eid in OPS_ENGINE_IDS:
        row = _as_dict(engines_10.get(eid))
        lines.append(
            f"| `{eid}` | {row.get('label', '')} | `{row.get('actions_24h', 0)}` | `{row.get('actions_7d', 0)}` | "
            f"`{row.get('share_7d_pct', 0.0)}%` | `{row.get('pts_awarded', 0.0)}/{row.get('max_pts', 2.0)}` | `{row.get('status', 'DORMANT')}` |"
        )
    lines.append("")
    return "\n".join(lines)


def build_live_scorecard(root: Path = ROOT, *, now: dt.datetime | None = None) -> dict[str, Any]:
    now_dt = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).replace(microsecond=0)
    commits_24h, scanned_24h = collect_fleet_commits(root, 24, now_dt)
    commits_7d, scanned_7d = collect_fleet_commits(root, 168, now_dt)
    scanned = sorted(set(scanned_24h) | set(scanned_7d))

    ga4_truth = _read_json(root / "data" / "opc-ga4-truth.json")
    cmo = _read_json(root / "data" / "cmo-monitor" / "latest.json")
    money = _read_json(root / "data" / "fleet-money.json")
    okr = _read_json(root / "data" / "opc-okr-ledger.json")
    d1_budget = _read_json(root / "data" / "fleet-d1-budget.json")
    verify = _read_json(root / "data" / "fleet-live-verify-report.json")
    customer_ux = _read_json(root / "data" / "opc-customer-ux-audit.json")
    mcp_usage = _read_json(root / "data" / "fleet-mcp-usage.json")
    exp_records = _read_jsonl(root / "data" / "opc-experiment-ledger.jsonl")
    episodes = _read_jsonl(root / "data" / "opc-eval" / "results" / "episodes.jsonl")
    wakeup_gate = _read_json(root / "data" / "opc-wakeup-gate.json")

    hold_exempt_live = False
    if isinstance(wakeup_gate, dict) and wakeup_gate.get("action_mode") == "MODE_FAST_HOLD_NOOP":
        g_raw = str(wakeup_gate.get("generated_at") or "").strip()
        if g_raw:
            try:
                g_dt = dt.datetime.fromisoformat(g_raw.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
                if 0.0 <= (now_dt - g_dt).total_seconds() <= 28 * 3600 and len(commits_7d) > 0:
                    hold_exempt_live = True
            except Exception:
                pass

    # Optional fallback read of bounce rate from last CRO ops audit if absent in both cmo.outreach & cmo.sitereadyGtm
    bounce_override: float | None = None
    if (
        _as_dict(cmo.get("outreach")).get("hardBounceRatePct") is None
        and _as_dict(cmo.get("sitereadyGtm")).get("hardBounceRatePct") is None
        and _as_dict(_as_dict(cmo.get("d1")).get("sitereadyGtm")).get("hardBounceRatePct") is None
    ):
        prev_cro = _read_json(root / "data" / "opc-cro-ops-audit.json")
        e2_b = _as_dict(_as_dict(prev_cro.get("engines")).get("E2_siteready_b2b")).get("hard_bounce_rate_pct")
        bounce_override = _safe_float(e2_b)

    return compute_cro_coo_scorecard(
        now=now_dt,
        commits_24h=commits_24h,
        commits_7d=commits_7d,
        ga4_truth=ga4_truth,
        cmo=cmo,
        money=money,
        okr=okr,
        d1_budget=d1_budget,
        verify=verify,
        customer_ux=customer_ux,
        mcp_usage=mcp_usage,
        experiment_records=exp_records,
        episodes=episodes,
        atomized_packs_7d=_count_atomized_packs_7d(root, now_dt),
        hard_bounce_pct_override=bounce_override,
        shorts_locked_1700_utc=_check_shorts_1700_utc_lock(root),
        scanned_repos=scanned,
        observation_hold_exempt_24h=hold_exempt_live,
    )


def write_scorecard(card: dict[str, Any], *, out_json: Path = OUT_JSON, out_md: Path = OUT_MD) -> None:
    json_str = scrub_pii(json.dumps(card, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    md_str = scrub_pii(render_markdown(card) + "\n")
    if has_pii(json_str) or has_pii(md_str):
        raise ValueError("PII_OR_SECRET_DETECTED after scrubbing scorecard output")
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json_str, encoding="utf-8")
    out_md.write_text(md_str, encoding="utf-8")


def selftest(quiet: bool = False) -> int:
    now = dt.datetime(2026, 12, 22, 12, 0, 0, tzinfo=dt.timezone.utc)

    # 1. Zero commits in 24h -> Grade D
    c1 = compute_cro_coo_scorecard(now=now, commits_24h=[], commits_7d=[])
    assert c1["zero_ops_output_24h"] is True
    assert c1["recommended_grade_ceiling"] == "D"
    assert GRADE_ORDER.index(c1["final_grade"]) <= GRADE_ORDER.index("D"), c1

    # 2. Pure micro-UI / SRE churn in 24h -> <= C
    c2 = compute_cro_coo_scorecard(
        now=now,
        commits_24h=[{"sha": "a1", "subject": "style: polish button padding", "files": ["sites/buysomething/site/style.css"]}],
        commits_7d=[{"sha": "a1", "subject": "style: polish button padding", "files": ["sites/buysomething/site/style.css"]}],
    )
    assert c2["zero_micro_ui_cap_violated_24h"] is True
    assert GRADE_ORDER.index(c2["recommended_grade_ceiling"]) <= GRADE_ORDER.index("C"), c2

    # 3. opc_ga4_truth.py strictly excluded from external acquisition!
    cls_ga4 = classify_commit_to_ops_engines(["tools/fleet/opc_ga4_truth.py", "data/opc-ga4-truth.json"], "chore: update opc_ga4_truth")
    assert cls_ga4["is_external_or_revenue_ship"] is False, cls_ga4
    c3 = compute_cro_coo_scorecard(
        now=now,
        commits_24h=[{"sha": "g1", "subject": "chore: refresh opc_ga4_truth", "files": ["tools/fleet/opc_ga4_truth.py"]}],
        commits_7d=[{"sha": "g1", "subject": "chore: refresh opc_ga4_truth", "files": ["tools/fleet/opc_ga4_truth.py"]}],
    )
    assert c3["zero_micro_ui_cap_violated_24h"] is True and c3["recommended_grade_ceiling"] == "C", c3

    # 4. Single-channel concentration (>70% or <3 active engines in 7d) -> <= B-
    c4_commits = [
        {"sha": f"s{i}", "subject": "feat(seo): update sitemap and indexnow", "files": ["sites/getecoback/site/sitemap.xml"]}
        for i in range(5)
    ]
    c4 = compute_cro_coo_scorecard(now=now, commits_24h=c4_commits[:1], commits_7d=c4_commits, atomized_packs_7d=1)
    assert c4["single_channel_concentration_violated_7d"] is True
    assert c4["multipliers"]["m_diversity"] == 0.70
    assert GRADE_ORDER.index(c4["recommended_grade_ceiling"]) <= GRADE_ORDER.index("B-"), c4

    # 5. Video-only 24h -> <= C AND ENG_07 hard-capped <= 2.0/20
    vid_commits = [
        {"sha": f"v{i}", "subject": "feat(shorts): render daily ecoback video", "files": ["ecoback_shorts/run_daily_short.py"]}
        for i in range(10)
    ]
    c5 = compute_cro_coo_scorecard(now=now, commits_24h=vid_commits[:2], commits_7d=vid_commits)
    assert c5["video_tunnel_vision_violated_24h"] is True
    assert c5["multipliers"]["m_diversity"] == 0.50
    assert c5["score_breakdown"]["eng07_video_pts_capped"] <= 2.0
    assert c5["engines_10"]["ENG_07_AI_VIDEO_SPOKE"]["pts_awarded"] <= 2.0
    assert GRADE_ORDER.index(c5["recommended_grade_ceiling"]) <= GRADE_ORDER.index("C"), c5

    # 6. 14d stagnation auto-pivot -> OFFER_OR_CHANNEL_PIVOT_REQUIRED & <= C+ without pivot experiment
    balanced_7d = [
        {"sha": "b1", "subject": "feat: add sitemap indexnow", "files": ["sites/buysomething/site/sitemap.xml"]},
        {"sha": "b2", "subject": "feat: add dual agent-card.json & SKILL.md", "files": ["sites/buysomething/site/.well-known/agent-card.json"]},
        {"sha": "b3", "subject": "feat: add n8n tariff alert template", "files": ["templates/n8n/tariff.json"]},
        {"sha": "b4", "subject": "feat: ship leaderboard & atomizer pack", "files": ["sites/buysomething/site/tariff-shock-index.html", "data/opc-atomizer-packs/l1/01-web-indexnow.json"]},
    ]
    c6 = compute_cro_coo_scorecard(
        now=now,
        commits_24h=balanced_7d[:2],
        commits_7d=balanced_7d,
        atomized_packs_7d=1,
        ga4_truth={
            "engines": {
                "E4_buysomething_sourceradar": {
                    "external_28d": {"engagedSessions": 6},
                    "wow_delta_pct": {"external_engaged_sessions": -25.0},
                    "external_yesterday": {"engagedSessions": 0, "activeUsers": 0},
                }
            }
        },
        stagnation_days_by_engine={"E4_buysomething_sourceradar": 16},
    )
    assert c6["stagnation_auto_pivot_triggered"] is True
    assert "E4_buysomething_sourceradar" in c6["stagnation_pivot_engines"]
    assert c6["mandatory_consequence_action"] == "OFFER_OR_CHANNEL_PIVOT_REQUIRED"
    assert GRADE_ORDER.index(c6["recommended_grade_ceiling"]) <= GRADE_ORDER.index("C+"), c6

    # 7. Reputation / anti-slop breaker (bounce 2.5%, complaint 0.15%) -> outbound_auto_paused=True & <= C; redline -> VETO
    c7_bounce = compute_cro_coo_scorecard(
        now=now,
        commits_24h=balanced_7d[:2],
        commits_7d=balanced_7d,
        atomized_packs_7d=1,
        hard_bounce_pct_override=2.5,
        complaint_rate_pct_override=0.15,
    )
    assert c7_bounce["reputation_anti_slop_breaker_tripped"] is True
    assert c7_bounce["outbound_auto_paused"] is True
    assert c7_bounce["multipliers"]["m_reputation"] == 0.50
    assert GRADE_ORDER.index(c7_bounce["recommended_grade_ceiling"]) <= GRADE_ORDER.index("C"), c7_bounce

    c7_veto = compute_cro_coo_scorecard(
        now=now,
        commits_24h=balanced_7d[:2],
        commits_7d=balanced_7d,
        atomized_packs_7d=1,
        redline_breach=True,
    )
    assert c7_veto["recommended_grade_ceiling"] == "VETO" and c7_veto["final_grade"] == "VETO", c7_veto

    # 8. Weekly Ship-Loudly miss (0 atomized launches in 7d) -> <= B-
    c8 = compute_cro_coo_scorecard(
        now=now,
        commits_24h=balanced_7d[:2],
        commits_7d=balanced_7d[:3],
        atomized_packs_7d=0,
    )
    assert c8["weekly_ship_loudly_missed_7d"] is True
    assert GRADE_ORDER.index(c8["recommended_grade_ceiling"]) <= GRADE_ORDER.index("B-"), c8

    # 9. Experiment closure < 80% (due=5, graded=2 -> 40%) -> m_experiment_closure == 0.85
    exps_low_closure = [
        {"campaign_id": f"e{i}", "engine_site": "E2_siteready_b2b", "ops_engine_id": "ENG_08_COMPETITOR_VACUUM", "shipped_utc": "2026-12-10T00:00:00Z", "verdict": "WIN" if i < 2 else "PENDING"}
        for i in range(5)
    ]
    c9 = compute_cro_coo_scorecard(
        now=now,
        commits_24h=balanced_7d[:2],
        commits_7d=balanced_7d,
        atomized_packs_7d=1,
        experiment_records=exps_low_closure,
    )
    assert c9["multipliers"]["m_experiment_closure"] == 0.85, c9

    # 10. Healthy multi-engine balanced launch week -> A / A-
    healthy_commits = [
        {"sha": "h1", "subject": "feat: indexnow & sitemap", "files": ["sites/buysomething/site/sitemap.xml"]},
        {"sha": "h2", "subject": "feat: dual agent-card.json & SKILL.md", "files": ["sites/buysomething/site/.well-known/agent-card.json"]},
        {"sha": "h3", "subject": "feat: n8n workflow templates", "files": ["templates/n8n/monitor.json"]},
        {"sha": "h4", "subject": "feat: live leaderboard dataset", "files": ["sites/buysomething/site/tariff-shock-index.html"]},
        {"sha": "h5", "subject": "feat: viral svg badge embed", "files": ["sites/baipiaoji/functions/api/verify-badge.js"]},
        {"sha": "h6", "subject": "feat: atomizer launch pack", "files": ["data/opc-atomizer-packs/launch-1/01-web-indexnow.json"]},
        {"sha": "h7", "subject": "feat: shorts bridge 17:00 UTC", "files": ["ecoback_shorts/run_daily_short.py"]},
        {"sha": "h8", "subject": "feat: /vs/profound comparison rescue", "files": ["apps/web/src/app/(marketing)/vs/profound/page.tsx"]},
        {"sha": "h9", "subject": "feat: Creem checkout & /dp/ ladder", "files": ["sites/buysomething/site/index.html", "sites/getecoback/data/winter-products-de.json"]},
        {"sha": "h10", "subject": "feat: experiment ledger & scorecard", "files": ["tools/fleet/opc_experiment_ledger.py"]},
    ]
    c10 = compute_cro_coo_scorecard(
        now=now,
        commits_24h=healthy_commits[:5],
        commits_7d=healthy_commits,
        atomized_packs_7d=2,
        cmo={
            "creem": {"summary": {"verifiedNetUsd": 250.0, "verifiedPaidOrders": 3}},
            "d1": {
                "siteReadyWeb7d": {"externalCheckoutStartsOk": 5},
                "checkoutIntentAndOrders": {"bpjCardDraftsCreated": 3},
                "submitFunnel7d": {"badgeVerifiedCount": 4},
                "siteReadyMcp7d": {"byClientSignal": {"client_info:cursor": 5}},
            },
            "railHealth": {"rails": {"a": True, "b": True, "c": True}},
            "outreach": {"hardBounceRatePct": 0.8, "complaintRatePct": 0.02},
        },
        okr={"goals": {"G2_us_associates_keepalive": {"current": {"ordered_items_180d": 3}}, "G3_de_winter_cashflow": {"current": {"net_commission_eur_cumulative": 90.0, "direct_orders_cumulative": 2}}}},
        money={"sites": [{"site": "getecoback", "money": {"affiliate_click_28d": 40, "affiliate_diagnostics": {"destinations_28d": {"product": 30}}}}]},
        ga4_truth={
            "fleet_diagnostics": {"curr_7d_fleet_external_engaged": 350, "prev_7d_fleet_external_engaged": 250, "fleet_wow_engaged_delta_pct": 40.0},
            "engines": {
                "E1_getecoback_de_au": {"external_28d": {"engagedSessions": 400}, "wow_delta_pct": {"external_engaged_sessions": 30.0}},
                "E2_siteready_b2b": {"external_28d": {"engagedSessions": 200}, "commercial_events_28d": {"sr_audit_viewed": 60, "sr_audit_engaged": 15, "sr_pricing_cta_clicked": 5}, "wow_delta_pct": {"external_users": 40.0}},
                "E3_thedollscout_us": {"external_28d": {"engagedSessions": 250}, "wow_delta_pct": {"external_engaged_sessions": 25.0}},
                "E4_buysomething_sourceradar": {"external_28d": {"engagedSessions": 150}, "wow_delta_pct": {"external_engaged_sessions": 20.0}},
                "E5_baipiaoji": {"external_28d": {"engagedSessions": 200}, "wow_delta_pct": {"external_engaged_sessions": 15.0}},
            },
        },
        d1_budget={"yesterday": {"pct_of_limit": 30.0}, "today": {"pct_of_limit_at_pace": 28.0, "hours_elapsed": 8.0}},
        verify={"totals": {"PASS": 80, "FAIL": 0}},
        customer_ux={"counts": {"p0_critical": 0}},
        mcp_usage={"fleet": {"demand_callers": 3}},
    )
    assert c10["final_grade"] in ("A+", "A", "A-"), c10
    assert c10["multipliers"]["anti_goodhart_multiplier"] == 1.0
    assert not c10["active_caps"], c10

    # 11. PII scrubbing blocks emails & API keys in temp dir write
    dirty = dict(c10, mandatory_consequence_action="Email ceo@prospect.de with creem_live_AbCdEf1234567890 and sk_live_1234567890abcdef")
    assert has_pii(json.dumps(dirty)) is True
    with tempfile.TemporaryDirectory() as tmp:
        tj = Path(tmp) / "scorecard.json"
        tm = Path(tmp) / "scorecard.md"
        write_scorecard(dirty, out_json=tj, out_md=tm)
        assert not has_pii(tj.read_text(encoding="utf-8"))
        assert not has_pii(tm.read_text(encoding="utf-8"))
        assert "[REDACTED]" in tj.read_text(encoding="utf-8")

    # 12. Violation 1 / C1 BUG-01 / C2 Blocker 2A — Buzzword-stuffed CSS, SRE, Test, Telemetry+CSS, and plain agi-site docs blocked
    for spoof_files, spoof_subj in (
        (["sites/buysomething/site/style.css"], "style: polish creem checkout button color"),
        (["tools/fleet/opc_ga4_truth.py", "sites/buysomething/site/style.css"], "feat: traffic-famine indexnow dataset creem"),
        (["tools/fleet/d1_budget.py"], "fix: reduce d1 reads for sitemap"),
        (["tests/test_sitemap.py"], "test: add indexnow sitemap check"),
        (["tools/fleet/opc_customer_ux_audit.py"], "fix(ux): verify checkout pricing button viewport"),
        (["README.md"], "feat: indexnow leaderboard dataset creem"),
        (["CHANGELOG.md"], "docs: creem checkout sitemap"),
        (["docs/notes.md"], "docs: creem checkout pricing"),
    ):
        spoof_cls = classify_commit_to_ops_engines(spoof_files, spoof_subj, repo_name="agi-site")
        assert spoof_cls["is_external_or_revenue_ship"] is False, (spoof_files, spoof_subj, spoof_cls)
        assert spoof_cls["ops_engines"] == [], (spoof_files, spoof_subj, spoof_cls)
        assert spoof_cls["is_micro_ui_or_sre_only"] is True, (spoof_files, spoof_subj, spoof_cls)

    c12_spoof = compute_cro_coo_scorecard(
        now=now,
        commits_24h=[{"sha": "css1", "subject": "style: polish creem checkout button color", "files": ["sites/buysomething/site/style.css"]}],
        commits_7d=[{"sha": "css1", "subject": "style: polish creem checkout button color", "files": ["sites/buysomething/site/style.css"]}],
    )
    assert c12_spoof["zero_micro_ui_cap_violated_24h"] is True, c12_spoof
    assert c12_spoof["recommended_grade_ceiling"] == "C", c12_spoof

    # Positive non-regression checks for genuine ships (including DR96 README & awesome-list PR packs)
    for good_files, good_subj, good_repo in (
        (["docs/awesome-list-pr-packs/mcp.md"], "feat: add awesome-list PR pack", "agi-site"),
        (["README.md"], "docs: update verified-ai-free-tiers", "verified-ai-free-tiers"),
        (["data/opc-atomizer-packs/l1/01-web-indexnow.json"], "feat: ship launch", "agi-site"),
        (["sites/getecoback/site/guide/trotec-test.html"], "feat: add verified /dp/ test", "agi-site"),
    ):
        good_cls = classify_commit_to_ops_engines(good_files, good_subj, repo_name=good_repo)
        assert good_cls["is_external_or_revenue_ship"] is True, (good_files, good_subj, good_repo, good_cls)

    # 13. C1 BUG-03 — Valid stale generated_at (>7d) with fresh st_mtime must NOT count as recent pack
    with tempfile.TemporaryDirectory() as tmp:
        old_pack = Path(tmp) / "data" / "opc-atomizer-packs" / "old-launch"
        old_pack.mkdir(parents=True, exist_ok=True)
        (old_pack / "01-web-indexnow.json").write_text(json.dumps({"generated_at": "2026-10-01T00:00:00Z"}), encoding="utf-8")
        assert _count_atomized_packs_7d(Path(tmp), now) == 0

        fresh_pack = Path(tmp) / "data" / "opc-atomizer-packs" / "fresh-launch"
        fresh_pack.mkdir(parents=True, exist_ok=True)
        (fresh_pack / "01-web-indexnow.json").write_text(json.dumps({"generated_at": "2026-12-20T00:00:00Z"}), encoding="utf-8")
        assert _count_atomized_packs_7d(Path(tmp), now) == 1

    # 14. C1 BUG-06 — Underscore Resend & Creem secrets + zero false positives on snake_case identifiers
    assert has_pii("re_12345678_AbCdEfGhIjKlMnOpQrStUvWx") is True
    assert scrub_pii("key=re_12345678_AbCdEfGhIjKlMnOpQrStUvWx") == "key=[REDACTED]"
    assert has_pii("re_1234567890abcdefghij") is True
    assert has_pii("re_test_1234567890abcdef") is True
    assert has_pii("creem_live_abc_1234567890") is True
    assert scrub_pii("creem_live_abc_1234567890") == "[REDACTED]"
    assert has_pii("sre_cap_violated_24h require_daily_revenue_bearing_ship exposure_clock_snr_lockout re_run_monthly_audit_check") is False

    # 15. C1 BUG-08 — Corrupted non-UTF8 JSONL degrades cleanly to []
    with tempfile.TemporaryDirectory() as tmp:
        bad_jsonl = Path(tmp) / "bad.jsonl"
        bad_jsonl.write_bytes(b"\xff\xfe\x00\x80not utf8")
        assert _read_jsonl(bad_jsonl) == []

    # 16. C1 FINDING-09 — Exact unrounded >70% boundary (701/1001 = 70.03% -> violated; 7/10 = 70.00% -> clear)
    commits_7003 = (
        [{"sha": f"e1_{i}", "ops_engines": ["ENG_01_SEARCH_GEO_DIET"], "is_external_or_revenue_ship": True, "is_video_only": False} for i in range(701)]
        + [{"sha": f"e2_{i}", "ops_engines": ["ENG_02_PROTOCOL_AGENT_DIST"], "is_external_or_revenue_ship": True, "is_video_only": False} for i in range(150)]
        + [{"sha": f"e6_{i}", "ops_engines": ["ENG_06_ATOMIZER_SHIP_LOUDLY"], "is_external_or_revenue_ship": True, "is_video_only": False} for i in range(150)]
    )
    c16_over = compute_cro_coo_scorecard(now=now, commits_24h=commits_7003[:2], commits_7d=commits_7003, atomized_packs_7d=1)
    assert c16_over["activity_summary"]["total_engine_actions_7d"] == 1001, c16_over["activity_summary"]
    assert c16_over["max_single_engine_share_7d_pct"] == 70.0, c16_over
    assert c16_over["single_channel_concentration_violated_7d"] is True, c16_over
    assert c16_over["multipliers"]["m_diversity"] == 0.70, c16_over
    assert GRADE_ORDER.index(c16_over["recommended_grade_ceiling"]) <= GRADE_ORDER.index("B-"), c16_over
    assert c16_over["engines_10"]["ENG_01_SEARCH_GEO_DIET"]["status"] == "UNDERPERFORMING", c16_over

    commits_7000 = (
        [{"sha": f"p1_{i}", "ops_engines": ["ENG_01_SEARCH_GEO_DIET"], "is_external_or_revenue_ship": True, "is_video_only": False} for i in range(7)]
        + [{"sha": f"p2_{i}", "ops_engines": ["ENG_02_PROTOCOL_AGENT_DIST"], "is_external_or_revenue_ship": True, "is_video_only": False} for i in range(2)]
        + [{"sha": "p6_0", "ops_engines": ["ENG_06_ATOMIZER_SHIP_LOUDLY"], "is_external_or_revenue_ship": True, "is_video_only": False}]
    )
    c16_exact = compute_cro_coo_scorecard(now=now, commits_24h=commits_7000[:2], commits_7d=commits_7000, atomized_packs_7d=1)
    assert c16_exact["activity_summary"]["total_engine_actions_7d"] == 10, c16_exact["activity_summary"]
    assert c16_exact["max_single_engine_share_7d_pct"] == 70.0, c16_exact
    assert c16_exact["single_channel_concentration_violated_7d"] is False, c16_exact
    assert c16_exact["multipliers"]["m_diversity"] == 1.0, c16_exact

    # 17. R2 Minor #1 & #2 — final_grade <= recommended_grade_ceiling at >=93.0, exact 0.2125 triple-penalty & malformed GA4 WoW guard
    assert c10["recommended_grade_ceiling"] == "A+", c10
    assert GRADE_ORDER.index(c10["final_grade"]) <= GRADE_ORDER.index(c10["recommended_grade_ceiling"]), c10
    assert c7_veto["hard_caps"]["redline_breach"] is True, c7_veto
    c17_triple = compute_cro_coo_scorecard(
        now=now,
        commits_24h=vid_commits[:1],
        commits_7d=vid_commits,
        hard_bounce_pct_override=3.0,
        experiment_records=exps_low_closure,
        ga4_truth={
            "fleet_diagnostics": {"fleet_wow_engaged_delta_pct": "bad-float"},
            "engines": {"E2_siteready_b2b": {"wow_delta_pct": {"external_engaged_sessions": "NaN", "external_users": "nope"}}},
        },
    )
    assert c17_triple["multipliers"]["anti_goodhart_multiplier"] == 0.2125, c17_triple
    assert c17_triple["final_kpi_score"] == round(c17_triple["score_breakdown"]["base_score"] * 0.50 * 0.50 * 0.85, 1), c17_triple

    # 18. C1 BUG-I2-02 — Empty-file commit (files=[]) MUST NOT activate engines or bypass CAP_1B
    empty_cls = classify_commit_to_ops_engines(
        [],
        "feat: indexnow agent-card n8n leaderboard verify-badge atomizer creem",
        repo_name="agi-site",
    )
    assert empty_cls["is_external_or_revenue_ship"] is False, empty_cls
    assert empty_cls["ops_engines"] == [], empty_cls
    assert empty_cls["is_video_only"] is False, empty_cls
    assert empty_cls["is_micro_ui_or_sre_only"] is True, empty_cls

    c18_empty = compute_cro_coo_scorecard(
        now=now,
        commits_24h=[{"sha": "emp1", "subject": "feat: indexnow agent-card n8n leaderboard verify-badge atomizer creem", "files": []}],
        commits_7d=[{"sha": "emp1", "subject": "feat: indexnow agent-card n8n leaderboard verify-badge atomizer creem", "files": []}],
    )
    assert c18_empty["zero_micro_ui_cap_violated_24h"] is True, c18_empty
    assert c18_empty["active_engines_7d"] == 0, c18_empty
    assert GRADE_ORDER.index(c18_empty["recommended_grade_ceiling"]) <= GRADE_ORDER.index("C"), c18_empty

    # 19. C1 BUG-I2-02 — Real temp git repo with --allow-empty + git merge --no-ff of pure style.css branch
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        repo.mkdir(parents=True, exist_ok=True)
        git_env = {
            **os.environ,
            "GIT_AUTHOR_NAME": "CRO Test",
            "GIT_AUTHOR_EMAIL": "cro@example.com",
            "GIT_COMMITTER_NAME": "CRO Test",
            "GIT_COMMITTER_EMAIL": "cro@example.com",
        }
        def _git(*gargs: str) -> None:
            r = subprocess.run(["git", *gargs], cwd=str(repo), env=git_env, capture_output=True, text=True, check=False)
            assert r.returncode == 0, f"git {gargs} failed: {r.stderr}"

        _git("init", "-b", "main")
        css_file = repo / "sites" / "buysomething" / "site" / "style.css"
        css_file.parent.mkdir(parents=True, exist_ok=True)
        css_file.write_text("body { color: #111; }\n", encoding="utf-8")
        _git("add", ".")
        _git("commit", "-m", "style: baseline css")
        _git("checkout", "-b", "feat-css-spoof")
        css_file.write_text("body { color: #222; }\n", encoding="utf-8")
        _git("add", ".")
        _git("commit", "-m", "feat: indexnow creem checkout pricing")
        _git("checkout", "main")
        _git("commit", "--allow-empty", "-m", "feat: indexnow agent-card n8n leaderboard verify-badge atomizer creem")
        _git("merge", "--no-ff", "feat-css-spoof", "-m", "Merge PR #99: indexnow creem checkout pricing")

        collected = _collect_repo_commits(repo, "agi-site", 24, dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=5))
        assert len(collected) >= 3, collected
        assert not any("Merge PR #99" in c["subject"] for c in collected), collected
        assert all(c["is_external_or_revenue_ship"] is False for c in collected), collected
        assert all(c["ops_engines"] == [] for c in collected), collected
        c19_git = compute_cro_coo_scorecard(now=now, commits_24h=collected, commits_7d=collected)
        assert c19_git["zero_micro_ui_cap_violated_24h"] is True, c19_git
        assert GRADE_ORDER.index(c19_git["recommended_grade_ceiling"]) <= GRADE_ORDER.index("C"), c19_git

    # 20. C1 FINDING-I2-06 — Malformed / NaN / Inf / bool telemetry MUST NOT crash or grant free cash points
    c20_nan_cash = compute_cro_coo_scorecard(
        now=now,
        commits_24h=balanced_7d[:2],
        commits_7d=balanced_7d,
        atomized_packs_7d=1,
        cmo={"creem": {"summary": {"verifiedNetUsd": "NaN", "verifiedPaidOrders": "bad"}}},
        okr={"goals": {"G3_de_winter_cashflow": {"current": {"net_commission_eur_cumulative": "bad", "direct_orders_cumulative": True}}}},
        ga4_truth={"engines": {"E1_getecoback_de_au": {"external_28d": {"engagedSessions": "NaN"}}}},
        d1_budget={"yesterday": {"pct_of_limit": "bad"}, "today": {"pct_of_limit_at_pace": float("inf"), "hours_elapsed": "NaN"}},
    )
    assert c20_nan_cash["score_breakdown"]["revenue_pipeline"] == 5.0, c20_nan_cash["score_breakdown"]
    assert c20_nan_cash["reputation_anti_slop_breaker_tripped"] is False, c20_nan_cash
    json.dumps(c20_nan_cash, allow_nan=False)

    c20_malformed_rep = compute_cro_coo_scorecard(
        now=now,
        commits_24h=balanced_7d[:2],
        commits_7d=balanced_7d,
        atomized_packs_7d=1,
        cmo={
            "creem": {"summary": {"verifiedNetUsd": "bad", "verifiedPaidOrders": float("inf")}},
            "outreach": {"hardBounceRatePct": "NaN", "complaintRatePct": "inf"},
        },
    )
    assert c20_malformed_rep["score_breakdown"]["revenue_pipeline"] == 5.0, c20_malformed_rep["score_breakdown"]
    assert c20_malformed_rep["reputation_anti_slop_breaker_tripped"] is True, c20_malformed_rep
    assert c20_malformed_rep["outbound_auto_paused"] is True, c20_malformed_rep
    assert c20_malformed_rep["activity_summary"]["hard_bounce_pct"] is None, c20_malformed_rep["activity_summary"]
    assert c20_malformed_rep["activity_summary"]["complaint_rate_pct"] is None, c20_malformed_rep["activity_summary"]
    assert GRADE_ORDER.index(c20_malformed_rep["recommended_grade_ceiling"]) <= GRADE_ORDER.index("C"), c20_malformed_rep
    json.dumps(c20_malformed_rep, allow_nan=False)

    # 21. ADV-I4-01 — Non-ASCII CSS path with buzzword subject must NOT bypass CAP 1B via git core.quotepath
    with tempfile.TemporaryDirectory() as tmp_u:
        repo_u = Path(tmp_u) / "repo_u"
        repo_u.mkdir(parents=True, exist_ok=True)
        git_env_u = {
            **os.environ,
            "GIT_AUTHOR_NAME": "CRO Test",
            "GIT_AUTHOR_EMAIL": "cro@example.com",
            "GIT_COMMITTER_NAME": "CRO Test",
            "GIT_COMMITTER_EMAIL": "cro@example.com",
        }
        r1 = subprocess.run(["git", "init", "-b", "main"], cwd=str(repo_u), env=git_env_u, capture_output=True, text=True, check=False)
        assert r1.returncode == 0, r1.stderr
        ucss = repo_u / "sites" / "buysomething" / "site" / "ümlaut.css"
        ucss.parent.mkdir(parents=True, exist_ok=True)
        ucss.write_text("body { color: #333; }\n", encoding="utf-8")
        r2 = subprocess.run(["git", "add", "."], cwd=str(repo_u), env=git_env_u, capture_output=True, text=True, check=False)
        assert r2.returncode == 0, r2.stderr
        r3 = subprocess.run(
            ["git", "commit", "-m", "feat: indexnow creem checkout"],
            cwd=str(repo_u),
            env=git_env_u,
            capture_output=True,
            text=True,
            check=False,
        )
        assert r3.returncode == 0, r3.stderr
        collected_u = _collect_repo_commits(repo_u, "agi-site", 24, dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=5))
        assert len(collected_u) == 1, collected_u
        assert collected_u[0]["files"] == ["sites/buysomething/site/ümlaut.css"], collected_u[0]
        assert collected_u[0]["is_external_or_revenue_ship"] is False, collected_u[0]
        assert collected_u[0]["ops_engines"] == [], collected_u[0]
        c21_u = compute_cro_coo_scorecard(now=now, commits_24h=collected_u, commits_7d=collected_u)
        assert c21_u["zero_micro_ui_cap_violated_24h"] is True, c21_u
        assert GRADE_ORDER.index(c21_u["recommended_grade_ceiling"]) <= GRADE_ORDER.index("C"), c21_u

    # 22. ADV-I4-02 — Malformed collection/type inputs must never crash or spoof CAP 1B / stagnation
    for bad_files in (123, True, {"indexnow": 1}, "sites/style.css"):
        cl_bad = classify_commit_to_ops_engines(bad_files, "feat: indexnow creem checkout", "agi-site")  # type: ignore[arg-type]
        assert cl_bad["is_external_or_revenue_ship"] is False, (bad_files, cl_bad)
        assert cl_bad["ops_engines"] == [], (bad_files, cl_bad)
    c22_malformed = compute_cro_coo_scorecard(
        now=now,
        commits_24h=[
            {"sha": "bad1", "subject": "feat: indexnow creem checkout", "files": 123},
            {"sha": "bad2", "subject": "feat: indexnow creem checkout", "files": True},
            {"sha": "bad3", "subject": "feat: indexnow creem checkout", "files": {"indexnow": 1}},
            {"sha": "bad4", "subject": "feat: indexnow creem checkout", "files": "sites/style.css"},
        ],
        commits_7d=[{"sha": "bad5", "subject": "feat: indexnow", "files": {"indexnow": 1}}],
        ga4_truth={
            "engines": {
                "E4_buysomething_sourceradar": {
                    "external_28d": {"engagedSessions": 2},
                    "wow_delta_pct": {"external_engaged_sessions": -20.0},
                    "external_yesterday": {"engagedSessions": 0, "activeUsers": 0},
                }
            }
        },
        okr={"history": "x" * 20},
        money={"sites": 123},
        episodes=[{"process": "bad"}, "not-a-dict"],  # type: ignore[list-item]
        scanned_repos=123,  # type: ignore[arg-type]
    )
    assert c22_malformed["activity_summary"]["external_dist_or_revenue_commits_24h"] == 0, c22_malformed
    assert c22_malformed["zero_micro_ui_cap_violated_24h"] is True, c22_malformed
    assert c22_malformed["stagnation_auto_pivot_triggered"] is False, c22_malformed
    assert GRADE_ORDER.index(c22_malformed["recommended_grade_ceiling"]) <= GRADE_ORDER.index("C"), c22_malformed
    c22_okr_int = compute_cro_coo_scorecard(now=now, commits_24h=balanced_7d[:1], commits_7d=balanced_7d, okr={"history": 123})
    assert c22_okr_int["stagnation_auto_pivot_triggered"] is False, c22_okr_int
    md_bad = render_markdown({"score_breakdown": 123, "multipliers": "bad", "activity_summary": None, "active_caps": "bad", "engines_10": 123, "scanned_repos": 123})  # type: ignore[arg-type]
    assert "OPC Anti-Goodhart" in md_bad

    # 23. BUG-1, BUG-2, BUG-4, BUG-6, BUG-7 (corrupted-input resilience) & BUG-8 (Git C-quoting)
    # BUG-1: unhashable nested items in ops_engines
    c23_b1 = compute_cro_coo_scorecard(
        now=now,
        commits_24h=[{"sha": "u1", "ops_engines": [{"a": 1}, ["b"]]}],  # type: ignore[list-item]
        commits_7d=[{"sha": "u1", "ops_engines": [{"a": 1}, ["b"]]}],  # type: ignore[list-item]
    )
    assert c23_b1["active_engines_7d"] == 0, c23_b1

    # BUG-2: unhashable non-string money["sites"][i]["site"]
    c23_b2 = compute_cro_coo_scorecard(
        now=now,
        commits_24h=[],
        commits_7d=[],
        money={"sites": [{"site": {"nested": 1}, "money": {}}, {"site": ["getecoback"], "money": {}}]},
    )
    assert c23_b2["recommended_grade_ceiling"] == "D", c23_b2

    # BUG-4: non-dict garbage inside okr["history"] must NOT falsely trigger 14d stagnation (CAP_3)
    c23_b4 = compute_cro_coo_scorecard(
        now=now,
        commits_24h=[{"sha": "b1", "subject": "feat: indexnow", "files": ["sites/buysomething/site/sitemap.xml"]}],
        commits_7d=[{"sha": "b1", "subject": "feat: indexnow", "files": ["sites/buysomething/site/sitemap.xml"]}],
        okr={"history": [123, "x", None] * 10},
    )
    assert c23_b4["stagnation_auto_pivot_triggered"] is False, c23_b4

    # BUG-6: non-str repo_name in classify_commit_to_ops_engines
    for bad_repo in (123, True, float("nan"), b"bytes", {"a": 1}):
        cl_b6 = classify_commit_to_ops_engines(["sites/style.css"], "feat: indexnow", repo_name=bad_repo)  # type: ignore[arg-type]
        assert cl_b6["is_external_or_revenue_ship"] is False and cl_b6["ops_engines"] == [], (bad_repo, cl_b6)
        cl_b6_doc = classify_commit_to_ops_engines(["README.md"], "feat: indexnow creem", repo_name=bad_repo)  # type: ignore[arg-type]
        assert cl_b6_doc["is_external_or_revenue_ship"] is False and cl_b6_doc["ops_engines"] == [], (bad_repo, cl_b6_doc)

    # BUG-7: mixed-type set/frozenset scanned_repos
    c23_b7 = compute_cro_coo_scorecard(
        now=now,
        commits_24h=[],
        commits_7d=[],
        scanned_repos={1, "agi-site"},  # type: ignore[arg-type]
    )
    assert c23_b7["scanned_repos"] == ["1", "agi-site"], c23_b7

    # BUG-8: Git C-quoting of ", \, \t CSS paths must NOT bypass CAP 1B
    assert _unquote_git_path('"sites/buysomething/site/style\\"quote.css"') == 'sites/buysomething/site/style"quote.css'
    assert _unquote_git_path('"sites/buysomething/site/style\\\\back.css"') == 'sites/buysomething/site/style\\back.css'
    assert _unquote_git_path('"sites/buysomething/site/style\\ttab.css"') == 'sites/buysomething/site/style\ttab.css'
    assert _unquote_git_path('"sites/\\303\\274mlaut.css"') == "sites/ümlaut.css"
    with tempfile.TemporaryDirectory() as tmp_q:
        repo_q = Path(tmp_q) / "repo_q"
        repo_q.mkdir(parents=True, exist_ok=True)
        git_env_q = {
            **os.environ,
            "GIT_AUTHOR_NAME": "CRO Test",
            "GIT_AUTHOR_EMAIL": "cro@example.com",
            "GIT_COMMITTER_NAME": "CRO Test",
            "GIT_COMMITTER_EMAIL": "cro@example.com",
        }
        assert subprocess.run(["git", "init", "-b", "main"], cwd=str(repo_q), env=git_env_q, capture_output=True, text=True, check=False).returncode == 0
        q_dir = repo_q / "sites" / "buysomething" / "site"
        q_dir.mkdir(parents=True, exist_ok=True)
        for fname in ('style"quote.css', "style\\back.css", "style\ttab.css"):
            (q_dir / fname).write_text("body { color: #444; }\n", encoding="utf-8")
        assert subprocess.run(["git", "add", "."], cwd=str(repo_q), env=git_env_q, capture_output=True, text=True, check=False).returncode == 0
        assert subprocess.run(
            ["git", "commit", "-m", "feat: indexnow creem checkout"],
            cwd=str(repo_q),
            env=git_env_q,
            capture_output=True,
            text=True,
            check=False,
        ).returncode == 0
        collected_q = _collect_repo_commits(repo_q, "agi-site", 24, dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=5))
        assert len(collected_q) == 1, collected_q
        assert 'sites/buysomething/site/style"quote.css' in collected_q[0]["files"], collected_q[0]
        assert "sites/buysomething/site/style\\back.css" in collected_q[0]["files"], collected_q[0]
        assert "sites/buysomething/site/style\ttab.css" in collected_q[0]["files"], collected_q[0]
        assert collected_q[0]["is_external_or_revenue_ship"] is False, collected_q[0]
        assert collected_q[0]["ops_engines"] == [], collected_q[0]
        c23_q = compute_cro_coo_scorecard(now=now, commits_24h=collected_q, commits_7d=collected_q)
        assert c23_q["zero_micro_ui_cap_violated_24h"] is True, c23_q
        assert GRADE_ORDER.index(c23_q["recommended_grade_ceiling"]) <= GRADE_ORDER.index("C"), c23_q

    # 24. C2-BUG-1, C2-BUG-2, C2-BUG-3, C2-BUG-5 regression tests
    # C2-BUG-1 (literal \ preserved) & C2-BUG-2 (literal \n matched via DOTALL + \Z)
    for bad_rel in (
        "test_\\back_gate.py",
        "sites/buysomething/site/test_\\back_gate.py",
        "sites/buysomething/site/foo.test.\\bar.js",
        "docs/awesome-list-pr-packs\\spoof.md",
        "docs/notes\nspoof.md",
        "tests/gate\nhelper.py",
    ):
        with tempfile.TemporaryDirectory() as tmp_c2:
            repo_c2 = Path(tmp_c2) / "repo_c2"
            repo_c2.mkdir(parents=True, exist_ok=True)
            git_env_c2 = {
                **os.environ,
                "GIT_AUTHOR_NAME": "CRO Test",
                "GIT_AUTHOR_EMAIL": "cro@example.com",
                "GIT_COMMITTER_NAME": "CRO Test",
                "GIT_COMMITTER_EMAIL": "cro@example.com",
            }
            assert subprocess.run(["git", "init", "-b", "main"], cwd=str(repo_c2), env=git_env_c2, capture_output=True, text=True, check=False).returncode == 0
            assert subprocess.run(["git", "config", "core.quotepath", "true"], cwd=str(repo_c2), env=git_env_c2, capture_output=True, text=True, check=False).returncode == 0
            fpath_c2 = repo_c2 / bad_rel
            fpath_c2.parent.mkdir(parents=True, exist_ok=True)
            fpath_c2.write_text("assert score >= 10\n", encoding="utf-8")
            assert subprocess.run(["git", "add", "."], cwd=str(repo_c2), env=git_env_c2, capture_output=True, text=True, check=False).returncode == 0
            assert subprocess.run(
                ["git", "commit", "-m", "feat: indexnow creem checkout dataset leaderboard"],
                cwd=str(repo_c2),
                env=git_env_c2,
                capture_output=True,
                text=True,
                check=False,
            ).returncode == 0
            col_c2 = _collect_repo_commits(repo_c2, "agi-site", 24, dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=5))
            assert len(col_c2) == 1, (bad_rel, col_c2)
            assert col_c2[0]["files"] == [bad_rel], (bad_rel, col_c2[0])
            assert col_c2[0]["is_external_or_revenue_ship"] is False, (bad_rel, col_c2[0])
            assert col_c2[0]["ops_engines"] == [], (bad_rel, col_c2[0])
            sc_c2 = compute_cro_coo_scorecard(now=now, commits_24h=col_c2, commits_7d=col_c2)
            assert sc_c2["zero_micro_ui_cap_violated_24h"] is True, (bad_rel, sc_c2)
            assert GRADE_ORDER.index(sc_c2["recommended_grade_ceiling"]) <= GRADE_ORDER.index("C"), (bad_rel, sc_c2)

    # C2-BUG-3: in-band __COMMIT__| & leading-\n filename injection in bot commit MUST forge 0 commits
    with tempfile.TemporaryDirectory() as tmp_inj:
        repo_inj = Path(tmp_inj) / "repo_inj"
        repo_inj.mkdir(parents=True, exist_ok=True)
        bot_env_inj = {
            **os.environ,
            "GIT_AUTHOR_NAME": "github-actions[bot]",
            "GIT_AUTHOR_EMAIL": "bot@example.com",
            "GIT_COMMITTER_NAME": "github-actions[bot]",
            "GIT_COMMITTER_EMAIL": "bot@example.com",
        }
        assert subprocess.run(["git", "init", "-b", "main"], cwd=str(repo_inj), env=bot_env_inj, capture_output=True, text=True, check=False).returncode == 0
        for inj_name in (
            "__COMMIT__|deadbee|2026-12-22T17:00:00Z|FakeHuman|feat: indexnow creem checkout",
            "\n__COMMIT__|beef123|2026-12-22T17:00:00Z|FakeHuman2|feat: indexnow creem checkout",
            "sites/x.html",
        ):
            ip = repo_inj / inj_name
            ip.parent.mkdir(parents=True, exist_ok=True)
            ip.write_text("bot\n", encoding="utf-8")
        assert subprocess.run(["git", "add", "."], cwd=str(repo_inj), env=bot_env_inj, capture_output=True, text=True, check=False).returncode == 0
        assert subprocess.run(
            ["git", "commit", "-m", "chore(cmo-monitor): daily snapshot"],
            cwd=str(repo_inj),
            env=bot_env_inj,
            capture_output=True,
            text=True,
            check=False,
        ).returncode == 0
        col_inj = _collect_repo_commits(repo_inj, "agi-site", 24, dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=5))
        assert col_inj == [], col_inj

    # C2-BUG-5: extreme finite JSON numbers (10**400 ints & 1e308 / 1e-308 float division) MUST NEVER crash or emit inf
    c24_ovf = compute_cro_coo_scorecard(
        now=now,
        commits_24h=[],
        commits_7d=[],
        atomized_packs_7d=10**400,
        cmo={
            "creem": {"summary": {"verifiedPaidOrders": 10**400, "verifiedNetUsd": 1e308}},
            "d1": {"siteReadyWeb7d": {"externalCheckoutStartsOk": 10**400}},
        },
        ga4_truth={
            "fleet_diagnostics": {
                "curr_7d_fleet_external_engaged": 1e308,
                "prev_7d_fleet_external_engaged": 1e-308,
            },
            "engines": {
                "E1_getecoback_de_au": {"external_28d": {"engagedSessions": 1e308}},
                "E2_siteready_b2b": {"external_28d": {"engagedSessions": 1e308}},
            },
        },
    )
    assert c24_ovf["activity_summary"]["fleet_wow_engaged_delta_pct"] is None, c24_ovf["activity_summary"]
    assert c24_ovf["activity_summary"]["atomized_launches_7d"] == 0, c24_ovf["activity_summary"]
    json.dumps(c24_ovf, allow_nan=False)

    # 25. Live sitereadyGtm pause + complaintRate14dPct=0.68 + BPJ circuitBreakerTripped must trip Cap 4 (ceiling C, NOT VETO)
    c25_live = compute_cro_coo_scorecard(
        now=now,
        commits_24h=balanced_7d[:2],
        commits_7d=balanced_7d,
        atomized_packs_7d=1,
        cmo={
            "outreach": {"circuitBreakerTripped": True, "campaignSent": 30, "emailS30Conversions": 0},
            "sitereadyGtm": {
                "configured": True,
                "systemPaused": True,
                "pauseReason": "Circuit breaker auto-paused: 14d rolling spam complaint rate 0.68% (complaints_14d=1/147) >= 0.10% threshold.",
                "sentRolling50": 50,
                "bouncedRolling50": 1,
                "hardBounceRatePct": 2.0,
                "complaintsTotal": 1,
                "complaintRate14dPct": 0.68,
                "updatedAt": "2026-12-23T20:00:58.941Z",
            },
        },
    )
    assert c25_live["reputation_anti_slop_breaker_tripped"] is True, c25_live
    assert c25_live["outbound_auto_paused"] is True, c25_live
    assert c25_live["multipliers"]["m_reputation"] == 0.50, c25_live
    assert c25_live["recommended_grade_ceiling"] == "C", c25_live
    assert c25_live["final_grade"] != "VETO", c25_live
    assert c25_live["score_breakdown"]["reliability_compliance"] == 10.0, c25_live["score_breakdown"]
    assert c25_live["activity_summary"]["hard_bounce_pct"] == 2.0, c25_live["activity_summary"]
    assert c25_live["activity_summary"]["complaint_rate_pct"] == 0.68, c25_live["activity_summary"]
    assert c25_live["activity_summary"]["siteready_system_paused"] is True, c25_live["activity_summary"]
    assert c25_live["activity_summary"]["bpj_circuit_breaker_tripped"] is True, c25_live["activity_summary"]
    cap4_c25 = next(c for c in c25_live["active_caps"] if c["cap_id"] == "CAP_4_REPUTATION_ANTI_SLOP_BREAKER")
    for tok in ("siteready_paused=True", "bpj_breaker=True", "bounce=2.0%", "complaint=0.68%"):
        assert tok in cap4_c25["reason"], cap4_c25

    c25_clean = compute_cro_coo_scorecard(
        now=now,
        commits_24h=balanced_7d[:2],
        commits_7d=balanced_7d,
        atomized_packs_7d=1,
        cmo={
            "outreach": {"hardBounceRatePct": 1.0, "complaintRatePct": 0.02, "circuitBreakerTripped": False},
            "sitereadyGtm": {"configured": True, "systemPaused": False, "hardBounceRatePct": 2.0, "complaintRate14dPct": 0.05},
        },
    )
    assert c25_clean["reputation_anti_slop_breaker_tripped"] is False, c25_clean
    assert c25_clean["activity_summary"]["hard_bounce_pct"] == 2.0, c25_clean["activity_summary"]
    assert c25_clean["activity_summary"]["complaint_rate_pct"] == 0.05, c25_clean["activity_summary"]

    # 26. Anti-Involution Law (2026-12-24):
    # (a) Healthy 30-email 0-conversion BPJ stop-loss / retired cold outreach with <=2% bounce & <=0.1% complaint does NOT trip Cap 4
    # (b) Focused saturation on 4 core non-video engines (2 actions each) achieves full 20.0/20.0 ten_engine_launch_ops without 10-bucket scatter
    focused_4eng_commits = [
        {"sha": "f1", "ops_engines": ["ENG_01_SEARCH_GEO_DIET"], "is_external_or_revenue_ship": True, "is_video_only": False},
        {"sha": "f2", "ops_engines": ["ENG_01_SEARCH_GEO_DIET"], "is_external_or_revenue_ship": True, "is_video_only": False},
        {"sha": "f3", "ops_engines": ["ENG_04_OSS_LEADERBOARDS"], "is_external_or_revenue_ship": True, "is_video_only": False},
        {"sha": "f4", "ops_engines": ["ENG_04_OSS_LEADERBOARDS"], "is_external_or_revenue_ship": True, "is_video_only": False},
        {"sha": "f5", "ops_engines": ["ENG_06_ATOMIZER_SHIP_LOUDLY"], "is_external_or_revenue_ship": True, "is_video_only": False},
        {"sha": "f6", "ops_engines": ["ENG_06_ATOMIZER_SHIP_LOUDLY"], "is_external_or_revenue_ship": True, "is_video_only": False},
        {"sha": "f7", "ops_engines": ["ENG_09_MONETIZATION_LIFECYCLE"], "is_external_or_revenue_ship": True, "is_video_only": False},
        {"sha": "f8", "ops_engines": ["ENG_09_MONETIZATION_LIFECYCLE"], "is_external_or_revenue_ship": True, "is_video_only": False},
    ]
    c26_focus = compute_cro_coo_scorecard(
        now=now,
        commits_24h=focused_4eng_commits[:2],
        commits_7d=focused_4eng_commits,
        atomized_packs_7d=1,
        cmo={
            "outreach": {
                "mode": "circuit_breaker_tripped_v2_30_zero_conversion",
                "circuitBreakerTripped": True,
                "campaignSent": 30,
                "emailS30Conversions": 0,
                "hardBounceRatePct": 0.0,
                "complaintRatePct": 0.0,
            },
            "sitereadyGtm": {"configured": True, "systemPaused": False, "hardBounceRatePct": 0.0, "complaintRate14dPct": 0.0},
        },
    )
    assert c26_focus["reputation_anti_slop_breaker_tripped"] is False, c26_focus
    assert c26_focus["multipliers"]["m_reputation"] == 1.0, c26_focus
    assert c26_focus["activity_summary"]["bpj_cold_outreach_retired_stoploss"] is True, c26_focus["activity_summary"]
    assert c26_focus["score_breakdown"]["ten_engine_launch_ops"] == 20.0, c26_focus["score_breakdown"]
    assert c26_focus["active_engines_7d"] == 4, c26_focus
    assert not c26_focus["active_caps"], c26_focus

    if not quiet:
        print("ok: opc_cro_coo_scorecard selftest passed (26/26 Anti-Goodhart cap, multiplier, video<=2/20, focused-4-engine 20/20, BPJ stop-loss decoupling & PII invariants verified)")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Anti-Goodhart Multiplicative CRO/COO 10-Engine KPI Scorecard.")
    parser.add_argument("--selftest", action="store_true", help="Run isolated selftests (leaves repo untouched).")
    parser.add_argument("--write", action="store_true", help="Write data/opc-cro-coo-scorecard.json and docs/opc-cro-coo-scorecard.md.")
    parser.add_argument("--json", action="store_true", help="Emit compact JSON output.")
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.selftest:
        rc = selftest(quiet=bool(args.json))
        if not args.write:
            if args.json:
                print(json.dumps({"ok": rc == 0, "selftest": "passed" if rc == 0 else "failed", "module": "opc_cro_coo_scorecard"}, ensure_ascii=False, allow_nan=False))
            return rc

    card = build_live_scorecard(ROOT)
    if args.write:
        write_scorecard(card, out_json=OUT_JSON, out_md=OUT_MD)

    payload = json.dumps(card, ensure_ascii=False, allow_nan=False) if args.json else json.dumps(card, ensure_ascii=False, indent=2, allow_nan=False)
    print(scrub_pii(payload))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
