#!/usr/bin/env python3
"""Canonical GA4-First Truth Snapshot Producer for MOSS-CEO & all 4 OPC Houses.

Owner directive (2026-12-20): Every one of the 4 scheduled houses (21:00 Rainmaker,
22:00 IC Supervisor, 23:00 MOSS-CEO, 07:00 Growth-CRO) MUST inspect strictly-denoised
GA4 truth BEFORE choosing priorities, grading bets, or allocating compute.

What this tool produces (strictly zero-PII aggregate metrics only):
  - data/opc-ga4-truth.json
  - docs/opc-ga4-truth.md

Measurement discipline:
  - Closed UTC windows ending yesterday: curr 28d (28daysAgo..yesterday),
    prev 28d (56daysAgo..29daysAgo), and curr 7d (7daysAgo..yesterday).
  - Strips fake viewports, datacenter cities, Direct+Linux+1440x900, and Direct+390x844
    via tools/fleet-reporting/denoised_ga4.py.
  - Primary ranking metric is strictly External Non-Direct Engaged Sessions (ext_engS)
    + Google Organic users + Commercial Action Events, insulating decisions from the
    residual Direct + Windows + 1920x1080 bot cluster (explicitly audited separately).
  - SiteReady (569305475) runs cookieless Consent Mode v2 (GA4 engagedSessions=0 is a
    cookieless artifact); always pair with DB_EU.sr_edge_funnel_events (human_icp_buyer).
  - Computes transparent Bayesian Beta-Binomial 30d/90d conversion probabilities and
    expected monthly USD revenue per engine.

Usage:
  python3 tools/fleet/opc_ga4_truth.py --selftest
  python3 tools/fleet/opc_ga4_truth.py --write
  python3 tools/fleet/opc_ga4_truth.py --check-fresh --max-age-hours 36
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REPORTING_DIR = ROOT / "tools" / "fleet-reporting"
if str(REPORTING_DIR) not in sys.path:
    sys.path.insert(0, str(REPORTING_DIR))

from denoised_ga4 import (  # noqa: E402
    AUTOMATIC_NOISE_EVENTS,
    build_clean_filter,
    build_direct_win1920_audit_filter,
    build_external_non_direct_filter,
    run_denoised_query,
)
from google_ga4 import GoogleReader, ReadFailure  # noqa: E402

SCHEMA_VERSION = 1
OUT_JSON = ROOT / "data" / "opc-ga4-truth.json"
OUT_MD = ROOT / "docs" / "opc-ga4-truth.md"

PII_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|AIza[0-9A-Za-z\-_]{30,}|BEGIN PRIVATE KEY")

BASE_METRICS = [
    {"name": m}
    for m in ("activeUsers", "sessions", "engagedSessions", "userEngagementDuration", "screenPageViews", "eventCount")
]

ENGINE_SPECS: tuple[dict[str, Any], ...] = (
    {
        "engine_id": "E1_getecoback_de_au",
        "label": "getecoback.com (DE/AU Affiliate)",
        "property_id": "544688614",
        "hosts": ("getecoback.com", "www.getecoback.com"),
        "cookieless": False,
        "commercial_events": ("affiliate_click", "affiliate_outbound_click", "popup_click", "shortcode_jump", "tool_complete", "buyer_result"),
    },
    {
        "engine_id": "E2_siteready_b2b",
        "label": "siteready.agiscorecard.com (B2B Creem)",
        "property_id": "569305475",
        "hosts": ("siteready.agiscorecard.com",),
        "cookieless": True,
        "commercial_events": ("sr_audit_viewed", "sr_audit_engaged", "sr_pricing_cta_clicked", "sr_checkout_started", "purchase"),
    },
    {
        "engine_id": "E3_thedollscout_us",
        "label": "thedollscout.com (US Collector Affiliate)",
        "property_id": "547130808",
        "hosts": ("thedollscout.com", "www.thedollscout.com"),
        "cookieless": False,
        "commercial_events": ("affiliate_click", "affiliate_outbound_click", "collector_checklist_save", "collector_odds_complete", "fleet_account_entry"),
    },
    {
        "engine_id": "E4_buysomething_sourceradar",
        "label": "source.agiscorecard.com (Creem $29/$39)",
        "property_id": "571005029",
        "legacy_property_id": "541489054",  # pre-2026-12-19 split; merged until 28d fully rolls onto 571005029
        "hosts": ("source.agiscorecard.com",),
        "cookieless": False,
        "commercial_events": ("sourceradar_checkout_click", "sourceradar_sample_csv", "sourceradar_calc_use", "sourceradar_pick_open", "checkout_quote_click", "tool_use_verified", "purchase"),
    },
    {
        "engine_id": "E5_baipiaoji",
        "label": "baipiaoji.com (AI Directory)",
        "property_id": "547077892",
        "hosts": ("baipiaoji.com", "www.baipiaoji.com"),
        "cookieless": False,
        "commercial_events": ("click_tool", "ai_video_outbound", "tool_submit_verified", "sponsor_cta_click", "badge_verified", "purchase"),
    },
    {
        "engine_id": "F0_agiscorecard_feeder",
        "label": "agiscorecard.com (Authority Feeder)",
        "property_id": "541489054",
        "hosts": ("agiscorecard.com", "www.agiscorecard.com"),
        "cookieless": False,
        "commercial_events": ("siteready_audit_cta_click", "tool_use_verified", "tool_click", "invest_tool_click"),
    },
)


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _poisson_ge1(lam: float) -> float:
    return round((1.0 - math.exp(-max(0.0, lam))) * 100.0, 1)


def _pct_delta(curr: int, prev: int) -> float | None:
    if prev <= 0:
        return None
    return round(((curr - prev) / prev) * 100.0, 1)


def _merge_summaries(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    if not b:
        return dict(a)
    if not a:
        return dict(b)
    out = {}
    for k in ("activeUsers", "sessions", "engagedSessions", "screenPageViews", "eventCount"):
        out[k] = int(a.get(k, 0)) + int(b.get(k, 0))
    dur = round(float(a.get("userEngagementDuration", 0.0)) + float(b.get("userEngagementDuration", 0.0)), 2)
    out["userEngagementDuration"] = dur
    out["avgEngagementSeconds"] = round(dur / out["activeUsers"], 1) if out["activeUsers"] > 0 else 0.0
    return out


def _safe_run(reader: Any, pid: str, body: dict[str, Any], limit: int = 20) -> list[dict[str, Any]]:
    return run_denoised_query(reader, pid, body, limit=limit)


def _load_json_safe(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _bpj_affiliate_wired_count() -> tuple[int, int]:
    p = ROOT / "sites" / "baipiaoji" / "data" / "tools.json"
    if not p.exists():
        return 0, 0
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        items = raw if isinstance(raw, list) else (raw.get("tools") or [])
        wired = sum(1 for t in items if isinstance(t, dict) and str(t.get("affiliate") or "").strip())
        return wired, len(items)
    except Exception:
        return 0, 0


def compute_conversion_forecast(
    engine_id: str,
    ext_users_28d: int,
    commercial_events: dict[str, int],
    *,
    bpj_aff_wired: int = 0,
    sr_human_icp_28d: int | None = None,
) -> dict[str, Any]:
    """Transparent Bayesian Beta-Binomial conversion probability & expected monthly USD."""
    scale_30 = 30.0 / 28.0
    if engine_id == "E1_getecoback_de_au":
        clicks = int(commercial_events.get("affiliate_click", 0))
        # Empirical Amazon DE PartnerNet prior: 20/528 = 3.79%, avg €1.54 (~$1.67)
        amz_cvr = (2.0 + 20.0) / (50.0 + 528.0)  # 0.0381
        clicks_30d = max(0.0, clicks * scale_30)
        lam = clicks_30d * amz_cvr
        return {
            "model": "amazon_de_partnernet_empirical",
            "expected_orders_30d": round(lam, 3),
            "p_ge1_order_30d_pct": _poisson_ge1(lam),
            "p_ge1_order_90d_pct": _poisson_ge1(lam * 3.0),
            "expected_monthly_usd": round(lam * 1.67, 2),
            "note": f"Observed {clicks} ext affiliate clicks/28d x 3.81% PartnerNet CVR x $1.67 avg",
        }
    if engine_id == "E2_siteready_b2b":
        # Cookieless GA4 undercounts; prefer sr_audit_viewed from GA4/D1
        icp_28d = sr_human_icp_28d if sr_human_icp_28d is not None else int(commercial_events.get("sr_audit_viewed", 0))
        # Beta(0.75, 49.25) prior ~1.5% updated with 0 paid / icp_28d
        cvr = 0.75 / (50.0 + max(0, icp_28d))
        lam = icp_28d * scale_30 * cvr
        return {
            "model": "b2b_creem_high_ticket_bayesian",
            "expected_orders_30d": round(lam, 3),
            "p_ge1_order_30d_pct": _poisson_ge1(lam),
            "p_ge1_order_90d_pct": _poisson_ge1(lam * 3.0),
            "expected_monthly_usd": round(lam * 150.0, 2),
            "note": f"Observed {icp_28d} human ICP audit views/28d x {cvr*100:.2f}% posterior CVR x $150 blended ticket",
        }
    if engine_id == "E3_thedollscout_us":
        clicks = int(commercial_events.get("affiliate_click", 0)) + int(commercial_events.get("affiliate_outbound_click", 0))
        ctr = (0.5 + clicks) / (20.0 + max(0, ext_users_28d))
        lam = ext_users_28d * scale_30 * ctr * 0.055
        return {
            "model": "amazon_us_collector_bayesian",
            "expected_orders_30d": round(lam, 3),
            "p_ge1_order_30d_pct": _poisson_ge1(lam),
            "p_ge1_order_90d_pct": _poisson_ge1(lam * 3.0),
            "expected_monthly_usd": round(lam * 1.20, 2),
            "note": f"Observed {clicks} affiliate clicks/{ext_users_28d} ext users (CTR post {ctr*100:.2f}%) x 5.5% US toy CVR x $1.20",
        }
    if engine_id == "E4_buysomething_sourceradar":
        # Beta(1.0, 39.0) prior 2.5% updated with 0 paid / max(ext_users_28d, 16)
        cvr = 1.0 / (40.0 + max(ext_users_28d, 16))
        lam = ext_users_28d * scale_30 * cvr
        return {
            "model": "creem_importer_pack_bayesian",
            "expected_orders_30d": round(lam, 3),
            "p_ge1_order_30d_pct": _poisson_ge1(lam),
            "p_ge1_order_90d_pct": _poisson_ge1(lam * 3.0),
            "expected_monthly_usd": round(lam * 32.0, 2),
            "note": f"Observed {ext_users_28d} ext AI/search users/28d x {cvr*100:.2f}% posterior CVR x $32 avg ($29/$39)",
        }
    if engine_id == "E5_baipiaoji":
        # Sponsor paywall empirically 0/265 (0.16%); affiliate 0% while 0 tools wired
        submits = int(commercial_events.get("tool_submit_verified", 0))
        sponsor_cvr = 0.5 / (50.0 + 265.0)  # 0.00159
        lam_sponsor = max(submits, 3) * scale_30 * sponsor_cvr
        aff_clicks = int(commercial_events.get("ai_video_outbound", 0)) if bpj_aff_wired > 0 else 0
        lam_aff = aff_clicks * scale_30 * 0.03 if bpj_aff_wired > 0 else 0.0
        lam = lam_sponsor + lam_aff
        return {
            "model": "bpj_dual_path_bayesian",
            "expected_orders_30d": round(lam, 3),
            "p_ge1_order_30d_pct": _poisson_ge1(lam),
            "p_ge1_order_90d_pct": _poisson_ge1(lam * 3.0),
            "expected_monthly_usd": round(lam_sponsor * 15.0 + lam_aff * 12.0, 2),
            "note": f"Sponsor 0/265 empirical (0.16%); affiliate links wired={bpj_aff_wired}",
        }
    return {
        "model": "authority_feeder_only",
        "expected_orders_30d": 0.0,
        "p_ge1_order_30d_pct": 0.0,
        "p_ge1_order_90d_pct": 0.0,
        "expected_monthly_usd": 0.0,
        "note": "Authority feeder to SiteReady/SourceRadar",
    }


def _collect_single_property(reader: Any, pid: str, hosts: tuple[str, ...]) -> dict[str, Any]:
    w28 = [{"startDate": "28daysAgo", "endDate": "yesterday"}]
    wp28 = [{"startDate": "56daysAgo", "endDate": "29daysAgo"}]
    w7 = [{"startDate": "7daysAgo", "endDate": "yesterday"}]

    raw_f = {"filter": {"fieldName": "hostName", "inListFilter": {"values": list(hosts)}}}
    clean_f = build_clean_filter(hosts)
    ext_f = build_external_non_direct_filter(hosts)
    w19_f = build_direct_win1920_audit_filter(hosts)

    raw_28 = (_safe_run(reader, pid, {"dateRanges": w28, "metrics": BASE_METRICS, "dimensionFilter": raw_f}, 5) or [{}])[0]
    clean_28 = (_safe_run(reader, pid, {"dateRanges": w28, "metrics": BASE_METRICS, "dimensionFilter": clean_f}, 5) or [{}])[0]
    ext_28 = (_safe_run(reader, pid, {"dateRanges": w28, "metrics": BASE_METRICS, "dimensionFilter": ext_f}, 5) or [{}])[0]
    ext_p28 = (_safe_run(reader, pid, {"dateRanges": wp28, "metrics": BASE_METRICS, "dimensionFilter": ext_f}, 5) or [{}])[0]
    ext_7 = (_safe_run(reader, pid, {"dateRanges": w7, "metrics": BASE_METRICS, "dimensionFilter": ext_f}, 5) or [{}])[0]
    win1920_28 = (_safe_run(reader, pid, {"dateRanges": w28, "metrics": BASE_METRICS, "dimensionFilter": w19_f}, 5) or [{}])[0]

    sources_ext = _safe_run(
        reader,
        pid,
        {
            "dateRanges": w28,
            "dimensions": [{"name": "sessionSourceMedium"}],
            "metrics": [{"name": "activeUsers"}, {"name": "engagedSessions"}, {"name": "userEngagementDuration"}],
            "dimensionFilter": ext_f,
            "orderBys": [{"metric": {"metricName": "activeUsers"}, "desc": True}],
        },
        limit=10,
    )
    countries_ext = _safe_run(
        reader,
        pid,
        {
            "dateRanges": w28,
            "dimensions": [{"name": "country"}],
            "metrics": [{"name": "activeUsers"}, {"name": "engagedSessions"}, {"name": "userEngagementDuration"}],
            "dimensionFilter": ext_f,
            "orderBys": [{"metric": {"metricName": "activeUsers"}, "desc": True}],
        },
        limit=8,
    )
    events_ext = _safe_run(
        reader,
        pid,
        {
            "dateRanges": w28,
            "dimensions": [{"name": "eventName"}],
            "metrics": [{"name": "eventCount"}, {"name": "activeUsers"}],
            "dimensionFilter": {
                "andGroup": {
                    "expressions": [
                        ext_f,
                        {"notExpression": {"filter": {"fieldName": "eventName", "inListFilter": {"values": list(AUTOMATIC_NOISE_EVENTS)}}}},
                    ]
                }
            },
            "orderBys": [{"metric": {"metricName": "eventCount"}, "desc": True}],
        },
        limit=20,
    )
    events_clean = _safe_run(
        reader,
        pid,
        {
            "dateRanges": w28,
            "dimensions": [{"name": "eventName"}],
            "metrics": [{"name": "eventCount"}, {"name": "activeUsers"}],
            "dimensionFilter": {
                "andGroup": {
                    "expressions": [
                        clean_f,
                        {"notExpression": {"filter": {"fieldName": "eventName", "inListFilter": {"values": list(AUTOMATIC_NOISE_EVENTS)}}}},
                    ]
                }
            },
            "orderBys": [{"metric": {"metricName": "eventCount"}, "desc": True}],
        },
        limit=20,
    )
    return {
        "raw_28d": raw_28,
        "clean_28d": clean_28,
        "external_28d": ext_28,
        "external_prev28d": ext_p28,
        "external_7d": ext_7,
        "direct_win1920_audit_28d": win1920_28,
        "top_external_sources_28d": sources_ext,
        "top_external_countries_28d": countries_ext,
        "external_events_28d": events_ext,
        "clean_events_28d": events_clean,
    }


def collect_ga4_truth(reader: Any | None = None) -> dict[str, Any]:
    try:
        reader = reader or GoogleReader()
    except ReadFailure as error:
        return {
            "schema_version": SCHEMA_VERSION,
            "generated_at": _utc_now(),
            "status": "failure",
            "error": str(error),
            "engines": {},
        }

    bpj_wired, bpj_total = _bpj_affiliate_wired_count()
    engines_out: dict[str, Any] = {}
    all_ok = True

    for spec in ENGINE_SPECS:
        eid = spec["engine_id"]
        pid = spec["property_id"]
        hosts = spec["hosts"]
        try:
            primary = _collect_single_property(reader, pid, hosts)
            legacy_pid = spec.get("legacy_property_id")
            if legacy_pid:
                legacy = _collect_single_property(reader, legacy_pid, hosts)
                for key in ("raw_28d", "clean_28d", "external_28d", "external_prev28d", "external_7d", "direct_win1920_audit_28d"):
                    primary[key] = _merge_summaries(primary[key], legacy[key])
                if not primary["top_external_sources_28d"]:
                    primary["top_external_sources_28d"] = legacy["top_external_sources_28d"]
                if not primary["top_external_countries_28d"]:
                    primary["top_external_countries_28d"] = legacy["top_external_countries_28d"]
                if not primary["external_events_28d"]:
                    primary["external_events_28d"] = legacy["external_events_28d"]
                if not primary["clean_events_28d"]:
                    primary["clean_events_28d"] = legacy["clean_events_28d"]

            google_u = 0
            google_eng = 0
            for src in primary["top_external_sources_28d"]:
                sm = str(src.get("sessionSourceMedium") or "").lower()
                if sm.startswith("google / organic"):
                    google_u += int(src.get("activeUsers") or 0)
                    google_eng += int(src.get("engagedSessions") or 0)

            ext_ev_map = {str(r.get("eventName")): int(r.get("eventCount") or 0) for r in primary["external_events_28d"]}
            clean_ev_map = {str(r.get("eventName")): int(r.get("eventCount") or 0) for r in primary["clean_events_28d"]}
            comm_ev = {ev: ext_ev_map.get(ev, clean_ev_map.get(ev, 0)) for ev in spec["commercial_events"] if ext_ev_map.get(ev, clean_ev_map.get(ev, 0)) > 0}

            ext_u = int(primary["external_28d"].get("activeUsers") or 0)
            ext_eng = int(primary["external_28d"].get("engagedSessions") or 0)
            prev_u = int(primary["external_prev28d"].get("activeUsers") or 0)
            prev_eng = int(primary["external_prev28d"].get("engagedSessions") or 0)

            forecast = compute_conversion_forecast(
                eid,
                ext_u,
                comm_ev,
                bpj_aff_wired=bpj_wired,
                sr_human_icp_28d=clean_ev_map.get("sr_audit_viewed") if spec["cookieless"] else None,
            )
            engines_out[eid] = {
                "status": "success",
                "label": spec["label"],
                "property_id": pid,
                "legacy_property_id": legacy_pid,
                "hosts": list(hosts),
                "cookieless_consent_mode": bool(spec["cookieless"]),
                "raw_28d_users": int(primary["raw_28d"].get("activeUsers") or 0),
                "strict_28d_users": int(primary["clean_28d"].get("activeUsers") or 0),
                "external_28d": {
                    "activeUsers": ext_u,
                    "sessions": int(primary["external_28d"].get("sessions") or 0),
                    "engagedSessions": ext_eng,
                    "avgEngagementSeconds": float(primary["external_28d"].get("avgEngagementSeconds") or 0.0),
                    "screenPageViews": int(primary["external_28d"].get("screenPageViews") or 0),
                },
                "external_prev28d": {
                    "activeUsers": prev_u,
                    "engagedSessions": prev_eng,
                },
                "external_7d": {
                    "activeUsers": int(primary["external_7d"].get("activeUsers") or 0),
                    "engagedSessions": int(primary["external_7d"].get("engagedSessions") or 0),
                },
                "mom_delta_pct": {
                    "external_users": _pct_delta(ext_u, prev_u),
                    "external_engaged_sessions": _pct_delta(ext_eng, prev_eng),
                },
                "google_organic_28d": {"activeUsers": google_u, "engagedSessions": google_eng},
                "direct_win1920_bot_cluster_28d": {
                    "activeUsers": int(primary["direct_win1920_audit_28d"].get("activeUsers") or 0),
                    "engagedSessions": int(primary["direct_win1920_audit_28d"].get("engagedSessions") or 0),
                    "avgEngagementSeconds": float(primary["direct_win1920_audit_28d"].get("avgEngagementSeconds") or 0.0),
                },
                "top_external_sources_28d": primary["top_external_sources_28d"][:6],
                "top_external_countries_28d": primary["top_external_countries_28d"][:5],
                "commercial_events_28d": comm_ev,
                "conversion_forecast": forecast,
            }
            if eid == "E5_baipiaoji":
                engines_out[eid]["affiliate_links_wired"] = {"wired": bpj_wired, "total_tools": bpj_total}
        except ReadFailure as error:
            all_ok = False
            engines_out[eid] = {"status": "failure", "label": spec["label"], "property_id": pid, "error": str(error)}

    total_win1920 = sum(
        int((v.get("direct_win1920_bot_cluster_28d") or {}).get("activeUsers") or 0)
        for v in engines_out.values()
        if v.get("status") == "success"
    )
    ranking_by_ext_eng = sorted(
        [
            {"engine_id": k, "ext_engaged_28d": v["external_28d"]["engagedSessions"], "google_organic_users": v["google_organic_28d"]["activeUsers"], "expected_monthly_usd": v["conversion_forecast"]["expected_monthly_usd"], "p_30d_ge1_pct": v["conversion_forecast"]["p_ge1_order_30d_pct"]}
            for k, v in engines_out.items()
            if v.get("status") == "success" and not k.startswith("F0_")
        ],
        key=lambda x: (-x["expected_monthly_usd"], -x["ext_engaged_28d"]),
    )
    report = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": _utc_now(),
        "status": "success" if all_ok else "partial",
        "window": {"curr_28d": "28daysAgo..yesterday", "prev_28d": "56daysAgo..29daysAgo", "curr_7d": "7daysAgo..yesterday"},
        "governance_mandate": "Owner directive 2026-12-20: All 4 OPC houses (21:00 Rainmaker, 22:00 IC, 23:00 MOSS-CEO, 07:00 CRO) MUST read this GA4-First truth snapshot BEFORE making priority, bet, or allocation decisions.",
        "fleet_diagnostics": {
            "residual_direct_win1920_users_28d": total_win1920,
            "bpj_affiliate_links_wired": bpj_wired,
            "bpj_total_tools": bpj_total,
            "ranking_by_expected_usd": ranking_by_ext_eng,
        },
        "engines": engines_out,
    }
    serialized = json.dumps(report, ensure_ascii=False)
    if PII_PATTERN.search(serialized):
        raise RuntimeError("PII or secret material detected in GA4 truth output; aborting write.")
    return report


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# OPC GA4-First Truth Snapshot (4-House Mandatory Startup Read)",
        "",
        f"- **Generated (UTC)**: `{report.get('generated_at')}` | **Status**: `{report.get('status')}`",
        f"- **Windows**: Closed UTC ending yesterday (`28daysAgo..yesterday` vs `56daysAgo..29daysAgo`)",
        f"- **Residual Bot Warning**: `Direct + Windows + 1920x1080` cluster = `{(report.get('fleet_diagnostics') or {}).get('residual_direct_win1920_users_28d', 0)}` users/28d (excluded from primary External Non-Direct ranking).",
        "",
        "| Engine | Ext Users 28d (MoM) | Ext Engaged | Avg Dwell | Google Org | Commercial Events (28d) | P(>=1 in 30d) | E[Monthly USD] |",
        "| --- | --- | ---: | ---: | ---: | --- | ---: | ---: |",
    ]
    for eid, data in (report.get("engines") or {}).items():
        if data.get("status") != "success":
            lines.append(f"| `{eid}` | ERROR `{data.get('error')}` | - | - | - | - | - | - |")
            continue
        ext = data["external_28d"]
        mom = (data.get("mom_delta_pct") or {}).get("external_users")
        mom_s = f" ({mom:+.1f}%)" if mom is not None else ""
        g_u = (data.get("google_organic_28d") or {}).get("activeUsers", 0)
        evs = ", ".join(f"{k}:{v}" for k, v in list((data.get("commercial_events_28d") or {}).items())[:4]) or "none"
        fc = data["conversion_forecast"]
        note_tag = " *(cookieless -> pair w/ DB_EU)*" if data.get("cookieless_consent_mode") else ""
        lines.append(
            f"| `{eid}`{note_tag} | **{ext['activeUsers']}**{mom_s} | {ext['engagedSessions']} | {ext['avgEngagementSeconds']}s | {g_u} | `{evs}` | **{fc['p_ge1_order_30d_pct']}%** | **${fc['expected_monthly_usd']:.2f}** |"
        )
    lines.append("")
    return "\n".join(lines)


def check_fresh(path: Path = OUT_JSON, max_age_hours: float = 36.0) -> tuple[bool, str]:
    if not path.exists():
        return False, f"missing {path.relative_to(ROOT)}"
    data = _load_json_safe(path)
    ts = str(data.get("generated_at") or "")
    if not ts or data.get("status") not in ("success", "partial"):
        return False, f"invalid status={data.get('status')} generated_at={ts}"
    parsed = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    age_h = (dt.datetime.now(dt.timezone.utc) - parsed).total_seconds() / 3600.0
    if age_h > max_age_hours:
        return False, f"stale ({age_h:.1f}h > {max_age_hours}h)"
    return True, f"fresh ({age_h:.1f}h old, status={data.get('status')})"


def run_selftest() -> int:
    class _FixtureReader:
        def request(self, api: str, path: str, body: dict[str, Any] | None = None, params: Any = None) -> dict[str, Any]:
            dims = [d["name"] for d in (body or {}).get("dimensions", [])]
            mets = [m["name"] for m in (body or {}).get("metrics", [])]
            if not dims:
                vals = {"activeUsers": "50", "sessions": "60", "engagedSessions": "35", "userEngagementDuration": "3500.0", "screenPageViews": "80", "eventCount": "250"}
                return {"dimensionHeaders": [], "metricHeaders": [{"name": m} for m in mets], "rows": [{"dimensionValues": [], "metricValues": [{"value": vals[m]} for m in mets]}]}
            if dims == ["sessionSourceMedium"]:
                return {"dimensionHeaders": [{"name": "sessionSourceMedium"}], "metricHeaders": [{"name": m} for m in mets], "rows": [{"dimensionValues": [{"value": "google / organic"}], "metricValues": [{"value": "20"}, {"value": "15"}, {"value": "1200.0"}][: len(mets)]}]}
            if dims == ["country"]:
                return {"dimensionHeaders": [{"name": "country"}], "metricHeaders": [{"name": m} for m in mets], "rows": [{"dimensionValues": [{"value": "United States"}], "metricValues": [{"value": "25"}, {"value": "18"}, {"value": "1400.0"}][: len(mets)]}]}
            return {"dimensionHeaders": [{"name": "eventName"}], "metricHeaders": [{"name": m} for m in mets], "rows": [{"dimensionValues": [{"value": "affiliate_click"}], "metricValues": [{"value": "10"}, {"value": "8"}][: len(mets)]}]}

    rep = collect_ga4_truth(reader=_FixtureReader())
    assert rep["status"] == "success", rep
    assert len(rep["engines"]) == len(ENGINE_SPECS)
    assert rep["engines"]["E3_thedollscout_us"]["google_organic_28d"]["activeUsers"] == 20
    assert rep["engines"]["E1_getecoback_de_au"]["conversion_forecast"]["p_ge1_order_30d_pct"] > 20.0
    assert rep["engines"]["E5_baipiaoji"]["conversion_forecast"]["p_ge1_order_30d_pct"] < 5.0
    md = render_markdown(rep)
    assert "OPC GA4-First Truth Snapshot" in md
    assert "E3_thedollscout_us" in md
    print(f"ok: opc_ga4_truth selftest passed ({len(ENGINE_SPECS)} engines, zero-PII, Bayesian forecast, Direct Win1920 audit)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate GA4-First Truth Snapshot for MOSS + all 4 OPC houses")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--write", action="store_true", help="Query live GA4 and write data/opc-ga4-truth.json + docs/opc-ga4-truth.md")
    ap.add_argument("--check-fresh", action="store_true")
    ap.add_argument("--max-age-hours", type=float, default=36.0)
    args = ap.parse_args()

    if args.selftest:
        return run_selftest()
    if args.check_fresh:
        ok, msg = check_fresh(max_age_hours=args.max_age_hours)
        print(f"ga4_truth_fresh={ok}: {msg}")
        return 0 if ok else 1

    rep = collect_ga4_truth()
    if args.write:
        if rep.get("status") == "failure":
            print(json.dumps(rep, indent=2, ensure_ascii=False))
            return 1
        OUT_JSON.write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        OUT_MD.write_text(render_markdown(rep), encoding="utf-8")
    print(json.dumps({"status": rep.get("status"), "generated_at": rep.get("generated_at"), "ranking": (rep.get("fleet_diagnostics") or {}).get("ranking_by_expected_usd")}, indent=2, ensure_ascii=False))
    return 0 if rep.get("status") in ("success", "partial") else 1


if __name__ == "__main__":
    raise SystemExit(main())
