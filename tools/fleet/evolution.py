#!/usr/bin/env python3
"""Deterministic fleet opportunity, membership and data-quality loop.

The script is intentionally conservative. It may refresh measured manifests and
queues, but it never generates editorial claims, changes prices, grants membership,
or treats missing data as zero. Reviewed direction hypotheses are copied into
the report from a versioned policy. A human or an AI session can use the queue for
judgement-heavy work; GitHub Actions can keep the measured layer alive alone.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from http.client import HTTPException
from pathlib import Path
from typing import Any

import pain_radar
from endpoint_cache import fetch_json

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
EVOLUTION = DATA / "fleet-evolution"
BPJ_REACH = "https://baipiaoji.com/api/reach?days=28"
TRADE_QUOTE_ACCOUNT_FIELDS = ("total", "email_verified_total", "created", "email_verified")
TRADE_QUOTE_ACTION_FIELDS = ("signup_open", "ready_own", "ready_demo", "needs_info_own", "needs_info_demo")
TRADE_QUOTE_USE_FIELDS = ("first_use_total", "repeat_use_total", "first_use", "repeat_use")

SITE_DIRS = {
    "agiscorecard": "sites/agiscorecard",
    "baipiaoji": "sites/baipiaoji",
    "getecoback": "sites/getecoback",
    "thedollscout": "sites/thedollscout",
    "buysomething": "sites/buysomething",
    "goldrush": "sites/goldrush",
    "gridlings": "sites/gridlings",
    "gamesledger": "sites/gamesledger",
    "after35": "sites/after35",
    "learn": "sites/learn",
    "fanzha": "sites/fanzha",
    "firstjob": "sites/firstjob",
    "codeword": "sites/codeword",
    "powerbill": "sites/powerbill",
}
MEMBER_SITE = {
    "agiscorecard": "agi",
    "baipiaoji": "bpj",
    "getecoback": "eco",
    "thedollscout": "tds",
}


def read_json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return default


def integer(value: Any, default: int | None = 0) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def date_value(value: Any) -> dt.date | None:
    if not isinstance(value, str):
        return None
    value = value[:10]
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        return None


def age_days(value: Any, today: dt.date) -> int | None:
    parsed = date_value(value)
    return None if parsed is None else max(0, (today - parsed).days)


def readiness_snapshot_current(value: Any, today: dt.date, now: dt.datetime) -> bool:
    """A dated report is not a live checkout check; expire its volatile flag."""
    if not isinstance(value, str) or "T" not in value or now.date() != today:
        return False
    try:
        stamp = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            return False
        seconds = (now - stamp).total_seconds()
        return 0 <= seconds < 4 * 60 * 60
    except (ValueError, TypeError):
        return False


def growth_policy() -> dict[str, Any] | None:
    policy = read_json(DATA / "fleet-growth-policy.json")
    if not isinstance(policy, dict) or type(policy.get("version")) is not int or policy["version"] != 1:
        return None
    if date_value(policy.get("reviewed_at")) is None or any(not isinstance(policy.get(key), str) or not policy[key].strip() for key in ["status", "review"]):
        return None
    sites = policy.get("sites")
    if not isinstance(sites, dict) or set(sites) != set(MEMBER_SITE):
        return None
    fields = {"buyer", "job", "free_value", "existing_revenue", "acquisition", "next_action", "expansion_gate", "revenue_evidence", "review_contract"}
    if any(not isinstance(row, dict) or any(not isinstance(row.get(key), str) or not row[key].strip() for key in fields) for row in sites.values()):
        return None
    other = policy.get("other_sites")
    if not isinstance(other, dict) or any(not isinstance(other.get(key), str) or not other[key].strip() for key in ["status", "next_action", "expansion_gate"]):
        return None
    targets = policy.get("revenue_targets")
    if targets is not None:
        if not isinstance(targets, dict) or targets.get("currency") != "USD" or targets.get("period") != "monthly":
            return None
        amounts = targets.get("milestones")
        if not isinstance(amounts, list) or not amounts or any(type(n) is not int or n <= 0 for n in amounts) or amounts != sorted(set(amounts)):
            return None
        deadline = targets.get("deadline")
        if deadline is not None and (not isinstance(deadline, str) or len(deadline) != 10 or date_value(deadline) is None):
            return None
        if any(not isinstance(targets.get(key), str) or not targets[key].strip() for key in ["accounting_basis", "proof"]):
            return None
    return policy


def load_demand(site: str) -> dict[str, Any]:
    raw = read_json(DATA / "autopilot" / f"{site}-demand.json", {}) or {}
    underserved = raw.get("underserved") if isinstance(raw.get("underserved"), list) else []
    gaps = raw.get("gaps") if isinstance(raw.get("gaps"), list) else []
    hot = raw.get("hot_pages") if isinstance(raw.get("hot_pages"), list) else []
    first_party = raw.get("first_party_demand") if isinstance(raw.get("first_party_demand"), dict) else {}
    return {
        "generated": raw.get("generated"),
        "underserved": underserved,
        "gaps": gaps,
        "hot_pages": hot,
        "first_party_demand": first_party,
        "heat_source": raw.get("heat_source"),
    }


def load_traffic(site: str, site_dir: str, ai_rows: dict[str, dict[str, Any]]) -> dict[str, Any]:
    ai = ai_rows.get(site, {})
    result = {
        "human_pv": integer(ai.get("human_pv"), None),
        "ai_ref": integer(ai.get("ai_ref"), None),
        "reach_humans_referred": None,
        "pv_caveat": ai.get("pv_caveat"),
    }
    reach = read_json(ROOT / site_dir / "data/reach.json", {}) or {}
    if isinstance(reach, dict) and isinstance(reach.get("humans_referred"), (int, float)):
        result["reach_humans_referred"] = integer(reach["humans_referred"], None)
    return result


def safe_action(kind: str, priority: int, reason: str, evidence: dict[str, Any], mode: str) -> dict[str, Any]:
    return {
        "kind": kind,
        "priority": max(0, min(100, int(priority))),
        "reason": reason,
        "evidence": evidence,
        "mode": mode,
    }


def band(value: Any) -> str | None:
    """Bucket volatile counters so site manifests do not redeploy every day."""
    if value is None:
        return None
    try:
        n = float(value)
    except (TypeError, ValueError):
        return None
    if n <= 0:
        return "0"
    if n < 10:
        return "1-9"
    if n < 100:
        return "10-99"
    return "100+"


def positive_flag(value: Any) -> bool | None:
    n = integer(value, None)
    return None if n is None else n > 0


def member_count(value: Any) -> int | None:
    # bool is an int subclass in Python; False is not an observed zero.
    return value if type(value) is int and value >= 0 else None


def aggregate_counts(value: Any, fields: tuple[str, ...]) -> dict[str, int] | None:
    if not isinstance(value, dict):
        return None
    counts = {key: value.get(key) for key in fields}
    return counts if all(member_count(count) is not None for count in counts.values()) else None


def trade_account_counts(value: Any) -> dict[str, int] | None:
    counts = aggregate_counts(value, TRADE_QUOTE_ACCOUNT_FIELDS)
    if counts and (counts["email_verified"] <= min(counts["created"], counts["email_verified_total"])
                   and max(counts["created"], counts["email_verified_total"]) <= counts["total"]):
        return counts
    return None


def trade_use_counts(value: Any, accounts: dict[str, int] | None) -> dict[str, int] | None:
    counts = aggregate_counts(value, TRADE_QUOTE_USE_FIELDS)
    if counts:
        first_total, repeat_total, first, repeat = (counts[key] for key in TRADE_QUOTE_USE_FIELDS)
        if (first <= first_total and repeat <= repeat_total <= first_total
                and repeat_total - repeat <= first_total - first
                and (accounts is None or first_total <= accounts["total"])):
            return counts
    return None


def combined_trade_counts(quote: dict[str, int] | None, direct: dict[str, int] | None) -> dict[str, int] | None:
    # An account can hold only one immutable signup source.
    return {key: count + direct[key] for key, count in quote.items()} if quote and direct else None


def trade_quote_growth(reach: Any, today: dt.date) -> dict[str, Any]:
    """Use only the dedicated trade signup sources and current complete UTC days."""
    stages = reach.get("conversion_stages") if isinstance(reach, dict) and reach.get("ok") is True else None
    stages = stages if isinstance(stages, dict) else {}
    window = {"start": (today - dt.timedelta(days=28)).isoformat(), "end_exclusive": today.isoformat(),
              "complete_days": 28, "date_basis": "UTC"}
    accounts = actions = workbench_use = None
    direct_accounts = direct_use = None
    current_window = stages.get("window") == window
    if current_window:
        accounts = trade_account_counts(stages.get("trade_quote_accounts"))
        direct_accounts = trade_account_counts(stages.get("trade_workbench_accounts"))
        events = stages.get("events")
        if isinstance(events, dict):
            actions = aggregate_counts(events.get("trade_quote_actions"), TRADE_QUOTE_ACTION_FIELDS)
        workbench_use = trade_use_counts(stages.get("trade_quote_workbench_use"), accounts)
        direct_use = trade_use_counts(stages.get("trade_workbench_signup_use"), direct_accounts)

    combined_accounts = combined_trade_counts(accounts, direct_accounts)
    combined_use = combined_trade_counts(workbench_use, direct_use)
    known_accounts = combined_accounts or accounts or direct_accounts
    milestone_use = combined_use
    if combined_accounts is None and milestone_use is None:
        milestone_use = workbench_use if accounts is not None else direct_use
    initial_target, long_target = 25, 1000
    if not current_window:
        next_action = "Check whether the current 28 complete UTC days are available before evaluating acquisition."
    elif known_accounts is None:
        next_action = "Verify the first-source registration readout before evaluating the signup funnel."
    elif known_accounts["total"] >= initial_target:
        if milestone_use is None:
            next_action = "Verify first-use and repeat-use reporting before evaluating retention."
        elif milestone_use["first_use_total"] == 0:
            next_action = "Review the registration handoff and help exporters complete a first own-input workbench task."
        elif milestone_use["repeat_use_total"] == 0:
            next_action = "Review how exporters return for a second workbench task after their first successful use."
        elif milestone_use["repeat_use"] == 0:
            next_action = "Review the return path for recent workbench users before expanding distribution."
        elif known_accounts["total"] >= long_target:
            next_action = "Review observed repeat use and support capacity before expanding distribution further."
        else:
            next_action = "Review the first cohort's observed first and repeat workbench use before expanding distribution."
    elif accounts is None:
        next_action = "Review the direct Workbench signup flow and recover export quote registration coverage."
    elif actions is None:
        next_action = "Recover the calculator and signup-link event readout while retaining the confirmed registration count."
    elif actions["ready_own"] == 0 and actions["needs_info_own"] > 0:
        next_action = "Use the measured incomplete own quotes to clarify the required cost inputs."
    elif actions["ready_own"] == 0:
        next_action = "Bring relevant exporters to the quote tool through existing channels and observe completed own quotes."
    elif actions["signup_open"] == 0:
        next_action = "Test the free signup benefit and return link on the completed quote."
    elif accounts["created"] == 0:
        next_action = "Review the signup and return flow for completed account creation."
    else:
        next_action = "Repeat the qualified acquisition run and measure progress toward the first 25 registrations."

    return {
        "source": BPJ_REACH,
        "window": window if current_window else None,
        "accounts": accounts,
        "actions": actions,
        "workbench_use": workbench_use,
        "direct_workbench_accounts": direct_accounts,
        "direct_workbench_use": direct_use,
        "combined_accounts": combined_accounts,
        "combined_workbench_use": combined_use,
        "confirmed_registration_lower_bound": known_accounts["total"] if known_accounts else None,
        "account_source_coverage": [source for source, counts in (("quote", accounts), ("direct_workbench", direct_accounts))
                                    if counts is not None],
        "use_source_coverage": [source for source, counts in (("quote", workbench_use), ("direct_workbench", direct_use))
                                if counts is not None],
        "initial_target": initial_target,
        "long_target": long_target,
        "next_action": next_action,
    }


TRADETWIN_FUNNEL_FIELDS = (
    "scan_own", "autofill_own", "pack_own", "export_own",
    "batch_free_own", "batch_paid_own", "checkout_open", "pilot_intent",
)


def tradetwin_growth(money_snapshot: Any, today: dt.date, now: dt.datetime) -> dict[str, Any]:
    """Evaluate SourceRadar TradeTwin B2B funnel from fleet-money without inventing zeros."""
    generated = money_snapshot.get("generated") if isinstance(money_snapshot, dict) else None
    age = age_days(generated, today)
    sites = money_snapshot.get("sites") if isinstance(money_snapshot, dict) else None
    row = next((s for s in (sites or []) if isinstance(s, dict) and s.get("site") == "buysomething"), None)
    money = row.get("money") if isinstance(row, dict) and isinstance(row.get("money"), dict) else None

    if age is None or age > 2 or money is None or not isinstance(money.get("tradetwin_funnel_28d"), dict):
        return {
            "source": "data/fleet-money.json (buysomething /api/pulse)",
            "snapshot_generated": generated,
            "checkout_ready": None,
            "funnel_28d": None,
            "orders": None,
            "next_action": "Await fresh buysomething /api/pulse TradeTwin funnel readout before evaluating conversion stages.",
        }

    raw_funnel = money["tradetwin_funnel_28d"]
    funnel = {k: (member_count(raw_funnel.get(k)) or 0) for k in TRADETWIN_FUNNEL_FIELDS}
    raw_orders = money.get("tradetwin_orders_by_state")
    orders = None
    if isinstance(raw_orders, dict) and member_count(raw_orders.get("paid")) is not None and member_count(raw_orders.get("refunded")) is not None:
        orders = {"paid": raw_orders["paid"], "refunded": raw_orders["refunded"]}

    checkout_ready: bool | None = None
    if readiness_snapshot_current(generated, today, now) and type(money.get("tradetwin_checkout_ready")) is bool:
        checkout_ready = money["tradetwin_checkout_ready"]

    paid_n = orders["paid"] if orders else None
    if paid_n is not None and paid_n > 0:
        next_action = "First-dollar $39 Batch Pass verified; measure repeat 50-SKU batch usage and onboard pilot queue accounts toward Pro Cloud ($149/mo | ¥6,800/yr)."
    elif (funnel["batch_free_own"] > 0 or funnel["export_own"] >= 5 or funnel["pilot_intent"] > 0) and checkout_ready is False:
        next_action = "Own-spec or CSV batch completions observed while checkout is closed; configure TRADETWIN_PAYMENT_LINK + webhook/token secrets to open $39 50-SKU Batch Pass."
    elif checkout_ready is True and funnel["checkout_open"] == 0:
        next_action = "Live checkout is active with zero checkout clicks; verify Step 3 (>3 SKU CSV) unlock prompt and run bounded exporter acquisition."
    elif funnel["scan_own"] == 0:
        next_action = "Bring qualified B2B exporters via vertical playbooks and owned channels to complete first own-URL audits on /tradetwin and /zh/tradetwin."
    elif funnel["export_own"] == 0 and funnel["batch_free_own"] == 0:
        next_action = "Own-URL scans observed without spec exports; inspect Step 1 -> Step 2 1-click auto-fill handoff."
    else:
        next_action = "Continue daily measurement toward 10 own-spec/CSV exports and first settled $39 50-SKU Batch Pass order."

    return {
        "source": "data/fleet-money.json (buysomething /api/pulse)",
        "snapshot_generated": generated,
        "checkout_ready": checkout_ready,
        "funnel_28d": funnel,
        "orders": orders,
        "next_action": next_action,
    }


def public_readiness(member: Any) -> bool | None:
    public = member.get("public") if isinstance(member, dict) else None
    if not isinstance(public, dict) or public.get("ok") is not True or type(public.get("ready")) is not bool:
        return None
    return public["ready"]


def compact_action(action: dict[str, Any]) -> dict[str, Any]:
    """Keep stable evidence in site files; exact numbers remain in latest.json."""
    compact: dict[str, Any] = {}
    for key, value in (action.get("evidence") or {}).items():
        if key in {"page", "query", "http", "site", "pain_id", "scope", "acceptance", "source_refs", "gate_reasons", "verified_sources"}:
            compact[key] = value
        elif key in {"count", "value", "n7", "p7", "human_pv_28d", "ai_ref_28d", "referred_humans_28d", "external_referrer_page_view_events", "legacy_page_view_events", "ai_referrer_events", "paid_members", "active_members"}:
            compact[f"{key}_band"] = band(value)
    return {"kind": action.get("kind"), "priority": action.get("priority"), "reason": action.get("reason"), "evidence": compact, "mode": action.get("mode")}


def membership_by_site(snapshot: dict[str, Any]) -> dict[str, dict[str, Any]]:
    rows = snapshot.get("sites") if isinstance(snapshot, dict) else []
    out: dict[str, dict[str, Any]] = {}
    for row in rows if isinstance(rows, list) else []:
        if isinstance(row, dict) and isinstance(row.get("site"), str):
            out[row["site"]] = row
    return out


def build(today: dt.date, now: dt.datetime | None = None, *,
          bpj_reach: Any = None) -> tuple[dict[str, Any], dict[str, str]]:
    now = now or dt.datetime.now(dt.timezone.utc)
    policy = growth_policy()
    membership = read_json(EVOLUTION / "membership.json", {}) or {}
    # Readiness is intentionally short-lived in the Workers (four hours). A
    # previous-day aggregate can still be useful for historical counters, but
    # it cannot prove that checkout is ready or broken now.
    membership_readiness_current = readiness_snapshot_current(membership.get("generated"), today, now)
    membership_rows = membership_by_site(membership)
    health = read_json(DATA / "fleet-health.json", {}) or {}
    health_rows = {
        row.get("site"): row for row in health.get("sites", [])
        if isinstance(row, dict) and isinstance(row.get("site"), str)
    }
    ai = read_json(DATA / "fleet-ai-referrals.json", {}) or {}
    ai_rows = {
        row.get("site"): row for row in ai.get("sites", [])
        if isinstance(row, dict) and isinstance(row.get("site"), str)
    }
    opportunities = read_json(DATA / "autopilot/opportunities.json", {}) or {}
    opportunity_rows = opportunities.get("opportunities") if isinstance(opportunities.get("opportunities"), list) else []
    pain_rows = pain_radar.evaluate(pain_radar.load(DATA / "user-pain-radar.json"), today, SITE_DIRS)
    pain_actions = pain_radar.actions(pain_rows)
    receipt = read_json(DATA / "autopilot/receipt.json", {}) or {}
    receipt_rows = {
        row.get("site"): row for row in receipt.get("runs", [])
        if isinstance(row, dict) and isinstance(row.get("site"), str)
    }

    input_dates = {
        "membership": membership.get("generated"),
        "health": health.get("generated"),
        "ai_referrals": ai.get("generated"),
        "opportunities": opportunities.get("generated"),
        "autopilot_receipt": receipt.get("today"),
    }
    input_ages = {name: age_days(value, today) for name, value in input_dates.items()}
    stale = [name for name, age in input_ages.items() if age is None or age > (2 if name != "opportunities" else 3)]

    top_opportunities = []
    for row in opportunity_rows:
        if not isinstance(row, dict):
            continue
        top_opportunities.append({
            "theme": row.get("theme"),
            "site": row.get("site") or None,
            "state": row.get("state"),
            "score": row.get("score"),
            "days_seen": len(row.get("days_seen", [])) if isinstance(row.get("days_seen"), list) else None,
            "demand": len(row.get("demand", [])) if isinstance(row.get("demand"), list) else None,
            "supply": len(row.get("supply", [])) if isinstance(row.get("supply"), list) else None,
        })
    top_opportunities.sort(key=lambda row: (float(row.get("score") or 0), integer(row.get("days_seen"))), reverse=True)

    manifests: dict[str, dict[str, Any]] = {}
    actions: list[dict[str, Any]] = []
    for site, site_dir in SITE_DIRS.items():
        demand = load_demand(site)
        traffic = load_traffic(site, site_dir, ai_rows)
        member = membership_rows.get(MEMBER_SITE.get(site, ""), {})
        admin = member.get("admin", {}) if isinstance(member, dict) else {}
        admin = admin if isinstance(admin, dict) else {}
        member_observed = "membership" not in stale and admin.get("ok") is True
        paid = member_count(admin.get("paid_members")) if member_observed else None
        active = member_count(admin.get("active_members")) if member_observed else None
        health_row = health_rows.get(site, {})
        receipt_row = receipt_rows.get(site, {})
        site_actions: list[dict[str, Any]] = [{key: value for key, value in row.items() if key != "site"}
                                                   for row in pain_actions if row["site"] == site]

        if health_row and str(health_row.get("http")) != "200":
            site_actions.append(safe_action("site_health", 100, "live probe is not HTTP 200", {"http": health_row.get("http")}, "alert"))
        if receipt_row.get("outcome") == "failed":
            site_actions.append(safe_action("autopilot_repair", 95, "daily autopilot reported a failed site run", {"receipt": receipt_row.get("notes", [])}, "alert"))

        if site in MEMBER_SITE:
            public = member.get("public", {}) if isinstance(member, dict) else {}
            public = public if isinstance(public, dict) else {}
            observed_ready = public_readiness(member)
            if membership_readiness_current and observed_ready is True:
                site_actions.append(safe_action("membership_readiness_check", 70, "a recent ready snapshot is not current checkout evidence; check the live API before selling or interpreting missing orders", {"snapshot_date": input_dates.get("membership")}, "observe"))
            if not membership_readiness_current:
                site_actions.append(safe_action("membership_observability", 68, "membership readiness snapshot is missing or expired; check the live API before commercial decisions", {"snapshot_date": input_dates.get("membership")}, "observe"))
            elif observed_ready is None:
                site_actions.append(safe_action("membership_observability", 68, "public readiness read is unavailable or malformed; do not infer closed checkout or absent demand", {"public_ok": public.get("ok")}, "observe"))
            elif observed_ready is False:
                site_actions.append(safe_action("membership_health", 92, "recent snapshot reported unavailable checkout; check the live API before recovery", {"public_ok": public.get("ok"), "ready": public.get("ready")}, "alert"))
            elif paid is None or active is None:
                site_actions.append(safe_action("membership_observability", 68, "membership aggregate counters are unavailable", {"admin_ok": admin.get("ok")}, "observe"))
            else:
                pv = traffic.get("reach_humans_referred")
                if paid == 0 and isinstance(pv, int) and pv >= 100:
                    site_actions.append(safe_action("membership_demand_review", 64, "review product-matched own tasks, repeat use and the paid increment before membership expansion; referrer events do not establish qualified buyers", {"external_referrer_page_view_events": pv, "paid_members": paid}, "queue"))
                if active > 0:
                    site_actions.append(safe_action("membership_retention", 58, "active members exist; review renewal and workspace usage", {"active_members": active, "paid_members": paid}, "queue"))

        underserved = demand["underserved"]
        gaps = demand["gaps"]
        hot_pages = demand["hot_pages"]
        if underserved:
            first = underserved[0] if isinstance(underserved[0], dict) else {}
            site_actions.append(safe_action("optimize_existing_page", 80, "review the source and fit of topic signals mapped to an existing page; missing page-view events do not establish rejected demand", {"count": len(underserved), "query": first.get("q"), "page": first.get("page"), "value": first.get("v")}, "queue"))
        if gaps:
            first = gaps[0] if isinstance(gaps[0], dict) else {}
            site_actions.append(safe_action("content_gap", 55, "topic-signal overlap has no matching page; apply the buyer, source, country and distribution gates before expansion", {"count": len(gaps), "query": first.get("q"), "value": first.get("v")}, "queue"))
        if hot_pages:
            first = hot_pages[0] if isinstance(hot_pages[0], dict) else {}
            site_actions.append(safe_action("improve_hot_page", 52, "review observed page-event activity and source quality; activity is not verified people or buying intent", {"page": first.get("page"), "n7": first.get("n7"), "p7": first.get("p7")}, "queue"))

        human_pv = traffic.get("human_pv")
        ai_ref = traffic.get("ai_ref")
        # pv_caveat (2026-09-23): this pv is instrument noise, not referred readers,
        # so the premise of the action ("referred traffic exists") is false.
        if isinstance(human_pv, int) and human_pv >= 100 and ai_ref == 0 and not traffic.get("pv_caveat"):
            site_actions.append(safe_action("ai_attribution_review", 48, "check source coverage and useful AI arrivals before expanding discovery work; legacy page views do not establish referred people or citations", {"legacy_page_view_events": human_pv, "ai_referrer_events": ai_ref}, "queue"))
        if site in ai_rows and ai_ref is None:
            site_actions.append(safe_action("data_quality", 45, "AI referral snapshot has no numeric value for this site", {"site": site}, "observe"))

        # Only the measured layer is autonomous. These are explicit, reviewable
        # guarantees rather than claims that the script wrote editorial copy.
        autonomous = ["refresh aggregate snapshots", "refresh opportunity and demand queues", "update truthful sitemap lastmod when content hashes change", "submit IndexNow only for changed URLs"]
        site_actions.sort(key=lambda item: (-item["priority"], item["kind"]))
        site_actions = site_actions[:8]
        for item in site_actions:
            actions.append({"site": site, **item})

        manifests[site] = {
            "schema_version": 1,
            "site": site,
            "signals": {
                "membership": {"ready": public_readiness(member) if membership_readiness_current else None, "has_paid_members": positive_flag(paid), "has_active_members": positive_flag(active)},
                "traffic": {"human_pv_band": band(traffic.get("human_pv")), "ai_ref_band": band(traffic.get("ai_ref")), "reach_humans_referred_band": band(traffic.get("reach_humans_referred")), "measurement": "Legacy field names contain page-view/referrer events, not verified people, qualified buyers or paid demand."},
                "demand": {"has_underserved": bool(underserved), "has_gaps": bool(gaps), "has_hot_pages": bool(hot_pages), "top_underserved_page": (underserved[0] or {}).get("page") if underserved and isinstance(underserved[0], dict) else None, "top_hot_page": (hot_pages[0] or {}).get("page") if hot_pages and isinstance(hot_pages[0], dict) else None},
                "health": {"http": health_row.get("http"), "stale_deploy": integer(health_row.get("days_since_deploy"), -1) < 0 or integer(health_row.get("days_since_deploy"), -1) >= 7},
            },
            "actions": [compact_action(item) for item in site_actions],
            "autonomous_changes": autonomous,
        }

    actions.sort(key=lambda item: (-item["priority"], item["site"], item["kind"]))
    expected_members = {MEMBER_SITE[site] for site in SITE_DIRS if site in MEMBER_SITE}
    readiness_complete = membership_readiness_current and bool(expected_members) and all(public_readiness(membership_rows.get(site)) is not None for site in expected_members)
    fleet = {
        "sites": len(SITE_DIRS),
        "healthy": sum(1 for row in health_rows.values() if str(row.get("http")) == "200"),
        "membership_ready": sum(1 for site in expected_members if public_readiness(membership_rows.get(site)) is True) if readiness_complete else None,
        "paid_members": member_count((membership.get("totals", {}) or {}).get("paid_members")) if membership.get("counters_complete") is True and "membership" not in stale else None,
        "active_members": member_count((membership.get("totals", {}) or {}).get("active_members")) if membership.get("counters_complete") is True and "membership" not in stale else None,
        "opportunities": len(opportunity_rows),
        "stale_inputs": len(stale),
    }
    latest = {
        "schema_version": 1,
        "as_of": today.isoformat(),
        "privacy": "aggregate counts and derived queues only; no customer or raw community content",
        "fleet": fleet,
        "input_dates": input_dates,
        "input_ages_days": input_ages,
        "stale_inputs": stale,
        "membership": membership,
        "opportunities": top_opportunities[:20],
        "user_pain_radar": pain_rows,
        "actions": actions[:50],
        "site_manifests": {site: {"path": f"{site_dir}/data/fleet-evolution.json", "action_count": len(manifests[site]["actions"])} for site, site_dir in SITE_DIRS.items()},
        "growth_policy": policy,
        "bpj_trade_quote_growth": trade_quote_growth(bpj_reach, today),
        "tradetwin_growth": tradetwin_growth(read_json(DATA / "fleet-money.json"), today, now),
        "readiness_note": "A recent aggregate is an observation, not a live payment guarantee. Recheck checkout before selling.",
        "rules": {
            "no_editorial_autowrite": True,
            "no_payment_or_membership_mutation": True,
            "missing_is_unknown": True,
            "pageviews_are_not_paid_demand": True,
            "growth_policy_requires_editorial_judgement": True,
            "site_deploys_only_when_manifest_or_site_content_changes": True,
        },
    }
    markdown = render_markdown(latest)
    site_text = {site: f"{json.dumps(manifests[site], ensure_ascii=False, indent=2)}\n" for site in manifests}
    return {"latest": latest, "markdown": markdown, "manifests": manifests}, site_text


def render_tradetwin_growth(report: dict[str, Any]) -> list[str]:
    f = report.get("funnel_28d") or {}
    o = report.get("orders") or {}
    ready = report.get("checkout_ready")
    ready_str = "live" if ready is True else ("closed" if ready is False else "unknown")
    return [
        "", "## TradeTwin B2B growth (SourceRadar)", "",
        f"- Checkout status (4h live window): {ready_str} · Settled 50-SKU Pass orders: {o.get('paid', 'unknown')} (refunded: {o.get('refunded', 'unknown')}).",
        f"- 28-day own-input funnel: URL audits {f.get('scan_own', 'unknown')}, Step 2 autofills {f.get('autofill_own', 'unknown')}, "
        f"spec exports {f.get('export_own', 'unknown')}, free CSV batches {f.get('batch_free_own', 'unknown')}, "
        f"paid CSV batches {f.get('batch_paid_own', 'unknown')}, checkout opens {f.get('checkout_open', 'unknown')}, "
        f"pilot queue signups {f.get('pilot_intent', 'unknown')}.",
        f"- Next action: {report['next_action']}",
    ]


def render_trade_quote_growth(report: dict[str, Any]) -> list[str]:
    accounts = report["accounts"] or {}
    actions = report["actions"] or {}
    usage = report.get("workbench_use") or {}
    direct_accounts = report.get("direct_workbench_accounts") or {}
    direct_use = report.get("direct_workbench_use") or {}
    combined = report.get("combined_accounts") or {}
    source_names = {"quote": "export quote", "direct_workbench": "direct Workbench"}
    account_coverage = report.get("account_source_coverage", ["quote"] if accounts else [])
    use_coverage = report.get("use_source_coverage", ["quote"] if usage else [])
    account_sources = ", ".join(source_names[source] for source in account_coverage) or "unavailable"
    usage_sources = ", ".join(source_names[source] for source in use_coverage) or "unavailable"
    lower_bound = report.get("confirmed_registration_lower_bound", accounts.get("total"))
    window = report["window"]
    dates = f"{window['start']} through {window['end_exclusive']} (exclusive)" if window else "unknown"
    return [
        "", "## BPJ trade registrations", "",
        f"- Combined registration objective: {combined.get('total', 'unknown')}. "
        f"First milestone: {report['initial_target']:,}. Long-term goal: {report['long_target']:,}.",
        f"- Registration coverage: {account_sources}. Usage coverage: {usage_sources}. "
        f"Confirmed registration lower bound: {lower_bound if lower_bound is not None else 'unknown'}.",
        f"- Complete UTC window: {dates}.",
        f"- Export quote source. Source-attributed surviving registrations: {accounts.get('total', 'unknown')}. "
        f"Currently email-verified: {accounts.get('email_verified_total', 'unknown')}. "
        f"New attributed registrations: {accounts.get('created', 'unknown')}. "
        f"New registrations currently email-verified: {accounts.get('email_verified', 'unknown')}.",
        f"- Quote actions in the window: signup opened {actions.get('signup_open', 'unknown')}, "
        f"ready own {actions.get('ready_own', 'unknown')}, needs information own {actions.get('needs_info_own', 'unknown')}, "
        f"ready demo {actions.get('ready_demo', 'unknown')}, needs information demo {actions.get('needs_info_demo', 'unknown')}.",
        f"- Attributed accounts through the last complete UTC day: first Workbench use {usage.get('first_use_total', 'unknown')}, "
        f"repeat Workbench use {usage.get('repeat_use_total', 'unknown')}.",
        f"- Workbench milestones in the window: first use {usage.get('first_use', 'unknown')}, "
        f"repeat use {usage.get('repeat_use', 'unknown')}.",
        f"- Direct Workbench source. Surviving registrations: {direct_accounts.get('total', 'unknown')}. "
        f"Currently email-verified: {direct_accounts.get('email_verified_total', 'unknown')}. "
        f"New attributed registrations: {direct_accounts.get('created', 'unknown')}. "
        f"New registrations currently email-verified: {direct_accounts.get('email_verified', 'unknown')}.",
        f"- Direct Workbench source usage through the last complete UTC day: first use {direct_use.get('first_use_total', 'unknown')}, "
        f"repeat use {direct_use.get('repeat_use_total', 'unknown')}. Window milestones: first use "
        f"{direct_use.get('first_use', 'unknown')}, repeat use {direct_use.get('repeat_use', 'unknown')}.",
        "- Registration scope: known, non-test accounts with a verified first source. "
        "Usage counts each account's first and second distinct UTC days with a successful own-input web Workbench task. "
        "Browser actions can repeat. Email verification is a separate account status.",
        f"- Next action: {report['next_action']}",
        f"- [First-party conversion report]({report['source']})",
    ]


def render_markdown(latest: dict[str, Any]) -> str:
    fleet = latest["fleet"]
    paid = fleet["paid_members"] if fleet["paid_members"] is not None else "unknown"
    active = fleet["active_members"] if fleet["active_members"] is not None else "unknown"
    ready = fleet["membership_ready"] if fleet["membership_ready"] is not None else "unknown"
    lines = [f"# Fleet evolution report — {latest['as_of']}", "", "Deterministic, aggregate-only report. Missing data remains unknown; no editorial text, payments or membership rights are changed by this job.", "", "## Fleet counters", "", f"- Sites: {fleet['sites']} (healthy probes: {fleet['healthy']})", f"- Membership ready: {ready} · paid members: {paid} · active members: {active}", f"- Opportunity candidates: {fleet['opportunities']} · stale inputs: {fleet['stale_inputs']}", "", "## Priority actions", "", "| Priority | Site | Action | Mode | Evidence |", "|---:|---|---|---|---|"]
    for row in latest["actions"][:20]:
        evidence = "; ".join(f"{k}={v}" for k, v in row.get("evidence", {}).items() if v is not None)
        lines.append(f"| {row['priority']} | {row['site']} | {row['kind']} | {row['mode']} | {evidence or 'unknown'} |")
    if not latest["actions"]:
        lines.append("| — | — | no measured action | observe | no evidence above thresholds |")
    if trade_quote := latest.get("bpj_trade_quote_growth"):
        lines += render_trade_quote_growth(trade_quote)
    if tt_growth := latest.get("tradetwin_growth"):
        lines += render_tradetwin_growth(tt_growth)
    lines += ["", "## Input freshness", "", "| Input | Date | Age (days) |", "|---|---|---:|"]
    for name, value in latest["input_dates"].items():
        lines.append(f"| {name} | {value or 'unknown'} | {latest['input_ages_days'].get(name) if latest['input_ages_days'].get(name) is not None else 'unknown'} |")
    lines += ["", "## Growth directions", "", "Buyer/value propositions are reviewable hypotheses. Legacy page-view fields do not establish qualified users, paid demand, citations or profit. A recent payment snapshot is not a live checkout guarantee.", ""]
    policy = latest.get("growth_policy")
    if policy:
        if targets := policy.get("revenue_targets"):
            amounts = " → ".join(f"USD {amount:,}" for amount in targets["milestones"])
            deadline = "Target deadline: " + targets["deadline"] + "." if targets.get("deadline") else "No target deadline has been specified."
            lines += ["Owner monthly revenue targets: " + amounts + ". These are targets, not measured revenue. " + deadline,
                      "", targets["accounting_basis"], "", targets["proof"], ""]
        lines += ["| Site | Buyer hypothesis | Existing revenue route | Next action | Expansion gate |", "|---|---|---|---|---|"]
        for site, row in policy["sites"].items():
            cells = [site, row["buyer"], row["existing_revenue"], row["next_action"], row["expansion_gate"]]
            lines.append("| " + " | ".join(str(cell).replace("|", "/").replace("\n", " ") for cell in cells) + " |")
        lines += ["", "Other sites: " + str(policy["other_sites"].get("expansion_gate", "unknown")), "", "Review: " + str(policy.get("review", "unknown"))]
    else:
        lines.append("Growth policy unavailable: review buyers, alternatives and distribution before allocating expansion work.")
    lines += ["", "## Autonomous boundary", "", "- Refresh measured snapshots and derived queues.", "- Keep sitemap lastmod tied to content hashes and ping only changed URLs.", "- Apply the approved growth directions and experiment gates before proposing expansion.", "- Queue copy, pricing, new products and membership experiments for judgement; do not fabricate evidence.", ""]
    lines += ["", pain_radar.markdown(latest.get("user_pain_radar", []))]
    return "\n".join(lines)


def write_if_changed(path: Path, content: str) -> bool:
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--today", default=dt.date.today().isoformat())
    parser.add_argument("--check", action="store_true", help="compute and print without writing")
    args = parser.parse_args()
    today = dt.date.fromisoformat(args.today)
    bpj_reach = None
    if not args.check and today == dt.datetime.now(dt.timezone.utc).date():
        try:
            bpj_reach = fetch_json(BPJ_REACH, timeout=12)
        except (HTTPException, OSError, ValueError):
            pass
    built, site_text = build(today, bpj_reach=bpj_reach)
    print(built["markdown"])
    if args.check:
        return 0
    EVOLUTION.mkdir(parents=True, exist_ok=True)
    write_if_changed(EVOLUTION / "latest.json", f"{json.dumps(built['latest'], ensure_ascii=False, indent=2)}\n")
    write_if_changed(EVOLUTION / "latest.md", built["markdown"])
    history_path = EVOLUTION / "history.json"
    history = read_json(history_path, [])
    if not isinstance(history, list):
        history = []
    history = [row for row in history if isinstance(row, dict) and row.get("as_of") != built["latest"]["as_of"]]
    history.append({
        "as_of": built["latest"]["as_of"],
        "fleet": built["latest"]["fleet"],
        "actions": built["latest"]["actions"][:20],
        "bpj_trade_quote_growth": built["latest"]["bpj_trade_quote_growth"],
    })
    write_if_changed(history_path, f"{json.dumps(history[-30:], ensure_ascii=False, indent=2)}\n")
    for site, manifest in built["manifests"].items():
        site_path = ROOT / SITE_DIRS[site] / "data/fleet-evolution.json"
        write_if_changed(site_path, site_text[site])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
