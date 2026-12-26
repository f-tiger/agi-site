#!/usr/bin/env python3
"""OPC Unified Multi-Site Lead Warehouse & 4-House Intelligence Bridge (`opc_lead_warehouse.py`).

Zero-PII Multi-Site Lead & Industry CRO Intelligence reader for the Four-House OPC OS:
- `07:00` (`opc-cro` 运营CRO院): Reads Zero-Blank-Landing (`>= 70`) qualified entity counts across
  all registered OPC sites, enforces the 14-Day Cross-Site Anti-Fatigue Collision Lock via
  non-reversible SHA-256 domain hashes, and surfaces `< 48h` Reddit & 1-2★ competitor review
  diagnostic battlecards (`auto_post_allowed: False` per Constitutional Red Line C).
- `21:00` (`opc-rainmaker` 情报参谋院): Ranks high-intent pain clusters & 10-Industry × 4-Archetype
  pockets for next-day product/content battles.
- `22:00` (`opc-ic` 司法督战院): Audits Zero-PII public export hygiene (`0` raw `@` emails),
  deliverability circuit breakers (`< 2.0%` bounce), and Anti-Goodhart `RPL-100` Bandit weights.
- `23:00` (`opc-moss` 跨站复制总院): Measures cross-site entity reuse yield (`1` company -> `N`
  sites) and declarative Site `#N` manifest readiness.

Usage:
  python3 tools/fleet/opc_lead_warehouse.py --selftest
  python3 tools/fleet/opc_lead_warehouse.py --house opc-cro --json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import sys
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_SUMMARY_PATH = REPO_ROOT / "data" / "opc-lead-warehouse-summary.json"
EMAIL_PII_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
FOURTEEN_DAYS_MS = 14 * 86400 * 1000


def compute_domain_sha256_prefix(root_domain: str, length: int = 24) -> str:
    clean = str(root_domain or "").strip().lower()
    clean = re.sub(r"^https?://", "", clean).split("/")[0].lstrip("www.")
    return hashlib.sha256(f"opc-domain:{clean}".encode("utf-8")).hexdigest()[:length]


def assert_zero_pii_payload(raw_text: str) -> None:
    match = EMAIL_PII_RE.search(raw_text or "")
    if match:
        raise ValueError(f"RED_LINE_A_VIOLATION: Raw email PII detected in public summary ({match.group(0)[:6]}***)")


def load_warehouse_summary(path: pathlib.Path = DEFAULT_SUMMARY_PATH) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Warehouse summary not found at {path}")
    raw = path.read_text(encoding="utf-8")
    assert_zero_pii_payload(raw)
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get("schemaVersion") != "opc-lead-os.v2":
        raise ValueError("Invalid warehouse summary schemaVersion (expected 'opc-lead-os.v2')")
    return data


HELPDESK_TICKET_TRAP_PREFIXES: tuple[str, ...] = (
    "support",
    "help",
    "helpdesk",
    "ticket",
    "tickets",
    "customerservice",
    "customer-service",
    "kundenservice",
    "hi",
    "noreply",
    "no-reply",
    "donotreply",
    "abuse",
    "postmaster",
)


def validate_outbound_lead_eligibility(
    root_domain: str,
    *,
    country_code: str = "",
    local_part_hint: str = "",
) -> tuple[bool, str]:
    """Hard legal & deliverability gate for OPC Lead OS outbound queues:
    1. Constitutional Red Line B (`UWG § 7`): strictly forbids cold B2B email to `.de` domains or `DE` / `DE_EU` entities.
    2. Anti-Ticket-Trap Hygiene: rejects generic helpdesk/support/hi inboxes that trigger auto-responder loops and spam complaints.
    """
    clean_dom = str(root_domain or "").strip().lower()
    clean_dom = re.sub(r"^https?://", "", clean_dom).split("/")[0].split(":")[0].strip(".")
    if clean_dom.startswith("www."):
        clean_dom = clean_dom[4:]
    cc = str(country_code or "").strip().upper()
    if not clean_dom or "." not in clean_dom:
        return False, "INVALID_DOMAIN"
    if clean_dom.endswith(".de") or cc in {"DE", "DEU", "DE_EU", "GERMANY"}:
        return False, "RED_LINE_B_UWG_S7_DE_BLOCKED"

    lp = str(local_part_hint or "").strip().lower()
    if "@" in lp:
        lp = lp.split("@", 1)[0]
    lp_base = lp.split("+", 1)[0].strip()
    if lp_base and (
        lp_base in HELPDESK_TICKET_TRAP_PREFIXES
        or any(lp_base.startswith(f"{p}.") or lp_base.startswith(f"{p}_") or lp_base.startswith(f"{p}-") for p in ("support", "help", "ticket", "tickets", "noreply", "no-reply"))
    ):
        return False, f"HELPDESK_TICKET_TRAP_BLOCKED ({lp_base})"
    return True, "ELIGIBLE_NON_DE_DECISION_INBOX"


def is_domain_locked_14d(
    summary: dict[str, Any],
    root_domain: str,
    requesting_site_id: str,
    now_ms: int | None = None,
) -> tuple[bool, str]:
    """Checks whether `root_domain` was contacted by a DIFFERENT OPC site within the past 14 days."""
    import time

    eligible, elig_reason = validate_outbound_lead_eligibility(root_domain)
    if not eligible and elig_reason == "RED_LINE_B_UWG_S7_DE_BLOCKED":
        return True, elig_reason

    current_ms = int(now_ms if now_ms is not None else time.time() * 1000)
    dom_hash = compute_domain_sha256_prefix(root_domain, 24)
    for item in summary.get("active14dCollisionDomainHashes", []) or []:
        if not isinstance(item, dict):
            continue
        if item.get("domain_sha256") != dom_hash:
            continue
        last_site = str(item.get("last_contacted_site_id") or "")
        last_ts = int(item.get("last_contacted_at_ms") or 0)
        if last_site and last_site != requesting_site_id and (current_ms - last_ts) < FOURTEEN_DAYS_MS:
            return True, f"CROSS_SITE_14D_COLLISION_LOCK (owned by {last_site})"
    return False, "UNLOCKED"


def build_house_brief(summary: dict[str, Any], house: str) -> dict[str, Any]:
    matrix = summary.get("multiSiteReuseMatrix", []) or []
    pains = summary.get("recentPainSignalsFeed", []) or []
    industries = summary.get("industryArchetypeMatrix", []) or []
    bandit_cells = summary.get("antiGoodhartRpl100TopCells", []) or []
    health = summary.get("deliverabilityCircuitHealth", []) or []

    total_entities = int(summary.get("totalVerifiedCommercialEntities") or 0)
    total_allocations = sum(int(r.get("qualified_total") or 0) for r in matrix if isinstance(r, dict))
    reuse_multiplier = round(total_allocations / max(1, total_entities), 2)

    base = {
        "schemaVersion": "opc-lead-os.house-brief.v2",
        "house": house,
        "generatedAtIso": summary.get("generatedAtIso"),
        "totalVerifiedCommercialEntities": total_entities,
        "totalCrossSiteQualifiedAllocations": total_allocations,
        "crossSiteReuseMultiplier": reuse_multiplier,
        "active14dCollisionLocks": int(summary.get("active14dCollisionDomainHashesCount") or 0),
        "autoPostAllowed": False,
    }

    if house == "opc-cro":
        base["siteExecutionQueues"] = [
            {
                "siteId": r.get("site_id"),
                "qualifiedTotal": r.get("qualified_total"),
                "zeroBlankLandingReady": r.get("zero_blank_ready"),
                "l2Visited": r.get("l2_visited"),
                "l3Micro": r.get("l3_micro"),
                "l5Paid": r.get("l5_paid"),
            }
            for r in matrix
        ]
        base["freshPeerDiagnosticBattlecards"] = [
            {
                "sourceChannel": p.get("sourceChannel"),
                "painCluster": p.get("painCluster"),
                "targetSiteIds": p.get("targetSiteIds"),
                "sourceUrl": p.get("sourceUrl"),
                "hasPeerDraft": bool(p.get("peerReplyDraft")),
                "autoPostAllowed": False,
            }
            for p in pains[:8]
        ]
    elif house == "opc-rainmaker":
        base["painSignalSummary"] = summary.get("painSignalSummary", [])
        base["topIndustryArchetypePockets"] = industries[:10]
    elif house == "opc-ic":
        any_circuit_open = any(bool(h.get("circuitOpen")) for h in health if isinstance(h, dict))
        base["zeroPiiVerified"] = True
        base["deliverabilityCircuitBreakerOpen"] = any_circuit_open
        base["antiGoodhartRpl100TopCells"] = bandit_cells[:8]
        base["icVerdict"] = "VETO_CIRCUIT_OPEN" if any_circuit_open else "PASS_CLEAN_GOVERNANCE"
    else:  # opc-moss
        base["registeredSitesCount"] = len(summary.get("registeredSites", []) or [])
        base["recentLookalikeWaves"] = summary.get("recentLookalikeWaves", [])[:8]
        base["siteNReplicationReady"] = total_entities >= 400 and reuse_multiplier >= 1.5

    return base


def _run_selftest() -> int:
    # 1. Verify Zero-PII guard catches raw emails immediately
    caught = False
    try:
        assert_zero_pii_payload('{"leak": "buyer@company.de"}')
    except ValueError:
        caught = True
    assert caught, "Zero-PII guard failed to block raw email!"

    # 2. Verify 14-day cross-site SHA-256 domain collision lock
    now_ms = 1_798_280_000_000
    nordic_hash = compute_domain_sha256_prefix("nordicbikes.nl", 24)
    sample_summary = {
        "schemaVersion": "opc-lead-os.v2",
        "generatedAtIso": "2026-12-26T12:00:00Z",
        "totalVerifiedCommercialEntities": 460,
        "registeredSites": [{"siteId": "vatlock-b2b"}, {"siteId": "siteready-ai"}],
        "multiSiteReuseMatrix": [
            {"site_id": "vatlock-b2b", "qualified_total": 455, "zero_blank_ready": 455, "l2_visited": 1, "l3_micro": 0, "l5_paid": 0},
            {"site_id": "siteready-ai", "qualified_total": 410, "zero_blank_ready": 380, "l2_visited": 0, "l3_micro": 0, "l5_paid": 0},
        ],
        "industryArchetypeMatrix": [{"industry_vertical": "V6_HOME_FURNITURE", "company_archetype": "T2_MIDMARKET_WHOLESALE", "cnt": 120}],
        "painSignalSummary": [{"source_channel": "reddit_complaint", "pain_cluster": "minmaxify_shoppay_moq_bypass", "signal_count": 3}],
        "recentPainSignalsFeed": [],
        "recentLookalikeWaves": [],
        "deliverabilityCircuitHealth": [{"siteId": "vatlock-b2b", "circuitOpen": False}],
        "antiGoodhartRpl100TopCells": [{"cellKey": "vatlock-b2b::V6_HOME_FURNITURE", "weight": 0.18, "rpl100": 0.0}],
        "active14dCollisionDomainHashesCount": 1,
        "active14dCollisionDomainHashes": [
            {"domain_sha256": nordic_hash, "last_contacted_site_id": "vatlock-b2b", "last_contacted_at_ms": now_ms - 3 * 86400 * 1000}
        ],
    }
    locked_other, reason_other = is_domain_locked_14d(sample_summary, "nordicbikes.nl", "siteready-ai", now_ms)
    assert locked_other is True and "CROSS_SITE_14D_COLLISION_LOCK" in reason_other
    locked_same, _ = is_domain_locked_14d(sample_summary, "nordicbikes.nl", "vatlock-b2b", now_ms)
    assert locked_same is False

    # 2b. Verify hard German UWG § 7 (.de / DE) and helpdesk ticket-trap blocks
    ok_de_tld, reason_de_tld = validate_outbound_lead_eligibility("meisterbike.de", local_part_hint="compliance")
    assert ok_de_tld is False and reason_de_tld == "RED_LINE_B_UWG_S7_DE_BLOCKED"
    ok_de_cc, reason_de_cc = validate_outbound_lead_eligibility("meisterbike.com", country_code="DE", local_part_hint="compliance")
    assert ok_de_cc is False and reason_de_cc == "RED_LINE_B_UWG_S7_DE_BLOCKED"
    locked_de, reason_locked_de = is_domain_locked_14d(sample_summary, "meisterbike.de", "siteready-ai", now_ms)
    assert locked_de is True and reason_locked_de == "RED_LINE_B_UWG_S7_DE_BLOCKED"
    for trap_lp in ("support", "hi", "helpdesk", "tickets", "noreply"):
        ok_trap, reason_trap = validate_outbound_lead_eligibility("nordicbikes.nl", local_part_hint=trap_lp)
        assert ok_trap is False and "HELPDESK_TICKET_TRAP_BLOCKED" in reason_trap
    ok_clean, reason_clean = validate_outbound_lead_eligibility("nordicbikes.nl", country_code="NL", local_part_hint="compliance")
    assert ok_clean is True and reason_clean == "ELIGIBLE_NON_DE_DECISION_INBOX"

    # 3. Verify all 4 OPC House briefs render cleanly with autoPostAllowed == False
    for h in ("opc-cro", "opc-rainmaker", "opc-ic", "opc-moss"):
        brief = build_house_brief(sample_summary, h)
        assert brief["autoPostAllowed"] is False
        assert brief["crossSiteReuseMultiplier"] >= 1.5

    # 4. If live summary exists on disk, validate it as well
    if DEFAULT_SUMMARY_PATH.exists():
        live = load_warehouse_summary(DEFAULT_SUMMARY_PATH)
        assert live["totalVerifiedCommercialEntities"] >= 400

    print("opc_lead_warehouse.py: SELFTEST_OK (Zero-PII + 14d Collision Lock + 4-House Briefs PASS)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="OPC Multi-Site Lead Warehouse & 4-House Intelligence Bridge")
    parser.add_argument("--selftest", action="store_true", help="Run deterministic unit self-tests")
    parser.add_argument("--summary", type=pathlib.Path, default=DEFAULT_SUMMARY_PATH, help="Path to zero-PII warehouse summary JSON")
    parser.add_argument("--house", choices=("opc-cro", "opc-rainmaker", "opc-ic", "opc-moss"), default="opc-cro")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON house brief")
    args = parser.parse_args(argv)

    if args.selftest:
        return _run_selftest()

    summary = load_warehouse_summary(args.summary)
    brief = build_house_brief(summary, args.house)
    if args.json:
        print(json.dumps(brief, indent=2, ensure_ascii=False))
    else:
        print(
            f"[OPC Lead OS v2 · {args.house}] Entities={brief['totalVerifiedCommercialEntities']} "
            f"| Cross-Site Allocations={brief['totalCrossSiteQualifiedAllocations']} "
            f"({brief['crossSiteReuseMultiplier']}x reuse) | 14d Locks={brief['active14dCollisionLocks']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
