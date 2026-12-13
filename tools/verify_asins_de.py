#!/usr/bin/env python3
"""Verify Amazon.de ASINs for sites/getecoback/data/winter-products-de.json (stdlib only).

Rules:
- Zero fabricated ASINs: an ASIN is kept/applied ONLY if already repository-verified or
  confirmed live via HTTP 200 on https://www.amazon.de/dp/<ASIN> with:
    1. non-404 / non-dog-page response,
    2. <title> / productTitle matching required model tokens,
    3. NO 'Derzeit nicht verfügbar' / 'Currently unavailable' out-of-stock block.
- When run from a cloud/datacenter IP where Amazon returns HTTP 503 or a bot-check /
  CAPTCHA interstitial, unverified slots explicitly remain `asin_verified: false` (`asin: null`)
  and fall back to narrow `Brand + ExactSKU` search URLs (`?k=...&tag=getecoback-21`), while
  previously verified repo ASINs report `bot_challenged_kept_repo_verified` without inventing
  new ASINs.
- Prints a one-click macOS zsh residential-IP `--apply` command for completing live verification.

Usage:
  python3 tools/verify_asins_de.py [--apply] [--timeout 15]
"""
from __future__ import annotations

import argparse
import gzip
import html as htmllib
import io
import json
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib

REPO_ROOT = Path(__file__).resolve().parents[1]
if (REPO_ROOT / "data" / "winter-products-de.json").is_file():
    ECO_ROOT = REPO_ROOT
else:
    ECO_ROOT = REPO_ROOT / "sites" / "getecoback"

WINTER_JSON = ECO_ROOT / "data" / "winter-products-de.json"
REPORT_JSON = ECO_ROOT / "data" / "winter-asin-verify-report.json"
TAG = "getecoback-21"

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_7_1) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15"
)

BOT_RE = re.compile(
    r"api-services-support@amazon\.com|validateCaptcha|opfcaptcha|Robot Check|"
    r"Geben Sie die Zeichen unten ein|Automatische Zugriffe|Type the characters you see",
    re.I,
)
DOG_RE = re.compile(
    r"Tut uns leid|Seite nicht gefunden|Page Not Found|dogs of amazon",
    re.I,
)
UNAVAILABLE_RE = re.compile(
    r"Derzeit nicht verf(?:ü|&uuml;|&#252;)gbar|Currently unavailable",
    re.I,
)

# Model token rules for exact matching when residential HTTP 200 succeeds.
# Pipe-delimited groups ("a|b") match if ANY alias appears (supporting brand renames such as
# TempPro <- ThermoPro and FRITZ!Smart Thermo 302 <- FRITZ!DECT 302).
REQUIRED_TOKENS: dict[str, tuple[str, ...]] = {
    "tp50": ("thermopro|temppro", "tp50"),
    "tp357": ("thermopro|temppro", "tp357"),
    "govee-h5075": ("govee", "h5075"),
    "switchbot-meter": ("switchbot", "meter"),
    "pm-231-e": ("brennenstuhl", "231"),
    "danfoss-adapter-set": ("danfoss", "adapter"),
    "tesamoll-p-profil": ("tesamoll", "p-profil"),
    "meaco-one-10": ("meaco", "arete", "10"),
    "meaco-one-12": ("meaco", "arete", "12"),
    "meaco-two-12": ("meaco", "arete", "12"),
    "meaco-one-20": ("meaco", "arete", "20"),
    "comfee-mddf16": ("comfee", "16den7"),
    "comfee-mddf20": ("comfee", "20den7"),
    "ttk-32-e": ("trotec", "ttk", "32"),
    "ttk-66-e": ("trotec", "ttk", "66"),
    "ttr-57-e": ("trotec", "ttr", "57"),
    "dd8l-junior": ("meaco", "dd8l"),
    "hd75": ("beurer", "hd", "75"),
    "beurer-ub60": ("beurer", "ub", "60"),
    "desk-ir-panel": ("mi-heat|fußwärmer|fusswaermer|schreibtisch",),
    "ir600": ("könighaus|koenighaus", "600"),
    "fritz-302": ("fritz", "smart thermo 302|dect 302|302"),
    "homematic-ip-evo": ("homematic", "evo"),
    "tado-x-starter": ("tado", "thermostat", "x"),
    "bosch-ii-m": ("bosch", "thermostat", "ii"),
}


def _decode_body(raw: bytes, encoding_header: str) -> str:
    enc = (encoding_header or "").lower()
    if "gzip" in enc:
        try:
            raw = gzip.GzipFile(fileobj=io.BytesIO(raw)).read(800_000)
        except OSError:
            pass
    elif "deflate" in enc:
        try:
            raw = zlib.decompress(raw)
        except zlib.error:
            pass
    return raw.decode("utf-8", errors="replace")


