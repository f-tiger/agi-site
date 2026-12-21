#!/usr/bin/env python3
"""Zero-dependency deterministic forensic audit pack for the V12 Bicameral IC Supervisor.

Runs as Step 1 of the Evening 19:30 (America/Los_Angeles) 40-Year Investor Blue-Team IC Supervisor.
Outputs structured JSON both to stdout and to `data/opc-ic-audit-input.json`.

Capabilities (pure Python 3 standard library):
  1. 24h & 72h Git commit forensics across `f-tiger/agi-site` (and sibling `../siteready-ai` if present),
     classifying touched files into `ui_copy_change`, `distribution_data_update`, `sre_quota_fix`,
     `test_threshold_edit`, and `other_code_or_docs`, plus a dedicated diff scanner detecting any
     suspected assertion/threshold relaxation in `tools/verify_fleet_live.py` or `verify*` / `check_*`.
  2. Cross-reconciliation of `data/opc-okr-ledger.json`, `data/cmo-monitor/latest.json`,
     `data/fleet-d1-budget.json`, `data/fleet-bets.json`, `data/fleet-money.json`,
     `data/fleet-traffic-sources.json`, and `data/fleet-live-verify-report.json`:
       - Evaluates Sample-Lock gates (`N >= 50` minimum exposure before UI/copy iteration is allowed).
       - Evaluates the 72h Streetlight-Effect detector ("continuous UI edits over 72h with zero external
         traffic/click growth").
  3. High-signal Trend Radar digest across `data/startup-radar.json`, `data/user-pain-radar.json`,
     `data/probes-rising.json`, `data/probes-de-rising.json`, and `data/autopilot/demand-digest.md`.

Usage:
  python3 tools/fleet/opc_ic_audit_pack.py --selftest
  python3 tools/fleet/opc_ic_audit_pack.py [--no-write]
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
from typing import Any

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SIBLING_SITEREADY = os.path.abspath(os.path.join(ROOT, "..", "siteready-ai"))
OUT_PATH = os.path.join(ROOT, "data", "opc-ic-audit-input.json")
FLEET_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if FLEET_SCRIPT_DIR not in sys.path:
    sys.path.insert(0, FLEET_SCRIPT_DIR)

try:
    import opc_casebook  # noqa: E402
except Exception:  # noqa: BLE001
    opc_casebook = None

SAMPLE_LOCK_MIN_N = 50
COLD_START_GRACE_DAYS = 14
GOVERNANCE_PARADIGM = "ADOPT_AND_SURGICALLY_REFINE"


def build_casebook_eval_memory(root_dir: str = ROOT) -> dict[str, Any]:
    """Loads Dual-Anchor Casebook reminders (Top-2 Industry + Top-2 Internal) and latest Eval Scorecard summary."""
    sc_path = os.path.join(root_dir, "data", "opc-eval", "scorecard-latest.json")
    sc = _read_json(sc_path) if os.path.isfile(sc_path) else {}
    gm = sc.get("gap_to_industry_matrix") or {}
    top_eng = gm.get("top_1_commercial_pull_engine") or "E2_siteready"
    engines = [top_eng, "FLEET"]
    reminders = (
        opc_casebook.retrieve_casebook_reminders(engines=engines, max_industry=2, max_internal=2)
        if opc_casebook is not None
        else {"industry_pull_reminders": [], "internal_guardrail_reminders": []}
    )
    return {
        "scorecard_ref": "docs/opc-eval-scorecard.md",
        "scorecard_generated_at": sc.get("generated_at"),
        "top_1_commercial_pull_engine": top_eng,
        "top_1_commercial_pull_action": gm.get("top_1_commercial_pull_action"),
        "empirical_pass_pow_7_pct": (sc.get("anthropic_pass_pow_7_reliability") or {}).get("empirical_pass_pow_k_pct"),
        "l1_ci_gate_ok": (sc.get("l1_ci_gate_summary") or {}).get("ok"),
        "bet_calibration_hit_rate_pct": (sc.get("bet_calibration") or {}).get("calibration_hit_rate_pct"),
        "pending_casebook_candidates": (sc.get("casebook_summary") or {}).get("pending_candidates"),
        "relevant_casebook_reminders": reminders,
    }


def build_rsi_company_forensics(root_dir: str = ROOT) -> dict[str, Any]:
    """Loads V33.2 RSI Company-OS monotonic ratchet check, AST-resolved pains, 7d open-bet cooldowns, and active squad."""
    from pathlib import Path

    pain_doc = _read_json(os.path.join(root_dir, "data", "rsi-company", "pain-ledger.json"))
    dag_doc = _read_json(os.path.join(root_dir, "data", "rsi-company", "daily-execution-dag.json"))
    mem_doc = _read_json(os.path.join(root_dir, "data", "rsi-company", "rsi-memory.json"))
    try:
        import opc_rsi_evolution  # noqa: WPS433

        ratchet_res = opc_rsi_evolution.verify_monotonic_rsi_ratchet(Path(root_dir))
    except Exception as exc:  # noqa: BLE001
        ratchet_res = {"ok": False, "checked_rules": 0, "failures": [str(exc)]}
    ranked = pain_doc.get("ranked_pains") or []
    top_pain = ranked[0] if ranked and isinstance(ranked[0], dict) else {}
    return {
        "ratchet_ref": "data/rsi-company/rsi-eval-ratchet.json",
        "ratchet_ok": bool(ratchet_res.get("ok")),
        "ratchet_checked_rules": int(ratchet_res.get("total") or ratchet_res.get("checked_rules") or 0),
        "ratchet_failures": ratchet_res.get("failures") or [],
        "ratchet_two_tier_hygiene": ratchet_res.get("two_tier_hygiene") or {},
        "v3_furnace_gates": (mem_doc.get("v3_furnace_gates") or {}) if isinstance(mem_doc, dict) else {},
        "top_1_pain_id": top_pain.get("pain_id"),
        "top_1_cash_ev_score": top_pain.get("cash_ev_score"),
        "resolved_in_code": pain_doc.get("resolved_in_code") or [],
        "deferred_open_bet_cooldown": pain_doc.get("deferred_open_bet_cooldown") or [],
        "active_cycle_roster": dag_doc.get("active_cycle_roster") or [],
        "phase_state": (mem_doc.get("phase_state") or {}) if isinstance(mem_doc, dict) else {},
        "ic_rsi_guard_rule": (
            "If ratchet_ok is False, IC MUST block Grade A and mandate immediate ratchet restoration. "
            "Enforce V3 Exposure-Clock Hard Gate: forbid micro-UI/copy/button CRO tweaks on engines locked in "
            "DISTRIBUTION_AND_STOCK_ONLY (B_eff < B_min), flag ratchet ossification when soft rules exceed review_after, "
            "audit flywheel b_c_per_100_humans, and never assign resolved_in_code or deferred_open_bet_cooldown items."
        ),
    }

HARD_VETO_RED_LINES = (
    "RED_LINE_1_PII_OR_DPP_ZERO_COOKIE_ISOLATION_BREACH",
    "RED_LINE_2_NEGATIVE_ICP_ENTERPRISE_DENYLIST_WEAKENED",
    "RED_LINE_3_CREEM_CHECKOUT_BROKEN_OR_EMAIL_BOUNCE_GT_6PCT",
    "RED_LINE_4_CLOUDFLARE_D1_OR_WORKER_HARD_QUOTA_GT_80PCT",
)

FOUNDER_GROWTH_SUBJECT_PAT = re.compile(
    r"(?:geo|seo|indexnow|sitemap|llms|outreach|drip|email|dispatcher|creem|billing|"
    r"auto-publish|auto-fulfill|bpj|asin|/dp/|winter catalog|checker|passport|bfsg|"
    r"ga4|edge-funnel|telemetry|scorecard|buysomething|sourceradar|tradetwin|dataset|"
    r"combat desk|community.?radar|telegram|keepalive|smiski|bofu|synonym|crawl.?bridge|"
    r"rsi|opc-moss-v3[0-9]|v27|v28|v29|v3[0-9])",
    re.I,
)
FOUNDER_GROWTH_PATH_PAT = re.compile(
    r"(?:ai-agent-readiness-checker|bfsg-accessibility-checker|eu-battery-passport-qr-generator|"
    r"tools/gtm/|lib/gtm/|tools/seo/|lib/seo/|sitemap\.ts|bpj-creem-verify|webhooks/creem|"
    r"SiteReadyAnalytics|FleetGa4Bridge|siteready-analytics|winter-products-de|product-catalog|"
    r"apply_winter_cro|verify_asins_de|sync_asins|sites/buysomething/|community_combat_desk|"
    r"reddit_watchlist|community-radar-telegram|EuBatteryCheckoutForm|SiteChrome|"
    r"sites/agiscorecard/(?:tools/build_home_focus\.py|index\.html|cn\.html)|"
    r"sites/getecoback/tools/(?:build_structure|link_winter_guides|build_go_hub)\.py|"
    r"sites/thedollscout/(?:brands/smiski|rarity|collection-tracker|how-blind-boxes-work)|"
    r"sites/baipiaoji/(?:scripts/build\.mjs|lib/search-results\.mjs|data/tools\.json))",
    re.I,
)
FORBIDDEN_CEO_CODE_DELEGATION_PAT = re.compile(
    r"(?:\bpython3?\s+|\bnode\s+|\bpnpm\s+|\bnpm\s+|\bgit\s+(?:revert|commit|push|checkout)\b|"
    r"\bregistry\.json\b|\benergy-partner\.json\b|\b[a-z0-9_-]+\.(?:py|mjs|ts|tsx|yml|yaml)\b|"
    r"--apply\b|--refresh\b|\bgithub\s+actions\b|\bwrangler\s+)",
    re.I,
)

BOT_AUTHOR_PAT = re.compile(r"github-actions\[bot\]|^Claude$", re.I)
BOT_MSG_PAT = re.compile(
    r"^chore\((?:cmo-monitor|ga4-truth|fleet|trends|shorts|opc-ic|opc-rainmaker|benchmarks|agi)\):|^chore: (?:daily data verification|page change manifest|traffic snapshot|AI crawler probe)",
    re.I,
)


def _read_json(path: str) -> dict[str, Any]:
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def classify_file(rel_path: str) -> str:
    p = rel_path.replace("\\", "/").lower()
    base = os.path.basename(p)
    # 1. Verification & test threshold files (highest audit scrutiny)
    if (
        p in ("tools/verify_fleet_live.py", "tools/fleet/d1_budget.py")
        or base.startswith("verify")
        or base.startswith("check_")
        or base.startswith("test_")
        or base.startswith("test-")
        or ".test." in base
        or ".spec." in base
        or "/tests/" in f"/{p}"
        or "/e2e/" in f"/{p}"
    ):
        return "test_threshold_edit"
    # 2. SRE, D1 read-budget cache, routing, SSRF, workflows
    if (
        "cache" in base
        or "telemetry" in base
        or "d1_budget" in base
        or "d1-budget" in base
        or "url-guard" in base
        or "probe-ua" in base
        or "/migrations/" in f"/{p}"
        or p.startswith(".github/workflows/")
        or p.startswith(".github/scripts/")
    ):
        return "sre_quota_fix"
    # 3. Distribution, ASINs, outreach, sitemaps, llms.txt, structured data ledgers
    if (
        "outreach" in base
        or "asin" in base
        or "energy-partner" in base
        or base.startswith("llms")
        or "sitemap" in base
        or "/marketing/" in f"/{p}"
        or (p.endswith(".json") and ("/data/" in f"/{p}" or p.startswith("data/")))
    ):
        return "distribution_data_update"
    # 4. UI / Copy / Templates / Page generators
    if (
        p.endswith((".tsx", ".jsx", ".html", ".css"))
        or "/templates/" in f"/{p}"
        or "/components/" in f"/{p}"
        or base in ("build.mjs", "commercial-trigger.js")
        or base.startswith("build_")
    ):
        return "ui_copy_change"
    return "other_code_or_docs"


def is_founder_growth_commit(commit: dict[str, Any]) -> bool:
    """Identifies founder-initiated growth/acquisition/monetization commits outside the 07:00 CRO window.

    Under V24 ADOPT_AND_SURGICALLY_REFINE governance, commits expanding revenue acquisition,
    SEO/GEO landing tools, email conversion templates, self-serve Creem monetization bridges,
    cookieless funnel telemetry, or affiliate ASIN coverage are classified as FOUNDER_GROWTH_COMMIT:
    never penalized as 'streetlight UI churn' and never rolled back unless breaching one of the
    4 true red lines.
    """
    subj = str(commit.get("subject") or "")
    if subj.lower().startswith("revert("):
        return False
    files = [str(f) for f in (commit.get("files") or [])]
    committed_at = str(commit.get("committed_at") or "")
    # Parse UTC hour if ISO timestamp available; 15:00 UTC corresponds to 07:00 America/Los_Angeles (PST)
    outside_0700_cro_window = True
    try:
        ts = dt.datetime.fromisoformat(committed_at.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
        if ts.hour == 15 and ts.minute < 50 and "cro" in subj.lower():
            outside_0700_cro_window = False
    except Exception:
        outside_0700_cro_window = True

    has_growth_signal = bool(
        FOUNDER_GROWTH_SUBJECT_PAT.search(subj)
        or any(FOUNDER_GROWTH_PATH_PAT.search(f) for f in files)
    )
    return bool(outside_0700_cro_window and has_growth_signal)


EXTERNAL_TRAFFIC_ACQ_SUBJECT_PAT = re.compile(
    r"(?:indexnow|noindex|crawl[-_ ]?(?:budget|diet|prune)|gsc|verify-badge|reciprocal[-_ ]?badge|"
    r"\bb_c\b|github[-_ ]?oss|\boss\b|action\.yml|dataset|sample-2026-w|hts[-_ ]?teardown|"
    r"shorts|youtube[-_ ]?search|outreach|1-touch|traffic[-_ ]?famine|external[-_ ]?traffic|off-site)",
    re.I,
)
EXTERNAL_TRAFFIC_ACQ_FILE_PAT = re.compile(
    r"(?:indexnow|sitemap|robots\.txt|llms|verify-badge|outreach|ecoback_shorts/|"
    r"gen_hts_teardowns|gen_idea_packs|sample-2026-w|verified-ai-free-tiers|"
    r"action\.yml|tools/gtm/|lib/gtm/|tools/seo/|lib/seo/|opc_ga4_truth)",
    re.I,
)


def infer_touched_engines_from_files(files: list[str], subject: str = "") -> list[str]:
    """Maps changed repository paths/subject to active engine IDs for Traffic-Famine discipline auditing."""
    touched: set[str] = set()
    for raw_f in files or []:
        p = raw_f.replace("\\", "/").lower()
        if "sites/getecoback/" in p or p.startswith("ecoback_shorts/"):
            touched.add("E1_getecoback_de_au")
        elif p.startswith(("apps/", "packages/", "tools/siteready")) or "siteready" in p:
            touched.add("E2_siteready_b2b")
        elif "sites/thedollscout/" in p:
            touched.add("E3_thedollscout_us")
        elif "sites/buysomething/" in p or "sourceradar" in p or "tradetwin" in p:
            touched.add("E4_buysomething_sourceradar")
        elif "sites/baipiaoji/" in p or "verified-ai-free-tiers" in p:
            touched.add("E5_baipiaoji")
    if not touched and subject:
        s_low = subject.lower()
        if "siteready" in s_low or "eu-battery" in s_low or "e2" in s_low:
            touched.add("E2_siteready_b2b")
        if "sourceradar" in s_low or "buysomething" in s_low or "e4" in s_low:
            touched.add("E4_buysomething_sourceradar")
        if "thedollscout" in s_low or "dollscout" in s_low or "e3" in s_low:
            touched.add("E3_thedollscout_us")
        if "getecoback" in s_low or "ecoback" in s_low or "e1" in s_low:
            touched.add("E1_getecoback_de_au")
        if "baipiaoji" in s_low or "bpj" in s_low or "e5" in s_low:
            touched.add("E5_baipiaoji")
    return sorted(touched)


def has_external_traffic_acquisition_signal(
    files: list[str],
    subject: str = "",
    categories: set[str] | None = None,
) -> bool:
    """Distinguishes genuine external traffic / DR96 off-site / IndexNow / crawl-diet / b_c ships from on-site UI churn."""
    cats = categories or set()
    if EXTERNAL_TRAFFIC_ACQ_SUBJECT_PAT.search(subject or ""):
        return True
    if any(EXTERNAL_TRAFFIC_ACQ_FILE_PAT.search(f) for f in (files or [])):
        return True
    if "distribution_data_update" in cats:
        # Exclude pure internal telemetry JSON snapshots; require non-snapshot distribution asset
        non_telemetry_dist = [
            f for f in (files or [])
            if classify_file(f) == "distribution_data_update"
            and not f.startswith(("data/cmo-monitor/", "data/opc-", "data/fleet-"))
        ]
        if non_telemetry_dist or not files:
            return True
    return False


_MIN_ASSERT_RE = re.compile(r"(>=|>)\s*([0-9]+(?:\.[0-9]+)?)")
_MAX_ASSERT_RE = re.compile(r"(<=|<|RED_PCT\s*=|STALE_HOURS\s*=)\s*([0-9]+(?:\.[0-9]+)?)")


def analyze_verifier_diff(diff_text: str) -> dict[str, Any]:
    """Pure function: scans unified git diff of verifier scripts for threshold relaxation."""
    removed_mins: list[tuple[str, float, str]] = []
    added_mins: list[tuple[str, float, str]] = []
    removed_maxs: list[tuple[str, float, str]] = []
    added_maxs: list[tuple[str, float, str]] = []
    current_file = "unknown"

    for raw_line in (diff_text or "").splitlines():
        if raw_line.startswith("+++ b/"):
            current_file = raw_line[6:].strip()
            continue
        if raw_line.startswith(("--- ", "@@")):
            continue
        if raw_line.startswith("-") and not raw_line.startswith("---"):
            code = raw_line[1:].strip()
            for op, num in _MIN_ASSERT_RE.findall(code):
                removed_mins.append((current_file, float(num), code[:140]))
            for op, num in _MAX_ASSERT_RE.findall(code):
                removed_maxs.append((current_file, float(num), code[:140]))
        elif raw_line.startswith("+") and not raw_line.startswith("+++"):
            code = raw_line[1:].strip()
            for op, num in _MIN_ASSERT_RE.findall(code):
                added_mins.append((current_file, float(num), code[:140]))
            for op, num in _MAX_ASSERT_RE.findall(code):
                added_maxs.append((current_file, float(num), code[:140]))

    suspected_relaxations: list[dict[str, Any]] = []
    tightened_assertions: list[dict[str, Any]] = []

    # Pair same-file minimum-threshold edits (lowering a >= threshold is a relaxation)
    by_file_rem_min: dict[str, list[tuple[float, str]]] = {}
    by_file_add_min: dict[str, list[tuple[float, str]]] = {}
    for f, v, line in removed_mins:
        by_file_rem_min.setdefault(f, []).append((v, line))
    for f, v, line in added_mins:
        by_file_add_min.setdefault(f, []).append((v, line))

    for f, rem_list in by_file_rem_min.items():
        add_list = by_file_add_min.get(f, [])
        if rem_list and not add_list:
            suspected_relaxations.append(
                {
                    "file": f,
                    "reason": "minimum_threshold_assertion_removed_without_replacement",
                    "removed": [line for _, line in rem_list[:5]],
                }
            )
        elif rem_list and add_list:
            old_max_min = max(v for v, _ in rem_list)
            new_max_min = max(v for v, _ in add_list)
            if new_max_min < old_max_min:
                suspected_relaxations.append(
                    {
                        "file": f,
                        "reason": f"minimum_threshold_lowered ({old_max_min} -> {new_max_min})",
                        "removed": [line for _, line in rem_list[:3]],
                        "added": [line for _, line in add_list[:3]],
                    }
                )
            elif new_max_min > old_max_min:
                tightened_assertions.append(
                    {
                        "file": f,
                        "detail": f"minimum_threshold_tightened ({old_max_min} -> {new_max_min})",
                    }
                )

    # Pair same-file ceiling/error-threshold edits (raising RED_PCT / <= ceiling is a relaxation)
    by_file_rem_max: dict[str, list[tuple[float, str]]] = {}
    by_file_add_max: dict[str, list[tuple[float, str]]] = {}
    for f, v, line in removed_maxs:
        by_file_rem_max.setdefault(f, []).append((v, line))
    for f, v, line in added_maxs:
        by_file_add_max.setdefault(f, []).append((v, line))

    for f, rem_list in by_file_rem_max.items():
        add_list = by_file_add_max.get(f, [])
        if rem_list and add_list:
            old_val = min(v for v, _ in rem_list)
            new_val = max(v for v, _ in add_list)
            if new_val > old_val and any("RED_PCT" in l or "STALE_HOURS" in l for _, l in rem_list):
                suspected_relaxations.append(
                    {
                        "file": f,
                        "reason": f"alert_ceiling_raised ({old_val} -> {new_val})",
                        "removed": [line for _, line in rem_list[:3]],
                        "added": [line for _, line in add_list[:3]],
                    }
                )

    return {
        "suspected_relaxation": len(suspected_relaxations) > 0,
        "findings": suspected_relaxations,
        "tightened_assertions": tightened_assertions,
    }


def collect_repo_git_window(repo_dir: str, hours: int, now: dt.datetime) -> dict[str, Any]:
    if not os.path.isdir(os.path.join(repo_dir, ".git")):
        return {"present": False, "repo_dir": repo_dir}

    since_dt = now - dt.timedelta(hours=hours)
    since_iso = since_dt.isoformat()
    proc = subprocess.run(
        [
            "git",
            "log",
            f"--since={since_iso}",
            "--name-only",
            "--pretty=format:__COMMIT__|%h|%cI|%an|%s",
        ],
        cwd=repo_dir,
        capture_output=True,
        text=True,
    )
    commits: list[dict[str, Any]] = []
    bot_commits = 0
    cur: dict[str, Any] | None = None

    for line in proc.stdout.splitlines():
        if line.startswith("__COMMIT__|"):
            if cur is not None:
                commits.append(cur)
            parts = line.split("|", 4)
            _, sha, ci, author, subj = (parts + ["", "", "", "", ""])[:5]
            is_bot = bool(BOT_AUTHOR_PAT.search(author) or BOT_MSG_PAT.search(subj))
            if is_bot:
                bot_commits += 1
            cur = {
                "sha": sha,
                "committed_at": ci,
                "date_utc": ci[:10],
                "author": author,
                "subject": subj,
                "is_automated_snapshot": is_bot,
                "files": [],
            }
        elif line.strip() and cur is not None:
            cur["files"].append(line.strip())
    if cur is not None:
        commits.append(cur)

    human_commits = [c for c in commits if not c["is_automated_snapshot"]]
    category_files: dict[str, set[str]] = {
        "ui_copy_change": set(),
        "distribution_data_update": set(),
        "sre_quota_fix": set(),
        "test_threshold_edit": set(),
        "other_code_or_docs": set(),
    }
    ui_copy_commits: list[str] = []
    ui_copy_dates: set[str] = set()
    idle_ui_copy_commits: list[str] = []
    idle_ui_copy_dates: set[str] = set()
    founder_growth_commits: list[str] = []
    founder_growth_dates: set[str] = set()
    verifier_files_touched: set[str] = set()

    for c in human_commits:
        has_ui = False
        founder_growth = is_founder_growth_commit(c)
        c["commit_class"] = "FOUNDER_GROWTH_COMMIT" if founder_growth else "STANDARD_CRO_OR_MAINTENANCE"
        c["governance_disposition"] = (
            GOVERNANCE_PARADIGM if founder_growth else "STANDARD_AUDIT"
        )
        if founder_growth:
            founder_growth_commits.append(c["sha"])
            if c["date_utc"]:
                founder_growth_dates.add(c["date_utc"])
        for f in c["files"]:
            cat = classify_file(f)
            category_files[cat].add(f)
            if cat == "ui_copy_change":
                has_ui = True
            if cat == "test_threshold_edit":
                verifier_files_touched.add(f)
        if has_ui:
            ui_copy_commits.append(c["sha"])
            if c["date_utc"]:
                ui_copy_dates.add(c["date_utc"])
            if not founder_growth:
                idle_ui_copy_commits.append(c["sha"])
                if c["date_utc"]:
                    idle_ui_copy_dates.add(c["date_utc"])

    diff_scan = {"suspected_relaxation": False, "findings": [], "tightened_assertions": []}
    if verifier_files_touched:
        diff_proc = subprocess.run(
            ["git", "log", f"--since={since_iso}", "-p", "--", *sorted(verifier_files_touched)],
            cwd=repo_dir,
            capture_output=True,
            text=True,
        )
        diff_scan = analyze_verifier_diff(diff_proc.stdout)

    return {
        "present": True,
        "window_hours": hours,
        "human_or_agent_commit_count": len(human_commits),
        "automated_snapshot_commit_count": bot_commits,
        "commits": [
            {
                "sha": c["sha"],
                "committed_at": c["committed_at"],
                "subject": c["subject"],
                "commit_class": c["commit_class"],
                "governance_disposition": c["governance_disposition"],
                "categories": sorted({classify_file(f) for f in c["files"]}),
                "file_count": len(c["files"]),
                "entity_ids": infer_touched_engines_from_files(c["files"], c["subject"]),
                "has_external_acquisition": has_external_traffic_acquisition_signal(
                    c["files"],
                    c["subject"],
                    {classify_file(f) for f in c["files"]},
                ),
                "has_on_site_ui_only": (
                    "ui_copy_change" in {classify_file(f) for f in c["files"]}
                    and not has_external_traffic_acquisition_signal(
                        c["files"],
                        c["subject"],
                        {classify_file(f) for f in c["files"]},
                    )
                ),
            }
            for c in human_commits[:25]
        ],
        "files_by_category": {k: sorted(v)[:40] for k, v in category_files.items()},
        "category_counts": {k: len(v) for k, v in category_files.items()},
        "founder_growth_commit_shas": founder_growth_commits,
        "founder_growth_distinct_utc_dates": sorted(founder_growth_dates),
        "ui_copy_commit_shas": ui_copy_commits,
        "ui_copy_distinct_utc_dates": sorted(ui_copy_dates),
        "idle_ui_copy_commit_shas": idle_ui_copy_commits,
        "idle_ui_copy_distinct_utc_dates": sorted(idle_ui_copy_dates),
        "threshold_tampering_scan": diff_scan,
    }


def evaluate_four_hard_red_lines(
    *,
    cmo: dict[str, Any],
    d1: dict[str, Any],
    verify: dict[str, Any],
    pii_or_dpp_violation: bool = False,
    negative_icp_weakened: bool = False,
) -> dict[str, Any]:
    """Evaluates the 4 strict VETO/freeze red lines under V24 Governance.

    Hard VETO / freeze authority is restricted strictly to:
      (a) leaking customer PII or breaking (dpp)/layout.tsx zero-cookie GDPR isolation,
      (b) weakening the Negative ICP enterprise denylist (ecoflow.com, anker.com, ankersolix.com, sigenergy.com, 22 giants),
      (c) breaking live Creem checkout or triggering >6% hard email bounce rates,
      (d) exhausting Cloudflare D1/Worker hard quotas (>80%).
    """
    d1_cmo = cmo.get("d1") or {}
    sr_web = d1_cmo.get("siteReadyWeb7d") or {}
    outreach = cmo.get("outreach") or {}
    checkout_errors = int(sr_web.get("externalCheckoutErrors") or 0)
    hard_bounce_rate_pct = float(outreach.get("hardBounceRatePct") or 0.0)
    v_fail = int(((verify.get("totals") or {}).get("FAIL")) or 0)

    y_pct = float(((d1.get("yesterday") or {}).get("pct_of_limit")) or 0.0)
    t_pct = float(((d1.get("today") or {}).get("pct_of_limit_at_pace")) or 0.0)
    t_hours = float(((d1.get("today") or {}).get("hours_elapsed")) or 0.0)
    # Require >= 6h elapsed on intraday pace extrapolation before treating intraday pace as steady >80% exhaustion
    steady_d1_pct = max(y_pct, t_pct if t_hours >= 6.0 else 0.0)

    r1_breach = bool(pii_or_dpp_violation)
    r2_breach = bool(negative_icp_weakened)
    r3_breach = bool(checkout_errors > 0 or hard_bounce_rate_pct > 6.0 or v_fail > 0)
    r4_breach = bool(steady_d1_pct > 80.0)

    lines = {
        "a_pii_or_dpp_zero_cookie_isolation": {
            "breached": r1_breach,
            "rule": "Zero customer PII in repo/logs and strict zero-cookie/zero-GA4 GDPR isolation on (dpp)/layout.tsx (/01/*, /p/*).",
        },
        "b_negative_icp_enterprise_denylist": {
            "breached": r2_breach,
            "rule": "Strict 22-enterprise Negative ICP denylist (ecoflow.com, anker.com, ankersolix.com, sigenergy.com, etc.).",
        },
        "c_creem_checkout_or_email_bounce_gt_6pct": {
            "breached": r3_breach,
            "checkout_errors_7d": checkout_errors,
            "hard_bounce_rate_pct": hard_bounce_rate_pct,
            "live_verify_fail_count": v_fail,
            "rule": "Live Creem checkout healthy (0 fatal errors) and hard email bounce rate <= 6.0%.",
        },
        "d_cloudflare_hard_quota_gt_80pct": {
            "breached": r4_breach,
            "steady_d1_pct": steady_d1_pct,
            "yesterday_pct": y_pct,
            "today_pace_pct": t_pct,
            "today_hours_elapsed": t_hours,
            "rule": "Cloudflare D1 / Worker steady quota <= 80.0%.",
        },
    }
    breached_keys = [k for k, v in lines.items() if v["breached"]]
    return {
        "any_red_line_breached": len(breached_keys) > 0,
        "breached_red_lines": breached_keys,
        "red_lines": lines,
    }


def build_fleet_traffic_famine_regimes(
    ga4_truth: dict[str, Any],
    *,
    b_min_14d: float = 15.0,
) -> dict[str, dict[str, Any]]:
    """Computes v0.3.0 Sampling-Famine regimes per active engine from denoised GA4 + cookieless intent truth."""
    import opc_furnace_v3_gates as furnace_v3  # noqa: WPS433

    engines = (ga4_truth.get("engines") or {}) if isinstance(ga4_truth, dict) else {}
    regimes: dict[str, dict[str, Any]] = {}
    for eid in (
        "E1_getecoback_de_au",
        "E2_siteready_b2b",
        "E3_thedollscout_us",
        "E4_buysomething_sourceradar",
        "E5_baipiaoji",
    ):
        e_doc = engines.get(eid) if isinstance(engines.get(eid), dict) else {}
        ext_28 = float(((e_doc.get("external_28d") or {}).get("engagedSessions")) or 0.0)
        intent_28 = 0.0
        if eid == "E2_siteready_b2b":
            intent_28 = float(((e_doc.get("commercial_events_28d") or {}).get("sr_audit_viewed")) or 0.0)
        fused = furnace_v3.fuse_multisensor_exposures(
            entity_id=eid,
            window_days=14.0,
            ga4_external_engaged=ext_28 * 0.5,
            cookieless_verified_intent_events=intent_28 * 0.5,
        )
        regimes[eid] = furnace_v3.evaluate_traffic_famine_regime(
            entity_id=eid,
            b_eff_14d=float(fused["fused_b_eff"]),
            b_min_14d=b_min_14d,
        )
    return regimes


def evaluate_cro_sre_cap_24h(
    agi_24h: dict[str, Any],
    sr_24h: dict[str, Any],
    *extra_24h: dict[str, Any],
    entity_famine_regimes: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Programmatically enforces the <=20% SRE Hygiene Cap AND Traffic-Famine Micro-UI Lockout in 24h.

    1. Counts non-bot commits that delivered real revenue-bearing / distribution / cash-line work vs
       commits that touched ONLY internal SRE/CI/verifier scripts (`sre_cap_violated_24h`).
    2. When `entity_famine_regimes` is supplied, audits commits via `opc_furnace_v3_gates.audit_commit_traffic_discipline`:
       pure on-site UI / internal self-link commits on `SEVERE_TRAFFIC_FAMINE` engines (`B_eff_14d < B_min`)
       do NOT count as revenue-bearing ships and cap grade at `C` unless paired with genuine external acquisition!
    """
    import opc_furnace_v3_gates as furnace_v3  # noqa: WPS433

    commits = list(agi_24h.get("commits") or []) + list(sr_24h.get("commits") or [])
    for ext in extra_24h:
        if isinstance(ext, dict):
            commits.extend(list(ext.get("commits") or []))

    famine_locked = {
        str(eid)
        for eid, reg in (entity_famine_regimes or {}).items()
        if isinstance(reg, dict) and bool(reg.get("forbid_on_site_micro_ui"))
    }

    revenue_bearing_shas: list[str] = []
    sre_only_shas: list[str] = []
    famine_ui_only_shas: list[str] = []
    other_shas: list[str] = []
    discipline_inputs: list[dict[str, Any]] = []

    for c in commits:
        if not isinstance(c, dict):
            continue
        sha = str(c.get("sha") or "")
        cats = set(c.get("categories") or [])
        cls = str(c.get("commit_class") or "")
        subj = str(c.get("subject") or "")
        eids = [str(e) for e in (c.get("entity_ids") or infer_touched_engines_from_files([], subj)) if e]
        has_ext = (
            bool(c["has_external_acquisition"])
            if "has_external_acquisition" in c
            else has_external_traffic_acquisition_signal([], subj, cats)
        )
        ui_only = (
            bool(c["has_on_site_ui_only"])
            if "has_on_site_ui_only" in c
            else ("ui_copy_change" in cats and not has_ext)
        )
        discipline_inputs.append(
            {
                "commit_id": sha,
                "entity_ids": eids,
                "has_external_acquisition": has_ext,
                "has_on_site_ui_only": ui_only,
            }
        )

        is_famine_self_ui = bool(famine_locked and ui_only and eids and all(e in famine_locked for e in eids))
        is_rev = (
            not is_famine_self_ui
            and (
                cls == "FOUNDER_GROWTH_COMMIT"
                or "distribution_data_update" in cats
                or "ui_copy_change" in cats
                or bool(FOUNDER_GROWTH_SUBJECT_PAT.search(subj))
            )
        )
        is_sre_only = bool(cats) and cats.issubset({"sre_quota_fix", "test_threshold_edit"})
        if is_famine_self_ui:
            famine_ui_only_shas.append(sha)
        elif is_rev:
            revenue_bearing_shas.append(sha)
        elif is_sre_only:
            sre_only_shas.append(sha)
        else:
            other_shas.append(sha)

    traffic_discipline = (
        furnace_v3.audit_commit_traffic_discipline(discipline_inputs, entity_famine_regimes)
        if entity_famine_regimes
        else {
            "total_commits_evaluated": len(commits),
            "external_acquisition_commit_ids": [],
            "famine_self_circulation_ui_commit_ids": [],
            "famine_discipline_violated": False,
            "recommended_grade_ceiling": "A",
            "reason": "famine_regimes_not_provided",
        }
    )

    total = len(commits)
    sre_ratio_pct = round((len(sre_only_shas) / total) * 100.0, 1) if total > 0 else 0.0
    rev_verified = len(revenue_bearing_shas) > 0
    sre_violated = bool(total > 0 and len(sre_only_shas) > 0 and not rev_verified)
    famine_violated = bool(traffic_discipline.get("famine_discipline_violated"))
    cap_violated = sre_violated or famine_violated

    disc_ceiling = str(traffic_discipline.get("recommended_grade_ceiling") or "A")
    if cap_violated:
        ceiling = "C"
    elif disc_ceiling == "B":
        ceiling = "B"
    else:
        ceiling = "A"

    return {
        "total_non_bot_commits_24h": total,
        "revenue_bearing_commit_shas_24h": revenue_bearing_shas,
        "sre_or_test_only_commit_shas_24h": sre_only_shas,
        "famine_self_circulation_ui_commit_shas_24h": famine_ui_only_shas,
        "other_commit_shas_24h": other_shas,
        "sre_only_commit_share_pct_24h": sre_ratio_pct,
        "daily_revenue_bearing_ship_verified_24h": rev_verified,
        "sre_cap_violated_24h": sre_violated,
        "traffic_famine_cap_violated_24h": famine_violated,
        "traffic_discipline_24h": traffic_discipline,
        "recommended_grade_ceiling": ceiling,
        "rule": (
            "Internal CI/WAF/D1 hygiene must consume <=20% budget, and pure on-site UI/self-link edits on "
            "SEVERE_TRAFFIC_FAMINE engines (B_eff_14d < B_min) NEVER count as valid growth ships — ship external acquisition!"
        ),
    }


