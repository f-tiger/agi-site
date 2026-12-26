#!/usr/bin/env python3
"""MOSS & Tri-Cameral Automated CRO Operations & Funnel Leak Auditor (V32).

Pure Python 3 standard library. Zero external paid APIs, zero mutation of business site code.
Automatically detects revenue-bearing CRO conversion leaks, channel-to-landing-page mismatches,
post-publish deploy blackouts, stale GEO datasets, and expired social OAuth tokens across all
5 active revenue engines so the Tri-Cameral system (21:00 Rainmaker / 22:00 IC / 07:00 CRO)
and L4 MOSS catch and fix problems automatically without waiting for manual Chairman screenshots.

Outputs (when invoked with --write):
  - data/opc-cro-ops-audit.json  (machine-readable 5-engine CRO review + ranked auto_cro_actions)
  - docs/opc-cro-ops-review.md   (human-readable daily CRO ops review digest)

Usage:
  python3 tools/fleet/opc_cro_ops_audit.py --selftest
  python3 tools/fleet/opc_cro_ops_audit.py --write [--check-gh-runs]
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
from typing import Any

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(THIS_DIR))
OUT_JSON = os.path.join(ROOT, "data", "opc-cro-ops-audit.json")
OUT_MD = os.path.join(ROOT, "docs", "opc-cro-ops-review.md")

# Editorial zero-Amazon pages on getecoback.com that must NEVER be flagged for missing /dp/ links
ECO_EDITORIAL_ZERO_AMAZON_SLUGS = {
    "fenster-beschlagen-aussen",
    "klimaanlage-mit-heizfunktion",
    "mobile-klimaanlage-ueberwintern",
}

LOW_PAIN_MICRO_RE = re.compile(
    r"lichterkette|kuehlschrank-abtauen|backofen|wasserkocher|toaster|standby",
    re.I,
)

SEVERITY_RANK = {"P0": 0, "P1": 1, "P2": 2, "INFO": 3}


def _read_json(path: str) -> dict[str, Any]:
    if not path or not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _read_text(path: str) -> str:
    if not path or not os.path.isfile(path):
        return ""
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            return f.read()
    except Exception:
        return ""


def _parse_iso(ts: str | None) -> dt.datetime | None:
    raw = str(ts or "").strip()
    if not raw:
        return None
    try:
        parsed = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc)
    except Exception:
        return None


def _safe_float(val: Any, default: float | None = None) -> float | None:
    if val is None or isinstance(val, bool):
        return default
    try:
        out = float(val)
    except (TypeError, ValueError, OverflowError):
        return default
    return out if math.isfinite(out) else default


def _safe_int(val: Any, default: int = 0) -> int:
    if val is None or isinstance(val, bool):
        return default
    try:
        return int(val)
    except (TypeError, ValueError, OverflowError):
        f = _safe_float(val, None)
        return int(f) if f is not None else default


def _run_gh_json(args: list[str], timeout: int = 20) -> Any:
    gh_bin = shutil.which("gh") or ("/opt/antigravity/bin/gh" if os.path.isfile("/opt/antigravity/bin/gh") else None)
    if not gh_bin:
        return None
    try:
        res = subprocess.run(
            [gh_bin] + args,
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
        if res.returncode != 0 or not res.stdout.strip():
            return None
        return json.loads(res.stdout)
    except Exception:
        return None


def _run_gh_text(args: list[str], timeout: int = 25) -> str:
    gh_bin = shutil.which("gh") or ("/opt/antigravity/bin/gh" if os.path.isfile("/opt/antigravity/bin/gh") else None)
    if not gh_bin:
        return ""
    try:
        res = subprocess.run(
            [gh_bin] + args,
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
        return res.stdout if res.returncode == 0 else ""
    except Exception:
        return ""


def _action(
    *,
    action_id: str,
    severity: str,
    engine: str,
    leak_type: str,
    auto_owner: str,
    evidence: str,
    concrete_fix: str,
    target_files: list[str],
    verification_cmd: str,
) -> dict[str, Any]:
    return {
        "id": action_id,
        "severity": severity,
        "engine": engine,
        "leak_type": leak_type,
        "auto_owner": auto_owner,
        "evidence": evidence,
        "concrete_fix": concrete_fix,
        "target_files": target_files,
        "verification_cmd": verification_cmd,
    }


def inspect_ecoback_casefold_integrity(cro_v3_src: str) -> dict[str, Any]:
    """Verify apply_winter_cro_v3.py does not silently miss German ß keys via .casefold()."""
    if not cro_v3_src:
        return {"checked": False, "broken_keys": [], "uses_casefold_map": False}
    uses_cf_map = "BROAD_QUERY_TO_TARGET_CF" in cro_v3_src
    if uses_cf_map:
        return {"checked": True, "broken_keys": [], "uses_casefold_map": True}

    broken: list[str] = []
    m = re.search(r"BROAD_QUERY_TO_TARGET\b[^=]*=\s*\{(.*?)\n\}", cro_v3_src, re.S)
    if m:
        for km in re.finditer(r'^\s*"([^"]+)"\s*:', m.group(1), re.M):
            key = km.group(1)
            if key != key.casefold():
                broken.append(key)
    return {"checked": True, "broken_keys": broken, "uses_casefold_map": False}


def audit_ecoback_shorts_and_cro(
    *,
    shorts_history: dict[str, Any],
    go_html: str,
    site_dir: str,
    cro_v3_src: str,
    money: dict[str, Any],
    gh_probe: dict[str, Any] | None = None,
    shorts_metrics: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    actions: list[dict[str, Any]] = []
    records = [r for r in (shorts_history.get("records") or []) if isinstance(r, dict)]
    recent_5 = list(reversed(records[-5:]))

    # 1A. Latest 3 Shorts synced into /go.html
    missing_on_go: list[str] = []
    checked_go_paths: list[str] = []
    for rec in recent_5[:3]:
        gurl = str(rec.get("guide_url") or "").strip()
        if not gurl.startswith("https://getecoback.com/"):
            continue
        path = urllib.parse.urlsplit(gurl).path or ""
        if not path or path in ("/", "/index.html", "/go.html"):
            continue
        if re.search(r"cbam|eudr", path, re.I):
            continue
        checked_go_paths.append(path)
        if path not in go_html:
            missing_on_go.append(path)

    if missing_on_go:
        actions.append(
            _action(
                action_id="CRO_ECO_GO_HUB_STALE",
                severity="P0",
                engine="E1_getecoback_de_au",
                leak_type="CHANNEL_HUB_SYNC_BLACKOUT",
                auto_owner="morning_cro_0700",
                evidence=f"Latest Short guide path(s) missing from sites/getecoback/site/go.html: {missing_on_go}",
                concrete_fix="Run build_go_hub.py + apply_winter_cro_v3.py + coverage.py --site eco and deploy getecoback.com immediately.",
                target_files=["sites/getecoback/tools/build_go_hub.py", "sites/getecoback/site/go.html"],
                verification_cmd="python3 sites/getecoback/tools/build_go_hub.py && python3 tools/verify_getecoback.py",
            )
        )

    # 1B. Landing-page /dp/ vs /s?k= coverage for latest 5 Shorts
    landing_checks: list[dict[str, Any]] = []
    zero_dp_pages: list[str] = []
    search_heavy_pages: list[str] = []
    for rec in recent_5:
        gurl = str(rec.get("guide_url") or "").strip()
        path = urllib.parse.urlsplit(gurl).path or ""
        if not path or not path.startswith("/"):
            continue
        slug = os.path.splitext(os.path.basename(path))[0].lower()
        if slug in ECO_EDITORIAL_ZERO_AMAZON_SLUGS:
            landing_checks.append({"path": path, "editorial_zero_amazon": True})
            continue
        local_path = os.path.join(site_dir, path.lstrip("/")) if site_dir else ""
        html = _read_text(local_path)
        if not html:
            continue
        dp_cnt = len(re.findall(r"https?://(?:www\.)?amazon\.de/dp/B0[A-Z0-9]{8}", html, re.I))
        sk_cnt = len(re.findall(r"https?://(?:www\.)?amazon\.de/s\?k=", html, re.I))
        landing_checks.append({"path": path, "dp_links": dp_cnt, "search_links": sk_cnt})
        if dp_cnt == 0:
            zero_dp_pages.append(path)
        elif sk_cnt > dp_cnt:
            search_heavy_pages.append(f"{path} (dp={dp_cnt}, s?k={sk_cnt})")

    if zero_dp_pages:
        actions.append(
            _action(
                action_id="CRO_ECO_SHORT_LANDING_ZERO_DP",
                severity="P0",
                engine="E1_getecoback_de_au",
                leak_type="LANDING_PAGE_MONETIZATION_DEAD_END",
                auto_owner="morning_cro_0700",
                evidence=f"Recent Short commercial landing page(s) have 0 direct Amazon.de /dp/ links: {zero_dp_pages}",
                concrete_fix="Wire verified 5-gate /dp/ hero Kurz-Auswahl and calculator result cards via apply_winter_cro_v3.py & winter-cro.js.",
                target_files=[
                    "sites/getecoback/tools/apply_winter_cro_v3.py",
                    "sites/getecoback/site/assets/winter-cro.js",
                ],
                verification_cmd="python3 sites/getecoback/tools/apply_winter_cro_v3.py && python3 tools/verify_getecoback.py",
            )
        )
    elif search_heavy_pages:
        actions.append(
            _action(
                action_id="CRO_ECO_SHORT_LANDING_SEARCH_HEAVY",
                severity="P1",
                engine="E1_getecoback_de_au",
                leak_type="HIGH_FRICTION_SEARCH_FALLBACK",
                auto_owner="morning_cro_0700",
                evidence=f"Recent Short landing page(s) have more /s?k= than direct /dp/ links: {search_heavy_pages}",
                concrete_fix="Upgrade verified product queries in BROAD_QUERY_TO_TARGET / winter-products-de.json to direct /dp/ ASINs.",
                target_files=["sites/getecoback/tools/apply_winter_cro_v3.py"],
                verification_cmd="python3 tools/verify_getecoback.py",
            )
        )

    # 1C. Casefold ß lookup integrity
    cf_check = inspect_ecoback_casefold_integrity(cro_v3_src)
    if cf_check["broken_keys"]:
        actions.append(
            _action(
                action_id="CRO_ECO_CASEFOLD_SS_BUG",
                severity="P1",
                engine="E1_getecoback_de_au",
                leak_type="SILENT_LINK_NORMALIZER_BUG",
                auto_owner="morning_cro_0700",
                evidence=f"apply_winter_cro_v3.py BROAD_QUERY_TO_TARGET has non-casefolded ß keys: {cf_check['broken_keys']}",
                concrete_fix="Normalize BROAD_QUERY_TO_TARGET with {k.casefold(): v} and re-run apply_winter_cro_v3.py.",
                target_files=["sites/getecoback/tools/apply_winter_cro_v3.py"],
                verification_cmd="python3 sites/getecoback/tools/apply_winter_cro_v3.py && python3 tools/verify_getecoback.py",
            )
        )

    # 1D. Micro-topic waste in last 3 Shorts
    micro_recent = [
        str(r.get("guide_url") or "")
        for r in recent_5[:3]
        if LOW_PAIN_MICRO_RE.search(str(r.get("guide_url") or ""))
    ]
    if micro_recent:
        actions.append(
            _action(
                action_id="CRO_ECO_SHORTS_MICRO_TOPIC_DRIFT",
                severity="P2",
                engine="E1_getecoback_de_au",
                leak_type="CHANNEL_TOPIC_SELECTION_DRIFT",
                auto_owner="morning_cro_0700",
                evidence=f"Recent top-3 Shorts included penny-stakes micro-topic(s): {micro_recent}",
                concrete_fix="Verify HIGH_EURO_DUEL_RE (+4) & LOW_PAIN_MICRO_RE (-6) scoring in ecoback_shorts/run_daily_short.py.",
                target_files=["ecoback_shorts/run_daily_short.py", "ecoback_shorts/test_topic_diversity.py"],
                verification_cmd="python3 -m unittest ecoback_shorts/test_topic_diversity.py",
            )
        )

    # 1E. 28d D1 /dp/ click share check
    money_by_site = {s.get("site"): (s.get("money") or {}) for s in (money.get("sites") or []) if isinstance(s, dict)}
    eco_money = money_by_site.get("getecoback") or {}
    clicks_28d = _safe_int(eco_money.get("affiliate_click_28d"), 0)
    dest_28d = ((eco_money.get("affiliate_diagnostics") or {}).get("destinations_28d")) or {}
    dp_clicks_28d = _safe_int(dest_28d.get("product_dp"), 0) or _safe_int(dest_28d.get("product"), 0)
    dp_share_pct = round((dp_clicks_28d / clicks_28d) * 100.0, 1) if clicks_28d > 0 else 0.0
    if clicks_28d >= 10 and dp_share_pct < 50.0:
        actions.append(
            _action(
                action_id="CRO_ECO_LOW_DP_CLICK_SHARE",
                severity="P1",
                engine="E1_getecoback_de_au",
                leak_type="AFFILIATE_SEARCH_LEAKAGE",
                auto_owner="morning_cro_0700",
                evidence=f"getecoback 28d direct /dp/ click share is {dp_share_pct}% ({dp_clicks_28d}/{clicks_28d} clicks < 50% target).",
                concrete_fix="Audit top-clicked German pages in fleet-money.json and replace remaining /s?k= links with 5-gate verified /dp/ ASINs.",
                target_files=["sites/getecoback/tools/apply_winter_cro_v3.py", "sites/getecoback/data/winter-products-de.json"],
                verification_cmd="python3 tools/verify_getecoback.py",
            )
        )

    # 1F. Optional live GitHub Actions probe (post-Short deploy blackout + OAuth token health)
    token_notes: list[dict[str, str]] = []
    post_short_deploy_failed = False
    if gh_probe:
        if gh_probe.get("post_short_deploy_failed"):
            post_short_deploy_failed = True
            actions.append(
                _action(
                    action_id="CRO_ECO_POST_SHORT_DEPLOY_FAILED",
                    severity="P0",
                    engine="E1_getecoback_de_au",
                    leak_type="POST_PUBLISH_DEPLOY_BLACKOUT",
                    auto_owner="morning_cro_0700",
                    evidence=str(gh_probe.get("post_short_deploy_detail") or "deploy-getecoback.yml failed after latest Short publish"),
                    concrete_fix="Diagnose failing deploy-getecoback.yml gate immediately and push green fix so /go.html reflects the live Short during peak surge.",
                    target_files=[".github/workflows/deploy-getecoback.yml", "sites/getecoback/site/go.html"],
                    verification_cmd="gh run list --workflow deploy-getecoback.yml -L 3",
                )
            )
        if gh_probe.get("tiktok_invalid_grant"):
            token_notes.append(
                {
                    "channel": "tiktok_api",
                    "status": "EXPIRED_INVALID_GRANT",
                    "detail": "TIKTOK_REFRESH_TOKEN returned invalid_grant (Ready-Pack artifact still exported cleanly; optional Chairman refresh unlocks API auto-publish).",
                }
            )
            actions.append(
                _action(
                    action_id="TOKEN_OPT_TIKTOK_REFRESH",
                    severity="INFO",
                    engine="E1_getecoback_de_au",
                    leak_type="OPTIONAL_EXTERNAL_TOKEN_EXPIRED",
                    auto_owner="optional_human_token",
                    evidence="Latest daily_ecoback_short.yml log reported TikTok refresh token invalid_grant.",
                    concrete_fix="Optional non-blocking: refresh TIKTOK_REFRESH_TOKEN secret when convenient (MOSS/CRO do not wait).",
                    target_files=[".github/workflows/daily_ecoback_short.yml"],
                    verification_cmd="gh run list --workflow daily_ecoback_short.yml -L 1",
                )
            )
        if gh_probe.get("youtube_upload_only_scope"):
            token_notes.append(
                {
                    "channel": "youtube_oauth",
                    "status": "UPLOAD_ONLY_SCOPE",
                    "detail": "YOUTUBE_REFRESH_TOKEN has youtube.upload-only scope (blocks commentThreads.insert / videos.update; public view-count telemetry is already automated via zero-token Atom RSS).",
                }
            )
            actions.append(
                _action(
                    action_id="TOKEN_OPT_YOUTUBE_FORCE_SSL",
                    severity="INFO",
                    engine="E1_getecoback_de_au",
                    leak_type="OPTIONAL_EXTERNAL_SCOPE_LIMITED",
                    auto_owner="optional_human_token",
                    evidence="Latest daily_ecoback_short.yml log reported upload-only YouTube scope (comment_id=null; public view counts already collected via zero-token Atom RSS).",
                    concrete_fix="Optional non-blocking: add youtube.force-ssl scope to YOUTUBE_REFRESH_TOKEN only if you want auto-posted first comments or videos.update edits (MOSS/CRO do not wait).",
                    target_files=["ecoback_shorts/run_daily_short.py"],
                    verification_cmd="gh run list --workflow daily_ecoback_short.yml -L 1",
                )
            )

    # 1G. Zero-token public YouTube Shorts winner metrics & /go.html viral pinning guard
    m_sum = (shorts_metrics or {}).get("summary") or {}
    top_vid = str(m_sum.get("top_winner_video_id") or "")
    top_views = _safe_int(m_sum.get("top_winner_views"), 0)
    top_path = str(m_sum.get("top_winner_guide_path") or "")
    top_slug = os.path.splitext(os.path.basename(top_path))[0].lower() if top_path else ""
    if top_views >= 200 and top_path and top_slug not in ECO_EDITORIAL_ZERO_AMAZON_SLUGS and top_path not in go_html:
        actions.append(
            _action(
                action_id="CRO_ECO_TOP_WINNER_NOT_PINNED_ON_GO",
                severity="P1",
                engine="E1_getecoback_de_au",
                leak_type="VIRAL_WINNER_NOT_PINNED",
                auto_owner="morning_cro_0700",
                evidence=f"Top live Short {top_vid} ({top_views} public views) guide {top_path} is not pinned on sites/getecoback/site/go.html.",
                concrete_fix="Run build_go_hub.py with refreshed data/ecoback-shorts-metrics.json so top viral Short stays permanently pinned above the fold.",
                target_files=["sites/getecoback/tools/build_go_hub.py", "sites/getecoback/site/go.html"],
                verification_cmd="python3 sites/getecoback/tools/build_go_hub.py",
            )
        )

    summary = {
        "latest_short_video_id": str(recent_5[0].get("video_id") or "") if recent_5 else "",
        "latest_short_guide_url": str(recent_5[0].get("guide_url") or "") if recent_5 else "",
        "go_hub_checked_paths": checked_go_paths,
        "go_hub_missing_paths": missing_on_go,
        "recent_landing_dp_checks": landing_checks,
        "casefold_integrity_ok": len(cf_check["broken_keys"]) == 0,
        "clicks_28d": clicks_28d,
        "dp_clicks_28d": dp_clicks_28d,
        "dp_share_pct_28d": dp_share_pct,
        "post_short_deploy_failed": post_short_deploy_failed,
        "shorts_public_metrics": {
            "generated_at": str((shorts_metrics or {}).get("generated_at") or ""),
            "live_video_count": _safe_int(m_sum.get("live_video_count"), 0),
            "unavailable_video_count": _safe_int(m_sum.get("unavailable_video_count"), 0),
            "total_views_tracked": _safe_int(m_sum.get("total_views_tracked"), 0),
            "median_views": _safe_float(m_sum.get("median_views"), 0.0) or 0.0,
            "top_winner_video_id": top_vid,
            "top_winner_views": top_views,
            "top_winner_guide_path": top_path,
        },
        "channel_token_notes": token_notes,
    }
    return summary, actions


def audit_other_four_engines(
    *,
    cmo: dict[str, Any],
    money: dict[str, Any],
    okr: dict[str, Any],
    now: dt.datetime,
    buysomething_csv_paths: list[str],
    ga4_truth: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    actions: list[dict[str, Any]] = []
    d1_cmo = cmo.get("d1") or {}
    rails = ((cmo.get("railHealth") or {}).get("rails")) or {}
    creem_parts = (((cmo.get("creem") or {}).get("summary")) or {}).get("byPartition") or {}

    # Engine 2: SiteReady B2B (fuse D1 siteReadyWeb7d + cookieless GA4 Property 569305475)
    sr_web = d1_cmo.get("siteReadyWeb7d") if isinstance(d1_cmo.get("siteReadyWeb7d"), dict) else {}
    outreach = cmo.get("outreach") if isinstance(cmo.get("outreach"), dict) else {}
    sr_scans = _safe_int(sr_web.get("externalScansOk"), 0)
    sr_starts = _safe_int(sr_web.get("externalCheckoutStartsOk"), 0)
    raw_sr_err = sr_web.get("externalCheckoutErrors")
    sr_errors_malformed = raw_sr_err not in (None, "") and _safe_float(raw_sr_err, None) is None
    sr_errors = _safe_int(raw_sr_err, 0)
    sr_gtm = (
        cmo.get("sitereadyGtm")
        if isinstance(cmo.get("sitereadyGtm"), dict) and cmo.get("sitereadyGtm")
        else (d1_cmo.get("sitereadyGtm") if isinstance(d1_cmo.get("sitereadyGtm"), dict) else {})
    )
    raw_sr_bounce = outreach.get("hardBounceRatePct")
    if raw_sr_bounce in (None, ""):
        raw_sr_bounce = sr_gtm.get("hardBounceRatePct")
    sr_bounce_malformed = raw_sr_bounce not in (None, "") and _safe_float(raw_sr_bounce, None) is None
    sr_bounce = _safe_float(raw_sr_bounce, None) if raw_sr_bounce not in (None, "") else 0.0
    sr_paid = _safe_int((creem_parts.get("siteready_core") or {}).get("paidOrders"), 0) + _safe_int(
        (creem_parts.get("siteready_eu_battery_dpp") or {}).get("paidOrders"), 0
    )

    ga4_engines_map = ga4_truth.get("engines") if isinstance(ga4_truth, dict) and isinstance(ga4_truth.get("engines"), dict) else {}
    e2_ga4 = ga4_engines_map.get("E2_siteready_b2b") if isinstance(ga4_engines_map.get("E2_siteready_b2b"), dict) else {}
    e2_ev = e2_ga4.get("commercial_events_28d") if isinstance(e2_ga4.get("commercial_events_28d"), dict) else {}
    e2_ext7d = e2_ga4.get("external_7d") if isinstance(e2_ga4.get("external_7d"), dict) else {}
    sr_ga4_audit_viewed_28d = _safe_int(e2_ev.get("sr_audit_viewed"), 0)
    sr_ga4_audit_engaged_28d = _safe_int(e2_ev.get("sr_audit_engaged"), 0)
    sr_ga4_pricing_cta_28d = _safe_int(e2_ev.get("sr_pricing_cta_clicked"), 0)
    sr_ga4_ext_users_7d = _safe_int(e2_ext7d.get("activeUsers"), 0)
    sr_ga4_audits_7d_est = max(1, int(round(sr_ga4_audit_viewed_28d / 4.0))) if sr_ga4_audit_viewed_28d > 0 else 0
    sr_scans_fused_7d = max(sr_scans, sr_ga4_audits_7d_est)

    if sr_errors > 0 or sr_errors_malformed:
        actions.append(
            _action(
                action_id="CRO_SR_CHECKOUT_ERRORS",
                severity="P0",
                engine="E2_siteready_b2b",
                leak_type="PAYMENT_CHECKOUT_FAILURE",
                auto_owner="morning_cro_0700",
                evidence=(
                    f"SiteReady reported externalCheckoutErrors={sr_errors} in 7d."
                    if not sr_errors_malformed
                    else f"SiteReady externalCheckoutErrors telemetry malformed/non-finite ({raw_sr_err!r})."
                ),
                concrete_fix="Inspect SiteReady Creem checkout route & server logs immediately; fix and live-verify HTTP 200.",
                target_files=["../siteready-cloud-private/apps/web/src/app/api/checkout/route.ts"],
                verification_cmd="curl -sSL https://siteready-eu.com/pricing.md | head -n 5",
            )
        )
    if sr_bounce_malformed or (sr_bounce is not None and sr_bounce > 2.0):
        actions.append(
            _action(
                action_id="CRO_SR_OUTREACH_BOUNCE_WARN",
                severity="P0" if (sr_bounce is not None and sr_bounce >= 6.0) else "P1",
                engine="E2_siteready_b2b",
                leak_type="OUTREACH_DELIVERABILITY_RISK",
                auto_owner="morning_cro_0700",
                evidence=(
                    f"Hard email bounce rate is {sr_bounce}% (gold standard <2.0%, hard red line 6.0%)."
                    if not sr_bounce_malformed
                    else f"Hard email bounce rate telemetry malformed/non-finite ({raw_sr_bounce!r}); fail-closed warning raised."
                ),
                concrete_fix="Tighten MX/SMTP recipient hygiene in siteready-lead-radar before next non-DE batch.",
                target_files=["../siteready-cloud-private/tools/siteready-lead-radar/"],
                verification_cmd="gh run list -R f-tiger/siteready-cloud-private --workflow gtm-governance-cron.yml -L 2",
            )
        )
    if sr_starts >= 2 and sr_paid == 0:
        actions.append(
            _action(
                action_id="CRO_SR_CHECKOUT_START_NO_PAID",
                severity="P1",
                engine="E2_siteready_b2b",
                leak_type="CHECKOUT_PRE_PAY_FRICTION",
                auto_owner="morning_cro_0700",
                evidence=f"SiteReady 7d externalCheckoutStartsOk={sr_starts} with 0 verified paid orders.",
                concrete_fix="Audit pre-checkout proof strip, SKU rescue path ($79/$499), and mobile Creem handoff on siteready-eu.com.",
                target_files=["../siteready-cloud-private/apps/web/src/app/(marketing)/eu-battery/EuBatteryCheckoutForm.tsx"],
                verification_cmd="gh run list -R f-tiger/siteready-cloud-private --workflow ci.yml -L 2",
            )
        )
    elif sr_ga4_audit_engaged_28d >= 5 and sr_paid == 0:
        actions.append(
            _action(
                action_id="CRO_SR_GA4_ENGAGED_NO_PAID",
                severity="P1",
                engine="E2_siteready_b2b",
                leak_type="CHECKOUT_PRE_PAY_FRICTION",
                auto_owner="morning_cro_0700",
                evidence=(
                    f"GA4 Property 569305475 recorded sr_audit_viewed={sr_ga4_audit_viewed_28d}, "
                    f"sr_audit_engaged={sr_ga4_audit_engaged_28d}, sr_pricing_cta_clicked={sr_ga4_pricing_cta_28d} "
                    f"(ext_users_7d={sr_ga4_ext_users_7d}) with 0 verified paid orders."
                ),
                concrete_fix="Surface /vs/profound self-serve rescue ($9.90/$29/$79/$499) and 1-click badge drawer next to live audit scorecards.",
                target_files=["../siteready-cloud-private/apps/web/src/app/(marketing)/"],
                verification_cmd="gh run list -R f-tiger/siteready-cloud-private --workflow ci.yml -L 2",
            )
        )

    # Engine 4: BuySomething / SourceRadar
    bs_card_ok = rails.get("buySomethingCardCheckout", True) is not False
    bs_part = creem_parts.get("buysomething") if isinstance(creem_parts, dict) and isinstance(creem_parts.get("buysomething"), dict) else {}
    bs_paid = _safe_int(bs_part.get("paidOrders"), 0)
    newest_csv_age_days: float | None = None
    newest_csv_name = ""
    if buysomething_csv_paths:
        best_mtime = 0.0
        for p in buysomething_csv_paths:
            if os.path.isfile(p):
                mt = os.path.getmtime(p)
                if mt > best_mtime:
                    best_mtime = mt
                    newest_csv_name = os.path.basename(p)
        if best_mtime > 0:
            newest_csv_age_days = round(max(0.0, (now.timestamp() - best_mtime) / 86400.0), 1)
    if not bs_card_ok:
        actions.append(
            _action(
                action_id="CRO_BS_CARD_CHECKOUT_DOWN",
                severity="P0",
                engine="E4_buysomething_sourceradar",
                leak_type="PAYMENT_CHECKOUT_FAILURE",
                auto_owner="morning_cro_0700",
                evidence="CMO rail buySomethingCardCheckout is false.",
                concrete_fix="Verify Creem Live secrets & /api/pack/status + /api/tradetwin/status card_checkout=true.",
                target_files=["sites/buysomething/worker.js"],
                verification_cmd="curl -sS https://source.agiscorecard.com/api/pack/status",
            )
        )
    if newest_csv_age_days is None or newest_csv_age_days > 9.0:
        actions.append(
            _action(
                action_id="CRO_BS_WEEKLY_CSV_STALE",
                severity="P1",
                engine="E4_buysomething_sourceradar",
                leak_type="GEO_DATASET_STALE",
                auto_owner="morning_cro_0700",
                evidence=f"BuySomething sample CSV newest={newest_csv_name or 'MISSING'} age_days={newest_csv_age_days}.",
                concrete_fix="Regenerate weekly sample-2026-W*.csv + Dataset JSON-LD via gen_idea_packs.py and deploy BuySomething.",
                target_files=["sites/buysomething/tools/gen_idea_packs.py", "sites/buysomething/site/packs.html"],
                verification_cmd="python3 sites/buysomething/tools/gen_idea_packs.py --help",
            )
        )

    # Engine 5: BaiPiaoJi (CASE-BOT-005: cross-cap raw D1 submitPostViews against denoised GA4 /submit human users)
    sub_funnel = d1_cmo.get("submitFunnel7d") if isinstance(d1_cmo.get("submitFunnel7d"), dict) else {}
    raw_bpj_views = _safe_int(sub_funnel.get("submitPostViews"), 0)
    bpj_views = raw_bpj_views
    e5_ga4 = ga4_engines_map.get("E5_baipiaoji") if isinstance(ga4_engines_map.get("E5_baipiaoji"), dict) else {}
    if e5_ga4:
        e5_ext7d = e5_ga4.get("external_7d") if isinstance(e5_ga4.get("external_7d"), dict) else {}
        e5_site_users_7d = _safe_int(e5_ext7d.get("activeUsers"), 0)
        sprout_all = []
        if isinstance(ga4_truth, dict) and isinstance(ga4_truth.get("top_fleet_sprouting_pages_7d"), list):
            sprout_all.extend(ga4_truth.get("top_fleet_sprouting_pages_7d") or [])
        for k in ("sprouting_external_pages_7d", "sprouting_pages_7d"):
            if isinstance(e5_ga4.get(k), list):
                sprout_all.extend(e5_ga4.get(k) or [])
        seen_submit_paths: set[str] = set()
        ga4_submit_users_7d = 0
        for row in sprout_all:
            if not isinstance(row, dict):
                continue
            if row.get("engine_id") and row.get("engine_id") != "E5_baipiaoji":
                continue
            pp = (str(row.get("pagePath") or row.get("page_path") or "").strip().rstrip("/") or "/")
            if pp in ("/submit", "/submit.html", "/en/submit", "/en/submit.html") and pp not in seen_submit_paths:
                seen_submit_paths.add(pp)
                ga4_submit_users_7d += _safe_int(row.get("users_7d") or row.get("ext_users_7d"), 0)
        is_ga4_v2 = int((ga4_truth or {}).get("schema_version") or 0) >= 2 or isinstance(e5_ga4.get("sprouting_external_pages_7d"), list)
        human_submit_cap = (ga4_submit_users_7d * 2) if (seen_submit_paths or is_ga4_v2) else e5_site_users_7d
        bpj_views = min(raw_bpj_views, max(0, human_submit_cap))
    bpj_drafts = _safe_int(((d1_cmo.get("checkoutIntentAndOrders") or {}).get("bpjCardDraftsCreated")), 0)
    bpj_actions = (
        _safe_int(sub_funnel.get("badgeVerifiedCount"), 0)
        + _safe_int(sub_funnel.get("sponsorCtaClicks"), 0)
        + _safe_int(sub_funnel.get("siteReadyClicks"), 0)
        + bpj_drafts
    )
    bpj_ctr = round((bpj_actions / bpj_views) * 100.0, 2) if bpj_views > 0 else 0.0
    bpj_rail_ok = rails.get("bpjDualRail990", True) is not False  # Creem card required; Web3 USDT aux is non-blocking
    if not bpj_rail_ok:
        actions.append(
            _action(
                action_id="CRO_BPJ_CHECKOUT_RAIL_DOWN",
                severity="P0",
                engine="E5_baipiaoji",
                leak_type="PAYMENT_CHECKOUT_FAILURE",
                auto_owner="morning_cro_0700",
                evidence="CMO rail bpjDualRail990 (BPJ $9.90 Creem card checkout) is false.",
                concrete_fix="Repair BaiPiaoJi $29/$79 Creem or Web3 payment rail and verify live.",
                target_files=["sites/baipiaoji/functions/api/"],
                verification_cmd="node tools/cmo-monitor/run_cmo_loop.mjs --dry-run",
            )
        )
    if bpj_views >= 50 and bpj_ctr < 2.0:
        actions.append(
            _action(
                action_id="CRO_BPJ_POST_SUBMIT_LOW_CTR",
                severity="P1",
                engine="E5_baipiaoji",
                leak_type="CONVERSION_FUNNEL_DROPOFF",
                auto_owner="morning_cro_0700",
                evidence=f"BaiPiaoJi denoised human post-submit CTR is {bpj_ctr}% ({bpj_actions}/{bpj_views} views < 2.0%).",
                concrete_fix="Sharpen post-submit OAuth/Creem $29/$79 instant dofollow value proof and keep search_empty < 25%.",
                target_files=["sites/baipiaoji/lib/search-results.mjs", "sites/baipiaoji/functions/api/submit.js"],
                verification_cmd="node --test sites/baipiaoji/tests/*.test.mjs",
            )
        )

    # Engine 3: TheDollScout US (ACTIVE revenue engine; >=3 orders/180d PA-API floor)
    g2_cur = ((okr.get("goals") or {}).get("G2_us_associates_keepalive") or {}).get("current") or {}
    us_orders = _safe_int(g2_cur.get("ordered_items_180d") if isinstance(g2_cur, dict) else 0, 0)
    money_by_site = {s.get("site"): (s.get("money") or {}) for s in (money.get("sites") or []) if isinstance(s, dict)}
    tds_money = money_by_site.get("thedollscout") if isinstance(money_by_site.get("thedollscout"), dict) else {}
    tds_clicks_28d = _safe_int(tds_money.get("affiliate_click_28d"), 0)
    if us_orders < 3 and tds_clicks_28d == 0:
        actions.append(
            _action(
                action_id="CRO_TDS_US_KEEPALIVE_ZERO_CLICKS",
                severity="P1",
                engine="E3_thedollscout_us",
                leak_type="KEEPALIVE_CLICK_DROUGHT",
                auto_owner="morning_cro_0700",
                evidence=f"TheDollScout Amazon US keepalive is {us_orders}/3 orders with 0 affiliate clicks in 28d.",
                concrete_fix="Grow US collector entry traffic and keep verified US /dp/ links above the fold on Google US entry pages (/brands/smiski, /rarity, /collection-tracker); TDS is an ACTIVE engine (freeze abolished 2026-12-20).",
                target_files=["sites/thedollscout/"],
                verification_cmd="gh run list --workflow tds-indexnow.yml -L 2",
            )
        )

    return (
        {
            "E2_siteready_b2b": {
                "scans_7d": sr_scans_fused_7d,
                "scans_7d_d1": sr_scans,
                "scans_7d_fused": sr_scans_fused_7d,
                "ga4_569305475_audit_viewed_28d": sr_ga4_audit_viewed_28d,
                "ga4_569305475_audit_engaged_28d": sr_ga4_audit_engaged_28d,
                "ga4_569305475_pricing_cta_clicked_28d": sr_ga4_pricing_cta_28d,
                "ga4_569305475_ext_users_7d": sr_ga4_ext_users_7d,
                "checkout_starts_7d": sr_starts,
                "checkout_errors_7d": sr_errors,
                "hard_bounce_rate_pct": sr_bounce,
                "paid_orders_creem": sr_paid,
            },
            "E4_buysomething_sourceradar": {
                "card_checkout_ok": bs_card_ok,
                "paid_orders_creem": bs_paid,
                "newest_sample_csv": newest_csv_name,
                "newest_sample_csv_age_days": newest_csv_age_days,
            },
            "E5_baipiaoji": {
                "payment_rails_ok": bpj_rail_ok,
                "submit_post_views_7d": bpj_views,
                "raw_submit_post_views_7d": raw_bpj_views,
                "submit_actions_7d": bpj_actions,
                "submit_ctr_pct": bpj_ctr,
            },
            "E3_thedollscout_us": {
                "us_orders_180d": us_orders,
                "us_keepalive_gap": max(0, 3 - us_orders),
                "affiliate_clicks_28d": tds_clicks_28d,
            },
        },
        actions,
    )


def probe_gh_shorts_and_deploy() -> dict[str, Any]:
    """Read-only GitHub Actions inspection for post-Short deploy blackouts & OAuth token expiry."""
    result: dict[str, Any] = {
        "checked": False,
        "post_short_deploy_failed": False,
        "post_short_deploy_detail": "",
        "tiktok_invalid_grant": False,
        "youtube_upload_only_scope": False,
    }
    short_runs = _run_gh_json(
        [
            "run",
            "list",
            "-R",
            "f-tiger/agi-site",
            "--workflow",
            "daily_ecoback_short.yml",
            "-L",
            "2",
            "--json",
            "databaseId,status,conclusion,createdAt",
        ]
    )
    deploy_runs = _run_gh_json(
        [
            "run",
            "list",
            "-R",
            "f-tiger/agi-site",
            "--workflow",
            "deploy-getecoback.yml",
            "-L",
            "6",
            "--json",
            "databaseId,status,conclusion,createdAt,event",
        ]
    )
    if not isinstance(short_runs, list) or not short_runs:
        return result
    result["checked"] = True
    latest_short = short_runs[0]
    short_id = latest_short.get("databaseId")
    short_ts = _parse_iso(latest_short.get("createdAt"))

    if isinstance(deploy_runs, list) and short_ts is not None:
        # Check if the most recent completed deploy-getecoback run after latest Short failed without a later success
        after_runs = [
            r
            for r in deploy_runs
            if isinstance(r, dict)
            and r.get("status") == "completed"
            and (_parse_iso(r.get("createdAt")) or dt.datetime.min.replace(tzinfo=dt.timezone.utc)) >= short_ts
        ]
        if after_runs:
            latest_after = after_runs[0]
            if latest_after.get("conclusion") not in ("success", "neutral", "skipped"):
                result["post_short_deploy_failed"] = True
                result["post_short_deploy_detail"] = (
                    f"Latest deploy-getecoback.yml run {latest_after.get('databaseId')} "
                    f"({latest_after.get('event')}) concluded {latest_after.get('conclusion')} "
                    f"after Short run {short_id}"
                )

    if short_id:
        log_txt = _run_gh_text(["run", "view", str(short_id), "-R", "f-tiger/agi-site", "--log"], timeout=25)
        if log_txt:
            if "invalid_grant" in log_txt and "TikTok" in log_txt:
                result["tiktok_invalid_grant"] = True
            if "upload-only scope" in log_txt or "youtube.upload" in log_txt:
                result["youtube_upload_only_scope"] = True
    return result


def audit_customer_ux_defects(customer_ux_audit: dict[str, Any] | None) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    actions: list[dict[str, Any]] = []
    if not isinstance(customer_ux_audit, dict):
        return {"checked": False, "p0_critical": 0, "p1_high": 0, "p2_medium": 0, "total_checks": 0}, actions
    counts = customer_ux_audit.get("counts") or {}
    summary = {
        "checked": True,
        "generated_at": customer_ux_audit.get("generated_at"),
        "mode": customer_ux_audit.get("mode"),
        "probe_status": customer_ux_audit.get("probe_status"),
        "total_checks": _safe_int(customer_ux_audit.get("total_checks"), 0),
        "p0_critical": _safe_int(counts.get("p0_critical"), 0),
        "p1_high": _safe_int(counts.get("p1_high"), 0),
        "p2_medium": _safe_int(counts.get("p2_medium"), 0),
    }
    seen: set[tuple[str, str, str]] = set()
    for it in customer_ux_audit.get("issues") or []:
        if not isinstance(it, dict):
            continue
        sev = str(it.get("severity") or "")
        if sev not in ("P0", "P1"):
            continue
        code = str(it.get("code") or "UX_DEFECT")
        site = str(it.get("site") or "fleet")
        page_id = str(it.get("pageId") or "page")
        vp = str(it.get("viewport") or "all")
        dedup_key = (sev, code, f"{site}:{page_id}")
        if dedup_key in seen:
            continue
        seen.add(dedup_key)
        eng_map = {
            "getecoback.com": "E1_getecoback_de_au",
            "siteready-eu.com": "E2_siteready_b2b",
            "siteready.agiscorecard.com": "E2_siteready_b2b",
            "thedollscout.com": "E3_thedollscout_us",
            "source.agiscorecard.com": "E4_buysomething_sourceradar",
            "baipiaoji.com": "E5_baipiaoji",
        }
        actions.append({
            "id": f"CRO_UX_{code}_{site.split('.')[0].upper()}",
            "severity": sev,
            "engine": eng_map.get(site, "FLEET_UX"),
            "auto_owner": "07_cro_and_moss",
            "evidence": f"[{vp}] {site}/{page_id}: {it.get('summary')}",
            "concrete_fix": "Fix the customer-visible Web/Mobile/App-WebView or cloud config defect and re-verify via `python3 tools/fleet/opc_customer_ux_audit.py --mode local|live --write --fail-on-p0`.",
        })
    return summary, actions


def classify_engine_funnel_stage(
    engine_id: str,
    eng_summary: dict[str, Any],
    engine_actions: list[dict[str, Any]],
) -> str:
    """Deterministic V34 Three-Stage Funnel Router (FUNNEL_STAGE_GATE_V34)."""
    if any(a.get("severity") == "P0" for a in engine_actions):
        return "STAGE_0_PIPE_BROKEN"
    if engine_id == "E1_getecoback_de_au":
        live_cnt = _safe_int(((eng_summary.get("shorts_public_metrics") or {}).get("live_video_count")), 0)
        clicks = _safe_int(eng_summary.get("clicks_28d"), 0)
        dp_share = _safe_float(eng_summary.get("dp_share_pct_28d"), 0.0) or 0.0
        if clicks < 10 and live_cnt < 5:
            return "STAGE_1_TRAFFIC_STARVED"
        if dp_share < 50.0 or engine_actions:
            return "STAGE_2_CONVERSION_LEAK"
        return "STAGE_3_SCALING"
    if engine_id == "E2_siteready_b2b":
        scans = _safe_int(eng_summary.get("scans_7d"), 0)
        paid = _safe_int(eng_summary.get("paid_orders_creem"), 0)
        if scans < 5:
            return "STAGE_1_TRAFFIC_STARVED"
        if paid == 0 or engine_actions:
            return "STAGE_2_CONVERSION_LEAK"
        return "STAGE_3_SCALING"
    if engine_id == "E3_thedollscout_us":
        clicks = _safe_int(eng_summary.get("affiliate_clicks_28d"), 0)
        orders = _safe_int(eng_summary.get("us_orders_180d"), 0)
        if clicks == 0 and orders < 3:
            return "STAGE_2_CONVERSION_LEAK"
        return "STAGE_3_SCALING" if orders >= 3 else "STAGE_2_CONVERSION_LEAK"
    if engine_id == "E4_buysomething_sourceradar":
        paid = _safe_int(eng_summary.get("paid_orders_creem"), 0)
        if engine_actions or paid == 0:
            return "STAGE_1_TRAFFIC_STARVED"
        return "STAGE_3_SCALING"
    if engine_id == "E5_baipiaoji":
        views = _safe_int(eng_summary.get("submit_post_views_7d"), 0)
        ctr = _safe_float(eng_summary.get("submit_ctr_pct"), 0.0) or 0.0
        if views < 15:
            return "STAGE_1_TRAFFIC_STARVED"
        if ctr < 2.0 or engine_actions:
            return "STAGE_2_CONVERSION_LEAK"
        return "STAGE_3_SCALING"
    return "STAGE_2_CONVERSION_LEAK"


def probe_growth_pipes_code_health(root_dir: str) -> list[dict[str, Any]]:
    """Inspects local/cross-repo growth & attribution pipes for Stage-0 self-locks."""
    actions: list[dict[str, Any]] = []
    tds_contract = _read_text(os.path.join(root_dir, "sites", "thedollscout", "collector-assets", "shopping-contract.mjs"))
    if tds_contract and "'/series/'" not in tds_contract and '"/series/"' not in tds_contract:
        actions.append(
            _action(
                action_id="CRO_TDS_SERIES_BEACON_DROPPED",
                severity="P0",
                engine="E3_thedollscout_us",
                leak_type="STAGE_0_PIPE_BROKEN",
                auto_owner="morning_cro_0700",
                evidence="TheDollScout shopping-contract.mjs omits /series/* from SHOPPING_PATHS, silently dropping 100% of affiliate_click beacons across 22 blind-box series pages.",
                concrete_fix="Add /series/*, /where-to-buy*, and /collection-tracker* to SHOPPING_PATHS in shopping-contract.mjs.",
                target_files=["sites/thedollscout/collector-assets/shopping-contract.mjs"],
                verification_cmd="node --test sites/thedollscout/tests/*.mjs",
            )
        )

    sr_cloud_root = os.path.abspath(os.path.join(root_dir, "..", "siteready-cloud-private"))
    sr_root = sr_cloud_root if os.path.isdir(sr_cloud_root) else os.path.abspath(os.path.join(root_dir, "..", "siteready-ai"))
    if os.path.isdir(sr_root):
        auto_ctrl = _read_text(os.path.join(sr_root, "apps", "web", "src", "lib", "gtm", "autonomy-controller.ts"))
        if auto_ctrl and "state.complaints_total >= 1" in auto_ctrl and "complaints_14d" not in auto_ctrl:
            actions.append(
                _action(
                    action_id="CRO_SR_GTM_LIFETIME_COMPLAINT_BRICK",
                    severity="P0",
                    engine="E2_siteready_b2b",
                    leak_type="STAGE_0_PIPE_BROKEN",
                    auto_owner="morning_cro_0700",
                    evidence="SiteReady autonomy-controller.ts checks lifetime monotonic state.complaints_total >= 1, permanently re-bricking system_paused=1 forever.",
                    concrete_fix="Upgrade autonomy-controller.ts to a 14-day rolling complaint window (<0.3%) + 72h cooldown self-heal and enforce 1-Touch Cold Outbound Law.",
                    target_files=["../siteready-cloud-private/apps/web/src/lib/gtm/autonomy-controller.ts"],
                    verification_cmd="gh run list -R f-tiger/siteready-cloud-private --workflow ci.yml -L 2",
                )
            )
        sr_sitemap = _read_text(os.path.join(sr_root, "apps", "web", "src", "app", "sitemap.ts"))
        if sr_sitemap and "const now = new Date()" in sr_sitemap:
            actions.append(
                _action(
                    action_id="CRO_SR_DYNAMIC_SITEMAP_LASTMOD_SPOOF",
                    severity="P1",
                    engine="E2_siteready_b2b",
                    leak_type="STAGE_1_GSC_CRAWL_FREEZE",
                    auto_owner="morning_cro_0700",
                    evidence="SiteReady sitemap.ts sets per-request new Date() on all static routes, eroding Googlebot <lastmod> trust (GSC stuck at 1/44).",
                    concrete_fix="Replace dynamic new Date() in sitemap.ts with deterministic STATIC_ROUTE_LASTMOD content timestamps.",
                    target_files=["../siteready-cloud-private/apps/web/src/app/sitemap.ts"],
                    verification_cmd="gh run list -R f-tiger/siteready-cloud-private --workflow ci.yml -L 2",
                )
            )
    return actions


def audit_ga4_daily_page_diagnostics(
    ga4_truth: dict[str, Any] | None,
    now: dt.datetime,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Ingests v2 daily page-level GA4 truth into actionable URL-anchored CRO operations."""
    if not ga4_truth or not isinstance(ga4_truth, dict):
        return {"checked": False}, []

    actions: list[dict[str, Any]] = []
    gen_dt = _parse_iso(ga4_truth.get("generated_at"))
    age_h = round((now - gen_dt).total_seconds() / 3600.0, 1) if gen_dt else 999.0
    schema_ver = _safe_int(ga4_truth.get("schema_version"), 1)
    fd = ga4_truth.get("fleet_diagnostics") if isinstance(ga4_truth.get("fleet_diagnostics"), dict) else {}
    engines = ga4_truth.get("engines") if isinstance(ga4_truth.get("engines"), dict) else {}

    if schema_ver < 2 or age_h > 18.0:
        actions.append(
            _action(
                action_id="CRO_GA4_DAILY_TRUTH_STALE_OR_COARSE",
                severity="P1",
                engine="FLEET",
                leak_type="GA4_OPERATOR_BLINDNESS",
                auto_owner="moss_or_watchdog",
                evidence=f"data/opc-ga4-truth.json is age={age_h}h (limit <=18h) or schema_version={schema_ver} (<2 page-level).",
                concrete_fix="Trigger opc-ga4-daily-refresh.yml or run python3 tools/fleet/opc_ga4_truth.py --write so all 4 houses analyze fresh D-1 & pagePath truth.",
                target_files=[".github/workflows/opc-ga4-daily-refresh.yml", "tools/fleet/opc_ga4_truth.py"],
                verification_cmd="python3 tools/fleet/opc_ga4_truth.py --check-fresh --max-age-hours 18",
            )
        )

    leaks = fd.get("top_fleet_high_dwell_zero_action_leaks") or []
    sprouts = fd.get("top_fleet_sprouting_pages_7d") or []

    e1_leaks = [
        lk for lk in leaks
        if isinstance(lk, dict)
        and lk.get("engine_id") == "E1_getecoback_de_au"
        and (_safe_float(lk.get("avg_dwell_sec"), 0.0) or 0.0) >= 45.0
        and (_safe_float(lk.get("attention_sec_28d"), 0.0) or 0.0) >= 120.0
    ]
    if e1_leaks:
        top_desc = ", ".join(f"{x['page_path']} ({x['ext_users_28d']}u, {x['avg_dwell_sec']}s)" for x in e1_leaks[:3])
        actions.append(
            _action(
                action_id="CRO_GA4_E1_HIGH_DWELL_ZERO_CLICK_URLS",
                severity="P1",
                engine="E1_getecoback_de_au",
                leak_type="STAGE_2_PAGE_CONVERSION_LEAK",
                auto_owner="morning_cro_0700",
                evidence=f"Live GA4 v2 caught high-dwell German/EN guides with 0 commercial clicks: {top_desc}.",
                concrete_fix="Surface intent-matched verified /dp/ quick-pick cards and mobile-visible above-fold calculator CTA on these exact trafficked guides.",
                target_files=[f"sites/getecoback/site{x['page_path']}" for x in e1_leaks[:3] if str(x.get("page_path", "")).endswith(".html")] or ["sites/getecoback/tools/apply_winter_cro_v3.py"],
                verification_cmd="python3 tools/verify_getecoback.py",
            )
        )

    f0_leaks = [
        lk for lk in leaks
        if isinstance(lk, dict)
        and lk.get("engine_id") == "F0_agiscorecard_feeder"
        and lk.get("page_path") not in ("/", "/index.html", "/cn", "/cn.html")
        and (_safe_float(lk.get("attention_sec_28d"), 0.0) or 0.0) >= 150.0
    ]
    if f0_leaks:
        f0_desc = ", ".join(f"{x['page_path']} ({x['ext_users_28d']}u, {x['avg_dwell_sec']}s)" for x in f0_leaks[:3])
        actions.append(
            _action(
                action_id="CRO_GA4_F0_DEEP_ARTICLES_ZERO_BRIDGE_CLICKS",
                severity="P1",
                engine="E2_siteready_b2b",
                leak_type="STAGE_1_FEEDER_BRIDGE_GAP",
                auto_owner="morning_cro_0700",
                evidence=f"Live GA4 v2 shows Bing/ChatGPT readers dwelling on agiscorecard deep articles with 0 BOFU bridge clicks: {f0_desc}.",
                concrete_fix="Inject contextual SiteReady AI-Readiness / SourceRadar BOFU bridge card onto top trafficked agiscorecard deep articles.",
                target_files=["sites/agiscorecard/tools/build_home_focus.py"],
                verification_cmd="python3 tools/fleet-analytics/coverage.py --site agiscorecard",
            )
        )

    mobile_drops: list[str] = []
    for eid, edoc in engines.items():
        if not isinstance(edoc, dict) or eid.startswith("F0_"):
            continue
        dev = edoc.get("device_breakdown_28d") or {}
        if dev.get("mobile_engagement_drop_flagged"):
            mobile_drops.append(eid)
            m_share = dev.get("mobile_user_share_pct", 0.0)
            actions.append(
                _action(
                    action_id=f"CRO_GA4_MOBILE_ENGAGEMENT_DROP_{eid.split('_')[0]}",
                    severity="P2",
                    engine=eid,
                    leak_type="MOBILE_ENGAGEMENT_DROP",
                    auto_owner="morning_cro_0700",
                    evidence=f"GA4 v2 device split shows mobile carries {m_share}% of external users on {eid} but <45% of desktop average dwell.",
                    concrete_fix="Audit top mobile landing URLs at 375px/360px so primary calculator/action card appears above the first mobile fold.",
                    target_files=["tools/fleet/opc_customer_ux_audit.py"],
                    verification_cmd="python3 tools/fleet/opc_customer_ux_audit.py --mode ci-read",
                )
            )

    summary = {
        "checked": True,
        "schema_version": schema_ver,
        "age_hours": age_h,
        "fresh_le_18h": age_h <= 18.0 and schema_ver >= 2,
        "yesterday_fleet_external_users": _safe_int(fd.get("yesterday_fleet_external_users"), 0),
        "yesterday_fleet_external_engaged": _safe_int(fd.get("yesterday_fleet_external_engaged"), 0),
        "curr_7d_fleet_external_engaged": _safe_int(fd.get("curr_7d_fleet_external_engaged"), 0),
        "fleet_wow_engaged_delta_pct": _safe_float(fd.get("fleet_wow_engaged_delta_pct"), None),
        "top_sprouting_pages_7d": [
            {"engine_id": x["engine_id"], "page_path": x["page_path"], "ext_users_7d": x["ext_users_7d"], "primary_source": x.get("primary_source")}
            for x in sprouts[:8]
        ],
        "top_high_dwell_zero_action_leaks": [
            {"engine_id": x["engine_id"], "page_path": x["page_path"], "ext_users_28d": x["ext_users_28d"], "avg_dwell_sec": x["avg_dwell_sec"]}
            for x in leaks[:8]
        ],
        "mobile_drop_engines": mobile_drops,
    }
    return summary, actions


