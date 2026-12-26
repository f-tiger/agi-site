#!/usr/bin/env python3
"""Canonical GA4-First v2 Daily Page-Level Operator Engine for MOSS-CEO & all 4 OPC Houses.

Owner directives (2026-12-20 & 2026-12-21):
  Every one of the 4 scheduled houses (21:00 Rainmaker, 22:00 IC Supervisor,
  23:00 MOSS-CEO, 07:00 Growth-CRO) MUST perform a DAILY PAGE-LEVEL GA4 operator
  deep-dive BEFORE choosing priorities, grading bets, or allocating compute —
  never relying on stale snapshots or coarse 28-day site totals alone.

What v2 produces (strictly zero-PII aggregate metrics & sanitized canonical paths):
  - data/opc-ga4-truth.json (schema_version = 2, backward-compatible with v1 keys)
  - docs/opc-ga4-truth.md   (Daily Operator Deep-Dive: D-1 Yesterday, 7d WoW & daily
    trend, Source x URL sprouting winners, High-Dwell Zero-Action leak URLs, and
    Desktop vs Mobile engagement gaps)

Measurement & privacy discipline:
  - Closed UTC windows ending yesterday:
      * yesterday   (yesterday..yesterday)
      * curr_7d     (7daysAgo..yesterday) vs prev_7d (14daysAgo..8daysAgo)
      * curr_28d    (28daysAgo..yesterday) vs prev_28d (56daysAgo..29daysAgo)
  - Strips fake viewports, datacenter cities, Direct+Linux+1440x900, and Direct+390x844
    via tools/fleet-reporting/denoised_ga4.py, and isolates residual Direct+Win+1920x1080.
  - Sanitizes all pagePath values (strips query/hash, collapses dynamic customer scan
    routes `/check/<domain>` -> `/check/[domain]` and statutory DPP routes `/01/*`, `/p/*`,
    and blocks any `@` or token/email pattern).
  - Default freshness SLA tightened to `--max-age-hours 18` (paired with pre-Rainmaker
    `04:15 UTC` and pre-CRO `14:15 UTC` automated GitHub Actions refresh).

Usage:
  python3 tools/fleet/opc_ga4_truth.py --selftest
  python3 tools/fleet/opc_ga4_truth.py --write
  python3 tools/fleet/opc_ga4_truth.py --check-fresh [--max-age-hours 18]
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

SCHEMA_VERSION = 2
DEFAULT_MAX_AGE_HOURS = 18.0
OUT_JSON = ROOT / "data" / "opc-ga4-truth.json"
OUT_MD = ROOT / "docs" / "opc-ga4-truth.md"

PII_PATTERN = re.compile(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|AIza[0-9A-Za-z\-_]{30,}|BEGIN PRIVATE KEY"
)

# Editorial zero-sell & non-commercial utility paths excluded from "zero-action leak" alerts
NON_COMMERCIAL_PATH_SUBSTRINGS: tuple[str, ...] = (
    "fenster-beschlagen-aussen",
    "klimaanlage-mit-heizfunktion",
    "mobile-klimaanlage-ueberwintern",
    "/impressum",
    "/datenschutz",
    "/privacy",
    "/terms",
    "/legal",
    "/account",
    "/auth",
    "/login",
    "/callback",
    "/01/",
    "/p/",
    "/404",
)

BASE_METRICS = [
    {"name": m}
    for m in (
        "activeUsers",
        "sessions",
        "engagedSessions",
        "userEngagementDuration",
        "screenPageViews",
        "eventCount",
    )
]

PAGE_METRICS = [
    {"name": m}
    for m in (
        "activeUsers",
        "engagedSessions",
        "userEngagementDuration",
        "screenPageViews",
    )
]

ENGINE_SPECS: tuple[dict[str, Any], ...] = (
    {
        "engine_id": "E1_getecoback_de_au",
        "label": "getecoback.com (DE/AU Affiliate)",
        "property_id": "544688614",
        "hosts": ("getecoback.com", "www.getecoback.com"),
        "cookieless": False,
        "commercial_events": (
            "affiliate_click",
            "affiliate_outbound_click",
            "popup_click",
            "shortcode_jump",
            "tool_complete",
            "buyer_result",
        ),
    },
    {
        "engine_id": "E2_siteready_b2b",
        "label": "siteready-eu.com (B2B Creem)",
        "property_id": "569305475",
        "hosts": ("siteready-eu.com", "www.siteready-eu.com", "siteready.agiscorecard.com"),
        "cookieless": True,
        "commercial_events": (
            "sr_audit_viewed",
            "sr_audit_engaged",
            "sr_pricing_cta_clicked",
            "sr_checkout_started",
            "purchase",
        ),
    },
    {
        "engine_id": "E3_thedollscout_us",
        "label": "thedollscout.com (US Collector Affiliate)",
        "property_id": "547130808",
        "hosts": ("thedollscout.com", "www.thedollscout.com"),
        "cookieless": False,
        "commercial_events": (
            "affiliate_click",
            "affiliate_outbound_click",
            "collector_checklist_save",
            "collector_odds_complete",
            "fleet_account_entry",
        ),
    },
    {
        "engine_id": "E4_buysomething_sourceradar",
        "label": "source.agiscorecard.com (Creem $29/$39)",
        "property_id": "571005029",
        "legacy_property_id": "541489054",
        "hosts": ("source.agiscorecard.com",),
        "cookieless": False,
        "commercial_events": (
            "sourceradar_checkout_click",
            "sourceradar_sample_csv",
            "sourceradar_calc_use",
            "sourceradar_pick_open",
            "checkout_quote_click",
            "tool_use_verified",
            "purchase",
        ),
    },
    {
        "engine_id": "E5_baipiaoji",
        "label": "baipiaoji.com (AI Directory)",
        "property_id": "547077892",
        "hosts": ("baipiaoji.com", "www.baipiaoji.com"),
        "cookieless": False,
        "commercial_events": (
            "click_tool",
            "ai_video_outbound",
            "tool_submit_verified",
            "fast_track_checkout_click",
            "badge_verified_fasttrack",
            "quota_vendor_outbound",
            "siteready_audit_launch",
            "start_plan",
            "sponsor_cta_click",
            "badge_verified",
            "purchase",
        ),
    },
    {
        "engine_id": "F0_agiscorecard_feeder",
        "label": "agiscorecard.com (Authority Feeder)",
        "property_id": "541489054",
        "hosts": ("agiscorecard.com", "www.agiscorecard.com"),
        "cookieless": False,
        "commercial_events": (
            "siteready_audit_cta_click",
            "siteready_audit_launch",
            "matrix_bridge_click",
            "tool_use_verified",
            "tool_click",
            "invest_tool_click",
        ),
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


def sanitize_page_path(raw_path: str) -> str:
    """Strips query/hash and redacts customer-specific scan domains or PII tokens."""
    p = str(raw_path or "/").strip()
    if not p or p == "(not set)":
        return "/"
    p = p.split("?", 1)[0].split("#", 1)[0].strip() or "/"
    if not p.startswith("/"):
        p = "/" + p
    if "@" in p or PII_PATTERN.search(p):
        return "/[redacted-pii]"
    low = p.lower()
    if low.startswith("/check/") and len(p) > len("/check/"):
        return "/check/[domain]"
    if low.startswith(("/01/", "/(dpp)/01/")):
        return "/01/[dpp-gtin]"
    if low.startswith(("/p/", "/(dpp)/p/")):
        return "/p/[dpp-id]"
    if len(p) > 120:
        p = p[:120]
    return p


def _is_non_commercial_path(path: str) -> bool:
    low = path.lower()
    return any(tok in low for tok in NON_COMMERCIAL_PATH_SUBSTRINGS)


def _format_ga4_date(yyyymmdd: str) -> str:
    s = str(yyyymmdd or "")
    if len(s) == 8 and s.isdigit():
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}"
    return s


def _merge_summaries(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    if not b:
        return dict(a)
    if not a:
        return dict(b)
    out: dict[str, Any] = {}
    for k in ("activeUsers", "sessions", "engagedSessions", "screenPageViews", "eventCount"):
        out[k] = int(a.get(k, 0)) + int(b.get(k, 0))
    dur = round(float(a.get("userEngagementDuration", 0.0)) + float(b.get("userEngagementDuration", 0.0)), 2)
    out["userEngagementDuration"] = dur
    out["avgEngagementSeconds"] = round(dur / out["activeUsers"], 1) if out["activeUsers"] > 0 else 0.0
    return out


def _normalize_summary(raw: dict[str, Any]) -> dict[str, Any]:
    u = int(raw.get("activeUsers") or 0)
    dur = round(float(raw.get("userEngagementDuration") or 0.0), 2)
    return {
        "activeUsers": u,
        "sessions": int(raw.get("sessions") or 0),
        "engagedSessions": int(raw.get("engagedSessions") or 0),
        "userEngagementDuration": dur,
        "avgEngagementSeconds": round(dur / u, 1) if u > 0 else 0.0,
        "screenPageViews": int(raw.get("screenPageViews") or 0),
        "eventCount": int(raw.get("eventCount") or 0),
    }


def _safe_run(reader: Any, pid: str, body: dict[str, Any], limit: int = 25) -> list[dict[str, Any]]:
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
        amz_cvr = (2.0 + 20.0) / (50.0 + 528.0)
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
        icp_28d = sr_human_icp_28d if sr_human_icp_28d is not None else int(commercial_events.get("sr_audit_viewed", 0))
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
        submits = int(commercial_events.get("tool_submit_verified", 0))
        sponsor_cvr = 0.5 / (50.0 + 265.0)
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


def _aggregate_page_intelligence(
    *,
    engine_id: str,
    cookieless: bool,
    pages_28d_rows: list[dict[str, Any]],
    pages_7d_rows: list[dict[str, Any]],
    page_comm_rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Builds sanitized top pages, 7d sprouting acquisition pages, and high-dwell 0-action leak pages."""
    def _is_loopback_source(src_medium: str) -> bool:
        s = src_medium.lower()
        return any(tok in s for tok in ("127.0.0.1", "localhost", "[::1]", "0.0.0.0"))

    by_page_28: dict[str, dict[str, Any]] = {}
    for r in pages_28d_rows:
        p = sanitize_page_path(r.get("pagePath", "/"))
        if p == "/[redacted-pii]":
            continue
        sm = str(r.get("sessionSourceMedium") or "(unknown)").strip()
        if _is_loopback_source(sm):
            continue
        u = int(r.get("activeUsers") or 0)
        eng = int(r.get("engagedSessions") or 0)
        dur = float(r.get("userEngagementDuration") or 0.0)
        pv = int(r.get("screenPageViews") or 0)
        slot = by_page_28.setdefault(
            p,
            {"users_28d": 0, "engaged_28d": 0, "dur_28d": 0.0, "pv_28d": 0, "sources_28d": {}},
        )
        slot["users_28d"] += u
        slot["engaged_28d"] += eng
        slot["dur_28d"] += dur
        slot["pv_28d"] += pv
        slot["sources_28d"][sm] = slot["sources_28d"].get(sm, 0) + u

    by_page_7: dict[str, dict[str, Any]] = {}
    for r in pages_7d_rows:
        p = sanitize_page_path(r.get("pagePath", "/"))
        if p == "/[redacted-pii]":
            continue
        sm = str(r.get("sessionSourceMedium") or "(unknown)").strip()
        if _is_loopback_source(sm):
            continue
        u = int(r.get("activeUsers") or 0)
        eng = int(r.get("engagedSessions") or 0)
        dur = float(r.get("userEngagementDuration") or 0.0)
        pv = int(r.get("screenPageViews") or 0)
        slot = by_page_7.setdefault(
            p,
            {"users_7d": 0, "engaged_7d": 0, "dur_7d": 0.0, "pv_7d": 0, "sources_7d": {}},
        )
        slot["users_7d"] += u
        slot["engaged_7d"] += eng
        slot["dur_7d"] += dur
        slot["pv_7d"] += pv
        slot["sources_7d"][sm] = slot["sources_7d"].get(sm, 0) + u

    comm_by_page: dict[str, dict[str, int]] = {}
    for r in page_comm_rows:
        p = sanitize_page_path(r.get("pagePath", "/"))
        if p == "/[redacted-pii]":
            continue
        ev = str(r.get("eventName") or "").strip()
        cnt = int(r.get("eventCount") or 0)
        if ev and cnt > 0:
            slot = comm_by_page.setdefault(p, {})
            slot[ev] = slot.get(ev, 0) + cnt

    all_paths = set(by_page_28.keys()) | set(by_page_7.keys())
    merged_pages: list[dict[str, Any]] = []
    for p in all_paths:
        s28 = by_page_28.get(p) or {"users_28d": 0, "engaged_28d": 0, "dur_28d": 0.0, "pv_28d": 0, "sources_28d": {}}
        s7 = by_page_7.get(p) or {"users_7d": 0, "engaged_7d": 0, "dur_7d": 0.0, "pv_7d": 0, "sources_7d": {}}
        u28 = int(s28["users_28d"])
        u7 = int(s7["users_7d"])
        avg_dwell = round(float(s28["dur_28d"]) / u28, 1) if u28 > 0 else (round(float(s7["dur_7d"]) / u7, 1) if u7 > 0 else 0.0)
        top_src_28 = sorted(s28["sources_28d"].items(), key=lambda kv: (-kv[1], kv[0]))[:3]
        top_src_7 = sorted(s7["sources_7d"].items(), key=lambda kv: (-kv[1], kv[0]))[:3]
        evs = comm_by_page.get(p) or {}
        # On cookieless SiteReady, sr_audit_viewed is page entry itself; count downstream engagement/CTA as conversion action
        if cookieless:
            action_cnt = sum(v for k, v in evs.items() if k != "sr_audit_viewed")
        else:
            action_cnt = sum(evs.values())
        merged_pages.append(
            {
                "engine_id": engine_id,
                "page_path": p,
                "ext_users_28d": u28,
                "ext_engaged_28d": int(s28["engaged_28d"]),
                "ext_pv_28d": int(s28["pv_28d"]),
                "ext_users_7d": u7,
                "ext_engaged_7d": int(s7["engaged_7d"]),
                "avg_dwell_sec": avg_dwell,
                "attention_sec_28d": round(float(s28["dur_28d"]), 1),
                "recent_7d_share": round(u7 / max(1, u28), 2) if u28 > 0 else (1.0 if u7 > 0 else 0.0),
                "top_sources_28d": [f"{k} ({v}u)" for k, v in top_src_28],
                "top_sources_7d": [f"{k} ({v}u)" for k, v in top_src_7],
                "primary_source": top_src_7[0][0] if top_src_7 else (top_src_28[0][0] if top_src_28 else "unknown"),
                "commercial_events_28d": evs,
                "commercial_action_count_28d": action_cnt,
            }
        )

    top_28 = sorted(
        merged_pages,
        key=lambda x: (-x["ext_users_28d"], -x["ext_engaged_28d"], -x["avg_dwell_sec"], x["page_path"]),
    )[:12]

    # 1. Sprouting external pages in last 7d (active organic search / AI referral momentum)
    sprouting_7d = sorted(
        [
            row
            for row in merged_pages
            if row["ext_users_7d"] >= 1
            and not row["page_path"].startswith(("/api/", "/auth", "/account"))
        ],
        key=lambda x: (-x["ext_users_7d"], -x["recent_7d_share"], -x["avg_dwell_sec"], x["page_path"]),
    )[:8]

    # 2. High-dwell zero-action conversion leak pages
    leaks: list[dict[str, Any]] = []
    for row in merged_pages:
        if _is_non_commercial_path(row["page_path"]):
            continue
        has_real_attention = (row["ext_users_28d"] >= 2 and row["avg_dwell_sec"] >= 30.0) or (
            cookieless and row["commercial_events_28d"].get("sr_audit_viewed", 0) >= 2
        )
        if has_real_attention and row["commercial_action_count_28d"] == 0:
            leaks.append(row)
    leaks.sort(key=lambda x: (-x["attention_sec_28d"], -x["ext_users_28d"], x["page_path"]))

    return top_28, sprouting_7d, leaks[:8]


