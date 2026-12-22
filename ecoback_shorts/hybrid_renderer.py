"""24-29s Cinema-First Dual-Veo Hybrid YouTube Shorts Renderer for EcoBack (1080x1920, 25fps).

Architecture (`hybrid-cinema-26s-v3`):
  - Segment 1A (Beat 1, ~0.0-4.8s): Full-bleed Veo 3.1 Clip A (topic-matched German home scene) + floating top pill & stroked hook headline (zero dark top box blocking frame 0.0s).
  - Segment 1B (Beat 2, ~4.8-9.8s): 1.18x optical punch-in cut on Clip A + compact floating translucent myth/trap pill.
  - Segment 2  (Beat 3, ~9.8-16.8s — COVERS t=50% YOUTUBE AUTO-THUMBNAIL!): Full-bleed Veo 3.1 Clip B (distinct macro physical proof shot) + 1 of 4 distinct German Consumer-TV editorial HUD layouts (>62% unobstructed photorealistic background + giant mobile-legible hero number).
  - Segment 3  (Beat 4, ~16.8-22.4s): Crisp 2x retina Playwright live calculator & Schnell-Check walkthrough over bright frosted moving footage backdrop.
  - Segment 4  (Beat 5, ~22.4-26.8s): High-converting `@ecobackde -> getecoback.com/go` bio-funnel action card over live moving blurred footage + seamless syntactic loop back to Beat 1.
  - Captions: Brisk 2-line sub-beat phrase captions (~2.2s cadence) inside YouTube Shorts safe zone with highlighted numbers/units.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlparse

try:
    import edge_tts
except ImportError:  # pragma: no cover - optional when only rendering Pillow overlays
    edge_tts = None
try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None
from PIL import Image, ImageDraw, ImageFilter, ImageFont
try:
    import soundfile as sf
except ImportError:  # pragma: no cover
    sf = None

from ecoback_shorts.creative_packs import (
    cta_line_for,
    draw_site_brand_badge,
    draw_phone_frame,
    entrance_overlay,
    format_first3s_cta_badge,
    get_creative_pack,
    render_caption_variant,
    render_hook_variant,
    transition_prefilter,
    ui_push_in_filter,
)

BOLD_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REGULAR_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

SAMPLE_RATE = 24000
FPS = 25

VOICE_POOL = [
    "de-DE-ConradNeural",
    "de-DE-KatjaNeural",
    "de-DE-KillianNeural",
    "de-DE-AmalaNeural",
]

# 4 Distinct German Consumer-TV Editorial Skins (distinct palette, HUD layout & color mood)
FORMAT_SKINS = [
    {
        "badge": "EURO-KOSTENCHECK",
        "layout": "amber_receipt",
        "pill_bg": (245, 158, 11, 248),
        "pill_fg": (28, 25, 23, 255),
        "card_bg": (255, 251, 235, 238),
        "card_border": (217, 119, 6, 255),
        "hero_fg": (120, 53, 15, 255),
        "sub_fg": (68, 64, 60, 255),
        "accent_hex": "#f59e0b",
        "caption_hi": (251, 191, 36, 255),
        "sky_top": (246, 224, 186),
        "wall_mid": (229, 204, 168),
        "floor_bot": (156, 112, 72),
    },
    {
        "badge": "PRAXIS-DUELL A vs. B",
        "layout": "split_duel",
        "pill_bg": (2, 132, 199, 248),
        "pill_fg": (255, 255, 255, 255),
        "card_bg": (240, 249, 255, 238),
        "card_border": (2, 132, 199, 255),
        "hero_fg": (12, 74, 110, 255),
        "sub_fg": (51, 65, 85, 255),
        "accent_hex": "#0284c7",
        "caption_hi": (56, 189, 248, 255),
        "sky_top": (208, 232, 248),
        "wall_mid": (232, 240, 246),
        "floor_bot": (164, 178, 192),
    },
    {
        "badge": "MYTHOS vs. BAUPHYSIK",
        "layout": "crimson_stamp",
        "pill_bg": (220, 38, 38, 248),
        "pill_fg": (255, 255, 255, 255),
        "card_bg": (254, 242, 242, 238),
        "card_border": (220, 38, 38, 255),
        "hero_fg": (153, 27, 27, 255),
        "sub_fg": (51, 65, 85, 255),
        "accent_hex": "#dc2626",
        "caption_hi": (253, 224, 71, 255),
        "sky_top": (196, 214, 230),
        "wall_mid": (224, 231, 238),
        "floor_bot": (132, 148, 164),
    },
    {
        "badge": "30-SEK-MESSPROTOKOLL",
        "layout": "emerald_gauge",
        "pill_bg": (5, 150, 105, 248),
        "pill_fg": (255, 255, 255, 255),
        "card_bg": (236, 253, 245, 238),
        "card_border": (5, 150, 105, 255),
        "hero_fg": (6, 78, 59, 255),
        "sub_fg": (45, 62, 56, 255),
        "accent_hex": "#059669",
        "caption_hi": (110, 231, 183, 255),
        "sky_top": (214, 242, 230),
        "wall_mid": (238, 246, 241),
        "floor_bot": (176, 154, 124),
    },
]

# Keep FORMAT_BADGES exported for any legacy caller compatibility
FORMAT_BADGES = [
    (s["badge"], s["accent_hex"], "#ffffff") for s in FORMAT_SKINS
]

SCORE_PRESETS = [
    {"bpm": 108, "notes": [220.0, 261.63, 329.63, 392.0, 196.0, 246.94, 293.66, 392.0]},
    {"bpm": 112, "notes": [246.94, 293.66, 369.99, 440.0, 220.0, 277.18, 329.63, 440.0]},
    {"bpm": 102, "notes": [196.0, 246.94, 293.66, 369.99, 174.61, 220.0, 261.63, 349.23]},
    {"bpm": 116, "notes": [261.63, 329.63, 392.0, 493.88, 220.0, 261.63, 329.63, 440.0]},
]

HIGHLIGHT_TOKEN_RE = re.compile(
    r"^(?:[+\-~≈<>]?\d+[.,]?\d*(?:[–-]\d+[.,]?\d*)?(?:%|°C|€)?|€|%|°C|kWh|Wh|W|ct/kWh|Rp\./kWh|ct|L/Tag|Liter|m²|qm|dB\(A\)|Std\.?|Min\.?)$",
    re.I,
)


def _font(path: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def _wrap_lines(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.ImageFont,
    max_width: int,
    max_lines: int = 3,
) -> list[str]:
    words = str(text or "").strip().split()
    if not words:
        return []
    lines: list[str] = []
    cur = ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if draw.textlength(trial, font=font) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        kept = lines[: max_lines - 1]
        tail = " ".join(lines[max_lines - 1 :])
        while len(tail) > 4 and draw.textlength(tail + "…", font=font) > max_width:
            tail = tail[:-2].rstrip()
        kept.append(tail + ("…" if tail != lines[max_lines - 1] else ""))
        return kept
    return lines


def split_beat_into_subcaptions(beat_text: str, st: float, en: float) -> list[tuple[float, float, str]]:
    """Split a ~4.5-5.5s spoken beat into 2 punchy 1-2 line sub-captions (~2.2s cadence)."""
    clean = re.sub(r"\s+", " ", str(beat_text or "").strip())
    words = clean.split()
    dur = max(0.6, en - st)
    if len(words) <= 7 or dur < 3.1:
        return [(round(st, 3), round(en, 3), clean)]

    # Prefer natural German clause boundary near midpoint
    mid = len(words) // 2
    best_split = mid
    for idx in range(max(3, mid - 3), min(len(words) - 2, mid + 4)):
        if words[idx - 1].endswith((",", ";", ":", "—", "–", "?")):
            best_split = idx
            break

    part_a = " ".join(words[:best_split]).strip()
    part_b = " ".join(words[best_split:]).strip()
    if not part_a or not part_b:
        return [(round(st, 3), round(en, 3), clean)]

    ratio_a = max(0.32, min(0.68, len(part_a) / max(1, len(part_a) + len(part_b))))
    t_mid = round(st + dur * ratio_a, 3)
    return [
        (round(st, 3), t_mid, part_a),
        (t_mid, round(en, 3), part_b),
    ]


async def _synthesize_tts_beats(beats: list[str], voice: str, rate: str, work_dir: Path) -> list[Path]:
    out_paths: list[Path] = []
    for idx, text in enumerate(beats):
        mp3_path = work_dir / f"beat_{idx}.mp3"
        comm = edge_tts.Communicate(str(text).strip(), voice, rate=rate)
        await comm.save(str(mp3_path))
        out_paths.append(mp3_path)
    return out_paths


def build_measured_audio_timeline(
    beats: list[str],
    voice: str,
    score_index: int,
    work_dir: Path,
) -> tuple[Path, list[tuple[float, float]], float]:
    """Synthesize 5 (or 6) German narration beats, lock into 23.5-30.5s high-APV window, and mix ducked score."""
    active_beats = [str(b).strip() for b in beats if str(b).strip()][:6]
    if len(active_beats) < 5:
        raise ValueError(f"Expected 5 narration beats for 24-29s Short, got {len(active_beats)}")

    work_dir.mkdir(parents=True, exist_ok=True)

    def _synth_and_measure(rate_str: str) -> tuple[list[np.ndarray], float]:
        for old in work_dir.glob("beat_*.mp3"):
            old.unlink(missing_ok=True)
        mp3_files = asyncio.run(_synthesize_tts_beats(active_beats, voice, rate_str, work_dir))
        arrays: list[np.ndarray] = []
        for idx, mp3 in enumerate(mp3_files):
            wav_p = work_dir / f"beat_{idx}.wav"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-ac", "1", "-ar", str(SAMPLE_RATE), str(wav_p)],
                check=True,
            )
            samples, _ = sf.read(wav_p, dtype="float32")
            arrays.append(samples)
        return arrays, sum(len(a) / SAMPLE_RATE for a in arrays)

    gap_sec, tail_hold = 0.20, 0.58
    wav_arrays, spoken_sum = _synth_and_measure("+9%")
    projected_total = 0.20 + spoken_sum + gap_sec * (len(wav_arrays) - 1) + tail_hold

    if projected_total > 31.8:
        gap_sec, tail_hold = 0.15, 0.45
        wav_arrays, spoken_sum = _synth_and_measure("+18%")
        projected_total = 0.18 + spoken_sum + gap_sec * (len(wav_arrays) - 1) + tail_hold
    elif projected_total < 23.2:
        gap_sec, tail_hold = 0.32, 0.85
        wav_arrays, spoken_sum = _synth_and_measure("+0%")
        projected_total = 0.22 + spoken_sum + gap_sec * (len(wav_arrays) - 1) + tail_hold

    if projected_total < 23.2:
        extra = 23.6 - projected_total
        gap_sec += extra / (len(wav_arrays) + 1)
        tail_hold += extra / (len(wav_arrays) + 1)

    intervals: list[tuple[float, float]] = []
    cursor_sec = 0.20
    chunks_measure: list[tuple[int, np.ndarray]] = []
    for arr in wav_arrays:
        dur = len(arr) / SAMPLE_RATE
        start_s = cursor_sec
        end_s = start_s + dur
        intervals.append((round(start_s, 3), round(end_s, 3)))
        chunks_measure.append((int(round(start_s * SAMPLE_RATE)), arr))
        cursor_sec = end_s + gap_sec

    total_duration = round(max(23.4, cursor_sec - gap_sec + tail_hold), 2)
    total_samples = int(round(total_duration * SAMPLE_RATE))
    narration = np.zeros(total_samples, dtype=np.float32)

    for start_idx, arr in chunks_measure:
        end_idx = min(total_samples, start_idx + len(arr))
        if end_idx > start_idx:
            narration[start_idx:end_idx] = arr[: end_idx - start_idx]

    preset = SCORE_PRESETS[score_index % len(SCORE_PRESETS)]
    music = np.zeros(total_samples, dtype=np.float32)
    beat_len = 60.0 / float(preset["bpm"])
    notes = preset["notes"]
    for i, t0 in enumerate(np.arange(0.0, total_duration, beat_len / 2.0)):
        idx0 = int(t0 * SAMPLE_RATE)
        n = min(int(0.76 * SAMPLE_RATE), total_samples - idx0)
        if n <= 0:
            break
        t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
        freq = float(notes[i % len(notes)])
        tone = 0.025 * (np.sin(2 * np.pi * freq * t) + 0.20 * np.sin(4 * np.pi * freq * t)) * np.exp(-6.0 * t)
        music[idx0 : idx0 + n] += tone

    win = max(1, int(0.08 * SAMPLE_RATE))
    env = np.convolve(np.abs(narration), np.ones(win, dtype=np.float32) / win, mode="same")
    duck = np.where(env > 0.014, 0.32, 0.85).astype(np.float32)
    t_axis = np.arange(total_samples, dtype=np.float32) / SAMPLE_RATE
    fade = np.minimum(1.0, np.minimum(t_axis / 0.18, np.maximum(0.0, (total_duration - t_axis) / 0.45)))

    mixed = np.clip((narration * 0.95 + music * duck) * fade, -0.97, 0.97)
    mix_wav = work_dir / "master_mix.wav"
    sf.write(mix_wav, mixed, SAMPLE_RATE)
    return mix_wav, intervals, total_duration


def _draw_pill_badge(
    d: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    font: ImageFont.ImageFont,
    bg_fill,
    text_fill,
    max_right: int = 900,
    pad_x: int = 20,
    height: int = 46,
    radius: int = 14,
) -> int:
    label = str(text or "").strip()
    while len(label) > 6 and (x + pad_x * 2 + d.textlength(label, font=font)) > max_right:
        label = label[:-2].rstrip() + "…"
    w = min(max_right - x, int(round(d.textlength(label, font=font))) + pad_x * 2)
    d.rounded_rectangle((x, y, x + w, y + height), radius=radius, fill=bg_fill)
    d.text((x + pad_x, y + (height - 24) // 2 - 1), label, font=font, fill=text_fill)
    return w


def _draw_stroked_text(
    d: ImageDraw.ImageDraw,
    pos: tuple[float, float],
    text: str,
    font: ImageFont.ImageFont,
    fill=(255, 255, 255, 255),
    stroke_fill=(10, 15, 26, 235),
    stroke_width: int = 4,
) -> None:
    d.text(pos, text, font=font, fill=fill, stroke_width=stroke_width, stroke_fill=stroke_fill)


def render_synthetic_architectural_broll_png(
    angle_index: int,
    variant: int,
    topic_domain: str,
    out_png: Path,
) -> None:
    """Bright, high-entropy daylight European home backdrop for offline unit tests / Veo fallback (never dark PPT!)."""
    skin = FORMAT_SKINS[angle_index % len(FORMAT_SKINS)]
    w, h = 1080, 1920
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]

    top_c = np.array(skin["sky_top"], dtype=np.float32)
    mid_c = np.array(skin["wall_mid"], dtype=np.float32)
    bot_c = np.array(skin["floor_bot"], dtype=np.float32)

    # Vertical architectural room gradient + sunlit diagonal window beam + natural wood/plaster micro-texture
    blend_upper = np.clip(yy / 0.62, 0.0, 1.0)[..., None]
    blend_lower = np.clip((yy - 0.62) / 0.38, 0.0, 1.0)[..., None]
    rgb = top_c * (1.0 - blend_upper) + mid_c * blend_upper
    rgb = rgb * (1.0 - blend_lower) + bot_c * blend_lower

    det_seed = sum(ord(c) for c in str(topic_domain)) % 7
    phase = 0.25 * variant + det_seed * 0.11
    sun_beam = 30.0 * np.exp(-(((xx - (0.30 + 0.28 * (variant % 2))) * 1.35 + (yy - 0.28) * 0.65) ** 2) / 0.11)
    vignette = -16.0 * ((xx - 0.5) ** 2 + (yy - 0.52) ** 2)
    subtle_wave = 5.0 * np.sin(xx * 5.2 + phase) + 4.0 * np.cos(yy * 4.1 - phase)
    rgb = np.clip(rgb + sun_beam[..., None] + vignette[..., None] + subtle_wave[..., None], 32, 252).astype(np.uint8)

    im = Image.fromarray(rgb, mode="RGB")
    d = ImageDraw.Draw(im, "RGBA")

    scene_mode = (angle_index + variant * 2) % 4
    if scene_mode == 0:
        # Scene A: Tall German sunlit casement window + stone sill + panel radiator ribs
        d.rounded_rectangle((110, 170, 960, 990), radius=18, fill=(245, 250, 255, 170), outline=(255, 255, 255, 238), width=12)
        d.line([(535, 170), (535, 990)], fill=(255, 255, 255, 238), width=14)
        d.line([(110, 580), (960, 580)], fill=(255, 255, 255, 228), width=12)
        d.rectangle((70, 990, 1000, 1044), fill=(214, 208, 198, 245))
        d.rounded_rectangle((140, 1085, 930, 1470), radius=18, fill=(244, 245, 247, 245), outline=(203, 213, 225, 255), width=4)
        for rx in range(185, 900, 48):
            d.line([(rx, 1110), (rx, 1445)], fill=(216, 224, 234, 255), width=7)
    elif scene_mode == 1:
        # Scene B: Utility laundry room split — circular dryer drum porthole left + slim white dehumidifier right
        d.rectangle((0, 790, 1080, 1920), fill=(198, 186, 170, 185))
        d.rounded_rectangle((64, 250, 520, 820), radius=28, fill=(246, 248, 250, 245), outline=(180, 194, 210, 255), width=6)
        d.ellipse((132, 370, 452, 690), fill=(92, 118, 142, 225), outline=(215, 224, 234, 255), width=16)
        d.rounded_rectangle((576, 330, 980, 830), radius=36, fill=(252, 253, 255, 248), outline=skin["card_border"], width=6)
        d.rounded_rectangle((632, 540, 924, 775), radius=18, fill=(186, 230, 253, 215), outline=(125, 211, 252, 245), width=4)
    elif scene_mode == 2:
        # Scene C: Diagonal winter skylight & circular thermo-hygrometer dial on dark walnut shelf
        d.polygon([(0, 120), (740, 120), (480, 760), (0, 760)], fill=(255, 255, 255, 110))
        d.rectangle((0, 690, 1080, 760), fill=(112, 82, 56, 240))
        d.ellipse((310, 210, 790, 690), fill=(250, 252, 255, 246), outline=(148, 163, 184, 255), width=14)
        d.ellipse((368, 268, 732, 632), fill=(226, 238, 248, 245), outline=skin["card_border"], width=6)
        d.line([(550, 450), (668, 344)], fill=(220, 38, 38, 245), width=10)
    else:
        # Scene D: Modern timber-slat living room wall + minimalist infrared panel & radiator valve macro right
        for sx in range(40, 520, 38):
            d.rectangle((sx, 140, sx + 22, 920), fill=(184, 142, 98, 210))
        d.rounded_rectangle((548, 190, 996, 760), radius=24, fill=(252, 252, 250, 248), outline=(203, 213, 225, 255), width=7)
        d.ellipse((680, 370, 880, 570), fill=skin["pill_bg"], outline=(255, 255, 255, 255), width=10)

    im = im.filter(ImageFilter.GaussianBlur(radius=0.6))
    im.save(out_png)


def render_hook_top_overlay(meta: dict, angle_index: int, out_png: Path) -> None:
    """Floating Cold-Open Hook Overlay (NO giant dark rectangle blocking top 25% of frame 0.0s!)."""
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    skin = FORMAT_SKINS[angle_index % len(FORMAT_SKINS)]

    # Soft translucent top gradient scrim (max alpha 115 -> real footage remains clearly visible right behind!)
    for y in range(0, 390):
        alpha = int(max(0.0, 112.0 * (1.0 - (y / 390.0) ** 1.35)))
        d.line([(0, y), (1080, y)], fill=(10, 16, 28, alpha))

    f_badge = _font(BOLD_FONT, 22)
    brand_x0 = draw_site_brand_badge(d)
    _draw_pill_badge(
        d,
        58,
        132,
        str(skin["badge"]),
        f_badge,
        skin["pill_bg"],
        skin["pill_fg"],
        max_right=brand_x0 - 14,
        height=46,
        radius=23,
    )

    f_hook = _font(BOLD_FONT, 42)
    hook_headline = str(meta.get("hook_headline") or meta.get("title") or "").replace("#Shorts", "").strip()
    lines = _wrap_lines(d, hook_headline, f_hook, max_width=820, max_lines=2)
    y = 196
    for ln in lines:
        _draw_stroked_text(d, (60, y), ln, f_hook, fill=(255, 255, 255, 255), stroke_fill=(12, 18, 30, 240), stroke_width=5)
        y += 54

    _draw_pill_badge(
        d,
        58,
        1232,
        format_first3s_cta_badge(meta),
        _font(BOLD_FONT, 22),
        (10, 77, 122, 238),
        (255, 255, 255, 255),
        max_right=900,
        height=44,
        radius=22,
    )

    im.save(out_png)


def render_beat2_trap_overlay(meta: dict, angle_index: int, out_png: Path) -> None:
    """Compact lower-middle floating Glass HUD Pill for Beat 2 (Trap / Common Tenant Mistake), keeping >78% real video open."""
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    skin = FORMAT_SKINS[angle_index % len(FORMAT_SKINS)]

    _draw_pill_badge(
        d,
        58,
        132,
        f"ECOBACK · {skin['badge']}",
        _font(BOLD_FONT, 21),
        skin["pill_bg"],
        skin["pill_fg"],
        max_right=890,
        height=44,
        radius=22,
    )

    # Compact floating trap card at y=980..1295 (strictly above subtitle zone y=1376 and below upper camera action)
    d.rounded_rectangle((56, 980, 922, 1295), radius=26, fill=(255, 245, 245, 234), outline=(225, 29, 72, 255), width=4)
    left_label = str(meta.get("card_left_label") or "TYPISCHE FALLE IM ALLTAG")
    _draw_pill_badge(d, 84, 1006, left_label, _font(BOLD_FONT, 20), (225, 29, 72, 255), (255, 255, 255, 255), max_right=895, height=40, radius=12)

    left_val = str(meta.get("card_left_value") or "2.000 W Dauerlast")
    f_val = _font(BOLD_FONT, 52)
    yv = 1064
    for ln in _wrap_lines(d, left_val, f_val, max_width=790, max_lines=1):
        d.text((84, yv), ln, font=f_val, fill=(159, 18, 57, 255))
        yv += 60

    left_sub = str(meta.get("card_left_sub") or "Optimistische Prüfbedingung ohne Wärmeverluste im Winter.")
    f_sub = _font(BOLD_FONT, 27)
    ys = max(yv + 6, 1138)
    for ln in _wrap_lines(d, left_sub, f_sub, max_width=795, max_lines=2):
        d.text((84, ys), ln, font=f_sub, fill=(51, 65, 85, 255))
        ys += 37

    im.save(out_png)


def render_midpoint_hero_overlay(meta: dict, angle_index: int, out_png: Path) -> None:
    """Scene 2 (t=50% YouTube Auto-Thumbnail Frame!) RGBA HUD Overlay with 4 distinct editorial visual layouts.

    Leaves y=0..830 (>60% of frame) 100% open to full-bleed photorealistic Veo Clip B macro footage,
    while placing 1 unmistakable, giant mobile-readable focal badge at y=840..1295.
    """
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    skin = FORMAT_SKINS[angle_index % len(FORMAT_SKINS)]
    layout = skin["layout"]

    # Top series badge pill (clean, compact)
    _draw_pill_badge(
        d,
        58,
        132,
        skin["badge"],
        _font(BOLD_FONT, 24),
        skin["pill_bg"],
        skin["pill_fg"],
        max_right=890,
        height=50,
        radius=25,
    )

    kicker = str(meta.get("midpoint_badge_kicker") or meta.get("card_right_label") or "PRAXIS-RICHTWERT").upper()
    hero_val = str(meta.get("midpoint_badge_hero") or meta.get("card_right_value") or "0,70 € je Lauf")
    left_val = str(meta.get("card_left_value") or "Hersteller-Labor")
    right_sub = str(meta.get("card_right_sub") or "Nachgerechnet für DACH-Haushalte · getecoback.com")

    if layout == "amber_receipt":
        # Layout 0: Warm Amber Energy-Receipt Focal Card (x=54..924, y=850..1295)
        d.rounded_rectangle((54, 850, 924, 1295), radius=30, fill=skin["card_bg"], outline=skin["card_border"], width=5)
        _draw_pill_badge(d, 84, 880, f"€ · {kicker}", _font(BOLD_FONT, 22), skin["pill_bg"], skin["pill_fg"], max_right=895, height=44)
        f_hero = _font(BOLD_FONT, 64)
        yh = 946
        for ln in _wrap_lines(d, hero_val, f_hero, max_width=806, max_lines=2):
            d.text((84, yh), ln, font=f_hero, fill=skin["hero_fg"])
            yh += 74
        _draw_pill_badge(
            d, 84, max(yh + 10, 1118), f"Statt {left_val}", _font(BOLD_FONT, 24), (254, 226, 226, 255), (153, 27, 27, 255), max_right=895, height=46
        )
        for ln in _wrap_lines(d, right_sub, _font(BOLD_FONT, 25), max_width=806, max_lines=2):
            d.text((84, 1185), ln, font=_font(BOLD_FONT, 25), fill=skin["sub_fg"])
            break

    elif layout == "split_duel":
        # Layout 1: Side-by-Side Daylight A vs. B Duel Cards + Central Circular VS Emblem
        d.rounded_rectangle((50, 845, 472, 1290), radius=26, fill=(255, 247, 237, 242), outline=(234, 88, 12, 255), width=4)
        d.rounded_rectangle((504, 845, 926, 1290), radius=26, fill=(240, 249, 255, 242), outline=(2, 132, 199, 255), width=5)
        _draw_pill_badge(d, 74, 872, str(meta.get("card_left_label") or "OPTION A")[:18], _font(BOLD_FONT, 19), (234, 88, 12, 255), (255, 255, 255, 255), max_right=452, height=38)
        _draw_pill_badge(d, 528, 872, str(meta.get("card_right_label") or "SIEGER IM TEST")[:18], _font(BOLD_FONT, 19), (2, 132, 199, 255), (255, 255, 255, 255), max_right=906, height=38)

        f_duel = _font(BOLD_FONT, 44)
        ya = 942
        for ln in _wrap_lines(d, left_val, f_duel, max_width=372, max_lines=2):
            d.text((74, ya), ln, font=f_duel, fill=(154, 52, 18, 255))
            ya += 54
        yb = 942
        for ln in _wrap_lines(d, hero_val, f_duel, max_width=372, max_lines=2):
            d.text((528, yb), ln, font=f_duel, fill=(12, 74, 110, 255))
            yb += 54

        f_sm = _font(BOLD_FONT, 23)
        for idx_l, ln in enumerate(_wrap_lines(d, str(meta.get("card_left_sub") or ""), f_sm, max_width=372, max_lines=3)):
            d.text((74, 1085 + idx_l * 32), ln, font=f_sm, fill=(87, 83, 78, 255))
        for idx_r, ln in enumerate(_wrap_lines(d, right_sub, f_sm, max_width=372, max_lines=3)):
            d.text((528, 1085 + idx_r * 32), ln, font=f_sm, fill=(30, 58, 138, 255))

        d.ellipse((444, 1022, 532, 1110), fill=(15, 23, 42, 250), outline=(255, 255, 255, 255), width=4)
        d.text((462, 1048), "VS", font=_font(BOLD_FONT, 28), fill=(250, 204, 21, 255))

    elif layout == "crimson_stamp":
        # Layout 2: Crimson Consumer-Warning Stamp + Dark Slate Bauphysik Fact Bar
        d.rounded_rectangle((54, 855, 924, 1165), radius=28, fill=skin["card_bg"], outline=skin["card_border"], width=5)
        _draw_pill_badge(d, 84, 882, f"!  {kicker}", _font(BOLD_FONT, 22), skin["pill_bg"], skin["pill_fg"], max_right=895, height=44)
        f_hero = _font(BOLD_FONT, 62)
        yh = 948
        for ln in _wrap_lines(d, hero_val, f_hero, max_width=806, max_lines=2):
            d.text((84, yh), ln, font=f_hero, fill=skin["hero_fg"])
            yh += 72
        d.rounded_rectangle((54, 1180, 924, 1300), radius=22, fill=(15, 23, 42, 240), outline=(248, 113, 113, 220), width=3)
        for idx_s, ln in enumerate(_wrap_lines(d, right_sub, _font(BOLD_FONT, 26), max_width=815, max_lines=2)):
            d.text((82, 1202 + idx_s * 36), ln, font=_font(BOLD_FONT, 26), fill=(248, 250, 252, 255))

    else:
        # Layout 3: Emerald Engineering Gauge Scale Bar + Threshold Readout
        d.rounded_rectangle((54, 848, 924, 1295), radius=30, fill=skin["card_bg"], outline=skin["card_border"], width=5)
        _draw_pill_badge(d, 84, 878, f"✓  {kicker}", _font(BOLD_FONT, 22), skin["pill_bg"], skin["pill_fg"], max_right=895, height=44)
        d.rounded_rectangle((84, 944, 384, 974), radius=10, fill=(16, 185, 129, 255))
        d.rounded_rectangle((394, 944, 634, 974), radius=10, fill=(245, 158, 11, 255))
        d.rounded_rectangle((644, 944, 892, 974), radius=10, fill=(239, 68, 68, 255))
        d.ellipse((218, 934, 268, 984), fill=(255, 255, 255, 255), outline=(6, 78, 59, 255), width=6)

        f_hero = _font(BOLD_FONT, 62)
        yh = 1002
        for ln in _wrap_lines(d, hero_val, f_hero, max_width=806, max_lines=2):
            d.text((84, yh), ln, font=f_hero, fill=skin["hero_fg"])
            yh += 72
        for idx_s, ln in enumerate(_wrap_lines(d, right_sub, _font(BOLD_FONT, 26), max_width=806, max_lines=2)):
            d.text((84, max(yh + 8, 1166) + idx_s * 36), ln, font=_font(BOLD_FONT, 26), fill=skin["sub_fg"])

    im.save(out_png)


def format_shortcode_bridge_label(meta: dict | None = None, short_code: str | None = None) -> str:
    """Build persistent visual bridge label `getecoback.com/go · Rechner #XX` with graceful fallback."""
    raw = short_code if short_code is not None else (meta or {}).get("short_code")
    code = str(raw or "").strip().lstrip("#")
    if code.isascii() and code.isdigit():
        code = f"{int(code):02d}"
    if code:
        return f"getecoback.com/go · Rechner #{code}"
    return "getecoback.com/go · Kostenloser Rechner"


def _draw_shortcode_bridge_capsule(
    d: ImageDraw.ImageDraw,
    meta: dict | None,
    angle_index: int = 0,
    *,
    x0: int = 60,
    y0: int = 1298,
    x1: int = 920,
    y1: int = 1362,
) -> None:
    """Draw persistent high-contrast bottom-safe capsule badge strictly above subtitles & YouTube Shorts UI chrome."""
    label = format_shortcode_bridge_label(meta)
    radius = (y1 - y0) // 2
    d.rounded_rectangle(
        (x0, y0, x1, y1),
        radius=radius,
        fill=(10, 25, 47, 250),
        outline=(250, 204, 21, 255),
        width=4,
    )
    pill_x0, pill_y0, pill_x1, pill_y1 = x0 + 10, y0 + 10, x0 + 78, y1 - 10
    d.rounded_rectangle((pill_x0, pill_y0, pill_x1, pill_y1), radius=(pill_y1 - pill_y0) // 2, fill=(250, 204, 21, 255))
    d.text((pill_x0 + 12, pill_y0 + 8), "GO", font=_font(BOLD_FONT, 24), fill=(15, 23, 42, 255))

    text_x = pill_x1 + 16
    max_text_w = (x1 - 18) - text_x
    f_size = 30
    f_lbl = _font(BOLD_FONT, f_size)
    while f_size > 21 and d.textlength(label, font=f_lbl) > max_text_w:
        f_size -= 1
        f_lbl = _font(BOLD_FONT, f_size)
    text_y = y0 + (y1 - y0 - f_size) // 2 - 2
    d.text((text_x, text_y), label, font=f_lbl, fill=(255, 255, 255, 255))


def render_shortcode_bridge_overlay(meta: dict, angle_index: int, out_png: Path) -> None:
    """Standalone RGBA bottom-safe capsule overlay (`getecoback.com/go · Rechner #XX`)."""
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    _draw_shortcode_bridge_capsule(d, meta, angle_index)
    im.save(out_png)


def render_scene3_browser_overlay(meta: dict, angle_index: int, out_png: Path, ui_frame: str = "browser") -> None:
    """Transparent RGBA daylight browser shell (or smartphone bezel) + bottom-safe Rechner #XX capsule for Scene 3."""
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    skin = FORMAT_SKINS[angle_index % len(FORMAT_SKINS)]

    _draw_pill_badge(
        d,
        62,
        124,
        "LIVE-RECHNER · GETECOBACK.COM/GO",
        _font(BOLD_FONT, 21),
        skin["pill_bg"],
        skin["pill_fg"],
        max_right=900,
        height=44,
        radius=22,
    )
    ui_heading = str(meta.get("ui_demo_heading") or "Eigene Werte & geprüfte Geräte live vergleichen")
    for idx_h, ln in enumerate(_wrap_lines(d, ui_heading, _font(BOLD_FONT, 33), max_width=846, max_lines=1)):
        _draw_stroked_text(d, (64, 178 + idx_h * 40), ln, _font(BOLD_FONT, 33), fill=(255, 255, 255, 255), stroke_width=4)

    if ui_frame == "phone":
        draw_phone_frame(d, skin, (72, 288, 836, 976))
        _draw_shortcode_bridge_capsule(d, meta, angle_index)
        im.save(out_png)
        return

    # Crisp white daylight browser frame (x=60..920, y=232..1278 -> inner UI viewport 836x976 at x=72, y=288)
    d.rounded_rectangle((60, 232, 920, 1278), radius=26, fill=(255, 255, 255, 248), outline=skin["card_border"], width=4)
    d.rounded_rectangle((76, 244, 904, 280), radius=12, fill=(241, 245, 249, 255))
    d.ellipse((92, 255, 106, 269), fill=(239, 68, 68, 255))
    d.ellipse((114, 255, 128, 269), fill=(245, 158, 11, 255))
    d.ellipse((136, 255, 150, 269), fill=(16, 185, 129, 255))
    d.text((172, 249), f"https://{format_shortcode_bridge_label(meta)}", font=_font(BOLD_FONT, 19), fill=(15, 23, 42, 255))
    _draw_shortcode_bridge_capsule(d, meta, angle_index)

    im.save(out_png)


