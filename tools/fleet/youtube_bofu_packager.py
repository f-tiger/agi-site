#!/usr/bin/env python3
"""YouTube BOFU Search & Google AI-Overview Packager + 1280x720 Creator Thumbnail Renderer.

Implements empirical packaging laws from Grizzle's 2026 study of 3,623 SaaS YouTube videos
(1,954 organic long-form + 1,533 organic Shorts across 873 queries) and Scrunch Dec 2026
AI Overview citation data (`IND-YTR-003` & `IND-YTR-004`):

  1. Long-form 16:9 BOFU Title Linter (`audit_youtube_title(..., fmt="long_form_bofu")`):
     - Enforces <70 chars (70+ chars = 0.75x truncation penalty)
     - Bans ' - ' dash separators (0.44x cataloging penalty) and flags colons ':' (0.85x)
     - Scores high-multiplier creator signals: $/EUR amount (10.12x), first-person I/my/Ich
       (4.90x & 4x AIO citation lift), 'Best'/comparison (3.24x), [Brackets] (2.98x), Tutorial (2.44x)
  2. Inverted Shorts Title & Description Linter (`fmt="shorts"`, `audit_shorts_description`):
     - Flags 50+ word stuffed Shorts descriptions (0.86x vs 1-10 words = 1.74x)
     - Flags year markers (0.53x) and 'Best' listicles (0.70x) in Shorts while rewarding
       $/EUR hooks (3.73x), 'What/Warum' (3.18x), first-person (2.78x), and '?' (2.18x)
  3. Key-Moments Chapter & Above-Fold Conversion Description Compiler (`compile_bofu_description`):
     - Places clickable attribution link in Line 1-2 + validates >=3 monotonic `00:00` chapters
       (>=10s spacing) required for Google Search Video Key Moments and AI Overview grounding
  4. Creator-Style Triple-Element 1280x720 Thumbnail Renderer (`render_creator_bofu_thumbnail_png`):
     - High-contrast visual density (1.93x) + Bold Numeric Outcome + Mini Product UI/Bar Card
       + Creator/Analyst Verification Avatar Badge (2.04x-2.67x vs 0.78x corporate minimal)

Usage:
  PYTHONPATH=. python3 tools/fleet/youtube_bofu_packager.py --selftest
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Sequence

THUMB_W = 1280
THUMB_H = 720

_BOLD_FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
)
_REG_FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
)

_CURRENCY_RE = re.compile(r"(?:\$\s*\d|\d[\d.,]*\s*(?:€|(?:EUR|USD)\b)|\b(?:EUR|USD)\s*\d)", re.I)
_FIRST_PERSON_RE = re.compile(r"\b(?:i|i've|i’m|my|we|we've|ich|mein|meine|meinem|wir)\b", re.I)
_BEST_COMP_RE = re.compile(
    r"\b(?:best|beste|besten|vs\.?|versus|alternative|alternativen|vergleich|compared)\b",
    re.I,
)
_BRACKET_RE = re.compile(r"(?:\[[^\[\]]{2,32}\]|\([^()]{2,32}\))")
_TUTORIAL_HOW_RE = re.compile(
    r"(?:\b(?:tutorial|anleitung|step-by-step|walkthrough|rechner|check)\b|^(?:how|what|wie|was)\b)",
    re.I,
)
_DASH_SEP_RE = re.compile(r"\s[-–—]\s")
_YEAR_RE = re.compile(r"\b202[4-9]\b")
_SHORTS_WHAT_RE = re.compile(r"^(?:what|warum|wie|was)\b", re.I)
_SHORTS_SHOULD_RE = re.compile(r"\b(?:should|sollte|solltest)\b", re.I)
_SHORTS_MISTAKE_RE = re.compile(
    r"\b(?:mistake|mistakes|wrong|fail|fails|trap|falle|fehler|irrtum)\b",
    re.I,
)


def audit_youtube_title(title: str, *, fmt: str = "long_form_bofu") -> dict[str, Any]:
    """Audit a YouTube title against Grizzle 2026 empirical long-form or Shorts multipliers."""
    clean = re.sub(r"\s+", " ", str(title or "")).strip()
    char_len = len(clean)
    if fmt not in ("long_form_bofu", "shorts"):
        raise ValueError(f"Unsupported YouTube format {fmt!r}; expected 'long_form_bofu' or 'shorts'")

    winning_signals: list[str] = []
    anti_patterns: list[str] = []
    hard_violations: list[str] = []
    top_multiplier = 1.0

    if not clean:
        return {
            "title": clean,
            "format": fmt,
            "char_length": 0,
            "passed": False,
            "estimated_peak_multiplier": 0.0,
            "winning_signals": [],
            "anti_patterns": ["empty_title"],
            "hard_violations": ["empty_title"],
        }

    if fmt == "long_form_bofu":
        if _CURRENCY_RE.search(clean):
            winning_signals.append("currency_amount_10.12x")
            top_multiplier = max(top_multiplier, 10.12)
        if _FIRST_PERSON_RE.search(clean):
            winning_signals.append("first_person_4.90x_aio_4x")
            top_multiplier = max(top_multiplier, 4.90)
        if _BEST_COMP_RE.search(clean):
            winning_signals.append("best_or_comparison_3.24x")
            top_multiplier = max(top_multiplier, 3.24)
        if _BRACKET_RE.search(clean):
            winning_signals.append("brackets_promise_2.98x")
            top_multiplier = max(top_multiplier, 2.98)
        if _TUTORIAL_HOW_RE.search(clean):
            winning_signals.append("tutorial_or_how_2.44x")
            top_multiplier = max(top_multiplier, 2.44)

        if _DASH_SEP_RE.search(clean):
            anti_patterns.append("dash_separator_0.44x")
            hard_violations.append("dash_separator_0.44x")
        if ":" in clean:
            anti_patterns.append("colon_separator_0.85x")
        if char_len >= 70:
            anti_patterns.append("over_70_chars_0.75x")
            hard_violations.append("over_70_chars_0.75x")
        if not winning_signals:
            hard_violations.append("missing_bofu_winning_signal")
    else:
        if _CURRENCY_RE.search(clean):
            winning_signals.append("shorts_currency_3.73x")
            top_multiplier = max(top_multiplier, 3.73)
        if _SHORTS_WHAT_RE.search(clean):
            winning_signals.append("shorts_starts_what_3.18x")
            top_multiplier = max(top_multiplier, 3.18)
        if _FIRST_PERSON_RE.search(clean):
            winning_signals.append("shorts_first_person_2.78x")
            top_multiplier = max(top_multiplier, 2.78)
        if _SHORTS_SHOULD_RE.search(clean):
            winning_signals.append("shorts_should_2.49x")
            top_multiplier = max(top_multiplier, 2.49)
        if _SHORTS_MISTAKE_RE.search(clean):
            winning_signals.append("shorts_mistake_trap_2.33x")
            top_multiplier = max(top_multiplier, 2.33)
        if "?" in clean:
            winning_signals.append("shorts_question_mark_2.18x")
            top_multiplier = max(top_multiplier, 2.18)

        if _DASH_SEP_RE.search(clean):
            anti_patterns.append("shorts_dash_separator_0.37x")
            hard_violations.append("shorts_dash_separator_0.37x")
        if _YEAR_RE.search(clean):
            anti_patterns.append("shorts_year_marker_0.53x")
        if re.search(r"\bbest\b", clean, re.I):
            anti_patterns.append("shorts_best_listicle_0.70x")
        if char_len >= 70:
            anti_patterns.append("shorts_over_70_chars")
            hard_violations.append("shorts_over_70_chars")

    # Grizzle finding: mixing winning + underperforming patterns collapses lift back to ~1.0x baseline
    effective_multiplier = 0.97 if (winning_signals and anti_patterns) else (
        top_multiplier if winning_signals else 0.75
    )
    passed = len(hard_violations) == 0 and len(winning_signals) >= 1
    return {
        "title": clean,
        "format": fmt,
        "char_length": char_len,
        "passed": passed,
        "estimated_peak_multiplier": round(effective_multiplier, 2),
        "winning_signals": winning_signals,
        "anti_patterns": anti_patterns,
        "hard_violations": hard_violations,
    }


def audit_channel_title_diversity(
    titles: Sequence[str],
    *,
    max_same_opening_share: float = 0.50,
    max_same_closing_share: float = 0.50,
) -> dict[str, Any]:
    """Guard against YouTube July 2025 / 2026 VidAI repetitive-template demonetization risk (45% rejection rate).
    Ensures a channel batch of >=3 titles does not reuse identical opening bigrams (e.g. 'ich habe') or identical
    closing verb/year skeletons (e.g. 'getestet [2027]') above `max_same_*_share`.
    """
    cleaned = [re.sub(r"\s+", " ", str(t or "")).strip() for t in titles if str(t or "").strip()]
    n = len(cleaned)
    if n < 3:
        return {
            "passed": True,
            "title_count": n,
            "max_opening_bigram_share": 0.0,
            "max_closing_bigram_share": 0.0,
            "violations": [],
        }

    opening_counts: dict[str, int] = {}
    closing_counts: dict[str, int] = {}
    for t in cleaned:
        words = [re.sub(r"[^\wÄÖÜäöüß€$]", "", w).lower() for w in t.split()]
        words = [w for w in words if w]
        if len(words) >= 2:
            ob = f"{words[0]} {words[1]}"
            cb = f"{words[-2]} {words[-1]}"
            opening_counts[ob] = opening_counts.get(ob, 0) + 1
            closing_counts[cb] = closing_counts.get(cb, 0) + 1

    top_open_key, top_open_cnt = max(opening_counts.items(), key=lambda kv: kv[1], default=("", 0))
    top_close_key, top_close_cnt = max(closing_counts.items(), key=lambda kv: kv[1], default=("", 0))
    open_share = round(top_open_cnt / n, 3)
    close_share = round(top_close_cnt / n, 3)

    violations: list[str] = []
    if open_share > max_same_opening_share:
        violations.append("repetitive_opening_bigram_demonetization_risk")
    if close_share > max_same_closing_share:
        violations.append("repetitive_closing_skeleton_demonetization_risk")

    return {
        "passed": len(violations) == 0,
        "title_count": n,
        "top_opening_bigram": top_open_key,
        "max_opening_bigram_share": open_share,
        "top_closing_bigram": top_close_key,
        "max_closing_bigram_share": close_share,
        "violations": violations,
    }


def audit_shorts_description(description: str) -> dict[str, Any]:
    """Audit Shorts description word length against Grizzle 1,533-Short curve (1-10 words = 1.74x)."""
    words = [w for w in re.split(r"\s+", str(description or "").strip()) if w]
    n = len(words)
    if n == 0:
        bucket, mult, optimal = "empty_0w", 0.68, False
    elif n <= 10:
        bucket, mult, optimal = "punchy_1_10w", 1.74, True
    elif n <= 50:
        bucket, mult, optimal = "medium_11_50w", 1.09, True
    else:
        bucket, mult, optimal = "stuffed_50plus_w", 0.86, False
    return {
        "word_count": n,
        "bucket": bucket,
        "multiplier_vs_baseline": mult,
        "is_optimal_or_acceptable": optimal,
    }


def format_timestamp_mmss(seconds: float) -> str:
    sec_int = max(0, int(round(float(seconds))))
    mins, rem = divmod(sec_int, 60)
    hrs, mins = divmod(mins, 60)
    if hrs > 0:
        return f"{hrs:d}:{mins:02d}:{rem:02d}"
    return f"{mins:02d}:{rem:02d}"


def build_chapters_from_durations(
    durations_sec: Sequence[float],
    labels: Sequence[str],
) -> list[dict[str, Any]]:
    """Compute cumulative 00:00 Key-Moments chapter markers from real segment audio durations."""
    if not durations_sec or len(durations_sec) != len(labels):
        raise ValueError("durations_sec and labels must be non-empty and equal length")
    chapters: list[dict[str, Any]] = []
    cursor = 0.0
    for idx, (dur, raw_lbl) in enumerate(zip(durations_sec, labels)):
        clean_lbl = re.sub(r"\s+", " ", str(raw_lbl or "")).strip()
        if not clean_lbl:
            raise ValueError(f"Chapter {idx} label cannot be empty")
        start_sec = 0 if idx == 0 else max(1, int(round(cursor)))
        if chapters and start_sec <= chapters[-1]["start_sec"]:
            start_sec = chapters[-1]["start_sec"] + 1
        chapters.append(
            {
                "index": idx,
                "start_sec": start_sec,
                "timestamp": "00:00" if idx == 0 else format_timestamp_mmss(start_sec),
                "label": clean_lbl[:80],
            }
        )
        cursor += max(0.0, float(dur))
    return chapters


def compile_bofu_description(
    *,
    lead_cta_line: str,
    primary_url: str,
    chapters: Sequence[dict[str, Any]],
    tool_links: Sequence[tuple[str, str]] = (),
    methodology_note: str = "",
) -> str:
    """Compile a YouTube Search & Google AI-Overview ready 16:9 video description."""
    url = str(primary_url or "").strip()
    if not url.startswith("https://"):
        raise ValueError(f"primary_url must start with https://, got {url!r}")
    if len(chapters) < 3:
        raise ValueError("YouTube Key Moments requires at least 3 chapters starting at 00:00")
    if chapters[0].get("timestamp") != "00:00":
        raise ValueError("First chapter must start at 00:00")

    prev_sec = -1
    chapter_lines: list[str] = []
    for ch in chapters:
        s_sec = int(ch["start_sec"])
        if s_sec <= prev_sec:
            raise ValueError("Chapter start_sec values must be strictly increasing")
        prev_sec = s_sec
        chapter_lines.append(f"{ch['timestamp']} {str(ch['label']).strip()}")

    lines = [
        re.sub(r"\s+", " ", str(lead_cta_line or "")).strip(),
        f"👉 {url}",
        "",
        "⏱️ Kapitel / Key Moments:",
        *chapter_lines,
    ]
    if tool_links:
        lines.extend(["", "🔗 Direkte Tools & Datensätze:"])
        for lbl, link_u in tool_links:
            clean_u = str(link_u or "").strip()
            if not clean_u.startswith("https://"):
                raise ValueError(f"Tool link must use https://, got {clean_u!r}")
            lines.append(f"• {str(lbl).strip()}: {clean_u}")
    if methodology_note:
        lines.extend(["", f"⚙️ Methodik & Datenquelle: {re.sub(r'\\s+', ' ', methodology_note).strip()}"])
    return "\n".join(lines).strip() + "\n"


def synthesize_bofu_pack_for_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    """Generate a Grizzle-compliant <70-char 16:9 BOFU Search pack + <=10-word Shorts hook for Engine 6."""
    raw_title = re.sub(r"\s+", " ", str(manifest.get("title") or "")).strip()
    # Strip dash/colon anti-patterns and trailing parenthetical clutter
    base = re.sub(r"\s*[-–—:]\s*", " ", raw_title)
    base = re.sub(r"\([^)]*\)", "", base).strip()
    base = re.sub(r"\s+", " ", base)

    metrics = manifest.get("metrics") or []
    lead_metric = ""
    if metrics and isinstance(metrics[0], dict):
        m0 = metrics[0]
        val = m0.get("value")
        unit = str(m0.get("unit") or "").strip()
        if unit.upper() in ("USD", "$"):
            lead_metric = f"${val:g}" if isinstance(val, (int, float)) else f"${val}"
        elif unit.upper() in ("EUR", "€"):
            lead_metric = f"{val:g} €" if isinstance(val, (int, float)) else f"{val} €"
        elif val is not None:
            lead_metric = f"{val:g} {unit}".strip() if isinstance(val, (int, float)) else f"{val} {unit}".strip()

    year_tag = "[2026 Data]"
    pub = str(manifest.get("published_utc") or "")
    if pub.startswith("2027"):
        year_tag = "[2027 Data]"

    prefix = f"I Tested {lead_metric} " if lead_metric else "I Tested "
    max_base_len = max(14, 68 - len(prefix) - len(year_tag) - 1)
    trimmed_base = base[:max_base_len].rsplit(" ", 1)[0] if len(base) > max_base_len and " " in base[:max_base_len] else base[:max_base_len]
    bofu_title = re.sub(r"\s+", " ", f"{prefix}{trimmed_base} {year_tag}").strip()
    if len(bofu_title) >= 70:
        bofu_title = bofu_title[:69].rstrip()

    title_audit = audit_youtube_title(bofu_title, fmt="long_form_bofu")

    # 1-10 word punchy Shorts companion description (1.74x curve)
    host = str(manifest.get("host") or "agiscorecard.com")
    shorts_desc_10w = f"Full live benchmark & free calculator in the linked video."
    shorts_desc_audit = audit_shorts_description(shorts_desc_10w)

    canonical_url = str(manifest.get("canonical_url") or f"https://{host}/")
    dataset_url = str(manifest.get("dataset_url") or canonical_url)
    chapters = [
        {"index": 0, "start_sec": 0, "timestamp": "00:00", "label": f"Headline benchmark ({lead_metric or 'verified data'})"},
        {"index": 1, "start_sec": 18, "timestamp": "00:18", "label": f"Live interactive tool walkthrough on {host}"},
        {"index": 2, "start_sec": 42, "timestamp": "00:42", "label": " Worst-case traps & CC-BY-4.0 dataset verification".strip()},
    ]
    bofu_desc = compile_bofu_description(
        lead_cta_line=f"📲 Run the free live checker & download the verified dataset ({host}):",
        primary_url=canonical_url,
        chapters=chapters,
        tool_links=[("Raw CC-BY-4.0 Dataset", dataset_url)],
        methodology_note="Deterministic first-party benchmark data; zero fabricated rows.",
    )
    return {
        "bofu_16x9_title": bofu_title,
        "bofu_title_audit": title_audit,
        "bofu_16x9_description": bofu_desc,
        "chapters": chapters,
        "thumbnail_triple_spec": {
            "dimensions": "1280x720",
            "style": "creator_high_contrast_triple_2.04x",
            "hero_number": lead_metric or "LIVE TEST",
            "headline": trimmed_base[:36],
            "avatar_badge": "VERIFIED LAB",
        },
        "shorts_companion": {
            "recommended_duration_sec": "15-22",
            "punchy_description_1_10_words": shorts_desc_10w,
            "description_audit": shorts_desc_audit,
            "related_video_bridge_required": True,
        },
    }


def _load_pil_font(candidates: Sequence[str], size: int):
    from PIL import ImageFont

    for p in candidates:
        if os.path.isfile(p):
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def _fit_pil_font(draw: Any, text: str, candidates: Sequence[str], max_width: int, max_size: int, min_size: int = 20):
    size = max_size
    font = _load_pil_font(candidates, size)
    while size > min_size and draw.textlength(text, font=font) > max_width:
        size -= 2
        font = _load_pil_font(candidates, size)
    return font


def render_creator_bofu_thumbnail_png(spec: dict[str, Any], out_png: Path) -> dict[str, Any]:
    """Render a 1280x720 high-contrast Creator-Style triple-element thumbnail (Grizzle 2.04x-2.67x)."""
    from PIL import Image, ImageDraw

    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)

    hero_num = str(spec.get("hero_number") or "444 € vs. 148 €").strip()
    headline = str(spec.get("headline") or "ECHTER WINTER-TEST").strip()
    left_label = str(spec.get("left_label") or "HEIZLÜFTER").strip()
    left_val = str(spec.get("left_val") or "444 €").strip()
    right_label = str(spec.get("right_label") or "KLIMA / CHECK").strip()
    right_val = str(spec.get("right_val") or "148 €").strip()
    badge_tag = str(spec.get("badge_tag") or "PRAXIS-CHECK 2027").strip()
    analyst_tag = str(spec.get("analyst_tag") or "ECOBACK LAB").strip()

    im = Image.new("RGB", (THUMB_W, THUMB_H), (11, 18, 33))
    d = ImageDraw.Draw(im)

    # High-contrast top & diagonal accent geometry (1.93x bright contrast signal)
    d.rectangle((0, 0, THUMB_W, 18), fill=(250, 204, 21))
    d.polygon([(820, 18), (THUMB_W, 18), (THUMB_W, THUMB_H), (690, THUMB_H)], fill=(17, 31, 56))

    # 1. Top bright yellow outcome kicker pill
    f_tag = _fit_pil_font(d, badge_tag, _BOLD_FONT_CANDIDATES, max_width=580, max_size=30, min_size=20)
    tag_w = min(640, int(d.textlength(badge_tag, font=f_tag)) + 52)
    d.rounded_rectangle((48, 48, 48 + tag_w, 108), radius=24, fill=(250, 204, 21))
    d.text((74, 62), badge_tag, font=f_tag, fill=(11, 18, 33))

    # 2. Oversized Hero Numeric/Currency Hook + Bold Sans Headline (Left focal zone)
    f_hero = _fit_pil_font(d, hero_num, _BOLD_FONT_CANDIDATES, max_width=650, max_size=84, min_size=44)
    d.text((48, 138), hero_num, font=f_hero, fill=(255, 255, 255))

    f_head = _fit_pil_font(d, headline, _BOLD_FONT_CANDIDATES, max_width=650, max_size=50, min_size=28)
    d.text((48, 246), headline, font=f_head, fill=(52, 211, 153))

    # 3. Real Product UI Comparison Card (Right/Center dense UI element)
    ui_x0, ui_y0, ui_x1, ui_y1 = 700, 62, 1232, 510
    d.rounded_rectangle((ui_x0, ui_y0, ui_x1, ui_y1), radius=28, fill=(248, 250, 252), outline=(56, 189, 248), width=5)
    d.rounded_rectangle((ui_x0 + 24, ui_y0 + 22, ui_x1 - 24, ui_y0 + 68), radius=12, fill=(15, 23, 42))
    f_ui_hdr = _fit_pil_font(d, "LIVE-RECHNER · ct/kWh", _BOLD_FONT_CANDIDATES, max_width=440, max_size=24, min_size=18)
    d.text((ui_x0 + 44, ui_y0 + 32), "LIVE-RECHNER · ct/kWh", font=f_ui_hdr, fill=(56, 189, 248))

    # Red high-cost bar inside UI card
    d.rounded_rectangle((ui_x0 + 28, ui_y0 + 96, ui_x1 - 28, ui_y0 + 250), radius=18, fill=(255, 228, 230), outline=(244, 63, 94), width=4)
    f_card_lbl = _fit_pil_font(d, left_label, _BOLD_FONT_CANDIDATES, max_width=420, max_size=24, min_size=16)
    d.text((ui_x0 + 48, ui_y0 + 112), left_label, font=f_card_lbl, fill=(159, 18, 57))
    f_card_v1 = _fit_pil_font(d, left_val, _BOLD_FONT_CANDIDATES, max_width=420, max_size=56, min_size=30)
    d.text((ui_x0 + 48, ui_y0 + 148), left_val, font=f_card_v1, fill=(190, 18, 60))
    d.rounded_rectangle((ui_x0 + 48, ui_y0 + 220, ui_x1 - 52, ui_y0 + 236), radius=8, fill=(244, 63, 94))

    # Green low-cost bar inside UI card
    d.rounded_rectangle((ui_x0 + 28, ui_y0 + 272, ui_x1 - 28, ui_y0 + 426), radius=18, fill=(209, 250, 229), outline=(16, 185, 129), width=4)
    f_card_lbl2 = _fit_pil_font(d, right_label, _BOLD_FONT_CANDIDATES, max_width=420, max_size=24, min_size=16)
    d.text((ui_x0 + 48, ui_y0 + 288), right_label, font=f_card_lbl2, fill=(6, 95, 70))
    f_card_v2 = _fit_pil_font(d, right_val, _BOLD_FONT_CANDIDATES, max_width=420, max_size=56, min_size=30)
    d.text((ui_x0 + 48, ui_y0 + 324), right_val, font=f_card_v2, fill=(4, 120, 87))
    d.rounded_rectangle((ui_x0 + 48, ui_y0 + 396, ui_x0 + 210, ui_y0 + 412), radius=8, fill=(16, 185, 129))

    # 4. Expressive Analyst / Creator Avatar Seal (completes Face/Persona + Text + UI triple)
    av_cx, av_cy, av_r = 136, 540, 84
    d.ellipse((av_cx - av_r - 6, av_cy - av_r - 6, av_cx + av_r + 6, av_cy + av_r + 6), fill=(250, 204, 21))
    d.ellipse((av_cx - av_r, av_cy - av_r, av_cx + av_r, av_cy + av_r), fill=(16, 185, 129))
    # Stylized human silhouette (head + shoulders) + verified check badge
    d.ellipse((av_cx - 28, av_cy - 48, av_cx + 28, av_cy + 8), fill=(11, 18, 33))
    d.pieslice((av_cx - 56, av_cy + 14, av_cx + 56, av_cy + 96), start=180, end=360, fill=(11, 18, 33))
    d.ellipse((av_cx + 38, av_cy + 32, av_cx + 84, av_cy + 78), fill=(250, 204, 21), outline=(11, 18, 33), width=4)
    f_chk = _load_pil_font(_BOLD_FONT_CANDIDATES, 28)
    d.text((av_cx + 50, av_cy + 38), "✓", font=f_chk, fill=(11, 18, 33))

    d.rounded_rectangle((244, 484, 668, 608), radius=22, fill=(30, 41, 59), outline=(250, 204, 21), width=3)
    f_an = _fit_pil_font(d, analyst_tag, _BOLD_FONT_CANDIDATES, max_width=384, max_size=30, min_size=20)
    d.text((268, 504), analyst_tag, font=f_an, fill=(250, 204, 21))
    f_sub = _fit_pil_font(d, "100 % echte Tarif-Mathe", _REG_FONT_CANDIDATES, max_width=384, max_size=26, min_size=18)
    d.text((268, 550), "100 % echte Tarif-Mathe", font=f_sub, fill=(226, 232, 240))

    # Bottom high-contrast action strip
    d.rounded_rectangle((700, 540, 1232, 628), radius=20, fill=(225, 29, 72))
    cta_txt = "ALLE RECHNER UNTEN ↓"
    f_cta = _fit_pil_font(d, cta_txt, _BOLD_FONT_CANDIDATES, max_width=480, max_size=34, min_size=22)
    cta_w = d.textlength(cta_txt, font=f_cta)
    d.text((700 + (532 - cta_w) / 2, 565), cta_txt, font=f_cta, fill=(255, 255, 255))

    im.save(out_png, format="PNG", optimize=True)
    return {
        "thumbnail_path": str(out_png),
        "width": THUMB_W,
        "height": THUMB_H,
        "bytes": out_png.stat().st_size,
    }


def selftest() -> int:
    # 1. Long-form BOFU winner vs corporate dash-separator loser
    win = audit_youtube_title(
        "Ich habe 444 € vs. 148 € Heiz- & Entfeuchter-Kosten getestet [2027]",
        fmt="long_form_bofu",
    )
    assert win["passed"] is True and win["char_length"] < 70, win
    assert win["estimated_peak_multiplier"] == 10.12, win
    assert "currency_amount_10.12x" in win["winning_signals"]
    assert "first_person_4.90x_aio_4x" in win["winning_signals"]
    assert "brackets_promise_2.98x" in win["winning_signals"]

    corp = audit_youtube_title(
        "BrandName - Product Demo - Q4 Enterprise Webinar Overview for Heating Cost Analysis 2026",
        fmt="long_form_bofu",
    )
    assert corp["passed"] is False, corp
    assert "dash_separator_0.44x" in corp["hard_violations"], corp
    assert "over_70_chars_0.75x" in corp["hard_violations"], corp

    # 2. Shorts inverted laws (1-10 words = 1.74x vs 50+ words = 0.86x)
    s_title = audit_youtube_title("Warum kostet dieser 440 W Fehler 365 € mehr?", fmt="shorts")
    assert s_title["passed"] is True and s_title["estimated_peak_multiplier"] == 3.73, s_title
    s_good_desc = audit_shorts_description("Alle 12 echten 3-Jahres-Stromkosten stehen im verknüpften Video.")
    assert s_good_desc["bucket"] == "punchy_1_10w" and s_good_desc["multiplier_vs_baseline"] == 1.74, s_good_desc
    s_stuffed = audit_shorts_description(" ".join(["wort"] * 55))
    assert s_stuffed["bucket"] == "stuffed_50plus_w" and s_stuffed["is_optimal_or_acceptable"] is False

    # 3. Dynamic chapters & above-fold BOFU description
    chaps = build_chapters_from_durations(
        [14.2, 15.6, 13.8, 12.1],
        ["444 € vs. 148 € Überblick", "Heizkosten-Vergleich", "10-°C-Keller & Thermostat", "Direktlinks öffnen"],
    )
    assert chaps[0]["timestamp"] == "00:00" and chaps[1]["timestamp"] == "00:14" and chaps[2]["timestamp"] == "00:30"
    desc = compile_bofu_description(
        lead_cta_line="📲 Alle kostenlosen Rechner ohne Anmeldung:",
        primary_url="https://getecoback.com/go-youtube",
        chapters=chaps,
        tool_links=[("3-Jahres-TCO Bestenliste", "https://getecoback.com/tco-youtube")],
        methodology_note="Reale DACH-Strompreise (ct/kWh).",
    )
    assert desc.splitlines()[1] == "👉 https://getecoback.com/go-youtube", desc
    assert "00:00 444 € vs. 148 € Überblick" in desc

    # 4. Creator-style 1280x720 thumbnail rendering
    with tempfile.TemporaryDirectory() as tmp:
        out_png = Path(tmp) / "thumb.png"
        t_res = render_creator_bofu_thumbnail_png({}, out_png)
        assert out_png.is_file() and t_res["width"] == 1280 and t_res["height"] == 720 and t_res["bytes"] > 10_000

    # 5. Manifest synthesis check
    pack = synthesize_bofu_pack_for_manifest(
        {
            "title": "EU SMB AI-Readiness - Battery DPP 2027 Benchmark (n=273)",
            "host": "siteready-eu.com",
            "canonical_url": "https://siteready-eu.com/benchmarks",
            "dataset_url": "https://github.com/f-tiger/siteready-ai/tree/main/benchmarks",
            "published_utc": "2026-12-25T12:00:00Z",
            "metrics": [{"label": "Self-Serve Floor", "value": 9.9, "unit": "USD"}],
        }
    )
    assert pack["bofu_title_audit"]["passed"] is True, pack
    assert pack["bofu_title_audit"]["char_length"] < 70, pack

    # 6. Channel-level repetitive template demonetization guard (YouTube July 2025 / VidAI 45% risk)
    cloned_batch = [
        "Ich habe 12 Entfeuchter (361 € vs. 120 €) getestet [2027]",
        "Ich habe Heizlüfter vs. Split-Klima (444 € vs. 148 €) geprüft [2027]",
        "Ich habe 5 smarte Thermostate (180 € vs. 45 €) geprüft [2027]",
        "Ich habe Trockner vs. Entfeuchter (66 € vs. 37 €) getestet [2027]",
    ]
    bad_div = audit_channel_title_diversity(cloned_batch)
    assert bad_div["passed"] is False and "repetitive_opening_bigram_demonetization_risk" in bad_div["violations"]

    diverse_batch = [
        "Ich habe 444 € vs. 148 € Heiz- & Entfeuchter-Kosten getestet [2027]",
        "10-°C-Keller im 3-Jahres-Check (361 € vs. 120 € bei 12 Geräten)",
        "Warum mein Heizlüfter 444 € frisst statt 148 € mit Split-Klima",
        "Smarte Heizkörperthermostate im Altbau (180 € Kit vs. 45 € Ventil)",
        "Wäsche im Winter trocknen für 37 € statt 157 € im Praxistest",
        "Wie wir als Mieter 325 € Strom sparen (41 ct vs. 28 ct Tarif)",
    ]
    good_div = audit_channel_title_diversity(diverse_batch)
    assert good_div["passed"] is True, good_div
    for dt in diverse_batch:
        res_dt = audit_youtube_title(dt, fmt="long_form_bofu")
        assert res_dt["passed"] is True and res_dt["estimated_peak_multiplier"] >= 10.0, res_dt

    print("ok: youtube_bofu_packager selftest passed (Grizzle 3,623-video rules, 00:00 chapters, 1280x720 creator thumbnail, VidAI diversity guard)")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--audit-title", type=str, default=None)
    parser.add_argument("--format", choices=("long_form_bofu", "shorts"), default="long_form_bofu")
    parser.add_argument("--render-thumbnail", type=Path, default=None)
    args = parser.parse_args(argv)

    if args.selftest:
        return selftest()
    if args.audit_title is not None:
        print(json.dumps(audit_youtube_title(args.audit_title, fmt=args.format), ensure_ascii=False, indent=2))
        return 0
    if args.render_thumbnail is not None:
        print(json.dumps(render_creator_bofu_thumbnail_png({}, args.render_thumbnail), ensure_ascii=False, indent=2))
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
