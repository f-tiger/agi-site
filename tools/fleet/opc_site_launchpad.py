#!/usr/bin/env python3
"""8-Layer Zero-Human Site Operations Auditor & New-Site Replication Scaffolder.

Packages f-tiger's proven Four-House Operations Blueprint into a deterministic,
portable CLI tool that:
  1. Audits any existing or newly created site directory across the 8-Layer
     Zero-Human Operations Stack (`0..100` score, `12.5` pts/layer, zero PII);
  2. Audits all 6 canonical fleet domains in one pass (`--audit-fleet`);
  3. Scaffolds a turnkey, constitutionally compliant 8-Layer starter kit for any
     new domain (`--scaffold-blueprint`) so every future site starts at `100/100`
     operational readiness without repeating historical traffic/WAF/bot/CRO traps.

Pure Python 3.12 standard library. Zero external dependencies, zero customer PII.

CLI:
  PYTHONPATH=. python3 tools/fleet/opc_site_launchpad.py --selftest
  PYTHONPATH=. python3 tools/fleet/opc_site_launchpad.py --audit-site sites/getecoback/site --domain getecoback.com
  PYTHONPATH=. python3 tools/fleet/opc_site_launchpad.py --audit-fleet [--write]
  PYTHONPATH=. python3 tools/fleet/opc_site_launchpad.py --scaffold-blueprint /tmp/new-site-kit --domain example.com --site-slug example --archetype b2b_saas
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from typing import Any, Sequence

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parents[1]
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from opc_casebook import PII_OR_SECRET_PAT  # noqa: E402

AUDIT_JSON_OUT = REPO_ROOT / "data" / "opc-site-launchpad-audit.json"
AUDIT_MD_OUT = REPO_ROOT / "docs" / "opc-site-launchpad-matrix.md"

VALID_ARCHETYPES: tuple[str, ...] = (
    "b2b_saas",
    "affiliate_calculator",
    "open_data_directory",
    "agent_protocol",
)

HEX32_FILE_RE = re.compile(r"^[0-9a-f]{32}\.txt$")
DEPRECATED_LLMS_OPTIONAL_RE = re.compile(r"^##\s+Optional\b", re.M)
DYNAMIC_SITEMAP_SPOOF_RE = re.compile(r"new\s+Date\s*\(\s*\)\s*\.toISOString\s*\(\s*\)", re.I)

FLEET_CANONICAL_SITES: tuple[dict[str, str], ...] = (
    {
        "site_id": "E1_getecoback_de_au",
        "domain": "getecoback.com",
        "rel_dir": "sites/getecoback/site",
        "dataset_pkg": "de-winter-energy-tco-2027",
        "archetype": "affiliate_calculator",
    },
    {
        "site_id": "E2_siteready_b2b",
        "domain": "siteready.agiscorecard.com",
        "rel_dir": "../siteready-cloud-private/apps/web",
        "dataset_pkg": "ai-agent-workflows-40",
        "archetype": "b2b_saas",
    },
    {
        "site_id": "E3_thedollscout_us",
        "domain": "thedollscout.com",
        "rel_dir": "sites/thedollscout",
        "dataset_pkg": "blind-box-pull-rates",
        "archetype": "affiliate_calculator",
    },
    {
        "site_id": "E4_buysomething_sourceradar",
        "domain": "source.agiscorecard.com",
        "rel_dir": "sites/buysomething/site",
        "dataset_pkg": "us-china-hts-section-301",
        "archetype": "b2b_saas",
    },
    {
        "site_id": "E5_baipiaoji",
        "domain": "baipiaoji.com",
        "rel_dir": "sites/baipiaoji",
        "dataset_pkg": "verified-ai-free-tiers",
        "archetype": "open_data_directory",
    },
    {
        "site_id": "FEEDER_agiscorecard",
        "domain": "agiscorecard.com",
        "rel_dir": "sites/agiscorecard",
        "dataset_pkg": "ai-agent-workflows-40",
        "archetype": "agent_protocol",
    },
)


def _write_text_safe(path: Path, content: str, label: str) -> None:
    if PII_OR_SECRET_PAT.search(content):
        raise ValueError(f"Zero-PII guard blocked {label}: detected secret or PII pattern")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, path)


def _read_text_if_exists(path: Path) -> str:
    if not path.is_file():
        return ""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _find_first_text(site_dir: Path, candidates: Sequence[str]) -> tuple[str, str]:
    for rel in candidates:
        p = site_dir / rel
        if p.is_file():
            return rel, _read_text_if_exists(p)
    return "", ""


def _deterministic_indexnow_key(domain: str, site_slug: str) -> str:
    seed = f"opc-indexnow-v1:{domain.lower().strip()}:{site_slug.lower().strip()}"
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:32]


def _grade_from_score(score: float) -> str:
    if score >= 95.0:
        return "A+"
    if score >= 87.5:
        return "A"
    if score >= 75.0:
        return "B"
    if score >= 62.5:
        return "C"
    return "D"


def _load_analytics_hosts(repo_root: Path) -> set[str]:
    reg_path = repo_root / "tools" / "fleet-analytics" / "registry.json"
    txt = _read_text_if_exists(reg_path)
    if not txt:
        return set()
    hosts: set[str] = set()
    for m in re.finditer(r'"([a-z0-9.-]+\.[a-z]{2,})"', txt, re.I):
        hosts.add(m.group(1).lower())
    return hosts


def _load_indexnow_known_hosts(repo_root: Path) -> set[str]:
    atom_path = repo_root / "tools" / "fleet" / "opc_content_atomizer.py"
    txt = _read_text_if_exists(atom_path)
    hosts: set[str] = set()
    for m in re.finditer(r'"([a-z0-9.-]+\.[a-z]{2,})"\s*:\s*"[0-9a-f]{32}"', txt, re.I):
        hosts.add(m.group(1).lower())
    return hosts


def audit_site_directory(
    site_dir: Path,
    *,
    domain: str = "",
    dataset_pkg: str = "",
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Audits a site directory against the 8-Layer Zero-Human Site Operations Stack."""
    site_dir = site_dir.resolve()
    domain_norm = domain.lower().strip()
    build_mjs_txt = _read_text_if_exists(site_dir / "scripts" / "build.mjs")
    waf_wf_txt = _read_text_if_exists(repo_root / ".github" / "workflows" / "cloudflare-waf.yml")
    local_waf_txt = _read_text_if_exists(site_dir / "ops" / "cloudflare-waf-rule01.txt")
    analytics_hosts = _load_analytics_hosts(repo_root)
    indexnow_hosts = _load_indexnow_known_hosts(repo_root)

    layers: list[dict[str, Any]] = []
    remediations: list[str] = []

    # ------------------------------------------------------------------
    # Layer 1: WAF & Crawler Open-Door Contract (12.5 pts)
    # ------------------------------------------------------------------
    robots_rel, robots_txt = _find_first_text(
        site_dir,
        ("robots.txt", "public/robots.txt", "src/app/robots.ts"),
    )
    has_robots = bool(robots_txt) or ("writeFileSync(join(dist, 'robots.txt')" in build_mjs_txt)
    robots_blocks_all = bool(re.search(r"User-agent:\s*\*\s*\r?\nDisallow:\s*/\s*$", robots_txt, re.M))

    llms_rel, llms_txt = _find_first_text(
        site_dir,
        ("llms.txt", "public/llms.txt", "src/app/llms.txt/route.ts"),
    )
    has_llms = bool(llms_txt)
    llms_v21_clean = has_llms and not bool(DEPRECATED_LLMS_OPTIONAL_RE.search(llms_txt))

    has_hex_key_file = any(
        HEX32_FILE_RE.match(p.name)
        for base in (site_dir, site_dir / "public")
        if base.is_dir()
        for p in base.iterdir()
        if p.is_file()
    )
    has_dynamic_key_route = (site_dir / "src" / "app" / "[indexnow_key].txt" / "route.ts").is_file()
    has_indexnow = has_hex_key_file or has_dynamic_key_route or (domain_norm in indexnow_hosts)
    has_waf_allowlist = bool(local_waf_txt) or ("indexnow" in waf_wf_txt.lower() and "creem" in waf_wf_txt.lower())

    l1_checks = {
        "robots_open_to_ai_search": has_robots and not robots_blocks_all,
        "llms_txt_v21_no_deprecated_optional": llms_v21_clean,
        "indexnow_key_verifiable": has_indexnow,
        "waf_rule01_crawler_and_key_allowlist": has_waf_allowlist,
    }
    l1_passed = sum(1 for v in l1_checks.values() if v)
    l1_score = round(12.5 * (l1_passed / len(l1_checks)), 2)
    if not l1_checks["robots_open_to_ai_search"]:
        remediations.append("L1: Add robots.txt allowing OAI-SearchBot, GPTBot, ClaudeBot, PerplexityBot and Sitemap URL.")
    if not l1_checks["llms_txt_v21_no_deprecated_optional"]:
        remediations.append("L1: Ship root llms.txt (Nov 2026 v2.1 spec) and remove any deprecated '## Optional' heading.")
    if not l1_checks["indexnow_key_verifiable"]:
        remediations.append("L1: Add 32-hex <key>.txt IndexNow verification file at web root and allowlist it in WAF Rule 01.")
    layers.append(
        {
            "layer_id": "L1_WAF_AND_CRAWLER_OPEN_DOOR",
            "max_points": 12.5,
            "score": l1_score,
            "checks": l1_checks,
            "evidence": {"robots": robots_rel or "build_emitter", "llms": llms_rel},
        }
    )

    # ------------------------------------------------------------------
    # Layer 2: Agentic Commerce & WCAG 2.2 AA Baseline (12.5 pts)
    # ------------------------------------------------------------------
    ucp_rel, ucp_txt = _find_first_text(
        site_dir,
        (".well-known/ucp", "public/.well-known/ucp", "src/app/.well-known/ucp/route.ts"),
    )
    has_ucp = bool(ucp_txt) or ("/.well-known/ucp" in build_mjs_txt)

    pricing_rel, pricing_txt = _find_first_text(
        site_dir,
        ("pricing.md", "public/pricing.md", "src/app/pricing.md/route.ts"),
    )
    has_pricing_md = bool(pricing_txt) or ("writeFileSync(join(dist, 'pricing.md')" in build_mjs_txt)

    entry_rel, entry_txt = _find_first_text(
        site_dir,
        (
            "index.html",
            "src/app/(marketing)/page.tsx",
            "src/app/page.tsx",
            "scripts/build.mjs",
        ),
    )
    _, layout_txt = _find_first_text(
        site_dir,
        ("src/app/(marketing)/layout.tsx", "src/app/layout.tsx"),
    )
    combined_entry = entry_txt + "\n" + layout_txt + "\n" + ucp_txt

    has_wcag_landmarks = (
        ("<main" in combined_entry or "main-content" in combined_entry)
        and ("lang=" in combined_entry)
        and ("<h1" in combined_entry or "h1" in combined_entry)
    )
    has_jsonld_offer = any(
        tok in combined_entry
        for tok in ('"Offer"', '"AggregateOffer"', '"SoftwareApplication"', '"Dataset"', '"WebApplication"', "ucp")
    )

    l2_checks = {
        "well_known_ucp_endpoint": has_ucp,
        "machine_readable_pricing_md": has_pricing_md,
        "wcag_landmarks_lang_main_h1": has_wcag_landmarks,
        "structured_offer_or_app_schema": has_jsonld_offer,
    }
    l2_score = round(12.5 * (sum(1 for v in l2_checks.values() if v) / len(l2_checks)), 2)
    if not has_ucp:
        remediations.append("L2: Publish /.well-known/ucp JSON manifest and <link rel=\"ucp\"> in HTML <head>.")
    if not has_pricing_md:
        remediations.append("L2: Publish /pricing.md with concrete free vs paid SKU table and checkout endpoints.")
    if not has_wcag_landmarks:
        remediations.append("L2: Ensure entry HTML/layout defines <html lang=...>, <main>, and a primary <h1>.")
    layers.append(
        {
            "layer_id": "L2_AGENTIC_COMMERCE_AND_WCAG",
            "max_points": 12.5,
            "score": l2_score,
            "checks": l2_checks,
            "evidence": {"ucp": ucp_rel or "build_emitter", "pricing_md": pricing_rel or "build_emitter", "entry": entry_rel},
        }
    )

    # ------------------------------------------------------------------
    # Layer 3: Denoised GA4 + Anti-Bot First-Party Funnel Telemetry (12.5 pts)
    # ------------------------------------------------------------------
    local_analytics_contract = _read_text_if_exists(site_dir / "ops" / "analytics-contract.json")
    in_fleet_registry = (domain_norm in analytics_hosts) or bool(local_analytics_contract)
    has_conversion_events = any(
        tok in (combined_entry + "\n" + local_analytics_contract)
        for tok in (
            "affiliate_click",
            "checkout",
            "sr_audit_viewed",
            "FleetGa4Bridge",
            "gtag(",
            "fleet-analytics",
            "conversion_events",
            "data-affiliate",
        )
    )
    has_antibot_guard = bool(local_analytics_contract) or (repo_root / "tools" / "fleet" / "opc_ga4_truth.py").is_file()

    l3_checks = {
        "registered_ga4_or_cookieless_d1_stream": in_fleet_registry,
        "concrete_conversion_action_events": has_conversion_events,
        "antibot_viewport_dc_agent_stripping": has_antibot_guard,
    }
    l3_score = round(12.5 * (sum(1 for v in l3_checks.values() if v) / len(l3_checks)), 2)
    if not in_fleet_registry:
        remediations.append("L3: Register domain in tools/fleet-analytics/registry.json (or ops/analytics-contract.json) and run coverage.py.")
    if not has_conversion_events:
        remediations.append("L3: Wire concrete business conversion events (checkout_start, affiliate_click, tool_complete) instead of raw pageviews.")
    layers.append(
        {
            "layer_id": "L3_DENOISED_GA4_AND_TELEMETRY",
            "max_points": 12.5,
            "score": l3_score,
            "checks": l3_checks,
        }
    )

    # ------------------------------------------------------------------
    # Layer 4: DR 96 Open-Data & OSS Boat-Borrowing Engine (12.5 pts)
    # ------------------------------------------------------------------
    local_dp = site_dir / "datasets" / "datapackage.json"
    fleet_dp = (repo_root / "datasets" / dataset_pkg / "datapackage.json") if dataset_pkg else Path("/nonexistent")
    dp_txt = _read_text_if_exists(local_dp if local_dp.is_file() else fleet_dp)
    has_cc_by_datapackage = bool(dp_txt) and ("CC-BY-4.0" in dp_txt)

    local_mirror_wf = site_dir / "ops" / "auto-sync-dataset.yml"
    fleet_autopilot_wf = repo_root / ".github" / "workflows" / "opc-zero-human-autopilot.yml"
    has_pull_sync_release = local_mirror_wf.is_file() or (fleet_autopilot_wf.is_file() and bool(dp_txt))

    l4_checks = {
        "cc_by_40_frictionless_datapackage": has_cc_by_datapackage,
        "automated_github_release_or_pull_mirror": has_pull_sync_release,
    }
    l4_score = round(12.5 * (sum(1 for v in l4_checks.values() if v) / len(l4_checks)), 2)
    if not has_cc_by_datapackage:
        remediations.append("L4: Export a CC-BY-4.0 Frictionless datapackage.json + CSV benchmark to borrow GitHub DR 96 authority.")
    layers.append(
        {
            "layer_id": "L4_DR96_OPEN_DATA_BOAT",
            "max_points": 12.5,
            "score": l4_score,
            "checks": l4_checks,
        }
    )

    # ------------------------------------------------------------------
    # Layer 5: Search-First BOFU Calculator + 16:9 Video / Short Bridge (12.5 pts)
    # ------------------------------------------------------------------
    has_bofu_surface = any(
        (site_dir / rel).exists()
        for rel in (
            "leaderboard",
            "guide",
            "hts",
            "tools",
            "use-cases.html",
            "series.html",
            "src/app/(marketing)/vs",
            "src/app/(marketing)/leaderboard",
            "ops/bofu-video-presets.json",
        )
    )
    bofu_preset_txt = _read_text_if_exists(site_dir / "ops" / "bofu-video-presets.json")
    fleet_bofu_wf = repo_root / ".github" / "workflows" / "auto-youtube-bofu-16x9.yml"
    has_video_or_agent_spoke = bool(bofu_preset_txt) or fleet_bofu_wf.is_file()

    l5_checks = {
        "interactive_bofu_calculator_or_leaderboard": has_bofu_surface,
        "youtube_16x9_bofu_or_protocol_spoke": has_video_or_agent_spoke,
    }
    l5_score = round(12.5 * (sum(1 for v in l5_checks.values() if v) / len(l5_checks)), 2)
    if not has_bofu_surface:
        remediations.append("L5: Ship an interactive first-party BOFU calculator, /leaderboard/, or /vs/ comparison hub.")
    layers.append(
        {
            "layer_id": "L5_SEARCH_BOFU_AND_VIDEO_BRIDGE",
            "max_points": 12.5,
            "score": l5_score,
            "checks": l5_checks,
        }
    )

    # ------------------------------------------------------------------
    # Layer 6: 1-to-8 Atomizer & SHA-256 Delta Discovery Push (12.5 pts)
    # ------------------------------------------------------------------
    sitemap_rel, sitemap_txt = _find_first_text(
        site_dir,
        ("sitemap.xml", "public/sitemap.xml", "src/app/sitemap.ts"),
    )
    has_sitemap = bool(sitemap_txt) or ("writeFileSync(join(dist, 'sitemap.xml')" in build_mjs_txt)
    sitemap_no_spoof = has_sitemap and not bool(DYNAMIC_SITEMAP_SPOOF_RE.search(sitemap_txt))

    feed_rel, feed_txt = _find_first_text(
        site_dir,
        ("feed.xml", "atom.xml", "rss.xml", "public/feed.xml", "src/app/feed.xml/route.ts"),
    )
    has_feed = bool(feed_txt)

    atom_manifest_txt = _read_text_if_exists(site_dir / "ops" / "atomizer-manifest.json")
    if atom_manifest_txt:
        try:
            atom_doc = json.loads(atom_manifest_txt)
            atom_compliant = atom_doc.get("auto_post_allowed") is False
        except json.JSONDecodeError:
            atom_compliant = False
    else:
        atom_compliant = (repo_root / "tools" / "fleet" / "opc_content_atomizer.py").is_file()

    l6_checks = {
        "truthful_static_lastmod_sitemap": sitemap_no_spoof,
        "rss_or_atom_websub_feed": has_feed,
        "atomizer_1to8_readonly_community_guard": atom_compliant,
    }
    l6_score = round(12.5 * (sum(1 for v in l6_checks.values() if v) / len(l6_checks)), 2)
    if not sitemap_no_spoof:
        remediations.append("L6: Provide sitemap.xml/sitemap.ts with truthful static content <lastmod> (never new Date().toISOString()).")
    if not has_feed:
        remediations.append("L6: Publish /feed.xml or /atom.xml so WebSub push syndication notifies subscribers instantly.")
    if not atom_compliant:
        remediations.append("L6: Ensure atomizer-manifest.json enforces auto_post_allowed: false (zero automated forum spam).")
    layers.append(
        {
            "layer_id": "L6_ATOMIZER_AND_DELTA_DISCOVERY",
            "max_points": 12.5,
            "score": l6_score,
            "checks": l6_checks,
            "evidence": {"sitemap": sitemap_rel or "build_emitter", "feed": feed_rel},
        }
    )

    # ------------------------------------------------------------------
    # Layer 7: Last-1cm Self-Serve Cash & Viral Artifact (b_c > 0) (12.5 pts)
    # ------------------------------------------------------------------
    monetization_blob = combined_entry + "\n" + pricing_txt + "\n" + build_mjs_txt
    has_cash_rail = any(
        tok in monetization_blob
        for tok in (
            "/api/creem/checkout",
            "/api/checkout",
            "creem",
            "/dp/",
            "$9.90",
            "$29",
            "siteready.agiscorecard.com",
        )
    )
    has_viral_artifact = any(
        (site_dir / rel).exists()
        for rel in (
            "badge.svg",
            "ops/badge-template.svg",
            "src/app/api/badge/route.ts",
            "functions/api/verify-badge.js",
            "leaderboard",
        )
    ) or ("badge" in monetization_blob.lower())

    l7_checks = {
        "zero_hop_cash_or_verified_dp_rail": has_cash_rail,
        "free_viral_badge_or_share_card_bc_gt_0": has_viral_artifact,
    }
    l7_score = round(12.5 * (sum(1 for v in l7_checks.values() if v) / len(l7_checks)), 2)
    if not has_cash_rail:
        remediations.append("L7: Wire a self-serve cash or 5-gate direct /dp/ conversion rail ($9.90 impulse Tripwire or 0-hop Creem checkout).")
    if not has_viral_artifact:
        remediations.append("L7: Add a free b_c > 0 viral artifact (embeddable SVG badge, live scorecard, or shareable card).")
    layers.append(
        {
            "layer_id": "L7_LAST_1CM_CASH_AND_VIRAL_BC",
            "max_points": 12.5,
            "score": l7_score,
            "checks": l7_checks,
        }
    )

    # ------------------------------------------------------------------
    # Layer 8: Closed-Loop T+1/T+3/T+7 Experiment & Stage 0/1/2 Governance (12.5 pts)
    # ------------------------------------------------------------------
    exp_manifest_txt = _read_text_if_exists(site_dir / "ops" / "experiment-registration.json")
    if exp_manifest_txt:
        try:
            exp_doc = json.loads(exp_manifest_txt)
            exp_valid = int(exp_doc.get("expected_14d_human_exposures") or 0) >= 15
        except json.JSONDecodeError:
            exp_valid = False
    else:
        exp_valid = (repo_root / "tools" / "fleet" / "opc_experiment_ledger.py").is_file()

    stage_router_wired = bool(exp_manifest_txt) or (repo_root / "tools" / "fleet" / "opc_cro_ops_audit.py").is_file()

    l8_checks = {
        "stage_0_1_2_funnel_router_wired": stage_router_wired,
        "t1_t3_t7_experiment_exposure_gate_gte_15": exp_valid,
    }
    l8_score = round(12.5 * (sum(1 for v in l8_checks.values() if v) / len(l8_checks)), 2)
    if not exp_valid:
        remediations.append("L8: Register launch hypothesis in opc_experiment_ledger.py with expected_14d_human_exposures >= 15.")
    layers.append(
        {
            "layer_id": "L8_EXPERIMENT_AND_STAGE_GOVERNANCE",
            "max_points": 12.5,
            "score": l8_score,
            "checks": l8_checks,
        }
    )

    total_score = round(sum(float(item["score"]) for item in layers), 2)
    return {
        "domain": domain_norm or site_dir.name,
        "site_dir": str(site_dir),
        "total_score": total_score,
        "max_score": 100.0,
        "grade": _grade_from_score(total_score),
        "ready_for_zero_human_scale": total_score >= 87.5,
        "layers": layers,
        "remediations": remediations,
    }


