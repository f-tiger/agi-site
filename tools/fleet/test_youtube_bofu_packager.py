"""Unit & contract tests for tools/fleet/youtube_bofu_packager.py (`IND-YTR-003` & `IND-YTR-004`)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageStat

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT / "tools" / "fleet") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools" / "fleet"))

import youtube_bofu_packager as ybp  # noqa: E402


class TestYoutubeBofuPackager(unittest.TestCase):
    def test_long_form_bofu_title_multipliers_and_penalties(self) -> None:
        good = ybp.audit_youtube_title(
            "Ich habe 444 € vs. 148 € Heiz- & Entfeuchter-Kosten getestet [2027]",
            fmt="long_form_bofu",
        )
        self.assertTrue(good["passed"], good)
        self.assertLess(good["char_length"], 70)
        self.assertEqual(good["estimated_peak_multiplier"], 10.12)
        self.assertEqual(good["anti_patterns"], [])

        bad_dash = ybp.audit_youtube_title("SiteReady AI - Product Demo - Q4 Update", fmt="long_form_bofu")
        self.assertFalse(bad_dash["passed"])
        self.assertIn("dash_separator_0.44x", bad_dash["hard_violations"])

        mixed = ybp.audit_youtube_title("SiteReady: How I Saved $400 on WCAG [2026]", fmt="long_form_bofu")
        # Colon is flagged as anti-pattern, collapsing peak multiplier to 0.97 baseline per Grizzle finding
        self.assertIn("colon_separator_0.85x", mixed["anti_patterns"])
        self.assertEqual(mixed["estimated_peak_multiplier"], 0.97)

    def test_shorts_inverted_packaging_rules(self) -> None:
        short_win = ybp.audit_youtube_title("What does a $29 tariff mistake cost you?", fmt="shorts")
        self.assertTrue(short_win["passed"])
        self.assertEqual(short_win["estimated_peak_multiplier"], 3.73)

        short_year_best = ybp.audit_youtube_title("Best CRM Software in 2026", fmt="shorts")
        self.assertIn("shorts_year_marker_0.53x", short_year_best["anti_patterns"])
        self.assertIn("shorts_best_listicle_0.70x", short_year_best["anti_patterns"])

        self.assertEqual(ybp.audit_shorts_description("")["multiplier_vs_baseline"], 0.68)
        self.assertEqual(
            ybp.audit_shorts_description("Free live 3-year calculator in the linked video.")["multiplier_vs_baseline"],
            1.74,
        )
        self.assertFalse(ybp.audit_shorts_description(" ".join(["word"] * 52))["is_optimal_or_acceptable"])

    def test_chapters_and_description_enforce_key_moments_contract(self) -> None:
        chaps = ybp.build_chapters_from_durations(
            [12.4, 16.1, 14.9],
            ["Overview & €296 savings", "Heizkosten live check", "Cold basement dehumidifier math"],
        )
        self.assertEqual([c["timestamp"] for c in chaps], ["00:00", "00:12", "00:28"])
        desc = ybp.compile_bofu_description(
            lead_cta_line="📲 Free calculators (zero signup):",
            primary_url="https://getecoback.com/go-youtube",
            chapters=chaps,
            tool_links=[("3-Year TCO Leaderboard", "https://getecoback.com/tco-youtube")],
        )
        first_two = "\n".join(desc.splitlines()[:2])
        self.assertIn("https://getecoback.com/go-youtube", first_two)
        self.assertIn("00:00 Overview & €296 savings", desc)

        with self.assertRaises(ValueError):
            ybp.compile_bofu_description(
                lead_cta_line="Bad HTTP",
                primary_url="http://getecoback.com/go",
                chapters=chaps,
            )

    def test_creator_thumbnail_renders_high_contrast_1280x720_png(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            png = Path(tmp) / "creator_thumb.png"
            meta = ybp.render_creator_bofu_thumbnail_png(
                {
                    "hero_number": "444 € vs. 148 €",
                    "headline": "3-JAHRES STROM-CHECK",
                },
                png,
            )
            self.assertEqual((meta["width"], meta["height"]), (1280, 720))
            with Image.open(png) as im:
                self.assertEqual(im.size, (1280, 720))
                avg_std = sum(ImageStat.Stat(im).stddev) / 3.0
                # Ensure rich multi-zone visual contrast (not a blank or flat corporate frame)
                self.assertGreater(avg_std, 45.0)


if __name__ == "__main__":
    unittest.main()
