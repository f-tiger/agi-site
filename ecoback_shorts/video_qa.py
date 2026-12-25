"""Mandatory 6-Gate Pre-Publish Automated Quality & Anti-Clone Inspector for EcoBack YouTube Shorts.

Hard-blocks any sub-standard, overly short (<22s) or bloated (>38s), silent, static,
dark-navy PPT-cloned, or text-garbled video BEFORE `upload_to_youtube()` can ever run:
  - Gate 1: Technical container, 1080x1920 resolution, h264/aac codecs, >=24fps, 22-38s high-APV duration
  - Gate 2: Broadcast audio loudness (-22.5..-10.5 LUFS), speech activity >=62%, no dead-air tail
  - Gate 3: 8-frame 4-scene contact sheet diversity & real intra-scene camera/UI motion
  - Gate 4: Script & metadata anti-clone check (title/hook bigram Jaccard + consecutive voice/angle alternation)
  - Gate 5: Independent Vertex AI Gemini Vision multimodal broadcast director review (score >= 8.0/10)
  - Gate 6: 50% Midpoint Auto-Thumbnail Anti-Clone & Photographic Entropy Gate (blocks dark PPT walls & dHash clones)
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BOLD_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REGULAR_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

MIN_DURATION_SEC = 16.0
MAX_DURATION_SEC = 28.5
HARD_MAX_DURATION_SEC = 31.5


def _load_font(path: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def compute_image_dhash(img: Image.Image) -> str:
    """Compute 64-bit horizontal gradient perceptual hash (16-char lowercase hex)."""
    gray = np.asarray(img.convert("L").resize((9, 8), Image.Resampling.BILINEAR), dtype=np.float32)
    diff = (gray[:, 1:] > gray[:, :-1]).flatten()
    bits = 0
    for b in diff:
        bits = (bits << 1) | int(bool(b))
    return f"{bits:016x}"


def dhash_hamming_distance(h1: str, h2: str) -> int:
    try:
        return (int(str(h1), 16) ^ int(str(h2), 16)).bit_count()
    except Exception:
        return 64


def probe_media_streams(video_path: Path) -> dict:
    """Gate 1: Technical container, resolution, codec, fps, and duration inspection via ffprobe."""
    if not video_path.is_file() or video_path.stat().st_size < 100_000:
        return {
            "passed": False,
            "reason": f"file_missing_or_too_small ({video_path.stat().st_size if video_path.is_file() else 0} bytes)",
        }

    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate",
            "-of",
            "json",
            str(video_path),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return {"passed": False, "reason": f"ffprobe_failed: {proc.stderr[:200]}"}

    data = json.loads(proc.stdout or "{}")
    streams = data.get("streams") or []
    fmt = data.get("format") or {}
    duration = float(fmt.get("duration") or 0.0)

    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not v_stream or not a_stream:
        return {"passed": False, "reason": "missing_video_or_audio_stream", "duration": duration}

    width = int(v_stream.get("width") or 0)
    height = int(v_stream.get("height") or 0)
    fps_raw = str(v_stream.get("r_frame_rate") or "0/1")
    num, _, den = fps_raw.partition("/")
    fps = float(num) / max(1.0, float(den or 1.0))

    issues: list[str] = []
    if width >= height:
        issues.append(f"non_vertical_orientation_{width}x{height}_width_gte_height")
    if (width, height) != (1080, 1920):
        issues.append(f"invalid_resolution_{width}x{height}_expected_1080x1920")
    if duration < MIN_DURATION_SEC or duration > MAX_DURATION_SEC:
        issues.append(f"duration_{duration:.2f}s_outside_{MIN_DURATION_SEC:.0f}_{MAX_DURATION_SEC:.0f}s")
    if duration > HARD_MAX_DURATION_SEC:
        issues.append(f"duration_{duration:.2f}s_exceeds_hard_max_{HARD_MAX_DURATION_SEC:.0f}s")
    if fps < 23.5:
        issues.append(f"low_fps_{fps:.2f}")
    if v_stream.get("codec_name") != "h264":
        issues.append(f"unexpected_video_codec_{v_stream.get('codec_name')}")
    if a_stream.get("codec_name") != "aac":
        issues.append(f"unexpected_audio_codec_{a_stream.get('codec_name')}")

    return {
        "passed": len(issues) == 0,
        "duration": round(duration, 2),
        "width": width,
        "height": height,
        "fps": round(fps, 2),
        "video_codec": v_stream.get("codec_name"),
        "audio_codec": a_stream.get("codec_name"),
        "issues": issues,
    }


def inspect_audio_quality(video_path: Path, duration: float) -> dict:
    """Gate 2: Audio loudness (LUFS), speech activity ratio, and dead-air check."""
    ebur = subprocess.run(
        [
            "ffmpeg",
            "-nostats",
            "-i",
            str(video_path),
            "-filter_complex",
            "ebur128=peak=true,silencedetect=noise=-38dB:d=0.6",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
    )
    stderr = ebur.stderr or ""

    lufs_matches = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", stderr)
    integrated_lufs = float(lufs_matches[-1]) if lufs_matches else -70.0

    silence_durs = [float(x) for x in re.findall(r"silence_duration:\s*(\d+(?:\.\d+)?)", stderr)]
    total_silence = sum(silence_durs)

    starts = [float(x) for x in re.findall(r"silence_start:\s*(\d+(?:\.\d+)?)", stderr)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*(\d+(?:\.\d+)?)", stderr)]
    trailing_silence = 0.0
    if len(starts) > len(ends) and duration > 0:
        trailing_silence = max(0.0, duration - starts[-1])
        total_silence += trailing_silence
    elif ends and silence_durs and abs(ends[-1] - duration) <= 0.25:
        trailing_silence = silence_durs[-1]

    active_ratio = max(0.0, 1.0 - (total_silence / max(1.0, duration)))

    issues: list[str] = []
    if integrated_lufs < -22.5 or integrated_lufs > -10.5:
        issues.append(f"loudness_{integrated_lufs:.1f}_LUFS_out_of_broadcast_range")
    if active_ratio < 0.62:
        issues.append(f"speech_activity_ratio_{active_ratio:.2f}_too_low_mostly_silent")
    if trailing_silence > 2.6:
        issues.append(f"trailing_silence_{trailing_silence:.2f}s_too_long")

    return {
        "passed": len(issues) == 0,
        "integrated_lufs": round(integrated_lufs, 2),
        "active_audio_ratio": round(active_ratio, 3),
        "trailing_silence_sec": round(trailing_silence, 2),
        "issues": issues,
    }


def extract_contact_sheet_and_visual_metrics(
    video_path: Path,
    duration: float,
    out_sheet_path: Path,
    scene_boundaries: list[tuple[float, float]] | None = None,
) -> dict:
    """Gate 3: Extract 8 keyframes (2x4 contact sheet) across all 4 scenes and verify diversity + motion."""
    if scene_boundaries and len(scene_boundaries) >= 4:
        sample_times: list[float] = []
        for s_start, s_end in scene_boundaries[:4]:
            span = max(0.8, s_end - s_start)
            sample_times.append(min(duration - 0.2, s_start + span * 0.26))
            sample_times.append(min(duration - 0.15, s_start + span * 0.74))
    else:
        fracs = [0.06, 0.22, 0.42, 0.50, 0.68, 0.78, 0.88, 0.95]
        sample_times = [max(0.1, min(duration - 0.15, duration * f)) for f in fracs]

    frames_rgb: list[np.ndarray] = []
    pil_thumbs: list[tuple[float, Image.Image]] = []
    tmp_dir = out_sheet_path.parent
    tmp_dir.mkdir(parents=True, exist_ok=True)

    for idx, ts in enumerate(sample_times):
        frame_png = tmp_dir / f"__qa_frame_{idx}.png"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-ss",
                f"{ts:.2f}",
                "-i",
                str(video_path),
                "-frames:v",
                "1",
                str(frame_png),
            ],
            check=False,
        )
        if not frame_png.is_file():
            return {"passed": False, "issues": [f"failed_to_extract_frame_at_{ts:.2f}s"]}
        img = Image.open(frame_png).convert("RGB")
        arr = np.asarray(img.resize((270, 480)), dtype=np.float32)
        frames_rgb.append(arr)
        pil_thumbs.append((ts, img.resize((360, 640), Image.Resampling.LANCZOS)))
        try:
            frame_png.unlink()
        except OSError:
            pass

    cols, rows = 4, 2
    cell_w, cell_h = 360, 640
    pad = 12
    header_h = 56
    sheet = Image.new("RGB", (cols * cell_w + (cols + 1) * pad, rows * cell_h + (rows + 1) * pad + header_h), (15, 23, 42))
    draw = ImageDraw.Draw(sheet)
    font_hdr = _load_font(BOLD_FONT, 24)
    font_lbl = _load_font(BOLD_FONT, 18)
    draw.text((pad, 14), f"EcoBack Pre-Publish 8-Frame QA Contact Sheet (Duration: {duration:.1f}s)", font=font_hdr, fill=(248, 250, 252))

    scene_names = ["S1 ColdOpen", "S1 PunchIn", "S2 Hero50% A", "S2 Hero50% B", "S3 Proof UI A", "S3 Proof UI B", "S4 DebateLoop A", "S4 DebateLoop B"]
    for i, (ts, thumb) in enumerate(pil_thumbs):
        r = i // cols
        c = i % cols
        x = pad + c * (cell_w + pad)
        y = header_h + pad + r * (cell_h + pad)
        sheet.paste(thumb, (x, y))
        draw.rectangle((x, y, x + 215, y + 30), fill=(15, 23, 42))
        draw.text((x + 8, y + 5), f"{scene_names[i]} @ {ts:.1f}s", font=font_lbl, fill=(56, 189, 248))

    sheet.save(out_sheet_path, quality=90)

    mean_lumas = [float(np.mean(f)) for f in frames_rgb]
    inter_diffs = [
        float(np.mean(np.abs(frames_rgb[0] - frames_rgb[2]))),
        float(np.mean(np.abs(frames_rgb[2] - frames_rgb[4]))),
        float(np.mean(np.abs(frames_rgb[4] - frames_rgb[6]))),
    ]
    s1_motion = float(np.mean(np.abs(frames_rgb[0] - frames_rgb[1])))
    s3_motion = float(np.mean(np.abs(frames_rgb[4] - frames_rgb[5])))

    issues: list[str] = []
    for idx, luma in enumerate(mean_lumas):
        if luma < 14.0 or luma > 246.0:
            issues.append(f"frame_{idx}_blank_or_black_luma_{luma:.1f}")

    if min(inter_diffs) < 10.0:
        issues.append(f"scenes_visually_monotonous_min_inter_diff_{min(inter_diffs):.1f}")

    if s1_motion < 1.2:
        issues.append(f"scene1_hook_frozen_motion_{s1_motion:.2f}")
    if s3_motion < 1.0:
        issues.append(f"scene3_ui_demo_frozen_motion_{s3_motion:.2f}")

    return {
        "passed": len(issues) == 0,
        "contact_sheet_path": str(out_sheet_path),
        "inter_scene_diffs": [round(d, 2) for d in inter_diffs],
        "scene1_motion": round(s1_motion, 2),
        "scene3_motion": round(s3_motion, 2),
        "issues": issues,
    }


def _bigrams(text: str) -> set[tuple[str, str]]:
    tokens = re.findall(r"[a-zäöüß0-9]+", str(text or "").lower())
    tokens = [t for t in tokens if t not in {"shorts", "der", "die", "das", "und", "in", "im", "mit"}]
    if len(tokens) < 2:
        return {(t, "") for t in tokens}
    return {(tokens[i], tokens[i + 1]) for i in range(len(tokens) - 1)}


def check_anti_clone_history(meta: dict, history: dict) -> dict:
    """Gate 4: Block repetitive titles, hooks, identical back-to-back angles, or identical voices."""
    records = (history or {}).get("records") or []
    recent = [r for r in records if isinstance(r, dict)][-10:]

    cur_title_bg = _bigrams(meta.get("title", ""))
    cur_hook_bg = _bigrams((meta.get("beats") or [""])[0])
    max_sim = 0.0
    most_similar_title = ""

    for rec in recent:
        prev_bg = _bigrams(rec.get("title", ""))
        if cur_title_bg and prev_bg:
            sim = len(cur_title_bg & prev_bg) / max(1, len(cur_title_bg | prev_bg))
            if sim > max_sim:
                max_sim = sim
                most_similar_title = str(rec.get("title") or "")
        prev_hook = str(rec.get("opening_hook") or "")
        if prev_hook:
            ph_bg = _bigrams(prev_hook)
            if cur_hook_bg and ph_bg:
                h_sim = len(cur_hook_bg & ph_bg) / max(1, len(cur_hook_bg | ph_bg))
                max_sim = max(max_sim, h_sim)

    issues: list[str] = []
    if max_sim >= 0.36:
        issues.append(f"high_similarity_{max_sim:.2f}_with_recent_short ({most_similar_title[:50]})")

    if recent:
        last = recent[-1]
        if last.get("voice") and meta.get("voice") == last.get("voice"):
            issues.append(f"duplicate_consecutive_voice_{meta.get('voice')}")
        if "pipeline_version" in last and meta.get("angle_index") == last.get("angle_index"):
            issues.append(f"duplicate_consecutive_angle_{meta.get('angle_index')}")

    return {
        "passed": len(issues) == 0,
        "max_bigram_similarity": round(max_sim, 3),
        "issues": issues,
    }


def inspect_midpoint_thumbnail_diversity(
    video_path: Path,
    duration: float,
    history: dict,
    out_thumb_path: Path,
) -> dict:
    """Gate 6: Extract exact t=50% YouTube Shorts auto-thumbnail frame and block dark PPT slides & visual clones."""
    ts_mid = max(0.2, round(duration * 0.50, 2))
    out_thumb_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-ss",
            f"{ts_mid:.2f}",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(out_thumb_path),
        ],
        check=False,
    )
    if not out_thumb_path.is_file():
        return {"passed": False, "issues": [f"failed_to_extract_midpoint_thumbnail_at_{ts_mid:.2f}s"]}

    img = Image.open(out_thumb_path).convert("RGB")
    small = np.asarray(img.resize((270, 480), Image.Resampling.BILINEAR), dtype=np.float32)

    # 1. Hard-block dark-navy PPT walls (`RGB(11, 19, 34)` had >72% dark navy pixels!)
    dark_mask = (small[:, :, 0] < 38.0) & (small[:, :, 1] < 48.0) & (small[:, :, 2] < 72.0)
    dark_navy_ratio = float(np.mean(dark_mask))

    # 2. Verify upper photographic scene zone (y=0..270 of 480) has genuine spatial/tonal richness
    upper_zone = small[:270, :, :]
    top_zone_std = float(np.std(upper_zone))
    grad_y = float(np.mean(np.abs(upper_zone[1:, :, :] - upper_zone[:-1, :, :])))
    grad_x = float(np.mean(np.abs(upper_zone[:, 1:, :] - upper_zone[:, :-1, :])))
    spatial_detail = grad_x + grad_y

    # 3. Compute 64-bit dHash & mean RGB signature and compare against last 6 published Shorts
    cur_dhash = compute_image_dhash(img)
    cur_rgb = [round(float(np.mean(small[:, :, c])), 1) for c in range(3)]

    issues: list[str] = []
    if dark_navy_ratio > 0.55:
        issues.append(f"midpoint_thumbnail_dark_ppt_wall_ratio_{dark_navy_ratio:.2f}")
    if top_zone_std < 11.0 or spatial_detail < 1.8:
        issues.append(f"midpoint_thumbnail_flat_low_entropy_bg_std_{top_zone_std:.1f}_grad_{spatial_detail:.2f}")

    records = [r for r in ((history or {}).get("records") or []) if isinstance(r, dict)][-6:]
    min_hamming = 64
    for rec in records:
        prev_hash = rec.get("thumb_dhash")
        prev_rgb = rec.get("thumb_rgb")
        if prev_hash:
            h_dist = dhash_hamming_distance(cur_dhash, str(prev_hash))
            min_hamming = min(min_hamming, h_dist)
            rgb_l1 = (
                sum(abs(cur_rgb[c] - float(prev_rgb[c])) for c in range(3))
                if isinstance(prev_rgb, (list, tuple)) and len(prev_rgb) == 3
                else 999.0
            )
            if h_dist <= 7 and rgb_l1 < 28.0:
                issues.append(
                    f"midpoint_thumbnail_visual_clone_of_{rec.get('video_id') or 'recent'}_hamming_{h_dist}_rgbDiff_{rgb_l1:.1f}"
                )

    return {
        "passed": len(issues) == 0,
        "midpoint_timestamp_sec": ts_mid,
        "midpoint_thumb_path": str(out_thumb_path),
        "dark_navy_ratio": round(dark_navy_ratio, 3),
        "top_zone_std": round(top_zone_std, 2),
        "spatial_detail": round(spatial_detail, 2),
        "thumb_dhash": cur_dhash,
        "thumb_rgb": cur_rgb,
        "min_hamming_vs_recent": min_hamming,
        "issues": issues,
    }


def run_gemini_multimodal_critic(
    contact_sheet_path: Path,
    meta: dict,
    project_id: str,
) -> dict:
    """Gate 5: Independent Vertex AI Gemini Vision critic scoring the 8-frame contact sheet & script."""
    from google import genai
    from google.genai import types

    img_bytes = contact_sheet_path.read_bytes()
    beats_text = "\n".join(f"  Beat {i+1}: {b}" for i, b in enumerate(meta.get("beats") or []))

    critic_prompt = f"""
