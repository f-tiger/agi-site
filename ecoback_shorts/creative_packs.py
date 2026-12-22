"""Creative packs for EcoBack Shorts: rotating hook designs, motion, device frames, captions and CTAs.

The 4 editorial ``FORMAT_SKINS`` in ``hybrid_renderer`` are tied to the script format (angle).
Creative packs are an independent, deterministic rotation layered on top so that two
consecutive Shorts never share the same cold-open look, transitions, Scene-3 device frame,
caption style or end-card engagement prompt (4 skins x 5 packs = 20 combinations).

Everything here is pure Pillow + ffmpeg filter strings — no extra API calls, no new assets.
All engagement prompts are honest viewer actions (save / share / comment / rewatch / follow);
none promises replies, giveaways or savings that the page does not support.
"""
from __future__ import annotations

from pathlib import Path
import re

from PIL import Image, ImageDraw

CREATIVE_PACKS: list[dict] = [
    {
        "id": "cinema_classic",
        "hook_style": "stroked_top",
        "entrance": "fade",
        "transition": "cut",
        "ui_frame": "browser",
        "ui_push_in": False,
        "caption_style": "dark_box",
        "cta": "save",
    },
    {
        "id": "giant_number_pop",
        "hook_style": "giant_number",
        "entrance": "slide_up",
        "transition": "flash",
        "ui_frame": "phone",
        "ui_push_in": True,
        "caption_style": "pop_chip",
        "cta": "share",
    },
    {
        "id": "question_bubble",
        "hook_style": "question_bubble",
        "entrance": "slide_left",
        "transition": "zoom_punch",
        "ui_frame": "browser",
        "ui_push_in": True,
        "caption_style": "accent_bar",
        "cta": "comment",
    },
    {
        "id": "warning_tape",
        "hook_style": "warning_tape",
        "entrance": "drop",
        "transition": "flash",
        "ui_frame": "phone",
        "ui_push_in": False,
        "caption_style": "dark_box",
        "cta": "rewatch",
    },
    {
        "id": "sticky_note",
        "hook_style": "sticky_note",
        "entrance": "slide_up",
        "transition": "dip_black",
        "ui_frame": "phone",
        "ui_push_in": True,
        "caption_style": "pop_chip",
        "cta": "follow",
    },
]

CTA_LINES: dict[str, str] = {
    "save": "★ Speichern & vor der Stromrechnung nachrechnen",
    "share": "↗ Schick das deiner WG oder deinen Eltern",
    "comment": "✎ Dein Tarif in ct/kWh? Ab in die Kommentare",
    "rewatch": "↻ Nochmal ansehen: Achte auf die erste Zahl",
    "follow": "♥ Folgen für den nächsten 30-Sek-Check",
}

# Entrances that never move pixels down/up out of the TikTok safe zone.
TIKTOK_SAFE_ENTRANCES = {"fade", "slide_left"}

NUMBER_TOKEN_RE = re.compile(
    r"(?:[<>≈~+\-]\s?)?\d+(?:[.,]\d+)?(?:\s?[–-]\s?\d+(?:[.,]\d+)?)?\s?"
    r"(?:€|%|°C|ct/kWh|kWh|Wh|W|L/Tag|Liter|m²|dB\(A\)|Std\.?|Min\.?|Jahre)?",
)


def get_creative_pack(index: int | None) -> dict:
    idx = int(index or 0) % len(CREATIVE_PACKS)
    pack = dict(CREATIVE_PACKS[idx])
    pack["index"] = idx
    return pack


def pick_creative_index(seq: int, last_index: int | None) -> int:
    """Rotate with period 5 (coprime with the 4 format angles) and never repeat the previous pack."""
    idx = int(seq) % len(CREATIVE_PACKS)
    if last_index is not None and idx == int(last_index) % len(CREATIVE_PACKS):
        idx = (idx + 1) % len(CREATIVE_PACKS)
    return idx


def cta_line_for(pack: dict) -> str:
    return CTA_LINES.get(str(pack.get("cta") or "save"), CTA_LINES["save"])


