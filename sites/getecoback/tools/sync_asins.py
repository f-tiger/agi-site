#!/usr/bin/env python3
"""Automated ASIN Resolution, 5-Gate Verification & Self-Healing Pipeline.

Hard invariants:
1. Permanent storage veto: obeys tools/storage_veto.txt — zero lookup or links
   for energy storage, power stations, or Balkonkraftwerk.
2. Zero hallucinated ASINs: only live-fetched candidates passing all 5 gates
   are written; unverified, ambiguous, or anti-bot-blocked items remain null
   (/s?k=...&tag=getecoback-21 fallback). Never bypasses CAPTCHAs.
3. Atomic multi-file sync & --refresh self-healing: updates
   data/winter-products-de.json (both asin and amazonUrl),
   data/product-catalog.json (asin and asin_checked_at),
   MODEL_ASIN in tools/build_structure.py, and data/asin-sync-report.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import hashlib
import hmac
from html import unescape
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

import storage_veto

ROOT = Path(__file__).resolve().parents[1]
TAG = "getecoback-21"
ASIN_RE = re.compile(r"^B[0-9A-Z]{9}$")
INLINE_ASIN_RE = re.compile(r"/dp/(B[0-9A-Z]{9})(?:[/?#\"'\s<>]|$)")

# Deliberately unpinned family / no-Buy-Box entries documented in build_structure.py & verify_asins.py.
DELIBERATE_FAMILY_KEYS = {
    "AEG ChillFlex Pro",
    "Midea PortaSplit",
    "De'Longhi Pinguino PAC EX105",
}

ACCESSORY_NEGATIVE_TERMS = (
    "ersatzfilter",
    "filter-set",
    "filterset",
    "zubehör",
    "zubehoer",
    "schutzfolie",
    "staubbeutel",
    "vliesfilterbeutel",
    "filterbeutel",
    "staubsaugerbeutel",
    "filtertüte",
    "filtertüt",
    "vacuum nozzle",
    "düse für",
    "set für ",
    "passend für",
    "kompatibel mit",
    "geeignet für",
    "entkalker",
    "entkalkungskartusche",
    "adapter",
    "schutzhülle",
    "schutzhuelle",
    "abdeckung",
    "tragetasche",
    "ersatzlippe",
    "abziehlippe",
    "ersatzteile",
    "ersatz-set",
)

BRAND_ALIASES = {
    "de'longhi": ("delonghi", "de'longhi", "de longhi"),
    "delonghi": ("delonghi", "de'longhi", "de longhi"),
    "tado°": ("tado",),
    "tado": ("tado",),
    "kärcher": ("kärcher", "kaercher", "karcher"),
    "könighaus": ("könighaus", "koenighaus", "konighaus"),
    "fritz!": ("fritz", "avm"),
    "fritz": ("fritz", "avm"),
    "tfa dostmann": ("tfa", "dostmann"),
    "tp-link": ("tp-link", "tplink", "kasa"),
    "meaco": ("meaco", "meacodry"),
    "meacodry": ("meacodry", "meaco"),
    "tesa": ("tesa", "tesamoll"),
    "tesamoll": ("tesamoll", "tesa"),
    "eq-3": ("homematic", "homematic ip", "eq-3", "eq3"),
    "eq3": ("homematic", "homematic ip", "eq-3", "eq3"),
    "homematic": ("homematic", "homematic ip", "eq-3", "eq3"),
    "homematic ip": ("homematic", "homematic ip", "eq-3", "eq3"),
}

BOT_MARKERS = (
    "tut uns leid",
    "robot check",
    "geben sie die zeichen unten ein",
    "enter the characters you see below",
    "automated access to amazon data",
    "api-services-support@amazon.com",
    "captcha",
)

UNAVAILABLE_MARKERS = (
    "derzeit nicht verfügbar",
    "aktuell nicht verfügbar",
    "currently unavailable",
    "nicht mehr verfügbar",
    "seite wurde nicht gefunden",
    "looking for something?",
)


def _norm(text: str) -> str:
    return re.sub(r"[\W_]+", " ", (text or "").casefold()).strip()


def amazon_search_url(query: str) -> str:
    return "https://www.amazon.de/s?" + urllib.parse.urlencode({"k": query, "tag": TAG})


def amazon_dp_url(asin: str) -> str:
    return f"https://www.amazon.de/dp/{asin}?tag={TAG}"


# ---------------------------------------------------------------------------
# Provider Tier A: Official Amazon PA-API 5.0 (Stdlib AWS SigV4)
# ---------------------------------------------------------------------------

def _sign(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _signature_key(secret_key: str, date_stamp: str, region: str, service: str) -> bytes:
    k_date = _sign(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    k_region = _sign(k_date, region)
    k_service = _sign(k_region, service)
    return _sign(k_service, "aws4_request")


def paapi_sign_headers(
    payload_bytes: bytes,
    access_key: str,
    secret_key: str,
    target: str,
    amz_date: str | None = None,
    host: str = "webservices.amazon.de",
    region: str = "eu-west-1",
    service: str = "ProductAdvertisingAPI",
    path: str = "/paapi5/searchitems",
) -> dict[str, str]:
    now = dt.datetime.now(dt.timezone.utc)
    amz_date = amz_date or now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = amz_date[:8]
    content_encoding = "amz-1.0"
    content_type = "application/json; charset=utf-8"
    payload_hash = hashlib.sha256(payload_bytes).hexdigest()

    canonical_headers = (
        f"content-encoding:{content_encoding}\n"
        f"content-type:{content_type}\n"
        f"host:{host}\n"
        f"x-amz-date:{amz_date}\n"
        f"x-amz-target:{target}\n"
    )
    signed_headers = "content-encoding;content-type;host;x-amz-date;x-amz-target"
    canonical_request = "\n".join([
        "POST",
        path,
        "",
        canonical_headers,
        signed_headers,
        payload_hash,
    ])
    credential_scope = f"{date_stamp}/{region}/{service}/aws4_request"
    string_to_sign = "\n".join([
        "AWS4-HMAC-SHA256",
        amz_date,
        credential_scope,
        hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
    ])
    signing_key = _signature_key(secret_key, date_stamp, region, service)
    signature = hmac.new(signing_key, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
    authorization = (
        f"AWS4-HMAC-SHA256 Credential={access_key}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )
    return {
        "content-encoding": content_encoding,
        "content-type": content_type,
        "host": host,
        "x-amz-date": amz_date,
        "x-amz-target": target,
        "Authorization": authorization,
    }


class PaapiClient:
    def __init__(self, access_key: str, secret_key: str, partner_tag: str = TAG):
        self.access_key = access_key
        self.secret_key = secret_key
        self.partner_tag = partner_tag

    def _post(self, path: str, target: str, body: dict) -> dict:
        payload = json.dumps(body, separators=(",", ":")).encode("utf-8")
        headers = paapi_sign_headers(
            payload_bytes=payload,
            access_key=self.access_key,
            secret_key=self.secret_key,
            target=target,
            path=path,
        )
        req = urllib.request.Request(
            f"https://webservices.amazon.de{path}",
            data=payload,
            headers=headers,
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def search_items(self, keywords: str) -> list[dict]:
        data = self._post(
            "/paapi5/searchitems",
            "com.amazon.paapi5.v1.ProductAdvertisingAPIv1.SearchItems",
            {
                "Keywords": keywords,
                "PartnerTag": self.partner_tag,
                "PartnerType": "Associates",
                "Marketplace": "www.amazon.de",
                "ItemCount": 5,
                "Resources": [
                    "ItemInfo.Title",
                    "ItemInfo.ByLineInfo",
                    "ItemInfo.ManufactureInfo",
                    "ItemInfo.ExternalIds",
                    "Offers.Listings.Availability.Type",
                ],
            },
        )
        items = (data.get("SearchResult") or {}).get("Items") or []
        results = []
        for item in items:
            asin = item.get("ASIN", "")
            title = (((item.get("ItemInfo") or {}).get("Title") or {}).get("DisplayValue")) or ""
            mfg = (((item.get("ItemInfo") or {}).get("ManufactureInfo") or {}).get("ItemPartNumber") or {}).get("DisplayValue") or ""
            eans = ((((item.get("ItemInfo") or {}).get("ExternalIds") or {}).get("EANs") or {}).get("DisplayValues")) or []
            listings = ((item.get("Offers") or {}).get("Listings")) or []
            has_offer = bool(listings)
            results.append({
                "asin": asin,
                "status": 200 if title else 404,
                "title": title,
                "details": " ".join([mfg, *eans]).strip(),
                "available": has_offer,
                "source": "paapi5",
            })
        return results

    def get_item(self, asin: str) -> dict:
        try:
            data = self._post(
                "/paapi5/getitems",
                "com.amazon.paapi5.v1.ProductAdvertisingAPIv1.GetItems",
                {
                    "ItemIds": [asin],
                    "PartnerTag": self.partner_tag,
                    "PartnerType": "Associates",
                    "Marketplace": "www.amazon.de",
                    "Resources": [
                        "ItemInfo.Title",
                        "ItemInfo.ManufactureInfo",
                        "ItemInfo.ExternalIds",
                        "Offers.Listings.Availability.Type",
                    ],
                },
            )
        except urllib.error.HTTPError as exc:
            return {"asin": asin, "status": exc.code, "title": "", "details": "", "available": False, "source": "paapi5"}
        items = (data.get("ItemsResult") or {}).get("Items") or []
        if not items:
            return {"asin": asin, "status": 404, "title": "", "details": "", "available": False, "source": "paapi5"}
        item = items[0]
        title = (((item.get("ItemInfo") or {}).get("Title") or {}).get("DisplayValue")) or ""
        mfg = (((item.get("ItemInfo") or {}).get("ManufactureInfo") or {}).get("ItemPartNumber") or {}).get("DisplayValue") or ""
        eans = ((((item.get("ItemInfo") or {}).get("ExternalIds") or {}).get("EANs") or {}).get("DisplayValues")) or []
        listings = ((item.get("Offers") or {}).get("Listings")) or []
        return {
            "asin": asin,
            "status": 200 if title else 404,
            "title": title,
            "details": " ".join([mfg, *eans]).strip(),
            "available": bool(listings),
            "source": "paapi5",
        }


# ---------------------------------------------------------------------------
# Gate 1..5 Deterministic Verifier
# ---------------------------------------------------------------------------

def extract_organic_asins_from_search_html(search_html: str) -> list[str]:
    """Gate 1: Strip sponsored result cards before extracting organic ASINs."""
    asins: list[str] = []
    seen: set[str] = set()
    # Split by data-asin search result blocks so each card can be inspected independently.
    card_starts = [m.start() for m in re.finditer(r'<div\b[^>]*\bdata-component-type="s-search-result"[^>]*>', search_html, re.I)]
    if not card_starts:
        card_starts = [m.start() for m in re.finditer(r'<div\b[^>]*\bdata-asin="B[0-9A-Z]{9}"[^>]*>', search_html)]
    for idx, start in enumerate(card_starts):
        end = card_starts[idx + 1] if idx + 1 < len(card_starts) else len(search_html)
        card = search_html[start:end]
        tag_head = card.split(">", 1)[0]
        asin_m = re.search(r'\bdata-asin="(B[0-9A-Z]{9})"', tag_head)
        if not asin_m:
            continue
        asin = asin_m.group(1)
        if is_sponsored_card_html(card):
            continue
        if asin not in seen:
            seen.add(asin)
            asins.append(asin)
    return asins


def is_sponsored_card_html(card_html: str) -> bool:
    low = card_html.casefold()
    if "adholder" in low or 'data-component-type="sp-sponsored-result"' in low:
        return True
    if "s-sponsored-label-info-icon" in low or "puis-sponsored-label-text" in low:
        return True
    if re.search(r">\s*gesponsert\s*<", low) or re.search(r'\baria-label="gesponsert', low):
        return True
    return False


def parse_dp_html(status: int, html: str) -> dict:
    """Extract #productTitle, details text, bot block status, and availability from /dp/ HTML."""
    low = (html or "").casefold()
    title = ""
    m = re.search(r'id=["\']productTitle["\'][^>]*>(.*?)</span>', html or "", re.S | re.I)
    if m:
        title = re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip()
    is_bot = status in (429, 503) or (not title and any(marker in low for marker in BOT_MARKERS))
    details_chunks = []
    for sec_id in ("productDetails", "detailBullets_feature_div", "prodDetails", "technicalSpecifications_section_1"):
        sec = re.search(rf'id=["\']{sec_id}["\'][^>]*>(.*?)</(?:div|table)>', html or "", re.S | re.I)
        if sec:
            details_chunks.append(unescape(re.sub(r"<[^>]+>", " ", sec.group(1))))
    details = re.sub(r"\s+", " ", " ".join(details_chunks)).strip()
    buybox_unavailable = False
    avail_m = re.search(r'id=["\']availability["\'][^>]*>(.*?)</div>', html or "", re.S | re.I)
    if avail_m:
        avail_txt = unescape(re.sub(r"<[^>]+>", " ", avail_m.group(1))).casefold()
        if any(u in avail_txt for u in UNAVAILABLE_MARKERS):
            buybox_unavailable = True
    if status == 404 or (status == 200 and not title and not is_bot):
        buybox_unavailable = True
    return {
        "status": status,
        "title": title,
        "details": details,
        "is_bot": is_bot,
        "unavailable": buybox_unavailable,
    }