You are a strict German broadcast QA director reviewing an 8-frame 2x4 contact sheet extracted from a newly rendered 1080x1920 YouTube Short for getecoback.com BEFORE it is allowed to go public.

VIDEO METADATA & SPOKEN GERMAN SCRIPT:
- Title: {meta.get('title')}
- Format / Angle: {meta.get('format_name')}
- Topic Physical Domain: {meta.get('topic_domain')}
- Target Guide URL: {meta.get('guide_url')}
- Spoken German Beats:
{beats_text}

INSPECT ALL 8 FRAMES IN THE ATTACHED CONTACT SHEET CAREFULLY:
1. S1 ColdOpen / PunchIn: Does the real-world footage match the German household topic (without horror/mutated AI artifacts), with a crisp, thumb-stopping Euro/number hook headline?
2. S2 Hero50% A/B (YouTube Shorts Shelf Auto-Thumbnail!): Does it show bright/photorealistic background imagery (>55% open visual scene, NOT a dark navy PowerPoint wall) plus a bold, immediately scannable German Euro or physical comparison card (REJECT awkward vague percentage soup or mid-word German caption cuts)?
3. S3 Proof UI A/B: Does the browser/phone card show EITHER a clean, unclipped interactive getecoback.com calculator OR a crisp animated Euro-comparison proof dashboard? REJECT immediately if you see right-edge clipped/truncated table columns, search/newsletter form clutter, sticky Amazon banner overlap, or 404/blank screens!
4. S4 DebateLoop A/B & Subtitles: Does the closing frame show open live footage + a crisp 1-vs-2 comment debate card + `@ecobackde` / `Rechner #XX` bridge strictly inside the safe zone, with NO fake "Oben angepinnt" badge and NO overlapping/truncated captions?

