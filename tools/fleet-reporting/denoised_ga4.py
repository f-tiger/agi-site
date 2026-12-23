#!/usr/bin/env python3
"""Read-only GA4 Data API de-noised (脱水实盘) 4-site diagnostic reader.

Connects directly via GA4_SERVICE_ACCOUNT_JSON / ADC with analytics.readonly
scope, strips cloud datacenter cities and headless probe resolutions, isolates
canonical hostnames, and writes strictly to private paths outside Git worktrees.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from collect import private_path, utc  # noqa: E402
from google_ga4 import DATA, GoogleReader, ReadFailure  # noqa: E402

FLAGSHIP_SITES = (
    {"id": "agi", "property_id": "541489054", "hosts": ("agiscorecard.com",)},
    {"id": "source", "property_id": "571005029", "hosts": ("source.agiscorecard.com",)},
    {"id": "eco", "property_id": "544688614", "hosts": ("getecoback.com", "www.getecoback.com")},
    {"id": "bpj", "property_id": "547077892", "hosts": ("baipiaoji.com", "www.baipiaoji.com")},
    {"id": "tds", "property_id": "547130808", "hosts": ("thedollscout.com", "www.thedollscout.com")},
)

BOT_RESOLUTIONS = (
    "800x600",
    "1280x1200",
    "1366x1366",
    "1024x1024",
    "1280x1280",
    "1600x1200",
    "1600x1600",
)

DATACENTER_CITIES = (
    "Council Bluffs",
    "Boardman",
    "The Dalles",
    "Ashburn",
    "Glenview",
    "North Charleston",
    "Lenoir",
    "Prineville",
    "Des Moines",
    "Boydton",
    "Quincy",
    # Added 2026-12-23 after 28d 4-site audit: 85/85 sessions 0% engaged, 100% Direct headless sweeps
    "Puteaux",
    "Reston",
    "Tallahassee",
    "Waukesha",
)

BASE_METRICS = (
    "activeUsers",
    "sessions",
    "engagedSessions",
    "userEngagementDuration",
    "screenPageViews",
    "eventCount",
    "keyEvents",
)

AUTOMATIC_NOISE_EVENTS = (
    "page_view",
    "session_start",
    "first_visit",
    "user_engagement",
    "scroll",
)


def build_clean_filter(hosts: tuple[str, ...] | None = None) -> dict:
    """Construct GA4 Data API dimensionFilter stripping cloud/headless noise."""
    expressions = [
        {"notExpression": {"filter": {"fieldName": "screenResolution", "inListFilter": {"values": list(BOT_RESOLUTIONS)}}}},
        {"notExpression": {"filter": {"fieldName": "city", "inListFilter": {"values": list(DATACENTER_CITIES)}}}},
        {"notExpression": {"filter": {"fieldName": "country", "inListFilter": {"values": ["Singapore"]}}}},
        {
            "notExpression": {
                "andGroup": {
                    "expressions": [
                        {"filter": {"fieldName": "country", "stringFilter": {"matchType": "EXACT", "value": "China"}}},
                        {"filter": {"fieldName": "city", "stringFilter": {"matchType": "EXACT", "value": "(not set)"}}},
                        {"filter": {"fieldName": "screenResolution", "inListFilter": {"values": ["390x844", "393x851"]}}},
                    ]
                }
            }
        },
        {
            "notExpression": {
                "andGroup": {
                    "expressions": [
                        {"filter": {"fieldName": "city", "inListFilter": {"values": ["San Jose", "Las Vegas Valley", "Tehran"]}}},
                        {"filter": {"fieldName": "screenResolution", "stringFilter": {"matchType": "EXACT", "value": "1440x900"}}},
                    ]
                }
            }
        },
        # Constitution-mandated residual headless filters: Direct Linux 1440x900 & Direct 390x844
        {
            "notExpression": {
                "andGroup": {
                    "expressions": [
                        {"filter": {"fieldName": "sessionDefaultChannelGroup", "stringFilter": {"matchType": "EXACT", "value": "Direct"}}},
                        {"filter": {"fieldName": "operatingSystem", "stringFilter": {"matchType": "EXACT", "value": "Linux"}}},
                        {"filter": {"fieldName": "screenResolution", "stringFilter": {"matchType": "EXACT", "value": "1440x900"}}},
                    ]
                }
            }
        },
        {
            "notExpression": {
                "andGroup": {
                    "expressions": [
                        {"filter": {"fieldName": "sessionDefaultChannelGroup", "stringFilter": {"matchType": "EXACT", "value": "Direct"}}},
                        {"filter": {"fieldName": "screenResolution", "stringFilter": {"matchType": "EXACT", "value": "390x844"}}},
                    ]
                }
            }
        },
        # Strip any historical internal iframe path leaks (/analytics-assets/frame.html or /analytics-assets/frame)
        {"notExpression": {"filter": {"fieldName": "pagePath", "stringFilter": {"matchType": "CONTAINS", "value": "/analytics-assets/"}}}},
    ]
    if hosts:
        expressions.append({"filter": {"fieldName": "hostName", "inListFilter": {"values": list(hosts)}}})
    return {"andGroup": {"expressions": expressions}}


def build_external_non_direct_filter(hosts: tuple[str, ...] | None = None) -> dict:
    """Strictly external acquired traffic (strips Direct channel + residual Direct Windows 1920x1080 bot fleet)."""
    base = build_clean_filter(hosts)
    exprs = list(base["andGroup"]["expressions"])
    exprs.append(
        {
            "notExpression": {
                "filter": {
                    "fieldName": "sessionDefaultChannelGroup",
                    "stringFilter": {"matchType": "EXACT", "value": "Direct"},
                }
            }
        }
    )
    return {"andGroup": {"expressions": exprs}}


def build_direct_win1920_audit_filter(hosts: tuple[str, ...] | None = None) -> dict:
    """Diagnostic filter isolating the Direct + Windows + 1920x1080 cluster (observed 562u low-dwell bot fleet)."""
    base = build_clean_filter(hosts)
    exprs = list(base["andGroup"]["expressions"])
    exprs.extend(
        [
            {"filter": {"fieldName": "sessionDefaultChannelGroup", "stringFilter": {"matchType": "EXACT", "value": "Direct"}}},
            {"filter": {"fieldName": "operatingSystem", "stringFilter": {"matchType": "EXACT", "value": "Windows"}}},
            {"filter": {"fieldName": "screenResolution", "stringFilter": {"matchType": "EXACT", "value": "1920x1080"}}},
        ]
    )
    return {"andGroup": {"expressions": exprs}}


def _parse_number(metric_name: str, text: str | None) -> int | float:
    if text is None or not re.fullmatch(r"\d+(?:\.\d+)?", str(text)):
        raise ReadFailure("google_invalid_numeric_metric")
    if metric_name == "userEngagementDuration":
        return round(float(text), 2)
    if "." in str(text):
        return round(float(text), 2)
    return int(text)


def run_denoised_query(reader, property_id: str, body: dict, limit: int = 25) -> list[dict]:
    payload = {**body, "limit": str(limit), "keepEmptyRows": False}
    page = reader.request(DATA, f"properties/{property_id}:runReport", payload)
    dim_names = [d["name"] for d in page.get("dimensionHeaders", [])]
    met_names = [m["name"] for m in page.get("metricHeaders", [])]
    out = []
    for row in page.get("rows", []):
        d_vals = row.get("dimensionValues", [])
        m_vals = row.get("metricValues", [])
        if len(d_vals) != len(dim_names) or len(m_vals) != len(met_names):
            raise ReadFailure("google_invalid_row_schema")
        item = {k: v.get("value", "") for k, v in zip(dim_names, d_vals)}
        for k, v in zip(met_names, m_vals):
            item[k] = _parse_number(k, v.get("value"))
        if "activeUsers" in item and "userEngagementDuration" in item:
            users = item["activeUsers"]
            item["avgEngagementSeconds"] = round(item["userEngagementDuration"] / users, 1) if users > 0 else 0.0
        out.append(item)
    return out


def collect_denoised_4sites(reader=None, days: int = 28) -> dict:
    if days < 1 or days > 90:
        raise ValueError("days must be between 1 and 90")
    date_ranges = [{"startDate": f"{days}daysAgo", "endDate": "yesterday"}]
    metrics = [{"name": m} for m in BASE_METRICS]
    result = {
        "provider": "google_official_data_api_denoised",
        "window": f"{days}daysAgo..yesterday",
        "generated_utc": utc(),
        "sites": {},
    }
    try:
        reader = reader or GoogleReader()
    except ReadFailure as error:
        result["status"] = "failure"
        result["error"] = str(error)
        return result

    all_ok = True
    for spec in FLAGSHIP_SITES:
        sid = spec["id"]
        pid = spec["property_id"]
        hosts = spec["hosts"]
        clean_filter = build_clean_filter(hosts)
        external_filter = build_external_non_direct_filter(hosts)
        win1920_filter = build_direct_win1920_audit_filter(hosts)
        raw_host_filter = {"filter": {"fieldName": "hostName", "inListFilter": {"values": list(hosts)}}}
        try:
            raw_rows = run_denoised_query(reader, pid, {"dateRanges": date_ranges, "metrics": metrics, "dimensionFilter": raw_host_filter}, limit=5)
            clean_rows = run_denoised_query(reader, pid, {"dateRanges": date_ranges, "metrics": metrics, "dimensionFilter": clean_filter}, limit=5)
            ext_rows = run_denoised_query(reader, pid, {"dateRanges": date_ranges, "metrics": metrics, "dimensionFilter": external_filter}, limit=5)
            win1920_rows = run_denoised_query(reader, pid, {"dateRanges": date_ranges, "metrics": metrics, "dimensionFilter": win1920_filter}, limit=5)
            top_pages = run_denoised_query(
                reader,
                pid,
                {
                    "dateRanges": date_ranges,
                    "dimensions": [{"name": "hostName"}, {"name": "pagePath"}],
                    "metrics": metrics,
                    "dimensionFilter": clean_filter,
                    "orderBys": [{"metric": {"metricName": "activeUsers"}, "desc": True}],
                },
                limit=20,
            )
            sources = run_denoised_query(
                reader,
                pid,
                {
                    "dateRanges": date_ranges,
                    "dimensions": [{"name": "sessionSourceMedium"}],
                    "metrics": metrics,
                    "dimensionFilter": clean_filter,
                    "orderBys": [{"metric": {"metricName": "activeUsers"}, "desc": True}],
                },
                limit=15,
            )
            events = run_denoised_query(
                reader,
                pid,
                {
                    "dateRanges": date_ranges,
                    "dimensions": [{"name": "eventName"}],
                    "metrics": [{"name": "eventCount"}, {"name": "activeUsers"}],
                    "dimensionFilter": {
                        "andGroup": {
                            "expressions": [
                                clean_filter,
                                {"notExpression": {"filter": {"fieldName": "eventName", "inListFilter": {"values": list(AUTOMATIC_NOISE_EVENTS)}}}},
                            ]
                        }
                    },
                    "orderBys": [{"metric": {"metricName": "eventCount"}, "desc": True}],
                },
                limit=30,
            )
            result["sites"][sid] = {
                "status": "success",
                "property_id": pid,
                "hosts": list(hosts),
                "raw_summary": raw_rows[0] if raw_rows else {},
                "clean_summary": clean_rows[0] if clean_rows else {},
                "external_summary": ext_rows[0] if ext_rows else {},
                "direct_win1920_audit": win1920_rows[0] if win1920_rows else {},
                "top_pages": top_pages,
                "top_sources": sources,
                "action_events": events,
            }
        except ReadFailure as error:
            all_ok = False
            result["sites"][sid] = {"status": "failure", "property_id": pid, "hosts": list(hosts), "error": str(error)}
    result["status"] = "success" if all_ok else "partial"
    return result


def render_markdown(report: dict) -> str:
    lines = [
        f"# 舰队 GA4 脱水实盘诊断报告 ({report.get('window')})",
        "",
        f"- 生成时间 (UTC): `{report.get('generated_utc')}`",
        f"- 状态: `{report.get('status')}`",
        "",
        "| 站点 | Property | 原始用户 | 真机脱水用户 | 外部非Direct用户 | 外部互动会话 (ER%) | 真机人均停留(秒) | Direct Win1920 嫌疑 (u/eng) |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for sid, data in report.get("sites", {}).items():
        if data.get("status") != "success":
            lines.append(f"| `{sid}` | `{data.get('property_id')}` | - | - | - | - | - | `{data.get('error')}` |")
            continue
        raw_u = data.get("raw_summary", {}).get("activeUsers", 0)
        cs = data.get("clean_summary", {})
        es = data.get("external_summary", {})
        w19 = data.get("direct_win1920_audit", {})
        es_s = int(es.get("sessions", 0) or 0)
        es_eng = int(es.get("engagedSessions", 0) or 0)
        es_er = f"{(es_eng / es_s * 100):.0f}%" if es_s > 0 else "n/a"
        lines.append(
            f"| `{sid}` | `{data.get('property_id')}` | {raw_u} | **{cs.get('activeUsers', 0)}** | "
            f"**{es.get('activeUsers', 0)}** | {es_eng} ({es_er}) | "
            f"**{cs.get('avgEngagementSeconds', 0.0)}s** | {w19.get('activeUsers', 0)} / {w19.get('engagedSessions', 0)} |"
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Run private read-only de-noised GA4 report across 4 flagship sites.")
    parser.add_argument("--output-dir", required=True, help="Private output directory outside any Git worktree.")
    parser.add_argument("--days", type=int, default=28, help="Closed lookback days ending yesterday (1-90).")
    args = parser.parse_args()

    out_dir = Path(args.output_dir).expanduser().resolve()
    private_path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    report = collect_denoised_4sites(days=args.days)
    (out_dir / "denoised-ga4.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "denoised-ga4.md").write_text(render_markdown(report), encoding="utf-8")
    return 0 if report.get("status") == "success" else 2


if __name__ == "__main__":
    raise SystemExit(main())
