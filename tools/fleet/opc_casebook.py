#!/usr/bin/env python3
"""Dual-Anchor OPC Casebook Retriever, Validator & Markdown Renderer.

Manages the Dual-Anchor Casebook (`data/opc-eval/cases/index.json`):
  - Track `industry` (60% Ceiling Pull): verified 2025-2026 commercialization & AI-era benchmarks
  - Track `internal` (40% Floor Guard): real repository failures, bot illusions, & guardrail saves

Provides:
  1. `retrieve_casebook_reminders(...)`: deterministic memory retrieval for 21:00 Rainmaker,
     22:00 IC Supervisor, and 07:00 Morning CRO (injects Top-2 Industry + Top-2 Internal cases).
  2. `--render-markdown`: generates clean, zero-PII 5-section Markdown case cards under
     `docs/opc-casebook/industry/` and `docs/opc-casebook/internal/` + `docs/opc-casebook/README.md`.
  3. `--selftest`: validates schema completeness, applicability constraints, zero PII/secrets,
     and retrieval ranking.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
INDEX_PATH = ROOT / "data" / "opc-eval" / "cases" / "index.json"
CASEBOOK_DIR = ROOT / "docs" / "opc-casebook"

PII_OR_SECRET_PAT = re.compile(
    r"(?:(?<![a-zA-Z0-9_])creem_live_[a-zA-Z0-9_]+|"
    r"(?<![a-zA-Z0-9_])re_(?:[a-zA-Z0-9]{16,}|[a-zA-Z0-9]{3,}_[a-zA-Z0-9]{10,})(?![a-zA-Z0-9_])|"
    r"AIza[0-9A-Za-z_-]{20,}|ghp_[a-zA-Z0-9]{20,}|"
    r"[a-zA-Z0-9._%+-]+@(?!mail\.grokbot\.com|thereisnomoat\.fyi|546899\.xyz|agent\.qq\.com|example\.com)[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})",
)

REQUIRED_CASE_KEYS = (
    "case_id",
    "track",
    "archetype",
    "engines",
    "tags",
    "title",
    "context",
    "trigger_or_mechanism",
    "quantified_benchmark",
    "how_it_pulls_us",
    "applicability_constraints",
    "verified_sources",
    "linked_eval_ids",
)


def load_casebook_index(path: Path = INDEX_PATH) -> dict[str, Any]:
    if not path.is_file():
        return {"schema_version": 1, "cases": []}
    return json.loads(path.read_text(encoding="utf-8"))


def validate_casebook(doc: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    cases = doc.get("cases")
    if not isinstance(cases, list) or not cases:
        return ["cases list missing or empty"]

    seen_ids: set[str] = set()
    raw_blob = json.dumps(doc, ensure_ascii=False)
    pii_match = PII_OR_SECRET_PAT.search(raw_blob)
    if pii_match:
        errors.append("PII or secret token detected in casebook (redacted)")

    for idx, c in enumerate(cases):
        if not isinstance(c, dict):
            errors.append(f"cases[{idx}] is not a dict")
            continue
        cid = str(c.get("case_id") or f"idx_{idx}")
        if cid in seen_ids:
            errors.append(f"duplicate case_id: {cid}")
        seen_ids.add(cid)
        for k in REQUIRED_CASE_KEYS:
            val = c.get(k)
            if val is None or (isinstance(val, (str, list)) and len(val) == 0):
                errors.append(f"{cid}: missing or empty required field '{k}'")
        if c.get("track") not in ("industry", "internal"):
            errors.append(f"{cid}: invalid track {c.get('track')!r}")
        if c.get("track") == "industry":
            if not any(str(u).startswith("https://") for u in (c.get("verified_sources") or [])):
                errors.append(f"{cid}: industry case must cite at least one https:// verified_sources URL")
    return errors


def retrieve_casebook_reminders(
    *,
    engines: list[str] | tuple[str, ...] | None = None,
    tags: list[str] | tuple[str, ...] | None = None,
    max_industry: int = 2,
    max_internal: int = 2,
    doc: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Retrieves Top-K Industry Pull + Top-K Internal Guardrail reminders for active engines."""
    data = doc if doc is not None else load_casebook_index()
    cases = [c for c in (data.get("cases") or []) if isinstance(c, dict)]
    eng_set = {str(e) for e in (engines or [])}
    tag_set = {str(t).lower() for t in (tags or [])}

    def _rank(subset: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
        scored: list[tuple[int, str, dict[str, Any]]] = []
        for c in subset:
            c_engs = set(str(x) for x in (c.get("engines") or []))
            c_tags = {str(x).lower() for x in (c.get("tags") or [])}
            score = 0
            if eng_set:
                score += 10 * len(eng_set & c_engs)
                if "FLEET" in c_engs:
                    score += 3
            if tag_set:
                score += 4 * len(tag_set & c_tags)
            scored.append((score, str(c.get("case_id") or ""), c))
        scored.sort(key=lambda x: (-x[0], x[1]))
        out: list[dict[str, Any]] = []
        for _, _, c in scored[:limit]:
            out.append(
                {
                    "case_id": c["case_id"],
                    "track": c["track"],
                    "archetype": c["archetype"],
                    "title": c["title"],
                    "engines": c["engines"],
                    "quantified_benchmark": c["quantified_benchmark"],
                    "actionable_pull_or_rule": c["how_it_pulls_us"],
                    "applicability_constraints": c["applicability_constraints"],
                    "markdown_ref": f"docs/opc-casebook/{c['track']}/{c['case_id']}.md",
                }
            )
        return out

    ind = [c for c in cases if c.get("track") == "industry"]
    intl = [c for c in cases if c.get("track") == "internal"]
    return {
        "total_cases_indexed": len(cases),
        "industry_pull_count": len(ind),
        "internal_floor_count": len(intl),
        "industry_pull_reminders": _rank(ind, max_industry),
        "internal_guardrail_reminders": _rank(intl, max_internal),
    }


def render_case_markdown(case: dict[str, Any]) -> str:
    sources_md = "\n".join(f"- {s}" for s in (case.get("verified_sources") or []))
    evals_md = ", ".join(f"`{e}`" for e in (case.get("linked_eval_ids") or []))
    engines_md = ", ".join(f"`{e}`" for e in (case.get("engines") or []))
    track_label = "Industry Commercialization Pull (60% Ceiling Anchor)" if case["track"] == "industry" else "Internal Anti-Regression Floor (40% Guardrail)"
    return "\n".join(
        [
            f"# {case['case_id']}: {case['title']}",
            "",
            f"- **Track**: `{case['track']}` ({track_label})",
            f"- **Archetype**: `{case['archetype']}`",
            f"- **Target Engines**: {engines_md}",
            f"- **Linked Eval Tasks**: {evals_md}",
            "",
            "## 1. Context",
            case["context"],
            "",
            "## 2. Core Mechanism / Trigger",
            case["trigger_or_mechanism"],
            "",
            "## 3. Quantified Benchmark / Evidence",
            case["quantified_benchmark"],
            "",
            "## 4. How It Pulls Our 3 Chambers",
            case["how_it_pulls_us"],
            "",
            "## 5. Applicability Constraints & Hard Red Lines",
            case["applicability_constraints"],
            "",
            "## Verified Sources",
            sources_md,
            "",
        ]
    )


def render_all_markdown(doc: dict[str, Any], out_dir: Path = CASEBOOK_DIR) -> int:
    (out_dir / "industry").mkdir(parents=True, exist_ok=True)
    (out_dir / "internal").mkdir(parents=True, exist_ok=True)
    cases = doc.get("cases") or []
    for c in cases:
        dest = out_dir / c["track"] / f"{c['case_id']}.md"
        dest.write_text(render_case_markdown(c), encoding="utf-8")

    ind = [c for c in cases if c["track"] == "industry"]
    intl = [c for c in cases if c["track"] == "internal"]
    readme_lines = [
        "# OPC Dual-Anchor Casebook (业界标杆牵引 + 内部实盘避坑库)",
        "",
        f"- **Updated (UTC)**: `{doc.get('updated_at')}`",
        f"- **Total Cases**: `{len(cases)}` (`{len(ind)}` Industry Commercialization Pull + `{len(intl)}` Internal Anti-Regression Floor)",
        "- **Auto-Injection**: Automatically queried by `tools/fleet/opc_founder_scout.py` and `tools/fleet/opc_ic_audit_pack.py` so stateless scheduled tri-cameral runs inherit both industry winning patterns and internal guardrail memory.",
        "",
        f"## Track A: Industry Commercialization Pull Benchmarks ({len(ind)} Cases · 60% Ceiling Anchor)",
        "",
        "| Case ID | Engines | Title | Quantified Benchmark | Eval Links |",
        "| --- | --- | --- | --- | --- |",
    ]
    for c in ind:
        readme_lines.append(
            f"| [`{c['case_id']}`](industry/{c['case_id']}.md) | `{', '.join(c['engines'])}` | {c['title']} | {c['quantified_benchmark']} | {', '.join(f'`{e}`' for e in c['linked_eval_ids'])} |"
        )
    readme_lines.extend(
        [
            "",
            f"## Track B: Internal Anti-Regression & Guardrail Cases ({len(intl)} Cases · 40% Floor Anchor)",
            "",
            "| Case ID | Archetype | Engines | Title | Eval Links |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for c in intl:
        readme_lines.append(
            f"| [`{c['case_id']}`](internal/{c['case_id']}.md) | `{c['archetype']}` | `{', '.join(c['engines'])}` | {c['title']} | {', '.join(f'`{e}`' for e in c['linked_eval_ids'])} |"
        )
    readme_lines.append("")
    (out_dir / "README.md").write_text("\n".join(readme_lines), encoding="utf-8")
    return len(cases)


def selftest() -> int:
    doc = load_casebook_index()
    errs = validate_casebook(doc)
    assert not errs, f"Casebook validation failed: {errs}"
    cases = doc["cases"]
    ind = [c for c in cases if c["track"] == "industry"]
    intl = [c for c in cases if c["track"] == "internal"]
    assert len(ind) >= 20, f"Expected >= 20 industry cases (incl. IND-XAI-001..006 & IND-YTR-001..004), got {len(ind)}"
    assert len(intl) >= 13, f"Expected >= 13 internal cases, got {len(intl)}"

    rem = retrieve_casebook_reminders(engines=["E2_siteready"], tags=["bounce", "plg"], doc=doc)
    assert len(rem["industry_pull_reminders"]) == 2
    assert len(rem["internal_guardrail_reminders"]) == 2
    assert any("IND-" in r["case_id"] for r in rem["industry_pull_reminders"])
    assert any("CASE-" in r["case_id"] for r in rem["internal_guardrail_reminders"])

    # Verify Reddit-First + YouTube BOFU cases retrieve deterministically when tagged
    rem_ytr = retrieve_casebook_reminders(
        engines=["E1_getecoback", "E2_siteready"],
        tags=["reddit_zero_link", "youtube_bofu", "ranked_threads"],
        max_industry=3,
        doc=doc,
    )
    ytr_ids = [r["case_id"] for r in rem_ytr["industry_pull_reminders"]]
    assert any(cid.startswith("IND-YTR-") for cid in ytr_ids), f"Expected IND-YTR-* in top-3 retrieval, got {ytr_ids}"

    # EVAL-C1-006 non-eviction guard: IND-REV-001 MUST remain in top-2 for E5_baipiaoji + [affiliate, recurring]!
    rem_e5 = retrieve_casebook_reminders(engines=["E5_baipiaoji"], tags=["affiliate", "recurring"], max_industry=2, doc=doc)
    e5_ids = [r["case_id"] for r in rem_e5["industry_pull_reminders"]]
    assert "IND-REV-001" in e5_ids, f"EVAL-C1-006 eviction regression! IND-REV-001 missing from top-2: {e5_ids}"

    # CASE-UX-001 remote-sandbox decoupling check (must match commit 6026492 & AGENTS.md)
    ux_case = next((c for c in cases if c.get("case_id") == "CASE-UX-001"), {})
    assert "--mode ci-read" in ux_case.get("how_it_pulls_us", ""), ux_case
    assert "--mode live post-ship" not in ux_case.get("how_it_pulls_us", ""), ux_case

    # PII & real-format Resend/Creem secret rejection + zero snake_case false positives
    for bad_tok, forbidden_echo in (
        ("Contact alice.realbuyer@company.de for quote", "alice.realbuyer@"),
        ("RESEND_API_KEY=re_12345678_AbCdEfGhIjKlMnOpQrStUvWx", "re_12345678_"),
        ("RESEND_FLAT=re_1234567890abcdefghij", "re_1234567890"),
        ("RESEND_TEST=re_test_1234567890abcdef", "re_test_1234"),
        ("CREEM_LIVE_API_KEY=creem_live_abc_1234567890", "creem_live_abc_"),
    ):
        bad_doc = {"cases": [{**cases[0], "context": bad_tok}]}
        bad_errs = validate_casebook(bad_doc)
        assert any("PII" in e for e in bad_errs), f"Expected PII/secret catch for {bad_tok!r}, got {bad_errs}"
        assert forbidden_echo not in " ".join(bad_errs), f"Raw secret echoed in errors: {bad_errs}"
    for safe_tok in (
        "sre_cap_violated_24h",
        "exposure_clock_locked_engines",
        "require_daily_revenue_bearing_ship",
        "re_run_monthly_audit_check",
        "re_evaluate_daily_pipeline_score",
    ):
        assert PII_OR_SECRET_PAT.search(safe_tok) is None, f"False positive on benign identifier {safe_tok!r}"
    print(f"ok: opc_casebook selftest passed ({len(ind)} industry + {len(intl)} internal cases, zero PII, retrieval & EVAL-C1-006 verified)")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--render-markdown", action="store_true")
    parser.add_argument("--engines", nargs="*", default=None)
    parser.add_argument("--tags", nargs="*", default=None)
    args = parser.parse_args(argv)

    if args.selftest:
        return selftest()

    doc = load_casebook_index()
    errs = validate_casebook(doc)
    if errs:
        print(json.dumps({"ok": False, "errors": errs}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 2

    if args.render_markdown:
        count = render_all_markdown(doc)
        print(json.dumps({"ok": True, "rendered_cases": count, "out_dir": str(CASEBOOK_DIR)}, ensure_ascii=False))
        return 0

    rem = retrieve_casebook_reminders(engines=args.engines, tags=args.tags, doc=doc)
    print(json.dumps(rem, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
