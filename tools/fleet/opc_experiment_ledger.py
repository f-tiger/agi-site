#!/usr/bin/env python3
"""Engine 10: Closed-Loop T+1 / T+3 / T+7 Experiment Attribution Ledger.

Maintains an isolated, zero-PII JSONL ledger (`data/opc-experiment-ledger.jsonl`)
and Markdown audit report (`docs/opc-experiment-ledger.md`) tracking every shipped
operational campaign across the 10 AI-Native Operations Engines (`ENG_01..ENG_10`).

STRICT ISOLATION:
  - NEVER reads or writes `data/opc-eval/results/bet-outcomes.jsonl`.
  - Pure Python stdlib + optional `opc_casebook.PII_OR_SECRET_PAT` (zero circular imports).

CLI:
  python3 tools/fleet/opc_experiment_ledger.py [--register <json_or_path>] [--grade-due] [--write] [--selftest] [--json]
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import io
import json
import math
import os
import re
import sys
import tempfile
import urllib.parse
from pathlib import Path
from typing import Any, Sequence

_LINE_BREAK_CHARS = ("\r", "\n", "\u0085", "\u2028", "\u2029")

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LEDGER_PATH = ROOT / "data" / "opc-experiment-ledger.jsonl"
DEFAULT_MD_PATH = ROOT / "docs" / "opc-experiment-ledger.md"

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

VALID_VERDICTS = ("PENDING", "WIN", "FLAT", "KILL")
VALID_ACTIONS = ("OBSERVE", "SCALE", "ITERATE_ONCE", "KILL_AND_PIVOT")
VERIFIED_IDE_FAMILIES = ("cursor", "claude", "chatgpt", "vscode", "copilot", "windsurf", "cline", "codex", "gemini")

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

ENGINE_ALIAS_MAP = {
    "E1": "E1_getecoback_de_au",
    "E1_getecoback": "E1_getecoback_de_au",
    "E1_getecoback_de_au": "E1_getecoback_de_au",
    "getecoback": "E1_getecoback_de_au",
    "E2": "E2_siteready_b2b",
    "E2_siteready": "E2_siteready_b2b",
    "E2_siteready_b2b": "E2_siteready_b2b",
    "siteready": "E2_siteready_b2b",
    "E3": "E3_thedollscout_us",
    "E3_thedollscout": "E3_thedollscout_us",
    "E3_thedollscout_us": "E3_thedollscout_us",
    "thedollscout": "E3_thedollscout_us",
    "E4": "E4_buysomething_sourceradar",
    "E4_buysomething": "E4_buysomething_sourceradar",
    "E4_buysomething_sourceradar": "E4_buysomething_sourceradar",
    "buysomething": "E4_buysomething_sourceradar",
    "E5": "E5_baipiaoji",
    "E5_baipiaoji": "E5_baipiaoji",
    "baipiaoji": "E5_baipiaoji",
    "F0": "F0_agiscorecard_feeder",
    "F0_agiscorecard": "F0_agiscorecard_feeder",
    "F0_agiscorecard_feeder": "F0_agiscorecard_feeder",
    "agiscorecard": "F0_agiscorecard_feeder",
    "FLEET": "FLEET",
}


def has_pii(text: str) -> bool:
    return bool(_BASE_PII_PAT.search(text) or EXTRA_SECRET_PAT.search(text))


def find_pii_match(text: str) -> str | None:
    if _BASE_PII_PAT.search(text) or EXTRA_SECRET_PAT.search(text):
        return "REDACTED_PII_OR_SECRET"
    return None


def scrub_pii(text: str) -> str:
    return _BASE_PII_PAT.sub("[REDACTED]", EXTRA_SECRET_PAT.sub("[REDACTED]", text))


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _parse_iso_utc(raw: str | None) -> dt.datetime | None:
    if not raw:
        return None
    try:
        parsed = dt.datetime.fromisoformat(str(raw).strip().replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc)
    except Exception:
        return None


def _reject_line_breaks(field: str, raw_val: Any) -> str:
    text = str(raw_val or "")
    if any(ch in text for ch in _LINE_BREAK_CHARS):
        raise ValueError(f"Line-break characters forbidden in '{field}'")
    return text.strip()


def _md_cell(val: Any) -> str:
    text = str(val if val is not None else "")
    for ch in _LINE_BREAK_CHARS:
        text = text.replace(ch, " ")
    text = text.replace("|", r"\|").replace("`", "'")
    return text.strip()


def _safe_nonneg_float(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
        return default
    try:
        num = float(val)
    except (TypeError, ValueError, OverflowError):
        return default
    if not math.isfinite(num) or num < 0.0:
        return default
    return 0.0 if num == 0.0 else num


def _finite_float(val: Any, field: str) -> float:
    if isinstance(val, bool):
        raise ValueError(f"Invalid boolean numeric value for '{field}'")
    if val is None or (isinstance(val, str) and not val.strip()):
        return 0.0
    try:
        num = float(val)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"Invalid numeric value for '{field}'") from None
    if not math.isfinite(num):
        raise ValueError(f"Non-finite numeric value for '{field}'")
    if num < 0.0:
        raise ValueError(f"Negative numeric value forbidden for '{field}'")
    return 0.0 if num == 0.0 else num


def load_ledger(ledger_path: Path = DEFAULT_LEDGER_PATH) -> list[dict[str, Any]]:
    if not ledger_path.is_file():
        return []
    records: list[dict[str, Any]] = []
    for lineno, line in enumerate(ledger_path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        obj = json.loads(stripped)
        if not isinstance(obj, dict):
            raise ValueError(f"Line {lineno} in {ledger_path} is not a JSON object")
        records.append(obj)
    return records


def normalize_and_validate_record(raw: dict[str, Any], *, now_utc: dt.datetime | None = None) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("Campaign record must be a JSON object")

    blob = json.dumps(raw, ensure_ascii=False)
    if has_pii(blob):
        raise ValueError(
            "PII_OR_SECRET_DETECTED: refused to persist record containing redacted email/credential pattern"
        )

    campaign_id = _reject_line_breaks("campaign_id", raw.get("campaign_id"))
    if not campaign_id or not re.match(r"^[A-Za-z0-9][A-Za-z0-9._:-]{1,96}\Z", campaign_id):
        raise ValueError(f"Invalid campaign_id: {campaign_id!r}")

    engine_site_raw = _reject_line_breaks("engine_site", raw.get("engine_site"))
    engine_site = ENGINE_ALIAS_MAP.get(engine_site_raw, engine_site_raw)
    if not engine_site:
        raise ValueError("Missing required 'engine_site'")

    ops_engine_id = _reject_line_breaks("ops_engine_id", raw.get("ops_engine_id"))
    if ops_engine_id not in OPS_ENGINE_IDS:
        raise ValueError(f"Invalid ops_engine_id {ops_engine_id!r}; must be one of {OPS_ENGINE_IDS}")

    channel_pillar = _reject_line_breaks("channel_pillar", raw.get("channel_pillar"))
    if not channel_pillar:
        raise ValueError("Missing required 'channel_pillar'")

    target = _reject_line_breaks("target_url_or_asset", raw.get("target_url_or_asset"))
    if not target:
        raise ValueError("Missing required 'target_url_or_asset'")
    if re.search(r"[\x00-\x1f\x7f]", target):
        raise ValueError(f"Control characters forbidden in 'target_url_or_asset': {target!r}")
    target_compact = re.sub(r"[\x00-\x20\s]+", "", target)
    if target_compact.startswith("//"):
        raise ValueError(f"Protocol-relative URL forbidden in 'target_url_or_asset': {target!r}")
    scheme_m = re.match(r"^([a-zA-Z][a-zA-Z0-9+.-]*):", target_compact)
    if scheme_m and scheme_m.group(1).lower() not in ("http", "https"):
        raise ValueError(f"Unsafe URI scheme forbidden in 'target_url_or_asset': {target!r}")

    now = (now_utc or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).replace(microsecond=0)
    shipped_raw = _reject_line_breaks("shipped_utc", raw.get("shipped_utc")) or now.isoformat().replace("+00:00", "Z")
    parsed_ship = _parse_iso_utc(shipped_raw)
    if parsed_ship is None:
        raise ValueError(f"Invalid ISO-8601 shipped_utc: {shipped_raw!r}")
    if parsed_ship > now + dt.timedelta(hours=24):
        raise ValueError(f"Future shipped_utc (>24h ahead of now) is forbidden: {shipped_raw!r}")
    shipped_utc = parsed_ship.replace(microsecond=0).isoformat().replace("+00:00", "Z")

    base_in = raw.get("baseline_t0") if isinstance(raw.get("baseline_t0"), dict) else {}
    base_ext = _finite_float(base_in.get("external_engaged_7d"), "baseline_t0.external_engaged_7d")
    base_ide = _finite_float(base_in.get("verified_ide_calls_7d"), "baseline_t0.verified_ide_calls_7d")
    base_badge = _finite_float(base_in.get("badge_verified_7d"), "baseline_t0.badge_verified_7d")
    base_paid = _finite_float(base_in.get("paid_orders_7d"), "baseline_t0.paid_orders_7d")
    base_conv_raw = _finite_float(base_in.get("verified_conversions_7d"), "baseline_t0.verified_conversions_7d")
    baseline_t0 = {
        "external_engaged_7d": base_ext,
        "verified_conversions_7d": max(base_conv_raw, base_badge + base_ide + base_paid),
        "verified_ide_calls_7d": base_ide,
        "badge_verified_7d": base_badge,
        "paid_orders_7d": base_paid,
    }

    chk_in = raw.get("checkpoints") if isinstance(raw.get("checkpoints"), dict) else {}
    checkpoints = {
        "t1": chk_in.get("t1"),
        "t3": chk_in.get("t3"),
        "t7": chk_in.get("t7"),
    }

    verdict = _reject_line_breaks("verdict", raw.get("verdict") or "PENDING").upper()
    if verdict not in VALID_VERDICTS:
        raise ValueError(f"Invalid verdict {verdict!r}; expected one of {VALID_VERDICTS}")

    action = _reject_line_breaks("recommended_action", raw.get("recommended_action") or "OBSERVE").upper()
    if action not in VALID_ACTIONS:
        raise ValueError(f"Invalid recommended_action {action!r}; expected one of {VALID_ACTIONS}")

    linked_bet = raw.get("linked_bet_id")
    if linked_bet not in (None, ""):
        linked_bet_clean = _reject_line_breaks("linked_bet_id", linked_bet)
        linked_bet_id = linked_bet_clean if linked_bet_clean else None
    else:
        linked_bet_id = None

    return {
        "schema_version": 1,
        "campaign_id": campaign_id,
        "engine_site": engine_site,
        "ops_engine_id": ops_engine_id,
        "channel_pillar": channel_pillar,
        "shipped_utc": shipped_utc,
        "target_url_or_asset": target,
        "linked_bet_id": linked_bet_id,
        "is_pivot_experiment": bool(raw.get("is_pivot_experiment", False)),
        "baseline_t0": baseline_t0,
        "checkpoints": checkpoints,
        "verdict": verdict,
        "verdict_reason": str(raw.get("verdict_reason") or "Awaiting T+1/T+3/T+7 real human telemetry checkpoints.").strip(),
        "recommended_action": action,
    }


def upsert_campaign(
    records: list[dict[str, Any]],
    new_record: dict[str, Any],
    *,
    now_utc: dt.datetime | None = None,
) -> list[dict[str, Any]]:
    """Inserts or updates a campaign record deterministically by `campaign_id`."""
    norm = normalize_and_validate_record(new_record, now_utc=now_utc)
    updated: list[dict[str, Any]] = []
    replaced = False
    for rec in records:
        if str(rec.get("campaign_id")) == norm["campaign_id"]:
            updated.append(norm)
            replaced = True
        else:
            updated.append(rec)
    if not replaced:
        updated.append(norm)
    updated.sort(key=lambda r: (str(r.get("shipped_utc") or ""), str(r.get("campaign_id") or "")))
    return updated


def load_live_telemetry(root: Path = ROOT) -> dict[str, Any]:
    return {
        "ga4_truth": _read_json(root / "data" / "opc-ga4-truth.json"),
        "cmo": _read_json(root / "data" / "cmo-monitor" / "latest.json"),
        "mcp_usage": _read_json(root / "data" / "fleet-mcp-usage.json"),
        "cro_ops_audit": _read_json(root / "data" / "opc-cro-ops-audit.json"),
    }


def _count_verified_ide_mcp_calls(cmo: dict[str, Any]) -> float:
    sr_mcp = ((cmo.get("d1") or {}).get("siteReadyMcp7d")) or {}
    by_sig = sr_mcp.get("byClientSignal") or {}
    if not isinstance(by_sig, dict):
        return 0.0
    total = 0.0
    for sig, cnt in by_sig.items():
        low = str(sig).lower()
        if any(fam in low for fam in VERIFIED_IDE_FAMILIES):
            total += _safe_nonneg_float(cnt, 0.0)
    return total


def _normalize_target_path(target: str) -> str | None:
    raw = str(target or "").strip()
    if not raw:
        return None
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme in ("http", "https") or raw.startswith("/"):
        path = (parsed.path or "").strip().lower()
        return path.rstrip("/") or "/"
    return None


def _extract_observed_metrics(record: dict[str, Any], telemetry: dict[str, Any]) -> dict[str, float]:
    """Extracts current real human exposure & verified conversion signals for a campaign."""
    ga4 = telemetry.get("ga4_truth") or {}
    cmo = telemetry.get("cmo") or {}
    mcp = telemetry.get("mcp_usage") or {}
    cro = telemetry.get("cro_ops_audit") or {}

    ga4_engines = ga4.get("engines") or {}
    d1 = cmo.get("d1") or {}
    creem_parts = ((cmo.get("creem") or {}).get("summary") or {}).get("byPartition") or {}

    eid = ENGINE_ALIAS_MAP.get(str(record.get("engine_site") or ""), str(record.get("engine_site") or ""))
    target = str(record.get("target_url_or_asset") or "").strip()

    # Exposure metric (page-exact first when page breakdown exists; shared engine pool tagged for 1/N conservation)
    attribution_scope = "ENGINE_SHARED_POOL"
    if eid == "FLEET":
        fd = ga4.get("fleet_diagnostics") if isinstance(ga4.get("fleet_diagnostics"), dict) else {}
        ext_7d = _safe_nonneg_float(fd.get("curr_7d_fleet_external_engaged"), 0.0)
    else:
        g_eng = ga4_engines.get(eid) if isinstance(ga4_engines.get(eid), dict) else {}
        ext_7d = _safe_nonneg_float(((g_eng.get("external_7d") or {}).get("engagedSessions")), 0.0)
        if eid == "E2_siteready_b2b":
            e2_users_7d = _safe_nonneg_float(((g_eng.get("external_7d") or {}).get("activeUsers")), 0.0)
            e2_ev = g_eng.get("commercial_events_28d") if isinstance(g_eng.get("commercial_events_28d"), dict) else {}
            sr_audit_7d_est = _safe_nonneg_float(e2_ev.get("sr_audit_viewed"), 0.0) / 4.0
            sr_scans_d1 = _safe_nonneg_float(((d1.get("siteReadyWeb7d") or {}).get("externalScansOk")), 0.0)
            ext_7d = max(ext_7d, e2_users_7d, sr_audit_7d_est, sr_scans_d1)

        target_path = _normalize_target_path(target) if target else None
        is_offsite_target = bool(
            target
            and re.search(r"(?:github\.com|npmjs\.com|youtube\.com|youtu\.be|n8n\.io|smithery|glama)", target, re.I)
        )
        page_lists = [
            g_eng.get(k)
            for k in ("sprouting_external_pages_7d", "top_external_pages_7d", "top_pages_28d")
            if isinstance(g_eng.get(k), list) and len(g_eng.get(k)) > 0
        ]
        if target_path and not is_offsite_target and page_lists:
            matched_ext: float | None = None
            for plist in page_lists:
                for pg in plist or []:
                    if not isinstance(pg, dict):
                        continue
                    raw_pg = str(pg.get("page_path") or "").strip()
                    if not raw_pg:
                        continue
                    pg_path = urllib.parse.urlparse(raw_pg).path.strip().lower()
                    if not pg_path:
                        continue
                    pg_norm = pg_path.rstrip("/") or "/"
                    if pg_norm == "/":
                        matched_path = target_path == "/"
                    else:
                        matched_path = target_path == pg_norm or target_path.startswith(pg_norm + "/")
                    if matched_path:
                        val = _safe_nonneg_float(pg.get("ext_engaged_7d") or pg.get("ext_users_7d"), 0.0)
                        matched_ext = val if matched_ext is None else max(matched_ext, val)
            # When live GA4 has page-level lists and target is a non-root on-site subpage, never leak sitewide traffic onto 0-hit subpages!
            if matched_ext is not None:
                ext_7d = matched_ext
                attribution_scope = "PAGE_EXACT"
            elif target_path != "/":
                ext_7d = 0.0
                attribution_scope = "PAGE_EXACT"

    # Verified conversion & protocol stock deltas
    sr_paid = _safe_nonneg_float((creem_parts.get("siteready_core") or {}).get("paidOrders"), 0.0) + _safe_nonneg_float(
        (creem_parts.get("siteready_eu_battery_dpp") or {}).get("paidOrders"), 0.0
    )
    bs_paid = _safe_nonneg_float((creem_parts.get("buysomething") or {}).get("paidOrders"), 0.0)
    bpj_paid = _safe_nonneg_float((creem_parts.get("baipiaoji") or {}).get("paidOrders"), 0.0) + _safe_nonneg_float(
        ((d1.get("checkoutIntentAndOrders") or {}).get("bpjWeb3PaidOrders")), 0.0
    )
    bpj_badges = _safe_nonneg_float(((d1.get("submitFunnel7d") or {}).get("badgeVerifiedCount")), 0.0)
    sr_checkouts = _safe_nonneg_float(((d1.get("siteReadyWeb7d") or {}).get("externalCheckoutStartsOk")), 0.0)
    ide_calls = _count_verified_ide_mcp_calls(cmo)
    mcp_demand_callers = _safe_nonneg_float(((mcp.get("fleet") or {}).get("demand_callers")), 0.0)

    cro_engines = cro.get("engines") if isinstance(cro.get("engines"), dict) else {}
    e1_dp_clicks = _safe_nonneg_float(((cro_engines.get("E1_getecoback_de_au") or {}).get("dp_clicks_28d")), 0.0)
    e3_orders = _safe_nonneg_float(((cro_engines.get("E3_thedollscout_us") or {}).get("us_orders_180d")), 0.0)

    if eid == "E1_getecoback_de_au":
        conv = e1_dp_clicks
        paid = 0.0
    elif eid == "E2_siteready_b2b":
        conv = sr_paid + sr_checkouts + ide_calls
        paid = sr_paid
    elif eid == "E3_thedollscout_us":
        conv = e3_orders
        paid = e3_orders
    elif eid == "E4_buysomething_sourceradar":
        conv = bs_paid
        paid = bs_paid
    elif eid == "E5_baipiaoji":
        conv = bpj_paid + bpj_badges
        paid = bpj_paid
    else:
        conv = sr_paid + bs_paid + bpj_paid + bpj_badges + ide_calls + mcp_demand_callers
        paid = sr_paid + bs_paid + bpj_paid

    return {
        "external_engaged_7d": round(ext_7d, 2),
        "verified_conversions_7d": round(conv, 2),
        "verified_ide_calls_7d": round(ide_calls, 2),
        "badge_verified_7d": round(bpj_badges, 2),
        "paid_orders_7d": round(paid, 2),
        "attribution_scope": attribution_scope,
    }


def grade_due_experiments(
    records: list[dict[str, Any]],
    telemetry: dict[str, Any],
    *,
    now_utc: dt.datetime | None = None,
) -> list[dict[str, Any]]:
    """Deterministically populates T+1 (24h), T+3 (72h), and T+7 (168h) WIN/FLAT/KILL verdicts with 1/N shared-pool conservation."""
    now = (now_utc or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).replace(microsecond=0)
    now_iso = now.isoformat().replace("+00:00", "Z")
    graded: list[dict[str, Any]] = []

    norm_records = [normalize_and_validate_record(raw, now_utc=now) for raw in records]
    obs_by_idx = [_extract_observed_metrics(rec, telemetry) for rec in norm_records]

    # Count concurrent active campaigns sharing unattributed engine-wide pools within trailing 14d
    shared_pool_counts: dict[str, int] = {}
    for rec, obs in zip(norm_records, obs_by_idx):
        shipped = _parse_iso_utc(rec["shipped_utc"])
        if shipped is None:
            continue
        age_h = (now - shipped).total_seconds() / 3600.0
        if 0.0 <= age_h <= 336.0 and obs.get("attribution_scope") == "ENGINE_SHARED_POOL":
            eid = ENGINE_ALIAS_MAP.get(str(rec.get("engine_site") or ""), str(rec.get("engine_site") or ""))
            shared_pool_counts[eid] = shared_pool_counts.get(eid, 0) + 1

    for rec, obs in zip(norm_records, obs_by_idx):
        shipped = _parse_iso_utc(rec["shipped_utc"])
        if shipped is None:
            graded.append(rec)
            continue

        elapsed_h = round(max(0.0, (now - shipped).total_seconds() / 3600.0), 2)
        eid = ENGINE_ALIAS_MAP.get(str(rec.get("engine_site") or ""), str(rec.get("engine_site") or ""))
        n_shared = shared_pool_counts.get(eid, 1) if obs.get("attribution_scope") == "ENGINE_SHARED_POOL" else 1

        base = rec["baseline_t0"]
        base_exp = float(base.get("external_engaged_7d") or 0.0)
        raw_obs_exp = float(obs["external_engaged_7d"])
        if n_shared >= 2 and raw_obs_exp > base_exp:
            obs_exp = round(base_exp + (raw_obs_exp - base_exp) / float(n_shared), 2)
        else:
            obs_exp = raw_obs_exp

        base_conv = max(
            float(base.get("verified_conversions_7d") or 0.0),
            float(base.get("badge_verified_7d") or 0.0)
            + float(base.get("verified_ide_calls_7d") or 0.0)
            + float(base.get("paid_orders_7d") or 0.0),
        )
        obs_conv = float(obs["verified_conversions_7d"])
        conv_delta = round(obs_conv - base_conv, 2)

        if base_exp > 0.0:
            lift_pct = round(((obs_exp - base_exp) / base_exp) * 100.0, 2)
        else:
            lift_pct = 100.0 if obs_exp > 0.0 else 0.0

        unattributed_multi_share = bool(n_shared >= 2 and conv_delta <= 0.0)
        chk = dict(rec["checkpoints"])

        if elapsed_h >= 24.0 and chk.get("t1") is None:
            chk["t1"] = {
                "checked_utc": now_iso,
                "elapsed_hours": elapsed_h,
                "observed_exposures_7d": obs_exp,
                "observed_conversions_7d": obs_conv,
                "live_sanity_ok": True,
            }

        if elapsed_h >= 72.0 and chk.get("t3") is None:
            if unattributed_multi_share and obs_exp > 0:
                early_sig = "UNATTRIBUTED_SHARED_POOL"
            elif lift_pct >= 15.0 or conv_delta >= 1.0:
                early_sig = "PROMISING"
            elif obs_exp > 0:
                early_sig = "FLAT"
            else:
                early_sig = "ZERO_SIGNAL"
            chk["t3"] = {
                "checked_utc": now_iso,
                "elapsed_hours": elapsed_h,
                "observed_exposures_7d": obs_exp,
                "observed_conversions_7d": obs_conv,
                "exposure_lift_pct": lift_pct,
                "conversion_delta": conv_delta,
                "early_signal": early_sig,
            }

        if elapsed_h >= 168.0 and (chk.get("t7") is None or rec["verdict"] == "PENDING"):
            if conv_delta >= 1.0 or (not unattributed_multi_share and obs_exp > 0.0 and lift_pct >= 25.0):
                verdict = "WIN"
                action = "SCALE"
                reason = (
                    f"T+7 WIN: exposure_lift={lift_pct:+.1f}% (base={base_exp:g} -> obs={obs_exp:g}), "
                    f"verified_conversion_delta={conv_delta:+g}."
                )
            elif obs_exp <= 0.0 or lift_pct < 0.0:
                verdict = "KILL"
                action = "KILL_AND_PIVOT"
                reason = (
                    f"T+7 KILL: zero exposures or negative regression (base={base_exp:g} -> obs={obs_exp:g}, "
                    f"lift={lift_pct:+.1f}%, conv_delta={conv_delta:+g})."
                )
            else:
                verdict = "FLAT"
                action = "ITERATE_ONCE"
                share_note = f" [shared_pool_partition=1/{n_shared}, 0_conversions]" if unattributed_multi_share else ""
                reason = (
                    f"T+7 FLAT: exposure_lift={lift_pct:+.1f}% (< +25% bar or shared unattributed pool) with conv_delta={conv_delta:+g} "
                    f"and positive exposures ({obs_exp:g}).{share_note}"
                )
            chk["t7"] = {
                "checked_utc": now_iso,
                "elapsed_hours": elapsed_h,
                "observed_exposures_7d": obs_exp,
                "observed_conversions_7d": obs_conv,
                "exposure_lift_pct": lift_pct,
                "conversion_delta": conv_delta,
                "verdict": verdict,
            }
            rec["verdict"] = verdict
            rec["verdict_reason"] = reason
            rec["recommended_action"] = action

        rec["checkpoints"] = chk
        graded.append(rec)

    return graded


def summarize_experiment_ledger(
    records: list[dict[str, Any]],
    *,
    now_utc: dt.datetime | None = None,
) -> dict[str, Any]:
    now = (now_utc or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).replace(microsecond=0)
    due_count = 0
    graded_due_count = 0
    wins = 0
    flats = 0
    kills = 0
    pending = 0
    recent_7d = 0
    atomized_7d = 0
    pivot_engines_14d: set[str] = set()

    for rec in records:
        if not isinstance(rec, dict):
            continue
        verdict = str(rec.get("verdict") or "PENDING").upper()
        if verdict == "WIN":
            wins += 1
        elif verdict == "FLAT":
            flats += 1
        elif verdict == "KILL":
            kills += 1
        else:
            pending += 1

        shipped = _parse_iso_utc(str(rec.get("shipped_utc") or ""))
        if shipped is not None:
            age_h = (now - shipped).total_seconds() / 3600.0
            if age_h >= 168.0:
                due_count += 1
                if verdict in ("WIN", "FLAT", "KILL"):
                    graded_due_count += 1
            if 0.0 <= age_h <= 168.0:
                recent_7d += 1
                if (
                    str(rec.get("ops_engine_id") or "") == "ENG_06_ATOMIZER_SHIP_LOUDLY"
                    or "atomiz" in str(rec.get("channel_pillar") or "").lower()
                    or "ship_loudly" in str(rec.get("channel_pillar") or "").lower()
                ):
                    atomized_7d += 1
            if 0.0 <= age_h <= 336.0 and bool(rec.get("is_pivot_experiment")) and verdict != "KILL":
                pivot_engines_14d.add(str(rec.get("engine_site") or ""))

    closure_rate_pct = round((graded_due_count / due_count) * 100.0, 1) if due_count > 0 else 100.0
    return {
        "schema_version": 1,
        "generated_at": now.isoformat().replace("+00:00", "Z"),
        "total_campaigns": len(records),
        "due_t7_count": due_count,
        "graded_due_t7_count": graded_due_count,
        "closure_rate_pct": closure_rate_pct,
        "verdict_counts": {"WIN": wins, "FLAT": flats, "KILL": kills, "PENDING": pending},
        "campaigns_shipped_7d": recent_7d,
        "atomized_launches_7d": atomized_7d,
        "active_pivot_engines_14d": sorted(e for e in pivot_engines_14d if e),
    }


def render_markdown(records: list[dict[str, Any]], summary: dict[str, Any]) -> str:
    vc = summary.get("verdict_counts") or {}
    lines = [
        "# OPC Closed-Loop Experiment Attribution Ledger (`T+1 / T+3 / T+7`)",
        "",
        f"- **Generated (UTC)**: `{summary.get('generated_at')}`",
        f"- **Isolation Contract**: Stored strictly in `data/opc-experiment-ledger.jsonl` (zero coupling to `data/opc-eval/results/bet-outcomes.jsonl`).",
        f"- **Total Campaigns**: `{summary.get('total_campaigns', 0)}` | **Due T+7**: `{summary.get('due_t7_count', 0)}` | **Graded Due T+7**: `{summary.get('graded_due_t7_count', 0)}` (`{summary.get('closure_rate_pct', 100.0)}%` closure)",
        f"- **Verdicts**: `WIN={vc.get('WIN', 0)}` · `FLAT={vc.get('FLAT', 0)}` · `KILL={vc.get('KILL', 0)}` · `PENDING={vc.get('PENDING', 0)}`",
        f"- **7d Velocity**: `campaigns_shipped_7d={summary.get('campaigns_shipped_7d', 0)}` · `atomized_launches_7d={summary.get('atomized_launches_7d', 0)}`",
        "",
        "## Auto-Grading Rubric",
        "- **`T+1` (24h)**: Live sanity & initial exposure snapshot.",
        "- **`T+3` (72h)**: Early sprouting & click/action momentum.",
        "- **`T+7` (168h)**:",
        "  - **`WIN` -> `SCALE`**: `>= +25%` real human exposure lift vs `baseline_t0` OR `>= 1` verified conversion/badge/checkout/order/IDE-call delta.",
        "  - **`FLAT` -> `ITERATE_ONCE`**: `0% .. +24.9%` lift with `0` verified conversion delta and `> 0` exposures.",
        "  - **`KILL` -> `KILL_AND_PIVOT`**: `0` external human exposures OR negative regression (`< 0%`).",
        "",
        "## Registered Campaigns",
        "",
    ]
    if not records:
        lines.append("_No operational campaigns registered yet (awaiting Weekly Ship-Loudly Launch #1 via `opc_experiment_ledger.py --register ... --write`)._")
        lines.append("")
    else:
        lines.extend(
            [
                "| Campaign ID | Engine | Ops Engine | Shipped (UTC) | Pivot? | Verdict | Action | Target Asset |",
                "| :--- | :--- | :--- | :--- | :-: | :-: | :--- | :--- |",
            ]
        )
        for r in records:
            lines.append(
                f"| `{_md_cell(r.get('campaign_id'))}` | `{_md_cell(r.get('engine_site'))}` | `{_md_cell(r.get('ops_engine_id'))}` | `{_md_cell(r.get('shipped_utc'))}` | "
                f"{'YES' if r.get('is_pivot_experiment') else 'no'} | `{_md_cell(r.get('verdict'))}` | `{_md_cell(r.get('recommended_action'))}` | `{_md_cell(r.get('target_url_or_asset'))}` |"
            )
        lines.append("")
    return "\n".join(lines)


def write_ledger_and_markdown(
    records: list[dict[str, Any]],
    *,
    ledger_path: Path = DEFAULT_LEDGER_PATH,
    md_path: Path = DEFAULT_MD_PATH,
    now_utc: dt.datetime | None = None,
) -> dict[str, Any]:
    summary = summarize_experiment_ledger(records, now_utc=now_utc)
    jsonl_body = "".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in records)
    md_body = render_markdown(records, summary)

    if has_pii(jsonl_body) or has_pii(md_body):
        raise ValueError("PII_OR_SECRET_DETECTED: refused to write experiment ledger containing PII/secret")

    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(jsonl_body, encoding="utf-8")
    md_path.write_text(md_body, encoding="utf-8")
    return summary


def _load_register_arg(raw_arg: str) -> dict[str, Any]:
    raw_str = str(raw_arg or "")
    stripped = raw_str.lstrip()
    if stripped.startswith("{"):
        try:
            obj = json.loads(raw_str)
        except json.JSONDecodeError as exc:
            if has_pii(raw_str):
                raise ValueError(
                    "PII_OR_SECRET_DETECTED: refused to parse malformed inline --register JSON containing redacted email/credential pattern"
                ) from None
            raise ValueError(f"Invalid inline JSON for --register: {scrub_pii(str(exc))}") from None
        if not isinstance(obj, dict):
            raise ValueError("Campaign --register JSON must be an object")
        return obj
    try:
        p = Path(raw_str)
        if p.is_file():
            file_txt = p.read_text(encoding="utf-8")
            try:
                obj = json.loads(file_txt)
            except json.JSONDecodeError as exc:
                if has_pii(file_txt):
                    raise ValueError(
                        "PII_OR_SECRET_DETECTED: refused to parse malformed --register file containing redacted email/credential pattern"
                    ) from None
                raise ValueError(f"Invalid JSON in --register file: {scrub_pii(str(exc))}") from None
            if not isinstance(obj, dict):
                raise ValueError("Campaign --register JSON must be an object")
            return obj
    except OSError:
        pass
    if has_pii(raw_str):
        raise ValueError(
            "PII_OR_SECRET_DETECTED: refused to parse --register argument containing redacted email/credential pattern"
        )
    try:
        obj = json.loads(raw_str)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid --register argument (not a readable file or JSON object): {scrub_pii(str(exc))}") from None
    if not isinstance(obj, dict):
        raise ValueError("Campaign --register JSON must be an object")
    return obj


def selftest(quiet: bool = False) -> int:
    now = dt.datetime(2026, 12, 22, 12, 0, 0, tzinfo=dt.timezone.utc)
    bet_outcomes_path = ROOT / "data" / "opc-eval" / "results" / "bet-outcomes.jsonl"
    bet_before = bet_outcomes_path.read_bytes() if bet_outcomes_path.is_file() else None

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        lpath = tmp_dir / "opc-experiment-ledger.jsonl"
        mpath = tmp_dir / "opc-experiment-ledger.md"

        # 1. Register via dict/inline JSON & file path + deduplication upsert
        rec_win_lift = {
            "campaign_id": "exp-e2-profound-vacuum-001",
            "engine_site": "E2_siteready_b2b",
            "ops_engine_id": "ENG_08_COMPETITOR_VACUUM",
            "channel_pillar": "competitor_vacuum_vs_profound",
            "shipped_utc": "2026-12-14T12:00:00Z",  # 192h ago -> T+7 due
            "target_url_or_asset": "https://siteready.agiscorecard.com/vs/profound",
            "linked_bet_id": "bet-2026-12-14-e2",
            "is_pivot_experiment": True,
            "baseline_t0": {"external_engaged_7d": 10.0, "verified_conversions_7d": 0.0},
        }
        rec_flat = {
            "campaign_id": "exp-e1-tco-leaderboard-002",
            "engine_site": "E1_getecoback_de_au",
            "ops_engine_id": "ENG_04_OSS_LEADERBOARDS",
            "channel_pillar": "ego_bait_leaderboard",
            "shipped_utc": "2026-12-14T12:00:00Z",  # 192h ago -> T+7 due
            "target_url_or_asset": "https://getecoback.com/leaderboard/tco-entfeuchter-2026.html",
            "baseline_t0": {"external_engaged_7d": 20.0, "verified_conversions_7d": 3.0},
        }
        rec_kill = {
            "campaign_id": "exp-e4-dead-angle-003",
            "engine_site": "E4_buysomething_sourceradar",
            "ops_engine_id": "ENG_01_SEARCH_GEO_DIET",
            "channel_pillar": "search_geo_diet",
            "shipped_utc": "2026-12-14T12:00:00Z",  # 192h ago -> T+7 due
            "target_url_or_asset": "https://source.agiscorecard.com/tariff-shock-index.html",
            "baseline_t0": {"external_engaged_7d": 10.0, "verified_conversions_7d": 0.0},
        }
        rec_t3_pending = {
            "campaign_id": "exp-e5-badge-atomizer-004",
            "engine_site": "E5_baipiaoji",
            "ops_engine_id": "ENG_06_ATOMIZER_SHIP_LOUDLY",
            "channel_pillar": "atomizer_weekly_drop",
            "shipped_utc": "2026-12-19T00:00:00Z",  # 84h ago -> T+1 & T+3 populated, T+7 pending
            "target_url_or_asset": "https://baipiaoji.com/leaderboard/shrinkflation.html",
            "baseline_t0": {"external_engaged_7d": 15.0, "verified_conversions_7d": 0.0},
        }
        rec_win_conv = {
            "campaign_id": "exp-e5-badge-conv-005",
            "engine_site": "E5_baipiaoji",
            "ops_engine_id": "ENG_05_VIRAL_ARTIFACTS_BC",
            "channel_pillar": "viral_svg_badge_bc",
            "shipped_utc": "2026-12-14T12:00:00Z",
            "target_url_or_asset": "https://baipiaoji.com/submit",
            "baseline_t0": {"external_engaged_7d": 20.0, "verified_conversions_7d": 0.0},
        }

        reg_file = tmp_dir / "reg.json"
        reg_file.write_text(json.dumps(rec_win_lift), encoding="utf-8")
        assert _load_register_arg(str(reg_file))["campaign_id"] == rec_win_lift["campaign_id"]
        assert _load_register_arg(json.dumps(rec_flat))["campaign_id"] == rec_flat["campaign_id"]

        recs: list[dict[str, Any]] = []
        for r in (rec_win_lift, rec_flat, rec_kill, rec_t3_pending, rec_win_conv, rec_win_lift):
            recs = upsert_campaign(recs, r, now_utc=now)
        assert len(recs) == 5, f"Expected deduplicated 5 records, got {len(recs)}"

        # 2. Grade against synthetic telemetry covering WIN (lift & conv), FLAT, KILL, and T+1/T+3 PENDING
        fake_telemetry = {
            "ga4_truth": {
                "engines": {
                    "E2_siteready_b2b": {"external_7d": {"activeUsers": 18, "engagedSessions": 0}, "commercial_events_28d": {"sr_audit_viewed": 24}},
                    "E1_getecoback_de_au": {"external_7d": {"engagedSessions": 22}},  # +10% -> FLAT
                    "E4_buysomething_sourceradar": {"external_7d": {"engagedSessions": 0}},  # 0 exp -> KILL
                    "E5_baipiaoji": {"external_7d": {"engagedSessions": 20}},  # 0% lift, but +2 badges -> WIN for conv_005
                }
            },
            "cmo": {
                "d1": {
                    "siteReadyWeb7d": {"externalScansOk": 2, "externalCheckoutStartsOk": 0},
                    "submitFunnel7d": {"badgeVerifiedCount": 2},
                    "checkoutIntentAndOrders": {"bpjWeb3PaidOrders": 0},
                },
                "creem": {"summary": {"byPartition": {"siteready_core": {"paidOrders": 0}, "siteready_eu_battery_dpp": {"paidOrders": 0}, "buysomething": {"paidOrders": 0}, "baipiaoji": {"paidOrders": 0}}}},
            },
            "cro_ops_audit": {"engines": {"E1_getecoback_de_au": {"dp_clicks_28d": 3}, "E3_thedollscout_us": {"us_orders_180d": 0}}},
            "mcp_usage": {"fleet": {"demand_callers": 0}},
        }
        graded = grade_due_experiments(recs, fake_telemetry, now_utc=now)
        by_id = {r["campaign_id"]: r for r in graded}

        assert by_id["exp-e2-profound-vacuum-001"]["verdict"] == "WIN"
        assert by_id["exp-e2-profound-vacuum-001"]["recommended_action"] == "SCALE"
        assert by_id["exp-e5-badge-conv-005"]["verdict"] == "WIN"
        assert by_id["exp-e1-tco-leaderboard-002"]["verdict"] == "FLAT"
        assert by_id["exp-e1-tco-leaderboard-002"]["recommended_action"] == "ITERATE_ONCE"
        assert by_id["exp-e4-dead-angle-003"]["verdict"] == "KILL"
        assert by_id["exp-e4-dead-angle-003"]["recommended_action"] == "KILL_AND_PIVOT"
        assert by_id["exp-e5-badge-atomizer-004"]["verdict"] == "PENDING"
        assert by_id["exp-e5-badge-atomizer-004"]["checkpoints"]["t1"] is not None
        assert by_id["exp-e5-badge-atomizer-004"]["checkpoints"]["t3"] is not None
        assert by_id["exp-e5-badge-atomizer-004"]["checkpoints"]["t7"] is None

        summary = write_ledger_and_markdown(graded, ledger_path=lpath, md_path=mpath, now_utc=now)
        assert summary["due_t7_count"] == 4 and summary["graded_due_t7_count"] == 4 and summary["closure_rate_pct"] == 100.0
        assert summary["atomized_launches_7d"] == 1
        assert "E2_siteready_b2b" in summary["active_pivot_engines_14d"]
        assert len(load_ledger(lpath)) == 5
        assert "exp-e2-profound-vacuum-001" in mpath.read_text(encoding="utf-8")

        # 3. Invalid ops_engine_id & PII/secret redaction + Resend/Creem underscore detection
        bad_eng_caught = False
        try:
            normalize_and_validate_record({**rec_flat, "ops_engine_id": "ENG_99_FAKE"})
        except ValueError:
            bad_eng_caught = True
        assert bad_eng_caught, "Expected invalid ops_engine_id rejection"

        for secret in (
            "alice@realbuyer.de",
            "re_12345678_AbCdEfGhIjKlMnOpQrStUvWx",
            "re_1234567890abcdefghij",
            "re_test_1234567890abcdef",
            "creem_live_abc_1234567890",
        ):
            assert find_pii_match(secret) == "REDACTED_PII_OR_SECRET"
            assert scrub_pii(f"tok={secret}") == "tok=[REDACTED]"
            caught = False
            try:
                normalize_and_validate_record({**rec_flat, "channel_pillar": f"leak {secret}"})
            except ValueError as exc:
                msg = str(exc)
                caught = ("PII_OR_SECRET_DETECTED" in msg) and (secret not in msg) and (secret[:10] not in msg)
            assert caught, f"Expected redacted PII/secret rejection for {secret!r}"
        assert not has_pii("sre_only_commit_share_pct_24h exposure_clock_snr_lockout require_daily_revenue_bearing_ship re_run_monthly_audit_check")

        # 4. R2 #2 / C1 FINDING-10 — Root "/" / empty "" / non-segment prefix isolation
        root_telem = {
            "ga4_truth": {
                "engines": {
                    "E5_baipiaoji": {
                        "external_7d": {"engagedSessions": 0},
                        "sprouting_external_pages_7d": [
                            {"page_path": "/", "ext_users_7d": 50, "ext_engaged_7d": 40},
                            {"page_path": "", "ext_engaged_7d": 99},
                            {"page_path": "/leader", "ext_engaged_7d": 88},
                        ],
                    }
                }
            },
            "cmo": {
                "d1": {"submitFunnel7d": {"badgeVerifiedCount": 0}, "checkoutIntentAndOrders": {"bpjWeb3PaidOrders": 0}},
                "creem": {"summary": {"byPartition": {"baipiaoji": {"paidOrders": 0}}}},
            },
            "cro_ops_audit": {"engines": {}},
            "mcp_usage": {"fleet": {"demand_callers": 0}},
        }
        dead_subpage_rec = {
            "campaign_id": "exp-e5-dead-subpage-006",
            "engine_site": "E5_baipiaoji",
            "ops_engine_id": "ENG_04_OSS_LEADERBOARDS",
            "channel_pillar": "ego_bait_leaderboard",
            "shipped_utc": "2026-12-14T12:00:00Z",
            "target_url_or_asset": "https://baipiaoji.com/leaderboard/dead-zero-traffic.html",
            "baseline_t0": {"external_engaged_7d": 10.0, "verified_conversions_7d": 0.0},
        }
        graded_dead = grade_due_experiments([dead_subpage_rec], root_telem, now_utc=now)[0]
        assert graded_dead["verdict"] == "KILL", graded_dead
        assert graded_dead["checkpoints"]["t7"]["observed_exposures_7d"] == 0.0, graded_dead

        # Legitimate homepage match preserved
        for home_url in ("https://baipiaoji.com/", "https://baipiaoji.com"):
            home_obs = _extract_observed_metrics({**dead_subpage_rec, "target_url_or_asset": home_url}, root_telem)
            assert home_obs["external_engaged_7d"] == 40.0, (home_url, home_obs)

        # Segment-boundary prefix match vs non-segment sibling
        seg_telem = {
            **root_telem,
            "ga4_truth": {
                "engines": {
                    "E5_baipiaoji": {
                        "external_7d": {"engagedSessions": 0},
                        "sprouting_external_pages_7d": [{"page_path": "/leaderboard", "ext_engaged_7d": 25}],
                    }
                }
            },
        }
        assert _extract_observed_metrics(dead_subpage_rec, seg_telem)["external_engaged_7d"] == 25.0
        assert _extract_observed_metrics({**dead_subpage_rec, "target_url_or_asset": "https://baipiaoji.com/leaderboard-fake"}, seg_telem)["external_engaged_7d"] == 0.0
        assert _extract_observed_metrics({**dead_subpage_rec, "target_url_or_asset": "npm:@siteready/core-audit"}, root_telem)["external_engaged_7d"] == 0.0

        # 5. R2 Minor #5 — baseline_t0 conversion sub-field reconciliation (no false WIN!)
        sub_base_rec = normalize_and_validate_record(
            {
                "campaign_id": "exp-e5-badge-sub-base-007",
                "engine_site": "E5_baipiaoji",
                "ops_engine_id": "ENG_05_VIRAL_ARTIFACTS_BC",
                "channel_pillar": "viral_svg_badge_bc",
                "shipped_utc": "2026-12-14T12:00:00Z",
                "target_url_or_asset": "https://baipiaoji.com/submit",
                "baseline_t0": {"external_engaged_7d": 20.0, "badge_verified_7d": 2.0},
            },
            now_utc=now,
        )
        assert sub_base_rec["baseline_t0"]["verified_conversions_7d"] == 2.0, sub_base_rec
        sub_graded = grade_due_experiments([sub_base_rec], fake_telemetry, now_utc=now)[0]
        assert sub_graded["checkpoints"]["t7"]["conversion_delta"] == 0.0, sub_graded
        assert sub_graded["verdict"] == "FLAT", sub_graded

        # 6. C1 BUG-I2-01 — Negative baseline_t0 values MUST be rejected (cannot forge WIN on 0-traffic)
        for neg_patch in (
            {"external_engaged_7d": -10.0, "verified_conversions_7d": 0.0},
            {"external_engaged_7d": 0.0, "verified_conversions_7d": -2.0},
            {"external_engaged_7d": 0.0, "badge_verified_7d": -2.0},
            {"external_engaged_7d": 0.0, "paid_orders_7d": "-1"},
            {"external_engaged_7d": 0.0, "verified_ide_calls_7d": -0.5},
        ):
            neg_caught = False
            try:
                normalize_and_validate_record({**rec_flat, "baseline_t0": neg_patch}, now_utc=now)
            except ValueError as exc:
                neg_caught = "negative" in str(exc).lower()
            assert neg_caught, f"Expected negative baseline_t0 rejection for {neg_patch}"

        # 7. C1 BUG-I2-03 — Inline JSON >255 bytes before '/' parsed cleanly & dirty >255-byte inline JSON leaks ZERO secrets
        long_pad = "p" * 280
        long_clean_rec = {
            "campaign_id": "exp-e2-long-inline-json-008",
            "engine_site": "E2_siteready_b2b",
            "ops_engine_id": "ENG_08_COMPETITOR_VACUUM",
            "channel_pillar": f"long_inline_pillar_{long_pad}",
            "shipped_utc": "2026-12-22T12:00:00Z",
            "target_url_or_asset": "https://siteready.agiscorecard.com/vs/profound",
            "baseline_t0": {"external_engaged_7d": 5.0, "verified_conversions_7d": 0.0},
        }
        long_clean_raw = json.dumps(long_clean_rec, separators=(",", ":"))
        assert long_clean_raw.index("/") > 255, "Test fixture must exceed 255 bytes before '/'"
        assert _load_register_arg(long_clean_raw)["campaign_id"] == long_clean_rec["campaign_id"]

        dirty_email = "alice@realbuyer.de"
        dirty_resend = "re_12345678_AbCdEfGhIjKlMnOpQrStUvWx"
        long_dirty_rec = {
            **long_clean_rec,
            "campaign_id": "exp-e2-long-dirty-inline-009",
            "channel_pillar": f"dirty_{long_pad}_{dirty_email}_{dirty_resend}",
        }
        long_dirty_raw = json.dumps(long_dirty_rec, separators=(",", ":"))
        assert long_dirty_raw.index("/") > 255, "Dirty fixture must exceed 255 bytes before '/'"
        out_buf = io.StringIO()
        err_buf = io.StringIO()
        with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
            dirty_rc = main(["--register", long_dirty_raw, "--ledger-path", str(lpath), "--md-path", str(mpath)])
        dirty_stderr = err_buf.getvalue()
        dirty_stdout = out_buf.getvalue()
        assert dirty_rc == 1, (dirty_rc, dirty_stdout, dirty_stderr)
        assert "PII_OR_SECRET_DETECTED" in dirty_stderr, dirty_stderr
        for tok in (dirty_email, dirty_resend, dirty_resend[:12]):
            assert tok not in dirty_stderr and tok not in dirty_stdout, (tok, dirty_stderr, dirty_stdout)

        # 8. C1 FINDING-I2-05 — Newline / Unicode line-break injection rejected & Markdown pipe cells escaped
        for field_name, bad_val in (
            ("target_url_or_asset", "https://baipiaoji.com/x\n| forged | row |"),
            ("target_url_or_asset", "https://baipiaoji.com/x\r| forged | row |"),
            ("target_url_or_asset", "https://baipiaoji.com/x\u2028| forged | row |"),
            ("target_url_or_asset", "https://baipiaoji.com/x\u2029| forged | row |"),
            ("target_url_or_asset", "https://baipiaoji.com/x\u0085| forged | row |"),
            ("campaign_id", "exp-bad\nforged"),
            ("engine_site", "E5_baipiaoji\n| forged |"),
            ("channel_pillar", "badge\n| forged |"),
            ("linked_bet_id", "bet-1\n| forged |"),
        ):
            lb_caught = False
            try:
                normalize_and_validate_record({**rec_flat, field_name: bad_val}, now_utc=now)
            except ValueError:
                lb_caught = True
            assert lb_caught, f"Expected line-break rejection for {field_name}={bad_val!r}"

        forged_md = render_markdown(
            [
                {
                    **rec_flat,
                    "verdict": "PENDING",
                    "recommended_action": "OBSERVE",
                    "target_url_or_asset": "https://baipiaoji.com/a|b\n| forged | row |",
                }
            ],
            summary,
        )
        assert "\n| forged |" not in forged_md, forged_md
        assert r"\|" in forged_md, forged_md

    if bet_before is not None:
        assert bet_outcomes_path.read_bytes() == bet_before, "bet-outcomes.jsonl must NEVER be modified!"

    if not quiet:
        print(
            "ok: opc_experiment_ledger selftest passed "
            "(register+dedup+T1/T3/T7 WIN/FLAT/KILL+path-isolation+baseline-reconcile+nonneg+long-inline-JSON+md-escape+PII+bet-outcomes isolation verified)"
        )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Closed-Loop T+1/T+3/T+7 Experiment Attribution Ledger.")
    parser.add_argument("--register", default=None, help="JSON string or path to campaign JSON to register/upsert.")
    parser.add_argument("--grade-due", action="store_true", help="Grade due T+1/T+3/T+7 checkpoints against live telemetry.")
    parser.add_argument("--write", action="store_true", help="Write data/opc-experiment-ledger.jsonl and docs/opc-experiment-ledger.md.")
    parser.add_argument("--selftest", action="store_true", help="Run isolated selftest in temp directory.")
    parser.add_argument("--json", action="store_true", help="Emit compact JSON summary.")
    parser.add_argument("--ledger-path", default=str(DEFAULT_LEDGER_PATH), help="Override JSONL ledger path.")
    parser.add_argument("--md-path", default=str(DEFAULT_MD_PATH), help="Override Markdown report path.")
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.selftest:
        rc = selftest(quiet=bool(args.json))
        if not (args.register or args.grade_due or args.write):
            if args.json:
                print(
                    json.dumps(
                        {"ok": rc == 0, "selftest": "passed" if rc == 0 else "failed", "module": "opc_experiment_ledger"},
                        ensure_ascii=False,
                    )
                )
            return rc

    try:
        ledger_path = Path(args.ledger_path)
        md_path = Path(args.md_path)
        now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        records = load_ledger(ledger_path)

        if args.register:
            payload = _load_register_arg(args.register)
            records = upsert_campaign(records, payload, now_utc=now)

        if args.grade_due:
            telemetry = load_live_telemetry(ROOT)
            records = grade_due_experiments(records, telemetry, now_utc=now)

        if args.write:
            summary = write_ledger_and_markdown(records, ledger_path=ledger_path, md_path=md_path, now_utc=now)
        else:
            summary = summarize_experiment_ledger(records, now_utc=now)
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        raw_err = str(exc)
        err_msg = scrub_pii(raw_err) if has_pii(raw_err) else raw_err
        if args.json:
            print(json.dumps({"ok": False, "error": err_msg}, ensure_ascii=False), file=sys.stderr)
        else:
            print(f"error: {err_msg}", file=sys.stderr)
        return 1

    out = {"ok": True, "summary": summary, "records_count": len(records)}
    if args.json:
        print(json.dumps(out, ensure_ascii=False))
    else:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
