"""Unit tests for tools/fleet/reddit_daily_ammo.py."""
from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from tools.fleet.reddit_daily_ammo import (
    REPO_ROOT,
    URL_RE,
    _assert_zero_links,
    generate_daily_ammo,
    render_ammo_markdown,
)


class TestRedditDailyAmmo(unittest.TestCase):
    def test_four_first_party_packs_are_strictly_zero_link_and_table_backed(self) -> None:
        doc = generate_daily_ammo(REPO_ROOT)
        self.assertFalse(doc["auto_post_allowed"])
        self.assertEqual(doc["pack_count"], 4)
        ids = [p["pack_id"] for p in doc["packs"]]
        self.assertEqual(
            ids,
            [
                "AMMO-F0-AGISCORECARD",
                "AMMO-E1-GETECOBACK-DE",
                "AMMO-E4-SOURCERADAR",
                "AMMO-E3-THEDOLLSCOUT",
            ],
        )
        for p in doc["packs"]:
            self.assertIsNone(URL_RE.search(p["title"]), f"URL leaked in title of {p['pack_id']}")
            self.assertIsNone(URL_RE.search(p["body_markdown"]), f"URL leaked in body of {p['pack_id']}")
            self.assertGreaterEqual(p["records_backed"], 10)
            pipes = [ln for ln in p["body_markdown"].splitlines() if ln.strip().startswith("|")]
            self.assertGreaterEqual(len(pipes), 6, p["pack_id"])
            for ln in p["body_markdown"].splitlines():
                self.assertEqual(ln.count("`") % 2, 0, f"Unbalanced backtick in {p['pack_id']}: {ln}")
        de_body = next(p["body_markdown"] for p in doc["packs"] if p["pack_id"] == "AMMO-E1-GETECOBACK-DE")
        self.assertIn("| Kompressor |", de_body)
        self.assertIn("| Adsorption |", de_body)

    def test_zero_link_guard_rejects_http_https_and_www(self) -> None:
        for bad in ("Check https://agiscorecard.com", "See http://example.org", "Visit www.getecoback.com"):
            with self.assertRaises(ValueError):
                _assert_zero_links(bad, "test_field")

    def test_markdown_render_contains_all_four_packs(self) -> None:
        doc = generate_daily_ammo(REPO_ROOT)
        md = render_ammo_markdown(doc)
        self.assertIn("auto_post_allowed: false", md)
        for pid in ("AMMO-F0-AGISCORECARD", "AMMO-E1-GETECOBACK-DE", "AMMO-E4-SOURCERADAR", "AMMO-E3-THEDOLLSCOUT"):
            self.assertIn(pid, md)


if __name__ == "__main__":
    unittest.main()
