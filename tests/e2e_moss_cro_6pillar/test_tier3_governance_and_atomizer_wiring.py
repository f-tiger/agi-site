"""Tier 3 Cross-Feature Pairwise Interactions — Governance, Watchdog, RSI Bug Fixes, Atomizer & Casebook Wiring.

Tests real pairwise contracts across M1 governance modules without mutating any live repository file.
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from _helpers import (
    AGI_SITE,
    EVOLUTIONARY_FURNACE,
    IND_XAI_IDS,
    OPS_ENGINE_IDS,
    SITEREADY_AI,
    SITEREADY_CLOUD,
    check_cli_help_flags,
    copy_minimal_rsi_root,
    import_module_safe,
    isolated_ledger_write_flags,
    parse_json_stdout,
    read_json_required,
    read_text_required,
    require_file,
    run_python_script,
)


def _build_symlinked_rsi_sandbox(outer_tmp: Path) -> Path:
    """Create a zero-mutation synthetic agi-site root with real copied data/ and read-only repo symlinks."""
    fake_repo = outer_tmp / "agi-site"
    fake_repo.mkdir(parents=True, exist_ok=True)
    for entry in ("sites", "tools", "docs", ".github", ".agents", "AGENTS.md", "ecoback_shorts", "datasets"):
        src = AGI_SITE / entry
        if src.exists():
            os.symlink(src, fake_repo / entry)
    for sib_name, sib_path in (
        ("siteready-cloud-private", SITEREADY_CLOUD),
        ("siteready-ai", SITEREADY_AI),
        ("evolutionary-furnace", EVOLUTIONARY_FURNACE),
    ):
        if sib_path.exists():
            os.symlink(sib_path, outer_tmp / sib_name)
    copy_minimal_rsi_root(fake_repo)
    return fake_repo


class TestTier3GovernanceAndAtomizerWiring(unittest.TestCase):
    """Cross-feature pairwise integration tests across Engine 10, Engine 6, RSI & Casebook."""

    # ------------------------------------------------------------------
    # 1. Scorecard <-> IC <-> Watchdog <-> CRO Ops <-> Watchdog Workflow
    # ------------------------------------------------------------------
    def test_pair_scorecard_ic_watchdog_cro_ops_and_workflow_wiring(self) -> None:
        # Read-only CLI runs across all 4 interconnected governance engines
        sc_proc = run_python_script(
            AGI_SITE / "tools" / "fleet" / "opc_cro_coo_scorecard.py",
            ["--json"],
            tc=self,
            feature="F01/F04",
        )
        sc_doc = parse_json_stdout(sc_proc, self, feature="F01", context="scorecard --json")
        self.assertIsInstance(sc_doc, dict)

        ic_proc = run_python_script(
            AGI_SITE / "tools" / "fleet" / "opc_ic_audit_pack.py",
            ["--no-write"],
            tc=self,
            feature="F04",
            timeout=45,
        )
        ic_doc = parse_json_stdout(ic_proc, self, feature="F04", context="ic_audit --no-write")
        self.assertIsInstance(ic_doc, dict)
        ic_blob = json.dumps(ic_doc, ensure_ascii=False)
        self.assertIn("cro_blind_spot_guard", ic_blob, "[F04] opc_ic_audit_pack.py --no-write missing cro_blind_spot_guard")
        self.assertIn("cro_sre_cap_24h", ic_blob, "[F04] opc_ic_audit_pack.py --no-write missing cro_sre_cap_24h")
        self.assertTrue(
            "cro_coo_kpi_assessment" in ic_doc
            or "cro_coo_scorecard" in ic_blob
            or "final_kpi_score" in ic_blob
            or "zero_ops_output_24h" in ic_blob,
            "[F04] opc_ic_audit_pack.py --no-write output must wire Anti-Goodhart CRO/COO scorecard signals",
        )

        # Watchdog read-only invocation + selftest chain
        wd_proc = run_python_script(AGI_SITE / "tools" / "fleet" / "opc_moss_watchdog.py", [], tc=self, feature="F04")
        wd_doc = parse_json_stdout(wd_proc, self, feature="F04", context="opc_moss_watchdog")
        self.assertIn("moss_wakeup_recommended", wd_doc)

        # CRO Ops Audit fuses GA4 569305475 for E2 (strictly assert 569305475 or opc-ga4-truth — never pass on bare E2_siteready_b2b!)
        cro_src = read_text_required(AGI_SITE / "tools" / "fleet" / "opc_cro_ops_audit.py", self, feature="F04")
        self.assertTrue(
            "569305475" in cro_src or "opc-ga4-truth" in cro_src,
            "[F04] opc_cro_ops_audit.py must fuse GA4 569305475 / opc-ga4-truth for E2_siteready_b2b",
        )
        cro_proc = run_python_script(AGI_SITE / "tools" / "fleet" / "opc_cro_ops_audit.py", [], tc=self, feature="F04")
        cro_doc = parse_json_stdout(cro_proc, self, feature="F04", context="opc_cro_ops_audit")
        self.assertIn("engines", cro_doc)

        # Chained selftests pass
        run_python_script(AGI_SITE / "tools" / "fleet" / "opc_ic_audit_pack.py", ["--selftest"], tc=self, feature="F07")
        run_python_script(AGI_SITE / "tools" / "fleet" / "opc_moss_watchdog.py", ["--selftest"], tc=self, feature="F07")
        run_python_script(AGI_SITE / "tools" / "fleet" / "opc_cro_ops_audit.py", ["--selftest"], tc=self, feature="F04")

        # .github/workflows/opc-moss-watchdog.yml runs & tracks scorecard + ledger
        wf = read_text_required(AGI_SITE / ".github" / "workflows" / "opc-moss-watchdog.yml", self, feature="F04")
        for needle in (
            "opc_cro_coo_scorecard.py",
            "opc_experiment_ledger.py",
            "data/opc-cro-coo-scorecard.json",
            "docs/opc-cro-coo-scorecard.md",
            "data/opc-experiment-ledger.jsonl",
            "docs/opc-experiment-ledger.md",
        ):
            self.assertIn(needle, wf, f"[F04] opc-moss-watchdog.yml missing '{needle}'")

    # ------------------------------------------------------------------
    # 2. Pain Miner <-> Org Factory <-> 8-Agent Registry Wiring
    # ------------------------------------------------------------------
    def test_pair_pain_miner_org_factory_8_agents_wiring(self) -> None:
        pm_proc = run_python_script(AGI_SITE / "tools" / "fleet" / "opc_rsi_pain_miner.py", [], tc=self, feature="F04")
        pm_doc = parse_json_stdout(pm_proc, self, feature="F04", context="opc_rsi_pain_miner")
        self.assertIn("ranked_pains", pm_doc)

        org_proc = run_python_script(
            AGI_SITE / "tools" / "fleet" / "opc_rsi_org_factory.py",
            ["--sync-org"],
            tc=self,
            feature="F04",
        )
        dag = parse_json_stdout(org_proc, self, feature="F04", context="opc_rsi_org_factory --sync-org")
        self.assertLessEqual(
            int(dag.get("max_active_subagents_per_cycle") or 99),
            3,
            "[F04] Daily execution DAG violated max_active_subagents_per_cycle <= 3",
        )
        org_doc = read_json_required(AGI_SITE / "data" / "rsi-company" / "org-registry.json", self, feature="F04")
        agent_ids = {a.get("agent_id") for a in (org_doc.get("agents") or []) if isinstance(a, dict)}
        self.assertIn("ops-ai-distribution-atomizer", agent_ids)
        self.assertIn("ops-revenue-lifecycle-conversion", agent_ids)
        self.assertGreaterEqual(int(org_doc.get("max_registered_specialists") or 0), 8)

    # ------------------------------------------------------------------
    # 3. RSI Evolution 3 Real Bug Fixes (siteready_core, l1_28, multi-engine user_stock_delta)
    # ------------------------------------------------------------------
    def test_pair_rsi_evolution_3_real_bug_fixes_in_isolated_sandbox(self) -> None:
        evo_mod = import_module_safe(AGI_SITE / "tools" / "fleet" / "opc_rsi_evolution.py", self, feature="F04")
        with tempfile.TemporaryDirectory() as outer:
            fake_root = _build_symlinked_rsi_sandbox(Path(outer))

            # Inject synthetic live telemetry proving all 3 bugs are truly fixed (not hardcoded!)
            cmo_path = fake_root / "data" / "cmo-monitor" / "latest.json"
            cmo = json.loads(cmo_path.read_text(encoding="utf-8"))
            creem = cmo.setdefault("creem", {})
            summary = creem.setdefault("summary", {})
            summary["verifiedNetUsd"] = 217.0
            by_part = summary.setdefault("byPartition", {})
            by_part["siteready_core"] = {"netUsd": 149.0, "paidOrders": 2, "orders": 2}
            by_part["siteready_eu_battery_dpp"] = {"netUsd": 0.0, "paidOrders": 0, "orders": 0}
            by_part["siteready"] = {"netUsd": 0.0, "paidOrders": 0, "orders": 0}
            by_part["buysomething"] = {"netUsd": 39.0, "paidOrders": 1, "orders": 1}
            by_part["baipiaoji"] = {"netUsd": 29.0, "paidOrders": 1, "orders": 1}
            cmo_path.write_text(json.dumps(cmo, indent=2), encoding="utf-8")

            # Also inject non-zero backlink / stock signals in fleet-backlinks.json if consumed
            bl_path = fake_root / "data" / "fleet-backlinks.json"
            if bl_path.is_file():
                bl = json.loads(bl_path.read_text(encoding="utf-8"))
                if isinstance(bl, dict):
                    bl["synthetic_e2_stock_delta_28d"] = 7
                    bl["synthetic_e1_stock_delta_28d"] = 5
                    bl_path.write_text(json.dumps(bl, indent=2), encoding="utf-8")

            try:
                memory, _org, _md = evo_mod.run_evolution_cycle(root=fake_root)
            except Exception as exc:
                self.fail(f"[F04] opc_rsi_evolution.run_evolution_cycle(root=sandbox) raised {type(exc).__name__}: {exc}")

            # Bug 1: siteready_core USD must be counted in E2 bandit arms!
            arms = memory.get("exposure_clock_bandit") or {}
            e2_arm = arms.get("E2_b2b_prefilled_audit_to_creem") or {}
            self.assertGreaterEqual(
                float(e2_arm.get("l1_net_usd_equiv") or 0.0),
                149.0,
                f"[F04] Bug #1 STILL OPEN: siteready_core Creem partition ($149) omitted from E2 l1_net_usd_equiv: {e2_arm}",
            )

            # Bug 2: L3->L2->L1 cascade l1_28 must NOT be hardcoded 0.0 for revenue-earning engines!
            evo_src = read_text_required(AGI_SITE / "tools" / "fleet" / "opc_rsi_evolution.py", self, feature="F04")
            self.assertNotRegex(
                evo_src,
                re.compile(r"l2_28,\s*l1_28,\s*wired\s*=\s*float\([^)]+\),\s*0\.0,\s*True"),
                "[F04] Bug #2 STILL OPEN: opc_rsi_evolution.py still hardcodes l1_28 = 0.0 in L3->L2->L1 cascade!",
            )
            # Strictly assert v3_furnace_gates.causal_funnel_cascade is populated (NEVER silently skipped, NO tautological fallback!)
            cascade = (
                (memory.get("v3_furnace_gates") or {}).get("causal_funnel_cascade")
                or memory.get("causal_funnel_cascade")
                or (memory.get("furnace_v4_gates") or {}).get("cascade_by_engine")
                or (memory.get("furnace_gates") or {}).get("cascade_by_engine")
                or {}
            )
            self.assertTrue(
                isinstance(cascade, dict) and bool(cascade),
                f"[F04] Bug #2: run_evolution_cycle() returned empty/missing causal_funnel_cascade; top keys={sorted(memory.keys())}",
            )
            e2_c = cascade.get("E2_siteready_b2b") or {}
            e4_c = cascade.get("E4_buysomething_sourceradar") or {}

            def _extract_l1(entry: dict) -> float:
                for k in ("l1_paid_orders", "l1_paid_28d", "l1_28d", "l1_value", "l1_28"):
                    if k in entry and isinstance(entry[k], (int, float)):
                        return float(entry[k])
                return 0.0

            self.assertGreaterEqual(
                _extract_l1(e2_c),
                2.0,
                f"[F04] Bug #2 STILL OPEN: E2_siteready_b2b causal_funnel_cascade L1 paid orders < 2.0 despite paidOrders=2: {e2_c}",
            )
            self.assertGreaterEqual(
                _extract_l1(e4_c),
                1.0,
                f"[F04] Bug #2 STILL OPEN: E4_buysomething_sourceradar causal_funnel_cascade L1 paid orders < 1.0 despite paidOrders=1: {e4_c}",
            )

            # Bug 3: multi-engine user_stock_delta must NOT be hardcoded `else: user_stock_delta = 0.0`!
            self.assertNotRegex(
                evo_src,
                re.compile(r'if\s+eid\s*==\s*["\']E5_baipiaoji["\'][\s\S]{0,220}else:\s*\n\s*user_stock_delta\s*=\s*0\.0'),
                "[F04] Bug #3 STILL OPEN: opc_rsi_evolution.py still hardcodes user_stock_delta = 0.0 for all engines except E5_baipiaoji!",
            )

    # ------------------------------------------------------------------
    # 4. Atomizer <-> Experiment Ledger <-> opc_git_ship.py Conflict Registration
    # ------------------------------------------------------------------
    def test_pair_atomizer_to_experiment_ledger_to_git_ship_wiring(self) -> None:
        atomizer = AGI_SITE / "tools" / "fleet" / "opc_content_atomizer.py"
        ledger = AGI_SITE / "tools" / "fleet" / "opc_experiment_ledger.py"
        require_file(atomizer, self, feature="F03")
        require_file(ledger, self, feature="F02")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            manifest = {
                "launch_id": "pair-launch-2026-w52-tariff",
                "campaign_id": "pair-launch-2026-w52-tariff",
                "engine_site": "E4_buysomething_sourceradar",
                "ops_engine_id": "ENG_04_OSS_LEADERBOARDS",
                "title": "2026 US-China Tariff Shock & Recall Index",
                "summary": "Weekly Section 301 + de minimis HTS tariff matrix with CC-BY-4.0 CSV & n8n alert template.",
                "canonical_url": "https://source.agiscorecard.com/tariff-shock-index.html",
                "target_url": "https://source.agiscorecard.com/tariff-shock-index.html",
                "host": "source.agiscorecard.com",
                "published_utc": "2026-12-22T12:00:00Z",
                "key_findings": ["40+ HTS tariff stacks verified from official USITC/USTR filings"],
                "metrics": [{"label": "HTS Codes", "value": 40, "unit": "codes"}],
            }
            m_path = tmp_dir / "manifest.json"
            out_dir = tmp_dir / "out"
            m_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

            run_python_script(
                atomizer,
                ["--manifest", str(m_path), "--out-dir", str(out_dir)],
                tc=self,
                feature="F03",
            )
            pack_root = out_dir if (out_dir / "01-web-indexnow.json").is_file() else out_dir / "pair-launch-2026-w52-tariff"
            web_idx = read_json_required(pack_root / "01-web-indexnow.json", self, feature="F03")
            self.assertIn("source.agiscorecard.com", json.dumps(web_idx))

            # Pair with Experiment Ledger registration using isolated temp flag if exposed
            help_txt = check_cli_help_flags(ledger)
            reg_doc = {
                "campaign_id": "pair-launch-2026-w52-tariff",
                "engine_site": "E4_buysomething_sourceradar",
                "ops_engine_id": "ENG_06_ATOMIZER_SHIP_LOUDLY",
                "channel_pillar": "ENG_06_ATOMIZER_SHIP_LOUDLY",
                "shipped_utc": "2026-12-22T12:00:00Z",
                "target_url_or_asset": "https://source.agiscorecard.com/tariff-shock-index.html",
            }
            reg_path = tmp_dir / "exp.json"
            reg_path.write_text(json.dumps(reg_doc, indent=2), encoding="utf-8")
            iso = isolated_ledger_write_flags(help_txt, tmp_dir)
            self.assertIsNotNone(iso, "[F02] opc_experiment_ledger.py must expose isolated output flags for temp-dir registration")
            assert iso is not None
            extra_args, temp_ledger = iso
            run_python_script(
                ledger,
                ["--register", str(reg_path), "--write", *extra_args],
                tc=self,
                feature="F02",
            )
            require_file(temp_ledger, self, feature="F02", desc="isolated registered experiment ledger")
            self.assertIn("pair-launch-2026-w52-tariff", temp_ledger.read_text(encoding="utf-8"))

        # Confirm opc_git_ship.py registers all 4 scorecard/ledger auto-regenerable conflict paths
        ship_mod = import_module_safe(AGI_SITE / "tools" / "fleet" / "opc_git_ship.py", self, feature="F07")
        paths = set(ship_mod.AUTO_REGENERABLE_CONFLICT_PATHS)
        for p in (
            "data/opc-cro-coo-scorecard.json",
            "docs/opc-cro-coo-scorecard.md",
            "data/opc-experiment-ledger.jsonl",
            "docs/opc-experiment-ledger.md",
        ):
            self.assertIn(p, paths)

    # ------------------------------------------------------------------
    # 5. Casebook IND-XAI-001..006 <-> opc_casebook <-> opc_eval_runner <-> industry-targets
    # ------------------------------------------------------------------
    def test_pair_casebook_xai_eval_runner_and_industry_targets_wiring(self) -> None:
        index_doc = read_json_required(AGI_SITE / "data" / "opc-eval" / "cases" / "index.json", self, feature="F05")
        ids = {c.get("case_id") for c in (index_doc.get("cases") or []) if isinstance(c, dict)}
        for cid in IND_XAI_IDS:
            self.assertIn(cid, ids)
            # Rendered casebook markdown should exist under docs/opc-casebook/industry/
            require_file(
                AGI_SITE / "docs" / "opc-casebook" / "industry" / f"{cid}.md",
                self,
                feature="F05",
                desc=f"rendered markdown for {cid}",
            )
        targets = read_json_required(
            AGI_SITE / "data" / "opc-eval" / "benchmarks" / "industry-targets.json",
            self,
            feature="F05",
        )
        self.assertIn("ai_era_asymmetric_benchmarks", targets)

        run_python_script(AGI_SITE / "tools" / "fleet" / "opc_casebook.py", ["--selftest"], tc=self, feature="F05")
        ci_proc = run_python_script(AGI_SITE / "tools" / "fleet" / "opc_eval_runner.py", ["--mode", "ci"], tc=self, feature="F05")
        ci = parse_json_stdout(ci_proc, self, feature="F05", context="opc_eval_runner --mode ci")
        self.assertTrue(ci.get("ok"))
        self.assertEqual(ci.get("passed_tasks"), 40)

    # ------------------------------------------------------------------
    # 6. Charter Contract <-> Scorecard <-> Ratchets Parity
    # ------------------------------------------------------------------
    def test_pair_charter_contract_matches_scorecard_and_ratchets(self) -> None:
        charter = read_json_required(AGI_SITE / "data" / "opc-moss-charter.json", self, feature="F06")
        contract = charter.get("cro_coo_kpi_contract")
        self.assertIsInstance(contract, dict, "[F06] Charter missing cro_coo_kpi_contract")
        blob = json.dumps(contract)
        for eid in OPS_ENGINE_IDS:
            self.assertIn(eid, blob)
        ratchet_doc = read_json_required(AGI_SITE / "data" / "rsi-company" / "rsi-eval-ratchet.json", self, feature="F07")
        rules = ratchet_doc.get("rules") or ratchet_doc.get("ratchets") or []
        self.assertGreaterEqual(len(rules), 53)
        r_blob = json.dumps(rules, ensure_ascii=False)
        self.assertTrue(
            "opc_cro_coo_scorecard" in r_blob or "opc-cro-coo-scorecard" in r_blob or "zero_ops_output_24h" in r_blob,
            "[F07] New monotonic ratchets (RATCHET-053+) must protect the CRO/COO Anti-Goodhart system",
        )


if __name__ == "__main__":
    unittest.main()
