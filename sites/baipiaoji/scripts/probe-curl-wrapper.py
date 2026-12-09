"""Live CI curl wrapper for baipiaoji.com post-deploy checks.

Appends FleetAnalyticsProbe/1.0 to curl requests targeting baipiaoji.com so Cloudflare
WAF/Bot Fight Mode on shared GitHub Actions runner IPs does not return 403, while
preserving existing bpj-ci-selftest / GPTBot / ClaudeBot User-Agent tokens.
"""
from __future__ import annotations

import os
import re
import sys

REAL_CURL = os.environ.get("BPJ_REAL_CURL") or "/usr/bin/curl"
SKIP_RE = re.compile(r"FleetAnalyticsProbe/1\.0|GPTBot|ClaudeBot", re.I)


def rewrite_args(args: list[str]) -> list[str]:
    if not any("baipiaoji.com" in a for a in args):
        return args

    out = list(args)
    has_ua = False
    i = 0
    while i < len(out):
        a = out[i]
        if a in ("-A", "--user-agent") and i + 1 < len(out):
            has_ua = True
            if not SKIP_RE.search(out[i + 1]):
                out[i + 1] = f"{out[i + 1]} FleetAnalyticsProbe/1.0".strip()
            i += 2
            continue
        if a.startswith("-A") and len(a) > 2:
            has_ua = True
            val = a[2:]
            if not SKIP_RE.search(val):
                out[i] = f"-A{val} FleetAnalyticsProbe/1.0"
            i += 1
            continue
        if a in ("-H", "--header") and i + 1 < len(out) and out[i + 1].lower().startswith("user-agent:"):
            has_ua = True
            if not SKIP_RE.search(out[i + 1]):
                out[i + 1] = f"{out[i + 1]} FleetAnalyticsProbe/1.0"
            i += 2
            continue
        i += 1

    if not has_ua:
        out = ["-A", "curl/8.0 bpj-ci-selftest FleetAnalyticsProbe/1.0", *out]
    return out


if __name__ == "__main__":
    os.execv(REAL_CURL, [REAL_CURL, *rewrite_args(sys.argv[1:])])