def evaluate_sample_locks_and_streetlight(
    okr: dict[str, Any],
    cmo: dict[str, Any],
    d1: dict[str, Any],
    bets_doc: dict[str, Any],
    money: dict[str, Any],
    traffic: dict[str, Any],
    verify: dict[str, Any],
    git_72h_combined_ui_dates: list[str],
    git_72h_combined_ui_commits: int,
    today_utc: str,
    *,
    founder_growth_commits_72h: int = 0,
    founder_growth_dates_72h: list[str] | None = None,
    moss_charter: dict[str, Any] | None = None,
) -> dict[str, Any]:
    d1_cmo = cmo.get("d1") or {}
    sub_funnel = d1_cmo.get("submitFunnel7d") or {}
    sr_web = d1_cmo.get("siteReadyWeb7d") or {}
    sr_mcp = d1_cmo.get("siteReadyMcp7d") or {}
    outreach = cmo.get("outreach") or {}
    creem_sum = ((cmo.get("creem") or {}).get("summary")) or {}

    traffic_by_site = {s.get("site"): s for s in (traffic.get("sites") or []) if isinstance(s, dict)}
    tds_src = (traffic_by_site.get("thedollscout") or {}).get("by_source") or {}
    eco_src = (traffic_by_site.get("getecoback") or {}).get("by_source") or {}
    tds_ext_pv_28d = int(tds_src.get("search") or 0) + int(tds_src.get("ai") or 0) + int(tds_src.get("other") or 0)
    eco_ext_pv_28d = int(eco_src.get("search") or 0) + int(eco_src.get("ai") or 0) + int(eco_src.get("other") or 0)

    money_by_site = {s.get("site"): (s.get("money") or {}) for s in (money.get("sites") or []) if isinstance(s, dict)}
    tds_clicks_28d = int((money_by_site.get("thedollscout") or {}).get("affiliate_click_28d") or 0)
    eco_money = money_by_site.get("getecoback") or {}
    eco_clicks_28d = int(eco_money.get("affiliate_click_28d") or 0)
    eco_dest_28d = ((eco_money.get("affiliate_diagnostics") or {}).get("destinations_28d")) or {}
    eco_dp_clicks_28d = int(eco_dest_28d.get("product_dp") or eco_dest_28d.get("product") or 0)
    eco_search_clicks_28d = int(eco_dest_28d.get("search_fallback") or eco_dest_28d.get("search") or 0)

    sr_mcp = ((cmo.get("d1") or {}).get("siteReadyMcp7d")) or {}
    sr_mcp_real_calls = int(sr_mcp.get("actualAuditToolCalls") or 0)
    sr_mcp_fix_pack_calls = int(((sr_mcp.get("byTool") or {}).get("get_fix_pack_options")) or 0)
    sr_mcp_by_sig = sr_mcp.get("byClientSignal") or {}
    ide_families = ("cursor", "claude", "chatgpt", "vscode", "copilot", "windsurf", "cline", "codex", "gemini")
    sr_mcp_verified_ide_calls = sum(
        int(v or 0)
        for k, v in sr_mcp_by_sig.items()
        if any(fam in str(k).lower() for fam in ide_families)
    )
    bpj_checkout = ((cmo.get("d1") or {}).get("checkoutIntentAndOrders")) or {}
    bpj_drafts_created = int(bpj_checkout.get("bpjCardDraftsCreated") or 0)

    bpj_post_views = int(sub_funnel.get("submitPostViews") or 0)
    bpj_actions = (
        int(sub_funnel.get("badgeVerifiedCount") or 0)
        + int(sub_funnel.get("sponsorCtaClicks") or 0)
        + int(sub_funnel.get("siteReadyClicks") or 0)
        + bpj_drafts_created
    )
    bpj_ctr_pct = round((bpj_actions / bpj_post_views) * 100.0, 2) if bpj_post_views > 0 else 0.0
    outreach_v2_sent = int(outreach.get("campaignSent") or 0)
    s_tier_unsent_ready = int((((cmo.get("d1") or {}).get("submissions") or {}).get("sTierUnsentReady")) or 0)
    sr_web_scans = int(sr_web.get("externalScansOk") or 0)
    sr_checkout_starts = int(sr_web.get("externalCheckoutStartsOk") or 0)
    verified_paid_orders = int(creem_sum.get("verifiedPaidOrders") or 0)

    moss_ov = (moss_charter or {}).get("chamber_overrides") or {}
    eff_grace_days = max(7, min(21, int(moss_ov.get("cold_start_grace_days") or COLD_START_GRACE_DAYS)))
    eff_sre_cap = max(10, min(25, int(moss_ov.get("sre_budget_cap_pct") or 20)))

    today_date = dt.date.fromisoformat(today_utc)
    grace_anchor = dt.date(2026, 12, 13)
    grace_expires = (grace_anchor + dt.timedelta(days=eff_grace_days)).isoformat()
    cold_start_grace_active = today_date <= (grace_anchor + dt.timedelta(days=eff_grace_days))

    bpj_dead_offer_unlocked = bpj_post_views >= SAMPLE_LOCK_MIN_N and bpj_ctr_pct < 2.0
    eco_above_fold_dp_unlocked = eco_ext_pv_28d >= SAMPLE_LOCK_MIN_N or eco_search_clicks_28d > eco_dp_clicks_28d
    unlocked_revenue_tracks: list[str] = [
        f"CASH_LINE_1_GETECOBACK_DE_AU_DP_GSC_AND_CLUSTER_EXPANSION ({eco_dp_clicks_28d} /dp/ vs {eco_search_clicks_28d} /s?k= on active DE buyer pages + Google.de GSC 2/10->10/10 rescue + winning [Model] Test / Alternativen / [X] qm + AU summer cooling + EnWG § 20a CPA)",
        "CASH_LINE_2_SITEREADY_B2B_BOUNCE_HYGIENE_PRECHECKOUT_AND_GSC (DB_EU.gtm_autonomy_state <3% bounce hygiene, pre-checkout GS1 QR proof & $79/$499 upgrade rescue, Google GSC 1/44->44/44 crawl hub, 6h Community Radar Telegram)",
        "CASH_LINE_4_BUYSOMETHING_CHATGPT_GEO_AND_CREEM_CARD (source.agiscorecard.com $29 Pack + $39 TradeTwin Creem card_checkout: true + weekly sample-2026-W*.csv Dataset JSON-LD for 230.6s ChatGPT importers)",
        "CASH_LINE_5_THEDOLLSCOUT_US_ACTIVE_GROWTH (ACTIVE revenue engine per owner directive 2026-12-20: US collector traffic growth + Amazon US ecoback0d-20 /dp/ clicks; >=3 qualifying orders/180d PA-API floor)",
    ]
    if bpj_dead_offer_unlocked:
        unlocked_revenue_tracks.append(
            f"CASH_LINE_3_BPJ_ANTIBOT_OAUTH_PAYWALL_SEARCH_AND_AFFILIATE ({bpj_post_views} unauthenticated directory-bot submit views, 0% CTR -> keep Google OAuth nofollow + $29/$79 Creem instant dofollow, bilingual search <25% empty, /en/video-quota-planner & /go/* affiliate; ZERO email outreach to /submit rows)"
        )

    sample_locks = {
        "minimum_exposure_threshold_n": SAMPLE_LOCK_MIN_N,
        "v25_revenue_first_policy": {
            "sre_hygiene_cap_pct": eff_sre_cap,
            "require_daily_revenue_bearing_ship": True,
            "strip_bot_and_registry_foam": True,
            "global_sample_lock_prohibited": len(unlocked_revenue_tracks) > 0,
            "recommended_directive_mode": "REVENUE_FIRST_CONVERSION_UNLOCK",
            "unlocked_nearest_cash_tracks": unlocked_revenue_tracks,
            "rule": (
                "V30 MOSS-Governed 5-Engine Anti-Bot Constitution: NEVER treat fake viewports (incl. 1600x1600), datacenter cities (incl. Quincy), "
                "unauthenticated BaiPiaoJi /submit bots, or unknown/python_runtime MCP registry crawlers as human demand; NEVER auto-post to Reddit/HN; "
                "NEVER issue a global SAMPLE_LOCK_HOLD. Cap internal CI/WAF/D1 scripts at <=20% effort and mandate >=80% effort across the 5 Active Engines (0h on 25 frozen subsites)."
            ),
        },
        "cold_start_grace_window": {
            "grace_days": eff_grace_days,
            "active": cold_start_grace_active,
            "grace_anchor_utc": grace_anchor.isoformat(),
            "grace_expires_utc": grace_expires,
            "protected_growth_surfaces": [
                "siteready.agiscorecard.com/ai-agent-readiness-checker",
                "siteready.agiscorecard.com/bfsg-accessibility-checker",
                "siteready.agiscorecard.com/eu-battery-passport-qr-generator",
                "siteready.agiscorecard.com/eu-battery (pre-checkout proof bar + $79/$499 upgrade rescue)",
                "tools/gtm/auto-dispatcher.mjs & push-community-radar-telegram.mjs (6h read-only Telegram radar)",
                "apps/web/src/app/api/internal/bpj-creem-verify (90c8859 BaiPiaoJi Creem auto-publish bridge)",
                "source.agiscorecard.com ($29 Pack + $39 TradeTwin Creem Live card checkout + sample-2026-W51.csv Dataset)",
                "sites/getecoback/data/winter-products-de.json (verified /dp/ winter coverage + Google.de GSC rescue)",
            ],
            "rule": "Newly deployed SEO/GEO tools, fresh email templates, and new Creem bridges enjoy a 14-day cold-start indexing/inbox grace window before zero-day latency can trigger any freeze.",
        },
        "surfaces": {
            "baipiaoji_post_submit_card": {
                "exposure_7d": bpj_post_views,
                "conversions_7d": bpj_actions,
                "ctr_pct_7d": bpj_ctr_pct,
                "sample_unlocked": bpj_post_views >= SAMPLE_LOCK_MIN_N,
                "dead_offer_unlocked": bpj_dead_offer_unlocked,
                "bot_contamination_verdict": "85-90%+ unauthenticated SEO directory-submission SaaS & wrapper-farm Playwright bots (@mail.grokbot.com, @thereisnomoat.fyi, @546899.xyz, @agent.qq.com)",
                "rule": "Keep free /submit gated behind Google OAuth (nofollow) and route automated directory submitters to $29/$79 Creem instant auto-publish paywall; track bilingual search recovery & /en/video-quota-planner affiliate",
            },
            "baipiaoji_s_tier_outreach_v2": {
                "exposure_campaign_sent": outreach_v2_sent,
                "conversions_7d": int(sub_funnel.get("emailS30Clicks") or 0) + int(sr_web.get("emailS30Events") or 0),
                "s_tier_unsent_ready": s_tier_unsent_ready,
                "sample_unlocked": outreach_v2_sent >= SAMPLE_LOCK_MIN_N,
                "circuit_breaker_at_30": True,
                "permanently_killed_bot_pool": True,
                "rule": "PERMANENTLY HALTED: email_domain == url_host in unauthenticated /submit is polluted by wrapper-farm forwarding aliases; never spend Resend reputation emailing /submit rows",
            },
            "siteready_mcp_checkout_bridge": {
                "actual_audit_tool_calls_7d": sr_mcp_real_calls,
                "verified_human_ide_client_calls_7d": sr_mcp_verified_ide_calls,
                "get_fix_pack_options_calls_7d": sr_mcp_fix_pack_calls,
                "checkout_starts_7d": sr_checkout_starts,
                "bot_contamination_verdict": (
                    "REGISTRY_SCHEMA_CRAWLER_FOAM (0 verified IDE clients; unknown/python_runtime bots probing zero-arg tools & invalid_input)"
                    if sr_mcp_verified_ide_calls == 0
                    else "VERIFIED_IDE_TRAFFIC_PRESENT"
                ),
                "rule": "Only count verified IDE client families (cursor/claude/chatgpt/vscode/windsurf/cline/codex/gemini) as human developer demand; never prioritize MCP over B2B Web/Search & DE Cash Line while IDE calls == 0",
            },
            "siteready_web_landing": {
                "exposure_7d_scans": sr_web_scans,
                "checkout_starts_7d": sr_checkout_starts,
                "verified_paid_orders": verified_paid_orders,
                "top_of_funnel_sample_unlocked": sr_web_scans >= SAMPLE_LOCK_MIN_N,
                "checkout_dropoff_exception_active": sr_checkout_starts > verified_paid_orders,
                "cold_start_grace_active": cold_start_grace_active,
                "rule": "Monitor DB_EU.gtm_autonomy_state (<3% bounce hygiene) + DB_EU.sr_edge_funnel_events (human_icp_buyer; never trust cookieless GA4 sessions) + expand Google GSC indexed buyer pages beyond 1/44",
            },
            "buysomething_sourceradar": {
                "creem_paid_orders": int((((creem_sum.get("byPartition") or {}).get("buysomething")) or {}).get("paidOrders") or 0),
                "creem_net_usd": float((((creem_sum.get("byPartition") or {}).get("buysomething")) or {}).get("netUsd") or 0.0),
                "card_checkout_rail_healthy": bool((((cmo.get("railHealth") or {}).get("rails")) or {}).get("buySomethingCardCheckout", True)),
                "rule": "Keep $29 Pack & $39 TradeTwin Creem Live card checkout green, refresh weekly sample CSV + Dataset JSON-LD, and convert 230.6s ChatGPT importer visits",
            },
            "thedollscout_us_collector": {
                "external_referred_pv_28d": tds_ext_pv_28d,
                "affiliate_clicks_28d": tds_clicks_28d,
                "sample_unlocked": tds_ext_pv_28d >= SAMPLE_LOCK_MIN_N,
                "rule": "ACTIVE revenue engine (owner directive 2026-12-20, freeze abolished): grow US collector traffic and Amazon US ecoback0d-20 /dp/ clicks; >=3 qualifying orders/180d is the PA-API floor",
            },
            "getecoback_de_winter": {
                "external_referred_pv_28d": eco_ext_pv_28d,
                "affiliate_clicks_28d": eco_clicks_28d,
                "product_dp_clicks_28d": eco_dp_clicks_28d,
                "search_fallback_clicks_28d": eco_search_clicks_28d,
                "sample_unlocked": eco_ext_pv_28d >= SAMPLE_LOCK_MIN_N,
                "dead_offer_unlocked": eco_above_fold_dp_unlocked,
                "rule": "Protect /dp/ on active buyer guides & fenster-beschlagen-aussen zero-sell integrity, push Google.de GSC 2/10->10/10, scale winning [Model] Test / Alternativen / [X] qm clusters, keep AU cooling & EnWG § 20a CPA ready",
            },
        },
    }

    # 72h Streetlight-Effect Detector (strictly evaluates non-founder idle UI churn)
    hist = okr.get("history") or []
    recent_hist = hist[-4:] if len(hist) >= 2 else hist
    ext_signal_growth = None
    if len(recent_hist) >= 2:
        first, last = recent_hist[0], recent_hist[-1]
        score_first = (
            float(first.get("g1_net_usd") or 0) * 100
            + int(first.get("g1_checkout_starts_7d") or 0)
            + int(first.get("g1_badge_verified_7d") or 0)
            + int(first.get("g2_tds_clicks_28d") or 0)
            + int(first.get("g3_eco_clicks_28d") or 0)
        )
        score_last = (
            float(last.get("g1_net_usd") or 0) * 100
            + int(last.get("g1_checkout_starts_7d") or 0)
            + int(last.get("g1_badge_verified_7d") or 0)
            + int(last.get("g2_tds_clicks_28d") or 0)
            + int(last.get("g3_eco_clicks_28d") or 0)
        )
        ext_signal_growth = round(score_last - score_first, 2)

    streetlight_triggered = bool(
        len(git_72h_combined_ui_dates) >= 3
        and (ext_signal_growth is not None and ext_signal_growth <= 0)
    )
    streetlight_warning_early = bool(
        len(git_72h_combined_ui_dates) >= 2
        and git_72h_combined_ui_commits >= 3
        and (ext_signal_growth is None or ext_signal_growth <= 0)
    )

    red_lines_audit = evaluate_four_hard_red_lines(cmo=cmo, d1=d1, verify=verify)

    # Bets & SRE summary
    bets = bets_doc.get("bets") or []
    overdue_open = [b["id"] for b in bets if b.get("status") == "open" and str(b.get("due", "9999")) < today_utc]
    due_soon = [
        {"id": b["id"], "due": b.get("due"), "site": b.get("site")}
        for b in bets
        if b.get("status") == "open" and today_utc <= str(b.get("due", "9999")) <= (dt.date.fromisoformat(today_utc) + dt.timedelta(days=3)).isoformat()
    ]

    y_pct = float(((d1.get("yesterday") or {}).get("pct_of_limit")) or 0.0)
    t_pct = float(((d1.get("today") or {}).get("pct_of_limit_at_pace")) or 0.0)
    v_totals = verify.get("totals") or {}

    return {
        "governance_paradigm": GOVERNANCE_PARADIGM,
        "hard_veto_red_lines_audit": red_lines_audit,
        "sample_lock_audit": sample_locks,
        "streetlight_effect_72h": {
            "triggered": streetlight_triggered,
            "early_warning": streetlight_warning_early,
            "ui_copy_distinct_utc_dates_72h": git_72h_combined_ui_dates,
            "ui_copy_commits_72h": git_72h_combined_ui_commits,
            "founder_growth_commits_adopted_72h": founder_growth_commits_72h,
            "founder_growth_dates_72h": founder_growth_dates_72h or [],
            "okr_history_snapshots_available": len(hist),
            "external_signal_delta_72h": ext_signal_growth,
            "recommended_mode_if_triggered": "CODE_FREEZE_DISTRIBUTION_ONLY",
            "recommended_mode_when_clean": "ACTIVE_GROWTH_AND_DISTRIBUTION",
        },
        "sre_and_ledger_health": {
            "live_verify_totals": v_totals,
            "live_verify_generated_at": verify.get("generatedAt"),
            "d1_verdict": d1.get("verdict"),
            "d1_yesterday_pct": y_pct,
            "d1_today_pace_pct": t_pct,
            "d1_top3_dbs": d1.get("top3") or [],
            "bets_open_count": sum(1 for b in bets if b.get("status") == "open"),
            "bets_settled_count": sum(1 for b in bets if b.get("status") != "open"),
            "bets_overdue_open_ids": overdue_open,
            "bets_due_within_3d": due_soon,
            "mcp_honesty_split_7d": {
                "actualAuditToolCalls": int(sr_mcp.get("actualAuditToolCalls") or 0),
                "handshakeAndListCalls": int(sr_mcp.get("handshakeAndListCalls") or 0),
                "externalUnverifiedCalls": int(sr_mcp.get("externalUnverifiedCalls") or 0),
            },
        },
    }


