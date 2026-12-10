"""Statutory German Commercial Disclosure & Verified EU-DPP Partner Spotlight Selector for EcoBack Shorts.

Legal & Editorial Invariants:
1. Daily Cap: At most 1 of the 3 daily YouTube Shorts slots (`slot_index` in 0..2) may ever carry
   a commercial partner spotlight (`HARD_MAX_PARTNER_SLOTS_PER_DAY = 1`).
2. Defense-in-Depth Validation: Rejects malformed feed entries, invalid GS1 Modulo-10 GTIN-14 check
   digits, non-HTTPS URLs, and Tier-1 / listed enterprise denylist brands (EcoFlow, Anker, Sigenergy,
   Jackery, Bluetti, Zendure, BYD, Huawei, Tesla, etc.).
3. Truthfulness & Objective Physics: Computes German household electricity storage throughput and
   cycle-amortized displaced grid value transparently from verified DPP datasheet metrics
   (`capacity_kwh`, `cycle_life`, default `0.34 EUR/kWh` German household tariff benchmark)
   without fabricating retail prices or unverified savings promises.
4. Mandatory German UWG § 5a Abs. 4 / MStV § 22 Abs. 1 Commercial Disclosure:
   - `video_overlay_label`: strictly `"Anzeige"`
   - `pinned_comment`: starts strictly with `"Anzeige / Partner-Link: "` wrapping `de_store_utm_url`,
     plus transparent link `"EU-DPP Datenblatt: {dpp_public_url}"`.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any
from urllib.parse import urlparse

DAILY_SHORTS_TOTAL_SLOTS = 3
HARD_MAX_PARTNER_SLOTS_PER_DAY = 1

DEFAULT_GERMAN_TARIFF_EUR_PER_KWH = 0.34
DEFAULT_USABLE_DOD = 0.90
DEFAULT_ROUNDTRIP_EFFICIENCY = 0.92
DEFAULT_REFERENCE_ANNUAL_CYCLES = 220

VIDEO_OVERLAY_LABEL = "Anzeige"
PINNED_COMMENT_PREFIX = "Anzeige / Partner-Link: "

ENTERPRISE_DENYLIST_DOMAINS = frozenset(
    {
        "ecoflow.com",
        "anker.com",
        "ankersolix.com",
        "sigenergy.com",
        "jackery.com",
        "bluettipower.com",
        "bluettipower.eu",
        "zendure.com",
        "byd.com",
        "huawei.com",
        "sungrowpower.com",
        "growatt.com",
        "goodwe.com",
        "deyeinverter.com",
        "catl.com",
        "sonnen.de",
        "senec.com",
        "tesla.com",
        "bosch-ebike.com",
        "shimano.com",
        "giant-bicycles.com",
        "specialized.com",
    }
)

ENTERPRISE_SUBSTRING_TOKENS = (
    "ecoflow",
    "ankersolix",
    "anker solix",
    "sigenergy",
    "思格",
    "jackery",
    "bluetti",
    "bluettipower",
    "zendure",
    "huawei",
    "sungrow",
    "growatt",
    "goodwe",
    "deyeinverter",
    "bosch-ebike",
    "bosch ebike",
    "bosch e-bike",
    "shimano",
    "giant-bicycles",
    "specialized",
)

ENTERPRISE_WORD_RE = re.compile(
    r"\b(?:ecoflow|anker|ankersolix|sigenergy|jackery|bluetti|bluettipower|zendure|"
    r"byd|huawei|sungrow|sungrowpower|growatt|goodwe|deye|deyeinverter|catl|sonnen|"
    r"senec|tesla|shimano|specialized)\b",
    re.IGNORECASE,
)


def compute_gs1_mod10_check_digit(data13: str) -> int:
    """Compute official GS1 Modulo-10 check digit for a 13-digit GTIN-14 prefix."""
    if not isinstance(data13, str) or not re.fullmatch(r"\d{13}", data13):
        raise ValueError("data13 must be an ASCII string of 13 digits.")
    total = 0
    for idx, ch in enumerate(data13):
        weight = 3 if idx % 2 == 0 else 1
        total += (ord(ch) - 48) * weight
    return (10 - (total % 10)) % 10


def is_valid_gtin14(gtin14: Any) -> bool:
    """Verify canonical 14-digit GTIN format, non-zero rule, and GS1 Modulo-10 check digit."""
    if not isinstance(gtin14, str) or not re.fullmatch(r"\d{14}", gtin14):
        return False
    if gtin14 == "00000000000000":
        return False
    expected = compute_gs1_mod10_check_digit(gtin14[:13])
    return expected == (ord(gtin14[13]) - 48)


def _is_public_https_url(raw_url: Any, *, require_gs1_path: bool = False) -> bool:
    if not isinstance(raw_url, str) or not raw_url.strip():
        return False
    try:
        parsed = urlparse(raw_url.strip())
    except Exception:
        return False
    if parsed.scheme.lower() != "https" or not parsed.hostname:
        return False
    host = parsed.hostname.lower()
    if host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".localhost"):
        return False
    if require_gs1_path and "/01/" not in (parsed.path or ""):
        return False
    return True


def is_enterprise_denylisted(item: dict[str, Any]) -> bool:
    """Defense-in-depth Negative ICP guard blocking Tier-1/listed hardware enterprises."""
    brand = str(item.get("brand") or "").strip()
    model = str(item.get("model") or "").strip()
    combined = f"{brand} {model}".lower()

    if any(tok in combined for tok in ENTERPRISE_SUBSTRING_TOKENS):
        return True
    if ENTERPRISE_WORD_RE.search(combined):
        return True

    for key in ("dpp_public_url", "de_store_utm_url"):
        raw = item.get(key)
        if not isinstance(raw, str) or not raw.strip():
            continue
        try:
            host = (urlparse(raw).hostname or "").lower()
        except Exception:
            continue
        if not host:
            continue
        for denied in ENTERPRISE_DENYLIST_DOMAINS:
            if host == denied or host.endswith(f".{denied}"):
                return True
        if any(ENTERPRISE_WORD_RE.fullmatch(part) for part in host.split(".")):
            return True
    return False


def _validate_brand_item(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    brand = str(raw.get("brand") or "").strip()
    model = str(raw.get("model") or "").strip()
    gtin14 = str(raw.get("gtin14") or "").strip()
    chemistry = str(raw.get("chemistry") or "").strip()
    dpp_public_url = str(raw.get("dpp_public_url") or "").strip()
    de_store_utm_url = str(raw.get("de_store_utm_url") or "").strip()

    capacity_raw = raw.get("capacity_kwh")
    cycle_raw = raw.get("cycle_life")

    if isinstance(capacity_raw, bool) or not isinstance(capacity_raw, (int, float)) or capacity_raw <= 0:
        return None
    if isinstance(cycle_raw, bool) or not isinstance(cycle_raw, int) or cycle_raw <= 0:
        return None
    if not brand or not model or not chemistry:
        return None
    if not is_valid_gtin14(gtin14):
        return None
    if not _is_public_https_url(dpp_public_url, require_gs1_path=True):
        return None
    if not _is_public_https_url(de_store_utm_url, require_gs1_path=False):
        return None

    normalized: dict[str, Any] = {
        "brand": brand,
        "model": model,
        "gtin14": gtin14,
        "capacity_kwh": round(float(capacity_raw), 4),
        "cycle_life": int(cycle_raw),
        "chemistry": chemistry,
        "dpp_public_url": dpp_public_url,
        "de_store_utm_url": de_store_utm_url,
    }
    if is_enterprise_denylisted(normalized):
        return None
    return normalized


def _format_de_decimal(value: float, decimals: int = 2) -> str:
    formatted = f"{value:,.{decimals}f}"
    # Convert 1,234.56 -> 1.234,56 (German DIN 5008 number formatting)
    return formatted.replace(",", "_").replace(".", ",").replace("_", ".")


def compute_german_payback_facts(
    item: dict[str, Any],
    *,
    german_tariff_eur_per_kwh: float = DEFAULT_GERMAN_TARIFF_EUR_PER_KWH,
    usable_dod: float = DEFAULT_USABLE_DOD,
    roundtrip_efficiency: float = DEFAULT_ROUNDTRIP_EFFICIENCY,
    reference_annual_cycles: int = DEFAULT_REFERENCE_ANNUAL_CYCLES,
) -> dict[str, Any]:
    """Compute objective, physics-grounded German household storage metrics without fabricating prices."""
    capacity_kwh = float(item["capacity_kwh"])
    cycle_life = int(item["cycle_life"])
    tariff = float(german_tariff_eur_per_kwh)
    dod = float(usable_dod)
    eta = float(roundtrip_efficiency)

    if capacity_kwh <= 0 or cycle_life <= 0 or tariff <= 0 or not (0 < dod <= 1.0) or not (0 < eta <= 1.0):
        raise ValueError("Invalid physical storage parameters for payback calculation.")

    nominal_lifetime_kwh = round(capacity_kwh * cycle_life, 2)
    usable_cycle_kwh = round(capacity_kwh * dod * eta, 4)
    usable_lifetime_kwh = round(capacity_kwh * cycle_life * dod * eta, 2)

    nominal_value_per_cycle_eur = round(capacity_kwh * tariff, 2)
    usable_value_per_cycle_eur = round(usable_cycle_kwh * tariff, 2)

    nominal_cycle_amortized_value_eur = round(nominal_lifetime_kwh * tariff, 2)
    usable_cycle_amortized_value_eur = round(usable_lifetime_kwh * tariff, 2)

    annual_usable_displaced_kwh = round(usable_cycle_kwh * reference_annual_cycles, 2)
    annual_displaced_grid_value_eur = round(annual_usable_displaced_kwh * tariff, 2)

    summary_de = (
        f"{_format_de_decimal(capacity_kwh, 2)} kWh ({item['chemistry']}, {cycle_life} Nennzyklen): "
        f"ca. {_format_de_decimal(usable_cycle_kwh, 2)} kWh nutzbar je Zyklus "
        f"(90 % DoD × 92 % Wirkungsgrad) · "
        f"rechnerischer Netzstrom-Gegenwert bei {_format_de_decimal(tariff, 2)} €/kWh: "
        f"{_format_de_decimal(usable_cycle_amortized_value_eur, 2)} € über die Zyklenlebensdauer "
        f"(ca. {_format_de_decimal(annual_displaced_grid_value_eur, 2)} €/Jahr bei {reference_annual_cycles} Vollzyklen)."
    )

    return {
        "capacity_kwh": round(capacity_kwh, 4),
        "cycle_life": cycle_life,
        "chemistry": str(item["chemistry"]),
        "german_tariff_eur_per_kwh": round(tariff, 4),
        "usable_dod": round(dod, 4),
        "roundtrip_efficiency": round(eta, 4),
        "reference_annual_cycles": int(reference_annual_cycles),
        "nominal_lifetime_throughput_kwh": nominal_lifetime_kwh,
        "usable_cycle_kwh": usable_cycle_kwh,
        "usable_lifetime_throughput_kwh": usable_lifetime_kwh,
        "nominal_grid_value_per_cycle_eur": nominal_value_per_cycle_eur,
        "usable_grid_value_per_cycle_eur": usable_value_per_cycle_eur,
        "nominal_cycle_amortized_storage_value_eur": nominal_cycle_amortized_value_eur,
        "cycle_amortized_storage_value_eur": usable_cycle_amortized_value_eur,
        "annual_displaced_kwh_at_ref_cycles": annual_usable_displaced_kwh,
        "annual_displaced_grid_value_eur": annual_displaced_grid_value_eur,
        "retail_price_eur": None,
        "simple_payback_years": None,
        "methodology_note_de": (
            "Objektive Energiebilanz auf Basis der bestätigten EU-DPP-Pflichtangaben; "
            "kein Verkaufspreis geschätzt oder erfunden."
        ),
        "summary_de": summary_de,
    }


def build_statutory_pinned_comment(de_store_utm_url: str, dpp_public_url: str) -> str:
    """Build mandatory German UWG § 5a / MStV § 22 commercial disclosure comment."""
    store_url = de_store_utm_url.strip()
    dpp_url = dpp_public_url.strip()
    return (
        f"{PINNED_COMMENT_PREFIX}{store_url}\n"
        f"EU-DPP Datenblatt: {dpp_url}\n"
        "Unabhängiger Stromkosten- & Amortisations-Rechner: https://getecoback.com/go"
    )


def _extract_spotlight_history_gtins(history_path: str | Path | None) -> list[str]:
    if history_path is None:
        return []
    path = Path(history_path)
    if not path.is_file():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []

    seen_in_order: list[str] = []
    if isinstance(raw, dict):
        for key in ("partner_gtins", "spotlight_gtins"):
            seq = raw.get(key)
            if isinstance(seq, list):
                for val in seq:
                    if isinstance(val, str) and val.strip():
                        seen_in_order.append(val.strip())
        records = raw.get("records")
        if isinstance(records, list):
            for rec in records:
                if not isinstance(rec, dict):
                    continue
                gtin = rec.get("partner_gtin14") or rec.get("gtin14")
                if isinstance(gtin, str) and gtin.strip():
                    seen_in_order.append(gtin.strip())
    elif isinstance(raw, list):
        for entry in raw:
            if isinstance(entry, str) and entry.strip():
                seen_in_order.append(entry.strip())
            elif isinstance(entry, dict):
                gtin = entry.get("partner_gtin14") or entry.get("gtin14")
                if isinstance(gtin, str) and gtin.strip():
                    seen_in_order.append(gtin.strip())

    return seen_in_order


def record_partner_spotlight(
    history_path: str | Path,
    payload: dict[str, Any],
    *,
    published_at: str | None = None,
) -> None:
    """Append a spotlighted partner GTIN record to `history_path` for deterministic multi-day rotation."""
    path = Path(history_path)
    existing: dict[str, Any] = {"published_urls": [], "records": []}
    if path.is_file():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                existing = loaded
        except Exception:
            pass

    records = existing.setdefault("records", [])
    if not isinstance(records, list):
        records = []
        existing["records"] = records

    records.append(
        {
            "is_partner_spotlight": True,
            "partner_gtin14": str(payload["gtin14"]),
            "brand": str(payload["brand"]),
            "model": str(payload["model"]),
            "dpp_public_url": str(payload["dpp_public_url"]),
            "de_store_utm_url": str(payload["de_store_utm_url"]),
            "video_overlay_label": VIDEO_OVERLAY_LABEL,
            "published_at": published_at or datetime.now(timezone.utc).isoformat(),
        }
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def select_partner_short_payload(
    brands_json_path: str | Path,
    slot_index: int = 0,
    max_partner_slots_per_day: int = 1,
    history_path: str | Path | None = None,
    *,
    german_tariff_eur_per_kwh: float = DEFAULT_GERMAN_TARIFF_EUR_PER_KWH,
) -> dict[str, Any] | None:
    """Select at most 1 verified SMB EU-DPP partner spotlight per 3 daily Shorts slots.

    Returns `None` cleanly whenever:
    - `slot_index` is outside `0..2` or exceeds the daily partner cap (clamped to <= 1 of 3 daily slots),
    - `brands_json_path` is missing, unreadable, or malformed JSON,
    - `items` is empty or contains zero valid non-enterprise SMB entries.
    """
    if isinstance(slot_index, bool) or not isinstance(slot_index, int):
        return None
    if isinstance(max_partner_slots_per_day, bool) or not isinstance(max_partner_slots_per_day, int):
        return None

    effective_daily_cap = max(0, min(max_partner_slots_per_day, HARD_MAX_PARTNER_SLOTS_PER_DAY))
    if effective_daily_cap <= 0:
        return None
    if slot_index < 0 or slot_index >= DAILY_SHORTS_TOTAL_SLOTS or slot_index >= effective_daily_cap:
        return None

    feed_path = Path(brands_json_path)
    if not feed_path.is_file():
        return None

    try:
        raw_feed = json.loads(feed_path.read_text(encoding="utf-8"))
    except Exception:
        return None

    if not isinstance(raw_feed, dict):
        return None
    raw_items = raw_feed.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        return None

    valid_items: list[dict[str, Any]] = []
    seen_gtins: set[str] = set()
    for entry in raw_items:
        validated = _validate_brand_item(entry)
        if validated is None:
            continue
        gtin = validated["gtin14"]
        if gtin in seen_gtins:
            continue
        seen_gtins.add(gtin)
        valid_items.append(validated)

    if not valid_items:
        return None

    # Deterministic least-recently-spotlighted rotation across verified SMB items
    past_gtins = _extract_spotlight_history_gtins(history_path)
    counts: dict[str, int] = {}
    last_pos: dict[str, int] = {}
    for pos, gtin in enumerate(past_gtins):
        counts[gtin] = counts.get(gtin, 0) + 1
        last_pos[gtin] = pos

    ranked = sorted(
        enumerate(valid_items),
        key=lambda pair: (
            0 if counts.get(pair[1]["gtin14"], 0) == 0 else 1,
            last_pos.get(pair[1]["gtin14"], -1),
            counts.get(pair[1]["gtin14"], 0),
            pair[0],
        ),
    )
    chosen = ranked[0][1]

    payback_facts = compute_german_payback_facts(
        chosen,
        german_tariff_eur_per_kwh=german_tariff_eur_per_kwh,
    )
    pinned_comment = build_statutory_pinned_comment(
        chosen["de_store_utm_url"],
        chosen["dpp_public_url"],
    )

    return {
        "is_partner_spotlight": True,
        "slot_index": slot_index,
        "daily_total_slots": DAILY_SHORTS_TOTAL_SLOTS,
        "max_partner_slots_per_day": effective_daily_cap,
        "disclosure_basis": "UWG § 5a Abs. 4 / MStV § 22 Abs. 1",
        "video_overlay_label": VIDEO_OVERLAY_LABEL,
        "pinned_comment": pinned_comment,
        "brand": chosen["brand"],
        "model": chosen["model"],
        "gtin14": chosen["gtin14"],
        "capacity_kwh": chosen["capacity_kwh"],
        "cycle_life": chosen["cycle_life"],
        "chemistry": chosen["chemistry"],
        "dpp_public_url": chosen["dpp_public_url"],
        "de_store_utm_url": chosen["de_store_utm_url"],
        "payback_facts": payback_facts,
    }
