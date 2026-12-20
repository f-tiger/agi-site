#!/usr/bin/env python3
"""Opportunity packs — the paid product (2026-09-13, owner: 「网站可以提供付费的包,用户购买,可以获取 idea」).

A pack is a dated JSON dossier set built ONLY from data the fleet already produces and may publish:
  * opportunity themes from data/autopilot/opportunities.json (derived facts: Google rising query, how many
    days the request recurred, which subreddits, PH/HN supply, fleet pages) — never Reddit post text/permalinks
  * the matching curated pick from site/data.js (three-tier price ranges, spread, MOQ, compliance difficulty,
    risks, tariff estimate) when tokens overlap
  * Google Trends momentum from site/trends.json when a pick matches
  * duty stack / recall radar: filled by PRD P1 once the official APIs are probed; until then the field says so
Every dossier carries `evidence_dates` and an `honesty` block. Sentences are templates over numbers, no AI.

Gate (pre-registered): a weekly pack is written only with >= MIN_ITEMS dossiers; otherwise nothing is written
and index.json says when the next pack is expected. sample.json (one dossier) is always public.

Usage: python3 tools/gen_idea_packs.py [--selftest] [--min=N] [--today=YYYY-MM-DD]
"""
import csv
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..", "site")
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OPP = os.path.join(ROOT, "data", "autopilot", "opportunities.json")
PACK_DIR = os.path.join(SITE, "packs")
MIN_ITEMS = 10
STOP = set("a an the is are it its of to in on for with and or but if so as at by from into about over app apps tool tools site website want need looking find help anyone does do can could would should has have how what which who why when where free best good new idea ideas thing things way get got use using like just really very also still only even more most some all one two lot people someone somebody make made".split())


def tokens(t):
    return [w for w in re.sub(r"[^a-z0-9äöüß\s]", " ", str(t or "").lower()).split() if len(w) >= 3 and w not in STOP]


def load_picks():
    return load_data_js().get("PRODUCTS") or []

def load_data_js():
    """Evaluate site/data.js with node (strings contain colons, so regex-to-JSON is unsafe)."""
    import subprocess
    js = ("const fs=require('fs');const s=fs.readFileSync(process.argv[1],'utf8');"
          "const f=new Function(s+';return {PRODUCTS: typeof PRODUCTS!==\"undefined\"?PRODUCTS:[], DATA_PROVENANCE: typeof DATA_PROVENANCE!==\"undefined\"?DATA_PROVENANCE:null};');"
          "process.stdout.write(JSON.stringify(f()));")
    r = subprocess.run(["node", "-e", js, os.path.join(SITE, "data.js")], capture_output=True, text=True, timeout=30)
    if r.returncode != 0:
        raise RuntimeError("node failed: " + r.stderr[:200])
    return json.loads(r.stdout)
    js = m.group(1)
    js = re.sub(r"//[^\n]*", "", js)                       # comments
    js = re.sub(r"(\w+)\s*:", r'"\1":', js)                # keys → quoted
    js = re.sub(r'"(https?)":', r"\1:", js)                # undo inside urls
    js = re.sub(r",\s*([\]}])", r"\1", js)                 # trailing commas
    try:
        return json.loads(js)
    except Exception:
        return []


