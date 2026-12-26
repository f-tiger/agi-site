#!/usr/bin/env python3
"""V33.2 Buyer-Anchored Evidence Pain & 1-cm Cash Friction Miner (Self-Evolved in Round 1).

Pure Python 3.12 standard library. 100% offline-safe in DNS-restricted sandboxes.
Zero paid APIs, zero customer PII, strict 22-giant Negative ICP exclusion, strict
storage_veto.txt compliance, and strict expected_14d_human_exposures >= 15 sample gate.

V33.2 Recursive Self-Improvements (learned from Round 1 diagnosis):
  1. Open-Bet Observation Cooldown: reads `data/fleet-bets.json` so directions with a
     newly shipped open bet (< 7 days into its 14-day human exposure window) enter
     `deferred_open_bet_cooldown` instead of causing repetitive daily thrashing.
  2. Full 5-Engine Live Code-State Probes: directly inspects target AST/HTML/JS markers
     across E1 (`getecoback`), E2/Feeder (`siteready` + `agiscorecard`), E3 (`thedollscout`),
     E4 (`buysomething`), and E5 (`baipiaoji`), automatically marking completed surgeries
     as `RESOLVED_IN_CODE` and advancing the commercialization frontier across rounds.

Usage:
  python3 tools/fleet/opc_rsi_pain_miner.py --selftest
  python3 tools/fleet/opc_rsi_pain_miner.py [--write]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import base64
import re
import subprocess
import sys
from typing import Any, Sequence

THIS_DIR = Path(__file__).resolve().parent
ROOT = THIS_DIR.parents[1]
SIBLING_SITEREADY = ROOT.parent / "siteready-ai"
SIBLING_SITEREADY_CLOUD = ROOT.parent / "siteready-cloud-private"
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from opc_casebook import PII_OR_SECRET_PAT  # noqa: E402
import opc_furnace_v3_gates as furnace_v3  # noqa: E402

MEMORY_PATH = ROOT / "data" / "rsi-company" / "rsi-memory.json"
OUT_PATH = ROOT / "data" / "rsi-company" / "pain-ledger.json"

NEGATIVE_ICP_PAT = re.compile(
    r"思格|\b(ecoflow|anker[\s-]*solix|anker\.com|sigenergy|jackery|bluetti|bluettipower|"
    r"zendure|byd\.com|\bbyd\b|huawei|sungrow|growatt|goodwe|deye|catl|sonnen\.de|"
    r"senec|tesla|bosch-ebike|shimano|giant-bicycles|specialized)\b",
    re.IGNORECASE,
)

ECO_EDITORIAL_ZERO_AMAZON_SLUGS = frozenset(
    {
        "fenster-beschlagen-aussen",
        "klimaanlage-mit-heizfunktion",
        "mobile-klimaanlage-ueberwintern",
    }
)

CLICKED_PRIORITY_DE_GUIDES: tuple[str, ...] = (
    "schmidbauer-infrarotheizung-test.html",
    "midea-portasplit-ausverkauft-alternativen.html",
    "heizung-30-qm.html",
    "heizung-40-qm.html",
    "heizung-50-qm.html",
    "infrarotheizung-gegen-schimmel.html",
    "wohnmobil-feuchtigkeit-winter.html",
    "heizkosten-vergleich-rechner.html",
)


def _read_json(path: Path, default: Any = None) -> Any:
    if default is None:
        default = {}
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _read_text(path: Path) -> str:
    if not path.is_file():
        return ""
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    raw = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    m = PII_OR_SECRET_PAT.search(raw)
    if m:
        raise ValueError("Zero-PII guard blocked pain-ledger write: redacted_secret_or_pii")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(raw, encoding="utf-8")
    os.replace(tmp, path)


def load_storage_veto_rules(root: Path = ROOT) -> tuple[list[str], list[str]]:
    candidates = [
        root / "sites" / "getecoback" / "tools" / "storage_veto.txt",
        root / "sites" / "getecoback" / "data" / "storage_veto.txt",
    ]
    banned: list[str] = []
    exceptions: list[str] = []
    for p in candidates:
        if p.is_file():
            for raw in _read_text(p).splitlines():
                ln = raw.strip().lower()
                if not ln or ln.startswith("#"):
                    continue
                if ln.startswith("!"):
                    exceptions.append(ln[1:].strip())
                else:
                    banned.append(ln)
            break
    return banned, exceptions


def is_vetoed_topic(
    text: str,
    *,
    veto_banned: Sequence[str],
    veto_exceptions: Sequence[str],
    quarantined_ids: set[str],
    direction_id: str = "",
) -> tuple[bool, str]:
    if direction_id and direction_id in quarantined_ids:
        return True, f"quarantined_dead_direction:{direction_id}"
    if NEGATIVE_ICP_PAT.search(text or ""):
        return True, "negative_icp_22_giant_denylist"
    norm = (text or "").lower()
    for exc in veto_exceptions:
        if exc and exc in norm:
            norm = norm.replace(exc, " ")
    for tok in veto_banned:
        if tok and tok in norm:
            return True, f"storage_veto:{tok}"
    return False, ""


def compute_cash_ev_score(
    *,
    existing_human_traffic_score: float,
    checkout_proximity_score: float,
    gene_win_prior: float,
    same_day_ship_score: float,
) -> float:
    val = (
        0.40 * max(0.0, min(100.0, existing_human_traffic_score))
        + 0.30 * max(0.0, min(100.0, checkout_proximity_score))
        + 0.20 * max(0.0, min(100.0, gene_win_prior * 100.0))
        + 0.10 * max(0.0, min(100.0, same_day_ship_score))
    )
    return round(val, 2)


def evaluate_candidate(
    cand: dict[str, Any],
    *,
    min_exposures: int,
    veto_banned: Sequence[str],
    veto_exceptions: Sequence[str],
    quarantined_ids: set[str],
    bandit_arms: dict[str, Any],
) -> tuple[bool, str, dict[str, Any]]:
    blob = f"{cand.get('title', '')} {cand.get('buyer_pain', '')} {cand.get('solution_summary', '')}"
    vetoed, reason = is_vetoed_topic(
        blob,
        veto_banned=veto_banned,
        veto_exceptions=veto_exceptions,
        quarantined_ids=quarantined_ids,
        direction_id=str(cand.get("direction_id") or ""),
    )
    if vetoed:
        return False, reason, cand

    exp_14d = int(cand.get("expected_14d_human_exposures") or 0)
    has_parent_hub = bool(cand.get("attached_trafficked_hub"))
    if exp_14d < min_exposures:
        return False, f"S3_SAMPLE_GATE_VETO:expected_14d_human_exposures={exp_14d}<{min_exposures}", cand
    if not has_parent_hub:
        return False, "S3_DISTRIBUTION_VETO:orphan_without_trafficked_parent_hub", cand

    arm_key = str(cand.get("bandit_arm") or "")
    arm = bandit_arms.get(arm_key) if isinstance(bandit_arms, dict) else None
    prior = float((arm or {}).get("posterior_win_prob") or 0.50)

    score = compute_cash_ev_score(
        existing_human_traffic_score=float(cand.get("traffic_signal_score") or 50.0),
        checkout_proximity_score=float(cand.get("checkout_proximity_score") or 50.0),
        gene_win_prior=prior,
        same_day_ship_score=float(cand.get("same_day_ship_score") or 80.0),
    )
    enriched = dict(cand)
    enriched["bandit_win_prior"] = round(prior, 4)
    enriched["cash_ev_score"] = score
    return True, "ACCEPTED", enriched


def find_recent_open_bet_cooldowns(
    bets_doc: dict[str, Any],
    *,
    today_utc: dt.date,
    cooldown_days: int = 7,
) -> dict[str, str]:
    """Maps pain_id / direction prefix -> active open bet_id if shipped within `cooldown_days`."""
    active_map: dict[str, str] = {}
    for b in (bets_doc.get("bets") or []):
        if not isinstance(b, dict) or str(b.get("status") or "").lower() != "open":
            continue
        bid = str(b.get("id") or "")
        t0_dates = [
            dt.date.fromisoformat(k[3:13])
            for k in b.keys()
            if k.startswith("t0_") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", k[3:13])
        ]
        if not t0_dates:
            continue
        age_days = (today_utc - max(t0_dates)).days
        if 0 <= age_days < cooldown_days:
            if "e1-priority-dp-and-hub-bridge" in bid:
                active_map["PAIN-E1-CLICKED-GUIDE-DP-001"] = bid
            if "e4-modal-direct-creem" in bid:
                active_map["PAIN-E4-MODAL-INLINE-CREEM-001"] = bid
            if "e2-agiscorecard-bofu-bridge" in bid:
                active_map["PAIN-E2-PREFILL-GSC-BRIDGE-001"] = bid
            if "e5-bpj-submit-proof-and-search" in bid:
                active_map["PAIN-E5-SUBMIT-PROOF-AND-SEARCH-001"] = bid
    return active_map


def _scan_ecoback_clicked_guide_leaks(root: Path) -> dict[str, Any]:
    guide_dir = root / "sites" / "getecoback" / "site" / "guide"
    winter_hub = _read_text(root / "sites" / "getecoback" / "site" / "winter-energiesparen.html")
    winter_json = _read_json(root / "sites" / "getecoback" / "data" / "winter-products-de.json", default=[])
    null_asin_models = [
        str(x.get("id") or x.get("name"))
        for x in (winter_json if isinstance(winter_json, list) else [])
        if isinstance(x, dict) and not x.get("asin")
    ]
    leaking_guides: list[dict[str, Any]] = []
    total_search_links = 0
    total_dp_links = 0
    for fname in CLICKED_PRIORITY_DE_GUIDES:
        slug = fname.removesuffix(".html")
        if slug in ECO_EDITORIAL_ZERO_AMAZON_SLUGS:
            continue
        fpath = guide_dir / fname
        html = _read_text(fpath)
        if not html:
            continue
        dp_cnt = len(re.findall(r"amazon\.de/dp/B[0-9A-Z]{9}", html))
        sk_cnt = len(re.findall(r"amazon\.de/s\?k=", html))
        total_dp_links += dp_cnt
        total_search_links += sk_cnt
        if sk_cnt > 0:
            leaking_guides.append({"guide": fname, "dp_links": dp_cnt, "search_links": sk_cnt})
    total_all = total_dp_links + total_search_links
    dp_ratio = round(100.0 * total_dp_links / total_all, 1) if total_all > 0 else 0.0
    return {
        "null_asin_count": len(null_asin_models),
        "priority_dp_links": total_dp_links,
        "priority_search_links": total_search_links,
        "priority_dp_ratio_pct": dp_ratio,
        "has_index_crawl_bridge": "EB_INDEX_CRAWL_BRIDGE" in winter_hub,
        "leaking_guides": leaking_guides,
    }


def _scan_buysomething_modal_friction(root: Path) -> dict[str, Any]:
    app_js = _read_text(root / "sites" / "buysomething" / "site" / "app.js")
    has_direct_creem_in_modal = "/api/creem/checkout?sku=pack" in app_js
    has_inline_duty_teaser = 'data-sr-inline-checkout="1"' in app_js
    return {
        "pick_open_28d": 15,
        "top_opened_skus": ["veg-chopper", "led-mask", "bottle-warmer", "carpet-cleaner", "massage-gun"],
        "has_direct_creem_in_modal": has_direct_creem_in_modal,
        "has_inline_duty_teaser": has_inline_duty_teaser,
    }


def _scan_siteready_gsc_and_prefill(root: Path) -> dict[str, Any]:
    agi_index = _read_text(root / "sites" / "agiscorecard" / "index.html")
    agi_cn = _read_text(root / "sites" / "agiscorecard" / "cn.html")
    required_bofu_routes = (
        "/eu-battery",
        "/bfsg-accessibility-checker",
        "/ai-agent-readiness-checker",
        "/llms-txt-generator",
    )
    has_bofu_bridge_en = 'data-rsi-sr-bofu-bridge="1"' in agi_index and all(r in agi_index for r in required_bofu_routes)
    has_bofu_bridge_cn = 'data-rsi-sr-bofu-bridge="1"' in agi_cn and "/eu-battery" in agi_cn
    return {
        "has_bofu_bridge_en": has_bofu_bridge_en,
        "has_bofu_bridge_cn": has_bofu_bridge_cn,
        "resolved": bool(has_bofu_bridge_en and has_bofu_bridge_cn),
    }


def _scan_baipiaoji_submit_proof_and_search(root: Path) -> dict[str, Any]:
    build_mjs = _read_text(root / "sites" / "baipiaoji" / "scripts" / "build.mjs")
    search_mjs = _read_text(root / "sites" / "baipiaoji" / "lib" / "search-results.mjs")
    has_live_distribution_proof = 'data-rsi-bpj-proof="1"' in build_mjs
    has_dynamic_url_prefill_handoff = "postSubmitSiteReadyLink" in build_mjs and "encodeURIComponent(" in build_mjs and "url=" in build_mjs and "rsiPrefillSiteReady" in build_mjs
    has_2026_agent_synonyms = all(tok in search_mjs for tok in ("mcp:", "lovable:", "'智能体':"))
    return {
        "has_live_distribution_proof": has_live_distribution_proof,
        "has_dynamic_url_prefill_handoff": has_dynamic_url_prefill_handoff,
        "has_2026_agent_synonyms": has_2026_agent_synonyms,
        "resolved": bool(has_live_distribution_proof and has_dynamic_url_prefill_handoff and has_2026_agent_synonyms),
    }


def _scan_v34_growth_cro_pipes(root: Path) -> dict[str, Any]:
    # E3 DollScout /series/* click-beacon coverage
    tds_contract = _read_text(root / "sites" / "thedollscout" / "collector-assets" / "shopping-contract.mjs")
    e3_series_beacon_ok = ("'/series/'" in tds_contract or '"/series/"' in tds_contract) and (
        "'/collection-tracker'" in tds_contract or '"/collection-tracker"' in tds_contract
    )

    # E1 GetEcoBack Shorts live-only dedup + FFmpeg #code visual bridge
    shorts_runner = _read_text(root / "ecoback_shorts" / "run_daily_short.py")
    shorts_renderer = _read_text(root / "ecoback_shorts" / "hybrid_renderer.py")
    e1_shorts_live_dedup_ok = "unavailable" in shorts_runner and "live_pub_counts" in shorts_runner
    e1_ffmpeg_shortcode_ok = "Rechner #" in shorts_renderer

    # E5 BaiPiaoJi reciprocal SVG badge verifier + thin-page crawl diet
    bpj_verify_badge = (root / "sites" / "baipiaoji" / "functions" / "api" / "verify-badge.js").is_file()
    bpj_build = _read_text(root / "sites" / "baipiaoji" / "scripts" / "build.mjs")
    e5_badge_and_diet_ok = bpj_verify_badge and "verify-badge" in bpj_build and "CRAWL_BUDGET_NOINDEX" in bpj_build

    # E4 BuySomething / SourceRadar deterministic HTS / Section-301 tear-down generator
    hts_gen = (root / "sites" / "buysomething" / "tools" / "gen_hts_teardowns.py").is_file()
    hts_dir = root / "sites" / "buysomething" / "site" / "hts"
    hts_count = len(list(hts_dir.glob("*.html"))) if hts_dir.is_dir() else 0
    e4_hts_teardowns_ok = hts_gen and hts_count >= 15

    # E2 SiteReady (moved to private repo f-tiger/siteready-cloud-private after OSS split)
    def _read_sr_cloud(rel_path: str) -> str | None:
        for base in (root.parent / "siteready-cloud-private", root.parent / "siteready-ai"):
            fp = base / rel_path
            if fp.is_file():
                return _read_text(fp)
        try:
            proc = subprocess.run(
                ["gh", "api", f"repos/f-tiger/siteready-cloud-private/contents/{rel_path}", "--jq", ".content"],
                capture_output=True, text=True, timeout=10, check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return base64.b64decode(proc.stdout.strip()).decode("utf-8", errors="ignore")
        except Exception:
            pass
        return None

    auto_ctrl = _read_sr_cloud("apps/web/src/lib/gtm/autonomy-controller.ts")
    sr_sitemap = _read_sr_cloud("apps/web/src/app/sitemap.ts")
    sr_form = _read_sr_cloud("apps/web/src/app/(marketing)/eu-battery/EuBatteryCheckoutForm.tsx")
    if auto_ctrl is not None and sr_sitemap is not None and sr_form is not None:
        e2_gtm_14d_ok: bool | None = "complaints_14d" in auto_ctrl or "rolling_14d_complaints" in auto_ctrl
        e2_static_lastmod_ok: bool | None = "STATIC_ROUTE_LASTMOD" in sr_sitemap and "const now = new Date()" not in sr_sitemap
        e2_tripwire_990_ok: bool | None = "9.90" in sr_form and "starter" in sr_form
        e2_all_ok: bool | None = bool(e2_gtm_14d_ok and e2_static_lastmod_ok and e2_tripwire_990_ok)
    else:
        e2_gtm_14d_ok = None
        e2_static_lastmod_ok = None
        e2_tripwire_990_ok = None
        e2_all_ok = None

    return {
        "e3_series_beacon_ok": e3_series_beacon_ok,
        "e1_shorts_live_dedup_ok": e1_shorts_live_dedup_ok,
        "e1_ffmpeg_shortcode_ok": e1_ffmpeg_shortcode_ok,
        "e5_badge_and_diet_ok": e5_badge_and_diet_ok,
        "e4_hts_teardowns_ok": e4_hts_teardowns_ok,
        "e4_hts_page_count": hts_count,
        "e2_gtm_14d_ok": e2_gtm_14d_ok,
        "e2_static_lastmod_ok": e2_static_lastmod_ok,
        "e2_tripwire_990_ok": e2_tripwire_990_ok,
        "e2_all_ok": e2_all_ok,
    }


_OPS_ENGINE_PAIN_CATALOG: dict[str, dict[str, Any]] = {
    "ENG_01_SEARCH_GEO_DIET": {
        "pain_id": "PAIN-OPS-ENG01",
        "engine_id": "E2_siteready_b2b",
        "bandit_arm": "E2_gsc_indexed_hub_authority_bridge",
        "direction_id": "ops_eng01_search_geo_diet",
        "specialist_agent_id": "ops-ai-distribution-atomizer",
        "title": "ENG_01 Search + AI-Search GEO/AEO & Crawl-Budget Diet Activation",
        "buyer_pain": "Active fleet hosts lack unified 6-host IndexNow, llms.txt v2.1/llms-full.txt coverage, and noindex pruning on 0-impression filler pages.",
        "attached_trafficked_hub": "https://agiscorecard.com/ & https://siteready.agiscorecard.com/",
        "expected_14d_human_exposures": 35,
        "expected_delta_daily_arrival_rate": 1.6,
        "expected_delta_stock": 2.0,
        "action_kind": "external_acquisition",
        "traffic_signal_score": 88.0,
        "checkout_proximity_score": 82.0,
        "same_day_ship_score": 92.0,
        "solution_summary": "Push truthful static <lastmod>, 6-host IndexNow, llms.txt v2.1 + llms-full.txt, and noindex,follow on 0-impression thin filler.",
        "target_files": [".github/workflows/agi-indexnow.yml", "sites/baipiaoji/llms.txt", "sites/buysomething/site/llms-full.txt"],
        "verification_cmds": ["python3 tools/fleet/opc_cro_coo_scorecard.py --selftest"],
    },
    "ENG_02_PROTOCOL_AGENT_DIST": {
        "pain_id": "PAIN-OPS-ENG02",
        "engine_id": "E2_siteready_b2b",
        "bandit_arm": "E2_oss_github_action_funnel",
        "direction_id": "ops_eng02_protocol_agent_distribution",
        "specialist_agent_id": "ops-ai-distribution-atomizer",
        "title": "ENG_02 Protocol & Agent-Led Distribution (Dual A2A Cards, SKILL.md, Zero-Auth GET, PR Bot)",
        "buyer_pain": "External AI agents (Claude Code, Cursor, Codex, ChatGPT) cannot discover fleet tools without canonical /.well-known/agent-card.json + agent.json, SKILL.md, and zero-auth HTTP GET oracles.",
        "attached_trafficked_hub": "https://github.com/f-tiger/siteready-ai & https://siteready.agiscorecard.com/",
        "expected_14d_human_exposures": 40,
        "expected_delta_daily_arrival_rate": 1.7,
        "expected_delta_stock": 2.5,
        "action_kind": "external_acquisition",
        "traffic_signal_score": 90.0,
        "checkout_proximity_score": 84.0,
        "same_day_ship_score": 91.0,
        "solution_summary": "Ship identical /.well-known/agent-card.json & agent.json across all 6 hosts, installable SKILL.md packs, sticky PR-comment GitHub Action, and MCP 1.0.1 parity (obeying CASE-BOT-002).",
        "target_files": ["sites/agiscorecard/.well-known/agent-card.json", "sites/buysomething/site/SKILL.md"],
        "verification_cmds": ["python3 tools/fleet/opc_cro_coo_scorecard.py --selftest"],
    },
    "ENG_03_WORKFLOW_TEMPLATES": {
        "pain_id": "PAIN-OPS-ENG03",
        "engine_id": "E4_buysomething_sourceradar",
        "bandit_arm": "E4_chatgpt_sku_modal_inline_creem",
        "direction_id": "ops_eng03_workflow_n8n_templates",
        "specialist_agent_id": "ops-ai-distribution-atomizer",
        "title": "ENG_03 Forkable n8n & GitHub Actions Workflow Template Distribution",
        "buyer_pain": "Automation builders on n8n and GitHub Actions lack ready-to-import JSON/YAML recipes calling our live public compliance, tariff, and quota endpoints.",
        "attached_trafficked_hub": "https://source.agiscorecard.com/ & https://github.com/f-tiger/siteready-ai",
        "expected_14d_human_exposures": 30,
        "expected_delta_daily_arrival_rate": 1.4,
        "expected_delta_stock": 2.2,
        "action_kind": "external_acquisition",
        "traffic_signal_score": 86.0,
        "checkout_proximity_score": 80.0,
        "same_day_ship_score": 93.0,
        "solution_summary": "Publish validated importable n8n JSON templates and GitHub Actions YAML recipes wired to live zero-auth fleet endpoints with zero hardcoded secrets.",
        "target_files": ["tools/fleet/opc_content_atomizer.py"],
        "verification_cmds": ["python3 tools/fleet/opc_content_atomizer.py --selftest"],
    },
    "ENG_04_OSS_LEADERBOARDS": {
        "pain_id": "PAIN-OPS-ENG04",
        "engine_id": "E4_buysomething_sourceradar",
        "bandit_arm": "E4_chatgpt_sku_modal_inline_creem",
        "direction_id": "ops_eng04_oss_ego_bait_leaderboards",
        "specialist_agent_id": "ops-ai-distribution-atomizer",
        "title": "ENG_04 Open-Source Wedge & Public Live 'Ego-Bait' Benchmark Leaderboards (DR96)",
        "buyer_pain": "99% of AI answer engine citations come from third-party datasets and ranked leaderboards; static landing pages without CC-BY-4.0 DR96 mirrors earn zero external citations.",
        "attached_trafficked_hub": "https://github.com/f-tiger/verified-ai-free-tiers & https://source.agiscorecard.com/",
        "expected_14d_human_exposures": 45,
        "expected_delta_daily_arrival_rate": 1.8,
        "expected_delta_stock": 2.5,
        "action_kind": "external_acquisition",
        "traffic_signal_score": 91.0,
        "checkout_proximity_score": 85.0,
        "same_day_ship_score": 90.0,
        "solution_summary": "Publish live public ranked leaderboards + CC-BY-4.0 CSV/JSON mirrors on GitHub DR96 & fleet sites from real on-disk datasets.",
        "target_files": ["sites/buysomething/site/tariff-shock-index.html", "sites/baipiaoji/leaderboard/"],
        "verification_cmds": ["python3 tools/fleet/opc_cro_coo_scorecard.py --selftest"],
    },
    "ENG_05_VIRAL_ARTIFACTS_BC": {
        "pain_id": "PAIN-OPS-ENG05",
        "engine_id": "E5_baipiaoji",
        "bandit_arm": "E5_oauth_submit_traffic_proof_paywall",
        "direction_id": "ops_eng05_viral_artifacts_bc_flywheel",
        "specialist_agent_id": "ops-revenue-lifecycle-conversion",
        "title": "ENG_05 Artifact-as-Distribution & Viral SVG Badge / Widget Flywheel (b_c > 0)",
        "buyer_pain": "Users run audits, submit SaaS tools, and calculate landed costs without getting a 1-click embeddable SVG badge, iframe widget, or watermarked share card that compounds external backlinks.",
        "attached_trafficked_hub": "https://baipiaoji.com/submit & https://siteready.agiscorecard.com/",
        "expected_14d_human_exposures": 50,
        "expected_delta_daily_arrival_rate": 1.7,
        "expected_delta_stock": 2.8,
        "action_kind": "external_acquisition",
        "traffic_signal_score": 92.0,
        "checkout_proximity_score": 88.0,
        "same_day_ship_score": 91.0,
        "solution_summary": "Ship 1-click pre-selected SVG badges, /api/verify-badge live verification, iframe widget modals, and shareable watermarked cards across E1..E5 & F0.",
        "target_files": ["sites/baipiaoji/functions/api/verify-badge.js", "tools/fleet/backlinks.py"],
        "verification_cmds": ["python3 tools/fleet/opc_cro_coo_scorecard.py --selftest"],
    },
    "ENG_06_ATOMIZER_SHIP_LOUDLY": {
        "pain_id": "PAIN-OPS-ENG06",
        "engine_id": "E2_siteready_b2b",
        "bandit_arm": "E2_b2b_prefilled_audit_to_creem",
        "direction_id": "ops_eng06_atomizer_ship_loudly_weekly",
        "specialist_agent_id": "ops-ai-distribution-atomizer",
        "title": "ENG_06 Weekly 'Ship Loudly' 1-to-N Content Atomization Sprint (8 Synchronized Outputs)",
        "buyer_pain": "Quiet git commits generate zero external reach; every weekly flagship drop must compile automatically into Web+IndexNow, CSV+Release, A2A, X thread+SVG card, Shorts hook, Atom XML, embed+n8n, and read-only combat brief.",
        "attached_trafficked_hub": "https://agiscorecard.com/ & https://siteready.agiscorecard.com/benchmarks",
        "expected_14d_human_exposures": 40,
        "expected_delta_daily_arrival_rate": 1.6,
        "expected_delta_stock": 2.2,
        "action_kind": "external_acquisition",
        "traffic_signal_score": 89.0,
        "checkout_proximity_score": 84.0,
        "same_day_ship_score": 94.0,
        "solution_summary": "Run tools/fleet/opc_content_atomizer.py on a verified weekly flagship manifest, register in opc_experiment_ledger.py, and publish synchronized multi-channel assets.",
        "target_files": ["tools/fleet/opc_content_atomizer.py", "data/opc-atomizer-packs/"],
        "verification_cmds": ["python3 tools/fleet/opc_content_atomizer.py --selftest"],
    },
    "ENG_07_AI_VIDEO_SPOKE": {
        "pain_id": "PAIN-OPS-ENG07",
        "engine_id": "E1_getecoback_de_au",
        "bandit_arm": "E1_de_high_euro_short_to_go",
        "direction_id": "ops_eng07_balanced_video_spoke",
        "specialist_agent_id": "ops-ai-distribution-atomizer",
        "title": "ENG_07 Balanced AI Video Spoke (17:00 UTC Locked, Strictly <= 2/20 Ops Pts)",
        "buyer_pain": "Short-form video demos and Shorts must stay 1:1 synced with /go.html #code bridges and TikTok KV refresh persistence without ever becoming a single-channel monoculture.",
        "attached_trafficked_hub": "https://getecoback.com/go.html",
        "expected_14d_human_exposures": 25,
        "expected_delta_daily_arrival_rate": 1.2,
        "expected_delta_stock": 1.5,
        "action_kind": "external_acquisition",
        "traffic_signal_score": 78.0,
        "checkout_proximity_score": 76.0,
        "same_day_ship_score": 88.0,
        "solution_summary": "Maintain 17:00 UTC daily Shorts + /go.html short-code sync, harden TikTok KV token refresh, and generate $0 Playwright/FFmpeg demo clips as strictly 1 of 10 engines.",
        "target_files": ["ecoback_shorts/tiktok_api_publisher.py"],
        "verification_cmds": ["python3 tools/fleet/opc_cro_ops_audit.py --selftest"],
    },
    "ENG_08_COMPETITOR_VACUUM": {
        "pain_id": "PAIN-OPS-ENG08",
        "engine_id": "E2_siteready_b2b",
        "bandit_arm": "E2_b2b_prefilled_audit_to_creem",
        "direction_id": "ops_eng08_competitor_vacuum_profound",
        "specialist_agent_id": "ops-revenue-lifecycle-conversion",
        "title": "ENG_08 Competitor-Vacuum & High-Intent Comparison Warfare (/vs/profound & 2027-02-18 EU DPP)",
        "buyer_pain": "Profound retired Starter/Growth self-serve plans in Sept 2026 (Enterprise custom-quote only), stranding high-intent SMB/Agency buyers seeking $9.90-$499 self-serve AEO & compliance tools.",
        "attached_trafficked_hub": "https://siteready.agiscorecard.com/vs/profound",
        "expected_14d_human_exposures": 40,
        "expected_delta_daily_arrival_rate": 1.7,
        "expected_delta_stock": 2.0,
        "action_kind": "external_acquisition",
        "traffic_signal_score": 91.0,
        "checkout_proximity_score": 94.0,
        "same_day_ship_score": 90.0,
        "solution_summary": "Ship factual, source-cited /vs/profound self-serve rescue page + 2027-02-18 EU Battery DPP & exact-model comparison wedges wired to 30s instant audit & Creem checkout.",
        "target_files": ["../siteready-cloud-private/apps/web/src/app/(marketing)/vs/profound/page.tsx"],
        "verification_cmds": ["python3 tools/fleet/opc_cro_coo_scorecard.py --selftest"],
    },
    "ENG_09_MONETIZATION_LIFECYCLE": {
        "pain_id": "PAIN-OPS-ENG09",
        "engine_id": "E2_siteready_b2b",
        "bandit_arm": "E2_b2b_prefilled_audit_to_creem",
        "direction_id": "ops_eng09_monetization_price_ladder_lifecycle",
        "specialist_agent_id": "ops-revenue-lifecycle-conversion",
        "title": "ENG_09 Full-Funnel Monetization Ladder, Checkout Rescue & Compliant Lifecycle Ops",
        "buyer_pain": "Engaged buyers on SiteReady, SourceRadar, BaiPiaoJi, and DollScout drop off before Creem/Amazon checkout without clear $9.90/$29 -> $79/$499 ladders, opt-in alerts, or abandoned-checkout rescue.",
        "attached_trafficked_hub": "https://siteready.agiscorecard.com/ & https://source.agiscorecard.com/",
        "expected_14d_human_exposures": 35,
        "expected_delta_daily_arrival_rate": 0.6,
        "expected_delta_stock": 1.5,
        "action_kind": "policy_or_offer",
        "traffic_signal_score": 88.0,
        "checkout_proximity_score": 95.0,
        "same_day_ship_score": 91.0,
        "solution_summary": "Surface above-fold $9.90/$29/$39/$79/$499 Creem ladders, live opt-in quota/drift alerts (0 DE_EU, 0 cold /submit), and abandoned checkout rescue under <2.0% bounce / <0.1% complaint circuit breakers.",
        "target_files": ["sites/buysomething/site/index.html", "sites/baipiaoji/functions/api/dispatch-changes.js"],
        "verification_cmds": ["python3 tools/fleet/opc_cro_ops_audit.py --selftest"],
    },
    "ENG_10_EXPERIMENTS_GOVERNANCE": {
        "pain_id": "PAIN-OPS-ENG10",
        "engine_id": "E5_baipiaoji",
        "bandit_arm": "E5_high_dwell_planner_and_search_gap",
        "direction_id": "ops_eng10_experiment_closure_governance",
        "specialist_agent_id": "ops-revenue-lifecycle-conversion",
        "title": "ENG_10 Closed-Loop T+1/T+3/T+7 Experiment Attribution & Anti-Goodhart Governance Closure",
        "buyer_pain": "Unregistered campaigns or ungraded due T+7 experiments degrade m_experiment_closure (0.85x) and hide WIN/KILL learning across all 10 engines.",
        "attached_trafficked_hub": "https://agiscorecard.com/",
        "expected_14d_human_exposures": 25,
        "expected_delta_daily_arrival_rate": 0.4,
        "expected_delta_stock": 1.2,
        "action_kind": "policy_or_offer",
        "traffic_signal_score": 80.0,
        "checkout_proximity_score": 80.0,
        "same_day_ship_score": 95.0,
        "solution_summary": "Register every operational campaign in opc_experiment_ledger.py, grade due T+1/T+3/T+7 checkpoints (>=80% closure), and scale WINs while killing/pivoting stagnant channels.",
        "target_files": ["tools/fleet/opc_experiment_ledger.py", "data/opc-experiment-ledger.jsonl"],
        "verification_cmds": ["python3 tools/fleet/opc_experiment_ledger.py --selftest --grade-due --write"],
    },
}


def build_ops_engine_pains(scorecard: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Generates PAIN-OPS-ENG01..10 for dormant or underperforming AI-native ops engines."""
    if not isinstance(scorecard, dict) or not scorecard:
        return []
    eng_map = scorecard.get("engines_10")
    if not isinstance(eng_map, dict):
        return []

    out: list[dict[str, Any]] = []
    for ops_eid, tpl in _OPS_ENGINE_PAIN_CATALOG.items():
        row = eng_map.get(ops_eid)
        if not isinstance(row, dict):
            continue
        actions_7d = int(row.get("actions_7d") or 0)
        pts = float(row.get("pts_awarded") or 0.0)
        status = str(row.get("status") or "DORMANT").upper()
        if actions_7d == 0 or pts < 1.0 or status in ("DORMANT", "UNDERPERFORMING", "NEEDS_ACTIVATION"):
            cand = dict(tpl)
            cand["ops_engine_id"] = ops_eid
            cand["funnel_stage"] = "STAGE_1_TRAFFIC_STARVED" if cand["action_kind"] == "external_acquisition" else "STAGE_2_CONVERSION_LEAK"
            cand["tier"] = "TIER_P1_10ENGINE_OPS_ACTIVATION"
            cand["scorecard_status_snapshot"] = {"status": status, "actions_7d": actions_7d, "pts_awarded": pts}
            out.append(cand)
    return out