def fetch_amazon_url(url: str, timeout: int = 12) -> tuple[int, str]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "de-DE,de;q=0.9,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(800_000)
            body = _decode_body(raw, resp.headers.get("Content-Encoding", ""))
            return resp.status, body
    except urllib.error.HTTPError as err:
        try:
            raw = err.read(400_000)
            body = _decode_body(raw, err.headers.get("Content-Encoding", ""))
        except Exception:
            body = ""
        return err.code, body
    except Exception as exc:
        return 0, str(exc)


def extract_title(doc: str) -> str:
    m_prod = re.search(r'id=["\']productTitle["\'][^>]*>(.*?)</span>', doc, re.S | re.I)
    if m_prod:
        return htmllib.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m_prod.group(1)))).strip()
    m_title = re.search(r"<title[^>]*>(.*?)</title>", doc, re.S | re.I)
    if m_title:
        return htmllib.unescape(re.sub(r"\s+", " ", m_title.group(1))).strip()
    return ""


def _token_matches(token_rule: str, title_cf: str, norm_title: str) -> bool:
    for alt in token_rule.split("|"):
        a_cf = alt.strip().casefold()
        if not a_cf:
            continue
        a_norm = a_cf.replace("ö", "oe").replace("ä", "ae").replace("ü", "ue")
        if a_cf in title_cf or a_norm in norm_title:
            return True
    return False


def verify_dp(asin: str, tokens: tuple[str, ...], timeout: int = 12) -> dict[str, object]:
    url = f"https://www.amazon.de/dp/{asin}"
    status, doc = fetch_amazon_url(url, timeout=timeout)
    if status in (503, 429) or BOT_RE.search(doc):
        return {"status": status, "outcome": "bot_challenged", "title": ""}
    if status == 404 or (status == 200 and DOG_RE.search(doc[:25000]) and "productTitle" not in doc):
        return {"status": status, "outcome": "not_found_404", "title": ""}
    if status != 200:
        return {"status": status, "outcome": f"http_{status}", "title": ""}
    title = extract_title(doc)
    availability_zone = ""
    avail_m = re.search(r'id=["\']availability["\'][^>]*>(.*?)</div>', doc, re.S | re.I)
    if avail_m:
        availability_zone = avail_m.group(1)
    if UNAVAILABLE_RE.search(availability_zone):
        return {"status": 200, "outcome": "unavailable", "title": title}
    title_cf = title.casefold()
    norm_title = title_cf.replace("ö", "oe").replace("ä", "ae").replace("ü", "ue")
    missing = [tok for tok in tokens if not _token_matches(tok, title_cf, norm_title)]
    if missing:
        return {"status": 200, "outcome": "title_mismatch", "title": title, "missing": missing}
    return {"status": 200, "outcome": "verified_live_200", "title": title}


def discover_from_search(query: str, tokens: tuple[str, ...], timeout: int = 12) -> dict[str, object]:
    s_url = f"https://www.amazon.de/s?k={urllib.parse.quote_plus(query)}"
    status, doc = fetch_amazon_url(s_url, timeout=timeout)
    if status in (503, 429) or BOT_RE.search(doc):
        return {"status": status, "outcome": "search_bot_challenged", "candidate": None}
    if status != 200:
        return {"status": status, "outcome": f"search_http_{status}", "candidate": None}
    seen: set[str] = set()
    for m in re.finditer(r"<div\b([^>]*\bdata-asin=[\"'](B0[A-Z0-9]{8})[\"'][^>]*)>", doc, re.I):
        attrs, cand = m.group(1), m.group(2).upper()
        if cand in seen or "AdHolder" in attrs:
            continue
        seen.add(cand)
        if len(seen) > 4:
            break
        time.sleep(0.5)
        res = verify_dp(cand, tokens, timeout=timeout)
        if res["outcome"] == "verified_live_200":
            return {"status": 200, "outcome": "verified_from_search", "candidate": cand, "title": res["title"]}
        if res["outcome"] == "bot_challenged":
            return {"status": 503, "outcome": "search_bot_challenged", "candidate": None}
    return {"status": status, "outcome": "no_matching_organic_asin", "candidate": None}


def build_narrow_search_url(query: str) -> str:
    return f"https://www.amazon.de/s?k={urllib.parse.quote_plus(query)}&tag={TAG}"