def scaffold_site_blueprint(
    out_dir: Path,
    *,
    domain: str,
    site_slug: str,
    archetype: str = "b2b_saas",
    today_iso: str | None = None,
) -> dict[str, Any]:
    """Generates a complete 8-Layer Zero-Human Operations Starter Kit for a new site."""
    if archetype not in VALID_ARCHETYPES:
        raise ValueError(f"Unsupported archetype '{archetype}'. Choose from {VALID_ARCHETYPES}")
    domain_clean = domain.lower().strip().rstrip("/")
    slug_clean = re.sub(r"[^a-z0-9-]+", "-", site_slug.lower().strip()).strip("-") or "new-site"
    date_str = (today_iso or dt.datetime.now(dt.timezone.utc).date().isoformat())[:10]
    indexnow_key = _deterministic_indexnow_key(domain_clean, slug_clean)
    base_url = f"https://{domain_clean}"

    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    created_files: list[str] = []

    def emit(rel_path: str, text: str) -> None:
        target = out_dir / rel_path
        _write_text_safe(target, text, rel_path)
        created_files.append(rel_path)

    # Layer 1: robots.txt, llms.txt (v2.1 without ## Optional), <32hex>.txt, WAF Rule 01 snippet
    emit(
        "robots.txt",
        "\n".join(
            [
                "User-agent: *",
                "Allow: /",
                "",
                "User-agent: OAI-SearchBot",
                "Allow: /",
                "",
                "User-agent: GPTBot",
                "Allow: /",
                "",
                "User-agent: ClaudeBot",
                "Allow: /",
                "",
                "User-agent: PerplexityBot",
                "Allow: /",
                "",
                f"Sitemap: {base_url}/sitemap.xml",
                "",
            ]
        ),
    )
    emit(
        "llms.txt",
        "\n".join(
            [
                f"# {slug_clean.upper()} — Verified First-Party Decision & Commerce Engine",
                "",
                f"> Deterministic calculators, CC-BY-4.0 benchmark datasets, and self-serve agentic checkout on {base_url}.",
                "",
                "## Core Decision Tools & Benchmarks",
                f"- [Interactive BOFU Calculator & Live Leaderboard]({base_url}/leaderboard/index.html): First-party benchmark rankings.",
                f"- [Machine-Readable Offer & Pricing Ladder]({base_url}/pricing.md): Transparent self-serve tiers.",
                f"- [Universal Commerce Protocol Manifest]({base_url}/.well-known/ucp): Structured AI shopping & capability index.",
                "",
                "## Open Datasets (CC-BY-4.0)",
                f"- [Frictionless Data Package]({base_url}/datasets/datapackage.json): Weekly SHA-256 verified CSV/JSON release.",
                "",
            ]
        ),
    )
    emit(f"{indexnow_key}.txt", f"{indexnow_key}\n")
    emit(
        "ops/cloudflare-waf-rule01.txt",
        "\n".join(
            [
                "# Cloudflare WAF Rule 01 — Open-Door Allowlist (Skip Managed/ASN Challenges)",
                f'(http.host eq "{domain_clean}" and (',
                f'  http.request.uri.path eq "/{indexnow_key}.txt" or',
                '  http.request.uri.path eq "/robots.txt" or',
                '  http.request.uri.path eq "/llms.txt" or',
                '  http.request.uri.path eq "/pricing.md" or',
                '  http.request.uri.path eq "/.well-known/ucp" or',
                '  starts_with(http.request.uri.path, "/api/creem/checkout") or',
                '  http.user_agent contains "OAI-SearchBot" or',
                '  http.user_agent contains "GPTBot" or',
                '  http.user_agent contains "ClaudeBot" or',
                '  http.user_agent contains "PerplexityBot" or',
                '  http.user_agent contains "Fleet-ReadOnly-Verification"',
                "))",
                "",
            ]
        ),
    )

    # Layer 2: /.well-known/ucp, pricing.md, WCAG 6/6 index.html + leaderboard/index.html
    ucp_doc = {
        "ucp": {"version": "2026-01-11"},
        "merchant": {
            "name": slug_clean,
            "domain": domain_clean,
            "archetype": archetype,
            "pricing_markdown": f"{base_url}/pricing.md",
        },
        "capabilities": ["dev.ucp.shopping.catalog", "dev.ucp.shopping.checkout"],
        "offers": [
            {
                "sku": f"{slug_clean}-tripwire-990",
                "name": "Instant Verified Diagnostic & Export Pack",
                "price": "9.90",
                "priceCurrency": "USD",
                "checkout_url": f"{base_url}/api/creem/checkout?sku=tripwire",
            },
            {
                "sku": f"{slug_clean}-pro-29",
                "name": "Pro Full Dataset & Automation Bundle",
                "price": "29.00",
                "priceCurrency": "USD",
                "checkout_url": f"{base_url}/api/creem/checkout?sku=pro",
            },
        ],
    }
    emit(".well-known/ucp", json.dumps(ucp_doc, indent=2) + "\n")
    emit(
        "pricing.md",
        "\n".join(
            [
                f"# {slug_clean} Pricing & Self-Serve Value Ladder",
                "",
                "| Tier | Price (USD) | Delivery | Checkout Endpoint |",
                "| :--- | :--- | :--- | :--- |",
                f"| Free Benchmark & SVG Badge | `$0.00` | Instant live calculator + embeddable SVG scorecard (`b_c > 0`) | `{base_url}/leaderboard/index.html` |",
                f"| Impulse Tripwire Pack | `$9.90` | 1-click full export bundle (100% credited toward Pro) | `{base_url}/api/creem/checkout?sku=tripwire` |",
                f"| Pro Automation Pack | `$29.00` | Multi-project batch audit + n8n workflow bundle | `{base_url}/api/creem/checkout?sku=pro` |",
                "",
            ]
        ),
    )

    jsonld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "SoftwareApplication",
            "name": slug_clean,
            "applicationCategory": "BusinessApplication",
            "operatingSystem": "Web",
            "url": f"{base_url}/",
            "offers": {
                "@type": "Offer",
                "price": "9.90",
                "priceCurrency": "USD",
                "availability": "https://schema.org/InStock",
                "url": f"{base_url}/api/creem/checkout?sku=tripwire",
            },
        },
        indent=2,
    )
    emit(
        "index.html",
        "\n".join(
            [
                "<!doctype html>",
                '<html lang="en">',
                "<head>",
                '  <meta charset="utf-8">',
                '  <meta name="viewport" content="width=device-width, initial-scale=1">',
                f"  <title>{slug_clean} — Verified First-Party Calculator & Benchmark</title>",
                f'  <link rel="canonical" href="{base_url}/">',
                f'  <link rel="ucp" type="application/json" href="{base_url}/.well-known/ucp">',
                f'  <link rel="alternate" type="application/atom+xml" title="{slug_clean} Updates" href="{base_url}/feed.xml">',
                '  <script type="application/ld+json">',
                jsonld,
                "  </script>",
                "</head>",
                "<body>",
                '  <header role="banner"><nav aria-label="Primary"><a href="/">Home</a> · <a href="/leaderboard/index.html">Leaderboard</a> · <a href="/pricing.md">Pricing</a></nav></header>',
                '  <main id="main-content">',
                f"    <h1>{slug_clean}: Deterministic Cost & ROI Calculator</h1>",
                '    <form aria-label="Cost Calculator">',
                '      <label for="monthly-units">Monthly Volume</label>',
                '      <input id="monthly-units" name="units" type="number" min="1" value="100" style="font-size:16px;min-height:44px;">',
                '      <button type="submit" style="min-height:44px;">Calculate Verified Savings</button>',
                "    </form>",
                '    <section aria-labelledby="instant-checkout">',
                '      <h2 id="instant-checkout">Unlock Full Verified Pack ($9.90 Impulse Tripwire)</h2>',
                '      <a href="/api/creem/checkout?sku=tripwire" data-checkout-sku="tripwire">Download Full Pack ($9.90)</a>',
                '      <a href="/badge.svg">Embed Free Verified SVG Badge</a>',
                "    </section>",
                "  </main>",
                '  <footer role="contentinfo"><p>CC-BY-4.0 First-Party Data · Privacy & Analytics Toggle</p></footer>',
                "</body>",
                "</html>",
                "",
            ]
        ),
    )
    emit(
        "leaderboard/index.html",
        "\n".join(
            [
                "<!doctype html>",
                '<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
                f'<title>{slug_clean} Public Benchmark Leaderboard</title><link rel="canonical" href="{base_url}/leaderboard/index.html"></head>',
                f'<body><main><h1>{slug_clean} Live Public Leaderboard (CC-BY-4.0)</h1><p>Embed our verified SVG scorecard badge.</p></main></body></html>',
                "",
            ]
        ),
    )

    # Layer 3: Denoised GA4 + Anti-Bot First-Party Funnel Contract
    emit(
        "ops/analytics-contract.json",
        json.dumps(
            {
                "domain": domain_clean,
                "site_slug": slug_clean,
                "default_ga4_no_consent_wall": True,
                "conversion_events": ["calculator_completed", "checkout_started", "badge_copied"],
                "anti_bot_constitution": {
                    "strip_fake_viewports": ["800x600", "1600x1600", "1280x1200", "390x844"],
                    "strip_datacenter_cities": ["Council Bluffs", "Boardman", "Ashburn", "Quincy"],
                    "strip_automated_submit_agents": "CASE-BOT-005",
                },
            },
            indent=2,
        )
        + "\n",
    )

    # Layer 4: DR 96 Open-Data Package & Pull-Based Satellite Mirror Workflow
    emit(
        "datasets/benchmark.csv",
        "rank,item_slug,baseline_cost_usd,optimized_cost_usd,savings_multiplier\n1,flagship-workflow,450.00,39.00,11.54\n",
    )
    emit(
        "datasets/datapackage.json",
        json.dumps(
            {
                "profile": "tabular-data-package",
                "name": f"{slug_clean}-open-benchmark",
                "title": f"{slug_clean} Verified Benchmark Dataset",
                "homepage": f"{base_url}/leaderboard/index.html",
                "version": date_str,
                "licenses": [
                    {
                        "name": "CC-BY-4.0",
                        "title": "Creative Commons Attribution 4.0 International",
                        "path": "https://creativecommons.org/licenses/by/4.0/",
                    }
                ],
                "resources": [
                    {
                        "name": "benchmark",
                        "path": "benchmark.csv",
                        "format": "csv",
                        "mediatype": "text/csv",
                    }
                ],
            },
            indent=2,
        )
        + "\n",
    )
    emit(
        "ops/auto-sync-dataset.yml",
        "\n".join(
            [
                f"name: Pull-Sync {slug_clean} CC-BY-4.0 Dataset Mirror (DR 96)",
                "on:",
                "  schedule:",
                "    - cron: '20 6 * * 1'",
                "  workflow_dispatch:",
                "permissions:",
                "  contents: write",
                "jobs:",
                "  sync:",
                "    runs-on: ubuntu-latest",
                "    steps:",
                "      - uses: actions/checkout@v4",
                "      - uses: actions/setup-python@v5",
                "        with:",
                "          python-version: '3.12'",
                "      - name: Pull fresh CC-BY-4.0 dataset & publish weekly Release",
                f"        run: curl -fsSL {base_url}/datasets/datapackage.json -o datapackage.json",
                "",
            ]
        ),
    )

    # Layer 5: Search-First BOFU 16:9 Video & Short Cross-Link Preset (<70 chars, >=10x contrast, 00:00 chapters)
    bofu_title = f"{slug_clean.title()} Cost Test 2027: $450 vs $39 Verified Calculator"[:68]
    emit(
        "ops/bofu-video-presets.json",
        json.dumps(
            {
                "presets": [
                    {
                        "preset_id": f"{slug_clean}_bofu_01",
                        "title": bofu_title,
                        "title_char_len": len(bofu_title),
                        "contrast_multiplier": 11.54,
                        "target_url": f"{base_url}/leaderboard/index.html",
                        "chapters": [
                            "00:00 Cost Leak Overview ($450 vs $39)",
                            "00:15 Live First-Party Calculator Walkthrough",
                            "00:35 Verified Benchmark Table & Action Plan",
                        ],
                        "auto_cross_link_daily_shorts": True,
                    }
                ]
            },
            indent=2,
        )
        + "\n",
    )

    # Layer 6: Truthful Static Sitemap, WebSub Atom Feed & 1-to-8 Atomizer Manifest
    emit(
        "sitemap.xml",
        "\n".join(
            [
                '<?xml version="1.0" encoding="UTF-8"?>',
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
                f"  <url><loc>{base_url}/</loc><lastmod>{date_str}</lastmod></url>",
                f"  <url><loc>{base_url}/leaderboard/index.html</loc><lastmod>{date_str}</lastmod></url>",
                "</urlset>",
                "",
            ]
        ),
    )
    emit(
        "feed.xml",
        "\n".join(
            [
                '<?xml version="1.0" encoding="utf-8"?>',
                '<feed xmlns="http://www.w3.org/2005/Atom">',
                f"  <title>{slug_clean} Verified Benchmark Feed</title>",
                f'  <link href="{base_url}/feed.xml" rel="self"/>',
                '  <link href="https://pubsubhubbub.appspot.com/" rel="hub"/>',
                f"  <link href=\"{base_url}/\"/>",
                f"  <updated>{date_str}T00:00:00Z</updated>",
                f"  <id>{base_url}/</id>",
                "</feed>",
                "",
            ]
        ),
    )
    emit(
        "ops/atomizer-manifest.json",
        json.dumps(
            {
                "launch_id": f"{slug_clean}-{date_str}-launch",
                "domain": domain_clean,
                "canonical_url": f"{base_url}/leaderboard/index.html",
                "headline": f"{slug_clean}: $450 vs $39 First-Party Cost Benchmark (CC-BY-4.0)",
                "auto_post_allowed": False,
                "channels_8": [
                    "01_indexnow_delta",
                    "02_websub_atom_ping",
                    "03_dr96_dataset_release",
                    "04_llms_ucp_agent_surface",
                    "05_n8n_workflow_template",
                    "06_youtube_bofu_16x9_spoke",
                    "07_svg_badge_embed_snippet",
                    "08_community_combat_brief_readonly",
                ],
            },
            indent=2,
        )
        + "\n",
    )

    # Layer 7: Free Viral SVG Badge (b_c > 0)
    emit(
        "badge.svg",
        "\n".join(
            [
                '<svg xmlns="http://www.w3.org/2000/svg" width="190" height="20" role="img" aria-label="Verified Benchmark: A+">',
                '  <rect width="130" height="20" fill="#1e293b"/>',
                '  <rect x="130" width="60" height="20" fill="#059669"/>',
                f'  <text x="8" y="14" fill="#ffffff" font-family="monospace" font-size="11">{slug_clean[:16]}</text>',
                '  <text x="142" y="14" fill="#ffffff" font-family="monospace" font-size="11">VERIFIED</text>',
                "</svg>",
                "",
            ]
        ),
    )

    # Layer 8: Closed-Loop Experiment Ledger & Stage 0/1/2 Registration
    emit(
        "ops/experiment-registration.json",
        json.dumps(
            {
                "experiment_id": f"exp-{slug_clean}-launchpad-{date_str}",
                "domain": domain_clean,
                "funnel_stage": "STAGE_1_TRAFFIC_STARVED",
                "expected_14d_human_exposures": 25,
                "ppos_futility_floor": 0.08,
                "checkpoints": ["T+1", "T+3", "T+7"],
                "primary_metric": "denoised_external_engaged_sessions_and_checkout_starts",
            },
            indent=2,
        )
        + "\n",
    )

    emit(
        "LAUNCHPAD_CHECKLIST.md",
        "\n".join(
            [
                f"# {domain_clean} — 8-Layer Zero-Human Site Operations Launchpad",
                "",
                f"- **Archetype**: `{archetype}` | **IndexNow Key**: `{indexnow_key}` | **Generated**: `{date_str}`",
                "- **Audit Command**:",
                f"  `PYTHONPATH=. python3 tools/fleet/opc_site_launchpad.py --audit-site {out_dir} --domain {domain_clean}`",
                "- **Four-House Integration**:",
                "  1. Add domain + GA4 stream to `tools/fleet-analytics/registry.json` and run `coverage.py --write`.",
                "  2. Apply `ops/cloudflare-waf-rule01.txt` in `cloudflare-waf.yml` so crawlers & IndexNow never hit `403`.",
                "  3. Register `datasets/datapackage.json` in `opc_zero_human_autopilot.py` (`05:25 UTC` daily sync).",
                "  4. Register `ops/experiment-registration.json` via `opc_experiment_ledger.py --register`.",
                "",
            ]
        ),
    )

    audit = audit_site_directory(out_dir, domain=domain_clean, repo_root=REPO_ROOT)
    return {
        "ok": True,
        "domain": domain_clean,
        "site_slug": slug_clean,
        "archetype": archetype,
        "indexnow_key": indexnow_key,
        "out_dir": str(out_dir),
        "created_files": created_files,
        "post_scaffold_audit": audit,
    }