def _extract_negative_sibling_tokens(variant: str) -> list[str]:
    """Parse 'nicht X oder Y' clauses from reviewed product-catalog variants."""
    negatives: list[str] = []
    if not variant:
        return negatives
    for clause in re.findall(r"\bnicht\s+([^.;]+)", variant, flags=re.I):
        for part in re.split(r"\boder\b|,", clause, flags=re.I):
            cleaned = part.strip()
            if cleaned:
                negatives.append(cleaned)
    return negatives


def _clean_model_head(name: str) -> str:
    """Strip explanatory subtitle tails like ': Einzelkopf oder KE100 KIT?' or '· Artikel 20003120'."""
    head = re.split(r"\s*[:·]\s*", name or "", maxsplit=1)[0]
    head = re.sub(r"\s*[–—-]\s*(?:Set\b.*)$", "", head, flags=re.I)
    return head.strip()


def build_concise_model_query(spec: dict) -> str:
    """Synthesize concise 'brand + core model' fallback query when verbose query yields <2 hits."""
    brand = (spec.get("brand") or "").strip()
    head = _clean_model_head(spec.get("name", ""))
    head = re.sub(r"\[([^\]]+)\]", r" \1 ", head)
    head = re.sub(r"[°®™!]", " ", head)
    head = re.sub(r"\s+", " ", head).strip()
    if brand and not _brand_matches(brand, f" {_norm(head)} "):
        return f"{brand} {head}".strip()
    return head