def render_scene4_endcard_overlay(meta: dict, angle_index: int, out_png: Path, cta_text: str = "") -> None:
    """Transparent RGBA High-Converting Bio-Funnel Action Card (`@ecobackde -> getecoback.com/go`) + Rechner #XX capsule."""
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    skin = FORMAT_SKINS[angle_index % len(FORMAT_SKINS)]
    raw_code = str(meta.get("short_code") or "").strip().lstrip("#")
    norm_code = f"{int(raw_code):02d}" if (raw_code.isascii() and raw_code.isdigit()) else raw_code

    d.rounded_rectangle((56, 168, 924, 1282), radius=32, fill=(255, 255, 255, 244), outline=skin["card_border"], width=5)
    _draw_pill_badge(
        d, 88, 200, f"30-SEKUNDEN-FAZIT · {skin['badge']}", _font(BOLD_FONT, 20), skin["pill_bg"], skin["pill_fg"], max_right=892, height=44
    )

    takeaway_title = str(meta.get("takeaway_headline") or "Erst messen, dann gezielt sparen")
    yt = 264
    for ln in _wrap_lines(d, takeaway_title, _font(BOLD_FONT, 40), max_width=780, max_lines=2):
        d.text((88, yt), ln, font=_font(BOLD_FONT, 40), fill=(15, 23, 42, 255))
        yt += 48

    bullets = (meta.get("takeaway_bullets") or [
        "Reale Laufzeit und Raumtemperatur bestimmen die kWh.",
        "Eigenen Stromtarif in ct/kWh kostenlos gegenprüfen.",
    ])[:2]
    yb = max(yt + 12, 378)
    f_bul = _font(BOLD_FONT, 28)
    for b_txt in bullets:
        d.rounded_rectangle((88, yb, 892, yb + 120), radius=18, fill=(241, 245, 249, 255), outline=(203, 213, 225, 255), width=2)
        ly = yb + 20
        for ln in _wrap_lines(d, f"✓  {b_txt}", f_bul, max_width=760, max_lines=2):
            d.text((110, ly), ln, font=f_bul, fill=(30, 41, 59, 255))
            ly += 37
        yb += 136

    d.rounded_rectangle((84, 694, 896, 1260), radius=28, fill=(6, 78, 59, 252), outline=(16, 185, 129, 255), width=4)
    _draw_pill_badge(
        d, 116, 724, "KOSTENLOSER RECHNER & GEPRÜFTE GERÄTE", _font(BOLD_FONT, 20), (16, 185, 129, 255), (4, 38, 28, 255), max_right=868, height=42
    )
    d.text((116, 786), "getecoback.com/go", font=_font(BOLD_FONT, 58), fill=(255, 255, 255, 255))

    d.rounded_rectangle((116, 876, 864, 1010), radius=20, fill=(255, 255, 255, 248))
    d.text((142, 896), "→ Tippe unten auf @ecobackde", font=_font(BOLD_FONT, 31), fill=(6, 78, 59, 255))
    profile_line = (
        f"→ Link im Profil · Rechner #{norm_code} öffnen!"
        if norm_code
        else "→ Klickbarer Link direkt im Kanalprofil!"
    )
    d.text((142, 944), profile_line, font=_font(BOLD_FONT, 27), fill=(15, 23, 42, 255))

    tool_hint = str(meta.get("card_heading") or "Aktueller Rechner oben auf /go angepinnt")
    for idx_t, ln in enumerate(_wrap_lines(d, f"✓ Oben angepinnt: {tool_hint}", _font(BOLD_FONT, 25), max_width=740, max_lines=2)):
        d.text((116, 1038 + idx_t * 34), ln, font=_font(BOLD_FONT, 25), fill=(167, 243, 208, 255))
    if cta_text:
        _draw_pill_badge(
            d, 116, 1126, cta_text, _font(BOLD_FONT, 23), skin["pill_bg"], skin["pill_fg"], max_right=868, height=52, radius=26
        )
        d.text((116, 1200), "Kostenlos · ohne Anmeldung · DE · AT · CH", font=_font(REGULAR_FONT, 21), fill=(209, 250, 229, 255))
    else:
        d.text((116, 1184), "Ohne Anmeldung · Deutschland · Österreich · Schweiz", font=_font(REGULAR_FONT, 23), fill=(209, 250, 229, 255))

    _draw_shortcode_bridge_capsule(d, meta, angle_index)
    im.save(out_png)


