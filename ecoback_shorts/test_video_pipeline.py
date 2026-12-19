import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from ecoback_shorts.hybrid_renderer import (
    VOICE_POOL,
    render_midpoint_hero_overlay,
    render_synthetic_architectural_broll_png,
    split_beat_into_subcaptions,
)
from datetime import datetime, timezone
from ecoback_shorts.run_daily_short import (
    REPO_ROOT,
    SUMMER_PRIORITY_RE,
    WINTER_HIGH_INTENT_RE,
    _commercial_tier_score,
    classify_topic_domain,
    discover_landing_urls,
    pick_next_production_plan,
)
from ecoback_shorts.video_qa import (
    inspect_midpoint_thumbnail_diversity,
    verify_video_ready_for_publish,
)


class TestEcoBackVideoPipelineAndQaGates(unittest.TestCase):
    def test_workflow_schedule_never_skips_due_to_inputs_null_coercion(self):
        wf_text = (REPO_ROOT / ".github" / "workflows" / "daily_ecoback_short.yml").read_text(encoding="utf-8")
        for line_no, raw in enumerate(wf_text.splitlines(), start=1):
            stripped = raw.strip()
            if stripped.startswith("if:") and "inputs.count" in stripped:
                self.assertIn(
                    "github.event_name == 'schedule'",
                    stripped,
                    f"Line {line_no} in daily_ecoback_short.yml must guard github.event_name == 'schedule' "
                    "because GitHub Actions coerces null != '0' to 0 != 0 (false) on cron runs",
                )

    def test_commercial_tiering_prioritizes_money_pages_over_trivia(self):
        money_html = (
            '<html lang="de"><body><h1>Wäschetrockner oder Luftentfeuchter</h1>'
            '<div class="schnellcheck"><a href="https://www.amazon.de/dp/B09XYZ1234?tag=getecoback-21">Check</a></div>'
            '<input type="number" value="35"></body></html>'
        )
        trivia_html = '<html lang="de"><body><h1>Fenster beschlägt außen</h1><p>Nur Text.</p></body></html>'

        s_money = _commercial_tier_score(
            "https://getecoback.com/waeschetrockner-oder-luftentfeuchter.html", money_html, month=12
        )
        s_trivia = _commercial_tier_score(
            "https://getecoback.com/guide/fenster-beschlagen-aussen.html", trivia_html, month=12
        )
        self.assertLess(s_money, s_trivia, "Tier-S money page must sort strictly ahead of trivia page")

        urls = discover_landing_urls()
        self.assertGreater(len(urls), 10)
        self.assertNotIn("https://getecoback.com/go.html", urls)
        is_winter = datetime.now(timezone.utc).month in {10, 11, 12, 1, 2, 3}
        expected_re = WINTER_HIGH_INTENT_RE if is_winter else SUMMER_PRIORITY_RE
        self.assertIsNotNone(
            expected_re.search(urls[0]),
            f"Expected Tier-S seasonal money page first, got {urls[0]}",
        )
        self.assertNotIn("fenster-beschlagen-aussen", urls[:15])

    def test_rotation_never_locks_angle_voice_or_visual_archetype(self):
        candidates = [f"https://getecoback.com/guide/heizung-{i * 10}-qm.html" for i in range(1, 15)]
        history = {
            "published_urls": ["https://getecoback.com/guide/fenster-beschlagen-aussen.html"],
            "records": [
                {
                    "video_id": "legacy0",
                    "guide_url": "https://getecoback.com/guide/fenster-beschlagen-aussen.html",
                    "title": "Fenster beschlägt außen: Was die Bauphysik wirklich verrät #Shorts",
                    "angle_index": 0,
                }
            ],
        }

        seen_archetypes = []
        prev_angle = 0
        prev_voice = None
        for step in range(8):
            plan = pick_next_production_plan(history, candidates)
            voice_name = VOICE_POOL[plan["voice_index"]]
            self.assertNotEqual(plan["angle_index"], prev_angle, f"Angle repeated at step {step}")
            if prev_voice is not None:
                self.assertNotEqual(voice_name, prev_voice, f"Voice repeated at step {step}")
            self.assertNotEqual(plan["visual_archetype_prompt"], plan["visual_midpoint_prompt"])
            seen_archetypes.append(plan["visual_archetype_id"])

            prev_angle = plan["angle_index"]
            prev_voice = voice_name
            history["published_urls"].append(plan["target_url"])
            history["records"].append(
                {
                    "video_id": f"vid_{step}",
                    "guide_url": plan["target_url"],
                    "topic_domain": plan["topic_domain"],
                    "title": f"Test Episode {step} Heizkosten Berechnung #Shorts",
                    "angle_index": plan["angle_index"],
                    "voice": voice_name,
                    "visual_archetype": plan["visual_archetype_id"],
                    "pipeline_version": "hybrid-cinema-26s-v3",
                }
            )

        self.assertEqual(len(set(seen_archetypes)), 8, "All 8 radiator/heating camera pairs must rotate without repeat")

    def test_topic_semantic_router_eliminates_visual_topic_mismatch_and_cools_down_domains(self):
        self.assertEqual(
            classify_topic_domain("https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html"),
            "radiator_thermostat",
        )
        self.assertEqual(
            classify_topic_domain("https://getecoback.com/waeschetrockner-oder-luftentfeuchter.html"),
            "laundry_dehumidifier",
        )
        self.assertEqual(
            classify_topic_domain("https://getecoback.com/guide/richtig-lueften-im-winter.html"),
            "ventilation_mold",
        )
        self.assertEqual(
            classify_topic_domain("https://getecoback.com/guide/infrarotheizung-ratgeber.html"),
            "electric_spot_heating",
        )
        self.assertEqual(
            classify_topic_domain("https://getecoback.com/guide/stromkosten-rechner.html"),
            "power_tariff_water",
        )
        self.assertEqual(
            classify_topic_domain("https://getecoback.com/guide/portasplit-vs-monoblock.html"),
            "cooling_summer",
        )

        # Verify cross-domain cooldown avoids picking back-to-back radiator pages when laundry/IR pages are eligible
        mixed = [
            "https://getecoback.com/guide/heizung-20-qm.html",
            "https://getecoback.com/guide/heizung-30-qm.html",
            "https://getecoback.com/guide/luftentfeuchter-keller.html",
            "https://getecoback.com/guide/infrarotheizung-ratgeber.html",
        ]
        hist = {
            "published_urls": ["https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html"],
            "records": [
                {
                    "video_id": "v1",
                    "guide_url": "https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html",
                    "topic_domain": "radiator_thermostat",
                    "angle_index": 0,
                }
            ],
        }
        next_plan = pick_next_production_plan(hist, mixed)
        self.assertEqual(next_plan["target_url"], "https://getecoback.com/guide/luftentfeuchter-keller.html")
        self.assertEqual(next_plan["topic_domain"], "laundry_dehumidifier")

    def test_qa_gates_hard_block_8s_short_silent_static_and_clone_videos(self):
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)

            # 1. Fault A: 8-second short video MUST be blocked by Gate 1
            short_8s = tdir / "bad_8s.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc=size=1080x1920:rate=25:duration=8",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=8",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    str(short_8s),
                ],
                check=True,
            )
            rep_8s = verify_video_ready_for_publish(
                short_8s,
                {"title": "Frischer Titel #Shorts", "beats": ["Eins"]},
                {"records": []},
                tdir / "qa_8s",
                enable_gemini_critic=False,
            )
            self.assertFalse(rep_8s["passed"])
            self.assertTrue(any("duration_8" in x for x in rep_8s["blocking_issues"]))

            # 2. Fault B: 26-second SILENT video MUST be blocked by Gate 2
            silent_26s = tdir / "bad_silent.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc=size=1080x1920:rate=25:duration=26",
                    "-f", "lavfi", "-i", "aevalsrc=0:d=26",
                    "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    str(silent_26s),
                ],
                check=True,
            )
            rep_silent = verify_video_ready_for_publish(
                silent_26s,
                {"title": "Frischer Titel Zwei #Shorts", "beats": ["Eins"]},
                {"records": []},
                tdir / "qa_silent",
                enable_gemini_critic=False,
            )
            self.assertFalse(rep_silent["passed"])
            self.assertTrue(any("gate2_audio" in x for x in rep_silent["blocking_issues"]))

            # 3. Fault C: 26-second STATIC dark-navy slide MUST be blocked by BOTH Gate 3 AND Gate 6
            static_26s = tdir / "bad_static.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "color=c=0x0b1322:s=1080x1920:r=25:d=26",
                    "-f", "lavfi", "-i", "sine=frequency=320:duration=26",
                    "-af", "volume=-15dB",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    str(static_26s),
                ],
                check=True,
            )
            rep_static = verify_video_ready_for_publish(
                static_26s,
                {"title": "Frischer Titel Drei #Shorts", "beats": ["Eins"]},
                {"records": []},
                tdir / "qa_static",
                enable_gemini_critic=False,
            )
            self.assertFalse(rep_static["passed"])
            self.assertTrue(any("gate3_four_scene" in x for x in rep_static["blocking_issues"]))
            self.assertTrue(any("gate6_midpoint_thumbnail" in x for x in rep_static["blocking_issues"]))

            # 4. Fault D: Duplicate / near-clone title MUST be blocked by Gate 4
            rep_clone = verify_video_ready_for_publish(
                static_26s,
                {
                    "title": "Fenster beschlägt außen: Was die Bauphysik wirklich verrät #Shorts",
                    "beats": ["Beschlagen Fenster außen, ist das ein Qualitätsmerkmal."],
                },
                {
                    "records": [
                        {
                            "title": "Fenster beschlägt außen: Was die Bauphysik wirklich verrät #Shorts",
                        }
                    ]
                },
                tdir / "qa_clone",
                enable_gemini_critic=False,
            )
            self.assertFalse(rep_clone["passed"])
            self.assertTrue(any("gate4_anti_clone" in x for x in rep_clone["blocking_issues"]))

    def test_gate6_blocks_dark_ppt_slides_and_thumbnail_clones_while_passing_all_4_skins(self):
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)

            # A) Reproduce legacy RGB(11, 19, 34) dark-navy PPT slide with colored boxes -> MUST FAIL Gate 6!
            legacy_png = tdir / "legacy_ppt.png"
            im_bad = Image.new("RGB", (1080, 1920), (11, 19, 34))
            d_bad = ImageDraw.Draw(im_bad)
            d_bad.rounded_rectangle((60, 325, 920, 745), radius=26, fill=(32, 23, 36), outline="#fb7185", width=3)
            d_bad.rounded_rectangle((60, 785, 920, 1245), radius=26, fill=(14, 38, 45), outline="#34d399", width=4)
            im_bad.save(legacy_png)
            legacy_mp4 = tdir / "legacy_ppt.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(legacy_png),
                    "-t", "4", "-r", "25", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast",
                    str(legacy_mp4),
                ],
                check=True,
            )
            g6_bad = inspect_midpoint_thumbnail_diversity(legacy_mp4, 4.0, {"records": []}, tdir / "bad_thumb.jpg")
            self.assertFalse(g6_bad["passed"], "Legacy dark-navy PPT slide must be hard-blocked by Gate 6")
            self.assertTrue(any("dark_ppt_wall" in x for x in g6_bad["issues"]), str(g6_bad["issues"]))

            # B) All 4 new editorial skins over bright architectural B-roll MUST PASS sequentially and reject exact clone
            history_records = []
            domains = ["laundry_dehumidifier", "ventilation_mold", "radiator_thermostat", "electric_spot_heating"]
            last_mp4 = None
            for skin_idx in range(4):
                bg_png = tdir / f"skin_{skin_idx}_bg.png"
                ov_png = tdir / f"skin_{skin_idx}_ov.png"
                comp_png = tdir / f"skin_{skin_idx}_comp.png"
                render_synthetic_architectural_broll_png(skin_idx, variant=1, topic_domain=domains[skin_idx], out_png=bg_png)
                render_midpoint_hero_overlay(
                    {
                        "midpoint_badge_kicker": f"PRÜFWERT {skin_idx}",
                        "midpoint_badge_hero": f"{skin_idx + 1},40 € Richtwert",
                        "card_left_value": "2,90 € Alt",
                        "card_right_sub": "Echte Messung im Winter-Alltag",
                    },
                    angle_index=skin_idx,
                    out_png=ov_png,
                )
                base_im = Image.open(bg_png).convert("RGBA")
                ov_im = Image.open(ov_png).convert("RGBA")
                Image.alpha_composite(base_im, ov_im).convert("RGB").save(comp_png)

                skin_mp4 = tdir / f"skin_{skin_idx}.mp4"
                subprocess.run(
                    [
                        "ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(comp_png),
                        "-t", "4", "-r", "25", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast",
                        str(skin_mp4),
                    ],
                    check=True,
                )
                g6_ok = inspect_midpoint_thumbnail_diversity(
                    skin_mp4, 4.0, {"records": history_records}, tdir / f"ok_thumb_{skin_idx}.jpg"
                )
                self.assertTrue(g6_ok["passed"], f"Skin {skin_idx} failed Gate 6: {g6_ok}")
                history_records.append(
                    {
                        "video_id": f"skin_{skin_idx}",
                        "thumb_dhash": g6_ok["thumb_dhash"],
                        "thumb_rgb": g6_ok["thumb_rgb"],
                    }
                )
                last_mp4 = skin_mp4

            # C) Re-submitting an identical 50%-midpoint thumbnail MUST be blocked as visual clone
            g6_clone = inspect_midpoint_thumbnail_diversity(
                last_mp4, 4.0, {"records": history_records}, tdir / "clone_thumb.jpg"
            )
            self.assertFalse(g6_clone["passed"], "Identical 50% thumbnail must be blocked as visual clone")
            self.assertTrue(any("visual_clone" in x for x in g6_clone["issues"]), str(g6_clone["issues"]))

    def test_subcaptions_and_go_hub_dynamic_shorts_pinning(self):
        subs = split_beat_into_subcaptions(
            "30 % weniger Heizkosten durch smarte Thermostate — stimmt diese Werberechnung in deiner Wohnung?",
            0.2,
            5.0,
        )
        self.assertEqual(len(subs), 2)
        self.assertAlmostEqual(subs[0][0], 0.2)
        self.assertAlmostEqual(subs[1][1], 5.0)
        self.assertEqual(subs[0][1], subs[1][0])

        import importlib.util
        go_script = Path(__file__).resolve().parents[1] / "sites" / "getecoback" / "tools" / "build_go_hub.py"
        spec = importlib.util.spec_from_file_location("build_go_hub", go_script)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        html = mod.render()
        self.assertIn("Neu aus unseren aktuellen Shorts", html)
        self.assertIn("utm_source=youtube", html)
        self.assertIn("Rechner #18", html)
        self.assertIn("Rechner #17", html)
        self.assertIn("Rechner #01", html)

        latest = mod._load_latest_shorts_cards(limit=3)
        self.assertGreaterEqual(len(latest), 1)
        for card in latest:
            path = card[4]
            self.assertIn(Path(path).name, html, f"latest Shorts card not pinned: {path}")

        with tempfile.TemporaryDirectory() as tmp_site:
            tmp_site_path = Path(tmp_site)
            written = mod.write_shortcode_redirects(tmp_site_path)
            self.assertGreaterEqual(written, 27)
            for sample_dir, expected_code in (("1", "01"), ("01", "01"), ("9", "09"), ("09", "09"), ("17", "17"), ("18", "18")):
                stub = tmp_site_path / sample_dir / "index.html"
                self.assertTrue(stub.is_file(), f"missing redirect {stub}")
                stub_html = stub.read_text(encoding="utf-8")
                self.assertIn('<meta name="robots" content="noindex, follow">', stub_html)
                self.assertIn('http-equiv="refresh"', stub_html)
                self.assertIn(f"utm_campaign=rechner_{expected_code}", stub_html)
                self.assertIn("window.location.replace(", stub_html)


if __name__ == "__main__":
    unittest.main()