def _extract_required_discriminators(spec: dict) -> tuple[list[str], list[str]]:
    """Build required model/capacity tokens from canonical name and conflicting sibling tokens for Gate 3."""
    clean_name = _clean_model_head(spec.get("name", ""))
    brand_words = set()
    brand = (spec.get("brand") or "").casefold().strip()
    if not brand and clean_name:
        clean_words = _norm(clean_name).split()
        if len(clean_words) >= 2 and f"{clean_words[0]} {clean_words[1]}" in BRAND_ALIASES:
            brand = f"{clean_words[0]} {clean_words[1]}"
        elif clean_words:
            brand = clean_words[0]
    if brand:
        brand_words.update(_norm(brand).split())
        for alias in BRAND_ALIASES.get(brand, ()):
            brand_words.update(_norm(alias).split())

    generic_words = {
        "luftentfeuchter", "luftreiniger", "ventilator", "turmventilator", "akku",
        "thermo", "hygrometer", "digitales", "analog", "einzelgerät", "einzelgeraet",
        "wasserkocher", "glas", "tee", "heissluftfritteuse", "kontaktgrill", "multigrill",
        "kompakt", "heizkörper", "heizkoerper", "thermostat", "smartes", "smart",
        "infrarotheizung", "weiß", "weiss", "schwarz", "black", "mit", "ohne", "oder",
        "für", "fuer", "set", "serie", "artikel", "eu", "adsorptionsentfeuchter",
        "steckdosen", "steckdosenthermostat", "wärmezudecke", "waermezudecke",
        "comfort", "edition", "line", "signature", "nordic", "purease", "deluxe",
    }

    required: list[str] = []
    # 1. Explicit capacity tokens from canonical model name (e.g. 12L, 20L, 25L, 600 W)
    for cap in re.findall(r"\b(\d+(?:[.,]\d+)?)\s*(l|liter|w|watt|btu|k)\b", clean_name, flags=re.I):
        num = cap[0].replace(",", ".")
        unit = cap[1].lower()[0]
        required.append(f"CAP:{num}:{unit}")

    # 2. Alphanumeric model codes & distinctive family tokens from canonical clean_name
    name_without_brackets = re.sub(r"\[[^\]]*\]", " ", clean_name)
    raw_tokens = re.findall(r"[A-Za-z0-9ÄÖÜäöüß]+(?:[-./][A-Za-z0-9ÄÖÜäöüß]+)*", name_without_brackets)
    for tok in raw_tokens:
        low = tok.casefold()
        norm_tok = _norm(tok)
        if not norm_tok or norm_tok in brand_words or norm_tok in generic_words:
            continue
        if re.fullmatch(r"\d+", norm_tok) and len(norm_tok) == 1:
            continue
        if low in ("l", "w", "bk", "de", "p", "v", "s"):
            continue
        # Skip sub-measurement ratios like 17/4/20 or 20/5/22 when WD 3 / WD 4 P series already discriminates
        if re.fullmatch(r"v?-?\d+/\d+/\d+", low):
            continue
        if tok not in required and norm_tok not in {_norm(r) for r in required if not r.startswith("CAP:")}:
            required.append(tok)

    # 3. Pair numbered series like "SC 3", "WD 4 P", "WV 2", "TTK 53 E", "HD 75", "WK 3418", "KG 2394", "Dry 4000", "Air 4000", "Core 300S", "Guard S1"
    for series in re.findall(
        r"\b((?:SC|WD|WV|TTK|LR|WK|KG|HD|BN)\s*\d+(?:\s*[A-Z])?|(?:Dry|Air)\s*\d+[A-Za-z]?|Core\s*\d+[A-Za-z]?|Guard\s*[A-Z]\d+)\b",
        clean_name,
        flags=re.I,
    ):
        required.append(f"SERIES:{_norm(series)}")

    # 4. Sibling negative guards (strictly prevent Core 300S vs 300S Pro / Core 300, Air 4000 vs 4000i, Anna vs Anna big, etc.)
    q_low = (clean_name + " " + spec.get("query", "")).casefold()
    name_low = f" {_norm(clean_name)} "
    negatives = _extract_negative_sibling_tokens(spec.get("variant", ""))

    if "starter kit" in q_low or "bridge" in q_low:
        if "starter" not in {_norm(r) for r in required}:
            required.append("starter")
    if "einzelkopf" in q_low and "ohne hub" in q_low:
        negatives.extend(["starter kit", "ke100 kit"])
    if "[+m]" in clean_name.casefold() or "+m" in spec.get("query", "").casefold():
        required.append("MATTER_OR_PLUS_M")
    if "arete one" in name_low:
        negatives.extend(["arete two", "meacodry abc"])
    if "arete two" in name_low:
        negatives.extend(["arete one", "meacodry abc"])
    if " core 300s " in name_low and " pro " not in name_low:
        negatives.extend(["300s pro", "core 200s", "core 400s", "core 600s", "core mini"])
    if " air 4000 " in name_low and " 4000i " not in name_low:
        negatives.extend(["air 4000i", "air 2000", "air 6000"])
    if " dry 4000 " in name_low:
        negatives.extend(["dry 2000", "dry 1000"])
    for base_model in ("anna", "sam", "peter", "roger"):
        if f" {base_model} " in name_low:
            if " little " not in name_low:
                negatives.append(f"{base_model} little")
            if " big " not in name_low:
                negatives.append(f"{base_model} big")

    return required, negatives


