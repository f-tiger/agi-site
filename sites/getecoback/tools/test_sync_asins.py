#!/usr/bin/env python3
"""Unit tests for tools/sync_asins.py 5-gate verifier, SigV4 signer & self-healing sync."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest

import sync_asins as S


class FakeBrowserResolver:
    def __init__(self, search_map: dict[str, list[str]], dp_map: dict[str, dict]):
        self.search_map = search_map
        self.dp_map = dp_map
        self.amazon_blocked = False
        self.serp_blocked = False

    def discover_candidates(self, query: str, candidate_hint: str | None = None, concise_query: str | None = None) -> list[str]:
        out = []
        if candidate_hint:
            out.append(candidate_hint)
        for a in self.search_map.get(query, []):
            if a not in out:
                out.append(a)
        if len(out) < 2 and concise_query:
            for a in self.search_map.get(concise_query, []):
                if a not in out:
                    out.append(a)
        return out

    def fetch_dp(self, asin: str) -> dict:
        return self.dp_map.get(
            asin,
            {"asin": asin, "status": 404, "title": "", "details": "", "is_bot": False, "unavailable": True},
        )


class SyncAsinsTest(unittest.TestCase):
    def test_gate1_strips_sponsored_cards_from_search_html(self):
        html = """
        <div data-component-type="s-search-result" data-asin="B0SPONSOR1" class="s-result-item AdHolder">
          <span>Gesponsert</span><h2>MeacoDry Arete One 20L</h2>
        </div>
        <div data-component-type="s-search-result" data-asin="B0SPONSOR2" class="s-result-item">
          <div data-component-type="sp-sponsored-result"><span>Gesponsert</span></div>
        </div>
        <div data-component-type="s-search-result" data-asin="B0ORGANIC1" class="s-result-item">
          <h2>MeacoDry Arete One 20L Luftentfeuchter</h2>
        </div>
        """
        self.assertEqual(S.extract_organic_asins_from_search_html(html), ["B0ORGANIC1"])

    def test_gate2_rejects_404_503_captcha_and_unavailable_pages(self):
        spec = {"id": "comfee", "name": "Comfee MDDF-20DEN7", "brand": "Comfee", "query": "Comfee MDDF-20DEN7"}
        for bad in (
            {"status": 404, "title": "", "is_bot": False, "unavailable": True},
            {"status": 503, "title": "Tut uns Leid!", "is_bot": True, "unavailable": False},
            {"status": 200, "title": "Robot Check", "is_bot": False, "unavailable": False},
            {"status": 200, "title": "Comfee MDDF-20DEN7 Luftentfeuchter 20L", "is_bot": False, "unavailable": True},
        ):
            ok, reason, gates = S.verify_candidate(spec, bad)
            self.assertFalse(ok, reason)
            self.assertFalse(gates["gate2_live_dp_200"])

    def test_gate3_discriminates_brand_capacity_series_and_negative_variants(self):
        # 20L != 12L / 25L / ABC
        meaco20 = {
            "id": "meaco-one-20",
            "name": "MeacoDry Arete One 20L",
            "brand": "Meaco",
            "variant": "",
            "query": "MeacoDry Arete One 20L",
        }
        ok, _, _ = S.verify_candidate(meaco20, {"status": 200, "title": "MeacoDry Arete One 20L Luftentfeuchter & Luftreiniger"})
        self.assertTrue(ok)
        for wrong_title in (
            "MeacoDry Arete One 12L Luftentfeuchter",
            "MeacoDry Arete One 25L Luftentfeuchter",
            "Meaco MeacoDry ABC 20L Kompressor-Luftentfeuchter",
            "Trotec Arete One 20L Luftentfeuchter",
        ):
            ok, reason, _ = S.verify_candidate(meaco20, {"status": 200, "title": wrong_title})
            self.assertFalse(ok, f"Should reject {wrong_title}: {reason}")

        # SC 3 != SC 2
        sc3 = {
            "id": "kaercher-sc3-easyfix",
            "name": "Kärcher SC 3 EasyFix",
            "brand": "Kärcher",
            "variant": "SC 3 EasyFix 1.513-650.0",
            "query": "Kärcher SC 3 EasyFix 1.513-650.0",
        }
        self.assertTrue(S.verify_candidate(sc3, {"status": 200, "title": "Kärcher Dampfreiniger SC 3 EasyFix", "details": "1.513-650.0"})[0])
        self.assertFalse(S.verify_candidate(sc3, {"status": 200, "title": "Kärcher Dampfreiniger SC 2 EasyFix"})[0])

        # AF550EU != AF180EU
        af550 = {
            "id": "ninja-af550eu",
            "name": "Ninja FlexDrawer AF550EU",
            "brand": "Ninja",
            "variant": "AF550EU",
            "query": "Ninja FlexDrawer AF550EU 6.6 L Heissluftfritteuse",
        }
        self.assertTrue(S.verify_candidate(af550, {"status": 200, "title": "Ninja Foodi FlexDrawer Heißluftfritteuse AF550EU, 6,6 L / 10,4 L"})[0])
        self.assertFalse(S.verify_candidate(af550, {"status": 200, "title": "Ninja MAX PRO Heißluftfritteuse AF180EU, 6,2 L"})[0])

        # Negative sibling clause from product-catalog.json ("nicht Core 300 oder Core 300S Pro")
        levoit = {
            "id": "levoit-core-300s",
            "name": "Levoit Core 300S",
            "brand": "Levoit",
            "variant": "Core 300S; nicht Core 300 oder Core 300S Pro",
            "query": "Levoit Core 300S Luftreiniger",
        }
        self.assertTrue(S.verify_candidate(levoit, {"status": 200, "title": "LEVOIT Core 300S Smart Luftreiniger mit App"})[0])
        self.assertFalse(S.verify_candidate(levoit, {"status": 200, "title": "LEVOIT Core 300S Pro Luftreiniger"})[0])

        # Starter Kit vs single head
        tado = {
            "id": "tado-x-starter",
            "name": "tado° Smartes Heizkörper-Thermostat X – Starter Kit",
            "brand": "tado°",
            "variant": "",
            "query": "tado Smartes Heizkörper Thermostat X Starter Kit Bridge X",
        }
        self.assertFalse(S.verify_candidate(tado, {"status": 200, "title": "tado° Smartes Heizkörper-Thermostat X Einzelgerät (ohne Bridge X)"})[0])
        self.assertTrue(S.verify_candidate(tado, {"status": 200, "title": "tado° Smartes Heizkörper-Thermostat X – Starter Kit inkl. Bridge X"})[0])

        # Brand aliases: MeacoDry <-> Meaco, tesamoll <-> tesa, Homematic IP <-> eQ-3
        meaco_alias = {
            "id": "meaco-two-12",
            "name": "MeacoDry Arete Two 12L",
            "query": "MeacoDry Arete Two 12L Luftentfeuchter",
        }
        self.assertTrue(S.verify_candidate(meaco_alias, {"status": 200, "title": "Meaco Arete Two 12L Luftentfeuchter"})[0])

        tesa_alias = {
            "id": "tesamoll-p",
            "name": "tesamoll P-Profil 05395",
            "brand": "tesamoll",
            "query": "tesamoll P-Profil 05395",
            "is_accessory": True,
        }
        self.assertTrue(S.verify_candidate(tesa_alias, {"status": 200, "title": "tesa P-Profil 05395 Dichtungsband"})[0])

        hm_alias = {
            "id": "hmip-evo",
            "name": "Homematic IP Heizkörperthermostat Evo",
            "brand": "Homematic",
            "query": "Homematic IP Heizkörperthermostat Evo",
        }
        self.assertTrue(S.verify_candidate(hm_alias, {"status": 200, "title": "eQ-3 HmIP Heizkörperthermostat Evo Smart"})[0])

        # Hyphenated and German compound tokens (positive and negative discrimination)
        adapter_spec = {
            "id": "metall-adapter",
            "name": "Comfee Metall-Adapter",
            "brand": "Comfee",
            "query": "Comfee Metall-Adapter",
            "is_accessory": True,
        }
        self.assertTrue(S.verify_candidate(adapter_spec, {"status": 200, "title": "Comfee Metall Adapter 150 mm"})[0])
        self.assertFalse(S.verify_candidate(adapter_spec, {"status": 200, "title": "Comfee Plastik Adapter 150 mm"})[0])

        adsorp_spec = {
            "id": "dd8l-junior",
            "name": "Meaco DD8L Junior Adsorptionsluftentfeuchter",
            "brand": "Meaco",
            "query": "Meaco DD8L Junior Adsorptionsluftentfeuchter",
        }
        self.assertTrue(S.verify_candidate(adsorp_spec, {"status": 200, "title": "MeacoDry DD8L Junior Adsorptions Luftentfeuchter"})[0])
        self.assertFalse(S.verify_candidate(adsorp_spec, {"status": 200, "title": "MeacoDry DD8L Junior Kompressor Luftentfeuchter"})[0])

    def test_gate4_rejects_accessories_for_appliance_models(self):
        levoit = {
            "id": "levoit-core-300s",
            "name": "Levoit Core 300S",
            "brand": "Levoit",
            "variant": "Core 300S",
            "query": "Levoit Core 300S Luftreiniger",
        }
        for acc_title in (
            "LEVOIT Core 300S Ersatzfilter Original HEPA Filter",
            "2er Filter-Set passend für Levoit Core 300S Luftreiniger",
            "Schutzhülle Zubehör für Levoit Core 300S",
        ):
            ok, reason, gates = S.verify_candidate(levoit, {"status": 200, "title": acc_title})
            self.assertFalse(ok)
            self.assertIn("gate4_accessory_rejected", reason)
            self.assertFalse(gates["gate4_not_accessory"])

    def test_gate5_enforces_permanent_storage_veto(self):
        solar = {
            "id": "bad-solar",
            "name": "Anker SOLIX Solarbank 2",
            "brand": "Anker",
            "variant": "",
            "query": "Anker Solarbank 2 Balkonkraftwerk Speicher",
        }
        ok, reason, gates = S.verify_candidate(solar, {"status": 200, "title": "Anker SOLIX Solarbank 2 Pro"})
        self.assertFalse(ok)
        self.assertIn("gate5_storage_veto", reason)
        self.assertFalse(gates["gate5_storage_veto"])

    def test_tier_a_paapi_sigv4_headers_are_deterministic(self):
        payload = b'{"Keywords":"Comfee MDDF-20DEN7","PartnerTag":"getecoback-21"}'
        headers = S.paapi_sign_headers(
            payload_bytes=payload,
            access_key="AKIAEXAMPLEKEY",
            secret_key="wJalrXUtnFEMI/K7MDENG+bPxRfiCYEXAMPLEKEY",
            target="com.amazon.paapi5.v1.ProductAdvertisingAPIv1.SearchItems",
            amz_date="20261207T050000Z",
        )
        self.assertEqual(headers["host"], "webservices.amazon.de")
        self.assertEqual(headers["x-amz-date"], "20261207T050000Z")
        self.assertIn(
            "AWS4-HMAC-SHA256 Credential=AKIAEXAMPLEKEY/20261207/eu-west-1/ProductAdvertisingAPI/aws4_request",
            headers["Authorization"],
        )
        self.assertIn("SignedHeaders=content-encoding;content-type;host;x-amz-date;x-amz-target", headers["Authorization"])

    def test_atomic_multi_file_sync_and_refresh_self_healing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "data").mkdir()
            (root / "tools").mkdir()
            winter = [
                {
                    "id": "bosch-d4000-eu",
                    "name": "Bosch Dry 4000",
                    "query": "Bosch Dry 4000 D4000-EU Luftentfeuchter",
                    "asin": None,
                    "amazonUrl": "https://www.amazon.de/s?k=Bosch+Dry+4000+D4000-EU+Luftentfeuchter&tag=getecoback-21",
                    "secondaryShopUrl": None,
                    "secondaryShopName": None,
                    "linkStatus": "model-search",
                },
                {
                    "id": "dead-item",
                    "name": "Trotec TTK 53 E",
                    "query": "Trotec TTK 53 E",
                    "asin": "B08T9HDMCZ",
                    "amazonUrl": "https://www.amazon.de/dp/B08T9HDMCZ?tag=getecoback-21",
                    "secondaryShopUrl": None,
                    "secondaryShopName": None,
                    "linkStatus": "verified-de-offer",
                },
            ]
            catalog = {
                "version": 1,
                "market": "DE",
                "published": "2026-11-13",
                "modified": "2026-11-26",
                "max_age_days": 90,
                "categories": [{"id": "luftreiniger", "name": "Luftreiniger", "intro": "x", "no_purchase": "y"}],
                "products": [
                    {
                        "id": "levoit-core-300s",
                        "category": "luftreiniger",
                        "name": "Levoit Core 300S",
                        "brand": "Levoit",
                        "variant": "Core 300S; nicht Core 300 oder Core 300S Pro",
                        "role": "r",
                        "facts": "f",
                        "limit": "l",
                        "source": "https://levoit.de/products/levoit-core-300s-luftreiniger",
                        "source_label": "Levoit",
                        "query": "Levoit Core 300S Luftreiniger",
                        "checked": "2026-11-13",
                        "status": "verified",
                        "asin": None,
                        "asin_checked_at": None,
                    }
                ],
            }
            structure = 'MODEL_ASIN = {\n    "AEG ChillFlex Pro": "",\n    "MeacoFan 1056": "",\n}\n'
            (root / "data/winter-products-de.json").write_text(json.dumps(winter), encoding="utf-8")
            (root / "data/product-catalog.json").write_text(json.dumps(catalog), encoding="utf-8")
            (root / "tools/build_structure.py").write_text(structure, encoding="utf-8")

            fake = FakeBrowserResolver(
                search_map={
                    "Bosch Dry 4000 D4000-EU Luftentfeuchter": ["B09BOSCH4K"],
                    "Levoit Core 300S Luftreiniger": ["B08LEVOIT3"],
                    "MeacoFan 1056": ["B07MEACOFN"],
                },
                dp_map={
                    "B09BOSCH4K": {"status": 200, "title": "Bosch Dry 4000 Luftentfeuchter D4000-EU", "details": "D4000-EU", "is_bot": False, "unavailable": False},
                    "B08LEVOIT3": {"status": 200, "title": "LEVOIT Core 300S Smart Luftreiniger", "details": "Core 300S", "is_bot": False, "unavailable": False},
                    "B07MEACOFN": {"status": 200, "title": "MeacoFan 1056 leiser Tischventilator", "details": "1056", "is_bot": False, "unavailable": False},
                    "B08T9HDMCZ": {"status": 404, "title": "", "details": "", "is_bot": False, "unavailable": True},
                },
            )

            report = S.sync_all(
                root=root,
                refresh=True,
                apply_changes=True,
                today=dt.date(2026, 12, 7),
                browser_resolver=fake,
            )
            self.assertEqual(report["stats"]["resolved_new"], 3)
            self.assertEqual(report["stats"]["reverted_dead"], 1)
            self.assertEqual(report["stats"]["skipped_deliberate_family"], 1)

            updated_winter = json.loads((root / "data/winter-products-de.json").read_text(encoding="utf-8"))
            self.assertEqual(updated_winter[0]["asin"], "B09BOSCH4K")
            self.assertEqual(updated_winter[0]["amazonUrl"], "https://www.amazon.de/dp/B09BOSCH4K?tag=getecoback-21")
            # Dead 404 ASIN reverted cleanly to search fallback
            self.assertIsNone(updated_winter[1]["asin"])
            self.assertEqual(updated_winter[1]["amazonUrl"], "https://www.amazon.de/s?k=Trotec+TTK+53+E&tag=getecoback-21")

            updated_catalog = json.loads((root / "data/product-catalog.json").read_text(encoding="utf-8"))
            self.assertEqual(updated_catalog["products"][0]["asin"], "B08LEVOIT3")
            self.assertEqual(updated_catalog["products"][0]["asin_checked_at"], "2026-12-07")

            updated_structure = (root / "tools/build_structure.py").read_text(encoding="utf-8")
            self.assertIn('"MeacoFan 1056": "B07MEACOFN"', updated_structure)
            self.assertIn('"AEG ChillFlex Pro": ""', updated_structure)


if __name__ == "__main__":
    unittest.main()
