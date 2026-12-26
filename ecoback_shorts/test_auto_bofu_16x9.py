"""Unit tests for autonomous 16:9 YouTube BOFU Search Video Rotator & Short Cross-Linker."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path

from ecoback_shorts.auto_bofu_16x9 import (
    TOPIC_ROTATION_PRIORITY,
    load_bofu_ledger,
    pick_next_bofu_topic,
    run_selftest,
    save_bofu_ledger,
)
from ecoback_shorts.run_daily_short import (
    ensure_above_fold_description,
    resolve_topic_matched_bofu_video_id,
)


class TestAutoBofu16x9(unittest.TestCase):
    def test_selftest_and_all_six_presets_valid(self):
        res = run_selftest()
        self.assertTrue(res["ok"])
        self.assertEqual(res["presets_verified"], 6)
        self.assertEqual(res["next_after_hub"], "tco_keller_10c")

    def test_rotation_exhaustion_and_28d_refresh_gate(self):
        now = dt.datetime(2026, 12, 26, 8, 0, tzinfo=dt.timezone.utc)
        records = [
            {
                "video_id": f"vid_{idx}12345",
                "topic": t,
                "published_at": (now - dt.timedelta(days=5 + idx)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
            for idx, t in enumerate(TOPIC_ROTATION_PRIORITY)
        ]
        # All 6 topics published within 10 days -> must skip rather than spamming duplicates
        self.assertIsNone(pick_next_bofu_topic({"records": records}, now=now, min_refresh_days=28))

        # Make heizkosten_444_vs_148 35 days old -> must deterministically refresh oldest topic
        records[1]["published_at"] = (now - dt.timedelta(days=35)).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.assertEqual(
            pick_next_bofu_topic({"records": records}, now=now, min_refresh_days=28),
            "heizkosten_444_vs_148",
        )

    def test_short_auto_cross_links_topic_matched_16x9_bofu_video(self):
        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "bofu_ledger.json"
            save_bofu_ledger(
                {
                    "schema_version": 1,
                    "channel": "@ecobackde",
                    "records": [
                        {
                            "video_id": "0aa3Vm9vPZg",
                            "topic": "hub",
                            "target_guide_url": "https://getecoback.com/go.html",
                            "published_at": "2026-12-25T15:03:34Z",
                        },
                        {
                            "video_id": "Tco10cVid88",
                            "topic": "tco_keller_10c",
                            "target_guide_url": "https://getecoback.com/leaderboard/tco-entfeuchter-2026.html",
                            "published_at": "2026-12-26T08:00:00Z",
                        },
                        {
                            "video_id": "ThermVid777",
                            "topic": "thermostat_ventil_2027",
                            "target_guide_url": "https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html",
                            "published_at": "2026-12-26T09:00:00Z",
                        },
                    ],
                },
                lp,
            )
            loaded = load_bofu_ledger(lp)
            self.assertEqual(len(loaded["records"]), 3)

            self.assertEqual(
                resolve_topic_matched_bofu_video_id(
                    "https://getecoback.com/guide/adsorptions-luftentfeuchter-keller.html",
                    ledger_path=lp,
                ),
                "Tco10cVid88",
            )
            self.assertEqual(
                resolve_topic_matched_bofu_video_id(
                    "https://getecoback.com/guide/fritz-dect-302-ventil-danfoss.html",
                    ledger_path=lp,
                ),
                "ThermVid777",
            )
            # Explicit override still wins
            self.assertEqual(
                resolve_topic_matched_bofu_video_id(
                    "https://getecoback.com/guide/fritz-dect-302-ventil-danfoss.html",
                    explicit_id="Explicit999",
                    ledger_path=lp,
                ),
                "Explicit999",
            )

        # Repo-seeded data/youtube-bofu-published.json must auto-populate Short description with zero env var
        desc = ensure_above_fold_description(
            "Heizkosten ehrlich vergleichen.",
            "https://getecoback.com/guide/heizkosten-vergleich-rechner.html",
            has_calculator=True,
            short_code="23",
        )
        self.assertIn("https://www.youtube.com/watch?v=", desc)


if __name__ == "__main__":
    unittest.main()
