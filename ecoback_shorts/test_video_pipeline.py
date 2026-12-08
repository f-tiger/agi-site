import subprocess
import tempfile
import unittest
from pathlib import Path

from ecoback_shorts.hybrid_renderer import VOICE_POOL
from ecoback_shorts.run_daily_short import (
    _commercial_tier_score,
    discover_landing_urls,
    pick_next_production_plan,
)
from ecoback_shorts.video_qa import verify_video_ready_for_publish


class TestEcoBackVideoPipelineAndQaGates(unittest.TestCase):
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
        # First candidate in winter must be a Tier-S winter money page (not trivia like fenster-beschlagen-aussen)
        self.assertTrue(
            any(k in urls[0] for k in ("waeschetrockner-oder-luftentfeuchter", "smarte-heizkoerperthermostate", "heizung-")),
            f"Expected Tier-S winter money page first, got {urls[0]}",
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
            seen_archetypes.append(plan["visual_archetype_id"])

            prev_angle = plan["angle_index"]
            prev_voice = voice_name
            history["published_urls"].append(plan["target_url"])
            history["records"].append(
                {
                    "video_id": f"vid_{step}",
                    "guide_url": plan["target_url"],
                    "title": f"Test Episode {step} Heizkosten Berechnung #Shorts",
                    "angle_index": plan["angle_index"],
                    "voice": voice_name,
                    "visual_archetype": plan["visual_archetype_id"],
                    "pipeline_version": "hybrid-4scene-32s-v2",
                }
            )

        self.assertEqual(len(set(seen_archetypes)), 8, "All 8 visual archetypes must rotate cleanly")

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

            # 2. Fault B: 30-second SILENT video MUST be blocked by Gate 2
            silent_30s = tdir / "bad_silent.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc=size=1080x1920:rate=25:duration=30",
                    "-f", "lavfi", "-i", "aevalsrc=0:d=30",
                    "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    str(silent_30s),
                ],
                check=True,
            )
            rep_silent = verify_video_ready_for_publish(
                silent_30s,
                {"title": "Frischer Titel Zwei #Shorts", "beats": ["Eins"]},
                {"records": []},
                tdir / "qa_silent",
                enable_gemini_critic=False,
            )
            self.assertFalse(rep_silent["passed"])
            self.assertTrue(any("gate2_audio" in x for x in rep_silent["blocking_issues"]))

            # 3. Fault C: 30-second STATIC single-color slideshow MUST be blocked by Gate 3
            static_30s = tdir / "bad_static.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "color=c=0x1e293b:s=1080x1920:r=25:d=30",
                    "-f", "lavfi", "-i", "sine=frequency=320:duration=30",
                    "-af", "volume=-15dB",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    str(static_30s),
                ],
                check=True,
            )
            rep_static = verify_video_ready_for_publish(
                static_30s,
                {"title": "Frischer Titel Drei #Shorts", "beats": ["Eins"]},
                {"records": []},
                tdir / "qa_static",
                enable_gemini_critic=False,
            )
            self.assertFalse(rep_static["passed"])
            self.assertTrue(any("gate3_four_scene" in x for x in rep_static["blocking_issues"]))

            # 4. Fault D: Duplicate / near-clone title MUST be blocked by Gate 4
            rep_clone = verify_video_ready_for_publish(
                static_30s,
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


if __name__ == "__main__":
    unittest.main()
