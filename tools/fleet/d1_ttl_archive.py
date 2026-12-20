#!/usr/bin/env python3
"""Automated Cloudflare D1 TTL daily rollup & batched archival pruner.

Reduces table bloat and daily D1 rows_read scan volume across the 4 high-read
telemetry databases (`ecoback-events`, `baipiaoji-hits`, `agiscorecard-events`,
`dollscout-events`) while strictly preserving:
  - 30–60d hot raw windows (60d on `ecoback-events.ev` for affiliate-audit `-56 days`)
  - Daily aggregated historical metrics in `*_daily_archive` rollup tables
  - 100% of business/payment/GTM/DPP/account tables (strict allowlist + denylist guard)

Safety & Idempotency:
  - Processes expired days strictly one UTC day at a time.
  - Only writes `*_daily_archive` for a day if that day has not yet been archived,
    preventing double-counting on interrupted retries.
  - Deletes raw rows in bounded chunks (`--batch-size`, default 3000) to avoid large
    transactions, locks, or write amplification.
  - Enforces a GLOBAL per-run D1 write budget (`--max-rows-per-run`, default 30000).
    Every deleted row counts against the account-wide daily D1 `rows_written` quota
    (Workers Free: 100k/day). On 2026-12-19 an unbounded backlog prune wrote ~440k rows,
    tripped `database_limit`, and took down order watchers and the BPJ payment-watch
    heartbeat across eco/agi/tds/bpj. The budget keeps TTL well below the live-write headroom.

Usage:
  python3 tools/fleet/d1_ttl_archive.py --selftest
  python3 tools/fleet/d1_ttl_archive.py --dry-run
  python3 tools/fleet/d1_ttl_archive.py --apply --max-days-per-table 25
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sqlite3
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable


PROTECTED_TABLE_PREFIXES = (
    "gtm_",
    "sr_",
    "dpp_",
    "seo_",
    "lead_",
    "bpj_ad_",
    "wb_",
    "ce_",
    "free_account",
    "capital_radar_",
    "discuss_",
    "relay_",
    "jarvis_",
    "mentor_",
    "owner_alert",
    "pack_orders",
    "tradetwin_orders",
    "submissions",
    "subscribers",
    "claims",
    "mcp_registry_",
)


@dataclass(frozen=True)
class ArchiveSpec:
    db_name: str
    db_id: str
    table: str
    date_col: str
    retention_days: int
    archive_table: str
    archive_ddl: str
    rollup_sql: str
    delete_mode: str  # "id" | "rowid" | "day"
    metric_expr: str  # COUNT(*) or SUM(hits)/SUM(n) for audit parity


SPECS: tuple[ArchiveSpec, ...] = (
    ArchiveSpec(
        db_name="ecoback-events",
        db_id="75e45e05-44b5-4c56-9a3b-dd504b5c53f1",
        table="ev",
        date_col="day",
        retention_days=60,  # affiliate-audit.mjs reads up to -56 days
        archive_table="ev_daily_archive",
        archive_ddl=(
            "CREATE TABLE IF NOT EXISTS ev_daily_archive ("
            "day TEXT NOT NULL, name TEXT NOT NULL, page TEXT NOT NULL, "
            "ua_class TEXT NOT NULL, country TEXT NOT NULL, hits INTEGER NOT NULL, "
            "PRIMARY KEY (day, name, page, ua_class, country))"
        ),
        rollup_sql=(
            "INSERT OR REPLACE INTO ev_daily_archive (day, name, page, ua_class, country, hits) "
            "SELECT day, COALESCE(name,''), COALESCE(page,''), COALESCE(ua_class,''), COALESCE(country,''), COUNT(*) "
            "FROM ev WHERE day = ? "
            "GROUP BY day, COALESCE(name,''), COALESCE(page,''), COALESCE(ua_class,''), COALESCE(country,'')"
        ),
        delete_mode="id",
        metric_expr="COUNT(*)",
    ),
    ArchiveSpec(
        db_name="ecoback-events",
        db_id="75e45e05-44b5-4c56-9a3b-dd504b5c53f1",
        table="ua_audit",
        date_col="day",
        retention_days=30,
        archive_table="ua_audit_daily_archive",
        archive_ddl=(
            "CREATE TABLE IF NOT EXISTS ua_audit_daily_archive ("
            "day TEXT NOT NULL, ua_class TEXT NOT NULL, hits INTEGER NOT NULL, "
            "PRIMARY KEY (day, ua_class))"
        ),
        rollup_sql=(
            "INSERT OR REPLACE INTO ua_audit_daily_archive (day, ua_class, hits) "
            "SELECT day, COALESCE(ua_class,''), SUM(hits) "
            "FROM ua_audit WHERE day = ? GROUP BY day, COALESCE(ua_class,'')"
        ),
        delete_mode="rowid",
        metric_expr="COALESCE(SUM(hits), 0)",
    ),
    ArchiveSpec(
        db_name="baipiaoji-hits",
        db_id="1ee08cb8-a174-4ec3-8dbc-89ef5d28aa05",
        table="hits",
        date_col="d",
        retention_days=45,
        archive_table="hits_daily_archive",
        archive_ddl=(
            "CREATE TABLE IF NOT EXISTS hits_daily_archive ("
            "d TEXT NOT NULL, path TEXT NOT NULL, lang TEXT NOT NULL, "
            "country TEXT NOT NULL, ev TEXT NOT NULL, n INTEGER NOT NULL, "
            "PRIMARY KEY (d, path, lang, country, ev))"
        ),
        rollup_sql=(
            "INSERT OR REPLACE INTO hits_daily_archive (d, path, lang, country, ev, n) "
            "SELECT d, COALESCE(path,''), COALESCE(lang,''), COALESCE(country,''), COALESCE(ev,''), COUNT(*) "
            "FROM hits WHERE d = ? "
            "GROUP BY d, COALESCE(path,''), COALESCE(lang,''), COALESCE(country,''), COALESCE(ev,'')"
        ),
        delete_mode="id",
        metric_expr="COUNT(*)",
    ),
    ArchiveSpec(
        db_name="baipiaoji-hits",
        db_id="1ee08cb8-a174-4ec3-8dbc-89ef5d28aa05",
        table="bot_daily",
        date_col="d",
        retention_days=30,
        archive_table="bot_daily_archive",
        archive_ddl=(
            "CREATE TABLE IF NOT EXISTS bot_daily_archive ("
            "d TEXT NOT NULL, bot TEXT NOT NULL, n INTEGER NOT NULL, "
            "PRIMARY KEY (d, bot))"
        ),
        rollup_sql=(
            "INSERT OR REPLACE INTO bot_daily_archive (d, bot, n) "
            "SELECT d, COALESCE(bot,''), SUM(n) "
            "FROM bot_daily WHERE d = ? GROUP BY d, COALESCE(bot,'')"
        ),
        delete_mode="day",  # WITHOUT ROWID table; leading PK is d (~700 rows/day)
        metric_expr="COALESCE(SUM(n), 0)",
    ),
    ArchiveSpec(
        db_name="agiscorecard-events",
        db_id="f84f9d29-3ad9-4b37-b28e-3a78027d2f22",
        table="pageviews",
        date_col="day",
        retention_days=45,
        archive_table="pageviews_daily_archive",
        archive_ddl=(
            "CREATE TABLE IF NOT EXISTS pageviews_daily_archive ("
            "day TEXT NOT NULL, path TEXT NOT NULL, ua_class TEXT NOT NULL, hits INTEGER NOT NULL, "
            "PRIMARY KEY (day, path, ua_class))"
        ),
        rollup_sql=(
            "INSERT OR REPLACE INTO pageviews_daily_archive (day, path, ua_class, hits) "
            "SELECT day, COALESCE(path,''), COALESCE(ua_class,''), SUM(hits) "
            "FROM pageviews WHERE day = ? GROUP BY day, COALESCE(path,''), COALESCE(ua_class,'')"
        ),
        delete_mode="rowid",
        metric_expr="COALESCE(SUM(hits), 0)",
    ),
    ArchiveSpec(
        db_name="agiscorecard-events",
        db_id="f84f9d29-3ad9-4b37-b28e-3a78027d2f22",
        table="events",
        date_col="day",
        retention_days=60,
        archive_table="events_daily_archive",
        archive_ddl=(
            "CREATE TABLE IF NOT EXISTS events_daily_archive ("
            "day TEXT NOT NULL, name TEXT NOT NULL, path TEXT NOT NULL, ua_class TEXT NOT NULL, hits INTEGER NOT NULL, "
            "PRIMARY KEY (day, name, path, ua_class))"
        ),
        rollup_sql=(
            "INSERT OR REPLACE INTO events_daily_archive (day, name, path, ua_class, hits) "
            "SELECT day, COALESCE(name,''), COALESCE(path,''), COALESCE(ua_class,''), COUNT(*) "
            "FROM events WHERE day = ? GROUP BY day, COALESCE(name,''), COALESCE(path,''), COALESCE(ua_class,'')"
        ),
        delete_mode="id",
        metric_expr="COUNT(*)",
    ),
    ArchiveSpec(
        db_name="agiscorecard-events",
        db_id="f84f9d29-3ad9-4b37-b28e-3a78027d2f22",
        table="ua_audit",
        date_col="day",
        retention_days=30,
        archive_table="ua_audit_daily_archive",
        archive_ddl=(
            "CREATE TABLE IF NOT EXISTS ua_audit_daily_archive ("
            "day TEXT NOT NULL, ua_class TEXT NOT NULL, hits INTEGER NOT NULL, "
            "PRIMARY KEY (day, ua_class))"
        ),
        rollup_sql=(
            "INSERT OR REPLACE INTO ua_audit_daily_archive (day, ua_class, hits) "
            "SELECT day, COALESCE(ua_class,''), SUM(hits) "
            "FROM ua_audit WHERE day = ? GROUP BY day, COALESCE(ua_class,'')"
        ),
        delete_mode="rowid",
        metric_expr="COALESCE(SUM(hits), 0)",
    ),
    ArchiveSpec(
        db_name="dollscout-events",
        db_id="6e71ddc6-b58c-49f4-b6f5-207f3778133f",
        table="hits",
        date_col="d",
        retention_days=45,
        archive_table="hits_daily_archive",
        archive_ddl=(
            "CREATE TABLE IF NOT EXISTS hits_daily_archive ("
            "d TEXT NOT NULL, path TEXT NOT NULL, lang TEXT NOT NULL, "
            "country TEXT NOT NULL, ev TEXT NOT NULL, n INTEGER NOT NULL, "
            "PRIMARY KEY (d, path, lang, country, ev))"
        ),
        rollup_sql=(
            "INSERT OR REPLACE INTO hits_daily_archive (d, path, lang, country, ev, n) "
            "SELECT d, COALESCE(path,''), COALESCE(lang,''), COALESCE(country,''), COALESCE(ev,''), COUNT(*) "
            "FROM hits WHERE d = ? "
            "GROUP BY d, COALESCE(path,''), COALESCE(lang,''), COALESCE(country,''), COALESCE(ev,'')"
        ),
        delete_mode="id",
        metric_expr="COUNT(*)",
    ),
)


def assert_spec_safe(spec: ArchiveSpec) -> None:
    low = spec.table.lower()
    for pfx in PROTECTED_TABLE_PREFIXES:
        if low.startswith(pfx):
            raise ValueError(f"Refusing to archive protected table: {spec.db_name}.{spec.table}")


def cutoff_date_str(retention_days: int, today_utc: dt.date | None = None) -> str:
    base = today_utc or dt.datetime.now(dt.timezone.utc).date()
    return (base - dt.timedelta(days=retention_days)).isoformat()


def make_cf_executor(account_id: str, api_token: str) -> Callable[[str, str, list[Any]], tuple[list[dict[str, Any]], int]]:
    def _exec(db_id: str, sql: str, params: list[Any] | None = None) -> tuple[list[dict[str, Any]], int]:
        url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/d1/database/{db_id}/query"
        body = {"sql": sql}
        if params:
            body["params"] = params
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_token}",
                "Content-Type": "application/json",
                "User-Agent": "agi-site-d1-ttl-archive/1.0",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            detail = err.read().decode("utf-8", errors="replace")[:400]
            raise RuntimeError(f"D1 HTTP {err.code} on {db_id}: {detail}") from err
        if not payload.get("success"):
            raise RuntimeError(f"D1 query error on {db_id}: {payload.get('errors')}")
        first = (payload.get("result") or [{}])[0]
        rows = first.get("results") or []
        changes = int((first.get("meta") or {}).get("changes") or 0)
        return rows, changes

    return _exec


def resolve_cf_credentials(probe_db_id: str) -> tuple[str, str, str]:
    """Try fleet Cloudflare token secrets in priority order (following deploy-baipiaoji D1 discipline)."""
    fallback_acct = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    seen: set[str] = set()
    errors: list[str] = []
    for env_name in ("CLOUDFLARE_API_TOKEN_ZONE", "CLOUDFLARE_API_TOKEN", "CF_API_TOKEN"):
        tok = os.environ.get(env_name, "").strip()
        if not tok or tok in seen:
            continue
        seen.add(tok)
        acct = ""
        try:
            req = urllib.request.Request(
                "https://api.cloudflare.com/client/v4/accounts",
                headers={
                    "Authorization": f"Bearer {tok}",
                    "User-Agent": "agi-site-d1-ttl-archive/1.0",
                },
            )
            with urllib.request.urlopen(req, timeout=15) as r:
                d = json.loads(r.read().decode("utf-8"))
                acct = str(((d.get("result") or [{}])[0]).get("id") or "").strip()
        except Exception:
            acct = ""
        if not acct or acct == "null":
            acct = fallback_acct
        if not acct:
            errors.append(f"{env_name}: no account_id")
            continue
        try:
            exec_sql = make_cf_executor(acct, tok)
            exec_sql(probe_db_id, "SELECT 1 AS ok", [])
            return acct, tok, env_name
        except Exception as exc:
            errors.append(f"{env_name}: {str(exc)[:180]}")
    raise RuntimeError("No Cloudflare token authorized for D1 queries: " + " | ".join(errors or ["no tokens set"]))


def archive_spec(
    spec: ArchiveSpec,
    exec_sql: Callable[[str, str, list[Any]], tuple[list[dict[str, Any]], int]],
    *,
    apply: bool = False,
    batch_size: int = 3000,
    max_days: int = 30,
    today_utc: dt.date | None = None,
    max_rows: int | None = None,
) -> dict[str, Any]:
    assert_spec_safe(spec)
    cutoff = cutoff_date_str(spec.retention_days, today_utc)

    before_rows, _ = exec_sql(spec.db_id, f"SELECT COUNT(*) AS n FROM {spec.table}", [])
    before_count = int((before_rows[0] if before_rows else {}).get("n") or 0)

    exp_rows, _ = exec_sql(
        spec.db_id,
        f"SELECT COUNT(*) AS n FROM {spec.table} WHERE {spec.date_col} < ?",
        [cutoff],
    )
    expired_count = int((exp_rows[0] if exp_rows else {}).get("n") or 0)

    days_rows, _ = exec_sql(
        spec.db_id,
        f"SELECT DISTINCT {spec.date_col} AS day FROM {spec.table} WHERE {spec.date_col} < ? ORDER BY {spec.date_col} ASC LIMIT ?",
        [cutoff, max_days],
    )
    expired_days = [str(r["day"]) for r in days_rows if r.get("day")]

    report: dict[str, Any] = {
        "db": spec.db_name,
        "table": spec.table,
        "retention_days": spec.retention_days,
        "cutoff": cutoff,
        "before_rows": before_count,
        "expired_rows_before": expired_count,
        "days_selected": len(expired_days),
        "days_processed": 0,
        "rows_deleted": 0,
        "after_rows": before_count,
        "mode": "apply" if apply else "dry_run",
        "write_budget_rows": max_rows,
        "stopped_by_write_budget": False,
    }

    if not apply or not expired_days:
        return report
    if max_rows is not None and max_rows <= 0:
        report["stopped_by_write_budget"] = True
        return report

    exec_sql(spec.db_id, spec.archive_ddl, [])

    total_deleted = 0
    days_done = 0
    for day_val in expired_days:
        if max_rows is not None and total_deleted >= max_rows:
            report["stopped_by_write_budget"] = True
            break
        # Idempotency guard: only run rollup if this UTC day is not yet archived
        arch_check, _ = exec_sql(
            spec.db_id,
            f"SELECT COUNT(*) AS n FROM {spec.archive_table} WHERE {spec.date_col} = ?",
            [day_val],
        )
        already_archived = int((arch_check[0] if arch_check else {}).get("n") or 0) > 0
        if not already_archived:
            exec_sql(spec.db_id, spec.rollup_sql, [day_val])

        if spec.delete_mode == "day":
            _, chg = exec_sql(
                spec.db_id,
                f"DELETE FROM {spec.table} WHERE {spec.date_col} = ?",
                [day_val],
            )
            total_deleted += chg
        else:
            key_col = "id" if spec.delete_mode == "id" else "rowid"
            for _ in range(100):
                if max_rows is not None and total_deleted >= max_rows:
                    report["stopped_by_write_budget"] = True
                    break
                chunk = batch_size if max_rows is None else max(1, min(batch_size, max_rows - total_deleted))
                _, chg = exec_sql(
                    spec.db_id,
                    f"DELETE FROM {spec.table} WHERE {key_col} IN (SELECT {key_col} FROM {spec.table} WHERE {spec.date_col} = ? LIMIT ?)",
                    [day_val, chunk],
                )
                total_deleted += chg
                if chg < chunk:
                    break
            if report["stopped_by_write_budget"]:
                break
        days_done += 1

    after_rows, _ = exec_sql(spec.db_id, f"SELECT COUNT(*) AS n FROM {spec.table}", [])
    report["days_processed"] = days_done
    report["rows_deleted"] = total_deleted
    report["after_rows"] = int((after_rows[0] if after_rows else {}).get("n") or 0)
    return report


def run_selftest() -> int:
    # Build in-memory SQLite fixtures mirroring all 4 DB schemas + protected tables
    conns: dict[str, sqlite3.Connection] = {}
    for spec in SPECS:
        if spec.db_id not in conns:
            c = sqlite3.connect(":memory:")
            c.row_factory = sqlite3.Row
            conns[spec.db_id] = c

    # Create schemas
    conns["75e45e05-44b5-4c56-9a3b-dd504b5c53f1"].executescript(
        """
        CREATE TABLE ev (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT DEFAULT '', day TEXT NOT NULL, name TEXT NOT NULL, page TEXT, ref TEXT, meta TEXT, country TEXT, ua_class TEXT);
        CREATE TABLE ua_audit (day TEXT NOT NULL, ua_prefix TEXT NOT NULL, ua_class TEXT NOT NULL, hits INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (day, ua_prefix, ua_class));
        CREATE TABLE gtm_leads (domain TEXT PRIMARY KEY, brand_name TEXT NOT NULL);
        CREATE TABLE sr_edge_funnel_events (event_id TEXT PRIMARY KEY, event_day TEXT NOT NULL);
        INSERT INTO gtm_leads VALUES ('example-ebike.de', 'Example E-Bike');
        INSERT INTO sr_edge_funnel_events VALUES ('evt1', '2026-08-01');
        INSERT INTO ev (day, name, page, ua_class, country) VALUES
          ('2026-09-01', 'click', '/a', 'human', 'DE'),
          ('2026-09-01', 'click', '/a', 'human', 'DE'),
          ('2026-12-01', 'click', '/b', 'human', 'DE');
        INSERT INTO ua_audit VALUES
          ('2026-10-01', 'Mozilla/5.0', 'human', 12),
          ('2026-10-01', 'Googlebot', 'bot', 30),
          ('2026-12-10', 'Mozilla/5.0', 'human', 5);
        """
    )
    conns["1ee08cb8-a174-4ec3-8dbc-89ef5d28aa05"].executescript(
        """
        CREATE TABLE hits (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT NOT NULL, path TEXT NOT NULL, lang TEXT, country TEXT, ref TEXT, ev TEXT DEFAULT '');
        CREATE TABLE bot_daily (d TEXT NOT NULL, bot TEXT NOT NULL, path TEXT NOT NULL, country TEXT NOT NULL DEFAULT '', n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (d, bot, path, country)) WITHOUT ROWID;
        CREATE TABLE submissions (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL);
        INSERT INTO submissions (name) VALUES ('keep-me');
        INSERT INTO hits (d, path, lang, country, ev) VALUES
          ('2026-09-10', '/', 'zh', 'CN', ''),
          ('2026-09-10', '/', 'zh', 'CN', ''),
          ('2026-12-10', '/', 'zh', 'US', '');
        INSERT INTO bot_daily VALUES
          ('2026-09-10', 'gptbot', '/', 'US', 40),
          ('2026-09-10', 'gptbot', '/en', 'US', 15),
          ('2026-12-15', 'gptbot', '/', 'US', 9);
        """
    )
    conns["f84f9d29-3ad9-4b37-b28e-3a78027d2f22"].executescript(
        """
        CREATE TABLE pageviews (day TEXT NOT NULL, path TEXT NOT NULL, ref_host TEXT NOT NULL DEFAULT '', country TEXT NOT NULL DEFAULT '', utm_source TEXT NOT NULL DEFAULT '', utm_medium TEXT NOT NULL DEFAULT '', utm_campaign TEXT NOT NULL DEFAULT '', ua_class TEXT NOT NULL DEFAULT 'human', hits INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (day, path, ref_host, country, utm_source, utm_medium, utm_campaign, ua_class));
        CREATE TABLE events (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER NOT NULL DEFAULT 0, day TEXT NOT NULL, name TEXT NOT NULL, location TEXT, label TEXT, path TEXT, ref_host TEXT, country TEXT, lang TEXT, ua_class TEXT);
        CREATE TABLE ua_audit (day TEXT NOT NULL, ua_prefix TEXT NOT NULL, ua_class TEXT NOT NULL, hits INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (day, ua_prefix, ua_class));
        INSERT INTO pageviews (day, path, ua_class, hits) VALUES ('2026-09-01', '/', 'human', 100), ('2026-12-15', '/', 'human', 20);
        INSERT INTO events (day, name, path, ua_class) VALUES ('2026-09-01', 'click', '/', 'human'), ('2026-12-15', 'click', '/', 'human');
        INSERT INTO ua_audit VALUES ('2026-09-01', 'Bot', 'bot', 77), ('2026-12-15', 'Mozilla', 'human', 3);
        """
    )
    conns["6e71ddc6-b58c-49f4-b6f5-207f3778133f"].executescript(
        """
        CREATE TABLE hits (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT NOT NULL, path TEXT NOT NULL, lang TEXT, country TEXT, ref TEXT, ev TEXT DEFAULT '');
        INSERT INTO hits (d, path, lang, country, ev) VALUES ('2026-09-01', '/', 'en', 'US', ''), ('2026-12-15', '/', 'en', 'US', '');
        """
    )

    def local_exec(db_id: str, sql: str, params: list[Any]) -> tuple[list[dict[str, Any]], int]:
        cur = conns[db_id].execute(sql, params)
        rows = [dict(r) for r in cur.fetchall()] if cur.description else []
        conns[db_id].commit()
        return rows, cur.rowcount if cur.rowcount and cur.rowcount > 0 else 0

    today = dt.date(2026, 12, 19)
    # 1. Protected table guard must refuse
    try:
        assert_spec_safe(ArchiveSpec("ecoback-events", "x", "gtm_leads", "day", 30, "a", "", "", "id", "COUNT(*)"))
        raise AssertionError("Protected table guard did not raise")
    except ValueError:
        pass

    # 2. Run apply pass across all 8 specs
    for spec in SPECS:
        res = archive_spec(spec, local_exec, apply=True, batch_size=2, max_days=10, today_utc=today)
        assert res["rows_deleted"] > 0, f"Expected deletions on {spec.db_name}.{spec.table}: {res}"
        assert res["after_rows"] == 1, f"Expected 1 recent row kept on {spec.db_name}.{spec.table}: {res}"

    # 3. Verify rollup totals & protected tables untouched
    eco_conn = conns["75e45e05-44b5-4c56-9a3b-dd504b5c53f1"]
    assert eco_conn.execute("SELECT SUM(hits) FROM ev_daily_archive").fetchone()[0] == 2
    assert eco_conn.execute("SELECT COUNT(*) FROM gtm_leads").fetchone()[0] == 1
    assert eco_conn.execute("SELECT COUNT(*) FROM sr_edge_funnel_events").fetchone()[0] == 1

    bpj_conn = conns["1ee08cb8-a174-4ec3-8dbc-89ef5d28aa05"]
    assert bpj_conn.execute("SELECT SUM(n) FROM bot_daily_archive WHERE bot='gptbot'").fetchone()[0] == 55
    assert bpj_conn.execute("SELECT COUNT(*) FROM submissions").fetchone()[0] == 1

    # 4. Second apply pass must be a strict zero-delete idempotent no-op
    for spec in SPECS:
        res2 = archive_spec(spec, local_exec, apply=True, batch_size=2, max_days=10, today_utc=today)
        assert res2["rows_deleted"] == 0, f"Expected idempotent 0 deletes on rerun: {res2}"

    # 5. Global write budget must stop deletion at the cap (2026-12-19 database_limit regression)
    bc = sqlite3.connect(":memory:")
    bc.row_factory = sqlite3.Row
    hits_spec = next(s for s in SPECS if s.db_name == "baipiaoji-hits" and s.table == "hits")
    bc.execute("CREATE TABLE hits (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT NOT NULL, path TEXT NOT NULL, lang TEXT, country TEXT, ref TEXT, ev TEXT DEFAULT '')")
    bc.executemany("INSERT INTO hits (d, path) VALUES (?, '/')", [("2026-09-0%d" % (i % 5 + 1),) for i in range(50)])
    bc.commit()

    def budget_exec(db_id: str, sql: str, params: list[Any]) -> tuple[list[dict[str, Any]], int]:
        cur = bc.execute(sql, params)
        rows = [dict(r) for r in cur.fetchall()] if cur.description else []
        bc.commit()
        return rows, cur.rowcount if cur.rowcount and cur.rowcount > 0 else 0

    if hits_spec.delete_mode != "day":
        rb = archive_spec(hits_spec, budget_exec, apply=True, batch_size=4, max_days=10, today_utc=today, max_rows=7)
        assert rb["rows_deleted"] <= 7 and rb["stopped_by_write_budget"], f"write budget not enforced: {rb}"
    r0 = archive_spec(hits_spec, budget_exec, apply=True, batch_size=4, max_days=10, today_utc=today, max_rows=0)
    assert r0["rows_deleted"] == 0 and r0["stopped_by_write_budget"], f"zero budget must be a no-op: {r0}"

    print(f"PASS d1_ttl_archive selftest ({len(SPECS)} table specs, protected-table guard, WITHOUT ROWID, rollup parity, idempotent rerun)")
    return 0


WORKER_ENDPOINTS: tuple[tuple[str, str], ...] = (
    ("ecoback-events", "https://getecoback.com/api/d1-ttl"),
    ("baipiaoji-hits", "https://baipiaoji.com/api/d1-ttl"),
    ("agiscorecard-events", "https://agiscorecard.com/api/d1-ttl"),
    ("dollscout-events", "https://thedollscout.com/api/d1-ttl"),
)


def run_via_workers(
    secret: str,
    *,
    db_filter: str = "",
    apply: bool = False,
    batch_size: int = 3000,
    max_days: int = 25,
    max_rows: int = 30000,
) -> list[dict[str, Any]]:
    targets = [(db, url) for db, url in WORKER_ENDPOINTS if not db_filter or db == db_filter]
    if not targets:
        raise RuntimeError(f"No worker endpoint matched --db={db_filter}")
    payload = json.dumps({
        "apply": bool(apply),
        "dry_run": not bool(apply),
        "batch_size": batch_size,
        "max_days": max_days,
        "max_rows": max_rows,
    }).encode("utf-8")
    all_results: list[dict[str, Any]] = []
    spent = 0
    for db_name, url in targets:
        if apply and spent >= max_rows:
            all_results.append({"db": db_name, "skipped": "write_budget_reached", "rows_deleted": 0, "write_budget_rows": max_rows})
            continue
        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Authorization": f"Bearer {secret}",
                "Content-Type": "application/json",
                "User-Agent": "FleetAnalyticsProbe/1.0 (d1-ttl-archive; +https://github.com/f-tiger/agi-site)",
                "X-Agi-Probe": "1",
                "X-Probe": "1",
                "DNT": "1",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            detail = err.read().decode("utf-8", errors="replace")[:300]
            raise RuntimeError(f"Worker TTL HTTP {err.code} on {db_name} ({url}): {detail}") from err
        if not body.get("ok"):
            raise RuntimeError(f"Worker TTL failed on {db_name}: {body}")
        db_results = body.get("results") or []
        spent += sum(int(r.get("rows_deleted") or 0) for r in db_results)
        all_results.extend(db_results)
    return all_results


def main() -> int:
    ap = argparse.ArgumentParser(description="Cloudflare D1 TTL daily rollup & batched archival pruner")
    ap.add_argument("--selftest", action="store_true", help="Run zero-network SQLite self-tests")
    ap.add_argument("--dry-run", action="store_true", help="Inspect expired counts without modifying D1")
    ap.add_argument("--apply", action="store_true", help="Execute daily rollup archival + batched deletes")
    ap.add_argument("--db", default="", help="Optional single database name filter")
    ap.add_argument("--transport", choices=["auto", "worker", "cf-api"], default="auto")
    ap.add_argument("--batch-size", type=int, default=3000, help="Max rows per DELETE chunk")
    ap.add_argument("--max-days-per-table", type=int, default=35, help="Max expired UTC days processed per table per run")
    ap.add_argument("--max-rows-per-run", type=int, default=30000, help="Global D1 rows_written budget for deletes in this run (account quota guard)")
    args = ap.parse_args()

    if args.selftest:
        return run_selftest()

    cron_secret = os.environ.get("D1_TTL_CRON_SECRET", "").strip()
    use_worker = args.transport == "worker" or (args.transport == "auto" and len(cron_secret) >= 24)
    if use_worker:
        if len(cron_secret) < 24:
            sys.exit("Missing D1_TTL_CRON_SECRET for worker transport")
        results = run_via_workers(
            cron_secret,
            db_filter=args.db,
            apply=bool(args.apply and not args.dry_run),
            batch_size=max(200, min(args.batch_size, 5000)),
            max_days=max(1, min(args.max_days_per_table, 60)),
            max_rows=max(0, min(args.max_rows_per_run, 60000)),
        )
        print(json.dumps({"ok": True, "transport": "worker", "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "results": results}, indent=2))
        return 0

    selected = [s for s in SPECS if not args.db or s.db_name == args.db]
    if not selected:
        sys.exit(f"No archive specs matched --db={args.db}")

    account_id, api_token, token_env = resolve_cf_credentials(selected[0].db_id)
    exec_sql = make_cf_executor(account_id, api_token)

    results = []
    budget = max(0, min(args.max_rows_per_run, 60000))
    spent = 0
    for spec in selected:
        res = archive_spec(
            spec,
            exec_sql,
            apply=bool(args.apply and not args.dry_run),
            batch_size=max(200, min(args.batch_size, 10000)),
            max_days=max(1, min(args.max_days_per_table, 180)),
            max_rows=budget - spent,
        )
        spent += int(res.get("rows_deleted") or 0)
        results.append(res)
    print(json.dumps({"ok": True, "transport": "cf-api", "token_env": token_env, "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "results": results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