def extract_hero_number(meta: dict) -> str:
    """Return the most striking digit+unit token (e.g. '0,70 €', '600 W', '14 °C') or ''."""
    for key in ("midpoint_badge_hero", "card_right_value", "hook_headline", "card_left_value"):
        raw = str(meta.get(key) or "")
        for m in NUMBER_TOKEN_RE.finditer(raw):
            tok = m.group(0).strip()
            if re.search(r"\d", tok) and (len(re.sub(r"\D", "", tok)) >= 2 or re.search(r"[€%°WC]", tok)):
                return tok
    return ""


# --------------------------------------------------------------------------------------
# ffmpeg motion helpers
# --------------------------------------------------------------------------------------

def transition_prefilter(transition: str, fps: int, width: int = 1080, height: int = 1920) -> str:
    """Filter chain fragment (with trailing comma) applied to a segment's background at t=0."""
    if transition == "flash":
        return "fade=t=in:st=0:d=0.16:color=white,"
    if transition == "dip_black":
        return "fade=t=in:st=0:d=0.20:color=black,"
    if transition == "zoom_punch":
        return (
            "zoompan=z='if(lte(on,7),1.12-0.017*on,1)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            f":d=1:s={width}x{height}:fps={fps},"
        )
    return ""


def entrance_overlay(entrance: str) -> tuple[str, str, str]:
    """Return (overlay_prefilter, x_expr, y_expr) for an eased 0.3s overlay entrance."""
    fade = "fade=t=in:st=0:d=0.22:alpha=1,"
    ease = "pow(1-t/0.3,2)"
    if entrance == "slide_up":
        return fade, "0", f"'if(lt(t,0.3),110*{ease},0)'"
    if entrance == "slide_left":
        return fade, f"'if(lt(t,0.3),-160*{ease},0)'", "0"
    if entrance == "drop":
        return fade, "0", f"'if(lt(t,0.3),-80*{ease},0)'"
    if entrance == "fade":
        return fade, "0", "0"
    return "", "0", "0"


def ui_push_in_filter(width: int, height: int, fps: int) -> str:
    """Slow ~7% push-in on the live UI recording (top-anchored so headers stay readable)."""
    return (
        f"zoompan=z='min(1.07,1+0.0011*on)':x='iw/2-(iw/zoom/2)':y=0:d=1:s={width}x{height}:fps={fps},"
    )


# --------------------------------------------------------------------------------------
# Pillow drawing helpers (lazy import of hybrid_renderer helpers to avoid an import cycle)
# --------------------------------------------------------------------------------------

def _hr():
    from ecoback_shorts import hybrid_renderer as hr

    return hr


def _hook_text(meta: dict) -> str:
    return str(meta.get("hook_headline") or meta.get("title") or "").replace("#Shorts", "").strip()


SITE_BRAND_DOMAIN = "getecoback.com"
SITE_BRAND_TILE_RGB = (10, 77, 122)  # #0a4d7a — same tile colour as getecoback.com/favicon.svg


def format_first3s_cta_badge(meta: dict | None) -> str:
    """Build compact first-3s visible CTA pill text ('getecoback.com/19 · #19' or '/go' fallback)."""
    m = meta if isinstance(meta, dict) else {}
    raw_code = str(m.get("short_code") or m.get("go_code") or m.get("video_code") or "").strip().lstrip("#/")
    if raw_code.isascii() and raw_code.isdigit():
        num = int(raw_code)
        if 1 <= num <= 9999:
            return f"RECHNER: getecoback.com/{num} · #{num:02d}"
        return "RECHNER: getecoback.com/go"
    if raw_code and raw_code.isascii() and raw_code.replace("-", "").replace("_", "").isalnum():
        return f"RECHNER: getecoback.com/go · #{raw_code[:12]}"
    return "RECHNER: getecoback.com/go"