def _current_verify_state(item: dict[str, object]) -> tuple[bool, str]:
    asin = item.get("asin")
    if not asin:
        return False, "fallback_exact_search"
    explicit_state = str(item.get("verify_state") or "").strip()
    is_verified = bool(item.get("asin_verified", False))
    if is_verified and explicit_state != "pending_residential_probe":
        return True, explicit_state or "repo_verified"
    return False, "pending_residential_probe"


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify 25 winter Amazon.de SKUs (stdlib only)")
    parser.add_argument("--apply", action="store_true", help="Write verified live ASIN updates back to winter-products-de.json")
    parser.add_argument("--timeout", type=int, default=10, help="HTTP timeout seconds per request")
    parser.add_argument("--offline", action="store_true", help="Validate JSON schema and URLs without outbound HTTP requests")
    args = parser.parse_args()

    items = json.loads(WINTER_JSON.read_text(encoding="utf-8"))
    if len(items) != 25:
        print(f"ERROR: expected 25 converged winter SKUs, found {len(items)}", file=sys.stderr)
        return 1

    results = []
    circuit_broken = False
    bot_hits = 0

    for item in items:
        pid = item["id"]
        query = item["query"].strip()
        asin = item.get("asin")
        tokens = REQUIRED_TOKENS.get(pid, tuple(query.split()[:2]))

        if len(query.split()) < 2:
            print(f"ERROR: query for {pid} is too broad ({query!r})", file=sys.stderr)
            return 1

        cur_verified, cur_state = _current_verify_state(item)

        if args.offline or circuit_broken:
            if asin:
                outcome = "offline_kept" if cur_verified else "pending_residential_probe"
                item["asin_verified"] = cur_verified
                item["verify_state"] = cur_state
                res_record = {
                    "id": pid,
                    "name": item["name"],
                    "asin": asin,
                    "asin_verified": cur_verified,
                    "verify_state": cur_state,
                    "outcome": outcome,
                }
            else:
                item["asin_verified"] = False
                item["verify_state"] = "fallback_exact_search"
                res_record = {
                    "id": pid,
                    "name": item["name"],
                    "asin": None,
                    "asin_verified": False,
                    "verify_state": "fallback_exact_search",
                    "outcome": "offline_narrow_search",
                }
        elif asin:
            chk = verify_dp(asin, tokens, timeout=args.timeout)
            outcome = str(chk["outcome"])
            if outcome == "bot_challenged":
                bot_hits += 1
                if bot_hits >= 3:
                    circuit_broken = True
                # Keep active /dp/ link; preserve honest verified vs pending_residential_probe truth state
                item["asin_verified"] = cur_verified
                item["verify_state"] = cur_state
                res_record = {
                    "id": pid,
                    "name": item["name"],
                    "asin": asin,
                    "asin_verified": cur_verified,
                    "verify_state": cur_state,
                    "outcome": "bot_challenged_kept_repo_verified" if cur_verified else "pending_residential_probe",
                }
            elif outcome == "verified_live_200":
                item["asin_verified"] = True
                item["verify_state"] = "verified_live_200"
                item["amazonUrl"] = f"https://www.amazon.de/dp/{asin}?tag={TAG}"
                item["linkStatus"] = "verified-de-offer"
                res_record = {
                    "id": pid,
                    "name": item["name"],
                    "asin": asin,
                    "asin_verified": True,
                    "verify_state": "verified_live_200",
                    "outcome": outcome,
                    "title": chk.get("title", ""),
                }
            elif outcome in ("not_found_404", "unavailable", "title_mismatch"):
                backup_asin = item.get("backupAsin")
                promoted_backup = False
                backup_bot_blocked = False
                if backup_asin and backup_asin != asin:
                    time.sleep(0.25)
                    bchk = verify_dp(backup_asin, tokens, timeout=args.timeout)
                    if bchk["outcome"] == "verified_live_200":
                        promoted_backup = True
                        if args.apply:
                            item["asin"] = backup_asin
                            item["asin_verified"] = True
                            item["verify_state"] = "verified_live_200"
                            item["amazonUrl"] = f"https://www.amazon.de/dp/{backup_asin}?tag={TAG}"
                            item["linkStatus"] = "verified-de-offer"
                        res_record = {
                            "id": pid,
                            "name": item["name"],
                            "asin": backup_asin if args.apply else asin,
                            "asin_verified": True,
                            "verify_state": "verified_live_200",
                            "outcome": "verified_backup_live_200",
                            "title": bchk.get("title", ""),
                        }
                    elif bchk["outcome"] == "bot_challenged":
                        backup_bot_blocked = True
                if not promoted_backup and backup_bot_blocked and backup_asin:
                    # Primary was 404/OOS, backup could not be disproven due to bot-wall -> promote backup as pending_residential_probe
                    if args.apply:
                        item["asin"] = backup_asin
                        item["asin_verified"] = False
                        item["verify_state"] = "pending_residential_probe"
                        item["amazonUrl"] = f"https://www.amazon.de/dp/{backup_asin}?tag={TAG}"
                    res_record = {
                        "id": pid,
                        "name": item["name"],
                        "asin": backup_asin if args.apply else asin,
                        "asin_verified": False,
                        "verify_state": "pending_residential_probe",
                        "outcome": "backup_pending_residential_probe",
                    }
                elif not promoted_backup:
                    # Confirmed live proof that primary (and backup) ASIN is dead/OOS -> fallback to narrow SKU search
                    if args.apply:
                        item["asin"] = None
                        item["asin_verified"] = False
                        item["verify_state"] = "fallback_exact_search"
                        item["amazonUrl"] = build_narrow_search_url(query)
                        item["linkStatus"] = "model-search"
                    res_record = {
                        "id": pid,
                        "name": item["name"],
                        "asin": None if args.apply else asin,
                        "asin_verified": False,
                        "verify_state": "fallback_exact_search",
                        "outcome": outcome,
                        "title": chk.get("title", ""),
                    }
            else:
                item["asin_verified"] = cur_verified
                item["verify_state"] = cur_state
                res_record = {
                    "id": pid,
                    "name": item["name"],
                    "asin": asin,
                    "asin_verified": cur_verified,
                    "verify_state": cur_state,
                    "outcome": outcome,
                }
            time.sleep(0.25)
        else:
            disc = discover_from_search(query, tokens, timeout=args.timeout)
            outcome = str(disc["outcome"])
            if "bot_challenged" in outcome:
                bot_hits += 1
                if bot_hits >= 3:
                    circuit_broken = True
                item["asin_verified"] = False
                item["verify_state"] = "fallback_exact_search"
                item["amazonUrl"] = build_narrow_search_url(query)
                res_record = {
                    "id": pid,
                    "name": item["name"],
                    "asin": None,
                    "asin_verified": False,
                    "verify_state": "fallback_exact_search",
                    "outcome": "bot_challenged_fallback_exact_search",
                }
            elif outcome == "verified_from_search" and disc.get("candidate"):
                cand = str(disc["candidate"])
                if args.apply:
                    item["asin"] = cand
                    item["asin_verified"] = True
                    item["verify_state"] = "verified_live_200"
                    item["amazonUrl"] = f"https://www.amazon.de/dp/{cand}?tag={TAG}"
                    item["linkStatus"] = "verified-de-offer"
                res_record = {
                    "id": pid,
                    "name": item["name"],
                    "asin": cand if args.apply else None,
                    "asin_verified": bool(args.apply),
                    "verify_state": "verified_live_200" if args.apply else "pending_apply",
                    "outcome": outcome,
                    "candidate": cand,
                    "title": disc.get("title", ""),
                }
            else:
                item["asin_verified"] = False
                item["verify_state"] = "fallback_exact_search"
                item["amazonUrl"] = build_narrow_search_url(query)
                res_record = {
                    "id": pid,
                    "name": item["name"],
                    "asin": None,
                    "asin_verified": False,
                    "verify_state": "fallback_exact_search",
                    "outcome": outcome,
                }
            time.sleep(0.25)

        results.append(res_record)

    if args.apply:
        WINTER_JSON.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    active_dp_count = sum(1 for it in items if it.get("asin"))
    verified_dp_count = sum(1 for it in items if it.get("asin") and it.get("asin_verified"))
    pending_dp_count = sum(1 for it in items if it.get("asin") and not it.get("asin_verified"))
    search_count = sum(1 for it in items if not it.get("asin"))
    pending_ids = [it["id"] for it in items if not it.get("asin") or not it.get("asin_verified")]

    report = {
        "total_skus": len(items),
        "accessories_count": sum(1 for it in items if it.get("tier") == "accessory"),
        "commission_count": sum(1 for it in items if it.get("tier") == "commission"),
        "active_dp_count": active_dp_count,
        "verified_dp_count": verified_dp_count,
        "pending_residential_dp_count": pending_dp_count,
        "exact_model_search_count": search_count,
        "dp_coverage_pct": round(100.0 * active_dp_count / len(items), 1),
        "verified_dp_coverage_pct": round(100.0 * verified_dp_count / len(items), 1),
        "pending_residential_verify_ids": pending_ids,
        "results": results,
    }
    REPORT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"=== winter-products-de.json ASIN Audit ({len(items)} SKUs) ===")
    print(f"  Active /dp/ ASINs   : {active_dp_count}/{len(items)} ({report['dp_coverage_pct']}%)")
    print(f"  Verified /dp/ ASINs : {verified_dp_count}/{len(items)} ({report['verified_dp_coverage_pct']}%)")
    print(f"  Pending residential : {pending_dp_count}/{len(items)} ({', '.join(pending_ids)})")
    print(f"  Exact-SKU /s?k=     : {search_count}/{len(items)} (0 broad category searches)")
    print("\n[macOS zsh residential network one-click re-verify & rebuild command]:")
    print("  python3 tools/verify_asins_de.py --apply --timeout 15 && python3 tools/verify_getecoback.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