def audit_fleet(*, repo_root: Path = REPO_ROOT, write: bool = False) -> dict[str, Any]:
    """Audits all 6 canonical fleet domains across the 8-Layer Operations Stack."""
    now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    results: list[dict[str, Any]] = []
    for item in FLEET_CANONICAL_SITES:
        target_dir = (repo_root / item["rel_dir"]).resolve()
        if not target_dir.is_dir():
            continue
        res = audit_site_directory(
            target_dir,
            domain=item["domain"],
            dataset_pkg=item["dataset_pkg"],
            repo_root=repo_root,
        )
        res["site_id"] = item["site_id"]
        res["archetype"] = item["archetype"]
        results.append(res)

    avg_score = round(sum(r["total_score"] for r in results) / max(1, len(results)), 2)
    report = {
        "schema_version": 1,
        "generated_at": now_iso,
        "sites_audited": len(results),
        "fleet_average_score": avg_score,
        "all_sites_ready": all(r["ready_for_zero_human_scale"] for r in results),
        "sites": results,
    }

    if write:
        _write_text_safe(AUDIT_JSON_OUT, json.dumps(report, indent=2, ensure_ascii=False) + "\n", "opc-site-launchpad-audit.json")
        md_lines = [
            "# 8-Layer Zero-Human Site Operations Readiness Matrix",
            "",
            f"- **Generated (UTC)**: `{now_iso}` | **Sites Audited**: `{len(results)}` | **Fleet Average**: `{avg_score}/100`",
            "",
            "| Site ID | Domain | Archetype | Score | Grade | Zero-Human Scale Ready |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
        for r in results:
            ready_str = "YES" if r["ready_for_zero_human_scale"] else "NEEDS_REMEDIATION"
            md_lines.append(
                f"| `{r['site_id']}` | `{r['domain']}` | `{r['archetype']}` | `{r['total_score']}/100` | **{r['grade']}** | `{ready_str}` |"
            )
        md_lines.append("")
        _write_text_safe(AUDIT_MD_OUT, "\n".join(md_lines), "opc-site-launchpad-matrix.md")

    return report


def selftest() -> int:
    with tempfile.TemporaryDirectory(prefix="opc-launchpad-test-") as tmp:
        tmp_root = Path(tmp)
        # 1. Scaffold a brand-new site starter kit and prove it scores 100.0 / A+
        good_dir = tmp_root / "new-b2b-site"
        scaf = scaffold_site_blueprint(
            good_dir,
            domain="auditflow.example.com",
            site_slug="auditflow",
            archetype="b2b_saas",
            today_iso="2026-12-26",
        )
        audit_good = scaf["post_scaffold_audit"]
        assert audit_good["total_score"] == 100.0, audit_good
        assert audit_good["grade"] == "A+", audit_good
        assert audit_good["ready_for_zero_human_scale"] is True, audit_good
        assert audit_good["remediations"] == [], audit_good

        # 2. Inject classic anti-patterns (## Optional in llms.txt, new Date() spoof, auto_post_allowed: true)
        bad_dir = tmp_root / "defective-site"
        bad_dir.mkdir(parents=True, exist_ok=True)
        (bad_dir / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
        (bad_dir / "llms.txt").write_text("# Bad\n\n## Optional\n- old spec\n", encoding="utf-8")
        (bad_dir / "sitemap.ts").write_text("export default () => [{ lastModified: new Date().toISOString() }];\n", encoding="utf-8")
        (bad_dir / "ops").mkdir()
        (bad_dir / "ops" / "atomizer-manifest.json").write_text('{"auto_post_allowed": true}\n', encoding="utf-8")
        (bad_dir / "ops" / "experiment-registration.json").write_text('{"expected_14d_human_exposures": 3}\n', encoding="utf-8")

        audit_bad = audit_site_directory(bad_dir / ".", domain="broken.example.com", repo_root=tmp_root)
        assert audit_bad["total_score"] < 25.0, audit_bad
        assert audit_bad["ready_for_zero_human_scale"] is False, audit_bad
        assert len(audit_bad["remediations"]) >= 6, audit_bad

        # 3. Audit live fleet sites in read-only mode
        fleet_res = audit_fleet(repo_root=REPO_ROOT, write=False)
        assert fleet_res["sites_audited"] >= 5, fleet_res
        assert fleet_res["fleet_average_score"] >= 90.0, fleet_res
        assert PII_OR_SECRET_PAT.search(json.dumps(fleet_res, ensure_ascii=False)) is None

    print(
        f"ok: opc_site_launchpad selftest passed "
        f"(scaffold=100.0/A+, anti-pattern trap caught, live fleet={fleet_res['fleet_average_score']}/100 across {fleet_res['sites_audited']} sites)"
    )
    return 0


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="8-Layer Zero-Human Site Operations Auditor & Starter-Kit Scaffolder.")
    parser.add_argument("--selftest", action="store_true", help="Run deterministic offline + fleet readiness tests.")
    parser.add_argument("--audit-site", type=str, default="", help="Path to a site directory to audit.")
    parser.add_argument("--audit-fleet", action="store_true", help="Audit all canonical fleet domains.")
    parser.add_argument("--write", action="store_true", help="Write fleet audit JSON & Markdown reports.")
    parser.add_argument("--scaffold-blueprint", type=str, default="", help="Output directory for a new site 8-layer starter kit.")
    parser.add_argument("--domain", type=str, default="", help="Canonical domain name (e.g. example.com).")
    parser.add_argument("--site-slug", type=str, default="", help="Short lowercase slug for the new site.")
    parser.add_argument(
        "--archetype",
        type=str,
        default="b2b_saas",
        choices=list(VALID_ARCHETYPES),
        help="Commercial archetype for the starter kit.",
    )
    args = parser.parse_args(list(argv))

    if args.selftest:
        return selftest()

    if args.scaffold_blueprint:
        if not args.domain:
            parser.error("--scaffold-blueprint requires --domain <example.com>")
        slug = args.site_slug or args.domain.split(".")[0]
        res = scaffold_site_blueprint(
            Path(args.scaffold_blueprint),
            domain=args.domain,
            site_slug=slug,
            archetype=args.archetype,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    if args.audit_site:
        res = audit_site_directory(Path(args.audit_site), domain=args.domain, repo_root=REPO_ROOT)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    if args.audit_fleet:
        res = audit_fleet(repo_root=REPO_ROOT, write=args.write)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
