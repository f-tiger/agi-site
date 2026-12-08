"""30-36s 4-Scene Hybrid YouTube Shorts Renderer for EcoBack (1080x1920, 25fps).

Combines:
  - Scene 1: Veo 3.1 silent cinematic 9:16 visual hook (or animated Ken-Burns preview) + Top Hook Headline Card
  - Scene 2: Progressive 2-stage ARD-Quarks-style Split Data Infographic (Beat 2 -> Beat 3) with smooth motion
  - Scene 3: Real live Playwright mobile UI walkthrough (`capture_page_demo.cjs`) inside safe-zone browser chrome
  - Scene 4: 30-Second Takeaway Checklist & Memorable Safe-Zone `getecoback.com` End-Card
  - Audio: Deterministic German neural voiceover (`edge-tts`, 4 rotating voices) measured to exact millisecond
           boundaries + 4 rotating original ambient musical scores ducked under speech (-15 LUFS).
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlparse

import edge_tts
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import soundfile as sf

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

FORMAT_BADGES = [
    ("EURO-KOSTENCHECK", "#f59e0b", "#451a03"),
    ("GERÄTE-DUELL A vs. B", "#38bdf8", "#082f49"),
    ("DATENBLATT-IRRTUM", "#fb7185", "#4c0519"),
    ("30-SEK-MESSPROTOKOLL", "#34d399", "#022c22"),
]

SCORE_PRESETS = [
    {"bpm": 104, "notes": [220.0, 261.63, 329.63, 392.0, 196.0, 246.94, 293.66, 392.0]},
    {"bpm": 108, "notes": [246.94, 293.66, 369.99, 440.0, 220.0, 277.18, 329.63, 440.0]},
    {"bpm": 98, "notes": [196.0, 246.94, 293.66, 369.99, 174.61, 220.0, 261.63, 349.23]},
    {"bpm": 112, "notes": [261.63, 329.63, 392.0, 493.88, 220.0, 261.63, 329.63, 440.0]},
]

HIGHLIGHT_TOKEN_RE = re.compile(
    r"^(?:[+\-~≈]?\d+[.,]?\d*(?:–\d+[.,]?\d*)?(?:%|°C|€)?|€|%|°C|kWh|Wh|W|ct/kWh|Rp\./kWh|ct|L/Tag|Liter|m²|qm|dB\(A\)|Std\.?|Min\.?)$",
    re.I,
)


def _font(path: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def _wrap_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int, max_lines: int = 3) -> list[str]:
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
    """Synthesize all 6 German narration beats, measure exact durations, enforce >=28s total, and mix ducked score."""
    if len(beats) < 6:
        raise ValueError(f"Expected 6 narration beats for 30s+ Short, got {len(beats)}")

    work_dir.mkdir(parents=True, exist_ok=True)

    # Adaptive broadcast rate: +8% default; speed up to +18% if >42s, or slow to -4% if <27.6s
    def _synth_and_measure(rate_str: str) -> tuple[list[np.ndarray], float]:
        for old in work_dir.glob("beat_*.mp3"):
            old.unlink(missing_ok=True)
        mp3_files = asyncio.run(_synthesize_tts_beats(beats[:6], voice, rate_str, work_dir))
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

    gap_sec, tail_hold = 0.28, 0.85
    wav_arrays, spoken_sum = _synth_and_measure("+8%")
    projected_total = 0.28 + spoken_sum + gap_sec * (len(wav_arrays) - 1) + tail_hold

    if projected_total > 42.0:
        gap_sec, tail_hold = 0.22, 0.75
        wav_arrays, spoken_sum = _synth_and_measure("+18%")
        projected_total = 0.28 + spoken_sum + gap_sec * (len(wav_arrays) - 1) + tail_hold
    elif projected_total < 27.6:
        gap_sec, tail_hold = 0.44, 1.35
        wav_arrays, spoken_sum = _synth_and_measure("-4%")
        projected_total = 0.28 + spoken_sum + gap_sec * (len(wav_arrays) - 1) + tail_hold

    # If still slightly under 27.6s (ultra-short sentences), pad clean editorial pauses evenly
    if projected_total < 27.6:
        extra = 27.8 - projected_total
        gap_sec += extra / (len(wav_arrays) + 1)
        tail_hold += extra / (len(wav_arrays) + 1)

    intervals: list[tuple[float, float]] = []
    cursor_sec = 0.28
    chunks_measure: list[tuple[int, np.ndarray]] = []
    for arr in wav_arrays:
        dur = len(arr) / SAMPLE_RATE
        start_s = cursor_sec
        end_s = start_s + dur
        intervals.append((round(start_s, 3), round(end_s, 3)))
        chunks_measure.append((int(round(start_s * SAMPLE_RATE)), arr))
        cursor_sec = end_s + gap_sec

    # NEVER clamp below final spoken beat + tail_hold so Beat 6 is 100% complete
    total_duration = round(max(27.8, cursor_sec - gap_sec + tail_hold), 2)
    total_samples = int(round(total_duration * SAMPLE_RATE))
    narration = np.zeros(total_samples, dtype=np.float32)

    for start_idx, arr in chunks_measure:
        end_idx = min(total_samples, start_idx + len(arr))
        if end_idx > start_idx:
            narration[start_idx:end_idx] = arr[: end_idx - start_idx]

    # Synthesize rotating original ambient chord score (zero copyright claims)
    preset = SCORE_PRESETS[score_index % len(SCORE_PRESETS)]
    music = np.zeros(total_samples, dtype=np.float32)
    beat_len = 60.0 / float(preset["bpm"])
    notes = preset["notes"]
    for i, t0 in enumerate(np.arange(0.0, total_duration, beat_len / 2.0)):
        idx0 = int(t0 * SAMPLE_RATE)
        n = min(int(0.82 * SAMPLE_RATE), total_samples - idx0)
        if n <= 0:
            break
        t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
        freq = float(notes[i % len(notes)])
        tone = 0.026 * (np.sin(2 * np.pi * freq * t) + 0.20 * np.sin(4 * np.pi * freq * t)) * np.exp(-5.8 * t)
        music[idx0 : idx0 + n] += tone

    win = max(1, int(0.09 * SAMPLE_RATE))
    env = np.convolve(np.abs(narration), np.ones(win, dtype=np.float32) / win, mode="same")
    duck = np.where(env > 0.014, 0.34, 0.88).astype(np.float32)
    t_axis = np.arange(total_samples, dtype=np.float32) / SAMPLE_RATE
    fade = np.minimum(1.0, np.minimum(t_axis / 0.25, np.maximum(0.0, (total_duration - t_axis) / 0.65)))

    mixed = np.clip((narration * 0.94 + music * duck) * fade, -0.97, 0.97)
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
    max_right: int = 892,
    pad_x: int = 18,
    height: int = 44,
    radius: int = 11,
) -> None:
    label = str(text or "").strip()
    while len(label) > 6 and (x + pad_x * 2 + d.textlength(label, font=font)) > max_right:
        label = label[:-2].rstrip() + "…"
    w = int(round(d.textlength(label, font=font))) + pad_x * 2
    d.rounded_rectangle((x, y, min(max_right, x + w), y + height), radius=radius, fill=bg_fill)
    d.text((x + pad_x, y + (height - 24) // 2 - 1), label, font=font, fill=text_fill)


def render_hook_top_overlay(meta: dict, angle_index: int, out_png: Path) -> None:
    """Transparent 1080x1920 overlay for Scene 1 top hook card (strictly inside safe zone)."""
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    badge_text, accent_hex, badge_text_hex = FORMAT_BADGES[angle_index % len(FORMAT_BADGES)]

    # Safe-zone card x=56..928, y=138..428
    d.rounded_rectangle((56, 138, 928, 428), radius=24, fill=(10, 18, 32, 228), outline=accent_hex, width=3)
    f_badge = _font(BOLD_FONT, 21)
    _draw_pill_badge(d, 82, 162, f"ECOBACK · {badge_text}", f_badge, accent_hex, badge_text_hex, max_right=900)

    f_hook = _font(BOLD_FONT, 39)
    hook_headline = str(meta.get("hook_headline") or meta.get("title") or "").replace("#Shorts", "").strip()
    lines = _wrap_lines(d, hook_headline, f_hook, max_width=812, max_lines=3)
    y = 226
    for ln in lines:
        d.text((84, y), ln, font=f_hook, fill=(248, 250, 252, 255))
        y += 51

    im.save(out_png)


def render_scene2_infographic(meta: dict, angle_index: int, stage: int, out_png: Path) -> None:
    """1080x1920 high-contrast Split Data Comparison Card (Stage 1: Problem/Lab, Stage 2: + Real Apartment Math)."""
    im = Image.new("RGB", (1080, 1920), (11, 19, 34))
    d = ImageDraw.Draw(im)
    badge_text, accent_hex, _ = FORMAT_BADGES[angle_index % len(FORMAT_BADGES)]

    # Decorative grid lines for broadcast studio look
    for gy in range(140, 1560, 120):
        d.line([(48, gy), (930, gy)], fill=(25, 39, 64), width=1)

    f_kicker = _font(BOLD_FONT, 23)
    f_h2 = _font(BOLD_FONT, 42)
    f_lbl = _font(BOLD_FONT, 25)
    f_big = _font(BOLD_FONT, 52)
    f_body = _font(REGULAR_FONT, 28)
    f_small = _font(REGULAR_FONT, 21)
    f_pill = _font(BOLD_FONT, 20)

    d.text((64, 146), f"PRAXIS-DATENVERGLEICH · {badge_text}", font=f_kicker, fill=accent_hex)
    sec_title = str(meta.get("card_heading") or "Hersteller-Angabe vs. Realer Alltag")
    y = 188
    for ln in _wrap_lines(d, sec_title, f_h2, max_width=840, max_lines=2):
        d.text((64, y), ln, font=f_h2, fill=(248, 250, 252))
        y += 52

    # Top Box (Myth / Brochure / High-Cost Trap) — x=60..920, y=325..745
    d.rounded_rectangle((60, 325, 920, 745), radius=26, fill=(32, 23, 36), outline="#fb7185", width=3)
    left_label = str(meta.get("card_left_label") or "TYPISCHE FALLE / LABORWERT")
    _draw_pill_badge(d, 88, 353, left_label, f_pill, "#fb7185", (45, 6, 18), max_right=892)

    left_val = str(meta.get("card_left_value") or "2.000 W Dauerlast")
    yv = 424
    for ln in _wrap_lines(d, left_val, f_big, max_width=790, max_lines=2):
        d.text((88, yv), ln, font=f_big, fill="#fda4af")
        yv += 62

    left_sub = str(meta.get("card_left_sub") or "Optimistische Prüfbedingung ohne Wärmeverluste im Altbau.")
    ys = max(yv + 12, 565)
    for ln in _wrap_lines(d, left_sub, f_body, max_width=790, max_lines=3):
        d.text((88, ys), ln, font=f_body, fill=(226, 232, 240))
        ys += 38

    # Bottom Box (Verified Apartment Physics / Exact Euro Math) — highlighted strongly on stage == 2
    if stage >= 2:
        d.rounded_rectangle((60, 785, 920, 1245), radius=26, fill=(14, 38, 45), outline="#34d399", width=4)
        right_label = str(meta.get("card_right_label") or "REALER HAUSHALTS-RICHTWERT")
        _draw_pill_badge(d, 88, 815, right_label, f_pill, "#34d399", (4, 38, 28), max_right=892)

        right_val = str(meta.get("card_right_value") or "0,70 € pro Trocknung")
        yv2 = 888
        for ln in _wrap_lines(d, right_val, f_big, max_width=790, max_lines=2):
            d.text((88, yv2), ln, font=f_big, fill="#6ee7b7")
            yv2 += 62

        right_sub = str(meta.get("card_right_sub") or "Exakt nachgerechnet mit deutschem Stromtarif in ct/kWh.")
        ys2 = max(yv2 + 12, 1030)
        for ln in _wrap_lines(d, right_sub, f_body, max_width=790, max_lines=3):
            d.text((88, ys2), ln, font=f_body, fill=(241, 245, 249))
            ys2 += 38
    else:
        d.rounded_rectangle((60, 785, 920, 1010), radius=26, fill=(18, 28, 46), outline=(51, 65, 85), width=2)
        d.text((88, 845), "Reale Messung & Euro-Rechnung im Vergleich …", font=f_lbl, fill=(148, 163, 184))
        d.rounded_rectangle((88, 905, 620, 935), radius=8, fill=(30, 58, 95))

    source_note = str(meta.get("authority_note") or "Unabhängige Bauphysik- & Tarif-Auswertung · getecoback.com")
    for ln in _wrap_lines(d, source_note, f_small, max_width=850, max_lines=1):
        d.text((64, 1272), ln, font=f_small, fill=(148, 163, 184))
    im.save(out_png)


def render_scene3_browser_frame(meta: dict, route: str, out_png: Path) -> None:
    """1080x1920 background + mobile browser header frame for Scene 3 live Playwright UI video."""
    im = Image.new("RGB", (1080, 1920), (13, 23, 38))
    d = ImageDraw.Draw(im)

    d.text((64, 146), "LIVE-WERKZEUG & SCHNELL-CHECK AUF GETECOBACK.COM", font=_font(BOLD_FONT, 22), fill="#38bdf8")
    ui_heading = str(meta.get("ui_demo_heading") or "Eigene Werte & geprüfte Geräte direkt vergleichen")
    yh = 182
    for ln in _wrap_lines(d, ui_heading, _font(BOLD_FONT, 34), max_width=850, max_lines=2):
        d.text((64, yh), ln, font=_font(BOLD_FONT, 34), fill=(248, 250, 252))
        yh += 42

    # Browser outer shell (x=60..916, y=278..1312 -> inner viewport 832x968 at x=72, y=336)
    d.rounded_rectangle((60, 278, 916, 1314), radius=22, fill=(30, 41, 59), outline="#38bdf8", width=3)
    d.rounded_rectangle((78, 290, 898, 326), radius=10, fill=(15, 23, 42))
    f_url = _font(BOLD_FONT, 19)
    slug_disp = _wrap_lines(d, f"getecoback.com{route}", f_url, max_width=790, max_lines=1)[0]
    d.text((96, 297), slug_disp, font=f_url, fill=(125, 211, 252))

    im.save(out_png)


def render_scene4_endcard(meta: dict, route: str, out_png: Path) -> None:
    """1080x1920 Safe-Zone 30-Second Rule & Memorable Domain End-Card."""
    im = Image.new("RGB", (1080, 1920), (9, 19, 32))
    d = ImageDraw.Draw(im)

    d.rounded_rectangle((58, 170, 922, 1285), radius=30, fill=(16, 32, 52), outline="#34d399", width=4)
    _draw_pill_badge(
        d, 90, 208, "30-SEKUNDEN-FAZIT & RECHNER", _font(BOLD_FONT, 20), "#34d399", (4, 38, 28), max_right=890, height=46
    )

    takeaway_title = str(meta.get("takeaway_headline") or "Erst messen, dann gezielt entscheiden")
    yt = 286
    for ln in _wrap_lines(d, takeaway_title, _font(BOLD_FONT, 42), max_width=770, max_lines=2):
        d.text((90, yt), ln, font=_font(BOLD_FONT, 42), fill=(248, 250, 252))
        yt += 54

    bullets = meta.get("takeaway_bullets") or [
        "Reale Laufzeit und Raumtemperatur bestimmen die kWh.",
        "Eigenen Stromtarif in ct/kWh im Online-Rechner prüfen.",
        "Geprüfte Geräte-Vergleiche ohne Werbe-Mythen.",
    ]
    yb = max(yt + 24, 420)
    f_bul = _font(REGULAR_FONT, 30)
    for b_txt in bullets[:3]:
        d.rounded_rectangle((90, yb, 890, yb + 128), radius=18, fill=(11, 22, 38), outline=(51, 65, 85), width=2)
        ly = yb + 22
        for ln in _wrap_lines(d, f"✓  {b_txt}", f_bul, max_width=756, max_lines=2):
            d.text((112, ly), ln, font=f_bul, fill=(226, 232, 240))
            ly += 40
        yb += 148

    # Prominent domain search / URL pill strictly inside safe zone
    d.rounded_rectangle((90, 915, 890, 1235), radius=24, fill=(6, 78, 59), outline="#6ee7b7", width=3)
    d.text((120, 948), "KOSTENLOSER ONLINE-RECHNER & RATGEBER:", font=_font(BOLD_FONT, 23), fill="#a7f3d0")
    d.text((120, 996), "getecoback.com", font=_font(BOLD_FONT, 58), fill="#ffffff")
    f_path = _font(BOLD_FONT, 24)
    short_path = route.replace("/guide/", "/").replace(".html", "")
    path_line = _wrap_lines(d, f"Ratgeber: {short_path}", f_path, max_width=730, max_lines=1)[0]
    d.text((120, 1082), path_line, font=f_path, fill="#6ee7b7")
    d.text((120, 1142), "Für Haushalte in Deutschland · Österreich · Schweiz", font=_font(REGULAR_FONT, 23), fill=(209, 250, 229))

    im.save(out_png)


def render_subtitle_overlay(text: str, beat_idx: int, total_beats: int, out_png: Path) -> None:
    """Compact 1080x276 RGBA rounded subtitle card overlaid at y=1324 (clear of right icons & bottom bar) with gold numbers."""
    im = Image.new("RGBA", (1080, 276), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f_sub = _font(BOLD_FONT, 32)

    lines = _wrap_lines(d, str(text).strip(), f_sub, max_width=812, max_lines=4)
    box_h = max(112, 42 + len(lines) * 43)
    top_y = 6
    bot_y = min(268, top_y + box_h)

    d.rounded_rectangle((56, top_y, 924, bot_y), radius=22, fill=(9, 14, 26, 236), outline=(148, 163, 184, 155), width=2)

    # Progress indicator bar along top of subtitle pill
    prog_w = int(822 * ((beat_idx + 1) / max(1, total_beats)))
    d.rounded_rectangle((78, top_y + 12, 78 + prog_w, top_y + 18), radius=3, fill=(56, 189, 248, 235))

    y = top_y + 28
    for ln in lines:
        x = 80.0
        for tok in ln.split(" "):
            stripped = tok.strip(".,:;!?()\"'„“")
            color = (251, 191, 36, 255) if HIGHLIGHT_TOKEN_RE.match(stripped) else (248, 250, 252, 255)
            d.text((x, y), tok, font=f_sub, fill=color)
            x += d.textlength(tok + " ", font=f_sub)
        y += 42

    im.save(out_png)


def _encode_image_zoom_segment(img_path: Path, dur_sec: float, out_mp4: Path, zoom_dir: str = "in") -> None:
    frames = max(25, int(round(dur_sec * FPS)))
    z_expr = (
        f"min(1.06,1.0+0.06*on/{frames})"
        if zoom_dir == "in"
        else f"max(1.0,1.06-0.06*on/{frames})"
    )
    vf = (
        f"scale=1160:2062,zoompan=z='{z_expr}':"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps={FPS},"
        "setsar=1,format=yuv420p"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(img_path),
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
    capture_script_path: Path | None = None,
) -> dict:
    """Assemble the complete 30-36s 4-Scene Hybrid MP4 with exact audio-synced overlays."""
    work_dir.mkdir(parents=True, exist_ok=True)
    voice = VOICE_POOL[voice_index % len(VOICE_POOL)]
    beats = list(meta.get("beats") or [])[:6]
    route = urlparse(target_url).path or "/"

    # 1. Measure exact narration audio timeline & mix background score
    mix_wav, intervals, total_dur = build_measured_audio_timeline(
        beats=beats,
        voice=voice,
        score_index=score_index,
        work_dir=work_dir,
    )

    # Derive exact 4-scene cut timestamps aligned cleanly with narration beat mid-gaps
    s1_end = round((intervals[0][1] + intervals[1][0]) / 2.0, 2)        # End of Beat 1 (~5.2s)
    s2a_end = round((intervals[1][1] + intervals[2][0]) / 2.0, 2)       # Split inside Scene 2 (Beat 2 -> Beat 3)
    s2_end = round((intervals[2][1] + intervals[3][0]) / 2.0, 2)        # End of Beat 3 (~15.0s)
    s3_end = round((intervals[4][1] + intervals[5][0]) / 2.0, 2)        # End of Beat 5 (~26.5s)

    d_s1 = max(2.5, round(s1_end, 3))
    d_s2a = max(2.0, round(s2a_end - s1_end, 3))
    d_s2b = max(2.0, round(s2_end - s2a_end, 3))
    d_s3 = max(4.0, round(s3_end - s2_end, 3))

    # Adjust final segment slightly so sum matches total_dur to the millisecond
    d_s4 = max(2.5, round(total_dur - (d_s1 + d_s2a + d_s2b + d_s3), 3))

    # 2. Record real Playwright mobile UI walkthrough for Scene 3
    script_cjs = capture_script_path or (Path(__file__).resolve().parent / "capture_page_demo.cjs")
    ui_dir = work_dir / "ui_rec"
    subprocess.run(
        [
            "node",
            str(script_cjs),
            f"--route={route}",
            f"--out={ui_dir}",
            f"--duration={max(7.0, d_s3 + 0.8):.2f}",
        ],
        check=True,
    )
    ui_meta = json.loads((ui_dir / "ui_capture.json").read_text(encoding="utf-8"))

    # 3. Render Scene 1 video segment (Veo 9:16 B-roll + Top Hook Headline Card; fallback to animated UI hero zoom in offline tests)
    hook_ov = work_dir / "s1_hook_ov.png"
    render_hook_top_overlay(meta, angle_index, hook_ov)
    seg_s1 = work_dir / "seg_s1.mp4"

    if raw_veo_mp4 is not None and raw_veo_mp4.is_file():
        # Loop or trim Veo B-roll cleanly to d_s1, strip Veo audio, burn top hook card
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-stream_loop",
                "-1",
                "-t",
                f"{d_s1:.3f}",
                "-i",
                str(raw_veo_mp4),
                "-loop",
                "1",
                "-framerate",
                str(FPS),
                "-t",
                f"{d_s1:.3f}",
                "-i",
                str(hook_ov),
                "-filter_complex",
                f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={FPS},setsar=1[bg];"
                "[bg][1:v]overlay=0:0:shortest=1,format=yuv420p[v]",
                "-map",
                "[v]",
                "-t",
                f"{d_s1:.3f}",
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "20",
                str(seg_s1),
            ],
            check=True,
        )
    else:
        # Offline preview / unit-test fallback: rich stylized animated gauge backdrop + hook overlay
        fallback_bg = work_dir / "s1_fallback_bg.png"
        bg_im = Image.new("RGB", (1080, 1920), (14, 30, 52))
        bd = ImageDraw.Draw(bg_im)
        for rad in range(120, 820, 90):
            bd.ellipse((540 - rad, 920 - rad, 540 + rad, 920 + rad), outline=(24, 58, 94), width=3)
        bd.rounded_rectangle((96, 560, 888, 1180), radius=32, fill=(19, 44, 74), outline="#38bdf8", width=4)
        bd.text((140, 650), str(meta.get("card_left_value") or "250 W vs. 2.000 W")[:26], font=_font(BOLD_FONT, 58), fill="#fbbf24")
        bd.text((140, 770), "vs.", font=_font(BOLD_FONT, 44), fill="#94a3b8")
        bd.text((140, 860), str(meta.get("card_right_value") or "0,70 € pro Lauf")[:26], font=_font(BOLD_FONT, 58), fill="#34d399")
        bg_im.paste(Image.open(hook_ov), (0, 0), Image.open(hook_ov))
        bg_im.save(fallback_bg)
        _encode_image_zoom_segment(fallback_bg, d_s1, seg_s1, zoom_dir="in")

    # 4. Render Scene 2 progressive Split Data Infographic segments (Stage 1 & Stage 2)
    s2a_png = work_dir / "s2_stage1.png"
    s2b_png = work_dir / "s2_stage2.png"
    render_scene2_infographic(meta, angle_index, stage=1, out_png=s2a_png)
    render_scene2_infographic(meta, angle_index, stage=2, out_png=s2b_png)
    seg_s2a = work_dir / "seg_s2a.mp4"
    seg_s2b = work_dir / "seg_s2b.mp4"
    _encode_image_zoom_segment(s2a_png, d_s2a, seg_s2a, zoom_dir="in")
    _encode_image_zoom_segment(s2b_png, d_s2b, seg_s2b, zoom_dir="out")

    # 5. Render Scene 3 live Playwright mobile UI composite segment
    s3_frame_png = work_dir / "s3_browser_frame.png"
    render_scene3_browser_frame(meta, route, s3_frame_png)
    seg_s3 = work_dir / "seg_s3.mp4"
    ui_offset = float(ui_meta.get("offsetSec") or 0.0)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-loop",
            "1",
            "-framerate",
            str(FPS),
            "-t",
            f"{d_s3:.3f}",
            "-i",
            str(s3_frame_png),
            "-ss",
            f"{ui_offset:.3f}",
            "-i",
            str(ui_meta["videoPath"]),
            "-filter_complex",
            f"[0:v]fps={FPS},setsar=1[bg];"
            f"[1:v]scale=832:968:force_original_aspect_ratio=decrease,pad=832:968:(ow-iw)/2:(oh-ih)/2:color=white,fps={FPS},setsar=1[ui];"
            "[bg][ui]overlay=72:336:shortest=1,format=yuv420p[v]",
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

    # 6. Render Scene 4 Safe-Zone Takeaway & Domain End-Card segment
    s4_png = work_dir / "s4_endcard.png"
    render_scene4_endcard(meta, route, s4_png)
    seg_s4 = work_dir / "seg_s4.mp4"
    _encode_image_zoom_segment(s4_png, d_s4, seg_s4, zoom_dir="in")

    # 7. Concatenate all 5 video sub-segments into seamless 1080x1920 base video
    concat_list = work_dir / "concat_list.txt"
    concat_list.write_text(
        "\n".join(
            f"file '{p.resolve()}'"
            for p in [seg_s1, seg_s2a, seg_s2b, seg_s3, seg_s4]
        )
        + "\n",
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

    # 8. Burn exact audio-timed Safe-Zone Rounded Subtitle Strips (1080x250 @ y=1335) + mux loudnormed master audio
    inputs = ["-i", str(concat_mp4)]
    filters: list[str] = ["[0:v]setsar=1[vbase]"]
    prev_label = "vbase"

    for idx, ((st, en), beat_txt) in enumerate(zip(intervals, beats)):
        sub_png = work_dir / f"sub_card_{idx}.png"
        render_subtitle_overlay(beat_txt, idx, len(beats), sub_png)
        inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{total_dur:.2f}", "-i", str(sub_png)]
        nxt = f"vsub{idx}"
        filters.append(
            f"[{prev_label}][{idx + 1}:v]overlay=0:1324:shortest=1:enable='gte(t,{st:.3f})*lt(t,{min(total_dur, en + 0.14):.3f})'[{nxt}]"
        )
        prev_label = nxt

    inputs += ["-i", str(mix_wav)]
    audio_input_idx = len(beats) + 1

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

    scene_boundaries = [
        (0.0, round(d_s1, 2)),
        (round(d_s1, 2), round(d_s1 + d_s2a + d_s2b, 2)),
        (round(d_s1 + d_s2a + d_s2b, 2), round(d_s1 + d_s2a + d_s2b + d_s3, 2)),
        (round(d_s1 + d_s2a + d_s2b + d_s3, 2), round(total_dur, 2)),
    ]

    return {
        "final_mp4": str(final_mp4),
        "duration_sec": total_dur,
        "voice": voice,
        "beat_intervals": intervals,
        "scene_boundaries": scene_boundaries,
        "ui_capture": ui_meta,
    }