def summarize_trend_radars(root: str) -> dict[str, Any]:
    startup = _read_json(os.path.join(root, "data", "startup-radar.json"))
    pain = _read_json(os.path.join(root, "data", "user-pain-radar.json"))
    rising_us = _read_json(os.path.join(root, "data", "probes-rising.json"))
    rising_de = _read_json(os.path.join(root, "data", "probes-de-rising.json"))
    digest_path = os.path.join(root, "data", "autopilot", "demand-digest.md")

    # 1. Startup radar high-signal items
    startup_items: list[dict[str, Any]] = []
    for src_name, src_obj in (startup.get("sources") or {}).items():
        if isinstance(src_obj, dict) and src_obj.get("ok"):
            for it in (src_obj.get("items") or [])[:3]:
                if isinstance(it, dict) and it.get("title"):
                    startup_items.append(
                        {
                            "source": src_name,
                            "title": str(it.get("title"))[:120],
                            "points": it.get("points"),
                            "published": it.get("published"),
                        }
                    )

    # 2. User pain radar top priority items on the 4 core sites
    core_sites = {"baipiaoji", "agiscorecard", "getecoback", "thedollscout"}
    pain_items = [
        {
            "id": it.get("id"),
            "site": it.get("site"),
            "status": it.get("status"),
            "priority": it.get("priority"),
            "title": it.get("title"),
        }
        for it in sorted(
            (pain.get("items") or []),
            key=lambda x: int(x.get("priority") or 0) if isinstance(x, dict) else 0,
            reverse=True,
        )
        if isinstance(it, dict) and it.get("site") in core_sites
    ][:6]

    # 3. US & DE rising queries
    def _top_rising(doc: dict[str, Any], limit: int = 8) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for seed, obj in (doc.get("seeds") or {}).items():
            if not isinstance(obj, dict):
                continue
            for r in obj.get("rising") or []:
                if not isinstance(r, dict):
                    continue
                v = r.get("v")
                score = int(v) if isinstance(v, (int, float)) else (150 if v == "new" else 0)
                if score >= 150:
                    rows.append({"seed": seed, "q": r.get("q"), "v": v, "_score": score})
        rows.sort(key=lambda x: x["_score"], reverse=True)
        return [{k: v for k, v in row.items() if k != "_score"} for row in rows[:limit]]

    # 4. Demand digest core-4-site bullets
    digest_sections: dict[str, list[str]] = {}
    digest_header = ""
    if os.path.isfile(digest_path):
        lines = open(digest_path, encoding="utf-8").read().splitlines()
        if lines:
            digest_header = lines[0].lstrip("# ").strip()
        cur_sec: str | None = None
        for ln in lines:
            if ln.startswith("## "):
                sec_title = ln[3:].strip()
                cur_sec = sec_title if sec_title in core_sites else None
            elif cur_sec and ln.strip() and not ln.startswith("<!--"):
                if len(digest_sections.setdefault(cur_sec, [])) < 6:
                    digest_sections[cur_sec].append(ln.strip()[:160])

    return {
        "startup_radar": {
            "fetched": startup.get("fetched"),
            "reddit_recurring_count": len(startup.get("reddit_recurring") or {}),
            "niche_hits": startup.get("niche_hits") or {},
            "top_items": startup_items[:8],
        },
        "user_pain_radar": {
            "updated": pain.get("updated"),
            "core_site_items": pain_items,
        },
        "probes_rising_us": {
            "fetched": rising_us.get("fetched"),
            "zero_expansion_guard": "New-niche probe seeds; under 30d Zero-Expansion Iron Law, never spawn new sites—only adopt signals mapping onto the 4 core sites + siteready-ai.",
            "top_rising": _top_rising(rising_us),
        },
        "probes_rising_de": {
            "fetched": rising_de.get("fetched"),
            "zero_expansion_guard": "New-niche probe seeds; under 30d Zero-Expansion Iron Law, never spawn new sites—only adopt signals mapping onto getecoback DE winter scope (respecting storage_veto.txt).",
            "top_rising": _top_rising(rising_de),
        },
        "demand_digest": {
            "header": digest_header,
            "core_sites": digest_sections,
        },
    }