def load_json(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return {}


def match_pick(theme_tokens, picks):
    best, score = None, 0
    for p in picks:
        pt = set(tokens(p.get("name")) + tokens(p.get("trendQuery")) + tokens(p.get("track")))
        n = len(pt & set(theme_tokens))
        if n > score:
            best, score = p, n
    return (best, score) if score >= 2 else (None, 0)


def spread(p):
    try:
        lo = p["retailPrice"][0] / p["price1688"][1]; hi = p["retailPrice"][1] / p["price1688"][0]
        return [round(lo, 1), round(hi, 1)]
    except Exception:
        return None


def dossier(o, picks, trends, today):
    d = (o.get("demand") or [{}])[0]
    q = d.get("q") or o.get("theme")
    pick, n = match_pick(tokens(o.get("theme")) + tokens(q), picks)
    tr = (trends.get("products") or {}).get(pick["id"]) if pick and isinstance(trends.get("products"), dict) else None
    ev_dates = sorted(set((o.get("days_seen") or []) + [today.isoformat()]))
    out = {
        "id": re.sub(r"[^a-z0-9]+", "-", q.lower()).strip("-")[:60],
        "headline": q,
        "state": o.get("state"),
        "score": o.get("score"),
        "demand": {"google_rising": d if d.get("q") else None,
                   "request_recurrence": {"days": len(o.get("days_seen") or []), "first": (o.get("days_seen") or [None])[0], "last": (o.get("days_seen") or [None])[-1], "subreddit": o.get("subreddit") or None, "reddit_search": "https://www.reddit.com/search/?q=" + q.replace(" ", "+")}},
        "supply": {"already_built": o.get("supply") or [], "fleet_pages": o.get("fleet_pages") or []},
        "matched_pick": None,
        "duty_stack": {"status": "pending-P1", "note": "Official HTS/Section 301 lookup lands with PRD P1 after the USITC API probe; until then use /landed-cost with your own rate."},
        "recall_radar": {"status": "pending-P1", "note": "CPSC / EU Safety Gate lookup lands with PRD P1; until then check saferproducts.gov and Safety Gate manually before ordering."},
        "evidence_dates": ev_dates,
        "honesty": ["Derived counts and public feeds only; no Reddit post text is stored or sold.",
                    "Prices and tariff estimates in matched picks are editorial estimates as of 2026-08-22 unless a source is shown.",
                    "Not purchasing, legal or financial advice."],
    }
    if pick:
        pp = (PASSPORTS.get("picks") or {}).get(pick.get("id"))
        if pp and pp.get("general_rate"):
            out["duty_stack"] = {"status": "usitc", "candidate_htsno": sanitize_hts_code(pp.get("candidate_htsno")), "general_rate": pp.get("general_rate"), "heading_general_rates": pp.get("heading_general_rates"), "as_of": pp.get("as_of"), "s301": pp.get("s301"), "note": PASSPORTS.get("disclaimer")}
        rc = (RECALLS.get("picks") or {}).get(pick.get("id"))
        if rc and rc.get("n") is not None:
            out["recall_radar"] = {"status": "cpsc", "n_12mo": rc.get("n"), "latest": rc.get("latest"), "items": rc.get("items"), "keywords": rc.get("keywords"), "as_of": RECALLS.get("generated")}
        out["matched_pick"] = {"id": pick.get("id"), "name": pick.get("name"), "track": pick.get("track"), "tier": pick.get("tier"),
                               "price1688": pick.get("price1688"), "priceAlibaba": pick.get("priceAlibaba"), "retailPrice": pick.get("retailPrice"),
                               "spread_range": spread(pick), "moq": pick.get("moq"), "tariffUS_estimate": pick.get("tariffUS"),
                               "compliance": pick.get("compliance"), "risks": pick.get("risks"), "buyerTip": pick.get("buyerTip"),
                               "token_overlap": n, "trend": tr}
    take = []
    if d.get("q"):
        take.append(f"Google Trends shows '{q}' rising under the seed '{d.get('seed')}' (growth value {d.get('v')}).")
    rd = len(o.get("days_seen") or [])
    if rd >= 2:
        take.append(f"The same request recurred on {rd} distinct days, which is the recurrence bar this pack uses; one-off posts are excluded.")
    if o.get("supply"):
        take.append(f"{len(o['supply'])} matching launch(es) already exist on Product Hunt / HN — treat this as a crowded lane unless your angle differs.")
    else:
        take.append("No matching launch on Product Hunt / HN in the radar window — unproven lane, not an empty one.")
    if pick:
        sp = spread(pick)
        take.append(f"Closest curated pick: {pick.get('name')} (spread ×{sp[0]}–×{sp[1]} retail over 1688, MOQ {pick.get('moq')}, compliance difficulty {((pick.get('compliance') or {}).get('difficulty'))}).")
    out["our_take"] = take
    return out


def week_id(today):
    y, w, _ = today.isocalendar()
    return f"{y}-W{w:02d}"


def sanitize_hts_code(raw):
    text = str(raw or "").strip()
    m = re.match(r"^(\d{4}\.\d{2}\.\d{2})\.\d{2}$", text)
    return m.group(1) if m else text


PASSPORTS = {}
RECALLS = {}


def sellable(o):
    """A dossier is sellable only with evidence beyond one post: rising demand confirmed AND (recurred on >=2 days,
    or existing supply found, or a curated pick matched). 2026-09-13: the first auto-built pack was 9 one-off HN
    questions out of 10 — withdrawn; this rule is the fix, not a bigger number."""
    return o.get("state") == "demand-confirmed" and (len(o.get("days_seen") or []) >= 2 or bool(o.get("supply")) or bool(o.get("_pick")))


def build(opps, picks, trends, today, min_items=MIN_ITEMS):
    global PASSPORTS, RECALLS
    PASSPORTS = load_json(os.path.join(SITE, "passports.json")); RECALLS = load_json(os.path.join(SITE, "recalls.json"))
    rows = sorted(opps, key=lambda o: -(o.get("score") or 0))
    for o in rows:
        d = (o.get("demand") or [{}])[0]
        o["_pick"] = match_pick(tokens(o.get("theme")) + tokens(d.get("q") or ""), picks)[0]
    rows = [o for o in rows if sellable(o)]
    dossiers = [dossier(o, picks, trends, today) for o in rows[:40]]
    sample = dossiers[0] if dossiers else None
    pack = None
    if len(dossiers) >= min_items:
        pack = {"week": week_id(today), "generated": today.isoformat(), "count": len(dossiers), "items": dossiers,
                "license": "Single-buyer use; redistribution not permitted. Data sources and dates inside each item.",
                "build": "tools/gen_idea_packs.py (deterministic, zero AI)"}
    return pack, sample


def write_sample_csv(pack, today):
    """Write deterministic free 10-SKU sample CSV (top-6 + bottom-4 conservative multiple) alongside the weekly pack."""
    if not pack or not pack.get("items"):
        return None
    items = [it for it in pack["items"] if (it.get("matched_pick") or {}).get("worst_landed_usd") is not None]
    if len(items) < 10:
        return None
    ordered = sorted(items, key=lambda d: -(d["matched_pick"].get("conservative_multiple") or 0))
    sample_rows = ordered[:6] + ordered[-4:]
    csv_path = os.path.join(PACK_DIR, f"sample-{pack['week']}.csv")
    headers = [
        "id", "product_name", "category", "fob_1688_low_usd", "fob_1688_high_usd",
        "est_us_tariff_pct", "freight_unit_usd", "worst_case_landed_usd",
        "us_retail_low_usd", "us_retail_high_usd", "conservative_retail_multiple",
        "moq", "source_pack", "hts_candidate", "hts_general_rate",
        "cpsc_recalls_365d", "cn_1688_keyword", "hts_teardown_url",
    ]
    def _num(v):
        if v is None:
            return ""
        fv = float(v)
        return int(fv) if fv.is_integer() else fv
    with open(csv_path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(headers)
        for d in sample_rows:
            mp = d["matched_pick"]
            ds = d.get("duty_stack") or {}
            rr = d.get("recall_radar") or {}
            hts_short = sanitize_hts_code(ds.get("candidate_htsno"))
            hts_url = f"https://source.agiscorecard.com/hts/{d['id']}" if os.path.isfile(os.path.join(SITE, "hts", f"{d['id']}.html")) else ""
            w.writerow([
                d["id"],
                mp.get("name") or "",
                mp.get("track") or "",
                _num((mp.get("price1688") or [None])[0]),
                _num((mp.get("price1688") or [None, None])[1]),
                _num(round(float(mp.get("tariffUS_estimate") or 0) * 100, 1)),
                _num(mp.get("freight_unit_usd")),
                _num(mp.get("worst_landed_usd")),
                _num((mp.get("retailPrice") or [None])[0]),
                _num((mp.get("retailPrice") or [None, None])[1]),
                _num(mp.get("conservative_multiple")),
                mp.get("moq") or "",
                "https://source.agiscorecard.com/packs",
                hts_short,
                ds.get("general_rate") or "",
                rr.get("n_12mo") if rr.get("status") == "cpsc" else "",
                mp.get("q1688") or "",
                hts_url,
            ])
    return csv_path


def _num_val(v):
    if v is None or v == "":
        return ""
    fv = float(v)
    return int(fv) if fv.is_integer() else round(fv, 4)


def compute_longitudinal_archive(week_packs):
    """Build deterministic longitudinal time-series rows and Week-over-Week tariff/recall diffs across weekly packs (Sink C)."""
    ordered = sorted(
        [p for p in (week_packs or []) if isinstance(p, dict) and p.get("week") and isinstance(p.get("items"), list)],
        key=lambda p: str(p["week"]),
    )
    csv_rows = []
    week_summaries = []
    prev_by_id = None
    prev_week = None
    for pack in ordered:
        wk = str(pack["week"])
        gen = str(pack.get("generated") or "")
        cur_by_id = {}
        mults = []
        max_tar = 0.0
        total_recalls = 0
        for d in pack["items"]:
            mp = d.get("matched_pick") or {}
            sid = str(d.get("id") or mp.get("id") or "")
            if not sid or mp.get("worst_landed_usd") is None:
                continue
            ds = d.get("duty_stack") or {}
            rr = d.get("recall_radar") or {}
            fob_lo = (mp.get("price1688") or [None])[0]
            fob_hi = (mp.get("price1688") or [None, None])[1]
            tar_pct = round(float(mp.get("tariffUS_estimate") or 0.0) * 100.0, 1)
            landed = mp.get("worst_landed_usd")
            mult = mp.get("conservative_multiple")
            hts_code = sanitize_hts_code(ds.get("candidate_htsno"))
            hts_rate = str(ds.get("general_rate") or "")
            recalls_n = int(rr["n_12mo"]) if (rr.get("status") == "cpsc" and rr.get("n_12mo") is not None) else None
            if mult is not None:
                mults.append(float(mult))
            if tar_pct > max_tar:
                max_tar = tar_pct
            if recalls_n is not None:
                total_recalls += recalls_n
            row = {
                "week": wk,
                "generated": gen,
                "sku_id": sid,
                "product_name": mp.get("name") or "",
                "category": mp.get("track") or "",
                "fob_1688_low_usd": _num_val(fob_lo),
                "fob_1688_high_usd": _num_val(fob_hi),
                "est_us_tariff_pct": _num_val(tar_pct),
                "worst_case_landed_usd": _num_val(landed),
                "conservative_retail_multiple": _num_val(mult),
                "hts_candidate": hts_code,
                "hts_general_rate": hts_rate,
                "cpsc_recalls_365d": "" if recalls_n is None else recalls_n,
            }
            csv_rows.append(row)
            cur_by_id[sid] = row
        mults.sort()
        median_mult = round(mults[len(mults) // 2], 2) if mults else None
        diff = None
        if prev_by_id is not None:
            new_skus = sorted(set(cur_by_id) - set(prev_by_id))
            removed_skus = sorted(set(prev_by_id) - set(cur_by_id))
            tariff_changes, recall_changes, landed_changes = [], [], []
            for sid in sorted(set(cur_by_id) & set(prev_by_id)):
                a, b = prev_by_id[sid], cur_by_id[sid]
                if a["est_us_tariff_pct"] != b["est_us_tariff_pct"] or a["hts_general_rate"] != b["hts_general_rate"]:
                    tariff_changes.append({"sku_id": sid, "from_pct": a["est_us_tariff_pct"], "to_pct": b["est_us_tariff_pct"], "from_hts_rate": a["hts_general_rate"], "to_hts_rate": b["hts_general_rate"]})
                if a["cpsc_recalls_365d"] != b["cpsc_recalls_365d"]:
                    recall_changes.append({"sku_id": sid, "from": a["cpsc_recalls_365d"], "to": b["cpsc_recalls_365d"]})
                if a["worst_case_landed_usd"] != b["worst_case_landed_usd"]:
                    landed_changes.append({"sku_id": sid, "from_usd": a["worst_case_landed_usd"], "to_usd": b["worst_case_landed_usd"]})
            diff = {
                "from_week": prev_week,
                "to_week": wk,
                "new_skus": new_skus,
                "removed_skus": removed_skus,
                "tariff_changes": tariff_changes,
                "recall_changes": recall_changes,
                "landed_changes": landed_changes,
                "total_deltas": len(new_skus) + len(removed_skus) + len(tariff_changes) + len(recall_changes) + len(landed_changes),
            }
        week_summaries.append({
            "week": wk,
            "generated": gen,
            "sku_count": len(cur_by_id),
            "median_conservative_multiple": median_mult,
            "max_est_tariff_pct": max_tar,
            "total_cpsc_recalls_365d": total_recalls,
            "wow_diff": diff,
        })
        prev_by_id = cur_by_id
        prev_week = wk
    changelog = {
        "schema_version": 1,
        "dataset": "SourceRadar Longitudinal US Tariff & CPSC Recall Archive",
        "weeks_tracked": len(week_summaries),
        "first_week": week_summaries[0]["week"] if week_summaries else None,
        "latest_week": week_summaries[-1]["week"] if week_summaries else None,
        "total_sku_week_rows": len(csv_rows),
        "csv_url": "https://source.agiscorecard.com/packs/tariff-history.csv",
        "weeks": week_summaries,
    }
    return csv_rows, changelog


def write_longitudinal_archive(pack_dir=PACK_DIR):
    """Scan all dated weekly pack JSONs in pack_dir and emit tariff-history.csv + history-changelog.json."""
    week_packs = []
    if os.path.isdir(pack_dir):
        for fname in sorted(os.listdir(pack_dir)):
            if re.fullmatch(r"\d{4}-W\d{2}\.json", fname):
                loaded = load_json(os.path.join(pack_dir, fname))
                if loaded.get("week") and loaded.get("items"):
                    week_packs.append(loaded)
    csv_rows, changelog = compute_longitudinal_archive(week_packs)
    if not csv_rows:
        return None
    headers = [
        "week", "generated", "sku_id", "product_name", "category",
        "fob_1688_low_usd", "fob_1688_high_usd", "est_us_tariff_pct",
        "worst_case_landed_usd", "conservative_retail_multiple",
        "hts_candidate", "hts_general_rate", "cpsc_recalls_365d",
    ]
    csv_path = os.path.join(pack_dir, "tariff-history.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=headers)
        w.writeheader()
        w.writerows(csv_rows)
    json_path = os.path.join(pack_dir, "history-changelog.json")
    open(json_path, "w", encoding="utf-8").write(json.dumps(changelog, ensure_ascii=False, indent=1) + "\n")
    return changelog


def write_all(pack, sample, today, existing_index):
    os.makedirs(PACK_DIR, exist_ok=True)
    weeks = list(existing_index.get("weeks") or [])
    if pack:
        open(os.path.join(PACK_DIR, f"{pack['week']}.json"), "w", encoding="utf-8").write(json.dumps(pack, ensure_ascii=False, indent=1))
        write_sample_csv(pack, today)
        if not any(w.get("week") == pack["week"] for w in weeks):
            weeks.append({"week": pack["week"], "generated": pack["generated"], "count": pack["count"]})
        else:
            for w in weeks:
                if w["week"] == pack["week"]:
                    w.update({"generated": pack["generated"], "count": pack["count"]})
    write_longitudinal_archive(PACK_DIR)
    index = {"generated": today.isoformat(), "latest": (weeks[-1]["week"] if weeks else None), "weeks": weeks[-12:],
             "min_items": MIN_ITEMS, "note": "A pack is published only with >= min_items dossiers; buyers get the latest week at purchase time."}
    same = {k: v for k, v in existing_index.items() if k != "generated"} == {k: v for k, v in index.items() if k != "generated"}
    if not (same and os.path.exists(os.path.join(PACK_DIR, "index.json"))):   # avoid a daily no-op commit + deploy
        open(os.path.join(PACK_DIR, "index.json"), "w", encoding="utf-8").write(json.dumps(index, ensure_ascii=False, indent=1))
    if sample:
        open(os.path.join(PACK_DIR, "sample.json"), "w", encoding="utf-8").write(json.dumps({"sample": True, "generated": today.isoformat(), "item": sample}, ensure_ascii=False, indent=1))
    return index


def selftest():
    T = dt.date(2026, 9, 13)
    picks = [{"id": "pet-fountain", "name": "Wireless-Pump Pet Water Fountain", "track": "Pet", "tier": "profit", "price1688": [8, 14], "priceAlibaba": [12, 20], "retailPrice": [39, 79], "moq": 200, "tariffUS": 0.33, "compliance": {"difficulty": "medium"}, "risks": "r", "buyerTip": "t", "trendQuery": "cat water fountain"}]
    mk = lambda i, days=("2026-09-01", "2026-09-09"), st="demand-confirmed": {"theme": f"is there a quiet cat water fountain {i}", "state": st, "days_seen": list(days), "subreddit": "cats", "score": 10 - i * 0.1,
                                                        "demand": [{"q": f"quiet cat water fountain {i}", "v": 900, "seed": "pet"}] if st == "demand-confirmed" else [], "supply": [], "fleet_pages": []}
    pack, sample = build([mk(i) for i in range(10)], picks, {}, T)
    pack2, _ = build([mk(i) for i in range(3)], picks, {}, T)
    scouts, _ = build([mk(i, st="scout") for i in range(12)], picks, {}, T)
    live = load_picks()
    curated_pack, curated_sample = build_curated_pack(
        live,
        load_json(os.path.join(SITE, "trends.json")),
        load_json(os.path.join(SITE, "passports.json")),
        load_json(os.path.join(SITE, "recalls.json")),
        load_json(os.path.join(SITE, "rising.json")),
        T,
    )
    non_empty_kw = sum(1 for d in curated_pack["items"] if (d.get("matched_pick") or {}).get("q1688"))
    w1 = {"week": "2026-W50", "generated": "2026-12-12", "items": [{"id": "sku-a", "matched_pick": {"id": "sku-a", "name": "SKU A", "track": "Home", "price1688": [4, 6], "tariffUS_estimate": 0.33, "worst_landed_usd": 10.0, "conservative_multiple": 3.0}, "duty_stack": {"candidate_htsno": "8509.80.50", "general_rate": "4.2%"}, "recall_radar": {"status": "cpsc", "n_12mo": 1}}]}
    w2 = {"week": "2026-W51", "generated": "2026-12-19", "items": [{"id": "sku-a", "matched_pick": {"id": "sku-a", "name": "SKU A", "track": "Home", "price1688": [4, 6], "tariffUS_estimate": 0.40, "worst_landed_usd": 10.8, "conservative_multiple": 2.8}, "duty_stack": {"candidate_htsno": "8509.80.50", "general_rate": "4.2%"}, "recall_radar": {"status": "cpsc", "n_12mo": 3}}]}
    hist_rows, hist_log = compute_longitudinal_archive([w2, w1])
    wow = hist_log["weeks"][-1]["wow_diff"]
    checks = [
        ("pack built at >= MIN_ITEMS", pack is not None and pack["count"] == 10 and pack["week"] == "2026-W37"),
        ("no pack below MIN_ITEMS, sample still exists", pack2 is None and sample is not None),
        ("12 one-off scouts never make a pack (2026-09-13 lesson)", scouts is None),
        ("sellable: confirmed + one-day + no supply + no pick → not sellable", not sellable({"state": "demand-confirmed", "days_seen": ["2026-09-01"], "supply": [], "_pick": None})),
        ("dossier headline is the Google query", sample["headline"].startswith("quiet cat water fountain")),
        ("pick matched by token overlap", sample["matched_pick"] and sample["matched_pick"]["id"] == "pet-fountain" and sample["matched_pick"]["spread_range"] == [2.8, 9.9]),
        ("no reddit permalink anywhere", "/comments/" not in json.dumps(pack)),
        ("P1 fields honest: pending until the official files exist, then their source name", sample["duty_stack"]["status"] in ("pending-P1", "usitc") and sample["recall_radar"]["status"] in ("pending-P1", "cpsc")),
        ("our_take mentions recurrence", any("recurred" in t for t in sample["our_take"])),
        ("live data.js parses (31 picks)", len(live) == 31),
        ("curated pack extracts cnKeyword into q1688 for all 31 picks", non_empty_kw == 31),
        ("curated sample links /hts/ teardown page when built", any("/hts/" in u for u in ((curated_sample or {}).get("supply") or {}).get("fleet_pages") or [])),
        ("longitudinal archive computes chronological WoW tariff, landed, and CPSC recall deltas", len(hist_rows) == 2 and hist_log["weeks_tracked"] == 2 and wow["from_week"] == "2026-W50" and len(wow["tariff_changes"]) == 1 and len(wow["recall_changes"]) == 1 and len(wow["landed_changes"]) == 1),
    ]
    for n, ok in checks:
        print(("✅ " if ok else "❌ ") + n)
    return 0 if all(ok for _, ok in checks) else 1


def build_curated_pack(picks, trends, passports, recalls, rising, today):
    """Build a deterministic 31-SKU Sourcing & Tariff Intelligence Pack from verified site datasets
    (data.js + official USITC passports.json + official CPSC recalls.json + Google Trends trends.json/rising.json).
    Zero AI, zero fabricated figures, every item dated and provenance-tagged."""
    t_prods = trends.get("products") if isinstance(trends.get("products"), dict) else {}
    p_map = passports.get("picks") if isinstance(passports.get("picks"), dict) else {}
    r_map = recalls.get("picks") if isinstance(recalls.get("picks"), dict) else {}
    rising_seeds = rising.get("seeds") if isinstance(rising.get("seeds"), dict) else {}
    rising_flat = []
    for seed, rows in rising_seeds.items():
        if isinstance(rows, list):
            for item in rows:
                if isinstance(item, dict) and item.get("q"):
                    rising_flat.append({"q": item["q"], "v": item.get("v"), "seed": seed})
    dossiers = []
    for p in picks:
        pid = p.get("id")
        if not pid:
            continue
        tr = t_prods.get(pid)
        pp = p_map.get(pid)
        rc = r_map.get(pid)
        sp = spread(p)
        lo_fac, hi_fac = (p.get("price1688") or [0, 0])[:2]
        lo_ret, hi_ret = (p.get("retailPrice") or [0, 0])[:2]
        tar = float(p.get("tariffUS") or 0.0)
        fr = float(p.get("freightUnit") or 0.0)
        moq = int(p.get("moq") or 0)
        worst_landed = round(hi_fac * (1.0 + tar) + fr, 2) if hi_fac else None
        best_landed = round(lo_fac * (1.0 + tar) + fr, 2) if lo_fac else None
        cons_mult = round(lo_ret / worst_landed, 2) if (worst_landed and lo_ret) else None
        opt_mult = round(hi_ret / best_landed, 2) if (best_landed and hi_ret) else None
        first_order_goods = round(moq * hi_fac, 2) if (moq and hi_fac) else None
        ptokens = set(tokens(p.get("name")) + tokens(p.get("trendQuery")) + tokens(p.get("track")))
        matched_rising = next((r for r in rising_flat if len(ptokens & set(tokens(r["q"]))) >= 1), None)
        ev_dates = sorted(set(d for d in [
            str(trends.get("updated") or "")[:10],
            str(passports.get("generated") or "")[:10],
            str(recalls.get("generated") or "")[:10],
            today.isoformat(),
        ] if d))
        duty_stack = {"status": "pending-P1", "note": "Confirm live HTS rate on hts.usitc.gov."}
        if pp and pp.get("general_rate"):
            duty_stack = {
                "status": "usitc",
                "candidate_htsno": sanitize_hts_code(pp.get("candidate_htsno")),
                "general_rate": pp.get("general_rate"),
                "heading_general_rates": pp.get("heading_general_rates"),
                "as_of": pp.get("as_of"),
                "s301": pp.get("s301"),
                "note": passports.get("disclaimer"),
            }
        recall_radar = {"status": "pending-P1", "note": "Check saferproducts.gov and EU Safety Gate manually."}
        if rc and rc.get("n") is not None:
            recall_radar = {
                "status": "cpsc",
                "n_12mo": rc.get("n"),
                "latest": rc.get("latest"),
                "items": rc.get("items"),
                "keywords": rc.get("keywords"),
                "as_of": recalls.get("generated"),
            }
        kw_1688 = p.get("cnKeyword") or p.get("q1688") or p.get("search1688") or ""
        fleet_pages = ["https://source.agiscorecard.com/sourcing-margins"]
        if os.path.isfile(os.path.join(SITE, "hts", f"{pid}.html")):
            fleet_pages.append(f"https://source.agiscorecard.com/hts/{pid}")
        take = [
            f"Conservative gross multiple {cons_mult}x (worst landed ${worst_landed} vs low retail ${lo_ret}); optimistic {opt_mult}x (best landed ${best_landed} vs high retail ${hi_ret}).",
            f"First-order goods cash estimate: ${first_order_goods:,.0f} at MOQ {moq} (before duty, freight, lab testing, and inspection).",
            f"1688 Chinese factory search keyword: {kw_1688 or 'n/a'} · compliance difficulty: {((p.get('compliance') or {}).get('difficulty') or 'n/a')}.",
        ]
        if duty_stack.get("status") == "usitc":
            take.append(f"USITC candidate HTS {duty_stack.get('candidate_htsno')} general rate {duty_stack.get('general_rate')} (as of {duty_stack.get('as_of')}).")
        if recall_radar.get("status") == "cpsc":
            take.append(f"CPSC 12-month recall radar: {recall_radar.get('n_12mo')} matching recall(s) as of {recall_radar.get('as_of')}.")
        dossiers.append({
            "id": pid,
            "headline": f"{p.get('name')} ({p.get('track')})",
            "state": "curated-verified",
            "score": round(float(cons_mult or 0), 2),
            "demand": {
                "google_rising": matched_rising or ({"q": p.get("trendQuery"), "v": (tr or {}).get("direction") or "tracked", "seed": p.get("track")} if p.get("trendQuery") else None),
                "request_recurrence": {
                    "days": 1,
                    "first": ev_dates[0] if ev_dates else today.isoformat(),
                    "last": ev_dates[-1] if ev_dates else today.isoformat(),
                    "subreddit": None,
                    "reddit_search": "https://www.reddit.com/search/?q=" + str(p.get("trendQuery") or p.get("name") or "").replace(" ", "+"),
                },
            },
            "supply": {"already_built": [], "fleet_pages": fleet_pages},
            "matched_pick": {
                "id": pid,
                "name": p.get("name"),
                "track": p.get("track"),
                "tier": p.get("tier"),
                "q1688": kw_1688,
                "price1688": p.get("price1688"),
                "priceAlibaba": p.get("priceAlibaba"),
                "retailPrice": p.get("retailPrice"),
                "spread_range": sp,
                "conservative_multiple": cons_mult,
                "optimistic_multiple": opt_mult,
                "worst_landed_usd": worst_landed,
                "first_order_goods_usd": first_order_goods,
                "moq": moq,
                "tariffUS_estimate": tar,
                "freight_unit_usd": fr,
                "compliance": p.get("compliance"),
                "risks": p.get("risks"),
                "buyerTip": p.get("buyerTip"),
                "orderBy": p.get("orderBy"),
                "trend": tr,
            },
            "duty_stack": duty_stack,
            "recall_radar": recall_radar,
            "evidence_dates": ev_dates,
            "our_take": take,
            "honesty": [
                "Derived from SourceRadar's 31 curated picks, official USITC HTS passports.json, official CPSC 12-month recalls.json, and Google Trends feeds.",
                "Factory/retail bands are researched editorial reference ranges, not audited invoices; verify live HTS/§301 rates with a licensed customs broker.",
                "Not purchasing, customs, legal, or financial advice.",
            ],
        })
    dossiers.sort(key=lambda d: -(d.get("score") or 0))
    pack = {
        "week": week_id(today),
        "generated": today.isoformat(),
        "count": len(dossiers),
        "edition": "SourceRadar 31-SKU Sourcing, Margin & USITC/CPSC Duty Intelligence Pack",
        "items": dossiers,
        "license": "Single-buyer commercial use; redistribution not permitted. Data sources and dates inside each item.",
        "build": "tools/gen_idea_packs.py (curated-31 + official USITC/CPSC/Trends join, deterministic, zero AI)",
    }
    sample = dossiers[0] if dossiers else None
    return pack, sample


def main(argv):
    if "--selftest" in argv:
        return selftest()
    today = dt.date.today(); mn = MIN_ITEMS
    for a in argv:
        if a.startswith("--today="): today = dt.date.fromisoformat(a.split("=", 1)[1])
        if a.startswith("--min="): mn = int(a.split("=", 1)[1])
    opps = (load_json(OPP).get("opportunities") or [])
    picks = load_picks(); trends = load_json(os.path.join(SITE, "trends.json"))
    pack, sample = build(opps, picks, trends, today, mn)
    if pack is None and len(picks) >= mn:
        passports = load_json(os.path.join(SITE, "passports.json"))
        recalls = load_json(os.path.join(SITE, "recalls.json"))
        rising = load_json(os.path.join(SITE, "rising.json"))
        pack, sample = build_curated_pack(picks, trends, passports, recalls, rising, today)
    index = write_all(pack, sample, today, load_json(os.path.join(PACK_DIR, "index.json")))
    print(f"packs: {'wrote ' + pack['week'] + ' (' + str(pack['count']) + ' items)' if pack else 'no pack (' + str(len(opps)) + ' candidates < ' + str(mn) + ')'}; latest={index['latest']}; sample={'yes' if sample else 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
