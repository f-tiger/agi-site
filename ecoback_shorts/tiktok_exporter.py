"""TikTok Germany (@ecobackde) Dual-Platform Zero-Waste Export Layer for EcoBack Shorts.

Reuses the verified Dual-Veo B-roll (`bg_s1a..bg_s4.mp4`), Playwright 2x UI capture, and
broadcast-normalized `master_mix.wav` produced by `hybrid_renderer.py` (0 extra Veo/Gemini calls)
while enforcing:
  1. Hard account & language isolation (`getecoback.com` pure German DACH topics only; blocks cross-fleet URLs).
  2. Strict 1080x1920 `TIKTOK_SAFE_ZONE` pixel bounds (`top >= 130px`, `right >= 140px`, `bottom >= 280px`).
  3. High-contrast `<= 5`-word German pain-point `tiktok_cover.jpg` + subtle `0.0s-0.30s` opening title hook.
  4. De-botted `<= 150`-char German `tiktok_caption.txt` with mandatory `Werbung · Eigenes Portal` disclosure.
  5. Datacenter-safe delivery bundle (`tiktok_final.mp4`, `tiktok_cover.jpg`, `tiktok_caption.txt`, `tiktok_manifest.json`)
     for GitHub Release/Actions Artifact download or optional Cloudflare R2 staging — NEVER uploading directly to TikTok
     from datacenter runner IPs.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
from pathlib import Path
import posixpath
import re
import subprocess
from urllib.parse import unquote, urlparse, urlsplit

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None
from PIL import Image, ImageDraw
try:
    import requests
except ImportError:  # pragma: no cover
    requests = None

from ecoback_shorts.creative_packs import (
    TIKTOK_SAFE_ENTRANCES,
    cta_line_for,
    draw_phone_frame,
    get_creative_pack,
    transition_prefilter,
    ui_push_in_filter,
)
from ecoback_shorts.hybrid_renderer import (
    BOLD_FONT,
    FORMAT_SKINS,
    FPS,
    HIGHLIGHT_TOKEN_RE,
    REGULAR_FONT,
    _draw_pill_badge,
    _draw_stroked_text,
    _font,
    _overlay_png_on_video,
    _wrap_lines,
    split_beat_into_subcaptions,
)

CANVAS_W = 1080
CANVAS_H = 1920

# Mandatory TikTok Mobile UI Safe-Zone Margins on 1080x1920 canvas
TIKTOK_SAFE_TOP_MIN_Y = 130          # >= 130px top status & For You tab bar
TIKTOK_SAFE_RIGHT_MARGIN_PX = 140    # >= 140px right avatar/like/comment/bookmark/disc rail
TIKTOK_SAFE_BOTTOM_MARGIN_PX = 280   # >= 280px bottom handle/expandable caption/audio ticker
TIKTOK_SAFE_MAX_X = CANVAS_W - TIKTOK_SAFE_RIGHT_MARGIN_PX      # 940
TIKTOK_SAFE_MAX_Y = CANVAS_H - TIKTOK_SAFE_BOTTOM_MARGIN_PX     # 1640

# Inner drawing coordinates (strictly inside TIKTOK_SAFE_ZONE with comfortable padding)
TK_LEFT_X = 58
TK_RIGHT_X = 916                     # 1080 - 916 = 164px right clearance (>= 140px)
TK_TOP_Y = 138                       # 138px top clearance (>= 130px)
TK_SUBTITLE_Y = 1418                 # Subtitle pill y=1418..1602 -> 318px bottom clearance (>= 280px)

FORBIDDEN_CROSS_FLEET_RE = re.compile(
    r"agiscorecard|siteready|baipiaoji|thedollscout|dollscout|\bbpj\b",
    re.I,
)
FORBIDDEN_LOCALE_SEGMENTS = {
    "au", "nl", "en", "it", "fr", "es", "zh", "uk",
    "agents", "widgets", "workbench", "members", "auth",
}
CJK_CHAR_RE = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")

DOMAIN_TIKTOK_HASHTAGS: dict[str, tuple[str, str, str]] = {
    "laundry_dehumidifier": ("luftentfeuchter", "wäsche", "stromsparen"),
    "ventilation_mold": ("schimmel", "lüften", "mietwohnung"),
    "radiator_thermostat": ("heizkosten", "heizung", "stromsparen"),
    "electric_spot_heating": ("infrarotheizung", "stromkosten", "heizen"),
    "cooling_summer": ("klimaanlage", "sommerhitze", "wohnung"),
    "power_tariff_water": ("stromsparen", "energiekosten", "haushalt"),
}


_ASCII_CTRL_RE = re.compile(r"[\x00-\x1f\x7f]")


def assert_pure_german_ecoback_source(target_url: str, meta: dict) -> None:
    """Hard isolation gate: reject any non-getecoback domain, cross-fleet brand, or non-German route/text."""
    raw_in = str(target_url or "")
    if _ASCII_CTRL_RE.search(raw_in):
        raise ValueError(f"TikTok isolation gate blocked ASCII control characters in {raw_in!r}")
    raw_url = raw_in.strip()
    if not raw_url:
        raise ValueError("TikTok isolation gate: empty target_url")
    if FORBIDDEN_CROSS_FLEET_RE.search(raw_url):
        raise ValueError(f"TikTok isolation gate blocked cross-fleet URL: {raw_url}")

    parsed = urlsplit(raw_url)
    if parsed.scheme.lower() != "https" or parsed.username or parsed.password or "@" in parsed.netloc:
        raise ValueError(f"TikTok isolation gate requires https:// without credentials: {raw_url}")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError(f"TikTok isolation gate blocked invalid port in {raw_url}") from exc
    if port not in (None, 443):
        raise ValueError(f"TikTok isolation gate requires default HTTPS port 443: {raw_url}")
    host = (parsed.hostname or "").rstrip(".").lower()
    if host not in {"getecoback.com", "www.getecoback.com"}:
        raise ValueError(f"TikTok isolation gate blocked non-EcoBack host '{host}' in {raw_url}")

    decoded_path = str(parsed.path or "/")
    if _ASCII_CTRL_RE.search(decoded_path):
        raise ValueError(f"TikTok isolation gate blocked ASCII control characters in path: {raw_url!r}")
    if ";" in decoded_path:
        raise ValueError(f"TikTok isolation gate blocked semicolon path params in {raw_url}")
    for _ in range(10):
        nxt = unquote(decoded_path)
        if nxt == decoded_path:
            break
        decoded_path = nxt
    else:
        if unquote(decoded_path) != decoded_path:
            raise ValueError(f"TikTok isolation gate blocked excessive nested percent-encoding in {raw_url}")
    if _ASCII_CTRL_RE.search(decoded_path):
        raise ValueError(f"TikTok isolation gate blocked percent-encoded control characters in {raw_url!r}")
    if ";" in decoded_path or "%" in decoded_path:
        raise ValueError(f"TikTok isolation gate blocked malformed percent-encoding or semicolon in {raw_url}")
    norm_path = posixpath.normpath(re.sub(r"/+", "/", decoded_path.replace("\\", "/")))
    parts = [p.lower() for p in norm_path.split("/") if p]
    if parts and parts[0] in FORBIDDEN_LOCALE_SEGMENTS:
        raise ValueError(f"TikTok isolation gate blocked non-German/internal path '/{parts[0]}/' in {raw_url}")

    text_blob = " ".join(
        [
            str(meta.get("title") or ""),
            str(meta.get("hook_headline") or ""),
            str(meta.get("midpoint_badge_hero") or ""),
            " ".join(str(b) for b in (meta.get("beats") or [])),
        ]
    )
    if FORBIDDEN_CROSS_FLEET_RE.search(text_blob):
        raise ValueError("TikTok isolation gate blocked cross-fleet brand mention in metadata/script")
    if CJK_CHAR_RE.search(text_blob):
        raise ValueError("TikTok isolation gate blocked non-German CJK characters in metadata/script")


def verify_tiktok_safe_zone_png(png_path: Path, *, y_offset: int = 0) -> dict:
    """Inspect RGBA alpha bounding box and assert 100% compliance with TikTok safe-zone margins."""
    im = Image.open(png_path).convert("RGBA")
    bbox = im.getchannel("A").getbbox()
    if bbox is None:
        return {"ok": True, "empty": True}

    min_x = int(bbox[0])
    min_y = int(bbox[1]) + y_offset
    max_x = int(bbox[2]) - 1
    max_y = int(bbox[3]) - 1 + y_offset

    violations: list[str] = []
    if min_y < TIKTOK_SAFE_TOP_MIN_Y:
        violations.append(f"top_y={min_y}<{TIKTOK_SAFE_TOP_MIN_Y}")
    if max_x >= TIKTOK_SAFE_MAX_X:
        violations.append(f"right_x={max_x}>={TIKTOK_SAFE_MAX_X} (margin {CANVAS_W - 1 - max_x}px < 140px)")
    if max_y >= TIKTOK_SAFE_MAX_Y:
        violations.append(f"bottom_y={max_y}>={TIKTOK_SAFE_MAX_Y} (margin {CANVAS_H - 1 - max_y}px < 280px)")

    if violations:
        raise ValueError(f"TikTok safe-zone violation in {png_path.name}: {', '.join(violations)}")

    return {
        "ok": True,
        "bbox": [min_x, min_y, max_x, max_y],
        "top_clearance_px": min_y,
        "right_clearance_px": CANVAS_W - 1 - max_x,
        "bottom_clearance_px": CANVAS_H - 1 - max_y,
    }


def build_short_cover_hook(meta: dict, topic_domain: str = "") -> str:
    """Build high-contrast German pain-point cover headline strictly <= 5 words (e.g. '10°C KELLER-FALLE')."""
    candidates = [
        str(meta.get("tiktok_cover_hook") or "").strip(),
        str(meta.get("midpoint_badge_hero") or "").strip(),
        str(meta.get("card_right_value") or "").strip(),
        str(meta.get("hook_headline") or "").strip(),
    ]
    raw = next((c for c in candidates if c), "")
    raw = re.sub(r"#shorts\b", "", raw, flags=re.I)
    raw = re.sub(r"https?://\S+", "", raw).strip(" -–—|:!?.,")
    # Compact space before °C / % so '10 °C' counts as 1 compact visual token if needed while keeping German comma
    raw = re.sub(r"(\d)\s+°C\b", r"\1°C", raw)

    words = [w for w in raw.split() if w]
    if not words:
        fallback_map = {
            "laundry_dehumidifier": "0,70 € TROCKNER-CHECK",
            "ventilation_mold": "14°C SCHIMMEL-FALLE",
            "radiator_thermostat": "30 % THERMOSTAT-MYTHOS",
            "electric_spot_heating": "600 W STROMFALLE?",
            "cooling_summer": "HITZE-KOSTEN CHECK",
            "power_tariff_water": "STROMKOSTEN-CHECK",
        }
        return fallback_map.get(topic_domain, "30-SEK PRAXIS-CHECK")

    clipped = " ".join(words[:5]).strip(" ,;:-–—")
    return clipped.upper()


def _compact_numeric_hook_for_caption(meta: dict, max_chars: int) -> str:
    """Extract a punchy 1-clause counter-intuitive numeric German hook fitting strictly within `max_chars`."""
    hero_raw = str(meta.get("midpoint_badge_hero", "") or "").strip()
    candidates = [
        str(meta.get("tiktok_hook") or "").strip(),
        f"{hero_raw} im Praxis-Check!".strip() if hero_raw else "",
        f"{hero_raw}!" if hero_raw else "",
        str(meta.get("hook_headline") or "").strip(),
        str((meta.get("beats") or [""])[0]).strip(),
    ]
    cleaned: list[str] = []
    for cand in candidates:
        clean = re.sub(r"#shorts\b|#\S+|https?://\S+|\bgetecoback\S*", "", cand, flags=re.I)
        clean = re.sub(r"\s+", " ", clean).strip(" -–—|:")
        if clean:
            cleaned.append(clean)

    # Pass 1: a complete candidate (or its first clause) that fits — no mid-sentence cuts.
    for clean in cleaned:
        if len(clean) <= max_chars:
            if clean[-1] not in ".!?":
                if len(clean) + 1 <= max_chars:
                    clean += "?"
            return clean
        for sep in (" — ", " – ", ": ", ", "):
            if sep in clean:
                head = clean.split(sep, 1)[0].strip()
                if 10 <= len(head) <= max_chars - 1:
                    return head + ("?" if head[-1] not in ".!?" else "")

    # Pass 2: word-boundary trim that never ends on a dangling function word.
    dangling = {
        "im", "in", "mit", "für", "der", "die", "das", "den", "dem", "des", "und", "oder", "am", "an",
        "auf", "bei", "von", "vom", "zu", "zum", "zur", "ein", "eine", "einen", "statt", "vs.", "als", "pro", "je",
    }
    for clean in cleaned:
        acc_words: list[str] = []
        for w in clean.split():
            if len(" ".join(acc_words + [w])) <= max_chars - 1:
                acc_words.append(w)
            else:
                break
        while acc_words and acc_words[-1].lower().strip(".,;:-–—") in dangling:
            acc_words.pop()
        acc = " ".join(acc_words).rstrip(".,;:-–—")
        if len(acc) >= 10:
            return acc + "?"

    hero = re.sub(r"\s+", " ", hero_raw or "Stromkosten real geprüft").strip()
    return hero[: max(8, max_chars - 1)].rstrip() + "?"


def build_tiktok_caption(meta: dict, topic_domain: str = "") -> str:
    """Build de-botted German TikTok caption strictly <= 150 chars with mandatory disclosure & 3 hashtags.

    Exact template:
      Werbung · Eigenes Portal | [1句反常识数值钩子] 👉 Mit eigenen Werten prüfen: getecoback.com/go #[词1] #[词2] #[词3]
    """
    t1, t2, t3 = DOMAIN_TIKTOK_HASHTAGS.get(topic_domain) or DOMAIN_TIKTOK_HASHTAGS["power_tariff_water"]
    prefix = "Werbung · Eigenes Portal | "
    cta = " 👉 Mit eigenen Werten prüfen: getecoback.com/go "
    tags_str = f"#{t1} #{t2} #{t3}"

    fixed_len = len(prefix) + len(cta) + len(tags_str)
    hook_budget = 150 - fixed_len
    if hook_budget < 16:
        # Ultra-compact German tag fallback if custom tags were ever long
        tags_str = "#strom #heizen #tipps"
        fixed_len = len(prefix) + len(cta) + len(tags_str)
        hook_budget = 150 - fixed_len

    hook = _compact_numeric_hook_for_caption(meta, max_chars=hook_budget)
    caption = f"{prefix}{hook}{cta}{tags_str}"

    if len(caption) > 150:
        over = len(caption) - 150
        hook = hook[: max(6, len(hook) - over - 1)].rstrip() + "?"
        caption = f"{prefix}{hook}{cta}{tags_str}"

    if len(caption) > 150:
        raise ValueError(f"TikTok caption exceeded 150 chars ({len(caption)}): {caption}")
    return caption


def _render_tiktok_opening_03s_hook_png(cover_hook: str, angle_index: int, out_png: Path) -> None:
    """Subtle high-contrast title hook pill shown in 0.00s-0.30s inside TIKTOK_SAFE_ZONE."""
    im = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    skin = FORMAT_SKINS[angle_index % len(FORMAT_SKINS)]

    # Centered focal hook badge at x=64..912, y=790..1020 (strictly inside safe zone & 3:4 grid)
    d.rounded_rectangle((64, 790, 912, 1020), radius=28, fill=(12, 18, 30, 212), outline=skin["card_border"], width=5)
    _draw_pill_badge(
        d, 92, 814, f"ECOBACK · {skin['badge']}", _font(BOLD_FONT, 20), skin["pill_bg"], skin["pill_fg"], max_right=888, height=40
    )
    f_big = _font(BOLD_FONT, 54)
    lines = _wrap_lines(d, cover_hook, f_big, max_width=790, max_lines=2)
    yh = 874 if len(lines) > 1 else 898
    for ln in lines:
        d.text((92, yh), ln, font=f_big, fill=(255, 255, 255, 255))
        yh += 62
    im.save(out_png)


def _render_tiktok_cover_jpg(
    broll_mp4: Path,
    cover_hook: str,
    meta: dict,
    angle_index: int,
    out_jpg: Path,
    work_dir: Path,
) -> None:
    """Extract crisp photorealistic frame and burn <= 5-word German pain-point cover badge inside safe zone."""
    raw_frame = work_dir / "tk_cover_raw.png"
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-ss", "0.60", "-i", str(broll_mp4),
            "-frames:v", "1", str(raw_frame),
        ],
        check=True,
    )
    bg = Image.open(raw_frame).convert("RGBA").resize((CANVAS_W, CANVAS_H), Image.Resampling.LANCZOS)
    ov = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    skin = FORMAT_SKINS[angle_index % len(FORMAT_SKINS)]

    # Top @ecobackde pill inside safe zone (y=148 >= 130, x_right <= 912 <= 940)
    _draw_pill_badge(
        d, TK_LEFT_X, 148, f"@ECOBACKDE · {skin['badge']}", _font(BOLD_FONT, 23),
        skin["pill_bg"], skin["pill_fg"], max_right=TK_RIGHT_X, height=50, radius=25,
    )

    # Central 3:4-grid-safe high-contrast pain-point cover card (x=58..916, y=770..1130)
    d.rounded_rectangle((TK_LEFT_X, 770, TK_RIGHT_X, 1130), radius=32, fill=skin["card_bg"], outline=skin["card_border"], width=6)
    kicker = str(meta.get("midpoint_badge_kicker") or "PRAXIS-CHECK DEUTSCHLAND").upper()[:26]
    _draw_pill_badge(
        d, 88, 802, f"!  {kicker}", _font(BOLD_FONT, 22), skin["pill_bg"], skin["pill_fg"], max_right=890, height=44
    )
    f_cover = _font(BOLD_FONT, 68)
    lines = _wrap_lines(d, cover_hook, f_cover, max_width=796, max_lines=2)
    yc = 872 if len(lines) > 1 else 906
    for ln in lines:
        d.text((88, yc), ln, font=f_cover, fill=skin["hero_fg"])
        yc += 78
    d.text((88, 1066), "Kostenloser Rechner -> getecoback.com/go", font=_font(BOLD_FONT, 25), fill=skin["sub_fg"])

    verify_tiktok_safe_zone_png_image(ov, label="tiktok_cover_overlay")
    merged = Image.alpha_composite(bg, ov).convert("RGB")
    merged.save(out_jpg, quality=93, optimize=True)


def verify_tiktok_safe_zone_png_image(im: Image.Image, *, y_offset: int = 0, label: str = "overlay") -> dict:
    bbox = im.convert("RGBA").getchannel("A").getbbox()
    if bbox is None:
        return {"ok": True, "empty": True}
    min_x, max_x = int(bbox[0]), int(bbox[2]) - 1
    min_y, max_y = int(bbox[1]) + y_offset, int(bbox[3]) - 1 + y_offset
    if min_y < TIKTOK_SAFE_TOP_MIN_Y or max_x >= TIKTOK_SAFE_MAX_X or max_y >= TIKTOK_SAFE_MAX_Y:
        raise ValueError(
            f"TikTok safe-zone violation in {label}: bbox=({min_x},{min_y},{max_x},{max_y})"
        )
    return {
        "ok": True,
        "bbox": [min_x, min_y, max_x, max_y],
        "top_clearance_px": min_y,
        "right_clearance_px": CANVAS_W - 1 - max_x,
        "bottom_clearance_px": CANVAS_H - 1 - max_y,
    }


def _render_tk_s1a_overlay(meta: dict, angle_index: int, out_png: Path) -> None:
    """TikTok Safe-Zone Scene 1A Cold-Open Hook with visible first-3s getecoback.com/19 or /go short-code CTA pill."""
    from ecoback_shorts.creative_packs import format_first3s_cta_badge

    im = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    skin = FORMAT_SKINS[angle_index % len(FORMAT_SKINS)]

    # Compact translucent backing pill behind top hook + first-3s CTA (0 pixels touch y < 138 or x >= 940)
    d.rounded_rectangle((TK_LEFT_X, TK_TOP_Y, TK_RIGHT_X, 388), radius=24, fill=(10, 16, 28, 162))
    _draw_pill_badge(
        d, 78, 154, f"ECOBACK · {skin['badge']}", _font(BOLD_FONT, 21),
        skin["pill_bg"], skin["pill_fg"], max_right=896, height=44, radius=22,
    )
    f_hook = _font(BOLD_FONT, 39)
    hook_headline = str(meta.get("hook_headline") or meta.get("title") or "").replace("#Shorts", "").strip()
    y = 212
    for ln in _wrap_lines(d, hook_headline, f_hook, max_width=804, max_lines=2):
        _draw_stroked_text(d, (78, y), ln, f_hook, fill=(255, 255, 255, 255), stroke_width=4)
        y += 48
    _draw_pill_badge(
        d,
        78,
        326,
        format_first3s_cta_badge(meta),
        _font(BOLD_FONT, 20),
        (10, 77, 122, 242),
        (255, 255, 255, 255),
        max_right=896,
        height=42,
        radius=21,
    )
    im.save(out_png)


def _render_tk_s1b_overlay(meta: dict, angle_index: int, out_png: Path) -> None:
    im = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    skin = FORMAT_SKINS[angle_index % len(FORMAT_SKINS)]

    _draw_pill_badge(
        d, TK_LEFT_X, TK_TOP_Y, f"ECOBACK · {skin['badge']}", _font(BOLD_FONT, 21),
        skin["pill_bg"], skin["pill_fg"], max_right=896, height=44, radius=22,
    )
    d.rounded_rectangle((TK_LEFT_X, 976, TK_RIGHT_X, 1290), radius=26, fill=(255, 245, 245, 236), outline=(225, 29, 72, 255), width=4)
    left_label = str(meta.get("card_left_label") or "TYPISCHE FALLE IM ALLTAG")
    _draw_pill_badge(d, 84, 1002, left_label, _font(BOLD_FONT, 20), (225, 29, 72, 255), (255, 255, 255, 255), max_right=892, height=40)

    f_val = _font(BOLD_FONT, 50)
    yv = 1060
    for ln in _wrap_lines(d, str(meta.get("card_left_value") or "2.000 W Dauerlast"), f_val, max_width=780, max_lines=1):
        d.text((84, yv), ln, font=f_val, fill=(159, 18, 57, 255))
        yv += 58
    f_sub = _font(BOLD_FONT, 26)
    ys = max(yv + 6, 1134)
    for ln in _wrap_lines(d, str(meta.get("card_left_sub") or ""), f_sub, max_width=785, max_lines=2):
        d.text((84, ys), ln, font=f_sub, fill=(51, 65, 85, 255))
        ys += 36
    im.save(out_png)


def _render_tk_s2_overlay(meta: dict, angle_index: int, out_png: Path) -> None:
    """TikTok Safe-Zone Scene 2 Hero Data HUD (clamped strictly to x=58..916, y=138..1296)."""
    im = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    skin = FORMAT_SKINS[angle_index % len(FORMAT_SKINS)]

    _draw_pill_badge(
        d, TK_LEFT_X, TK_TOP_Y, skin["badge"], _font(BOLD_FONT, 23),
        skin["pill_bg"], skin["pill_fg"], max_right=896, height=48, radius=24,
    )
    kicker = str(meta.get("midpoint_badge_kicker") or meta.get("card_right_label") or "PRAXIS-RICHTWERT").upper()
    hero_val = str(meta.get("midpoint_badge_hero") or meta.get("card_right_value") or "0,70 € je Lauf")
    right_sub = str(meta.get("card_right_sub") or "Nachgerechnet für DACH-Haushalte · getecoback.com")

    d.rounded_rectangle((TK_LEFT_X, 854, TK_RIGHT_X, 1292), radius=28, fill=skin["card_bg"], outline=skin["card_border"], width=5)
    _draw_pill_badge(d, 86, 882, f"✓  {kicker}", _font(BOLD_FONT, 21), skin["pill_bg"], skin["pill_fg"], max_right=892, height=42)
    f_hero = _font(BOLD_FONT, 60)
    yh = 946
    for ln in _wrap_lines(d, hero_val, f_hero, max_width=784, max_lines=2):
        d.text((86, yh), ln, font=f_hero, fill=skin["hero_fg"])
        yh += 70
    for idx_s, ln in enumerate(_wrap_lines(d, right_sub, _font(BOLD_FONT, 25), max_width=788, max_lines=2)):
        d.text((86, max(yh + 10, 1152) + idx_s * 35), ln, font=_font(BOLD_FONT, 25), fill=skin["sub_fg"])
    im.save(out_png)


def _render_tk_s3_browser_overlay(meta: dict, angle_index: int, out_png: Path, ui_frame: str = "browser") -> None:
    """TikTok Safe-Zone Scene 3 Browser Shell (pill at y=138 >= 130, outer right edge x=916 <= 940)."""
    im = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    skin = FORMAT_SKINS[angle_index % len(FORMAT_SKINS)]

    _draw_pill_badge(
        d, TK_LEFT_X, TK_TOP_Y, "LIVE-RECHNER · GETECOBACK.COM/GO", _font(BOLD_FONT, 20),
        skin["pill_bg"], skin["pill_fg"], max_right=896, height=42, radius=21,
    )
    ui_heading = str(meta.get("ui_demo_heading") or "Eigene Werte live nachrechnen")
    for ln in _wrap_lines(d, ui_heading, _font(BOLD_FONT, 31), max_width=830, max_lines=1):
        _draw_stroked_text(d, (60, 190), ln, _font(BOLD_FONT, 31), fill=(255, 255, 255, 255), stroke_width=4)

    if ui_frame == "phone":
        # Smartphone bezel x=46..928 (+side keys to 934 < 940), y=234..1338 around the 834x1014 UI slot
        draw_phone_frame(d, skin, (70, 296, 834, 1014))
        im.save(out_png)
        return

    # Outer browser card x=58..916, y=242..1324 -> inner UI viewport 834x1014 at x=70, y=296
    d.rounded_rectangle((TK_LEFT_X, 242, TK_RIGHT_X, 1324), radius=24, fill=(255, 255, 255, 248), outline=skin["card_border"], width=4)
    d.rounded_rectangle((74, 254, 900, 288), radius=10, fill=(241, 245, 249, 255))
    d.ellipse((88, 264, 102, 278), fill=(239, 68, 68, 255))
    d.ellipse((110, 264, 124, 278), fill=(245, 158, 11, 255))
    d.ellipse((132, 264, 146, 278), fill=(16, 185, 129, 255))
    d.text((164, 258), "https://getecoback.com/go — Kostenloser Rechner", font=_font(BOLD_FONT, 18), fill=(15, 23, 42, 255))
    im.save(out_png)


def _render_tk_s4_endcard_overlay(meta: dict, angle_index: int, out_png: Path, cta_text: str = "") -> None:
    """TikTok Safe-Zone Scene 4 Open-Footage 1-vs-2 Debate + Bio-Funnel Card with mandatory `Werbung · Eigenes Portal` badge."""
    from ecoback_shorts.hybrid_renderer import _derive_debate_options

    im = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    skin = FORMAT_SKINS[angle_index % len(FORMAT_SKINS)]
    poll_q, opt1, opt2 = _derive_debate_options(meta)

    _draw_pill_badge(
        d, TK_LEFT_X, TK_TOP_Y, "WERBUNG · EIGENES PORTAL · 1 ODER 2", _font(BOLD_FONT, 19),
        (250, 204, 21, 252), (15, 23, 42, 255), max_right=TK_RIGHT_X, height=44, radius=22,
    )

    # Floating 1-vs-2 Debate Card (x=58..916, y=476..956) — leaves upper footage unobstructed
    d.rounded_rectangle((TK_LEFT_X, 476, TK_RIGHT_X, 956), radius=28, fill=(15, 23, 42, 238), outline=(250, 204, 21, 255), width=5)
    f_q = _font(BOLD_FONT, 34)
    yq = 506
    for ln in _wrap_lines(d, poll_q, f_q, max_width=790, max_lines=2):
        d.text((86, yq), ln, font=f_q, fill=(255, 255, 255, 255))
        yq += 42

    tile_top = max(yq + 16, 608)
    tile_bot = 856
    d.rounded_rectangle((84, tile_top, 468, tile_bot), radius=22, fill=(255, 241, 242, 248), outline=(244, 63, 94, 255), width=4)
    d.rounded_rectangle((500, tile_top, 890, tile_bot), radius=22, fill=(236, 253, 245, 248), outline=(16, 185, 129, 255), width=4)
    d.ellipse((104, tile_top + 18, 168, tile_top + 82), fill=(225, 29, 72, 255))
    d.text((126, tile_top + 28), "1", font=_font(BOLD_FONT, 36), fill=(255, 255, 255, 255))
    d.ellipse((520, tile_top + 18, 584, tile_top + 82), fill=(5, 150, 105, 255))
    d.text((542, tile_top + 28), "2", font=_font(BOLD_FONT, 36), fill=(255, 255, 255, 255))

    f_opt = _font(BOLD_FONT, 28)
    y1 = tile_top + 100
    for ln in _wrap_lines(d, opt1, f_opt, max_width=340, max_lines=2):
        d.text((104, y1), ln, font=f_opt, fill=(136, 19, 55, 255))
        y1 += 36
    y2 = tile_top + 100
    for ln in _wrap_lines(d, opt2, f_opt, max_width=340, max_lines=2):
        d.text((520, y2), ln, font=f_opt, fill=(6, 78, 59, 255))
        y2 += 36

    d.text((86, 884), "→ Schreib 1 oder 2 + deinen Tarif in die Kommentare!", font=_font(BOLD_FONT, 23), fill=(250, 204, 21, 255))

    # Compact Bio-Funnel Strip (x=58..916, y=978..1304 <= 1340 TikTok safe zone)
    d.rounded_rectangle((TK_LEFT_X, 978, TK_RIGHT_X, 1304), radius=26, fill=(6, 78, 59, 250), outline=(16, 185, 129, 255), width=4)
    d.text((88, 1008), "@ecobackde → Link im Profil", font=_font(BOLD_FONT, 34), fill=(255, 255, 255, 255))
    d.text((88, 1058), "getecoback.com/go · Kostenloser Rechner", font=_font(BOLD_FONT, 26), fill=(167, 243, 208, 255))
    tool_hint = str(meta.get("card_heading") or "Eigene Stromkosten & Werte direkt prüfen")[:46]
    d.text((88, 1104), f"Check: {tool_hint}", font=_font(BOLD_FONT, 23), fill=(209, 250, 229, 255))
    if cta_text:
        _draw_pill_badge(
            d, 88, 1154, cta_text, _font(BOLD_FONT, 22), skin["pill_bg"], skin["pill_fg"], max_right=884, height=50, radius=25
        )
        d.text((88, 1226), "Kostenlos · ohne Anmeldung · DE · AT · CH", font=_font(REGULAR_FONT, 20), fill=(209, 250, 229, 255))
    else:
        d.text((88, 1196), "Ohne Anmeldung · Deutschland · Österreich · Schweiz", font=_font(BOLD_FONT, 22), fill=(209, 250, 229, 255))
    im.save(out_png)


def _render_tk_subtitle_overlay(
    text: str,
    step_idx: int,
    total_steps: int,
    angle_index: int,
    out_png: Path,
) -> None:
    """TikTok Safe-Zone 2-line subtitle strip (x=58..916, height <= 184; overlaid at y=1418 -> max_y <= 1602 <= 1640)."""
    im = Image.new("RGBA", (CANVAS_W, 190), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    skin = FORMAT_SKINS[angle_index % len(FORMAT_SKINS)]
    f_sub = _font(BOLD_FONT, 34)

    lines = _wrap_lines(d, str(text).strip(), f_sub, max_width=788, max_lines=2)
    box_h = max(90, 36 + len(lines) * 44)
    top_y = 4
    bot_y = min(182, top_y + box_h)

    d.rounded_rectangle((TK_LEFT_X, top_y, TK_RIGHT_X, bot_y), radius=22, fill=(10, 15, 28, 226), outline=(255, 255, 255, 168), width=2)
    prog_w = int(812 * ((step_idx + 1) / max(1, total_steps)))
    d.rounded_rectangle((80, top_y + 10, 80 + prog_w, top_y + 15), radius=3, fill=skin["pill_bg"])

    y = top_y + 22
    for ln in lines:
        x = 80.0
        for tok in ln.split(" "):
            stripped = tok.strip(".,:;!?()\"'„“")
            color = skin["caption_hi"] if HIGHLIGHT_TOKEN_RE.match(stripped) else (255, 255, 255, 255)
            d.text((x, y), tok, font=f_sub, fill=color)
            x += d.textlength(tok + " ", font=f_sub)
        y += 43
    im.save(out_png)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def maybe_upload_tiktok_pack_to_r2(pack_dir: Path, slug_prefix: str) -> dict:
    """Optional S3-SigV4 upload to Cloudflare R2 staging bucket (no-op if env vars unset; NEVER posts to TikTok)."""
    bucket = os.environ.get("TIKTOK_R2_BUCKET", "").strip()
    endpoint = os.environ.get("CLOUDFLARE_R2_ENDPOINT", "").strip().rstrip("/")
    access_key = os.environ.get("CLOUDFLARE_R2_ACCESS_KEY_ID", "").strip()
    secret_key = os.environ.get("CLOUDFLARE_R2_SECRET_ACCESS_KEY", "").strip()
    if not (bucket and endpoint and access_key and secret_key):
        return {"uploaded": False, "mode": "github_artifact_only"}

    day_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    uploaded_keys: list[str] = []
    host = urlparse(endpoint).netloc

    def _sign(key: bytes, msg: str) -> bytes:
        return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()

    for fname, ctype in [
        ("tiktok_final.mp4", "video/mp4"),
        ("tiktok_cover.jpg", "image/jpeg"),
        ("tiktok_caption.txt", "text/plain; charset=utf-8"),
        ("tiktok_manifest.json", "application/json; charset=utf-8"),
    ]:
        fpath = pack_dir / fname
        if not fpath.is_file():
            continue
        payload = fpath.read_bytes()
        payload_hash = hashlib.sha256(payload).hexdigest()
        now = datetime.now(timezone.utc)
        amz_date = now.strftime("%Y%m%dT%H%M%SZ")
        datestamp = now.strftime("%Y%m%d")
        obj_key = f"tiktok-de/{day_str}/{slug_prefix}/{fname}"
        canonical_uri = f"/{bucket}/{obj_key}"
        canonical_headers = f"content-type:{ctype}\nhost:{host}\nx-amz-content-sha256:{payload_hash}\nx-amz-date:{amz_date}\n"
        signed_headers = "content-type;host;x-amz-content-sha256;x-amz-date"
        canonical_req = f"PUT\n{canonical_uri}\n\n{canonical_headers}\n{signed_headers}\n{payload_hash}"
        scope = f"{datestamp}/auto/s3/aws4_request"
        string_to_sign = f"AWS4-HMAC-SHA256\n{amz_date}\n{scope}\n{hashlib.sha256(canonical_req.encode('utf-8')).hexdigest()}"
        k_date = _sign(("AWS4" + secret_key).encode("utf-8"), datestamp)
        k_region = _sign(k_date, "auto")
        k_service = _sign(k_region, "s3")
        k_signing = _sign(k_service, "aws4_request")
        signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
        auth_hdr = f"AWS4-HMAC-SHA256 Credential={access_key}/{scope}, SignedHeaders={signed_headers}, Signature={signature}"
        resp = requests.put(
            f"{endpoint}{canonical_uri}",
            data=payload,
            headers={
                "Content-Type": ctype,
                "x-amz-content-sha256": payload_hash,
                "x-amz-date": amz_date,
                "Authorization": auth_hdr,
            },
            timeout=60,
        )
        resp.raise_for_status()
        uploaded_keys.append(obj_key)

    return {"uploaded": True, "mode": "r2_and_github_artifact", "bucket": bucket, "keys": uploaded_keys}


def export_tiktok_bundle(
    *,
    meta: dict,
    target_url: str,
    angle_index: int,
    render_info: dict,
    work_dir: Path,
    out_pack_dir: Path,
) -> dict:
    """Export datacenter-safe TikTok Germany pack (`tiktok_final.mp4`, `tiktok_cover.jpg`, `tiktok_caption.txt`)."""
    assert_pure_german_ecoback_source(target_url, meta)
    out_pack_dir.mkdir(parents=True, exist_ok=True)
    tk_work = work_dir / "tiktok_build"
    tk_work.mkdir(parents=True, exist_ok=True)

    topic_domain = str(meta.get("topic_domain") or "power_tariff_water")
    cover_hook = build_short_cover_hook(meta, topic_domain=topic_domain)
    caption_text = build_tiktok_caption(meta, topic_domain=topic_domain)

    d_s1a, d_s1b, d_s2, d_s3, d_s4 = render_info["segment_durations"]
    intervals: list[tuple[float, float]] = render_info["beat_intervals"]
    total_dur = float(render_info["duration_sec"])
    mix_wav = Path(render_info["mix_wav"])
    ui_meta = render_info["ui_capture"]
    beats = [str(b).strip() for b in (meta.get("beats") or []) if str(b).strip()][:6]
    pack = render_info.get("creative_pack") or get_creative_pack(angle_index)
    transition = str(pack.get("transition") or "cut")
    # Vertical slide entrances could briefly cross the TikTok safe-zone bounds -> horizontal/fade only
    entrance = str(pack.get("entrance") or "none")
    if entrance not in TIKTOK_SAFE_ENTRANCES:
        entrance = "fade"

    bg_s1a = work_dir / "bg_s1a.mp4"
    bg_s1b = work_dir / "bg_s1b.mp4"
    bg_s2 = work_dir / "bg_s2.mp4"
    bg_s3 = work_dir / "bg_s3.mp4"
    bg_s4 = work_dir / "bg_s4.mp4"

    # 1. Render & pixel-verify all TikTok Safe-Zone overlays
    ov_03s = tk_work / "tk_ov_03s_hook.png"
    ov_s1a = tk_work / "tk_ov_s1a.png"
    ov_s1b = tk_work / "tk_ov_s1b.png"
    ov_s2 = tk_work / "tk_ov_s2.png"
    ov_s3 = tk_work / "tk_ov_s3.png"
    ov_s4 = tk_work / "tk_ov_s4.png"

    _render_tiktok_opening_03s_hook_png(cover_hook, angle_index, ov_03s)
    _render_tk_s1a_overlay(meta, angle_index, ov_s1a)
    _render_tk_s1b_overlay(meta, angle_index, ov_s1b)
    _render_tk_s2_overlay(meta, angle_index, ov_s2)
    _render_tk_s3_browser_overlay(meta, angle_index, ov_s3, ui_frame=str(pack.get("ui_frame") or "browser"))
    _render_tk_s4_endcard_overlay(meta, angle_index, ov_s4, cta_text=cta_line_for(pack))

    safe_checks = {
        "opening_03s_hook": verify_tiktok_safe_zone_png(ov_03s),
        "s1a_hook": verify_tiktok_safe_zone_png(ov_s1a),
        "s1b_trap": verify_tiktok_safe_zone_png(ov_s1b),
        "s2_hero": verify_tiktok_safe_zone_png(ov_s2),
        "s3_browser": verify_tiktok_safe_zone_png(ov_s3),
        "s4_endcard": verify_tiktok_safe_zone_png(ov_s4),
    }

    # 2. Export high-contrast tiktok_cover.jpg (<= 5 German words)
    cover_jpg = out_pack_dir / "tiktok_cover.jpg"
    cover_src_mp4 = bg_s2 if bg_s2.is_file() else bg_s1a
    _render_tiktok_cover_jpg(cover_src_mp4, cover_hook, meta, angle_index, cover_jpg, tk_work)

    # 3. Composite 5 TikTok Safe-Zone video segments reusing cached B-roll & 2x Playwright recording
    tk_seg_s1a = tk_work / "tk_seg_s1a.mp4"
    tk_seg_s1b = tk_work / "tk_seg_s1b.mp4"
    tk_seg_s2 = tk_work / "tk_seg_s2.mp4"
    tk_seg_s3 = tk_work / "tk_seg_s3.mp4"
    tk_seg_s4 = tk_work / "tk_seg_s4.mp4"

    _overlay_png_on_video(bg_s1a, ov_s1a, d_s1a, tk_seg_s1a)
    _overlay_png_on_video(bg_s1b, ov_s1b, d_s1b, tk_seg_s1b, transition=transition, entrance=entrance)
    _overlay_png_on_video(bg_s2, ov_s2, d_s2, tk_seg_s2, transition=transition, entrance=entrance)
    ui_motion = ui_push_in_filter(834, 1014, FPS) if pack.get("ui_push_in") else ""
    s3_bg_pre = transition_prefilter(transition, FPS)

    ui_offset = float(ui_meta.get("offsetSec") or 0.0)
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-i", str(bg_s3),
            "-loop", "1", "-framerate", str(FPS), "-t", f"{d_s3:.3f}", "-i", str(ov_s3),
            "-ss", f"{ui_offset:.3f}", "-i", str(ui_meta["videoPath"]),
            "-filter_complex",
            f"[0:v]fps={FPS},{s3_bg_pre}setsar=1[bg];"
            "[bg][1:v]overlay=0:0:shortest=1[chrome];"
            f"[2:v]scale=834:1014:force_original_aspect_ratio=increase:flags=lanczos,crop=834:1014:(iw-ow)/2:0,fps={FPS},{ui_motion}setsar=1[ui];"
            "[chrome][ui]overlay=70:296:shortest=1,format=yuv420p[v]",
            "-map", "[v]", "-t", f"{d_s3:.3f}", "-r", str(FPS), "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            str(tk_seg_s3),
        ],
        check=True,
    )
    _overlay_png_on_video(bg_s4, ov_s4, d_s4, tk_seg_s4, transition=transition, entrance=entrance)

    concat_list = tk_work / "tk_concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.resolve()}'" for p in [tk_seg_s1a, tk_seg_s1b, tk_seg_s2, tk_seg_s3, tk_seg_s4]) + "\n",
        encoding="utf-8",
    )
    concat_mp4 = tk_work / "tk_base_concat.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(concat_mp4)],
        check=True,
    )

    # 4. Composite 0.0s-0.30s opening dynamic title hook + TikTok safe-zone 2-line captions + master audio
    sub_events: list[tuple[float, float, str]] = []
    for (st, en), beat_txt in zip(intervals, beats):
        sub_events.extend(split_beat_into_subcaptions(beat_txt, st, en))

    inputs = [
        "-i", str(concat_mp4),
        "-loop", "1", "-framerate", str(FPS), "-t", f"{total_dur:.2f}", "-i", str(ov_03s),
    ]
    filters: list[str] = [
        "[0:v]setsar=1[v0]",
        "[1:v]fade=t=out:st=0.18:d=0.12:alpha=1[vhook]",
        "[v0][vhook]overlay=0:0:shortest=1:enable='lt(t,0.30)'[vbase]",
    ]
    prev_label = "vbase"

    for idx, (st, en, sub_txt) in enumerate(sub_events):
        sub_png = tk_work / f"tk_sub_{idx}.png"
        _render_tk_subtitle_overlay(sub_txt, idx, len(sub_events), angle_index, sub_png)
        safe_checks[f"sub_{idx}"] = verify_tiktok_safe_zone_png(sub_png, y_offset=TK_SUBTITLE_Y)
        in_idx = idx + 2
        inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{total_dur:.2f}", "-i", str(sub_png)]
        nxt = f"vtksub{idx}"
        st_eff = max(0.30, st) if idx == 0 else st
        end_vis = min(total_dur, en + (0.08 if idx == len(sub_events) - 1 else 0.0))
        filters.append(
            f"[{prev_label}][{in_idx}:v]overlay=0:{TK_SUBTITLE_Y}:shortest=1:enable='gte(t,{st_eff:.3f})*lt(t,{end_vis:.3f})'[{nxt}]"
        )
        prev_label = nxt

    inputs += ["-i", str(mix_wav)]
    audio_input_idx = len(sub_events) + 2
    tiktok_mp4 = out_pack_dir / "tiktok_final.mp4"

    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            *inputs,
            "-filter_complex", ";".join(filters),
            "-map", f"[{prev_label}]",
            "-map", f"{audio_input_idx}:a",
            "-t", f"{total_dur:.2f}",
            "-c:v", "libx264", "-preset", "veryfast", "-profile:v", "high", "-pix_fmt", "yuv420p", "-crf", "20",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-af", "loudnorm=I=-15:TP=-1.5:LRA=9",
            "-movflags", "+faststart",
            str(tiktok_mp4),
        ],
        check=True,
    )

    caption_file = out_pack_dir / "tiktok_caption.txt"
    caption_file.write_text(caption_text + "\n", encoding="utf-8")

    slug = Path(urlparse(target_url).path).stem or "ecoback-de"
    r2_status = maybe_upload_tiktok_pack_to_r2(out_pack_dir, slug_prefix=slug)

    manifest = {
        "account": "@ecobackde",
        "platform": "tiktok_germany",
        "delivery_mode": "manual_mobile_or_residential_ip_only_no_datacenter_upload",
        "language": "de",
        "guide_url": target_url,
        "bio_link": "https://getecoback.com/go",
        "bio_redirect_entry": "https://getecoback.com/go-tiktok",
        "duration_sec": total_dur,
        "cover_hook": cover_hook,
        "creative_pack": pack.get("id"),
        "cover_hook_word_count": len(cover_hook.split()),
        "caption": caption_text,
        "caption_char_count": len(caption_text),
        "safe_zone_contract": {
            "top_min_px": TIKTOK_SAFE_TOP_MIN_Y,
            "right_margin_min_px": TIKTOK_SAFE_RIGHT_MARGIN_PX,
            "bottom_margin_min_px": TIKTOK_SAFE_BOTTOM_MARGIN_PX,
            "all_overlays_verified": True,
        },
        "files": {
            "tiktok_final.mp4": {"bytes": tiktok_mp4.stat().st_size, "sha256": _sha256_file(tiktok_mp4)},
            "tiktok_cover.jpg": {"bytes": cover_jpg.stat().st_size, "sha256": _sha256_file(cover_jpg)},
            "tiktok_caption.txt": {"bytes": caption_file.stat().st_size, "sha256": _sha256_file(caption_file)},
        },
        "r2_sync": r2_status,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    manifest_file = out_pack_dir / "tiktok_manifest.json"
    manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest
