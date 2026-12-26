#!/usr/bin/env python3
"""Deterministic CC-BY-4.0 DR96 Open Dataset Exporter for SourceRadar (source.agiscorecard.com).

Exports ONLY already-public free datasets (zero paid dossier leakage!):
  - packs/sample-2026-W*.csv  -> datasets/sample-2026-W*.csv (formula-safe)
  - packs/tariff-history.csv  -> datasets/tariff-history.csv (formula-safe)
  - duty-stack.json           -> datasets/duty-stack.json
  - s301-ladder.json          -> datasets/s301-ladder.json
  - recalls.json              -> datasets/recalls.json
  - import-rule-changes.json  -> datasets/import-rule-changes.json
  - datapackage.json          (Frictionless Open Data Package metadata + SHA-256)
  - LICENSE                   (CC-BY-4.0 attribution)
  - README.md                 (computed tables + all live /hts/* calculators + /packs links)

Usage:
  python3 sites/buysomething/tools/export_dr96_dataset.py --selftest
  python3 sites/buysomething/tools/export_dr96_dataset.py --out /path/to/us-china-hts-section-301-dataset
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tempfile
from typing import Any

HERE = Path(__file__).resolve().parent
BS_ROOT = HERE.parent
SITE_DIR = BS_ROOT / "site"
PACKS_DIR = SITE_DIR / "packs"
HTS_DIR = SITE_DIR / "hts"
SOURCE_BASE = "https://source.agiscorecard.com"
REPO_URL = "https://github.com/f-tiger/agi-site/tree/main/datasets/us-china-hts-section-301"
HTS_10_DIGIT_RE = re.compile(r"\b\d{4}\.\d{2}\.\d{2}\.\d{2}\b")


def sanitize_csv_cell(val: str) -> str:
    """Prevent spreadsheet formula injection while preserving pure numeric values."""
    if not val:
        return val
    if val[0] in ("=", "+", "@", "\t", "\r"):
        return "'" + val
    if val[0] == "-" and not re.match(r"^-\d+(\.\d+)?$", val):
        return "'" + val
    return val


def sanitize_csv_text(raw: str) -> str:
    reader = csv.reader(io.StringIO(raw, newline=""))
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    for row in reader:
        writer.writerow([sanitize_csv_cell(cell) for cell in row])
    return out.getvalue()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_license_text() -> str:
    return """Creative Commons Attribution 4.0 International (CC BY 4.0)