def audit_ten_engine_and_wow_contraction(
    ga4_truth: dict[str, Any] | None,
    cro_coo_scorecard: dict[str, Any] | None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Detects Fleet/Per-Engine GA4 WoW contractions and 10-Engine Anti-Goodhart drought/concentration/stagnation."""
    actions: list[dict[str, Any]] = []
    fleet_wow_pct: float | None = None
    contracting_engines: list[dict[str, Any]] = []

    if isinstance(ga4_truth, dict) and ga4_truth:
        fd = ga4_truth.get("fleet_diagnostics") if isinstance(ga4_truth.get("fleet_diagnostics"), dict) else {}
        prev_7d_fleet = _safe_float(fd.get("prev_7d_fleet_external_engaged"), 0.0) or 0.0
        fleet_wow_pct = _safe_float(fd.get("fleet_wow_engaged_delta_pct"), None)
        if fleet_wow_pct is not None:
            if fleet_wow_pct <= -25.0 and (prev_7d_fleet >= 20.0 or prev_7d_fleet == 0.0):
                actions.append(
                    _action(
                        action_id="CRO_FLEET_WOW_SEVERE_CONTRACTION",
                        severity="P0",
                        engine="FLEET_ALL_ENGINES",
                        leak_type="TRAFFIC_WOW_CONTRACTION",
                        auto_owner="morning_cro_0700",
                        evidence=f"GA4 v2 fleet external engaged sessions contracted {fleet_wow_pct:+.1f}% WoW (prev_7d={prev_7d_fleet:g}).",
                        concrete_fix="Execute multi-engine external acquisition breakout (DR96 leaderboard/dataset + Dual A2A/SKILL + IndexNow + Ship-Loudly drop).",
                        target_files=["data/opc-ga4-truth.json", "data/opc-cro-coo-scorecard.json"],
                        verification_cmd="python3 tools/fleet/opc_cro_coo_scorecard.py --selftest --write",
                    )
                )
            elif -25.0 < fleet_wow_pct <= -20.0 and (prev_7d_fleet >= 20.0 or prev_7d_fleet == 0.0):
                actions.append(
                    _action(
                        action_id="CRO_FLEET_WOW_CONTRACTION",
                        severity="P1",
                        engine="FLEET_ALL_ENGINES",
                        leak_type="TRAFFIC_WOW_CONTRACTION",
                        auto_owner="morning_cro_0700",
                        evidence=f"GA4 v2 fleet external engaged sessions contracted {fleet_wow_pct:+.1f}% WoW.",
                        concrete_fix="Accelerate external acquisition across dormant ENG_01..ENG_08 channels and verify IndexNow.",
                        target_files=["data/opc-ga4-truth.json"],
                        verification_cmd="python3 tools/fleet/opc_ga4_truth.py --check-fresh --max-age-hours 18",
                    )
                )

        engines_map = ga4_truth.get("engines") if isinstance(ga4_truth.get("engines"), dict) else {}
        for eid, g_eng in engines_map.items():
            if not isinstance(g_eng, dict):
                continue
            ext_prev = g_eng.get("external_prev7d") if isinstance(g_eng.get("external_prev7d"), dict) else {}
            wow_map = g_eng.get("wow_delta_pct") if isinstance(g_eng.get("wow_delta_pct"), dict) else {}
            prev_eng = _safe_float(ext_prev.get("engagedSessions"), 0.0) or 0.0
            wow_val = _safe_float(wow_map.get("external_engaged_sessions"), None)
            if wow_val is not None and wow_val <= -20.0 and prev_eng >= 8.0:
                short_tag = str(eid).split("_")[0].upper()
                contracting_engines.append({"engine_id": eid, "wow_engaged_pct": wow_val, "prev_7d": prev_eng})
                actions.append(
                    _action(
                        action_id=f"CRO_GA4_WOW_CONTRACTION_{short_tag}",
                        severity="P1",
                        engine=str(eid),
                        leak_type="ENGINE_WOW_CONTRACTION",
                        auto_owner="morning_cro_0700",
                        evidence=f"{eid} external engaged sessions contracted {wow_val:+.1f}% WoW (prev_7d={prev_eng:g}).",
                        concrete_fix="Clone top sprouting external queries, verify IndexNow/crawl-diet, and ship an off-site DR96/viral artifact drop.",
                        target_files=["data/opc-ga4-truth.json"],
                        verification_cmd="python3 tools/fleet/opc_rsi_pain_miner.py --write",
                    )
                )

    sc_summary: dict[str, Any] = {
        "checked": bool(isinstance(cro_coo_scorecard, dict) and cro_coo_scorecard),
        "fleet_wow_engaged_delta_pct": fleet_wow_pct,
        "contracting_engines": contracting_engines,
        "active_engines_7d": None,
        "dormant_engines_7d": [],
        "final_grade": None,
    }

    if isinstance(cro_coo_scorecard, dict) and cro_coo_scorecard:
        hc = cro_coo_scorecard.get("hard_caps") if isinstance(cro_coo_scorecard.get("hard_caps"), dict) else {}
        active_cnt = _safe_int(cro_coo_scorecard.get("active_engines_7d"), 0)
        raw_dormant = cro_coo_scorecard.get("dormant_engines_7d")
        dormant = list(raw_dormant) if isinstance(raw_dormant, list) else []
        max_share = _safe_float(cro_coo_scorecard.get("max_single_engine_share_7d_pct"), 0.0) or 0.0
        video_tunnel = bool(hc.get("video_tunnel_vision_violated_24h", cro_coo_scorecard.get("video_tunnel_vision_violated_24h", False)))
        single_ch = bool(hc.get("single_channel_concentration_violated_7d", cro_coo_scorecard.get("single_channel_concentration_violated_7d", False)))
        stagnation = bool(hc.get("stagnation_auto_pivot_triggered", cro_coo_scorecard.get("stagnation_auto_pivot_triggered", False)))
        raw_stag = cro_coo_scorecard.get("stagnation_pivot_engines")
        stag_engines = list(raw_stag) if isinstance(raw_stag, list) else []

        sc_summary.update(
            {
                "active_engines_7d": active_cnt,
                "dormant_engines_7d": dormant,
                "max_single_engine_share_7d_pct": max_share,
                "final_grade": cro_coo_scorecard.get("final_grade"),
                "recommended_grade_ceiling": cro_coo_scorecard.get("recommended_grade_ceiling"),
            }
        )

        if video_tunnel or single_ch:
            actions.append(
                _action(
                    action_id="CRO_OPS_SINGLE_CHANNEL_CONCENTRATION",
                    severity="P0" if video_tunnel else "P1",
                    engine="FLEET_10_ENGINE_OPS",
                    leak_type="SINGLE_CHANNEL_CONCENTRATION",
                    auto_owner="morning_cro_0700",
                    evidence=(
                        f"10-engine diversity cap tripped: active_engines_7d={active_cnt}/10, "
                        f"max_share={max_share}%, video_tunnel_vision_24h={video_tunnel}."
                    ),
                    concrete_fix="Ship across >=3 distinct AI-native engines (Dual A2A/SKILL, n8n templates, live leaderboards, viral badges, /vs/profound) — never video-only.",
                    target_files=["data/opc-cro-coo-scorecard.json"],
                    verification_cmd="python3 tools/fleet/opc_cro_coo_scorecard.py --selftest --write",
                )
            )
        if stagnation:
            actions.append(
                _action(
                    action_id="CRO_OPS_STAGNATION_PIVOT_REQUIRED",
                    severity="P1",
                    engine="FLEET_10_ENGINE_OPS",
                    leak_type="STAGNATION_AUTO_PIVOT",
                    auto_owner="morning_cro_0700",
                    evidence=f"Engines stuck >=14d in SEVERE_TRAFFIC_FAMINE with flat/negative GA4: {stag_engines}.",
                    concrete_fix="Register and ship an explicit offer/channel pivot experiment (is_pivot_experiment=true) via opc_experiment_ledger.py.",
                    target_files=["data/opc-experiment-ledger.jsonl"],
                    verification_cmd="python3 tools/fleet/opc_experiment_ledger.py --selftest --write",
                )
            )
        if dormant:
            actions.append(
                _action(
                    action_id="CRO_OPS_DORMANT_ENGINES_7D",
                    severity="P1" if (len(dormant) >= 4 or active_cnt < 3) else "P2",
                    engine="FLEET_10_ENGINE_OPS",
                    leak_type="DORMANT_OPS_ENGINES",
                    auto_owner="morning_cro_0700",
                    evidence=f"{len(dormant)}/10 AI-native ops engines had 0 actions in 7d: {dormant[:6]}.",
                    concrete_fix="Dispatch ops-ai-distribution-atomizer & ops-revenue-lifecycle-conversion against top PAIN-OPS-ENG* tasks.",
                    target_files=["data/opc-cro-coo-scorecard.json", "data/rsi-company/pain-ledger.json"],
                    verification_cmd="python3 tools/fleet/opc_rsi_pain_miner.py --write",
                )
            )

    return sc_summary, actions


def build_cro_ops_audit(
    *,
    now: dt.datetime,
    shorts_history: dict[str, Any],
    go_html: str,
    site_dir: str,
    cro_v3_src: str,
    cmo: dict[str, Any],
    money: dict[str, Any],
    okr: dict[str, Any],
    buysomething_csv_paths: list[str],
    gh_probe: dict[str, Any] | None = None,
    shorts_metrics: dict[str, Any] | None = None,
    customer_ux_audit: dict[str, Any] | None = None,
    growth_pipe_actions: list[dict[str, Any]] | None = None,
    ga4_truth: dict[str, Any] | None = None,
    cro_coo_scorecard: dict[str, Any] | None = None,
) -> dict[str, Any]:
    now_iso = now.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    eco_summary, eco_actions = audit_ecoback_shorts_and_cro(
        shorts_history=shorts_history,
        go_html=go_html,
        site_dir=site_dir,
        cro_v3_src=cro_v3_src,
        money=money,
        gh_probe=gh_probe,
        shorts_metrics=shorts_metrics,
    )
    other_engines, other_actions = audit_other_four_engines(
        cmo=cmo,
        money=money,
        okr=okr,
        now=now,
        buysomething_csv_paths=buysomething_csv_paths,
        ga4_truth=ga4_truth,
    )
    ux_summary, ux_actions = audit_customer_ux_defects(customer_ux_audit)
    ga4_summary, ga4_actions = audit_ga4_daily_page_diagnostics(ga4_truth, now)
    ten_eng_summary, ten_eng_actions = audit_ten_engine_and_wow_contraction(ga4_truth, cro_coo_scorecard)
    all_actions = eco_actions + other_actions + ux_actions + ga4_actions + ten_eng_actions + list(growth_pipe_actions or [])
    all_actions.sort(key=lambda a: (SEVERITY_RANK.get(a["severity"], 9), a["engine"], a["id"]))

    p0 = [a for a in all_actions if a["severity"] == "P0"]
    p1 = [a for a in all_actions if a["severity"] == "P1"]
    p2 = [a for a in all_actions if a["severity"] == "P2"]
    info = [a for a in all_actions if a["severity"] == "INFO"]
    autonomous_open = [a for a in all_actions if a["auto_owner"] != "optional_human_token"]

    if p0:
        overall = "CRITICAL_LEAK"
    elif p1 or p2:
        overall = "ACTION_NEEDED"
    else:
        overall = "HEALTHY"

    engines = {"E1_getecoback_de_au": eco_summary}
    engines.update(other_engines)
    funnel_stages: dict[str, str] = {}
    for eng_id, eng_sum in engines.items():
        eng_acts = [a for a in all_actions if a.get("engine") == eng_id and a.get("auto_owner") != "optional_human_token"]
        st = classify_engine_funnel_stage(eng_id, eng_sum, eng_acts)
        eng_sum["funnel_stage"] = st
        funnel_stages[eng_id] = st

    return {
        "schema_version": 2,
        "engine_version": "V34_STAGE_0_1_2_GROWTH_CRO_AUDITOR",
        "generated_at": now_iso,
        "overall_status": overall,
        "funnel_stages": funnel_stages,
        "counts": {
            "p0_critical": len(p0),
            "p1_high": len(p1),
            "p2_medium": len(p2),
            "info_optional_human_token": len(info),
            "autonomous_actionable_total": len(autonomous_open),
        },
        "top_autonomous_action": autonomous_open[0] if autonomous_open else None,
        "engines": engines,
        "customer_ux_audit": ux_summary,
        "ga4_daily_operator_digest": ga4_summary,
        "ten_engine_ops_health": ten_eng_summary,
        "auto_cro_actions": all_actions,
        "gh_probe_checked": bool((gh_probe or {}).get("checked")),
    }


def render_markdown(audit: dict[str, Any]) -> str:
    c = audit.get("counts") or {}
    lines = [
        "# OPC 5-Engine Automated CRO Operations & Funnel Review",
        "",
        f"- **Generated (UTC)**: `{audit.get('generated_at')}`",
        f"- **Overall Status**: `{audit.get('overall_status')}` "
        f"(P0=`{c.get('p0_critical', 0)}`, P1=`{c.get('p1_high', 0)}`, "
        f"P2=`{c.get('p2_medium', 0)}`, Optional Token Info=`{c.get('info_optional_human_token', 0)}`)",
        f"- **GitHub Actions Deep Probe**: `{audit.get('gh_probe_checked')}`",
        "",
        "## V34 Three-Stage Funnel Router (`FUNNEL_STAGE_GATE_V34`)",
        "",
    ]
    for ek, st in (audit.get("funnel_stages") or {}).items():
        lines.append(f"- **`{ek}`**: `{st}`")
    lines.extend(
        [
            "",
            "## Ranked Auto-Remediation Queue (Consumed by 21:00 Rainmaker / 22:00 IC / 07:00 Growth-CRO / MOSS)",
            "",
        ]
    )
    actions = audit.get("auto_cro_actions") or []
    if not actions:
        lines.append("- No open CRO conversion leaks detected across the 5 active engines.")
    else:
        lines.append("| Sev | Engine | Owner | Leak ID | Evidence & Auto-Fix |")
        lines.append("| :-: | :--- | :--- | :--- | :--- |")
        for a in actions:
            ev = str(a.get("evidence") or "").replace("|", "/")
            fix = str(a.get("concrete_fix") or "").replace("|", "/")
            lines.append(f"| `{a['severity']}` | `{a['engine']}` | `{a['auto_owner']}` | `{a['id']}` | {ev} **Fix:** {fix} |")

    e1 = (audit.get("engines") or {}).get("E1_getecoback_de_au") or {}
    e1_pub = e1.get("shorts_public_metrics") or {}
    e2 = (audit.get("engines") or {}).get("E2_siteready_b2b") or {}
    e4 = (audit.get("engines") or {}).get("E4_buysomething_sourceradar") or {}
    e5 = (audit.get("engines") or {}).get("E5_baipiaoji") or {}
    e3 = (audit.get("engines") or {}).get("E3_thedollscout_us") or {}
    pub_str = (
        f"; public Shorts=`{e1_pub.get('live_video_count')}` live / `{e1_pub.get('total_views_tracked')}` views "
        f"(top=`{e1_pub.get('top_winner_video_id')}` `{e1_pub.get('top_winner_views')}` views)"
        if e1_pub.get("live_video_count")
        else ""
    )
    lines.extend(
        [
            "",
            "## 5-Engine Funnel Snapshot",
            "",
            f"- **E1 GetEcoBack (`{e1.get('funnel_stage')}`)**: latest Short=`{e1.get('latest_short_video_id')}` -> `{e1.get('latest_short_guide_url')}`; "
            f"`/go.html` missing=`{e1.get('go_hub_missing_paths')}`; `casefold_ok={e1.get('casefold_integrity_ok')}`; "
            f"28d `/dp/` clicks=`{e1.get('dp_clicks_28d')}/{e1.get('clicks_28d')}` (`{e1.get('dp_share_pct_28d')}%`){pub_str}.",
            f"- **E2 SiteReady B2B (`{e2.get('funnel_stage')}`)**: 7d scans(fused)=`{e2.get('scans_7d')}` "
            f"(D1=`{e2.get('scans_7d_d1', e2.get('scans_7d'))}`, GA4 `569305475` audit_viewed_28d=`{e2.get('ga4_569305475_audit_viewed_28d', 0)}`, "
            f"engaged_28d=`{e2.get('ga4_569305475_audit_engaged_28d', 0)}`, pricing_cta_28d=`{e2.get('ga4_569305475_pricing_cta_clicked_28d', 0)}`, "
            f"ext_users_7d=`{e2.get('ga4_569305475_ext_users_7d', 0)}`), checkout_starts=`{e2.get('checkout_starts_7d')}`, "
            f"errors=`{e2.get('checkout_errors_7d')}`, bounce=`{e2.get('hard_bounce_rate_pct')}%`, paid=`{e2.get('paid_orders_creem')}`.",
            f"- **E4 BuySomething (`{e4.get('funnel_stage')}`)**: `card_checkout_ok={e4.get('card_checkout_ok')}`, newest CSV=`{e4.get('newest_sample_csv')}` "
            f"(`{e4.get('newest_sample_csv_age_days')}d`), paid=`{e4.get('paid_orders_creem')}`.",
            f"- **E5 BaiPiaoJi (`{e5.get('funnel_stage')}`)**: `rails_ok={e5.get('payment_rails_ok')}`, post-submit CTR=`{e5.get('submit_ctr_pct')}%` "
            f"(`{e5.get('submit_actions_7d')}/{e5.get('submit_post_views_7d')}`).",
            f"- **E3 TheDollScout US (`{e3.get('funnel_stage')}`)**: `{e3.get('us_orders_180d')}/3` PA-API floor orders, 28d clicks=`{e3.get('affiliate_clicks_28d')}`.",
            f"- **Multi-Viewport Customer UX (`1440px` / `375px` / `360px` App WebView)**: "
            f"`checked={(audit.get('customer_ux_audit') or {}).get('checked')}`, "
            f"`P0={(audit.get('customer_ux_audit') or {}).get('p0_critical', 0)}`, "
            f"`P1={(audit.get('customer_ux_audit') or {}).get('p1_high', 0)}`, "
            f"`checks={(audit.get('customer_ux_audit') or {}).get('total_checks', 0)}`.",
            f"- **10-Engine AI Ops & WoW Health**: `scorecard_checked={(audit.get('ten_engine_ops_health') or {}).get('checked')}`, "
            f"`active_engines_7d={(audit.get('ten_engine_ops_health') or {}).get('active_engines_7d')}`, "
            f"`fleet_wow_pct={(audit.get('ten_engine_ops_health') or {}).get('fleet_wow_engaged_delta_pct')}`.",
            "",
        ]
    )
    return "\n".join(lines)


def selftest() -> int:
    import tempfile

    now = dt.datetime(2026, 12, 18, 15, 0, 0, tzinfo=dt.timezone.utc)
    with tempfile.TemporaryDirectory() as tmp:
        site_dir = os.path.join(tmp, "site")
        os.makedirs(os.path.join(site_dir, "guide"), exist_ok=True)
        # Page with 0 /dp/ links (should trigger P0)
        with open(os.path.join(site_dir, "guide", "heizkosten-vergleich-rechner.html"), "w", encoding="utf-8") as f:
            f.write('<a href="https://www.amazon.de/s?k=Heizluefter&tag=getecoback-21">Check</a>')
        # Editorial zero-Amazon page (must NOT trigger P0)
        with open(os.path.join(site_dir, "guide", "fenster-beschlagen-aussen.html"), "w", encoding="utf-8") as f:
            f.write("<p>Editorial only, zero affiliate links.</p>")

        bad_cro_src = 'BROAD_QUERY_TO_TARGET = {\n    "mi-heat schreibtisch fußwärmer faltbar 260w": ("dp", "B08F9Y5369"),\n}\n'
        audit_bad = build_cro_ops_audit(
            now=now,
            shorts_history={
                "records": [
                    {"video_id": "v1", "guide_url": "https://getecoback.com/guide/fenster-beschlagen-aussen.html"},
                    {"video_id": "v2", "guide_url": "https://getecoback.com/guide/lichterkette-stromkosten.html"},
                    {"video_id": "v3", "guide_url": "https://getecoback.com/guide/heizkosten-vergleich-rechner.html"},
                ]
            },
            go_html="<html><body>stale hub without latest short</body></html>",
            site_dir=site_dir,
            cro_v3_src=bad_cro_src,
            cmo={
                "d1": {
                    "siteReadyWeb7d": {"externalScansOk": 10, "externalCheckoutStartsOk": 3, "externalCheckoutErrors": 0},
                    "submitFunnel7d": {"submitPostViews": 80, "badgeVerifiedCount": 0, "sponsorCtaClicks": 0, "siteReadyClicks": 0},
                },
                "outreach": {"hardBounceRatePct": 3.4},
                "railHealth": {"rails": {"buySomethingCardCheckout": True, "bpjDualRail990": True, "bpjWeb3WatchHealthy": True}},
                "creem": {"summary": {"byPartition": {"siteready_core": {"paidOrders": 0}, "siteready_eu_battery_dpp": {"paidOrders": 0}, "buysomething": {"paidOrders": 0}}}},
            },
            money={"sites": [{"site": "getecoback", "money": {"affiliate_click_28d": 18, "affiliate_diagnostics": {"destinations_28d": {"product_dp": 4}}}}, {"site": "thedollscout", "money": {"affiliate_click_28d": 0}}]},
            okr={"goals": {"G2_us_associates_keepalive": {"current": {"ordered_items_180d": 0}}}},
            buysomething_csv_paths=[],
            gh_probe={
                "checked": True,
                "post_short_deploy_failed": True,
                "post_short_deploy_detail": "Run 50158328039 failed after yGdM8JrY268",
                "tiktok_invalid_grant": True,
                "youtube_upload_only_scope": True,
            },
            shorts_metrics={
                "generated_at": "2026-12-18T16:00:00Z",
                "summary": {
                    "live_video_count": 10,
                    "unavailable_video_count": 7,
                    "total_views_tracked": 1793,
                    "median_views": 111.5,
                    "top_winner_video_id": "yGdM8JrY268",
                    "top_winner_views": 645,
                    "top_winner_guide_path": "/guide/heizkosten-vergleich-rechner.html",
                },
            },
            customer_ux_audit={
                "generated_at": "2026-12-18T16:00:00Z",
                "mode": "live",
                "probe_status": "ok",
                "total_checks": 27,
                "counts": {"p0_critical": 1, "p1_high": 0, "p2_medium": 0},
                "issues": [{"severity": "P0", "code": "MOBILE_HORIZONTAL_OVERFLOW", "site": "baipiaoji.com", "pageId": "home_zh", "viewport": "app_webview_360", "summary": "Overflow 24px at 360px"}],
            },
        )
        ids = {a["id"] for a in audit_bad["auto_cro_actions"]}
        assert audit_bad["overall_status"] == "CRITICAL_LEAK", audit_bad
        for expected in (
            "CRO_ECO_GO_HUB_STALE",
            "CRO_ECO_SHORT_LANDING_ZERO_DP",
            "CRO_ECO_CASEFOLD_SS_BUG",
            "CRO_ECO_SHORTS_MICRO_TOPIC_DRIFT",
            "CRO_ECO_LOW_DP_CLICK_SHARE",
            "CRO_ECO_POST_SHORT_DEPLOY_FAILED",
            "CRO_ECO_TOP_WINNER_NOT_PINNED_ON_GO",
            "TOKEN_OPT_TIKTOK_REFRESH",
            "TOKEN_OPT_YOUTUBE_FORCE_SSL",
            "CRO_SR_OUTREACH_BOUNCE_WARN",
            "CRO_SR_CHECKOUT_START_NO_PAID",
            "CRO_BS_WEEKLY_CSV_STALE",
            "CRO_BPJ_POST_SUBMIT_LOW_CTR",
            "CRO_TDS_US_KEEPALIVE_ZERO_CLICKS",
            "CRO_UX_MOBILE_HORIZONTAL_OVERFLOW_BAIPIAOJI",
        ):
            assert expected in ids, f"Missing expected leak {expected}; got {sorted(ids)}"

        # Clean healthy fixture
        csv_fresh = os.path.join(tmp, "sample-2026-W51.csv")
        with open(csv_fresh, "w", encoding="utf-8") as f:
            f.write("sku,margin\nA,42\n")
        with open(os.path.join(site_dir, "guide", "heizkosten-vergleich-rechner.html"), "w", encoding="utf-8") as f:
            f.write('<a href="https://www.amazon.de/dp/B0BWFPKH28?tag=getecoback-21">Check</a>')
        audit_ok = build_cro_ops_audit(
            now=now,
            shorts_history={"records": [{"video_id": "v3", "guide_url": "https://getecoback.com/guide/heizkosten-vergleich-rechner.html"}]},
            go_html='<a href="/guide/heizkosten-vergleich-rechner.html">ok</a>',
            site_dir=site_dir,
            cro_v3_src="BROAD_QUERY_TO_TARGET_CF = {}\n",
            cmo={
                "d1": {
                    "siteReadyWeb7d": {"externalScansOk": 10, "externalCheckoutStartsOk": 1, "externalCheckoutErrors": 0},
                    "submitFunnel7d": {"submitPostViews": 40, "badgeVerifiedCount": 2},
                },
                "outreach": {"hardBounceRatePct": 1.2},
                "railHealth": {"rails": {"buySomethingCardCheckout": True, "bpjDualRail990": True, "bpjWeb3WatchHealthy": True}},
                "creem": {"summary": {"byPartition": {"siteready_core": {"paidOrders": 1}, "buysomething": {"paidOrders": 1}}}},
            },
            money={"sites": [{"site": "getecoback", "money": {"affiliate_click_28d": 20, "affiliate_diagnostics": {"destinations_28d": {"product_dp": 15}}}}, {"site": "thedollscout", "money": {"affiliate_click_28d": 5}}]},
            okr={"goals": {"G2_us_associates_keepalive": {"current": {"ordered_items_180d": 3}}}},
            buysomething_csv_paths=[csv_fresh],
            gh_probe={"checked": True, "post_short_deploy_failed": False},
            shorts_metrics={
                "generated_at": "2026-12-18T16:00:00Z",
                "summary": {
                    "live_video_count": 10,
                    "unavailable_video_count": 7,
                    "total_views_tracked": 1793,
                    "median_views": 111.5,
                    "top_winner_video_id": "yGdM8JrY268",
                    "top_winner_views": 645,
                    "top_winner_guide_path": "/guide/heizkosten-vergleich-rechner.html",
                },
            },
            customer_ux_audit={"generated_at": "2026-12-18T16:00:00Z", "mode": "live", "probe_status": "ok", "total_checks": 27, "counts": {"p0_critical": 0, "p1_high": 0, "p2_medium": 0}, "issues": []},
        )
        assert audit_ok["overall_status"] == "HEALTHY", audit_ok
        assert audit_ok["counts"]["autonomous_actionable_total"] == 0, audit_ok
        assert "OPC 5-Engine Automated CRO Operations" in render_markdown(audit_ok)
        assert "yGdM8JrY268" in render_markdown(audit_ok)

        ga4_sum, ga4_acts = audit_ga4_daily_page_diagnostics(
            {
                "schema_version": 2,
                "generated_at": "2026-12-18T14:00:00Z",
                "fleet_diagnostics": {
                    "yesterday_fleet_external_users": 11,
                    "top_fleet_high_dwell_zero_action_leaks": [
                        {
                            "engine_id": "E1_getecoback_de_au",
                            "page_path": "/guide/was-bedeutet-btu.html",
                            "ext_users_28d": 5,
                            "avg_dwell_sec": 423.4,
                            "attention_sec_28d": 2117.0,
                        }
                    ],
                },
                "engines": {
                    "E1_getecoback_de_au": {
                        "device_breakdown_28d": {"mobile_user_share_pct": 33.8, "mobile_engagement_drop_flagged": True}
                    }
                },
            },
            now,
        )
        ga4_act_ids = {a["id"] for a in ga4_acts}
        assert ga4_sum["fresh_le_18h"] is True
        assert "CRO_GA4_E1_HIGH_DWELL_ZERO_CLICK_URLS" in ga4_act_ids
        assert "CRO_GA4_MOBILE_ENGAGEMENT_DROP_E1" in ga4_act_ids

        # F04 E2 GA4 569305475 fusion + WoW contraction + 10-engine drought/concentration checks
        e2_fused_eng, e2_fused_acts = audit_other_four_engines(
            cmo={
                "d1": {"siteReadyWeb7d": {"externalScansOk": 0, "externalCheckoutStartsOk": 0, "externalCheckoutErrors": 0}, "submitFunnel7d": {}},
                "outreach": {"hardBounceRatePct": 0.5},
                "railHealth": {"rails": {"buySomethingCardCheckout": True, "bpjDualRail990": True}},
                "creem": {"summary": {"byPartition": {"siteready_core": {"paidOrders": 0}, "siteready_eu_battery_dpp": {"paidOrders": 0}}}},
            },
            money={"sites": []},
            okr={"goals": {"G2_us_associates_keepalive": {"current": {"ordered_items_180d": 3}}}},
            now=now,
            buysomething_csv_paths=[csv_fresh],
            ga4_truth={
                "engines": {
                    "E2_siteready_b2b": {
                        "external_7d": {"activeUsers": 25},
                        "commercial_events_28d": {"sr_audit_viewed": 17, "sr_audit_engaged": 5, "sr_pricing_cta_clicked": 1},
                    }
                }
            },
        )
        assert e2_fused_eng["E2_siteready_b2b"]["scans_7d_d1"] == 0
        assert e2_fused_eng["E2_siteready_b2b"]["scans_7d_fused"] == 4
        assert e2_fused_eng["E2_siteready_b2b"]["ga4_569305475_audit_viewed_28d"] == 17
        assert any(a["id"] == "CRO_SR_GA4_ENGAGED_NO_PAID" for a in e2_fused_acts), e2_fused_acts

        ten_sum, ten_acts = audit_ten_engine_and_wow_contraction(
            {
                "fleet_diagnostics": {"fleet_wow_engaged_delta_pct": -36.7, "prev_7d_fleet_external_engaged": 60},
                "engines": {
                    "E5_baipiaoji": {"external_prev7d": {"engagedSessions": 28}, "wow_delta_pct": {"external_engaged_sessions": -46.4}},
                },
            },
            {
                "active_engines_7d": 1,
                "dormant_engines_7d": ["ENG_02_PROTOCOL_AGENT_DIST", "ENG_03_WORKFLOW_TEMPLATES", "ENG_04_OSS_LEADERBOARDS", "ENG_05_VIRAL_ARTIFACTS_BC"],
                "max_single_engine_share_7d_pct": 100.0,
                "hard_caps": {
                    "single_channel_concentration_violated_7d": True,
                    "video_tunnel_vision_violated_24h": True,
                    "stagnation_auto_pivot_triggered": True,
                },
                "stagnation_pivot_engines": ["E4_buysomething_sourceradar"],
            },
        )
        ten_ids = {a["id"] for a in ten_acts}
        assert "CRO_FLEET_WOW_SEVERE_CONTRACTION" in ten_ids
        assert "CRO_GA4_WOW_CONTRACTION_E5" in ten_ids
        assert "CRO_OPS_SINGLE_CHANNEL_CONCENTRATION" in ten_ids
        assert "CRO_OPS_STAGNATION_PIVOT_REQUIRED" in ten_ids
        assert "CRO_OPS_DORMANT_ENGINES_7D" in ten_ids
        assert ten_sum["checked"] is True

        # Malformed non-numeric WoW / scorecard fields must degrade gracefully without ValueError/TypeError
        mal_sum, mal_acts = audit_ten_engine_and_wow_contraction(
            {
                "fleet_diagnostics": {"fleet_wow_engaged_delta_pct": "bad", "prev_7d_fleet_external_engaged": "nope"},
                "engines": {
                    "E5_baipiaoji": {"external_prev7d": {"engagedSessions": "bad"}, "wow_delta_pct": {"external_engaged_sessions": "not-a-float"}},
                    "E1_getecoback_de_au": {"external_prev7d": None, "wow_delta_pct": {"external_engaged_sessions": float("nan")}},
                },
            },
            {
                "active_engines_7d": "bad",
                "dormant_engines_7d": "not-a-list",
                "max_single_engine_share_7d_pct": "nan",
                "recommended_grade_ceiling": "A+",
                "final_grade": "A+",
                "hard_caps": {},
            },
        )
        assert mal_sum["fleet_wow_engaged_delta_pct"] is None and mal_sum["active_engines_7d"] == 0, mal_sum
        assert mal_sum["dormant_engines_7d"] == [] and mal_sum["recommended_grade_ceiling"] == "A+", mal_sum
        assert mal_acts == [], mal_acts

        # Top-level cmo.sitereadyGtm fallback must surface 6.0% bounce as P0 instead of false 0.0%
        _, sr_gtm_acts = audit_other_four_engines(
            cmo={
                "d1": {"siteReadyWeb7d": {"externalScansOk": 0, "externalCheckoutStartsOk": 0, "externalCheckoutErrors": 0}, "submitFunnel7d": {}},
                "outreach": {"circuitBreakerTripped": True},
                "sitereadyGtm": {"configured": True, "systemPaused": False, "sentRolling50": 50, "bouncedRolling50": 3, "hardBounceRatePct": 6.0, "complaintsTotal": 1},
                "railHealth": {"rails": {"buySomethingCardCheckout": True, "bpjDualRail990": True}},
                "creem": {"summary": {"byPartition": {"siteready_core": {"paidOrders": 0}, "siteready_eu_battery_dpp": {"paidOrders": 0}}}},
            },
            money={"sites": []},
            okr={"goals": {"G2_us_associates_keepalive": {"current": {"ordered_items_180d": 3}}}},
            now=now,
            buysomething_csv_paths=[csv_fresh],
        )
        bounce_act = next((a for a in sr_gtm_acts if a["id"] == "CRO_SR_OUTREACH_BOUNCE_WARN"), None)
        assert bounce_act is not None and bounce_act["severity"] == "P0" and "6.0%" in bounce_act["evidence"], sr_gtm_acts

        # Empty-dict top-level sitereadyGtm must still fall back to d1.sitereadyGtm AND CASE-BOT-005 must fail closed to 0
        e5_cap_eng, e5_cap_acts = audit_other_four_engines(
            cmo={
                "d1": {
                    "siteReadyWeb7d": {"externalScansOk": 0, "externalCheckoutStartsOk": 0, "externalCheckoutErrors": 0},
                    "sitereadyGtm": {"hardBounceRatePct": 6.0},
                    "submitFunnel7d": {"submitPostViews": 120, "badgeVerifiedCount": 0},
                },
                "sitereadyGtm": {},
                "railHealth": {"rails": {"buySomethingCardCheckout": True, "bpjDualRail990": True}},
                "creem": {"summary": {"byPartition": {"siteready_core": {"paidOrders": 0}, "siteready_eu_battery_dpp": {"paidOrders": 0}}}},
            },
            money={"sites": []},
            okr={"goals": {"G2_us_associates_keepalive": {"current": {"ordered_items_180d": 3}}}},
            now=now,
            buysomething_csv_paths=[csv_fresh],
            ga4_truth={"schema_version": 2, "engines": {"E5_baipiaoji": {"external_7d": {"activeUsers": 80}, "sprouting_external_pages_7d": []}}},
        )
        assert any(a["id"] == "CRO_SR_OUTREACH_BOUNCE_WARN" and a["severity"] == "P0" for a in e5_cap_acts), e5_cap_acts
        assert e5_cap_eng["E5_baipiaoji"]["submit_post_views_7d"] == 0, e5_cap_eng["E5_baipiaoji"]
        assert not any(a["id"] == "CRO_BPJ_POST_SUBMIT_LOW_CTR" for a in e5_cap_acts), e5_cap_acts

    print("ok: opc_cro_ops_audit selftest passed (22 leak detectors + E2 GA4 569305475 fusion + WoW/10-engine drought + malformed coercion + UX guard + top-level sitereadyGtm P0 + CASE-BOT-005)")
    return 0


def run_live_audit(*, check_gh_runs: bool = False) -> dict[str, Any]:
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    shorts_history = _read_json(os.path.join(ROOT, "ecoback_shorts", "published_history.json"))
    shorts_metrics = _read_json(os.path.join(ROOT, "data", "ecoback-shorts-metrics.json"))
    go_html = _read_text(os.path.join(ROOT, "sites", "getecoback", "site", "go.html"))
    site_dir = os.path.join(ROOT, "sites", "getecoback", "site")
    cro_v3_src = _read_text(os.path.join(ROOT, "sites", "getecoback", "tools", "apply_winter_cro_v3.py"))
    cmo = _read_json(os.path.join(ROOT, "data", "cmo-monitor", "latest.json"))
    money = _read_json(os.path.join(ROOT, "data", "fleet-money.json"))
    okr = _read_json(os.path.join(ROOT, "data", "opc-okr-ledger.json"))
    csv_paths = sorted(glob.glob(os.path.join(ROOT, "sites", "buysomething", "site", "packs", "sample-*.csv")))
    customer_ux = _read_json(os.path.join(ROOT, "data", "opc-customer-ux-audit.json")) or None
    ga4_truth = _read_json(os.path.join(ROOT, "data", "opc-ga4-truth.json")) or None
    cro_coo_scorecard = _read_json(os.path.join(ROOT, "data", "opc-cro-coo-scorecard.json")) or None
    gh_probe = probe_gh_shorts_and_deploy() if check_gh_runs else None
    growth_pipe_actions = probe_growth_pipes_code_health(ROOT)

    return build_cro_ops_audit(
        now=now,
        shorts_history=shorts_history,
        go_html=go_html,
        site_dir=site_dir,
        cro_v3_src=cro_v3_src,
        cmo=cmo,
        money=money,
        okr=okr,
        buysomething_csv_paths=csv_paths,
        gh_probe=gh_probe,
        shorts_metrics=shorts_metrics,
        customer_ux_audit=customer_ux,
        growth_pipe_actions=growth_pipe_actions,
        ga4_truth=ga4_truth,
        cro_coo_scorecard=cro_coo_scorecard,
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Automated 5-Engine CRO Operations & Funnel Leak Auditor")
    ap.add_argument("--selftest", action="store_true", help="Run self-tests and exit")
    ap.add_argument("--write", action="store_true", help="Write data/opc-cro-ops-audit.json and docs/opc-cro-ops-review.md")
    ap.add_argument("--check-gh-runs", action="store_true", help="Probe GitHub Actions for post-Short deploy blackouts & token expiry")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    audit = run_live_audit(check_gh_runs=args.check_gh_runs)
    if args.write:
        os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
        with open(OUT_JSON, "w", encoding="utf-8") as f:
            json.dump(audit, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")
        os.makedirs(os.path.dirname(OUT_MD), exist_ok=True)
        with open(OUT_MD, "w", encoding="utf-8") as f:
            f.write(render_markdown(audit))
            f.write("\n")

    print(json.dumps(audit, ensure_ascii=False, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
