#!/usr/bin/env python3
"""Unit tests for tools/fleet/opc_chairman_20min_ammo.py."""
from __future__ import annotations

import datetime as dt
import json
import sys
import unittest
from pathlib import Path

FLEET_DIR = Path(__file__).resolve().parent
if str(FLEET_DIR) not in sys.path:
    sys.path.insert(0, str(FLEET_DIR))

import opc_chairman_20min_ammo as ammo  # noqa: E402


class TestOpcChairman20MinAmmo(unittest.TestCase):
    def test_negative_icp_22_giants_blocked(self) -> None:
        blocked_samples = [
            "https://" + "eco" + "flow.com/eu",
            "https://www." + "anker" + ".com/products",
            "https://" + "jack" + "ery.com",
            "https://" + "blue" + "tti.com",
            "https://" + "tes" + "la.com/powerwall",
            "https://" + "special" + "ized.com/ebikes",
            "https://" + "son" + "nen.de",
        ]
        for url in blocked_samples:
            self.assertTrue(ammo.is_negative_icp(url), f"Expected Negative-ICP match for {url}")
            self.assertFalse(ammo.is_safe_public_url(url), f"Expected URL block for {url}")
            card = ammo.compile_teardown_card({"url": url, "jurisdiction": "EU", "channel_action": "Public Reply"})
            self.assertIsNone(card, f"Expected teardown card veto for {url}")

    def test_ssrf_and_unsafe_urls_rejected(self) -> None:
        for bad in (
            "",
            "javascript:alert(1)",
            "file:///etc/passwd",
            "http://localhost/shop",
            "http://127.0.0.1:3000/",
            "http://169.254.169.254/latest/meta-data",
            "http://10.1.2.3/",
            "http://172.16.0.1/",
            "http://192.168.0.10/",
            "http://[::1]/",
            "https://admin:secret@cowboy.com/",
            "https://intranet.local/store",
        ):
            self.assertFalse(ammo.is_safe_public_url(bad), f"Expected SSRF rejection for {bad!r}")
        self.assertTrue(ammo.is_safe_public_url("https://www.veloretti.com/"))

    def test_german_uwg_section_7_cold_email_blocked(self) -> None:
        ok1, reason1 = ammo.validate_channel_compliance("https://beispiel-shop.de", "EU", "Cold Email Outreach")
        self.assertFalse(ok1)
        self.assertEqual(reason1, "blocked_de_uwg_section_7_cold_email")

        ok2, reason2 = ammo.validate_channel_compliance("https://shop.example.org", "DE", "Send冷邮件")
        self.assertFalse(ok2)
        self.assertEqual(reason2, "blocked_de_uwg_section_7_cold_email")

        ok3, reason3 = ammo.validate_channel_compliance("https://beispiel-shop.de", "DE", "Public Reddit Thread Reply")
        self.assertTrue(ok3)
        self.assertEqual(reason3, "ok")

    def test_zero_reentry_check_url_normalization(self) -> None:
        u = ammo.build_zero_reentry_check_url("https://www.Veloretti.com/en-nl/electric?ref=123", campaign="w1")
        self.assertEqual(
            u,
            "https://siteready.agiscorecard.com/check/veloretti.com?utm_source=founder_20m&utm_medium=peer_teardown&utm_campaign=w1",
        )

    def test_clean_compliant_html_yields_zero_false_positives(self) -> None:
        clean_html = """<!doctype html>
        <html lang="en">
          <head>
            <script type="application/ld+json">{"@context":"https://schema.org","@type":"Organization"}</script>
          </head>
          <body>
            <main>
              <h1>Compliant EU Storefront</h1>
              <h2>Featured E-Bikes</h2>
              <p>Why we avoid third-party userway.org overlays in favor of native SSR accessibility.</p>
              <a href="/products/city-bike">Explore City E-Bike</a>
              <img src="/bike.webp" alt="Matte black commuter e-bike">
              <form>
                <label for="nl-email">Newsletter Email</label>
                <input id="nl-email" type="email">
              </form>
            </main>
            <footer><a href="/accessibility-statement">Accessibility & EAA Statement</a></footer>
          </body>
        </html>"""
        clean_llms = "# Compliant Store\n> Official catalog\n## Products\n- [City Bike](https://example.org/bike)\n"
        clean_robots = "User-agent: *\nAllow: /\n"
        res = ammo.analyze_static_snapshot(clean_html, llms_status=200, llms_body=clean_llms, robots_body=clean_robots)
        self.assertEqual(res["total_signal_flags"], 0, f"Unexpected false positives: {res}")
        self.assertEqual(res["top_findings_en"], [])

    def test_live_scan_mock_and_waf_zero_fabrication_fallback(self) -> None:
        def mock_fetch_defective(url: str) -> tuple[int | None, str]:
            if url.endswith("/llms.txt"):
                return 404, ""
            if url.endswith("/robots.txt"):
                return 200, "User-agent: GPTBot\nDisallow: /\n"
            return (
                200,
                '<html><body><h1>Shop</h1><h4>Card</h4><a href="/cart"></a><input type="text"></body></html>',
            )

        card_live = ammo.compile_teardown_card(
            {
                "target_id": "t1",
                "name": "Ask Phill",
                "url": "https://askphill.com",
                "jurisdiction": "NL",
                "wedge": "AGENCY_1_TO_30_EAA_AI_SHOPPING",
                "channel_action": "LinkedIn Agency Tech Note",
                "cash_sku": "SiteReady $99 Agency",
            },
            live_scan=True,
            days_until_dpp=55,
            fetch_fn=mock_fetch_defective,
        )
        assert card_live is not None
        self.assertEqual(card_live["scan_status"], "live_http_verified")
        self.assertGreaterEqual(len(card_live["verified_findings"]), 2)
        self.assertIn("https://siteready.agiscorecard.com/check/askphill.com", card_live["peer_reply_draft"])

        # WAF 403 must NOT fabricate DOM defects
        card_waf = ammo.compile_teardown_card(
            {
                "target_id": "t2",
                "name": "Cowboy",
                "url": "https://cowboy.com",
                "jurisdiction": "BE",
                "wedge": "EU_BATTERY_DPP_LMT_2027_02_18",
                "channel_action": "Public X Teardown",
            },
            live_scan=True,
            days_until_dpp=55,
            fetch_fn=lambda _u: (403, ""),
        )
        assert card_waf is not None
        self.assertEqual(card_waf["scan_status"], "unreachable_or_waf_http_403")
        self.assertEqual(card_waf["verified_findings"], [])
        self.assertIn("0 of 177", card_waf["peer_reply_draft"])

    def test_six_day_native_posts_preserve_verbatim_eu273_stats(self) -> None:
        pack = ammo.generate_daily_ammo_pack(
            live_scan=False,
            now_utc=dt.datetime(2026, 12, 25, 12, 0, 0, tzinfo=dt.timezone.utc),
        )
        posts = pack["slot_b_weekly_native_post_rotation"]
        self.assertEqual(len(posts), 6)
        combined = json.dumps(posts, ensure_ascii=False)
        for token in ("273", "202", "177", "92.7%", "10.9%", "74.8%", "3686"):
            self.assertIn(token, combined, f"Expected verbatim benchmark token {token} in native posts")

    def test_autonomous_indexnow_filters_noindex_and_negative_icp(self) -> None:
        captured: dict[str, object] = {}

        def fake_post(endpoint: str, body: bytes, headers: dict[str, str]) -> int:
            captured["endpoint"] = endpoint
            captured["payload"] = json.loads(body.decode("utf-8"))
            captured["headers"] = headers
            return 202

        mixed_urls = [
            "https://siteready.agiscorecard.com/benchmark",
            "https://siteready.agiscorecard.com/vs/profound",
            "https://siteready.agiscorecard.com/scorecard/eu-audit/shengmilo-bikes.com",
            "https://siteready.agiscorecard.com/01/04012345678903/21/SN01",
            "https://siteready.agiscorecard.com/p/brand/sku",
            "https://siteready.agiscorecard.com/workspace",
            "https://siteready.agiscorecard.com/benchmark?ci_audit=1",
            "https://baipiaoji.com/",
        ]
        res = ammo.submit_siteready_indexnow(mixed_urls, post_fn=fake_post)
        self.assertTrue(res["ok"])
        self.assertEqual(res["http_status"], 202)
        self.assertEqual(res["submitted_count"], 2)
        payload = captured["payload"]
        assert isinstance(payload, dict)
        self.assertEqual(payload["host"], "siteready.agiscorecard.com")
        self.assertEqual(
            payload["urlList"],
            [
                "https://siteready.agiscorecard.com/benchmark",
                "https://siteready.agiscorecard.com/vs/profound",
            ],
        )


if __name__ == "__main__":
    unittest.main()