def _draw_snowflake(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float, fill, width: int = 3) -> None:
    """Vector re-draw of the favicon's ❄ glyph (no font dependency)."""
    import math

    for k in range(3):
        a = math.radians(90 + 60 * k)
        dx, dy = r * math.cos(a), r * math.sin(a)
        d.line([(cx - dx, cy - dy), (cx + dx, cy + dy)], fill=fill, width=width)
    for k in range(6):
        a = math.radians(90 + 60 * k)
        bx, by = cx + 0.62 * r * math.cos(a), cy + 0.62 * r * math.sin(a)
        for s in (-1, 1):
            b = a + s * math.radians(40)
            d.line([(bx, by), (bx + 0.36 * r * math.cos(b), by + 0.36 * r * math.sin(b))], fill=fill, width=max(2, width - 1))


def site_brand_badge_width(d: ImageDraw.ImageDraw) -> int:
    hr = _hr()
    f = hr._font(hr.BOLD_FONT, 22)
    return 8 + 34 + 12 + int(d.textlength(SITE_BRAND_DOMAIN, font=f)) + 18


def draw_site_brand_badge(d: ImageDraw.ImageDraw, *, y: int = 132, right: int = 900) -> int:
    """Constant site-authority badge (favicon tile + getecoback.com). Returns its left x."""
    hr = _hr()
    f = hr._font(hr.BOLD_FONT, 22)
    x0 = right - site_brand_badge_width(d)
    d.rounded_rectangle((x0, y, right, y + 46), radius=23, fill=(255, 255, 255, 242), outline=(*SITE_BRAND_TILE_RGB, 255), width=2)
    tx0, ty0 = x0 + 6, y + 6
    d.rounded_rectangle((tx0, ty0, tx0 + 34, ty0 + 34), radius=8, fill=(*SITE_BRAND_TILE_RGB, 255))
    _draw_snowflake(d, tx0 + 17, ty0 + 17, 12, (255, 255, 255, 255), width=3)
    d.text((tx0 + 34 + 12, y + 10), SITE_BRAND_DOMAIN, font=f, fill=(*SITE_BRAND_TILE_RGB, 255))
    return x0


