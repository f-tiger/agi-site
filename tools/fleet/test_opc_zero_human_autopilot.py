"""Unit tests for tools/fleet/opc_zero_human_autopilot.py."""
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from tools.fleet.opc_zero_human_autopilot import (
    FLEET_PRIORITY_URLS,
    FLEET_WEBSUB_FEEDS,
    ensure_weekly_atomizer_drop,
    run_selftest,
    run_six_domain_delta_indexnow_and_websub,
)


class TestOpcZeroHumanAutopilot(unittest.TestCase):
    def test_selftest_five_packages_and_six_domains(self):
        res = run_selftest()
        self.assertTrue(res["ok"])
        self.assertEqual(res["packages"], 5)
        self.assertEqual(res["domains"], 6)
        self.assertEqual(res["websub_feeds"], len(FLEET_WEBSUB_FEEDS))

    def test_weekly_atomizer_rotates_cleanly_across_iso_weeks(self):
        with tempfile.TemporaryDirectory() as td:
            packs_dir = Path(td) / "packs"
            w52 = ensure_weekly_atomizer_drop(
                packs_root=packs_dir,
                now_utc=dt.datetime(2026, 12, 26, 8, 0, tzinfo=dt.timezone.utc),
            )
            w01 = ensure_weekly_atomizer_drop(
                packs_root=packs_dir,
                now_utc=dt.datetime(2027, 1, 5, 8, 0, tzinfo=dt.timezone.utc),
            )
            self.assertEqual(w52["status"], "ATOMIZED_NEW_WEEKLY_PACK")
            self.assertEqual(w01["status"], "ATOMIZED_NEW_WEEKLY_PACK")
            self.assertNotEqual(w52["launch_id"], w01["launch_id"])

    def test_delta_indexnow_skips_unchanged_fresh_urls(self):
        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "ledger.json"
            now = dt.datetime(2026, 12, 26, 8, 0, tzinfo=dt.timezone.utc)
            first = run_six_domain_delta_indexnow_and_websub(
                ledger_path=lp,
                push_network=False,
                now_utc=now,
            )
            self.assertEqual(first["domains_covered"], len(FLEET_PRIORITY_URLS))
            # Simulate all URLs marked pushed at `now`
            doc = json.loads(lp.read_text(encoding="utf-8"))
            for meta in doc["urls"].values():
                meta["pushed_utc"] = "2026-12-26T08:00:00Z"
            lp.write_text(json.dumps(doc), encoding="utf-8")

            second = run_six_domain_delta_indexnow_and_websub(
                ledger_path=lp,
                push_network=False,
                now_utc=now + dt.timedelta(hours=6),
            )
            self.assertEqual(second["total_delta_urls"], 0)


if __name__ == "__main__":
    unittest.main()
