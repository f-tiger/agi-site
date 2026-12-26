"""Shared pure-stdlib helpers, opaque-box validators, and isolated fixtures for F21 E2E tests.

Design invariants:
- Pure Python 3.12 standard library only (zero pytest/pyyaml/jsonschema/requests/bs4/lxml).
- Zero mutations to any live repository file (agi-site or any sibling repo).
- Zero outbound network requests (offline CLIs, --dry-run, stdio JSON-RPC, local file inspection).
- Missing M1-M4 implementation artifacts produce crisp AssertionErrors (never unhandled exceptions).
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import importlib.util
import inspect
import io
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Repository Path Anchors
# ---------------------------------------------------------------------------
AGI_SITE = Path(__file__).resolve().parents[2]
F_TIGER_ROOT = AGI_SITE.parent
SITEREADY_CLOUD = F_TIGER_ROOT / "siteready-cloud-private"
SITEREADY_AI = F_TIGER_ROOT / "siteready-ai"
AGISCORECARD_MCP = F_TIGER_ROOT / "agiscorecard-mcp"
GETECOBACK_MCP = F_TIGER_ROOT / "getecoback-mcp"
VERIFIED_AI_FREE_TIERS = F_TIGER_ROOT / "verified-ai-free-tiers"
SHOPIFY_WOO_DPP = F_TIGER_ROOT / "shopify-woocommerce-eu-battery-dpp"
EVOLUTIONARY_FURNACE = F_TIGER_ROOT / "evolutionary-furnace"

ALL_SIBLING_REPOS: tuple[Path, ...] = (
    SITEREADY_CLOUD,
    SITEREADY_AI,
    AGISCORECARD_MCP,
    GETECOBACK_MCP,
    VERIFIED_AI_FREE_TIERS,
    SHOPIFY_WOO_DPP,
    EVOLUTIONARY_FURNACE,
)

# ---------------------------------------------------------------------------
# Authoritative Constants from PROJECT.md (v2) & Constitution
# ---------------------------------------------------------------------------
OPS_ENGINE_IDS: tuple[str, ...] = (
    "ENG_01_SEARCH_GEO_DIET",
    "ENG_02_PROTOCOL_AGENT_DIST",
    "ENG_03_WORKFLOW_TEMPLATES",
    "ENG_04_OSS_LEADERBOARDS",
    "ENG_05_VIRAL_ARTIFACTS_BC",
    "ENG_06_ATOMIZER_SHIP_LOUDLY",
    "ENG_07_AI_VIDEO_SPOKE",
    "ENG_08_COMPETITOR_VACUUM",
    "ENG_09_MONETIZATION_LIFECYCLE",
    "ENG_10_EXPERIMENTS_GOVERNANCE",
)

ACTIVE_6_HOSTS: tuple[str, ...] = (
    "siteready.agiscorecard.com",
    "agiscorecard.com",
    "getecoback.com",
    "thedollscout.com",
    "source.agiscorecard.com",
    "baipiaoji.com",
)

EXPECTED_INDEXNOW_KEYS: dict[str, str] = {
    "siteready.agiscorecard.com": "e8a4f92c1b7d4e6a9c3f0b2d5e7a8c1f",
    "agiscorecard.com": "16507d8e1997c4be371f5fbaf7ac1985",
    "getecoback.com": "dc2860e32f47689a11c7bc07a21f6ffb",
    "thedollscout.com": "0252657e77641154c50b39045dc829f8",
    "source.agiscorecard.com": "16507d8e1997c4be371f5fbaf7ac1985",
    "baipiaoji.com": "eff219820305c3a59bff78b81c57ffe9",
}

FROZEN_SUBSITE_PREFIXES: tuple[str, ...] = (
    "sites/web3-studio/",
    "sites/venture-lab/",
    "sites/after35/",
    "sites/learn/",
    "sites/fanzha/",
    "sites/firstjob/",
    "sites/codeword/",
    "sites/powerbill/",
    "sites/goldrush/",
    "sites/gridlings/",
    "sites/gamesledger/",
    "sites/localebatch/",
    "sites/agent-delivery-lab/",
)

FROZEN_SUBSITE_HOSTS: tuple[str, ...] = (
    "play.agiscorecard.com",
    "goldrush.agiscorecard.com",
    "35.agiscorecard.com",
    "learn.agiscorecard.com",
    "fanzha.agiscorecard.com",
    "firstjob.agiscorecard.com",
    "codeword.agiscorecard.com",
    "powerbill.agiscorecard.com",
    "verify.agiscorecard.com",
    "web3-studio",
)

PINNED_ANALYTICS_HASH = "6160451f437b"
STATIC_ANALYTICS_FILES: tuple[str, ...] = (
    "consent.mjs",
    "collector.mjs",
    "consent.css",
    "frame.html",
    "frame-loader.mjs",
    "business.mjs",
    "legacy.mjs",
    "campaign.mjs",
    "engagement.mjs",
)

IND_XAI_IDS: tuple[str, ...] = tuple(f"IND-XAI-00{i}" for i in range(1, 7))

GRADE_RANK: dict[str, int] = {
    "VETO": 0,
    "F": 1,
    "D-": 2,
    "D": 3,
    "D+": 4,
    "C-": 5,
    "C": 6,
    "C+": 7,
    "B-": 8,
    "B": 9,
    "B+": 10,
    "A-": 11,
    "A": 12,
    "A+": 13,
}

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("creem_live_key", re.compile(r"\bcreem_live_[A-Za-z0-9_-]{8,}")),
    ("creem_test_key", re.compile(r"\bcreem_test_[A-Za-z0-9_-]{8,}")),
    ("resend_api_key", re.compile(r"\bre_[A-Za-z0-9_]{16,}")),
    ("github_pat", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{16,}")),
    ("stripe_live_key", re.compile(r"\bsk_live_[A-Za-z0-9]{16,}")),
    ("openai_api_key", re.compile(r"\bsk-proj-[A-Za-z0-9_-]{16,}")),
    (
        "real_slack_webhook",
        re.compile(
            r"https://hooks\.slack\.com/services/T[A-Z0-9]{8,}/B[A-Z0-9]{8,}/[A-Za-z0-9]{20,}"
        ),
    ),
    (
        "discord_webhook",
        re.compile(
            r"https://(?:canary\.|ptb\.)?discord(?:app)?\.com/api/webhooks/\d+/[A-Za-z0-9_-]{20,}"
        ),
    ),
    (
        "telegram_bot_token",
        re.compile(
            r"https://api\.telegram\.org/bot\d+:[A-Za-z0-9_-]{20,}"
        ),
    ),
    (
        "telegram_bot_token_bare",
        re.compile(r"\b\d{8,12}:AA[A-Za-z0-9_-]{30,40}\b"),
    ),
    ("private_key_block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    (
        "hardcoded_bearer",
        re.compile(r"Bearer\s+(?!\{\{|\$|YOUR_|REPLACE|<)[A-Za-z0-9._-]{24,}"),
    ),
)

PII_EMAIL_PAT = re.compile(
    r"[a-zA-Z0-9._%+-]+@"
    r"(?!(?:mail\.grokbot\.com|thereisnomoat\.fyi|546899\.xyz|agent\.qq\.com|"
    r"example\.com|example\.org|example\.net|siteready\.ai|agiscorecard\.com|"
    r"getecoback\.com|baipiaoji\.com|thedollscout\.com|users\.noreply\.github\.com|"
    r"placeholder\.invalid)(?![A-Za-z0-9.-]))"
    r"[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    re.I,
)

AFFILIATE_LINK_PAT = re.compile(
    r"(?:amazon\.de|amazon\.com|amzn\.to|tag=getecoback|data-affiliate)", re.I
)

NEGATIVE_ICP_GIANTS_SAMPLE: tuple[str, ...] = (
    "ecoflow",
    "anker",
    "sigenergy",
    "思格",
    "bluetti",
    "catl",
    "tesla",
    "byd",
    "huawei",
    "bosch-ebike",
)


# ---------------------------------------------------------------------------
# Subprocess & Dynamic Import Helpers (Fail Cleanly, Never Error Unhandled)
# ---------------------------------------------------------------------------
def grade_at_most(actual: str, cap: str) -> bool:
    """Return True iff normalized letter grade `actual` is <= `cap`."""
    a = str(actual or "").strip().upper()
    c = str(cap or "").strip().upper()
    if a not in GRADE_RANK or c not in GRADE_RANK:
        return False
    return GRADE_RANK[a] <= GRADE_RANK[c]


def require_file(path: Path, tc: unittest.TestCase, *, feature: str, desc: str = "") -> Path:
    """Assert a file exists with an actionable AssertionError instead of FileNotFoundError."""
    if not path.is_file():
        detail = f" ({desc})" if desc else ""
        tc.fail(f"[{feature}] Required file missing{detail}: {path}")
    return path


def require_dir(path: Path, tc: unittest.TestCase, *, feature: str, desc: str = "") -> Path:
    """Assert a directory exists with an actionable AssertionError."""
    if not path.is_dir():
        detail = f" ({desc})" if desc else ""
        tc.fail(f"[{feature}] Required directory missing{detail}: {path}")
    return path


def read_text_required(path: Path, tc: unittest.TestCase, *, feature: str, desc: str = "") -> str:
    require_file(path, tc, feature=feature, desc=desc)
    return path.read_text(encoding="utf-8")


def read_json_required(path: Path, tc: unittest.TestCase, *, feature: str, desc: str = "") -> Any:
    raw = read_text_required(path, tc, feature=feature, desc=desc)
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        tc.fail(f"[{feature}] Invalid JSON in {path}: {exc}")


def find_nested_key(obj: Any, target_key: str) -> tuple[bool, Any]:
    """Recursively locate `target_key` inside nested dicts (breadth-first preference for top-level)."""
    if isinstance(obj, dict):
        if target_key in obj:
            return True, obj[target_key]
        for val in obj.values():
            found, res = find_nested_key(val, target_key)
            if found:
                return True, res
    elif isinstance(obj, list):
        for item in obj:
            found, res = find_nested_key(item, target_key)
            if found:
                return True, res
    return False, None


def find_nested_numeric(obj: Any, *candidate_keys: str) -> float | None:
    """Return first numeric value matching any of `candidate_keys` anywhere in nested JSON."""
    for key in candidate_keys:
        found, val = find_nested_key(obj, key)
        if found and isinstance(val, (int, float)) and not isinstance(val, bool):
            return float(val)
    return None


def run_cmd(
    argv: list[str],
    *,
    cwd: Path = AGI_SITE,
    input_text: str | None = None,
    env_overrides: dict[str, str] | None = None,
    timeout: int = 30,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    if env_overrides:
        env.update(env_overrides)
    return subprocess.run(
        argv,
        cwd=str(cwd),
        input=input_text,
        capture_output=True,
        text=True,
        env=env,
        timeout=timeout,
        check=False,
    )


def run_python_script(
    script_path: Path,
    args: list[str],
    *,
    tc: unittest.TestCase,
    feature: str,
    cwd: Path = AGI_SITE,
    env_overrides: dict[str, str] | None = None,
    timeout: int = 30,
    expect_zero: bool = True,
) -> subprocess.CompletedProcess[str]:
    require_file(script_path, tc, feature=feature, desc="CLI script")
    proc = run_cmd(
        [sys.executable, str(script_path), *args],
        cwd=cwd,
        env_overrides=env_overrides,
        timeout=timeout,
    )
    if expect_zero and proc.returncode != 0:
        tc.fail(
            f"[{feature}] CLI failed (rc={proc.returncode}): {script_path.name} {' '.join(args)}\n"
            f"STDOUT:\n{proc.stdout[-1200:]}\nSTDERR:\n{proc.stderr[-1200:]}"
        )
    return proc


def parse_json_stdout(
    proc: subprocess.CompletedProcess[str], tc: unittest.TestCase, *, feature: str, context: str = ""
) -> Any:
    raw = (proc.stdout or "").strip()
    if not raw:
        tc.fail(
            f"[{feature}] Expected JSON on stdout ({context}), got empty stdout. "
            f"STDERR:\n{(proc.stderr or '')[-800:]}"
        )
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Handle scripts that emit a human preamble followed by a JSON object/array
        idx_obj = raw.find("{")
        idx_arr = raw.find("[")
        candidates = [i for i in (idx_obj, idx_arr) if i >= 0]
        if candidates:
            start = min(candidates)
            try:
                return json.loads(raw[start:])
            except json.JSONDecodeError:
                pass
        tc.fail(
            f"[{feature}] Could not parse JSON from stdout ({context}).\n"
            f"STDOUT:\n{raw[-1200:]}\nSTDERR:\n{(proc.stderr or '')[-600:]}"
        )


def import_module_safe(
    module_path: Path, tc: unittest.TestCase, *, feature: str, extra_sys_paths: tuple[Path, ...] = ()
) -> Any:
    """Import a Python file cleanly by path; fail with AssertionError if missing or unimportable."""
    require_file(module_path, tc, feature=feature, desc="Python module")
    fleet_dir = str(AGI_SITE / "tools" / "fleet")
    analytics_dir = str(AGI_SITE / "tools" / "fleet-analytics")
    for p in (fleet_dir, analytics_dir, *(str(x) for x in extra_sys_paths)):
        if p not in sys.path:
            sys.path.insert(0, p)
    mod_name = f"_e2e_dyn_{module_path.stem}_{abs(hash(str(module_path))) % 100000}"
    spec = importlib.util.spec_from_file_location(mod_name, str(module_path))
    if spec is None or spec.loader is None:
        tc.fail(f"[{feature}] Failed to build import spec for {module_path}")
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as exc:  # pragma: no cover - diagnostic boundary
        tc.fail(f"[{feature}] Importing {module_path.name} raised {type(exc).__name__}: {exc}")
    return mod


def run_stdio_mcp_rpc(
    argv: list[str],
    messages: list[dict[str, Any]],
    *,
    cwd: Path,
    tc: unittest.TestCase,
    feature: str,
    timeout: int = 15,
) -> dict[Any, dict[str, Any]]:
    """Run newline-delimited JSON-RPC messages against a zero-dep stdio MCP server offline."""
    payload = "\n".join(json.dumps(m) for m in messages) + "\n"
    proc = run_cmd(argv, cwd=cwd, input_text=payload, timeout=timeout)
    responses: dict[Any, dict[str, Any]] = {}
    for line in (proc.stdout or "").splitlines():
        s = line.strip()
        if not s or not s.startswith("{"):
            continue
        try:
            obj = json.loads(s)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and "id" in obj:
            responses[obj["id"]] = obj
    if not responses:
        tc.fail(
            f"[{feature}] No JSON-RPC responses from {' '.join(argv)} (rc={proc.returncode}).\n"
            f"STDOUT:\n{proc.stdout[-800:]}\nSTDERR:\n{proc.stderr[-800:]}"
        )
    return responses


# ---------------------------------------------------------------------------
# Pure-Stdlib Code, HTML, YAML, SVG, XML, n8n, A2A, Secret Parsers
# ---------------------------------------------------------------------------
_JS_REGEX_PREFIX_CHARS = frozenset("(=:,[!&|?{;~*%^")
_JS_REGEX_PREFIX_KEYWORDS = frozenset(
    {
        "return",
        "case",
        "throw",
        "in",
        "of",
        "typeof",
        "void",
        "delete",
        "new",
        "yield",
        "await",
        "else",
        "do",
        "default",
    }
)
_JS_SINGLE_QUOTE_PREFIX_KEYWORDS = _JS_REGEX_PREFIX_KEYWORDS | frozenset(
    {"from", "import", "export"}
)
_ROUTE_GLOB_PREFIX_RE = re.compile(r"(?:^|[\s>(\[,:])(?:/[A-Za-z0-9_-]+)+\Z")


def _tail_non_ws(out: list[str], limit: int = 32) -> str:
    """Return up to `limit` verbatim chars ending at the last non-whitespace char in `out`."""
    buf: list[str] = []
    skipping_ws = True
    for chunk in reversed(out):
        for ch in reversed(chunk):
            if skipping_ws:
                if ch.isspace():
                    continue
                skipping_ws = False
            buf.append(ch)
            if len(buf) >= limit:
                return "".join(reversed(buf))
    return "".join(reversed(buf))


def _can_precede_js_regex(out: list[str]) -> bool:
    """Return True if the last significant token in `out` allows a JS/TS regex literal on `/`."""
    tail = _tail_non_ws(out)
    if not tail:
        return True
    last = tail[-1]
    if last in _JS_REGEX_PREFIX_CHARS:
        return True
    if last in ("+", "-"):
        # Unary/binary + or -, never postfix ++ or --
        return not (len(tail) >= 2 and tail[-2] == last)
    if last == ">":
        # Arrow `=>` only; never bare `>` (nor JSX `</` where last == `<` or `}`)
        return len(tail) >= 2 and tail[-2] == "="
    if last.isalnum() or last in ("_", "$"):
        m = re.search(r"[A-Za-z0-9_$]+$", tail)
        if not m:
            return False
        if m.start() > 0 and tail[m.start() - 1] == ".":
            return False
        return m.group(0) in _JS_REGEX_PREFIX_KEYWORDS
    return False


def _scan_js_regex_literal(src: str, start: int) -> int | None:
    """Scan a single-line JS/TS regex literal starting at `src[start] == '/'`.

    Returns exclusive end index (including trailing `[a-zA-Z]` flags) or `None` if a
    newline or EOF is reached before closing `/` outside `[...]`, ensuring division
    or JSX can never desync across lines.
    """
    n = len(src)
    j = start + 1
    if j >= n or src[j] in ("/", "*", "\n", "\r"):
        return None
    in_class = False
    while j < n:
        c = src[j]
        if c in ("\n", "\r"):
            return None
        if c == "\\":
            if j + 1 >= n or src[j + 1] in ("\n", "\r"):
                return None
            j += 2
            continue
        if in_class:
            if c == "]":
                in_class = False
            j += 1
            continue
        if c == "[":
            in_class = True
            j += 1
            continue
        if c == "/":
            j += 1
            while j < n and src[j].isascii() and src[j].isalpha():
                j += 1
            return j
        j += 1
    return None


def _is_single_quote_opener(src: str, idx: int) -> bool:
    """Return True if `src[idx] == "'"` opens a JS string rather than an English JSX contraction."""
    if idx == 0:
        return True
    prev = src[idx - 1]
    if not (prev.isalnum() or prev == "_"):
        return True
    # Allow minified/no-space JS keywords before `'` (e.g. `return'//fonts.googleapis.com/css2';`)
    k = idx - 1
    while k >= 0 and (src[k].isalnum() or src[k] in ("_", "$")):
        k -= 1
    if k >= 0 and src[k] == ".":
        return False
    return src[k + 1 : idx] in _JS_SINGLE_QUOTE_PREFIX_KEYWORDS


def strip_js_ts_comments(src: str) -> str:
    """Strip /* ... */ and // ... comments outside strings, regex literals & nested templates.

    Pure-stdlib character scanner supporting single/double-quoted strings (with `\\`
    escapes, keyword-safe & contraction-safe `'`), single-line JS/TS regex literals
    (`/pattern/flags` with `[...]` char classes and newline bailout), and arbitrarily
    nested backtick template literals (`` `...${...`...`...}...` ``).
    """
    out: list[str] = []
    n = len(src)
    i = 0
    quote: str | None = None
    in_template = False
    tpl_braces: list[int] = []
    while i < n:
        ch = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if quote is not None:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(nxt)
                i += 2
                continue
            if ch == quote or ch == "\n":
                # Single/double-quoted JS/TS strings cannot span unescaped newlines
                quote = None
            i += 1
            continue
        if in_template:
            if ch == "\\" and i + 1 < n:
                out.append(ch)
                out.append(nxt)
                i += 2
                continue
            if ch == "`":
                out.append(ch)
                in_template = False
                i += 1
                continue
            if ch == "$" and nxt == "{":
                out.append("${")
                tpl_braces.append(0)
                in_template = False
                i += 2
                continue
            out.append(ch)
            i += 1
            continue
        if ch == "/" and nxt == "/":
            prefix = src[max(0, i - 6) : i].lower()
            if not (prefix.endswith("http:") or prefix.endswith("https:")):
                i += 2
                while i < n and src[i] != "\n":
                    i += 1
                continue
        if ch == "/" and nxt == "*":
            is_jsx_route_glob = (
                src[i + 2 : i + 4] == "</"
                or bool(_ROUTE_GLOB_PREFIX_RE.search(src[max(0, i - 64) : i]))
            )
            if not is_jsx_route_glob:
                end = src.find("*/", i + 2)
                if end != -1:
                    out.append("\n" * src.count("\n", i + 2, end))
                    i = end + 2
                    continue
        if ch == "/" and not (i > 0 and src[i - 1] == "<") and _can_precede_js_regex(out):
            regex_end = _scan_js_regex_literal(src, i)
            if regex_end is not None:
                out.append(src[i:regex_end])
                i = regex_end
                continue
        if ch == "`":
            in_template = True
            out.append(ch)
            i += 1
            continue
        if ch == '"' or (ch == "'" and _is_single_quote_opener(src, i)):
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == "{" and tpl_braces:
            tpl_braces[-1] += 1
        elif ch == "}" and tpl_braces:
            if tpl_braces[-1] == 0:
                tpl_braces.pop()
                in_template = True
            else:
                tpl_braces[-1] -= 1
        out.append(ch)
        i += 1
    return "".join(out)


def strip_html_scripts(html: str) -> str:
    """Strip HTML comments FIRST, then executable <script>...</script> blocks."""
    no_comments = re.sub(r"<!--[\s\S]*?-->", "", html)
    return re.sub(r"<script\b[^>]*>[\s\S]*?</script\s*>", "", no_comments, flags=re.I)


def _strip_yaml_inline_comment(val: str) -> str:
    """Strip unquoted inline `# ...` YAML comments while preserving `#` inside quotes."""
    s = val.strip()
    if not s:
        return ""
    if s.startswith("#"):
        return ""
    if s[0] in ("'", '"'):
        q = s[0]
        i = 1
        buf: list[str] = []
        while i < len(s):
            ch = s[i]
            if q == '"' and ch == "\\" and i + 1 < len(s):
                buf.append(s[i + 1])
                i += 2
                continue
            if q == "'" and ch == "'" and i + 1 < len(s) and s[i + 1] == "'":
                buf.append("'")
                i += 2
                continue
            if ch == q:
                # Trailing comment or whitespace after closing quote is discarded
                return "".join(buf)
            buf.append(ch)
            i += 1
        return s.strip()
    # Unquoted scalar: strip `#` preceded by whitespace
    m = re.search(r"\s+#", s)
    if m:
        return s[: m.start()].rstrip()
    return s


def parse_yaml_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Extract top-level YAML frontmatter key: value pairs using pure Python stdlib.

    Supports single-line quoted/unquoted scalars, inline `# ...` comments,
    YAML multiline block scalars (`|`, `|-`, `|+`, `>`, `>-`, `>+`), and
    closing `---` at newline or EOF.
    """
    m = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n([\s\S]*)|\Z)", text, re.S)
    if not m:
        return {}, text
    raw_fm, body = m.group(1), m.group(2) or ""
    lines = raw_fm.splitlines()
    fm: dict[str, str] = {}
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        kv = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not kv:
            i += 1
            continue
        key = kv.group(1)
        raw_val = kv.group(2).strip()
        block_m = re.match(r"^([|>])([+-]?)(?:\s+#.*)?$", raw_val)
        if block_m:
            style = block_m.group(1)
            i += 1
            block_lines: list[str] = []
            block_indent: int | None = None
            while i < n:
                bline = lines[i]
                if not bline.strip():
                    block_lines.append("")
                    i += 1
                    continue
                indent = len(bline) - len(bline.lstrip(" "))
                if indent == 0:
                    break
                if block_indent is None:
                    block_indent = indent
                block_lines.append(bline[min(indent, block_indent) :])
                i += 1
            while block_lines and block_lines[-1] == "":
                block_lines.pop()
            if style == "|":
                fm[key] = "\n".join(block_lines).strip()
            else:
                fm[key] = " ".join(part.strip() for part in block_lines if part.strip())
            continue
        fm[key] = _strip_yaml_inline_comment(raw_val)
        i += 1
    return fm, body


