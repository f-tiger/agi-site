#!/usr/bin/env python3
"""Idempotent takedown guard for retired self-hosted CBAM / EUDR / Chinese industrial pages.

All self-hosted CBAM, EUDR and /agents/compliance pages on getecoback.com have been
permanently removed (HTTP 410 Gone at the Worker edge, zero Set-Cookie) so household
climate & energy-saving SEO authority is never diluted by industrial customs pages.
The cross-domain Plan C Art. 41 DealerSupplierCheckBanner -> siteready.agiscorecard.com
remains 100% preserved.
"""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"

RETIRED_FILES = (
    "agents/compliance.html",
    "agents/compliance.md",
    "en/agents/compliance.html",
    "en/agents/compliance.md",
    "en/agents/cbam-supplier-data.html",
    "en/agents/cbam-supplier-data.md",
    "en/agents/eudr-geolocation-evidence.html",
    "en/agents/eudr-geolocation-evidence.md",
    "zh/agents/cbam-supplier-data.html",
    "zh/agents/cbam-supplier-data.md",
    "zh/agents/eudr-geolocation-evidence.html",
    "zh/agents/eudr-geolocation-evidence.md",
    "downloads/cbam-supplier-request-en.txt",
    "downloads/cbam-supplier-request-zh.txt",
    "css/eu-evidence.css",
    "js/eu-evidence.js",
)

RETIRED_DIRS = (
    SITE / "zh",
    SITE / "en" / "agents",
    ROOT / "data" / "eu-evidence",
)


def strip_retired_links(path: Path) -> bool:
    if not path.is_file():
        return False
    original = path.read_text(encoding="utf-8")
    cleaned = re.sub(r"\n?<!--eco-evidence:start-->.*?<!--eco-evidence:end-->", "", original, flags=re.S)
    cleaned = re.sub(
        r'<a\b[^>]*href=["\'](?:/en|/zh)?/agents/(?:compliance|cbam-supplier-data|eudr-geolocation-evidence)\.html["\'][^>]*>.*?</a>',
        "",
        cleaned,
        flags=re.S | re.I,
    )
    if cleaned != original:
        path.write_text(cleaned, encoding="utf-8")
        return True
    return False


def main() -> None:
    removed = 0
    for rel in RETIRED_FILES:
        target = SITE / rel
        if target.exists():
            target.unlink()
            removed += 1
    for d in RETIRED_DIRS:
        if d.exists():
            shutil.rmtree(d)
            removed += 1
    downloads_dir = SITE / "downloads"
    if downloads_dir.is_dir() and not any(downloads_dir.iterdir()):
        downloads_dir.rmdir()

    for html_path in (SITE / "tools.html", SITE / "index.html", SITE / "en" / "index.html"):
        strip_retired_links(html_path)

    print(f"build_eu_evidence takedown guard OK (removed={removed})")


if __name__ == "__main__":
    main()
