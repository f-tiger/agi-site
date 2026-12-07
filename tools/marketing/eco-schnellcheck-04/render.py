#!/usr/bin/env python3
"""Render 26-second 9:16 vertical German Short from real continuous UI recording.

Follows 2026-09-30 default marketing video standard:
- Continuous real UI motion (no static PPT slideshow)
- Natural German neural narration (de-DE-ConradNeural via edge-tts)
- Original synthesized 108 BPM warm ambient plucked score ducked under speech
- High-contrast German mobile subtitle cards (720x1280, H.264 yuv420p + AAC 48kHz, -16 LUFS)
- Rendered media kept strictly outside Git repository.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
from pathlib import Path
import subprocess

import edge_tts
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import soundfile as sf

OUT = Path(os.environ.get("ECO_MEDIA_OUT", "/tmp/eco-schnellcheck-04"))
META = json.loads((OUT / "capture.json").read_text(encoding="utf-8"))
TOTAL = 26
SR = 24000
VOICE = os.environ.get("ECO_DE_VOICE", "de-DE-ConradNeural")

SCENES = [
    (
        0,
        5,
        "TROCKNER ODER ENTFEUCHTER?",
        "Wäsche im Winter drinnen trocknen: Spart der Luftentfeuchter wirklich Strom?",
        "250 W klingt wenig: die Laufzeit entscheidet.",
    ),
    (
        5,
        12,
        "DIREKTER GERÄTE-CHECK",
        "Im neuen Schnell-Check siehst du Kompressor-Entfeuchter direkt neben dem Wärmepumpentrockner.",
        "12 L Leise-Betrieb vs. 20 L Keller vs. 9 kg Wärmepumpe",
    ),
    (
        12,
        19,
        "250 W × LAUFZEIT RECHNEN",
        "Acht Stunden im kühlen Zimmer kosten zwei Kilowattstunden. Im kleinen Bad reichen oft vier.",
        "8 Std. = 2,0 kWh (ca. 0,70 €) · 4 Std. = 1,0 kWh (ca. 0,35 €)",
    ),
    (
        19,
        26,
        "KOSTENLOS SELBST PRÜFEN",
        "Prüfe deine Raumgröße und deinen Strompreis jetzt kostenlos auf getecoback punkt com.",
        "getecoback.com · Wäschetrockner oder Luftentfeuchter",
    ),
]


async def synth_scenes() -> None:
    for idx, (_, _, _, spoken, _) in enumerate(SCENES):
        mp3_path = OUT / f"voice-{idx}.mp3"
        if not mp3_path.exists():
            comm = edge_tts.Communicate(spoken, VOICE, rate="+6%")
            await comm.save(str(mp3_path))


def build_audio_mix() -> Path:
    asyncio.run(synth_scenes())
    narration = np.zeros(TOTAL * SR, dtype=np.float32)

    for idx, (a, b, _, _, _) in enumerate(SCENES):
        mp3_path = OUT / f"voice-{idx}.mp3"
        wav_raw = OUT / f"voice-{idx}.wav"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(mp3_path), "-ac", "1", "-ar", str(SR), str(wav_raw)],
            check=True,
        )
        samples, rate = sf.read(wav_raw)
        slot = max(1.0, (b - a) - 0.30)
        dur = len(samples) / rate
        factor = max(1.0, min(1.32, dur / slot))
        wav_fit = OUT / f"voice-fit-{idx}.wav"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                str(wav_raw),
                "-af",
                f"atempo={factor:.5f}",
                "-ac",
                "1",
                "-ar",
                str(SR),
                str(wav_fit),
            ],
            check=True,
        )
        fitted, _ = sf.read(wav_fit)
        start = int((a + 0.10) * SR)
        end = min(len(narration), start + len(fitted))
        narration[start:end] = fitted[: end - start]

    # Original synthesized 108 BPM warm ambient chord progression (zero copyright risk)
    music = np.zeros(TOTAL * SR, dtype=np.float32)
    beat = 60.0 / 108.0
    notes = [220.0, 261.63, 329.63, 392.0, 196.0, 246.94, 293.66, 392.0]
    for i, t0 in enumerate(np.arange(0, TOTAL, beat / 2.0)):
        idx0 = int(t0 * SR)
        n = min(int(0.75 * SR), len(music) - idx0)
        if n <= 0:
            break
        t = np.arange(n, dtype=np.float32) / SR
        freq = notes[i % len(notes)]
        tone = 0.024 * (np.sin(2 * np.pi * freq * t) + 0.18 * np.sin(4 * np.pi * freq * t)) * np.exp(-6.5 * t)
        music[idx0 : idx0 + n] += tone

    # Duck music automatically under active speech envelope
    speech_env = np.convolve(np.abs(narration), np.ones(int(0.08 * SR)) / int(0.08 * SR), mode="same")
    duck = np.where(speech_env > 0.015, 0.42, 0.95).astype(np.float32)
    t_axis = np.arange(len(music), dtype=np.float32) / SR
    fade = np.minimum(1.0, np.minimum(t_axis / 0.25, (TOTAL - t_axis) / 0.55))
    mixed = np.clip((narration * 0.92 + music * duck) * fade, -0.97, 0.97)
    mix_path = OUT / "mix.wav"
    sf.write(mix_path, mixed, SR)
    return mix_path


BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def wrap_text(draw: ImageDraw.ImageDraw, text: str, x: int, y: int, size: int, width: int, font_path: str = REGULAR, fill: str = "#102a38") -> int:
    font = ImageFont.truetype(font_path, size)
    line = ""
    for word in text.split():
        trial = (line + " " + word).strip()
        if font.getlength(trial) > width and line:
            draw.text((x, y), line, font=font, fill=fill)
            y += size + 8
            line = word
        else:
            line = trial
    if line:
        draw.text((x, y), line, font=font, fill=fill)
        y += size + 8
    return y


def render_video(mix_path: Path) -> Path:
    filters = [
        f"[0:v]trim=start={META['offset']:.3f}:duration={TOTAL},setpts=PTS-STARTPTS,scale=656:874,fps=25[ui]",
        f"color=c=0xf2f7fa:s=720x1280:r=25:d={TOTAL}[bg]",
        "[bg][ui]overlay=32:212[base]",
    ]
    inputs = ["-i", META["path"]]

    for i, (a, b, title, _, caption) in enumerate(SCENES):
        im = Image.new("RGBA", (720, 1280), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 720, 12), fill="#087ca7")
        wrap_text(d, "ECOBACK · WINTER SCHNELL-CHECK (DE)", 32, 34, 20, 650, font_path=BOLD, fill="#075f88")
        wrap_text(d, title, 32, 74, 38, 656, font_path=BOLD, fill="#0f2937")
        wrap_text(d, "Echter Live-Rechner · Herstellerdaten · Strompreis-Check", 32, 174, 18, 656, fill="#486572")
        d.rectangle((30, 210, 690, 1088), outline="#9ec3d6", width=3)
        d.rounded_rectangle((28, 1102, 692, 1208), radius=14, fill="#0f2937ee")
        wrap_text(d, caption, 46, 1122, 25, 628, font_path=BOLD, fill="#ffffff")
        wrap_text(d, "getecoback.com/waeschetrockner-oder-luftentfeuchter.html", 32, 1226, 17, 656, fill="#355261")
        ov_path = OUT / f"overlay-{i}.png"
        im.save(ov_path)
        inputs += ["-loop", "1", "-i", str(ov_path)]
        prev = "base" if i == 0 else f"v{i - 1}"
        filters.append(f"[{prev}][{i + 1}:v]overlay=0:0:enable='gte(t,{a})*lt(t,{b})'[v{i}]")

    inputs += ["-i", str(mix_path)]
    audio_idx = len(SCENES) + 1
    last_v = f"[v{len(SCENES) - 1}]"
    out_mp4 = OUT / "eco-winter-schnellcheck-de.mp4"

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
            last_v,
            "-map",
            f"{audio_idx}:a",
            "-t",
            str(TOTAL),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-profile:v",
            "high",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "21",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-ar",
            "48000",
            "-af",
            "loudnorm=I=-16:TP=-1.5:LRA=7",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ],
        check=True,
    )

    # Also export a lightweight animated GIF preview and 3 QA keyframes for visual verification
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(out_mp4),
            "-vf",
            "fps=6,scale=360:-1:flags=lanczos",
            "-t",
            "14",
            str(OUT / "eco-winter-schnellcheck-preview.gif"),
        ],
        check=True,
    )
    for idx, ts in enumerate([2.0, 8.0, 21.0], start=1):
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-ss",
                str(ts),
                "-i",
                str(out_mp4),
                "-frames:v",
                "1",
                str(OUT / f"qa-final-{idx}.png"),
            ],
            check=True,
        )

    manifest = {
        "seconds": TOTAL,
        "dimensions": "720x1280",
        "route": META["route"],
        "source": META["source"],
        "voice": VOICE,
        "music": "Original synthesized 108 BPM ambient score with automatic speech ducking",
        "sha256": hashlib.sha256(out_mp4.read_bytes()).hexdigest(),
        "bytes": out_mp4.stat().st_size,
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print("RENDERED:", out_mp4, manifest["bytes"], "bytes")
    return out_mp4


if __name__ == "__main__":
    mix = build_audio_mix()
    render_video(mix)
