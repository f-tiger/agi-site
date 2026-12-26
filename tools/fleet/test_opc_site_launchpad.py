#!/usr/bin/env python3
"""Unit tests for tools/fleet/opc_site_launchpad.py and tools/fleet/opc_chief_operator.py."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parents[1]
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import opc_chief_operator  # noqa: E402
import opc_site_launchpad  # noqa: E402


class TestSiteLaunchpadAndChiefOperator(unittest.TestCase):
    def test_scaffold_all_four_archetypes_score_100_grade_a_plus(self) -> None:
        with tempfile.TemporaryDirectory(prefix="launchpad-archetypes-") as tmp:
            root = Path(tmp)
            for arch in opc_site_launchpad.VALID_ARCHETYPES:
                out = root / arch
                res = opc_site_launchpad.scaffold_site_blueprint(
                    out,
                    domain=f"{arch.replace('_', '-')}.example.com",
                    site_slug=arch.replace("_", "-"),
                    archetype=arch,
                    today_iso="2026-12-26",
                )
                audit = res["post_scaffold_audit"]
                self.assertEqual(audit["total_score"], 100.0, f"{arch} failed 100/100: {audit}")
                self.assertEqual(audit["grade"], "A+")
                self.assertTrue(audit["ready_for_zero_human_scale"])
                self.assertEqual(audit["remediations"], [])
                atom_doc = json.loads((out / "ops" / "atomizer-manifest.json").read_text(encoding="utf-8"))
                self.assertIs(atom_doc["auto_post_allowed"], False)

    def test_defective_site_flags_waf_llms_spoof_and_autopost_violations(self) -> None:
        with tempfile.TemporaryDirectory(prefix="launchpad-bad-") as tmp:
            root = Path(tmp)
            bad = root / "bad"
            bad.mkdir()
            (bad / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
            (bad / "llms.txt").write_text("# Old\n## Optional\n- link\n", encoding="utf-8")
            (bad / "sitemap.ts").write_text("export default () => new Date().toISOString();\n", encoding="utf-8")
            audit = opc_site_launchpad.audit_site_directory(bad, domain="bad.example.com", repo_root=root)
            self.assertFalse(audit["ready_for_zero_human_scale"])
            self.assertLess(audit["total_score"], 25.0)
            joined = "\n".join(audit["remediations"])
            self.assertIn("robots.txt", joined)
            self.assertIn("## Optional", joined)
            self.assertIn("new Date().toISOString()", joined)

    def test_live_fleet_audit_high_readiness(self) -> None:
        fleet = opc_site_launchpad.audit_fleet(repo_root=REPO_ROOT, write=False)
        self.assertGreaterEqual(fleet["sites_audited"], 5)
        self.assertGreaterEqual(fleet["fleet_average_score"], 90.0)

    def test_chief_operator_catches_famine_and_cap4_and_preserves_7_laws(self) -> None:
        self.assertEqual(opc_chief_operator.selftest(), 0)
        brief = opc_chief_operator.run_live_brief(repo_root=REPO_ROOT, write=False)
        self.assertEqual(len(brief["seven_anti_engineer_bias_laws"]), 7)
        self.assertEqual(brief["subagent_definition"]["name"], "chief-growth-operator")
        self.assertEqual(len(brief["top_3_operations_moves"]), 3)

    def test_autonomous_skill_evolver_idempotency_mutation_and_rollback(self) -> None:
        import opc_skill_evolver

        self.assertEqual(opc_skill_evolver.selftest(), 0)
        res = opc_skill_evolver.evolve_skills(repo_root=REPO_ROOT, write=False)
        self.assertEqual(res["managed_skill_count"], 4)
        for sname in opc_skill_evolver.MANAGED_OPERATIONAL_SKILLS:
            self.assertIn(sname, res["skills"])


if __name__ == "__main__":
    unittest.main()