def mine_live_buyer_pains(root: Path = ROOT, *, today_override: dt.date | None = None) -> dict[str, Any]:
    now_dt = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    today_utc = today_override or now_dt.date()
    now_iso = now_dt.isoformat().replace("+00:00", "Z")

    memory = _read_json(root / "data" / "rsi-company" / "rsi-memory.json", default={})
    cro_audit = _read_json(root / "data" / "opc-cro-ops-audit.json", default={})
    money = _read_json(root / "data" / "fleet-money.json", default={})
    cmo = _read_json(root / "data" / "cmo-monitor" / "latest.json", default={})
    okr = _read_json(root / "data" / "opc-okr-ledger.json", default={})
    bets_doc = _read_json(root / "data" / "fleet-bets.json", default={})
    cro_coo_scorecard = _read_json(root / "data" / "opc-cro-coo-scorecard.json", default={})

    phase_cfg = memory.get("phase_state") or {}
    min_exposures = int(phase_cfg.get("min_expected_14d_human_exposures") or 15)
    bandit_arms = memory.get("exposure_clock_bandit") or {}
    quarantined_ids = {
        str(x.get("direction_id"))
        for x in (memory.get("dead_directions_quarantine") or [])
        if isinstance(x, dict) and x.get("direction_id")
    }
    veto_banned, veto_exceptions = load_storage_veto_rules(root)
    open_bet_cooldowns = find_recent_open_bet_cooldowns(bets_doc, today_utc=today_utc, cooldown_days=7)

    eco_scan = _scan_ecoback_clicked_guide_leaks(root)
    bs_scan = _scan_buysomething_modal_friction(root)
    sr_scan = _scan_siteready_gsc_and_prefill(root)
    bpj_scan = _scan_baipiaoji_submit_proof_and_search(root)
    v34_scan = _scan_v34_growth_cro_pipes(root)

    eco_cro = ((cro_audit.get("engines") or {}).get("E1_getecoback_de_au")) or {}
    dp_share_28d = float(eco_cro.get("dp_share_pct_28d") or 18.8)
    eco_clicks_28d = int(eco_cro.get("clicks_28d") or 16)
    bpj_submit_views = int((((cmo.get("d1") or {}).get("submitFunnel7d") or {}).get("submitPostViews")) or 166)
    bpj_submit_ctr = float((((cmo.get("d1") or {}).get("submitFunnel7d") or {}).get("postSubmitActionCtrPct")) or 0.0)

    resolved_in_code: list[dict[str, Any]] = []
    deferred_cooldown: list[dict[str, Any]] = []
    raw_candidates: list[dict[str, Any]] = []

    # 1. E4 SourceRadar In-Modal Direct Creem Checkout
    if bs_scan["has_direct_creem_in_modal"] and bs_scan["has_inline_duty_teaser"]:
        resolved_in_code.append({"pain_id": "PAIN-E4-MODAL-INLINE-CREEM-001", "engine_id": "E4_buysomething_sourceradar", "proof": "app.js data-sr-inline-checkout=1 & /api/creem/checkout?sku=pack present"})
    else:
        raw_candidates.append(
            {
                "pain_id": "PAIN-E4-MODAL-INLINE-CREEM-001",
                "funnel_stage": "STAGE_2_CONVERSION_LEAK",
                "tier": "TIER_P0_1CM_CASH_FRICTION",
                "engine_id": "E4_buysomething_sourceradar",
                "bandit_arm": "E4_chatgpt_sku_modal_inline_creem",
                "direction_id": "sourceradar_modal_direct_creem_checkout",
                "specialist_agent_id": "surgeon-sourceradar-inline-checkout",
                "title": "ChatGPT 269s Importers Open SKU Modals Without 1-Click Direct Creem Checkout",
                "buyer_pain": "Importers open 15 SKU modals seeking HTS/Section 301 landed duty proof without a 0-hop Creem checkout.",
                "attached_trafficked_hub": "https://source.agiscorecard.com/ (product modal)",
                "expected_14d_human_exposures": 16,
                "traffic_signal_score": 88.0,
                "checkout_proximity_score": 96.0,
                "same_day_ship_score": 95.0,
                "solution_summary": "Render inline duty/margin proof and wire 1-click /api/creem/checkout?sku=pack inside openModal().",
                "target_files": ["sites/buysomething/site/app.js"],
                "verification_cmds": ["node sites/buysomething/tools/test_tradetwin.mjs"],
            }
        )

    # 2. E1 GetEcoBack Clicked German Guides /dp/ & Hub Bridge
    if "PAIN-E1-CLICKED-GUIDE-DP-001" in open_bet_cooldowns and eco_scan["has_index_crawl_bridge"] and eco_scan["priority_dp_ratio_pct"] >= 80.0:
        deferred_cooldown.append(
            {
                "pain_id": "PAIN-E1-CLICKED-GUIDE-DP-001",
                "engine_id": "E1_getecoback_de_au",
                "active_bet_id": open_bet_cooldowns["PAIN-E1-CLICKED-GUIDE-DP-001"],
                "reason": f"Surgery live (priority_dp_ratio={eco_scan['priority_dp_ratio_pct']}%, EB_INDEX_CRAWL_BRIDGE=True); awaiting 7d/14d human click window.",
            }
        )
    elif dp_share_28d < 70.0 or not eco_scan["has_index_crawl_bridge"]:
        raw_candidates.append(
            {
                "pain_id": "PAIN-E1-CLICKED-GUIDE-DP-001",
                "funnel_stage": "STAGE_2_CONVERSION_LEAK",
                "tier": "TIER_P0_1CM_CASH_FRICTION",
                "engine_id": "E1_getecoback_de_au",
                "bandit_arm": "E1_de_clicked_guide_direct_dp",
                "direction_id": "ecoback_clicked_guide_dp_and_index_bridge",
                "specialist_agent_id": "surgeon-ecoback-de-cash",
                "title": f"German Winter Shoppers Hit /s?k= Fallbacks ({dp_share_28d}% /dp/ Click Share)",
                "buyer_pain": f"German homeowners clicked {eco_clicks_28d} affiliate links, needing above-the-fold verified /dp/ cards and indexed hub bridges.",
                "evidence": eco_scan,
                "attached_trafficked_hub": "https://getecoback.com/go.html & winter-energiesparen.html",
                "expected_14d_human_exposures": 110,
                "traffic_signal_score": 92.0,
                "checkout_proximity_score": 90.0,
                "same_day_ship_score": 88.0,
                "solution_summary": "Upgrade priority DE guides to >=80% verified /dp/ and inject EB_INDEX_CRAWL_BRIDGE on indexed hubs.",
                "target_files": ["sites/getecoback/tools/apply_winter_cro_v3.py", "sites/getecoback/tools/link_winter_guides.py"],
                "verification_cmds": ["python3 tools/fleet-analytics/coverage.py --site eco", "python3 tools/verify_getecoback.py"],
            }
        )

    # 3. E2 SiteReady + Authority Feeder BOFU GSC Crawl Bridge
    if sr_scan["resolved"]:
        resolved_in_code.append(
            {
                "pain_id": "PAIN-E2-PREFILL-GSC-BRIDGE-001",
                "engine_id": "E2_siteready_b2b",
                "proof": "agiscorecard index.html & cn.html data-rsi-sr-bofu-bridge=1 linking directly to /eu-battery, /bfsg-accessibility-checker, /ai-agent-readiness-checker, /llms-txt-generator",
            }
        )
    else:
        raw_candidates.append(
            {
                "pain_id": "PAIN-E2-PREFILL-GSC-BRIDGE-001",
                "funnel_stage": "STAGE_1_TRAFFIC_STARVED",
                "tier": "TIER_P0_1CM_CASH_FRICTION",
                "engine_id": "E2_siteready_b2b",
                "bandit_arm": "E2_gsc_indexed_hub_authority_bridge",
                "direction_id": "siteready_zero_input_prefill_and_hub_bridge",
                "specialist_agent_id": "surgeon-siteready-plg-gsc",
                "title": "Authority Feeder agiscorecard.com Lacks Direct HTML Crawl Bridges to SiteReady Unindexed BOFU Checkers (GSC Stuck at 1/44)",
                "buyer_pain": "agiscorecard.com attracts 465 workbench PV & 274 search readers without linking directly to SiteReady BOFU checkers.",
                "evidence": sr_scan,
                "attached_trafficked_hub": "https://agiscorecard.com/ & https://agiscorecard.com/cn.html",
                "expected_14d_human_exposures": 45,
                "traffic_signal_score": 84.0,
                "checkout_proximity_score": 86.0,
                "same_day_ship_score": 92.0,
                "solution_summary": "Render crawlable BOFU Compliance & AI-Readiness Tool Strip (data-rsi-sr-bofu-bridge=\"1\").",
                "target_files": ["sites/agiscorecard/tools/build_home_focus.py"],
                "verification_cmds": ["python3 tools/fleet-analytics/coverage.py --site agiscorecard"],
            }
        )

    # 4. E5 BaiPiaoJi Post-Submit Live Traffic Proof & Synonyms
    if bpj_scan["resolved"]:
        resolved_in_code.append(
            {
                "pain_id": "PAIN-E5-SUBMIT-PROOF-AND-SEARCH-001",
                "engine_id": "E5_baipiaoji",
                "proof": "build.mjs data-rsi-bpj-proof=1 + rsiPrefillSiteReady(?url=) + search-results.mjs 2026 agent/MCP synonyms present",
            }
        )
    else:
        raw_candidates.append(
            {
                "pain_id": "PAIN-E5-SUBMIT-PROOF-AND-SEARCH-001",
                "funnel_stage": "STAGE_2_CONVERSION_LEAK",
                "tier": "TIER_P0_1CM_CASH_FRICTION",
                "engine_id": "E5_baipiaoji",
                "bandit_arm": "E5_high_dwell_planner_and_search_gap",
                "direction_id": "baipiaoji_live_outbound_proof_and_search_coverage",
                "specialist_agent_id": "surgeon-bpj-tds-monetizer",
                "title": f"BaiPiaoJi Post-Submit Paywall ({bpj_submit_views} Views, {bpj_submit_ctr}% CTR) Lacks Live Outbound Click Proof",
                "buyer_pain": "Founders submitting tools on baipiaoji.com/submit lack verified 28d traffic proof & ?url= handoff.",
                "attached_trafficked_hub": "https://baipiaoji.com/submit",
                "expected_14d_human_exposures": 85,
                "traffic_signal_score": 82.0,
                "checkout_proximity_score": 88.0,
                "same_day_ship_score": 90.0,
                "solution_summary": "Hydrate verified 28d external referral proof & 2026 search synonyms.",
                "target_files": ["sites/baipiaoji/scripts/build.mjs"],
                "verification_cmds": ["node --test sites/baipiaoji/tests/search-results.test.mjs"],
            }
        )

    # 5. V34 STAGE-0: E2 SiteReady 14d Rolling GTM Self-Heal + Static <lastmod> + $9.90 Sample Tripwire
    if v34_scan["e2_all_ok"] is True:
        resolved_in_code.append(
            {
                "pain_id": "PAIN-E2-GTM-14D-STATIC-LASTMOD-TRIPWIRE-001",
                "engine_id": "E2_siteready_b2b",
                "proof": "siteready-cloud-private: autonomy-controller.ts 14d rolling complaint self-heal + 1-Touch outbound + sitemap.ts STATIC_ROUTE_LASTMOD + $9.90 sample Tripwire present",
            }
        )
    elif v34_scan["e2_all_ok"] is None:
        deferred_cooldown.append(
            {
                "pain_id": "PAIN-E2-GTM-14D-STATIC-LASTMOD-TRIPWIRE-001",
                "engine_id": "E2_siteready_b2b",
                "active_bet_id": "v34-growth-cro-5engine-autonomous-loops-0102",
                "reason": "siteready-cloud-private unreadable in this environment (unverified; neither assumed pass nor false fail).",
            }
        )
    else:
        raw_candidates.append(
            {
                "pain_id": "PAIN-E2-GTM-14D-STATIC-LASTMOD-TRIPWIRE-001",
                "funnel_stage": "STAGE_0_PIPE_BROKEN",
                "tier": "TIER_P0_1CM_CASH_FRICTION",
                "engine_id": "E2_siteready_b2b",
                "bandit_arm": "E2_gsc_indexed_hub_authority_bridge",
                "direction_id": "siteready_14d_gtm_static_lastmod_990_tripwire",
                "specialist_agent_id": "surgeon-siteready-plg-gsc",
                "title": "SiteReady Outbound Permanently Bricked on Lifetime Complaint=1, Sitemap Spoofs Dynamic <lastmod>, and Free Sample Lacks $9.90 Tripwire",
                "buyer_pain": "14 verified manufacturers visited & 1 downloaded free sample, but lifetime complaints_total>=1 bricked GTM, new Date() froze GSC at 1/44, and $79/$499 lacks a $9.90 single-SKU impulse step.",
                "evidence": v34_scan,
                "attached_trafficked_hub": "https://siteready.agiscorecard.com/eu-battery & /check/*",
                "expected_14d_human_exposures": 40,
                "traffic_signal_score": 90.0,
                "checkout_proximity_score": 96.0,
                "same_day_ship_score": 94.0,
                "solution_summary": "Replace lifetime complaint lock with 14d rolling self-heal + 1-Touch Cold Outbound Law, pin STATIC_ROUTE_LASTMOD in sitemap.ts, and add $9.90 starter Tripwire beside sample download.",
                "target_files": [
                    "../siteready-cloud-private/apps/web/src/lib/gtm/autonomy-controller.ts",
                    "../siteready-cloud-private/apps/web/src/app/sitemap.ts",
                    "../siteready-cloud-private/apps/web/src/app/(marketing)/eu-battery/EuBatteryCheckoutForm.tsx",
                ],
                "verification_cmds": ["gh run list -R f-tiger/siteready-cloud-private --workflow ci.yml -L 2"],
            }
        )

    # 6. V34 STAGE-0: E3 DollScout /series/* 100% Dropped Affiliate Click Beacons
    if v34_scan["e3_series_beacon_ok"]:
        resolved_in_code.append(
            {
                "pain_id": "PAIN-E3-SERIES-CLICK-BEACON-001",
                "engine_id": "E3_thedollscout_us",
                "proof": "shopping-contract.mjs includes /series/ and /collection-tracker in SHOPPING_PATHS",
            }
        )
    else:
        raw_candidates.append(
            {
                "pain_id": "PAIN-E3-SERIES-CLICK-BEACON-001",
                "funnel_stage": "STAGE_0_PIPE_BROKEN",
                "tier": "TIER_P0_1CM_CASH_FRICTION",
                "engine_id": "E3_thedollscout_us",
                "bandit_arm": "E3_us_collector_keepalive_dp",
                "direction_id": "thedollscout_series_click_beacon_rescue",
                "specialist_agent_id": "surgeon-bpj-tds-monetizer",
                "title": "TheDollScout shopping-contract.mjs Drops 100% of Affiliate Click Beacons Across All 22 /series/*.html Pages",
                "buyer_pain": "57 Google US blind-box shoppers land on /series/sonny-angel-animal-series-4.html and /rarity.html, but SHOPPING_PATHS blocks affiliate_click beacons on /series/*.",
                "evidence": v34_scan,
                "attached_trafficked_hub": "https://thedollscout.com/series/* & /rarity.html (57 Google US visits)",
                "expected_14d_human_exposures": 35,
                "traffic_signal_score": 85.0,
                "checkout_proximity_score": 92.0,
                "same_day_ship_score": 96.0,
                "solution_summary": "Add /series/*, /where-to-buy*, and /collection-tracker* to SHOPPING_PATHS, surface verified US /dp/ on psychology.html & rarity.html, and noindex 15 off-topic AI/PDF pages.",
                "target_files": ["sites/thedollscout/collector-assets/shopping-contract.mjs"],
                "verification_cmds": ["node --test sites/thedollscout/tests/*.mjs"],
            }
        )

    # 7. V34 STAGE-1: E1 GetEcoBack Shorts Live-Only Deduplication & FFmpeg #Code Visual Bridge
    if v34_scan["e1_shorts_live_dedup_ok"] and v34_scan["e1_ffmpeg_shortcode_ok"]:
        resolved_in_code.append(
            {
                "pain_id": "PAIN-E1-SHORTS-LIVE-DEDUP-SHORTCODE-001",
                "engine_id": "E1_getecoback_de_au",
                "proof": "run_daily_short.py live_pub_counts dedup + hybrid_renderer.py Rechner #XX visual bridge present",
            }
        )
    else:
        raw_candidates.append(
            {
                "pain_id": "PAIN-E1-SHORTS-LIVE-DEDUP-SHORTCODE-001",
                "funnel_stage": "STAGE_1_TRAFFIC_STARVED",
                "tier": "TIER_P1_WINNER_CLONE",
                "engine_id": "E1_getecoback_de_au",
                "bandit_arm": "E1_de_clicked_guide_direct_dp",
                "direction_id": "ecoback_shorts_live_dedup_and_shortcode_bridge",
                "specialist_agent_id": "surgeon-ecoback-de-cash",
                "title": "YouTube Shorts (2,010 Views, 649/day) Lose 99.5% Viewers Without #Code Bridge and Blacklist 6 Winter Money Guides on Dead Unavailable Records",
                "buyer_pain": "German Shorts viewers cannot tap clickable links on Shorts and forget long slugs (0.44% CTR), while 6 prime winter guides have 0 live Shorts due to counting unavailable videos.",
                "evidence": v34_scan,
                "attached_trafficked_hub": "https://www.youtube.com/@ecobackde -> https://getecoback.com/go.html",
                "expected_14d_human_exposures": 180,
                "traffic_signal_score": 95.0,
                "checkout_proximity_score": 88.0,
                "same_day_ship_score": 90.0,
                "solution_summary": "Count only live Shorts in pick_next_production_plan() (keeping 17:00 UTC 1/day), burn 'getecoback.com/go · Rechner #XX' via FFmpeg, and generate /XX/ instant redirects.",
                "target_files": ["ecoback_shorts/run_daily_short.py", "ecoback_shorts/hybrid_renderer.py", "sites/getecoback/tools/build_go_hub.py"],
                "verification_cmds": ["python3 tools/verify_getecoback.py"],
            }
        )

    # 8. V34 STAGE-2: E5 BaiPiaoJi Reciprocal SVG Backlink Badge OR Creem Fast-Track Gate + Crawl-Budget Diet
    if v34_scan["e5_badge_and_diet_ok"]:
        resolved_in_code.append(
            {
                "pain_id": "PAIN-E5-RECIPROCAL-BADGE-AND-CRAWL-DIET-001",
                "engine_id": "E5_baipiaoji",
                "proof": "functions/api/verify-badge.js + post-submit reciprocal badge gate + CRAWL_BUDGET_NOINDEX thin-page diet present",
            }
        )
    else:
        raw_candidates.append(
            {
                "pain_id": "PAIN-E5-RECIPROCAL-BADGE-AND-CRAWL-DIET-001",
                "funnel_stage": "STAGE_2_CONVERSION_LEAK",
                "tier": "TIER_P0_1CM_CASH_FRICTION",
                "engine_id": "E5_baipiaoji",
                "bandit_arm": "E5_high_dwell_planner_and_search_gap",
                "direction_id": "baipiaoji_reciprocal_badge_flywheel_and_crawl_diet",
                "specialist_agent_id": "surgeon-bpj-tds-monetizer",
                "title": "BaiPiaoJi Lets 39/wk Commercial SaaS Submitters Dismiss Free Without Reciprocal Backlink OR Creem Fast-Track & Dilutes Crawl Budget Across 3,386 Pages",
                "buyer_pain": "166 weekly SaaS submitters want instant directory listing, yet commercial domains bypass backlink/paid fast-track while combinatoric filler dilutes Google crawl budget.",
                "evidence": v34_scan,
                "attached_trafficked_hub": "https://baipiaoji.com/submit (166 weekly post-submit views)",
                "expected_14d_human_exposures": 120,
                "traffic_signal_score": 88.0,
                "checkout_proximity_score": 91.0,
                "same_day_ship_score": 89.0,
                "solution_summary": "Ship SSRF-safe /api/verify-badge self-hosted SVG backlink verifier + Dual Fast-Track Gate (Verified Backlink OR $29/$79 Creem) and noindex,follow 0-impression combinatoric filler.",
                "target_files": ["sites/baipiaoji/functions/api/verify-badge.js", "sites/baipiaoji/scripts/build.mjs"],
                "verification_cmds": ["node --test sites/baipiaoji/tests/*.test.mjs"],
            }
        )

    # 9. V34 STAGE-1: E4 SourceRadar Deterministic High-Info-Gain HTS / Section-301 Tear-Down Hub
    if v34_scan["e4_hts_teardowns_ok"]:
        resolved_in_code.append(
            {
                "pain_id": "PAIN-E4-HTS-INFO-GAIN-TEARDOWNS-001",
                "engine_id": "E4_buysomething_sourceradar",
                "proof": f"gen_hts_teardowns.py compiled {v34_scan['e4_hts_page_count']} /hts/*.html Dataset pages with inline Creem checkout",
            }
        )
    else:
        raw_candidates.append(
            {
                "pain_id": "PAIN-E4-HTS-INFO-GAIN-TEARDOWNS-001",
                "funnel_stage": "STAGE_1_TRAFFIC_STARVED",
                "tier": "TIER_P1_WINNER_CLONE",
                "engine_id": "E4_buysomething_sourceradar",
                "bandit_arm": "E4_chatgpt_sku_modal_inline_creem",
                "direction_id": "sourceradar_hts_section301_teardown_geo_hub",
                "specialist_agent_id": "surgeon-sourceradar-inline-checkout",
                "title": "SourceRadar Has 269s ChatGPT Importer Dwell But Only 35 Pages — Missing Dedicated CBP HTS / Section-301 Landed-Cost Tear-Down Pages",
                "buyer_pain": "Cross-border sourcers ask ChatGPT/Perplexity/Bing for exact HTS + Section-301 duty stacks & CPSC recall counts by category.",
                "evidence": v34_scan,
                "attached_trafficked_hub": "https://source.agiscorecard.com/sourcing-margins & /packs",
                "expected_14d_human_exposures": 30,
                "traffic_signal_score": 78.0,
                "checkout_proximity_score": 88.0,
                "same_day_ship_score": 90.0,
                "solution_summary": "Compile 20 deterministic /hts/<code-slug>.html tear-down pages from first-party s301-ladder.json, duty-stack.json & recalls.json with Dataset JSON-LD and 0-hop $29 Creem checkout.",
                "target_files": ["sites/buysomething/tools/gen_hts_teardowns.py"],
                "verification_cmds": ["node sites/buysomething/tools/test_tradetwin.mjs"],
            }
        )

    # 10. Evergreen Next-Wave Compounding Horizon (active once P0/P1 surgeries are RESOLVED_IN_CODE)
    raw_candidates.append(
        {
            "pain_id": "PAIN-E4-WEEKLY-DATASET-GEO-COMPOUND-002",
            "funnel_stage": "STAGE_1_TRAFFIC_STARVED",
            "tier": "TIER_P1_WINNER_CLONE",
            "engine_id": "E4_buysomething_sourceradar",
            "bandit_arm": "E4_chatgpt_sku_modal_inline_creem",
            "direction_id": "sourceradar_weekly_csv_geo_citation_moat",
            "specialist_agent_id": "surgeon-sourceradar-inline-checkout",
            "title": "Compound ChatGPT 269s Importer Citations via Weekly Section 301 Sample CSV & HTS Tear-Down Freshness",
            "buyer_pain": "Importers querying ChatGPT/Perplexity for current US Section 301 / HTS landed-cost tables prioritize fresh weekly empirical CSV datasets and updated recall counts.",
            "attached_trafficked_hub": "https://source.agiscorecard.com/hts & /packs & /sourcing-margins",
            "expected_14d_human_exposures": 30,
            "expected_delta_daily_arrival_rate": 0.9,
            "expected_delta_stock": 2.0,
            "action_kind": "external_acquisition",
            "traffic_signal_score": 74.0,
            "checkout_proximity_score": 78.0,
            "same_day_ship_score": 88.0,
            "solution_summary": "Keep weekly sample-2026-W*.csv, /hts/* tear-downs, and Dataset JSON-LD fresh (<7d) while monitoring direct Creem conversion.",
            "target_files": ["sites/buysomething/tools/gen_idea_packs.py", "sites/buysomething/tools/gen_hts_teardowns.py"],
            "verification_cmds": ["python3 sites/buysomething/tools/gen_hts_teardowns.py --selftest"],
        }
    )

    ga4_truth = _read_json(root / "data" / "opc-ga4-truth.json", default={})
    ga4_engines = (ga4_truth.get("engines") or {}) if isinstance(ga4_truth, dict) else {}
    f0_rate_day = float((((ga4_engines.get("F0_agiscorecard_feeder") or {}).get("external_28d") or {}).get("engagedSessions")) or 0.0) / 28.0

    # Compute live v0.3.0 Sampling-Famine regimes & fleet-wide 28d external traffic diagnostic
    fleet_ext_28d = sum(
        float((((ga4_engines.get(eid) or {}).get("external_28d") or {}).get("engagedSessions")) or 0.0)
        for eid in (
            "E1_getecoback_de_au",
            "E2_siteready_b2b",
            "E3_thedollscout_us",
            "E4_buysomething_sourceradar",
            "E5_baipiaoji",
            "F0_agiscorecard_feeder",
        )
    )
    fleet_traffic_famine_emergency = fleet_ext_28d < 1000.0

    engine_famine_regimes: dict[str, dict[str, Any]] = {}
    for eid in (
        "E1_getecoback_de_au",
        "E2_siteready_b2b",
        "E3_thedollscout_us",
        "E4_buysomething_sourceradar",
        "E5_baipiaoji",
    ):
        g_doc = ga4_engines.get(eid) if isinstance(ga4_engines.get(eid), dict) else {}
        ext_e = float(((g_doc.get("external_28d") or {}).get("engagedSessions")) or 0.0)
        intent_e = float(((g_doc.get("commercial_events_28d") or {}).get("sr_audit_viewed")) or 0.0) if eid == "E2_siteready_b2b" else 0.0
        fused_e = furnace_v3.fuse_multisensor_exposures(
            entity_id=eid,
            window_days=14.0,
            ga4_external_engaged=ext_e * 0.5,
            cookieless_verified_intent_events=intent_e * 0.5,
        )
        engine_famine_regimes[eid] = furnace_v3.evaluate_traffic_famine_regime(
            entity_id=eid,
            b_eff_14d=float(fused_e["fused_b_eff"]),
            b_min_14d=float(min_exposures),
        )

    # Dynamic Open-Ended External Traffic Acquisition Pain Generator (active while traffic / b_c targets are unmet)
    bpj_badges_7d = int((((cmo.get("d1") or {}).get("submitFunnel7d") or {}).get("badgeVerifiedCount")) or 0)
    e1_ext_28d = float((((ga4_engines.get("E1_getecoback_de_au") or {}).get("external_28d") or {}).get("engagedSessions")) or 0.0)
    e2_views_28d = float((((ga4_engines.get("E2_siteready_b2b") or {}).get("commercial_events_28d") or {}).get("sr_audit_viewed")) or 0.0)
    e3_ext_28d = float((((ga4_engines.get("E3_thedollscout_us") or {}).get("external_28d") or {}).get("engagedSessions")) or 0.0)
    e3_clicks_28d = float((((ga4_engines.get("E3_thedollscout_us") or {}).get("commercial_events_28d") or {}).get("affiliate_click")) or 0.0)
    e4_ext_28d = float((((ga4_engines.get("E4_buysomething_sourceradar") or {}).get("external_28d") or {}).get("engagedSessions")) or 0.0)

    # CASE-BOT-005 / RATCHET-072..073: cross-cap raw D1 submitPostViews (80-90% AI browser agents) against denoised GA4 /submit humans
    e5_ga4_doc = ga4_engines.get("E5_baipiaoji") if isinstance(ga4_engines.get("E5_baipiaoji"), dict) else {}
    e5_sprout = e5_ga4_doc.get("sprouting_external_pages_7d") or []
    fd_sprout = ((ga4_truth.get("fleet_diagnostics") or {}).get("top_fleet_sprouting_pages_7d")) or []
    submit_paths = {"/submit", "/submit.html", "/en/submit", "/en/submit.html"}
    ga4_bpj_submit_7d: int | None = None
    seen_submit_p: set[str] = set()
    for row in list(e5_sprout) + [r for r in fd_sprout if isinstance(r, dict) and r.get("engine_id") == "E5_baipiaoji"]:
        if not isinstance(row, dict):
            continue
        pp_raw = str(row.get("page_path") or row.get("pagePath") or "").strip()
        pp_norm = pp_raw.rstrip("/") or "/"
        if pp_norm in submit_paths and pp_norm not in seen_submit_p:
            seen_submit_p.add(pp_norm)
            ga4_bpj_submit_7d = (ga4_bpj_submit_7d or 0) + int(row.get("ext_users_7d") or row.get("users_7d") or 0)
    if ga4_bpj_submit_7d is None and e5_ga4_doc:
        # GA4 v2 present for E5 with zero /submit rows -> fail closed to 0 real humans (never trust raw D1 bots)
        ga4_bpj_submit_7d = 0
    if ga4_bpj_submit_7d is not None and ga4_bpj_submit_7d < 15:
        deferred_cooldown.append(
            {
                "pain_id": "PAIN-FAMINE-E5-BC-RECIPROCAL-FLYWHEEL-001",
                "engine_id": "E5_baipiaoji",
                "reason": (
                    f"CASE-BOT-005 guardrail: raw D1 submitPostViews={bpj_submit_views} cross-capped to "
                    f"denoised GA4 /submit ext_users_7d={ga4_bpj_submit_7d} (<15/7d threshold); "
                    "keep /submit gate passive and focus E5 on DR96 verified-ai-free-tiers & human /c/api pages."
                ),
            }
        )
    elif bpj_badges_7d < 3 and (ga4_bpj_submit_7d if ga4_bpj_submit_7d is not None else bpj_submit_views) >= 20:
        real_submit_views = ga4_bpj_submit_7d if ga4_bpj_submit_7d is not None else bpj_submit_views
        raw_candidates.append(
            {
                "pain_id": "PAIN-FAMINE-E5-BC-RECIPROCAL-FLYWHEEL-001",
                "funnel_stage": "STAGE_1_TRAFFIC_STARVED",
                "tier": "TIER_P0_EXTERNAL_TRAFFIC_BREAKOUT",
                "engine_id": "E5_baipiaoji",
                "bandit_arm": "E5_high_dwell_planner_and_search_gap",
                "direction_id": "baipiaoji_bc_badge_conversion_and_dr96_oss_sync",
                "specialist_agent_id": "surgeon-bpj-tds-monetizer",
                "title": f"Unlock Sleeping {real_submit_views}/wk GA4-Verified SaaS Submitter Backlink Flywheel (b_c=0 -> >=3 Verified Badges) + DR96 OSS Sync",
                "buyer_pain": (
                    f"{real_submit_views} GA4-denoised AI tool founders view baipiaoji.com/submit every 7d (raw D1={bpj_submit_views}), yet badgeVerifiedCount={bpj_badges_7d}. "
                    "Even a 3-5% 1-click badge embed yields real external SaaS domain backlinks/month to lift fleet Google DR."
                ),
                "attached_trafficked_hub": "https://baipiaoji.com/submit & https://github.com/f-tiger/verified-ai-free-tiers",
                "expected_14d_human_exposures": max(15, real_submit_views * 2),
                "expected_delta_daily_arrival_rate": 2.8,
                "expected_delta_stock": 4.0,
                "action_kind": "external_acquisition",
                "traffic_signal_score": 96.0,
                "checkout_proximity_score": 88.0,
                "same_day_ship_score": 92.0,
                "solution_summary": (
                    "Streamline post-submit 1-click pre-selected HTML/Markdown SVG badge copy + instant verify-badge queue jump preview, "
                    "and sync verified-ai-free-tiers DR96 GitHub README quota tables & deep links with IndexNow ping."
                ),
                "target_files": [
                    "sites/baipiaoji/scripts/build.mjs",
                    "sites/baipiaoji/functions/api/verify-badge.js",
                    "../verified-ai-free-tiers/README.md",
                ],
                "verification_cmds": ["node --test sites/baipiaoji/tests/*.test.mjs"],
            }
        )

    if e2_views_28d < 60.0:
        raw_candidates.append(
            {
                "pain_id": "PAIN-FAMINE-E2-DR96-GITHUB-OSS-AND-GSC-UNBLOCK-001",
                "funnel_stage": "STAGE_1_TRAFFIC_STARVED",
                "tier": "TIER_P0_EXTERNAL_TRAFFIC_BREAKOUT",
                "engine_id": "E2_siteready_b2b",
                "bandit_arm": "E2_gsc_indexed_hub_authority_bridge",
                "direction_id": "siteready_dr96_github_oss_action_and_1touch_prefill",
                "specialist_agent_id": "surgeon-siteready-plg-gsc",
                "title": f"Break SiteReady Google Sandbox (GSC 1/44, {int(e2_views_28d)} Audit Views/28d) via DR96 GitHub OSS Action/Validator & 1-Touch Prefilled Reports",
                "buyer_pain": (
                    "EU battery exporters and WooCommerce merchants search GitHub/Google/ChatGPT for Regulation (EU) 2023/1542 DPP QR & BFSG WCAG 2.2 validators, "
                    "while standalone low-DR domain pages sit in Google's crawl sandbox."
                ),
                "attached_trafficked_hub": "https://github.com/f-tiger/siteready-ai & https://siteready.agiscorecard.com/eu-battery",
                "expected_14d_human_exposures": 55,
                "expected_delta_daily_arrival_rate": 2.2,
                "expected_delta_stock": 3.5,
                "action_kind": "external_acquisition",
                "traffic_signal_score": 94.0,
                "checkout_proximity_score": 92.0,
                "same_day_ship_score": 90.0,
                "solution_summary": (
                    "Ship DR96 GitHub OSS EU-Battery DPP / WCAG 2.2 CLI & GitHub Action README/Releases linking directly to pre-rendered "
                    "siteready.agiscorecard.com/check/<domain> reports, submit IndexNow, and run compliant non-DE 1-Touch diagnostic outreach (<2% bounce)."
                ),
                "target_files": [
                    "../siteready-ai/README.md",
                    "../siteready-cloud-private/apps/web/src/app/sitemap.ts",
                ],
                "verification_cmds": ["python3 tools/fleet-analytics/coverage.py --site agiscorecard"],
            }
        )

    if e1_ext_28d < 200.0:
        raw_candidates.append(
            {
                "pain_id": "PAIN-FAMINE-E1-BING-QUERY-CLONE-AND-GOOGLE-DIET-001",
                "funnel_stage": "STAGE_1_TRAFFIC_STARVED",
                "tier": "TIER_P0_EXTERNAL_TRAFFIC_BREAKOUT",
                "engine_id": "E1_getecoback_de_au",
                "bandit_arm": "E1_de_clicked_guide_direct_dp",
                "direction_id": "ecoback_bing_winning_calculators_google_noindex_diet_shorts_seo",
                "specialist_agent_id": "surgeon-ecoback-de-cash",
                "title": f"Scale GetEcoBack Beyond {int(e1_ext_28d)} Ext Sessions/28d: Clone Bing/DDG Winning DE Calculators, Prune 0-Impression Bloat for Google.de, & Optimize Shorts Search SEO",
                "buyer_pain": (
                    "Bing/DuckDuckGo/Yahoo DE already send German homeowners to winter heating & dehumidifier cost calculators, "
                    "whereas Google.de remains stuck at 2/10 due to unpruned 0-impression programmatic pages."
                ),
                "attached_trafficked_hub": "https://getecoback.com/winter-energiesparen.html & https://getecoback.com/go.html",
                "expected_14d_human_exposures": 95,
                "expected_delta_daily_arrival_rate": 2.5,
                "expected_delta_stock": 2.5,
                "action_kind": "external_acquisition",
                "traffic_signal_score": 93.0,
                "checkout_proximity_score": 86.0,
                "same_day_ship_score": 90.0,
                "solution_summary": (
                    "Apply noindex,follow crawl-budget pruning to 0-impression filler pages, ship high-information-gain DE [Model] Test / [X] qm "
                    "cost tables with immediate IndexNow ping, and target exact German search queries in 17:00 UTC YouTube Shorts titles/descriptions."
                ),
                "target_files": [
                    "sites/getecoback/tools/build_structure.py",
                    "ecoback_shorts/run_daily_short.py",
                ],
                "verification_cmds": ["python3 tools/fleet-analytics/coverage.py --site eco", "python3 tools/verify_getecoback.py"],
            }
        )

    if e4_ext_28d < 80.0:
        raw_candidates.append(
            {
                "pain_id": "PAIN-FAMINE-E4-DR96-TARIFF-DATASET-AND-INDEXNOW-001",
                "funnel_stage": "STAGE_1_TRAFFIC_STARVED",
                "tier": "TIER_P0_EXTERNAL_TRAFFIC_BREAKOUT",
                "engine_id": "E4_buysomething_sourceradar",
                "bandit_arm": "E4_chatgpt_sku_modal_inline_creem",
                "direction_id": "sourceradar_dr96_github_tariff_dataset_and_bing_chatgpt_geo",
                "specialist_agent_id": "surgeon-sourceradar-inline-checkout",
                "title": f"Multiply SourceRadar 235.4s ChatGPT Importer Stream ({int(e4_ext_28d)} -> 40+ Ext Sessions) via DR96 GitHub Public Tariff Dataset & Bing IndexNow",
                "buyer_pain": (
                    "100% of SourceRadar external traffic comes from ChatGPT Search (235.4s dwell) reading structured US Section 301 & HTS duty stacks, "
                    "but total discovery volume is constrained by low standalone domain authority."
                ),
                "attached_trafficked_hub": "https://source.agiscorecard.com/hts & https://github.com/f-tiger/buySomething",
                "expected_14d_human_exposures": 40,
                "expected_delta_daily_arrival_rate": 1.9,
                "expected_delta_stock": 3.0,
                "action_kind": "external_acquisition",
                "traffic_signal_score": 90.0,
                "checkout_proximity_score": 88.0,
                "same_day_ship_score": 92.0,
                "solution_summary": (
                    "Publish weekly-synced open US-China HTS / Section-301 CSV & Markdown benchmark tables to public GitHub repo (DR96) "
                    "with canonical Dataset citations back to source.agiscorecard.com/hts/* and push IndexNow to Bing/ChatGPT."
                ),
                "target_files": [
                    "sites/buysomething/tools/gen_hts_teardowns.py",
                    "../buySomething/README.md",
                ],
                "verification_cmds": ["python3 sites/buysomething/tools/gen_hts_teardowns.py --selftest", "node sites/buysomething/tools/test_tradetwin.mjs"],
            }
        )

    if e3_ext_28d < 100.0 or e3_clicks_28d < 8.0:
        raw_candidates.append(
            {
                "pain_id": "PAIN-FAMINE-E3-GOOGLE-ORGANIC-SERIES-EXPANSION-001",
                "funnel_stage": "STAGE_1_TRAFFIC_STARVED",
                "tier": "TIER_P1_WINNER_CLONE",
                "engine_id": "E3_thedollscout_us",
                "bandit_arm": "E3_us_collector_keepalive_dp",
                "direction_id": "thedollscout_google_organic_series_cluster_and_above_fold_dp",
                "specialist_agent_id": "surgeon-bpj-tds-monetizer",
                "title": f"Compound Fleet's #1 Google Organic Engine (DollScout 33 Google Users, +144% MoM, {int(e3_clicks_28d)} Clicks) via High-Intent Collector Rarity/Series Tables",
                "buyer_pain": (
                    "US blind-box collectors already arrive from Google Organic (+144% MoM) searching exact pull-odds, weights, and authentic box links, "
                    "proving clean topic purity passes Google's quality bar."
                ),
                "attached_trafficked_hub": "https://thedollscout.com/rarity.html & https://thedollscout.com/series/",
                "expected_14d_human_exposures": 45,
                "expected_delta_daily_arrival_rate": 1.6,
                "expected_delta_stock": 2.0,
                "action_kind": "external_acquisition",
                "traffic_signal_score": 89.0,
                "checkout_proximity_score": 85.0,
                "same_day_ship_score": 93.0,
                "solution_summary": (
                    "Clone exact Google-indexed US collector series pull-rate/rarity guide format with IndexNow + sitemap freshness, "
                    "keep strict noindex on off-topic pages, and keep verified US Amazon ecoback0d-20 /dp/ cards above the fold."
                ),
                "target_files": [
                    "sites/thedollscout/rarity.html",
                    "sites/thedollscout/collector-assets/shopping-contract.mjs",
                ],
                "verification_cmds": ["node --test sites/thedollscout/tests/*.mjs"],
            }
        )

    # GA4 v2 Page-Level Operator Surgeries (derived dynamically from exact live high-dwell zero-action URLs)
    ga4_fd = (ga4_truth.get("fleet_diagnostics") or {}) if isinstance(ga4_truth, dict) else {}
    fleet_sprouts = ga4_fd.get("top_fleet_sprouting_pages_7d") or []
    fleet_leaks = ga4_fd.get("top_fleet_high_dwell_zero_action_leaks") or []
    e1_live_leak_pages = [
        lk for lk in fleet_leaks
        if isinstance(lk, dict)
        and lk.get("engine_id") == "E1_getecoback_de_au"
        and float(lk.get("avg_dwell_sec") or 0.0) >= 45.0
        and str(lk.get("page_path") or "").endswith(".html")
    ]
    if e1_live_leak_pages:
        top_e1_paths = [str(x["page_path"]) for x in e1_live_leak_pages[:3]]
        top_e1_ev = ", ".join(f"{x['page_path']} ({x['ext_users_28d']}u, {x['avg_dwell_sec']}s, 0 clicks)" for x in e1_live_leak_pages[:3])
        raw_candidates.append(
            {
                "pain_id": "PAIN-GA4-E1-LIVE-HIGH-DWELL-LEAK-URLS-001",
                "funnel_stage": "STAGE_2_CONVERSION_LEAK",
                "tier": "TIER_P0_1CM_CASH_FRICTION",
                "engine_id": "E1_getecoback_de_au",
                "bandit_arm": "E1_de_clicked_guide_direct_dp",
                "direction_id": "ecoback_ga4_live_high_dwell_zero_click_guides",
                "specialist_agent_id": "surgeon-ecoback-de-cash",
                "title": f"GA4 v2 Page-Level Leak: High-Dwell Bing/Yahoo Guides With 0 Clicks ({top_e1_ev})",
                "buyer_pain": (
                    f"Real external search readers spend up to {e1_live_leak_pages[0]['avg_dwell_sec']}s on {top_e1_paths[0]} "
                    "without clicking any affiliate link because verified /dp/ cards are missing or buried below the mobile fold."
                ),
                "attached_trafficked_hub": "https://getecoback.com" + top_e1_paths[0],
                "expected_14d_human_exposures": 35,
                "expected_delta_daily_arrival_rate": 0.4,
                "expected_delta_stock": 1.0,
                "action_kind": "policy_or_offer",
                "traffic_signal_score": 91.0,
                "checkout_proximity_score": 95.0,
                "same_day_ship_score": 94.0,
                "solution_summary": (
                    f"Surface verified intent-matched /dp/ quick-pick cards above the fold (especially on 375px mobile) across {top_e1_paths}, "
                    "and clone their winning Bing/Yahoo query angles with IndexNow."
                ),
                "target_files": [f"sites/getecoback/site{p}" for p in top_e1_paths],
                "verification_cmds": ["python3 tools/fleet-analytics/coverage.py --site eco", "python3 tools/verify_getecoback.py"],
            }
        )

    # 10-Engine AI-Native Operations Pains (PAIN-OPS-ENG01..10) driven by data/opc-cro-coo-scorecard.json
    raw_candidates.extend(build_ops_engine_pains(cro_coo_scorecard))

    ticket_by_engine = {
        "E1_getecoback_de_au": 1.67,
        "E2_siteready_b2b": 150.0,
        "E3_thedollscout_us": 1.20,
        "E4_buysomething_sourceradar": 32.0,
        "E5_baipiaoji": 29.0,
    }

    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for cand in raw_candidates:
        ok, reason, out_cand = evaluate_candidate(
            cand,
            min_exposures=min_exposures,
            veto_banned=veto_banned,
            veto_exceptions=veto_exceptions,
            quarantined_ids=quarantined_ids,
            bandit_arms=bandit_arms,
        )
        if ok:
            eid = str(out_cand.get("engine_id") or "")
            g_eng = ga4_engines.get(eid) if isinstance(ga4_engines.get(eid), dict) else {}
            r28 = float(((g_eng.get("external_28d") or {}).get("engagedSessions")) or 0.0) / 28.0
            r7 = float(((g_eng.get("external_7d") or {}).get("engagedSessions")) or 0.0) / 7.0
            if eid == "E2_siteready_b2b":
                sr_views = float(((g_eng.get("commercial_events_28d") or {}).get("sr_audit_viewed")) or 0.0)
                r28 = max(r28, sr_views / 28.0)
                r7 = max(r7, sr_views / 14.0)

            stage_str = str(out_cand.get("funnel_stage") or "")
            act_kind = "distribution_or_stock" if "STAGE_1" in stage_str else "conversion_or_offer"
            vel_action_kind = str(
                out_cand.get("action_kind")
                or ("external_acquisition" if act_kind == "distribution_or_stock" else "policy_or_offer")
            )
            delta_lam = float(
                out_cand.get("expected_delta_daily_arrival_rate")
                or (1.2 if act_kind == "distribution_or_stock" else 0.0)
            )
            delta_stock = float(
                out_cand.get("expected_delta_stock")
                or (2.0 if act_kind == "distribution_or_stock" else 0.5)
            )
            feas = furnace_v3.evaluate_ex_ante_bet_feasibility(
                bet_or_pain_id=str(out_cand.get("pain_id") or ""),
                entity_id=eid,
                action_kind=act_kind,
                sensor_instrumented=True,
                rate_7d_per_day=r7,
                rate_28d_per_day=r28,
                parent_hub_rate_per_day=f0_rate_day if "agiscorecard.com" in str(out_cand.get("attached_trafficked_hub") or "") else 0.0,
                b_min=float(min_exposures),
            )
            arm_obj = (bandit_arms.get(str(out_cand.get("bandit_arm") or "")) or {}) if isinstance(bandit_arms, dict) else {}
            est_rate = max(0.35, float(feas["estimated_daily_rate"]))
            exp_usd_30d = round((est_rate + 0.5 * delta_lam) * 30.0 * 0.03 * ticket_by_engine.get(eid, 29.0), 2)
            vel = furnace_v3.score_action_ids_velocity(
                action_id=str(out_cand.get("pain_id") or ""),
                entity_id=eid,
                expected_delta_usd_30d=exp_usd_30d,
                expected_delta_stock=delta_stock,
                daily_arrival_rate=est_rate,
                b_min=float(min_exposures),
                arm_alpha=float(arm_obj.get("alpha") or 1.5),
                arm_beta=float(arm_obj.get("beta") or 1.5),
                expected_delta_daily_arrival_rate=delta_lam,
                action_kind=vel_action_kind,
            )
            out_cand["ga4_live_sprouting_urls_7d"] = [
                f"{x['page_path']} ({x['ext_users_7d']}u via {x.get('primary_source', 'ext')})"
                for x in (g_eng.get("sprouting_external_pages_7d") or [])[:4]
                if isinstance(x, dict)
            ]
            out_cand["ga4_live_high_dwell_leak_urls"] = [
                f"{x['page_path']} ({x['ext_users_28d']}u, {x['avg_dwell_sec']}s, 0 actions)"
                for x in (g_eng.get("high_dwell_zero_action_pages") or [])[:4]
                if isinstance(x, dict)
            ]
            out_cand["traffic_famine_regime"] = engine_famine_regimes.get(eid)
            out_cand["ex_ante_feasibility"] = feas
            out_cand["ids_velocity"] = vel
            out_cand["ids_velocity_index"] = vel["ids_velocity_index"]
            accepted.append(out_cand)
        else:
            rej = dict(out_cand)
            rej["rejection_reason"] = reason
            rejected.append(rej)

    accepted.sort(
        key=lambda x: (float(x.get("ids_velocity_index") or 0.0), float(x.get("cash_ev_score") or 0.0)),
        reverse=True,
    )

    furnace_meta = furnace_v3.get_furnace_runtime_metadata()
    return {
        "schema_version": 5,
        "engine_version": "EVERGREEN_FURNACE_V4_TRAFFIC_FAMINE_PAIN_MINER",
        "furnace_runtime": furnace_meta,
        "generated_at": now_iso,
        "fleet_traffic_famine_emergency": fleet_traffic_famine_emergency,
        "fleet_external_engaged_sessions_28d": round(fleet_ext_28d, 1),
        "fleet_traffic_famine_exit_target_28d": 1000.0,
        "engine_famine_regimes": engine_famine_regimes,
        "min_expected_14d_human_exposures_gate": min_exposures,
        "accepted_count": len(accepted),
        "resolved_in_code_count": len(resolved_in_code),
        "deferred_cooldown_count": len(deferred_cooldown),
        "rejected_count": len(rejected),
        "top_1_pain_id": accepted[0]["pain_id"] if accepted else None,
        "ranked_pains": accepted,
        "resolved_in_code": resolved_in_code,
        "deferred_open_bet_cooldown": deferred_cooldown,
        "rejected_pains": rejected,
        "telemetry_snapshot": {
            "ecoback_dp_share_pct_28d": dp_share_28d,
            "ecoback_priority_dp_ratio_pct": eco_scan["priority_dp_ratio_pct"],
            "buysomething_direct_creem_in_modal": bs_scan["has_direct_creem_in_modal"],
            "agiscorecard_sr_bofu_bridge": sr_scan["resolved"],
            "baipiaoji_submit_proof_and_synonyms": bpj_scan["resolved"],
            "baipiaoji_verified_badges_7d": bpj_badges_7d,
            "v34_growth_cro_pipes": v34_scan,
            "creem_verified_net_usd": (((okr.get("goals") or {}).get("G1_b2b_net_usd") or {}).get("current") or {}).get("verified_net_usd", 0.0),
            "fleet_money_generated": money.get("generated"),
        },
    }


