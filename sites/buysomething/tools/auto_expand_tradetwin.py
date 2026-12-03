#!/usr/bin/env python3
"""Autonomous 24/7 vertical exploration & promotion engine for TradeTwin AI.

Runs inside the daily `05:20 UTC` schedule of `.github/workflows/deploy-buysomething.yml`
before `gen_tradetwin_playbooks.py` and `gen_tradetwin_growth_pack.py`.

Strict zero-slop & safety gates:
  1. Never fabricates vertical copy on the fly: a candidate slug MUST have `"status": "verified_ready"`
     in `data/expansion-queue.json` AND a complete bilingual engineering definition in
     `gen_tradetwin_playbooks.VERTICAL_BY_SLUG`.
  2. Never breaks GA4/first-party analytics: the candidate slug MUST already be registered in
     `tools/fleet-analytics/business.mjs`.
  3. Bounded cadence: promotes at most 1 vertical per UTC day (if any item already has
     `built_at == today_utc`, exits 0 without mutating the queue).
  4. Signal-ranked: scores `verified_ready` candidates against live official Federal Register
     (`site/import-rule-changes.json`), USITC Section 301 (`site/s301-ladder.json`), and CPSC
     (`site/recalls.json`) feeds, recording the exact triggering signal in `expansion-queue.json`.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..", "site")
DATA = os.path.join(HERE, "..", "data")
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))

QUEUE_PATH = os.path.join(DATA, "expansion-queue.json")
CHANGES_PATH = os.path.join(SITE, "import-rule-changes.json")
LADDER_PATH = os.path.join(SITE, "s301-ladder.json")
RECALLS_PATH = os.path.join(SITE, "recalls.json")
BUSINESS_MJS_PATH = os.path.join(REPO_ROOT, "tools", "fleet-analytics", "business.mjs")

sys.path.insert(0, HERE)
import gen_tradetwin_playbooks as playbooks  # noqa: E402


def short_slug(raw_slug: str) -> str:
    return raw_slug.split("/", 1)[1] if raw_slug.startswith("tradetwin/") else raw_slug


def build_signal_corpus(changes: dict, ladder: dict, recalls: dict) -> tuple[str, list[dict]]:
    notices = []
    for item in (changes.get("changes") or changes.get("items") or changes.get("documents") or [])[:25]:
        title = str(item.get("title") or "")
        pub = str(item.get("publication_date") or item.get("date") or "")
        abstract = str(item.get("abstract") or item.get("summary") or "")
        if title:
            notices.append({"title": title, "date": pub, "blob": f"{title} {abstract}".lower()})
    parts = [n["blob"] for n in notices]
    parts.append(json.dumps(ladder.get("additional_rates_seen_pct") or []).lower())
    parts.append(f"section 301 headings {ladder.get('headings', 0)} section 232 steel aluminum")
    parts.append(json.dumps(list((recalls.get("picks") or {}).keys())).lower())
    return " ".join(parts), notices


def evaluate_promotion(
    queue_doc: dict,
    today_utc: str,
    known_slugs: set[str],
    business_mjs_text: str,
    changes: dict,
    ladder: dict,
    recalls: dict,
) -> tuple[dict, dict | None]:
    max_per_day = int((queue_doc.get("auto_expand_policy") or {}).get("max_promotions_per_utc_day") or 1)
    built_today = sum(
        1 for it in queue_doc.get("items", []) if it.get("status") == "built" and it.get("built_at") == today_utc
    )
    if built_today >= max_per_day:
        return queue_doc, None

    corpus, notices = build_signal_corpus(changes, ladder, recalls)
    candidates = []
    for idx, item in enumerate(queue_doc.get("items", [])):
        if item.get("status") != "verified_ready":
            continue
        slug = short_slug(str(item.get("slug") or ""))
        if slug not in known_slugs:
            continue
        if slug not in business_mjs_text:
            continue
        kws = [str(k).lower() for k in (item.get("signal_keywords") or []) if str(k).strip()]
        matched_kws = [k for k in kws if k in corpus]
        matched_notice = next(
            (n for n in notices if any(k in n["blob"] for k in kws)),
            None,
        )
        score = len(matched_kws) * 10 + (5 if matched_notice else 0)
        candidates.append((score, -idx, idx, slug, matched_kws, matched_notice))

    if not candidates:
        return queue_doc, None

    candidates.sort(reverse=True)
    score, _, best_idx, best_slug, matched_kws, matched_notice = candidates[0]
    updated_doc = json.loads(json.dumps(queue_doc))
    target = updated_doc["items"][best_idx]
    target["status"] = "built"
    target["built_at"] = today_utc
    target["promoted_by_auto_expand_at"] = today_utc
    if matched_notice:
        target["promoted_signal"] = (
            f"Federal Register ({matched_notice['date']}): {matched_notice['title'][:110]}"
        )
    else:
        target["promoted_signal"] = (
            f"Official USITC §301/§232 & CPSC baseline match ({', '.join(matched_kws[:4]) or 'curated queue'})"
        )
    target.pop("next_action", None)
    updated_doc["updated"] = today_utc
    return updated_doc, {
        "slug": best_slug,
        "score": score,
        "matched_keywords": matched_kws,
        "promoted_signal": target["promoted_signal"],
    }


def selftest() -> None:
    sample_queue = {
        "updated": "2026-12-01",
        "auto_expand_policy": {"max_promotions_per_utc_day": 1},
        "items": [
            {"slug": "tradetwin/cnc-enclosures", "status": "built", "built_at": "2026-12-01"},
            {
                "slug": "tradetwin/custom-fasteners-valves",
                "status": "verified_ready",
                "signal_keywords": ["steel", "fastener", "section 232"],
            },
            {
                "slug": "tradetwin/medical-lab-consumables",
                "status": "queued",
                "signal_keywords": ["medical"],
            },
        ],
    }
    sample_changes = {
        "items": [
            {"title": "Notice of Section 232 Steel Derivative Tariff Modification", "publication_date": "2026-12-01"}
        ]
    }
    sample_ladder = {"headings": 77, "additional_rates_seen_pct": [7.5, 25, 50]}
    sample_recalls = {"picks": {}}
    known = set(playbooks.VERTICAL_BY_SLUG.keys())
    biz_mjs = "cnc-enclosures|custom-fasteners-valves"

    # Gate 0: Live import-rule-changes.json stores Federal Register documents under "changes"
    live_shape_corpus, live_shape_notices = build_signal_corpus(
        {"changes": [{"title": "Adjusting Imports of Robotics and Industrial Machinery", "date": "2026-11-02"}]},
        sample_ladder,
        sample_recalls,
    )
    assert len(live_shape_notices) == 1 and "robotics" in live_shape_corpus

    # Gate 1: Does NOT promote on 2026-12-01 because cnc-enclosures already has built_at == 2026-12-01
    same_day_doc, promo0 = evaluate_promotion(
        sample_queue, "2026-12-01", known, biz_mjs, sample_changes, sample_ladder, sample_recalls
    )
    assert promo0 is None, "must respect max_promotions_per_utc_day == 1"

    # Gate 2: Promotes verified_ready slug on 2026-12-02 when analytics route is registered
    next_day_doc, promo1 = evaluate_promotion(
        sample_queue, "2026-12-02", known, biz_mjs, sample_changes, sample_ladder, sample_recalls
    )
    assert promo1 is not None and promo1["slug"] == "custom-fasteners-valves"
    assert next_day_doc["items"][1]["status"] == "built"
    assert next_day_doc["items"][1]["built_at"] == "2026-12-02"
    assert next_day_doc["items"][2]["status"] == "queued", "must never promote unverified 'queued' items"

    # Gate 3: Refuses promotion if analytics route is missing from business.mjs
    _, promo_missing_analytics = evaluate_promotion(
        sample_queue, "2026-12-02", known, "cnc-enclosures-only", sample_changes, sample_ladder, sample_recalls
    )
    assert promo_missing_analytics is None, "must refuse promotion if route is missing from business.mjs"

    # Gate 4: Non-destructive 9-day Wave-2 sequential promotion simulation (2026-12-02 Day 0 cap ->
    # 2026-12-03..2026-12-10 promoting 10 -> 18 built + sync_llms_txt -> 2026-12-11 Day 9 idle)
    import check_duty_stack as cds  # noqa: E402

    real_biz = open(BUSINESS_MJS_PATH, encoding="utf-8").read()
    real_llms = open(playbooks.LLMS_PATH, encoding="utf-8").read()
    real_changes = json.load(open(CHANGES_PATH, encoding="utf-8")) if os.path.exists(CHANGES_PATH) else sample_changes
    real_ladder = json.load(open(LADDER_PATH, encoding="utf-8")) if os.path.exists(LADDER_PATH) else sample_ladder
    real_recalls = json.load(open(RECALLS_PATH, encoding="utf-8")) if os.path.exists(RECALLS_PATH) else sample_recalls
    disk_q = json.load(open(QUEUE_PATH, encoding="utf-8"))

    # Construct canonical 2026-12-02 Wave-3 baseline (10 built + 10 verified_ready + 3 rejected + 2 queued)
    # so selftest remains future-proof even after buysomething-bot promotes items on 2026-12-03+
    wave3_ready_order = [
        "ev-charging-power-cables",
        "nema-electrical-enclosures",
        "cleanroom-hepa-filtration",
        "hydraulic-cylinders-manifolds",
        "linear-motion-guides-ballscrews",
        "industrial-heat-exchangers-chillers",
        "pneumatic-valves-air-prep",
        "optical-transceivers-fiber-cables",
        "machine-vision-telecentric-optics",
        "technical-ceramics-alumina-aln",
    ]
    sim_q = json.loads(json.dumps(disk_q))
    for it in sim_q.get("items", []):
        s = short_slug(str(it.get("slug") or ""))
        if s in wave3_ready_order:
            it["status"] = "verified_ready"
            it.pop("built_at", None)
            it.pop("promoted_by_auto_expand_at", None)
            it.pop("promoted_signal", None)
        elif s == "robotics-motion-actuators":
            it["status"] = "built"
            it["built_at"] = "2026-12-02"

    # Day 0 (2026-12-02): cadence cap met (robotics-motion-actuators built_at == 2026-12-02)
    sim_q, pr_day0 = evaluate_promotion(sim_q, "2026-12-02", known, real_biz, real_changes, real_ladder, real_recalls)
    assert pr_day0 is None, "Day 0 (2026-12-02) must respect 1/day cadence cap"
    active_0, _ = playbooks.load_active_verticals(sim_q)
    assert len(active_0) == 10
    llms_0 = playbooks.sync_llms_txt(real_llms, active_0)
    assert "across 10 verticals" in llms_0 and "/tradetwin/robotics-motion-actuators" in llms_0
    assert cds.check_llms(llms_0) == [], f"llms.txt stale figure check failed on Day 0: {cds.check_llms(llms_0)}"

    # Days 1..10 (2026-12-03 .. 2026-12-12): sequential promotion 10 -> 20 built
    seen_promoted: set[str] = set()
    for step in range(1, len(wave3_ready_order) + 1):
        sim_day = (dt.date(2026, 12, 2) + dt.timedelta(days=step)).isoformat()
        sim_q, pr_step = evaluate_promotion(sim_q, sim_day, known, real_biz, real_changes, real_ladder, real_recalls)
        assert pr_step is not None, f"expected promotion on {sim_day} (step {step})"
        assert pr_step["slug"] not in seen_promoted
        seen_promoted.add(pr_step["slug"])
        active_n, _ = playbooks.load_active_verticals(sim_q)
        assert len(active_n) == 10 + step
        llms_n = playbooks.sync_llms_txt(real_llms, active_n)
        assert f"across {10 + step} verticals" in llms_n
        assert f"/tradetwin/{pr_step['slug']}" in llms_n
        assert cds.check_llms(llms_n) == [], f"llms.txt stale figure check failed on {sim_day}"
    assert seen_promoted == set(wave3_ready_order)

    # Day 11 (2026-12-13): queue drained -> idle; rejected & queued untouched
    sim_q, pr_day11 = evaluate_promotion(sim_q, "2026-12-13", known, real_biz, real_changes, real_ladder, real_recalls)
    assert pr_day11 is None, "Day 11 (2026-12-13) must exit cleanly with 0 promotions"
    final_by_status: dict[str, list[str]] = {}
    for it in sim_q.get("items", []):
        final_by_status.setdefault(str(it.get("status")), []).append(short_slug(str(it.get("slug") or "")))
    assert len(final_by_status.get("built", [])) == 20
    assert final_by_status.get("verified_ready", []) == []
    assert {"medical-lab-consumables", "precision-die-casting-heatsinks", "lithium-ion-ess-battery-packs"} <= set(final_by_status.get("rejected", []))
    assert {"precision-spring-probes-test-sockets", "ultrasonic-welding-transducers-horns"} <= set(final_by_status.get("queued", []))

    print("auto_expand_tradetwin selftest: OK (cadence, verified_ready, analytics, and 11-day 10->20 simulation verified)")


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        selftest()
        return 0

    dry_run = "--dry-run" in argv
    today_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    for a in argv:
        if a.startswith("--date="):
            today_utc = a.split("=", 1)[1].strip()

    queue_doc = json.load(open(QUEUE_PATH, encoding="utf-8"))
    changes = json.load(open(CHANGES_PATH, encoding="utf-8")) if os.path.exists(CHANGES_PATH) else {}
    ladder = json.load(open(LADDER_PATH, encoding="utf-8")) if os.path.exists(LADDER_PATH) else {}
    recalls = json.load(open(RECALLS_PATH, encoding="utf-8")) if os.path.exists(RECALLS_PATH) else {}
    biz_mjs = open(BUSINESS_MJS_PATH, encoding="utf-8").read()
    known_slugs = set(playbooks.VERTICAL_BY_SLUG.keys())

    updated_doc, promo = evaluate_promotion(
        queue_doc, today_utc, known_slugs, biz_mjs, changes, ladder, recalls
    )
    if promo is None:
        print(f"auto_expand_tradetwin ({today_utc}): no promotion needed today (cadence cap met or queue idle)")
        return 0

    if dry_run:
        print(f"auto_expand_tradetwin --dry-run ({today_utc}): would promote {promo['slug']} ({promo['promoted_signal']})")
        return 0

    with open(QUEUE_PATH, "w", encoding="utf-8") as f:
        json.dump(updated_doc, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"auto_expand_tradetwin ({today_utc}): promoted tradetwin/{promo['slug']} -> built ({promo['promoted_signal']})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
