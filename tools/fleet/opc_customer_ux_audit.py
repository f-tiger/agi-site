#!/usr/bin/env python3
"""Automated Web + Mobile + App-WebView Customer UX & Config-Drift Auditor.

Bridges the blind spot that static regex/HTML scripts miss: actually renders
our 5 active revenue engines + 1 authority feeder inside real headless Chromium
at Desktop (1440x900), Mobile Web (375x812), and App WebView (360x740), plus
runs static/live config-drift checks (Turnstile sitekey, Creem SKU alignment,
GA4 net-funnel guard, /submit noindex).

Outputs:
  - data/opc-customer-ux-audit.json
  - docs/opc-customer-ux-review.md

Integrated into opc_cro_ops_audit.py, opc_ic_audit_pack.py, and MOSS + 4-House
automation so customer-visible UI/mobile/config defects are caught and repaired
autonomously without waiting for manual Chairman screenshots.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
PROBE_SCRIPT = Path(__file__).resolve().with_name("opc_customer_ux_probe.mjs")
DEFAULT_JSON_OUT = REPO_ROOT / "data" / "opc-customer-ux-audit.json"
DEFAULT_MD_OUT = REPO_ROOT / "docs" / "opc-customer-ux-review.md"


def build_targets(mode: str, siteready_url: str | None = None) -> list[dict[str, Any]]:
    if mode == "live":
        return [
            {
                "site": "getecoback.com",
                "pageId": "home_de",
                "url": "https://getecoback.com/",
                "checkCtaDilution": True,
            },
            {
                "site": "thedollscout.com",
                "pageId": "home_en",
                "url": "https://thedollscout.com/",
                "checkCtaDilution": True,
            },
            {
                "site": "baipiaoji.com",
                "pageId": "home_zh",
                "url": "https://baipiaoji.com/",
                "checkCtaDilution": False,
            },
            {
                "site": "baipiaoji.com",
                "pageId": "cat_coding",
                "url": "https://baipiaoji.com/c/coding",
                "checkCtaDilution": False,
                "checkGridGaps": False,
            },
            {
                "site": "baipiaoji.com",
                "pageId": "quota_board",
                "url": "https://baipiaoji.com/coding-quota-board",
                "checkCtaDilution": False,
                "checkGridGaps": False,
            },
            {
                "site": "baipiaoji.com",
                "pageId": "submit_zh",
                "url": "https://baipiaoji.com/submit",
                "isSubmitRoute": True,
                "checkCtaDilution": False,
                "checkGridGaps": False,
            },
            {
                "site": "agiscorecard.com",
                "pageId": "home_en",
                "url": "https://agiscorecard.com/",
                "checkCtaDilution": False,
                "checkGridGaps": False,
            },
            {
                "site": "agiscorecard.com",
                "pageId": "home_cn",
                "url": "https://agiscorecard.com/cn",
                "checkCtaDilution": False,
                "checkGridGaps": False,
            },
            {
                "site": "siteready.agiscorecard.com",
                "pageId": "home_marketing",
                "url": siteready_url or "https://siteready.agiscorecard.com/",
                "checkoutHost": True,
                "forbiddenHeaderHosts": ["agiscorecard.com", "baipiaoji.com"],
                "checkCtaDilution": False,
                "checkGridGaps": False,
            },
        ]

    # Local built-artifact audit (zero network dependencies)
    targets: list[dict[str, Any]] = []
    eco_dir = REPO_ROOT / "sites" / "getecoback" / "site"
    if (eco_dir / "index.html").exists():
        targets.append({
            "site": "getecoback.com",
            "pageId": "home_de",
            "localDir": str(eco_dir),
            "path": "/index.html",
            "checkCtaDilution": True,
        })
    tds_dir = REPO_ROOT / "sites" / "thedollscout"
    if (tds_dir / "index.html").exists():
        targets.append({
            "site": "thedollscout.com",
            "pageId": "home_en",
            "localDir": str(tds_dir),
            "path": "/index.html",
            "checkCtaDilution": True,
        })
    bpj_dir = REPO_ROOT / "sites" / "baipiaoji" / "dist"
    if (bpj_dir / "index.html").exists():
        targets.extend([
            {
                "site": "baipiaoji.com",
                "pageId": "home_zh",
                "localDir": str(bpj_dir),
                "path": "/index.html",
                "checkCtaDilution": False,
            },
            {
                "site": "baipiaoji.com",
                "pageId": "cat_coding",
                "localDir": str(bpj_dir),
                "path": "/c/coding.html",
                "checkCtaDilution": False,
                "checkGridGaps": False,
            },
            {
                "site": "baipiaoji.com",
                "pageId": "quota_board",
                "localDir": str(bpj_dir),
                "path": "/coding-quota-board.html",
                "checkCtaDilution": False,
                "checkGridGaps": False,
            },
            {
                "site": "baipiaoji.com",
                "pageId": "submit_zh",
                "localDir": str(bpj_dir),
                "path": "/submit.html",
                "isSubmitRoute": True,
                "checkCtaDilution": False,
                "checkGridGaps": False,
            },
        ])
    agi_dir = REPO_ROOT / "sites" / "agiscorecard"
    if (agi_dir / "index.html").exists():
        targets.extend([
            {
                "site": "agiscorecard.com",
                "pageId": "home_en",
                "localDir": str(agi_dir),
                "path": "/index.html",
                "checkCtaDilution": False,
                "checkGridGaps": False,
            },
            {
                "site": "agiscorecard.com",
                "pageId": "home_cn",
                "localDir": str(agi_dir),
                "path": "/cn.html",
                "checkCtaDilution": False,
                "checkGridGaps": False,
            },
        ])
    if siteready_url:
        targets.append({
            "site": "siteready.agiscorecard.com",
            "pageId": "home_marketing",
            "url": siteready_url,
            "checkoutHost": True,
            "forbiddenHeaderHosts": ["agiscorecard.com", "baipiaoji.com"],
            "checkCtaDilution": False,
            "checkGridGaps": False,
        })
    return targets


def check_static_config_and_code_hygiene(repo_root: Path) -> list[dict[str, Any]]:
    """Fast deterministic static guardrails that always run even in headless CI without Playwright."""
    issues: list[dict[str, Any]] = []

    def add(sev: str, code: str, site: str, summary: str) -> None:
        issues.append({
            "severity": sev,
            "code": code,
            "site": site,
            "pageId": "static_hygiene",
            "viewport": "all",
            "summary": summary,
            "detail": None,
        })

    # 1. BaiPiaoJi: no broken fasttrack19 tier or un-deindexed /submit
    bpj_shell_js = repo_root / "sites" / "baipiaoji" / "assets" / "site-shell.js"
    if bpj_shell_js.exists():
        txt = bpj_shell_js.read_text(encoding="utf-8", errors="ignore")
        if "fasttrack19" in txt:
            add("P0", "BPJ_TIER_MISMATCH", "baipiaoji.com", "site-shell.js references non-existent tier=fasttrack19 instead of live fasttrack29")

    bpj_build = repo_root / "sites" / "baipiaoji" / "scripts" / "build.mjs"
    if bpj_build.exists():
        txt = bpj_build.read_text(encoding="utf-8", errors="ignore")
        if "annotateResponsiveTables" not in txt:
            add("P1", "BPJ_MOBILE_TABLE_ANNOTATOR_MISSING", "baipiaoji.com", "build.mjs missing annotateResponsiveTables() data-label generator")
        if "tier=fasttrack19" in txt:
            add("P0", "BPJ_TIER_MISMATCH", "baipiaoji.com", "build.mjs references non-existent tier=fasttrack19")

    # 2. Fleet GA4 net-funnel guard must block ci_audit, PhantomJS, and analytics_opt_out
    fa_dir = repo_root / "tools" / "fleet-analytics"
    fa_text = "\n".join(
        (fa_dir / name).read_text(encoding="utf-8", errors="ignore")
        for name in ("consent.mjs", "business.mjs", "collector.mjs")
        if (fa_dir / name).exists()
    )
    if fa_text:
        for token in ("ci_audit", "PhantomJS", "analytics_opt_out", "content_group"):
            if token not in fa_text:
                add("P0", "GA4_NET_FUNNEL_GUARD_REGRESSION", "fleet-analytics", f"fleet-analytics runtime missing net-funnel guard token `{token}`")

    # 3. SiteReady checkout header anti-leak + global URL persistence (moved to siteready-cloud-private after OSS split)
    sr_cloud_root = repo_root.parent / "siteready-cloud-private"
    sr_oss_root = repo_root.parent / "siteready-ai"
    sr_root = sr_cloud_root if sr_cloud_root.is_dir() else sr_oss_root
    sr_chrome_rel = "apps/web/src/components/SiteChrome.tsx"
    sr_store_rel = "apps/web/src/lib/scanned-url-store.ts"

    def _gh_read_sr_cloud(rel_path: str) -> str | None:
        import base64
        import subprocess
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

    sr_chrome_txt: str | None = None
    if (sr_root / sr_chrome_rel).is_file():
        sr_chrome_txt = (sr_root / sr_chrome_rel).read_text(encoding="utf-8", errors="ignore")
    elif not sr_cloud_root.is_dir():
        sr_chrome_txt = _gh_read_sr_cloud(sr_chrome_rel)
    if sr_chrome_txt is None:
        add("INFO", "SITEREADY_CLOUD_CHROME_UNVERIFIED", "siteready.agiscorecard.com", "SiteChrome.tsx unreadable (siteready-cloud-private unmounted/unavailable); CHECKOUT_HEADER_LEAK unverified")
    else:
        m_hdr = re.search(r"export function SiteHeader[\s\S]*?(?=export function SiteFooter)", sr_chrome_txt)
        header_part = m_hdr.group(0) if m_hdr else ""
        if "baipiaoji.com" in header_part or "https://agiscorecard.com" in header_part or "ECOSYSTEM_LINKS" in header_part:
            add("P0", "CHECKOUT_HEADER_LEAK", "siteready.agiscorecard.com", "SiteHeader leaks external ecosystem URLs (must stay strictly in SiteFooter)")
    if (sr_cloud_root / sr_store_rel).is_file():
        pass
    elif sr_cloud_root.is_dir():
        add("P1", "SITEREADY_URL_STORE_MISSING", "siteready.agiscorecard.com", "Missing global scanned-url-store.ts for zero-re-entry Creem pass-through")
    elif not (sr_oss_root / sr_store_rel).is_file():
        if _gh_read_sr_cloud(sr_store_rel) is None:
            add("INFO", "SITEREADY_CLOUD_STORE_UNVERIFIED", "siteready.agiscorecard.com", "scanned-url-store.ts unreadable (siteready-cloud-private unmounted/unavailable); URL store check unverified")

    return issues


def check_live_config_drift() -> list[dict[str, Any]]:
    """Checks live edge runtime endpoints for silent config drift (Turnstile, Creem fast-track, /submit X-Robots-Tag)."""
    issues: list[dict[str, Any]] = []

    def add(sev: str, code: str, site: str, summary: str) -> None:
        issues.append({
            "severity": sev,
            "code": code,
            "site": site,
            "pageId": "live_config",
            "viewport": "edge",
            "summary": summary,
            "detail": None,
        })

    probe_headers = {
        "User-Agent": "FleetAnalyticsProbe/1.0 (fleet-customer-ux-audit; +https://github.com/f-tiger/agi-site)",
        "X-Agi-Probe": "1",
        "X-Probe": "1",
        "DNT": "1",
    }

    # 1. Check baipiaoji.com/api/submit?config=1
    try:
        req = urllib.request.Request(
            "https://baipiaoji.com/api/submit?config=1",
            headers=probe_headers,
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            cfg = json.loads(resp.read().decode("utf-8"))
            if not str(cfg.get("turnstile_site_key") or "").strip():
                add("P1", "CONFIG_DRIFT_TURNSTILE_UNSET", "baipiaoji.com", "/api/submit?config=1 reports empty turnstile_site_key in production")
            if not str(cfg.get("fast_track_checkout_url") or "").strip():
                add("P1", "CONFIG_DRIFT_CREEM_FASTTRACK_UNSET", "baipiaoji.com", "/api/submit?config=1 reports empty fast_track_checkout_url in production")
    except Exception as exc:
        add("P1", "LIVE_CONFIG_PROBE_ERROR", "baipiaoji.com", f"Failed probing /api/submit?config=1: {exc}")

    # 2. Check baipiaoji.com/submit returns X-Robots-Tag: noindex, nofollow
    try:
        req = urllib.request.Request(
            "https://baipiaoji.com/submit?ci_audit=1",
            method="HEAD",
            headers=probe_headers,
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            xrobots = resp.headers.get("X-Robots-Tag", "")
            if "noindex" not in xrobots.lower():
                add("P0", "SUBMIT_MISSING_XROBOTS_NOINDEX", "baipiaoji.com", f"/submit HEAD missing X-Robots-Tag: noindex (got `{xrobots}`)")
    except Exception as exc:
        add("P1", "LIVE_SUBMIT_HEAD_ERROR", "baipiaoji.com", f"Failed probing /submit HEAD: {exc}")

    return issues


def run_browser_probe(
    targets: list[dict[str, Any]],
    screenshots_dir: str | None = None,
) -> dict[str, Any]:
    if not targets:
        return {
            "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "viewports_tested": [],
            "total_checks": 0,
            "counts": {"p0_critical": 0, "p1_high": 0, "p2_medium": 0},
            "issues": [],
            "results": [],
            "probe_status": "skipped_no_targets",
        }
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        json.dump({"targets": targets}, tf)
        cfg_path = tf.name
    out_path = cfg_path + ".out.json"
    cmd = ["node", str(PROBE_SCRIPT), "--config", cfg_path, "--out", out_path]
    if screenshots_dir:
        cmd.extend(["--screenshots", screenshots_dir])
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=240, check=False)
        if proc.returncode != 0:
            return {
                "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "viewports_tested": [],
                "total_checks": 0,
                "counts": {"p0_critical": 0, "p1_high": 1, "p2_medium": 0},
                "issues": [{
                    "severity": "P1",
                    "code": "BROWSER_PROBE_UNAVAILABLE",
                    "site": "fleet",
                    "pageId": "probe",
                    "viewport": "all",
                    "summary": f"Playwright browser probe exited {proc.returncode}: {(proc.stderr or proc.stdout).strip()[:240]}",
                    "detail": None,
                }],
                "results": [],
                "probe_status": "error",
            }
        data = json.loads(Path(out_path).read_text(encoding="utf-8"))
        data["probe_status"] = "ok"
        return data
    finally:
        for p in (cfg_path, out_path):
            try:
                os.unlink(p)
            except OSError:
                pass


def render_markdown(report: dict[str, Any]) -> str:
    c = report["counts"]
    lines = [
        "# OPC Multi-Viewport Customer UX & Config-Drift Audit",
        "",
        f"- **Generated (UTC)**: `{report['generated_at']}`",
        f"- **Mode**: `{report['mode']}` | **Browser Probe**: `{report['probe_status']}`",
        f"- **Viewports**: {', '.join(report.get('viewports_tested') or ['static-only'])}",
        f"- **Summary**: `P0={c['p0_critical']}`, `P1={c['p1_high']}`, `P2={c['p2_medium']}` across `{report['total_checks']}` rendered viewport checks",
        "",
        "## Detected Defects (Prioritized)",
        "",
    ]
    issues = report.get("issues") or []
    if not issues:
        lines.append("- None — all audited Web (`1440px`), Mobile (`375px`), and App WebView (`360px`) views + static/live configs passed cleanly.")
    else:
        for idx, it in enumerate(issues, 1):
            lines.append(
                f"{idx}. **[{it['severity']}] `{it['code']}`** (`{it['site']}` · `{it['pageId']}` · `{it['viewport']}`): {it['summary']}"
            )
    lines.extend(["", "## Viewport Telemetry Matrix", "", "| Site | Page | Viewport | Overflow | Header H | <16px Inputs | Tap<42px | GA4 Leak | Solid Money/Int | Status |", "|---|---|---|---:|---:|---:|---:|---:|---|---|"])
    for r in report.get("results") or []:
        m = r.get("metrics") or {}
        solid = f"{m.get('monetizedSolidButtons', '-')}/{m.get('internalSolidButtons', '-')}"
        status = "PASS" if not r.get("issues") else ", ".join(f"{i['severity']}:{i['code']}" for i in r["issues"])
        lines.append(
            f"| `{r['site']}` | `{r['pageId']}` | `{r['viewport']}` | {m.get('overflowPx', '-')}px | {m.get('headerHeightPx', '-')}px | {len(m.get('iosZoomInputs') or [])} | {m.get('undersizedTargetsCount', '-')} | {r.get('ga4RequestsCount', 0)} | {solid} | {status} |"
        )
    lines.append("")
    return "\n".join(lines)


def load_cached_ci_report(path: Path) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """Read the CI-generated live Chromium UX report committed by GitHub Actions."""
    issues: list[dict[str, Any]] = []
    if not path.exists():
        issues.append({
            "severity": "P1",
            "code": "CI_UX_ARTIFACT_MISSING",
            "site": "fleet",
            "pageId": "ci_artifact",
            "viewport": "all",
            "summary": f"CI-generated {path.name} missing; trigger opc-moss-watchdog.yml on GitHub Actions.",
            "detail": None,
        })
        return None, issues
    try:
        cached = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        issues.append({
            "severity": "P1",
            "code": "CI_UX_ARTIFACT_INVALID",
            "site": "fleet",
            "pageId": "ci_artifact",
            "viewport": "all",
            "summary": f"Failed parsing {path.name}: {exc}",
            "detail": None,
        })
        return None, issues
    gen_raw = str(cached.get("generated_at") or "").replace("Z", "+00:00")
    try:
        gen_dt = datetime.fromisoformat(gen_raw)
        age_hours = (datetime.now(timezone.utc) - gen_dt).total_seconds() / 3600.0
        if age_hours > 36.0:
            issues.append({
                "severity": "P1",
                "code": "CI_UX_ARTIFACT_STALE",
                "site": "fleet",
                "pageId": "ci_artifact",
                "viewport": "all",
                "summary": f"CI live UX report is {age_hours:.1f}h old (>36h); check opc-moss-watchdog.yml.",
                "detail": None,
            })
    except Exception:
        pass
    return cached, issues


def run_selftest() -> int:
    assert PROBE_SCRIPT.exists(), "opc_customer_ux_probe.mjs must exist"
    chk = subprocess.run(["node", "--check", str(PROBE_SCRIPT)], capture_output=True, text=True)
    assert chk.returncode == 0, f"node --check failed: {chk.stderr}"
    static_issues = check_static_config_and_code_hygiene(REPO_ROOT)
    p0 = [i for i in static_issues if i["severity"] == "P0"]
    assert not p0, f"Static hygiene P0 failure in repo: {p0}"
    sample_md = render_markdown({
        "generated_at": "2026-12-19T00:00:00Z",
        "mode": "selftest",
        "probe_status": "ok",
        "viewports_tested": ["desktop_web (1440x900)", "mobile_web (375x812)", "app_webview_360 (360x740)"],
        "total_checks": 0,
        "counts": {"p0_critical": 0, "p1_high": 0, "p2_medium": 0},
        "issues": [],
        "results": [],
    })
    assert "OPC Multi-Viewport Customer UX" in sample_md
    cached, _ = load_cached_ci_report(DEFAULT_JSON_OUT)
    assert cached is None or isinstance(cached, dict)
    print("PASS opc_customer_ux_audit selftest (probe syntax, static hygiene, ci-read loader, markdown renderer)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Multi-viewport Web + Mobile + App-WebView Customer UX Auditor")
    ap.add_argument("--mode", choices=["local", "live", "static", "ci-read"], default="local")
    ap.add_argument("--siteready-url", default=None, help="Optional URL for local or live SiteReady AI server")
    ap.add_argument("--screenshots", default=None, help="Optional directory to save first-screen viewport screenshots")
    ap.add_argument("--write", action="store_true", help="Write data/opc-customer-ux-audit.json & docs/opc-customer-ux-review.md")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--fail-on-p0", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        return run_selftest()

    static_issues = check_static_config_and_code_hygiene(REPO_ROOT)

    if args.mode == "ci-read":
        cached, cache_issues = load_cached_ci_report(DEFAULT_JSON_OUT)
        cached_issues = [i for i in ((cached or {}).get("issues") or []) if i.get("pageId") != "static_hygiene"]
        all_issues = static_issues + cache_issues + cached_issues
        p0 = sum(1 for i in all_issues if i.get("severity") == "P0")
        p1 = sum(1 for i in all_issues if i.get("severity") == "P1")
        p2 = sum(1 for i in all_issues if i.get("severity") == "P2")
        checks = int((cached or {}).get("total_checks") or 0)
        ci_gen = (cached or {}).get("generated_at", "missing")
        ci_status = (cached or {}).get("probe_status", "missing")
        print(
            f"OPC Customer UX Audit (ci-read): "
            f"P0={p0} P1={p1} P2={p2} checks={checks} ci_status={ci_status} ci_generated_at={ci_gen}"
        )
        for it in all_issues[:20]:
            print(f"  [{it['severity']}] {it['code']} ({it['site']}/{it['pageId']}@{it['viewport']}): {it['summary']}")
        if args.fail_on_p0 and p0 > 0:
            return 1
        return 0

    live_cfg_issues = check_live_config_drift() if args.mode == "live" else []

    if args.mode == "static":
        probe_data = {
            "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "viewports_tested": [],
            "total_checks": 0,
            "issues": [],
            "results": [],
            "probe_status": "static_only",
        }
    else:
        targets = build_targets(args.mode, args.siteready_url)
        probe_data = run_browser_probe(targets, screenshots_dir=args.screenshots)

    all_issues = static_issues + live_cfg_issues + (probe_data.get("issues") or [])
    report = {
        "schema_version": 1,
        "generated_at": probe_data.get("generated_at") or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "mode": args.mode,
        "probe_status": probe_data.get("probe_status", "unknown"),
        "viewports_tested": probe_data.get("viewports_tested") or [],
        "total_checks": int(probe_data.get("total_checks") or 0),
        "counts": {
            "p0_critical": sum(1 for i in all_issues if i["severity"] == "P0"),
            "p1_high": sum(1 for i in all_issues if i["severity"] == "P1"),
            "p2_medium": sum(1 for i in all_issues if i["severity"] == "P2"),
        },
        "issues": all_issues,
        "results": probe_data.get("results") or [],
    }

    if args.write:
        # Guard: never clobber a healthy CI live Chromium report with a headless sandbox error
        should_write = True
        if report["probe_status"] == "error" and DEFAULT_JSON_OUT.exists():
            try:
                prev = json.loads(DEFAULT_JSON_OUT.read_text(encoding="utf-8"))
                if prev.get("probe_status") == "ok" and int(prev.get("total_checks") or 0) > 0:
                    should_write = False
                    print("Notice: preserved existing healthy CI Chromium report instead of overwriting with probe error.")
            except Exception:
                pass
        if should_write:
            DEFAULT_JSON_OUT.parent.mkdir(parents=True, exist_ok=True)
            DEFAULT_MD_OUT.parent.mkdir(parents=True, exist_ok=True)
            DEFAULT_JSON_OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            DEFAULT_MD_OUT.write_text(render_markdown(report), encoding="utf-8")

    print(
        f"OPC Customer UX Audit ({args.mode}): "
        f"P0={report['counts']['p0_critical']} P1={report['counts']['p1_high']} P2={report['counts']['p2_medium']} "
        f"checks={report['total_checks']} status={report['probe_status']}"
    )
    for it in all_issues[:20]:
        print(f"  [{it['severity']}] {it['code']} ({it['site']}/{it['pageId']}@{it['viewport']}): {it['summary']}")

    if args.fail_on_p0 and report["counts"]["p0_critical"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