def parse_yaml_section_keys(text: str, section: str) -> list[str]:
    """Return immediate child key names under a top-level YAML section (pure stdlib)."""
    keys: list[str] = []
    in_section = False
    section_indent: int | None = None
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if re.match(rf"^{re.escape(section)}:\s*(?:#.*)?$", line):
            in_section = True
            section_indent = None
            continue
        if in_section:
            if not line.startswith((" ", "\t")):
                break
            indent = len(line) - len(line.lstrip(" "))
            if section_indent is None:
                section_indent = indent
            if indent == section_indent:
                m = re.match(r"^\s+([A-Za-z0-9_-]+):", line)
                if m:
                    keys.append(m.group(1))
    return keys


def scan_no_secrets_or_pii(
    text: str,
    tc: unittest.TestCase,
    *,
    feature: str,
    context: str,
    check_emails: bool = True,
) -> None:
    """Assert zero leaked API keys/tokens/private keys (and optionally personal emails)."""
    for label, pat in SECRET_PATTERNS:
        m = pat.search(text)
        if m:
            tc.fail(f"[{feature}] Secret pattern '{label}' detected in {context}: {m.group(0)[:20]}...")
    if check_emails:
        m_email = PII_EMAIL_PAT.search(text)
        if m_email:
            tc.fail(
                f"[{feature}] Personal/unallowlisted email PII detected in {context}: "
                f"{m_email.group(0)[:24]}..."
            )


