#!/usr/bin/env python3
"""舰队外链监测:谁真的在链我们,以及我们的链接进了哪些列表(revived 2026-12-22)。

两半:
  A. 挣到的外链(第一方) —— 仅统计 5 活跃营收引擎 + 1 权威中枢 (`ACTIVE_SITE_HOSTS`),
     彻底剔除 25 个冻结子站 (`FROZEN_SITES`), 过滤 IPv4/localhost/.pages.dev/.workers.dev 等噪音域。
     `siteready.agiscorecard.com` 采用无 Cookie Consent Mode v2 (无 `/api/pulse` 端点),
     诚实记录 `domains: 0, visits: 0, referrers: {}, source: "cookieless_d1_edge_no_pulse_endpoint"`,
     绝不编造数字。
  B. 目标清单核对 —— 读取 `tools/fleet/backlink_targets.json` 并映射 `docs/awesome-list-pr-packs/*.md`
     人工复核包。严格只读,机器永不自动提 PR/发帖;404 目标 `ComposioHQ/awesome-claude-skills`
     永久保留在 `unverified` 中,绝不伪造 `present: true`。

用法: python3 tools/fleet/backlinks.py [--selftest] [--force] [--from-local]
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ai_referrals import ENDPOINTS  # noqa: E402  端点表只维护一份
from endpoint_cache import fetch_url  # noqa: E402  同一 run 内每个端点只出网一次(D1 读预算)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "data", "fleet-backlinks.json")
TRAFFIC_SOURCES = os.path.join(ROOT, "data", "fleet-traffic-sources.json")
TARGETS = os.path.join(ROOT, "tools", "fleet", "backlink_targets.json")
PR_PACK_DIR = os.path.join(ROOT, "docs", "awesome-list-pr-packs")
UA = "FleetAnalyticsProbe/1.0 fleet-heartbeat/backlinks (+https://github.com/f-tiger/agi-site)"

# Active 5 revenue engines + 1 authority feeder ONLY (0h on frozen subsites).
ACTIVE_SITE_HOSTS: dict[str, str] = {
    "agiscorecard": "agiscorecard.com",
    "baipiaoji": "baipiaoji.com",
    "getecoback": "getecoback.com",
    "thedollscout": "thedollscout.com",
    "buysomething": "source.agiscorecard.com",
    "siteready": "siteready-eu.com",
}

FROZEN_SITES: frozenset[str] = frozenset({
    "goldrush",
    "gridlings",
    "gamesledger",
    "after35",
    "learn",
    "fanzha",
    "firstjob",
    "codeword",
    "powerbill",
    "web3-studio",
    "venture-lab",
    "localebatch",
    "agent-delivery-lab",
})

ACTIVE_ENDPOINTS: dict[str, str] = {
    site: url
    for site, url in ENDPOINTS.items()
    if site in ACTIVE_SITE_HOSTS and site not in FROZEN_SITES
}

# 词边界 + 可选子域:`siteready-eu.com` / `source.agiscorecard.com` / `siteready.agiscorecard.com` 命中,
# `notagiscorecard.com` 等蹭名域不命中。
FLEET_RE = re.compile(
    r"(?<![\w-])(?:[\w-]+\.)*(?:agiscorecard|baipiaoji|getecoback|thedollscout|siteready-eu)\.com",
    re.I,
)

_IPV4_RE = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?\Z")
_HOST_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+\Z")
_TLD_RE = re.compile(r"^(?:[a-z]{2,63}|xn--[a-z0-9-]{2,59})\Z")
_EMAIL_OR_SECRET_RE = re.compile(r"@|sk_(?:live|test)_|re_[A-Za-z0-9]{16,}|ghp_|creem_(?:live|test)_", re.I)
_PRIVATE_SUFFIXES = (".local", ".localhost", ".internal", ".pages.dev", ".workers.dev", ".test", ".invalid")

PR_PACK_BY_REPO: dict[str, str] = {
    "awesomedata/awesome-public-datasets": "docs/awesome-list-pr-packs/awesomedata-awesome-public-datasets.md",
    "punkpeye/awesome-mcp-servers": "docs/awesome-list-pr-packs/punkpeye-awesome-mcp-servers.md",
    "wong2/awesome-mcp-servers": "docs/awesome-list-pr-packs/wong2-awesome-mcp-servers.md",
    "Hannibal046/Awesome-LLM": "docs/awesome-list-pr-packs/hannibal046-awesome-llm.md",
    "steven2358/awesome-generative-ai": "docs/awesome-list-pr-packs/steven2358-awesome-generative-ai.md",
    "mahseema/awesome-ai-tools": "docs/awesome-list-pr-packs/mahseema-awesome-ai-tools.md",
}


def fetch(url: str, timeout: int = 15):
    return fetch_url(url, timeout=timeout, ua=UA, accept="*/*")


def filter_public_referrers(raw_map: dict | None) -> dict[str, int]:
    """Keep only valid public referring hostnames with positive integer visit counts."""
    cleaned: dict[str, int] = {}
    if not isinstance(raw_map, dict):
        return cleaned
    for raw_host, raw_count in raw_map.items():
        raw_stripped = str(raw_host or "").strip()
        if not raw_stripped or not raw_stripped.isascii():
            continue
        host = raw_stripped.lower().removesuffix(".")
        if not host or "." not in host or len(host) > 253 or any(ch.isspace() for ch in host):
            continue
        if host == "localhost" or _IPV4_RE.match(host) or ":" in host:
            continue
        if any(host.endswith(sfx) for sfx in _PRIVATE_SUFFIXES):
            continue
        if _EMAIL_OR_SECRET_RE.search(host):
            continue
        if not _HOST_RE.match(host):
            continue
        labels = host.split(".")
        if any(len(lbl) > 63 for lbl in labels) or not _TLD_RE.match(labels[-1]):
            continue
        if isinstance(raw_count, (bool, float)):
            continue
        if isinstance(raw_count, int):
            count = raw_count
        elif isinstance(raw_count, str):
            stripped = raw_count.strip()
            if not (stripped and stripped.isascii() and stripped.isdigit()):
                continue
            try:
                count = int(stripped)
            except (TypeError, ValueError, OverflowError):
                continue
        else:
            continue
        if count <= 0:
            continue
        cleaned[host] = cleaned.get(host, 0) + count
    return dict(sorted(cleaned.items(), key=lambda kv: (-kv[1], kv[0]))[:12])


def load_local_traffic_sources(path: str = TRAFFIC_SOURCES) -> dict[str, dict[str, int]]:
    """Load verified 28d by_other referrer counts from data/fleet-traffic-sources.json."""
    by_site: dict[str, dict[str, int]] = {}
    if not os.path.isfile(path):
        return by_site
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except Exception:
        return by_site
    if not isinstance(doc, dict):
        return by_site
    sites_list = doc.get("sites")
    if not isinstance(sites_list, list):
        return by_site
    for entry in sites_list:
        if not isinstance(entry, dict):
            continue
        site = str(entry.get("site") or "").strip()
        if site not in ACTIVE_SITE_HOSTS or site in FROZEN_SITES:
            continue
        by_site[site] = filter_public_referrers(entry.get("by_other"))
    return by_site


def _siteready_row() -> dict:
    return {
        "site": "siteready",
        "host": ACTIVE_SITE_HOSTS["siteready"],
        "referrers": {},
        "domains": 0,
        "visits": 0,
        "source": "cookieless_d1_edge_no_pulse_endpoint",
    }


def earned(from_local: bool = False) -> tuple[list[dict], list[str]]:
    """Active 6-host earned backlinks (zero frozen subsites; honest cookieless siteready)."""
    rows: list[dict] = []
    errs: list[str] = []
    local_map = load_local_traffic_sources()

    if from_local:
        for site in ("agiscorecard", "baipiaoji", "buysomething", "thedollscout", "getecoback"):
            refs = local_map.get(site, {})
            rows.append({
                "site": site,
                "host": ACTIVE_SITE_HOSTS[site],
                "referrers": refs,
                "domains": len(refs),
                "visits": sum(refs.values()),
                "source": "local_fleet_traffic_sources",
            })
        rows.append(_siteready_row())
        return rows, errs

    for site, url in ACTIVE_ENDPOINTS.items():
        try:
            _, body = fetch(url, timeout=15)
            d = json.loads(body)
            if not d.get("ok"):
                raise ValueError(d.get("error") or d.get("code") or "not ok")
            if site == "baipiaoji":
                import traffic_sources as ts
                pairs = [(r.get("ref"), r.get("n")) for r in (d.get("referrers") or [])]
                _, _, _, raw_other = ts.classify_hosts(pairs, ts.SELF_HOST[site])
            else:
                raw_other = d.get("by_other")
                if raw_other is None:
                    raise ValueError("no by_other field in pulse payload")
            refs = filter_public_referrers(raw_other)
            rows.append({
                "site": site,
                "host": ACTIVE_SITE_HOSTS[site],
                "referrers": refs,
                "domains": len(refs),
                "visits": sum(refs.values()),
                "source": "live_pulse_endpoint",
            })
        except Exception as e:
            if site in local_map:
                refs = local_map[site]
                rows.append({
                    "site": site,
                    "host": ACTIVE_SITE_HOSTS[site],
                    "referrers": refs,
                    "domains": len(refs),
                    "visits": sum(refs.values()),
                    "source": "fallback_local_fleet_traffic_sources",
                })
            else:
                errs.append(f"{site}: {str(e)[:110]}")

    rows.append(_siteready_row())
    return rows, errs


def check_targets(from_local: bool = False) -> tuple[list[dict], list[dict]]:
    with open(TARGETS, encoding="utf-8") as f:
        cfg = json.load(f)
    out: list[dict] = []
    for t in cfg["targets"]:
        rec = {k: t[k] for k in ("repo", "section", "site", "fit", "status")}
        pr_pack = PR_PACK_BY_REPO.get(t["repo"], "")
        rec["pr_pack"] = pr_pack if (pr_pack and os.path.isfile(os.path.join(ROOT, pr_pack))) else ""
        if from_local:
            rec["http"] = None
            rec["present"] = False
            rec["bytes"] = 0
            rec["checked_via"] = "offline_pr_pack_inventory"
        else:
            url = f"https://raw.githubusercontent.com/{t['repo']}/{t['branch']}/{t['file']}"
            try:
                code, body = fetch(url, timeout=20)
                rec["http"] = code
                rec["present"] = bool(FLEET_RE.search(body))
                rec["bytes"] = len(body)
                rec["checked_via"] = "live_github_raw"
            except Exception as e:
                rec["http"] = None
                rec["present"] = False
                rec["bytes"] = 0
                rec["checked_via"] = "offline_fallback_on_network_error"
                rec["error"] = str(e)[:90]
        out.append(rec)
    return out, cfg.get("unverified", [])


def inspect_viral_artifacts() -> dict:
    """Verify on-disk viral embeddable artifacts (b_c > 0) across active engines."""
    checks = {
        "f0_badges": [
            "sites/agiscorecard/badge/agi-2027.svg",
            "sites/agiscorecard/badge/scorecard.svg",
            "sites/agiscorecard/badge/thesis-tracker.svg",
            "sites/agiscorecard/widget.html",
        ],
        "e5_badge_verifier": [
            "sites/baipiaoji/assets/featured-badge.svg",
            "sites/baipiaoji/functions/api/verify-badge.js",
        ],
        "e4_tradetwin_widget": [
            "sites/buysomething/site/embed/tradetwin-widget.js",
        ],
        "e1_embed_widgets": [
            "sites/getecoback/site/widgets/btu.html",
            "sites/getecoback/site/widgets/fenster-kondenswasser.html",
            "sites/getecoback/site/widgets/keller-entfeuchter.html",
            "sites/getecoback/site/widgets/stromkosten.html",
            "sites/getecoback/site/widgets/taupunkt.html",
            "sites/getecoback/site/widgets/ventil-adapter.html",
            "sites/getecoback/site/widgets/waesche-kosten.html",
        ],
        "awesome_list_pr_packs": sorted(PR_PACK_BY_REPO.values()),
    }
    summary = {}
    for group, paths in checks.items():
        present = [p for p in paths if os.path.isfile(os.path.join(ROOT, p))]
        summary[group] = {"present": len(present), "expected": len(paths), "complete": len(present) == len(paths)}
    return summary


def build_snapshot(from_local: bool = False, last_path: str = OUT) -> tuple[dict, list[str], list[str]]:
    last_doc = load_last(last_path)
    raw_prev_targets = last_doc.get("targets") if isinstance(last_doc, dict) else None
    prev: dict[str, dict] = {}
    if isinstance(raw_prev_targets, list):
        for t in raw_prev_targets:
            if isinstance(t, dict) and isinstance(t.get("repo"), str) and t.get("repo"):
                prev[t["repo"]] = t
    rows, errs = earned(from_local=from_local)
    targets, unverified = check_targets(from_local=from_local)
    lost = [
        t["repo"]
        for t in targets
        if t.get("present") is False and prev.get(t["repo"], {}).get("present") is True
    ]
    snap = {
        "generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "note": (
            "earned = active 6-host by_other public referrers (zero frozen subsites; siteready cookieless D1 edge); "
            "targets = read-only awesome-list PR pack inventory (machine never auto-submits PRs)"
        ),
        "active_hosts": [
            "agiscorecard.com",
            "getecoback.com",
            "siteready-eu.com",
            "thedollscout.com",
            "source.agiscorecard.com",
            "baipiaoji.com",
        ],
        "errors": errs,
        "earned": rows,
        "targets": targets,
        "unverified": unverified,
        "viral_artifacts": inspect_viral_artifacts(),
    }
    return snap, lost, errs


def load_last(path: str = OUT) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
        return doc if isinstance(doc, dict) else {}
    except Exception:
        return {}


def selftest() -> int:
    ok = True
    with open(TARGETS, encoding="utf-8") as f:
        targets_cfg = json.load(f)

    cleaned_refs = filter_public_referrers({
        "agenticprint.org": 21,
        "127.0.0.1": 5,
        "114.114.114.114": 2,
        "localhost": 3,
        "preview.pages.dev": 4,
        "test.workers.dev": 1,
        "foo@bar.com": 1,
        "glama.ai": 3,
    })
    edge_inf_nan = filter_public_referrers({
        "inf.example.com": float("inf"),
        "neginf.example.com": float("-inf"),
        "nan.example.com": float("nan"),
        "ok.example.org": "7",
    })
    edge_bool_float = filter_public_referrers({
        "bool-true.example.com": True,
        "bool-false.example.com": False,
        "float-trunc.example.com": 2.9,
        "float-whole.example.com": 2.0,
        "valid.example.com": 4,
    })
    edge_short_ipv4 = filter_public_referrers({
        "127.1": 5,
        "0x7f.0.0.1": 5,
        "0177.0.0.1": 3,
        "foo.123": 2,
        "idn.xn--p1ai": 6,
    })
    edge_case_dups = filter_public_referrers({
        "Example.COM": 10,
        "example.com": 2,
    })
    edge_newline_inject = filter_public_referrers({
        "foo.local\n.": 5,
        "example.com\n.": 3,
        "example.com .": 2,
        "  Example.ORG.  ": 2,
    })
    edge_trailing_dot_newline = filter_public_referrers({
        "example.com.\n": 4,
    })
    edge_multi_dot = filter_public_referrers({
        "example.com...": 5,
        "example.com..": 3,
    })
    edge_kelvin_homoglyph = filter_public_referrers({
        "example.\u212aom": 5,
    })
    corrupted_last_ok = True
    with tempfile.TemporaryDirectory() as td_last:
        for idx, payload in enumerate((
            "[]",
            "123",
            '{"targets": "bad"}',
            json.dumps({
                "targets": [
                    123,
                    None,
                    {},
                    {"repo": ["bad"], "present": True},
                    {"repo": "punkpeye/awesome-mcp-servers", "present": True},
                ]
            }),
        )):
            p_last = os.path.join(td_last, f"last_{idx}.json")
            with open(p_last, "w", encoding="utf-8") as fh:
                fh.write(payload)
            loaded = load_last(p_last)
            if not isinstance(loaded, dict):
                corrupted_last_ok = False
            _, lost_c, _ = build_snapshot(from_local=True, last_path=p_last)
            if idx == 3 and "punkpeye/awesome-mcp-servers" not in lost_c:
                corrupted_last_ok = False
    snap, _, _ = build_snapshot(from_local=True)
    snap_json = json.dumps(snap, ensure_ascii=False)
    earned_sites = {r["site"] for r in snap["earned"]}
    frozen_in_errors = any(
        any(e.startswith(f"{fr}:") for fr in FROZEN_SITES)
        for e in snap["errors"]
    )
    frozen_in_earned = bool(earned_sites & FROZEN_SITES)

    cases = [
        ("舰队域名能被认出", bool(FLEET_RE.search("see https://agiscorecard.com/data.json for the dataset"))),
        ("子域也算 (play/siteready/source)", all(
            bool(FLEET_RE.search(h))
            for h in ("play.agiscorecard.com", "siteready.agiscorecard.com", "source.agiscorecard.com")
        )),
        ("蹭名字的域不算", not FLEET_RE.search("https://notagiscorecard.com/x")),
        ("同名但不同 TLD 不算", not FLEET_RE.search("agiscorecard.net")),
        ("路径里带站名但域不同,不算", not FLEET_RE.search("https://example.com/agiscorecard-clone")),
        ("无关文本不命中", not FLEET_RE.search("awesome list of public datasets")),
        ("目标清单可解析且都带 fit", all(t.get("fit") and t.get("site") for t in targets_cfg["targets"])),
        ("404 的目标不在 targets 里", all("ComposioHQ" not in t["repo"] for t in targets_cfg["targets"])),
        ("ACTIVE_ENDPOINTS 不含任何冻结子站", not (set(ACTIVE_ENDPOINTS.keys()) & FROZEN_SITES)),
        ("filter_public_referrers 剔除 IPv4/localhost/pages.dev/PII 并保留真实域",
         cleaned_refs == {"agenticprint.org": 21, "glama.ai": 3}),
        ("filter_public_referrers 拒绝 inf/nan 不崩溃并接受纯整数字符串",
         edge_inf_nan == {"ok.example.org": 7}),
        ("filter_public_referrers 拒绝 bool(True) 与 float(2.9)",
         edge_bool_float == {"valid.example.com": 4}),
        ("filter_public_referrers 拒绝短格式/十六进制/八进制 IPv4 (127.1, 0x7f.0.0.1) 并接受合法 punycode TLD",
         edge_short_ipv4 == {"idn.xn--p1ai": 6}),
        ("filter_public_referrers 大小写重复域累加而非覆盖",
         edge_case_dups == {"example.com": 12}),
        ("filter_public_referrers 严格 \\Z 拒绝内嵌换行/空白注入 (foo.local\\n., example.com\\n., example.com .)",
         edge_newline_inject == {"example.org": 2}),
        ("filter_public_referrers 接受合法尾点+换行 (example.com.\\n)",
         edge_trailing_dot_newline == {"example.com": 4}),
        ("filter_public_referrers 严格拒绝多尾点 (example.com..., example.com..)",
         edge_multi_dot == {}),
        ("filter_public_referrers 大小写折叠前拒绝非 ASCII 同形异义符 (Kelvin \\u212a)",
         edge_kelvin_homoglyph == {}),
        ("load_last 与 build_snapshot 对损坏 JSON 根与非 dict targets 优雅降级",
         corrupted_last_ok),
        ("离线快照 generated >= 2026-12-22 且覆盖准确 6 活跃站",
         snap["generated"] >= "2026-12-22" and earned_sites == set(ACTIVE_SITE_HOSTS.keys())),
        ("离线快照 errors 与 earned 零冻结子站", not frozen_in_errors and not frozen_in_earned),
        ("离线快照 targets 不伪造 present=true 且 ComposioHQ 仅在 unverified",
         len(snap["targets"]) == 6
         and all(t["present"] is False for t in snap["targets"])
         and any("ComposioHQ" in u.get("repo", "") for u in snap["unverified"])),
        ("离线快照零 PII/密钥泄露", not _EMAIL_OR_SECRET_RE.search(snap_json)),
    ]
    for label, cond in cases:
        print(("ok   " if cond else "FAIL ") + label)
        ok = ok and bool(cond)
    print("selftest:", "ok" if ok else "FAILED")
    return 0 if ok else 1


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if "--force" not in argv and dt.date.today().weekday() != 0:
        print("backlinks: 只在周一取数(搭 heartbeat,不新增 cron);今日跳过,沿用上次快照")
        return 0
    from_local = "--from-local" in argv
    snap, lost, errs = build_snapshot(from_local=from_local)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, indent=1)
        f.write("\n")

    rows = snap["earned"]
    targets = snap["targets"]
    unverified = snap["unverified"]
    print("== 挣到的外链(活跃 6 站, 28 天窗, 已过滤 IP/本地噪音)==")
    for r in sorted(rows, key=lambda x: -x["visits"]):
        top = ", ".join(f"{h} {n}" for h, n in list(r["referrers"].items())[:3]) or "—"
        print(f"  {r['site']:<13} {r['domains']:>3} 个域 / {r['visits']:>4} 次访问   [{r['source']}]  {top}")
    print("\n== 目标清单(只读核对;机器永不自动提 PR)==")
    for t in targets:
        mark = "✅ 已在" if t.get("present") else ("❓ 取不到" if t.get("present") is None else "⬜ 未进")
        print(f"  {mark}  {t['repo']:<38} [{t['status']}] ← {t['site']}")
    if unverified:
        print("  未核实(不当成现存目标):" + ", ".join(u["repo"] for u in unverified))
    if lost:
        print("::warning::外链掉了 —— 这些目标上次还在、这次没了: " + ", ".join(lost))
    if errs:
        print("::warning::外链读数不全: " + " | ".join(errs))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