def render_subtitle_overlay(
    text: str,
    step_idx: int,
    total_steps: int,
    angle_index: int,
    out_png: Path,
    style: str = "dark_box",
) -> None:
    """Brisk 2-line max RGBA floating phrase caption at y=1370 (clear of right icons & bottom bar)."""
    if style in {"pop_chip", "accent_bar"}:
        render_caption_variant(text, step_idx, total_steps, FORMAT_SKINS[angle_index % len(FORMAT_SKINS)], style, out_png)
        return
    im = Image.new("RGBA", (1080, 196), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    skin = FORMAT_SKINS[angle_index % len(FORMAT_SKINS)]
    f_sub = _font(BOLD_FONT, 35)

    lines = _wrap_lines(d, str(text).strip(), f_sub, max_width=800, max_lines=2)
    box_h = max(92, 38 + len(lines) * 46)
    top_y = 6
    bot_y = min(188, top_y + box_h)

    d.rounded_rectangle((56, top_y, 920, bot_y), radius=22, fill=(10, 15, 28, 224), outline=(255, 255, 255, 165), width=2)

    prog_w = int(818 * ((step_idx + 1) / max(1, total_steps)))
    d.rounded_rectangle((78, top_y + 10, 78 + prog_w, top_y + 15), radius=3, fill=skin["pill_bg"])

    y = top_y + 24
    for ln in lines:
        x = 80.0
        for tok in ln.split(" "):
            stripped = tok.strip(".,:;!?()\"'„“")
            color = skin["caption_hi"] if HIGHLIGHT_TOKEN_RE.match(stripped) else (255, 255, 255, 255)
            d.text((x, y), tok, font=f_sub, fill=color)
            x += d.textlength(tok + " ", font=f_sub)
        y += 45

    im.save(out_png)


def _prepare_broll_video_source(
    raw_mp4: Path | None,
    fallback_png: Path,
    dur_sec: float,
    out_mp4: Path,
    *,
    crop_mode: str = "full",
) -> None:
    """Produce a smooth 1080x1920 25fps silent B-roll clip from Veo MP4 (or high-entropy architectural canvas)."""
    if raw_mp4 is not None and raw_mp4.is_file():
        if crop_mode == "punch_in":
            vf = f"scale=1274:2266:force_original_aspect_ratio=increase,crop=1080:1920:(iw-1080)*0.58:(ih-1920)*0.42,fps={FPS},setsar=1,format=yuv420p"
        elif crop_mode == "frosted_glass":
            vf = (
                f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
                f"boxblur=22:3,eq=brightness=0.07:saturation=1.10,fps={FPS},setsar=1,format=yuv420p"
            )
        else:
            vf = f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={FPS},setsar=1,format=yuv420p"

        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-stream_loop",
                "-1",
                "-t",
                f"{dur_sec:.3f}",
                "-i",
                str(raw_mp4),
                "-vf",
                vf,
                "-t",
                f"{dur_sec:.3f}",
                "-r",
                str(FPS),
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "20",
                str(out_mp4),
            ],
            check=True,
        )
        return

    frames = max(25, int(round(dur_sec * FPS)))
    z_expr = f"min(1.09,1.0+0.09*on/{frames})" if crop_mode != "punch_in" else f"max(1.04,1.15-0.08*on/{frames})"
    blur_tail = ",boxblur=16:2" if crop_mode == "frosted_glass" else ""
    vf = (
        f"scale=1220:2168,zoompan=z='{z_expr}':"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps={FPS}"
        f"{blur_tail},setsar=1,format=yuv420p"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(fallback_png),
            "-vf",
            vf,
            "-t",
            f"{dur_sec:.3f}",
            "-r",
            str(FPS),
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
            str(out_mp4),
        ],
        check=True,
    )