def render_hook_variant(meta: dict, skin: dict, pack: dict, out_png: Path) -> None:
    """Scene 1A cold-open hook in one of 4 creative designs (falls back to bubble without a number)."""
    hr = _hr()
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    style = str(pack.get("hook_style") or "question_bubble")
    hook = _hook_text(meta)
    number = extract_hero_number(meta)
    if style == "giant_number" and not number:
        style = "question_bubble"

    # Soft top gradient keeps white text legible over bright footage
    for y in range(0, 560):
        alpha = int(max(0.0, 120.0 * (1.0 - (y / 560.0) ** 1.4)))
        d.line([(0, y), (1080, y)], fill=(10, 16, 28, alpha))

    brand_x0 = draw_site_brand_badge(d)
    hr._draw_pill_badge(
        d, 58, 132, str(skin["badge"]), hr._font(hr.BOLD_FONT, 22),
        skin["pill_bg"], skin["pill_fg"], max_right=brand_x0 - 14, height=46, radius=23,
    )

    if style == "giant_number":
        f_num = hr._font(hr.BOLD_FONT, 150)
        size = 150
        while size > 84 and d.textlength(number, font=f_num) > 840:
            size -= 8
            f_num = hr._font(hr.BOLD_FONT, size)
        # Offset colour shadow for a punchy "sticker" look
        d.text((70, 214), number, font=f_num, fill=skin["pill_bg"])
        hr._draw_stroked_text(d, (60, 204), number, f_num, fill=(255, 255, 255, 255), stroke_width=7)
        y = 214 + size + 26
        f_hook = hr._font(hr.BOLD_FONT, 40)
        for ln in hr._wrap_lines(d, hook, f_hook, max_width=830, max_lines=2):
            hr._draw_stroked_text(d, (62, y), ln, f_hook, fill=(255, 255, 255, 255), stroke_width=5)
            y += 52

    elif style == "question_bubble":
        f_q = hr._font(hr.BOLD_FONT, 44)
        lines = hr._wrap_lines(d, hook, f_q, max_width=760, max_lines=3)
        top, h = 206, 92 + len(lines) * 56
        d.rounded_rectangle((58, top, 900, top + h), radius=38, fill=(255, 255, 255, 246), outline=skin["card_border"], width=5)
        d.polygon([(150, top + h - 4), (230, top + h - 4), (150, top + h + 54)], fill=(255, 255, 255, 246))
        d.line([(150, top + h + 54), (150, top + h - 2)], fill=skin["card_border"], width=5)
        d.line([(150, top + h + 54), (230, top + h - 2)], fill=skin["card_border"], width=5)
        hr._draw_pill_badge(d, 88, top + 22, "KURZE FRAGE:", hr._font(hr.BOLD_FONT, 20), skin["pill_bg"], skin["pill_fg"], max_right=860, height=40)
        y = top + 78
        for ln in lines:
            d.text((90, y), ln, font=f_q, fill=(15, 23, 42, 255))
            y += 56

    elif style == "warning_tape":
        band_top, band_h = 204, 74
        tape = Image.new("RGBA", (1300, band_h), (250, 204, 21, 250))
        td = ImageDraw.Draw(tape)
        for x0 in range(-band_h, 1300, 64):
            td.polygon([(x0, band_h), (x0 + 32, band_h), (x0 + 32 + band_h, 0), (x0 + band_h, 0)], fill=(17, 24, 39, 250))
        label = str(meta.get("midpoint_badge_kicker") or "PRAXIS-CHECK").upper()[:24]
        f_lab = hr._font(hr.BOLD_FONT, 34)
        lw = int(td.textlength(label, font=f_lab)) + 48
        lx = (1300 - lw) // 2
        td.rectangle((lx, 8, lx + lw, band_h - 8), fill=(250, 204, 21, 255))
        td.text((lx + 24, 17), label, font=f_lab, fill=(17, 24, 39, 255))
        tape = tape.rotate(-2.2, resample=Image.Resampling.BICUBIC, expand=True)
        im.alpha_composite(tape, (-110, band_top))
        y = band_top + 128
        f_hook = hr._font(hr.BOLD_FONT, 46)
        for ln in hr._wrap_lines(d, hook, f_hook, max_width=830, max_lines=2):
            hr._draw_stroked_text(d, (62, y), ln, f_hook, fill=(255, 255, 255, 255), stroke_width=6)
            y += 58

    else:  # sticky_note
        note_w, note_h = 760, 330
        note = Image.new("RGBA", (note_w, note_h), (0, 0, 0, 0))
        nd = ImageDraw.Draw(note)
        nd.rectangle((10, 14, note_w - 1, note_h - 1), fill=(0, 0, 0, 60))
        nd.rectangle((0, 0, note_w - 12, note_h - 14), fill=(254, 240, 138, 252))
        nd.polygon([(note_w - 92, note_h - 14), (note_w - 12, note_h - 94), (note_w - 12, note_h - 14)], fill=(250, 204, 21, 255))
        f_note = hr._font(hr.BOLD_FONT, 46)
        ny = 64
        for ln in hr._wrap_lines(nd, hook, f_note, max_width=note_w - 110, max_lines=3):
            nd.text((44, ny), ln, font=f_note, fill=(30, 27, 75, 255))
            ny += 60
        nd.line([(44, ny + 10), (min(note_w - 120, 44 + 360), ny + 10)], fill=skin["pill_bg"], width=8)
        note = note.rotate(2.6, resample=Image.Resampling.BICUBIC, expand=True)
        im.alpha_composite(note, (84, 200))
        tape = Image.new("RGBA", (190, 48), (255, 255, 255, 170))
        tape = tape.rotate(-6, resample=Image.Resampling.BICUBIC, expand=True)
        im.alpha_composite(tape, (380, 186))

    # First-3s high-contrast short-code CTA pill (strictly inside Shorts/TikTok safe zone: x<=900, y=1232..1276 < 1290 < 1300)
    cta_label = format_first3s_cta_badge(meta)
    hr._draw_pill_badge(
        d,
        58,
        1232,
        cta_label,
        hr._font(hr.BOLD_FONT, 22),
        (10, 77, 122, 238),
        (255, 255, 255, 255),
        max_right=900,
        height=44,
        radius=22,
    )

    im.save(out_png)


