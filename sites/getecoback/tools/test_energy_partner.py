#!/usr/bin/env python3
"""Unit tests for GDPR-compliant German electricity tariff savings estimator."""
import json
from pathlib import Path
import re
import tempfile
import unittest

from build_energy_partner import (
    END,
    START,
    TARGETS,
    inject_html,
    load_config,
)


class EnergyPartnerTest(unittest.TestCase):
    def test_default_repo_config_is_zero_third_party_and_routes_internally(self):
        cfg = load_config()
        self.assertAlmostEqual(cfg["bdew"], 37.0)
        self.assertAlmostEqual(cfg["new_ref"], 29.4)
        self.assertIn("20a", cfg["law_ref"])
        self.assertEqual(cfg["partner_url"], "")
        sample = '<html><body><div class="calc"><button id="sv-go">Go</button><div class="res" id="sv-res" aria-live="polite"></div></div></body></html>'
        once = inject_html(sample, TARGETS["guide/stromvergleich-check.html"][0], "stromvergleich-check", cfg)
        self.assertEqual(once, inject_html(once, TARGETS["guide/stromvergleich-check.html"][0], "stromvergleich-check", cfg))
        self.assertEqual(once.count(START), 1)
        self.assertEqual(once.count(END), 1)
        self.assertIn('href="/stromtarif-werkstatt.html"', once)
        self.assertNotIn('rel="sponsored nofollow noopener"', once)
        # No third-party scripts or nested form controls that could alter tool-experience.mjs
        block = once.split(START, 1)[1].split(END, 1)[0]
        self.assertNotRegex(block, r"<(?:input|select|form|iframe)\b", re.I)
        self.assertNotRegex(block, r"https?://", re.I)

    def test_configured_partner_url_enables_ad_disclosure_and_whitelisted_event(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as fh:
            json.dump(
                {
                    "market": "DE",
                    "updated": "2026-12-09",
                    "bdewBenchmarkCtPerKwh": 37.0,
                    "newCustomerRefCtPerKwh": 29.4,
                    "defaultHouseholdKwh": 2500,
                    "switchLawReference": "EnWG § 20a",
                    "partnerName": "Tarifcheck",
                    "partnerUrl": "https://www.tarifcheck.de/strom/",
                    "fallbackInternalUrl": "/stromtarif-werkstatt.html",
                },
                fh,
            )
            tmp_path = Path(fh.name)
        try:
            cfg = load_config(tmp_path)
            sample = '<html><body><div id="result"></div></body></html>'
            out = inject_html(sample, '<div id="result"></div>', "stromkosten-rechner", cfg)
            block = out.split(START, 1)[1].split(END, 1)[0]
            self.assertIn("Anzeige · Tarifvergleich (Tarifcheck) *", block)
            self.assertIn('href="https://www.tarifcheck.de/strom/"', block)
            self.assertIn('rel="sponsored nofollow noopener"', block)
            self.assertIn("strom_partner_click", block)
            self.assertIn("EnWG § 20a", block)
            self.assertIn("37,0 ct/kWh", block)
            # Still zero external <script src=...> requests before click
            self.assertNotRegex(block, r"<script[^>]+src=", re.I)
        finally:
            tmp_path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
