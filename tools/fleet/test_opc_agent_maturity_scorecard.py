#!/usr/bin/env python3
"""Unit tests for `opc_wakeup_gate`, `opc_bootstrap_latest` Step-0 gates, and `opc_agent_maturity_scorecard`."""
from __future__ import annotations

import datetime as dt
import unittest

from tools.fleet import opc_agent_maturity_scorecard as maturity
from tools.fleet import opc_bootstrap_latest as bootstrap
from tools.fleet import opc_wakeup_gate as gate


class TestOpcAgentMaturityAndWakeupGate(unittest.TestCase):
    def test_selftests_all_pass(self) -> None:
        self.assertEqual(gate.selftest(), 0)
        self.assertEqual(bootstrap.selftest(), 0)
        self.assertEqual(maturity.selftest(), 0)

    def test_watchdog_cron_parser_detects_commented_vs_active(self) -> None:
        commented = """on:
  # schedule:
  #   - cron: '30 0 * * *'
  workflow_dispatch:
"""
        active = """on:
  schedule:
    - cron: '15 6 * * *'
  workflow_dispatch:
"""
        self.assertFalse(maturity._has_active_watchdog_cron(commented))
        self.assertTrue(maturity._has_active_watchdog_cron(active))

    def test_spoofing_detector_catches_code_and_frankenstein_directive(self) -> None:
        bad_code = 'updated_directive["issued_at"] = now_iso'
        self.assertTrue(maturity._detect_autopilot_timestamp_spoofing(bad_code, {}))
        clean_code = 'sync_doc["cloud_refreshed_at"] = now_iso'
        frankenstein_dir = {
            "directive_id": "ic-2026-12-26-honest",
            "issued_at": "2026-12-26T10:35:29Z",
            "ga4_first_audit": {
                "ga4_truth_generated_at": "2026-12-23T06:25:09Z",
                "ga4_truth_age_hours": 2.6,
            },
        }
        self.assertTrue(maturity._detect_autopilot_timestamp_spoofing(clean_code, frankenstein_dir))
        honest_dir = {
            "directive_id": "ic-2026-12-26-honest",
            "issued_at": "2026-12-26T14:05:00Z",
            "ga4_first_audit": {
                "ga4_truth_generated_at": "2026-12-26T04:15:00Z",
                "ga4_truth_age_hours": 9.8,
            },
        }
        self.assertFalse(maturity._detect_autopilot_timestamp_spoofing(clean_code, honest_dir))

    def test_overdue_bets_and_famine_ui_churn_cap_at_l2(self) -> None:
        now = dt.datetime(2026, 12, 26, 8, 30, tzinfo=dt.timezone.utc)
        res = maturity.compute_maturity_scorecard(
            now_utc=now,
            ga4_truth={"generated_at": "2026-12-26T04:15:00Z", "fleet_diagnostics": {"curr_7d_fleet_external_engaged": 45}},
            cmo_latest={"generatedAt": "2026-12-26T05:00:00Z", "creem": {"summary": {"verifiedNetUsd": 99.0, "verifiedPaidOrders": 2}}},
            wakeup_gate={"generated_at": "2026-12-26T05:25:00Z", "action_mode": "MODE_FAST_HOLD_NOOP", "breaker_ack": {"fingerprint": "x"}, "leak_watermarks": {}},
            watchdog={"generated_at": "2026-12-26T06:15:00Z", "cloud_autopilot_sla": {"any_stalled_48h": False}, "llm_chamber_sla": {"unanswered_wakeup_48h": False}},
            cro_scorecard={"outbound_auto_paused": False, "activity_summary": {"hard_bounce_pct": 0.0}},
            ic_directive={"issued_at": "2026-12-25T14:00:00Z", "directive_id": "ic-2026-12-25"},
            founder_playbook={"generated_at": "2026-12-25T13:00:00Z"},
            fleet_master_run={"runs": [{"via": "opc-ga4-daily-refresh", "actor_type": "cloud_autopilot", "at": "2026-12-26T04:16:00Z"}]},
            fleet_bets={"bets": [{"id": "b-overdue", "status": "open", "due": "2026-12-20"}]},
            experiments=[],
            eval_scorecard={"generated_at": "2026-12-26T05:26:00Z", "all_l1_passed": True, "empirical_pass_pow_7": 0.90},
            ux_audit={"summary": {"p0_critical": 0}},
            live_verify={"fail_count": 0},
            ratchet_ok=True,
            watchdog_cron_active=True,
            timestamp_spoofing_detected=False,
            tds_bot_filtered=True,
            onsite_unpowered_commits_7d=3,
            offsite_acquisition_ratio_7d=0.5,
        )
        self.assertEqual(res["level_ceiling"], "L2")
        self.assertLessEqual(res["final_score"], 54.9)


if __name__ == "__main__":
    unittest.main()
