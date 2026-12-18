"""Topic / title diversity rules for the daily EcoBack Short (no network, no rendering)."""
import json
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from ecoback_shorts import run_daily_short as m

HISTORY = Path(__file__).resolve().parent / "published_history.json"


class _December(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 12, 12, 12, 0, tzinfo=tz or timezone.utc)


def _real_history() -> dict:
    return json.loads(HISTORY.read_text(encoding="utf-8"))


class TopicDiversityTest(unittest.TestCase):
    def test_series_stem_merges_room_size_sequels(self):
        self.assertEqual(m.series_stem("https://getecoback.com/guide/heizung-20-qm.html"), "heizung-qm")
        self.assertEqual(m.series_stem("https://getecoback.com/guide/heizung-30-qm.html"), "heizung-qm")
        self.assertNotEqual(
            m.series_stem("https://getecoback.com/guide/luftentfeuchter-20-qm.html"),
            m.series_stem("https://getecoback.com/guide/heizung-20-qm.html"),
        )

    def test_mobile_ac_brand_pages_are_cooling_not_costs(self):
        for slug in ("delonghi-pinguino-vergleich", "aeg-chillflex-pro-test", "coolizi-erfahrungen", "epicooler-erfahrungen"):
            self.assertEqual(m.classify_topic_domain(f"https://getecoback.com/guide/{slug}.html"), "cooling_summer", slug)

    def test_next_plan_after_real_history_leaves_heating_and_sequels(self):
        hist = _real_history()
        last_dom = hist["records"][-1].get("topic_domain") or m.classify_topic_domain(hist["records"][-1]["guide_url"])
        with mock.patch.object(m, "datetime", _December):
            cands = m.discover_landing_urls()
            plan = m.pick_next_production_plan(hist, cands)
        dom = plan["topic_domain"]
        self.assertNotEqual(m.TOPIC_FAMILIES[dom], m.TOPIC_FAMILIES[last_dom], plan["target_url"])
        recent_stems = {m.series_stem(r["guide_url"]) for r in hist["records"][-12:]}
        self.assertNotIn(m.series_stem(plan["target_url"]), recent_stems, plan["target_url"])
        self.assertNotEqual(dom, "cooling_summer")

    def test_twelve_step_simulation_never_repeats_family_stem_or_goes_off_season(self):
        hist = _real_history()
        hist = {"records": list(hist["records"]), "published_urls": list(hist.get("published_urls") or [])}
        picked = []
        with mock.patch.object(m, "datetime", _December):
            cands = m.discover_landing_urls()
            for step in range(12):
                plan = m.pick_next_production_plan(hist, cands)
                picked.append(plan)
                hist["records"].append(
                    {
                        "video_id": f"sim{step}",
                        "guide_url": plan["target_url"],
                        "topic_domain": plan["topic_domain"],
                        "title": f"Sim {step}",
                        "angle_index": plan["angle_index"],
                        "creative_index": plan["creative_index"],
                        "title_formula": m.TITLE_FORMULAS[plan["title_formula_index"]]["id"],
                    }
                )
        fams = [m.TOPIC_FAMILIES[p["topic_domain"]] for p in picked]
        for a, b in zip(fams, fams[1:]):
            self.assertNotEqual(a, b, f"same topic family back-to-back: {fams}")
        stems = [m.series_stem(p["target_url"]) for p in picked]
        self.assertEqual(len(stems), len(set(stems)), f"room-size sequel repeated: {stems}")
        self.assertNotIn("cooling_summer", [p["topic_domain"] for p in picked])
        formulas = [p["title_formula_index"] for p in picked]
        for i in range(1, len(formulas)):
            self.assertNotIn(formulas[i], formulas[max(0, i - 3):i], f"title formula repeated within 3: {formulas}")


class TitleDedupeTest(unittest.TestCase):
    RECENT = [
        "Heizung für 20 m²: Die teure Feuchtigkeits-Falle im Schlafzimmer | EcoBack #Shorts",
        "Infrarotheizung Stromverbrauch: Kosten pro Stunde berechnen #Shorts",
        "Dauerkipp vs. Stoßlüften: Der 14 °C Schimmel-Schock im Winter | EcoBack #Shorts",
    ]

    def test_room_size_sequel_title_is_flagged(self):
        self.assertTrue(m.find_title_near_duplicate("Heizung für 30 m² berechnen: Stromkosten & Watt-Falle im Altbau #Shorts", self.RECENT))
        self.assertTrue(m.find_title_near_duplicate("Heizung für 40 m²: Die teure Kälte-Falle im Wohnzimmer #Shorts", self.RECENT))

    def test_genuinely_new_titles_pass(self):
        for t in (
            "Wohin mit 2 Litern Wasser? Wäsche trocknen im Bad im Check #Shorts",
            "Lohnt sich eine Sparbrause? 0,38 € pro Dusche nachgerechnet #Shorts",
            "Mythos Thermovorhang: Bringt er im Altbau wirklich etwas? #Shorts",
        ):
            self.assertEqual(m.find_title_near_duplicate(t, self.RECENT), "", t)

    def test_formula_rotation_skips_last_three(self):
        ids = [f["id"] for f in m.TITLE_FORMULAS]
        idx = m.pick_title_formula_index(0, ids[:3])
        self.assertNotIn(m.TITLE_FORMULAS[idx]["id"], ids[:3])

    def test_above_fold_description_prepends_go_youtube_and_is_idempotent(self):
        url = "https://getecoback.com/guide/heizung-30-qm.html"
        out = m.ensure_above_fold_description("Kurze Zusammenfassung der Stromkosten.", url, has_calculator=True)
        lines = out.splitlines()
        self.assertIn(m.BIO_GO_YOUTUBE_URL, lines[0])
        self.assertIn(url, lines[1])
        self.assertEqual(m.ensure_above_fold_description(out, url, has_calculator=True), out)

    def test_high_euro_winter_duels_outrank_low_pain_micro_topics(self):
        sample_html = '<input type="number"><a href="https://www.amazon.de/dp/B0BWFPKH28?tag=getecoback-21">Check</a>'
        duel_score = m._commercial_tier_score(
            "https://getecoback.com/guide/heizkosten-vergleich-rechner.html",
            sample_html,
            month=12,
        )
        micro_score = m._commercial_tier_score(
            "https://getecoback.com/guide/lichterkette-stromkosten.html",
            sample_html,
            month=12,
        )
        self.assertLess(duel_score, micro_score, "High-Euro winter comparison must rank ahead of fairy-light trivia")

    def test_empirical_public_view_deltas_boost_winners_within_bounds(self):
        sample_html = '<input type="number"><a href="https://www.amazon.de/dp/B0BWFPKH28?tag=getecoback-21">Check</a>'
        url = "https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html"
        base = m._commercial_tier_score(url, sample_html, month=12, empirical_domain_deltas={})
        boosted = m._commercial_tier_score(
            url, sample_html, month=12, empirical_domain_deltas={"radiator_thermostat": 3}
        )
        penalized = m._commercial_tier_score(
            url, sample_html, month=12, empirical_domain_deltas={"radiator_thermostat": -2}
        )
        clamped = m._commercial_tier_score(
            url, sample_html, month=12, empirical_domain_deltas={"radiator_thermostat": 99}
        )
        self.assertLess(boosted[0], base[0])
        self.assertGreater(penalized[0], base[0])
        self.assertEqual(clamped[0], base[0] - 4, "Empirical boost must clamp at +4")


if __name__ == "__main__":
    unittest.main()