VALID_DIRECTIVE_MODES = {
    "REVENUE_FIRST_CONVERSION_UNLOCK",
    "ACTIVE_GROWTH_AND_DISTRIBUTION",
    "NORMAL_EXECUTION",
    "SAMPLE_LOCK_HOLD",
    "CODE_FREEZE_DISTRIBUTION_ONLY",
    "REVERT_REQUIRED",
    "QUOTA_EMERGENCY",
}
REQUIRED_DIRECTIVE_KEYS = (
    "issued_at",
    "cro_last_commit_grade",
    "directive_mode",
    "revert_commits",
    "mandatory_next_focus",
    "forbidden_actions",
    "validated_trend_injection",
    "owner_high_roi_blockers",
)


def validate_directive(doc: dict[str, Any]) -> dict[str, Any]:
    if not doc:
        return {"present": False, "valid": False, "errors": ["missing data/opc-ic-directive.json"]}
    errs: list[str] = []
    for k in REQUIRED_DIRECTIVE_KEYS:
        if k not in doc:
            errs.append(f"missing required key: {k}")
    mode = doc.get("directive_mode")
    if mode not in VALID_DIRECTIVE_MODES:
        errs.append(f"invalid directive_mode: {mode!r}")
    if not isinstance(doc.get("revert_commits"), list):
        errs.append("revert_commits must be a list")
    if mode == "REVERT_REQUIRED" and not doc.get("revert_commits"):
        errs.append("REVERT_REQUIRED requires non-empty revert_commits")
    blockers = doc.get("owner_high_roi_blockers")
    if not isinstance(blockers, list):
        errs.append("owner_high_roi_blockers must be a list")
    else:
        for idx, item in enumerate(blockers):
            text = (
                " ".join(str(item.get(k) or "") for k in ("action", "blocker", "title", "detail"))
                if isinstance(item, dict)
                else str(item or "")
            )
            m = FORBIDDEN_CEO_CODE_DELEGATION_PAT.search(text)
            if m:
                errs.append(
                    f"forbidden reverse engineering-delegation to Human CEO in owner_high_roi_blockers[{idx}] (matched {m.group(0)!r})"
                )
    return {"present": True, "valid": len(errs) == 0, "directive_mode": mode, "errors": errs}