def _brand_matches(brand: str, haystack_norm: str) -> bool:
    if not brand:
        return True
    b_low = brand.casefold().strip()
    candidates = BRAND_ALIASES.get(b_low, (_norm(b_low),))
    return any(_norm(alias) in haystack_norm for alias in candidates if _norm(alias))


def _capacity_matches(num: str, unit: str, haystack: str) -> tuple[bool, str | None]:
    num_de = num.replace(".", ",")
    if unit == "l":
        pat = rf"\b(?:{re.escape(num)}|{re.escape(num_de)})\s*(?:l|liter)\b"
        if not re.search(pat, haystack, flags=re.I):
            return False, f"missing capacity {num}L"
        if "." not in num:
            found_caps = {m.group(1) for m in re.finditer(r"\b(\d{1,2})\s*(?:l|liter)\b", haystack, flags=re.I)}
            siblings = {"8", "10", "12", "16", "18", "20", "25", "30"} - {num}
            if num not in found_caps and (found_caps & siblings):
                return False, f"conflicting capacity {sorted(found_caps & siblings)}"
    elif unit == "w":
        pat = rf"\b{re.escape(num)}\s*(?:w|watt)\b"
        if not re.search(pat, haystack, flags=re.I):
            return False, f"missing wattage {num}W"
    elif unit == "k":
        pat = rf"\b{re.escape(num)}\s*k\b|\b{int(float(num) * 1000)}\s*btu\b"
        if not re.search(pat, haystack, flags=re.I):
            return False, f"missing rating {num}K"
    return True, None


def verify_candidate(spec: dict, page_info: dict, veto_patterns=None) -> tuple[bool, str, dict]:
    """Run all 5 deterministic verification gates on a fetched candidate."""
    veto_patterns = veto_patterns or storage_veto.load()
    gates = {
        "gate1_non_sponsored": not bool(page_info.get("sponsored", False)),
        "gate2_live_dp_200": False,
        "gate3_brand_and_variant": False,
        "gate4_not_accessory": False,
        "gate5_storage_veto": False,
    }

    spec_blob = " ".join(str(spec.get(k, "")) for k in ("id", "name", "brand", "variant", "query"))
    if storage_veto.is_storage(spec_blob, veto_patterns):
        return False, "gate5_storage_veto_on_spec", gates

    if not gates["gate1_non_sponsored"]:
        return False, "gate1_sponsored_result", gates

    status = page_info.get("status", 0)
    title = (page_info.get("title") or "").strip()
    details = (page_info.get("details") or "").strip()
    if status != 200 or not title or page_info.get("is_bot") or page_info.get("unavailable"):
        reason = f"gate2_failed(status={status},bot={bool(page_info.get('is_bot'))},unavail={bool(page_info.get('unavailable'))},title={bool(title)})"
        return False, reason, gates
    if any(b in title.casefold() for b in BOT_MARKERS):
        return False, "gate2_bot_title", gates
    gates["gate2_live_dp_200"] = True

    if storage_veto.is_storage(f"{title} {details}", veto_patterns):
        return False, "gate5_storage_veto_on_listing", gates
    gates["gate5_storage_veto"] = True

    spec_low = spec_blob.casefold()
    target_is_accessory = any(term in spec_low for term in ACCESSORY_NEGATIVE_TERMS)
    title_low = title.casefold()
    if not target_is_accessory:
        hit_acc = next((term for term in ACCESSORY_NEGATIVE_TERMS if term in title_low), None)
        if hit_acc:
            return False, f"gate4_accessory_rejected({hit_acc})", gates
    gates["gate4_not_accessory"] = True

    combined = f"{title} {details}"
    combined_norm = f" {_norm(combined)} "
    title_norm = f" {_norm(title)} "
    combined_compact = re.sub(r"[\W_]+", "", combined.casefold())

    brand = spec.get("brand") or (_clean_model_head(spec.get("name", "")).split()[0] if spec.get("name") else "")
    if not _brand_matches(brand, combined_norm):
        return False, f"gate3_brand_mismatch({brand})", gates

    required, negatives = _extract_required_discriminators(spec)
    req_norms = {_norm(r) for r in required if not r.startswith(("CAP:", "SERIES:", "MATTER_"))}
    # Check negative sibling conflicts against product title first (details often say "Auch erhältlich als Roger big")
    for neg in negatives:
        neg_norm = _norm(neg)
        if not neg_norm or neg_norm in req_norms:
            continue
        if f" {neg_norm} " in title_norm:
            stripped_check = title_norm
            for rn in sorted(req_norms, key=len, reverse=True):
                if neg_norm in rn and rn != neg_norm:
                    stripped_check = stripped_check.replace(f" {rn} ", " ")
            if f" {neg_norm} " in stripped_check:
                return False, f"gate3_negative_variant_conflict({neg})", gates

    spec_head_low = f"{spec.get('name', '')} {spec.get('variant', '')}".casefold()
    for sub_mod in ("upright", "deluxe"):
        if f" {sub_mod} " in title_norm and sub_mod not in spec_head_low:
            return False, f"gate3_unexpected_subvariant({sub_mod})", gates
    if ("multi & up" in title.casefold() or "multi &amp; up" in title.casefold()) and "& up" not in spec_head_low:
        return False, "gate3_unexpected_subvariant(multi_and_up)", gates

    for req in required:
        if req == "MATTER_OR_PLUS_M":
            if "+m" not in title.casefold() and "matter" not in combined.casefold():
                return False, "gate3_missing_matter_plus_m", gates
        elif req.startswith("CAP:"):
            _, num, unit = req.split(":")
            ok, why = _capacity_matches(num, unit, combined)
            if not ok:
                return False, f"gate3_{why}", gates
        elif req.startswith("SERIES:"):
            series_norm = req.split(":", 1)[1]
            series_compact = series_norm.replace(" ", "")
            if f" {series_norm} " not in combined_norm and series_compact not in combined_compact:
                return False, f"gate3_series_mismatch({series_norm})", gates
            parts = series_norm.split()
            if len(parts) >= 2 and re.fullmatch(r"\d+[a-z]?", parts[1]):
                prefix, code = parts[0], parts[1]
                title_codes = {
                    m.group(1)
                    for m in re.finditer(rf"\b{re.escape(prefix)}\s*(\d+[a-z]?)\b", title_norm)
                }
                if title_codes and code not in title_codes:
                    return False, f"gate3_conflicting_series({prefix} {sorted(title_codes)})", gates
        else:
            rn = _norm(req)
            rc = re.sub(r"[\W_]+", "", req.casefold())
            if not rn:
                continue
            is_pure_long_article_num = rc.isdigit() and len(rc) >= 7
            matched = (f" {rn} " in combined_norm) or (len(rc) >= 4 and rc in combined_compact)
            if not matched and ("-" in req or "/" in req):
                subparts = [_norm(p) for p in re.split(r"[-./]+", req) if len(_norm(p)) >= 3]
                if subparts and all((f" {p} " in combined_norm) or (len(p) >= 4 and p in combined_compact) for p in subparts):
                    matched = True
            if not matched and rc in ("adsorptionsluftentfeuchter", "adsorptionsentfeuchter"):
                if ("adsorptionsluftentfeuchter" in combined_compact) or ("adsorptionsentfeuchter" in combined_compact) or (
                    "adsorptions" in combined_compact and "entfeuchter" in combined_compact
                ):
                    matched = True
            if not matched and not is_pure_long_article_num:
                return False, f"gate3_missing_token({req})", gates

    gates["gate3_brand_and_variant"] = True
    return True, "verified", gates


