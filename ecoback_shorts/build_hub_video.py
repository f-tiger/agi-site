#!/usr/bin/env python3
"""16:9 Landscape Evergreen Related-Video Hub Producer for @ecobackde (P2 Conversion Bridge).

YouTube Shorts disables clickable links in descriptions and comments. The ONLY official
1-tap clickable conversion path from a Short is linking a landscape Related Video whose
description line 1 contains clickable https://getecoback.com/go-youtube links.

This script builds a crisp 1920x1080 (~55-65s) German live-calculator walkthrough video
showcasing EcoBack's top verified winter tools (Heizkosten-Vergleich 444 € vs. 148 €,
Thermostat-Check, 10 °C Keller-Entfeuchter), using pure edge-tts + Pillow + ffmpeg.

Usage:
  PYTHONPATH=. python3 ecoback_shorts/build_hub_video.py --dry-run --out-dir /tmp/ecoback-hub-video
  PYTHONPATH=. python3 ecoback_shorts/build_hub_video.py --upload --out-dir /tmp/ecoback-hub-video
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

from ecoback_shorts.hybrid_renderer import BOLD_FONT, REGULAR_FONT, SAMPLE_RATE, _font, _wrap_lines

HUB_VOICE = "de-DE-ConradNeural"
FPS = 25
W, H = 1920, 1080

HUB_TITLE = "444 € vs. 148 € im Winter: Alle kostenlosen EcoBack Heiz- & Feuchte-Rechner (2027)"
HUB_DESCRIPTION = """📲 ALLE KOSTENLOSEN RECHNER AUS UNSEREN SHORTS (ohne Anmeldung, 100 % kostenlos):
👉 https://getecoback.com/go-youtube

🔥 Direkte Rechner-Links (klickbar):
• Heizlüfter, Infrarot oder Split-Klima (444 € vs. 148 €): https://getecoback.com/guide/heizkosten-vergleich-rechner.html
• Smarte Heizkörperthermostate & Ventil-Check (M30 × 1,5): https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html
• 10 °C Keller-Entfeuchter (Kompressor vs. Adsorption): https://getecoback.com/guide/luftentfeuchter-keller.html
• Feuchte & Schimmel-Taupunkt im Schlafzimmer (18 °C): https://getecoback.com/feuchte-entfeuchtung.html
• Stromkosten-Rechner mit eigenem Tarif (ct/kWh): https://getecoback.com/guide/stromkosten-rechner.html