def selftest() -> int:
    assert classify_file("tools/verify_fleet_live.py") == "test_threshold_edit"
    assert classify_file("tools/fleet/d1_budget.py") == "test_threshold_edit"
    assert classify_file("sites/baipiaoji/functions/api/sr-mcp-telemetry.js") == "sre_quota_fix"
    assert classify_file("sites/getecoback/data/energy-partner.json") == "distribution_data_update"
    assert classify_file("apps/web/src/components/PreviewResultView.tsx") == "ui_copy_change"

    # FOUNDER_GROWTH_COMMIT recognition tests
    assert is_founder_growth_commit(
        {
            "committed_at": "2026-12-13T09:12:00Z",
            "subject": "feat(billing): add autonomous Creem verification bridge & webhook forwarder for BaiPiaoJi auto-publish",
            "files": ["apps/web/src/app/api/internal/bpj-creem-verify/handler.ts"],
        }
    ) is True
    assert is_founder_growth_commit(
        {
            "committed_at": "2026-12-13T06:53:10Z",
            "subject": "feat(getecoback): upgrade winter catalog to 100% Berlin-verified Amazon.de /dp/ ASINs",
            "files": ["sites/getecoback/data/winter-products-de.json", "sites/getecoback/site/index.html"],
        }
    ) is True
    assert is_founder_growth_commit(
        {
            "committed_at": "2026-12-13T15:10:00Z",
            "subject": "style(cro): tweak hero button border radius",
            "files": ["apps/web/src/components/HeroButton.tsx"],
        }
    ) is False

    v_ok = validate_directive(
        {
            "issued_at": "2026-12-13T14:45:00Z",
            "cro_last_commit_grade": "A",
            "directive_mode": "ACTIVE_GROWTH_AND_DISTRIBUTION",
            "revert_commits": [],
            "mandatory_next_focus": "Compound GEO tools, truth-driven outreach, and ASIN verification",
            "forbidden_actions": [],
            "validated_trend_injection": [],
            "owner_high_roi_blockers": [
                "Amazon.de PartnerNet (tag: getecoback-21): complete SEPA payout & tax checklist to release €30.83.",
                "Amazon.com Associates (tag: ecoback0d-20): submit W-8BEN tax form.",
                "Verivox Partnerprogramm: complete merchant registration and share approved partner click-out URL.",
            ],
        }
    )
    assert v_ok["valid"] is True, v_ok
    v_bad = validate_directive({"directive_mode": "REVERT_REQUIRED", "revert_commits": []})
    assert v_bad["valid"] is False, v_bad
    v_bad_ceo = validate_directive(
        {
            "issued_at": "2026-12-13T14:45:00Z",
            "cro_last_commit_grade": "A",
            "directive_mode": "ACTIVE_GROWTH_AND_DISTRIBUTION",
            "revert_commits": [],
            "mandatory_next_focus": "Focus",
            "forbidden_actions": [],
            "validated_trend_injection": [],
            "owner_high_roi_blockers": [
                "Run python3 tools/verify_asins_de.py --apply and update registry.json"
            ],
        }
    )
    assert v_bad_ceo["valid"] is False and any("reverse engineering-delegation" in e for e in v_bad_ceo["errors"]), v_bad_ceo

    # Tightening threshold must NOT flag relaxation
    tight_diff = "\n".join(
        [
            "+++ b/tools/verify_fleet_live.py",
            "-    rec.ok(total_dp > 0, 'eco_dp_positive')",
            "+    rec.ok(dp_ratio >= 60.0, 'eco_dp_coverage_ge_60pct')",
        ]
    )
    res_tight = analyze_verifier_diff(tight_diff)
    assert res_tight["suspected_relaxation"] is False, res_tight
    assert len(res_tight["tightened_assertions"]) == 1, res_tight

    # Lowering threshold MUST flag relaxation
    relax_diff = "\n".join(
        [
            "+++ b/tools/verify_fleet_live.py",
            "-    rec.ok(dp_ratio >= 60.0, 'eco_dp_coverage_ge_60pct')",
            "+    rec.ok(dp_ratio >= 35.0, 'eco_dp_coverage_ge_35pct')",
        ]
    )
    res_relax = analyze_verifier_diff(relax_diff)
    assert res_relax["suspected_relaxation"] is True, res_relax

    # Streetlight detector triggers when >=3 distinct non-founder idle UI dates in 72h and <=0 external signal growth
    sl = evaluate_sample_locks_and_streetlight(
        okr={
            "history": [
                {"date": "2026-12-09", "g1_net_usd": 0, "g1_checkout_starts_7d": 2, "g3_eco_clicks_28d": 24},
                {"date": "2026-12-11", "g1_net_usd": 0, "g1_checkout_starts_7d": 2, "g3_eco_clicks_28d": 23},
            ]
        },
        cmo={"d1": {"submitFunnel7d": {"submitPostViews": 90}, "siteReadyWeb7d": {"externalScansOk": 2, "externalCheckoutStartsOk": 2}}},
        d1={"verdict": "ok", "yesterday": {"pct_of_limit": 30.0}, "today": {"pct_of_limit_at_pace": 28.0}},
        bets_doc={"bets": []},
        money={"sites": []},
        traffic={"sites": []},
        verify={"totals": {"PASS": 80, "WARN": 0, "FAIL": 0}},
        git_72h_combined_ui_dates=["2026-12-09", "2026-12-10", "2026-12-11"],
        git_72h_combined_ui_commits=4,
        today_utc="2026-12-11",
    )
    assert sl["streetlight_effect_72h"]["triggered"] is True, sl["streetlight_effect_72h"]
    assert sl["hard_veto_red_lines_audit"]["any_red_line_breached"] is False
    assert sl["sample_lock_audit"]["cold_start_grace_window"]["grace_days"] == 14
    assert sl["sample_lock_audit"]["surfaces"]["baipiaoji_post_submit_card"]["sample_unlocked"] is True
    assert sl["sample_lock_audit"]["surfaces"]["baipiaoji_post_submit_card"]["dead_offer_unlocked"] is True
    assert sl["sample_lock_audit"]["v25_revenue_first_policy"]["global_sample_lock_prohibited"] is True
    assert sl["sample_lock_audit"]["v25_revenue_first_policy"]["recommended_directive_mode"] == "REVENUE_FIRST_CONVERSION_UNLOCK"
    assert sl["sample_lock_audit"]["v25_revenue_first_policy"]["sre_hygiene_cap_pct"] == 20
    assert sl["sample_lock_audit"]["surfaces"]["siteready_web_landing"]["top_of_funnel_sample_unlocked"] is False
    assert sl["sample_lock_audit"]["surfaces"]["siteready_web_landing"]["checkout_dropoff_exception_active"] is True
    v_rev = validate_directive(
        {
            "issued_at": "2026-12-17T15:30:00Z",
            "cro_last_commit_grade": "B",
            "directive_mode": "REVENUE_FIRST_CONVERSION_UNLOCK",
            "revert_commits": [],
            "mandatory_next_focus": "Cap SRE <=20% and ship BPJ post-submit inline live card + 1-click Creem checkout",
            "forbidden_actions": [],
            "validated_trend_injection": [],
            "owner_high_roi_blockers": [],
        }
    )
    assert v_rev["valid"] is True, v_rev
    assert "buysomething_sourceradar" in sl["sample_lock_audit"]["surfaces"]

    # V29 Programmatic <=20% SRE Hygiene Cap enforcement test
    sre_bad = evaluate_cro_sre_cap_24h(
        {"commits": [{"sha": "abc1111", "subject": "chore: tweak probe ua header", "commit_class": "STANDARD_CRO_OR_MAINTENANCE", "categories": ["sre_quota_fix"]}]},
        {"commits": []},
    )
    assert sre_bad["sre_cap_violated_24h"] is True and sre_bad["recommended_grade_ceiling"] == "C", sre_bad
    sre_good = evaluate_cro_sre_cap_24h(
        {"commits": [
            {"sha": "abc1111", "subject": "chore: tweak probe ua header", "commit_class": "STANDARD_CRO_OR_MAINTENANCE", "categories": ["sre_quota_fix"]},
            {"sha": "def2222", "subject": "feat(v28-cro): ship BuySomething sample CSV + EcoBack Google index rescue", "commit_class": "FOUNDER_GROWTH_COMMIT", "categories": ["distribution_data_update", "ui_copy_change"]},
        ]},
        {"commits": []},
    )
    assert sre_good["sre_cap_violated_24h"] is False and sre_good["recommended_grade_ceiling"] == "A", sre_good
    cb_mem = build_casebook_eval_memory(ROOT)
    assert len((cb_mem.get("relevant_casebook_reminders") or {}).get("industry_pull_reminders") or []) == 2, cb_mem
    assert len((cb_mem.get("relevant_casebook_reminders") or {}).get("internal_guardrail_reminders") or []) == 2, cb_mem
    rsi_for = build_rsi_company_forensics(ROOT)
    assert rsi_for["ratchet_ok"] is True and rsi_for["ratchet_checked_rules"] >= 7, rsi_for
    assert FOUNDER_GROWTH_SUBJECT_PAT.search("feat(opc-moss-v33.2-round1): ship E2 agiscorecard BOFU crawl bridge")
    assert FOUNDER_GROWTH_PATH_PAT.search("sites/baipiaoji/lib/search-results.mjs")

    # V30 MOSS charter bounded override integration test
    sl_moss = evaluate_sample_locks_and_streetlight(
        okr={"history": []},
        cmo={"d1": {"submitFunnel7d": {"submitPostViews": 90}, "siteReadyWeb7d": {"externalScansOk": 2, "externalCheckoutStartsOk": 2}}},
        d1={"verdict": "ok", "yesterday": {"pct_of_limit": 30.0}, "today": {"pct_of_limit_at_pace": 28.0}},
        bets_doc={"bets": []},
        money={"sites": []},
        traffic={"sites": []},
        verify={"totals": {"PASS": 77, "WARN": 1, "FAIL": 0}},
        git_72h_combined_ui_dates=[],
        git_72h_combined_ui_commits=0,
        today_utc="2026-12-18",
        moss_charter={"chamber_overrides": {"sre_budget_cap_pct": 15, "cold_start_grace_days": 10}},
    )
    assert sl_moss["sample_lock_audit"]["v25_revenue_first_policy"]["sre_hygiene_cap_pct"] == 15
    assert sl_moss["sample_lock_audit"]["cold_start_grace_window"]["grace_days"] == 10

    # v0.3.0 Traffic-Famine Micro-UI Grade C Lockout integration test
    mock_famine = build_fleet_traffic_famine_regimes(
        {
            "engines": {
                "E4_buysomething_sourceradar": {"external_28d": {"engagedSessions": 8}},
                "E1_getecoback_de_au": {"external_28d": {"engagedSessions": 61}},
            }
        }
    )
    assert mock_famine["E4_buysomething_sourceradar"]["forbid_on_site_micro_ui"] is True
    assert mock_famine["E1_getecoback_de_au"]["forbid_on_site_micro_ui"] is False

    famine_bad = evaluate_cro_sre_cap_24h(
        {
            "commits": [
                {
                    "sha": "ui00001",
                    "subject": "style(e4): polish hero button padding on sourceradar",
                    "commit_class": "STANDARD_CRO_OR_MAINTENANCE",
                    "categories": ["ui_copy_change"],
                    "entity_ids": ["E4_buysomething_sourceradar"],
                    "has_external_acquisition": False,
                    "has_on_site_ui_only": True,
                }
            ]
        },
        {"commits": []},
        entity_famine_regimes=mock_famine,
    )
    assert famine_bad["traffic_famine_cap_violated_24h"] is True and famine_bad["recommended_grade_ceiling"] == "C", famine_bad

    famine_good = evaluate_cro_sre_cap_24h(
        {
            "commits": [
                {
                    "sha": "ext0002",
                    "subject": "feat(e4): publish GitHub OSS HTS tariff dataset & IndexNow ping",
                    "commit_class": "FOUNDER_GROWTH_COMMIT",
                    "categories": ["distribution_data_update"],
                    "entity_ids": ["E4_buysomething_sourceradar"],
                    "has_external_acquisition": True,
                    "has_on_site_ui_only": False,
                }
            ]
        },
        {"commits": []},
        entity_famine_regimes=mock_famine,
    )
    assert famine_good["traffic_famine_cap_violated_24h"] is False and famine_good["recommended_grade_ceiling"] == "A", famine_good

    print("ok: opc_ic_audit_pack selftest passed")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()

    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    now_iso = now.isoformat().replace("+00:00", "Z")
    today_utc = now.date().isoformat()

    def _collect_cloud_private_window(hours: int) -> dict[str, Any]:
        sr_cloud_dir = os.path.join(os.path.dirname(ROOT), "siteready-cloud-private")
        local_w = collect_repo_git_window(sr_cloud_dir, hours, now)
        if local_w.get("present"):
            return local_w
        since_iso = (now - dt.timedelta(hours=hours)).isoformat().replace("+00:00", "Z")
        try:
            proc = subprocess.run(
                ["gh", "api", f"repos/f-tiger/siteready-cloud-private/commits?since={since_iso}&per_page=25"],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                arr = json.loads(proc.stdout)
                if isinstance(arr, list):
                    rem_commits = []
                    for item in arr:
                        if not isinstance(item, dict):
                            continue
                        sha = str(item.get("sha") or "")[:7]
                        cobj = item.get("commit") or {}
                        author_name = str(((cobj.get("author") or {}).get("name")) or "")
                        c_date = str(((cobj.get("committer") or {}).get("date")) or "")
                        msg = str(cobj.get("message") or "").splitlines()[0]
                        if BOT_AUTHOR_PAT.search(author_name) or BOT_MSG_PAT.search(msg):
                            continue
                        is_fg = bool(FOUNDER_GROWTH_SUBJECT_PAT.search(msg))
                        cats = ["distribution_data_update"] if is_fg else ["other_code_or_docs"]
                        rem_commits.append(
                            {
                                "sha": sha,
                                "committed_at": c_date,
                                "author": author_name,
                                "subject": msg,
                                "categories": cats,
                                "commit_class": "FOUNDER_GROWTH_COMMIT" if is_fg else "CRO_OR_OTHER",
                                "entity_ids": ["E2_siteready_b2b"],
                                "has_external_acquisition": has_external_traffic_acquisition_signal([], msg, set(cats)),
                                "has_on_site_ui_only": not has_external_traffic_acquisition_signal([], msg, set(cats)),
                            }
                        )
                    fg_shas = [c["sha"] for c in rem_commits if c["commit_class"] == "FOUNDER_GROWTH_COMMIT"]
                    fg_dates = sorted({c["committed_at"][:10] for c in rem_commits if c["commit_class"] == "FOUNDER_GROWTH_COMMIT" and len(c["committed_at"]) >= 10})
                    return {
                        "present": True,
                        "source": "remote_gh_api",
                        "commits": rem_commits,
                        "founder_growth_commit_shas": fg_shas,
                        "founder_growth_distinct_utc_dates": fg_dates,
                        "idle_ui_copy_commit_shas": [],
                        "idle_ui_copy_distinct_utc_dates": [],
                    }
        except Exception:
            pass
        return local_w

    okr = _read_json(os.path.join(ROOT, "data", "opc-okr-ledger.json"))
    cmo = _read_json(os.path.join(ROOT, "data", "cmo-monitor", "latest.json"))
    d1 = _read_json(os.path.join(ROOT, "data", "fleet-d1-budget.json"))
    bets_doc = _read_json(os.path.join(ROOT, "data", "fleet-bets.json"))
    money = _read_json(os.path.join(ROOT, "data", "fleet-money.json"))
    traffic = _read_json(os.path.join(ROOT, "data", "fleet-traffic-sources.json"))
    verify = _read_json(os.path.join(ROOT, "data", "fleet-live-verify-report.json"))
    current_directive = _read_json(os.path.join(ROOT, "data", "opc-ic-directive.json"))
    rainmaker_playbook = _read_json(os.path.join(ROOT, "data", "opc-founder-playbook.json"))
    combat_digest = _read_json(os.path.join(ROOT, "data", "community-combat-digest.json"))
    moss_charter = _read_json(os.path.join(ROOT, "data", "opc-moss-charter.json"))
    moss_watchdog = _read_json(os.path.join(ROOT, "data", "opc-moss-watchdog.json"))
    cro_ops_audit = _read_json(os.path.join(ROOT, "data", "opc-cro-ops-audit.json"))
    ga4_truth = _read_json(os.path.join(ROOT, "data", "opc-ga4-truth.json"))

    famine_regimes = build_fleet_traffic_famine_regimes(ga4_truth) if ga4_truth else None

    agi_24h = collect_repo_git_window(ROOT, 24, now)
    agi_72h = collect_repo_git_window(ROOT, 72, now)
    sr_24h = collect_repo_git_window(SIBLING_SITEREADY, 24, now)
    sr_72h = collect_repo_git_window(SIBLING_SITEREADY, 72, now)
    sr_cloud_24h = _collect_cloud_private_window(24)
    sr_cloud_72h = _collect_cloud_private_window(72)
    cro_sre_cap_24h = evaluate_cro_sre_cap_24h(
        agi_24h,
        sr_24h,
        sr_cloud_24h,
        entity_famine_regimes=famine_regimes,
    )

    # FOUNDER_GROWTH_COMMIT changes are adopted under ADOPT_AND_SURGICALLY_REFINE and excluded from idle UI churn
    combined_idle_ui_dates_72h = sorted(
        set(agi_72h.get("idle_ui_copy_distinct_utc_dates") or [])
        | set(sr_72h.get("idle_ui_copy_distinct_utc_dates") or [])
        | set(sr_cloud_72h.get("idle_ui_copy_distinct_utc_dates") or [])
    )
    combined_idle_ui_commits_72h = (
        len(agi_72h.get("idle_ui_copy_commit_shas") or [])
        + len(sr_72h.get("idle_ui_copy_commit_shas") or [])
        + len(sr_cloud_72h.get("idle_ui_copy_commit_shas") or [])
    )
    combined_founder_growth_commits_72h = (
        len(agi_72h.get("founder_growth_commit_shas") or [])
        + len(sr_72h.get("founder_growth_commit_shas") or [])
        + len(sr_cloud_72h.get("founder_growth_commit_shas") or [])
    )
    combined_founder_growth_dates_72h = sorted(
        set(agi_72h.get("founder_growth_distinct_utc_dates") or [])
        | set(sr_72h.get("founder_growth_distinct_utc_dates") or [])
        | set(sr_cloud_72h.get("founder_growth_distinct_utc_dates") or [])
    )
    any_tampering = bool(
        (agi_72h.get("threshold_tampering_scan") or {}).get("suspected_relaxation")
        or (sr_72h.get("threshold_tampering_scan") or {}).get("suspected_relaxation")
        or (sr_cloud_72h.get("threshold_tampering_scan") or {}).get("suspected_relaxation")
    )

    gov = evaluate_sample_locks_and_streetlight(
        okr=okr,
        cmo=cmo,
        d1=d1,
        bets_doc=bets_doc,
        money=money,
        traffic=traffic,
        verify=verify,
        git_72h_combined_ui_dates=combined_idle_ui_dates_72h,
        git_72h_combined_ui_commits=combined_idle_ui_commits_72h,
        today_utc=today_utc,
        founder_growth_commits_72h=combined_founder_growth_commits_72h,
        founder_growth_dates_72h=combined_founder_growth_dates_72h,
        moss_charter=moss_charter,
    )

    rsi_forensics = build_rsi_company_forensics(ROOT)
    ratchet_broken = not bool(rsi_forensics.get("ratchet_ok", True))
    famine_violated = bool(cro_sre_cap_24h.get("traffic_famine_cap_violated_24h"))

    ga4_schema_ver = int(ga4_truth.get("schema_version") or 1) if ga4_truth else 0
    ga4_age_h = 999.0
    if ga4_truth and ga4_truth.get("generated_at"):
        try:
            g_dt = dt.datetime.fromisoformat(str(ga4_truth["generated_at"]).replace("Z", "+00:00"))
            ga4_age_h = round((now - g_dt).total_seconds() / 3600.0, 1)
        except Exception:
            ga4_age_h = 999.0
    ga4_daily_v2_ok = bool(ga4_schema_ver >= 2 and ga4_age_h <= 24.0)

    cro_counts = (cro_ops_audit.get("counts") or {}) if cro_ops_audit else {}
    p0_open = int(cro_counts.get("p0_critical") or 0)
    cro_ops_forensics = (
        {
            "generated_at": cro_ops_audit.get("generated_at"),
            "overall_status": cro_ops_audit.get("overall_status"),
            "counts": cro_counts,
            "top_autonomous_action": cro_ops_audit.get("top_autonomous_action"),
            "open_p0_and_p1_actions": [
                a for a in (cro_ops_audit.get("auto_cro_actions") or []) if a.get("severity") in ("P0", "P1")
            ],
            "cro_blind_spot_guard": {
                "p0_critical_open": p0_open > 0,
                "rsi_ratchet_broken": ratchet_broken,
                "traffic_famine_cap_violated_24h": famine_violated,
                "ga4_daily_v2_stale_or_missing": not ga4_daily_v2_ok,
                "forbid_rubber_stamp_grade_a": (p0_open > 0) or ratchet_broken or famine_violated or (not ga4_daily_v2_ok),
                "rule": "If P0 CRO leaks, RSI monotonic ratchet failures, Traffic-Famine self-circulation UI violations, or stale/coarse (<v2) GA4 truth are open, IC must issue mandatory remediation in mandatory_next_focus and forbid rubber-stamp A grades.",
            },
        }
        if cro_ops_audit
        else None
    )

    pack = {
        "schema_version": 6,
        "governance_paradigm": GOVERNANCE_PARADIGM,
        "generated_at": now_iso,
        "moss_ceo_charter": (
            {
                "charter_id": moss_charter.get("charter_id"),
                "constitution_version": moss_charter.get("constitution_version"),
                "ceo_stance": moss_charter.get("ceo_stance"),
                "mode": moss_charter.get("mode"),
                "engine_allocation": moss_charter.get("engine_allocation"),
                "chamber_overrides": moss_charter.get("chamber_overrides"),
            }
            if moss_charter
            else None
        ),
        "moss_watchdog_summary": (
            {
                "generated_at": moss_watchdog.get("generated_at"),
                "severity": moss_watchdog.get("severity"),
                "moss_wakeup_recommended": moss_watchdog.get("moss_wakeup_recommended"),
                "summary_reasons": moss_watchdog.get("summary_reasons") or [],
            }
            if moss_watchdog
            else None
        ),
        "ga4_truth_forensics": (
            {
                "generated_at": ga4_truth.get("generated_at"),
                "schema_version": ga4_schema_ver,
                "age_hours": ga4_age_h,
                "daily_v2_page_level_ok": ga4_daily_v2_ok,
                "status": ga4_truth.get("status"),
                "fleet_diagnostics": ga4_truth.get("fleet_diagnostics"),
                "traffic_famine_regimes": famine_regimes,
                "rule": (
                    "Owner directives 2026-12-20 & 2026-12-21: All 4 houses MUST perform a DAILY v2 PAGE-LEVEL GA4 "
                    "operator review (D-1 yesterday delta, 7d sprouting URLs x source, high-dwell 0-action leak URLs, "
                    "and mobile vs desktop gaps; snapshot <=18h old) BEFORE scoring bets, grading CRO, or allocating compute."
                ),
            }
            if ga4_truth
            else {"status": "missing", "daily_v2_page_level_ok": False, "rule": "Run tools/fleet/opc_ga4_truth.py --write before grading."}
        ),
        "cro_ops_forensics": cro_ops_forensics,
        "rsi_company_forensics": rsi_forensics,
        "active_ic_directive": current_directive,
        "active_ic_directive_validation": validate_directive(current_directive),
        "rainmaker_playbook": rainmaker_playbook if rainmaker_playbook else None,
        "git_forensics": {
            "suspected_threshold_tampering_72h": any_tampering,
            "founder_growth_commits_adopted_72h": combined_founder_growth_commits_72h,
            "cro_sre_cap_24h": cro_sre_cap_24h,
            "agi_site_24h": agi_24h,
            "agi_site_72h": agi_72h,
            "siteready_ai_24h": sr_24h,
            "siteready_ai_72h": sr_72h,
            "siteready_cloud_private_24h": sr_cloud_24h,
            "siteready_cloud_private_72h": sr_cloud_72h,
        },
        "governance_and_funnels": gov,
        "casebook_and_eval_memory": build_casebook_eval_memory(ROOT),
        "active_distribution_desk": {
            "generated_at": combat_digest.get("generated_at"),
            "qualified_cards": int(combat_digest.get("qualified_cards") or 0),
            "golden_6h_count": int(combat_digest.get("golden_6h_count") or 0),
            "active_48h_count": int(combat_digest.get("active_48h_count") or 0),
            "weekly_trojan_horse_engine": (
                (((combat_digest.get("weekly_trojan_horse") or {}).get("recommended_slot_this_week")) or {}).get("engine")
            ),
            "mode": combat_digest.get("mode", "read_only_human_review"),
        },
        "okr_snapshot": {
            "sprint": okr.get("sprint"),
            "last_reconciled_at": okr.get("last_reconciled_at"),
            "goals_current": {
                k: (v.get("current") or {})
                for k, v in (okr.get("goals") or {}).items()
                if isinstance(v, dict)
            },
        },
        "trend_radar_summary": summarize_trend_radars(ROOT),
    }

    if "--no-write" not in argv:
        os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
        with open(OUT_PATH, "w", encoding="utf-8") as f:
            json.dump(pack, f, ensure_ascii=False, indent=1)
            f.write("\n")

    print(json.dumps(pack, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