# ---------------------------------------------------------------------------
# Provider Tier B: Persistent Node Playwright Real Google Chrome (de-DE) + SERP
# ---------------------------------------------------------------------------

class BrowserResolver:
    def __init__(self, use_circuit_breaker: bool = True, timeout_ms: int = 20000):
        self.use_circuit_breaker = use_circuit_breaker
        self.timeout_ms = timeout_ms
        self._proc = None
        self._dp_cache: dict[str, dict] = {}
        self._search_cache: dict[str, list[str]] = {}
        self.amazon_consecutive_blocks = 0
        self.serp_consecutive_empty = 0
        self.amazon_blocked = False
        self.serp_blocked = False

    def __enter__(self):
        import subprocess
        worker_script = Path(__file__).resolve().parent / "sync_asins_browser.mjs"
        self._proc = subprocess.Popen(
            ["node", str(worker_script)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=sys.stderr,
            text=True,
            bufsize=1,
        )
        return self

    def __exit__(self, exc_type, exc, tb):
        if self._proc is not None:
            try:
                if self._proc.stdin:
                    self._proc.stdin.write(json.dumps({"cmd": "quit"}) + "\n")
                    self._proc.stdin.flush()
                self._proc.wait(timeout=5)
            except Exception:
                self._proc.kill()
            finally:
                self._proc = None

    def _rpc(self, payload: dict) -> dict:
        if self._proc is None or self._proc.stdin is None or self._proc.stdout is None:
            return {}
        try:
            self._proc.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
            self._proc.stdin.flush()
            line = self._proc.stdout.readline()
            return json.loads(line) if line else {}
        except Exception as exc:
            return {"error": str(exc)[:120]}

    def fetch_dp(self, asin: str) -> dict:
        if asin in self._dp_cache:
            return self._dp_cache[asin]
        if self.use_circuit_breaker and self.amazon_blocked:
            info = {
                "asin": asin,
                "status": 503,
                "title": "",
                "details": "",
                "is_bot": True,
                "unavailable": False,
                "sponsored": False,
                "source": "chromium_circuit_breaker_503",
            }
            self._dp_cache[asin] = info
            return info
        import time
        time.sleep(1.1)
        parsed = self._rpc({"cmd": "fetch_dp", "asin": asin})
        if not parsed or "status" not in parsed:
            parsed = {
                "asin": asin,
                "status": 0,
                "title": "",
                "details": parsed.get("error", ""),
                "is_bot": False,
                "unavailable": False,
                "sponsored": False,
                "source": "chromium_dp_error",
            }
        if parsed.get("is_bot"):
            self.amazon_consecutive_blocks += 1
            if self.use_circuit_breaker and self.amazon_consecutive_blocks >= 5:
                self.amazon_blocked = True
        elif parsed.get("status") == 200:
            self.amazon_consecutive_blocks = 0
        self._dp_cache[asin] = parsed
        return parsed

    def _amz_search_once(self, query: str) -> list[str]:
        if query in self._search_cache:
            return self._search_cache[query]
        if self.use_circuit_breaker and self.amazon_blocked:
            return []
        import time
        time.sleep(1.1)
        res = self._rpc({"cmd": "search_amz", "query": query})
        if res.get("is_bot"):
            self.amazon_consecutive_blocks += 1
            if self.use_circuit_breaker and self.amazon_consecutive_blocks >= 5:
                self.amazon_blocked = True
            self._search_cache[query] = []
            return []
        asins = [a for a in (res.get("asins") or []) if ASIN_RE.fullmatch(a)]
        if asins:
            self.amazon_consecutive_blocks = 0
        self._search_cache[query] = asins[:6]
        return self._search_cache[query]

    def discover_candidates(self, query: str, candidate_hint: str | None = None, concise_query: str | None = None) -> list[str]:
        candidates: list[str] = []
        if candidate_hint and ASIN_RE.fullmatch(candidate_hint):
            candidates.append(candidate_hint)

        # Tier 1: Full query on Amazon.de organic search (EU cookies accepted, sponsored stripped)
        for asin in self._amz_search_once(query):
            if asin not in candidates:
                candidates.append(asin)

        # Tier 2a: Concise "brand + core model" fallback on Amazon.de when verbose query yields < 2 hits
        if len(candidates) < 2 and concise_query and concise_query.casefold() != query.casefold():
            for asin in self._amz_search_once(concise_query):
                if asin not in candidates:
                    candidates.append(asin)

        # Tier 2b: Bing de-DE (&u=a1<base64> + direct /dp/) & DuckDuckGo HTML SERP fallback
        if len(candidates) < 2 and not (self.use_circuit_breaker and self.serp_blocked):
            import time
            time.sleep(0.8)
            serp_q = concise_query or query
            res = self._rpc({"cmd": "search_serp", "query": serp_q})
            found_serp = 0
            for asin in (res.get("asins") or []):
                if ASIN_RE.fullmatch(asin) and asin not in candidates:
                    candidates.append(asin)
                    found_serp += 1
            if found_serp == 0:
                self.serp_consecutive_empty += 1
                if self.use_circuit_breaker and self.serp_consecutive_empty >= 15:
                    self.serp_blocked = True
            else:
                self.serp_consecutive_empty = 0

        return candidates[:6]


# ---------------------------------------------------------------------------
# Atomic File Readers & Writers
# ---------------------------------------------------------------------------

def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def load_model_asin_from_structure(structure_text: str) -> dict[str, str]:
    m = re.search(r"MODEL_ASIN\s*=\s*\{(.*?)\n\}", structure_text, re.S)
    if not m:
        return {}
    entries = {}
    for row in re.finditer(r'"([^"]+)"\s*:\s*"([A-Z0-9]*)"', m.group(1)):
        entries[row.group(1)] = row.group(2)
    return entries


def update_model_asin_in_structure(structure_text: str, updates: dict[str, str]) -> str:
    out = structure_text
    for model_name, new_asin in updates.items():
        if model_name in DELIBERATE_FAMILY_KEYS:
            continue
        pat = re.escape(f'"{model_name}": "') + r'[A-Z0-9]*"'
        out, _ = re.subn(pat, f'"{model_name}": "{new_asin}"', out, count=1)
    return out


def collect_kategorie_queries(site_dir: Path) -> list[dict]:
    items = []
    seen = set()
    for path in sorted(glob.glob(str(site_dir / "kategorie" / "*.html"))):
        html = Path(path).read_text(encoding="utf-8")
        for m in re.finditer(r'https://www\.amazon\.de/s\?k=([^"\'&<>\s#]+)&(?:amp;)?tag=getecoback-21', html):
            q = urllib.parse.unquote_plus(m.group(1)).strip()
            if q and q.casefold() not in seen:
                seen.add(q.casefold())
                items.append({"file": os.path.relpath(path, site_dir.parent), "query": q})
    return items


# ---------------------------------------------------------------------------
# Sync & Refresh Orchestrator
# ---------------------------------------------------------------------------

def sync_all(
    root: Path = ROOT,
    use_browser: bool = False,
    refresh: bool = False,
    apply_changes: bool = False,
    today: dt.date | None = None,
    use_circuit_breaker: bool = True,
    only_catalog: bool = False,
    paapi_client: PaapiClient | None = None,
    browser_resolver=None,
) -> dict:
    today = today or dt.datetime.now(dt.timezone.utc).date()
    today_iso = today.isoformat()
    veto = storage_veto.load()

    winter_path = root / "data" / "winter-products-de.json"
    catalog_path = root / "data" / "product-catalog.json"
    structure_path = root / "tools" / "build_structure.py"
    report_path = root / "data" / "asin-sync-report.json"

    winter_items = json.loads(winter_path.read_text(encoding="utf-8"))
    catalog_data = json.loads(catalog_path.read_text(encoding="utf-8"))
    structure_text = structure_path.read_text(encoding="utf-8") if structure_path.exists() else ""
    model_asins = load_model_asin_from_structure(structure_text)
    kategorie_queries = collect_kategorie_queries(root / "site") if (root / "site").exists() else []

    if paapi_client is None:
        ak = os.environ.get("AMAZON_PAAPI_ACCESS_KEY", "").strip()
        sk = os.environ.get("AMAZON_PAAPI_SECRET_KEY", "").strip()
        if ak and sk:
            paapi_client = PaapiClient(ak, sk, TAG)

    owns_browser = False
    if browser_resolver is None and use_browser and paapi_client is None:
        browser_resolver = BrowserResolver(use_circuit_breaker=use_circuit_breaker)
        browser_resolver.__enter__()
        owns_browser = True

    records = []
    stats = {
        "resolved_new": 0,
        "already_verified": 0,
        "pending_residential_probe": 0,
        "reverted_dead": 0,
        "kept_search_fallback": 0,
        "skipped_deliberate_family": 0,
    }
    structure_updates: dict[str, str] = {}

    try:
        def resolve_one(
            source_name: str,
            spec: dict,
            current_asin: str | None,
            candidate_hint: str | None = None,
            currently_verified: bool = True,
        ):
            nonlocal stats
            # Storage veto check first
            if storage_veto.is_storage(f"{spec.get('name', '')} {spec.get('query', '')}", veto):
                return None, "vetoed_storage", {}

            # Existing ASIN handling
            if current_asin:
                if not refresh:
                    if not currently_verified:
                        stats["pending_residential_probe"] += 1
                        return current_asin, "pending_residential_probe", {}
                    stats["already_verified"] += 1
                    return current_asin, "already_verified", {}
                # --refresh mode: verify existing ASIN is still live (only revert on confirmed 404/unavailable/gate mismatch, NOT on 503 bot-wall)
                info = None
                if paapi_client:
                    info = paapi_client.get_item(current_asin)
                elif browser_resolver:
                    info = browser_resolver.fetch_dp(current_asin)
                if info is None or info.get("is_bot") or info.get("status") in (0, 429, 503):
                    if not currently_verified:
                        stats["pending_residential_probe"] += 1
                        return current_asin, "pending_residential_probe", info or {}
                    stats["already_verified"] += 1
                    return current_asin, "refresh_inconclusive_bot_block_kept", info or {}
                if info.get("status") == 404 or info.get("unavailable"):
                    stats["reverted_dead"] += 1
                    return None, f"reverted_dead(status={info.get('status')},unavail={info.get('unavailable')})", info
                ok, reason, gates = verify_candidate(spec, info, veto)
                if not ok:
                    stats["reverted_dead"] += 1
                    return None, f"reverted_failed_verification({reason})", {"info": info, "gates": gates}
                stats["already_verified"] += 1
                return current_asin, "refresh_verified_ok", {"info": info, "gates": gates}

            # Missing ASIN resolution
            if paapi_client:
                for cand in paapi_client.search_items(spec["query"]):
                    asin = cand.get("asin", "")
                    if not ASIN_RE.fullmatch(asin):
                        continue
                    page_info = {
                        "status": cand["status"],
                        "title": cand["title"],
                        "details": cand.get("details", ""),
                        "is_bot": False,
                        "unavailable": not cand.get("available", True),
                        "sponsored": False,
                    }
                    ok, reason, gates = verify_candidate(spec, page_info, veto)
                    if ok:
                        stats["resolved_new"] += 1
                        return asin, "resolved_paapi5", {"title": cand["title"], "gates": gates}

            if browser_resolver:
                concise_q = build_concise_model_query(spec)
                cands = browser_resolver.discover_candidates(
                    spec["query"],
                    candidate_hint=candidate_hint,
                    concise_query=concise_q,
                )
                last_reason = "no_organic_candidates_discovered"
                last_meta: dict = {
                    "concise_query": concise_q,
                    "amazon_blocked": getattr(browser_resolver, "amazon_blocked", False),
                    "serp_blocked": getattr(browser_resolver, "serp_blocked", False),
                }
                for asin in cands:
                    if source_name == "product-catalog.json" and asin in catalog_assigned_asins:
                        last_reason = f"{asin}:already_assigned_to_sibling_catalog_model"
                        continue
                    dp_info = browser_resolver.fetch_dp(asin)
                    ok, reason, gates = verify_candidate(spec, dp_info, veto)
                    last_reason = f"{asin}:{reason}"
                    last_meta = {
                        "candidate": asin,
                        "concise_query": concise_q,
                        "title": dp_info.get("title", ""),
                        "status": dp_info.get("status"),
                        "gates": gates,
                    }
                    if ok:
                        stats["resolved_new"] += 1
                        print(f"[sync_asins] + RESOLVED [{source_name}] {spec.get('name')} -> {asin} ({dp_info.get('title', '')[:72]})", file=sys.stderr)
                        return asin, "resolved_browser_5gate", last_meta
                stats["kept_search_fallback"] += 1
                print(f"[sync_asins] - FALLBACK [{source_name}] {spec.get('name')} ({last_reason})", file=sys.stderr)
                return None, last_reason, last_meta

            stats["kept_search_fallback"] += 1
            return None, "no_live_provider_enabled", {}

        catalog_assigned_asins: set[str] = {
            p["asin"] for p in catalog_data.get("products", []) if p.get("asin")
        }

        # 1. Process data/winter-products-de.json
        for item in winter_items:
            spec = {
                "id": item["id"],
                "name": item["name"],
                "brand": item["name"].split()[0],
                "variant": "",
                "query": item["query"],
            }
            cur_ver = bool(item.get("asin_verified", True)) if item.get("asin") else False
            if only_catalog:
                cur_asin = item.get("asin")
                if cur_asin:
                    if cur_ver:
                        stats["already_verified"] += 1
                        outcome = "already_verified"
                    else:
                        stats["pending_residential_probe"] += 1
                        outcome = "pending_residential_probe"
                else:
                    stats["kept_search_fallback"] += 1
                    outcome = "skipped_only_catalog"
                meta = {}
                new_asin = cur_asin
            else:
                hint = (item.get("review") or {}).get("candidate") if not item.get("asin") else None
                finding = ((item.get("review") or {}).get("finding") or "").casefold()
                if "konflikt" in finding or "einzelkopf statt" in finding:
                    hint = None
                new_asin, outcome, meta = resolve_one(
                    "winter-products-de.json",
                    spec,
                    item.get("asin"),
                    candidate_hint=hint,
                    currently_verified=cur_ver,
                )
                if outcome in ("resolved_paapi5", "resolved_browser_5gate", "refresh_verified_ok"):
                    item["asin_verified"] = True
                    item["verify_state"] = "verified_live_200"
                elif new_asin is None:
                    item["asin_verified"] = False
                    item["verify_state"] = "fallback_exact_search"
                elif not cur_ver:
                    item["asin_verified"] = False
                    item["verify_state"] = "pending_residential_probe"
                if new_asin != item.get("asin"):
                    item["asin"] = new_asin
                    if new_asin:
                        item["amazonUrl"] = amazon_dp_url(new_asin)
                        item["linkStatus"] = "verified-de-offer"
                    else:
                        item["amazonUrl"] = amazon_search_url(item["query"])
                        item["linkStatus"] = "model-search"
            records.append({
                "source": "winter-products-de.json",
                "id": item["id"],
                "name": item["name"],
                "query": item["query"],
                "asin": item["asin"],
                "asin_verified": bool(item.get("asin_verified", False)),
                "verify_state": item.get("verify_state"),
                "url": item["amazonUrl"],
                "searchFallbackUrl": amazon_search_url(item["query"]),
                "outcome": outcome,
                "evidence": meta,
            })

        # 2. Process data/product-catalog.json
        for prod in catalog_data.get("products", []):
            new_asin, outcome, meta = resolve_one("product-catalog.json", prod, prod.get("asin"))
            if new_asin:
                catalog_assigned_asins.add(new_asin)
            if new_asin != prod.get("asin"):
                prod["asin"] = new_asin
                prod["asin_checked_at"] = today_iso if new_asin else None
            elif new_asin and refresh and outcome == "refresh_verified_ok":
                prod["asin_checked_at"] = today_iso
            records.append({
                "source": "product-catalog.json",
                "id": prod["id"],
                "name": prod["name"],
                "brand": prod["brand"],
                "query": prod["query"],
                "asin": prod.get("asin"),
                "url": amazon_dp_url(prod["asin"]) if prod.get("asin") else amazon_search_url(prod["query"]),
                "searchFallbackUrl": amazon_search_url(prod["query"]),
                "outcome": outcome,
                "evidence": meta,
            })

        # 3. Process MODEL_ASIN in tools/build_structure.py
        for model_name, cur_val in model_asins.items():
            if model_name in DELIBERATE_FAMILY_KEYS:
                stats["skipped_deliberate_family"] += 1
                records.append({
                    "source": "build_structure.py:MODEL_ASIN",
                    "id": model_name,
                    "name": model_name,
                    "query": model_name,
                    "asin": None,
                    "url": amazon_search_url(model_name),
                    "searchFallbackUrl": amazon_search_url(model_name),
                    "outcome": "skipped_deliberate_family_or_no_buybox",
                    "evidence": {},
                })
                continue
            cur_asin = cur_val if cur_val else None
            if only_catalog:
                if cur_asin:
                    stats["already_verified"] += 1
                    outcome = "already_verified"
                else:
                    stats["kept_search_fallback"] += 1
                    outcome = "skipped_only_catalog"
                new_asin, meta = cur_asin, {}
            else:
                spec = {"id": model_name, "name": model_name, "brand": model_name.split()[0], "variant": "", "query": model_name}
                new_asin, outcome, meta = resolve_one("build_structure.py:MODEL_ASIN", spec, cur_asin)
                if (new_asin or "") != cur_val:
                    structure_updates[model_name] = new_asin or ""
            records.append({
                "source": "build_structure.py:MODEL_ASIN",
                "id": model_name,
                "name": model_name,
                "query": model_name,
                "asin": new_asin,
                "url": amazon_dp_url(new_asin) if new_asin else amazon_search_url(model_name),
                "searchFallbackUrl": amazon_search_url(model_name),
                "outcome": outcome,
                "evidence": meta,
            })

        # 4. Audit /kategorie/*.html hub links (generic category searches stay /s?k= by design)
        for kat in kategorie_queries:
            records.append({
                "source": kat["file"],
                "id": kat["query"],
                "name": kat["query"],
                "query": kat["query"],
                "asin": None,
                "url": amazon_search_url(kat["query"]),
                "searchFallbackUrl": amazon_search_url(kat["query"]),
                "outcome": "generic_category_query_kept_as_search",
                "evidence": {},
            })

    finally:
        if owns_browser and browser_resolver is not None:
            browser_resolver.__exit__(None, None, None)

    report = {
        "checkedAt": today_iso,
        "providerTierA_paapi": bool(paapi_client),
        "providerTierB_browser": bool(browser_resolver),
        "refreshMode": bool(refresh),
        "onlyCatalog": bool(only_catalog),
        "applied": bool(apply_changes),
        "stats": stats,
        "records": records,
    }

    if apply_changes:
        if not only_catalog:
            # Validate winter-products contract before writing
            for p in winter_items:
                u = urllib.parse.urlsplit(p["amazonUrl"])
                qs = urllib.parse.parse_qs(u.query)
                if u.scheme != "https" or u.netloc != "www.amazon.de" or qs.get("tag") != [TAG]:
                    raise ValueError(f"Invalid amazonUrl for {p['id']}")
                if p["asin"]:
                    if not ASIN_RE.fullmatch(p["asin"]) or u.path != "/dp/" + p["asin"]:
                        raise ValueError(f"Mismatched ASIN URL for {p['id']}")
                elif u.path != "/s" or qs.get("k") != [p["query"]]:
                    raise ValueError(f"Mismatched search fallback URL for {p['id']}")
            _atomic_write(winter_path, json.dumps(winter_items, ensure_ascii=False, indent=2) + "\n")

        _atomic_write(catalog_path, json.dumps(catalog_data, ensure_ascii=False, indent=2) + "\n")
        if not only_catalog and structure_updates and structure_path.exists():
            new_structure = update_model_asin_in_structure(structure_text, structure_updates)
            if new_structure != structure_text:
                _atomic_write(structure_path, new_structure)
        _atomic_write(report_path, json.dumps(report, ensure_ascii=False, indent=2) + "\n")

    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--browser", action="store_true", help="Enable Tier B Playwright Chromium + SERP resolution")
    parser.add_argument("--no-browser", action="store_true", help="Disable Tier B Playwright even when --apply or --refresh is passed")
    parser.add_argument("--refresh", action="store_true", help="Re-verify existing ASINs and revert 404/dead ones to null")
    parser.add_argument("--only-catalog", action="store_true", help="Resolve only missing/refreshed SKUs in data/product-catalog.json")
    parser.add_argument("--apply", action="store_true", help="Atomically write updates and audit report to disk")
    parser.add_argument("--no-circuit-breaker", action="store_true", help="Probe every target even under datacenter 503 blocks")
    parser.add_argument("--list-missing", action="store_true", help="Print prioritized missing-ASIN lookup table")
    args = parser.parse_args()

    use_browser = (not args.no_browser) and (args.browser or args.apply or args.refresh)
    report = sync_all(
        root=args.root,
        use_browser=use_browser,
        refresh=args.refresh,
        apply_changes=args.apply,
        use_circuit_breaker=not args.no_circuit_breaker,
        only_catalog=args.only_catalog,
    )
    print(json.dumps({
        "checkedAt": report["checkedAt"],
        "providerTierA_paapi": report["providerTierA_paapi"],
        "providerTierB_browser": report["providerTierB_browser"],
        "refreshMode": report["refreshMode"],
        "applied": report["applied"],
        "stats": report["stats"],
    }, ensure_ascii=False))

    if args.list_missing:
        missing = [r for r in report["records"] if r["asin"] is None and r["source"] in ("winter-products-de.json", "product-catalog.json")]
        print(f"\nMissing ASINs ({len(missing)} models safely using /s?k= fallback):")
        for r in missing[:25]:
            print(f"  [{r['source']}] {r['name']} -> {r['searchFallbackUrl']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