def _overlay_png_on_video(
    bg_mp4: Path,
    ov_png: Path,
    dur_sec: float,
    out_mp4: Path,
    *,
    transition: str = "cut",
    entrance: str = "none",
) -> None:
    bg_pre = transition_prefilter(transition, FPS)
    ov_pre, ov_x, ov_y = entrance_overlay(entrance)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(bg_mp4),
            "-loop",
            "1",
            "-framerate",
            str(FPS),
            "-t",
            f"{dur_sec:.3f}",
            "-i",
            str(ov_png),
            "-filter_complex",
            f"[0:v]fps={FPS},{bg_pre}setsar=1[bg];[1:v]{ov_pre}format=rgba[ov];"
            f"[bg][ov]overlay=x={ov_x}:y={ov_y}:shortest=1,format=yuv420p[v]",
            "-map",
            "[v]",
            "-t",
            f"{dur_sec:.3f}",
            "-r",
            str(FPS),
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
            str(out_mp4),
        ],
        check=True,
    )


def render_hybrid_short(
    meta: dict,
    target_url: str,
    angle_index: int,
    voice_index: int,
    score_index: int,
    work_dir: Path,
    final_mp4: Path,
    *,
    raw_veo_mp4: Path | None = None,
    raw_veo_b_mp4: Path | None = None,
    capture_script_path: Path | None = None,
    creative_index: int | None = None,
) -> dict:
    """Assemble the 24-29s Cinema-First Dual-Veo Hybrid MP4 with 4 editorial skins x 5 creative packs & dynamic captions."""
    work_dir.mkdir(parents=True, exist_ok=True)
    pack = get_creative_pack(creative_index if creative_index is not None else angle_index)
    skin = FORMAT_SKINS[angle_index % len(FORMAT_SKINS)]
    transition = str(pack["transition"])
    entrance = str(pack["entrance"])
    voice = VOICE_POOL[voice_index % len(VOICE_POOL)]
    beats = [str(b).strip() for b in (meta.get("beats") or []) if str(b).strip()][:6]
    route = urlparse(target_url).path or "/"
    topic_domain = str(meta.get("topic_domain") or "general_dach")

    # 1. Measure exact narration audio timeline & mix background score
    mix_wav, intervals, total_dur = build_measured_audio_timeline(
        beats=beats,
        voice=voice,
        score_index=score_index,
        work_dir=work_dir,
    )

    # Derive 5 cinema-first visual cuts aligned with beat mid-gaps
    # For 5 beats: Beat 0 (Hook), Beat 1 (Trap punch-in), Beat 2 (Midpoint Hero @ 50%), Beat 3 (Live UI), Beat 4 (Bio CTA)
    # If 6 beats passed by legacy caller: Beats 3 & 4 share Scene 3 Live UI
    s1a_end = round((intervals[0][1] + intervals[1][0]) / 2.0, 2)
    s1b_end = round((intervals[1][1] + intervals[2][0]) / 2.0, 2)
    s2_end = round((intervals[2][1] + intervals[3][0]) / 2.0, 2)
    if len(intervals) >= 6:
        s3_end = round((intervals[4][1] + intervals[5][0]) / 2.0, 2)
    else:
        s3_end = round((intervals[3][1] + intervals[4][0]) / 2.0, 2)

    d_s1a = max(2.2, round(s1a_end, 3))
    d_s1b = max(2.0, round(s1b_end - s1a_end, 3))
    d_s2 = max(2.4, round(s2_end - s1b_end, 3))
    d_s3 = max(3.5, round(s3_end - s2_end, 3))
    d_s4 = max(2.2, round(total_dur - (d_s1a + d_s1b + d_s2 + d_s3), 3))

    # 2. Record real 2x retina Playwright mobile UI walkthrough for Scene 3
    script_cjs = capture_script_path or (Path(__file__).resolve().parent / "capture_page_demo.cjs")
    ui_dir = work_dir / "ui_rec"
    subprocess.run(
        [
            "node",
            str(script_cjs),
            f"--route={route}",
            f"--out={ui_dir}",
            f"--duration={max(4.5, d_s3 + 0.6):.2f}",
        ],
        check=True,
    )
    ui_meta = json.loads((ui_dir / "ui_capture.json").read_text(encoding="utf-8"))

    # Prepare offline fallback daylight canvases (used only when Veo clips are absent)
    fb_a = work_dir / "fallback_daylight_a.png"
    fb_b = work_dir / "fallback_daylight_b.png"
    render_synthetic_architectural_broll_png(angle_index, variant=0, topic_domain=topic_domain, out_png=fb_a)
    render_synthetic_architectural_broll_png(angle_index, variant=1, topic_domain=topic_domain, out_png=fb_b)

    clip_a_src = raw_veo_mp4 if (raw_veo_mp4 is not None and raw_veo_mp4.is_file()) else None
    clip_b_src = raw_veo_b_mp4 if (raw_veo_b_mp4 is not None and raw_veo_b_mp4.is_file()) else None

    # 3. Segment 1A: Full-bleed Clip A Cold Open + floating hook overlay
    bg_s1a = work_dir / "bg_s1a.mp4"
    _prepare_broll_video_source(clip_a_src, fb_a, d_s1a, bg_s1a, crop_mode="full")
    ov_s1a = work_dir / "ov_s1a.png"
    if pack["hook_style"] == "stroked_top":
        render_hook_top_overlay(meta, angle_index, ov_s1a)
    else:
        render_hook_variant(meta, skin, pack, ov_s1a)
    seg_s1a = work_dir / "seg_s1a.mp4"
    # Frame 0 must already show the full hook (scroll-stopper / first-frame preview): no entrance, no flash.
    _overlay_png_on_video(bg_s1a, ov_s1a, d_s1a, seg_s1a)

    # 4. Segment 1B: 1.18x Optical Punch-In on Clip A + compact floating Trap HUD
    bg_s1b = work_dir / "bg_s1b.mp4"
    _prepare_broll_video_source(clip_a_src, fb_a, d_s1b, bg_s1b, crop_mode="punch_in")
    ov_s1b = work_dir / "ov_s1b.png"
    render_beat2_trap_overlay(meta, angle_index, ov_s1b)
    seg_s1b = work_dir / "seg_s1b.mp4"
    _overlay_png_on_video(bg_s1b, ov_s1b, d_s1b, seg_s1b, transition=transition, entrance=entrance)

    # 5. Segment 2 (Covers 50% Midpoint Thumbnail!): Full-bleed Clip B Macro + Distinct Skin Hero Badge
    bg_s2 = work_dir / "bg_s2.mp4"
    if clip_b_src is not None:
        _prepare_broll_video_source(clip_b_src, fb_b, d_s2, bg_s2, crop_mode="full")
    elif clip_a_src is not None:
        _prepare_broll_video_source(clip_a_src, fb_b, d_s2, bg_s2, crop_mode="punch_in")
    else:
        _prepare_broll_video_source(None, fb_b, d_s2, bg_s2, crop_mode="full")
    ov_s2 = work_dir / "ov_s2_midpoint.png"
    render_midpoint_hero_overlay(meta, angle_index, ov_s2)
    seg_s2 = work_dir / "seg_s2.mp4"
    _overlay_png_on_video(bg_s2, ov_s2, d_s2, seg_s2, transition=transition, entrance=entrance)

    # 6. Segment 3: Frosted moving footage backdrop + 2x retina Playwright live calculator card
    bg_s3 = work_dir / "bg_s3.mp4"
    _prepare_broll_video_source(clip_b_src or clip_a_src, fb_a, d_s3, bg_s3, crop_mode="frosted_glass")
    ov_s3 = work_dir / "ov_s3_browser.png"
    render_scene3_browser_overlay(meta, angle_index, ov_s3, ui_frame=str(pack["ui_frame"]))
    seg_s3 = work_dir / "seg_s3.mp4"
    ui_motion = ui_push_in_filter(836, 976, FPS) if pack["ui_push_in"] else ""
    s3_bg_pre = transition_prefilter(transition, FPS)
    ui_offset = float(ui_meta.get("offsetSec") or 0.0)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(bg_s3),
            "-loop",
            "1",
            "-framerate",
            str(FPS),
            "-t",
            f"{d_s3:.3f}",
            "-i",
            str(ov_s3),
            "-ss",
            f"{ui_offset:.3f}",
            "-i",
            str(ui_meta["videoPath"]),
            "-filter_complex",
            f"[0:v]fps={FPS},{s3_bg_pre}setsar=1[bg];"
            "[bg][1:v]overlay=0:0:shortest=1[chrome];"
            f"[2:v]scale=836:976:force_original_aspect_ratio=increase:flags=lanczos,crop=836:976:(iw-ow)/2:0,fps={FPS},{ui_motion}setsar=1[ui];"
            "[chrome][ui]overlay=72:288:shortest=1,format=yuv420p[v]",
            "-map",
            "[v]",
            "-t",
            f"{d_s3:.3f}",
            "-r",
            str(FPS),
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
            str(seg_s3),
        ],
        check=True,
    )

    # 7. Segment 4: Frosted moving footage backdrop + `@ecobackde -> getecoback.com/go` conversion card
    bg_s4 = work_dir / "bg_s4.mp4"
    _prepare_broll_video_source(clip_a_src or clip_b_src, fb_b, d_s4, bg_s4, crop_mode="frosted_glass")
    ov_s4 = work_dir / "ov_s4_endcard.png"
    render_scene4_endcard_overlay(meta, angle_index, ov_s4, cta_text=cta_line_for(pack))
    seg_s4 = work_dir / "seg_s4.mp4"
    _overlay_png_on_video(bg_s4, ov_s4, d_s4, seg_s4, transition=transition, entrance=entrance)

    # 8. Concatenate all 5 seamless 1080x1920 video segments
    concat_list = work_dir / "concat_list.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.resolve()}'" for p in [seg_s1a, seg_s1b, seg_s2, seg_s3, seg_s4]) + "\n",
        encoding="utf-8",
    )
    concat_mp4 = work_dir / "base_concat.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list),
            "-c",
            "copy",
            str(concat_mp4),
        ],
        check=True,
    )

    # 9. Build brisk 2-line sub-beat caption timeline (~2.2s cadence) & mux broadcast-normalized master audio
    sub_events: list[tuple[float, float, str]] = []
    for (st, en), beat_txt in zip(intervals, beats):
        sub_events.extend(split_beat_into_subcaptions(beat_txt, st, en))

    inputs = ["-i", str(concat_mp4)]
    filters: list[str] = ["[0:v]setsar=1[vbase]"]
    prev_label = "vbase"

    for idx, (st, en, sub_txt) in enumerate(sub_events):
        sub_png = work_dir / f"sub_card_{idx}.png"
        render_subtitle_overlay(sub_txt, idx, len(sub_events), angle_index, sub_png, style=str(pack["caption_style"]))
        inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{total_dur:.2f}", "-i", str(sub_png)]
        nxt = f"vsub{idx}"
        end_vis = min(total_dur, en + (0.08 if idx == len(sub_events) - 1 else 0.0))
        filters.append(
            f"[{prev_label}][{idx + 1}:v]overlay=0:1372:shortest=1:enable='gte(t,{st:.3f})*lt(t,{end_vis:.3f})'[{nxt}]"
        )
        prev_label = nxt

    inputs += ["-i", str(mix_wav)]
    audio_input_idx = len(sub_events) + 1

    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            *inputs,
            "-filter_complex",
            ";".join(filters),
            "-map",
            f"[{prev_label}]",
            "-map",
            f"{audio_input_idx}:a",
            "-t",
            f"{total_dur:.2f}",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-profile:v",
            "high",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "20",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-af",
            "loudnorm=I=-15:TP=-1.5:LRA=9",
            "-movflags",
            "+faststart",
            str(final_mp4),
        ],
        check=True,
    )

    s1_total = round(d_s1a + d_s1b, 2)
    s2_total = round(s1_total + d_s2, 2)
    s3_total = round(s2_total + d_s3, 2)
    scene_boundaries = [
        (0.0, s1_total),
        (s1_total, s2_total),
        (s2_total, s3_total),
        (s3_total, round(total_dur, 2)),
    ]

    return {
        "final_mp4": str(final_mp4),
        "duration_sec": total_dur,
        "voice": voice,
        "beat_intervals": intervals,
        "subcaption_count": len(sub_events),
        "scene_boundaries": scene_boundaries,
        "segment_durations": [d_s1a, d_s1b, d_s2, d_s3, d_s4],
        "mix_wav": str(mix_wav),
        "ui_capture": ui_meta,
        "creative_pack": pack,
    }
