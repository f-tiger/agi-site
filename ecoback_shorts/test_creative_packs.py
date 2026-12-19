import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from ecoback_shorts.creative_packs import (
    CREATIVE_PACKS,
    CTA_LINES,
    TIKTOK_SAFE_ENTRANCES,
    entrance_overlay,
    extract_hero_number,
    get_creative_pack,
    pick_creative_index,
    render_caption_variant,
    render_hook_variant,
    transition_prefilter,
)
from ecoback_shorts.hybrid_renderer import (
    BOLD_FONT,
    FORMAT_SKINS,
    _font,
    render_scene3_browser_overlay,
    render_scene4_endcard_overlay,
)
from ecoback_shorts.tiktok_exporter import (
    _render_tk_s3_browser_overlay,
    _render_tk_s4_endcard_overlay,
    verify_tiktok_safe_zone_png,
)

META = {
    "title": "Infrarotheizung Stromverbrauch #Shorts",
    "hook_headline": "600 W Infrarot: Was kostet eine Stunde wirklich?",
    "midpoint_badge_kicker": "KOSTEN PRO STUNDE",
    "midpoint_badge_hero": "0,22 € pro Stunde",
    "card_heading": "Heizkosten-Rechner pro Raum",
}


def _opaque_bbox(png: Path, min_alpha: int = 200):
    alpha = np.asarray(Image.open(png).convert("RGBA"))[:, :, 3]
    ys, xs = np.where(alpha >= min_alpha)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


