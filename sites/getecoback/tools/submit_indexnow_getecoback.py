#!/usr/bin/env python3
"""
IndexNow batch submission helper for getecoback.com (Bing & Ecosia).

Reads the live IndexNow key file under site/<key>.txt and submits the 15 newly generated
long-tail 2027 URLs (or any URLs listed in data/longtail_2027_urls.json).

Usage:
  python3 tools/submit_indexnow_getecoback.py --dry-run
  python3 tools/submit_indexnow_getecoback.py --submit
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
HOST = "getecoback.com"
KEY = "dc2860e32f47689a11c7bc07a21f6ffb"
KEY_FILE = SITE / f"{KEY}.txt"
URLS_FILE = ROOT / "data" / "longtail_2027_urls.json"


def main() -> int:
    parser = argparse.ArgumentParser(description="Submit getecoback.com long-tail URLs to IndexNow")
    parser.add_argument("--dry-run", action="store_true", help="Verify key & print IndexNow JSON payload without POST")
    parser.add_argument("--submit", action="store_true", help="POST payload to https://api.indexnow.org/IndexNow")
    args = parser.parse_args()

    if not KEY_FILE.is_file():
        print(f"ERROR: Key file missing: {KEY_FILE}", file=sys.stderr)
        return 1
    file_key = KEY_FILE.read_text(encoding="utf-8").strip()
    if file_key != KEY:
        print(f"ERROR: Key mismatch in {KEY_FILE}: got '{file_key}'", file=sys.stderr)
        return 1

    if not URLS_FILE.is_file():
        print(f"ERROR: URL manifest missing: {URLS_FILE}", file=sys.stderr)
        return 1
    urls = json.loads(URLS_FILE.read_text(encoding="utf-8"))
    if not isinstance(urls, list) or not urls:
        print("ERROR: Empty URL list", file=sys.stderr)
        return 1

    # Verify each HTML file exists locally
    missing = []
    for u in urls:
        rel = u.replace(f"https://{HOST}/", "")
        if not (SITE / rel).is_file():
            missing.append(rel)
    if missing:
        print(f"ERROR: Missing local HTML files for URLs: {missing}", file=sys.stderr)
        return 1

    payload = {
        "host": HOST,
        "key": KEY,
        "keyLocation": f"https://{HOST}/{KEY}.txt",
        "urlList": urls,
    }

    print(f"=== INDEXNOW KEY VERIFIED: {KEY_FILE.name} ({len(urls)} URLs) ===")
    print(json.dumps(payload, indent=2, ensure_ascii=False))

    if args.submit and not args.dry_run:
        req = urllib.request.Request(
            "https://api.indexnow.org/IndexNow",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                print(f"\nLIVE INDEXNOW POST -> HTTP {resp.status} (Bing & Ecosia notified)")
                return 0 if resp.status in (200, 202) else 1
        except urllib.error.HTTPError as e:
            print(f"\nLIVE INDEXNOW POST -> HTTP {e.code}: {e.read().decode('utf-8', 'ignore')[:300]}", file=sys.stderr)
            return 1
        except Exception as e:
            print(f"\nLIVE INDEXNOW POST FAILED: {e}", file=sys.stderr)
            return 1

    print("\nMODE: --dry-run (no HTTP POST sent)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