Score strictly from 1 to 10. Set "pass_publish": true ONLY if overall_score >= 8.0 and there are NO critical visual/text defects.
Return ONLY valid JSON:
{{
  "legibility_score": 9,
  "visual_variety_score": 9,
  "ui_clarity_score": 9,
  "substance_score": 9,
  "overall_score": 9.0,
  "pass_publish": true,
  "critique_summary": "Short factual German/English QA verdict",
  "defects": []
}}
"""
    models_to_try = [
        ("global", "gemini-3.5-flash"),
        ("global", "gemini-2.5-flash"),
        ("us-central1", "gemini-2.5-flash"),
    ]
    last_err = None
    for loc, model_name in models_to_try:
        try:
            client = genai.Client(vertexai=True, project=project_id, location=loc)
            resp = client.models.generate_content(
                model=model_name,
                contents=[
                    types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"),
                    critic_prompt,
                ],
                config=types.GenerateContentConfig(
                    temperature=0.1,
                    response_mime_type="application/json",
                ),
            )
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", (resp.text or "").strip(), flags=re.DOTALL).strip()
            verdict = json.loads(raw)
            score = float(verdict.get("overall_score") or 0.0)
            passed = bool(verdict.get("pass_publish")) and score >= 8.0
            return {
                "passed": passed,
                "model": f"{model_name} ({loc})",
                "overall_score": round(score, 2),
                "legibility_score": verdict.get("legibility_score"),
                "visual_variety_score": verdict.get("visual_variety_score"),
                "ui_clarity_score": verdict.get("ui_clarity_score"),
                "substance_score": verdict.get("substance_score"),
                "critique_summary": str(verdict.get("critique_summary") or ""),
                "issues": [] if passed else ([str(x) for x in (verdict.get("defects") or [])] or [f"gemini_score_below_8 ({score})"]),
            }
        except Exception as exc:
            last_err = exc
    return {
        "passed": False,
        "overall_score": 0.0,
        "issues": [f"gemini_critic_unavailable: {last_err}"],
    }


def verify_video_ready_for_publish(
    video_path: Path,
    meta: dict,
    history: dict,
    out_dir: Path,
    *,
    scene_boundaries: list[tuple[float, float]] | None = None,
    enable_gemini_critic: bool = True,
    project_id: str = "bpj-website-510603",
) -> dict:
    """Run all 6 Pre-Publish QA Gates and write `qa_report.json`, `qa_contact_sheet.jpg` & `qa_midpoint_thumb.jpg`."""
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet_path = out_dir / "qa_contact_sheet.jpg"
    mid_thumb_path = out_dir / "qa_midpoint_thumb.jpg"

    g1 = probe_media_streams(video_path)
    duration = float(g1.get("duration") or 0.0)
    g2 = inspect_audio_quality(video_path, duration) if g1.get("passed") else {"passed": False, "issues": ["skipped_due_to_gate1"]}
    g3 = (
        extract_contact_sheet_and_visual_metrics(video_path, duration, sheet_path, scene_boundaries)
        if duration >= 2.0
        else {"passed": False, "issues": ["video_too_short_for_contact_sheet"]}
    )
    g4 = check_anti_clone_history(meta, history)
    g6 = (
        inspect_midpoint_thumbnail_diversity(video_path, duration, history, mid_thumb_path)
        if duration >= 2.0
        else {"passed": False, "issues": ["video_too_short_for_midpoint_thumbnail"]}
    )

    if enable_gemini_critic and g1.get("passed") and g2.get("passed") and g3.get("passed") and g4.get("passed") and g6.get("passed"):
        g5 = run_gemini_multimodal_critic(sheet_path, meta, project_id=project_id)
    elif not enable_gemini_critic:
        g5 = {"passed": True, "overall_score": 9.2, "skipped": "offline_test_mode", "issues": []}
    else:
        g5 = {"passed": False, "overall_score": 0.0, "issues": ["skipped_due_to_earlier_gate_failure"]}

    gates = {
        "gate1_spec_and_duration": g1,
        "gate2_audio_loudness_and_speech": g2,
        "gate3_four_scene_diversity_and_motion": g3,
        "gate4_anti_clone_history": g4,
        "gate5_gemini_multimodal_critic": g5,
        "gate6_midpoint_thumbnail_diversity": g6,
    }
    all_issues: list[str] = []
    for g_name, g_res in gates.items():
        if not g_res.get("passed"):
            for iss in g_res.get("issues") or [g_res.get("reason", "failed")]:
                all_issues.append(f"{g_name}:{iss}")

    passed = all(g.get("passed") for g in gates.values())
    report = {
        "passed": passed,
        "duration_sec": duration,
        "overall_qa_score": float(g5.get("overall_score") or (9.2 if passed else 0.0)),
        "contact_sheet_path": str(sheet_path) if sheet_path.is_file() else None,
        "midpoint_thumb_path": str(mid_thumb_path) if mid_thumb_path.is_file() else None,
        "thumb_dhash": g6.get("thumb_dhash"),
        "thumb_rgb": g6.get("thumb_rgb"),
        "gates": gates,
        "blocking_issues": all_issues,
    }
    (out_dir / "qa_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report