⚙️ Transparenz: Alle Berechnungen nutzen echte DACH-Tarife (ct/kWh), Bauphysik-Richtwerte und reale Raumtemperaturen statt geschönter 30-°C-Prospektdaten.
"""

HUB_SLIDES = [
    {
        "kicker": "ECOBACK LIVE-ÜBERSICHT · DE · AT · CH",
        "headline": "444 € vs. 148 € im Winter: Erst rechnen, dann kaufen",
        "left_label": "TYPISCHE PROSPEKT-FALLE",
        "left_val": "444 € / Winter",
        "left_sub": "2.000 W Heizlüfter bei 37 ct/kWh & 1.200 kWh Wärmebedarf.",
        "right_label": "REALER PRAXIS-CHECK",
        "right_val": "148 € / Winter",
        "right_sub": "Split-Klima (COP 3) oder gezielte Thermostat-Regelung.",
        "footer": "Alle kostenlosen Rechner direkt im ersten Link unter diesem Video ↓",
        "narration": (
            "Willkommen bei EcoBack. In den YouTube Shorts lassen sich Links leider nicht direkt anklicken — "
            "deshalb findest du genau unter diesem Video alle kostenlosen Rechner mit einem Klick."
        ),
    },
    {
        "kicker": "RECHNER #1 · HEIZKOSTEN-VERGLEICH",
        "headline": "Heizlüfter, Infrarot oder Split-Klima mit eigenem Tarif",
        "left_label": "DIREKTSTROM (COP 1)",
        "left_val": "37 ct pro kWh Wärme",
        "left_sub": "Heizlüfter und Infrarot verbrauchen bei gleicher Wärme gleich viel Strom.",
        "right_label": "WÄRMEPUMPE (COP 3)",
        "right_val": "12,3 ct pro kWh Wärme",
        "right_sub": "Du gibst deinen eigenen ct/kWh-Tarif und Stunden pro Tag ein.",
        "footer": "Direktlink in der Beschreibung: getecoback.com/go-youtube",
        "narration": (
            "Erstens: der Heizkosten-Vergleich. Trage einfach deinen eigenen Strompreis in Cent pro Kilowattstunde ein "
            "und vergleiche Heizlüfter, Infrarotplatte und Klimaanlage ehrlich nebeneinander."
        ),
    },
    {
        "kicker": "RECHNER #2 · THERMOSTAT & SCHIMMEL-CHECK",
        "headline": "M30-Ventil prüfen & Taupunkt bei 14 bis 18 °C berechnen",
        "left_label": "PROSPEKT-VERSPRECHEN",
        "left_val": "30 °C Labor · 30 % Werbung",
        "left_sub": "Prospekt-Literwerte für Entfeuchter brechen im kalten 10-°C-Keller ein.",
        "right_label": "EIGENE WOHNUNG PRÜFEN",
        "right_val": "Realwerte in 30 Sekunden",
        "right_sub": "Prüfe M30-Gewinde, echte Amortisation und Kompressor vs. Adsorption.",
        "footer": "Ohne Anmeldung · kostenlos · getecoback.com/go-youtube",
        "narration": (
            "Zweitens: der Thermostat-Ventilcheck und der 10-Grad-Entfeuchter-Rechner. "
            "So erkennst du sofort, ob dein Ventil ohne Adapter passt und welches Gerät im kalten Keller wirklich entfeuchtet."
        ),
    },
    {
        "kicker": "JETZT DIREKT STARTEN · KLICKBARER LINK UNTEN",
        "headline": "Klicke jetzt unten auf getecoback.com/go-youtube",
        "left_label": "SCHRITT 1",
        "left_val": "Beschreibung öffnen ↓",
        "left_sub": "Tippe unter dem Videotitel auf „Mehr“ — der erste Link ist direkt klickbar.",
        "right_label": "SCHRITT 2",
        "right_val": "Rechner-Nummer wählen",
        "right_sub": "Jede Nummer aus unseren Shorts ist oben auf der Seite direkt verlinkt.",
        "footer": "https://getecoback.com/go-youtube — Kostenlos · ohne Anmeldung",
        "narration": (
            "Öffne einfach die Videobeschreibung direkt hier drunter und tippe auf den ersten Link zu getecoback.com. "
            "Alle Rechner aus den Shorts sind dort nach Nummer sortiert und komplett kostenlos."
        ),
    },
]


def _fit_bold_font(
    d: ImageDraw.ImageDraw,
    text: str,
    max_width: int,
    max_size: int,
    min_size: int = 20,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    size = max_size
    font = _font(BOLD_FONT, size)
    while size > min_size and d.textlength(text, font=font) > max_width:
        size -= 2
        font = _font(BOLD_FONT, size)
    return font


def render_hub_slide_png(slide: dict, idx: int, out_png: Path) -> None:
    """Render crisp 1920x1080 broadcast slide with dynamic pill widths & auto-fit fonts (zero overflow)."""
    im = Image.new("RGB", (W, H), (15, 23, 42))
    d = ImageDraw.Draw(im)

    # Top bar & dynamically sized kicker pill (strictly clear of right brand badge at x=1480)
    d.rectangle((0, 0, W, 16), fill=(16, 185, 129))
    kicker_txt = str(slide["kicker"]).strip()
    f_kicker = _fit_bold_font(d, kicker_txt, max_width=1280, max_size=24, min_size=18)
    kicker_w = min(1348, int(d.textlength(kicker_txt, font=f_kicker)) + 64)
    d.rounded_rectangle((84, 64, 84 + kicker_w, 122), radius=29, fill=(250, 204, 21))
    d.text((116, 79), kicker_txt, font=f_kicker, fill=(15, 23, 42))

    brand_txt = "getecoback.com/go"
    f_brand = _font(BOLD_FONT, 26)
    d.rounded_rectangle((1480, 64, 1836, 122), radius=29, fill=(10, 77, 122))
    bw = d.textlength(brand_txt, font=f_brand)
    d.text((1480 + (356 - bw) / 2, 78), brand_txt, font=f_brand, fill=(255, 255, 255))

    y = 156
    f_h = _font(BOLD_FONT, 56)
    for ln in _wrap_lines(d, slide["headline"], f_h, max_width=1750, max_lines=2):
        d.text((84, y), ln, font=f_h, fill=(255, 255, 255))
        y += 70

    # Two bold side-by-side comparison cards (inner content width 756px with >=46px right padding)
    top = 336
    bot = 860
    card_inner_w = 756
    d.rounded_rectangle((84, top, 926, bot), radius=32, fill=(255, 241, 242), outline=(244, 63, 94), width=5)
    d.rounded_rectangle((994, top, 1836, bot), radius=32, fill=(236, 253, 245), outline=(16, 185, 129), width=6)

    f_lbl = _font(BOLD_FONT, 24)
    l_lbl = str(slide["left_label"]).strip()
    l_lbl_w = min(card_inner_w, int(d.textlength(l_lbl, font=f_lbl)) + 52)
    d.rounded_rectangle((124, top + 36, 124 + l_lbl_w, top + 90), radius=18, fill=(225, 29, 72))
    d.text((150, top + 49), l_lbl, font=f_lbl, fill=(255, 255, 255))

    l_val = str(slide["left_val"]).strip()
    f_lval = _fit_bold_font(d, l_val, max_width=card_inner_w, max_size=60, min_size=34)
    d.text((124, top + 134), l_val, font=f_lval, fill=(136, 19, 55))
    yl = top + 240
    for ln in _wrap_lines(d, slide["left_sub"], _font(REGULAR_FONT, 34), max_width=card_inner_w, max_lines=3):
        d.text((124, yl), ln, font=_font(REGULAR_FONT, 34), fill=(51, 65, 85))
        yl += 48

    r_lbl = str(slide["right_label"]).strip()
    r_lbl_w = min(card_inner_w, int(d.textlength(r_lbl, font=f_lbl)) + 52)
    d.rounded_rectangle((1034, top + 36, 1034 + r_lbl_w, top + 90), radius=18, fill=(5, 150, 105))
    d.text((1060, top + 49), r_lbl, font=f_lbl, fill=(255, 255, 255))

    r_val = str(slide["right_val"]).strip()
    f_rval = _fit_bold_font(d, r_val, max_width=card_inner_w, max_size=60, min_size=34)
    d.text((1034, top + 134), r_val, font=f_rval, fill=(6, 78, 59))
    yr = top + 240
    for ln in _wrap_lines(d, slide["right_sub"], _font(REGULAR_FONT, 34), max_width=card_inner_w, max_lines=3):
        d.text((1034, yr), ln, font=_font(REGULAR_FONT, 34), fill=(30, 41, 59))
        yr += 48

    # Progress dots + bottom clickable-link reminder bar (auto-fit safely clear of dots at x=1660)
    d.rounded_rectangle((84, 912, 1836, 1018), radius=26, fill=(6, 78, 59), outline=(16, 185, 129), width=4)
    footer_txt = str(slide["footer"]).strip()
    f_foot = _fit_bold_font(d, footer_txt, max_width=1490, max_size=34, min_size=22)
    d.text((124, 944), footer_txt, font=f_foot, fill=(255, 255, 255))
    for i in range(len(HUB_SLIDES)):
        cx = 1660 + i * 38
        fill = (250, 204, 21) if i == idx else (100, 116, 139)
        d.ellipse((cx, 954, cx + 22, 976), fill=fill)

    im.save(out_png)


async def _synth_slide_audio(texts: list[str], work_dir: Path) -> list[Path]:
    import edge_tts

    paths: list[Path] = []
    for i, txt in enumerate(texts):
        mp3 = work_dir / f"slide_{i}.mp3"
        await edge_tts.Communicate(txt, HUB_VOICE, rate="+6%").save(str(mp3))
        paths.append(mp3)
    return paths


def build_hub_video(out_dir: Path) -> dict:
    """Render the complete 1920x1080 landscape Related-Video Hub MP4 and metadata JSON."""
    out_dir.mkdir(parents=True, exist_ok=True)
    final_mp4 = out_dir / "ecoback_related_hub_16x9.mp4"

    with tempfile.TemporaryDirectory(prefix="ecoback_hub_") as tmp:
        wdir = Path(tmp)
        mp3s = asyncio.run(_synth_slide_audio([s["narration"] for s in HUB_SLIDES], wdir))
        seg_paths: list[Path] = []
        audio_chunks: list[np.ndarray] = []
        total_dur = 0.0

        for idx, (slide, mp3) in enumerate(zip(HUB_SLIDES, mp3s)):
            wav = wdir / f"slide_{idx}.wav"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-ac", "1", "-ar", str(SAMPLE_RATE), str(wav)],
                check=True,
            )
            samples, _ = sf.read(wav, dtype="float32")
            pad = np.zeros(int(0.45 * SAMPLE_RATE), dtype=np.float32)
            chunk = np.concatenate([np.zeros(int(0.25 * SAMPLE_RATE), dtype=np.float32), samples, pad])
            dur = len(chunk) / SAMPLE_RATE
            audio_chunks.append(chunk)
            total_dur += dur

            png = wdir / f"slide_{idx}.png"
            render_hub_slide_png(slide, idx, png)
            seg = wdir / f"seg_{idx}.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", str(png),
                    "-vf", f"scale={W}:{H},fps={FPS},format=yuv420p",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-an",
                    str(seg),
                ],
                check=True,
            )
            seg_paths.append(seg)

        full_audio = np.concatenate(audio_chunks).astype(np.float32)
        master_wav = wdir / "hub_master.wav"
        sf.write(master_wav, np.clip(full_audio * 0.95, -0.96, 0.96), SAMPLE_RATE)

        concat_txt = wdir / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{p.resolve()}'" for p in seg_paths) + "\n", encoding="utf-8")
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y",
                "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-i", str(master_wav),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-af", "loudnorm=I=-15:TP=-1.5:LRA=9",
                "-movflags", "+faststart",
                str(final_mp4),
            ],
            check=True,
        )

    meta = {
        "video_path": str(final_mp4),
        "width": W,
        "height": H,
        "duration_sec": round(total_dur, 2),
        "title": HUB_TITLE,
        "description": HUB_DESCRIPTION,
        "tags": ["Energiesparen", "Heizkosten sparen", "Stromkosten Rechner", "Luftentfeuchter", "EcoBack"],
    }
    (out_dir / "hub_video_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return meta


def upload_hub_video(meta: dict) -> tuple[str, str]:
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    from ecoback_shorts.run_daily_short import build_youtube_credentials

    creds = build_youtube_credentials()
    youtube = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": meta["title"][:100],
            "description": meta["description"][:5000],
            "tags": meta["tags"][:15],
            "categoryId": "26",
            "defaultLanguage": "de",
            "defaultAudioLanguage": "de",
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(meta["video_path"], mimetype="video/mp4", chunksize=-1, resumable=True)
    req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    return vid, f"https://www.youtube.com/watch?v={vid}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Build (and optionally upload) 16:9 Related-Video Hub for @ecobackde Shorts")
    parser.add_argument("--out-dir", type=Path, default=Path("/tmp/ecoback-hub-video"))
    parser.add_argument("--dry-run", action="store_true", help="Render only; do not upload to YouTube")
    parser.add_argument("--upload", action="store_true", help="Upload rendered 16:9 Hub video to YouTube")
    args = parser.parse_args()

    meta = build_hub_video(args.out_dir)
    print(f"Rendered 16:9 Related-Video Hub: {meta['video_path']} ({meta['duration_sec']}s)")
    if args.upload and not args.dry_run:
        vid, url = upload_hub_video(meta)
        print(f"PUBLISHED RELATED-VIDEO HUB: {url} (set repo var YOUTUBE_RELATED_VIDEO_ID={vid} and link as Related Video in YouTube Studio)")


if __name__ == "__main__":
    main()