def selftest() -> int:
    veto_banned, veto_exceptions = load_storage_veto_rules(ROOT)
    quarantined = {"unanchored_askhn_reddit_generic_scraper", "new_mcp_tools_while_ide_calls_zero"}
    arms = {"E4_chatgpt_sku_modal_inline_creem": {"posterior_win_prob": 0.65}}

    # 1. Valid high-exposure parent-attached candidate passes
    ok, _, enriched = evaluate_candidate(
        {
            "pain_id": "TEST-OK",
            "direction_id": "valid_modal_closer",
            "bandit_arm": "E4_chatgpt_sku_modal_inline_creem",
            "title": "Inline landed cost checkout",
            "attached_trafficked_hub": "https://source.agiscorecard.com/",
            "expected_14d_human_exposures": 25,
            "traffic_signal_score": 85.0,
            "checkout_proximity_score": 95.0,
            "same_day_ship_score": 90.0,
        },
        min_exposures=15,
        veto_banned=veto_banned,
        veto_exceptions=veto_exceptions,
        quarantined_ids=quarantined,
        bandit_arms=arms,
    )
    assert ok is True and enriched["cash_ev_score"] > 80.0

    # 2. Negative ICP 22-giant candidate rejected
    ok_g, reason_g, _ = evaluate_candidate(
        {
            "pain_id": "TEST-GIANT",
            "title": "Audit EcoFlow and Anker Solix battery pages",
            "attached_trafficked_hub": "https://siteready.agiscorecard.com/",
            "expected_14d_human_exposures": 50,
        },
        min_exposures=15,
        veto_banned=veto_banned,
        veto_exceptions=veto_exceptions,
        quarantined_ids=quarantined,
        bandit_arms=arms,
    )
    assert ok_g is False and "negative_icp" in reason_g

    # 3. Low-sample (<15 exposures) candidate rejected
    ok_low, reason_low, _ = evaluate_candidate(
        {
            "pain_id": "TEST-LOW-SAMPLE",
            "title": "Document shredder calculator",
            "attached_trafficked_hub": "https://agiscorecard.com/",
            "expected_14d_human_exposures": 3,
        },
        min_exposures=15,
        veto_banned=veto_banned,
        veto_exceptions=veto_exceptions,
        quarantined_ids=quarantined,
        bandit_arms=arms,
    )
    assert ok_low is False and "S3_SAMPLE_GATE_VETO" in reason_low

    # 4. Quarantined dead direction rejected
    ok_q, reason_q, _ = evaluate_candidate(
        {
            "pain_id": "TEST-QUARANTINE",
            "direction_id": "new_mcp_tools_while_ide_calls_zero",
            "title": "Build 5 more zero-IDE MCP tools",
            "attached_trafficked_hub": "https://siteready.agiscorecard.com/",
            "expected_14d_human_exposures": 40,
        },
        min_exposures=15,
        veto_banned=veto_banned,
        veto_exceptions=veto_exceptions,
        quarantined_ids=quarantined,
        bandit_arms=arms,
    )
    assert ok_q is False and "quarantined_dead_direction" in reason_q

    # 5. V33.2 Open-bet observation cooldown prevents thrashing on newly shipped 14-day bets
    cd = find_recent_open_bet_cooldowns(
        {
            "bets": [
                {
                    "id": "v33-rsi-e1-priority-dp-and-hub-bridge-0102",
                    "status": "open",
                    "t0_2026-12-19": "shipped",
                }
            ]
        },
        today_utc=dt.date(2026, 12, 19),
        cooldown_days=7,
    )
    assert cd.get("PAIN-E1-CLICKED-GUIDE-DP-001") == "v33-rsi-e1-priority-dp-and-hub-bridge-0102", cd

    # 6. Live repo mining runs offline with zero PII and populates multi-engine Traffic-Famine breakout pains
    live = mine_live_buyer_pains(ROOT)
    assert live["accepted_count"] >= 5, live
    assert live["resolved_in_code_count"] >= 1, live
    assert "engine_famine_regimes" in live and len(live["engine_famine_regimes"]) == 5, live
    assert str(live["top_1_pain_id"]).startswith(("PAIN-FAMINE-", "PAIN-OPS-")), live["top_1_pain_id"]
    assert PII_OR_SECRET_PAT.search(json.dumps(live, ensure_ascii=False)) is None

    # 7. build_ops_engine_pains deterministically generates PAIN-OPS-ENG01..10 with valid specialists & zero PII
    mock_sc = {
        "engines_10": {
            eid: {"engine_id": eid, "actions_7d": 0, "pts_awarded": 0.0, "status": "DORMANT"}
            for eid in _OPS_ENGINE_PAIN_CATALOG
        }
    }
    ops_pains = build_ops_engine_pains(mock_sc)
    assert len(ops_pains) == 10, f"Expected 10 PAIN-OPS-* items, got {len(ops_pains)}"
    ops_ids = [p["pain_id"] for p in ops_pains]
    for idx in range(1, 11):
        assert f"PAIN-OPS-ENG{idx:02d}" in ops_ids, f"Missing PAIN-OPS-ENG{idx:02d} in {ops_ids}"
    valid_specs = {"ops-ai-distribution-atomizer", "ops-revenue-lifecycle-conversion"}
    assert all(p["specialist_agent_id"] in valid_specs for p in ops_pains), ops_pains
    assert PII_OR_SECRET_PAT.search(json.dumps(ops_pains, ensure_ascii=False)) is None

    # 8. CASE-BOT-005 guardrail must defer PAIN-FAMINE-E5-BC-RECIPROCAL-FLYWHEEL-001 when GA4 /submit 7d < 15
    assert "PAIN-FAMINE-E5-BC-RECIPROCAL-FLYWHEEL-001" not in [p["pain_id"] for p in live.get("ranked_pains", [])], live.get("ranked_pains", [])
    assert any(d.get("pain_id") == "PAIN-FAMINE-E5-BC-RECIPROCAL-FLYWHEEL-001" for d in live.get("deferred_open_bet_cooldown", [])), live.get("deferred_open_bet_cooldown", [])

    print(
        f"ok: opc_rsi_pain_miner traffic-famine selftest passed "
        f"(8/8 invariants, active={live['accepted_count']}, top1={live['top_1_pain_id']}, resolved={live['resolved_in_code_count']})"
    )
    return 0


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="V33.2 Self-Evolved Buyer-Anchored Pain & 1cm Friction Miner.")
    parser.add_argument("--selftest", action="store_true", help="Run deterministic offline unit tests.")
    parser.add_argument("--write", action="store_true", help="Write data/rsi-company/pain-ledger.json atomically.")
    args = parser.parse_args(list(argv))

    if args.selftest:
        return selftest()

    report = mine_live_buyer_pains(ROOT)
    if args.write:
        _write_json_atomic(OUT_PATH, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