Dataset: US-China HTS Tariff, Section 301 Duty Stack & CPSC Recall Dataset
Publisher: SourceRadar (https://source.agiscorecard.com)
Canonical mirror: https://github.com/f-tiger/us-china-hts-section-301-dataset

You are free to:
- Share — copy and redistribute the material in any medium or format
- Adapt — remix, transform, and build upon the material for any purpose, even commercially

Under the following terms:
- Attribution — You must give appropriate credit to "SourceRadar (source.agiscorecard.com)",
  provide a link to the license (https://creativecommons.org/licenses/by/4.0/), and indicate
  if changes were made.

Data provenance & disclaimer:
- Candidate HTS8 headings reflect public USITC HTS data (non-binding research reference;
  verify formal classification with a licensed US customs broker or CBP CROSS ruling).
- Section 301 rate ladder comes from official USITC Chapter 99 subchapter III REST exports.
- CPSC recall counts come from the official SaferProducts.gov REST Web Service (title keyword match).
- Federal Register import rule changes come from the official Federal Register API.
- Paid weekly 31-SKU full dossiers are intentionally excluded from this public repository.
"""


def load_public_sources(site_dir: Path) -> dict[str, Any]:
    packs_dir = site_dir / "packs"
    index_data = json.loads((packs_dir / "index.json").read_text(encoding="utf-8"))
    latest_week = str(index_data["latest"])
    duty = json.loads((site_dir / "duty-stack.json").read_text(encoding="utf-8"))
    ladder = json.loads((site_dir / "s301-ladder.json").read_text(encoding="utf-8"))
    recalls = json.loads((site_dir / "recalls.json").read_text(encoding="utf-8"))
    rules = json.loads((site_dir / "import-rule-changes.json").read_text(encoding="utf-8"))

    sample_files = sorted(packs_dir.glob("sample-2026-W*.csv"))
    if not sample_files:
        raise FileNotFoundError(f"No sample-2026-W*.csv files found in {packs_dir}")
    latest_sample = packs_dir / f"sample-{latest_week}.csv"
    if not latest_sample.exists():
        latest_sample = sample_files[-1]
    latest_sample_rows = list(csv.DictReader(io.StringIO(latest_sample.read_text(encoding="utf-8"))))

    history_path = packs_dir / "tariff-history.csv"
    history_rows = list(csv.DictReader(io.StringIO(history_path.read_text(encoding="utf-8"))))

    hts_slugs = sorted(
        p.stem for p in (site_dir / "hts").glob("*.html") if p.stem != "index"
    )
    return {
        "index": index_data,
        "latest_week": latest_week,
        "latest_sample_name": latest_sample.name,
        "latest_sample_rows": latest_sample_rows,
        "sample_files": sample_files,
        "history_path": history_path,
        "history_rows": history_rows,
        "duty": duty,
        "ladder": ladder,
        "recalls": recalls,
        "rules": rules,
        "hts_slugs": hts_slugs,
    }


def _md_cell(text: Any) -> str:
    return str(text or "").replace("|", "\\|").replace("\n", " ").strip()


def render_readme(src: dict[str, Any]) -> str:
    latest_week = src["latest_week"]
    gen_date = src["index"].get("generated", "")
    duty = src["duty"]
    ladder = src["ladder"]
    recalls = src["recalls"]
    rules = src["rules"]
    rows = src["latest_sample_rows"]
    weeks = [w["week"] for w in src["index"].get("weeks", [])]

    recall_hits = sorted(
        ((slug, info.get("n", 0)) for slug, info in recalls.get("picks", {}).items() if info.get("n", 0) > 0),
        key=lambda x: (-x[1], x[0]),
    )

    sample_table_lines = [
        "| SKU | Product | Category | Candidate HTS8 | MFN Rate | Est. Total Tariff % | Worst-Case Landed | US Retail | Multiple | CPSC Recalls (365d) | Live Calculator |",
        "| --- | --- | --- | :---: | :---: | :---: | ---: | :---: | ---: | :---: | --- |",
    ]
    for r in rows:
        slug = r.get("id", "")
        calc_url = r.get("hts_teardown_url", "") or (
            f"{SOURCE_BASE}/hts/{slug}" if slug in src["hts_slugs"] else f"{SOURCE_BASE}/landed-cost"
        )
        calc_label = f"[`/hts/{slug}`]({calc_url})" if "/hts/" in calc_url else f"[Calculator]({calc_url})"
        raw_landed = r.get("worst_case_landed_usd", "")
        try:
            landed_fmt = f"{float(raw_landed):.2f}"
        except (TypeError, ValueError):
            landed_fmt = str(raw_landed)
        sample_table_lines.append(
            "| `{id}` | {name} | {cat} | `{hts}` | {mfn} | {tp}% | ${landed} | ${rl}–${rh} | {mult}x | {rec} | {calc} |".format(
                id=_md_cell(slug),
                name=_md_cell(r.get("product_name")),
                cat=_md_cell(r.get("category")),
                hts=_md_cell(r.get("hts_candidate")),
                mfn=_md_cell(r.get("hts_general_rate")),
                tp=_md_cell(r.get("est_us_tariff_pct")),
                landed=_md_cell(landed_fmt),
                rl=_md_cell(r.get("us_retail_low_usd")),
                rh=_md_cell(r.get("us_retail_high_usd")),
                mult=_md_cell(r.get("conservative_retail_multiple")),
                rec=_md_cell(r.get("cpsc_recalls_365d")),
                calc=calc_label,
            )
        )

    recall_lines = [
        "| Product Slug | CPSC Keyword Recall Hits (365d) | Live Dossier |",
        "| --- | ---: | --- |",
    ]
    for slug, cnt in recall_hits:
        url = f"{SOURCE_BASE}/hts/{slug}" if slug in src["hts_slugs"] else f"{SOURCE_BASE}/sourcing-margins"
        label = f"[`/hts/{slug}`]({url})" if slug in src["hts_slugs"] else f"[Margins]({url})"
        recall_lines.append(f"| `{slug}` | {cnt} | {label} |")

    hts_links = "\n".join(
        f"- [`/hts/{slug}`]({SOURCE_BASE}/hts/{slug})" for slug in src["hts_slugs"]
    )

    superseded_lines = []
    for item in duty.get("superseded", []):
        claim = item.get("claim") or item.get("name") or item.get("id") or ""
        verdict = item.get("verdict") or item.get("status") or ""
        why = item.get("why") or ""
        src_url = (item.get("sources") or [""])[0]
        src_part = f" ([source]({src_url}))" if src_url else ""
        superseded_lines.append(
            f"- **{_md_cell(claim)}** — `{_md_cell(verdict)}`. {_md_cell(why)}{src_part}"
        )

    rates_text = ", ".join(f"{r:g}%" for r in ladder.get("additional_rates_seen_pct", []))
    rule_changes_preview = rules.get("changes", [])[:5]
    changes_lines = []
    for ch in rule_changes_preview:
        changes_lines.append(
            f"- **{ch.get('date', '')}** (`{ch.get('document_number', '')}`): [{_md_cell(ch.get('title', ''))}]({ch.get('url', '')})"
        )

    return f"""# US-China HTS Tariff, Section 301 Duty Stack & CPSC Recall Dataset (CC-BY-4.0)

Open, reproducible **China → US landed-cost & regulatory dataset** maintained weekly by **[SourceRadar (`source.agiscorecard.com`)]({SOURCE_BASE})**. Built for Amazon FBA / TikTok Shop importers, supply-chain analysts, and AI research agents verifying **post-IEEPA 2026 US tariff stacks** (HTS base MFN + Section 301 + MPF/HMF, with the `$800` de minimis suspended indefinitely).

- **Latest release**: `{latest_week}` (generated `{gen_date}`) | **Covered weeks**: `{', '.join(weeks)}`
- **License**: [CC BY 4.0](LICENSE) — free to use, chart, and cite with attribution to `SourceRadar (source.agiscorecard.com)`
- **Interactive calculator & live rule tracker**: [`source.agiscorecard.com/landed-cost`]({SOURCE_BASE}/landed-cost) · [`/sourcing-margins`]({SOURCE_BASE}/sourcing-margins) · [`/import-rule-changes`]({SOURCE_BASE}/import-rule-changes) · [`/hts`]({SOURCE_BASE}/hts)
- **Keyless MCP Server (12 tools for Claude/Cursor/Codex)**: [`source.agiscorecard.com/mcp`]({SOURCE_BASE}/mcp)
- **Full weekly 31-SKU Margin Pack (`$29`) / 50-SKU TradeTwin Pack (`$39`)**: [`source.agiscorecard.com/packs`]({SOURCE_BASE}/packs) *(only free public samples & official agency extracts are mirrored here)*

## Files Included

| File | Description | Source & Cadence |
| --- | --- | --- |
| `datasets/{src['latest_sample_name']}` | Latest free 10-SKU sample CSV with 1688 FOB bands, est. US tariff %, worst-case landed cost, retail multiple, candidate HTS8 & CPSC recalls | First-party derived public sample (weekly) |
| `datasets/tariff-history.csv` | Longitudinal tracker (`{len(src['history_rows'])}` SKU-week rows across `{', '.join(weeks)}`) tracking tariff % and landed-cost shifts | First-party weekly archive |
| `datasets/duty-stack.json` | `{len(duty.get('rules', []))}` active China → US duty rules, MPF/HMF fees, and `{len(duty.get('superseded', []))}` superseded pre-2026 claims | Dated official sources (`updated {duty.get('updated', '')}`) |
| `datasets/s301-ladder.json` | `{ladder.get('headings', 0)}` official USITC Chapter 99 subchapter III headings (`{rates_text}` additional duty tiers) | `hts.usitc.gov` REST export (`{ladder.get('generated', '')}`) |
| `datasets/recalls.json` | 365-day CPSC recall keyword hits across `{len(recalls.get('picks', {}))}` product categories (`{len(recall_hits)}` categories with >=1 hit) | `saferproducts.gov` REST API (`{recalls.get('generated', '')}`) |
| `datasets/import-rule-changes.json` | `{rules.get('count', 0)}` recent Federal Register documents affecting general US import rules | Federal Register API (`{rules.get('generated', '')}`) |
| `templates/google-sheets/hts-section-301-ai-audit-3000.csv` | Formula-injection-safe **Google Sheets `Fill with Gemini` & `=AI()` 3,000-SKU bulk tariff triage CSV** (`=AI(G2)` populates up to 3,000 rows per request with clickable cell-level web source citations) | First-party workflow template |
| `datapackage.json` | Frictionless Open Data Package metadata with SHA-256 checksums | Auto-generated |

## Bulk 3,000-SKU Audit in Google Sheets (`=AI()` + Web Citations)

1. Import [`templates/google-sheets/hts-section-301-ai-audit-3000.csv`](./templates/google-sheets/hts-section-301-ai-audit-3000.csv) (or download [`/packs/sample-sheets-ai-3000-hts-triage.csv`]({SOURCE_BASE}/packs/sample-sheets-ai-3000-hts-triage.csv)) into Google Sheets.
2. In Column `H2`, enter `=AI(G2)` and drag/fill across your PO sheet (Google Sheets `Fill with Gemini` processes up to **3,000 cells per request** with clickable cell-level web citations on Google AI Pro/Ultra & Workspace Business/Enterprise Standard/Plus).
3. Need all 31 verified USITC HTS8 + Section 301 + CPSC recall CSV/JSON benchmarks (`$29`) or a 50-SKU custom catalog compiler (`$39`)? Unlock instantly at [`{SOURCE_BASE}/packs`]({SOURCE_BASE}/packs).

## Latest Free 10-SKU Snapshot (`{latest_week}`)

{chr(10).join(sample_table_lines)}

## Post-IEEPA Superseded Figures (Do Not Use in 2026 Margin Models)

{chr(10).join(superseded_lines)}

## 365-Day CPSC Recall Keyword Hits (`recalls.json`, window since `{recalls.get('since', '')}`)

{chr(10).join(recall_lines)}

> Official CPSC keyword matches flag category risk (`{recalls.get('window_days', 365)}d` window) — a hit means the product keyword appeared in a recall title, not that a specific supplier or SKU is recalled.

## Recent Federal Register US Import Rule Changes (Latest 5 of `{rules.get('count', 0)}`)

{chr(10).join(changes_lines)}

Full list: `datasets/import-rule-changes.json` and [`source.agiscorecard.com/import-rule-changes`]({SOURCE_BASE}/import-rule-changes).

## Live Category HTS8 & Section 301 Tear-Down Calculators (`{len(src['hts_slugs'])}` pages)

{hts_links}

## Citation

```bibtex
@dataset{{sourceradar_us_china_hts_301_{latest_week.replace('-', '_')},
  author = {{SourceRadar}},
  title = {{US-China HTS Tariff, Section 301 Duty Stack and CPSC Recall Dataset ({latest_week})}},
  year = {{2026}},
  url = {{{REPO_URL}}},
  note = {{Canonical interactive calculators at {SOURCE_BASE}/hts — CC-BY-4.0}}
}}
```

## Disclaimer

This dataset provides non-binding research references derived from public USITC, CBP, USTR, CPSC, and Federal Register records plus SourceRadar public sample rows. Confirm formal 10-digit HTSUS classification, Section 301 list exclusions, and product-safety compliance with a licensed US customs broker before shipping commercial cargo.
"""


def export_dataset(site_dir: Path, out_dir: Path) -> dict[str, Any]:
    src = load_public_sources(site_dir)
    datasets_dir = out_dir / "datasets"
    datasets_dir.mkdir(parents=True, exist_ok=True)

    written: list[dict[str, Any]] = []

    def write_bytes(rel_path: str, content: bytes, fmt: str, desc: str) -> None:
        dest = out_dir / rel_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
        written.append(
            {
                "name": Path(rel_path).stem.lower().replace(".", "-"),
                "path": rel_path,
                "format": fmt,
                "description": desc,
                "bytes": len(content),
                "sha256": sha256_bytes(content),
            }
        )

    for sf in src["sample_files"]:
        clean_csv = sanitize_csv_text(sf.read_text(encoding="utf-8"))
        assert not HTS_10_DIGIT_RE.search(clean_csv), f"Unexpected 10-digit HTS in {sf.name}"
        write_bytes(
            f"datasets/{sf.name}",
            clean_csv.encode("utf-8"),
            "csv",
            f"Free 10-SKU public sample ({sf.stem}) with 1688 FOB bands, landed cost, candidate HTS8 & CPSC recalls",
        )

    clean_hist = sanitize_csv_text(src["history_path"].read_text(encoding="utf-8"))
    assert not HTS_10_DIGIT_RE.search(clean_hist), "Unexpected 10-digit HTS in tariff-history.csv"
    write_bytes(
        "datasets/tariff-history.csv",
        clean_hist.encode("utf-8"),
        "csv",
        "Longitudinal weekly tariff & landed-cost tracker across all public categories",
    )

    for fname, desc in (
        ("duty-stack.json", "Post-IEEPA China->US duty stack rules, MPF/HMF fees, and superseded claims"),
        ("s301-ladder.json", "Official USITC Chapter 99 subchapter III Section 301 heading rate ladder"),
        ("recalls.json", "365-day official CPSC recall keyword hits by product category"),
        ("import-rule-changes.json", "Federal Register general US import rule changes (last 120 days)"),
    ):
        raw = (site_dir / fname).read_bytes()
        # Validate JSON integrity
        json.loads(raw.decode("utf-8"))
        write_bytes(f"datasets/{fname}", raw, "json", desc)

    sheets_tpl_src = site_dir / "packs" / "sample-sheets-ai-3000-hts-triage.csv"
    if sheets_tpl_src.exists():
        clean_sheets_tpl = sanitize_csv_text(sheets_tpl_src.read_text(encoding="utf-8"))
        assert not HTS_10_DIGIT_RE.search(clean_sheets_tpl), "Unexpected 10-digit HTS in Sheets =AI() template"
        write_bytes(
            "templates/google-sheets/hts-section-301-ai-audit-3000.csv",
            clean_sheets_tpl.encode("utf-8"),
            "csv",
            "Formula-injection-safe Google Sheets =AI() 3,000-SKU China->US HTS8, Section 301 & CPSC recall triage CSV template with cell-level web citation prompts",
        )

    datapackage = {
        "profile": "data-package",
        "name": "us-china-hts-section-301-dataset",
        "title": "US-China HTS Tariff, Section 301 Duty Stack & CPSC Recall Dataset",
        "version": src["latest_week"],
        "generated": src["index"].get("generated", ""),
        "homepage": f"{SOURCE_BASE}/packs",
        "repository": REPO_URL,
        "licenses": [
            {
                "name": "CC-BY-4.0",
                "title": "Creative Commons Attribution 4.0 International",
                "path": "https://creativecommons.org/licenses/by/4.0/",
            }
        ],
        "sources": [
            {"title": "SourceRadar (source.agiscorecard.com)", "path": SOURCE_BASE},
            {"title": "USITC Harmonized Tariff Schedule REST API", "path": "https://hts.usitc.gov/"},
            {"title": "CPSC SaferProducts.gov Recall REST API", "path": "https://www.saferproducts.gov/RestWebServices/Recall"},
            {"title": "Federal Register API", "path": "https://www.federalregister.gov/"},
        ],
        "resources": written,
    }
    (out_dir / "datapackage.json").write_text(
        json.dumps(datapackage, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (out_dir / "LICENSE").write_text(build_license_text(), encoding="utf-8")
    readme_text = render_readme(src)
    assert not HTS_10_DIGIT_RE.search(readme_text), "Unexpected 10-digit HTS in README.md"
    (out_dir / "README.md").write_text(readme_text, encoding="utf-8")
    return {"ok": True, "latest_week": src["latest_week"], "files": len(written) + 3, "history_rows": len(src["history_rows"]), "hts_links": len(src["hts_slugs"])}


def selftest() -> int:
    assert sanitize_csv_cell("=SUM(A1)") == "'=SUM(A1)"
    assert sanitize_csv_cell("-12.5") == "-12.5"
    assert sanitize_csv_cell("-cmd") == "'-cmd"
    assert sanitize_csv_cell("+1+1") == "'+1+1"
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "ds"
        res = export_dataset(SITE_DIR, out)
        assert res["ok"] and res["files"] >= 10
        assert (out / "README.md").exists()
        assert (out / "datapackage.json").exists()
        assert (out / "LICENSE").exists()
        assert not (out / "datasets" / "2026-W52.json").exists(), "Paid dossier leaked!"
        assert not (out / "datasets" / "2026-W51.json").exists(), "Paid dossier leaked!"
        dp = json.loads((out / "datapackage.json").read_text(encoding="utf-8"))
        assert len(dp["resources"]) >= 7
        readme = (out / "README.md").read_text(encoding="utf-8")
        assert f"{SOURCE_BASE}/hts/led-mask" in readme
        assert f"{SOURCE_BASE}/packs" in readme
    print(f"ok: export_dr96_dataset selftest passed ({res})")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if args.out is None:
        ap.error("--out is required unless --selftest is passed")
    res = export_dataset(SITE_DIR, args.out)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
