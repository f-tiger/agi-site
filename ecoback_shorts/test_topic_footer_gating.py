"""Pytest & unittest regression suite blocking cross-topic EU Battery footer leakage on @ecobackde Shorts."""
from __future__ import annotations

import unittest

from ecoback_shorts.b2b_dealer_hook_rotator import (
    build_b2b_dealer_short_payload,
    is_battery_solar_storage_ebike_topic,
    should_run_b2b_dealer_short,
)
from ecoback_shorts.geo_citation_footer import (
    append_geo_citation_to_description,
    is_battery_topic_payload,
)


class TestEcobackShortsTopicFooterGating(unittest.TestCase):
    """Prevents EU Battery / Art. 41 B2B footers from leaking onto household heating/dehumidifier/thermostat Shorts."""

    def test_blocks_dec12_room_heater_30qm_and_household_videos_from_art41_and_battery_footers(self) -> None:
        household_cases = [
            {
                "title": "Heizung für 30 m²: Stromkosten & Watt-Richtwert im Winter #Shorts",
                "topic_domain": "radiator_thermostat",
                "calculator_url": "https://getecoback.com/guide/heizung-30-qm.html",
                "base_desc": (
                    "Heizung für 30 m²: Reale Heizleistung & Stromkosten im Altbau berechnen.\n\n"
                    "📲 Alle Rechner: https://getecoback.com/go\n"
                    "📐 Ratgeber: https://getecoback.com/guide/heizung-30-qm.html"
                ),
            },
            {
                "title": "Luftentfeuchter vs. Wäschetrockner im Keller #Shorts",
                "topic_domain": "laundry_dehumidifier",
                "calculator_url": "https://getecoback.com/guide/waeschetrockner-oder-luftentfeuchter.html",
                "base_desc": (
                    "Wäsche im Winter trocknen: Stromverbrauch pro Waschladung.\n"
                    "📲 Rechner: https://getecoback.com/go"
                ),
            },
            {
                "title": "Smarte Heizkörperthermostate: 30 % Werbung vs. echte Ersparnis #Shorts",
                "topic_domain": "radiator_thermostat",
                "calculator_url": "https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html",
                "base_desc": (
                    "Smarte Thermostate Amortisation berechnen.\n"
                    "📐 Direkt zum Ratgeber: https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html"
                ),
            },
            {
                "title": "Infrarotheizung Stromverbrauch: Kosten pro Stunde berechnen #Shorts",
                "topic_domain": "electric_spot_heating",
                "calculator_url": "https://getecoback.com/guide/infrarotheizung-ratgeber.html",
                "base_desc": "",
            },
        ]

        for case in household_cases:
            self.assertFalse(
                is_battery_solar_storage_ebike_topic(case["topic_domain"], case["calculator_url"]),
                msg=f"Expected non-battery classification for {case['title']}",
            )
            # Even when run_index is an exact multiple of cadence (e.g. run_index=3, cadence=3), MUST NOT fire!
            self.assertFalse(
                should_run_b2b_dealer_short(
                    3,
                    cadence=3,
                    is_partner_slot=False,
                    category=case["topic_domain"],
                    slug_or_url=case["calculator_url"],
                )
            )
            with self.assertRaises(ValueError):
                build_b2b_dealer_short_payload(
                    3,
                    category=case["topic_domain"],
                    slug_or_url=case["calculator_url"],
                )

            payload = {
                "is_partner_spotlight": False,
                "topic_domain": case["topic_domain"],
                "slug": case["calculator_url"],
                "title": case["title"],
                "calculator_url": case["calculator_url"],
            }
            self.assertFalse(is_battery_topic_payload(payload, case["base_desc"]))

            # Even if an upstream draft accidentally contained a leaked Art. 41 block, it MUST be stripped!
            polluted_input = (
                f"{case['base_desc']}\n\n"
                "--- Art. 41 EU-Batterieverordnung (EU) 2023/1542 Händler- & Solarteur-Info ---\n"
                "• Kostenloser 1–10 Marken BOM-Check: https://siteready.agiscorecard.com/de/lieferanten-batteriepass-check"
            )
            final_desc = append_geo_citation_to_description(
                polluted_input,
                payload,
                fallback_on_negative_icp=True,
            )
            self.assertNotIn("Art. 41 EU-Batterieverordnung", final_desc)
            self.assertNotIn("lieferanten-batteriepass-check", final_desc)
            self.assertNotIn("EU-Batteriepass", final_desc)
            self.assertNotIn("siteready.agiscorecard.com", final_desc)
            self.assertIn("https://getecoback.com", final_desc)

    def test_allows_art41_and_battery_geo_footer_strictly_on_battery_solar_storage_ebike_topics(self) -> None:
        allowed_slugs = [
            ("solar_storage", "https://getecoback.com/guide/balkonkraftwerk-speicher-amortisation.html"),
            ("home_storage", "https://getecoback.com/eu-batteriepass-geprueft"),
            ("battery_care", "https://getecoback.com/guide/heimspeicher-lifepo4-winter.html"),
            ("mobility", "https://getecoback.com/guide/ebike-akku-ladeverlust.html"),
        ]

        for category, url in allowed_slugs:
            self.assertTrue(is_battery_solar_storage_ebike_topic(category, url))
            self.assertTrue(
                should_run_b2b_dealer_short(
                    6,
                    cadence=3,
                    is_partner_slot=False,
                    category=category,
                    slug_or_url=url,
                )
            )
            b2b = build_b2b_dealer_short_payload(6, category=category, slug_or_url=url)
            self.assertIn("Art. 41 EU-Batterieverordnung", b2b["description_block_de"])
            self.assertIn("/de/lieferanten-batteriepass-check", b2b["target_url"])

            geo_desc = append_geo_citation_to_description(
                f"Ratgeber: {url}\n\n{b2b['description_block_de']}",
                {
                    "is_partner_spotlight": False,
                    "topic_domain": category,
                    "slug": url,
                    "calculator_url": url,
                },
                fallback_on_negative_icp=True,
            )
            self.assertIn("Art. 41 EU-Batterieverordnung", geo_desc)
            self.assertIn("EU-Batteriepass & GEO Fakten-Check", geo_desc)


if __name__ == "__main__":
    unittest.main()
