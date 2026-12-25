"""Regression & contract tests for EcoBack Shorts v4 Radical Overhaul (`hybrid-retention-loop-v4`)."""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from ecoback_shorts import run_daily_short as rds
from ecoback_shorts import video_qa as vqa
from ecoback_shorts.build_hub_video import HUB_SLIDES, render_hub_slide_png
from ecoback_shorts.creative_packs import CTA_LINES
from ecoback_shorts.hybrid_renderer import (
    _derive_debate_options,
    render_scene3_animated_proof_mp4,
    render_scene4_endcard_overlay,
    split_beat_into_subcaptions,
)


class TestV4RadicalUpgrade(unittest.TestCase):
    def test_caption_splitter_never_ends_part_a_on_dangling_german_modifier(self):
        # Directly guards against the Dec 23 subtitle break ("...spart dagegen fette")
        subs = split_beat_into_subcaptions(
            "Ein programmierbarer Thermostat spart dagegen fette 140 € pro Winter im Altbau.",
            0.0,
            4.6,
        )
        self.assertEqual(len(subs), 2)
        last_word_a = subs[0][2].split()[-1].strip(".,:;!?").lower()
        self.assertNotIn(last_word_a, {"fette", "dagegen", "ein", "eine", "im", "pro"}, subs)

    def test_duration_gates_aligned_and_subprocess_import_working(self):
        self.assertEqual(vqa.MIN_DURATION_SEC, rds.SHORT_MIN_DURATION_SEC)
        self.assertEqual(vqa.MAX_DURATION_SEC, rds.SHORT_TARGET_MAX_DURATION_SEC)
        self.assertEqual(vqa.HARD_MAX_DURATION_SEC, rds.SHORT_HARD_MAX_DURATION_SEC)
        self.assertGreaterEqual(vqa.HARD_MAX_DURATION_SEC, 30.5, "Must never reject 30.3s #1 channel winner duration")

        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            ok_22s = tdir / "ok_22s.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc=size=1080x1920:rate=25:duration=22",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=22",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    str(ok_22s),
                ],
                check=True,
            )
            res = rds.assert_short_video_format(ok_22s)
            self.assertTrue(res["passed"])
            self.assertAlmostEqual(res["duration_sec"], 22.0, delta=0.3)

            too_long = tdir / "long_34s.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc=size=1080x1920:rate=25:duration=34",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=34",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    str(too_long),
                ],
                check=True,
            )
            with self.assertRaises(RuntimeError):
                rds.assert_short_video_format(too_long)

    def test_s3_animated_euro_proof_mp4_renders_crisp_animated_bars(self):
        meta = {
            "card_heading": "Heizlüfter vs. Split-Klima (Winter)",
            "card_left_label": "OPTION 1 · HEIZLÜFTER",
            "card_left_value": "444 € / Winter",
            "card_left_sub": "Direktstrom COP 1 bei 37 ct/kWh.",
            "card_right_label": "OPTION 2 · KLIMA COP 3",
            "card_right_value": "148 € / Winter",
            "midpoint_badge_hero": "148 € statt 444 €",
            "card_right_sub": "296 € Ersparnis bei gleicher Wärme.",
            "takeaway_bullets": [
                "Direktstrom kostet 37 ct/kWh Wärme.",
                "Split-Klima mit COP 3 nur 12,3 ct/kWh.",
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            out_mp4 = Path(tmp) / "proof.mp4"
            render_scene3_animated_proof_mp4(meta, angle_index=1, dur_sec=4.2, out_mp4=out_mp4)
            self.assertTrue(out_mp4.is_file() and out_mp4.stat().st_size > 20_000)
            # Verify animation produces genuine motion between t=0.2s and t=2.4s
            f1 = Path(tmp) / "f1.png"
            f2 = Path(tmp) / "f2.png"
            for ts, fp in ((0.2, f1), (2.4, f2)):
                subprocess.run(
                    ["ffmpeg", "-v", "error", "-y", "-ss", str(ts), "-i", str(out_mp4), "-frames:v", "1", str(fp)],
                    check=True,
                )
            with Image.open(f1) as im1, Image.open(f2) as im2:
                a1 = np.asarray(im1.convert("RGB"), dtype=np.float32)
                a2 = np.asarray(im2.convert("RGB"), dtype=np.float32)
            self.assertGreater(float(np.mean(np.abs(a1 - a2))), 2.0, "S3 animated proof bars must visually animate")

    def test_s4_debate_loop_leaves_upper_footage_open_and_stays_in_safe_zone(self):
        meta = {
            "short_code": "23",
            "card_heading": "Heizkosten-Vergleich pro Winter",
            "comment_poll_question": "Was nutzt du im Winter?",
            "poll_option_1": "Heizlüfter",
            "poll_option_2": "Split-Klima",
        }
        q, o1, o2 = _derive_debate_options(meta)
        self.assertEqual((q, o1, o2), ("Was nutzt du im Winter?", "Heizlüfter", "Split-Klima"))

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "s4.png"
            render_scene4_endcard_overlay(meta, angle_index=1, out_png=out, cta_text=CTA_LINES["comment"])
            with Image.open(out) as im:
                rgba = np.asarray(im.convert("RGBA"))
            # Open-footage band y=270..450 must remain transparent so live Veo footage shines through
            open_band_alpha = float(np.mean(rgba[270:450, :, 3]))
            self.assertLess(open_band_alpha, 5.0, f"Upper S4 band must stay open footage, got alpha={open_band_alpha}")
            # Safe zone checks
            ys, xs = np.where(rgba[:, :, 3] >= 200)
            self.assertLess(int(xs.max()), 940)
            self.assertLess(int(ys.max()), 1370)

    def test_calculator_money_page_outranks_text_only_and_penny_trivia(self):
        calc_dp = '<input type="number" id="hk-price"><a href="https://www.amazon.de/dp/B0BWFPKH28?tag=getecoback-21">Check</a>'
        prose_only = '<p>Nur langer Text ohne Rechner</p><a href="https://www.amazon.de/dp/B0BWFPKH28?tag=getecoback-21">Check</a>'
        s_calc = rds._commercial_tier_score("https://getecoback.com/guide/heizkosten-vergleich-rechner.html", calc_dp, month=12)
        s_prose = rds._commercial_tier_score("https://getecoback.com/guide/heizkosten-senken-als-mieter.html", prose_only, month=12)
        s_penny = rds._commercial_tier_score("https://getecoback.com/guide/beheizter-waeschestaender.html", calc_dp, month=12)
        self.assertLess(s_calc, s_prose, "Interactive calculator must beat non-calculator article")
        self.assertLess(s_calc, s_penny, "High-Euro winter duel must crush penny-stakes rack")

    def test_related_video_bridge_in_above_fold_description_and_hub_slides(self):
        desc = rds.ensure_above_fold_description(
            "Vergleich der Stromkosten.",
            "https://getecoback.com/guide/heizkosten-vergleich-rechner.html",
            has_calculator=True,
            short_code="23",
            related_video_id="AbCdEf12345",
        )
        self.assertIn("https://www.youtube.com/watch?v=AbCdEf12345", desc)
        with tempfile.TemporaryDirectory() as tmp:
            bg = np.array([15, 23, 42], dtype=np.int16)
            for idx, slide in enumerate(HUB_SLIDES):
                slide_png = Path(tmp) / f"hub_{idx}.png"
                render_hub_slide_png(slide, idx, slide_png)
                with Image.open(slide_png) as im:
                    self.assertEqual(im.size, (1920, 1080))
                    arr = np.asarray(im.convert("RGB"), dtype=np.int16)
                # Zero text spill into center card gutter (x=932..988), right margin (x=1842..1919), or kicker-brand gap (x=1438..1474)
                for label, region in (
                    ("center_gutter", arr[336:860, 932:988]),
                    ("right_margin", arr[336:860, 1842:1919]),
                    ("kicker_gap", arr[64:122, 1438:1474]),
                ):
                    max_diff = int(np.max(np.abs(region - bg)))
                    self.assertLessEqual(max_diff, 2, f"Slide {idx} overflowed into {label} (max_diff={max_diff})")

    def test_workflow_cron_avoids_top_of_hour_and_backfill_present(self):
        wf_text = (rds.REPO_ROOT / ".github" / "workflows" / "daily_ecoback_short.yml").read_text(encoding="utf-8")
        crons = re.findall(r"^\s*-\s*cron:\s*['\"]([^'\"]+)['\"]", wf_text, re.M)
        self.assertGreaterEqual(len(crons), 1, "daily_ecoback_short.yml must define a schedule cron")
        for expr in crons:
            minute = expr.split()[0]
            self.assertNotEqual(minute, "0", f"Cron '{expr}' must avoid :00 GitHub congestion rush hour")
        hist = json.loads(rds.HISTORY_PATH.read_text(encoding="utf-8"))
        vids = {r.get("video_id") for r in hist.get("records") or []}
        self.assertIn("yA4oryEimPM", vids, "Untracked live Dec 19 Short yA4oryEimPM must be backfilled in history")


if __name__ == "__main__":
    unittest.main()