def draw_phone_frame(d: ImageDraw.ImageDraw, skin: dict, slot: tuple[int, int, int, int]) -> None:
    """Dark smartphone bezel around the UI slot (x, y, w, h) with a dynamic-island LIVE pill."""
    hr = _hr()
    x, y, w, h = slot
    d.rounded_rectangle((x - 24, y - 62, x + w + 24, y + h + 28), radius=58, fill=(17, 24, 39, 255), outline=skin["card_border"], width=4)
    d.rounded_rectangle((x - 30, y + 150, x - 24, y + 230), radius=3, fill=(55, 65, 81, 255))
    d.rounded_rectangle((x + w + 24, y + 120, x + w + 30, y + 250), radius=3, fill=(55, 65, 81, 255))
    cx = x + w // 2
    d.rounded_rectangle((cx - 120, y - 48, cx + 120, y - 14), radius=17, fill=(0, 0, 0, 255))
    d.ellipse((cx - 98, y - 39, cx - 82, y - 23), fill=(239, 68, 68, 255))
    d.text((cx - 72, y - 42), "LIVE · getecoback.com/go", font=hr._font(hr.BOLD_FONT, 17), fill=(255, 255, 255, 255))


def render_caption_variant(
    text: str,
    step_idx: int,
    total_steps: int,
    skin: dict,
    style: str,
    out_png: Path,
    *,
    canvas_h: int = 196,
    left: int = 56,
    right: int = 920,
) -> None:
    """Alternative caption looks: `pop_chip` (stroked words + coloured number chips) or `accent_bar`."""
    hr = _hr()
    im = Image.new("RGBA", (1080, canvas_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    prog_w = int((right - left - 46) * ((step_idx + 1) / max(1, total_steps)))

    if style == "accent_bar":
        f_sub = hr._font(hr.BOLD_FONT, 35)
        lines = hr._wrap_lines(d, str(text).strip(), f_sub, max_width=right - left - 70, max_lines=2)
        bot = min(canvas_h - 6, 6 + max(92, 40 + len(lines) * 46))
        d.rounded_rectangle((left, 6, right, bot), radius=20, fill=(255, 255, 255, 238))
        d.rounded_rectangle((left, 6, left + 14, bot), radius=7, fill=skin["pill_bg"])
        d.rounded_rectangle((left + 32, 16, left + 32 + prog_w, 20), radius=2, fill=skin["card_border"])
        y = 30
        for ln in lines:
            x = float(left + 36)
            for tok in ln.split(" "):
                stripped = tok.strip(".,:;!?()\"'„“")
                color = skin["hero_fg"] if hr.HIGHLIGHT_TOKEN_RE.match(stripped) else (15, 23, 42, 255)
                d.text((x, y), tok, font=f_sub, fill=color)
                x += d.textlength(tok + " ", font=f_sub)
            y += 46
        im.save(out_png)
        return

    # pop_chip
    f_sub = hr._font(hr.BOLD_FONT, 40)
    lines = hr._wrap_lines(d, str(text).strip(), f_sub, max_width=right - left - 60, max_lines=2)
    d.rounded_rectangle((left + 22, 8, left + 22 + prog_w, 14), radius=3, fill=skin["pill_bg"])
    y = 30
    for ln in lines:
        x = float(left + 24)
        for tok in ln.split(" "):
            stripped = tok.strip(".,:;!?()\"'„“")
            tw = d.textlength(tok, font=f_sub)
            if hr.HIGHLIGHT_TOKEN_RE.match(stripped):
                d.rounded_rectangle((x - 8, y - 4, x + tw + 8, y + 50), radius=12, fill=skin["pill_bg"])
                d.text((x, y), tok, font=f_sub, fill=skin["pill_fg"])
            else:
                hr._draw_stroked_text(d, (x, y), tok, f_sub, fill=(255, 255, 255, 255), stroke_width=5)
            x += tw + d.textlength(" ", font=f_sub) + 4
        y += 62
    im.save(out_png)
