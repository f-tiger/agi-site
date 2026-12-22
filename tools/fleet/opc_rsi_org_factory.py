#!/usr/bin/env python3
"""V33.1 Lean Elastic Company-Agent Factory & Daily Cash-Surgery DAG Compiler.

Pure Python 3.12 standard library. Zero external APIs, zero customer PII.
Manages dynamic creation, domain-skill compilation, 14-day zero-lift hibernation,
and Antigravity native `define_subagent` / `invoke_subagent` orchestration payloads
with an anti-bureaucracy ceiling (`max_active_subagents_per_cycle <= 3`).

Outputs (when invoked with --write):
  - data/rsi-company/org-registry.json       (updated company-level agent genomes)
  - data/rsi-company/daily-execution-dag.json (ready-to-invoke subagent roster & SurgerySpec)
  - docs/opc-rsi-active-surgery.md           (actionable daily 1cm cash surgery brief)

Usage:
  python3 tools/fleet/opc_rsi_org_factory.py --selftest
  python3 tools/fleet/opc_rsi_org_factory.py --sync-org [--write]
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import os
from pathlib import Path
import re
import sys
from typing import Any, Sequence

THIS_DIR = Path(__file__).resolve().parent
ROOT = THIS_DIR.parents[1]
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from opc_casebook import PII_OR_SECRET_PAT  # noqa: E402

ORG_PATH = ROOT / "data" / "rsi-company" / "org-registry.json"
PAIN_PATH = ROOT / "data" / "rsi-company" / "pain-ledger.json"
DAG_OUT_PATH = ROOT / "data" / "rsi-company" / "daily-execution-dag.json"
SURGERY_MD_PATH = ROOT / "docs" / "opc-rsi-active-surgery.md"

VALID_AGENT_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,46}$")


def _read_json(path: Path, default: Any = None) -> Any:
    if default is None:
        default = {}
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _write_text_atomic(path: Path, text: str, label: str) -> None:
    m = PII_OR_SECRET_PAT.search(text)
    if m:
        raise ValueError(f"Zero-PII guard blocked {label} near {m.group(0)[:18]!r}")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def prune_stale_specialists(org: dict[str, Any], *, max_zero_lift_cycles: int = 14) -> tuple[dict[str, Any], list[str]]:
    """Auto-hibernates non-core specialists that ran >=14 cycles with $0 L1 and <=0 L2 lift."""
    updated = copy.deepcopy(org)
    hibernated: list[str] = []
    for ag in updated.get("agents") or []:
        if not isinstance(ag, dict) or ag.get("core_permanent"):
            continue
        if ag.get("lifecycle_state") != "ACTIVE":
            continue
        perf = ag.get("performance") or {}
        cycles = int(perf.get("cycles_run") or 0)
        l1 = float(perf.get("attributed_l1_usd") or 0.0)
        l2 = int(perf.get("attributed_l2_delta") or 0)
        if cycles >= max_zero_lift_cycles and l1 <= 0.0 and l2 <= 0:
            ag["lifecycle_state"] = "HIBERNATED"
            hibernated.append(str(ag.get("agent_id")))
    return updated, hibernated


def ensure_specialist_for_pain(org: dict[str, Any], pain: dict[str, Any]) -> tuple[dict[str, Any], str]:
    """Finds or dynamically spawns a domain-specialized company agent for a high-EV pain battle."""
    updated = copy.deepcopy(org)
    agents = updated.setdefault("agents", [])
    desired_id = str(pain.get("specialist_agent_id") or "").strip().lower()
    engine_id = str(pain.get("engine_id") or "E1_getecoback_de_au")

    for ag in agents:
        if isinstance(ag, dict) and ag.get("agent_id") == desired_id:
            if ag.get("lifecycle_state") == "HIBERNATED":
                ag["lifecycle_state"] = "ACTIVE"
                ag["genome_version"] = int(ag.get("genome_version") or 1) + 1
            return updated, desired_id

    for ag in agents:
        if (
            isinstance(ag, dict)
            and not ag.get("core_permanent")
            and ag.get("lifecycle_state") == "ACTIVE"
            and engine_id in (ag.get("target_engines") or [])
        ):
            return updated, str(ag["agent_id"])

    # Dynamically create a new domain specialist if under max_registered_specialists cap
    max_spec = int(updated.get("max_registered_specialists") or 8)
    active_specs = [a for a in agents if isinstance(a, dict) and not a.get("core_permanent") and a.get("lifecycle_state") == "ACTIVE"]
    if len(active_specs) >= max_spec and active_specs:
        return updated, str(active_specs[0]["agent_id"])

    slug = re.sub(r"[^a-z0-9-]+", "-", (desired_id or f"surgeon-{engine_id.lower()[:12]}")).strip("-")[:40]
    if not VALID_AGENT_NAME_RE.match(slug):
        slug = "surgeon-dynamic-cash"

    new_agent = {
        "agent_id": slug,
        "role_title": f"Dynamic Revenue Surgeon ({engine_id})",
        "department": "REVENUE_SURGERY",
        "core_permanent": False,
        "lifecycle_state": "ACTIVE",
        "genome_version": 1,
        "enable_write_tools": True,
        "enable_mcp_tools": False,
        "target_engines": [engine_id],
        "kpi_contract": f"Close {pain.get('pain_id')} with 100% verifier & GA4 coverage compliance.",
        "system_prompt": (
            f"You are {slug}, dynamically spawned by MOSS V33.1 RSI CEO to resolve high-EV commercial friction "
            f"on {engine_id}. Obey all 4 Immutable Red Lines in AGENTS.md, never touch frozen subsites or relax "
            f"test assertions, wire mandatory GA4 coverage.py checks, and deliver verified production code."
        ),
        "performance": {
            "cycles_run": 0,
            "ships_contributed": 0,
            "ci_first_pass_rate": 1.0,
            "attributed_l2_delta": 0,
            "attributed_l1_usd": 0.0,
        },
        "rollback_genome_snapshot": None,
    }
    agents.append(new_agent)
    return updated, slug


def compile_daily_execution_dag(
    *,
    org: dict[str, Any],
    pain_ledger: dict[str, Any],
    cro_audit: dict[str, Any],
    now_iso: str,
) -> tuple[dict[str, Any], dict[str, Any], str]:
    org_after, hibernated = prune_stale_specialists(org)
    ranked_pains = [p for p in (pain_ledger.get("ranked_pains") or []) if isinstance(p, dict)]
    selected_pains = ranked_pains[:2]

    selected_surgeon_ids: list[str] = []
    for p in selected_pains:
        org_after, sid = ensure_specialist_for_pain(org_after, p)
        if sid not in selected_surgeon_ids:
            selected_surgeon_ids.append(sid)

    max_per_cycle = min(3, int(org_after.get("max_active_subagents_per_cycle") or 3))
    # Reserve 1 slot for redteam-gatekeeper, up to (max_per_cycle - 1) slots for surgeons
    selected_surgeon_ids = selected_surgeon_ids[: max(1, max_per_cycle - 1)]

    agent_map = {str(a.get("agent_id")): a for a in (org_after.get("agents") or []) if isinstance(a, dict)}
    roster_ids = [*selected_surgeon_ids, "redteam-gatekeeper"]

    define_subagent_payloads: list[dict[str, Any]] = []
    for aid in roster_ids:
        ag = agent_map.get(aid)
        if not ag:
            continue
        define_subagent_payloads.append(
            {
                "name": ag["agent_id"],
                "description": f"{ag['role_title']} — {ag['kpi_contract']}",
                "system_prompt": ag["system_prompt"],
                "enable_write_tools": bool(ag.get("enable_write_tools")),
                "enable_mcp_tools": bool(ag.get("enable_mcp_tools")),
                "enable_subagent_tools": False,
            }
        )

    today_dt = dt.date.fromisoformat(now_iso[:10])
    due_14d = (today_dt + dt.timedelta(days=14)).isoformat()

    surgeries: list[dict[str, Any]] = []
    for p in selected_pains:
        sid = str(p.get("specialist_agent_id") or (selected_surgeon_ids[0] if selected_surgeon_ids else "surgeon-dynamic-cash"))
        if sid not in selected_surgeon_ids and selected_surgeon_ids:
            sid = selected_surgeon_ids[0]
        bet_id = f"v33-rsi-{str(p.get('pain_id') or 'bet').lower().replace('pain-', '')}-{due_14d[5:].replace('-', '')}"
        surgeries.append(
            {
                "pain_id": p.get("pain_id"),
                "cash_ev_score": p.get("cash_ev_score"),
                "engine_id": p.get("engine_id"),
                "assigned_subagent": sid,
                "title": p.get("title"),
                "attached_trafficked_hub": p.get("attached_trafficked_hub"),
                "expected_14d_human_exposures": p.get("expected_14d_human_exposures"),
                "solution_summary": p.get("solution_summary"),
                "target_files": p.get("target_files") or [],
                "verification_cmds": p.get("verification_cmds") or [],
                "invoke_subagent_spec": {
                    "TypeName": sid,
                    "Role": (agent_map.get(sid) or {}).get("role_title", "Domain Cash Surgeon"),
                    "Model": "inherit",
                    "Workspace": "inherit",
                },
                "falsifiable_14d_bet_template": {
                    "id": bet_id,
                    "due": due_14d,
                    "expected_14d_exposures": p.get("expected_14d_human_exposures"),
                    "win": "Solidify commercial gene into default playbook and compound parent hub traffic",
                    "lose": "Auto-rollback or hibernate failing pattern in data/rsi-company/rsi-memory.json",
                },
            }
        )

    org_after["updated_at"] = now_iso
    dag = {
        "schema_version": 1,
        "generated_at": now_iso,
        "max_active_subagents_per_cycle": max_per_cycle,
        "hibernated_stale_specialists": hibernated,
        "cro_p0_open": int(((cro_audit.get("counts") or {}).get("p0_critical")) or 0),
        "active_cycle_roster": roster_ids,
        "subagent_definitions": define_subagent_payloads,
        "surgeries": surgeries,
        "redteam_gate_spec": {
            "TypeName": "redteam-gatekeeper",
            "Role": "Red-Team Constitutional & Cash-Path Gatekeeper",
            "Model": "inherit",
            "Workspace": "inherit",
            "mandatory_checks": [
                "python3 tools/fleet/opc_moss_constitution.py --verify-diff origin/main --strict-moss-branch",
                "python3 tools/fleet/opc_eval_runner.py --mode ci",
            ],
        },
    }

    md = [
        "# MOSS V33.1 今日精锐特遣 Subagent 作战与 1cm 收银手术单",
        "",
        f"- **编译时间 (UTC)**：`{now_iso}`",
        f"- **本轮动态激活公司级 Subagents (`{len(roster_ids)}/{max_per_cycle}`)**：`{', '.join(roster_ids)}`",
        f"- **P0 CRO 紧急漏损数**：`{dag['cro_p0_open']}` | **本轮自动休眠低效工兵**：`{', '.join(hibernated) if hibernated else '无'}`",
        "",
    ]
    for idx, s in enumerate(surgeries, start=1):
        md.extend(
            [
                f"## 主刀战役 #{idx}：`{s['pain_id']}`（CashEV = `{s['cash_ev_score']}` · `{s['engine_id']}`）",
                f"- **主刀专精 Agent**：`{s['assigned_subagent']}`",
                f"- **挂载真实流量母体**：{s['attached_trafficked_hub']}（预估 14d 真人曝光 `>= {s['expected_14d_human_exposures']}`）",
                f"- **技术与收银手术方案**：{s['solution_summary']}",
                f"- **目标文件**：`{', '.join(s['target_files'])}`",
                f"- **必过验收命令**：`{' && '.join(s['verification_cmds'])}`",
                "",
            ]
        )
    return org_after, dag, "\n".join(md)


def selftest() -> int:
    sample_org = {
        "schema_version": 1,
        "max_active_subagents_per_cycle": 3,
        "max_registered_specialists": 5,
        "agents": [
            {
                "agent_id": "redteam-gatekeeper",
                "role_title": "Red-Team Veto Auditor",
                "core_permanent": True,
                "lifecycle_state": "ACTIVE",
                "enable_write_tools": False,
                "kpi_contract": "Veto vanity builds",
                "system_prompt": "Audit strictly.",
                "performance": {"cycles_run": 20, "attributed_l1_usd": 0.0, "attributed_l2_delta": 0},
            },
            {
                "agent_id": "surgeon-stale-bot",
                "role_title": "Stale Zero-Lift Specialist",
                "core_permanent": False,
                "lifecycle_state": "ACTIVE",
                "enable_write_tools": True,
                "target_engines": ["E5_baipiaoji"],
                "kpi_contract": "Test pruning",
                "system_prompt": "Stale specialist.",
                "performance": {"cycles_run": 14, "attributed_l1_usd": 0.0, "attributed_l2_delta": 0},
            },
        ],
    }
    sample_pains = {
        "ranked_pains": [
            {
                "pain_id": "PAIN-E4-001",
                "cash_ev_score": 89.5,
                "engine_id": "E4_buysomething_sourceradar",
                "specialist_agent_id": "surgeon-e4-dynamic",
                "title": "Modal 1-click Creem checkout",
                "attached_trafficked_hub": "https://source.agiscorecard.com/",
                "expected_14d_human_exposures": 20,
                "solution_summary": "Add direct Creem checkout button in modal.",
                "target_files": ["sites/buysomething/site/app.js"],
                "verification_cmds": ["python3 tools/fleet-analytics/coverage.py --site buysomething"],
            }
        ]
    }
    org_out, dag, md = compile_daily_execution_dag(
        org=sample_org,
        pain_ledger=sample_pains,
        cro_audit={"counts": {"p0_critical": 0}},
        now_iso="2026-12-19T03:05:00Z",
    )
    # 1. Stale 14-cycle 0-lift specialist auto-hibernated, core permanent preserved
    assert "surgeon-stale-bot" in dag["hibernated_stale_specialists"], dag
    # 2. Missing domain specialist dynamically created
    assert "surgeon-e4-dynamic" in dag["active_cycle_roster"], dag
    # 3. Anti-bureaucracy cap <= 3 enforced
    assert len(dag["active_cycle_roster"]) <= 3, dag
    # 4. Valid define_subagent names & Zero-PII
    assert all(VALID_AGENT_NAME_RE.match(d["name"]) for d in dag["subagent_definitions"]), dag
    assert PII_OR_SECRET_PAT.search(json.dumps(dag) + md) is None

    # 5. Live org-registry.json invariant: cap == 8, concurrent <= 3, both 10-engine ops specialists registered & zero PII
    live_org = _read_json(ORG_PATH, default={})
    assert int(live_org.get("max_registered_specialists") or 0) == 8, live_org
    assert int(live_org.get("max_active_subagents_per_cycle") or 0) <= 3, live_org
    live_ids = {str(a.get("agent_id")) for a in (live_org.get("agents") or []) if isinstance(a, dict)}
    assert "ops-ai-distribution-atomizer" in live_ids, live_ids
    assert "ops-revenue-lifecycle-conversion" in live_ids, live_ids
    assert all(VALID_AGENT_NAME_RE.match(aid) for aid in live_ids), live_ids
    assert PII_OR_SECRET_PAT.search(json.dumps(live_org, ensure_ascii=False)) is None

    print("ok: opc_rsi_org_factory selftest passed (5/5 invariants incl. 8-specialist 10-engine ops roster)")
    return 0


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="V33.1 Lean Elastic Company-Agent Factory & Surgery DAG Compiler.")
    parser.add_argument("--selftest", action="store_true", help="Run offline deterministic unit tests.")
    parser.add_argument("--sync-org", action="store_true", help="Sync dynamic specialists and compile daily DAG.")
    parser.add_argument("--write", action="store_true", help="Write org-registry.json, daily-execution-dag.json, and surgery markdown.")
    args = parser.parse_args(list(argv))

    if args.selftest:
        return selftest()

    now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    org = _read_json(ORG_PATH, default={})
    pain_ledger = _read_json(PAIN_PATH, default={})
    cro_audit = _read_json(ROOT / "data" / "opc-cro-ops-audit.json", default={})

    org_after, dag, md = compile_daily_execution_dag(
        org=org,
        pain_ledger=pain_ledger,
        cro_audit=cro_audit,
        now_iso=now_iso,
    )
    if args.write:
        _write_text_atomic(ORG_PATH, json.dumps(org_after, ensure_ascii=False, indent=2) + "\n", "org-registry.json")
        _write_text_atomic(DAG_OUT_PATH, json.dumps(dag, ensure_ascii=False, indent=2) + "\n", "daily-execution-dag.json")
        _write_text_atomic(SURGERY_MD_PATH, md, "opc-rsi-active-surgery.md")
    print(json.dumps(dag, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