def validate_n8n_template(
    path: Path,
    tc: unittest.TestCase,
    *,
    feature: str,
    expected_host_tokens: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Validate an importable n8n workflow JSON template using pure Python stdlib."""
    doc = read_json_required(path, tc, feature=feature, desc="n8n workflow template")
    tc.assertIsInstance(doc, dict, f"[{feature}] n8n template must be JSON object: {path}")
    nodes = doc.get("nodes")
    connections = doc.get("connections")
    tc.assertIsInstance(nodes, list, f"[{feature}] n8n template missing 'nodes' list: {path}")
    tc.assertGreaterEqual(len(nodes), 2, f"[{feature}] n8n template must have >=2 nodes: {path}")
    tc.assertIsInstance(connections, dict, f"[{feature}] n8n template missing 'connections' dict: {path}")
    if len(nodes) >= 2:
        tc.assertGreaterEqual(
            len(connections),
            1,
            f"[{feature}] n8n template with >=2 nodes must wire >=1 entry in 'connections': {path}",
        )
    for idx, node in enumerate(nodes):
        tc.assertIsInstance(node, dict, f"[{feature}] n8n node[{idx}] not an object in {path}")
        for req_k in ("name", "type", "parameters"):
            tc.assertIn(req_k, node, f"[{feature}] n8n node[{idx}] missing '{req_k}' in {path}")
        tc.assertIsInstance(node["parameters"], dict, f"[{feature}] n8n node[{idx}].parameters must be dict in {path}")
        if "position" in node:
            pos = node["position"]
            tc.assertTrue(
                isinstance(pos, list) and len(pos) == 2 and all(isinstance(x, (int, float)) for x in pos),
                f"[{feature}] n8n node[{idx}].position invalid in {path}: {pos!r}",
            )
    serialized = json.dumps(doc, ensure_ascii=False)
    scan_no_secrets_or_pii(serialized, tc, feature=feature, context=str(path), check_emails=True)
    tc.assertIn("https://", serialized, f"[{feature}] n8n template must target a live https:// endpoint: {path}")
    if expected_host_tokens:
        tc.assertTrue(
            any(tok in serialized for tok in expected_host_tokens),
            f"[{feature}] n8n template {path} must reference one of {expected_host_tokens}",
        )
    return doc


def validate_dual_a2a_static(
    card_path: Path,
    alias_path: Path,
    tc: unittest.TestCase,
    *,
    expected_host: str,
    feature: str = "F13",
    forbid_affiliate: bool = False,
) -> dict[str, Any]:
    """Assert canonical /.well-known/agent-card.json and alias /.well-known/agent.json exist and are identical."""
    card = read_json_required(card_path, tc, feature=feature, desc="A2A canonical agent-card.json")
    alias = read_json_required(alias_path, tc, feature=feature, desc="A2A legacy alias agent.json")
    tc.assertIsInstance(card, dict, f"[{feature}] {card_path} must be a JSON object")
    tc.assertEqual(
        json.dumps(card, sort_keys=True, ensure_ascii=False),
        json.dumps(alias, sort_keys=True, ensure_ascii=False),
        f"[{feature}] Dual A2A mismatch: {card_path} != {alias_path}",
    )
    tc.assertTrue(card.get("name"), f"[{feature}] A2A card missing non-empty 'name': {card_path}")
    serialized = json.dumps(card, ensure_ascii=False)
    tc.assertIn(expected_host, serialized, f"[{feature}] A2A card must reference host '{expected_host}': {card_path}")
    tc.assertTrue(
        bool(card.get("skills") or card.get("capabilities")),
        f"[{feature}] A2A card must declare 'skills' or 'capabilities': {card_path}",
    )
    scan_no_secrets_or_pii(serialized, tc, feature=feature, context=str(card_path))
    if forbid_affiliate:
        tc.assertIsNone(
            AFFILIATE_LINK_PAT.search(serialized),
            f"[{feature}] Forbidden affiliate link inside A2A machine surface: {card_path}",
        )
    return card


def validate_skill_md(
    skill_path: Path,
    tc: unittest.TestCase,
    *,
    feature: str,
    expected_tokens: tuple[str, ...] = (),
    forbid_affiliate: bool = False,
) -> tuple[dict[str, str], str]:
    """Validate an open-standard SKILL.md file (YAML frontmatter + live endpoint + zero secrets)."""
    raw = read_text_required(skill_path, tc, feature=feature, desc="SKILL.md")
    fm, body = parse_yaml_frontmatter(raw)
    tc.assertTrue(fm, f"[{feature}] SKILL.md missing valid '---' YAML frontmatter: {skill_path}")
    name = fm.get("name", "")
    desc = fm.get("description", "")
    tc.assertRegex(
        name,
        r"^[a-z0-9][a-z0-9-]*$",
        f"[{feature}] SKILL.md frontmatter 'name' must be lowercase slug: {skill_path} (got {name!r})",
    )
    tc.assertGreaterEqual(
        len(desc),
        20,
        f"[{feature}] SKILL.md frontmatter 'description' too short (<20 chars): {skill_path}",
    )
    tc.assertTrue(
        "https://" in body or "npx " in body or "mcp" in body.lower(),
        f"[{feature}] SKILL.md body must document a live HTTPS/MCP/CLI invocation: {skill_path}",
    )
    for tok in expected_tokens:
        tc.assertIn(tok, raw, f"[{feature}] SKILL.md {skill_path} missing expected token '{tok}'")
    scan_no_secrets_or_pii(raw, tc, feature=feature, context=str(skill_path))
    if forbid_affiliate:
        tc.assertIsNone(
            AFFILIATE_LINK_PAT.search(raw),
            f"[{feature}] Forbidden affiliate link inside SKILL.md: {skill_path}",
        )
    return fm, body


def validate_feed_xml(
    xml_text: str,
    tc: unittest.TestCase,
    *,
    expected_host: str,
    feature: str = "F15",
    context: str = "feed.xml",
) -> ET.Element:
    """Validate RSS 2.0 or Atom XML feed via stdlib ElementTree."""
    try:
        root = ET.fromstring(xml_text.strip())
    except ET.ParseError as exc:
        tc.fail(f"[{feature}] Invalid XML in {context}: {exc}")
    tag_local = root.tag.split("}")[-1].lower()
    tc.assertIn(tag_local, ("rss", "feed"), f"[{feature}] {context} root must be <rss> or <feed>, got <{tag_local}>")
    items = [el for el in root.iter() if el.tag.split("}")[-1].lower() in ("item", "entry")]
    tc.assertGreaterEqual(len(items), 1, f"[{feature}] {context} must contain >=1 <item> or <entry>")
    tc.assertIn(expected_host, xml_text, f"[{feature}] {context} must contain canonical links for {expected_host}")
    return root


def validate_csv_no_formula_injection(
    csv_path: Path, tc: unittest.TestCase, *, feature: str, min_rows: int = 1
) -> list[dict[str, str]]:
    """Parse CSV via pure stdlib and assert non-empty headers, rectangular rows, and zero formula injection."""
    raw = read_text_required(csv_path, tc, feature=feature, desc="CSV dataset")
    reader = csv.DictReader(io.StringIO(raw))
    tc.assertTrue(reader.fieldnames and len(reader.fieldnames) >= 2, f"[{feature}] Invalid CSV headers in {csv_path}")
    rows = list(reader)
    tc.assertGreaterEqual(len(rows), min_rows, f"[{feature}] CSV {csv_path} has only {len(rows)} rows (< {min_rows})")
    num_re = re.compile(r"^[+-]?[$€£¥]?\d[\d,]*(?:\.\d+)?%?$")
    for idx, row in enumerate(rows):
        if None in row:
            tc.fail(
                f"[{feature}] Ragged CSV row with extra unheaded column(s) in {csv_path} "
                f"row {idx + 2}: {row[None]!r}"
            )
        for col, val in row.items():
            if val is None:
                continue
            if not isinstance(val, str):
                tc.fail(
                    f"[{feature}] Non-string CSV cell in {csv_path} row {idx + 2} col '{col}': {val!r}"
                )
            if val and val[0] in ("\t", "\r", "\n") and val.lstrip()[0:1] in ("=", "+", "-", "@"):
                tc.fail(
                    f"[{feature}] Potential whitespace-prefixed formula injection in {csv_path} "
                    f"row {idx + 2} col '{col}': {val[:40]!r}"
                )
            s = val.strip()
            if s == "-":
                continue
            if s and s[0] in ("=", "+", "-", "@") and not num_re.match(s):
                tc.fail(
                    f"[{feature}] Potential spreadsheet formula injection in {csv_path} "
                    f"row {idx + 2} col '{col}': {s[:40]!r}"
                )
    return rows


def compute_static_analytics_hash() -> str:
    """Recompute the exact 12-char static analytics SHA-256 hash pinned in verify-live.mjs:18."""
    base = AGI_SITE / "tools" / "fleet-analytics"
    reg = json.loads((base / "registry.json").read_text(encoding="utf-8"))
    static_reg = {k: v for k, v in reg.items() if not v.get("external")}
    blob = b"".join((base / name).read_bytes() for name in STATIC_ANALYTICS_FILES)
    blob += (json.dumps(static_reg, indent=2) + "\n").encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:12]


def read_bpj_source_or_dist(rel_path: str) -> tuple[Path | None, str | None]:
    """Read a BaiPiaoJi artifact from source or existing gitignored dist/ without mutating disk."""
    bpj = AGI_SITE / "sites" / "baipiaoji"
    for candidate in (bpj / rel_path, bpj / "dist" / rel_path):
        if candidate.is_file():
            return candidate, candidate.read_text(encoding="utf-8")
    return None, None


def read_bpj_scripts_corpus(strip_comments: bool = False) -> str:
    """Concatenate sites/baipiaoji/scripts/*.mjs (read-only) to inspect dist/ emit contracts.

    When `strip_comments=True`, strips JS comments per `.mjs` file independently BEFORE
    joining so no single file can ever bleed scanner state across file boundaries.
    """
    scripts_dir = AGI_SITE / "sites" / "baipiaoji" / "scripts"
    chunks: list[str] = []
    if scripts_dir.is_dir():
        for p in sorted(scripts_dir.glob("*.mjs")):
            raw = p.read_text(encoding="utf-8")
            if strip_comments:
                chunks.append(strip_js_ts_comments(raw))
            else:
                chunks.append(f"\n// === {p.name} ===\n" + raw)
    return "\n".join(chunks)


def check_cli_help_flags(script_path: Path) -> str:
    """Return stdout+stderr of `<script> --help` without failing."""
    if not script_path.is_file():
        return ""
    proc = run_cmd([sys.executable, str(script_path), "--help"], timeout=15)
    return (proc.stdout or "") + "\n" + (proc.stderr or "")


def _has_cli_flag(help_txt: str, flag: str) -> bool:
    """Match a CLI option token strictly on token boundaries (never substring-matching `--root` in `--root-url`)."""
    return bool(re.search(rf"(?:^|[\s,\[|]){re.escape(flag)}(?=$|[\s,=\]|])", help_txt))


def isolated_ledger_write_flags(help_txt: str, tmp_dir: Path) -> tuple[list[str], Path] | None:
    """Build CLI flags that redirect BOTH JSONL and Markdown outputs into `tmp_dir`.

    Returns `(extra_args, temp_ledger_path)` ONLY when full isolation is guaranteed;
    returns `None` if either output path cannot be redirected so live repo files are NEVER mutated.
    """
    ledger_flag = next(
        (f for f in ("--ledger-path", "--ledger", "--jsonl", "--out-jsonl", "--file") if _has_cli_flag(help_txt, f)),
        None,
    )
    md_flag = next(
        (f for f in ("--md-path", "--md-out", "--markdown-path", "--out-md", "--md") if _has_cli_flag(help_txt, f)),
        None,
    )
    root_flag = next((f for f in ("--root", "--repo-root", "--out-dir") if _has_cli_flag(help_txt, f)), None)

    if ledger_flag and md_flag:
        tmp_jsonl = tmp_dir / "opc-experiment-ledger.jsonl"
        tmp_md = tmp_dir / "opc-experiment-ledger.md"
        return [ledger_flag, str(tmp_jsonl), md_flag, str(tmp_md)], tmp_jsonl
    if root_flag:
        (tmp_dir / "data").mkdir(parents=True, exist_ok=True)
        (tmp_dir / "docs").mkdir(parents=True, exist_ok=True)
        return [root_flag, str(tmp_dir)], tmp_dir / "data" / "opc-experiment-ledger.jsonl"
    return None


def resolve_nextjs_page_corpus(
    page_path: Path,
    web_src_root: Path,
    *,
    max_depth: int = 2,
    strip_comments: bool = True,
) -> str:
    """Resolve local `@/components/*`, `@/lib/*`, and relative TS/TSX imports up to `max_depth`.

    Allows opaque-box feature tests to inspect modular Next.js pages (such as
    pages delegating badge UI to `<ViralBadgeDrawer />`) without coupling to
    inline vs component decomposition.
    """
    import_pat = re.compile(
        r"""(?:from|import)\s+["'](@/(?:components|lib)/[^"']+|\.\.?/[^"']+)["']"""
    )
    visited: set[Path] = set()
    chunks: list[str] = []

    def _resolve_target(current_file: Path, spec: str) -> Path | None:
        if spec.startswith("@/"):
            base = web_src_root / spec[2:]
        else:
            base = (current_file.parent / spec).resolve()
        candidates = [
            base,
            base.with_suffix(".tsx"),
            base.with_suffix(".ts"),
            base / "index.tsx",
            base / "index.ts",
        ]
        for cand in candidates:
            if cand.is_file():
                return cand
        return None

    def _walk(fpath: Path, depth: int) -> None:
        resolved = fpath.resolve()
        if resolved in visited or not resolved.is_file():
            return
        visited.add(resolved)
        raw = resolved.read_text(encoding="utf-8")
        cleaned = strip_js_ts_comments(raw) if strip_comments else raw
        chunks.append(cleaned)
        if depth >= max_depth:
            return
        for spec in import_pat.findall(cleaned):
            target = _resolve_target(resolved, spec)
            if target is not None:
                _walk(target, depth + 1)

    _walk(page_path, 0)
    return "\n".join(chunks)


def discover_csv_files_recursive(repo_root: Path) -> list[Path]:
    """Recursively find CSV exports excluding `.git` and `node_modules`, preferring `*latest*.csv` first."""
    found = [
        p
        for p in sorted(repo_root.rglob("*.csv"))
        if ".git" not in p.parts and "node_modules" not in p.parts
    ]
    found.sort(key=lambda p: (0 if "latest" in p.name.lower() else 1, str(p)))
    return found


def find_scorecard_evaluator(mod: Any) -> Any | None:
    """Opaque-box discovery of a pure scorecard evaluation function in opc_cro_coo_scorecard.py."""
    preferred_names = (
        "evaluate_cro_coo_scorecard",
        "compute_cro_coo_scorecard",
        "build_cro_coo_scorecard",
        "evaluate_scorecard",
        "compute_scorecard",
        "score_cro_coo",
    )
    for name in preferred_names:
        fn = getattr(mod, name, None)
        if callable(fn):
            return fn
    for name, fn in inspect.getmembers(mod, inspect.isfunction):
        if not name.startswith("_") and any(tok in name for tok in ("evaluate", "compute", "score")):
            if "selftest" not in name and "main" not in name:
                return fn
    return None


def invoke_scorecard_evaluator(
    sc_mod: Any,
    tc: unittest.TestCase,
    *,
    feature: str = "F01",
    **kwargs: Any,
) -> dict[str, Any]:
    """Opaque-box invocation of the discovered pure scorecard evaluator via `inspect.signature`."""
    fn = find_scorecard_evaluator(sc_mod)
    tc.assertIsNotNone(
        fn,
        f"[{feature}] opc_cro_coo_scorecard.py must expose a callable pure scorecard evaluator",
    )
    assert fn is not None
    sig = inspect.signature(fn)
    accepts_var_kw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())
    bound_kwargs = kwargs if accepts_var_kw else {k: v for k, v in kwargs.items() if k in sig.parameters}
    try:
        res = fn(**bound_kwargs)
    except Exception as exc:
        tc.fail(f"[{feature}] Calling {fn.__name__}(...) raised {type(exc).__name__}: {exc}")
    tc.assertIsInstance(res, dict, f"[{feature}] {fn.__name__}() must return a JSON-serializable dict")
    return res


def extract_scorecard_caps(doc: dict[str, Any]) -> dict[str, Any]:
    """Return the hard-cap dictionary from a scorecard result, checking canonical `hard_caps` first."""
    for key in ("hard_caps", "hard_grade_caps", "grade_caps", "caps"):
        val = doc.get(key)
        if isinstance(val, dict):
            return val
    return doc


def make_balanced_grade_a_scorecard_inputs(now: dt.datetime | None = None) -> dict[str, Any]:
    """Build a synthetic high-velocity, balanced 10-engine week that MUST earn Grade A with ENG_07 <= 2.0/20."""
    now_dt = now or dt.datetime(2026, 12, 22, 12, 0, 0, tzinfo=dt.timezone.utc)
    now_iso = now_dt.isoformat().replace("+00:00", "Z")
    t7_shipped = (now_dt - dt.timedelta(days=8)).isoformat().replace("+00:00", "Z")
    recent_shipped = (now_dt - dt.timedelta(days=1)).isoformat().replace("+00:00", "Z")

    def _c(sha: str, subject: str, files: list[str], repo: str = "agi-site") -> dict[str, Any]:
        return {"sha": sha, "subject": subject, "files": files, "repo": repo}

    # Multi-engine balanced 7d commits across ALL 10 engines (incl. 6 video commits proving ENG_07 stays <= 2.0!)
    commits_24h = [
        _c("a01", "feat(seo): push 6-host IndexNow & llms.txt v2.1", ["tools/seo/post-deploy-fleet-index-sync.mjs"], "siteready-cloud-private"),
        _c("a02", "feat(a2a): ship Dual A2A agent-card.json & SKILL.md", ["sites/agiscorecard/.well-known/agent-card.json", "sites/agiscorecard/SKILL.md"]),
        _c("a03", "feat(vs): launch /vs/profound self-serve rescue & Creem checkout", ["apps/web/src/app/(marketing)/vs/profound/page.tsx"], "siteready-cloud-private"),
    ]
    commits_7d = [
        *commits_24h,
        _c("a04", "feat(seo): crawl-budget noindex diet & sitemap sync", ["apps/web/src/app/sitemap.ts"], "siteready-cloud-private"),
        _c("a05", "feat(mcp): publish agiscorecard-mcp 1.0.1 & SKILL.md", ["agiscorecard-mcp/server.json"], "agiscorecard-mcp"),
        _c("a06", "feat(n8n): ship EU Battery DPP BOM validator workflow template", ["templates/n8n/eu-battery-dpp-bom-validator.json"], "siteready-ai"),
        _c("a07", "feat(n8n): ship AI free quota shrinkflation Slack alert template", ["templates/n8n/ai-free-quota-shrinkflation-slack-alert.json"], "verified-ai-free-tiers"),
        _c("a08", "feat(data): publish US-China HTS tariff shock leaderboard & DR96 CSV", ["sites/buysomething/site/tariff-shock-index.html", "datasets/us-china-hts-section-301/datapackage.json"]),
        _c("a09", "feat(data): publish n=273 EU SMB benchmark leaderboard", ["apps/web/src/app/(marketing)/benchmarks/page.tsx"], "siteready-cloud-private"),
        _c("a10", "feat(viral): ship 1-click ViralBadgeDrawer & /api/scorecard/badge", ["apps/web/src/components/ViralBadgeDrawer.tsx"], "siteready-cloud-private"),
        _c("a11", "feat(viral): wire /api/verify-badge reciprocal SVG badge flywheel", ["sites/baipiaoji/functions/api/verify-badge.js"]),
        _c("a12", "feat(atomizer): Ship-Loudly 1-to-N launch pack & RSS feed", ["tools/fleet/opc_content_atomizer.py", "sites/thedollscout/feed.xml"]),
        _c("a13", "feat(atomizer): X thread & zero-429 combat desk digest", ["tools/fleet/community_combat_desk.py"]),
        _c("a14", "feat(vs): EU Battery DPP 2027-02-18 comparison rescue", ["apps/web/src/app/(marketing)/vs/profound/page.tsx"], "siteready-cloud-private"),
        _c("a15", "feat(monetize): above-fold $29/$39 Creem checkout & Resend subs alert", ["sites/buysomething/site/index.html", "sites/baipiaoji/functions/api/dispatch-changes.js"]),
        _c("a16", "feat(monetize): abandoned ad-draft rescue & OAuth receipt", ["sites/baipiaoji/functions/api/ad-draft.js"]),
        _c("a17", "feat(gov): ship experiment ledger & Anti-Goodhart scorecard", ["tools/fleet/opc_cro_coo_scorecard.py", "tools/fleet/opc_experiment_ledger.py"]),
        _c("a18", "feat(gov): expand AI-era casebook IND-XAI-001..006", ["data/opc-eval/cases/index.json"]),
        # 6 video commits to prove ENG_07 is hard-capped <= 2.0/20 even under heavy video volume
        _c("v01", "feat(shorts): daily ecoback short #1", ["ecoback_shorts/clip1.py"]),
        _c("v02", "feat(shorts): daily ecoback short #2", ["ecoback_shorts/clip2.py"]),
        _c("v03", "feat(shorts): daily ecoback short #3", ["ecoback_shorts/clip3.py"]),
        _c("v04", "feat(shorts): daily ecoback short #4", ["ecoback_shorts/clip4.py"]),
        _c("v05", "feat(shorts): daily ecoback short #5", ["ecoback_shorts/clip5.py"]),
        _c("v06", "feat(shorts): daily ecoback short #6", ["ecoback_shorts/clip6.py"]),
    ]

    ga4_truth = {
        "generated_at": now_iso,
        "fleet_diagnostics": {
            "curr_7d_fleet_external_engaged": 380,
            "prev_7d_fleet_external_engaged": 280,
            "fleet_wow_engaged_delta_pct": 35.7,
        },
        "engines": {
            "E1_getecoback_de_au": {"external_28d": {"engagedSessions": 450}, "wow_delta_pct": {"external_engaged_sessions": 22.0}},
            "E2_siteready_b2b": {"external_28d": {"engagedSessions": 240}, "commercial_events_28d": {"sr_audit_viewed": 80, "sr_audit_engaged": 25, "sr_pricing_cta_clicked": 10}, "wow_delta_pct": {"external_engaged_sessions": 30.0}},
            "E3_thedollscout_us": {"external_28d": {"engagedSessions": 220}, "wow_delta_pct": {"external_engaged_sessions": 28.0}},
            "E4_buysomething_sourceradar": {"external_28d": {"engagedSessions": 180}, "wow_delta_pct": {"external_engaged_sessions": 18.0}},
            "E5_baipiaoji": {"external_28d": {"engagedSessions": 260}, "wow_delta_pct": {"external_engaged_sessions": 24.0}},
        },
    }
    cmo = {
        "generatedAt": now_iso,
        "creem": {"summary": {"verifiedNetUsd": 250.0, "verifiedPaidOrders": 5}},
        "d1": {
            "siteReadyWeb7d": {"externalCheckoutStartsOk": 6},
            "checkoutIntentAndOrders": {"bpjCardDraftsCreated": 4},
            "submitFunnel7d": {"badgeVerifiedCount": 8},
            "siteReadyMcp7d": {"byClientSignal": {"claude-desktop": 5, "cursor": 4}},
        },
        "railHealth": {"rails": {"bpjDualRail990": True, "siteReadyPricingMd": True, "buySomethingCardCheckout": True, "ecoBackAmazonDe": True}},
        "outreach": {"hardBounceRatePct": 0.4, "complaintRatePct": 0.0},
    }
    money = {"sites": [{"site": "getecoback", "money": {"affiliate_click_28d": 120, "affiliate_diagnostics": {"destinations_28d": {"product": 84}}}}]}
    okr = {
        "goals": {
            "G2_us_associates_keepalive": {"current": {"ordered_items_180d": 5}},
            "G3_de_winter_cashflow": {"current": {"net_commission_eur_cumulative": 95.0, "direct_orders_cumulative": 4}},
        }
    }
    experiment_records = [
        {
            "campaign_id": "exp-balanced-t7-win",
            "engine_site": "E2_siteready_b2b",
            "ops_engine_id": "ENG_08_COMPETITOR_VACUUM",
            "channel_pillar": "ENG_08_COMPETITOR_VACUUM",
            "shipped_utc": t7_shipped,
            "verdict": "WIN",
        },
        {
            "campaign_id": "exp-balanced-ship-loudly-w52",
            "engine_site": "E4_buysomething_sourceradar",
            "ops_engine_id": "ENG_06_ATOMIZER_SHIP_LOUDLY",
            "channel_pillar": "ship_loudly_atomizer",
            "shipped_utc": recent_shipped,
            "verdict": "PENDING",
        },
    ]
    return {
        "now": now_dt,
        "commits_24h": commits_24h,
        "commits_7d": commits_7d,
        "ga4_truth": ga4_truth,
        "cmo": cmo,
        "money": money,
        "okr": okr,
        "d1_budget": {"yesterday": {"pct_of_limit": 32.0}, "today": {"pct_of_limit_at_pace": 28.0, "hours_elapsed": 8.0}},
        "verify": {"totals": {"PASS": 85, "WARN": 0, "FAIL": 0}},
        "customer_ux": {"counts": {"p0_critical": 0}},
        "mcp_usage": {"fleet": {"demand_callers": 6}},
        "experiment_records": experiment_records,
        "episodes": [],
        "atomized_packs_7d": 1,
        "hard_bounce_pct_override": 0.4,
        "complaint_rate_pct_override": 0.0,
        "un_noindexed_zero_imp_filler_detected": False,
        "shorts_locked_1700_utc": True,
        "redline_breach": False,
        "stagnation_days_by_engine": {},
        "scanned_repos": ("agi-site", "siteready-cloud-private", "siteready-ai", "agiscorecard-mcp", "verified-ai-free-tiers"),
    }


def make_famine_regimes(famine_engines: tuple[str, ...] = ("E2_siteready_b2b", "E3_thedollscout_us", "E4_buysomething_sourceradar")) -> dict[str, dict[str, Any]]:
    """Build synthetic traffic-famine regime dict matching opc_furnace_v3_gates schema."""
    all_engines = (
        "E1_getecoback_de_au",
        "E2_siteready_b2b",
        "E3_thedollscout_us",
        "E4_buysomething_sourceradar",
        "E5_baipiaoji",
    )
    regimes: dict[str, dict[str, Any]] = {}
    for eid in all_engines:
        is_famine = eid in famine_engines
        regimes[eid] = {
            "entity_id": eid,
            "regime": "SEVERE_TRAFFIC_FAMINE" if is_famine else "HEALTHY_SAMPLING",
            "b_eff_14d": 8.0 if is_famine else 220.0,
            "b_min_14d": 120.0,
            "forbid_on_site_micro_ui": is_famine,
        }
    return regimes


def make_healthy_watchdog_inputs(now: dt.datetime | None = None) -> dict[str, Any]:
    """Construct verified-GREEN inputs where `evaluate_watchdog(**inputs)` returns `moss_wakeup_recommended=False`."""
    now_dt = now or dt.datetime(2026, 12, 22, 12, 0, 0, tzinfo=dt.timezone.utc)
    now_iso = now_dt.isoformat().replace("+00:00", "Z")
    today = now_dt.date().isoformat()
    fleet_dir = str(AGI_SITE / "tools" / "fleet")
    if fleet_dir not in sys.path:
        sys.path.insert(0, fleet_dir)
    import opc_moss_constitution as moss_const  # type: ignore

    charter = moss_const._sample_valid_charter()
    for cfg in charter.get("engine_allocation", {}).values():
        if isinstance(cfg, dict):
            cfg["kill_or_pivot_review_date"] = "2027-06-01"

    rails = {
        "bpjDualRail990": True,
        "bpjWeb3WatchHealthy": True,
        "siteReadyPricingMd": True,
        "buySomethingCardCheckout": True,
    }
    healthy_scorecard = {
        "schema_version": 1,
        "generated_at": now_iso,
        "final_kpi_score": 92.0,
        "raw_grade": "A",
        "recommended_grade_ceiling": "A",
        "final_grade": "A",
        "mandatory_consequence_action": "COMPOUND_WINNERS_AND_SCALE",
        "outbound_auto_paused": False,
        "kpi_miss_streak_days": 0,
        "active_engines_7d": 6,
        "stagnation_pivot_engines": [],
        "hard_caps": {
            "zero_ops_output_24h": False,
            "zero_micro_ui_cap_violated_24h": False,
            "single_channel_concentration_violated_7d": False,
            "video_tunnel_vision_violated_24h": False,
            "stagnation_auto_pivot_triggered": False,
            "stagnation_repeating_without_pivot": False,
            "reputation_anti_slop_breaker_tripped": False,
            "weekly_ship_loudly_missed_7d": False,
        },
        "zero_ops_output_24h": False,
        "zero_micro_ui_cap_violated_24h": False,
        "single_channel_concentration_violated_7d": False,
        "video_tunnel_vision_violated_24h": False,
        "stagnation_auto_pivot_triggered": False,
        "reputation_anti_slop_breaker_tripped": False,
        "weekly_ship_loudly_missed_7d": False,
    }
    return {
        "now": now_dt,
        "charter": charter,
        "history": {
            "decisions": [
                {
                    "decision_id": "d1",
                    "at": "2026-12-10T00:00:00Z",
                    "baseline_metrics": {"g3_eco_clicks_28d": 20, "g3_eco_dp_clicks_28d": 10},
                }
            ]
        },
        "okr": {
            "sprint": {"start_date": "2026-12-09", "window_days": 30},
            "goals": {
                "G1_b2b_net_usd": {"current": {"verified_net_usd": 99.0, "leading": {"externalCheckoutStartsOk": 3}}},
                "G2_us_associates_keepalive": {"current": {"ordered_items_180d": 3, "leading": {"tds_affiliate_click_28d": 12}}},
                "G3_de_winter_cashflow": {"current": {"net_commission_eur_cumulative": 45.0, "direct_orders_cumulative": 2, "leading": {"affiliate_click_28d": 28, "product_dp_clicks_28d": 16}}},
                "G4_sre_free_tier_guard": {"current": {"live_verify_pass": 85, "live_verify_fail": 0, "live_verify_threshold_ok": True}},
            },
            "history": [],
        },
        "cmo": {
            "generatedAt": now_iso,
            "railHealth": {"rails": dict(rails)},
            "creem": {
                "summary": {
                    "verifiedNetUsd": 99.0,
                    "byPartition": {
                        "siteready_core": {"netUsd": 99.0, "paidOrders": 1},
                        "siteready_eu_battery_dpp": {"netUsd": 0.0, "paidOrders": 0},
                        "baipiaoji": {"netUsd": 0.0, "paidOrders": 0},
                        "buysomething": {"netUsd": 0.0, "paidOrders": 0},
                    },
                }
            },
            "d1": {"checkoutIntentAndOrders": {"bpjWeb3PaidOrders": 0}},
        },
        "d1": {"yesterday": {"pct_of_limit": 25.0}, "today": {"pct_of_limit_at_pace": 22.0, "hours_elapsed": 8.0}},
        "verify": {"generatedAt": now_iso, "totals": {"PASS": 85, "WARN": 0, "FAIL": 0}},
        "money": {},
        "bets_doc": {"bets": []},
        "combat_digest": {"generated_at": now_iso, "items": [{"id": "t1"}]},
        "directive": {
            "issued_at": now_iso,
            "date": today,
            "directive_mode": "REVENUE_FIRST_CONVERSION_UNLOCK",
            "cro_last_commit_grade": "A",
        },
        "playbook": {
            "generated_at": now_iso,
            "date": today,
            "governance_paradigm": "V34_MOSS_GOVERNED_10ENGINE",
            "playbook_id": f"rainmaker-v34-{today}",
            "s1_bleeding_neck_demand": {"eu_battery_dpp_2023_1542": {"engineering_status": "Unlocked under V34"}},
            "s2_cash_register_forensics": {"rail_health_snapshot": {"rails": dict(rails)}},
        },
        "ic_audit": {
            "generated_at": now_iso,
            "git_forensics": {
                "cro_sre_cap_24h": {
                    "total_non_bot_commits_24h": 3,
                    "sre_cap_violated_24h": False,
                    "sre_only_commit_share_pct_24h": 0.0,
                    "traffic_famine_cap_violated_24h": False,
                    "recommended_grade_ceiling": "A",
                }
            },
            "governance_and_funnels": {
                "hard_veto_red_lines_audit": {"any_red_line_breached": False},
                "sample_lock_audit": {"cold_start_grace_window": {"grace_expires_utc": "2027-06-01"}},
            },
        },
        "master_run": {"runs": [{"at": now_iso}], "status": "ok"},
        "ic_memo_text": "# V34 Board Memo",
        "rm_memo_text": "# V34 Rainmaker Memo",
        "git_timestamps": {
            "rainmaker_2100": now_iso,
            "ic_supervisor_2200": now_iso,
            "morning_cro_0700": now_iso,
        },
        "check_gh_runs": False,
        "cro_ops_audit": {"generated_at": now_iso, "overall_status": "GREEN", "counts": {"p0_critical": 0, "p1_high": 0}},
        "rsi_ratchet_check": {"ok": True, "checked_rules": 62, "failures": []},
        "rsi_pain_ledger": {"accepted_count": 1, "fleet_traffic_famine_emergency": False},
        "cro_coo_scorecard": healthy_scorecard,
        "ga4_truth": {"fleet_diagnostics": {"fleet_wow_engaged_delta_pct": 12.5}},
    }


def copy_minimal_rsi_root(dst: Path) -> Path:
    """Populate `dst/data/` with private writable copies of mutable RSI/CMO/backlink files and symlinks for all other `data/*` entries.

    Ensures monotonic ratchets (`RATCHET-001..062+`, including `data/opc-eval/cases/index.json`)
    resolve cleanly inside the sandbox while guaranteeing ZERO mutation to live repo files.
    """
    dst_data = dst / "data"
    dst_data.mkdir(parents=True, exist_ok=True)
    src_data = AGI_SITE / "data"

    # Private writable copies for directories/files mutated in synthetic sandbox tests
    for rel_dir in ("rsi-company", "cmo-monitor"):
        src_dir = src_data / rel_dir
        if src_dir.is_dir():
            shutil.copytree(src_dir, dst_data / rel_dir, dirs_exist_ok=True)
    for rel_file in ("fleet-backlinks.json",):
        src_f = src_data / rel_file
        if src_f.is_file():
            shutil.copy2(src_f, dst_data / rel_file)

    # Symlink all remaining read-only entries in AGI_SITE/data so every RATCHET target exists
    for entry in sorted(src_data.iterdir()):
        target = dst_data / entry.name
        if not target.exists() and not target.is_symlink():
            os.symlink(entry, target)

    return dst
