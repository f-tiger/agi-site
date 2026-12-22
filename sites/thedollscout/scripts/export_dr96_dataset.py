#!/usr/bin/env python3
"""Export The Doll Scout CC-BY-4.0 blind-box pull-rates & authenticity open dataset.

Pure Python stdlib (zero external dependencies). Produces a Frictionless Open Data Package
with formula-safe CSV exports, raw CC-BY-4.0 JSON mirrors, SHA-256 checksums, LICENSE,
and rendered Markdown README — strictly free of affiliate links or UTM parameters.

CLI:
  python3 sites/thedollscout/scripts/export_dr96_dataset.py --selftest
  python3 sites/thedollscout/scripts/export_dr96_dataset.py --out datasets/blind-box-pull-rates
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
import tempfile
from pathlib import Path

TDS_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = TDS_ROOT.parent.parent / "datasets" / "blind-box-pull-rates"
ORIGIN = "https://thedollscout.com"

CC_BY_40_TEXT = """Creative Commons Attribution 4.0 International (CC BY 4.0)

This dataset is licensed under the Creative Commons Attribution 4.0 International License.
You are free to share (copy and redistribute) and adapt (remix, transform, and build upon)
the material for any purpose, even commercially, provided you give appropriate credit:

  Attribution: The Doll Scout (https://thedollscout.com/leaderboard/pull-odds)

Full legal code: https://creativecommons.org/licenses/by/4.0/legalcode
"""


def sanitize_csv_cell(val: object) -> str:
    """Neutralize spreadsheet formula injection (=, +, -, @, tab, CR) on export."""
    s = str(val if val is not None else "")
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: sanitize_csv_cell(row.get(k, "")) for k in fieldnames})
    path.write_text(buf.getvalue(), encoding="utf-8")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_sources(tds_root: Path = TDS_ROOT) -> dict:
    pull_math = json.loads((tds_root / "data" / "pull-math.json").read_text(encoding="utf-8"))
    rarity_odds = json.loads((tds_root / "data" / "rarity-odds.json").read_text(encoding="utf-8"))
    fake_signals = json.loads((tds_root / "data" / "labubu-fake-signals.json").read_text(encoding="utf-8"))
    series_matrix = json.loads((tds_root / "collector-assets" / "series-matrix.json").read_text(encoding="utf-8"))
    return {
        "pull_math": pull_math,
        "rarity_odds": rarity_odds,
        "fake_signals": fake_signals,
        "series_matrix": series_matrix,
    }


def export_dataset(out_dir: Path, tds_root: Path = TDS_ROOT) -> dict:
    src = load_sources(tds_root)
    pull_math = src["pull_math"]
    rarity_odds = src["rarity_odds"]
    fake_signals = src["fake_signals"]
    series_matrix = src["series_matrix"]

    out_dir.mkdir(parents=True, exist_ok=True)
    ds_dir = out_dir / "datasets"
    ds_dir.mkdir(parents=True, exist_ok=True)

    # 1. Flattened pull-odds matrix CSV (5 formats x 5 purchase sizes + 50%/90% thresholds)
    format_labels = {str(f["oddsN"]): f["label"] for f in pull_math.get("formats") or []}
    thresholds = pull_math.get("thresholds") or {}
    odds_rows: list[dict] = []
    for f in pull_math.get("formats") or []:
        n_str = str(f["oddsN"])
        th = thresholds.get(n_str) or {}
        for ps in pull_math.get("purchaseSizes") or []:
            cell = (ps.get("byFormat") or {}).get(n_str) or {}
            odds_rows.append(
                {
                    "odds_n": f["oddsN"],
                    "odds_ratio": f"1:{f['oddsN']}",
                    "series_format": format_labels.get(n_str, ""),
                    "boxes_opened": ps["boxes"],
                    "at_least_one_secret_prob": cell.get("atLeastOneSecret"),
                    "at_least_one_secret_pct": round(float(cell.get("atLeastOneSecret", 0)) * 100.0, 4),
                    "expected_secrets": cell.get("expectedSecrets"),
                    "boxes_for_50pct": th.get("boxesFor50pct"),
                    "boxes_for_90pct": th.get("boxesFor90pct"),
                    "source_recorded": pull_math.get("recorded", ""),
                }
            )
    _write_csv(
        ds_dir / "pull-odds-matrix.csv",
        [
            "odds_n",
            "odds_ratio",
            "series_format",
            "boxes_opened",
            "at_least_one_secret_prob",
            "at_least_one_secret_pct",
            "expected_secrets",
            "boxes_for_50pct",
            "boxes_for_90pct",
            "source_recorded",
        ],
        odds_rows,
    )

    # 2. 8-point fake-risk signals CSV
    fake_rows: list[dict] = []
    for sig in fake_signals.get("signals") or []:
        fake_rows.append(
            {
                "order": sig.get("order"),
                "signal_name": sig.get("name"),
                "authentic_signal": sig.get("authentic"),
                "counterfeit_signal": sig.get("counterfeit"),
                "sources": " | ".join(sig.get("sources") or []),
                "updated": fake_signals.get("updated", ""),
            }
        )
    _write_csv(
        ds_dir / "fake-risk-signals.csv",
        ["order", "signal_name", "authentic_signal", "counterfeit_signal", "sources", "updated"],
        fake_rows,
    )

    # 3. 28-series / 228-figure SMISKI + Sonny Angel checklist CSV (strictly affiliate-free)
    series_rows: list[dict] = []
    for s in series_matrix.get("series") or []:
        names = s.get("names") or []
        series_rows.append(
            {
                "series_id": s.get("id"),
                "brand": s.get("brand"),
                "title": s.get("title"),
                "regular_style_count": s.get("regularStyleCount"),
                "figure_names": " | ".join(names),
                "source_url": s.get("source"),
                "checked_date": s.get("checked"),
            }
        )
    _write_csv(
        ds_dir / "series-checklist-matrix.csv",
        ["series_id", "brand", "title", "regular_style_count", "figure_names", "source_url", "checked_date"],
        series_rows,
    )

    totals = series_matrix.get("totals") or {}
    regular_figures = totals.get("namedRegularFigures")
    if not isinstance(regular_figures, int) or regular_figures <= 0:
        regular_figures = sum(int(s.get("regularStyleCount") or 0) for s in (series_matrix.get("series") or []))

    # 4. Raw CC-BY-4.0 JSON mirrors
    json_mirrors = {
        "pull-math.json": pull_math,
        "rarity-odds.json": rarity_odds,
        "labubu-fake-signals.json": fake_signals,
        "series-matrix.json": series_matrix,
    }
    for fname, obj in json_mirrors.items():
        (ds_dir / fname).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 5. Frictionless Open Data Package manifest with SHA-256 checksums
    resource_specs = [
        ("pull-odds-matrix", "datasets/pull-odds-matrix.csv", "text/csv", "Flattened 5-format x 5-purchase-size blind-box secret pull-odds table with 50%/90% thresholds."),
        ("fake-risk-signals", "datasets/fake-risk-signals.csv", "text/csv", "8 ordered physical and anti-counterfeit Labubu/Lafufu verification checks with primary sources."),
        ("series-checklist-matrix", "datasets/series-checklist-matrix.csv", "text/csv", f"{len(series_rows)} verified SMISKI and Sonny Angel series ({regular_figures} regular figures), affiliate-free."),
        ("pull-math", "datasets/pull-math.json", "application/json", "Canonical pull-rate probability JSON from thedollscout.com/data/pull-math.json."),
        ("rarity-odds", "datasets/rarity-odds.json", "application/json", "Sourced manufacturer/collector reported blind-box odds from thedollscout.com/data/rarity-odds.json."),
        ("labubu-fake-signals", "datasets/labubu-fake-signals.json", "application/json", "Canonical 8-point Labubu authenticity JSON from thedollscout.com/data/labubu-fake-signals.json."),
        ("series-matrix", "datasets/series-matrix.json", "application/json", "Canonical affiliate-free SMISKI and Sonny Angel series matrix JSON."),
    ]
    resources = []
    for rname, rel_path, mediatype, desc in resource_specs:
        raw = (out_dir / rel_path).read_bytes()
        raw_lower = raw.decode("utf-8", errors="ignore").lower()
        assert "amazon." not in raw_lower and "ecoback0d-20" not in raw_lower and "getecoback-21" not in raw_lower, (
            f"affiliate link leaked into open dataset resource {rel_path}"
        )
        resources.append(
            {
                "name": rname,
                "path": rel_path,
                "format": "csv" if mediatype == "text/csv" else "json",
                "mediatype": mediatype,
                "description": desc,
                "bytes": len(raw),
                "hash": f"sha256:{_sha256_bytes(raw)}",
            }
        )

    datapackage = {
        "profile": "data-package",
        "name": "blind-box-pull-rates",
        "title": "Blind-Box Pull-Odds, Fake-Risk Signals & Series Checklist Open Dataset",
        "description": (
            "CC-BY-4.0 machine-readable blind-box secret pull-rate mathematics (1:72 to 1:720), "
            "8-point Labubu/Lafufu counterfeit verification signals, and 28 verified SMISKI & Sonny Angel series checklists."
        ),
        "version": "1.0.0",
        "homepage": f"{ORIGIN}/leaderboard/pull-odds",
        "licenses": [
            {
                "name": "CC-BY-4.0",
                "title": "Creative Commons Attribution 4.0 International",
                "path": "https://creativecommons.org/licenses/by/4.0/",
            }
        ],
        "sources": [
            {"title": "The Doll Scout Pull-Odds Leaderboard", "path": f"{ORIGIN}/leaderboard/pull-odds"},
            {"title": "The Doll Scout MCP Endpoint", "path": f"{ORIGIN}/mcp"},
        ],
        "resources": resources,
    }
    (out_dir / "datapackage.json").write_text(json.dumps(datapackage, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "LICENSE").write_text(CC_BY_40_TEXT, encoding="utf-8")

    # 6. Rendered README.md with Markdown summary tables
    md_odds_lines = [
        "| Odds Tier | Series Format | 1 Box | 6 Boxes | 12 Boxes | 24 Boxes | 72 Boxes | 50% Boxes | 90% Boxes |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    by_n: dict[int, dict[int, float]] = {}
    for row in odds_rows:
        by_n.setdefault(row["odds_n"], {})[row["boxes_opened"]] = row["at_least_one_secret_pct"]
    for f in pull_math.get("formats") or []:
        n = int(f["oddsN"])
        th = thresholds.get(str(n)) or {}
        m = by_n.get(n, {})
        md_odds_lines.append(
            f"| `1:{n}` | {f['label']} | {m.get(1, 0):.2f}% | {m.get(6, 0):.2f}% | "
            f"{m.get(12, 0):.2f}% | {m.get(24, 0):.2f}% | {m.get(72, 0):.2f}% | "
            f"{th.get('boxesFor50pct', '')} | {th.get('boxesFor90pct', '')} |"
        )

    readme = "\n".join(
        [
            "# Blind-Box Pull-Rates, Authenticity Signals & Series Checklist Dataset (CC BY 4.0)",
            "",
            f"- **Live Interactive Leaderboard**: [{ORIGIN}/leaderboard/pull-odds]({ORIGIN}/leaderboard/pull-odds)",
            f"- **Secret Odds Calculator**: [{ORIGIN}/rarity]({ORIGIN}/rarity)",
            f"- **8-Point Real vs Fake Check**: [{ORIGIN}/fake-check]({ORIGIN}/fake-check)",
            f"- **Keyless Streamable HTTP MCP**: `{ORIGIN}/mcp` ([A2A Card]({ORIGIN}/.well-known/agent-card.json) · [SKILL.md]({ORIGIN}/SKILL.md))",
            "- **Workflow Template**: [`n8n-pull-odds-tracker.json`](./n8n-pull-odds-tracker.json)",
            "- **License**: CC BY 4.0 — attribute `The Doll Scout (thedollscout.com)`",
            "- **Commercial Hygiene**: Strictly zero affiliate links or fabricated prices in dataset files.",
            "",
            "## Pull-Odds Matrix (`datasets/pull-odds-matrix.csv`)",
            "",
            *md_odds_lines,
            "",
            "## Included Datasets (`datapackage.json`)",
            "",
            f"- `datasets/pull-odds-matrix.csv`: {len(odds_rows)} rows (5 formats x 5 purchase sizes + 50%/90% thresholds)",
            f"- `datasets/fake-risk-signals.csv`: {len(fake_rows)} sourced physical & seal authenticity checkpoints",
            f"- `datasets/series-checklist-matrix.csv`: {len(series_rows)} verified series ({regular_figures} regular figures across SMISKI and Sonny Angel)",
            "- `datasets/*.json`: Raw canonical JSON mirrors with SHA-256 hashes in `datapackage.json`",
            "",
        ]
    )
    (out_dir / "README.md").write_text(readme, encoding="utf-8")

    return {
        "out_dir": str(out_dir),
        "odds_rows": len(odds_rows),
        "fake_rows": len(fake_rows),
        "series_rows": len(series_rows),
        "regular_figures": regular_figures,
        "resources": len(resources),
    }


def selftest() -> None:
    assert sanitize_csv_cell("=SUM(A1)") == "'=SUM(A1)"
    assert sanitize_csv_cell("+1:72") == "'+1:72"
    assert sanitize_csv_cell("normal") == "normal"
    live_src = load_sources(TDS_ROOT)
    expected_reg = sum(int(s.get("regularStyleCount") or 0) for s in (live_src["series_matrix"].get("series") or []))
    assert expected_reg > 0
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        stats = export_dataset(tmp_path / "live_out")
        assert stats["odds_rows"] == 25, stats
        assert stats["fake_rows"] == 8, stats
        assert stats["series_rows"] == 28, stats
        assert stats["regular_figures"] == expected_reg, stats
        assert stats["resources"] == 7, stats
        dp = json.loads((tmp_path / "live_out" / "datapackage.json").read_text(encoding="utf-8"))
        assert len(dp["resources"]) == 7
        for res in dp["resources"]:
            assert res["hash"].startswith("sha256:") and res["bytes"] > 0
            assert (tmp_path / "live_out" / res["path"]).is_file()
        assert (tmp_path / "live_out" / "LICENSE").is_file()
        readme_text = (tmp_path / "live_out" / "README.md").read_text(encoding="utf-8")
        assert f"({expected_reg} regular figures" in readme_text

        # Prove dynamic lookup (namedRegularFigures) and regularStyleCount sum fallback (no hardcoded count)
        mock_root = tmp_path / "mock_tds"
        (mock_root / "data").mkdir(parents=True)
        (mock_root / "collector-assets").mkdir(parents=True)
        for fname in ("pull-math.json", "rarity-odds.json", "labubu-fake-signals.json"):
            (mock_root / "data" / fname).write_text((TDS_ROOT / "data" / fname).read_text(encoding="utf-8"), encoding="utf-8")

        mutated_named = json.loads(json.dumps(live_src["series_matrix"]))
        mutated_named["totals"]["namedRegularFigures"] = expected_reg + 12
        (mock_root / "collector-assets" / "series-matrix.json").write_text(json.dumps(mutated_named), encoding="utf-8")
        stats_named = export_dataset(tmp_path / "out_named", tds_root=mock_root)
        assert stats_named["regular_figures"] == expected_reg + 12
        assert f"({expected_reg + 12} regular figures" in (tmp_path / "out_named" / "README.md").read_text(encoding="utf-8")

        mutated_fallback = json.loads(json.dumps(live_src["series_matrix"]))
        mutated_fallback.pop("totals", None)
        mutated_fallback["series"] = mutated_fallback["series"][:2]
        fallback_expected = sum(int(s.get("regularStyleCount") or 0) for s in mutated_fallback["series"])
        (mock_root / "collector-assets" / "series-matrix.json").write_text(json.dumps(mutated_fallback), encoding="utf-8")
        stats_fb = export_dataset(tmp_path / "out_fb", tds_root=mock_root)
        assert stats_fb["regular_figures"] == fallback_expected
        assert f"({fallback_expected} regular figures" in (tmp_path / "out_fb" / "README.md").read_text(encoding="utf-8")
    print(f"thedollscout export_dr96_dataset selftest: OK ({stats['odds_rows']} odds rows, {stats['fake_rows']} fake signals, {stats['series_rows']} series, {stats['regular_figures']} regular figures)")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Export The Doll Scout CC-BY-4.0 open dataset")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Output directory")
    parser.add_argument("--selftest", action="store_true", help="Run offline self-test")
    args = parser.parse_args(argv)
    if args.selftest:
        selftest()
        return 0
    stats = export_dataset(Path(args.out))
    print(json.dumps(stats))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
