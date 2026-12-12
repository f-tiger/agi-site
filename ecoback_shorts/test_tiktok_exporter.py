import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from ecoback_shorts.hybrid_renderer import render_synthetic_architectural_broll_png
from ecoback_shorts.tiktok_exporter import (
    TIKTOK_SAFE_MAX_X,
    TIKTOK_SAFE_MAX_Y,
    TIKTOK_SAFE_TOP_MIN_Y,
    assert_pure_german_ecoback_source,
    build_short_cover_hook,
    build_tiktok_caption,
    export_tiktok_bundle,
    verify_tiktok_safe_zone_png,
)


class TestTikTokGermanyExporter(unittest.TestCase):
    def test_account_and_language_hard_isolation_blocks_cross_fleet_and_non_german_routes(self):
        valid_meta = {
            "title": "Luftentfeuchter im 10 °C Keller: Der echte Strom-Check #Shorts",
            "hook_headline": "10 °C Keller: Kompressor oder Adsorption?",
            "midpoint_badge_hero": "1,97 L/Tag bei 10 °C",
            "beats": ["Unter 15 °C bricht die Entfeuchtung vieler Geräte ein."],
        }
        # Valid German EcoBack guide must pass
        assert_pure_german_ecoback_source("https://getecoback.com/guide/luftentfeuchter-keller.html", valid_meta)

        # Cross-fleet domains & brands MUST be rejected
        for forbidden_url in [
            "https://agiscorecard.com/data-permit",
            "https://siteready.agiscorecard.com/",
            "https://baipiaoji.com/coding-access/",
            "https://thedollscout.com/series.html",
            "https://getecoback.com/en/guide/dehumidifier-drying-clothes-cost.html",
            "https://getecoback.com/zh/agents/",
            "https://getecoback.com/it/calcolatore.html",
            "https://getecoback.com/au/fan-running-cost.html",
            "https://getecoback.com/nl/wonen.html",
        ]:
            with self.assertRaises(ValueError, msg=f"Should block {forbidden_url}"):
                assert_pure_german_ecoback_source(forbidden_url, valid_meta)

        # Cross-site brand mention or CJK text inside script MUST be rejected
        with self.assertRaises(ValueError):
            assert_pure_german_ecoback_source(
                "https://getecoback.com/guide/stromkosten-rechner.html",
                {**valid_meta, "hook_headline": "Teste zuerst SiteReady oder Baipiaoji"},
            )
        with self.assertRaises(ValueError):
            assert_pure_german_ecoback_source(
                "https://getecoback.com/guide/stromkosten-rechner.html",
                {**valid_meta, "title": "白嫖计 AI 额度对比"},
            )

    def test_de_botted_caption_generator_strictly_under_150_chars_with_exact_format(self):
        for domain in [
            "laundry_dehumidifier",
            "ventilation_mold",
            "radiator_thermostat",
            "electric_spot_heating",
            "cooling_summer",
            "power_tariff_water",
        ]:
            cap = build_tiktok_caption(
                {
                    "hook_headline": "Smarte Heizkörperthermostate versprechen 30 % Ersparnis — teurer Fehlkauf im Altbau?",
                    "midpoint_badge_hero": "126 € statt Dauerlauf",
                    "beats": ["Bringen 1.400 Watt im Schlafzimmer wirklich feuchte Wände zum Trocknen?"],
                },
                topic_domain=domain,
            )
            self.assertLessEqual(len(cap), 150, f"Caption too long ({len(cap)}): {cap}")
            self.assertTrue(cap.startswith("Werbung · Eigenes Portal | "), cap)
            self.assertIn(" 👉 Mit eigenen Werten prüfen: getecoback.com/go ", cap)
            self.assertNotIn("https://", cap)
            self.assertNotIn("utm_", cap)
            hashtags = [tok for tok in cap.split() if tok.startswith("#")]
            self.assertEqual(len(hashtags), 3, f"Expected exact 3 German hashtags, got {hashtags} in {cap}")

    def test_cover_hook_max_5_words_and_safe_zone_verifier_catches_intrusions(self):
        hook = build_short_cover_hook(
            {"midpoint_badge_hero": "10 °C Keller-Falle beim Entfeuchter im Winter Test"},
            topic_domain="laundry_dehumidifier",
        )
        self.assertLessEqual(len(hook.split()), 5, hook)
        self.assertIn("10°C", hook)

        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            # Top violation (y=90 < 130)
            bad_top = tdir / "bad_top.png"
            im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
            ImageDraw.Draw(im).rectangle((100, 90, 400, 200), fill=(255, 0, 0, 255))
            im.save(bad_top)
            with self.assertRaises(ValueError):
                verify_tiktok_safe_zone_png(bad_top)

            # Right icon rail violation (x=960 >= 940)
            bad_right = tdir / "bad_right.png"
            im2 = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
            ImageDraw.Draw(im2).rectangle((600, 300, 960, 500), fill=(255, 0, 0, 255))
            im2.save(bad_right)
            with self.assertRaises(ValueError):
                verify_tiktok_safe_zone_png(bad_right)

            # Bottom caption rail violation (y=1700 >= 1640)
            bad_bot = tdir / "bad_bot.png"
            im3 = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
            ImageDraw.Draw(im3).rectangle((100, 1500, 500, 1700), fill=(255, 0, 0, 255))
            im3.save(bad_bot)
            with self.assertRaises(ValueError):
                verify_tiktok_safe_zone_png(bad_bot)

    def test_end_to_end_tiktok_bundle_export_produces_safe_mp4_cover_and_caption(self):
        with tempfile.TemporaryDirectory() as tmp:
            wdir = Path(tmp) / "work"
            out_pack = Path(tmp) / "tiktok_pack"
            wdir.mkdir(parents=True)

            # Synthesize fast 2.5s cached B-roll segments, UI video, and audio in wdir
            fb = wdir / "fb.png"
            render_synthetic_architectural_broll_png(2, variant=1, topic_domain="laundry_dehumidifier", out_png=fb)
            for seg_name in ("bg_s1a.mp4", "bg_s1b.mp4", "bg_s2.mp4", "bg_s3.mp4", "bg_s4.mp4"):
                subprocess.run(
                    [
                        "ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(fb),
                        "-t", "1.2", "-r", "25", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast",
                        str(wdir / seg_name),
                    ],
                    check=True,
                )
            ui_mp4 = wdir / "ui_demo.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "color=c=0xffffff:s=840x1360:r=25:d=1.5",
                    "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast",
                    str(ui_mp4),
                ],
                check=True,
            )
            mix_wav = wdir / "master_mix.wav"
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "sine=frequency=320:duration=6.0",
                    "-ar", "24000", "-ac", "1",
                    str(mix_wav),
                ],
                check=True,
            )

            meta = {
                "title": "Luftentfeuchter im 10 °C Keller: Kompressor vs. Adsorption #Shorts",
                "topic_domain": "laundry_dehumidifier",
                "hook_headline": "10 °C Keller: Warum 20-Liter-Geräte hier scheitern",
                "midpoint_badge_kicker": "10 °C KELLER-MESSUNG",
                "midpoint_badge_hero": "10 °C Keller-Falle",
                "card_heading": "10 °C Keller-Entfeuchter Check",
                "card_left_label": "30 °C LABORWERT",
                "card_left_value": "20,0 L/Tag Werbung",
                "card_left_sub": "Hersteller messen bei 30 °C und 80 % Luftfeuchte.",
                "card_right_label": "REALER 10 °C KELLER",
                "card_right_value": "1,97 L/Tag echt",
                "card_right_sub": "Unter 12 °C gewinnt Adsorption gegen Vereisung.",
                "ui_demo_heading": "Kellertemperatur & Stromkosten prüfen",
                "takeaway_headline": "Erst Kellertemperatur messen",
                "takeaway_bullets": [
                    "Unter 12 °C arbeitet Adsorption stabiler als Kompressor.",
                    "Stromverbrauch in ct/kWh vor dem Kauf nachrechnen.",
                ],
                "beats": [
                    "10 °C im Keller: Warum versagen klassische Entfeuchter genau hier?",
                    "Prospekte messen bei warmen 30 °C im Labor.",
                    "Bei 10 °C bleiben real oft unter 2 Liter pro Tag übrig.",
                    "Im Rechner vergleichst du Kompressor und Adsorption live.",
                    "Tippe auf @ecobackde: Über getecoback punkt com schrägstrich go prüfst du deinen Keller.",
                ],
            }
            render_info = {
                "duration_sec": 6.0,
                "segment_durations": [1.2, 1.2, 1.2, 1.2, 1.2],
                "beat_intervals": [(0.1, 1.1), (1.25, 2.25), (2.4, 3.4), (3.6, 4.6), (4.8, 5.85)],
                "mix_wav": str(mix_wav),
                "ui_capture": {"videoPath": str(ui_mp4), "offsetSec": 0.0},
            }

            manifest = export_tiktok_bundle(
                meta=meta,
                target_url="https://getecoback.com/guide/luftentfeuchter-keller.html",
                angle_index=2,
                render_info=render_info,
                work_dir=wdir,
                out_pack_dir=out_pack,
            )

            self.assertTrue((out_pack / "tiktok_final.mp4").is_file())
            self.assertTrue((out_pack / "tiktok_cover.jpg").is_file())
            self.assertTrue((out_pack / "tiktok_caption.txt").is_file())
            self.assertTrue((out_pack / "tiktok_manifest.json").is_file())

            self.assertTrue(manifest["safe_zone_contract"]["all_overlays_verified"])
            self.assertLessEqual(manifest["cover_hook_word_count"], 5)
            self.assertLessEqual(manifest["caption_char_count"], 150)

            with Image.open(out_pack / "tiktok_cover.jpg") as cover_im:
                self.assertEqual(cover_im.size, (1080, 1920))
            cap_disk = (out_pack / "tiktok_caption.txt").read_text(encoding="utf-8").strip()
            self.assertEqual(cap_disk, manifest["caption"])
            self.assertLessEqual(len(cap_disk), 150)

            parsed_manifest = json.loads((out_pack / "tiktok_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(parsed_manifest["account"], "@ecobackde")
            self.assertEqual(parsed_manifest["SafeZoneTopMin"] if "SafeZoneTopMin" in parsed_manifest else TIKTOK_SAFE_TOP_MIN_Y, 130)
            self.assertEqual(TIKTOK_SAFE_MAX_X, 940)
            self.assertEqual(TIKTOK_SAFE_MAX_Y, 1640)

    def test_caption_never_ends_on_dangling_preposition(self):
        cap = build_tiktok_caption(
            {
                "midpoint_badge_hero": "Nur 0,09 € mit Hygrostat",
                "hook_headline": "Lohnt sich ein Luftentfeuchter für 10 m²?",
            },
            topic_domain="laundry_dehumidifier",
        )
        self.assertLessEqual(len(cap), 150)
        self.assertNotIn(" im?", cap)
        self.assertIn("Nur 0,09 € mit Hygrostat!", cap)


if __name__ == "__main__":
    unittest.main()