class CreativePackTests(unittest.TestCase):
    def test_rotation_never_repeats_and_yields_20_distinct_skin_pack_combos(self):
        last = None
        seen_packs, combos = [], set()
        last_angle = None
        for seq in range(20):
            idx = pick_creative_index(seq, last)
            self.assertNotEqual(idx, last)
            angle = (seq + 1) % 4
            if last_angle is not None and angle == last_angle:
                angle = (angle + 1) % 4
            combos.add((angle, idx))
            seen_packs.append(idx)
            last, last_angle = idx, angle
        self.assertEqual(set(seen_packs[:5]), set(range(len(CREATIVE_PACKS))))
        self.assertEqual(len(combos), 20)

    def test_every_pack_has_cta_and_valid_motion(self):
        for i in range(len(CREATIVE_PACKS)):
            pack = get_creative_pack(i)
            self.assertIn(pack["cta"], CTA_LINES)
            pre, x, y = entrance_overlay(pack["entrance"])
            self.assertTrue(pre.endswith(",") or pre == "")
            self.assertIsInstance(transition_prefilter(pack["transition"], 25), str)

    def test_tiktok_safe_entrances_are_horizontal_or_fade_only(self):
        for ent in TIKTOK_SAFE_ENTRANCES:
            _, _, y = entrance_overlay(ent)
            self.assertEqual(y, "0")

    def test_extract_hero_number(self):
        self.assertEqual(extract_hero_number({"midpoint_badge_hero": "0,22 € pro Stunde"}), "0,22 €")
        self.assertEqual(extract_hero_number({"midpoint_badge_hero": "Ab 12,6 °C Schimmel"}), "12,6 °C")
        self.assertEqual(extract_hero_number({"hook_headline": "Kein Wert hier"}), "")

    def test_hook_variants_stay_inside_shorts_safe_area(self):
        with tempfile.TemporaryDirectory() as tmp:
            for i, pack in enumerate(CREATIVE_PACKS):
                if pack["hook_style"] == "stroked_top":
                    continue
                out = Path(tmp) / f"hook_{i}.png"
                render_hook_variant(META, FORMAT_SKINS[i % 4], pack, out)
                x0, y0, x1, y1 = _opaque_bbox(out)
                self.assertGreaterEqual(y0, 120, pack["id"])
                self.assertLess(y1, 1300, pack["id"])
                if pack["hook_style"] != "warning_tape":  # tape is a deliberate full-bleed band
                    self.assertLess(x1, 940, pack["id"])

    def test_every_hook_shows_site_badge_not_episode_counter(self):
        from ecoback_shorts.creative_packs import SITE_BRAND_TILE_RGB
        from ecoback_shorts.hybrid_renderer import render_hook_top_overlay

        with tempfile.TemporaryDirectory() as tmp:
            for i, pack in enumerate(CREATIVE_PACKS):
                out = Path(tmp) / f"brand_{i}.png"
                if pack["hook_style"] == "stroked_top":
                    render_hook_top_overlay(dict(META, episode_no=38), i, out)
                else:
                    render_hook_variant(dict(META, episode_no=38), FORMAT_SKINS[i % 4], pack, out)
                px = np.asarray(Image.open(out).convert("RGBA"))[130:182, 560:905]
                tile = (
                    (np.abs(px[:, :, 0].astype(int) - SITE_BRAND_TILE_RGB[0]) < 6)
                    & (np.abs(px[:, :, 1].astype(int) - SITE_BRAND_TILE_RGB[1]) < 6)
                    & (np.abs(px[:, :, 2].astype(int) - SITE_BRAND_TILE_RGB[2]) < 6)
                    & (px[:, :, 3] > 240)
                )
                self.assertGreater(int(tile.sum()), 600, f"site badge missing in {pack['id']}")

    def test_phone_frame_and_cta_endcard_pass_tiktok_safe_zone(self):
        with tempfile.TemporaryDirectory() as tmp:
            for i in range(len(CREATIVE_PACKS)):
                pack = get_creative_pack(i)
                s3 = Path(tmp) / f"s3_{i}.png"
                s4 = Path(tmp) / f"s4_{i}.png"
                _render_tk_s3_browser_overlay(META, i % 4, s3, ui_frame=pack["ui_frame"])
                _render_tk_s4_endcard_overlay(META, i % 4, s4, cta_text=CTA_LINES[pack["cta"]])
                verify_tiktok_safe_zone_png(s3)
                verify_tiktok_safe_zone_png(s4)
                # YouTube variants render without error
                render_scene3_browser_overlay(META, i % 4, Path(tmp) / f"yt_s3_{i}.png", ui_frame=pack["ui_frame"])
                render_scene4_endcard_overlay(META, i % 4, Path(tmp) / f"yt_s4_{i}.png", cta_text=CTA_LINES[pack["cta"]])

    def test_cta_lines_fit_the_endcard_pill_without_truncation(self):
        d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        for key, text in CTA_LINES.items():
            self.assertLessEqual(d.textlength(text, font=_font(BOLD_FONT, 23)) + 40, 868 - 116, key)
            self.assertLessEqual(d.textlength(text, font=_font(BOLD_FONT, 22)) + 40, 864 - 112, key)

    def test_caption_variants_stay_in_horizontal_safe_band(self):
        with tempfile.TemporaryDirectory() as tmp:
            for style in ("pop_chip", "accent_bar"):
                out = Path(tmp) / f"cap_{style}.png"
                render_caption_variant(
                    "Bei 37 ct/kWh sind es rund 0,22 € pro Stunde für dein Bad.", 2, 8, FORMAT_SKINS[1], style, out
                )
                x0, y0, x1, y1 = _opaque_bbox(out, min_alpha=120)
                self.assertGreaterEqual(x0, 40)
                self.assertLess(x1, 940)
                self.assertLess(y1, 196)

    def test_shortcode_bridge_capsule_renders_bottom_safe_and_defaults_gracefully(self):
        from ecoback_shorts.hybrid_renderer import (
            format_shortcode_bridge_label,
            render_shortcode_bridge_overlay,
        )

        self.assertEqual(
            format_shortcode_bridge_label({"short_code": "19"}),
            "getecoback.com/go · Rechner #19",
        )
        self.assertEqual(
            format_shortcode_bridge_label({"short_code": "7"}),
            "getecoback.com/go · Rechner #07",
        )
        self.assertEqual(
            format_shortcode_bridge_label({}),
            "getecoback.com/go · Kostenloser Rechner",
        )

        with tempfile.TemporaryDirectory() as tmp:
            cap_png = Path(tmp) / "bridge.png"
            render_shortcode_bridge_overlay(dict(META, short_code="19"), 0, cap_png)
            x0, y0, x1, y1 = _opaque_bbox(cap_png)
            self.assertGreaterEqual(x0, 56)
            self.assertLessEqual(x1, 924)
            self.assertGreaterEqual(y0, 1290)
            self.assertLess(y1, 1370, "Short-code capsule must stay strictly above subtitles (y=1372) and YouTube bottom chrome")

            for ui_frame in ("browser", "phone"):
                s3_png = Path(tmp) / f"s3_code_{ui_frame}.png"
                render_scene3_browser_overlay(dict(META, short_code="19"), 1, s3_png, ui_frame=ui_frame)
                _, _, sx1, sy1 = _opaque_bbox(s3_png)
                self.assertLess(sx1, 940)
                self.assertLess(sy1, 1370)

            s4_png = Path(tmp) / "s4_code.png"
            render_scene4_endcard_overlay(dict(META, short_code="19"), 2, s4_png, cta_text=CTA_LINES["save"])
            _, _, ex1, ey1 = _opaque_bbox(s4_png)
            self.assertLess(ex1, 940)
            self.assertLess(ey1, 1370)


if __name__ == "__main__":
    unittest.main()
