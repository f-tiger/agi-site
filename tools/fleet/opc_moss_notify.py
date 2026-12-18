#!/usr/bin/env python3
"""Zero-dependency Telegram / Edge-Relay CEO Alert Notifier for MOSS (L4 CEO).

Pure Python 3 standard library. Supports two delivery rails with graceful degradation:
  1. Direct Telegram Bot API (`TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID` / `TELEGRAM_CRO_CHAT_ID`)
  2. Cloudflare Edge Relay fallback (`GTM_ADMIN_TOKEN` + `PROD_BASE_URL` -> `/api/internal/telegram-digest`)
If neither credential pair is configured, prints a structured skip payload and exits 0 so CI never breaks.

Usage:
  python3 tools/fleet/opc_moss_notify.py --selftest
  python3 tools/fleet/opc_moss_notify.py --watchdog data/opc-moss-watchdog.json [--dry-run] [--pr-url https://...]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Sequence

TELEGRAM_MAX_SAFE_CHARS = 3900
DEFAULT_PROD_BASE_URL = "https://siteready.agiscorecard.com"
PROBE_UA = "FleetAnalyticsProbe/1.0 MOSS-CEO-Notify/1.0"


def clamp_text(raw: str, max_chars: int = TELEGRAM_MAX_SAFE_CHARS) -> str:
    text = str(raw or "").strip()
    if len(text) <= max_chars:
        return text
    suffix = "\n…[truncated for Telegram limit]"
    budget = max(64, max_chars - len(suffix))
    return text[:budget].rstrip() + suffix


def format_ceo_telegram_message(
    watchdog: dict[str, Any],
    *,
    pr_url: str = "",
    extra_note: str = "",
) -> str:
    sev = str(watchdog.get("severity") or "UNKNOWN")
    badge = {"RED": "🔴 [MOSS CEO 紧急告警]", "YELLOW": "🟡 [MOSS CEO 巡检提醒]", "GREEN": "🟢 [MOSS CEO 战报]"}.get(
        sev, "⚪ [MOSS CEO]"
    )
    port = watchdog.get("portfolio_and_regression") or {}
    m = port.get("current_metrics") or {}
    sla = watchdog.get("tri_cameral_sla") or {}
    chambers = sla.get("chambers") or {}
    drift = watchdog.get("schema_and_prompt_drift") or {}
    reasons = watchdog.get("summary_reasons") or []

    def _c_line(k: str, label: str) -> str:
        c = chambers.get(k) or {}
        age = c.get("age_hours")
        st = c.get("status", "?")
        age_s = f"{age}h" if age is not None else "N/A"
        return f"{label}:{st}({age_s})"

    lines = [
        f"{badge} Sprint D{port.get('sprint_day', '?')}/{port.get('sprint_window_days', 30)}",
        (
            f"💰 实收: B2B ${float(m.get('g1_b2b_net_usd') or 0):.2f} | "
            f"DE €{float(m.get('g3_de_net_eur') or 0):.2f} (Direct {int(m.get('g3_de_direct_orders') or 0)}, "
            f"28d点击 {int(m.get('g3_eco_clicks_28d') or 0)} /dp/ {int(m.get('g3_eco_dp_clicks_28d') or 0)}) | "
            f"US保号 {int(m.get('g2_us_orders') or 0)}/3"
        ),
        (
            "🏛 三院SLA: "
            + " | ".join(
                [
                    _c_line("rainmaker_2100", "21:00开拓"),
                    _c_line("ic_supervisor_2200", "22:00监察"),
                    _c_line("morning_cro_0700", "07:00执行"),
                ]
            )
        ),
        (
            f"🛡 漂移:{int(drift.get('drift_count') or 0)} | "
            f"唤醒MOSS:{'是' if watchdog.get('moss_wakeup_recommended') else '否'} | "
            f"应急接管:{'已授权' if watchdog.get('emergency_takeover_authorized') else '锁定'}"
        ),
    ]
    if reasons:
        lines.append("⚠️ 焦点: " + "; ".join(str(r) for r in reasons[:4]))
    if pr_url:
        lines.append(f"🗳 Tier-2 进化 PR（请董事长 15s 审阅合入）: {pr_url}")
    if extra_note:
        lines.append(f"📝 备注: {extra_note}")
    return clamp_text("\n".join(lines), max_chars=900)


def _default_post_json(url: str, payload: dict[str, Any], headers: dict[str, str], timeout: int = 12) -> tuple[int, dict[str, Any]]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace") if e.fp else ""
        try:
            body = json.loads(raw) if raw.strip() else {}
        except Exception:
            body = {"raw": raw[:200]}
        return e.code, body


def send_telegram_alert(
    text: str,
    *,
    bot_token: str = "",
    chat_id: str = "",
    gtm_admin_token: str = "",
    prod_base_url: str = DEFAULT_PROD_BASE_URL,
    dry_run: bool = False,
    max_attempts: int = 3,
    post_fn: Callable[[str, dict[str, Any], dict[str, str], int], tuple[int, dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    msg = clamp_text(text)
    if dry_run:
        return {"sent": False, "skipped": True, "reason": "dry_run", "preview": msg}

    poster = post_fn or _default_post_json
    token = (bot_token or "").strip()
    chat = (chat_id or "").strip()

    # Channel 1: Direct Telegram Bot API
    if token and chat:
        endpoint = f"https://api.telegram.org/bot{urllib.parse.quote(token, safe='')}/sendMessage"
        last_err = ""
        for attempt in range(1, max(1, min(4, max_attempts)) + 1):
            try:
                status, body = poster(
                    endpoint,
                    {"chat_id": chat, "text": msg, "disable_web_page_preview": True},
                    {"Content-Type": "application/json", "User-Agent": PROBE_UA},
                    12,
                )
                if 200 <= status < 300 and body.get("ok") is not False:
                    return {
                        "sent": True,
                        "via": "direct_telegram",
                        "status": status,
                        "message_id": (body.get("result") or {}).get("message_id"),
                        "attempts": attempt,
                    }
                last_err = f"http_{status}:{body.get('description') or ''}"
                if status not in (429, 500, 502, 503, 504):
                    break
            except Exception as exc:
                last_err = str(exc)
            if attempt < max_attempts:
                time.sleep(min(3.0, 0.8 * attempt))
        # Fall through to relay if available, else report error cleanly
        if not (gtm_admin_token or "").strip():
            return {"sent": False, "skipped": False, "via": "direct_telegram", "reason": last_err}

    # Channel 2: SiteReady Cloudflare Edge Relay
    admin_tok = (gtm_admin_token or "").strip()
    base = (prod_base_url or DEFAULT_PROD_BASE_URL).strip().rstrip("/")
    if admin_tok and base:
        bjt_date = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=8)).date().isoformat()
        try:
            status, body = poster(
                f"{base}/api/internal/telegram-digest",
                {
                    "action": "relay_message",
                    "bjt_date": bjt_date,
                    "slot": "moss_ceo_watchdog",
                    "source": "agi_site_moss_watchdog",
                    "text": msg,
                    "force": True,
                },
                {
                    "Authorization": f"Bearer {admin_tok}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "User-Agent": PROBE_UA,
                },
                12,
            )
            if 200 <= status < 300 and body.get("sent"):
                return {
                    "sent": True,
                    "via": "edge_relay",
                    "status": status,
                    "message_id": body.get("messageId"),
                }
            return {"sent": False, "skipped": False, "via": "edge_relay", "reason": f"http_{status}"}
        except Exception as exc:
            return {"sent": False, "skipped": False, "via": "edge_relay", "reason": str(exc)}

    return {
        "sent": False,
        "skipped": True,
        "reason": "missing_telegram_credentials",
        "preview": msg,
    }


def selftest() -> int:
    assert len(clamp_text("x" * 5000, max_chars=200)) <= 200
    sample_wd = {
        "severity": "RED",
        "moss_wakeup_recommended": True,
        "emergency_takeover_authorized": True,
        "summary_reasons": ["CHAMBER_STALLED_48H: ['morning_cro_0700']"],
        "tri_cameral_sla": {
            "chambers": {
                "rainmaker_2100": {"status": "HEALTHY", "age_hours": 4.2},
                "ic_supervisor_2200": {"status": "HEALTHY", "age_hours": 3.1},
                "morning_cro_0700": {"status": "STALLED_48H", "age_hours": 51.5},
            }
        },
        "schema_and_prompt_drift": {"drift_count": 0},
        "portfolio_and_regression": {
            "sprint_day": 10,
            "sprint_window_days": 30,
            "current_metrics": {
                "g1_b2b_net_usd": 0.0,
                "g3_de_net_eur": 30.83,
                "g3_de_direct_orders": 0,
                "g3_eco_clicks_28d": 18,
                "g3_eco_dp_clicks_28d": 4,
                "g2_us_orders": 0,
            },
        },
    }
    msg = format_ceo_telegram_message(sample_wd, pr_url="https://github.com/f-tiger/agi-site/pull/123")
    assert "MOSS CEO" in msg and "pull/123" in msg and "51.5h" in msg, msg

    # Graceful skip when credentials missing
    r_skip = send_telegram_alert(msg)
    assert r_skip["sent"] is False and r_skip["skipped"] is True and r_skip["reason"] == "missing_telegram_credentials", r_skip

    # Dry-run skip
    r_dry = send_telegram_alert(msg, bot_token="t", chat_id="1", dry_run=True)
    assert r_dry["skipped"] is True and r_dry["reason"] == "dry_run", r_dry

    # Direct mock delivery
    r_ok = send_telegram_alert(
        msg,
        bot_token="tok",
        chat_id="123",
        post_fn=lambda u, p, h, t: (200, {"ok": True, "result": {"message_id": 777}}),
    )
    assert r_ok["sent"] is True and r_ok["via"] == "direct_telegram" and r_ok["message_id"] == 777, r_ok

    # Edge relay mock delivery
    r_rel = send_telegram_alert(
        msg,
        gtm_admin_token="adm",
        post_fn=lambda u, p, h, t: (200, {"sent": True, "messageId": "888"}),
    )
    assert r_rel["sent"] is True and r_rel["via"] == "edge_relay" and r_rel["message_id"] == "888", r_rel

    print("ok: opc_moss_notify selftest passed (5/5 scenarios)")
    return 0


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="MOSS (L4 CEO) Telegram / Edge-Relay Notifier.")
    parser.add_argument("--selftest", action="store_true", help="Run offline unit tests.")
    parser.add_argument("--watchdog", default="", help="Path to data/opc-moss-watchdog.json.")
    parser.add_argument("--message", default="", help="Optional raw text override instead of formatting watchdog JSON.")
    parser.add_argument("--pr-url", default="", help="Optional Tier-2 MOSS RFC PR URL to include.")
    parser.add_argument("--note", default="", help="Optional short extra CEO note.")
    parser.add_argument("--dry-run", action="store_true", help="Render preview without network calls.")
    args = parser.parse_args(list(argv))

    if args.selftest:
        return selftest()

    if args.message:
        text = args.message
    elif args.watchdog and os.path.isfile(args.watchdog):
        with open(args.watchdog, encoding="utf-8") as f:
            wd = json.load(f)
        text = format_ceo_telegram_message(wd, pr_url=args.pr_url, extra_note=args.note)
    else:
        print("error: provide --watchdog <path> or --message <text>", file=sys.stderr)
        return 1

    res = send_telegram_alert(
        text,
        bot_token=os.environ.get("TELEGRAM_BOT_TOKEN", ""),
        chat_id=os.environ.get("TELEGRAM_CRO_CHAT_ID") or os.environ.get("TELEGRAM_CHAT_ID", ""),
        gtm_admin_token=os.environ.get("GTM_ADMIN_TOKEN", ""),
        prod_base_url=os.environ.get("PROD_BASE_URL") or DEFAULT_PROD_BASE_URL,
        dry_run=args.dry_run,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