def _diagnose_device_gap(device_rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_dev: dict[str, dict[str, Any]] = {}
    tot_users = 0
    for r in device_rows:
        dev = str(r.get("deviceCategory") or "unknown").lower()
        u = int(r.get("activeUsers") or 0)
        eng = int(r.get("engagedSessions") or 0)
        dur = float(r.get("userEngagementDuration") or 0.0)
        pv = int(r.get("screenPageViews") or 0)
        tot_users += u
        by_dev[dev] = {
            "activeUsers": u,
            "engagedSessions": eng,
            "avgEngagementSeconds": round(dur / u, 1) if u > 0 else 0.0,
            "engagementRatePct": round(100.0 * eng / u, 1) if u > 0 else 0.0,
            "screenPageViews": pv,
        }
    desk = by_dev.get("desktop") or {"activeUsers": 0, "avgEngagementSeconds": 0.0, "engagementRatePct": 0.0}
    mob = by_dev.get("mobile") or {"activeUsers": 0, "avgEngagementSeconds": 0.0, "engagementRatePct": 0.0}
    mob_share_pct = round(100.0 * mob["activeUsers"] / tot_users, 1) if tot_users > 0 else 0.0
    gap_flag = (
        mob["activeUsers"] >= 3
        and mob_share_pct >= 30.0
        and desk["avgEngagementSeconds"] >= 30.0
        and mob["avgEngagementSeconds"] < 0.45 * desk["avgEngagementSeconds"]
    )
    return {
        "by_device": by_dev,
        "mobile_user_share_pct": mob_share_pct,
        "mobile_engagement_drop_flagged": bool(gap_flag),
    }


def _collect_single_property(
    reader: Any,
    pid: str,
    hosts: tuple[str, ...],
    commercial_events: tuple[str, ...],
    *,
    cookieless: bool = False,
) -> dict[str, Any]:
    w_yest = [{"startDate": "yesterday", "endDate": "yesterday"}]
    w7 = [{"startDate": "7daysAgo", "endDate": "yesterday"}]
    wp7 = [{"startDate": "14daysAgo", "endDate": "8daysAgo"}]
    w28 = [{"startDate": "28daysAgo", "endDate": "yesterday"}]
    wp28 = [{"startDate": "56daysAgo", "endDate": "29daysAgo"}]

    raw_f = {"filter": {"fieldName": "hostName", "inListFilter": {"values": list(hosts)}}}
    clean_f = build_clean_filter(hosts)
    ext_f = build_external_non_direct_filter(hosts)
    w19_f = build_direct_win1920_audit_filter(hosts)
    page_f = clean_f if cookieless else ext_f

    raw_28 = _normalize_summary((_safe_run(reader, pid, {"dateRanges": w28, "metrics": BASE_METRICS, "dimensionFilter": raw_f}, 5) or [{}])[0])
    clean_28 = _normalize_summary((_safe_run(reader, pid, {"dateRanges": w28, "metrics": BASE_METRICS, "dimensionFilter": clean_f}, 5) or [{}])[0])
    ext_28 = _normalize_summary((_safe_run(reader, pid, {"dateRanges": w28, "metrics": BASE_METRICS, "dimensionFilter": ext_f}, 5) or [{}])[0])
    ext_p28 = _normalize_summary((_safe_run(reader, pid, {"dateRanges": wp28, "metrics": BASE_METRICS, "dimensionFilter": ext_f}, 5) or [{}])[0])
    ext_7 = _normalize_summary((_safe_run(reader, pid, {"dateRanges": w7, "metrics": BASE_METRICS, "dimensionFilter": ext_f}, 5) or [{}])[0])
    ext_p7 = _normalize_summary((_safe_run(reader, pid, {"dateRanges": wp7, "metrics": BASE_METRICS, "dimensionFilter": ext_f}, 5) or [{}])[0])
    ext_yest = _normalize_summary((_safe_run(reader, pid, {"dateRanges": w_yest, "metrics": BASE_METRICS, "dimensionFilter": page_f}, 5) or [{}])[0])
    win1920_28 = _normalize_summary((_safe_run(reader, pid, {"dateRanges": w28, "metrics": BASE_METRICS, "dimensionFilter": w19_f}, 5) or [{}])[0])

    daily_7d_raw = _safe_run(
        reader,
        pid,
        {
            "dateRanges": w7,
            "dimensions": [{"name": "date"}],
            "metrics": PAGE_METRICS,
            "dimensionFilter": page_f,
            "orderBys": [{"dimension": {"dimensionName": "date"}, "desc": False}],
        },
        limit=10,
    )
    daily_7d = [
        {
            "date": _format_ga4_date(str(r.get("date") or "")),
            "activeUsers": int(r.get("activeUsers") or 0),
            "engagedSessions": int(r.get("engagedSessions") or 0),
            "screenPageViews": int(r.get("screenPageViews") or 0),
            "avgEngagementSeconds": float(r.get("avgEngagementSeconds") or 0.0),
        }
        for r in daily_7d_raw
    ]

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
    pages_28d = _safe_run(
        reader,
        pid,
        {
            "dateRanges": w28,
            "dimensions": [{"name": "pagePath"}, {"name": "sessionSourceMedium"}],
            "metrics": PAGE_METRICS,
            "dimensionFilter": page_f,
            "orderBys": [{"metric": {"metricName": "activeUsers"}, "desc": True}],
        },
        limit=35,
    )
    pages_7d = _safe_run(
        reader,
        pid,
        {
            "dateRanges": w7,
            "dimensions": [{"name": "pagePath"}, {"name": "sessionSourceMedium"}],
            "metrics": PAGE_METRICS,
            "dimensionFilter": page_f,
            "orderBys": [{"metric": {"metricName": "activeUsers"}, "desc": True}],
        },
        limit=25,
    )
    page_comm_28d = (
        _safe_run(
            reader,
            pid,
            {
                "dateRanges": w28,
                "dimensions": [{"name": "pagePath"}, {"name": "eventName"}],
                "metrics": [{"name": "eventCount"}, {"name": "activeUsers"}],
                "dimensionFilter": {
                    "andGroup": {
                        "expressions": [
                            clean_f,
                            {"filter": {"fieldName": "eventName", "inListFilter": {"values": list(commercial_events)}}},
                        ]
                    }
                },
                "orderBys": [{"metric": {"metricName": "eventCount"}, "desc": True}],
            },
            limit=35,
        )
        if commercial_events
        else []
    )
    devices_28d = _safe_run(
        reader,
        pid,
        {
            "dateRanges": w28,
            "dimensions": [{"name": "deviceCategory"}],
            "metrics": PAGE_METRICS,
            "dimensionFilter": page_f,
            "orderBys": [{"metric": {"metricName": "activeUsers"}, "desc": True}],
        },
        limit=6,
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
        "external_prev7d": ext_p7,
        "external_yesterday": ext_yest,
        "daily_trend_7d": daily_7d,
        "direct_win1920_audit_28d": win1920_28,
        "top_external_sources_28d": sources_ext,
        "top_external_countries_28d": countries_ext,
        "pages_28d_rows": pages_28d,
        "pages_7d_rows": pages_7d,
        "page_comm_rows": page_comm_28d,
        "devices_28d_rows": devices_28d,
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
    fleet_sprouts: list[dict[str, Any]] = []
    fleet_leaks: list[dict[str, Any]] = []
    all_ok = True

    for spec in ENGINE_SPECS:
        eid = spec["engine_id"]
        pid = spec["property_id"]
        hosts = spec["hosts"]
        comm_tuple = tuple(spec["commercial_events"])
        is_cookieless = bool(spec["cookieless"])
        try:
            primary = _collect_single_property(
                reader,
                pid,
                hosts,
                comm_tuple,
                cookieless=is_cookieless,
            )
            legacy_pid = spec.get("legacy_property_id")
            if legacy_pid:
                legacy = _collect_single_property(
                    reader,
                    legacy_pid,
                    hosts,
                    comm_tuple,
                    cookieless=is_cookieless,
                )
                for key in (
                    "raw_28d",
                    "clean_28d",
                    "external_28d",
                    "external_prev28d",
                    "external_7d",
                    "external_prev7d",
                    "external_yesterday",
                    "direct_win1920_audit_28d",
                ):
                    primary[key] = _merge_summaries(primary[key], legacy[key])
                for list_key in (
                    "top_external_sources_28d",
                    "top_external_countries_28d",
                    "pages_28d_rows",
                    "pages_7d_rows",
                    "page_comm_rows",
                    "devices_28d_rows",
                    "external_events_28d",
                    "clean_events_28d",
                ):
                    if not primary[list_key]:
                        primary[list_key] = legacy[list_key]
                if not primary["daily_trend_7d"]:
                    primary["daily_trend_7d"] = legacy["daily_trend_7d"]

            google_u = 0
            google_eng = 0
            for src in primary["top_external_sources_28d"]:
                sm = str(src.get("sessionSourceMedium") or "").lower()
                if sm.startswith("google / organic"):
                    google_u += int(src.get("activeUsers") or 0)
                    google_eng += int(src.get("engagedSessions") or 0)

            ext_ev_map = {str(r.get("eventName")): int(r.get("eventCount") or 0) for r in primary["external_events_28d"]}
            clean_ev_map = {str(r.get("eventName")): int(r.get("eventCount") or 0) for r in primary["clean_events_28d"]}
            comm_ev = {
                ev: ext_ev_map.get(ev, clean_ev_map.get(ev, 0))
                for ev in comm_tuple
                if ext_ev_map.get(ev, clean_ev_map.get(ev, 0)) > 0
            }

            ext_u = int(primary["external_28d"].get("activeUsers") or 0)
            ext_eng = int(primary["external_28d"].get("engagedSessions") or 0)
            prev_u = int(primary["external_prev28d"].get("activeUsers") or 0)
            prev_eng = int(primary["external_prev28d"].get("engagedSessions") or 0)

            u7 = int(primary["external_7d"].get("activeUsers") or 0)
            eng7 = int(primary["external_7d"].get("engagedSessions") or 0)
            pu7 = int(primary["external_prev7d"].get("activeUsers") or 0)
            peng7 = int(primary["external_prev7d"].get("engagedSessions") or 0)

            y_u = int(primary["external_yesterday"].get("activeUsers") or 0)
            y_eng = int(primary["external_yesterday"].get("engagedSessions") or 0)
            y_pv = int(primary["external_yesterday"].get("screenPageViews") or 0)
            avg_7d_daily_u = round(u7 / 7.0, 2)
            y_vs_7d_ratio = round(y_u / avg_7d_daily_u, 2) if avg_7d_daily_u > 0 else (1.0 if y_u > 0 else 0.0)

            top_pages_28d, sprouting_7d, leaks_28d = _aggregate_page_intelligence(
                engine_id=eid,
                cookieless=is_cookieless,
                pages_28d_rows=primary["pages_28d_rows"],
                pages_7d_rows=primary["pages_7d_rows"],
                page_comm_rows=primary["page_comm_rows"],
            )
            fleet_sprouts.extend(sprouting_7d)
            fleet_leaks.extend(leaks_28d)
            device_diag = _diagnose_device_gap(primary["devices_28d_rows"])

            forecast = compute_conversion_forecast(
                eid,
                ext_u,
                comm_ev,
                bpj_aff_wired=bpj_wired,
                sr_human_icp_28d=clean_ev_map.get("sr_audit_viewed") if is_cookieless else None,
            )
            engines_out[eid] = {
                "status": "success",
                "label": spec["label"],
                "property_id": pid,
                "legacy_property_id": legacy_pid,
                "hosts": list(hosts),
                "cookieless_consent_mode": is_cookieless,
                "raw_28d_users": int(primary["raw_28d"].get("activeUsers") or 0),
                "strict_28d_users": int(primary["clean_28d"].get("activeUsers") or 0),
                "external_yesterday": {
                    "activeUsers": y_u,
                    "engagedSessions": y_eng,
                    "screenPageViews": y_pv,
                    "avgEngagementSeconds": float(primary["external_yesterday"].get("avgEngagementSeconds") or 0.0),
                    "vs_7d_daily_avg_ratio": y_vs_7d_ratio,
                },
                "external_7d": {
                    "activeUsers": u7,
                    "engagedSessions": eng7,
                    "screenPageViews": int(primary["external_7d"].get("screenPageViews") or 0),
                    "avgEngagementSeconds": float(primary["external_7d"].get("avgEngagementSeconds") or 0.0),
                },
                "external_prev7d": {
                    "activeUsers": pu7,
                    "engagedSessions": peng7,
                },
                "wow_delta_pct": {
                    "external_users": _pct_delta(u7, pu7),
                    "external_engaged_sessions": _pct_delta(eng7, peng7),
                },
                "daily_trend_7d": primary["daily_trend_7d"],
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
                "top_external_pages_28d": top_pages_28d,
                "sprouting_external_pages_7d": sprouting_7d,
                "high_dwell_zero_action_pages": leaks_28d,
                "device_breakdown_28d": device_diag,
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
    yesterday_fleet_ext_users = sum(
        int((v.get("external_yesterday") or {}).get("activeUsers") or 0)
        for v in engines_out.values()
        if v.get("status") == "success"
    )
    yesterday_fleet_ext_engaged = sum(
        int((v.get("external_yesterday") or {}).get("engagedSessions") or 0)
        for v in engines_out.values()
        if v.get("status") == "success"
    )
    curr_7d_fleet_ext_engaged = sum(
        int((v.get("external_7d") or {}).get("engagedSessions") or 0)
        for v in engines_out.values()
        if v.get("status") == "success"
    )
    prev_7d_fleet_ext_engaged = sum(
        int((v.get("external_prev7d") or {}).get("engagedSessions") or 0)
        for v in engines_out.values()
        if v.get("status") == "success"
    )

    fleet_sprouts.sort(key=lambda x: (-x["ext_users_7d"], -x["avg_dwell_sec"], x["engine_id"], x["page_path"]))
    fleet_leaks.sort(key=lambda x: (-x["attention_sec_28d"], -x["ext_users_28d"], x["engine_id"], x["page_path"]))

    ranking_by_ext_eng = sorted(
        [
            {
                "engine_id": k,
                "yesterday_ext_users": v["external_yesterday"]["activeUsers"],
                "ext_engaged_7d": v["external_7d"]["engagedSessions"],
                "ext_engaged_28d": v["external_28d"]["engagedSessions"],
                "google_organic_users": v["google_organic_28d"]["activeUsers"],
                "expected_monthly_usd": v["conversion_forecast"]["expected_monthly_usd"],
                "p_30d_ge1_pct": v["conversion_forecast"]["p_ge1_order_30d_pct"],
            }
            for k, v in engines_out.items()
            if v.get("status") == "success" and not k.startswith("F0_")
        ],
        key=lambda x: (-x["expected_monthly_usd"], -x["ext_engaged_28d"]),
    )
    report = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": _utc_now(),
        "status": "success" if all_ok else "partial",
        "window": {
            "yesterday": "yesterday..yesterday",
            "curr_7d": "7daysAgo..yesterday",
            "prev_7d": "14daysAgo..8daysAgo",
            "curr_28d": "28daysAgo..yesterday",
            "prev_28d": "56daysAgo..29daysAgo",
        },
        "governance_mandate": (
            "Owner directives 2026-12-20 & 2026-12-21: All 4 OPC houses (21:00 Rainmaker, 22:00 IC, "
            "23:00 MOSS-CEO, 07:00 CRO) MUST perform a DAILY PAGE-LEVEL GA4 operator deep-dive "
            "(D-1 yesterday delta, 7d WoW sprouting URLs, high-dwell zero-action leak URLs, and mobile vs desktop gaps) "
            "BEFORE choosing priorities, scoring bets, or allocating compute."
        ),
        "fleet_diagnostics": {
            "yesterday_fleet_external_users": yesterday_fleet_ext_users,
            "yesterday_fleet_external_engaged": yesterday_fleet_ext_engaged,
            "curr_7d_fleet_external_engaged": curr_7d_fleet_ext_engaged,
            "prev_7d_fleet_external_engaged": prev_7d_fleet_ext_engaged,
            "fleet_wow_engaged_delta_pct": _pct_delta(curr_7d_fleet_ext_engaged, prev_7d_fleet_ext_engaged),
            "residual_direct_win1920_users_28d": total_win1920,
            "bpj_affiliate_links_wired": bpj_wired,
            "bpj_total_tools": bpj_total,
            "ranking_by_expected_usd": ranking_by_ext_eng,
            "top_fleet_sprouting_pages_7d": fleet_sprouts[:15],
            "top_fleet_high_dwell_zero_action_leaks": fleet_leaks[:15],
        },
        "engines": engines_out,
    }
    serialized = json.dumps(report, ensure_ascii=False)
    if PII_PATTERN.search(serialized):
        raise RuntimeError("PII or secret material detected in GA4 truth output; aborting write.")
    return report


def render_markdown(report: dict[str, Any]) -> str:
    fd = report.get("fleet_diagnostics") or {}
    wow = fd.get("fleet_wow_engaged_delta_pct")
    wow_str = f"{wow:+.1f}%" if wow is not None else "n/a"
    w19_parts = []
    for eid, data in (report.get("engines") or {}).items():
        if data.get("status") != "success":
            continue
        w19 = data.get("direct_win1920_bot_cluster_28d") or data.get("direct_win1920_audit_28d") or {}
        wu = int(w19.get("activeUsers") or 0)
        we = int(w19.get("engagedSessions") or 0)
        if wu > 0:
            w19_parts.append(f"`{eid.split('_')[0]}:{wu}u/{we}eng`")
    w19_detail = (" — " + ", ".join(w19_parts)) if w19_parts else ""
    lines = [
        "# OPC GA4-First Daily Page-Level Operator Report (4-House Mandatory Deep-Dive)",
        "",
        f"- **Generated (UTC)**: `{report.get('generated_at')}` | **Schema**: `v{report.get('schema_version')}` | **Status**: `{report.get('status')}`",
        (
            f"- **Fleet Daily Pulse (Closed UTC)**: Yesterday (D-1) = **`{fd.get('yesterday_fleet_external_users', 0)}`** ext users "
            f"(`{fd.get('yesterday_fleet_external_engaged', 0)}` engaged) | 7d Engaged = **`{fd.get('curr_7d_fleet_external_engaged', 0)}`** "
            f"(WoW `{wow_str}` vs prev 7d `{fd.get('prev_7d_fleet_external_engaged', 0)}`)"
        ),
        f"- **Residual Bot Filter**: `Direct + Windows + 1920x1080` cluster = `{fd.get('residual_direct_win1920_users_28d', 0)}` users/28d (stripped from primary external decisions{w19_detail}).",
        "",
        "## 1. Executive Engine Pulse (D-1 Yesterday · 7d WoW · 28d MoM · Bayesian Cash EV)",
        "",
        "| Engine | D-1 Yest (u/eng) | 7d Ext Users (WoW) | 28d Ext Users (MoM) | Ext Engaged 28d | Avg Dwell | Google Org | Commercial Events (28d) | P(>=1/30d) | E[USD/mo] |",
        "| --- | :---: | :---: | :---: | ---: | ---: | ---: | --- | ---: | ---: |",
    ]
    for eid, data in (report.get("engines") or {}).items():
        if data.get("status") != "success":
            lines.append(f"| `{eid}` | ERROR | - | `{data.get('error')}` | - | - | - | - | - | - |")
            continue
        yest = data.get("external_yesterday") or {}
        e7 = data.get("external_7d") or {}
        wow_u = (data.get("wow_delta_pct") or {}).get("external_users")
        wow_s = f" ({wow_u:+.0f}%)" if wow_u is not None else ""
        ext = data["external_28d"]
        mom = (data.get("mom_delta_pct") or {}).get("external_users")
        mom_s = f" ({mom:+.1f}%)" if mom is not None else ""
        g_u = (data.get("google_organic_28d") or {}).get("activeUsers", 0)
        evs = ", ".join(f"{k}:{v}" for k, v in list((data.get("commercial_events_28d") or {}).items())[:4]) or "none"
        fc = data["conversion_forecast"]
        note_tag = " *(cookieless)*" if data.get("cookieless_consent_mode") else ""
        lines.append(
            f"| `{eid}`{note_tag} | **{yest.get('activeUsers', 0)}** / {yest.get('engagedSessions', 0)} | "
            f"**{e7.get('activeUsers', 0)}**{wow_s} | **{ext['activeUsers']}**{mom_s} | {ext['engagedSessions']} | "
            f"{ext['avgEngagementSeconds']}s | {g_u} | `{evs}` | **{fc['p_ge1_order_30d_pct']}%** | **${fc['expected_monthly_usd']:.2f}** |"
        )

    # Section 2: 7-Day Daily Sparkline Table
    lines.extend(
        [
            "",
            "## 2. 7-Day Day-by-Day External User Pulse (`D-7 -> D-1` Anomaly Check)",
            "",
            "| Engine | Daily External Users (`Date:Users`) | 7d Total | D-1 vs 7d Avg | Mobile Share | Mobile Gap? |",
            "| --- | --- | ---: | ---: | ---: | :---: |",
        ]
    )
    for eid, data in (report.get("engines") or {}).items():
        if data.get("status") != "success":
            continue
        trend = data.get("daily_trend_7d") or []
        spark = " · ".join(f"`{r['date'][5:]}:{r['activeUsers']}`" for r in trend) if trend else "`no external daily rows`"
        y_ratio = (data.get("external_yesterday") or {}).get("vs_7d_daily_avg_ratio", 0.0)
        dev = data.get("device_breakdown_28d") or {}
        m_share = dev.get("mobile_user_share_pct", 0.0)
        m_gap = "WARN_DROP" if dev.get("mobile_engagement_drop_flagged") else "OK"
        lines.append(
            f"| `{eid}` | {spark} | {(data.get('external_7d') or {}).get('activeUsers', 0)} | `{y_ratio:.2f}x` | {m_share:.1f}% | `{m_gap}` |"
        )

    # Section 3: Sprouting External Pages (7d Acquisition Winners to Clone & Expand)
    sprouts = fd.get("top_fleet_sprouting_pages_7d") or []
    lines.extend(
        [
            "",
            "## 3. Top Sprouting External Landing URLs (Last 7d — Clone Query Clusters & Push IndexNow)",
            "",
            "| Engine | Sanitized `pagePath` | 7d Users | 28d Users | Avg Dwell | Top 7d Acquisition Source | 28d Commercial Actions |",
            "| --- | --- | ---: | ---: | ---: | --- | ---: |",
        ]
    )
    if sprouts:
        for sp in sprouts[:12]:
            srcs = ", ".join(sp.get("top_sources_7d") or sp.get("top_sources_28d") or ["unknown"])
            lines.append(
                f"| `{sp['engine_id']}` | `{sp['page_path']}` | **{sp['ext_users_7d']}** | {sp['ext_users_28d']} | "
                f"{sp['avg_dwell_sec']}s | `{srcs}` | {sp['commercial_action_count_28d']} |"
            )
    else:
        lines.append("| *(none)* | No external 7d page rows recorded | 0 | 0 | 0s | - | 0 |")

    # Section 4: High-Dwell Zero-Action Conversion Leak URLs (1cm CRO Targets)
    leaks = fd.get("top_fleet_high_dwell_zero_action_leaks") or []
    lines.extend(
        [
            "",
            "## 4. High-Dwell Zero-Action Leak URLs (`>=2` Ext Users & `>=30s` Dwell With `0` Commercial Clicks)",
            "",
            "| Engine | Leak `pagePath` | 28d Ext Users | Avg Dwell | Total Attention | Top External Sources | Required 1cm Operator Action |",
            "| --- | --- | ---: | ---: | ---: | --- | --- |",
        ]
    )
    if leaks:
        for lk in leaks[:12]:
            srcs = ", ".join(lk.get("top_sources_28d") or ["unknown"])
            lines.append(
                f"| `{lk['engine_id']}` | `{lk['page_path']}` | **{lk['ext_users_28d']}** | **{lk['avg_dwell_sec']}s** | "
                f"{lk['attention_sec_28d']}s | `{srcs}` | Surface intent-matched above-fold `/dp/` or 0-hop Creem/badge CTA |"
            )
    else:
        lines.append("| *(clean)* | Zero high-dwell 0-action leak pages detected | 0 | 0s | 0s | - | Keep expanding external acquisition |")

    lines.append("")
    return "\n".join(lines)


def check_fresh(path: Path = OUT_JSON, max_age_hours: float = DEFAULT_MAX_AGE_HOURS) -> tuple[bool, str]:
    if not path.exists():
        return False, f"missing {path.relative_to(ROOT)}"
    data = _load_json_safe(path)
    ts = str(data.get("generated_at") or "")
    ver = int(data.get("schema_version") or 1)
    if not ts or data.get("status") not in ("success", "partial"):
        return False, f"invalid status={data.get('status')} generated_at={ts}"
    if ver < 2:
        return False, f"outdated schema_version={ver} (<2; missing page-level daily operator deep-dive)"
    parsed = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    age_h = (dt.datetime.now(dt.timezone.utc) - parsed).total_seconds() / 3600.0
    if age_h > max_age_hours:
        return False, f"stale ({age_h:.1f}h > {max_age_hours}h)"
    return True, f"fresh ({age_h:.1f}h old, schema=v{ver}, status={data.get('status')})"


def run_selftest() -> int:
    # 1. Privacy & customer-domain path sanitization assertions
    assert sanitize_page_path("/check/acme-shop.de?utm_source=email") == "/check/[domain]"
    assert sanitize_page_path("/01/04012345678901/21/SN001") == "/01/[dpp-gtin]"
    assert sanitize_page_path("/user/founder@acme.com/profile") == "/[redacted-pii]"
    assert sanitize_page_path("/guide/luftentfeuchter-stromverbrauch.html?fbclid=123") == "/guide/luftentfeuchter-stromverbrauch.html"

    class _FixtureReader:
        def request(self, api: str, path: str, body: dict[str, Any] | None = None, params: Any = None) -> dict[str, Any]:
            dims = [d["name"] for d in (body or {}).get("dimensions", [])]
            mets = [m["name"] for m in (body or {}).get("metrics", [])]
            if not dims:
                vals = {
                    "activeUsers": "50",
                    "sessions": "60",
                    "engagedSessions": "35",
                    "userEngagementDuration": "3500.0",
                    "screenPageViews": "80",
                    "eventCount": "250",
                }
                return {
                    "dimensionHeaders": [],
                    "metricHeaders": [{"name": m} for m in mets],
                    "rows": [{"dimensionValues": [], "metricValues": [{"value": vals[m]} for m in mets]}],
                }
            if dims == ["date"]:
                return {
                    "dimensionHeaders": [{"name": "date"}],
                    "metricHeaders": [{"name": m} for m in mets],
                    "rows": [
                        {"dimensionValues": [{"value": "20261219"}], "metricValues": [{"value": "6"}, {"value": "5"}, {"value": "420.0"}, {"value": "11"}][: len(mets)]},
                        {"dimensionValues": [{"value": "20261220"}], "metricValues": [{"value": "9"}, {"value": "7"}, {"value": "630.0"}, {"value": "16"}][: len(mets)]},
                    ],
                }
            if dims == ["sessionSourceMedium"]:
                return {
                    "dimensionHeaders": [{"name": "sessionSourceMedium"}],
                    "metricHeaders": [{"name": m} for m in mets],
                    "rows": [{"dimensionValues": [{"value": "google / organic"}], "metricValues": [{"value": "20"}, {"value": "15"}, {"value": "1200.0"}][: len(mets)]}],
                }
            if dims == ["country"]:
                return {
                    "dimensionHeaders": [{"name": "country"}],
                    "metricHeaders": [{"name": m} for m in mets],
                    "rows": [{"dimensionValues": [{"value": "United States"}], "metricValues": [{"value": "25"}, {"value": "18"}, {"value": "1400.0"}][: len(mets)]}],
                }
            if dims == ["pagePath", "sessionSourceMedium"]:
                return {
                    "dimensionHeaders": [{"name": "pagePath"}, {"name": "sessionSourceMedium"}],
                    "metricHeaders": [{"name": m} for m in mets],
                    "rows": [
                        {
                            "dimensionValues": [{"value": "/guide/heizung-40-qm.html"}, {"value": "bing / organic"}],
                            "metricValues": [{"value": "8"}, {"value": "7"}, {"value": "960.0"}, {"value": "14"}][: len(mets)],
                        },
                        {
                            "dimensionValues": [{"value": "/guide/leaky-high-dwell.html"}, {"value": "google / organic"}],
                            "metricValues": [{"value": "5"}, {"value": "4"}, {"value": "450.0"}, {"value": "9"}][: len(mets)],
                        },
                        {
                            "dimensionValues": [{"value": "/guide/fenster-beschlagen-aussen.html"}, {"value": "google / organic"}],
                            "metricValues": [{"value": "6"}, {"value": "5"}, {"value": "540.0"}, {"value": "8"}][: len(mets)],
                        },
                    ],
                }
            if dims == ["pagePath", "eventName"]:
                return {
                    "dimensionHeaders": [{"name": "pagePath"}, {"name": "eventName"}],
                    "metricHeaders": [{"name": m} for m in mets],
                    "rows": [
                        {
                            "dimensionValues": [{"value": "/guide/heizung-40-qm.html"}, {"value": "affiliate_click"}],
                            "metricValues": [{"value": "4"}, {"value": "3"}][: len(mets)],
                        }
                    ],
                }
            if dims == ["deviceCategory"]:
                return {
                    "dimensionHeaders": [{"name": "deviceCategory"}],
                    "metricHeaders": [{"name": m} for m in mets],
                    "rows": [
                        {"dimensionValues": [{"value": "desktop"}], "metricValues": [{"value": "30"}, {"value": "24"}, {"value": "2400.0"}, {"value": "55"}][: len(mets)]},
                        {"dimensionValues": [{"value": "mobile"}], "metricValues": [{"value": "20"}, {"value": "6"}, {"value": "300.0"}, {"value": "25"}][: len(mets)]},
                    ],
                }
            return {
                "dimensionHeaders": [{"name": "eventName"}],
                "metricHeaders": [{"name": m} for m in mets],
                "rows": [{"dimensionValues": [{"value": "affiliate_click"}], "metricValues": [{"value": "10"}, {"value": "8"}][: len(mets)]}],
            }

    rep = collect_ga4_truth(reader=_FixtureReader())
    assert rep["status"] == "success" and rep["schema_version"] == 2, rep
    assert len(rep["engines"]) == len(ENGINE_SPECS)
    e1 = rep["engines"]["E1_getecoback_de_au"]
    assert len(e1["daily_trend_7d"]) == 2 and e1["daily_trend_7d"][0]["date"] == "2026-12-19"
    assert any(p["page_path"] == "/guide/heizung-40-qm.html" for p in e1["sprouting_external_pages_7d"])
    # /guide/leaky-high-dwell.html has 5 users & 90s dwell & 0 clicks -> flagged as leak;
    # /guide/fenster-beschlagen-aussen.html is editorial zero-sell -> excluded from leaks!
    leak_paths = [p["page_path"] for p in e1["high_dwell_zero_action_pages"]]
    assert "/guide/leaky-high-dwell.html" in leak_paths, leak_paths
    assert "/guide/fenster-beschlagen-aussen.html" not in leak_paths, leak_paths
    assert e1["device_breakdown_28d"]["mobile_engagement_drop_flagged"] is True

    md = render_markdown(rep)
    assert "OPC GA4-First Daily Page-Level Operator Report" in md
    assert "Top Sprouting External Landing URLs" in md
    assert "High-Dwell Zero-Action Leak URLs" in md
    print(
        f"ok: opc_ga4_truth v2 selftest passed ({len(ENGINE_SPECS)} engines, zero-PII path sanitizer, "
        "D-1/7d daily trend, sprouting URLs, high-dwell 0-action leaks, mobile gap detector)"
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate GA4-First v2 Daily Page-Level Operator Report for MOSS + all 4 OPC houses")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--write", action="store_true", help="Query live GA4 and write data/opc-ga4-truth.json + docs/opc-ga4-truth.md")
    ap.add_argument("--check-fresh", action="store_true")
    ap.add_argument("--max-age-hours", type=float, default=DEFAULT_MAX_AGE_HOURS)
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
    print(
        json.dumps(
            {
                "status": rep.get("status"),
                "schema_version": rep.get("schema_version"),
                "generated_at": rep.get("generated_at"),
                "yesterday_fleet_external_users": (rep.get("fleet_diagnostics") or {}).get("yesterday_fleet_external_users"),
                "sprouting_pages_count": len((rep.get("fleet_diagnostics") or {}).get("top_fleet_sprouting_pages_7d") or []),
                "high_dwell_leaks_count": len((rep.get("fleet_diagnostics") or {}).get("top_fleet_high_dwell_zero_action_leaks") or []),
                "ranking": (rep.get("fleet_diagnostics") or {}).get("ranking_by_expected_usd"),
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0 if rep.get("status") in ("success", "partial") else 1


if __name__ == "__main__":
    raise SystemExit(main())
